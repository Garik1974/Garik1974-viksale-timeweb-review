CREATE TABLE IF NOT EXISTS vs_sec_owner_reset (
  id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  owner_id    INT UNSIGNED  NOT NULL,
  by_id       INT UNSIGNED  NOT NULL,
  new_hash    VARCHAR(255)  NOT NULL,                -- password_hash() нового пароля
  cancel_h    CHAR(64)      NOT NULL,
  status      ENUM('wait','applied','cancelled','expired') NOT NULL DEFAULT 'wait',
  created_at  DATETIME      NOT NULL,
  apply_at    DATETIME      NOT NULL,                -- created_at + 1 час
  done_at     DATETIME      NULL,
  done_note   VARCHAR(120)  NULL,
  PRIMARY KEY (id), KEY ix_status (status, apply_at), UNIQUE KEY uq_cancel (cancel_h)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
