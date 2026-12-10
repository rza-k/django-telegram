# Configuration

The package reads a `TELEGRAM` dictionary from your Django settings.

## Create a bot app

The examples in this documentation live in a Django app called `bot`:

```bash
python manage.py startapp bot
mkdir bot/handlers
touch bot/handlers/__init__.py
```

## Basic configuration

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

Set the token as an environment variable:

```bash
export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
```

Keep the token out of your source code and version control.

!!! warning "`TM_WEBHOOK_URL` is not your webhook"
    Despite its name, it is the base URL of the **Bot API server** that the
    client sends requests to. Do not add a trailing slash.

    - Official API: `https://api.telegram.org`
    - Local Bot API server: `http://localhost:8081`

    Your own webhook address is registered separately, see [Webhook](webhook.md).

If you switch between servers per environment, read this value from the
environment too:

```python
TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": os.getenv("TELEGRAM_API_URL", "https://api.telegram.org"),
}
```

## Settings reference

| Key | Required | Default | Description |
|---|---|---|---|
| `BOT_TOKEN` | Yes | n/a | Token from @BotFather |
| `TM_WEBHOOK_URL` | Yes | n/a | Bot API server base URL |
| `PROXY_SOCKS` | No | `""` | SOCKS5 proxy as `host:port` |
| `QUERY_LOGGER` | No | `False` | `True`, `False` or a dictionary of [options](query-logger.md) |

A missing required key raises `ImproperlyConfigured` and names the key.

## SOCKS proxy

```python
TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",
    "PROXY_SOCKS": "127.0.0.1:1080",
}
```

This requires `requests[socks]`, see
[Installation](installation.md#optional-socks-proxy-support). DNS names are
resolved through the proxy (`socks5h`).

## Create the client

```python
# bot/client.py
from django_telegram import Telegram

bot = Telegram()
```

Import this shared instance wherever you call the Bot API.

You can also pass a token explicitly, for example in tests:

```python
bot = Telegram(token="123456:ABC-DEF")
```

!!! warning "`Telegram` is a singleton"
    Every call returns the same object and initializes it again. So
    `Telegram(token=...)` changes the token used by **all** existing
    references. Running several bots in one process is not supported.

## Next step

[Add the webhook view](webhook.md).
