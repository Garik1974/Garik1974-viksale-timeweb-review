-- ВикСейл — ПАКЕТ 55 «Интернет-магазин ВикСейл». Установка. Версия 1.0 от 16.10.2026.
-- Ставится ПОВЕРХ пакета 52 (таблицы vs_biz_*): товары, остатки, заказы и вопросы — ТЕ ЖЕ таблицы vs_biz_products / vs_biz_stock /
-- vs_biz_orders / vs_biz_order_items / vs_biz_questions. Второго учёта товаров, остатков и денег НЕТ. ВикКойны в магазине не используются (решение Игоря 19.10).
-- Здесь только: (1) недостающие столбцы заказов (ALTER ... ADD, без удаления), (2) таблицы, которых в 52 нет: корзина, оформление (ключ
-- идемпотентности), варианты, промокоды магазина, возвраты/споры, связь «отзыв ↔ покупка», любимые магазины, разделы витрины.
-- MySQL 8 / MariaDB 10.5+, InnoDB, utf8mb4, время UTC, деньги — копейки. Без каскадных удалений. Повторный запуск безопасен.
SET NAMES utf8mb4;

-- 1. ЗАКАЗЫ (таблица пакета 52) — новые столбцы. MariaDB: ADD COLUMN IF NOT EXISTS; MySQL 8 — выполнить по одному, ошибку «Duplicate column» пропустить.
-- одно оформление → N заказов (по продавцам) | товары по цене продажи | товары по зачёркнутой (честной) цене | точка самовывоза / склад отгрузки | код службы из «Подключений» (25), если delivery='service' | имя, телефон, адрес — шифр sodium (ключ VS_SHOP_PD_KEY) | этап 3: заказ кассы 26 (vs_orders) | этап 3: резерв на время оплаты | запись vs_consents (архив 49)
ALTER TABLE vs_biz_orders ADD COLUMN checkout_id    BIGINT UNSIGNED NULL AFTER company_id;
ALTER TABLE vs_biz_orders ADD COLUMN items_kop      BIGINT NOT NULL DEFAULT 0 AFTER total_kop;
ALTER TABLE vs_biz_orders ADD COLUMN full_kop       BIGINT NOT NULL DEFAULT 0 AFTER items_kop;
ALTER TABLE vs_biz_orders ADD COLUMN promo_kop      BIGINT NOT NULL DEFAULT 0 AFTER full_kop;
ALTER TABLE vs_biz_orders ADD COLUMN delivery_kop   BIGINT NOT NULL DEFAULT 0 AFTER promo_kop;
ALTER TABLE vs_biz_orders ADD COLUMN promo_id       BIGINT UNSIGNED NULL AFTER delivery_kop;
ALTER TABLE vs_biz_orders ADD COLUMN wh_id          BIGINT UNSIGNED NULL AFTER promo_id;
ALTER TABLE vs_biz_orders ADD COLUMN delivery_code  VARCHAR(32) NULL AFTER wh_id;
ALTER TABLE vs_biz_orders ADD COLUMN date_get       DATE NULL AFTER delivery_code;
ALTER TABLE vs_biz_orders ADD COLUMN receiver_enc   VARBINARY(512) NULL AFTER buyer_short;
ALTER TABLE vs_biz_orders ADD COLUMN pay_status     ENUM('none','pending','paid','refunded','partially_refunded') NOT NULL DEFAULT 'none' AFTER pay;
ALTER TABLE vs_biz_orders ADD COLUMN vs_order_id    BIGINT UNSIGNED NULL AFTER pay_status;
ALTER TABLE vs_biz_orders ADD COLUMN pay_until      DATETIME NULL AFTER vs_order_id;
ALTER TABLE vs_biz_orders ADD COLUMN cancel_reason  VARCHAR(255) NULL AFTER comment;
ALTER TABLE vs_biz_orders ADD COLUMN cancelled_by   ENUM('buyer','seller','system','admin') NULL AFTER cancel_reason;
ALTER TABLE vs_biz_orders ADD COLUMN confirmed_at   DATETIME NULL AFTER deadline_at;
ALTER TABLE vs_biz_orders ADD COLUMN received_at    DATETIME NULL AFTER confirmed_at;
ALTER TABLE vs_biz_orders ADD COLUMN reminded_at    DATETIME NULL AFTER received_at;
ALTER TABLE vs_biz_orders ADD COLUMN consent_id     BIGINT UNSIGNED NULL AFTER reminded_at;
-- значение 'awaiting_payment' (этап 3) — расширение списка, старые значения сохраняются:
ALTER TABLE vs_biz_orders MODIFY status ENUM('new','awaiting_payment','confirmed','packed','shipped','ready','done','cancelled') NOT NULL DEFAULT 'new';
ALTER TABLE vs_biz_orders MODIFY pay ENUM('on_receipt','direct','online') NOT NULL DEFAULT 'on_receipt';
ALTER TABLE vs_biz_orders ADD INDEX ix_checkout (checkout_id);
ALTER TABLE vs_biz_orders ADD INDEX ix_deadline (status, deadline_at);
ALTER TABLE vs_biz_orders ADD INDEX ix_payuntil (status, pay_until);

-- снимок честной зачёркнутой цены | «Синяя, M» — снимок | с какого склада зарезервировано
ALTER TABLE vs_biz_order_items ADD COLUMN old_price_kop  BIGINT NULL AFTER price_kop;
ALTER TABLE vs_biz_order_items ADD COLUMN variant        VARCHAR(80) NULL AFTER title;
ALTER TABLE vs_biz_order_items ADD COLUMN wh_id          BIGINT UNSIGNED NULL AFTER qty;

-- 2. ОФОРМЛЕНИЕ (одно нажатие «Заказать»). Ключ идемпотентности: повтор запроса с тем же ключом возвращает тот же результат.
CREATE TABLE IF NOT EXISTS vs_shop_checkouts (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  buyer_user_id BIGINT UNSIGNED NOT NULL,
  idem_key      CHAR(32) NOT NULL,
  req_hash      CHAR(64) NOT NULL,                                -- sha256 тела запроса: тот же ключ с другим телом → 409 IDEMPOTENCY_MISMATCH
  status        ENUM('created','failed') NOT NULL DEFAULT 'created',
  result_json   JSON NULL,                                        -- ответ, отданный покупателю (номера заказов)
  total_kop     BIGINT NOT NULL DEFAULT 0,
  terms_version VARCHAR(20) NOT NULL,                             -- редакция «Условий покупки» (VsLegal)
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_idem (buyer_user_id, idem_key),
  KEY (buyer_user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. КОРЗИНА вошедшего покупателя (гостевая — в браузере, сливается при входе). Цены здесь НЕ хранятся — только id и количество.
CREATE TABLE IF NOT EXISTS vs_shop_cart (
  user_id       BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NOT NULL,                         -- vs_biz_products.id (вариант = свой product_id)
  qty           SMALLINT UNSIGNED NOT NULL,
  is_on         TINYINT(1) NOT NULL DEFAULT 1,
  seen_price_kop BIGINT NULL,                                     -- цена, которую покупатель видел при добавлении: «цена изменилась»
  added_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, product_id),
  KEY (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. ВАРИАНТЫ: группа «один товар — цвет/размер». Каждый вариант — обычная строка vs_biz_products (свой артикул, цена, остатки).
CREATE TABLE IF NOT EXISTS vs_shop_variant_groups (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  main_product_id BIGINT UNSIGNED NOT NULL,                       -- карточка в ленте и адрес /market/p/<slug>-<main>/
  axes          JSON NOT NULL,                                    -- [["color","Цвет"],["size","Размер"]] — подписи осей
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_main (main_product_id),
  KEY (company_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS vs_shop_variants (
  group_id      BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  color         VARCHAR(40) NULL,
  color_hex     CHAR(7) NULL,
  size          VARCHAR(20) NULL,
  sort          SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (group_id, product_id),
  UNIQUE KEY uq_product (product_id),
  KEY (company_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. ПРОМОКОДЫ МАГАЗИНА (скидку даёт продавец). Автоматические акции продавца — vs_biz_promos пакета 52, не здесь.
CREATE TABLE IF NOT EXISTS vs_shop_promocodes (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  code          VARCHAR(20) NOT NULL,                             -- A-Z, 0-9, А-Я, «-»; хранится в ВЕРХНЕМ регистре
  kind          ENUM('percent','rub') NOT NULL,
  value         BIGINT UNSIGNED NOT NULL,                         -- percent: 1..50; rub: копейки
  min_total_kop BIGINT UNSIGNED NOT NULL DEFAULT 0,
  starts_at     DATETIME NOT NULL,
  ends_at       DATETIME NOT NULL,
  uses_limit    INT UNSIGNED NULL,
  uses          INT UNSIGNED NOT NULL DEFAULT 0,
  per_user      TINYINT UNSIGNED NOT NULL DEFAULT 1,
  status        ENUM('active','stopped') NOT NULL DEFAULT 'active',
  created_by    BIGINT UNSIGNED NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_code (company_id, code),
  KEY (company_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS vs_shop_promocode_uses (
  promocode_id  BIGINT UNSIGNED NOT NULL,
  user_id       BIGINT UNSIGNED NOT NULL,
  order_id      BIGINT UNSIGNED NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (promocode_id, order_id),
  KEY (promocode_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. ВОЗВРАТЫ И СПОРЫ (ЗоЗПП ст. 26.1, 18–22). Деньги здесь не двигаются: на этапе 2 возвращает продавец; на этапе 3 — касса 26 (Refunds).
CREATE TABLE IF NOT EXISTS vs_shop_returns (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  number        VARCHAR(20) NOT NULL,
  order_id      BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  buyer_user_id BIGINT UNSIGNED NOT NULL,
  idem_key      CHAR(32) NULL,
  reason        ENUM('not_fit','changed','defect','wrong','damaged') NOT NULL,
  text          VARCHAR(1000) NULL,
  photos        JSON NULL,                                        -- имена файлов после конвейера фото (vslImage), до 5
  refund_kop    BIGINT NOT NULL DEFAULT 0,                        -- расчёт сервера по снимку цен заказа
  status        ENUM('new','seller_ok','seller_refused','dispute','admin_ok','admin_refused','refunded','closed','cancelled') NOT NULL DEFAULT 'new',
  seller_answer VARCHAR(1000) NULL,
  admin_answer  VARCHAR(1000) NULL,
  admin_id      BIGINT UNSIGNED NULL,
  buyer_sent_at DATETIME NULL,
  seller_deadline DATETIME NOT NULL,
  dispute_at    DATETIME NULL,
  dispute_deadline DATETIME NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_number (number),
  UNIQUE KEY uq_idem (buyer_user_id, idem_key),
  KEY (order_id),
  KEY (company_id, status),
  KEY (buyer_user_id, created_at),
  KEY (status, seller_deadline)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS vs_shop_return_items (
  return_id     BIGINT UNSIGNED NOT NULL,
  order_item_id BIGINT UNSIGNED NOT NULL,
  qty           INT UNSIGNED NOT NULL,
  PRIMARY KEY (return_id, order_item_id),
  KEY (order_item_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS vs_shop_return_log (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  return_id     BIGINT UNSIGNED NOT NULL,
  actor_kind    ENUM('buyer','seller','admin','system') NOT NULL,
  actor_id      BIGINT UNSIGNED NOT NULL DEFAULT 0,
  action        VARCHAR(40) NOT NULL,
  text          VARCHAR(1000) NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (return_id, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. ОТЗЫВ ↔ ПОКУПКА. Сам отзыв — в таблице отзывов пакета 06 (один учёт оценок продавца). Здесь — замок «один отзыв на одну покупку».
CREATE TABLE IF NOT EXISTS vs_shop_review_links (
  order_item_id BIGINT UNSIGNED NOT NULL PRIMARY KEY,             -- UNIQUE по сути: второй отзыв на ту же покупку невозможен
  review_id     BIGINT UNSIGNED NOT NULL,                         -- id отзыва пакета 06
  product_id    BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  buyer_user_id BIGINT UNSIGNED NOT NULL,
  rating        TINYINT UNSIGNED NOT NULL,
  hidden        TINYINT(1) NOT NULL DEFAULT 0,                    -- скрыт модератором (не учитывается в оценке товара)
  fraud_score   TINYINT UNSIGNED NOT NULL DEFAULT 0,              -- признаки накрутки (cron), 0..100
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (product_id, hidden),
  KEY (company_id, created_at),
  KEY (fraud_score)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. ЛЮБИМЫЕ МАГАЗИНЫ. Если в пакете 07/22 уже есть подписка на продавца — НЕ создавать, адаптер vssFollow* на неё (вопрос в отчёт).
CREATE TABLE IF NOT EXISTS vs_shop_follows (
  user_id       BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, company_id),
  KEY (company_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. «Сообщить о поступлении».
CREATE TABLE IF NOT EXISTS vs_shop_stock_watch (
  user_id       BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  notified_at   DATETIME NULL,
  PRIMARY KEY (user_id, product_id),
  KEY (product_id, notified_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. РАЗДЕЛЫ ВИТРИНЫ (уровни 1–3) и их связь с категориями сайта. Своих категорий товаров нет: товар живёт в категории сайта (пакет 29).
CREATE TABLE IF NOT EXISTS vs_shop_sections (
  id            INT UNSIGNED NOT NULL PRIMARY KEY,
  parent_id     INT UNSIGNED NOT NULL DEFAULT 0,
  level         TINYINT UNSIGNED NOT NULL,
  title         VARCHAR(120) NOT NULL,
  slug          VARCHAR(64) NOT NULL,
  icon          VARCHAR(160) NULL,                                -- путь к иконке (пакет 36) или ключ значка ядра
  site_cat_ids  JSON NULL,                                        -- [494, 495] — категории сайта
  is_on         TINYINT(1) NOT NULL DEFAULT 0,                    -- показывается, только если есть связь и включено
  sort          INT UNSIGNED NOT NULL DEFAULT 0,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_slug (slug),
  KEY (parent_id, sort)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Подтверждение входа в Кошелёк кодом (сам Кошелёк — пакет 10; код — общий SMS сайта).
CREATE TABLE IF NOT EXISTS vs_shop_wallet_codes (
  user_id       BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  code_hash     CHAR(64) NOT NULL,
  tries         TINYINT UNSIGNED NOT NULL DEFAULT 0,
  expires_at    DATETIME NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Настройки магазина продавца (вкладка «Магазин» бизнес-кабинета). Точки самовывоза — склады 52 с pickup = 1, не здесь.
CREATE TABLE IF NOT EXISTS vs_shop_seller_settings (
  company_id    BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  shop_on       TINYINT(1) NOT NULL DEFAULT 0,                    -- магазин включён (только после принятия Оферты для продавцов)
  offer_version VARCHAR(20) NULL,                                 -- принятая редакция оферты (запись — vs_consents, тип shop_seller_offer)
  prep_days     TINYINT UNSIGNED NOT NULL DEFAULT 1,              -- сборка заказа, рабочих дней
  courier_on    TINYINT(1) NOT NULL DEFAULT 0,
  courier_kop   BIGINT UNSIGNED NOT NULL DEFAULT 0,
  courier_free_from_kop BIGINT UNSIGNED NULL,
  courier_days  TINYINT UNSIGNED NOT NULL DEFAULT 1,
  courier_cities VARCHAR(500) NULL,                               -- города через запятую (пусто — город точек продавца)
  pay_direct    TINYINT(1) NOT NULL DEFAULT 1,                    -- «по счёту продавца» (безнал на р/с из реквизитов 52)
  pay_on_receipt TINYINT(1) NOT NULL DEFAULT 1,
  updated_by    BIGINT UNSIGNED NULL,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Журнал админки «Магазин» — общий vs_biz_audit пакета 52 (actor_kind='admin', action 'shop_*'). Своей таблицы журнала нет.
-- ПРОВЕРКА: SHOW TABLES LIKE 'vs_shop_%' → 15 таблиц; SHOW COLUMNS FROM vs_biz_orders LIKE 'checkout_id' → есть.
-- Затем: shop_sections_seed.sql (заготовка разделов, все выключены до связи с категориями сайта).
