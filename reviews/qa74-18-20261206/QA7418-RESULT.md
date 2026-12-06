# QA74-18 — шесть направлений и одна диагностика браузера

**Единственная новая диагностика: BLOCKED. Точная фаза установлена: `POST /session`; журнал зафиксировал `UNIX_DOMAIN_SOCKET_PATH_TOO_LONG`. Проверка первичных доказательств: PASS. Выпуск Timeweb: HOLD, закрыто 0/6 условий.**

Кандидат продукта сохранён: `869d56919c50f5c4c6a6ab443ed977cff8d6d767`. Эталон COPY-VikSale: `00d76fdd0c078e675ad673cdfffe02339e819c48`. Опорная сводка QA74-17: `29be55d76bd8f7ee756483194b1b7047f17d1522`. Изменялись только отдельная тестовая обвязка и отчёты закрытого review-репозитория. Приложение, Timeweb, действующие БД, права, домен и платежи не менялись. ACT, ADSRC и GROWTH в этом этапе не запускались.

## Результат каждого направления

Все времена ниже — 06.12.2026 МСК; время статической сверки не подменяет дату исходного наблюдения.

| № | Направление и результат | Среда / время | Следующий владелец и действие |
|---|---|---|---|
|1|**BLOCKED** — [браузер: первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-BROWSER.json)|Отдельный Ubuntu/Xvfb/loopback namespace; 09:43:15.651346–09:44:07.738945|Исполнитель обвязки: короткий собственный TMPDIR/profile; затем отдельная следующая проверка исправления. В текущем этапе повторов 0.|
|2|**BLOCKED** — [ADSRC readiness](adsrc/QA7418-ADSRC-READINESS.md)|GitHub@29be…/COPY@00d… и неизменные локальные исходники; 09:40:44|Интегратор/schema/harness: принять точную photo-добавку и возможности существующего CGI после исправления browser.|
|3|**OPEN**, runtime **BLOCKED** — [GROWTH delta](growth/GROWTH-REPORT.md)|Закреплённые исходники/первички, без runtime; 09:39:36|Интегратор+владелец: настоящий consent bridge и допустимый native browser, затем конечный manifest/схема/spool/cron.|
|4|**BLOCKED** — [TW-01](timeweb/TW01-REPORT.md)|Сохранённые целевые квитанции, обновление live-панели недоступно в текущем Chat; сверка 09:45:12|Хостер/владелец существующего metadata view: отдельная runtime→worker→root/identity квитанция обоих vhost.|
|5|**OPEN** очередь, выпуск **BLOCKED** — [приёмка](release/RELEASE-QUEUE.md)|Чтение исторических прогонов и точных маршрутов; 09:47:55|Интегратор: конечные module/role/route manifests; владелец/хостер: target admission и rollback.|
|6|**PASS** сверки — [независимый отчёт](independent/REPORT.md)|GitHub readback+SHA/size/Git blob; новая первичка сверена 09:46:08|Root: сохранять scope старых PASS, использовать новые target receipts для незакрытых условий.|

## 1. Единственная браузерная диагностика

| Поле | Факт |
|---|---|
|Run / attempt|[47619294827 / 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47619294827)|
|Подготовка|`d075da854109c21cbc5eb6abaf80d02f63d6a36f`; 14 файлов сверены после публикации, запусков от подготовки 0|
|Execution commit|`6e2dc311522e8305cd711ef172ac9b3177df3975`; добавлен один diagnostic request|
|Result commit|`c53c182875c8bd8c999e2400a143ebfd22b81919`|
|Среда|Ubuntu24/image20261129.29.1, Linux/X64; Chrome/ChromeDriver158.0.8127.88, Python3.12.3, OpenSSL3.0.13, существующий Xvfb|
|Изоляция|Новый kernel network namespace, толькоlo, внешних маршрутов 0; чистое дочернее окружение; собственная пустая TLS-страница|
|Время coordinator|09:43:15.651346–09:44:07.738945 МСК|
|Время worker|09:43:16.424126–09:44:07.681401 МСК|
|Исход|BLOCKED; worker/coordinator exit2; общие ограничители времени не сработали|

Короткий безопасный журнал:

| Фаза | Результат |
|---|---|
|Создание процесса ChromeDriver|PASS,13.223 мс|
|Readiness `GET /status`|PASS/ready=true после 6 кратких стартовых URLError|
|`POST /session`|BLOCKED/TimeoutError,50049.439 мс; 09:43:16.882147–09:44:06.931730|
|Журнал драйвера|DRIVER_STARTED → INIT_SESSION_COMMAND → CHROME_LAUNCH_RECORDED → внутренняя DEVTOOLS_COMMAND → UNIX_DOMAIN_SOCKET_PATH_TOO_LONG на строке 91|
|Пять последующих CDP-команд обвязки|Не достигнуты|
|Загрузка пустой страницы / её DOM|Не достигнуты|

TMPDIR браузера имел длину 86 байт, profile94. Сохранены исходные вложенность, Chrome flags, native user-agent/webdriver и timeout50. Неусечённая безопасная проекция построена по 5270 байтам журнала, SHA256 `59e620084f429b09ea3c0747969499e3ecfbf99f1f1b4e32c3b66a93e4c2492d`. Сырой журнал и параметры сессии не экспортировались. Внутреннюю DevTools-команду драйвера внутри session creation не смешиваем с пятью следующими командами обвязки.

**Минимальное исправление следующего пакета:** сократить только принадлежащий запуску корень/вложенность TMPDIR и profile, согласованно сохранить ownership/no-symlink/0700/cleanup проверки. Предпочтительно оставить webdriver.py побайтно прежним и дать ему короткий private directory. Не увеличивать timeout, не менять flags/UA, не скрывать webdriver. Готовность такого исправления пока не доказана. [Точная записка следующего шага](browser/BROWSER-NEXT-STEP.md).

Это фактический сигнал **новой** диагностики. Старый QA74-17 `47613284132` остаётся BLOCKED до первого входа; его журнал был выключен, поэтому его точную причину задним числом не устанавливаем.

Очистка **PASS**: собственная Browser process group закрыта, TLS остановлен,26 собственных descendants удалены, осталось 0; namespace residual/forced/remaining0/0/0; Xvfb lock/socket отсутствуют; package/runtime удалены. Driver exit−15 — собственный SIGTERM при очистке. Исходные входы после запуска точны. SQL/product requests/Timeweb/внешние уведомления/платежи/установки 0.

Первичные артефакты:

- [QA7418-BROWSER.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-BROWSER.json), SHA256 `0e792f4d1fb75c83b79e21e6854b425a8365911a3e13f921980661e9cd89f684`.
- [QA7418-BROWSER-EXECUTION.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-BROWSER-EXECUTION.json), SHA256 `dcc1e0187f3c013632aa64f2a80f61f3451c42c22aae346bab7e4b4aff6bbfb3`.
- [Phase checkpoint](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-BROWSER-PHASES.json).
- [Capabilities](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-NO-INSTALL-CAPABILITIES.json).
- [Persistence manifest](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/PERSISTENCE_MANIFEST.json):6 файлов,18235B, размеры/SHA/Git blobs проверены root и независимым агентом.

## 2. ADSRC: контрольные точки и фото-входы

Прежние восемь оригиналов совпали 8/8. Рабочий post-commit вызов `vsdAdSource` уже находится в `api/v7/lk-addad.php:88–95`; второй writer не требуется. QA17 подтверждает подготовку схемы/CGI и остановку до первого входа, а не публикацию.

Минимальная будущая цепь: обычный продавец 32002 (`user/private/active`, подтверждённая почта, contact=chat) → настоящий multipart `/api/v7/lk/addad/photo` → собственный draft → один native publish → одна source row → сотрудник 32003 со штатным moderator/password/ownOTP → SQL/API/DOM П 59. Сессии, события и photo association заранее не подставляются.

Ожидается одна запись `ads` со `status=moderation`, `hidden=1`, `published_at=NULL`, `expires_at=NULL`, `social_ok=0`; одна собственная фотография с тем же ad.id,position0,rotation0; один legal consent и один `vs_dash_ad_src`. Модераторское одобрение не является частью этого минимального ADSRC.

При неизменном отсутствующем `feature.dash.sus_min` feature() возвращает boolfalse, приводимый к 0; числовой порог 5 не предполагается. Ожидается 1 uid-группа и 1 network-группа: две строки плитки, каждая n1, для сети accounts1. Сверка: `vs_dash_ad_src` → Today.`sus_uid/sus_ip`, `data_status.suspicious` → плитка «Много объявлений с одной сети или одного аккаунта». `ads_today=1` не навязывается скрытому объявлению. Снимок сохраняет key/label/value/caption/rect до и после и точное изменившееся поле; условия совпадения не ослабляются.

Незакрытые входы:

1. `vs_addad_photos` отсутствует в QA17. Для будущей новой БД найдены исходный CREATE в `29_Форма подачи объявления/1_Файлы_для_сайта/sql/addad_install.sql` и position/rotation/index migration в `lib/listings/VsListingPublicationMigration.php`, оба@00d…; полные SHA в [описи](adsrc/HASH-MANIFEST.json).
2. Фактическая установленная CGI-возможность GD/WebP не подтверждена; старый PHP `-n` не загружал gd явно. В retained149 нет `vslPhotoPipeline`; штатный GD fallback не доказывает полный media security pipeline. При необходимости установки/нового продукта шаг останавливается.
3. Обвязке нужны ровно один multipart photo action и учёт трёх mutation POST вместо двух, собственные upload_tmp_dir/uploads/ads/new и узкий reader для native-generated WebP. Ограничение 65536B сохраняется: достаточно небольшого вымышленного PNG без персональных метаданных.
4. Полный `/account/add-ad` — отдельная UI-граница: отсутствуют template/JS/CSS/cats closure, `VsCatTree.php` читает `categories.icon`, которого нет в QA17 synthetic DDL. Необязательный `api/v7/addad_hints.json` не найден@00d…; native fallback[] не блокирует выбранный API.

Следующий минимальный прогон планируется только после исправленного browser и принятого photo-пакета, в собственной новой синтетической БД. Настоящий upload возвращает ID; затем native draft/publish, SELECT-корреляция ad/photo/draft/ext/consent/source, строгий API/DOM и cleanup. Сейчас новых ADSRC-прогонов 0. Полные контрольные точки/типы/индексы/владельцы — [ADSRC report](adsrc/QA7418-ADSRC-READINESS.md).

## 3. GROWTH: предметная дельта следующего кандидата

Все восемь отсутствующих оригиналов найдены@00d…; они ещё не добавлены к продукту. Полные Git blob/SHA256/ссылки — [DELTA-MANIFEST.json](growth/DELTA-MANIFEST.json). Root дополнительно пересчитал 27 прочитанных оригиналов, несовпадений 0.

| Исходный файл | SHA256 |
|---|---|
| `assets/js/vs-stat.min.js` | `924736ce6b1553a901ee264b4b535c54de66a7671c2b65fe3702bde617a69b99` |
| `public/st.php` | `e99629ea20f3f97eb49bdd376e93be1ea6525fe8da1611145713037057333b35` |
| `lib/growth/Core.php` | `6c38186da2ac3117ccfd9c7692c9595547becbaec12e4e2a2df8329112b8703a` |
| `lib/growth/Stat.php` | `a59ce9bb4ae8e2152f7eeb67c3b6f920d06473d17059a845b70bf67c4eda4f2b` |
| `lib/growth/Social.php` | `bef8828114ae30341677946d8fea8f352583088ecdcf7c629af10ce2444cbf3c` |
| `lib/growth/Yandex.php` | `dea59a336141b818fa353d10865a00ce9f01dd96055e657ecb6d6a77cadd44e2` |
| `cron/_boot.php` | `3e5a40f106c2e2a0114e048c3299b6b7c73ef14f3e201530971c9a924eb1904f` |
| `cron/growth-stat.php` | `ba612da2abf683586d232129e9cb1be75ade1caaa124fec5b418ac9ebf85b347` |

Нужны узкие подключения `bootstrap.php`, настоящего head (`lib_layout.php::vsPage`), реального consent bridge и `/st` до bootstrap. Целый `lib_layout.php` заменять оригиналом нельзя: его байты у кандидата уже отличаются. Главная выдаётся отдельным HTML-путём; один vsPage hook не доказывает охват всего сайта.

Настоящий producer согласия/отзыва до tracker в найденном пакете не установлен. Наличие `cookie_analytics` в настройках/consents само по себе этого не доказывает. Native tracker выходит при `navigator.webdriver`; receiver отдельно отбрасывает headless/bot UA. Поэтому даже будущий PASS ChromeDriver не создаст допустимое GROWTH-событие. Скрытие автоматизации, подмена согласия/UA и фильтров исключены.

Нужны actual feature.growth.* в новой фикстуре, заранее существующий private spool вне webroot, совпадающий эфемерный ключ≥32B без экспорта, native cap/full/collect и lock. В cron lock берётся до mkdir: отсутствие каталога может дать ранний exit0. Прежние 8 CREATE покрывают модульный путь; полному cron требуются заявленные условные/временные ветви. В 00:00–00:14 МСК cleanup обращается ещё к users/subs/metrika/direct/log/social_queue таблицам; stat_users и optional bots имеют отдельные зависимости. Они не включаются молча.

Прежняя [первичка 47584248654](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-positive/NATIVE-METRIC-CASE.json),06.12 02:47:55 МСК, доказывает только synthetic JSONL→native aggregate→native reader:180 сек/2=90 сек, повтор без удвоения. В ней bootstrap=false и native_http_receiver=false. Browser consent/POST/st/fullcron/API/DOM не доказаны.

Связь П 59 найдена: `_consented` текущего московского дня → `round(sec/visitors)` → `avg_time_sec/avg_note/data_status` → «Среднее время на сайте». Reader не дублировать. Нужна будущая связанная квитанция actual accepted event→append→cron→SQL/API/DOM с native cache15s. Первые входы владельцу/интегратору: реальное согласие и допустимый браузерный путь; затем конечный manifest/новый SHA.

## 4. Timeweb TW-01: два отдельных целевых контекста

Последние найденные [панельные наблюдения](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-5-20261205/live/SITE-PHP-SETTINGS-READONLY.json) относятся к 05.12.2026: Доска 22:37:38.748 МСК; отдельный Shop22:38:14.483 МСК. Для обоих выбраны PHP8.4, вариант с обозначением ionCube, isolation=true. Это настройки панели.

| Поле | Доска viksale-review-cc131013.tw1.ru | Shop viksale-shop-review-cc131013.tw1.ru |
|---|---|---|
|Фактический web-PHP/SAPI|UNKNOWN; CLI8.4.28/cli — другой контекст|UNKNOWN; provider phpinfo не связано с target worker|
|Корень|Panel test-folder binding и Board/admin59 bootstrap подтверждены; actual DOCUMENT_ROOT не установлен|Отдельный panel binding; known `public_html/shop/index.php`/`lib/Db.php` source pins; actual web execution не подтверждён|
|Процесс/OS identity|Worker/pool/user не связаны с данным vhost|Не установлены|
|Роль БД|Static public/client/security_writer tuple совпал; одна CLI metadata связь; actual web roles не доказаны|Static host/port как у Доски, schema/principal другие; actual connection/grants не наблюдались|
|Граница изоляции|Toggle=true; grant pattern с `_` шире literal schema, полного scope нет|Toggle=true; filesystem/process/DB/mail scope неизвестен|

Текущий отдельный native Shop, статический `/shop/` в Доске и будущий П 55/П 59 — разные контексты. Установка нынешнего 141-файлового кандидата на Timeweb не доказана.

В текущем Chat отсутствуют `list_tabs`/`get_tab_context`; доступен только Work-инструмент `browser_js`. Навык `browser:control-browser` разрешает в Chat только read-инструменты. Work/cloud fallback для чужого локального session не выполнялся. Поэтому обновление панели отмечено BLOCKED_TOOL_CAPABILITY; наличие подключения/сессии не предполагается. Это не новое наблюдение Timeweb.

**Минимальный точный запрос владельцу/хостеру, не отправлен:** по уже существующим служебным данным дать для каждого exact vhost датированную связь vhost→полная effectivePHP/SAPI→worker/pool→root/executionidentity→scope изоляции. Нужны boolean capabilities того же worker: общие PDO,pdo_mysql,mbstring,ctype,json,session,hash,openssl,filter,fileinfo; для Доски GD/WebP; для предложенного P55/P59 iconv,sodium,secretbox. Неизвестные поля обозначить UNKNOWN; FPM N/A — только при доказанной альтернативной архитектуре. Никаких новых endpoint, PHP bootstrap, тестового письма или установки для этого чтения.

Первым для допуска Timeweb закрывается TW-01: он задаёт контекст для DB/mail/background/rollback. Владелец также подтверждает назначение отдельной Shop-площадки. Агент может самостоятельно сверить квитанции и исходные pins; скрытые provider runtime/identity сведения даёт хостер либо доступное владельцу существующее metadata view. [Полная отдельная таблица и вопросы](timeweb/TW01-REPORT.md).

## 5. Очередь реальной приёмки

Сохраняются узкие подтверждения: QA73 account/logout/guest denial, отдельный Board photo→publish→approve→public sameID и concurrency200/409 — на их исторических WSL1 пакетах; QA747 `47571565958` —16 PASS native COD UI→П 55/П 59/SQL,06.12 00:31–00:34 МСК; QA748 `47576743571` — fast navigation01:25:29–01:25:42 и summary01:25:42–01:26:00; QA748 `47577647072` — settled P59 desktop/mobile01:34:30–01:34:46. Полные exact execution/result SHA, среды, даты и первичные ссылки — [очередь](release/RELEASE-QUEUE.md).

Все 140 файлов QA748 совпали с нынешними 141; единственная добавка — canonical favicon. Это сохраняет узкие результаты по тем же байтам. Совпадение полного старого Board-пакета с нынешним кандидатом не установлено. Старый rollback6/6 относится лишь к четырём файлам, без БД; точного времени в первичке нет.

| Сценарий | Экран/действие | Блокер или оставшаяся проверка |
|---|---|---|
|Вход/выход/роли — OPEN|native login/code/account; admin2 login/password/ownOTP|Target web/DB/closedmail binding, отдельная owner-device policy; не создавать готовые сессии|
|Фото/ADSRC — BLOCKED|/api/v7/lk/addad/photo→draft/publish→П 59 suspicious|Browser и photo schema/runtime/owned transport|
|Полная форма/модерация — BLOCKED|/account/add-ad,edit-ad; admin2 ads→public/ad|Полный template/assets/cats/schema/media manifest; owner refusal,pending hidden,approve audit и тот же ID|
|Заказы — OPEN|/market/p/…→cart→done→purchases|Target native Shop factory/DB/closeddelivery; summary no-store/private контракт остаётся открытым|
|Сайт↔админки — OPEN|/admin/shop.php,/admin2/?s=shop_orders,today|Фактическая привязка одинаковых сущностей; ADSRC/GROWTH; отдельная визуальная приёмка/физический телефон не подменяются viewport|
|Боты — BLOCKED|admin2 bots,botsdir,botsbeat,modbots; native APIs|Нет runtime/cron в 141; нужны registry/schema/config/scheduler,нативное heartbeat→П 59. Support view-only; owner apply/keys/rules|
|Путешествия/Билеты — BLOCKED|/travel,/account/travel,admin2 travel_*; partner/go|Отдельные API/JS/libs/schema/public route/legal/partner inputs. В 141 только travel CSS; само меню не доказывает работоспособность|
|Откат — BLOCKED|Конечный before/after→owned staging→публикация/обратный порядок|Полный current package,закрытая копия и DB/runtime scope; старые file-only6/6 недостаточны|

`/travel` и `/travel/` сейчас перенаправляются на `/` по index.php, совпадающему с COPY: это исходное поведение, не новый регресс. `/account/travel/` ссылается на отсутствующий template. `templates/travel.php` по точному запрошенному пути в оригинале вернул 404; отсутствие всего модуля этим не доказано. Найденный Tickets API содержит partner(kind=avia|rail…) и go(t) с host validation; реальный партнёрский переход/оплата не выполняются. Native feature-off404, CSRF,rate,legal/ownership/role guards сохраняются.

Будущие файлы теста — вымышленный PNG, принадлежащие input/PHPtmp/media/stage, regular/no-symlink/owner checks, cleanup только своих путей. COD=`on_receipt`, без провайдера оплаты; внешняя доставка/SMTP/уведомления/партнёры закрыты. COD в vs_biz_orders не превращается в paid orders_today из vs_orders.

## 6. Независимая сверка и TW-02–TW-06

База 141: `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`; с восемью неизменными оригиналами 149: `c82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9`. Несовпадений 0. Одна synthetic media отдельно давала 150 runtime файлов QA17; это не новый deployment.

Исторический QA11 `47589083488` сохранён BLOCKED; QA12 `47595589351` сохранён ACT PASS; QA17 `47613284132` сохранён BLOCKED. ACT не повторялся. [Независимая сверка](independent/HISTORICAL-RECONCILIATION.json).

В [матрицеTW](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json),составленной 06.12 02:02:45.838167 МСК, все target gates остаются BLOCKED:

| Условие | Точный недостающий вход / владелец |
|---|---|
|TW-02|Actual web→loader→role→principal→literal schema; own grants/roles/DEFINER scope. Оператор/хостер.|
|TW-03|Назначение P55/P59 vhost,installed source context отдельно от будущего кандидата,factory/roles/root/include/link/after manifest. Владелец+интегратор.|
|TW-04|Полный либо авторитетный нулевой scope cron/services/DB events/manual/external/queues; каждый active consumer связан с runtime/DB/mail. Владелец+хостер.|
|TW-05|Customer/staff caller→purpose→policy→closed receiver; exact synthetic allowlist,deny до транспорта,все relay/forward/queue/retry/bounce/fallback/alert/chief/SMS paths. Оператор.|
|TW-06|Полная before-опись,ID/время/согласованность/coverage существующей закрытой копии,finite after,обратный порядок и worker/OPcache без смешанной ревизии. Владелец+интегратор/хостер.|

TW-03 исторически закрепляет старые 140 файлов/34fd008…/62e639…; это не установка нынешнего 141/869d569… на Timeweb. Исторический GitHub inventory13 workflows не равен нынешнему 17 и не доказывает полный реестр Timeweb. Старые квитанции не переписываются.

Параллельно можно читать source/hash/routes, сверять существующие квитанции и проектировать photo schema либо GROWTH consent/cron/fixture. Будущие ADSRC и GROWTH требуют разных новых БД/datadir,временных файлов/профилей; GROWTH — отдельного spool/lock. Общей БД с записью между сценариями нет.

## Реально запущенные субагенты

| Волна | Агент | Что вернул |
|---|---|---|
|1|/root/qa18_browser|Замороженный diagnostic из 3 runtime файлов,manifest,фазы и old-timeout boundaries; статическая подготовкаPASS; сам не запускал|
|1|/root/qa18_adsrc|8/8 исходных pins,27 адресных чтений,точные photo gaps,контрольные точки и будущий план; ADSRC BLOCKED|
|1|/root/qa18_growth|27 оригиналов,8 ADD с hashes,consent/browser/cron gaps и scope90 сек; OPEN/runtime BLOCKED|
|2|/root/qa18_timeweb|26 проверенных квитанций,отдельная Board/Shop таблица и вопросы; TW-01 BLOCKED|
|2|/root/qa18_release|8 сценариев,9 исторических первичек,23 Git blobs,140→141 equivalence; очередьOPEN/выпускBLOCKED|
|2|/root/qa18_verify|Preexecution/remote/postrun и старыеpins; 6 первичных файлов/18235B exact; PASS сверкиBLOCKED|

Одновременно работали не более 3 субагентов. У каждого отдельная область записи; root владел интеграцией, публикацией и единственным trigger. Обращение хостеру не отправлено. **Timeweb HOLD.**
