# Known limitations

- No `set_webhook`, `delete_webhook`, `get_webhook_info` or `get_updates`
  methods. Long polling is not supported.
- `send_media_group` raises a validation error when parsing Telegram's list
  response, even though the album has been sent. It also cannot upload new
  files.
- `Telegram` is a singleton, so one bot per process.
- Update types that Telegram adds after this version of the package are not
  dispatched until the `Update` model includes them.
- `TelegramAPIError` has no `retry_after`.
