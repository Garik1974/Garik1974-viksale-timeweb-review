CREATE TABLE IF NOT EXISTS vs_sec_links (
  link_h      CHAR(64)      NOT NULL,
  kind        ENUM('lock_all','cancel_reset') NOT NULL,
  for_role    VARCHAR(16)   NOT NULL,                -- owner | accountant — кому ушло письмо
  ref_id      INT UNSIGNED  NULL,
  expires_at  DATETIME      NOT NULL,
  used_at     DATETIME      NULL,
  PRIMARY KEY (link_h), KEY ix_exp (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
