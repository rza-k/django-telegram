<div align="center">

# django-telegram-bot-api

**A typed, synchronous Telegram Bot API client for Django.**

[![PyPI](https://img.shields.io/pypi/v/django-telegram-bot-api)](https://pypi.org/project/django-telegram-bot-api/)
![Python](https://img.shields.io/badge/python-3.13%2B-blue)
![Django](https://img.shields.io/badge/django-6.1.2%2B-092E20)
[![Docs](https://img.shields.io/badge/docs-online-indigo)](https://rza-k.github.io/django-telegram/)

[Documentation](https://rza-k.github.io/django-telegram/) ·
[Quick start](https://rza-k.github.io/django-telegram/quickstart/) ·
[PyPI](https://pypi.org/project/django-telegram-bot-api/) ·
[Issues](https://github.com/rza-k/django-telegram/issues)

</div>

Bot API methods are plain Python methods, Telegram types are
[Pydantic](https://docs.pydantic.dev/) models, and a small dispatcher routes
incoming updates to your handler classes.

## ✨ Features

- 🤖 **One client** for messages, media, chats, inline mode, payments, stickers and more
- 🧩 **Typed objects** with validation and editor autocompletion
- 🔀 **Class-based dispatcher** with a handler for every update type
- ⚙️ **Built for Django**: settings-based configuration, your own views and URLs
- 🐢 **No async runtime** required, and works with Celery or any task queue
- 🔍 **Query logger** that reports N+1, duplicate and slow database queries

## 📦 Installation

```bash
pip install django-telegram-bot-api
```

or with [uv](https://docs.astral.sh/uv/):

```bash
uv add django-telegram-bot-api
```

> **Note:** you install `django-telegram-bot-api` and import `django_telegram`.

## 🚀 Quick example

Add your bot to the Django settings:

```python
# settings.py
TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",  # Bot API server, not your webhook
}
```

Write a handler:

```python
# bot/handlers/command_handlers.py
from django_telegram import CommandHandler, Telegram, Update

bot = Telegram()


class Commands(CommandHandler):

    def handle(self, update: Update):
        if update.message.text.startswith("/start"):
            bot.send_message(chat_id=update.message.chat.id, text="Hello!")
```

Import it in your app's `ready()`, so the dispatcher can find it:

```python
# bot/apps.py
from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"

    def ready(self):
        from .handlers import command_handlers  # noqa: F401
```

Pass incoming updates to the dispatcher:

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

The [Quick start](https://rza-k.github.io/django-telegram/quickstart/) covers the
remaining steps (URL and webhook registration) and error handling.

## 📚 Documentation

| Topic | What you will find |
|---|---|
| [Installation](https://rza-k.github.io/django-telegram/installation/) | Install, upgrade, SOCKS proxy |
| [Configuration](https://rza-k.github.io/django-telegram/configuration/) | All settings and the client |
| [Webhook](https://rza-k.github.io/django-telegram/webhook/) | Direct or Celery processing, secret token |
| [Dispatching](https://rza-k.github.io/django-telegram/dispatching/) | Handler classes for every update type |
| [Handler examples](https://rza-k.github.io/django-telegram/handler-examples/) | Commands, keyboards, callbacks, inline mode |
| [Using the client](https://rza-k.github.io/django-telegram/client/) | Formatting, files, bot commands |
| [Error handling](https://rza-k.github.io/django-telegram/errors/) | Exceptions and rate limits |
| [Payments](https://rza-k.github.io/django-telegram/payments/) | Invoices and checkout |
| [Query logger](https://rza-k.github.io/django-telegram/query-logger/) | Find slow and repeated queries |
| [Known limitations](https://rza-k.github.io/django-telegram/limitations/) | What is not supported yet |

## ✅ Requirements

- Python 3.13+
- Django 6.1.2+

## 🤝 Contributing

Bug reports and pull requests are welcome on
[GitHub](https://github.com/rza-k/django-telegram).