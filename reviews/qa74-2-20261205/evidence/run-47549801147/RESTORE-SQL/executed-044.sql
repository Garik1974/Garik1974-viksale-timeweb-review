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
