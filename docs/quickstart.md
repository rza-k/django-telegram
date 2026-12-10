# Quick start

Build a bot that answers `/start`. This page uses the simplest setup; the other
pages explain each part in detail.

You need Python 3.13+, a Django 6.1.2+ project, a bot token from
[@BotFather](https://t.me/BotFather) and a public HTTPS address (for local
development, a tunnel such as [ngrok](https://ngrok.com/)).

## 1. Install

```bash
pip install django-telegram-bot-api
python manage.py startapp bot
mkdir bot/handlers
touch bot/handlers/__init__.py
```

With uv, use `uv add django-telegram-bot-api`. See
[Installation](installation.md) for upgrading.

## 2. Configure

```python
# config/settings.py
import os

INSTALLED_APPS = [
    # ...
    "bot",
]

TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",  # Bot API server, not your webhook
}
```

```bash
export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
```

For a tunnel or your domain, add its hostname to `ALLOWED_HOSTS`. All settings
are listed in [Configuration](configuration.md).

```python
# bot/client.py
from django_telegram import Telegram

bot = Telegram()
```

## 3. Write a handler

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

Every command reaches this class. You decide inside `handle()` which one to
answer.

## 4. Register the handler

The dispatcher finds handlers among the subclasses of the base classes. A class
only exists once its module has been imported, so import every handler module
in `AppConfig.ready()`:

```python
# bot/apps.py
from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"  # use "apps.bot" if the app lives in an apps/ package

    def ready(self):
        from .handlers import command_handlers  # noqa: F401
```

!!! warning
    If you forget the import, there is **no error**: the update is silently
    ignored.

## 5. Add the view and URL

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

The package does not create views for you. [Webhook](webhook.md) explains why,
and shows how to use Celery and a secret token.

## 6. Register the webhook and test

Start your Django application, then tell Telegram where to send updates:

```bash
curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/"
```

Send `/start` to your bot. It should reply:

```text
Hello! Your bot is up and running.
```

## Project structure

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

The other files created by `startapp` stay as they are.

## If nothing happens

- Run [`getWebhookInfo`](webhook.md#register-the-webhook-with-telegram) and read `last_error_message`.
- Check that the handler module is imported in `ready()`.
- Check your server logs.

## Next steps

- [Webhook](webhook.md): Celery, secret token, allowed updates.
- [Dispatching](dispatching.md): handlers for every update type.
- [Handler examples](handler-examples.md): keyboards, callbacks, inline mode.
