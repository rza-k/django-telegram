# Quick Start

This guide walks you through creating your first Telegram bot with Django and
`django-telegram-bot-api`.

By the end, your bot will receive Telegram updates through a webhook and respond
to the `/start` command. You can process updates directly in a Django view or,
if your bot receives a high volume of updates, send them to Celery for
background processing.

## Prerequisites

Before getting started, make sure you have:

- Python 3.13 or newer.
- Django 6.1.2 or newer.
- A Telegram bot token from [@BotFather](https://t.me/BotFather).
- A public HTTPS URL for your Django application.
- Celery and a message broker, such as Redis, only if you want to use the
  background-processing setup in this guide.

If you have not installed the package yet, follow the
[Installation](installation.md) guide.

## 1. Create a Django app

Create a dedicated Django app for your bot:

```bash
python manage.py startapp bot
mkdir bot/handlers
touch bot/handlers/__init__.py
```

Your project will eventually look like this:

```text
bot/
├── __init__.py
├── admin.py
├── apps.py
├── migrations/
├── models.py
├── tests.py
├── client.py
├── tasks.py
├── urls.py
├── views.py
└── handlers/
    └── __init__.py
```

## 2. Configure Django settings

Add your bot application to `INSTALLED_APPS` and configure the Telegram client:

```python
# config/settings.py

import os

INSTALLED_APPS = [
    # ...
    "bot.apps.BotConfig",
]

TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",
}
```

Set your bot token as an environment variable:

```bash
export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
```

`TM_WEBHOOK_URL` is the base URL of the Telegram Bot API server. It is not
your Django webhook URL, and it should not have a trailing slash.

For additional options, see the [Configuration](configuration.md) guide.

## 3. Configure the webhook URL

First, create the URL route that Telegram will send updates to.

```python
# bot/urls.py

from django.urls import path

from .views import webhook

urlpatterns = [
    path("webhook/", webhook, name="telegram-webhook"),
]
```

Include the bot URLs in your project's main URL configuration:

```python
# config/urls.py

from django.urls import include, path

urlpatterns = [
    path("bot/", include("bot.urls")),
]
```

Your webhook endpoint is now:

```text
https://your-domain.com/bot/webhook/
```

The URL is ready. Next, choose how you want to process incoming updates.

## 4. Receive and dispatch updates

### Why do you create the webhook view yourself?

The package intentionally does not create Django views or URL routes for you.
Your project owns the HTTP endpoint and decides what should happen when Telegram
sends an update.

This is by design. Different projects have different requirements: one bot may
process updates directly, another may need a task queue, and another may need
custom authentication, logging, rate limiting, or validation before processing.
Keeping the webhook view and the call to `Dispatcher` in your project lets you
customize that flow instead of forcing one processing strategy on every bot.

There are two common ways to handle updates.

### Option A: Dispatch updates directly in the view

For a bot with a normal update volume, you can call `Dispatcher` directly from
your Django view. This is the simplest setup.

```python
# bot/views.py

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from django_telegram import Dispatcher


@csrf_exempt
@require_POST
def webhook(request):
    Dispatcher(request.body).dispatch()
    return HttpResponse()
```

The flow is straightforward:

1. Telegram sends an update to your webhook URL.
2. Django receives the request.
3. `Dispatcher` parses the update and routes it to the matching handler class.
4. The handler runs in the same process as the Django view.
5. Django returns the HTTP response.

`Dispatcher` accepts an `Update`, a `dict`, or a JSON `str` / `bytes`. Therefore,
you can pass `request.body` directly without manually parsing the JSON.

**Keep in mind:** handlers run synchronously in the process that calls
`dispatch()`. If a handler performs slow work, such as calling external APIs,
processing media, or running time-consuming database queries, the webhook
request remains open while that work is running. Telegram may resend an update
if it does not receive a timely response.

For many bots, this direct approach is all you need. If your bot receives a
large number of updates or handlers take a long time to finish, consider
processing updates in the background instead.

### Option B: Queue updates with Celery

For bots that receive a high volume of updates, or for projects where handlers
perform time-consuming work, you can enqueue the incoming update and let a
Celery worker process it.

The idea is to keep the webhook view lightweight: receive the update, put it in
the queue, and return a response. The worker will call `Dispatcher` and run the
handlers outside the web request.

The package does not require Celery. You can use any task queue or background
processing system you prefer. This example uses Celery.

First, make sure Celery and a message broker (for example, Redis) are installed
and configured in your Django project.

Create `bot/tasks.py`:

```python
# bot/tasks.py

from celery import shared_task
from django_telegram import Dispatcher


@shared_task
def process_update(body: str):
    Dispatcher(body).dispatch()
```

Then update your webhook view to enqueue the raw request body instead of
dispatching it directly:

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

The flow now looks like this:

1. Telegram sends an update to your Django webhook.
2. Django puts the raw update body into the Celery queue.
3. Django returns a response without waiting for the handler to finish.
4. A Celery worker receives the task and calls `Dispatcher`.
5. `Dispatcher` routes the update to the matching handler class.

The task accepts the raw JSON body as a string. `Dispatcher` can parse a JSON
string directly, so you do not need to manually create an `Update` object.

The package does not install, configure, or start Celery. You are responsible
for configuring the broker and running the workers as part of your project.

#### Important considerations when using Celery

- If enqueueing the task fails, do not return a successful webhook response as
  though the update was safely queued. Let the request fail so Telegram can
  retry it, or implement an explicit retry strategy.
- With multiple workers, updates are not guaranteed to finish in the order
  Telegram sent them. If your bot relies on per-chat ordering, configure task
  routing or queue partitioning accordingly.
- A queue does not automatically prevent duplicate updates. Telegram may
  occasionally deliver the same update more than once. Consider making your
  update processing idempotent or use the optional duplicate-update check
  below.
- Telegram requires `pre_checkout_query` to be answered within 10 seconds.
  This update is not dispatched by the package and must be handled directly
  before sending other updates to a background queue. See
  [Payments](#payments-and-pre-checkout-queries).

#### Optional: skip duplicate updates

You can store each Telegram `update_id` in a shared cache, such as Redis,
before enqueueing it. `cache.add()` is atomic for supported shared cache
backends and lets only the first request enqueue that update.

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
    update_id = json.loads(body)["update_id"]
    key = f"telegram:update:{update_id}"

    if cache.add(key, 1, timeout=3600):
        try:
            process_update.delay(body)
        except Exception:
            cache.delete(key)
            raise

    return HttpResponse()
```

Use a shared cache backend when Django and Celery run in separate processes or
containers. A local-memory cache is not shared between them.

If you also enable the webhook secret token, validate its request header before
enqueueing the update.

## 5. Create the Telegram client

Create `client.py` inside your bot app:

```python
# bot/client.py

from django_telegram import Telegram

bot = Telegram()
```

The client reads its configuration from Django settings. Import this shared
instance wherever you need to call the Telegram Bot API.

## 6. Create your first handler

Now create a command handler that responds to `/start`:

```python
# bot/handlers/command_handlers.py

from django_telegram import CommandHandler, Update

from bot.client import bot


class Commands(CommandHandler):

    def handle(self, update: Update):
        message = update.message

        if message.text.startswith("/start"):
            bot.send_message(
                chat_id=message.chat.id,
                text="Hello! Your bot is up and running.",
            )
```

A `CommandHandler` receives messages whose text starts with `/`. The dispatcher
does not match individual command names. All command messages reach your
`CommandHandler`, and you decide which command to handle inside `handle()`.

For example, you can split the command and its arguments, and remove the bot
username suffix from commands such as `/start@my_bot`:

```python
command, *args = update.message.text.split()
command = command.split("@")[0]

if command == "/start":
    bot.send_message(chat_id=update.message.chat.id, text="Hello!")
```

## 7. Register your handlers

The dispatcher discovers handler classes among subclasses of the supported
base handler classes. A class is only available after its module has been
imported.

Import every module containing handler classes from your app's
`AppConfig.ready()` method:

```python
# bot/apps.py

from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"

    def ready(self):
        from .handlers import command_handlers  # noqa: F401
```

**Important:** Every module containing handler classes must be imported. If a
handler module is never imported, the dispatcher cannot discover its classes
and the corresponding updates will be silently ignored.

If your app is inside a package such as `apps.bot`, set `name = "apps.bot"` and
adjust the import paths to match your project.

## 8. Register the webhook with Telegram

Tell Telegram where to deliver incoming updates:

```bash
curl -X POST \
  "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/"
```

Replace `YOUR_BOT_TOKEN` and the webhook URL with your actual values.

Verify the webhook configuration:

```bash
curl \
  "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getWebhookInfo"
```

Telegram requires a publicly accessible HTTPS endpoint. For local development,
you can expose your Django application with a tunnel such as
[ngrok](https://ngrok.com/) or
[Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/).

### Optional: protect the webhook with a secret token

You can configure a secret token so your view rejects requests that do not
contain the expected Telegram header.

Add a secret to your Django settings:

```python
# config/settings.py

TELEGRAM_WEBHOOK_SECRET = os.environ["TELEGRAM_WEBHOOK_SECRET"]
```

Check it before dispatching or enqueueing the update:

```python
# bot/views.py

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .tasks import process_update


@csrf_exempt
@require_POST
def webhook(request):
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")

    if not constant_time_compare(secret, settings.TELEGRAM_WEBHOOK_SECRET):
        return HttpResponseForbidden()

    process_update.delay(request.body.decode())
    return HttpResponse()
```

If you use direct dispatch instead of Celery, replace the task call with:

```python
from django_telegram import Dispatcher

Dispatcher(request.body).dispatch()
```

Register the webhook with the same secret:

```bash
curl -X POST \
  "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/" \
  -d "secret_token=<YOUR_SECRET>"
```

The secret may contain `A-Z`, `a-z`, `0-9`, `_` and `-`, and must be
between 1 and 256 characters.

## 9. Test your bot

Start your Django application. If you chose the Celery flow, also start at
least one Celery worker using your project's normal Celery command.

Open your bot in Telegram and send:

```text
/start
```

Your bot should reply:

```text
Hello! Your bot is up and running.
```

Congratulations! Your first Telegram bot is now running.

## How dispatching works

The dispatcher routes incoming updates to handler base classes:

| Incoming update | Handler base class |
| --- | --- |
| Message whose text starts with `/` | `CommandHandler` |
| Any other message (text, photo, document, voice, etc.) | `MessageHandler` |
| Callback query (inline button) | `CallbackQueryHandler` |
| Inline query | `InlineQueryHandler` |
| Chosen inline result | `ChosenInlineResultHandler` |
| Other updates, such as `edited_message`, `channel_post`, and `pre_checkout_query` | Ignored |

Keep these rules in mind:

- The dispatcher does not match command names. Every command reaches your
  `CommandHandler`, and you branch inside `handle()`.
- All direct subclasses of the matching base class run in the order they were
  defined. One handler per base class is the simplest setup.
- Only direct subclasses are discovered. If `Base` inherits from
  `CommandHandler` and `Start` inherits from `Base`, only `Base` runs.
- A new handler instance is created for each update. Keep user state in the
  database or cache, not on `self`.
- If a handler raises an exception, handlers after it do not run.
- Handlers run synchronously in the process that calls `dispatch()`. With the
  Celery setup above, that process is the Celery worker.

## Handler examples

For each new handler module, add its import to `ready()`:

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

See the [Handler Examples](handler-examples.md) guide for commands, messages,
media, keyboards, callback queries, and inline queries.

## Payments and pre-checkout queries

`pre_checkout_query` is not dispatched by the package. Telegram expects an
answer within 10 seconds, so do not wait for a background task to answer it.

Handle it before dispatching or enqueueing the update. For example:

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

Call `process(request.body)` from your view instead of calling
`Dispatcher(request.body).dispatch()` directly. If you use Celery for normal
updates, make sure the pre-checkout query is answered in the web process
before enqueueing other updates.

For a complete payment example, see the
[Payments section in the README](https://github.com/rza-k/django-telegram#payments).

## Final project structure

After completing this guide with the Celery option, your project should look
similar to this:

```text
bot/
├── __init__.py
├── apps.py
├── client.py
├── tasks.py
├── urls.py
├── views.py
└── handlers/
    ├── __init__.py
    └── command_handlers.py
```

If you use direct dispatch instead of Celery, `tasks.py` is not required.

## Next steps

- [How Dispatching Works](dispatching.md) — Understand how incoming Telegram
  updates are routed to handler classes.