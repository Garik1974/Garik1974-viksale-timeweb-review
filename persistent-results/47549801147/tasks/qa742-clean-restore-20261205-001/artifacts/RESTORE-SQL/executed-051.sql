CREATE TABLE IF NOT EXISTS vs_sec_geo (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  at          DATETIME      NOT NULL,
  admin_id    INT UNSIGNED  NOT NULL,
  role        VARCHAR(16)   NOT NULL,
  sid_h       CHAR(64)      NOT NULL,
  why         ENUM('login','tick','ip_change') NOT NULL,
  ip          VARCHAR(45)   NOT NULL,
  country     CHAR(2)       NULL,
  country_t   VARCHAR(60)   NULL,
  region      VARCHAR(80)   NULL,
  city        VARCHAR(80)   NULL,
  asn         INT UNSIGNED  NULL,
  provider    VARCHAR(120)  NULL,
  device      VARCHAR(80)   NOT NULL,                -- браузер, система
  fp          CHAR(16)      NOT NULL,                -- отпечаток устройства: HMAC(метка устройства + браузер), 16 знаков
  flags       VARCHAR(40)   NULL,                    -- tor | vpn | new_country | new_device (через запятую)
  PRIMARY KEY (id), KEY ix_admin (admin_id, at), KEY ix_sid (sid_h, at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
