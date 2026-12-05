CREATE TABLE IF NOT EXISTS vs_dash_shop_note (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  order_id INT UNSIGNED NOT NULL,                                 -- vs_biz_orders.id
  admin_id INT UNSIGNED NOT NULL,
  ext_h SMALLINT UNSIGNED NOT NULL DEFAULT 0,                     -- продление срока, часов (12/24/48/72)
  note VARCHAR(500) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL,
  PRIMARY KEY (id),
  KEY ix_order (order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
