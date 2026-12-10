# Error handling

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

| Attribute | Meaning |
|---|---|
| `method` | Bot API method name |
| `error_code` | Telegram's error code, or `0` when the request itself failed |
| `description` | Telegram's description, or the network error text |

`TelegramAPIError` is a subclass of `TelegramError`, also in
`django_telegram.exceptions`.

!!! warning "Your token can appear in errors"
    For network errors, `description` can contain the request URL, **including
    your bot token**. Filter it before sending logs to a third-party service.

## Rate limits

The exception does not expose Telegram's `retry_after` value. On error `429`,
retry later with a backoff.

## Errors raised before the request

Some arguments are checked locally and raise `ValueError` or `TypeError`, for
example an unsupported file type, or `ok=False` without `error_message` in
`answer_pre_checkout_query`.

## Errors in handlers

An exception in a handler leaves `dispatch()` and the remaining handlers do not
run. In the [direct view](webhook.md#option-a-dispatch-in-the-view), catch and
log it and still answer 200. With Celery, it appears in the worker logs.
