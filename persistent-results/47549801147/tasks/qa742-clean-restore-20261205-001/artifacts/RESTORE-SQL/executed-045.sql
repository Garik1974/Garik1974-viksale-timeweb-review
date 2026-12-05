CREATE TABLE IF NOT EXISTS vs_dash_login_fail (
  k_hash        CHAR(64) NOT NULL,
  fails         TINYINT UNSIGNED NOT NULL DEFAULT 0,
  blocked_until DATETIME NULL,
  last_at       DATETIME NOT NULL,
  PRIMARY KEY (k_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
