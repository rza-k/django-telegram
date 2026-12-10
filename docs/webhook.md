# Webhook

Telegram delivers updates by sending a `POST` request to a URL in your
project. This page covers the view, the URL and the registration.

## Why you write the view yourself

The package intentionally does not create views or URL routes. Your project
owns the HTTP endpoint and decides what happens when an update arrives.

Projects have different needs: one bot processes updates directly, another
uses a task queue, another needs custom authentication, logging, rate limiting
or validation first. Keeping the view and the call to `Dispatcher` in your
project lets you shape that flow.

There are two common ways to process updates:

| | Option A: in the view | Option B: Celery |
|---|---|---|
| Handlers run in | the web process | a Celery worker |
| Extra services | none | Celery and a broker |
| Good for | normal volume, fast handlers | high volume or slow handlers |

Start with option A. You can switch later without changing your handlers.

## Option A: dispatch in the view

```python
# bot/views.py
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_telegram import Dispatcher

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def webhook(request):
    try:
        Dispatcher(request.body).dispatch()
    except Exception:
        logger.exception("Error while processing Telegram update")

    # Answer 200 even after an error, otherwise Telegram resends the update.
    return HttpResponse()
```

The flow:

1. Telegram sends an update to your webhook URL.
2. `Dispatcher` parses it and picks the matching handler base class.
3. Your handlers run in the same process as the view.
4. Django returns the response.

`Dispatcher` accepts an `Update`, a `dict`, or a JSON `str` / `bytes`, so you
can pass `request.body` as it is. With Django REST framework, call
`Dispatcher(request.data).dispatch()` from an `APIView`.

!!! note
    The request stays open while handlers run. If they are slow (external APIs,
    media processing, heavy queries), Telegram may resend the update. Use
    option B in that case.

## Option B: queue updates with Celery

The view only puts the update in a queue and answers. A worker calls
`Dispatcher` outside the web request.

The package does not require, install or configure Celery. Set up Celery and a
broker such as Redis in your project first. Any other task queue works too.

```python
# bot/tasks.py
from celery import shared_task
from django_telegram import Dispatcher


@shared_task
def process_update(body: str):
    Dispatcher(body).dispatch()
```

```python
# bot/views.py
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .tasks import process_update


@csrf_exempt
@require_POST
def webhook(request):
    process_update.delay(request.body.decode())
    return HttpResponse()
```

Run a worker next to your web server (replace `config` with your project name):

```bash
celery -A config worker -l info
```

Restart the worker after you change handler code.

### Things to keep in mind

- **Failed enqueue.** Do not catch the error and answer 200. Let the request
  fail so Telegram retries.
- **Order.** With several workers, updates may finish out of order. If you need
  per-chat ordering, set up task routing or queue partitioning.
- **Duplicates.** A queue does not prevent them, see below.
- **Payments.** `pre_checkout_query` must be answered within 10 seconds, so
  dispatch it in the view, see [Payments](payments.md#with-celery).

### Optional: skip duplicate updates

Telegram may occasionally send the same update twice, for example when your
response does not reach it. The bot works without this check, but such an
update is then processed twice.

Remember each `update_id` in the cache. `cache.add()` stores a key only if it
does not exist yet. Use a shared cache such as Redis: a local-memory cache is
not shared between processes.

```python
# bot/views.py
import json

from django.core.cache import cache
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .tasks import process_update


@csrf_exempt
@require_POST
def webhook(request):
    body = request.body.decode()
    key = f"telegram:update:{json.loads(body)['update_id']}"

    if cache.add(key, 1, timeout=3600):
        try:
            process_update.delay(body)
        except Exception:
            cache.delete(key)  # let Telegram deliver it again
            raise

    return HttpResponse()
```

## Add the URL

```python
# bot/urls.py
from django.urls import path

from .views import webhook

urlpatterns = [
    path("webhook/", webhook, name="telegram-webhook"),
]
```

```python
# config/urls.py
from django.urls import include, path

urlpatterns = [
    path("bot/", include("bot.urls")),
]
```

Your endpoint is now `https://your-domain.com/bot/webhook/`.

## Register the webhook with Telegram

The client has no `set_webhook` method yet, so call the Bot API directly:

```bash
curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/"
```

Check the status at any time:

```bash
curl "https://api.telegram.org/bot<BOT_TOKEN>/getWebhookInfo"
```

The official Bot API requires a public HTTPS address. For local development use
a tunnel such as [ngrok](https://ngrok.com/) or
[Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/),
and add its hostname to `ALLOWED_HOSTS`.

## Choose which updates you receive

By default Telegram sends every update type **except** `chat_member`,
`message_reaction` and `message_reaction_count`. To receive those, pass
`allowed_updates` with **every** type you want, because the list replaces the
default:

```bash
curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/" \
  -d 'allowed_updates=["message","callback_query","chat_member","message_reaction"]'
```

If you use a secret token, send `secret_token` in the same request.

## Optional: webhook secret token

The bot works without it. With it, your view rejects requests that do not carry
your secret, so someone who knows the URL cannot send fake updates.

Add your own setting:

```python
# config/settings.py
TELEGRAM_WEBHOOK_SECRET = os.environ["TELEGRAM_WEBHOOK_SECRET"]
```

Check the header at the top of the view:

=== "Option A: in the view"

    ```python
    # bot/views.py
    import logging

    from django.conf import settings
    from django.http import HttpResponse, HttpResponseForbidden
    from django.utils.crypto import constant_time_compare
    from django.views.decorators.csrf import csrf_exempt
    from django.views.decorators.http import require_POST
    from django_telegram import Dispatcher

    logger = logging.getLogger(__name__)


    @csrf_exempt
    @require_POST
    def webhook(request):
        secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not constant_time_compare(secret, settings.TELEGRAM_WEBHOOK_SECRET):
            return HttpResponseForbidden()

        try:
            Dispatcher(request.body).dispatch()
        except Exception:
            logger.exception("Error while processing Telegram update")

        return HttpResponse()
    ```

=== "Option B: Celery"

    ```python
    # bot/views.py
    from django.conf import settings
    from django.http import HttpResponse, HttpResponseForbidden
    from django.utils.crypto import constant_time_compare
    from django.views.decorators.csrf import csrf_exempt
    from django.views.decorators.http import require_POST

    from .tasks import process_update


    @csrf_exempt
    @require_POST
    def webhook(request):
        secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not constant_time_compare(secret, settings.TELEGRAM_WEBHOOK_SECRET):
            return HttpResponseForbidden()

        process_update.delay(request.body.decode())
        return HttpResponse()
    ```

Send the same value when you register the webhook:

```bash
curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
  -d "url=https://your-domain.com/bot/webhook/" \
  -d "secret_token=<YOUR_SECRET>"
```

The secret may contain `A-Z`, `a-z`, `0-9`, `_` and `-` (1 to 256 characters).

## Next step

[Learn how dispatching works](dispatching.md).
