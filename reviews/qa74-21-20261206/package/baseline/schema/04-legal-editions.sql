-- Exact P49 block 1: five columns and both immutable-edition triggers.
-- Preflight requires these columns/triggers absent in the fresh fixture.
ALTER TABLE vs_legal_versions
  ADD COLUMN effective_at   DATETIME     NULL COMMENT 'UTC: с этой даты действует для всех; NULL = сразу',
  ADD COLUMN summary        TEXT         NULL COMMENT 'что изменилось — 1–8 строк, простыми словами',
  ADD COLUMN accept_mode    ENUM('accept','ack','none') NOT NULL DEFAULT 'none' COMMENT 'accept — Соглашение/Оферта; ack — Политика (ознакомлен); none — без окна',
  ADD COLUMN audience       ENUM('all','business') NOT NULL DEFAULT 'all',
  ADD COLUMN notify_started DATETIME     NULL;
-- Защита от правки опубликованного текста (только дописывание; дата вступления может быть перенесена ТОЛЬКО на более позднюю).
DROP TRIGGER IF EXISTS vs_legal_versions_bu;
DROP TRIGGER IF EXISTS vs_legal_versions_bd;
DELIMITER //
CREATE TRIGGER vs_legal_versions_bu BEFORE UPDATE ON vs_legal_versions FOR EACH ROW
BEGIN
  IF NEW.body <> OLD.body OR NEW.sha256 <> OLD.sha256 OR NEW.version <> OLD.version OR NEW.slug <> OLD.slug OR NEW.published_at <> OLD.published_at THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'СТОП: текст опубликованной редакции не меняется — создайте новую редакцию';
  END IF;
  IF OLD.effective_at IS NOT NULL AND (NEW.effective_at IS NULL OR NEW.effective_at < OLD.effective_at) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'СТОП: дату вступления можно только отодвинуть';
  END IF;
END//
CREATE TRIGGER vs_legal_versions_bd BEFORE DELETE ON vs_legal_versions FOR EACH ROW
BEGIN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'СТОП: редакции документов не удаляются';
END//
DELIMITER ;
