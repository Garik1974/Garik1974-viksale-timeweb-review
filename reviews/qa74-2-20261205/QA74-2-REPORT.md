# ВикСейл · QA74-2 · кандидат и чистое восстановление

**Фиксация кандидата — PASS. Чистое синтетическое восстановление — PASS, 6/6 шагов. Допуск к тестовой установке Timeweb — BLOCKED.**

База: QA74-1 `b6a0dd66855619a27188d5a808480c294fdaa397` и QA73 `a75b922eee59a21530283400f70789ef8ea21c92`. Репозиторий `Garik1974/Garik1974-viksale-timeweb-review` проверен как private до публикации входов. В этом этапе Timeweb-запросов и изменений — **0**; рабочая БД не читалась и не выгружалась. [Приватность репозитория](runtime/REPOSITORY-PRIVACY.json), [первичная квитанция исполнителя](evidence/run-47549801147/QA742-EXECUTOR-RESULT.json).

После обрыва владелец вернул согласованный репозиторий в Private; повторная проверка API 2026-12-05 18:18:46 UTC подтвердила закрытую видимость и право записи. Итоговый пакет размещается в `reviews/qa74-2-20261205/`, журнал — в `reviews/qa72-main32-20261205/BUILD-JOURNAL-QA72.md`. В `COPY-VikSale` выполнены только чтения, публикации не было. При завершении этого этапа песочница повторно не запускается. [Квитанция места публикации](runtime/PRIVATE-DESTINATION.json), [проверка отсутствия запуска Actions от reviews](runtime/PUBLICATION-NO-RUN.json).

## Фактический результат и время

Новый единственный запуск [Actions 47549801147](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47549801147): attempt 1, `max_retries=0`, завершён `success`. Входы опубликованы отдельным commit **`701ddf5fbc4bb546f9a33c113e84cf684f0ad64b`**; новый manifest опубликован последним в **`f36f6cc775fd81342512c457d256add69b34136d`**. Первичные результаты сохранены в **`ce9afd602bf4fb8cada3342ada16e49a184715b7`**, ветка `sandbox-results/run-47549801147-attempt-1`.

5 декабря 2026 года: внешний исполнитель **20:47:09–20:50:22 МСК**; само восстановление **20:49:26–20:50:11 МСК** — соответственно 17:47:09–17:50:22 и 17:49:26–17:50:11 UTC. Durable-публикация выполнена в 17:50:23 UTC; workflow завершён в 17:50:32 UTC. [Submission receipt](runtime/SUBMISSION-RECEIPT.json), [runtime result](evidence/run-47549801147/QA742-RESTORE-RESULT.json), [persistence manifest](evidence/run-47549801147/PERSISTENCE_MANIFEST.json).

| Ветка | Итог | Среда и проверенная граница | Доказательство | Ближайший шаг |
|---|---|---|---|---|
| Кандидат и исходные входы | **PASS** | Проверка commits, размеров, SHA-256 и Git blobs; исходный код сохранён | [Candidate pins](candidate/QA742-CANDIDATE-PINS.json), [member pins](candidate/QA742-ARCHIVE-MEMBER-PINS.json) | Использовать эти точные входы для QA74-3 |
| Native / кабинет | **PASS** восстановления файлов; прежний QA73 PASS зачтён | Отдельный корень: 405 файлов архива, 404 file pins, 383 app pins; новый login/logout не запускался | [Материализация](evidence/run-47549801147/RESTORE-MATERIALIZATION.json) | Подготовить явное HTTP-подключение нового почтового callback |
| Доска | **PASS** | Свежая пустая MySQL schema, 15 DDL, подготовленный SQL/media-снимок, same-ID join и два публичных GET | [Runtime result](evidence/run-47549801147/QA742-RESTORE-RESULT.json), [снимок](restore/input/snapshot/SNAPSHOT.json) | Перенести этот доказанный порядок в следующий одноразовый стенд |
| Магазин | **PASS** восстановления схемы и seed | Другая свежая schema, 27 исходных SQL-файлов; checkout и интерфейсы не запускались | [Runtime result](evidence/run-47549801147/QA742-RESTORE-RESULT.json), [SQL ledger](evidence/run-47549801147/RESTORE-SQL-LEDGER.json) | Закрепить внешнее подключение P55/P59 и объём native HTTP-проверки |
| Почта QA74-1 | **PASS 9/9 — зачтено** | Тот же mail input, callback и native gateway; исходный профиль PHP 8.3.6 CLI. В новом запуске только восстановление файлов | [Профиль и границы зачёта](candidate/QA742-RUNTIME-PROFILES.json) | Связать callback со штатными HTTP customer/staff routes в отдельном test fixture |
| P55/P59 source map | **PASS** | Точные URI, методы, source chain и связь идентификаторов установлены; внешняя HTTP-привязка не объявлена пройденной | [Карта](candidate/commerce-map/QA742-COMMERCE-ROUTE-MAP.json) | Файл маршрутизации и component→webroot manifest |
| Установка на тестовый Timeweb | **BLOCKED** | Нового допуска среды нет; этот запуск относится только к disposable sandbox | [Условия QA74-3](QA743-INPUTS-AND-GATES.json) | Закрыть условия окружения и отдельного разрешённого этапа |

## Что закреплено

Четыре согласованных after-файла штатного входа — `public_html/.htaccess`, `public_html/client-entry.php`, `public_html/lib/ClientPage.php`, `config/source-pins.json` — побайтно совпали с принятыми native и Board пакетами. Все 383 файла native app сохранились между QA72 и фактическим QA73. Правильный материализованный native ZIP имеет SHA `b06033f0…580b1`; альтернативный устаревший ZIP не использован. Полные исходные и новые file pins, происхождение и commits находятся в [реестре кандидата](candidate/QA742-CANDIDATE-PINS.json).

| Точный вход | Размер, байт | SHA-256 |
|---|---:|---|
| `qa73-native-account-input.zip` | 1 384 375 | `b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1` |
| `qa73-board-input-003.zip` | 1 325 553 | `164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48` |
| `qa73-commerce-concurrency-input-002.zip` | 1 362 514 | `7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6` |
| `qa741-mail-input.zip` | 21 355 | `409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81` |
| Новый `qa742-restore-input.zip` — harness и подготовленный снимок | 22 896 | `b7d4062bbd5ad215e46a92f6dc4df099efe0bcdebb1d74606a1eeab08cff61f4` |

Все семь исполнительных входов, включая launcher и WSL bootstrap, закреплены в [INPUT-PINS.json](runtime/INPUT-PINS.json). Продуктовый код, прежние ZIP и принятые QA73 проверки не изменены. Новыми являются обвязка восстановления и синтетический снимок. Три app roots не объединялись; почтовый overlay не подключался молча к старому native fixture.

`ClosedTestLoginMail.php` сохранён с SHA-256 `36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4`; три его native dependencies совпадают с QA73. Зачёт 9/9 относится к фактическому запуску QA74-1 и его PHP CLI/SMTP профилю. Он не является новым доказательством полного customer/staff HTTP-входа или доставки на Timeweb. [Почтовые исходники и pins](candidate/QA742-CANDIDATE-PINS.json).

## Доказательство восстановленной карточки и фото

SQL-снимок и media подготовлены **до запуска**. Рабочие данные и исторические строки QA73 не использовались. Связь фиксирована:

`listing 74201 → draft 74202 → photo 74203 → moderation 74204`.

После импорта SQL подтвердил по одной связанной записи `ads`, `vs_addad_drafts`, `vs_addad_photos`, `ad_moderation`, `vs_ad_review_photos`, а также listing extension, quota и creation receipt. Статус объявления `active`, последняя модерация `approve`, `local_test=false`; совпадают владелец, позиция, поворот, source SHA и reviewed SHA. [Первичная SQL/HTTP-квитанция](evidence/run-47549801147/QA742-RESTORE-RESULT.json).

| Проверка | Фактический результат |
|---|---|
| `GET /ad/74201/` | **200**, 2 955 байт; карточка содержит ссылку на фото `74203` |
| `GET /ad/74201/photo/74203.webp` | **200**, `image/webp`, 136 байт |
| SHA-256 публичного фото | `d9313bbc034c921cac3fc25e09e6f4808a9249c1361be44fd4dab0d122e15ca8` |
| Соответствие снимку | Байты, размер и SHA публичного фото точно совпали с подготовленным reviewed WebP |
| Число HTTP-запросов | Ровно **2 GET** через сохранённый Board dispatcher и PHP CGI |
| Новый upload/login/publish/moderation | Не выполнялись; это восстановление подготовленного состояния |

Сохранён [сам полученный публичный WebP](evidence/run-47549801147/RESTORE-MEDIA/restored-public-http.webp). SQL-снимок: [board-data.sql](restore/input/snapshot/board-data.sql), SHA-256 `0f6a79024e70a50c15e16121c2e30315b8c343793bb3562fd89cb852f33c7a3b`. Его 14 INSERT и обе связанные WebP-последовательности отдельно проверены до исполнения. [Независимый обзор снимка](restore/QA742-SNAPSHOT-INDEPENDENT-REVIEW.json).

Магазин восстановил 60 таблиц/представлений в отдельной schema; связь подготовленного продукта и stock подтверждена. Orders, items, checkouts и reserved units равны нулю. Это новое доказательство восстановления начального состояния; прежняя конкурентная приёмка QA73 «один заказ, одна позиция, один резерв» сохраняется отдельно. Доска восстановила 86 таблиц/представлений. [Независимая сверка runtime](evidence/run-47549801147/independent/QA742-RUNTIME-INDEPENDENT-REVIEW.json).

## Фактическая среда и зависимости

Свежая Windows VM, Windows `10.0.26100`, Python `3.12.10`; новый собственный WSL1 import Ubuntu 24.04, Python `3.12.3`. Pinned rootfs SHA-256 `2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934` проверен перед импортом. [Executor receipt](evidence/run-47549801147/QA742-EXECUTOR-RESULT.json).

| Компонент | Измеренный профиль |
|---|---|
| PHP CLI | `8.3.6` |
| PHP CGI | `8.3.6`, `cgi-fcgi`, отдельно измерен из бинарника |
| PHP packages | `8.3.6-0ubuntu0.24.04.14` |
| MySQL | `8.0.46-0ubuntu0.24.04.5`; отдельный свежий datadir/socket, loopback bind |
| Lighttpd | `1.4.74-1ubuntu3` |
| OpenSSL | `3.0.13-0ubuntu3.18` |

Guard frozen harness проверил загруженные `PDO`, `pdo_mysql`, `mbstring`, `ctype`, `json`, `session`, `hash`, `openssl`, `filter`, `fileinfo`, `gd` и поддержку WebP. Отдельный полный `phpinfo()`/дамп конфигурации не собирался. Полные package versions сохранены в [RESTORE-VERSIONS.json](evidence/run-47549801147/RESTORE-VERSIONS.json); код проверки закреплён в [restore.py](restore/input/harness/restore.py).

Внешними зависимостями остаются GitHub Windows runner/WSL, официальный pinned Ubuntu rootfs, Ubuntu apt packages и штатная оболочка workflow, которая устанавливает Playwright/cryptography и проверяет Chrome. Браузер в восстановлении не использовался. Pillow `13.0.0` и libwebp `1.6.0` нужны были лишь при подготовке новых синтетических media; готовые bytes вложены, на stand Pillow не устанавливался. Offline-образ ОС и кэш всех deb/wheel не приложены. [Порядок восстановления](RESTORE-RUNBOOK.md), [пины runner](runtime/RUNNER-SOURCE-PINS.json).

Mail/network/shell функции PHP в restore-профиле выключены, SMTP listener не запускался. Kernel-level egress firewall не заявляется. Конфигурация, ключи, пароли, datadir, media и процессы жили только в собственном disposable каталоге. Внутренний cleanup и отдельное удаление WSL завершены успешно. [Внутренняя очистка](evidence/run-47549801147/QA742-RESTORE-RESULT.json), [внешняя очистка](evidence/run-47549801147/QA742-EXECUTOR-RESULT.json).

## SQL, артефакты и их целостность

Сохранены **116 runtime artifacts**: 115 полученных из Linux и отдельная квитанция Windows executor. В них — **42 исходных SQL-файла** (15 Доски и 27 магазина), **63 записи безопасного SQL-журнала**, media, manifests и версии. У harness было 72 SQL-вызова, 64 успешных; 8 неуспешных `SELECT 1` пришлись только на ожидание старта собственного MySQL. Все schema/data imports завершились успешно. Cloud task имел одну попытку без retry. [Полный SQL ledger](evidence/run-47549801147/RESTORE-SQL-LEDGER.json).

Журнал охватывает SQL, переданный обвязкой. Native PHP SQL и connection `SET SESSION` представлены закреплёнными исходниками, а не перехваченным SQL trace. Фактические временные schema/principal identifiers заменены стабильными метками; шесть парольных литералов и их исходные SQL-хеши исключены. Такой административный текст помечен как redacted и не выдаётся за точные исходные bytes исполнения.

Все 116 опубликованных файлов независимо прочитаны как base64 и совпали с Git blob SHA. **99** также побайтно совпали с pre-Git persistence manifest. У **17** файлов — 16 SQL и executor JSON — publisher изменил CRLF/mixed line endings на LF. Для каждого отдельно восстановлены безопасные pre-Git bytes: размер и SHA совпали с persistence manifest, а преобразование CRLF→LF точно дало опубликованный файл. Саму первичку не редактировали. Worker summary имеет аналогичную отдельную CRLF-квитанцию вне счёта 116. [Полная целостность](evidence/run-47549801147/ALL-ARTIFACT-INTEGRITY.json), [newline reconciliation](evidence/run-47549801147/independent/NEWLINE-RECONCILIATION.json).

## Штатный P55 и связь с P59

Исходники определяют `POST /api/v7/shop/checkout` через `index.php → VsPublicBrowse::vsBrowseRoute → vsBrowseDispatch → lk-pro-sitelink.php → shop.php::vssA_checkout`. В QA73 P55 входил непосредственно в `shop.php` через ограниченный test adapter; устаревший комментарий адаптера об отсутствии native dispatch исправлен в отчёте, исходный файл сохранён. [Source-карта](candidate/commerce-map/QA742-COMMERCE-ROUTE-MAP.json).

P55 читает заказы через `GET /api/v7/shop/orders`. P59 использует `GET /api/v7/admin/dash-shop?action=order&id=<номер заказа>`; QA73 применял alias `/admin2/api/dash-shop` в синтетическом admin-контексте. Значение `id` P59 — поле **`number` заказа P55**, не его числовой SQL `id`. Оба используют те же `vs_biz_orders`, `vs_biz_order_items`, `vs_biz_stock` и статус заказа. P59 GET пишет audit log, поэтому не является допустимым строгим read-only probe Timeweb. [Карта и область прежнего PASS](candidate/commerce-map/QA742-COMMERCE-ROUTE-REPORT.md).

Внешний server attachment именно отдельного P55-компонента к webroot пока не закреплён. Board static `/shop/`, P55/P59 и отдельно наблюдавшаяся native Shop factory остаются различными компонентами. Finite native router содержит 18 действий при 58 handlers; используемые JS `quote`, `checkout-info`, `cart-guest` и страницы cart/done требуют отдельного решения по объёму будущего native UI-кандидата. Они не объявлены доступными на основании наличия PHP handler.

## Точные входы и условия QA74-3

Машинный список: [QA743-INPUTS-AND-GATES.json](QA743-INPUTS-AND-GATES.json), подробности — [candidate required inputs](candidate/QA743-REQUIRED-INPUTS.json).

1. **Native customer/staff + новый mail callback.** Старый `harness/bootstrap.py`/`harness/mail_control.py` выбирают прежний callback. Нужен отдельный test-only loader нового `ClosedTestLoginMail`, раздельные `.invalid` allowlists, закрытый receiver и RAM-only наблюдение кода, выданного самим приложением. Staff HTTP route должен быть явно прикреплён; четырёхфайловый agreed login-кандидат этого не доказывает. Старые 9/9 не подменяют эту полную HTTP-проверку.
2. **P55/P59 external route.** Нужны закреплённый routing file, origin/document-root manifest, точный перечень разрешённых URI и native session/environment bindings к одной изолированной schema. Не использовать прямой adapter как доказательство новой native chain.
3. **Frontend source.** 12 необходимых assets определены и имеют exact origin/member/SHA. Новый переносимый [ZIP](candidate/inputs/qa742-p55-frontend-source-11.zip) содержит **11/12** неизменённых безопасных assets, SHA `02314c0b7a190685267e2a0a94b0ae624314db4d48a54ec86b1ee69c37ab35bc`. Обязательный `js/vs-suggest.min.js` оставлен source-pointer-only из-за встроенного контактного значения. Полный дополнительный 136-file ZIP также не копировался из-за реквизитов в постороннем документном JS. Значения не публикуются, исходники не маскируются; источник доступен по закреплённому авторизованному pointer. [Privacy receipt](candidate/QA742-P55-SOURCE-PRIVACY-REVIEW.json).
4. **Timeweb.** Допуск остаётся BLOCKED. Новое синтетическое восстановление не закрывает прежние пробелы эффективного web-контекста, DB identity/rights, полного background scope и web→closed receiver с ограничением внешней доставки. Установка, изменение файлов/БД/настроек, отправка писем и переключение домена этим отчётом не допускаются.

Новое упомянутое вложение с инструкцией в доступном контексте отсутствовало. Использованы сохранённые [QA74 HANDOFF](baseline/qa74-instructions/HANDOFF.md) и [RESTORE-READINESS](baseline/qa74-instructions/RESTORE-READINESS.md) из commit `4cb96d75e0dc90d7562f4c029a70a1990abd3584`; их байты заново сверены с Git. Соответствие иной невидимой инструкции не заявлено. Полученный результат доказывает восстановление выбранного синтетического scenario-комплекта. Полного рабочего database/media backup в нём нет; рабочие данные для его дополнения не запрашивались.

## Независимое сведение

Один субагент закрепил candidate/login/mail inputs и profiles; второй подготовил restore/snapshot; независимый review охватил snapshot, wrapper, маршруты и затем runtime-первичку. У final source reviews `must_fix=[]`; независимый runtime review подтвердил PASS с перечисленными границами. Координатор отдельно прочитал все 116 Git blobs, проверил newline proofs и свёл результат. [Wrapper review](runtime/QA742-WRAPPER-REVIEW.json), [restore review](restore/QA742-RESTORE-INDEPENDENT-REVIEW.json), [runtime review](evidence/run-47549801147/independent/QA742-RUNTIME-INDEPENDENT-REVIEW.json).
