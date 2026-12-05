-- Original DDL and region policy from city_suggest_install.sql and settlements_install.sql.
-- Subset for the draft settlement picker. The legacy numeric-city schema is separate.
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS vs_city_suggest_cfg (
  k VARCHAR(32) NOT NULL PRIMARY KEY,
  v VARCHAR(2000) NOT NULL COMMENT 'число или JSON (roff — выключенные регионы)',
  updated_by INT UNSIGNED NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS geo_areas (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  oktmo VARCHAR(11) NULL COMMENT 'ключ записи из ОКТМО: R<nn> регион, D<nnnnn> район/округ (как в выгрузке сборки)',
  gar_objectid BIGINT UNSIGNED NULL COMMENT 'OBJECTID из ГАР (если загружали из ФИАС)',
  kind ENUM('region','district') NOT NULL,
  parent_id INT UNSIGNED NULL COMMENT 'для района — регион',
  region_code CHAR(2) NOT NULL DEFAULT '' COMMENT 'код субъекта',
  name VARCHAR(120) NOT NULL COMMENT 'как в ГАР: «Таймырский Долгано-Ненецкий»',
  type_gar VARCHAR(20) NOT NULL DEFAULT '' COMMENT 'м.р-н, м.о., г.о., край, обл., Респ …',
  name_show VARCHAR(160) NOT NULL COMMENT 'для показа: «Таймырский Долгано-Ненецкий р-н», «г. о. Норильск», «Красноярский край»',
  name_norm VARCHAR(160) NOT NULL DEFAULT '' COMMENT 'vscityNorm(name)',
  suggest_off TINYINT(1) NOT NULL DEFAULT 0 COMMENT '1 — не предлагать «Весь …» (исключение из админки)',
  UNIQUE KEY uq_area_oktmo (oktmo),
  UNIQUE KEY uq_area_gar (gar_objectid),
  KEY idx_area_norm (suggest_off, name_norm),
  KEY idx_area_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS geo_settlements (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  oktmo VARCHAR(11) NULL COMMENT 'код ОКТМО населённого пункта (11 цифр) — ключ обновления; id на сайте не меняется',
  gar_objectid BIGINT UNSIGNED NULL,
  gar_guid CHAR(36) NOT NULL DEFAULT '' COMMENT 'OBJECTGUID — постоянный идентификатор ФИАС (если загружали из ГАР)',
  name VARCHAR(120) NOT NULL,
  name_norm VARCHAR(120) NOT NULL DEFAULT '',
  type_gar VARCHAR(20) NOT NULL DEFAULT '' COMMENT 'как в ГАР: г, пгт, рп, п, с, д, ст-ца, х, аул, дп, кп …',
  type_short VARCHAR(6) NOT NULL DEFAULT '' COMMENT 'для показа: г, пгт, пос, с, д, ст-ца, х, аул',
  level TINYINT UNSIGNED NOT NULL COMMENT '1 — город, 2 — пгт/рабочий посёлок, 3 — остальные (уровни подсказки)',
  region_code CHAR(2) NOT NULL DEFAULT '',
  region_name VARCHAR(80) NOT NULL COMMENT 'как в geo_cities.region: «Красноярский край», «Респ. Татарстан»',
  region_norm VARCHAR(80) NOT NULL DEFAULT '',
  district_id INT UNSIGNED NULL COMMENT 'geo_areas.id района/округа (NULL — город-регион)',
  city_id INT UNSIGNED NULL COMMENT 'geo_cities.id — связь для городов (объявления хранят city_id)',
  population INT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'в ГАР нет — из geo_cities или переписи (необязательно)',
  lat DECIMAL(8,5) NULL, lng DECIMAL(8,5) NULL COMMENT 'в ГАР нет — для городов из geo_cities',
  status ENUM('active','hidden') NOT NULL DEFAULT 'active',
  suggest_off TINYINT(1) NOT NULL DEFAULT 0,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_settl_oktmo (oktmo),
  UNIQUE KEY uq_settl_gar (gar_objectid),
  KEY idx_settl_norm (status, suggest_off, level, name_norm),
  KEY idx_settl_dist (district_id, level),
  KEY idx_settl_city (city_id),
  KEY idx_settl_reg (region_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO vs_city_suggest_cfg (k, v) VALUES ('roff', '["Запорожская обл.","Донецкая Народная Респ.","Луганская Народная Респ.","Респ. Крым","Севастополь","Херсонская обл."]');
