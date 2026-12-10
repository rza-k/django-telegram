from __future__ import annotations

import linecache
import logging
import os
import re
import sys
import time
from collections import defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, MiddlewareNotUsed
from django.db import connections
from rich import box
from rich.console import Console
from rich.console import Group as Stack
from rich.padding import Padding
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from .conf import conf

logger = logging.getLogger(__name__)

DEFAULTS = {
    "ENABLED": True,
    "SIMILAR_THRESHOLD": 2,  # same shape, different values, at least N times
    "SLOW_MS": 100,  # a single query slower than this is "slow"
    "MAX_STACK": 3,  # project frames shown per problem
    "MAX_ROWS": 10,  # rows per table
    "FULL_SQL": False,  # False collapses long SELECT column lists
    "IGNORE": ('"django_session"',),  # skip queries containing any of these
}

_TRANSACTION_SQL = re.compile(
    r"^\s*(BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE\s+SAVEPOINT)\b", re.IGNORECASE
)
_STRING = re.compile(r"'(?:[^']|'')*'")
_NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")
_PLACEHOLDER = re.compile(r"%s|%\(\w+\)s")
_IN_LIST = re.compile(r"\bIN\s*\(\s*\?(?:\s*,\s*\?)*\s*\)", re.IGNORECASE)
_SPACES = re.compile(r"\s+")

_SKIP_DIRS = {"site-packages", "dist-packages", ".venv", "venv", "env"}
_THIS_PACKAGE = os.path.dirname(os.path.abspath(__file__))

_active: ContextVar[bool] = ContextVar("query_logger_active", default=False)


def get_options() -> dict | None:
    """Return the merged options, or None when the logger is disabled."""
    raw = conf.QUERY_LOGGER
    if not raw:
        return None
    if raw is True:
        return dict(DEFAULTS)
    if not isinstance(raw, dict):
        raise ImproperlyConfigured("settings.TELEGRAM['QUERY_LOGGER'] must be a bool or a dict")
    unknown = set(raw) - set(DEFAULTS)
    if unknown:
        raise ImproperlyConfigured(f"Unknown QUERY_LOGGER option(s): {', '.join(sorted(unknown))}")
    options = {**DEFAULTS, **raw}
    return options if options["ENABLED"] else None


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Frame:
    path: str
    line: int
    function: str
    code: str


@dataclass(frozen=True)
class Query:
    alias: str
    sql: str  # with placeholders, values are never printed
    params: str
    duration_ms: float
    stack: tuple[Frame, ...]  # innermost first


@dataclass(frozen=True)
class Group:
    sql: str
    queries: list[Query]

    @property
    def count(self) -> int:
        return len(self.queries)

    @property
    def duration_ms(self) -> float:
        return sum(q.duration_ms for q in self.queries)


@dataclass
class Report:
    title: str
    subtitle: str = ""
    queries: list[Query] = field(default_factory=list)
    duration_ms: float = 0.0
    failed: bool = False
    similar: list[Group] = field(default_factory=list)
    duplicates: list[Group] = field(default_factory=list)
    slow: list[Query] = field(default_factory=list)

    @property
    def db_ms(self) -> float:
        return sum(q.duration_ms for q in self.queries)

    def analyze(self, options: dict) -> None:
        by_shape: dict[tuple, list[Query]] = defaultdict(list)
        by_exact: dict[tuple, list[Query]] = defaultdict(list)
        for q in self.queries:
            by_shape[q.alias, normalize_sql(q.sql)].append(q)
            by_exact[q.alias, q.sql, q.params].append(q)

        self.duplicates = _sorted_groups(
            Group(key[1], qs) for key, qs in by_exact.items() if len(qs) > 1
        )
        # A group made only of identical queries is already listed as a duplicate.
        self.similar = _sorted_groups(
            Group(key[1], qs)
            for key, qs in by_shape.items()
            if len(qs) >= options["SIMILAR_THRESHOLD"]
            and len({(q.sql, q.params) for q in qs}) > 1
        )
        self.slow = sorted(
            (q for q in self.queries if q.duration_ms >= options["SLOW_MS"]),
            key=lambda q: -q.duration_ms,
        )


def _sorted_groups(groups) -> list[Group]:
    return sorted(groups, key=lambda g: (-g.count, -g.duration_ms))


def normalize_sql(sql: str) -> str:
    """Reduce a statement to its shape, so queries differing only in values match."""
    sql = _STRING.sub("?", sql)
    sql = _PLACEHOLDER.sub("?", sql)
    sql = _NUMBER.sub("?", sql)
    sql = _IN_LIST.sub("IN (?)", sql)
    return _SPACES.sub(" ", sql).strip()


# ---------------------------------------------------------------------------
# Terminal output
# ---------------------------------------------------------------------------

ACCENT = "#7aa2f7"
OK = "#9ece6a"
WARN = "#e0af68"
BAD = "#f7768e"
MUTED = "#737aa2"

console = Console(stderr=True)

_COLUMNS = re.compile(r"^(SELECT(?:\s+DISTINCT)?)\s+(.+?)\s+(FROM\s.+)$", re.IGNORECASE | re.DOTALL)


def _shorten(sql: str, full: bool) -> str:
    sql = " ".join(sql.split()).replace("%s", "?")
    if full:
        return sql
    match = _COLUMNS.match(sql)
    if match and len(match[2]) > 60:
        sql = f"{match[1]} … {match[3]}"
    return sql if len(sql) <= 400 else sql[:399] + "…"


def _sql(sql: str, options: dict) -> Syntax:
    return Syntax(
        _shorten(sql, options["FULL_SQL"]),
        "sql",
        theme="ansi_dark",
        word_wrap=True,
        background_color="default",
    )


def _origin(query) -> Text:
    # Text objects keep SQL/source containing "[...]" from being read as markup.
    if not query.stack:
        return Text("↳ no project frame (framework or library code)", style=MUTED)
    text = Text()
    for index, frame in enumerate(query.stack):
        if index:
            text.append("\n")
        text.append("↳ " if not index else "  ", style=ACCENT)
        text.append(f"{frame.path}:{frame.line}", style=f"bold {ACCENT}" if not index else MUTED)
        text.append(f"  {frame.function}()", style=MUTED)
        if not index and frame.code:
            text.append(f"\n    {frame.code}", style="italic")
    return text


def _detail(query, options: dict) -> Stack:
    alias = [] if query.alias == "default" else [Text(f"db: {query.alias}", style=WARN)]
    return Stack(_sql(query.sql, options), _origin(query), *alias)


def _table(title: str, color: str, first_column: str) -> Table:
    table = Table(
        title=Text(title, style=f"bold {color}"),
        title_justify="left",
        box=box.ROUNDED,
        border_style=MUTED,
        header_style=f"bold {color}",
        show_lines=True,
        expand=True,
    )
    table.add_column(first_column, justify="right", style=f"bold {color}", no_wrap=True)
    table.add_column("Query  ·  origin", ratio=1)
    table.add_column("Time", justify="right", style=MUTED, no_wrap=True)
    return table


def _groups(title, color, groups, options) -> list:
    if not groups:
        return []
    table = _table(title, color, "Count")
    for group in groups[: options["MAX_ROWS"]]:
        table.add_row(f"×{group.count}", _detail(group.queries[0], options), _ms(group.duration_ms))
    return [table, *_overflow(len(groups), options)]


def _slow(report, options) -> list:
    if not report.slow:
        return []
    table = _table(f"◷ Slow queries (≥ {options['SLOW_MS']} ms)", WARN, "#")
    for index, query in enumerate(report.slow[: options["MAX_ROWS"]], 1):
        table.add_row(str(index), _detail(query, options), _ms(query.duration_ms))
    return [table, *_overflow(len(report.slow), options)]


def _overflow(total: int, options: dict) -> list:
    hidden = total - options["MAX_ROWS"]
    return [Text(f"  … and {hidden} more", style=MUTED)] if hidden > 0 else []


def _ms(value: float) -> str:
    return f"{value / 1000:.2f} s" if value >= 1000 else f"{value:.1f} ms"


def _stats(report) -> Table:
    grid = Table.grid(padding=(0, 4))
    cells = [
        ("QUERIES", str(len(report.queries)), "bold"),
        ("DB TIME", _ms(report.db_ms), "bold"),
        ("TOTAL", _ms(report.duration_ms), "bold"),
        ("N+1", str(len(report.similar)), f"bold {BAD if report.similar else OK}"),
        ("DUPLICATE", str(len(report.duplicates)), f"bold {WARN if report.duplicates else OK}"),
        ("SLOW", str(len(report.slow)), f"bold {WARN if report.slow else OK}"),
    ]
    for _ in cells:
        grid.add_column()
    grid.add_row(*(Text(label, style=MUTED) for label, _, _ in cells))
    grid.add_row(*(Text(value, style=style) for _, value, style in cells))
    return grid


def render(report, options: dict) -> None:
    if report.failed:
        color, verdict = BAD, "✖ raised an exception"
    elif report.similar:
        color, verdict = BAD, "▲ possible N+1"
    elif report.duplicates or report.slow:
        color, verdict = WARN, "● needs attention"
    else:
        color, verdict = OK, "✔ clean"

    title = Text.assemble((" QUERY LOGGER ", f"bold reverse {color}"), "  ", (report.title, "bold"))
    if report.subtitle:
        title.append(f"  → {report.subtitle}", style=MUTED)

    body = [_stats(report)]
    details = [
        *_groups("▲ Similar queries (N+1)", BAD, report.similar, options),
        *_groups("● Duplicate queries", WARN, report.duplicates, options),
        *_slow(report, options),
    ]
    for item in details:
        body += [Text(), item]

    console.print()
    console.print(
        Panel(
            Padding(Stack(*body), (1, 1, 0, 1)),
            title=title,
            title_align="left",
            subtitle=Text(verdict, style=f"bold {color}"),
            subtitle_align="right",
            box=box.ROUNDED,
            border_style=color,
        )
    )


# ---------------------------------------------------------------------------
# Capture
# ---------------------------------------------------------------------------


@lru_cache(maxsize=2048)
def _project_path(filename: str, root: str) -> str | None:
    """Path relative to the project root, or None for third-party/own files."""
    path = os.path.abspath(filename)
    if path.startswith(_THIS_PACKAGE + os.sep):
        return None
    try:
        relative = Path(path).relative_to(root)
    except ValueError:
        return None
    if _SKIP_DIRS.intersection(relative.parts):
        return None
    return relative.as_posix()


def _capture_stack(root: str, limit: int) -> tuple[Frame, ...]:
    frames: list[Frame] = []
    frame = sys._getframe(1)
    while frame is not None and len(frames) < limit:
        filename = frame.f_code.co_filename
        relative = _project_path(filename, root)
        if relative:
            line = frame.f_lineno
            code = linecache.getline(filename, line).strip()
            if len(code) > 80:
                code = code[:79] + "…"
            frames.append(Frame(relative, line, frame.f_code.co_name, code))
        frame = frame.f_back
    return tuple(frames)


def _make_wrapper(report: Report, alias: str, root: str, options: dict):
    def wrapper(execute, sql, params, many, context):
        start = time.perf_counter()
        try:
            return execute(sql, params, many, context)
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            text = str(sql)
            if not _TRANSACTION_SQL.match(text) and not any(
                part in text for part in options["IGNORE"]
            ):
                report.queries.append(
                    Query(
                        alias=alias,
                        sql=text,
                        # executemany params may be a generator: never consume it
                        params=f"many:{len(report.queries)}" if many else repr(params),
                        duration_ms=elapsed,
                        stack=_capture_stack(root, options["MAX_STACK"]),
                    )
                )

    return wrapper


@contextmanager
def inspect_queries(title: str, subtitle: str = "", options: dict | None = None):
    """
    Collect and print the queries run inside the block::

        with inspect_queries("nightly sync"):
            sync_products()

    Does nothing when disabled, or when an outer block is already collecting.
    """
    options = options or get_options()
    if options is None or _active.get():
        yield None
        return

    report = Report(title=title, subtitle=subtitle)
    root = os.path.abspath(str(getattr(settings, "BASE_DIR", os.getcwd())))
    token = _active.set(True)
    wrappers = []
    start = time.perf_counter()
    try:
        for alias in connections:
            manager = connections[alias].execute_wrapper(
                _make_wrapper(report, alias, root, options)
            )
            manager.__enter__()
            wrappers.append(manager)
        yield report
    except BaseException:
        report.failed = True
        raise
    finally:
        report.duration_ms = (time.perf_counter() - start) * 1000
        for manager in reversed(wrappers):
            manager.__exit__(None, None, None)
        _active.reset(token)
        # A broken report must never break the request being inspected.
        try:
            report.analyze(options)
            render(report, options)
        except Exception:
            logger.exception("Query logger failed to render its report")


def describe_update(update) -> str:
    """Short label for an update. Free message text is deliberately left out."""
    message = update.message
    if message:
        if message.text and message.text.startswith("/"):
            return f"command {message.text.split()[0]}"
        return "message"
    if update.callback_query:
        return f"callback {(update.callback_query.data or '')[:40]}".rstrip()
    for name in type(update).model_fields:
        if name != "update_id" and getattr(update, name):
            return name.replace("_", " ")
    return "update"


class QueryLoggerMiddleware:
    """
    Optional: only needed to inspect ordinary HTTP requests (admin, API...).
    Bot updates are already covered by the Dispatcher.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.options = get_options()
        if self.options is None:
            raise MiddlewareNotUsed  # Django drops it: zero overhead when off

    def __call__(self, request):
        with inspect_queries(f"{request.method} {request.path}", options=self.options):
            return self.get_response(request)
