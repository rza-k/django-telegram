# Using the client

The client works anywhere in your project: handlers, views, management
commands, tasks or signals. Method names are the Bot API names in snake case
(`sendMessage` becomes `send_message`). See [Client methods](methods.md) for
the list.

```python
from bot.client import bot

me = bot.get_me()
print(me.username)
```

`Telegram` is a singleton, see
[Create the client](configuration.md#create-the-client).

## Formatting and link previews

`send_message` uses these defaults:

- `parse_mode="html"`. Escape user input with `html.escape()`, or pass
  `parse_mode=None` for plain text.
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

Captions of media methods also default to HTML.

## Keyboards and other types

Telegram types live in `django_telegram.telegram_models`:

```python
from django_telegram.telegram_models import InlineKeyboardButton, InlineKeyboardMarkup
```

See [Handler examples](handler-examples.md) for reply and inline keyboards.

## Sending files

A file argument accepts:

| Value | Meaning |
|---|---|
| `str` | A `file_id` or an HTTP URL (**not** a local path) |
| `bytes` | Uploaded content |
| a file opened with `open(path, "rb")` | Uploaded content |

Other file-like objects, such as `io.BytesIO` or Django's `UploadedFile`, are
not accepted. Pass `.read()` and a `file_name` instead.

```python
from bot.client import bot

with open("report.pdf", "rb") as file:
    bot.send_document(chat_id=123456, document=file, caption="Monthly report")

bot.send_document(chat_id=123456, document=b"hello", file_name="hello.txt")
bot.send_photo(chat_id=123456, photo="https://example.com/cat.jpg")
```

## Downloading files

```python
import requests
from django.conf import settings

from bot.client import bot


def download(file_id: str) -> bytes:
    file = bot.get_file(file_id)
    url = (
        f"{settings.TELEGRAM['TM_WEBHOOK_URL']}"
        f"/file/bot{settings.TELEGRAM['BOT_TOKEN']}/{file.file_path}"
    )
    response = requests.get(url, proxies=bot.proxy, timeout=60)
    response.raise_for_status()
    return response.content
```

!!! warning
    The URL and any error raised by `requests` contain your token, so do not
    log them.

## Bot commands

Set the command menu once, for example from a management command:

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
