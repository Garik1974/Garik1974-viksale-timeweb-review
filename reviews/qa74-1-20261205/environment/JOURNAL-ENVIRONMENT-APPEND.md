# QA74-1 — добавление в журнал сборки: окружение

Baseline: `4cb96d75e0dc90d7562f4c029a70a1990abd3584`. Последнее live чтение: **5 декабря 2026, 20:16:18.671 МСК / 17:16:18.671 UTC**.

**Итог среды — BLOCKED для полного target readiness. Разрешённые ограниченные чтения завершены.** QA73 sandbox PASS, QA74 route/domain/static `/shop/`, CLI/Board metadata и Cron зачтены без повторения.

- **19:49:39 МСК, PASS / WEB_PROVIDER:** существующая документированная server PHP-info страница показала PHP 8.4.28, origin совпал с Host панели. Server API безопасная проекция не нашла. Target web runtime этим не доказан.
- **20:01:00 МСК, PASS / PANEL:** точный отдельный native Shop origin найден в фактическом href раскрытой строки; соответствие отдельному source root подтверждено без изменения настроек.
- **20:01:27 МСК, PASS / STATIC_CONFIG:** pinned Board loader + pure carrier разрешили дополнительную ветку `shop_strip`: enabled=false, account не зарегистрирован. Реквизиты выключенной ветки не разрешались; DB не открывалась.
- **20:01:46 МСК, BLOCKED / SOURCE V1:** native Shop entry и Db.php pins совпали, исторический settings-loader pin — нет. Unknown content/hash не экспортированы, tokenizer не запускался. Это не доказательство drift. db.local существует по stat, shop.runtime отсутствует по stat.
- **20:03:08 и 20:08:56 МСК, PASS в узкой области:** один current-EUID process snapshot дал один SHELL_NAME вне двух диагностических процессов; три source maintenance gates и их exact roles статически выключены/не зарегистрированы. Cron не повторялся; приложение и задачи не запускались. Полный consumer registry и native job metadata остаются BLOCKED.
- **Factory 002:** terminal capture неполон; результат не принят. **20:10:41 МСК, PASS / SOURCE 003:** bounded projection полностью получена. `pdo()` объявляет config/db.local.php и поля host/port/name/user/pass; constructor identifier скрыт и direct new PDO не доказан. Unknown settings loader и полный web callflow остаются ограничениями.
- **20:14:18 МСК, BLOCKED parser V1 → 20:16:18 МСК, PASS / STATIC_CONFIG V2:** объявленный Shop DB input соответствует exact pure JSON/base64 carrier. Host/port равны Board input, schema/username отличаются. Grants Доски на Shop не переносятся. Ни PHP/config evaluation, ни SQL connection не выполнялись; значения и секреты остались в RAM.

**Точный stop:** до самостоятельного подтверждения тестового назначения отдельного Shop schema/principal новое соединение не открывать. Target WEB PHP_VERSION/PHP_SAPI и native SQL identity не установлены; в изученных handler sources нет допустимой ветки без bootstrap side effects. Для полного consumer PASS нужен authoritative registry account/service/external и native metadata действующих consumers. Эти пункты — недостающие факты следующего этапа, без новых live действий в текущей ветке.

Timeweb install/write/DB mutation/mail отсутствуют; основной домен не переключён. Публичный пакет содержит safe SHA manifest и primary receipts; code/transports с host-root literals и raw source cache исключены.

[Отчёт](QA741-ENVIRONMENT-REPORT.md) · [Машинный итог](QA741-ENVIRONMENT-FINAL.json) · [Безопасный provenance](QA741-SAFE-OBSERVER-PROVENANCE.json).
