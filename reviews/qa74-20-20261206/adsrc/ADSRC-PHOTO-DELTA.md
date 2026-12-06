# QA74-20 · ADSRC-01: минимальная дельта фото-входа

**OPEN для будущего сквозного прогона; PASS только статической подготовки дельты.**
В этом направлении не выполнялись CGI, SQL, продукт, браузер, публикация или доставка.
Принятый браузерный PASS `47621420411` принят без повтора. ACT-01 не повторяется;
GROWTH-01 OPEN, Timeweb HOLD. Исходные файлы QA17/QA19 и код продукта не менялись.

## Среда, ревизии и проверяемые файлы

- Подготовка: Chat/scratch, Python AST и синтаксический разбор JS через уже установленный Node VM; JS не исполнялся.
- Время точной проверки записано в `SOURCE-PINS.json` и `STATIC-CHECKS.json` (UTC и МСК).
- Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`: все **141/141** локальных входов сверены по длине и SHA256; дерево `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`.
- COPY-VikSale `00d76fdd0c078e675ad673cdfffe02339e819c48`: **8/8** добавленных оригиналов сверены по длине, SHA256 и Git blob; дерево149 `c82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9`.
- Основы: [закрытый QA19](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7e290b2a4426c75c84298ade1751eb96f7497c6b/reviews/qa74-19-20261206/QA7419-RESULT.md), [первичный QA17](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/adsrc/QA7417-ADSRC.json).
- `ADSRC-PHOTO-DELTA.patch` — обозримая текстовая дельта относительно замороженного пакета QA17; `overlay/` — полные будущие тестовые файлы, не готовый автономный пакет запуска. `OVERLAY-MANIFEST.json` содержит before/after SHA256 каждого файла.
- `SOURCE-PINS.json` — точные исходные SHA256/blob/пути; `CANDIDATE-LOCAL-VERIFICATION.json` — проверка141; `STATIC-CHECKS.json` — фактически выполненные проверки. Обвязка и продуктовые ссылки предназначены для закрытого рабочего репозитория.

## Состав восьми файлов overlay

| Файл | Дельта только тестовой обвязки |
|---|---|
| `schema/06-native-photo-table.sql` | Контракт `vs_addad_photos` в новой синтетической БД. Ни одной строки фото, объявлений или источника не вставляет |
| `schema/SCHEMA-CONTRACT.json` | Девятая новая таблица; точные columns/defaults/indexes; фото исключены из списка отсутствующих таблиц и добавлены в нулевую событийную базу |
| `schema/schema_runtime.py` | Принимает новый pinned SQL; сверяет все фото-колонки/индексы/engine/collation и отсутствие посторонних FK/CHECK; роли, legal и остальные правила оставлены |
| `photo_support.py` | До создания runtime/БД сверяет квитанцию CGI и исходные binary/module hashes; затем привязывает только принадлежащие runtime input/upload/temp/media, проверяет native URL→SQL→файл и квитанцию полного удаления |
| `adsrc_worker.py` | Два обязательных аргумента pinned capability gate, ранняя проверка до runtime; bind перед HTTP; проверка очистки после штатного runtime.close |
| `browser_probe.py` | Один настоящий multipart перед draft; подставляет только возвращённый photo.id; запрещает второй POST каждого выбранного mutation route; ровно photo→draft→publish; строгие проверки SQL/API/DOM П59 и снимка сохранены |
| `fixtures/qa7419-photo.png` | Неизменная PNG32×32 RGB8, 99B, только IHDR/IDAT/IEND, без метаданных |
| `fixtures/qa7419-photo-multipart.bin` | Неизменное тело263B, один `photo`, boundary `----qa7419-photo-00000001`; без ID объявления и auth-данных |

В `environment/linux_flow.py`, `native-observer.php`, `webdriver.py`, восьми оригиналах и141 файлах кандидата изменений **нет**. Gateway65536B и статический allowlist сохранены. Отдельный HTTP GET WebP не нужен выбранному API-сценарию: native URL связывается с собственной строкой и точным файлом чтением. Это не проверка показа фото в полном UI формы.

## Фото-схема и данные

Источник базового CREATE — COPY `29_Форма подачи объявления/1_Файлы_для_сайта/sql/addad_install.sql`, SHA256 `8ed037d55566afff2c8181cd30f4f472941d0061b6c4b7d007e78839addccc6e`; добавления — `lib/listings/VsListingPublicationMigration.php`, SHA256 `c6f3834ba5b9b6d26b5a1cb93f517b6be8a137b4f480960b269fcf5055ab731d`. Полная миграция не вызывается.

`id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT`; `user_id BIGINT UNSIGNED NOT NULL`;
`file VARCHAR(64) NOT NULL`; `listing_id BIGINT UNSIGNED NULL`;
`created_at DATETIME NOT NULL`; `position SMALLINT UNSIGNED NOT NULL DEFAULT0`;
`rotation SMALLINT UNSIGNED NOT NULL DEFAULT0`. Иных defaults для первых пяти полей не вводим.
Индексы: `PRIMARY(id)`, `idx_user(user_id,listing_id)`, `idx_orphan(listing_id,created_at)`,
`idx_listing_position(listing_id,position,id)`. Только PRIMARY уникален. InnoDB/utf8mb4/utf8mb4_unicode_ci; FK/CHECK/file-unique не добавлены.

PNG SHA256 `9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f`;
multipart SHA256 `2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87`.
Native лимиты остаются: UPLOAD_ERR_OK и `is_uploaded_file`, JPEG/PNG/WebP, ≤10485760B,
стороны1..6000, ≤24000000px, native photo60/час, <100 непривязанных фото, штатный лимит публикации.
Fallback GD принимает существующий maxSide1600 и quality82. Не добавляется отсутствующий `vslPhotoPipeline`; полная media-v1.1 не объявляется принятой.

## Точные контрольные точки единственного будущего сценария

| Шаг | Обязательное измерение |
|---|---|
| Предпрогон | Свежая синтетическая БД; все события и фото0; точная схема; доступные лимиты upload; неизменные pinned sources и роли |
| Вход | Seller32002: native user/private/active/verified; CSRF и cookie берутся из штатного входа. Staff32003: native moderator/password+OTP; готовые сессии не создаются |
| Один upload | Браузер POST `/api/v7/lk/addad/photo` с точным263B multipart, native Origin/CSRF. Ответ200 JSON/no-store содержит `id=P,url=/uploads/ads/new/<32hex>.webp` |
| Фото до draft | Одна SQL-строкаP: user_id32002, listing_idNULL, position0, rotation0. URL filename совпадает со строкой и owned regular WebP32×32; SHA256/размер зафиксированы; `.stage-*` и upload_tmp пусты |
| Один draft | `photos:[{id:P,rot:0}]`; native ответ `draft.id=D`. SQL подтверждаетD/owner32002/listing_idNULL/одну фотографиюP. Источники и ads всё ещё0 |
| Один publish | Только `{"draft_id":D}`. Ответ `publish.id=A`, moderation, editedfalse, hidden1, term_startsafter_approval, consent_version2026-10-10. Ровно одна попытка, без retry |
| Корреляция | A=ads.id=photo.listing_id=draft.listing_id=ext.listing_id=source.ad_id; P остаётся тем же фото/owner/file/hash, position0/rotation0. D и A — разные сущности; числового D≠A не требуем |
| Источник и П59 | Ровно одна native postcommit запись с user32002/net_h8B; источник вручную не вызывается и не вставляется. SQL/API/DOM имеют одну uid-группу и одну network-группу, n1/accounts1; полные HMAC/IP не экспортируются |
| Финал | Ledger ровно photo,draft,publish; source row1, photo1, одна native Today request; неизменная строгая метрика/label/value/caption/geometry/safe capture; фото/схема/роли/исходники неизменны после измерения |

`sus_min` не заменяется5: feature-row отсутствует, существующая bool-feature даётfalse→0; прежний исторический default функции отдельно сохранён. Порог и защиты не ослабляются. Уже принятый ACT не выполняется.

## CGI-профиль и область записи

Будущие binary/profile должны совпасть с фактической квитанцией направления1:
`/usr/bin/php-cgi8.3`, PHP8.3.6/cgi-fcgi, Ubuntu24 image20261129.29.1/Linux/X64, `-n`,
`extension_dir=/usr/lib/php/20230831`, pdo/mysqlnd/pdo_mysql/mbstring/ctype/fileinfo/iconv
и только проверенный существующий `gd.so`. Сверяются хеши binary, семи baseline modules иGD;
сохраняются точные network/mail/process disables и timeout22s. `webp_encoded_readback`
означает PNG decode→WebP encode→header/file readback; это **не** утверждение отдельного WebP decode.
Host ini не включается, observer и session.save_path остаются прежними.

Принадлежащие runtime пути: `<runtime.private_dir>/f` (PNG и multipart0600), `/u` (CGI upload),
`/t` (sys_temp), все0700; media — `<runtime.app_root>/public_html/uploads/ads/new`.
Каждый компонент сверяется через lstat/realpath/uid; вводы читаются через O_NOFOLLOW и dev/ino/size.
Native `.stage-<32hex>` создаётся самим продуктом со штатным0755 внутри закрытого ancestor;
его права не меняются. Нативное finally/shutdown очищает stage; полный cleanup отдельно проверяет
исчезновение private,input,upload,temp,media после runtime.close. Неудачная частичная подготовка также
попадает в квитанцию очистки. Удаление чужих файлов не добавлено.

## Условия, без которых запускать нельзя

1. **Фактический CGI PASS** с первоначальной квитанцией, текущими hashes и успешной очисткой. `preflight/CGI-GATE.json` должен быть получен из проверенной первичной квитанции, а не заполнен предположениями; весьgate pinned SHA256 подаёт интегратор. В этом overlay PASS-gate отсутствует намеренно. Его контракт — `CGI-GATE.template.json` вне запуска.
2. **Перенести принятый короткий browser TMPDIR/profile в будущий ADSRC запуск.** Данная photo-only delta оставляет прежний QA17 browser path и честно не делает полный пакет runnable. Простое переименование всего PHP root недопустимо: прежний native-observer и schema helper требуют `/tmp/qa743-shop-...`. Минимальное подключение — отдельно проверенный принадлежащий запуску короткий browser subtree с согласованным owner/identity/cleanup, при сохранении private PHP-root; браузерную диагностику повторять не нужно.
3. **Собрать и независимо сверить новый private manifest/coordinator**, который включает восьмифайловую delta, capability gate/shared profile и не подменённые значения ImageOS/ImageVersion/RUNNER_OS/RUNNER_ARCH. Guard до runtime не позволит продолжить при несовпадении image/binary/modules/receipt. Не выполнять старый41-file пакет с неполным overlay.
4. **До единственного сценария** повторно сверить в его новой БД полную схему, нулевые события, роли/CSRF/legal/limits/owned paths, отдельный network namespace и закрытую локальную OTP-доставку. Это будущий предпрогон, не разрешение на выполнение SQL сейчас.

Следующий исполнитель — интегратор. После первичной CGI-квитанции он фиксирует фактический gate либо конкретный BLOCKED, переносит уже принятую browser path-привязку и отдаёт полный manifest независимому проверяющему. Нового сквозного ADSRC запуска в QA74-20 нет.
