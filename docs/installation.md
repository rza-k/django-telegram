# Installation

The package is published on PyPI as `django-telegram-bot-api`.

## Requirements

- Python 3.13 or newer
- Django 6.1.2 or newer

`django`, `djangorestframework`, `pydantic`, `requests` and `rich` are
installed as dependencies.

## Install

=== "pip"

    ```bash
    pip install django-telegram-bot-api
    ```

=== "uv"

    ```bash
    uv add django-telegram-bot-api
    ```

## Upgrade

=== "pip"

    ```bash
    pip install --upgrade django-telegram-bot-api
    ```

=== "uv"

    ```bash
    uv add django-telegram-bot-api --upgrade
    ```

## Import name

The import name is `django_telegram`, **not** `django_telegram_bot_api`:

```python
from django_telegram import Telegram
```

You do **not** need to add `django_telegram` to `INSTALLED_APPS`.

## Optional: SOCKS proxy support

Only if you want to send requests through a SOCKS proxy, also install the
SOCKS extra of `requests`:

=== "pip"

    ```bash
    pip install "requests[socks]"
    ```

=== "uv"

    ```bash
    uv add "requests[socks]"
    ```

## Next step

[Configure your bot](configuration.md).
