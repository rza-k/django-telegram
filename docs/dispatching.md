# How Dispatching Works

The dispatcher is responsible for routing incoming Telegram updates to the
appropriate handler classes.

Instead of checking every update type manually in your webhook view, you can
define separate handler classes for commands, messages, callback queries, and
inline queries. The dispatcher identifies the update type and executes the
matching handlers automatically.

## Basic usage

The dispatcher accepts an `Update` object, a Python dictionary, or a JSON
string or `bytes` value.

```python
from django_telegram import Dispatcher

Dispatcher(request.body).dispatch()
```

You can also create an `Update` instance manually:

```python
from django_telegram import Dispatcher, Update

update = Update.model_validate(data)

Dispatcher(update).dispatch()
```

## Handler types

Each handler inherits from a specific base class. The dispatcher determines
which handler classes to execute based on the incoming update type.

| Incoming update | Base class | Description |
|---|---|---|
| Message starting with `/` | `CommandHandler` | Commands such as `/start` and `/help`. |
| Other messages | `MessageHandler` | Text messages, photos, documents, voice messages, and other message types. |
| Callback query | `CallbackQueryHandler` | Inline keyboard button presses. |
| Inline query | `InlineQueryHandler` | Queries sent through inline mode. |
| Chosen inline result | `ChosenInlineResultHandler` | Results selected by users in inline mode. |

Updates that do not match these categories, such as `edited_message`,
`channel_post`, and `pre_checkout_query`, are ignored by the dispatcher.

!!! important
    `pre_checkout_query` is not dispatched. Telegram requires these queries
    to be answered within 10 seconds, so they must be handled separately.
    See the [Payments](payments.md) guide.

## How handlers are selected

The dispatcher selects handlers by update type. It does not match individual
command names or inspect message contents to choose a specific handler.

For example, every message whose text starts with `/` is passed to the
discovered `CommandHandler` subclasses. You are responsible for checking the
command inside the `handle()` method:

```python
from django_telegram import CommandHandler, Update


class Commands(CommandHandler):

    def handle(self, update: Update):
        text = update.message.text

        if text.startswith("/start"):
            print("Start command")

        elif text.startswith("/help"):
            print("Help command")
```

Similarly, regular messages are passed to `MessageHandler` subclasses. You
can inspect the message content inside `handle()` and decide how to respond.

## Handler discovery

The dispatcher discovers handler classes by inspecting the direct subclasses
of its supported base handler classes.

A handler class must be imported before the dispatcher can discover it.
Defining a class in a Python file does not automatically make that class
available to the dispatcher.

For example:

```python
from django_telegram import CommandHandler, Update


class Commands(CommandHandler):

    def handle(self, update: Update):
        print("Command received")
```

The recommended approach is to import every module containing handlers from
your Django application's `AppConfig.ready()` method:

```python
# bot/apps.py

from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"

    def ready(self):
        from .handlers import (
            command_handlers,
            message_handlers,
            callback_query_handlers,
        )  # noqa: F401
```

This ensures that the handler modules are imported when Django initializes
the application.

!!! warning
    If a handler module is not imported, its classes will not be discovered.
    The dispatcher does not raise an error for missing handler modules, so
    updates that should have been handled by those classes may be ignored.

## Execution order

The dispatcher follows these rules when executing handlers:

1. All matching direct subclasses of the relevant base handler class are
   executed.
2. Matching handlers run in the order their classes were defined.
3. Only direct subclasses are discovered. Subclasses inherited through
   another handler class are not automatically discovered.
4. A new handler instance is created for every update.
5. If a handler raises an exception, subsequent handlers for that update
   will not run.

### Direct subclasses only

Consider the following example:

```python
from django_telegram import CommandHandler


class BaseCommands(CommandHandler):
    pass


class StartCommand(BaseCommands):
    pass
```

`BaseCommands` is a direct subclass of `CommandHandler`, but `StartCommand`
is not.

Therefore, the dispatcher discovers `BaseCommands`, not `StartCommand`.

If you want multiple handler classes to be discovered independently, inherit
each one directly from the appropriate handler base class.

## Handler instances and state

The dispatcher creates a new handler instance for each incoming update.
Instance attributes are therefore not persistent between updates.

Avoid using `self` to store user sessions or other long-lived state:

```python
class Commands(CommandHandler):

    def handle(self, update):
        self.counter = getattr(self, "counter", 0) + 1
```

The counter will not persist across updates because each update gets a new
handler instance.

Use Django's database, cache, or another persistent storage mechanism for
user state.

## Synchronous execution

Handlers execute synchronously inside the process that calls `dispatch()`.

The dispatcher runs the matching handlers one after another and waits for each
handler to finish before continuing. If a handler performs slow operations,
such as downloading large files or calling external APIs, processing the
update may take longer.

When dispatching directly inside a Django webhook view, this work also keeps
the webhook request open. For bots that receive a high volume of updates, or
when handlers perform time-consuming work, you can enqueue updates and call
the dispatcher from a background worker such as Celery.

See [Background Processing](background-processing.md) for an example.

## Summary

The dispatching process can be summarized as follows:

1. Telegram sends an update to your webhook.
2. Your webhook passes the request body to `Dispatcher`.
3. The dispatcher identifies the update type.
4. The dispatcher finds the matching, imported handler classes.
5. A new instance of each matching handler is created.
6. Each handler's `handle()` method is executed.

For practical implementations, see [Handler Examples](handlers.md).
