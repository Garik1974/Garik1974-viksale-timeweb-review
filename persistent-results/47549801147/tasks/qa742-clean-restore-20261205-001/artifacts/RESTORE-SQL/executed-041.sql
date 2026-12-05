CREATE TABLE IF NOT EXISTS vs_admin_roles (
  admin_id    INT UNSIGNED NOT NULL,
  role        ENUM('owner','admin','accountant','moderator','support','editor','ads') NOT NULL,
  created_by  INT UNSIGNED NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
