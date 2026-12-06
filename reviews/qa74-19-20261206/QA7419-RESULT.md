# QA74-19 — короткие браузерные пути, один контроль и следующие входы

**Браузерная диагностика PASS. Узкое исправление прошло единственный контроль: POST /session, пять исходных CDP-команд, своя пустая страница и DOM. Очистка PASS. ADSRC подготовлен к предпрогону, GROWTH остаётся BLOCKED по интеграционным входам. Выпуск Timeweb HOLD.**

Кандидат продукта сохранён: `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; COPY-VikSale: `00d76fdd0c078e675ad673cdfffe02339e819c48`. Опора QA74-18: `bd6051c75488d3ebeac6e4f2aa791387661ce0ba`. Продукт не загружался диагностикой и не менялся. Старые QA74-17/18 BLOCKED и принятый ACT-01 сохранены; ACT, полный ADSRC и GROWTH в этом этапе не запускались.

## Пять независимых направлений

Все времена сверки ниже — 06.12.2026 МСК. Время статической сверки не заменяет время исходного наблюдения Timeweb.

| № | Статус и результат | Ревизия, среда, время | Следующий владелец и действие |
|---|---|---|---|
|1|**PASS** — [исправление обвязки](harness/README.md), [манифест](harness/MANIFEST.json)|Подготовка `82548abddf4549292bdc46b7cbaec9dd94eaac0b`; Chat/scratch → закрытый review GitHub; 10:05:34.651560|Назначенный автор будущей ADSRC-обвязки: перенести только проверенную короткую форму собственных путей с прежними guards.|
|2|**PASS** — [первичная диагностика](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER.json), [независимая сверка](independent/POSTRUN-REVIEW.md)|Execution `1e6434f8c8dfd6d5cea61b1628888e766e2afb31`; отдельный Actions Ubuntu/Xvfb/loopback namespace; 10:09:22.327000–10:09:26.015255. Независимая сверка 10:11:42.538591|Root: использовать эту квитанцию как закрытие браузерного блокера, не как результат продуктового сценария.|
|3|**PASS подготовки / BLOCKED выполнения** — [фото-предпрогон ADSRC](adsrc/PHOTO-PREFLIGHT.md)|COPY `00d76f…`, кандидат `869d569…`; только исходники и вымышленные файлы; 10:05:24.847883|Интегратор и единственный назначенный автор обвязки: CGI GD/WebP receipt и проверенные photo/temp/multipart изменения перед будущим ADSRC.|
|4|**OPEN плана / BLOCKED цепи** — [GROWTH consent](growth/GROWTH-CONSENT.md)|COPY `00d76f…`, кандидат `869d569…`; чтение исходников, без runtime; 10:14:53.299428|Владелец продукта и интегратор: принять один реальный источник согласия/отзыва, bridge и политику до согласия; отдельный кандидат.|
|5|**OPEN очереди / BLOCKED выпуска** — [два списка зависимостей](release/RELEASE-DEPENDENCIES.md)|Квитанции `29be55d…`, QA18 `bd6051c…`; чтение GitHub; сверка 10:10:27, отчёт 10:12:52|Хостер/владелец: TW-01 отдельно для двух vhost. Интегратор: конечный состав будущих продуктовых сценариев.|

## 1–2. Исправление и единственный контроль

| Поле | Подтверждённое значение |
|---|---|
|Run / attempt|[47621420411 / 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47621420411)|
|Preparation commit|`82548abddf4549292bdc46b7cbaec9dd94eaac0b` — 17 добавленных файлов, 0 запусков от подготовки|
|Execution commit|`1e6434f8c8dfd6d5cea61b1628888e766e2afb31` — один новый request|
|Result commit|`278f19f41588522ce85da10ac56d43cb6b7b3c88`|
|Среда|Ubuntu24/image20261129.29.1, Linux/X64, установленный Xvfb; Chrome/driver158.0.8127.88, Python3.12.3, OpenSSL3.0.13|
|Coordinator|10:09:22.327000–10:09:26.015255 МСК, 3688.295 мс|
|Worker|10:09:22.544200–10:09:25.941375 МСК, 3397.218 мс|
|Статус/коды|PASS; worker/coordinator exit0; Actions completed/success; общие тайм-ауты не сработали|

Сокращена только форма принадлежащих прогону путей и согласованы проверки: `/tmp/q19-<8>/r/w-<8>/b`. Измерены runtime **30B**, TMPDIR **32B**, profile **40B**, вместо прежних69/86/94. Независимые случайные суффиксы создаёт mkdtemp; общий профиль не используется. До сессии, после создания профиля и перед удалением подтверждены владелец uid0 внутри одноразовой VM,0700, canonical/no-symlink chain; XAUTHORITY0600. FD-safe удаление не переходит по Chrome symlinks.

`webdriver.py` неизменен: SHA256 `4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d`. Версии, Chrome flags, штатные признаки автоматизации, собственная HTML-фикстура и тайм-ауты50/45/25/180/240с сохранены. Root не редактировал исполняемые файлы. Применимые инструкции владельца прочитаны; существующий setup-check47400711572 success проверен без нового setup. [Квитанция](integration/OWNER-INSTRUCTION-REVIEW.json).

| Фаза | Результат |
|---|---|
|Запуск ChromeDriver|PASS,18.698мс|
|GET /status|ready=true после двух кратких стартовых URLError в штатном readiness polling|
|Единственный POST /session|**PASS,1560.227мс**,10:09:22.896446–10:09:24.456871 МСК|
|Пять исходных CDP-команд|5/5 PASS|
|Загрузка своей пустой страницы|PASS,103.26мс; ровно один GET|
|DOM своей страницы|PASS,24.413мс|
|DELETE/session|PASS,98.253мс|

DOM совпал точно: title=`QA7418_EMPTY`, host=`qa746-shop.example.test`, path=`/__qa7418_blank.html`, bodyChildren=0, bodyTextLength=0, webdriver=true, chromeUA=true, headlessUA=false. Имя QA7418 оставлено намеренно для неизменной фикстуры103B. Последняя функциональная фаза — OWN_EMPTY_PAGE_DOM; final active phase DELETE_SESSION относится к очистке.

Изоляция: новый kernel network namespace, толькоlo, внешних маршрутов0; очищенное дочернее окружение. Прокси принял2 соединения к своему loopback и **отклонил4 других попытки**; наружу переслано0. Продуктовых запросов, SQL, Timeweb, установок, уведомлений и платежей0. Не утверждаем, что других попыток соединения не было.

Короткая безопасная проекция журнала содержит DRIVER_STARTED → INIT_SESSION_COMMAND → CHROME_LAUNCH_RECORDED → DEVTOOLS_RESPONSE → INIT_SESSION_RESPONSE. Просканированы все222300B, SHA256 `49b8d1b766af04c581851f378ce62a872039b806a65c3e0e1f5ecbb5e1904972`; список ограничен80 событиями и достиг этого лимита. Это не полный журнал и не основание объявлять отсутствие абсолютно всех ошибок. Функциональный PASS подтверждён командами, DOM, exit0 и очисткой. Сырой журнал не экспортирован.

**Очистка PASS:** Browser group отсутствует, TLS остановлен,206 собственных descendants удалены, осталось0; namespace residual/forced/remaining0/0/0; собственные Xvfb lock/socket отсутствуют. Package/runtime/profile/TLS key/rawlog удалены, входные файлы после запуска точны, output-файлы возвращены первоначальному владельцу каталога. Driver exit−15 — собственный SIGTERM при штатном teardown; worker/coordinator exit0.

Первичные артефакты, сверенные root и независимым агентом:

- [QA7419-BROWSER.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER.json),22018B,SHA256 `5fc20f34e5fb39e7d0af9d50fdee6dc1d55d89bd95df5b8890d62e806ee7f3a8`.
- [QA7419-BROWSER-EXECUTION.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER-EXECUTION.json),3833B,SHA256 `baa1a495138f33bd291d82bc52974230859bbe17a092ba5f3f0136077b497f81`.
- [QA7419-BROWSER-PHASES.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER-PHASES.json) и [capabilities](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-NO-INSTALL-CAPABILITIES.json).
- [PERSISTENCE_MANIFEST.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/PERSISTENCE_MANIFEST.json):6файлов/34076B,размеры/SHA256/Git blobs exact. Всего прочитано и сверено9 Git blobs с служебными квитанциями. Artifact15975498010,8669B,API digest `d197532badff4c81b8f1eb60b4dea7f7654b2d1e7f06e394753151d99cd645c6`; архив отдельно не скачивался.

Старый QA18 run47619294827 остаётся BLOCKED на POST/session50049.439мс с UNIX_DOMAIN_SOCKET_PATH_TOO_LONG. Новый результат показывает прохождение этой точки после узкого изменения. Причина QA17 без его driver log задним числом не устанавливается.

## 3. ADSRC: фото-вход готов, фактическое CGI GD/WebP ещё не измерено

Конечный контракт `vs_addad_photos` — исторический CREATE и штатная миграция@COPY00d. [Все исходные пути/хеши](adsrc/SOURCE-PINS.json), [полный предпрогон и точный CGI probe](adsrc/PHOTO-PREFLIGHT.md).

| Колонка | Тип / ограничения |
|---|---|
|id|BIGINT UNSIGNED NOT NULL AUTO_INCREMENT|
|user_id|BIGINT UNSIGNED NOT NULL|
|file|VARCHAR(64) NOT NULL|
|listing_id|BIGINT UNSIGNED NULL|
|created_at|DATETIME NOT NULL, время передаёт native upload|
|position|SMALLINT UNSIGNED NOT NULL DEFAULT0|
|rotation|SMALLINT UNSIGNED NOT NULL DEFAULT0|

Индексы: PRIMARY(id),idx_user(user_id,listing_id),idx_orphan(listing_id,created_at),idx_listing_position(listing_id,position,id). InnoDB/utf8mb4/utf8mb4_unicode_ci; дополнительных FK/CHECK/unique нет. Первые5 колонок/3индекса — addad_install.sql; position/rotation/последний индекс — VsListingPublicationMigration.php. Миграция целиком не запускается: она затрагивает и другие таблицы/настройки.

Готовы [PNG32×32 без метаданных](adsrc/fixtures/qa7419-photo.png),99B,SHA256 `9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f`, и [один multipart](adsrc/fixtures/qa7419-photo-multipart.bin),263B,SHA256 `2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87`. CRC/chunks/zlib проверены двумя исполнителями без запуска продукта. Один POST `/api/v7/lk/addad/photo`, часть `photo`; native Origin/CSRF/cookie и is_uploaded_file сохраняются.263B ниже gateway65536B и исходных лимитов изображения10MiB,стороны≤6000,площадь≤24MP. [Точное переносимое представление](adsrc/PHOTO-FIXTURE.json).

В будущем контуре вход вне webroot: `<runtime>/f/qa7419-photo.png`,parent0700/file0600; собственные `<runtime>/u` и `/t` для PHP upload/tmp. Родитель `DOCUMENT_ROOT/uploads/ads/new` заранее существует и проверен на владельца/canonical/no-symlink. Native stage/final WebP создаёт исходный upload; stage residue0 проверяется после него, весь контур удаляется после сценария.

Корреляция: upload.id=P; до публикации photo.listing_id=NULL. Draft.id=D — отдельный идентификатор. **A=publish.id** возникает при штатном INSERT и должен совпасть с ads.id,photo.listing_id,draft.listing_id,vs_listing_ext.listing_id,vs_dash_ad_src.ad_id. Фото и источник заранее не вставляются. Один native publish остаётся moderation/hidden1; модераторское approve не входит в минимальный ADSRC.

Неисполнявшаяся read-only CGI-проверка полностью записана в отчёте: `/usr/bin/php-cgi8.3 -n`, тот же профиль extensions/disable_functions/open_basedir и собственные tmp. Требуются sapi=cgi-fcgi/PHP8.3.6 без host ini, GD, PNG/WebP и функции getimagesize,imagecreatefrompng,imagecreatetruecolor,imagealphablending,imagesavealpha,imagecopyresampled,imagewebp,imagedestroy,gd_info,imagetypes; file_uploads/post-size/tmp-owner также измеряются. CLI не заменяет CGI. Если нужен gd.so, допустим только уже установленный проверенный модуль и одинаковый временный профиль probe/HTTP; установка или подмена продукта означает BLOCKED.

Перед будущим ADSRC остаётся единственная согласованная дельта его обвязки: photo schema, owned media/tmp, один multipart,3mutationPOST вместо2,узкое чтение native-generated WebP. Числовой sus_min5 не предполагается: прежний отсутствующий флаг возвращает boolfalse→0. Строгие SQL/API/DOM и защита принадлежности сохраняются.

## 4. GROWTH: найден источник выбора, не найден замыкающий bridge

В исходном `js/vs-lk-settings.min.js` найден реальный authenticated UI producer: успешный POST cookie_analytics вызывает необязательный `window.vsCookieConsentSet(!!give)` и событие `vs:cookie-consent`. Tracker57 читает `VS_CONSENT.analytics` либо cookievs_cc, а hook/event18 не потребляет. В141-файловом кандидате отсутствуют settings/consents UI/API/library и bridge. Найденный отзыв «Мои согласия» пишет withdrawn, но сам не синхронизирует browser hook/event.

Штатная реализация bridge и гостевого cookie UI не найдена в указанной описи поиска; это не объявление отсутствия во всём репозитории. Точный root-путь `js/vs-lk-consents.min.js` вернул404; пакетный оригинал найден и закреплён отдельно. Поисковый индекс не охватывает все minified файлы. [Пределы поиска](growth/SEARCH-SCOPE.json), [исходники и хеши](growth/SOURCE-PINS.json), [план](growth/GROWTH-CONSENT.md).

Минимальный план отдельного кандидата: подтвердить официальный источник server-side согласия и все реальные UI-операции; установить явный default=false до любого tracker read; связывать true только с успешным штатным сохранением; применить false при отзыве во всех входах/вкладках и не допустить восстановления из stale cookie. Отдельно решить смену документа/сброс измерения при изменении согласия, чтобы не отнести прежние накопленные секунды к новому состоянию; очистку vs_st_m и синхронизацию server/browser выполнять по принятому контракту.

Открыт содержательный выбор владельца: UI18 описывает отсутствие загрузки счётчиков без согласия, тогда как native57 с c0 продолжает отправлять анонимные pv/tm. Default=false сам по себе не означает ноль HTTP. Нужно принять единый контракт до согласия/после отзыва, затем конечный manifest/bridge, guest UI и действующий browser путь. Это предложение к согласованию, не внесённая продуктовая правка.

Новый ChromeDriver PASS не закрывает GROWTH: tracker по-прежнему выходит при navigator.webdriver, receiver сохраняет native bot/headless проверки. Признаки не скрывались и не будут подменяться. Старый модульный агрегатор не повторялся; реальный consent→receiver→spool→cron→SQL/API/DOM не доказан.

## 5. Два отдельных списка зависимости выпуска

### А. TW-01 — фактические ответы Доски и Магазина

Последние сохранённые наблюдения панели: **05.12.2026 22:37:38.748 МСК Доска**, **22:38:14.483 Магазин**. У обоих выбраны PHP8.4, вариант с обозначением ionCube,isolation=true. Это configuration-only: фактические web patch/SAPI/modules/worker неизвестны. [Первичная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-5-20261205/live/SITE-PHP-SETTINGS-READONLY.json).

| Что нужно подтвердить | Доска viksale-review-cc131013.tw1.ru | Магазин viksale-shop-review-cc131013.tw1.ru |
|---|---|---|
|Effective runtime|Полная web-PHP/SAPI; CLI8.4.28 не заменяет web|Отдельная полная web-PHP/SAPI того же vhost|
|Модули/функции|Общий профиль плюс GD/WebP|Общий профиль; будущему П55/П59 iconv/sodium/secretbox|
|Root/процесс/identity|Датированная связь vhost→root/entry→worker/pool→OSidentity|Та же отдельная связь; дополнительно actual native Shop factory|
|Штатная роль/БД|Actual web loader/role→principal→literal schema; staff/placement неизвестны, CLI grant wildcard требует scope|Actual factory/role→principal/schema; статически они отличаются от Доски, реальная связь не измерена|
|Изоляция|Полный filesystem/process/DB/mail scope; toggle недостаточен|Отдельный scope; его нельзя переносить с Доски|
|Назначение|Тестовый Board context|Владелец подтверждает назначение этого vhost будущему П55/П59|

Минимальный вход — существующее служебное представление либо датированный ответ хостера с устойчивыми aliases, связями и coverage; без секрета/raw config/нового endpoint/запуска приложения. Агент сверяет квитанцию и SHA; владелец/хостер предоставляет скрытые runtime/identity сведения. Вопрос сформулирован в [отчёте](release/RELEASE-DEPENDENCIES.md), наружу не отправлен.

**TW-01 закрывается первым для допуска Timeweb**, поскольку определяет контекст DB, фоновых задач, доставки и отката. Матрица по-прежнему0/6:TW-01–TW-06 BLOCKED. TW-02 own grants/roles/DEFINER, TW-03 actual Shop/after manifest, TW-04 полный consumers scope, TW-05 закрытая доставка, TW-06 полная копия/обратный порядок остаются самостоятельными входами. [Матрица](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json).

### Б. Минимальная будущая сквозная приёмка

1. **ADSRC:** native seller login→один photo multipart→draft→publish→source→SQL/API/DOM П59; owner/schema/harness — интегратор и назначенные исполнители.
2. **Полная форма/модерация:** собственное создание/редактирование, pending hidden, отказ чужому владельцу, штатное approve/audit и та же публичная карточка/фото; предварительно полный native UI/cats/media manifest.
3. **Магазин↔админки:** actual factory/root/test DB и один order/owner/status через native site/П55/П59. Сохраняются узкие QA747/748 PASS; новую COD-цепь планировать по изменившимся байтам/привязке, без реальной оплаты/доставки.
4. **GROWTH/П59:** отдельная согласованная native consent/browser/spool/cron цепь. ACT и модульный агрегатор не повторяются; unavailable не превращается в успех.
5. **Боты:** конечные runtime/cron/API/registry/schema/config/consumer pins и настоящее синтетическое heartbeat; support view-only, owner-only apply/keys/rules и native2FA.
6. **Путешествия/Билеты:** конечные routes/templates/JS/libs/schema и legal/partner fixture, native роли/CSRF/rate/feature-off404/redirect validation. Текущее /travel→/ совпадает с COPY; меню не означает работающий модуль. Только локальный партнёрский контракт.
7. **Полный откат/очистка:** конечные before/after, закрытая копия с ID/временем/coverage, DB/roles/links/runtime и worker/OPcache согласованность. Старые6/6 на4 файлах не покрывают нынешний полный выпуск.

Каждый будущий пишущий сценарий — отдельная новая синтетическая БД/datadir и свои profile/tmp/media/spool/locks. Параллельно можно читать и сверять источники/квитанции; общей БД с записью нет. Полные исходные времена и execution/result SHA сохранённых ACT/QA747/748 — в [очереди](release/RELEASE-DEPENDENCIES.md).140 прежних файлов QA748 совпали с141-файловым кандидатом, добавлен favicon; полная эквивалентность старого Board-пакета не установлена.

## Реально запущенные субагенты

| Волна | Агент | Возвращённый результат |
|---|---|---|
|1|/root/qa19_harness|Единственный автор исполняемой обвязки; короткие пути/guards/cleanup, неизменный webdriver, manifest и конкретный request. Статические проверки PASS.|
|1|/root/qa19_verify|22 статические проверки, remote preparation/request,26 независимых postrun проверок. PASS;6manifestfiles/34076B и9Gitblobs точны.|
|1|/root/qa19_photo|7колонок/4индекса,PNG99B/multipart263B,точный неисполненный CGI probe,ID/ownership/cleanup. Подготовка PASS, runtime BLOCKED.|
|2|/root/qa19_growth|Реальный authenticated consent producer, разрывы bridge/guest/revoke и договорённости c0; список исходников/границ поиска; GROWTH BLOCKED.|
|2|/root/qa19_release|14 повторно проверенных GitHub-источников, отдельные TW-01 ответы и7 пунктов будущей приёмки. OPEN, выпуск BLOCKED.|

Одновременно — не более3 субагентов. Root интегрировал, прочитал первичные доказательства, опубликовал точные байты и создал единственный trigger. Timeweb, действующие БД, основной сайт, настройки, платежи и внешняя доставка сохранены. **Timeweb HOLD.**
