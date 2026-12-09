
# Configuration

The package uses a `TELEGRAM` dictionary in your Django settings to configure the Telegram Bot API client.

You do **not** need to add `django_telegram` to `INSTALLED_APPS`.

## Basic configuration

Add the following settings to your `settings.py`:

```python
# settings.py

TELEGRAM = {
    "BOT_TOKEN": "your-telegram-bot-token",
    "TM_WEBHOOK_URL": "https://api.telegram.org",
}
```

Get your bot token from [@BotFather](https://t.me/BotFather).

## Settings reference

All configuration options must be defined inside the `TELEGRAM` dictionary.

| Key | Required | Default | Description |
|---|---|---|---|
| `BOT_TOKEN` | Yes | n/a | Your bot token obtained from [@BotFather](https://t.me/BotFather). |
| `TM_WEBHOOK_URL` | Yes | n/a | Base URL of the Telegram Bot API server. Supports the official API or a self-hosted Bot API server. |
| `PROXY_SOCKS` | No | `""` | SOCKS5 proxy address in `host:port` format, e.g. `127.0.0.1:1080`. |
| `QUERY_LOGGER` | No | `False` | Enables database query logging. Accepts a boolean or a dictionary of configuration options. |

!!! warning
    Despite its name, `TM_WEBHOOK_URL` is **not** the URL of your application's webhook.

    It specifies the base URL of the Telegram Bot API server that the client sends requests to.

    - Official Telegram API: `https://api.telegram.org`
    - Local Bot API server: `http://localhost:8081`

    Do not include a trailing slash in the URL.

If a required setting is missing, Django raises `ImproperlyConfigured` with a message identifying the missing key.

## Environment variables

For security, avoid hard-coding your bot token in your source code.

Instead, read sensitive values from environment variables:

```python
# settings.py

import os

TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": os.getenv(
        "TELEGRAM_API_URL",
        "https://api.telegram.org",
    ),
}
```

Define the environment variables in your deployment environment:

```bash
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
TELEGRAM_API_URL=https://api.telegram.org
```

## SOCKS proxy

If you need to route outgoing Telegram API requests through a SOCKS5 proxy, configure `PROXY_SOCKS`:

```python
TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",
    "PROXY_SOCKS": "127.0.0.1:1080",
}
```

The SOCKS support requires the optional SOCKS dependencies of `requests`.

Install them using:

```bash
pip install "requests[socks]"
```

!!! note
    `PROXY_SOCKS` accepts the proxy address in `host:port` format.

## Query logger

The package includes an optional query logger that helps identify database performance issues, including:

- N+1 query patterns.
- Duplicate database queries.
- Slow queries.
- Query execution locations in your project.

To enable it, set `QUERY_LOGGER` to `True`:

```python
TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",
    "QUERY_LOGGER": True,
}
```

You can also pass a dictionary to customize its behavior:

```python
TELEGRAM = {
    "BOT_TOKEN": os.environ["TELEGRAM_BOT_TOKEN"],
    "TM_WEBHOOK_URL": "https://api.telegram.org",
    "QUERY_LOGGER": {
        "ENABLED": True,
        "SIMILAR_THRESHOLD": 2,
        "SLOW_MS": 100,
        "MAX_STACK": 3,
        "MAX_ROWS": 10,
        "FULL_SQL": False,
        "IGNORE": ("django_session",),
    },
}
```

For a complete explanation of the available options and how to inspect queries, see the Query Logger documentation.

## Creating the client

Once your settings are configured, you can initialize the Telegram client without passing any arguments:

```python
from django_telegram import Telegram

bot = Telegram()
```

The client automatically reads `BOT_TOKEN`, `TM_WEBHOOK_URL`, and other configuration options from your Django settings.

You can also provide a token explicitly:

```python
bot = Telegram(token="123456:ABC-DEF")
```

This can be useful in tests or when you need to override the configured token.

!!! note
    `Telegram` uses a singleton instance. Initializing it again reconfigures the same shared client, so running multiple bots simultaneously in the same process is not supported.

## Next step

[Quick Start](quickstart.md)
