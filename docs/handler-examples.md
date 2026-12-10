# Handler examples

Practical examples for each handler type. Each one can be adapted to your own
project.

## Project structure

```text
bot/
├── apps.py
├── client.py
└── handlers/
    ├── __init__.py
    ├── command_handlers.py
    ├── message_handlers.py
    ├── callback_query_handlers.py
    └── inline_query_handlers.py
```

All examples use the shared client from
[`bot/client.py`](configuration.md#create-the-client).

## Registering handler modules

Add every new module to `ready()`:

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
        )
```

!!! note
    `command_handlers.py` below **replaces** the one from
    [Quick start](quickstart.md). If you keep both classes, both run.

---

## 1. Commands, arguments and reply keyboards

Use `CommandHandler` to process commands such as `/start`, `/help` and `/products`.

The dispatcher sends every command to your command handlers. You can inspect the command and its arguments inside `handle()`.

```python
# bot/handlers/command_handlers.py

from html import escape

from django_telegram import CommandHandler, Update
from django_telegram.telegram_models import (
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from bot.client import bot


class Commands(CommandHandler):

    def handle(self, update: Update):
        message = update.message
        chat_id = message.chat.id

        command, *args = message.text.split()
        command = command.split("@")[0]

        if command == "/start":
            bot.send_message(
                chat_id=chat_id,
                text="Hello! Welcome to our bot.",
            )

        elif command == "/greet":
            name = args[0] if args else "stranger"

            bot.send_message(
                chat_id=chat_id,
                text=f"Hello, {escape(name)}!",
            )

        elif command == "/products":
            bot.send_message(
                chat_id=chat_id,
                text="Choose a product:",
                reply_markup=ReplyKeyboardMarkup(
                    keyboard=[
                        [
                            KeyboardButton(text="Product 1"),
                            KeyboardButton(text="Product 2"),
                        ],
                        [
                            KeyboardButton(text="Product 3"),
                            KeyboardButton(text="Product 4"),
                        ],
                    ],
                    resize_keyboard=True,
                ),
            )

        else:
            bot.send_message(
                chat_id=chat_id,
                text="Unknown command.",
            )
```

### Understanding the example

- `message.text.split()` separates the command from its arguments.
- `command.split("@")[0]` handles commands addressed to a specific bot, such as `/start@my_bot`.
- `ReplyKeyboardMarkup` displays a custom keyboard below the message input.
- `escape()` prevents user-provided text from being interpreted as HTML.

For example, sending:

```text
/greet Reza
```

Produces:

```text
Hello, Reza!
```

---

## 2. Messages, media and inline keyboards

Use `MessageHandler` to process messages that are not commands.

It can receive regular text messages as well as media such as photos and documents.

```python
# bot/handlers/message_handlers.py

from html import escape

from django_telegram import MessageHandler, Update
from django_telegram.telegram_models import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from bot.client import bot


class Messages(MessageHandler):

    def handle(self, update: Update):
        message = update.message
        chat_id = message.chat.id

        if message.photo:
            # The last item contains the largest available photo size.
            photo = message.photo[-1]

            bot.send_message(
                chat_id=chat_id,
                text=f"Photo received: {photo.file_id}",
            )

        elif message.document:
            file_name = escape(
                message.document.file_name or "unnamed"
            )

            bot.send_message(
                chat_id=chat_id,
                text=f"File received: {file_name}",
            )

        elif message.text == "Product 1":
            bot.send_message(
                chat_id=chat_id,
                text="Product 1",
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="Details",
                                callback_data="details:1",
                            ),
                            InlineKeyboardButton(
                                text="Buy",
                                callback_data="buy:1",
                            ),
                        ],
                        [
                            InlineKeyboardButton(
                                text="Website",
                                url="https://example.com",
                            ),
                        ],
                    ],
                ),
            )

        elif message.text:
            bot.send_message(
                chat_id=chat_id,
                text=f"You said: {escape(message.text)}",
            )
```

### Understanding the example

- `MessageHandler` receives non-command messages.
- `message.photo` contains available photo sizes.
- `message.document` contains document information.
- `InlineKeyboardMarkup` attaches inline buttons to a message.
- `callback_data` identifies which action the user selected.
- `url` creates a button that opens an external website.

!!! note
    Reply keyboard buttons send regular text messages to your bot. Inline keyboard buttons with `callback_data` generate callback queries instead.

---

## 3. Callback queries

When a user presses an inline keyboard button containing `callback_data`, Telegram sends a callback query.

Use `CallbackQueryHandler` to process these interactions.

```python
# bot/handlers/callback_query_handlers.py

from django_telegram import CallbackQueryHandler, Update

from bot.client import bot


class Callbacks(CallbackQueryHandler):

    def handle(self, update: Update):
        query = update.callback_query

        action, _, product_id = (query.data or "").partition(":")

        if action == "details":
            bot.answer_callback_query(
                callback_query_id=query.id,
                text=f"Details of product {product_id}",
                show_alert=True,
            )

        elif action == "buy":
            bot.answer_callback_query(
                callback_query_id=query.id,
                text="Added to cart",
            )

            if query.message:
                bot.edit_message_text(
                    chat_id=query.message.chat.id,
                    message_id=query.message.message_id,
                    text=f"Product {product_id} is in your cart.",
                )

        else:
            bot.answer_callback_query(
                callback_query_id=query.id,
            )
```

### Understanding the example

The following callback data:

```text
details:1
```

Is split into:

- `action`: `details`
- `product_id`: `1`

This allows you to handle multiple actions using a single callback handler.

### Answering callback queries

Every callback query should be answered using `answer_callback_query()`.

This tells Telegram that the interaction has been processed and stops the loading animation on the button.

You can display a notification or an alert using `show_alert`:

```python
bot.answer_callback_query(
    callback_query_id=query.id,
    text="Operation completed!",
    show_alert=True,
)
```

- `show_alert=False`: Displays a small notification.
- `show_alert=True`: Displays a popup alert.

!!! warning
    Telegram limits `callback_data` to 64 bytes. Keep callback values short and avoid storing large amounts of data inside them.

    Also, `query.message` may be `None` for buttons attached to inline messages. Check it before accessing its attributes.

---

## 4. Inline queries

Inline queries allow users to interact with your bot directly from any Telegram chat without opening a private conversation.

First, enable inline mode using `/setinline` in [@BotFather](https://t.me/BotFather).

Then create an inline query handler:

```python
# bot/handlers/inline_query_handlers.py

from django_telegram import InlineQueryHandler, Update
from django_telegram.telegram_models import (
    InlineQueryResultArticle,
    InputTextMessageContent,
)

from bot.client import bot


class InlineQueries(InlineQueryHandler):

    def handle(self, update: Update):
        query = update.inline_query
        text = query.query or "Hello"

        bot.answer_inline_query(
            inline_query_id=query.id,
            results=[
                InlineQueryResultArticle(
                    id="1",
                    title=f"Send: {text}",
                    input_message_content=InputTextMessageContent(
                        message_text=text,
                    ),
                ),
            ],
        )
```

### How it works

After enabling inline mode, users can type:

```text
@your_bot Hello world
```

Your bot receives an inline query containing the user's search text.

The handler responds with an article result that users can select and send to the current chat.

---

## Summary

The following table shows which handler to use for each interaction:

| User action | Handler | Example |
|---|---|---|
| Sends `/start` | `CommandHandler` | Command processing |
| Sends a text message | `MessageHandler` | Text responses |
| Sends a photo or document | `MessageHandler` | Media processing |
| Presses an inline button | `CallbackQueryHandler` | Button interactions |
| Uses inline mode | `InlineQueryHandler` | Inline results |
| Picks an inline result | `ChosenInlineResultHandler` | Usage tracking |
| Edits a message | `EditedMessageHandler` | Syncing edits |
| Posts in a channel | `ChannelPostHandler` | Channel automation |
| Confirms a payment | `PreCheckoutQueryHandler` | [Payments](payments.md) |

## Chosen inline results

To learn which result a user picked, first enable `/setinlinefeedback` in
[@BotFather](https://t.me/BotFather). Then add the module to `ready()`.

```python
# bot/handlers/chosen_inline_result_handlers.py
import logging

from django_telegram import ChosenInlineResultHandler, Update

logger = logging.getLogger(__name__)


class ChosenResults(ChosenInlineResultHandler):

    def handle(self, update: Update):
        chosen = update.chosen_inline_result
        logger.info("Result %s chosen for query %r", chosen.result_id, chosen.query)
```

## Other update types

Every other type works the same way: inherit from its base class, read the field
with the same name, and import the module in `ready()`. See the
[routing table](dispatching.md#routing-table).

```python
# bot/handlers/chat_member_handlers.py
import logging

from django_telegram import MyChatMemberHandler, Update

logger = logging.getLogger(__name__)


class BotMembership(MyChatMemberHandler):

    def handle(self, update: Update):
        change = update.my_chat_member
        logger.info("Bot is now %s in chat %s", change.new_chat_member.status, change.chat.id)
```

## Edited messages

Runs when a user edits a message the bot can see. Add the module to `ready()`.

```python
# bot/handlers/edited_message_handlers.py
import logging

from django_telegram import EditedMessageHandler, Update

logger = logging.getLogger(__name__)


class EditedMessages(EditedMessageHandler):

    def handle(self, update: Update):
        message = update.edited_message
        logger.info("Message %s in chat %s was edited", message.message_id, message.chat.id)
```

## Channel posts

Runs for new posts in channels where the bot is an administrator. Add the module
to `ready()`.

```python
# bot/handlers/channel_post_handlers.py
import logging

from django_telegram import ChannelPostHandler, Update

logger = logging.getLogger(__name__)


class ChannelPosts(ChannelPostHandler):

    def handle(self, update: Update):
        post = update.channel_post
        logger.info("New post %s in %s", post.message_id, post.chat.title)
```

See [Dispatching](dispatching.md) for discovery and execution order.
