# django-telegram-bot-api

A typed, synchronous Telegram Bot API client for Django.

Bot API methods are plain Python methods, Telegram types are [Pydantic](https://docs.pydantic.dev/) models, and a small dispatcher routes incoming updates to your handler classes.

```python
from django_telegram import Telegram

bot = Telegram()  # reads your Django settings
message = bot.send_message(chat_id=123456, text="Hello!")
print(message.message_id, message.chat.id)
```

> The package is installed as `django-telegram-bot-api` and imported as `django_telegram`.

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [How dispatching works](#how-dispatching-works)
- [Handler examples](#handler-examples)
- [Using the client](#using-the-client)
- [Error handling](#error-handling)
- [Payments](#payments)
- [Background processing](#background-processing)
- [Query logger](#query-logger)
- [Configuration reference](#configuration-reference)
- [Known limitations](#known-limitations)

## Features

- A `Telegram` client with methods for messages, media, chats, inline mode, payments, stickers and more.
- Pydantic models for Telegram objects, with validation and editor autocompletion.
- A class-based dispatcher for commands, messages, callback queries and inline queries.
- Configuration through Django settings. You keep your own views and URLs.
- No async runtime required.
- An optional query logger that reports N+1, duplicate and slow database queries.

## Requirements

- Python 3.13+
- Django 6.1.2+

`djangorestframework`, `pydantic`, `requests` and `rich` are installed as dependencies.

## Installation

```bash
pip install django-telegram-bot-api
```

or with [uv](https://docs.astral.sh/uv/):

```bash
uv add django-telegram-bot-api
```

To send requests through a SOCKS proxy, also install the SOCKS extra of `requests`:

```bash
pip install "requests[socks]"
```

You do not need to add `django_telegram` to `INSTALLED_APPS`.

## Quick start

At the end of these steps your bot answers `/start`. The final layout is:

```text
bot/
├── __init__.py
├── apps.py
├── client.py
├── urls.py
├── views.py
└── handlers/
    ├── __init__.py          (empty)
    └── command_handlers.py
```

### 1. Create an app

```bash
python manage.py startapp bot
mkdir bot/handlers
touch bot/handlers/__init__.py
```

### 2. Configure settings

Create a bot with [@BotFather](https://t.me/BotFather), then add:

```python
# config/settings.py
import os

INSTALLED_APPS = [
    # ...
    "bot",
]

TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",
}
```

`TM_WEBHOOK_URL` is the base URL of the **Bot API server**, not the address of your webhook. Do not add a trailing slash.

### 3. Create a client

```python
# bot/client.py
from django_telegram import Telegram

bot = Telegram()
```

### 4. Write a handler and register it

```python
# bot/handlers/command_handlers.py
from django_telegram import CommandHandler, Update

from bot.client import bot


class Commands(CommandHandler):

    def handle(self, update: Update):
        if update.message.text.startswith("/start"):
            bot.send_message(chat_id=update.message.chat.id, text="Hello!")
```

The dispatcher finds handlers among the subclasses of the base classes. A class only exists once its module has been imported, so import every handler module in `AppConfig.ready()`:

```python
# bot/apps.py
from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"  # use "apps.bot" if the app lives in an apps/ package

    def ready(self):
        from .handlers import command_handlers  # noqa: F401
```

If you forget the import, there is no error: the update is silently ignored.

### 5. Add the webhook view

```python
# bot/views.py
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_telegram import Dispatcher

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def webhook(request):
    try:
        Dispatcher(request.body).dispatch()
    except Exception:
        logger.exception("Error while processing Telegram update")

    # Answer 200 even after an error, otherwise Telegram resends the update.
    return HttpResponse()
```

`Dispatcher` accepts an `Update`, a `dict`, or a JSON `str` / `bytes`. If you prefer Django REST framework, call `Dispatcher(request.data).dispatch()` from an `APIView`.

### 6. Add the URL

```python
# bot/urls.py
from django.urls import path

from .views import webhook

urlpatterns = [
    path("webhook/", webhook, name="telegram-webhook"),
]
```

```python
# config/urls.py
from django.urls import include, path

urlpatterns = [
    path("bot/", include("bot.urls")),
]
```

### 7. Register the webhook with Telegram

The client has no `set_webhook` method yet, so call the Bot API directly:

```bash
curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/"
```

Check the status at any time:

```bash
curl "https://api.telegram.org/bot<BOT_TOKEN>/getWebhookInfo"
```

The official Bot API requires a public HTTPS address. For local development use a tunnel such as [ngrok](https://ngrok.com/) or [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/).

### Optional: webhook secret token

You can use this or leave it out; the bot works either way. With it, your view rejects requests that do not come with your secret, so someone who knows the URL cannot send fake updates.

**Without it:** use steps 5 and 7 as written above.

**With it:** add your own setting:

```python
# config/settings.py
TELEGRAM_WEBHOOK_SECRET = os.environ["TELEGRAM_WEBHOOK_SECRET"]
```

Check the header in the view:

```python
# bot/views.py
import logging

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_telegram import Dispatcher

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def webhook(request):
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not constant_time_compare(secret, settings.TELEGRAM_WEBHOOK_SECRET):
        return HttpResponseForbidden()

    try:
        Dispatcher(request.body).dispatch()
    except Exception:
        logger.exception("Error while processing Telegram update")

    return HttpResponse()
```

And send the same value when registering the webhook:

```bash
curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/" \
  -d "secret_token=<YOUR_SECRET>"
```

The secret may contain `A-Z`, `a-z`, `0-9`, `_` and `-` (1 to 256 characters).

## How dispatching works

| Incoming update | Base class |
|---|---|
| Message whose text starts with `/` | `CommandHandler` |
| Any other message (text, photo, document, voice, ...) | `MessageHandler` |
| Callback query (inline button) | `CallbackQueryHandler` |
| Inline query | `InlineQueryHandler` |
| Chosen inline result | `ChosenInlineResultHandler` |
| Anything else (`edited_message`, `channel_post`, `pre_checkout_query`, ...) | ignored |

Rules to keep in mind:

- The dispatcher does not match command names. Every command reaches your `CommandHandler`, and you branch inside `handle()`.
- **All** direct subclasses of the matching base class run, in the order they were defined. One per base class is the simplest setup.
- Only **direct** subclasses are found. With `class Base(CommandHandler)` and `class Start(Base)`, only `Base` runs.
- A new handler instance is created for each update. Keep user state in the database or cache, not on `self`.
- If a handler raises, the handlers after it do not run.
- Handlers run synchronously, in the process that calls `dispatch()`.

## Handler examples

For each new module, add it to `ready()`:

```python
# bot/apps.py
from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"

    def ready(self):
        from .handlers import (  # noqa: F401
            callback_query_handlers,
            command_handlers,
            inline_query_handlers,
            message_handlers,
        )
```

### Commands, arguments and a reply keyboard

```python
# bot/handlers/command_handlers.py
from html import escape

from django_telegram import CommandHandler, Update
from django_telegram.telegram_models import KeyboardButton, ReplyKeyboardMarkup

from bot.client import bot


class Commands(CommandHandler):

    def handle(self, update: Update):
        chat_id = update.message.chat.id
        command, *args = update.message.text.split()
        command = command.split("@")[0]  # "/start@my_bot" -> "/start"

        if command == "/start":
            bot.send_message(chat_id=chat_id, text="Hello!")

        elif command == "/greet":
            name = args[0] if args else "stranger"
            bot.send_message(chat_id=chat_id, text=f"Hello, {escape(name)}!")

        elif command == "/products":
            bot.send_message(
                chat_id=chat_id,
                text="Choose one:",
                reply_markup=ReplyKeyboardMarkup(
                    keyboard=[
                        [
                            KeyboardButton(text="product 1"),
                            KeyboardButton(text="product 2"),
                        ],
                    ],
                    resize_keyboard=True,
                ),
            )

        else:
            bot.send_message(chat_id=chat_id, text="Unknown command.")
```

### Messages, media and an inline keyboard

```python
# bot/handlers/message_handlers.py
from html import escape

from django_telegram import MessageHandler, Update
from django_telegram.telegram_models import InlineKeyboardButton, InlineKeyboardMarkup

from bot.client import bot


class Messages(MessageHandler):

    def handle(self, update: Update):
        message = update.message
        chat_id = message.chat.id

        if message.photo:
            # The last size is the largest.
            bot.send_message(chat_id=chat_id, text=f"Photo: {message.photo[-1].file_id}")

        elif message.document:
            name = escape(message.document.file_name or "unnamed")
            bot.send_message(chat_id=chat_id, text=f"Got your file: {name}")

        elif message.text == "product 1":
            bot.send_message(
                chat_id=chat_id,
                text="Product 1",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(text="Details", callback_data="details:1"),
                            InlineKeyboardButton(text="Buy", callback_data="buy:1"),
                        ],
                        [InlineKeyboardButton(text="Website", url="https://example.com")],
                    ],
                ),
            )

        elif message.text:
            bot.send_message(chat_id=chat_id, text=f"You said: {escape(message.text)}")
```

### Callback queries

```python
# bot/handlers/callback_query_handlers.py
from django_telegram import CallbackQueryHandler, Update

from bot.client import bot


class Callbacks(CallbackQueryHandler):

    def handle(self, update: Update):
        query = update.callback_query
        action, _, product_id = (query.data or "").partition(":")

        if action == "details":
            bot.answer_callback_query(
                callback_query_id=query.id,
                text=f"Details of product {product_id}",
                show_alert=True,
            )

        elif action == "buy":
            bot.answer_callback_query(callback_query_id=query.id, text="Added to cart")

            if query.message:  # None for buttons on inline messages
                bot.edit_message_text(
                    chat_id=query.message.chat.id,
                    message_id=query.message.message_id,
                    text=f"Product {product_id} is in your cart.",
                )

        else:
            bot.answer_callback_query(callback_query_id=query.id)
```

Answer every callback query, even without text, so the button stops loading. Telegram limits `callback_data` to 64 bytes.

### Inline queries

Enable inline mode with `/setinline` in @BotFather first.

```python
# bot/handlers/inline_query_handlers.py
from django_telegram import InlineQueryHandler, Update
from django_telegram.telegram_models import (
    InlineQueryResultArticle,
    InputTextMessageContent,
)

from bot.client import bot


class InlineQueries(InlineQueryHandler):

    def handle(self, update: Update):
        query = update.inline_query
        text = query.query or "Hello"

        bot.answer_inline_query(
            inline_query_id=query.id,
            results=[
                InlineQueryResultArticle(
                    id="1",
                    title=f"Send: {text}",
                    input_message_content=InputTextMessageContent(message_text=text),
                ),
            ],
        )
```

## Using the client

The client works anywhere in your project: views, management commands, tasks or signals. Method names are the Bot API names in snake case (`sendMessage` becomes `send_message`).

### One shared instance

`Telegram` is a **singleton**. Every call returns the same object and re-initialises it, so `Telegram(token=...)` changes the token used by all existing references. Running several bots in one process is not supported.

### Formatting and link previews

`send_message` uses these defaults:

- `parse_mode="html"`. Escape user input with `html.escape()`, or pass `parse_mode=None` for plain text.
- Link previews are **disabled**.

```python
from django_telegram.telegram_models import LinkPreviewOptions

from bot.client import bot

bot.send_message(chat_id=123456, text="<b>Order #42</b> is on its way.")
bot.send_message(chat_id=123456, text="2 < 3", parse_mode=None)
bot.send_message(
    chat_id=123456,
    text="https://example.com",
    link_preview_options=LinkPreviewOptions(is_disabled=False),
)
```

### Sending files

A file argument accepts:

| Value | Meaning |
|---|---|
| `str` | A `file_id` or an HTTP URL (**not** a local path) |
| `bytes` | Uploaded content |
| a file opened with `open(path, "rb")` | Uploaded content |

Other file-like objects, such as `io.BytesIO` or Django's `UploadedFile`, are not accepted. Pass `.read()` and a `file_name` instead.

```python
from bot.client import bot

with open("report.pdf", "rb") as file:
    bot.send_document(chat_id=123456, document=file, caption="Monthly report")

bot.send_document(chat_id=123456, document=b"hello", file_name="hello.txt")
bot.send_photo(chat_id=123456, photo="https://example.com/cat.jpg")
```

### Downloading files

```python
import requests
from django.conf import settings

from bot.client import bot


def download(file_id: str) -> bytes:
    file = bot.get_file(file_id)
    url = f"https://api.telegram.org/file/bot{settings.TELEGRAM['BOT_TOKEN']}/{file.file_path}"
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    return response.content
```

The URL and any error raised by `requests` contain your token, so do not log them.

### Bot commands

```python
from django_telegram.telegram_models import BotCommand

from bot.client import bot

bot.set_my_commands(
    [
        BotCommand(command="start", description="Start the bot"),
        BotCommand(command="products", description="List products"),
    ]
)
```

## Error handling

Failed requests raise `TelegramAPIError`:

```python
from django_telegram.exceptions import TelegramAPIError

from bot.client import bot

try:
    bot.send_message(chat_id=123456, text="Hello")
except TelegramAPIError as error:
    print(error.method)       # "sendMessage"
    print(error.error_code)   # e.g. 403 or 429; 0 for network errors
    print(error.description)
```

> [!WARNING]
> For network errors, `description` can contain the request URL, **including your bot token**. Filter it before sending logs to a third-party service.

The exception does not expose Telegram's `retry_after` value. On error `429`, retry later with a backoff.

## Payments

`pre_checkout_query` is not dispatched, and Telegram expects an answer within 10 seconds. Handle it before the dispatcher.

Send an invoice in Telegram Stars:

```python
from django_telegram.telegram_models import LabeledPrice

from bot.client import bot

bot.send_invoice(
    chat_id=123456,
    title="Premium",
    description="One month of premium",
    payload="premium-1",
    currency="XTR",
    provider_token="",
    prices=[LabeledPrice(label="Premium", amount=100)],
)
```

Answer the checkout:

```python
# bot/updates.py
from django_telegram import Dispatcher, Update

from bot.client import bot


def process(body: bytes | str) -> None:
    update = Update.model_validate_json(body)
    query = update.pre_checkout_query

    if query:
        ok = query.invoice_payload == "premium-1"
        bot.answer_pre_checkout_query(
            pre_checkout_query_id=query.id,
            ok=ok,
            error_message=None if ok else "This product is not available.",
        )
        return

    Dispatcher(update).dispatch()
```

In your view, call `process(request.body)` in place of `Dispatcher(request.body).dispatch()`. A completed payment then arrives in your `MessageHandler` as `update.message.successful_payment`.

## Background processing

Handlers run inside the web request. If they are slow, Telegram may resend the update. In that case, queue the update and answer immediately. Any task queue works; this example uses Celery, which you install and configure yourself.

```python
# bot/tasks.py
from celery import shared_task
from django_telegram import Dispatcher


@shared_task
def process_update(body: str):
    Dispatcher(body).dispatch()
```

```python
# bot/views.py
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .tasks import process_update


@csrf_exempt
@require_POST
def webhook(request):
    process_update.delay(request.body.decode())
    return HttpResponse()
```

With several workers, processing order is not guaranteed. If you take payments, answer `pre_checkout_query` directly in the view rather than waiting for the queue.

### Optional: skipping duplicate updates

You can use this or leave it out; the bot works either way. Telegram may occasionally send the same update twice, for example when your response does not reach it. Without this check, that update is processed twice.

**Without it:** use the view above.

**With it:** remember each `update_id` in the cache (use a shared cache such as Redis):

```python
# bot/views.py
import json

from django.core.cache import cache
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .tasks import process_update


@csrf_exempt
@require_POST
def webhook(request):
    body = request.body.decode()
    key = f"telegram:update:{json.loads(body)['update_id']}"

    if cache.add(key, 1, timeout=3600):
        try:
            process_update.delay(body)
        except Exception:
            cache.delete(key)  # let Telegram deliver it again
            raise

    return HttpResponse()
```

If you also use the webhook secret token, keep its header check at the top of this view.

## Query logger

A development tool that prints a report to the terminal (stderr) with the number of database queries, possible N+1 patterns, duplicates, slow queries and the project lines that ran them.

```python
TELEGRAM = {
    # ...
    "QUERY_LOGGER": DEBUG,
}
```

When enabled, every dispatched update that has a handler base class is reported.

Instead of `True`, you can pass a dictionary:

| Option | Default | Description |
|---|---|---|
| `ENABLED` | `True` | Turns the logger on or off |
| `SIMILAR_THRESHOLD` | `2` | Repetitions of the same query shape reported as possible N+1 |
| `SLOW_MS` | `100` | Duration from which a query is slow |
| `MAX_STACK` | `3` | Project stack frames shown per query |
| `MAX_ROWS` | `10` | Rows per table |
| `FULL_SQL` | `False` | Show full column lists |
| `IGNORE` | `('"django_session"',)` | Skip queries containing any of these strings |

To inspect any block of code:

```python
from django_telegram.query_logger import inspect_queries

with inspect_queries("nightly sync"):
    sync_products()  # your function
```

It does nothing unless `QUERY_LOGGER` is enabled.

To inspect ordinary HTTP requests too:

```python
MIDDLEWARE = [
    # ...
    "django_telegram.query_logger.QueryLoggerMiddleware",
]
```

## Configuration reference

All keys live in the `TELEGRAM` dictionary.

| Key | Required | Default | Description |
|---|---|---|---|
| `BOT_TOKEN` | Yes | n/a | Token from @BotFather |
| `TM_WEBHOOK_URL` | Yes | n/a | Bot API base URL: `https://api.telegram.org` or your local Bot API server |
| `PROXY_SOCKS` | No | `""` | SOCKS5 proxy as `host:port`; needs `requests[socks]` |
| `QUERY_LOGGER` | No | `False` | `True`, `False` or a dictionary of [options](#query-logger) |

A missing required key raises `ImproperlyConfigured`.

## Known limitations

- No `set_webhook`, `delete_webhook`, `get_webhook_info` or `get_updates` methods. Long polling is not supported.
- `send_media_group` raises a validation error when parsing Telegram's list response, even though the album has been sent. It also cannot upload new files.
- `Telegram` is a singleton, so one bot per process.
- Several update types are not dispatched (see [How dispatching works](#how-dispatching-works)).
- `TelegramAPIError` has no `retry_after`.