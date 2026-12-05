CREATE TABLE IF NOT EXISTS vs_sec_ack (
  admin_id    INT UNSIGNED  NOT NULL,
  version     VARCHAR(24)   NOT NULL,
  at          DATETIME      NOT NULL,
  ip          VARCHAR(45)   NOT NULL,
  device      VARCHAR(80)   NOT NULL,
  PRIMARY KEY (admin_id, version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
