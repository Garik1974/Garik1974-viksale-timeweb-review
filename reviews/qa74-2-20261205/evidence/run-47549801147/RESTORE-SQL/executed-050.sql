CREATE TABLE IF NOT EXISTS vs_sec_events (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  at          DATETIME      NOT NULL,
  kind        VARCHAR(24)   NOT NULL,                -- user_probe | no_staff | no_pass | night | kick | kick_all | lock_all | central | owner_reset | export_deny | sms
  admin_id    INT UNSIGNED  NULL,
  user_id     BIGINT UNSIGNED NULL,                  -- пользователь сайта (если запрос пришёл с его сессией)
  ip_mask     VARCHAR(48)   NOT NULL,
  device      VARCHAR(80)   NOT NULL,
  path_key    VARCHAR(64)   NULL,                    -- «admin2», «api-admin», «admin-old» — без параметров
  note        VARCHAR(200)  NULL,
  PRIMARY KEY (id), KEY ix_kind (kind, at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
