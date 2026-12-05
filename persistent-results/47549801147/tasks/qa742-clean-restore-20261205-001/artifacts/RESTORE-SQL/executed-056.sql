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
