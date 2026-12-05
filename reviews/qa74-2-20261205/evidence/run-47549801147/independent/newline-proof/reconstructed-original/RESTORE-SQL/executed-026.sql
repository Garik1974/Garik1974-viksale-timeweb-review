-- The moderation role receives current linked account IDs, never the identifiers that link them.
CREATE USER IF NOT EXISTS 'ROLE_BOARD_EDGE_DEFINER'@'localhost' ACCOUNT LOCK;
ALTER USER 'ROLE_BOARD_EDGE_DEFINER'@'localhost' ACCOUNT LOCK;
GRANT SELECT (id,phone,phone_verified_at)
    ON OWNED_BOARD_SCHEMA.user_accounts TO 'ROLE_BOARD_EDGE_DEFINER'@'localhost';
GRANT SELECT (device_id)
    ON OWNED_BOARD_SCHEMA.vs_device TO 'ROLE_BOARD_EDGE_DEFINER'@'localhost';
GRANT SELECT (device_id,user_id)
    ON OWNED_BOARD_SCHEMA.vs_device_users TO 'ROLE_BOARD_EDGE_DEFINER'@'localhost';
GRANT SELECT (user_id,inn_hash,status,valid_until)
    ON OWNED_BOARD_SCHEMA.vs_verifications TO 'ROLE_BOARD_EDGE_DEFINER'@'localhost';

-- Re-read the current group under the identity lease. The result contains only account IDs.
DROP PROCEDURE IF EXISTS OWNED_BOARD_SCHEMA.vs_placement_moderation_peers;
DELIMITER //
CREATE DEFINER='ROLE_BOARD_EDGE_DEFINER'@'localhost'
PROCEDURE OWNED_BOARD_SCHEMA.vs_placement_moderation_peers(IN owners JSON)
SQL SECURITY DEFINER READS SQL DATA
BEGIN
    IF COALESCE(IS_USED_LOCK('viksale:placement:profile-links'),0)<>CONNECTION_ID()
       OR owners IS NULL OR JSON_TYPE(owners)<>'ARRAY' OR JSON_LENGTH(owners)>128 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='INVALID_PLACEMENT_PROFILE_BATCH';
    END IF;
    WITH candidates AS (SELECT owner_id FROM JSON_TABLE(owners,'$[*]' COLUMNS (owner_id INT PATH '$')) source_ids)
    SELECT p.id AS peer_id
      FROM candidates
      JOIN OWNED_BOARD_SCHEMA.user_accounts u ON u.id=candidates.owner_id
      JOIN OWNED_BOARD_SCHEMA.user_accounts p ON p.phone=u.phone AND p.id<>u.id
     WHERE u.phone_verified_at<=UTC_TIMESTAMP() AND p.phone_verified_at<=UTC_TIMESTAMP()
       AND REGEXP_LIKE(u.phone,'^[+]7[0-9]{10}$','c')
    UNION DISTINCT
    SELECT e.user_id
      FROM candidates
      JOIN OWNED_BOARD_SCHEMA.vs_device_users d ON d.user_id=candidates.owner_id
      JOIN OWNED_BOARD_SCHEMA.vs_device v ON v.device_id=d.device_id
      JOIN OWNED_BOARD_SCHEMA.vs_device_users e ON e.device_id=d.device_id AND e.user_id<>d.user_id
      JOIN OWNED_BOARD_SCHEMA.user_accounts p ON p.id=e.user_id
    UNION DISTINCT
    SELECT j.user_id
      FROM candidates
      JOIN OWNED_BOARD_SCHEMA.vs_verifications i ON i.user_id=candidates.owner_id
      JOIN OWNED_BOARD_SCHEMA.vs_verifications j ON j.inn_hash=i.inn_hash AND j.user_id<>i.user_id
      JOIN OWNED_BOARD_SCHEMA.user_accounts p ON p.id=j.user_id
     WHERE i.status='verified' AND j.status='verified' AND i.inn_hash IS NOT NULL
       AND (i.valid_until IS NULL OR i.valid_until>=UTC_TIMESTAMP())
       AND (j.valid_until IS NULL OR j.valid_until>=UTC_TIMESTAMP())
    LIMIT 1025;
END//
DELIMITER ;
GRANT EXECUTE ON PROCEDURE OWNED_BOARD_SCHEMA.vs_placement_moderation_peers
    TO 'ROLE_BOARD_STAFF'@'127.0.0.1', 'ROLE_BOARD_EDGE_DEFINER'@'localhost';

GRANT SELECT (created_at,seller_type)
    ON OWNED_BOARD_SCHEMA.user_accounts TO 'ROLE_BOARD_STAFF'@'127.0.0.1';
GRANT SELECT (created_at)
    ON OWNED_BOARD_SCHEMA.user_accounts TO 'ROLE_BOARD_PLACEMENT'@'127.0.0.1';
GRANT SELECT (published_at)
    ON OWNED_BOARD_SCHEMA.vs_placement_quota TO 'ROLE_BOARD_PLACEMENT'@'127.0.0.1';

GRANT UPDATE (listing_id,updated_at) ON OWNED_BOARD_SCHEMA.vs_addad_drafts TO 'ROLE_BOARD_STAFF'@'127.0.0.1';
GRANT UPDATE (listing_id) ON OWNED_BOARD_SCHEMA.vs_addad_photos TO 'ROLE_BOARD_STAFF'@'127.0.0.1';
GRANT INSERT (link) ON OWNED_BOARD_SCHEMA.vs_notifications TO 'ROLE_BOARD_STAFF'@'127.0.0.1';

INSERT INTO vs_settings(k,v) VALUES ('moderation.newbie_daily_free','3'),('moderation.newbie_days','7')
ON DUPLICATE KEY UPDATE k=vs_settings.k;
