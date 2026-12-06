-- Exact selected CREATE statements only; no seed, whole-installer import or optional photo table.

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

CREATE TABLE IF NOT EXISTS vs_listing_ext (
  listing_id        BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  user_id           BIGINT UNSIGNED NOT NULL,
  seller_kind       ENUM('own','resale','manufacturer') NOT NULL DEFAULT 'own',
                    -- «Продаю своё» / «Товар приобретён на продажу» / «От производителя» (#m-seller-type)
  limit_key         VARCHAR(120) NOT NULL,   -- ключ строки private_limits (слаг подкатегории)
  item_kind         VARCHAR(120) NULL,       -- вид товара внутри подкатегории (kinds)
  price_group       VARCHAR(32)  NULL,       -- transport_light/.../goods
  biz_group         VARCHAR(32)  NULL,       -- transport/realty/jobs/services/goods
  launch_group      VARCHAR(32)  NULL,       -- goods/services/transport/realty/jobs_vacancy/jobs_resume/lost_found
  vehicle_key_hash  CHAR(64) NULL,           -- HMAC(VIN | номер рамы | госномер)
  realty_key_hash   CHAR(64) NULL,           -- HMAC(кадастровый номер | нормализованный адрес)
  photos_limit      TINYINT UNSIGNED NOT NULL DEFAULT 10,   -- 10/15/20/25 (купленное; VIP — на лету)
  video_slots_paid  TINYINT UNSIGNED NOT NULL DEFAULT 1,    -- 1 + купленное (не больше 3)
  published_in_launch TINYINT(1) NOT NULL DEFAULT 0,        -- опубликовано в период запуска
  placement_source  ENUM('free','launch_private','launch_biz','vip_extra','ultra_extra','slot','single','ppr','lost_found','resume')
                    NULL,
  first_published_at DATETIME NULL,
  updated_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  KEY (user_id),
  KEY (vehicle_key_hash),
  KEY (realty_key_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_dash_ad_src (
  ad_id      BIGINT UNSIGNED  NOT NULL,
  user_id    BIGINT UNSIGNED  NOT NULL,
  net_h      BINARY(8)        NOT NULL,
  created_at DATETIME         NOT NULL,
  PRIMARY KEY (ad_id), KEY ix_net (created_at, net_h), KEY ix_user (created_at, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
