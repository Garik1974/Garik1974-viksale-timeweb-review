ALTER TABLE users ADD COLUMN deleted_at DATETIME NULL,
                  ADD COLUMN phone_verified_at DATETIME NULL,
                  ADD COLUMN biz_name VARCHAR(120) NULL;
INSERT INTO users (id,username,email,password_hash,name,phone,phone_verified_at,status)
  VALUES (32002,'qa72-synthetic-buyer','qa72-buy@shop.example.test','disabled for post-login fixture',
          'Покупатель Тест','+79000000000',UTC_TIMESTAMP(),'active');
INSERT INTO users (id,username,email,password_hash,name,biz_name,status)
  VALUES (32001,'qa72-synthetic-seller','qa72-sell@shop.example.test','disabled for test fixture',
          'Учебный продавец','Учебный продавец QA32','active');
INSERT INTO admins (id,login,email,name) VALUES
  (32003,'qa72-synthetic-staff','qa72-staff@shop.example.test','Учебный сотрудник');
INSERT INTO vs_admin_roles (admin_id, role) VALUES (32003,'support');
INSERT INTO vs_sec_passes (admin_id,sections,until_at,granted_by,granted_role,note,created_at)
 VALUES (32003,'["shop_orders"]',UTC_TIMESTAMP() + INTERVAL 1 HOUR,0,'owner','SYNTHETIC_RECEIPT_ONLY',UTC_TIMESTAMP());
INSERT INTO vs_sec_ack (admin_id, version, at, ip, device)
 VALUES (32003,'pol-2026-10-17',UTC_TIMESTAMP(),'127.0.0.1','Synthetic QA72 browser context');
INSERT INTO vs_dash_settings (k,v) VALUES ('setup_mode','0'),('sec_sms','off');
