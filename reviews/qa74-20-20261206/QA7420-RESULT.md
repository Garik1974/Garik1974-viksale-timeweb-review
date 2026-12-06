# QA74-20 — фактический CGI PASS и готовность следующих входов

**Закрыт блокер возможностей CGI/GD/PNG/WebP: единственный прогон 47625804628 — PASS, очистка PASS. Фото-дельта ADSRC подготовлена и проверена; полный ADSRC остаётся OPEN до сборки общего пакета. GROWTH: выбор политики OPEN, цепь BLOCKED. TW-01–TW-06 BLOCKED, выпуск Timeweb HOLD.**

Браузерный PASS47621420411 принят без повторения. ACT-01 не повторялся. Кандидат продукта сохранён: **869d56919c50f5c4c6a6ab443ed977cff8d6d767**; COPY-VikSale: **00d76fdd0c078e675ad673cdfffe02339e819c48**. Основа QA19: **7e290b2a4426c75c84298ade1751eb96f7497c6b**. Старые QA17/18 BLOCKED сохранены.

## Пять направлений

Все времена сверки — 06.12.2026 МСК. Время перечитывания GitHub не заменяет время исходного наблюдения Timeweb.

| Направление | Статус и доказательство | Среда, время, ревизия | Следующий владелец и минимальное действие |
|---|---|---|---|
| 1. CGI/GD/PNG/WebP | **PASS**, [первичная квитанция](integration/primary/CGI-CAPABILITY.json), [независимая сверка](independent/POSTRUN-REVIEW.md) | Public synthetic Actions Ubuntu24/image20261129.29.1; 11:02:36.074088–11:02:36.671641. Execution9a8a2f2bf466e6d69a3ceac5c8a57ea279f1fff6 | Интегратор: использовать уже выведенный [CGI gate](integration/CGI-GATE.json) и общий profile при сборке будущего закрытого ADSRC-пакета. |
| 2. Фото-дельта ADSRC | **PASS подготовки / OPEN полного сценария**, [дельта](adsrc/ADSRC-PHOTO-DELTA.md), [патч](adsrc/ADSRC-PHOTO-DELTA.patch) | Chat/scratch, статическая подготовка; 10:55:54.089216; кандидат869d569… / COPY00d76f… | Интегратор: соединить восьмифайловый overlay, фактический CGI gate и уже принятую короткую browser path-привязку; собрать конечный manifest/coordinator. |
| 3. Независимая сверка | **PASS**, [входы и дельты](independent/INDEPENDENT-REVIEW.md), [17 проверок прогона](independent/POSTRUN-REVIEW.json) | Chat/GitHub, без нового runtime; фото10:56:58, CGI-preflight11:00:31, postrun11:07:07.793167; те же pinned commits | Независимый проверяющий: сверить конечную сборку будущего ADSRC; текущий результат не разрешает запуск overlay отдельно. |
| 4. GROWTH | **OPEN политики / BLOCKED цепи**, [сопоставление и критерии](growth/GROWTH-POLICY.md) | Чтение COPY00d76f… и QA19@7e290b2…; 11:04:03.073384 | Владелец продукта: выбрать A или B; затем интегратор закрепляет consent store/guest source/bridge/lifecycle отдельного кандидата. |
| 5. TW-01 | **BLOCKED**, сверка сохранённых доказательств PASS; [свежесть и охват](timeweb/TW01-FRESHNESS.md) | Chat/GitHub; сверка11:02:16. Первичные квитанции@29be55d76bd8f7ee756483194b1b7047f17d1522, наблюдения05.12 отдельно ниже | Владелец/хостер: два датированных комплекта actual web runtime/root/worker/identity/isolation; агент сверяет предоставленные доказательства. |

## 1. Единственная проверка установленного CGI

| Поле | Подтверждённое значение |
|---|---|
| Run / attempt / job | [47625804628 / 1](https://github.com/Garik1974/github-actions-sandbox/actions/runs/47625804628), [job146006861020](https://github.com/Garik1974/github-actions-sandbox/actions/runs/47625804628/job/146006861020) |
| Preparation | [64d1db747be08c4cfaed66b2b669e37ece5881c3](https://github.com/Garik1974/github-actions-sandbox/commit/64d1db747be08c4cfaed66b2b669e37ece5881c3), четыре generic файла; запусков от подготовки0 |
| Execution | [9a8a2f2bf466e6d69a3ceac5c8a57ea279f1fff6](https://github.com/Garik1974/github-actions-sandbox/commit/9a8a2f2bf466e6d69a3ceac5c8a57ea279f1fff6), ровно один новый request |
| Workflow | Один job, attempt1, retries0, completed/success; workflow442788453 |
| Среда | Ubuntu24 / image20261129.29.1 / Linux X64; Python3.12.3 |
| CGI | /usr/bin/php-cgi8.3, PHP8.3.6, SAPI cgi-fcgi, -n; host ini/scanned ini отсутствуют |
| GD | Уже установленный /usr/lib/php/20230831/gd.so; GD2.3.3, PNG/WebP и10 нужных функций доступны |
| Время измерения | 06.12.2026 11:02:36.074088–11:02:36.671641 МСК |
| CGI-фаза | 11:02:36.621869–11:02:36.637456 МСК; монотонная длительность15.557ms; exit0 |
| Исходы | Outer/worker/capability PASS; phase COMPLETE; worker exit0; timeout отсутствует |

[Проверки инструкции владельца](integration/OWNER-INSTRUCTION-REVIEW.json), [удалённая сверка подготовки](integration/REMOTE-PREPARATION-REVIEW.json) и [единственного request](integration/REQUEST-READBACK.json) выполнены до trigger. Четыре публичных файла перечитаны побайтно; request прочитан до перемещения main. Существующий public smoke47622644145 не повторялся и не использовался как свидетельство CGI.

В публичный репозиторий добавлены только общий synthetic dispatcher, PHP capability probe, profile, workflow и один request. Продуктовых файлов, частных ревизий/ссылок ВикСейл и секретов в payload нет. Частные отчёты, ADSRC overlay и source pins публикуются только в закрытом review-репозитории.

Вымышленная PNG32×32 RGB, **99B**, декодирована и обработана GD; получена WebP32×32, **76B**, quality82. Подтверждены encode и чтение типа/размеров/принадлежности/хеша. Отдельный WebP-input decode не выполнялся. Доказательство относится к выбранному PNG→WebP участку, не к полной native загрузке.

- CGI SHA256: **01ab71dd9167c05d9dd7ae807f5be944bc8627592d712956b4d2be61d25844a7**.
- GD SHA256: **914b602acbdf73b123f86f6e30abb1c8815c56651efd8c9c1a13a93d1e82b050**.
- PNG SHA256: **9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f**.
- WebP SHA256: **ad8a1a54a41ee8f1b87659db8e3c362ffe94170e07be24c19a5fec4f982a7513**.
- Общий profile SHA256: **b2bc7681d4a80f5de4cd130792f13ddb331c849c06a248b2abc34ba11066e7a7**.

Baseline семь модулей и GD измерены до/после и не изменились; пути/root owner/mode/no-symlink/ELF проверены. Исторический SHA CGI ранее не сохранялся: подтверждены одинаковые image/path/version/profile и текущие хеши, без утверждения о той же физической VM.

Фактические лимиты: **upload2MiB, post8MiB, max_file_uploads20**. Сохраняются исходный gateway64KiB и native image limit10MiB; PNG99B/multipart263B подходят. Лимиты не повышались, верхние границы и настоящий HTTP multipart этим capability-check не проверялись.

### Изоляция, очистка и первичные байты

CGI исполнялся с uid/gid1001 после сброса дополнительных групп, в новом network namespace. До и после — только lo, IPv4 routes0, non-loopback IPv6 routes0. Сохранены исходные network/mail/process/dl disables, allow_url_*0, sendmail=/bin/false; open_basedir и upload/sys temp ограничены собственным каталогом. Это граница диагностического процесса; служебный GitHub control plane сохранял обычную работу.

**Очистка PASS:** собственный /tmp/gd-1m9ac29h удалён вместе с7 дочерними файлами/каталогами; CGI reaped, wrapper reaped, live process-group members0. Принудительные сигналы не понадобились. Worker/CGI stderr и PHP error log0B, input hashes после выполнения совпали. Временная PNG, WebP, probe и tmp удалены.

[Первичный JSON](integration/primary/CGI-CAPABILITY.json) восстановлен root и независимым проверяющим из4/4 пронумерованных частей фактического Actions log: **11719B**, SHA256 **e006217acdcc34afb97b3c4881354134648e6a59fd80a514a327677ff659533b**. Копии совпали побайтно. Это сохранение фактической квитанции из журнала, не новый запуск или пересозданный результат. [Источник и способ извлечения](integration/PRIMARY-LOG-SOURCE.json); [23 проверки root](integration/PRIMARY-VERIFICATION.json).

Создан [derived CGI-GATE.json](integration/CGI-GATE.json):2444B, SHA256 **ab553aa2d07b76fec112ec381d80fd6dfacd5d44fa0a48e322d573829944d31d**. Все поля независимо сверены с primary: binary/семь модулей/GD/profile/disable hashes, image, limits, network и cleanup. Область gate — **CAPABILITY_ONLY_NOT_ADSRC_ACCEPTANCE**.

## 2–3. ADSRC: что готово и что ещё нужно соединить

[Восьмифайловый overlay](adsrc/OVERLAY-MANIFEST.json) добавляет только тестовую photo schema, owned input/upload/temp, один multipart, корреляцию native photo/SQL/файла и отдельную квитанцию очистки. Продуктовые141 файла и8 оригиналов совпали с pinned hashes. Источник метрики уже вызывается штатно после vspPublish в api/v7/lk-addad.php — второй обработчик не добавлен.

vs_addad_photos сохраняет исторические id/user_id/file/listing_id/created_at и штатные position/rotation DEFAULT0; индексы PRIMARY, idx_user, idx_orphan, idx_listing_position. Полная миграция и дополнительные FK/CHECK/file-unique не вводятся. Фото/источник не вставляются фикстурой.

Будущий ledger строго: **один photo → один draft → один publish**, без повторов. P=photo.id, D=draft.id, A=publish.id. Числового D≠A не требуется; после publish именно A связывает ads, photo.listing_id, draft.listing_id, ext и source.ad_id. Роли seller32002/staff32003, штатные auth/OTP/CSRF/Origin, принадлежность, legal/moderation и лимиты сохранены. sus_min остаётся фактически false→0, порог5 не предполагается. Строгие SQL/API/DOM П59 и capture-условия не ослаблены.

Независимая сверка до freeze закрыла ошибки классификации фото-расхождений, безопасного чтения gate/фикстур и раннего gate до runtime/БД; в CGI — network namespace view, аварийную очистку группы и сохранение фактической квитанции до дополнительных отказов. Финальные before/after hashes сохранены, чужие области записи не использовались.

**Минимальный следующий шаг:** включить фактический gate и общий profile в закрытый полный ADSRC-пакет, перенести уже принятую короткую browser TMPDIR/profile-привязку в отдельный owned subtree, затем независимо сверить coordinator/manifest/request. Простое переименование старого PHP-root нарушит его observer/schema guards. Браузерную диагностику повторять не нужно. Перед будущим разрешённым единственным ADSRC понадобятся его собственные проверки новой синтетической схемы, нулевых событий, ролей и очистки. В QA74-20 полный ADSRC не запускался.

## 4. GROWTH: вопрос владельцу и проверяемое отключение

[Сверены12 исходников и границы прежнего поиска](growth/SOURCE-PINS.json). Реальный authenticated producer согласия и серверный журнал найдены. Гостевой источник, initial bridge и соединение обоих UI/вкладок с tracker в указанном объёме не найдены; это не утверждение обо всех архивах.

| Вариант | До согласия и после отзыва | Соответствие |
|---|---|---|
| A | Сохранить native pv/tm с c=0. Пуст vh, но события, путь/ref/UTM и суточный солёный hash устройства могут сохраняться | Близко текущему tracker; требует согласованного текста UI |
| B | До согласия не загружать tracker; при отзыве прекращать новые события/аналитические запросы и работу аналитического хранилища | Соответствует обещанию UI «Без согласия он не загружается»; нужен настоящий stop/lifecycle |

**Вопрос владельцу:** какой единый режим принимаем — A с честным описанием retained сбора либо B согласно текущему UI? В обоих вариантах default=false; B требует согласовать остановку уже запущенного счётчика.

Критерии: explicit false до первого tracker read и при stale/error; true только после native успеха; оба пути отзыва, вкладки/смена аккаунта/reload; очистка только своего vs_st_m и принятой analytics-части consent store; отсутствие переноса досогласных секунд в c=1. Локальное выключение, server ACK и уже отправленные beacon разделены. У byte-exact tracker нет stop/reset: false, удаление script или reload сами не обеспечивают вариантB; pagehide тоже может отправить c0.

При c0 агрегатор вправе создать нулевую строку _consented как признак покрытия. Проверять нужно отсутствие нового прироста согласованных pv/sec/visitors; прошлые агрегаты отзыв сам не удаляет. Native webdriver/bot/headless фильтры сохранены, подставленных событий и повторного агрегатора нет. **GROWTH BLOCKED до решения политики и конечной интеграции отдельного кандидата.**

## 5. TW-01: отдельные квитанции Доски и Магазина

| Цель | Последнее сохранённое наблюдение, МСК | Что доказано |
|---|---|---|
| Доска viksale-review-cc131013.tw1.ru | **05.12.2026 22:37:38.748** | Выбраны PHP8.4 / обозначение ionCube / isolation=true |
| Магазин viksale-shop-review-cc131013.tw1.ru | **05.12.2026 22:38:14.483** | Те же configured значения, отдельно для Shop |

[Первичная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-5-20261205/live/SITE-PHP-SETTINGS-READONLY.json). На момент сверки11:02:16 возраст составлял12:24:37 и12:24:01. Срок годности не придуман; effective runtime отсутствовал уже в исходном наблюдении. В проверенном текущем дереве девять primary blobs неизменны, более поздние QA18/19 не добавляют измерения хоста. Всего11/11 повторных чтений exact.

Для **каждого vhost отдельно** нужны: полная actual web-PHP/SAPI и модули того же worker; связь vhost→root/entrypoint→worker/pool→OS identity; реальные filesystem/process/DB/mail boundaries; existing loader→native role→principal→literal test schema; время/источник/coverage и сведения об изменениях после старого наблюдения. Для Shop владелец отдельно подтверждает назначение будущему П55/П59 и конечный manifest.

CLI8.4.28, общий provider phpinfo и снимок одного shell текущегоUID не устанавливают целевой web worker. Новая CGI-квитанция GitHub тоже не закрывает Timeweb. [Шаблон требуемых доказательств](timeweb/REQUIRED-RECEIPT-TEMPLATE.json) содержит UNKNOWN, а не новые факты.

Агент может сверить предоставленные квитанции и доступное существующее служебное представление. Владелец подтверждает контекст Shop; хостер предоставляет скрытую runtime/worker/identity/isolation связь. Новые endpoint, SQL, app boot, обращения наружу и изменения панели в этом этапе не выполнялись.

Первым закрывается TW-01 для двух vhost, поскольку он задаёт контекст остальных ворот. [Матрица](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json) сохранена: **0/6, TW-01–TW-06 BLOCKED, Timeweb HOLD**.

## Реально запущенные субагенты и границы

| Волна | Агент | Возвращённый результат |
|---|---|---|
| 1 | /root/qa20_cgi | Единственный автор CGI probe/dispatcher/profile/workflow; final static freeze и четыре generic public файла. Runtime запустил root после независимой сверки. |
| 1 | /root/qa20_adsrc | Восьмифайловая photo-дельта, точные pins, native роли/лимиты/ID и будущие guards; PASS подготовки, OPEN сборки. |
| 1 | /root/qa20_verify | Независимые141+8 входов, дельта, CGI preflight; после единственного запуска17/17 postrun проверок и точный derived gate. |
| 2 | /root/qa20_growth |12 первичных исходников, A/B политика и критерии; OPEN решения, BLOCKED цепи. |
| 2 | /root/qa20_timeweb |11 точных чтений, отдельные свежесть/coverage и требуемые доказательства; TW-01 BLOCKED. |

Одновременно работали не более3 субагентов. [Области записи](integration/FILE-OWNERSHIP.json) разделены. Root проверил первичные доказательства, выполнил один trigger и сохраняет сводку в закрытом репозитории. Действующие БД, основной домен, настройки Timeweb, опубликованный продукт, платежи и внешняя доставка остались вне выполнения. **Timeweb HOLD.**
