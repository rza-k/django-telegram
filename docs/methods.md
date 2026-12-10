# Client methods

All public methods of `Telegram`. For parameters, use your editor's
autocompletion or the [official Bot API](https://core.telegram.org/bots/api).

`close()` closes the underlying HTTP session.

## Bot

- `get_me`

## Sending and copying

- `send_message`
- `forward_message`
- `forward_messages`
- `copy_message`
- `copy_messages`
- `send_photo`
- `send_live_photo`
- `send_audio`
- `send_document`
- `send_video`
- `send_animation`
- `send_voice`
- `send_video_note`
- `send_widget`
- `send_shared_widget`
- `send_paid_media`
- `send_media_group`
- `send_location`
- `send_venue`
- `send_contact`
- `send_poll`
- `send_checklist`
- `send_dice`
- `send_message_draft`
- `send_chat_action`
- `set_message_reaction`

## Users and files

- `get_user_profile_photos`
- `get_user_profile_audios`
- `set_user_emoji_status`
- `get_file`

## Chat management

- `ban_chat_member`
- `unban_chat_member`
- `restrict_chat_member`
- `promote_chat_member`
- `set_chat_administrator_custom_title`
- `set_chat_member_tag`
- `ban_chat_sender_chat`
- `unban_chat_sender_chat`
- `set_chat_permissions`
- `export_chat_invite_link`
- `create_chat_invite_link`
- `edit_chat_invite_link`
- `create_chat_subscription_invite_link`
- `edit_chat_subscription_invite_link`
- `revoke_chat_invite_link`
- `approve_chat_join_request`
- `decline_chat_join_request`
- `answer_chat_join_request_query`
- `send_chat_join_request_web_app`
- `set_chat_photo`
- `delete_chat_photo`
- `set_chat_title`
- `set_chat_description`
- `pin_chat_message`
- `unpin_chat_message`
- `unpin_all_chat_messages`
- `leave_chat`
- `get_chat`
- `get_chat_administrators`
- `get_chat_member_count`
- `get_chat_member`
- `get_chat_share_theme_backdrops`
- `get_user_personal_chat_messages`
- `set_chat_sticker_set`
- `delete_chat_sticker_set`

## Forum topics

- `get_forum_topic_icon_stickers`
- `create_forum_topic`
- `edit_forum_topic`
- `close_forum_topic`
- `reopen_forum_topic`
- `delete_forum_topic`
- `unpin_all_forum_topic_messages`
- `edit_general_forum_topic`
- `close_general_forum_topic`
- `reopen_general_forum_topic`
- `hide_general_forum_topic`
- `unhide_general_forum_topic`
- `unpin_all_general_forum_topic_messages`

## Queries, boosts and managed bots

- `answer_callback_query`
- `answer_widget_query`
- `answer_guest_query`
- `get_user_chat_boosts`
- `get_business_connection`
- `get_managed_bot_token`
- `replace_managed_bot_token`
- `get_managed_bot_access_settings`
- `set_managed_bot_access_settings`

## Bot profile and commands

- `set_my_commands`
- `delete_my_commands`
- `get_my_commands`
- `set_my_name`
- `get_my_name`
- `set_my_description`
- `get_my_description`
- `set_my_short_description`
- `get_my_short_description`
- `set_my_profile_photo`
- `remove_my_profile_photo`
- `set_chat_menu_button`
- `get_chat_menu_button`
- `set_my_default_administrator_rights`
- `get_my_default_administrator_rights`

## Gifts and verification

- `get_available_gifts`
- `send_gift`
- `gift_premium_subscription`
- `verify_user`
- `verify_chat`
- `remove_user_verification`
- `remove_chat_verification`

## Business accounts

- `read_business_message`
- `delete_business_messages`
- `set_business_account_name`
- `set_business_account_username`
- `set_business_account_bio`
- `set_business_account_profile_photo`
- `remove_business_account_profile_photo`
- `set_business_account_gift_settings`
- `get_business_account_star_balance`
- `transfer_business_account_stars`
- `get_business_account_gifts`
- `get_user_gift`
- `get_chat_gift`
- `get_unique_gift`
- `convert_gift_to_stars`
- `upgrade_gift`
- `transfer_gift`
- `delete_business_account_Gift`

## Stories

- `post_story`
- `repost_story`
- `edit_story`
- `delete_story`

## Web apps and prepared messages

- `answer_web_app_query`
- `save_prepared_inline_message`
- `save_prepared_keyboard_button`

## Editing and deleting

- `edit_message_text`
- `edit_message_caption`
- `edit_message_media`
- `edit_message_live_location`
- `stop_message_live_location`
- `edit_message_checklist`
- `edit_message_widgetData`
- `edit_shared_widget_data`
- `edit_message_reply_markup`
- `stop_poll`
- `edit_ephemeral_message_text`
- `edit_ephemeral_message_media`
- `edit_ephemeral_message_caption`
- `edit_ephemeral_message_reply_markup`
- `approve_suggested_post`
- `decline_suggested_post`
- `delete_message`
- `delete_messages`
- `delete_ephemeral_message`
- `delete_message_reaction`
- `delete_message_reactions`

## Stickers

- `send_sticker`
- `get_sticker_set`
- `get_custom_emoji_stickers`
- `upload_sticker_file`
- `create_new_sticker_set`
- `add_sticker_to_set`
- `set_sticker_position_in_set`
- `delete_sticker_from_set`
- `replace_sticker_in_set`
- `set_sticker_emoji_list`
- `set_sticker_keywords`
- `set_sticker_mask_position`
- `set_sticker_set_title`
- `set_sticker_set_thumbnail`
- `set_custom_emoji_sticker_set_thumbnail`
- `delete_sticker_set`

## Rich messages

- `send_rich_message`
- `send_rich_message_draft`

## Inline mode

- `answer_inline_query`

## Payments

- `send_invoice`
- `create_invoice_link`
- `answer_shipping_query`
- `answer_pre_checkout_query`
- `get_my_star_balance`
- `get_star_transactions`
- `refund_star_payment`
- `edit_user_star_subscription`

## Passport

- `set_passport_data_errors`

## Games

- `send_game`
- `set_game_score`
- `get_game_high_scores`
