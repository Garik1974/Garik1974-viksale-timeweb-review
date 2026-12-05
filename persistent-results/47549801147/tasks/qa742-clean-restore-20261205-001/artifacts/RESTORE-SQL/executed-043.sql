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
