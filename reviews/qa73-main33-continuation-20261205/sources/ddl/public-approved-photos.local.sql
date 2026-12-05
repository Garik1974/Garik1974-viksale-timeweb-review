-- This locked view owner has no connection credentials. Paths are stored outside www.
GRANT SELECT (ad_id,moderation_id,photo_id,draft_id,owner_id,photo_position,source_rotation,source_sha256,file,file_sha256)
    ON viksale_board_20261115.vs_ad_review_photos TO 'vs_board_public_view'@'localhost';
GRANT SELECT (id,ad_id,action)
    ON viksale_board_20261115.ad_moderation TO 'vs_board_public_view'@'localhost';
GRANT SELECT (expires_at) ON viksale_board_20261115.ads TO 'vs_board_public_view'@'localhost';

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_approved_photos AS
SELECT r.ad_id,r.photo_id,r.file,r.file_sha256,r.photo_position AS position
FROM viksale_board_20261115.vs_ad_review_photos r
JOIN viksale_board_20261115.ads a ON a.id=r.ad_id AND a.user_account_id=r.owner_id
JOIN viksale_board_20261115.ad_moderation decision ON decision.id=r.moderation_id AND decision.ad_id=r.ad_id
JOIN viksale_board_20261115.vs_addad_photos p
  ON p.id=r.photo_id AND p.listing_id=r.ad_id AND p.draft_id=r.draft_id
  AND p.user_id=r.owner_id AND p.file_sha256=r.source_sha256
JOIN viksale_board_20261115.vs_addad_drafts d
  ON d.id=r.draft_id AND d.listing_id=r.ad_id AND d.user_id=r.owner_id AND d.kind='draft'
JOIN JSON_TABLE(a.custom_data,'$.pending_photos[*]' COLUMNS (
  position FOR ORDINALITY,
  photo_id BIGINT UNSIGNED PATH '$.id',
  rotation INT PATH '$.rot'
)) match_photo
  ON match_photo.position=r.photo_position AND match_photo.photo_id=r.photo_id AND match_photo.rotation=r.source_rotation
WHERE a.status='active' AND (a.expires_at IS NULL OR a.expires_at > UTC_TIMESTAMP())
  AND a.chat_only_private=1 AND decision.action='approve'
  AND NOT EXISTS (
      SELECT 1 FROM viksale_board_20261115.ad_moderation newer WHERE newer.ad_id=r.ad_id AND newer.id>decision.id
  );

GRANT SELECT ON viksale_board_20261115.vs_public_approved_photos TO 'vs_new_board_public'@'127.0.0.1';

-- On the local board the unchanged tutorial photo view remains a second source.
GRANT SELECT ON viksale_board_20261115.vs_public_approved_photos TO 'vs_board_public_view'@'localhost';
GRANT SELECT ON viksale_board_20261115.vs_local_active_photos TO 'vs_board_public_view'@'localhost';

CREATE OR REPLACE DEFINER = 'vs_board_public_view'@'localhost' SQL SECURITY DEFINER
VIEW viksale_board_20261115.vs_public_bound_photos AS
SELECT ad_id,photo_id,file,file_sha256,position,0 AS rotation FROM viksale_board_20261115.vs_public_approved_photos
UNION ALL
SELECT ad_id,photo_id,file,file_sha256,position,rotation FROM viksale_board_20261115.vs_local_active_photos;

GRANT SELECT ON viksale_board_20261115.vs_public_bound_photos TO 'vs_new_board_public'@'127.0.0.1';
