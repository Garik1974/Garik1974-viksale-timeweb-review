CREATE TABLE IF NOT EXISTS vs_sec_passes (
  id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  admin_id    INT UNSIGNED  NOT NULL,
  sections    VARCHAR(1500) NOT NULL,                -- JSON-массив ключей menu59.json; «Финансы» — только если отметил Владелец/Бухгалтер (письмо обоим)
  permanent   TINYINT(1)    NOT NULL DEFAULT 0,      -- 1 — «Постоянный (до отзыва)», until_at = 2099-12-31
  until_at    DATETIME      NOT NULL,
  granted_by  INT UNSIGNED  NOT NULL,
  granted_role VARCHAR(16)  NOT NULL,                -- owner | accountant
  note        VARCHAR(200)  NULL,                    -- «что сделать» (видно администратору)
  created_at  DATETIME      NOT NULL,
  revoked_at  DATETIME      NULL,
  revoked_by  INT UNSIGNED  NULL,
  PRIMARY KEY (id), KEY ix_admin (admin_id, until_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
