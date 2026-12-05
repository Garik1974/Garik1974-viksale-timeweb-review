-- Local board only. Run on the separately selected empty database.
CREATE TABLE `ad_categories` (
 `id` int NOT NULL AUTO_INCREMENT,
 `parent_id` int DEFAULT NULL,
 `title` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `slug` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `description` text COLLATE utf8mb4_unicode_ci,
 `icon_svg` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Путь к SVG-иконке',
 `photo` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Путь к фотографии категории',
 `meta_title` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `meta_description` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `meta_keywords` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_active` tinyint(1) DEFAULT '1',
 `sort_order` int DEFAULT '0',
 `level` int DEFAULT '0' COMMENT 'Уровень вложенности (0 = корень)',
 `path` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Materialized path: 1/5/12/',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `slug` (`slug`),
 KEY `idx_parent_id` (`parent_id`),
 KEY `idx_slug` (`slug`),
 KEY `idx_path` (`path`),
 KEY `idx_level` (`level`),
 KEY `idx_is_active` (`is_active`),
 FULLTEXT KEY `ft_search` (`title`,`description`),
 CONSTRAINT `fk_ad_categories_parent` FOREIGN KEY (`parent_id`) REFERENCES `ad_categories` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_contact_consents` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `ad_id` int unsigned NOT NULL,
 `consent_version` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'v1',
 `allow_name` tinyint(1) NOT NULL DEFAULT '0',
 `allow_phone` tinyint(1) NOT NULL DEFAULT '0',
 `ip_address` varchar(45) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `user_agent` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `granted_at` datetime DEFAULT NULL,
 `revoked_at` datetime DEFAULT NULL,
 `is_active` tinyint(1) NOT NULL DEFAULT '1',
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uk_ad_id` (`ad_id`),
 KEY `idx_user_id` (`user_id`),
 KEY `idx_is_active` (`is_active`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Согласия на публикацию контактных данных в объявлениях';

CREATE TABLE `ad_delete_queue` (
 `ad_id` int NOT NULL,
 `status` enum('pending','done') NOT NULL DEFAULT 'pending',
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`ad_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ad_fields` (
 `id` int NOT NULL AUTO_INCREMENT,
 `category_id` int NOT NULL,
 `field_key` varchar(50) NOT NULL,
 `field_label` varchar(100) NOT NULL,
 `field_type` enum('text','number','select','checkbox','date','textarea','multiselect','radio','geo_cascade') NOT NULL DEFAULT 'text',
 `options` json DEFAULT NULL,
 `is_required` tinyint(1) DEFAULT '0',
 `is_filterable` tinyint(1) DEFAULT '0',
 `filter_type` enum('none','range','select','multiselect','checkbox','radio','geo','autocomplete') NOT NULL DEFAULT 'none',
 `filter_group` varchar(64) DEFAULT NULL,
 `filter_priority` tinyint unsigned NOT NULL DEFAULT '50',
 `filter_display` enum('sidebar','chips','hidden') NOT NULL DEFAULT 'sidebar',
 `filter_range_min` decimal(15,4) DEFAULT NULL,
 `filter_range_max` decimal(15,4) DEFAULT NULL,
 `filter_step` decimal(15,4) DEFAULT NULL,
 `filter_show_counts` tinyint(1) NOT NULL DEFAULT '1',
 `display_in_form` tinyint(1) DEFAULT '1',
 `display_in_list` tinyint(1) DEFAULT '0',
 `display_in_view` tinyint(1) DEFAULT '1',
 `sort_order` int DEFAULT '0',
 `validation_rules` json DEFAULT NULL,
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `slug` varchar(100) NOT NULL,
 `help_text` varchar(255) DEFAULT NULL,
 `width_percent` int DEFAULT '100',
 `title` varchar(255) NOT NULL DEFAULT '',
 `is_global` tinyint(1) NOT NULL DEFAULT '0',
 `depends_on_slug` varchar(50) DEFAULT NULL,
 `placeholder` varchar(255) DEFAULT NULL,
 PRIMARY KEY (`id`),
 UNIQUE KEY `idx_ad_fields_slug` (`slug`),
 UNIQUE KEY `slug` (`slug`),
 KEY `category_id` (`category_id`),
 KEY `idx_ad_fields_filterable` (`is_filterable`,`filter_display`,`filter_priority`),
 KEY `idx_ad_fields_filter_group` (`filter_group`,`filter_priority`),
 KEY `idx_depends_on_slug` (`depends_on_slug`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ad_image_plate` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `image_id` int unsigned NOT NULL,
 `ad_id` int unsigned NOT NULL,
 `status` enum('pending','processing','clean','censored','failed') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'pending',
 `attempts` int unsigned NOT NULL DEFAULT '0',
 `censored_boxes` int unsigned NOT NULL DEFAULT '0',
 `last_error` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `last_key_id` int unsigned DEFAULT NULL,
 `checked_at` datetime DEFAULT NULL,
 `censored_at` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uq_image_id` (`image_id`),
 KEY `idx_ad_id` (`ad_id`),
 KEY `idx_status` (`status`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_images` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int unsigned NOT NULL,
 `user_account_id` int unsigned DEFAULT NULL,
 `original_path` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'Относительный путь от корня сайта',
 `thumb_path` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `medium_path` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `large_path` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `original_mime` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `original_width` int unsigned DEFAULT NULL,
 `original_height` int unsigned DEFAULT NULL,
 `file_size` int unsigned DEFAULT NULL COMMENT 'Размер оригинала в байтах',
 `sort_order` int NOT NULL DEFAULT '0',
 `status` enum('uploaded','processing','completed','failed') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'uploaded',
 `is_converted` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'WebP конвертация выполнена',
 `is_watermarked` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'Водяной знак наложен',
 `error_message` text COLLATE utf8mb4_unicode_ci,
 `processed_at` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_ad_id` (`ad_id`),
 KEY `idx_status` (`status`),
 KEY `idx_user` (`user_account_id`),
 KEY `idx_converted` (`is_converted`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_moderation` (
 `id` int NOT NULL AUTO_INCREMENT,
 `ad_id` int NOT NULL,
 `moderator_id` int DEFAULT NULL,
 `action` enum('approve','reject','ban','pause','renew','remoder') NOT NULL,
 `reason` text,
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `ad_id` (`ad_id`),
 KEY `moderator_id` (`moderator_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ad_moderation_results` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int NOT NULL,
 `step_code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'text',
 `status` enum('pending','processing','passed','failed','error','skipped') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'pending',
 `score` tinyint unsigned DEFAULT NULL,
 `threshold` tinyint unsigned DEFAULT NULL,
 `reason` text COLLATE utf8mb4_unicode_ci,
 `ai_response` text COLLATE utf8mb4_unicode_ci,
 `attempts` tinyint unsigned NOT NULL DEFAULT '0',
 `checked_at` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_ad_step` (`ad_id`,`step_code`),
 KEY `idx_status` (`status`),
 KEY `idx_step_status` (`step_code`,`status`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_photos` (
 `id` int NOT NULL AUTO_INCREMENT,
 `ad_id` int NOT NULL,
 `file_path` varchar(255) NOT NULL,
 `file_size` int DEFAULT NULL,
 `mime_type` varchar(50) DEFAULT NULL,
 `sort_order` int DEFAULT '0',
 `is_primary` tinyint(1) DEFAULT '0',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `ad_id` (`ad_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ad_promotion_autoprolong` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int unsigned NOT NULL,
 `user_id` int unsigned NOT NULL,
 `service_code` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
 `service_data` json DEFAULT NULL,
 `enabled` tinyint(1) NOT NULL DEFAULT '0',
 `next_charge_at` datetime NOT NULL,
 `last_charge_at` datetime DEFAULT NULL,
 `last_charge_order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `failed_attempts` tinyint unsigned NOT NULL DEFAULT '0',
 `stopped_reason` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `notified_24h_before` datetime DEFAULT NULL COMMENT 'когда отправлено уведомление за 24 часа',
 `stopped_auto` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'остановлено автоматически',
 `stopped_at` datetime DEFAULT NULL,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_ad_service` (`ad_id`,`service_code`),
 KEY `idx_next_charge` (`enabled`,`next_charge_at`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_promotion_scheduled` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int unsigned NOT NULL,
 `user_id` int unsigned NOT NULL,
 `service_code` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
 `service_data` json DEFAULT NULL,
 `price_rub` decimal(10,2) NOT NULL DEFAULT '0.00',
 `scheduled_at` datetime NOT NULL,
 `status` enum('pending','started','failed','cancelled') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'pending',
 `fail_reason` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_scheduled` (`status`,`scheduled_at`),
 KEY `idx_ad` (`ad_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_promotions` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int unsigned NOT NULL,
 `user_id` int unsigned NOT NULL,
 `service_code` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'boost_x2, boost_x5, boost_x10, highlight, xl, badge, bump',
 `service_data` json DEFAULT NULL COMMENT 'для boost_xN: {multiplier: N}, для badge: {badge_code: ...}',
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `price_rub` decimal(10,2) NOT NULL DEFAULT '0.00',
 `duration_days` int unsigned DEFAULT NULL COMMENT 'NULL — разовое (bump)',
 `started_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `ends_at` datetime DEFAULT NULL COMMENT 'NULL — бессрочно (до конца публикации)',
 `status` enum('active','expired','cancelled','refunded') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'active',
 `refunded_at` datetime DEFAULT NULL,
 `refund_reason` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_ad` (`ad_id`,`status`),
 KEY `idx_user` (`user_id`,`status`),
 KEY `idx_ends` (`ends_at`),
 KEY `idx_service` (`service_code`,`status`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_values` (
 `id` int NOT NULL AUTO_INCREMENT,
 `ad_id` int NOT NULL,
 `field_id` int NOT NULL,
 `value_text` varchar(255) DEFAULT NULL,
 `value_number` decimal(12,2) DEFAULT NULL,
 `value_bool` tinyint(1) DEFAULT NULL,
 `value_date` date DEFAULT NULL,
 `value_json` json DEFAULT NULL,
 PRIMARY KEY (`id`),
 KEY `ad_id` (`ad_id`),
 KEY `field_id` (`field_id`),
 KEY `idx_av_ad_field` (`ad_id`,`field_id`),
 KEY `idx_av_field_number` (`field_id`,`value_number`),
 KEY `idx_av_field_text` (`field_id`,`value_text`),
 KEY `idx_av_field_bool` (`field_id`,`value_bool`),
 KEY `idx_av_field_date` (`field_id`,`value_date`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `ad_videos` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int unsigned NOT NULL,
 `user_id` int unsigned NOT NULL,
 `slot_no` tinyint unsigned NOT NULL COMMENT '1=бесплатный, 2=+1 купленный, 3=+2 купленный',
 `platform` enum('rutube','vkvideo','youtube') COLLATE utf8mb4_unicode_ci NOT NULL,
 `video_id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'нормализованный ID ролика',
 `original_url` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
 `preview_path` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'локальный путь к превью',
 `mod_status` enum('pending','approved','rejected','unavailable') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'pending',
 `reject_reason` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `availability_checked_at` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_ad_slot` (`ad_id`,`slot_no`),
 KEY `idx_ad` (`ad_id`,`mod_status`),
 KEY `idx_user` (`user_id`),
 KEY `idx_platform_video` (`platform`,`video_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ads` (
 `id` int NOT NULL AUTO_INCREMENT,
 `user_account_id` int DEFAULT NULL,
 `user_id` int DEFAULT NULL,
 `category_id` int DEFAULT NULL,
 `title` varchar(255) NOT NULL,
 `slug` varchar(255) NOT NULL,
 `description` longtext,
 `price` decimal(12,2) DEFAULT NULL,
 `price_type` enum('fixed','negotiable','free','exchange') DEFAULT 'fixed',
 `city` varchar(100) DEFAULT NULL,
 `geo_country_id` int unsigned DEFAULT NULL,
 `geo_city_id` int unsigned DEFAULT NULL,
 `geo_metro_id` int unsigned DEFAULT NULL,
 `status` enum('draft','pending','published','rejected','expired','paused','banned','active') NOT NULL DEFAULT 'pending',
 `is_vip` tinyint(1) DEFAULT '0',
 `is_boosted` tinyint(1) DEFAULT '0',
 `boost_until` datetime DEFAULT NULL,
 `vip_until` datetime DEFAULT NULL,
 `publish_at` datetime DEFAULT NULL,
 `expires_at` datetime DEFAULT NULL,
 `views_count` int DEFAULT '0',
 `moderation_note` text,
 `text_mod_status` enum('pending','processing','passed','failed','error','skipped') NOT NULL DEFAULT 'pending',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `custom_data` json DEFAULT NULL,
 `contact_name` varchar(100) DEFAULT NULL,
 `contact_phone` varchar(50) DEFAULT NULL,
 `image_mod_status` enum('pending','processing','passed','failed','error','skipped') NOT NULL DEFAULT 'pending',
 `plate_mod_status` varchar(20) NOT NULL DEFAULT 'pending',
 `video_slots` tinyint unsigned NOT NULL DEFAULT '1' COMMENT '1=бесплатное, 2=+1 куплено, 3=+2 куплено; VIP даёт до 3',
 PRIMARY KEY (`id`),
 UNIQUE KEY `slug` (`slug`),
 KEY `user_id` (`user_id`),
 KEY `category_id` (`category_id`),
 KEY `status` (`status`),
 KEY `idx_user_account_id` (`user_account_id`),
 KEY `idx_ads_geo_country_city` (`geo_country_id`,`geo_city_id`),
 KEY `idx_ads_geo_metro` (`geo_metro_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `bonus_lots` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `amount` int unsigned NOT NULL COMMENT 'сколько бонусов начислено',
 `remaining` int unsigned NOT NULL COMMENT 'сколько ещё не потрачено',
 `source` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'welcome_register, welcome_listing, referral, topup, useful_action, admin, bonus',
 `source_ref` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'idempotency key',
 `status` enum('active','hold','review','expired','cancelled') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'active',
 `expires_at` datetime NOT NULL,
 `hold_until` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_source_ref` (`source`,`source_ref`),
 KEY `idx_user` (`user_id`,`status`,`expires_at`),
 KEY `idx_expires` (`status`,`expires_at`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `bonus_moves` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `lot_id` bigint unsigned DEFAULT NULL,
 `kind` enum('credit','debit','expire','cancel','restore','hold','release','review') COLLATE utf8mb4_unicode_ci NOT NULL,
 `amount` int NOT NULL COMMENT 'положительное — зачисление/восстановление, отрицательное — списание/сгорание',
 `reason` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_user` (`user_id`,`created_at`),
 KEY `idx_lot` (`lot_id`),
 KEY `idx_kind` (`kind`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `categories` (
 `id` int NOT NULL AUTO_INCREMENT,
 `parent_id` int DEFAULT NULL,
 `title` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `slug` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `description` text COLLATE utf8mb4_unicode_ci,
 `image` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `meta_title` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `meta_description` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_active` tinyint(1) DEFAULT '1',
 `sort_order` int DEFAULT '0',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `slug` (`slug`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `companies` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_account_id` int unsigned NOT NULL,
 `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `full_name` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `inn` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `ogrn` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `kpp` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `legal_address` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `actual_address` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `description` text COLLATE utf8mb4_unicode_ci,
 `logo` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `site` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `phone` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `email` varchar(120) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_verified` tinyint(1) NOT NULL DEFAULT '0',
 `verified_at` datetime DEFAULT NULL,
 `verified_by` int unsigned DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_user` (`user_account_id`),
 KEY `idx_inn` (`inn`),
 KEY `idx_ogrn` (`ogrn`),
 KEY `idx_verified` (`is_verified`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `free_limits` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `section` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
 `subcategory` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
 `item_kind` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `seller_type` enum('private','business','any') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'private',
 `limit` int DEFAULT NULL COMMENT 'NULL = без ограничений, 0 = только платно',
 `period_days` int DEFAULT NULL,
 `cap_count` int DEFAULT NULL,
 `cap_days` int DEFAULT NULL,
 `group_cap` int DEFAULT NULL,
 `group_key` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `per_kind` int DEFAULT NULL,
 `kind_default` int DEFAULT NULL,
 `extra` json DEFAULT NULL,
 `note` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_active` tinyint(1) NOT NULL DEFAULT '1',
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_row` (`section`,`subcategory`,`seller_type`),
 KEY `idx_section` (`section`),
 KEY `idx_seller` (`seller_type`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `free_limits_section_map` (
 `category_id` int NOT NULL,
 `section` varchar(32) NOT NULL,
 `source` enum('l0','l1') NOT NULL DEFAULT 'l0',
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`category_id`),
 KEY `idx_section` (`section`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `geo_cities` (
 `id` int NOT NULL AUTO_INCREMENT,
 `country_id` int NOT NULL,
 `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `slug` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `lat` decimal(10,8) DEFAULT NULL,
 `lng` decimal(11,8) DEFAULT NULL,
 `timezone` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_active` tinyint(1) DEFAULT '1',
 `sort_order` int DEFAULT '0',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_country_id` (`country_id`),
 KEY `idx_slug` (`slug`),
 KEY `idx_geo_cities_name` (`name`),
 KEY `idx_geo_cities_country` (`country_id`,`is_active`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `geo_countries` (
 `id` int NOT NULL AUTO_INCREMENT,
 `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `slug` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `iso2` char(2) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `iso3` char(3) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `phone_code` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_active` tinyint(1) DEFAULT '1',
 `sort_order` int DEFAULT '0',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `slug` (`slug`),
 KEY `idx_geo_countries_name` (`name`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `metro` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `city_id` int unsigned NOT NULL,
 `country_id` int unsigned NOT NULL,
 `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `slug` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `lat` decimal(10,8) DEFAULT NULL,
 `lng` decimal(11,8) DEFAULT NULL,
 `is_active` tinyint(1) NOT NULL DEFAULT '1',
 `sort_order` int NOT NULL DEFAULT '0',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_metro_city_id` (`city_id`),
 KEY `idx_metro_country_id` (`country_id`),
 KEY `idx_metro_slug` (`slug`),
 KEY `idx_metro_is_active` (`is_active`),
 KEY `idx_metro_name` (`name`),
 KEY `idx_metro_city_active` (`city_id`,`is_active`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Станции метро с привязкой к городу и стране';

CREATE TABLE `msg_conversations` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `ad_id` int unsigned NOT NULL,
 `buyer_id` int unsigned NOT NULL,
 `seller_id` int unsigned NOT NULL,
 `last_message_id` int unsigned DEFAULT NULL,
 `last_message_at` datetime DEFAULT NULL,
 `status` enum('active','closed') COLLATE utf8mb4_unicode_ci DEFAULT 'active',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uk_ad_buyer` (`ad_id`,`buyer_id`),
 KEY `idx_seller` (`seller_id`),
 KEY `idx_buyer` (`buyer_id`),
 KEY `idx_last_msg` (`last_message_at` DESC)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `msg_messages` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `conversation_id` int unsigned NOT NULL,
 `sender_id` int unsigned NOT NULL,
 `body` text COLLATE utf8mb4_unicode_ci NOT NULL,
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `is_read` tinyint(1) DEFAULT '0',
 `mod_status` enum('ok','hidden') COLLATE utf8mb4_unicode_ci DEFAULT 'ok',
 `deleted_at` datetime DEFAULT NULL,
 PRIMARY KEY (`id`),
 KEY `idx_conv` (`conversation_id`,`created_at`),
 KEY `idx_sender` (`sender_id`),
 KEY `idx_mod` (`mod_status`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `notifications` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
 `title` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `body` text COLLATE utf8mb4_unicode_ci,
 `url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `payload` json DEFAULT NULL,
 `is_read` tinyint(1) NOT NULL DEFAULT '0',
 `is_email_sent` tinyint(1) NOT NULL DEFAULT '0',
 `email_sent_at` datetime DEFAULT NULL,
 `email_error` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_user_unread` (`user_id`,`is_read`,`created_at`),
 KEY `idx_user_created` (`user_id`,`created_at`),
 KEY `idx_type` (`type`),
 KEY `idx_email_pending` (`is_email_sent`,`created_at`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `pages` (
 `id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'ID страницы',
 `category_id` int DEFAULT NULL,
 `slug` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'ЧПУ-адрес (например, "about", "agreement", "help")',
 `parent_id` int unsigned DEFAULT NULL COMMENT 'Родительская страница (для иерархии: /company/about)',
 `title` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'Заголовок страницы (H1)',
 `subtitle` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Подзаголовок',
 `content` longtext COLLATE utf8mb4_unicode_ci COMMENT 'Основной контент (HTML с безопасным подмножеством тегов)',
 `excerpt` text COLLATE utf8mb4_unicode_ci COMMENT 'Краткое описание / анонс',
 `cover_image` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Обложка страницы (путь относительно /images/)',
 `meta_title` varchar(160) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'SEO Title (до 60 символов рекомендуется)',
 `meta_description` varchar(320) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Meta description (до 160 символов)',
 `meta_keywords` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Ключевые слова',
 `meta_image` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'OG:image для соцсетей',
 `canonical_url` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Канонический URL (если отличается от slug)',
 `category` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'general' COMMENT 'Категория: general|company|legal|help|news|landing',
 `template` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Имя шаблона layout (например: legal, help, about)',
 `status` enum('draft','published','archived','hidden') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'draft' COMMENT 'Статус публикации',
 `is_in_menu` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'Показывать в главном меню',
 `is_in_footer` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'Показывать в футере',
 `is_homepage` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'Использовать как главную страницу',
 `sort_order` int unsigned NOT NULL DEFAULT '0' COMMENT 'Порядок сортировки в списках и меню',
 `views_count` int unsigned NOT NULL DEFAULT '0' COMMENT 'Счётчик просмотров (UPDATE pages SET views_count = views_count + 1)',
 `author_id` int unsigned DEFAULT NULL COMMENT 'ID автора из таблицы users',
 `editor_id` int unsigned DEFAULT NULL COMMENT 'ID последнего редактора',
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Дата создания',
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Дата последнего изменения',
 `published_at` datetime DEFAULT NULL COMMENT 'Дата публикации (для отложенного постинга)',
 `expires_at` datetime DEFAULT NULL COMMENT 'Срок актуальности (акции, временные страницы)',
 `deleted_at` datetime DEFAULT NULL COMMENT 'Дата удаления в корзину (NULL = не удалена)',
 `source_url` varchar(512) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uk_slug` (`slug`),
 KEY `idx_status` (`status`),
 KEY `idx_category` (`category`),
 KEY `idx_parent` (`parent_id`),
 KEY `idx_sort` (`sort_order`),
 KEY `idx_published` (`published_at`),
 KEY `idx_author` (`author_id`),
 KEY `idx_footer_menu` (`is_in_footer`,`is_in_menu`,`status`),
 KEY `idx_deleted` (`deleted_at`),
 KEY `idx_category_id` (`category_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Статические и контентные страницы сайта VikSale';

CREATE TABLE `reviews` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `seller_id` int unsigned NOT NULL,
 `buyer_id` int unsigned NOT NULL,
 `ad_id` int unsigned DEFAULT NULL,
 `conversation_id` int unsigned DEFAULT NULL,
 `deal_status` enum('completed','failed','discussed') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'completed',
 `rating` tinyint unsigned NOT NULL,
 `comment` text COLLATE utf8mb4_unicode_ci,
 `reply_text` text COLLATE utf8mb4_unicode_ci,
 `reply_at` datetime DEFAULT NULL,
 `moderation_status` enum('pending','processing','passed','failed','rejected') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'pending',
 `moderation_score` tinyint unsigned DEFAULT NULL,
 `moderation_reason` text COLLATE utf8mb4_unicode_ci,
 `moderation_ai_response` longtext COLLATE utf8mb4_unicode_ci,
 `is_hidden` tinyint(1) NOT NULL DEFAULT '0',
 `is_edited` tinyint(1) NOT NULL DEFAULT '0',
 `edited_at` datetime DEFAULT NULL,
 `moderated_by` int unsigned DEFAULT NULL,
 `moderated_at` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_buyer_seller_ad` (`buyer_id`,`seller_id`,`ad_id`),
 KEY `idx_seller_pub` (`seller_id`,`moderation_status`,`is_hidden`,`created_at`),
 KEY `idx_buyer` (`buyer_id`),
 KEY `idx_ad` (`ad_id`),
 KEY `idx_mod_status` (`moderation_status`,`created_at`),
 KEY `idx_rating` (`rating`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `search_suggestions` (
 `id` int NOT NULL AUTO_INCREMENT,
 `keyword` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `category_id` int NOT NULL,
 `popularity` int DEFAULT '1',
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `idx_keyword_category` (`keyword`,`category_id`),
 KEY `idx_keyword` (`keyword`),
 KEY `idx_popularity` (`popularity`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `settings` (
 `id` int NOT NULL AUTO_INCREMENT,
 `key` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
 `value` text COLLATE utf8mb4_unicode_ci,
 `type` enum('text','textarea','number','bool','json') COLLATE utf8mb4_unicode_ci DEFAULT 'text',
 `description` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `key` (`key`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_accounts` (
 `id` int NOT NULL AUTO_INCREMENT,
 `email` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
 `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `display_name` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `last_name` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `patronymic` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `phone` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `avatar` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_verified` tinyint(1) NOT NULL DEFAULT '0',
 `is_active` tinyint(1) NOT NULL DEFAULT '1',
 `seller_type` enum('private','company') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'private',
 `rating_avg` decimal(3,2) DEFAULT NULL,
 `rating_count` int unsigned NOT NULL DEFAULT '0',
 `reviews_count` int unsigned NOT NULL DEFAULT '0',
 `service_level` enum('none','green','red') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'none',
 `badge_reliable` tinyint(1) NOT NULL DEFAULT '0',
 `ban_reason` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `admin_notes` text COLLATE utf8mb4_unicode_ci,
 `verification_token` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `verification_token_expires` datetime DEFAULT NULL,
 `pending_email` varchar(120) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `password_reset_token` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `password_reset_expires` datetime DEFAULT NULL,
 `last_login_at` datetime DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `phone_verified_at` datetime DEFAULT NULL,
 `email_verified_at` datetime DEFAULT NULL,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uk_email` (`email`),
 KEY `idx_verification_token` (`verification_token`),
 KEY `idx_is_active` (`is_active`),
 KEY `idx_seller_type` (`seller_type`),
 KEY `idx_rating` (`rating_avg`,`rating_count`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_consents` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `consent_key` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
 `is_granted` tinyint(1) NOT NULL DEFAULT '0',
 `granted_at` datetime DEFAULT NULL,
 `revoked_at` datetime DEFAULT NULL,
 `ip_address` varchar(45) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `user_agent` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `source` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'profile',
 `doc_slug` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uk_user_consent` (`user_id`,`consent_key`),
 KEY `idx_consent_key` (`consent_key`),
 KEY `idx_is_granted` (`is_granted`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_consents_history` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `consent_key` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
 `is_granted` tinyint(1) NOT NULL DEFAULT '0',
 `ip_address` varchar(45) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `user_agent` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `source` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'profile',
 `doc_slug` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_user_consent` (`user_id`,`consent_key`),
 KEY `idx_consent_key` (`consent_key`),
 KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_slot_consumption` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `slot_id` int unsigned NOT NULL,
 `user_id` int unsigned NOT NULL,
 `ad_id` int unsigned NOT NULL,
 `consumed_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `refunded` tinyint(1) NOT NULL DEFAULT '0',
 `refunded_at` datetime DEFAULT NULL,
 `refund_reason` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 PRIMARY KEY (`id`),
 KEY `idx_slot` (`slot_id`),
 KEY `idx_ad` (`ad_id`),
 KEY `idx_user` (`user_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_slots` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `section` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'transport_light, transport_heavy, realty, jobs, services, products',
 `quantity` int unsigned NOT NULL DEFAULT '0' COMMENT 'сколько слотов куплено в этой партии',
 `used` int unsigned NOT NULL DEFAULT '0' COMMENT 'сколько уже израсходовано',
 `price_rub` decimal(10,2) NOT NULL DEFAULT '0.00',
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'ID заказа (ЮKassa или внутренний)',
 `purchased_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `expires_at` datetime NOT NULL COMMENT 'срок действия партии (30 дней с покупки)',
 `is_refunded` tinyint(1) NOT NULL DEFAULT '0',
 `refunded_at` datetime DEFAULT NULL,
 `refund_reason` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 PRIMARY KEY (`id`),
 KEY `idx_user_section` (`user_id`,`section`,`expires_at`),
 KEY `idx_expires` (`expires_at`),
 KEY `idx_order` (`order_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_subscription_history` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `subscription_id` int unsigned DEFAULT NULL,
 `action` enum('created','upgraded','downgraded','renewed','cancelled','expired','refunded') COLLATE utf8mb4_unicode_ci NOT NULL,
 `from_tier` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `to_tier` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `price_rub` decimal(10,2) NOT NULL DEFAULT '0.00',
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `note` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_user` (`user_id`),
 KEY `idx_action` (`action`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_subscriptions` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `tier` enum('basic','extended','maximum','ultra') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'basic',
 `source` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'paid' COMMENT 'paid, free_basic, first_wave, admin',
 `price_rub` decimal(10,2) NOT NULL DEFAULT '0.00',
 `started_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `paid_until` datetime DEFAULT NULL COMMENT 'оплаченный период (для FirstWave — сдвиг старта)',
 `ends_at` datetime DEFAULT NULL COMMENT 'когда заканчивается текущий период',
 `autoprolong_enabled` tinyint(1) NOT NULL DEFAULT '0',
 `autoprolong_next_at` datetime DEFAULT NULL,
 `autoprolong_failed` tinyint unsigned NOT NULL DEFAULT '0',
 `is_first_extended_used` tinyint(1) NOT NULL DEFAULT '0' COMMENT 'использована ли акция 745 ₽',
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `status` enum('active','expired','cancelled','pending') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'active',
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `badge_year` smallint unsigned DEFAULT NULL COMMENT 'год первого платного подключения — для значка «С ВикСейл с N года»',
 PRIMARY KEY (`id`),
 KEY `idx_user` (`user_id`,`status`),
 KEY `idx_ends` (`status`,`ends_at`),
 KEY `idx_tier` (`tier`,`status`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `user_wallet` (
 `user_id` int unsigned NOT NULL,
 `money_kop` bigint NOT NULL DEFAULT '0' COMMENT 'деньги в копейках (только для оплаты услуг сайта)',
 `advance_result_kop` bigint NOT NULL DEFAULT '0' COMMENT 'Аванс за результат (этап 2)',
 `total_topup_kop` bigint NOT NULL DEFAULT '0' COMMENT 'сумма всех пополнений за всё время',
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `users` (
 `id` int NOT NULL AUTO_INCREMENT,
 `username` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL,
 `email` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
 `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `role` enum('admin','editor','user') COLLATE utf8mb4_unicode_ci DEFAULT 'user',
 `is_active` tinyint(1) DEFAULT '1',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `phone` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `name` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `avatar` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `city` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_vip` tinyint(1) DEFAULT '0',
 `status` enum('active','banned','pending') COLLATE utf8mb4_unicode_ci DEFAULT 'active',
 PRIMARY KEY (`id`),
 UNIQUE KEY `username` (`username`),
 UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_auth_failures` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `subject_hash` char(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'HMAC(phone | email | device_id)',
 `subject_type` enum('phone','email','device','ip') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'phone',
 `ip` varbinary(16) DEFAULT NULL,
 `purpose` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'sms_code',
 `attempts` int unsigned NOT NULL DEFAULT '1',
 `first_failure_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `last_failure_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `reset_at` datetime DEFAULT NULL COMMENT 'после этой даты счётчик можно сбросить',
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_subject_purpose` (`subject_hash`,`purpose`),
 KEY `idx_reset` (`reset_at`),
 KEY `idx_ip` (`ip`,`last_failure_at`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_message_metadata` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `message_id` int unsigned NOT NULL,
 `conversation_id` int unsigned NOT NULL,
 `sender_id` int unsigned NOT NULL,
 `recipient_id` int unsigned NOT NULL,
 `ip_bin` varbinary(16) DEFAULT NULL,
 `user_agent` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `body_length` int unsigned NOT NULL DEFAULT '0',
 `sent_at` datetime NOT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uk_message` (`message_id`),
 KEY `idx_sent_at` (`sent_at`),
 KEY `idx_sender_sent` (`sender_id`,`sent_at`),
 KEY `idx_conv` (`conversation_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_phone_checks` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `phone_hash` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
 `phone_type` enum('mobile','virtual','landline','unknown') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'unknown',
 `country_code` varchar(4) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `operator` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `raw_json` text COLLATE utf8mb4_unicode_ci,
 `checked_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `expires_at` datetime NOT NULL COMMENT 'кэш TTL',
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_phone` (`phone_hash`),
 KEY `idx_expires` (`expires_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_sms_log` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned DEFAULT NULL,
 `phone_norm` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'нормализованный номер (E.164)',
 `phone_hash` char(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'HMAC(phone) для приватности',
 `ip` varbinary(16) DEFAULT NULL,
 `purpose` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'register' COMMENT 'register|login|verify|reset',
 `code_hash` char(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'HMAC введённого кода',
 `smsc_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'ID сообщения от smsc.ru',
 `smsc_status` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `smsc_cost` decimal(8,4) DEFAULT NULL,
 `success` tinyint(1) NOT NULL DEFAULT '0',
 `error_code` int DEFAULT NULL,
 `error_message` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_phone_time` (`phone_hash`,`created_at`),
 KEY `idx_ip_time` (`ip`,`created_at`),
 KEY `idx_user` (`user_id`,`created_at`),
 KEY `idx_smsc_id` (`smsc_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_trial_boost` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `listing_id` int unsigned NOT NULL,
 `person_key` char(64) COLLATE utf8mb4_unicode_ci NOT NULL,
 `status` enum('offered','queued','active','done','expired') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'offered',
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `offered_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `offered_until` datetime NOT NULL,
 `starts_at` datetime DEFAULT NULL,
 `ends_at` datetime DEFAULT NULL,
 `stats_sent` tinyint(1) NOT NULL DEFAULT '0',
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_user` (`user_id`),
 KEY `idx_person` (`person_key`),
 KEY `idx_status` (`status`,`starts_at`),
 KEY `idx_listing` (`listing_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_useful_action_events` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `action_key` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
 `dedup_key` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
 `amount` int unsigned NOT NULL DEFAULT '0',
 `skip_reason` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_action` (`user_id`,`action_key`,`dedup_key`),
 KEY `idx_user_month` (`user_id`,`created_at`),
 KEY `idx_action` (`action_key`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_useful_action_month` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `month` char(7) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'YYYY-MM',
 `earned` int unsigned NOT NULL DEFAULT '0',
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_user_month` (`user_id`,`month`),
 KEY `idx_month` (`month`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vs_verifications` (
 `id` int unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `type` enum('business','private') COLLATE utf8mb4_unicode_ci NOT NULL,
 `status` enum('pending','verified','failed','manual','revoked') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'pending',
 `badge` tinyint(1) NOT NULL DEFAULT '0',
 `seller_kind` enum('ul','ip','npd') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `inn` varchar(12) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `inn_hash` char(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `ogrn` varchar(15) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `fail_reason` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `source` enum('egrul_egrip','npd_status','internal','admin') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'internal',
 `raw_summary` text COLLATE utf8mb4_unicode_ci,
 `attempts` tinyint unsigned NOT NULL DEFAULT '0',
 `next_try_at` datetime DEFAULT NULL,
 `checked_at` datetime DEFAULT NULL,
 `valid_until` datetime DEFAULT NULL,
 `decided_by` int unsigned DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 UNIQUE KEY `uniq_user_type` (`user_id`,`type`),
 KEY `idx_status` (`status`),
 KEY `idx_valid` (`valid_until`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `wallet_transactions` (
 `id` bigint unsigned NOT NULL AUTO_INCREMENT,
 `user_id` int unsigned NOT NULL,
 `kind` enum('topup','payment','refund','advance_in','advance_out','manual') COLLATE utf8mb4_unicode_ci NOT NULL,
 `amount_kop` bigint NOT NULL COMMENT 'положительное — зачисление, отрицательное — списание',
 `balance_after_kop` bigint DEFAULT NULL,
 `description` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `order_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `receipt_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (`id`),
 KEY `idx_user` (`user_id`,`created_at`),
 KEY `idx_kind` (`kind`),
 KEY `idx_order` (`order_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_field_categories` (
 `field_id` int NOT NULL,
 `category_id` int NOT NULL,
 PRIMARY KEY (`field_id`,`category_id`),
 KEY `category_id` (`category_id`),
 CONSTRAINT `ad_field_categories_ibfk_1` FOREIGN KEY (`field_id`) REFERENCES `ad_fields` (`id`) ON DELETE CASCADE,
 CONSTRAINT `ad_field_categories_ibfk_2` FOREIGN KEY (`category_id`) REFERENCES `ad_categories` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `ad_field_options` (
 `id` int NOT NULL AUTO_INCREMENT,
 `field_id` int NOT NULL,
 `value` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `parent_value` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `label` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `sort_order` int NOT NULL DEFAULT '0',
 PRIMARY KEY (`id`),
 KEY `idx_field_parent` (`field_id`,`parent_value`),
 CONSTRAINT `ad_field_options_ibfk_1` FOREIGN KEY (`field_id`) REFERENCES `ad_fields` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_admin_roles (
  admin_id    INT UNSIGNED NOT NULL,
  role        ENUM('owner','admin','accountant','moderator','support','editor','ads') NOT NULL,
  created_by  INT UNSIGNED NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_rate_hits (          -- ограничение частоты действий (vslRate)
  id   BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  k    VARCHAR(96) NOT NULL,
  at   DATETIME NOT NULL,
  KEY k_at (k, at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_dash_login_fail (
  k_hash        CHAR(64) NOT NULL,
  fails         TINYINT UNSIGNED NOT NULL DEFAULT 0,
  blocked_until DATETIME NULL,
  last_at       DATETIME NOT NULL,
  PRIMARY KEY (k_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_dash_login_codes (
  admin_id      INT UNSIGNED NOT NULL,
  scope         ENUM('admin','journal','accounting','login','confirm') NOT NULL,   -- login — код при входе; confirm — подтверждение важного действия
  code_hash     CHAR(64)     NOT NULL,
  expires_at    DATETIME     NOT NULL,
  tries         TINYINT UNSIGNED NOT NULL DEFAULT 0,
  blocked_until DATETIME     NULL,
  sent_at       DATETIME     NOT NULL,
  PRIMARY KEY (admin_id, scope)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_dash_log (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  admin_id    INT UNSIGNED NOT NULL,
  role        VARCHAR(16)  NOT NULL,
  action      VARCHAR(48)  NOT NULL,
  target      VARCHAR(160) NOT NULL DEFAULT '',
  meta_json   JSON NULL,
  ip_h        BINARY(8)    NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id), KEY ix_time (created_at), KEY ix_admin (admin_id, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_sec_sessions (
  sid_h       CHAR(64)      NOT NULL,
  admin_id    INT UNSIGNED  NOT NULL,
  role        VARCHAR(16)   NOT NULL,
  device      VARCHAR(80)   NOT NULL,
  ip_mask     VARCHAR(48)   NOT NULL,
  started_at  DATETIME      NOT NULL,
  last_at     DATETIME      NOT NULL,
  last_page   VARCHAR(64)   NULL,                    -- ключ раздела меню (без адресов и параметров)
  killed_at   DATETIME      NULL,
  killed_by   INT UNSIGNED  NULL,
  PRIMARY KEY (sid_h), KEY ix_admin (admin_id, killed_at), KEY ix_last (last_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_reg_codes (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  channel     ENUM('sms','email') NOT NULL,
  target_hash CHAR(64) NOT NULL COMMENT 'HMAC номера или адреса',
  sess_hash   CHAR(64) NOT NULL COMMENT 'HMAC сессии: код подходит только в той вкладке, где запрошен',
  ip_hash     CHAR(64) NULL,
  code_hash   CHAR(64) NOT NULL COMMENT 'HMAC(код|сессия)',
  attempts    TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'неверных вводов, максимум 5',
  status      ENUM('sent','used','expired','locked','failed') NOT NULL DEFAULT 'sent',
  expires_at  DATETIME NOT NULL COMMENT 'UTC, +10 минут',
  created_at  DATETIME NOT NULL COMMENT 'UTC',
  used_at     DATETIME NULL,
  KEY ix_target_time (target_hash, created_at),
  KEY ix_sess (sess_hash, channel, status),
  KEY ix_ip_time (ip_hash, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Пакет 47 (18.10): коды регистрации SMS/e-mail';

CREATE TABLE IF NOT EXISTS vs_client_rate_hits (          -- ограничение частоты действий (vslRate)
  id   BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  k    VARCHAR(96) NOT NULL,
  at   DATETIME NOT NULL,
  KEY k_at (k, at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_lk_audit (           -- журнал важных действий пользователя в ЛК (vslAudit)
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id     BIGINT UNSIGNED NOT NULL,
  action      VARCHAR(64) NOT NULL,
  meta        JSON NULL,
  ip          VARBINARY(16) NULL,
  created_at  DATETIME NOT NULL,
  KEY by_user (user_id, created_at),
  KEY by_time (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_addad_drafts (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     BIGINT UNSIGNED NOT NULL,
  listing_id  BIGINT UNSIGNED NULL,               -- черновик правок существующего объявления (NULL — новое)
  kind        ENUM('draft','wholesale_tpl') NOT NULL DEFAULT 'draft',
  data        MEDIUMTEXT NOT NULL,                 -- JSON, ≤ 64 КБ (проверяет API)
  created_at  DATETIME NOT NULL,                   -- UTC
  updated_at  DATETIME NOT NULL,                   -- UTC
  PRIMARY KEY (id),
  KEY idx_user (user_id, kind, updated_at),
  KEY idx_listing (listing_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_consents (                 -- журнал согласий (В.3): дата, время, IP, версия текста
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id       BIGINT UNSIGNED NULL,          -- NULL до регистрации (cookie-баннер)
  type          ENUM('terms_privacy','marketing','publication','cookie_analytics','seller_offers','saved_search','seller_news','terms','pd_processing') NOT NULL,
  action        ENUM('given','withdrawn') NOT NULL,
  doc_version   VARCHAR(32) NOT NULL,          -- версия текста документа, напр. '2026-10-10'
  details       JSON NULL,                     -- для publication: {"name":1,"city":1,"photo":1,"phone":0}
  ip            VARBINARY(16) NOT NULL,        -- INET6_ATON()
  user_agent    VARCHAR(255) NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (user_id, type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_legal_versions (
  slug          VARCHAR(48)  NOT NULL,                 -- agreement | personal-data-consent | marketing-consent | privacy-policy …
  version       VARCHAR(20)  NOT NULL,                 -- '2026-10-20' — то же значение, что пишется в vs_consents.doc_version
  sha256        CHAR(64)     NOT NULL,                 -- контроль: текст не менялся задним числом
  title         VARCHAR(160) NOT NULL,
  body          MEDIUMTEXT   NOT NULL,                 -- полный текст редакции (простой текст)
  published_at  DATETIME     NOT NULL,                 -- UTC
  created_by    INT UNSIGNED NULL,
  PRIMARY KEY (slug, version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_phone_quarantine (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  phone_hash  CHAR(64) NOT NULL,                 -- отпечаток номера (kind='phone') или e-mail (kind='email')
  kind        ENUM('phone','email') NOT NULL DEFAULT 'phone',
  user_id     BIGINT UNSIGNED NOT NULL,          -- чей профиль (свой профиль карантин не блокирует)
  reason      ENUM('deleted','blocked') NOT NULL,
  `until`       DATETIME NOT NULL,                 -- UTC: дата удаления/блокировки + 90 дней
  created_at  DATETIME NOT NULL,                 -- UTC
  UNIQUE KEY one_row (phone_hash, user_id, reason),
  KEY by_hash (phone_hash, `until`),
  KEY by_until (`until`),
  KEY by_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE vs_addad_photos (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id BIGINT UNSIGNED NOT NULL,
    draft_id BIGINT UNSIGNED NOT NULL,
    upload_nonce CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    file VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    file_sha256 CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    listing_id BIGINT UNSIGNED NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_upload_nonce (user_id,upload_nonce),
    UNIQUE KEY uq_private_file (file),
    KEY idx_user_draft (user_id,draft_id,listing_id),
    KEY idx_orphan (listing_id,created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE vs_addad_creation_receipts (
    user_id BIGINT UNSIGNED NOT NULL,
    create_nonce CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    draft_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (user_id,create_nonce),
    UNIQUE KEY uq_receipt_draft (draft_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

ALTER TABLE `user_accounts` ADD COLUMN `phone_unverified` VARCHAR(16) NULL DEFAULT NULL;

ALTER TABLE `user_accounts` ADD COLUMN `email_norm_hash` CHAR(64) NULL,
  ADD KEY `ix_user_accounts_email_norm` (`email_norm_hash`);

ALTER TABLE `user_accounts` ADD COLUMN `public_id` INT UNSIGNED NULL DEFAULT NULL,
  ADD UNIQUE KEY `uq_user_accounts_public_id` (`public_id`);

ALTER TABLE vs_addad_drafts
    ADD COLUMN create_nonce CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NULL,
    ADD UNIQUE KEY uq_user_create_nonce (user_id,create_nonce);
