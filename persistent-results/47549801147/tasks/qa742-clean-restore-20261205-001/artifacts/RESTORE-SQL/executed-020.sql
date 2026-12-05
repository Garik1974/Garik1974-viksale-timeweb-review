-- Each proof belongs to the exact photo bytes and the committed moderation decision.
CREATE TABLE IF NOT EXISTS vs_ad_review_photos (
    ad_id INT NOT NULL,
    moderation_id INT NOT NULL,
    photo_id BIGINT UNSIGNED NOT NULL,
    draft_id BIGINT UNSIGNED NOT NULL,
    owner_id BIGINT UNSIGNED NOT NULL,
    photo_position TINYINT UNSIGNED NOT NULL,
    source_rotation SMALLINT UNSIGNED NOT NULL,
    source_sha256 CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    file VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    file_sha256 CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ad_id,moderation_id,photo_id),
    UNIQUE KEY uq_ad_review_photo_position (ad_id,moderation_id,photo_position),
    UNIQUE KEY uq_ad_review_photo_file (file),
    CONSTRAINT chk_ad_review_photo_position CHECK (photo_position BETWEEN 1 AND 10),
    CONSTRAINT chk_ad_review_photo_rotation CHECK (source_rotation IN (0,90,180,270)),
    CONSTRAINT chk_ad_review_photo_hash CHECK (
        OCTET_LENGTH(source_sha256)=64 AND OCTET_LENGTH(file_sha256)=64
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
