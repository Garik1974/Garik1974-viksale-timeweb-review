-- QA742 PREPARED SYNTHETIC SNAPSHOT. No working database was read or dumped.
-- Prepared before execution. These are fixture rows, not a reconstruction of historical QA73 rows.
-- All rows use exact source schema columns. Password markers are intentionally not usable hashes.
START TRANSACTION;
INSERT INTO ad_categories(id,parent_id,title,slug,is_active,level,path) VALUES
(33000,NULL,'Для дома и дачи','dlya-doma-i-dachi',1,0,'33000/'),
(33001,33000,'Растения','rasteniya',1,1,'33000/33001/'),
(33002,33001,'Комнатные растения','komnatnye-rasteniya',1,2,'33000/33001/33002/');
INSERT INTO geo_areas(id,kind,parent_id,region_code,name,name_show,name_norm) VALUES
(33000,'region',NULL,'99','QA742 Synthetic Region','QA742 Synthetic Region','qa742 synthetic region'),
(33001,'district',33000,'99','QA742 Synthetic District','QA742 Synthetic District','qa742 synthetic district');
INSERT INTO geo_settlements(id,name,name_norm,type_gar,type_short,level,region_code,region_name,region_norm,district_id,city_id,status,suggest_off)
VALUES(33001,'QA742 Synthetic Town','qa742 synthetic town','г','г',1,'99','QA742 Synthetic Region','qa742 synthetic region',33001,NULL,'active',0);
INSERT INTO user_accounts(id,email,password_hash,display_name,email_verified_at,is_active,seller_type,created_at,updated_at)
VALUES(74211,'owner@qa742.invalid','!QA742_DISABLED_SYNTHETIC!','QA742 Synthetic Owner','2026-12-05 00:00:00',1,'private','2026-12-05 00:00:00','2026-12-05 00:00:00');
INSERT INTO users(id,username,email,password_hash,name,role,is_active,created_at,updated_at)
VALUES(74212,'qa742_restore_staff','staff@qa742.invalid','!QA742_DISABLED_SYNTHETIC!','QA742 Synthetic Moderator','admin',0,'2026-12-05 00:00:00','2026-12-05 00:00:00');
INSERT INTO vs_admin_roles(admin_id,role) VALUES(74212,'moderator');
INSERT INTO ads(id,user_account_id,category_id,title,slug,description,price,price_type,status,publish_at,expires_at,created_at,updated_at,custom_data,chat_only_private,settlement_id)
VALUES(74201,74211,33002,CONVERT(X'51413734322070726570617265642073796e74686574696320726573746f7265206c697374696e67' USING utf8mb4),'qa742-prepared-synthetic-restore',CONVERT(X'50726570617265642073796e74686574696320737461746520666f72206120636c65616e20726573746f7265206f6e6c792e' USING utf8mb4),100.00,'fixed','active','2026-12-05 00:00:00',NULL,'2026-12-05 00:00:00','2026-12-05 00:00:00',CONVERT(X'7b22636f6e746163745f6d6574686f64223a226d657373616765735f6f6e6c79222c226c6f63616c5f74657374223a66616c73652c2270656e64696e675f70686f746f73223a5b7b226964223a37343230332c22726f74223a307d5d2c22696d61676573223a5b5d7d' USING utf8mb4),1,33001);
INSERT INTO vs_addad_drafts(id,user_id,listing_id,kind,data,created_at,updated_at,create_nonce)
VALUES(74202,74211,74201,'draft',CONVERT(X'7b2263617465676f72795f6964223a33333030322c227469746c65223a2251413734322070726570617265642073796e74686574696320726573746f7265206c697374696e67222c226465736372697074696f6e223a2250726570617265642073796e74686574696320737461746520666f72206120636c65616e20726573746f7265206f6e6c792e222c226b696e64223a226f776e222c22636f6e64223a2275736564222c2266223a7b7d2c227072696365223a3130302c226261726761696e223a66616c73652c226d756c7469223a66616c73652c22717479223a22222c2270686f746f73223a5b7b226964223a37343230332c22726f74223a307d5d2c22766964656f223a22222c22766964656f73223a5b5d2c22636f6e74616374223a2263686174222c22636f6e73656e74223a66616c73652c226175746f72656e6577223a66616c73652c22706c6163656d656e74223a22222c226c6f636174696f6e223a22733333303031227d' USING utf8mb4),'2026-12-05 00:00:00','2026-12-05 00:00:00','74200000000000000000000000000003');
INSERT INTO vs_addad_creation_receipts(user_id,create_nonce,draft_id,created_at)
VALUES(74211,'74200000000000000000000000000003',74202,'2026-12-05 00:00:00');
INSERT INTO vs_addad_photos(id,user_id,draft_id,upload_nonce,file,file_sha256,listing_id,created_at)
VALUES(74203,74211,74202,'74200000000000000000000000000004','74200000000000000000000000000001.webp','cca67a55f9fd12b5b2f2f02967054d1fe21579319acd7b96808cc1f63d2c29e7',74201,'2026-12-05 00:00:00');
INSERT INTO ad_moderation(id,ad_id,moderator_id,action,reason,created_at)
VALUES(74204,74201,74212,'approve','Prepared synthetic restore snapshot; no moderation HTTP action performed.','2026-12-05 00:00:00');
INSERT INTO vs_ad_review_photos(ad_id,moderation_id,photo_id,draft_id,owner_id,photo_position,source_rotation,source_sha256,file,file_sha256,created_at)
VALUES(74201,74204,74203,74202,74211,1,0,'cca67a55f9fd12b5b2f2f02967054d1fe21579319acd7b96808cc1f63d2c29e7','74200000000000000000000000000002.webp','d9313bbc034c921cac3fc25e09e6f4808a9249c1361be44fd4dab0d122e15ca8','2026-12-05 00:00:00');
INSERT INTO vs_listing_ext(listing_id,user_id,seller_kind,limit_key,price_group,biz_group,launch_group,placement_source,first_published_at,updated_at)
VALUES(74201,74211,'own','komnatnye-rasteniya','goods','goods','goods','free','2026-12-05 00:00:00','2026-12-05 00:00:00');
INSERT INTO vs_placement_quota(id,user_id,listing_id,profile_type,limit_key,biz_group,price_group,source,status,published_at,counts_until,created_at)
VALUES(74205,74211,74201,'private','komnatnye-rasteniya','goods','goods','free','used','2026-12-05 00:00:00','2027-01-04 00:00:00','2026-12-05 00:00:00');
COMMIT;
