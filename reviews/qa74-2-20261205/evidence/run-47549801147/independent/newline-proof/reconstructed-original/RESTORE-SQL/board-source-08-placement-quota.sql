-- ВикСейл ТЗ v7–v7.5: 2.7, исходное определение vs_placement_quota, строки 1252–1278.
CREATE TABLE vs_placement_quota (          -- журнал размещений (скользящее окно), а не счётчик
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id       BIGINT UNSIGNED NOT NULL,
  listing_id    BIGINT UNSIGNED NOT NULL,
  person_key    CHAR(64) NULL,               -- «один продавец — один лимит» (см. 3.2.9)
  profile_type  ENUM('private','business') NOT NULL,
  limit_key     VARCHAR(120) NOT NULL,       -- строка §10
  item_kind     VARCHAR(120) NULL,
  group_cap     VARCHAR(32)  NULL,           -- services_total / parts_total
  biz_group     VARCHAR(32)  NULL,
  price_group   VARCHAR(32)  NULL,
  source        ENUM('free','launch_private','launch_biz','vip_extra','ultra_extra','slot','single','ppr','lost_found','resume') NOT NULL,
  slot_package_id BIGINT UNSIGNED NULL,
  order_id      BIGINT UNSIGNED NULL,        -- разовое размещение
  status        ENUM('reserved','used','released') NOT NULL DEFAULT 'reserved',
                -- reserved: подано на модерацию; used: опубликовано; released: отклонено/черновик
  launch_period TINYINT(1) NOT NULL DEFAULT 0,  -- размещение в период запуска (не считается после 01.06.2027)
  published_at  DATETIME NULL,
  counts_until  DATETIME NULL,               -- published_at + days (30 или 365)
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY win_row  (user_id, limit_key, status, counts_until),
  KEY win_kind (user_id, limit_key, item_kind, status, counts_until),
  KEY win_cap  (user_id, group_cap, status, counts_until),
  KEY win_biz  (user_id, biz_group, status, counts_until),
  KEY win_src  (user_id, source, status, counts_until),
  KEY (listing_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
