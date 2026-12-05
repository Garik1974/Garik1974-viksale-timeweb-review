CREATE TABLE IF NOT EXISTS vs_sec_pwver (
  admin_id    INT UNSIGNED  NOT NULL,
  ver         INT UNSIGNED  NOT NULL DEFAULT 1,
  changed_at  DATETIME      NOT NULL,
  PRIMARY KEY (admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
