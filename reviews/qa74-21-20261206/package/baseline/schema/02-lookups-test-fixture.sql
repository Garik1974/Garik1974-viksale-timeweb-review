-- QA74-17 TEST_FIXTURE_ONLY. Full canonical DDL for these four tables is not available.
-- Definitions are explicit isolated-test assumptions for the selected native goods publication route.
-- No foreign keys, checks or unique city-name constraint are invented. Native validation remains active.
CREATE TABLE categories (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  parent_id INT UNSIGNED NULL DEFAULT NULL,
  name VARCHAR(255) NOT NULL,
  slug VARCHAR(255) NULL DEFAULT NULL,
  sort INT NOT NULL DEFAULT 0,
  active TINYINT NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  KEY by_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE cities (
  id INT UNSIGNED NOT NULL,
  name VARCHAR(80) NOT NULL,
  lat DECIMAL(9,6) NULL DEFAULT NULL,
  lng DECIMAL(9,6) NULL DEFAULT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE geo_cities (
  id INT UNSIGNED NOT NULL,
  country_id INT UNSIGNED NOT NULL,
  name VARCHAR(80) NOT NULL,
  status TINYINT NOT NULL DEFAULT 0,
  suggest_off TINYINT NOT NULL DEFAULT 0,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE geo_countries (
  id INT UNSIGNED NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'inactive',
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
