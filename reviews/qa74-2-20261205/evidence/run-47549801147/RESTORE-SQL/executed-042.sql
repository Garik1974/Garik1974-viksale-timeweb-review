CREATE TABLE IF NOT EXISTS vs_dash_devices (
  admin_id   INT UNSIGNED NOT NULL,
  dev_hash   CHAR(64)     NOT NULL,
  device     VARCHAR(80)  NOT NULL,
  first_at   DATETIME     NOT NULL,
  last_at    DATETIME     NOT NULL,
  PRIMARY KEY (admin_id, dev_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
