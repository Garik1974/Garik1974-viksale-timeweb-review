-- FUTURE EXECUTION ONLY: one fresh isolated synthetic database; no rows seeded.
-- COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48:
-- 29_Форма подачи объявления/1_Файлы_для_сайта/sql/addad_install.sql
-- plus lib/listings/VsListingPublicationMigration.php (position, rotation, index).
-- The full migration is NOT called; unrelated product/settings changes are excluded.
CREATE TABLE vs_addad_photos (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  file VARCHAR(64) NOT NULL,
  listing_id BIGINT UNSIGNED NULL,
  created_at DATETIME NOT NULL,
  position SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  rotation SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  KEY idx_user (user_id, listing_id),
  KEY idx_orphan (listing_id, created_at),
  KEY idx_listing_position (listing_id, position, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
