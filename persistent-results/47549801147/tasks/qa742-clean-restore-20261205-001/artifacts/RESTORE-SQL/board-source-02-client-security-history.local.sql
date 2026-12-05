-- Source: package 16, security_install.sql, 16.10.2026. Native CREATE statements only.
-- Prepare only. This schema does not activate tracking or advertise history coverage.

CREATE TABLE IF NOT EXISTS vs_user_sessions (       -- сеансы входа (одна строка = один вход на устройстве)
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id       BIGINT UNSIGNED NOT NULL,
  sid_hash      CHAR(64) NOT NULL,                  -- sha256(случайный токен в $_SESSION['vss_token']) — переживает session_regenerate_id
  remember      TINYINT(1) NOT NULL DEFAULT 0,      -- вход с галочкой «Запомнить меня» (30 дней)
  remember_ref  BIGINT UNSIGNED NULL,               -- id строки токена «Запомнить меня» на сайте (АДАПТЕР)
  device_type   ENUM('desktop','mobile','tablet','app') NOT NULL DEFAULT 'desktop',
  browser       VARCHAR(40) NULL,                   -- «Chrome», «Safari», «Яндекс Браузер» — без версии
  os            VARCHAR(40) NULL,                   -- «Windows», «Android», «iOS»
  city          VARCHAR(80) NULL,                   -- примерно, по локальной базе IP (ТЗ v7 3.13)
  ip            VARBINARY(16) NULL,                 -- для разбора инцидентов; наружу — только маска своего текущего
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_seen     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  revoked_at    DATETIME NULL,
  revoked_by    ENUM('user','not_me','end_others','admin','logout','expired') NULL,
  UNIQUE KEY (sid_hash),
  KEY (user_id, revoked_at, last_seen)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_login_log (           -- история входов (показываем 90 дней, храним 1 год — M1 RETENTION.md, «Журнал входов»)
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id       BIGINT UNSIGNED NOT NULL,
  session_id    BIGINT UNSIGNED NULL,               -- vs_user_sessions.id (для успешных)
  method        ENUM('phone_call','email_code','remember','admin') NOT NULL,
  result        ENUM('ok','fail') NOT NULL,
  device_type   ENUM('desktop','mobile','tablet','app') NOT NULL DEFAULT 'desktop',
  browser       VARCHAR(40) NULL,
  os            VARCHAR(40) NULL,
  city          VARCHAR(80) NULL,
  ip            VARBINARY(16) NULL,
  is_new_device TINYINT(1) NOT NULL DEFAULT 0,      -- для плашки «Был вход с нового устройства»
  seen_ok       TINYINT(1) NOT NULL DEFAULT 0,      -- пользователь нажал «Да, это я»
  flagged       TINYINT(1) NOT NULL DEFAULT 0,      -- пользователь нажал «Это не я»
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
