-- QA746 RUN002: explicit native ordinary-staff password + own login-code policy.
-- sec_dev_code=0 is a supported native policy selection only for this synthetic fixture.
-- The default new-device owner challenge from run001 remains BLOCKED and untested here.
-- QA746 SYNTHETIC FIXTURE ONLY. Not an original users migration or target Timeweb schema claim.
-- Native VsPublicAuthAdapter selects email_verified_at and writes UTC datetime for verified email.
-- DATETIME NULL type also appears in authorized user_accounts definition; table adaptation is explicit.
ALTER TABLE users ADD COLUMN email_verified_at DATETIME NULL DEFAULT NULL;
UPDATE users SET username='qa746-synthetic-customer',email='customer@qa746.invalid',email_verified_at=UTC_TIMESTAMP() WHERE id=32002;
UPDATE admins SET login='staff@qa746.invalid',email='staff@qa746.invalid',name='QA746 synthetic moderator',active=1 WHERE id=32003;
UPDATE vs_admin_roles SET role='moderator' WHERE admin_id=32003;
INSERT INTO vs_dash_staff(admin_id,email,prefs_json,updated_at) VALUES(32003,'staff@qa746.invalid','{}',UTC_TIMESTAMP());
INSERT INTO vs_dash_settings(k,v) VALUES ('email_owner',''),('email_accountant',''),('sec_sms','off'),('setup_mode','0'),('sec_dev_code','0')
 ON DUPLICATE KEY UPDATE v=VALUES(v);
INSERT INTO vs_settings(k,v) VALUES
 ('feature.lk_reg.enter_window',CAST('true' AS JSON)),
 ('feature.lk_reg.email_confirm_phone',CAST('true' AS JSON)),
 ('feature.lk_reg.sms_code',CAST('false' AS JSON)),
 ('feature.lk_reg.phone_call',CAST('false' AS JSON)),
 ('feature.dash.enabled',CAST('true' AS JSON)),
 ('feature.dash.iso',CAST('true' AS JSON)),
 ('feature.shop.pay_online',CAST('false' AS JSON)),
 ('feature.integrations_goods_allowed',CAST('false' AS JSON))
 ON DUPLICATE KEY UPDATE v=VALUES(v);
