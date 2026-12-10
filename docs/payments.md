# Payments

Before charging the user, Telegram sends a `pre_checkout_query` and expects an
answer **within 10 seconds**. It is dispatched to `PreCheckoutQueryHandler`.

## Send an invoice

This example uses Telegram Stars (`XTR`). `provider_token` must be empty and
`prices` must contain exactly one item.

```python
from django_telegram.telegram_models import LabeledPrice

from bot.client import bot

bot.send_invoice(
    chat_id=123456,
    title="Premium",
    description="One month of premium",
    payload="premium-1",
    currency="XTR",
    provider_token="",
    prices=[LabeledPrice(label="Premium", amount=100)],
)
```

## Answer the checkout

```python
# bot/handlers/pre_checkout_query_handlers.py
from django_telegram import PreCheckoutQueryHandler, Update

from bot.client import bot


class PreCheckout(PreCheckoutQueryHandler):

    def handle(self, update: Update):
        query = update.pre_checkout_query
        ok = query.invoice_payload == "premium-1"

        bot.answer_pre_checkout_query(
            pre_checkout_query_id=query.id,
            ok=ok,
            error_message=None if ok else "This product is not available.",
        )
```

Add `pre_checkout_query_handlers` to the imports in
[`ready()`](dispatching.md#handler-discovery). Keep a single class of this type:
a query should be answered only once.

With the [direct view](webhook.md#option-a-dispatch-in-the-view), nothing else
is needed.

## With Celery

A busy queue can miss the 10-second limit, so dispatch this update in the web
process and queue the rest:

```python
# bot/views.py
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_telegram import Dispatcher, Update

from .tasks import process_update


@csrf_exempt
@require_POST
def webhook(request):
    update = Update.model_validate_json(request.body)

    if update.pre_checkout_query:
        Dispatcher(update).dispatch()
    else:
        process_update.delay(request.body.decode())

    return HttpResponse()
```

If you use the [secret token](webhook.md#optional-webhook-secret-token), keep
its check at the top of the view.

## Successful payment

A completed payment arrives as a normal message, so handle it in your
`MessageHandler`:

```python
# bot/handlers/message_handlers.py
from django_telegram import MessageHandler, Update

from bot.client import bot


class Messages(MessageHandler):

    def handle(self, update: Update):
        message = update.message
        payment = message.successful_payment

        if payment:
            # Save payment.telegram_payment_charge_id: refunds need it.
            bot.send_message(chat_id=message.chat.id, text="Payment received.")
```

If you already have a `Messages` class, add this branch to it.
