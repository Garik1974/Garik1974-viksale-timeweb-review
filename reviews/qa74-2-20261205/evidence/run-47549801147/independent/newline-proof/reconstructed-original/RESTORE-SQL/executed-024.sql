-- Requires the locked view owner created by public-grants.local.sql.
GRANT SELECT (id, listing_id, user_id, draft_id, file, file_sha256)
    ON OWNED_BOARD_SCHEMA.vs_addad_photos TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';
GRANT SELECT (id, listing_id, user_id, kind)
    ON OWNED_BOARD_SCHEMA.vs_addad_drafts TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';

GRANT SELECT (expires_at) ON OWNED_BOARD_SCHEMA.ads TO 'ROLE_BOARD_VIEW_DEFINER'@'localhost';

CREATE OR REPLACE DEFINER = 'ROLE_BOARD_VIEW_DEFINER'@'localhost' SQL SECURITY DEFINER VIEW OWNED_BOARD_SCHEMA.vs_local_active_photos AS
SELECT a.id AS ad_id,p.id AS photo_id,p.file,p.file_sha256,j.position,j.rotation
FROM OWNED_BOARD_SCHEMA.ads a
JOIN JSON_TABLE(a.custom_data,'$.pending_photos[*]' COLUMNS (
  position FOR ORDINALITY,
  photo_id BIGINT UNSIGNED PATH '$.id',
  rotation INT PATH '$.rot'
)) j
JOIN OWNED_BOARD_SCHEMA.vs_addad_photos p
  ON p.listing_id=a.id AND p.user_id=a.user_account_id AND p.id=j.photo_id
JOIN OWNED_BOARD_SCHEMA.vs_addad_drafts d
  ON d.id=p.draft_id AND d.listing_id=a.id AND d.user_id=a.user_account_id AND d.kind='draft'
WHERE a.status='active' AND (a.expires_at IS NULL OR a.expires_at > UTC_TIMESTAMP())
  AND JSON_EXTRACT(a.custom_data,'$.local_test')=TRUE;

GRANT SELECT ON OWNED_BOARD_SCHEMA.vs_local_active_photos TO 'ROLE_BOARD_PUBLIC'@'127.0.0.1';
