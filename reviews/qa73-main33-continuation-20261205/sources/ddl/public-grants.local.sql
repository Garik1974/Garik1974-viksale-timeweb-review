-- Isolated local board. Create the application account and base schema first.
-- The view owner cannot log in and can only read the columns used by these views.
CREATE USER IF NOT EXISTS 'vs_board_public_view'@'localhost' ACCOUNT LOCK;
ALTER USER 'vs_board_public_view'@'localhost' ACCOUNT LOCK;
GRANT SELECT (id, category_id, user_account_id, title, description, price, price_type, city,
              status, is_vip, views_count, created_at, custom_data, chat_only_private, expires_at)
    ON viksale_board_20261115.ads TO 'vs_board_public_view'@'localhost';
GRANT SELECT (id, parent_id, title, slug, icon_svg, path, is_active, sort_order)
    ON viksale_board_20261115.ad_categories TO 'vs_board_public_view'@'localhost';
GRANT SELECT (id, ad_id, user_account_id, large_path, medium_path, thumb_path, status, sort_order)
    ON viksale_board_20261115.ad_images TO 'vs_board_public_view'@'localhost';
GRANT SELECT (id, display_name, is_active)
    ON viksale_board_20261115.user_accounts TO 'vs_board_public_view'@'localhost';

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_categories AS
SELECT id, parent_id, title, slug, icon_svg, path, sort_order
FROM viksale_board_20261115.ad_categories
WHERE is_active = 1;

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_ads AS
SELECT a.id, a.category_id, a.title, a.description, a.price, a.price_type,
       CASE WHEN a.chat_only_private=0 THEN a.city END AS city,
       a.is_vip, a.views_count, a.created_at, CASE WHEN a.chat_only_private=0 THEN u.display_name END AS seller_name,
       a.chat_only_private, a.legacy_has_images,
       CASE WHEN REGEXP_LIKE(a.legacy_image_1,
                '^/?(images|uploads|assets|img)/[^[:space:][:cntrl:]%?:#]+[.](?i:jpg|jpeg|png|webp|gif|avif)$', 'c')
              AND LOCATE(CHAR(92), a.legacy_image_1) = 0
              AND NOT REGEXP_LIKE(a.legacy_image_1, '(^|/)[.]{1,2}(/|$)')
            THEN a.legacy_image_1 END AS legacy_image_1,
       CASE WHEN REGEXP_LIKE(a.legacy_image_2,
                '^/?(images|uploads|assets|img)/[^[:space:][:cntrl:]%?:#]+[.](?i:jpg|jpeg|png|webp|gif|avif)$', 'c')
              AND LOCATE(CHAR(92), a.legacy_image_2) = 0
              AND NOT REGEXP_LIKE(a.legacy_image_2, '(^|/)[.]{1,2}(/|$)')
            THEN a.legacy_image_2 END AS legacy_image_2,
       CASE WHEN REGEXP_LIKE(a.legacy_image_3,
                '^/?(images|uploads|assets|img)/[^[:space:][:cntrl:]%?:#]+[.](?i:jpg|jpeg|png|webp|gif|avif)$', 'c')
              AND LOCATE(CHAR(92), a.legacy_image_3) = 0
              AND NOT REGEXP_LIKE(a.legacy_image_3, '(^|/)[.]{1,2}(/|$)')
            THEN a.legacy_image_3 END AS legacy_image_3
FROM (
    SELECT id, category_id, user_account_id, title, description, price, price_type, city,
           is_vip, views_count, created_at, chat_only_private,
           COALESCE(JSON_TYPE(JSON_EXTRACT(custom_data, '$.images')) = 'ARRAY'
               AND JSON_LENGTH(JSON_EXTRACT(custom_data, '$.images')) > 0, 0) AS legacy_has_images,
           CASE WHEN JSON_TYPE(JSON_EXTRACT(custom_data, '$.images[0]')) = 'STRING'
                THEN JSON_UNQUOTE(JSON_EXTRACT(custom_data, '$.images[0]')) END AS legacy_image_1,
           CASE WHEN JSON_TYPE(JSON_EXTRACT(custom_data, '$.images[1]')) = 'STRING'
                THEN JSON_UNQUOTE(JSON_EXTRACT(custom_data, '$.images[1]')) END AS legacy_image_2,
           CASE WHEN JSON_TYPE(JSON_EXTRACT(custom_data, '$.images[2]')) = 'STRING'
                THEN JSON_UNQUOTE(JSON_EXTRACT(custom_data, '$.images[2]')) END AS legacy_image_3
    FROM viksale_board_20261115.ads
    WHERE status = 'active' AND (expires_at IS NULL OR expires_at > UTC_TIMESTAMP())
) a
LEFT JOIN viksale_board_20261115.user_accounts u ON u.id = a.user_account_id AND u.is_active = 1;

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_ad_images AS
SELECT i.id, i.ad_id, i.large_path, i.medium_path, i.thumb_path, i.sort_order
FROM viksale_board_20261115.ad_images i
JOIN viksale_board_20261115.ads a ON a.id = i.ad_id
WHERE a.status = 'active' AND i.status = 'completed'
  AND (a.expires_at IS NULL OR a.expires_at > UTC_TIMESTAMP())
  AND (i.user_account_id IS NULL OR i.user_account_id = a.user_account_id);

GRANT SELECT ON viksale_board_20261115.vs_public_categories TO 'vs_new_board_public'@'127.0.0.1';
GRANT SELECT ON viksale_board_20261115.vs_public_ads TO 'vs_new_board_public'@'127.0.0.1';
GRANT SELECT ON viksale_board_20261115.vs_public_ad_images TO 'vs_new_board_public'@'127.0.0.1';
