
# Installation

The package is published on PyPI as `django-telegram-bot-api`.

## Install

Install the latest version using pip:

```bash
pip install django-telegram-bot-api
```

Or, if you use [uv](https://docs.astral.sh/uv/):

```bash
uv add django-telegram-bot-api
```

## Upgrade

To upgrade the package to the latest available version, run:

**Using pip:**

```bash
pip install --upgrade django-telegram-bot-api
```

**Using uv:**

```bash
uv add django-telegram-bot-api --upgrade
```

!!! note
    The package import name is `django_telegram`, not `django_telegram_bot_api`:

    ```python
    from django_telegram import Telegram
    ```

## Requirements

- Python 3.13 or newer

!!! tip
    The webhook example in the [Quick Start](quickstart.md) uses Django REST framework (`rest_framework`).
    Install it if you want to follow the example as written, or use the plain Django view shown there.

## Next step

[Configure your bot](configuration.md).
