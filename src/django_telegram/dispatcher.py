from .conf import conf
from .handlers import (
    BusinessConnectionHandler,
    BusinessMessageHandler,
    CallbackQueryHandler,
    ChannelPostHandler,
    ChatBoostHandler,
    ChatJoinRequestHandler,
    ChatMemberHandler,
    ChosenInlineResultHandler,
    CommandHandler,
    DeletedBusinessMessagesHandler,
    EditedBusinessMessageHandler,
    EditedChannelPostHandler,
    EditedMessageHandler,
    GuestMessageHandler,
    InlineQueryHandler,
    ManagedBotHandler,
    MessageHandler,
    MessageReactionCountHandler,
    MessageReactionHandler,
    MyChatMemberHandler,
    PollAnswerHandler,
    PollHandler,
    PreCheckoutQueryHandler,
    PurchasedPaidMediaHandler,
    RemovedChatBoostHandler,
    SharedWidgetQueryHandler,
    ShippingQueryHandler,
    StoppedMessageGenerationHandler,
    SubscriptionHandler,
    WidgetQueryHandler,
)
from .telegram_models import Update

# Update field -> handler base class. `message` is handled separately,
# because commands and other messages have different handlers.
HANDLERS = {
    "edited_message": EditedMessageHandler,
    "channel_post": ChannelPostHandler,
    "edited_channel_post": EditedChannelPostHandler,
    "guest_message": GuestMessageHandler,
    "stopped_message_generation": StoppedMessageGenerationHandler,
    "callback_query": CallbackQueryHandler,
    "inline_query": InlineQueryHandler,
    "chosen_inline_result": ChosenInlineResultHandler,
    "widget_query": WidgetQueryHandler,
    "shared_widget_query": SharedWidgetQueryHandler,
    "shipping_query": ShippingQueryHandler,
    "pre_checkout_query": PreCheckoutQueryHandler,
    "purchased_paid_media": PurchasedPaidMediaHandler,
    "subscription": SubscriptionHandler,
    "business_connection": BusinessConnectionHandler,
    "business_message": BusinessMessageHandler,
    "edited_business_message": EditedBusinessMessageHandler,
    "deleted_business_messages": DeletedBusinessMessagesHandler,
    "my_chat_member": MyChatMemberHandler,
    "chat_member": ChatMemberHandler,
    "chat_join_request": ChatJoinRequestHandler,
    "chat_boost": ChatBoostHandler,
    "removed_chat_boost": RemovedChatBoostHandler,
    "message_reaction": MessageReactionHandler,
    "message_reaction_count": MessageReactionCountHandler,
    "poll": PollHandler,
    "poll_answer": PollAnswerHandler,
    "managed_bot": ManagedBotHandler,
}


class Dispatcher:
    """
    Dispatcher routes an incoming Telegram update to the user's handler
    subclasses, based on the type of content in the update.

    Attributes:
        update (Update): The incoming update object from Telegram.

    Methods:
        dispatch():
            - command (message text starts with '/')  -> CommandHandler subclasses
            - any other message                       -> MessageHandler subclasses
            - every other update type                 -> see HANDLERS
    """

    def __init__(self, update: Update | dict | str | bytes):
        if isinstance(update, Update):
            self.update = update
        elif isinstance(update, (str, bytes)):
            self.update = Update.model_validate_json(update)
        else:
            self.update = Update.model_validate(update)

    def dispatch(self):
        base = self._pick_base()
        if base is None:
            return

        # for cls in base.__subclasses__():
        #     cls().handle(self.update)

        handlers = base.__subclasses__()
        if not conf.QUERY_LOGGER:
            self._run(handlers)
            return

        from .query_logger import describe_update, inspect_queries

        names = ", ".join(cls.__name__ for cls in handlers) or "no handler"
        with inspect_queries(describe_update(self.update), names):
            self._run(handlers)

    def _run(self, handlers):
        for cls in handlers:
            cls().handle(self.update)

    def _pick_base(self):
        message = self.update.message

        if message:
            if message.text and message.text.startswith("/"):
                return CommandHandler
            return MessageHandler

        for field, base in HANDLERS.items():
            if getattr(self.update, field):
                return base

        # An update type this version of the package does not know yet.
        return None
