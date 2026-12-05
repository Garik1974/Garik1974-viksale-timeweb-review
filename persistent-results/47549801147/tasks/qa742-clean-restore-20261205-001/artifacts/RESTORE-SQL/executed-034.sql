CREATE TABLE IF NOT EXISTS vs_settings (
  k VARCHAR(190) NOT NULL PRIMARY KEY,
  v JSON NOT NULL,
  updated_by BIGINT UNSIGNED NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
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
CREATE TABLE IF NOT EXISTS vs_rate_hits (          -- ограничение частоты действий (vslRate)
  id   BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  k    VARCHAR(96) NOT NULL,
  at   DATETIME NOT NULL,
  KEY k_at (k, at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS vs_business_cards (
  user_id        BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  name           VARCHAR(80)  NULL,
  about          TEXT         NULL,                  -- без контактов и ссылок (Требования к услугам п. 10.1), выводится только экранированным
  logo           VARCHAR(64)  NULL,                  -- имя файла от vslImage() (WebP, случайное)
  cover          VARCHAR(64)  NULL,
  hours          JSON         NULL,                  -- {"wd":{"on":true,"from":"09:00","to":"18:00"},"sat":{...},"sun":{...}}
  area_kind      ENUM('office','city','region','russia','online') NOT NULL DEFAULT 'city',
  area_text      VARCHAR(120) NULL,
  slug           VARCHAR(40)  NULL,                  -- короткий адрес /shop/имя (право подписки short_url), выдаёт админка; только vslbShortSlugOk(): a-z0-9-, 3–40, начало и конец — буква (16.10)
  status         ENUM('empty','moderation','ok','rejected') NOT NULL DEFAULT 'empty',
  reject_reason  VARCHAR(255) NULL,
  updated_at     DATETIME NOT NULL,
  UNIQUE KEY uq_slug (slug),
  KEY k_status (status, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
