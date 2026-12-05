-- ВикСейл — ПАКЕТ 55, правка 18.10 «Бренд товара». Установка (после shop_install.sql). Повторный запуск безопасен.
-- Таблица товаров — пакета 52 (vs_biz_products): только ДОБАВЛЯЕМ столбцы и индекс, ничего не удаляем и не меняем.
--   brand_code    — код бренда из справочников пакета 48 (brands_electronics / brands_fashion / brands_other), формат ^[a-z0-9_-]{1,60}$, или NULL
--   brand_name    — название: снимок из справочника (на случай, если файл справочника недоступен) или «свой бренд» продавца (не из справочника)
--   brand_checked — 1: из справочника или «свой» принят модератором; 0: «свой» ждёт проверки (покупателям не показывается)
-- Бренд у группы вариантов один: сервер пишет его всем вариантам группы.
-- MariaDB 10.5+: ADD COLUMN IF NOT EXISTS / ADD INDEX IF NOT EXISTS. MySQL 8 — выполнить по одному, ошибки «Duplicate column» / «Duplicate key name» пропустить.
SET NAMES utf8mb4;

ALTER TABLE vs_biz_products ADD COLUMN brand_code    VARCHAR(60) CHARACTER SET ascii COLLATE ascii_bin NULL DEFAULT NULL;
ALTER TABLE vs_biz_products ADD COLUMN brand_name    VARCHAR(80) NULL DEFAULT NULL;
ALTER TABLE vs_biz_products ADD COLUMN brand_checked TINYINT(1) NOT NULL DEFAULT 0;

-- фильтр ?brand= и счётчики «Бренд» в выдаче | очередь «свои бренды на проверке» в админке
ALTER TABLE vs_biz_products ADD INDEX ix_brand (brand_code, status);
ALTER TABLE vs_biz_products ADD INDEX ix_brand_own (brand_checked, brand_code);

-- Выключатель (config/tariffs_v7.php → flags.shop): 'brands' => true. Без него поле, фильтр и бренд в карточке скрыты, сервер отвечает как раньше.
