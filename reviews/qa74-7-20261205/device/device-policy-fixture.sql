-- QA74-7 SYNTHETIC SCHEMA CONTRACT PROPOSAL. NOT AN ORIGINAL MIGRATION.
-- Apply only to an owned fresh disposable synthetic database after the root
-- executor verifies the exact original scope ENUM and empty auth/device/session
-- tables. Never apply to Timeweb or represent this file as recovered native SQL.
-- Prerequisites: native 27 DDL + 5 auth CREATE + QA746 synthetic customer/staff
-- fixture; staff 32003 remains moderator with the existing shop_orders pass.
-- This append supplies the literal scope already required by unmodified P59.
ALTER TABLE vs_dash_login_codes
  MODIFY COLUMN scope ENUM('admin','journal','accounting','login','confirm','device') NOT NULL;

-- Reserved synthetic recipient. Runtime MUST prove exact owner-device caller
-- binding, local FIFO allowlist and external denial before this native flow.
-- No owner account, privilege, prepared code, session or trusted device is seeded.
INSERT INTO vs_dash_settings(k,v) VALUES
  ('sec_dev_code','1'),('sec_level','recommended'),('setup_mode','0'),
  ('sec_ch_owner','mail'),('sec_sms','off'),
  ('email_owner','owner@qa746.invalid'),('email_accountant','')
ON DUPLICATE KEY UPDATE v=VALUES(v);
