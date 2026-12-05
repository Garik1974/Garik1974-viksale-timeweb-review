CREATE TABLE IF NOT EXISTS vs_dash_owner_audit (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  admin_id    INT UNSIGNED NOT NULL,
  role        VARCHAR(16)  NOT NULL,
  at          DATETIME     NOT NULL,                     -- UTC
  ip_mask     VARCHAR(48)  NOT NULL,                     -- 95.31.18.*** (последняя часть скрыта)
  device      VARCHAR(80)  NOT NULL,                     -- «Chrome, Windows»
  section     VARCHAR(32)  NOT NULL,                     -- ключ раздела меню
  action      VARCHAR(16)  NOT NULL,                     -- login | logout | view | change | export | reveal | code_sent | code_ok | code_fail
  target      VARCHAR(200) NOT NULL DEFAULT '',
  before_json JSON NULL, after_json JSON NULL,           -- было → стало (секреты — только маской)
  prev_hash   CHAR(64)     NOT NULL,
  hash        CHAR(64)     NOT NULL,
  PRIMARY KEY (id), KEY ix_at (at), KEY ix_admin (admin_id, id), KEY ix_sec (section, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
