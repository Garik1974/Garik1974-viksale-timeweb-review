-- Canonical notification table from Claude core_base_install.sql. Do not reuse legacy notifications.user_id.
CREATE TABLE IF NOT EXISTS vs_notifications (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id     BIGINT UNSIGNED NOT NULL,
  type        VARCHAR(48) NOT NULL,            -- коды из раздела 6
  title       VARCHAR(160) NOT NULL,
  body        TEXT NOT NULL,
  link        VARCHAR(255) NULL,
  is_read     TINYINT(1) NOT NULL DEFAULT 0,
  email_sent  TINYINT(1) NOT NULL DEFAULT 0,
  dedup_key   VARCHAR(120) NOT NULL,           -- чтобы одно и то же не слать дважды
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY (dedup_key),
  KEY (user_id, is_read, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
GRANT SELECT (id,user_id,type,title,body,link,is_read,created_at), UPDATE (is_read)
  ON viksale_board_20261115.vs_notifications TO 'vs_new_board_client'@'127.0.0.1';
GRANT INSERT (user_id,type,title,body,dedup_key,created_at)
  ON viksale_board_20261115.vs_notifications TO 'vs_new_board_staff'@'127.0.0.1';
