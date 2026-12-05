-- Board city-suggestion protocol v1.3, integration patch П16.
-- Existing city IDs and ads remain valid. The directory importer preserves settlement IDs.
ALTER TABLE ads
  ADD COLUMN settlement_id INT UNSIGNED NULL,
  ADD KEY idx_ads_settlement_status (settlement_id, status),
  ADD CONSTRAINT chk_ads_settlement_without_city
    CHECK (settlement_id IS NULL OR (settlement_id > 0 AND geo_city_id IS NULL));
