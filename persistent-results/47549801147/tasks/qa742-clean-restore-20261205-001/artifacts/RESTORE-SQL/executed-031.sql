-- ВикСейл — ПАКЕТ 52 «Бизнес-кабинет и магазин». Установка таблиц. Версия 1.0 от 16.10.2026.
-- MySQL 8 / MariaDB 10.5+, InnoDB, utf8mb4. Время — UTC (DATETIME), деньги — копейки (BIGINT).
-- Компания = бизнес-профиль владельца: company_id = user_id владельца (таблица пользователей сайта).
-- Внешние связи — по id, БЕЗ каскадных удалений (FOREIGN KEY не прописаны, как в ТЗ v7 2.1: имена таблиц сайта — по разведке).
-- Повторный запуск безопасен (IF NOT EXISTS). Деньги и ВикКойны здесь НЕ хранятся — только учёт ТЗ v7 (vs_orders, vs_bonus_ledger, Кошелёк).

SET NAMES utf8mb4;

-- 1. Компании кабинета: служебное состояние (блокировка админом, удаление). Реквизиты ИНН/ОГРН — пакет 19 / vs_verifications, не здесь.
CREATE TABLE IF NOT EXISTS vs_biz_companies (
  company_id    BIGINT UNSIGNED NOT NULL PRIMARY KEY,           -- = user_id владельца
  status        ENUM('active','blocked','deleted') NOT NULL DEFAULT 'active',
  block_reason  VARCHAR(255) NULL,
  blocked_by    BIGINT UNSIGNED NULL,                           -- id администратора
  blocked_at    DATETIME NULL,
  onboarding_done TINYINT(1) NOT NULL DEFAULT 0,                -- мастер «Заполните компанию» пропущен/пройден
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  KEY (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Сотрудники (члены компании). Приглашённый, но ещё не принявший — строка со status='invited' и user_id = NULL.
CREATE TABLE IF NOT EXISTS vs_biz_members (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  user_id       BIGINT UNSIGNED NULL,                           -- NULL пока приглашение не принято
  role          ENUM('owner','admin','manager','content','warehouse','accountant') NOT NULL,
  status        ENUM('active','invited','disabled') NOT NULL DEFAULT 'invited',
  display_name  VARCHAR(80) NULL,                               -- имя из профиля сайта (без фамилии целиком)
  invited_by    BIGINT UNSIGNED NULL,
  last_seen_at  DATETIME NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_company_user (company_id, user_id),
  KEY (user_id, status),
  KEY (company_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Приглашения. Контакт — только HMAC (поиск) + шифр (повторная отправка) + маска (показ). Токен — только sha256.
CREATE TABLE IF NOT EXISTS vs_biz_invites (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  member_id     BIGINT UNSIGNED NOT NULL,                       -- строка vs_biz_members со status='invited'
  contact_kind  ENUM('email','phone') NOT NULL,
  contact_hash  CHAR(64) NOT NULL,
  contact_enc   VARBINARY(255) NULL,                            -- стирается после принятия/истечения
  contact_mask  VARCHAR(64) NOT NULL,
  token_hash    CHAR(64) NOT NULL,
  status        ENUM('sent','accepted','expired','revoked') NOT NULL DEFAULT 'sent',
  expires_at    DATETIME NOT NULL,
  sent_count    TINYINT UNSIGNED NOT NULL DEFAULT 1,
  accepted_user_id BIGINT UNSIGNED NULL,
  invited_by    BIGINT UNSIGNED NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_token (token_hash),
  KEY (company_id, status),
  KEY (member_id),
  KEY (contact_hash),
  KEY (status, expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Реквизиты для счетов и актов (КПП, адреса, банк). Расчётный счёт — только шифр (sodium) + последние 4 цифры.
CREATE TABLE IF NOT EXISTS vs_biz_requisites (
  company_id    BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  kpp           CHAR(9) NULL,
  ogrn          CHAR(15) NULL,                                  -- дозаполнение ОГРН/ОГРНИП, если его нет в бизнес-профиле (рег. 47 не спрашивает)
  legal_address VARCHAR(300) NULL,
  post_address  VARCHAR(300) NULL,
  same_address  TINYINT(1) NOT NULL DEFAULT 1,
  docs_email    VARCHAR(190) NULL,
  bank_bik      CHAR(9) NULL,
  bank_name     VARCHAR(160) NULL,
  bank_corr     CHAR(20) NULL,                                  -- корр. счёт банка — открытые данные банка
  account_enc   VARBINARY(128) NULL,                            -- nonce + шифр расчётного счёта
  account_last4 CHAR(4) NULL,
  updated_by    BIGINT UNSIGNED NULL,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Товары компании (карточка каталога). Объявление на сайте — listing_id (публикация через общую модерацию и лимиты ТЗ v7).
CREATE TABLE IF NOT EXISTS vs_biz_products (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  sku           VARCHAR(64) NOT NULL,
  barcode       VARCHAR(32) NULL,
  title         VARCHAR(150) NOT NULL,
  cat_id        BIGINT UNSIGNED NULL,                           -- категория сайта (пакет 29), своей таблицы категорий нет
  description   TEXT NULL,
  price_kop     BIGINT NOT NULL,
  old_price_kop BIGINT NULL,                                    -- зачёркнутая цена — только по правилу честной цены
  vat           ENUM('none','0','10','20') NOT NULL DEFAULT 'none',
  attrs         JSON NULL,
  status        ENUM('draft','moderation','active','rejected','paused','archived') NOT NULL DEFAULT 'draft',
  pause_reason  ENUM('none','user','no_stock') NOT NULL DEFAULT 'none',
  reason        VARCHAR(255) NULL,                              -- причина отказа модерации
  listing_id    BIGINT UNSIGNED NULL,
  stock_tracked TINYINT(1) NOT NULL DEFAULT 0,                  -- 1 — есть строки остатков (иначе «Нет в наличии» не ставится)
  import_id     BIGINT UNSIGNED NULL,
  created_by    BIGINT UNSIGNED NULL,
  updated_by    BIGINT UNSIGNED NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at    DATETIME NULL,
  UNIQUE KEY uq_company_sku (company_id, sku),
  UNIQUE KEY uq_listing (listing_id),
  KEY (company_id, status, updated_at),
  KEY (company_id, cat_id),
  KEY (company_id, price_kop),
  KEY (import_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Фото товаров: только файлы, прошедшие единый конвейер фото (vslImage ядра). product_id = NULL — загружено, ещё не привязано.
CREATE TABLE IF NOT EXISTS vs_biz_product_photos (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NULL,
  file          VARCHAR(160) NOT NULL,                          -- имя .webp внутри папки фото пакета
  sort          SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  created_by    BIGINT UNSIGNED NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (company_id, product_id, sort),
  KEY (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Склады / магазины / пункты выдачи. Лимит — subscriptions.tiers.*.addresses (ТЗ v7), не свой.
CREATE TABLE IF NOT EXISTS vs_biz_warehouses (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  title         VARCHAR(100) NOT NULL,
  kind          ENUM('warehouse','store','pickup','office') NOT NULL DEFAULT 'warehouse',
  address       VARCHAR(300) NULL,
  hours         VARCHAR(120) NULL,
  pickup        TINYINT(1) NOT NULL DEFAULT 0,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at    DATETIME NULL,
  KEY (company_id, deleted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Остатки (товар × склад). Изменения — только в транзакции с SELECT … FOR UPDATE.
CREATE TABLE IF NOT EXISTS vs_biz_stock (
  product_id    BIGINT UNSIGNED NOT NULL,
  wh_id         BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  qty           INT UNSIGNED NOT NULL DEFAULT 0,
  reserved      INT UNSIGNED NOT NULL DEFAULT 0,                -- этап 2 (заказы)
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (product_id, wh_id),
  KEY (company_id, wh_id),
  KEY (company_id, qty)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. История цен (для правила честной зачёркнутой цены). Открытый период — to_at IS NULL. listed=1 — товар был в продаже.
CREATE TABLE IF NOT EXISTS vs_biz_price_history (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NOT NULL,
  price_kop     BIGINT NOT NULL,
  listed        TINYINT(1) NOT NULL DEFAULT 0,
  from_at       DATETIME NOT NULL,
  to_at         DATETIME NULL,
  changed_by    BIGINT UNSIGNED NULL,
  KEY (product_id, from_at),
  KEY (product_id, to_at),
  KEY (company_id, from_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Акции продавца (скидки на свои товары).
CREATE TABLE IF NOT EXISTS vs_biz_promos (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  title         VARCHAR(80) NOT NULL,
  kind          ENUM('percent','rub') NOT NULL,
  value         BIGINT UNSIGNED NOT NULL,                       -- percent: 1..max_discount_pct; rub: копейки
  starts_at     DATETIME NOT NULL,
  ends_at       DATETIME NOT NULL,
  status        ENUM('active','stopped') NOT NULL DEFAULT 'active',   -- scheduled/ended вычисляются по датам
  synced        ENUM('none','started','ended') NOT NULL DEFAULT 'none',  -- cron: цены объявлений обновлены на начало/конец акции
  created_by    BIGINT UNSIGNED NULL,
  stopped_by    BIGINT UNSIGNED NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  KEY (company_id, status, ends_at),
  KEY (status, starts_at, ends_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_biz_promo_items (
  promo_id      BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (promo_id, product_id),
  KEY (product_id),
  KEY (company_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Массовые загрузки. Файл — вне публичной папки (stored_name), удаляется после обработки.
CREATE TABLE IF NOT EXISTS vs_biz_imports (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  user_id       BIGINT UNSIGNED NOT NULL,                       -- кто загрузил (сотрудник)
  kind          ENUM('xlsx','csv','yml','feed') NOT NULL,
  file_name     VARCHAR(120) NOT NULL,                          -- имя от пользователя, очищенное — только для показа
  stored_name   VARCHAR(80) NULL,                               -- случайное имя на диске; NULL — файл удалён
  size_bytes    BIGINT UNSIGNED NOT NULL DEFAULT 0,
  status        ENUM('uploaded','queued','processing','done','failed','cancelled') NOT NULL DEFAULT 'uploaded',
  mode          ENUM('create_update','update_only','prices_stocks') NULL,
  publish       TINYINT(1) NOT NULL DEFAULT 0,
  columns_json  JSON NULL,
  mapping       JSON NULL,
  meta          JSON NULL,                                      -- кодировка/разделитель CSV, лист XLSX
  rows_total    INT UNSIGNED NOT NULL DEFAULT 0,
  rows_done     INT UNSIGNED NOT NULL DEFAULT 0,                -- курсор: сколько строк данных обработано
  rows_ok       INT UNSIGNED NOT NULL DEFAULT 0,
  rows_err      INT UNSIGNED NOT NULL DEFAULT 0,
  created_new   INT UNSIGNED NOT NULL DEFAULT 0,
  updated_cnt   INT UNSIGNED NOT NULL DEFAULT 0,
  error_code    VARCHAR(32) NULL,
  locked_until  DATETIME NULL,
  stopped_by_admin BIGINT UNSIGNED NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  started_at    DATETIME NULL,
  finished_at   DATETIME NULL,
  KEY (company_id, created_at),
  KEY (status, locked_until),
  KEY (company_id, user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_biz_import_errors (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  import_id     BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  row_no        INT UNSIGNED NOT NULL,
  field         VARCHAR(40) NOT NULL,
  code          VARCHAR(32) NOT NULL,
  text          VARCHAR(255) NOT NULL,
  KEY (import_id, row_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11а. Загрузка по ссылке (YML-фид) — флаг biz.import_feed. Одна ссылка на компанию.
CREATE TABLE IF NOT EXISTS vs_biz_feeds (
  company_id    BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  url           VARCHAR(500) NOT NULL,
  every_h       SMALLINT UNSIGNED NOT NULL,
  status        ENUM('on','off','error') NOT NULL DEFAULT 'on',
  last_at       DATETIME NULL,
  next_at       DATETIME NULL,
  last_import_id BIGINT UNSIGNED NULL,
  last_error    VARCHAR(32) NULL,
  updated_by    BIGINT UNSIGNED NULL,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  KEY (status, next_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Вопросы покупателей о товаре (флаг biz.questions). Автор наружу — «Покупатель», без ПДн.
CREATE TABLE IF NOT EXISTS vs_biz_questions (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NULL,
  listing_id    BIGINT UNSIGNED NOT NULL,
  asker_user_id BIGINT UNSIGNED NOT NULL,
  text          VARCHAR(1000) NOT NULL,
  answer        VARCHAR(1000) NULL,
  answered_by   BIGINT UNSIGNED NULL,
  answered_at   DATETIME NULL,
  status        ENUM('open','answered','hidden') NOT NULL DEFAULT 'open',
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (company_id, status, created_at),
  KEY (listing_id, status),
  KEY (asker_user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Документы: акты и сверки за услуги ВикСейл (суммы — из vs_orders ТЗ v7, здесь только ссылка и итог для показа).
CREATE TABLE IF NOT EXISTS vs_biz_docs (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  kind          ENUM('act','reconciliation','invoice') NOT NULL,
  period        VARCHAR(7) NOT NULL,                            -- '2026-09' (акт) / '2026-Q3' (сверка) / '2026-10' (счёт)
  number        VARCHAR(40) NULL,
  amount_kop    BIGINT NOT NULL DEFAULT 0,
  product_code  VARCHAR(64) NOT NULL DEFAULT '',                -- для счёта: 'sub.max'; у актов/сверок — '' (чтобы UNIQUE работал)
  status        ENUM('requested','ready','accepted','disputed') NOT NULL DEFAULT 'requested',
  dispute_text  VARCHAR(1000) NULL,
  requested_by  BIGINT UNSIGNED NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_doc (company_id, kind, period, product_code),
  KEY (company_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. Витрина магазина (публичная страница /shop/<slug>-<id>/). Карточка компании (логотип, обложка) — vs_business_cards пакета 19.
CREATE TABLE IF NOT EXISTS vs_biz_showcase (
  company_id    BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  about         VARCHAR(3000) NULL,
  banner        VARCHAR(160) NULL,
  pinned        JSON NULL,                                      -- id товаров, ≤ 10 (Максимальная/Ультра)
  sections      JSON NULL,                                      -- [{id,title,cat_id,order}]
  show_requisites TINYINT(1) NOT NULL DEFAULT 1,
  hours         VARCHAR(120) NULL,
  updated_by    BIGINT UNSIGNED NULL,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Журнал действий компании и администраторов ВикСейл в разделе «Бизнес» (кто, что, когда, IP).
CREATE TABLE IF NOT EXISTS vs_biz_audit (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL DEFAULT 0,             -- 0 — действие админа без компании (выключатели)
  actor_kind    ENUM('user','admin','system') NOT NULL DEFAULT 'user',
  user_id       BIGINT UNSIGNED NOT NULL DEFAULT 0,
  product_id    BIGINT UNSIGNED NULL,
  action        VARCHAR(64) NOT NULL,
  meta          JSON NULL,
  ip            VARBINARY(16) NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY (company_id, created_at),
  KEY (product_id, created_at),
  KEY (actor_kind, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. ЭТАП 2 (флаг biz.orders): заказы БЕЗ приёма денег через ВикСейл (оплата при получении / напрямую продавцу).
CREATE TABLE IF NOT EXISTS vs_biz_orders (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  company_id    BIGINT UNSIGNED NOT NULL,
  number        VARCHAR(20) NOT NULL,
  buyer_user_id BIGINT UNSIGNED NOT NULL,
  buyer_short   VARCHAR(40) NOT NULL,                           -- «Анна К.» — минимум ПДн
  total_kop     BIGINT NOT NULL DEFAULT 0,
  delivery      ENUM('pickup','courier','service') NOT NULL DEFAULT 'pickup',
  pay           ENUM('on_receipt','direct') NOT NULL DEFAULT 'on_receipt',
  status        ENUM('new','confirmed','packed','shipped','ready','done','cancelled') NOT NULL DEFAULT 'new',
  tracking      VARCHAR(64) NULL,
  comment       VARCHAR(500) NULL,
  deadline_at   DATETIME NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_number (number),
  KEY (company_id, status, created_at),
  KEY (buyer_user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vs_biz_order_items (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  order_id      BIGINT UNSIGNED NOT NULL,
  company_id    BIGINT UNSIGNED NOT NULL,
  product_id    BIGINT UNSIGNED NULL,
  title         VARCHAR(150) NOT NULL,
  qty           INT UNSIGNED NOT NULL,
  price_kop     BIGINT NOT NULL,
  KEY (order_id),
  KEY (company_id, product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ПРОВЕРКА после установки:
--   SHOW TABLES LIKE 'vs_biz_%';                      → 20 таблиц
--   SHOW CREATE TABLE vs_biz_products;                → UNIQUE KEY uq_company_sku (company_id, sku)
-- Владельцы-члены создаются сами при первом входе в /business/ (vsbCtx), заполнять vs_biz_members вручную не нужно.
