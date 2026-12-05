-- Local board only, publication protocol P16. The view exposes only active ad locations.
GRANT SELECT (settlement_id,geo_city_id,chat_only_private,expires_at)
    ON viksale_board_20261115.ads TO 'vs_board_public_view'@'localhost';
GRANT SELECT (id,name,type_short,region_name,district_id)
    ON viksale_board_20261115.geo_settlements TO 'vs_board_public_view'@'localhost';
GRANT SELECT (id,kind,name_show)
    ON viksale_board_20261115.geo_areas TO 'vs_board_public_view'@'localhost';

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_ad_settlements AS
SELECT a.id AS ad_id,s.id,s.name,s.type_short,s.region_name,s.district_id,d.name_show AS district_name
FROM viksale_board_20261115.ads AS a
JOIN viksale_board_20261115.geo_settlements AS s ON s.id=a.settlement_id
LEFT JOIN viksale_board_20261115.geo_areas AS d ON d.id=s.district_id AND d.kind='district'
WHERE a.status='active' AND a.geo_city_id IS NULL AND a.chat_only_private=0
  AND (a.expires_at IS NULL OR a.expires_at > UTC_TIMESTAMP());

GRANT SELECT ON viksale_board_20261115.vs_public_ad_settlements TO 'vs_new_board_public'@'127.0.0.1';

-- P16: the public selector offers places in active ads and honors the region policy.
GRANT SELECT (city_id,status,suggest_off)
    ON viksale_board_20261115.geo_settlements TO 'vs_board_public_view'@'localhost';
GRANT SELECT (suggest_off)
    ON viksale_board_20261115.geo_areas TO 'vs_board_public_view'@'localhost';
GRANT SELECT (k,v)
    ON viksale_board_20261115.vs_city_suggest_cfg TO 'vs_board_public_view'@'localhost';

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_ad_area_filters AS
SELECT a.id AS ad_id,CASE WHEN s.city_id IS NULL THEN s.id END AS settlement_id,
       s.name AS settlement_name,s.type_short,s.region_name,
       CASE WHEN d.suggest_off=0 THEN d.id END AS district_id,d.name_show AS district_name
FROM viksale_board_20261115.ads AS a
JOIN viksale_board_20261115.geo_settlements AS s ON s.id=a.settlement_id
LEFT JOIN viksale_board_20261115.geo_areas AS d ON d.id=s.district_id AND d.kind='district'
JOIN viksale_board_20261115.vs_city_suggest_cfg AS policy ON policy.k='roff'
WHERE a.status='active' AND a.geo_city_id IS NULL AND a.chat_only_private=0
  AND (a.expires_at IS NULL OR a.expires_at > UTC_TIMESTAMP())
  AND s.status='active' AND s.suggest_off=0
  AND JSON_TYPE(IF(JSON_VALID(policy.v),policy.v,'null'))='ARRAY'
  AND NOT EXISTS (
      SELECT 1
      FROM JSON_TABLE(IF(JSON_VALID(policy.v),policy.v,'[]'), '$[*]'
          COLUMNS (region JSON PATH '$')) AS off
      WHERE off.region IS NULL OR JSON_TYPE(off.region)<>'STRING'
         OR TRIM(JSON_UNQUOTE(off.region))='' OR OCTET_LENGTH(JSON_UNQUOTE(off.region))>320
         OR JSON_UNQUOTE(off.region) COLLATE utf8mb4_unicode_ci=s.region_name
  );

GRANT SELECT ON viksale_board_20261115.vs_public_ad_area_filters TO 'vs_new_board_public'@'127.0.0.1';
