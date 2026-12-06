-- QA746 test assembly: exact CREATE blocks from pinned authorized QA73 native schema.

CREATE TABLE IF NOT EXISTS vs_reg_codes (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  channel     ENUM('sms','email') NOT NULL,
  target_hash CHAR(64) NOT NULL COMMENT 'HMAC номера или адреса',
  sess_hash   CHAR(64) NOT NULL COMMENT 'HMAC сессии: код подходит только в той вкладке, где запрошен',
  ip_hash     CHAR(64) NULL,
  code_hash   CHAR(64) NOT NULL COMMENT 'HMAC(код|сессия)',
  attempts    TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'неверных вводов, максимум 5',
  status      ENUM('sent','used','expired','locked','failed') NOT NULL DEFAULT 'sent',
  expires_at  DATETIME NOT NULL COMMENT 'UTC, +10 минут',
  created_at  DATETIME NOT NULL COMMENT 'UTC',
  used_at     DATETIME NULL,
  KEY ix_target_time (target_hash, created_at),
  KEY ix_sess (sess_hash, channel, status),
  KEY ix_ip_time (ip_hash, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Пакет 47 (18.10): коды регистрации SMS/e-mail';

CREATE TABLE IF NOT EXISTS vs_lk_audit (           -- журнал важных действий пользователя в ЛК (vslAudit)
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id     BIGINT UNSIGNED NOT NULL,
  action      VARCHAR(64) NOT NULL,
  meta        JSON NULL,
  ip          VARBINARY(16) NULL,
  created_at  DATETIME NOT NULL,
  KEY by_user (user_id, created_at),
  KEY by_time (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_consents (                 -- журнал согласий (В.3): дата, время, IP, версия текста
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id       BIGINT UNSIGNED NULL,          -- NULL до регистрации (cookie-баннер)
  type          ENUM('terms_privacy','marketing','publication','cookie_analytics','seller_offers','saved_search','seller_news','terms','pd_processing') NOT NULL,
  action        ENUM('given','withdrawn') NOT NULL,
  doc_version   VARCHAR(32) NOT NULL,          -- версия текста документа, напр. '2026-10-10'
  details       JSON NULL,                     -- для publication: {"name":1,"city":1,"photo":1,"phone":0}
  ip            VARBINARY(16) NOT NULL,        -- INET6_ATON()
  user_agent    VARCHAR(255) NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (user_id, type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_legal_versions (
  slug          VARCHAR(48)  NOT NULL,                 -- agreement | personal-data-consent | marketing-consent | privacy-policy …
  version       VARCHAR(20)  NOT NULL,                 -- '2026-10-20' — то же значение, что пишется в vs_consents.doc_version
  sha256        CHAR(64)     NOT NULL,                 -- контроль: текст не менялся задним числом
  title         VARCHAR(160) NOT NULL,
  body          MEDIUMTEXT   NOT NULL,                 -- полный текст редакции (простой текст)
  published_at  DATETIME     NOT NULL,                 -- UTC
  created_by    INT UNSIGNED NULL,
  PRIMARY KEY (slug, version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_phone_quarantine (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  phone_hash  CHAR(64) NOT NULL,                 -- отпечаток номера (kind='phone') или e-mail (kind='email')
  kind        ENUM('phone','email') NOT NULL DEFAULT 'phone',
  user_id     BIGINT UNSIGNED NOT NULL,          -- чей профиль (свой профиль карантин не блокирует)
  reason      ENUM('deleted','blocked') NOT NULL,
  `until`       DATETIME NOT NULL,                 -- UTC: дата удаления/блокировки + 90 дней
  created_at  DATETIME NOT NULL,                 -- UTC
  UNIQUE KEY one_row (phone_hash, user_id, reason),
  KEY by_hash (phone_hash, `until`),
  KEY by_until (`until`),
  KEY by_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
