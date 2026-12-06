-- Only lookup/config/legal inputs; no ads, drafts, listing_ext, publication consent or ad-source events.
START TRANSACTION;
INSERT INTO categories(id,parent_id,name,slug,sort,active) VALUES
 (741301,NULL,'Учебные товары QA7415','qa7415-goods',0,1),
 (741302,741301,'Учебный предмет QA7415','qa7415-item',1,1);
INSERT INTO cities(id,name,lat,lng) VALUES (741502,'QA7415 Тестоград',NULL,NULL);
INSERT INTO geo_countries(id,status) VALUES (741501,'active');
INSERT INTO geo_cities(id,country_id,name,status,suggest_off) VALUES (741502,741501,'QA7415 Тестоград',1,0);
INSERT INTO vs_settings(k,v) VALUES ('tariff.listing_days.default',CAST('30' AS JSON));
-- Legal edition is inserted from a separately verified private source; no contact-bearing body is packaged.
COMMIT;
