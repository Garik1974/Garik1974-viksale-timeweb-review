CREATE TABLE IF NOT EXISTS vs_complaints (
  id             BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  target_type    VARCHAR(16) NOT NULL,
  target_id      BIGINT UNSIGNED NOT NULL,
  reporter_id    BIGINT UNSIGNED NOT NULL,
  reporter_role  ENUM('subject','other') NOT NULL,     -- subject — жалуется тот, о ком отзыв
  subject_id     BIGINT UNSIGNED NOT NULL,             -- о ком отзыв (снимок на момент жалобы — для legal_hold и очистки)
  author_id      BIGINT UNSIGNED NOT NULL,             -- автор отзыва
  reason_code    VARCHAR(40) NOT NULL,
  chips          TEXT NULL,                            -- JSON выбранных уточнений (только из каталога)
  comment        TEXT NULL,                            -- рассказ жалобщика (автор отзыва его НЕ видит)
  files          TEXT NULL,                            -- JSON путей скриншотов (через загрузчик блока 4 пакета контента)
  priority       TINYINT(1) NOT NULL DEFAULT 0,
  auto_hidden    TINYINT(1) NOT NULL DEFAULT 0,        -- эта жалоба скрыла отзыв на время проверки
  weight         TINYINT UNSIGNED NOT NULL DEFAULT 1,  -- 0 — у жалобщика 5 отклонённых подряд (блок 6)
  status         ENUM('new','in_review','accepted','rejected','duplicate') NOT NULL DEFAULT 'new',
  decision       ENUM('hide','keep','edit_request','support') NULL,
  decision_note  VARCHAR(500) NULL,                    -- что увидят стороны (без текста жалобы)
  decided_by     BIGINT UNSIGNED NULL,
  decided_at     DATETIME NULL,
  objection      TEXT NULL,                            -- одно возражение автора отзыва после решения
  objection_at   DATETIME NULL,
  due_at         DATETIME NOT NULL,                    -- created_at + sla_hours
  created_at     DATETIME NOT NULL,                    -- UTC_TIMESTAMP() — пишет код явно (время в БД — UTC)
  purge_after    DATETIME NOT NULL,                    -- решение + 1 год (до решения — подача + 1 год, страховка)
  hold_until     DATETIME NULL,                        -- запрос органов или спор: не удалять до этой даты (не дольше 3 лет)
  open_key       TINYINT AS (IF(status IN ('new','in_review'), 1, NULL)) STORED, -- одна открытая жалоба на отзыв от человека
  UNIQUE KEY uq_open (reporter_id, target_type, target_id, open_key),
  KEY idx_target (target_type, target_id, status),
  KEY idx_queue (status, priority, due_at),
  KEY idx_reporter (reporter_id, created_at),
  KEY idx_purge (purge_after)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
