-- Local board only, publication protocol P16. The view exposes only active ad locations.
GRANT SELECT (settlement_id,geo_city_id,chat_only_private,expires_at)
    ON OWNED_BOARD_SCHEMA.ads TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';
GRANT SELECT (id,name,type_short,region_name,district_id)
    ON OWNED_BOARD_SCHEMA.geo_settlements TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';
GRANT SELECT (id,kind,name_show)
    ON OWNED_BOARD_SCHEMA.geo_areas TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';

CREATE OR REPLACE DEFINER = 'ROLE_BOARD_VIEW_DEFINER'@'localhost' SQL SECURITY DEFINER
VIEW OWNED_BOARD_SCHEMA.vs_public_ad_settlements AS
SELECT a.id AS ad_id,s.id,s.name,s.type_short,s.region_name,s.district_id,d.name_show AS district_name
FROM OWNED_BOARD_SCHEMA.ads AS a
JOIN OWNED_BOARD_SCHEMA.geo_settlements AS s ON s.id=a.settlement_id
LEFT JOIN OWNED_BOARD_SCHEMA.geo_areas AS d ON d.id=s.district_id AND d.kind='district'
WHERE a.status='active' AND a.geo_city_id IS NULL AND a.chat_only_private=0
  AND (a.expires_at IS NULL OR a.expires_at > UTC_TIMESTAMP());

GRANT SELECT ON OWNED_BOARD_SCHEMA.vs_public_ad_settlements TO 'ROLE_BOARD_PUBLIC'@'127.0.0.1';

-- P16: the public selector offers places in active ads and honors the region policy.
GRANT SELECT (city_id,status,suggest_off)
    ON OWNED_BOARD_SCHEMA.geo_settlements TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';
GRANT SELECT (suggest_off)
    ON OWNED_BOARD_SCHEMA.geo_areas TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';
GRANT SELECT (k,v)
    ON OWNED_BOARD_SCHEMA.vs_city_suggest_cfg TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';

CREATE OR REPLACE DEFINER = 'ROLE_BOARD_VIEW_DEFINER'@'localhost' SQL SECURITY DEFINER
VIEW OWNED_BOARD_SCHEMA.vs_public_ad_area_filters AS
SELECT a.id AS ad_id,CASE WHEN s.city_id IS NULL THEN s.id END AS settlement_id,
       s.name AS settlement_name,s.type_short,s.region_name,
       CASE WHEN d.suggest_off=0 THEN d.id END AS district_id,d.name_show AS district_name
FROM OWNED_BOARD_SCHEMA.ads AS a
JOIN OWNED_BOARD_SCHEMA.geo_settlements AS s ON s.id=a.settlement_id
LEFT JOIN OWNED_BOARD_SCHEMA.geo_areas AS d ON d.id=s.district_id AND d.kind='district'
JOIN OWNED_BOARD_SCHEMA.vs_city_suggest_cfg AS policy ON policy.k='roff'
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

GRANT SELECT ON OWNED_BOARD_SCHEMA.vs_public_ad_area_filters TO 'ROLE_BOARD_PUBLIC'@'127.0.0.1';
