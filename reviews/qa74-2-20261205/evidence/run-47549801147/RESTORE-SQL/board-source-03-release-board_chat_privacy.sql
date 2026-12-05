-- Run against the board schema. Package 69, section 9, and package 47.
-- Existing listings and conversations retain their previous visibility.
ALTER TABLE ads
    ADD COLUMN chat_only_private TINYINT UNSIGNED NOT NULL DEFAULT 0,
    ADD CONSTRAINT chk_ads_chat_only_private CHECK (
        chat_only_private = 0 OR (
            chat_only_private = 1 AND contact_name IS NULL AND contact_phone IS NULL
            AND COALESCE(JSON_UNQUOTE(JSON_EXTRACT(custom_data,'$.contact_method')) = 'messages_only', 0)
        )
    );
ALTER TABLE msg_conversations
    ADD COLUMN chat_only_private TINYINT UNSIGNED NOT NULL DEFAULT 0,
    ADD CONSTRAINT chk_msg_chat_only_private CHECK (chat_only_private IN (0,1));
