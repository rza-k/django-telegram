# django-telegram-bot-api

A typed, synchronous Telegram Bot API client for Django.

Bot API methods are plain Python methods, Telegram types are
[Pydantic](https://docs.pydantic.dev/) models, and a small dispatcher routes
incoming updates to your handler classes.

```python
from django_telegram import Telegram

bot = Telegram()  # reads your Django settings
message = bot.send_message(chat_id=123456, text="Hello!")
print(message.message_id, message.chat.id)
```

!!! note "Package name and import name"
    You **install** `django-telegram-bot-api` and **import** `django_telegram`.

## Features

- **A single client.** Messages, media, chats, inline mode, payments, stickers
  and more are methods on the `Telegram` class.
- **Typed objects.** Telegram types are Pydantic models, so you get validation
  and editor autocompletion. Access `message.chat.id` instead of digging
  through dictionaries.
- **Class-based dispatcher** with a handler base class for commands, messages
  and every other update type of the `Update` model.
- **Built for Django.** Configuration comes from your settings, and you keep
  your own views and URLs.
- **Synchronous.** No event loop or async runtime required.
- **Query logger.** An optional development tool that reports N+1, duplicate
  and slow database queries.

## Requirements

- Python 3.13 or newer
- Django 6.1.2 or newer

## Getting started

New here? Start with the **[Quick start](quickstart.md)**: one page, and your bot
answers `/start`.

For the details:

- [Installation](installation.md): install and upgrade the package.
- [Configuration](configuration.md): every setting and the client.
- [Webhook](webhook.md): the view, directly or with Celery.

## Guides

- [Dispatching](dispatching.md): how updates reach your handlers.
- [Handler examples](handler-examples.md): commands, media, keyboards, callbacks, inline mode.
- [Using the client](client.md): formatting, files, bot commands.
- [Error handling](errors.md)
- [Payments](payments.md)
- [Query logger](query-logger.md)

## Reference

- [Client methods](methods.md)
- [Known limitations](limitations.md)
