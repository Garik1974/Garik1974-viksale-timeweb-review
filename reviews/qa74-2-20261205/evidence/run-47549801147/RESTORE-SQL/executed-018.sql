-- Canonical listing extension from the approved board core.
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
