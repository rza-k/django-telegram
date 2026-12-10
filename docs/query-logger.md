# Query logger

A development tool that prints a report to the terminal (stderr) with:

- the number of database queries, database time and total time
- possible N+1 patterns
- duplicate queries
- slow queries
- the lines in your project that ran them

Query values are never printed. The report title does include the command name
or the start of the callback data.

## Enable it

```python
# config/settings.py
TELEGRAM = {
    # ...
    "QUERY_LOGGER": DEBUG,
}
```

Every dispatched update that has a handler base class is then reported. With
Celery, the report appears in the worker's terminal.

## Options

Instead of `True`, you can pass a dictionary. Only set what you want to change:

```python
TELEGRAM = {
    # ...
    "QUERY_LOGGER": {
        "SLOW_MS": 50,
        "FULL_SQL": True,
    },
}
```

| Option | Default | Description |
|---|---|---|
| `ENABLED` | `True` | Turns the logger on or off |
| `SIMILAR_THRESHOLD` | `2` | Repetitions of the same query shape reported as possible N+1 |
| `SLOW_MS` | `100` | Duration in milliseconds from which a query is slow |
| `MAX_STACK` | `3` | Project stack frames shown per query |
| `MAX_ROWS` | `10` | Rows per table |
| `FULL_SQL` | `False` | Show full column lists |
| `IGNORE` | `('"django_session"',)` | Skip queries containing any of these strings |

An unknown option raises `ImproperlyConfigured`.

Project lines are the files inside `BASE_DIR`.

## Inspect any block of code

```python
from django_telegram.query_logger import inspect_queries

with inspect_queries("nightly sync"):
    sync_products()  # your function
```

It does nothing unless `QUERY_LOGGER` is enabled.

## Inspect HTTP requests

Updates are already covered by the dispatcher. Add the middleware only to
inspect ordinary requests such as the admin or your API:

```python
MIDDLEWARE = [
    # ...
    "django_telegram.query_logger.QueryLoggerMiddleware",
]
```
