# django-telegram
 
A typed Telegram Bot API client for Django.
 
`django-telegram` gives you every Telegram Bot API method as a plain Python method, and every Telegram type as a [Pydantic](https://docs.pydantic.dev/) model. You call a method and get a typed object back instead of a raw dictionary.
 
## Features
 
- **All Bot API methods in one place.** Sending a message, answering a callback query, setting a webhook and the rest of the API are methods on a single `Telegram` client.
- **All Telegram types included.** Updates, messages, users, chats, keyboards and every other object defined by Telegram are Pydantic models, so you get validation and editor autocompletion.
- **Responses are objects.** Access `message.chat.id` or `update.callback_query.data` directly instead of digging through nested dictionaries.
- **Built for Django.** Configuration is read from your Django settings, and the library fits into your own views and URLs.
- **Synchronous.** No event loop or async runtime required.
 
## A taste of it
 
```python
from django_telegram import Telegram
 
bot = Telegram()
bot.send_message(chat_id=123456789, text="Hello from Django!")
```
 
## Requirements
 
- Python 3.13 or newer
- Django
 
## Where to go next
 
1. [Install the package](installation.md)
2. [Configure your bot token](configuration.md)
3. [Build your first bot](quickstart.md)
4. [Understand how dispatching works](dispatching.md)
<!-- 5. [Explore handler examples](handler-examples.md) -->
6. [Learn how handlers work](handlers.md)
 