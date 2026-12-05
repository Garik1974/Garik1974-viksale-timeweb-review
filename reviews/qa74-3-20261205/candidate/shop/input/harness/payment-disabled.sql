-- QA743 synthetic fixture only: no online payment / no external provider.
INSERT INTO vs_settings(k,v) VALUES
 ('feature.shop.pay_online','false'),
 ('feature.integrations_goods_allowed','false')
ON DUPLICATE KEY UPDATE v=VALUES(v);
