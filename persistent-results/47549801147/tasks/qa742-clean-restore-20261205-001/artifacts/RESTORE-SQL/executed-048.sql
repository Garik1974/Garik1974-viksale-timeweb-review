CREATE TABLE IF NOT EXISTS vs_dash_staff (
  admin_id    INT UNSIGNED NOT NULL,
  email       VARCHAR(190) NULL,
  prefs_json  JSON NULL,                                 -- {"theme":"light","dim":"2"}
  updated_by  INT UNSIGNED NULL, updated_at DATETIME NULL,
  PRIMARY KEY (admin_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
