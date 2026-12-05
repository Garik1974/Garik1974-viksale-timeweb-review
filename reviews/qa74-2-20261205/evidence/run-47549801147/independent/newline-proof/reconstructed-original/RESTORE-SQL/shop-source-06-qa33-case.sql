CREATE TABLE IF NOT EXISTS vs_dash_shop_case (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  ref_type ENUM('return','seller','seller_limit','seller_mgr') NOT NULL,
  ref_id INT UNSIGNED NOT NULL,                                   -- vs_shop_returns.id или vs_biz_companies.id
  state VARCHAR(40) NOT NULL,                                     -- ask | escalated | warn | unblock | mgr | название меры по Оферте, разд. 12
  due_at DATETIME NULL,                                           -- срок (пояснения 3 раб. дня; мера до 30 дней)
  note VARCHAR(1000) NOT NULL DEFAULT '',                         -- причина, которую видит продавец
  admin_id INT UNSIGNED NOT NULL,
  created_at DATETIME NOT NULL,
  closed_at DATETIME NULL,
  PRIMARY KEY (id),
  KEY ix_ref (ref_type, ref_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
