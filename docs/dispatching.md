# Dispatching

The dispatcher routes each incoming update to your handler classes, so you do
not check update types in your view.

```python
from django_telegram import Dispatcher

Dispatcher(request.body).dispatch()
```

It accepts an `Update`, a `dict`, or a JSON `str` / `bytes`:

```python
from django_telegram import Dispatcher, Update

update = Update.model_validate(data)
Dispatcher(update).dispatch()
```

Data that is not a valid update raises a Pydantic `ValidationError`.

## Routing table

Every update type of the package's `Update` model has its own base class. All of
them are imported from `django_telegram`.

### New messages

| Incoming update | Base class |
|---|---|
| `message` whose text starts with `/` | `CommandHandler` |
| Any other `message` (text, photo, document, voice, ...) | `MessageHandler` |

### Edited messages and channel posts

| Update field | Base class | When |
|---|---|---|
| `edited_message` | `EditedMessageHandler` | A message was edited |
| `channel_post` | `ChannelPostHandler` | New channel post |
| `edited_channel_post` | `EditedChannelPostHandler` | A channel post was edited |
| `guest_message` | `GuestMessageHandler` | New guest message |
| `stopped_message_generation` | `StoppedMessageGenerationHandler` | Message generation was stopped |

### Buttons, inline mode and widgets

| Update field | Base class | When |
|---|---|---|
| `callback_query` | `CallbackQueryHandler` | Inline button pressed |
| `inline_query` | `InlineQueryHandler` | Inline query |
| `chosen_inline_result` | `ChosenInlineResultHandler` | Inline result picked |
| `widget_query` | `WidgetQueryHandler` | Widget query |
| `shared_widget_query` | `SharedWidgetQueryHandler` | Shared widget query |

### Payments

| Update field | Base class | When |
|---|---|---|
| `shipping_query` | `ShippingQueryHandler` | Shipping options requested |
| `pre_checkout_query` | `PreCheckoutQueryHandler` | Checkout confirmation |
| `purchased_paid_media` | `PurchasedPaidMediaHandler` | Paid media purchased |
| `subscription` | `SubscriptionHandler` | Bot subscription changed |

### Business accounts

| Update field | Base class | When |
|---|---|---|
| `business_connection` | `BusinessConnectionHandler` | Business connection changed |
| `business_message` | `BusinessMessageHandler` | New business message |
| `edited_business_message` | `EditedBusinessMessageHandler` | A business message was edited |
| `deleted_business_messages` | `DeletedBusinessMessagesHandler` | Business messages deleted |

### Chats, members and reactions

| Update field | Base class | When |
|---|---|---|
| `my_chat_member` | `MyChatMemberHandler` | The bot's own member status changed |
| `chat_member` | `ChatMemberHandler` | A member's status changed |
| `chat_join_request` | `ChatJoinRequestHandler` | Request to join a chat |
| `chat_boost` | `ChatBoostHandler` | Chat boost added or changed |
| `removed_chat_boost` | `RemovedChatBoostHandler` | Chat boost removed |
| `message_reaction` | `MessageReactionHandler` | A user changed a reaction |
| `message_reaction_count` | `MessageReactionCountHandler` | Anonymous reaction counts changed |

### Polls and managed bots

| Update field | Base class | When |
|---|---|---|
| `poll` | `PollHandler` | Poll state changed |
| `poll_answer` | `PollAnswerHandler` | A user changed a poll answer |
| `managed_bot` | `ManagedBotHandler` | Managed bot update |

The update object is available under the field's name, for example
`update.poll_answer` in a `PollAnswerHandler`.

A photo whose **caption** starts with `/` is not a command: only `message.text`
is checked. Edited messages, channel posts and business messages that start with
`/` are not commands either: they go to their own handlers.

If you have no class for an update type, nothing runs for it.

## Updates Telegram does not send by default

Telegram only delivers `chat_member`, `message_reaction` and
`message_reaction_count` if you ask for them in `allowed_updates`, see
[Webhook](webhook.md#choose-which-updates-you-receive).

## Rules

- **No command matching.** Every command reaches your `CommandHandler`, and you
  branch inside `handle()`.
- **All direct subclasses run**, in the order they were defined (across
  modules, the import order). One class per base class is the simplest setup.
- **Only direct subclasses are found**, see below.
- **A new instance per update.** Keep user state in the database or cache, not
  on `self`.
- **An exception stops the chain.** Handlers after the failing one do not run.
- **Synchronous.** Handlers run one after another in the process that calls
  `dispatch()`: the web process, or the worker with Celery.

## Handler discovery

Defining a class in a file is not enough: the module must be imported. Do that
in `AppConfig.ready()`:

```python
# bot/apps.py
from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"

    def ready(self):
        from .handlers import (  # noqa: F401
            callback_query_handlers,
            command_handlers,
            inline_query_handlers,
            message_handlers,
            # channel_post_handlers, edited_message_handlers, ...
        )
```

Import only the modules you have created.

## Direct subclasses only

```python
from django_telegram import CommandHandler


class BaseCommands(CommandHandler):
    pass


class StartCommand(BaseCommands):
    def handle(self, update):
        ...
```

The dispatcher finds `BaseCommands`, not `StartCommand`. Here `BaseCommands`
has no `handle()`, so every command raises `NotImplementedError`. Inherit each
handler directly from a package base class.

## State

This counter is always `1`, because each update gets a new instance:

```python
class Commands(CommandHandler):

    def handle(self, update):
        self.counter = getattr(self, "counter", 0) + 1
```

## Next step

[Handler examples](handler-examples.md).
