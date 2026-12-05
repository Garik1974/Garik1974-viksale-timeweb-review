-- Table definitions from the approved core. Add only to the board schema.
CREATE TABLE IF NOT EXISTS vs_settings (
  k VARCHAR(190) NOT NULL PRIMARY KEY,
  v JSON NOT NULL,
  updated_by BIGINT UNSIGNED NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_device (
  device_id CHAR(36) NOT NULL PRIMARY KEY,
  first_seen DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_seen DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ip VARBINARY(16) NULL,
  ip_asn_type ENUM('residential','mobile','datacenter','vpn','tor','unknown') NULL,
  ua_hash CHAR(64) NULL,
  KEY (ip, first_seen)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vs_device_users (
  device_id CHAR(36) NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  first_seen DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_seen DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (device_id,user_id),
  KEY (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE vs_verifications ADD INDEX idx_verification_inn_hash (inn_hash);
ALTER TABLE user_accounts ADD INDEX idx_placement_phone (phone,phone_verified_at);
