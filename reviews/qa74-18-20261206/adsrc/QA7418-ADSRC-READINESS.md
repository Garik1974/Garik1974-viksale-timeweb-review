# QA74-18 · ADSRC-01: готовность цепочки и следующий план

**Статус: BLOCKED.** Статическая сверка завершена; нового ADSRC-прогона не было. Timeweb HOLD.

## Среда, время и закреплённые версии

Чтение выполнено в Chat/scratch и через GitHub fetch_file на точной ревизии; наблюдение 2026-12-06T09:40:44+03:00 (МСК). Источники и отчёты читались; SQL, PHP, браузер и продукт не запускались.

Кандидат: 869d56919c50f5c4c6a6ab443ed977cff8d6d767; SHA256 дерева141: b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71. Эталон COPY-VikSale: 00d76fdd0c078e675ad673cdfffe02339e819c48. Восемь прежних оригиналов проверены повторным вычислением SHA256 и Git blob из локальных байтов:8/8 совпали. Байты приложения не менялись.

Последнее первичное наблюдение: [run47613284132](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-EXECUTION.json), attempt1, execution commit bd2965e9009e79192bbe2863d47a20a228ecf404; 2026-12-06T08:29:21.716556+03:00 — 2026-12-06T08:30:20.735295+03:00. Среда: GitHub Actions ubuntu-24.04 image 20261129.29.1; isolated network namespace lo only; private MySQL datadir; loopback HTTPS/CGI.

[Первичный ADSRC JSON](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/adsrc/QA7417-ADSRC.json) подтверждает только подготовку схемы и CGI. Первый customer browser constructor завершился TimeoutError до входа/публикации; gateway requests=0. Старый BLOCKED сохраняется. Очистка подтверждена прежним артефактом; новых процессов это направление не создавало.

## Две разные границы пакета

| Пакет | Что требуется | Статус и следующий владелец |
|---|---|---|
| Минимальный ADSRC: обычный вход → настоящий multipart-photo → native draft/publish → SQL/API/DOM П59 | Прежние восемь оригиналов; таблица фото и position/rotation; установленная возможность native image обработки; узкие дополнения тестовой обвязки; прежние проверки без послаблений | BLOCKED подготовкой и браузером. Интегратор после диагностического результата поручает schema/harness исполнителям точную дельту. |
| Полный экран /account/add-ad | Дополнительные оригинальные template/JS/CSS/cats и контракт чтения categories.icon; native config/location/cats, autosave и успешный просмотр файла | OPEN/BLOCKED как отдельная полноценная UI-приёмка. Не заявляется покрытым API+photo и не нужен для минимального будущего ADSRC-прогона. |

## Подтверждённая цепь и контрольные точки

| Шаг | Путь | Ожидаемые данные и проверка | Статус |
|---|---|---|
| A0 | SOURCE-MAP.json; CANDIDATE-PINS.json; SCHEMA-CONTRACT.json | candidate141 bytes unchanged; exact eight native upstream additions; declared isolated schema; zero ads/drafts/ext/source/publication-consent/photo events initially; доказательство: hashes + schema metadata + role/feature fingerprints before/after; separate package SHA | PASS_STATIC; new photo schema not prepared |
| A1 | native customer login; users.id=32002 | ordinary role user, account_type=private, status=active, email_verified_at set, native session/CSRF/Origin; no prepared session; contact=chat without confirmed phone; доказательство: native included sources and safe authentication receipt, own local OTP only if native flow requires | OPEN_RUNTIME |
| A2 | POST /api/v7/lk/addad/photo → VsListingForm::vsfPhotoUpload → _lk_common::vslImage | one multipart field photo carrying small fictional PNG; HTTP200; native id/url; new photo row user_id=32002, listing_id=NULL; generated non-symlink WebP within exact owned uploads/ads/new; no stage residue; доказательство: native request/CGI include chain, file byte length/hash/dimensions/MIME, row ID/owner, protected path receipt; never INSERT photo row manually | BLOCKED_PREPARATION |
| A3 | GET /api/v7/lk/addad/schema?category_id=741302; POST /api/v7/lk/addad/draft | native goods schema with zero extra dictionary fields; own saved draft includes exactly [{id:returned_photo_id,rot:0}], fictional text/price100/category741302/area city741502/consent=true; доказательство: native request success and SELECT-only draft checks; photo ID obtained from upload | OPEN_RUNTIME |
| A4 | POST /api/v7/lk/addad/publish → vspPublish → vsfAtomic commit | exactly one new ad: status=moderation,hidden=1,published_at=NULL,expires_at=NULL,social_ok=0; returned edited=false,term_starts=after_approval,consent_version=2026-10-10; own photo linked to same ad position0 rotation0; own submitted draft and standard/free ext; доказательство: response + row correlation ads/draft/photo/ext/consent; no admin approval action | OPEN_RUNTIME |
| A5 | api/v7/lk-addad.php:88–95 → lib/dash/VsDash.php:248–254 | dash.enabled unchanged true; nonduplicate nonedited native publication invokes sole existing hook; exactly one vs_dash_ad_src row links same ad.id,user_id32002; net_h length8,server UTC created_at; доказательство: included source hashes + observed publish request + SQL correlation; no direct hook call/event seed | PASS_STATIC; OPEN_RUNTIME |
| A6 | lib/dash/VsDash.php::vsdSuspicious/Today; /admin2/api/dash | native moderator32003 login with password + own OTP; data_status.suspicious=ok; current fixture absent feature.dash.sus_min gives effective0 from boolean feature(), not numerical default5; sus_uid one uid32002 n1 masked name; sus_ip one masked network n1 accounts1; доказательство: SQL group membership equals API groups and native effective flag contract; exact Moscow day preserved | PASS_STATIC; OPEN_RUNTIME |
| A7 | admin2/assets/vs-dash.min.js suspicious source card | Много объявлений с одной сети или одного аккаунта; one account row Покупатель Т. / 1 and one masked network row / 1 / 1 account; SQL/API/DOM same IDs/masks/counts; доказательство: redacted card snapshot + tile key/label/value/caption/geometry before and after snapshot; exact changed field if unstable; no DOM rewriting | OPEN_RUNTIME |
| A8 | owned sandbox/processes/temp/DB/media cleanup | no owned Chrome/driver/PHP/MySQL/gateway processes; private DB datadir, input photo, PHP temp, generated WebP/stage, cache, profile/package removed; original pinned sources unchanged; zero nonloopback routes; доказательство: bounded owned PID/path receipts, no symlink traversal, final remaining process/path counts zero | HISTORICAL_PASS_ONLY; NEXT_OPEN |

### Роли и значения П59

Продавец32002: обычный role=user, account_type=private, status=active, подтверждённая почта, contact=chat. Сотрудник32003: штатный moderator, пароль и собственный OTP через закрытый локальный получатель. Созданные сессии, чужие OTP, дополнительные права и изменения политики запрещены. Фикстура выбирает leaf category741302 под root741301, city741502 и country741501; цена100, вымышленные текст и адрес, visibility=area, без координат.

Успех публикации здесь — одна запись moderation, hidden=1, published_at=NULL, expires_at=NULL, social_ok=0, один consent версии2026-10-10, один source row и одна собственная привязанная фотография. Это отправка на модерацию; одобрение сотрудником не выполняется и не считается принятым.

sus_min: feature() в bootstrap возвращает bool; при отсутствующем feature.dash.sus_min результат false, а (int)vsdFlag(...,5) равен0. Число5 не становится фактическим порогом. Поэтому одна публикация в текущей неизменной фикстуре ожидается как1 uid-группа и1 network-группа — две строки в плитке, каждая n=1; для сети accounts=1. SQL: vs_dash_ad_src; API: /admin2/api/dash Today.sus_uid/sus_ip и data_status.suspicious; DOM: плитка «Много объявлений с одной сети или одного аккаунта». Это подтверждено кодом, но не измерено в QA17, остановленном до входа. Проблемы с явным порогом6 и ads_today=1 этой проверкой не принимаются.

## Точные незакрытые входы

| Вход | Факт | Минимальное действие | Владелец |
|---|---|---|---|
| BROWSER / BLOCKED | QA17 stopped before login during first browser construction. Exact WebDriver phase not in historical artifact; root diagnostic task resolves it. | Review one staged browser diagnostic result. Do not retry ADSRC in QA18. | qa18_browser + root |
| PHOTO_SCHEMA / BLOCKED | vs_addad_photos intentionally absent from QA17 SCHEMA-CONTRACT. New route queries/inserts it and publication updates position/rotation. | Prepare future fresh-DB contract from exact original CREATE + original migration; do not modify current DB or seed event/photo rows. | next assigned schema executor |
| PHOTO_RUNTIME / BLOCKED | Retained149 source closure has no vslPhotoPipeline definition. _lk_common uses unchanged GD fallback. PHP -n explicitly loaded modules exclude gd; required extension receipt never checks image functions/WebP. Installed GD availability is unproven. | Installed-only CGI capability read for imagecreatefrompng/imagecreatetruecolor/imagecopyresampled/imagewebp/getimagesize and actual chosen native branch. Enable already installed module only within isolated harness if allowed; missing installation/source/product change remains stop condition. Do not substitute fake image processor. | next assigned harness executor |
| PHOTO_TRANSPORT / BLOCKED | Old HTTP_ACTION allows schema/draft/publish only, JSON only; trace expects2 mutations. Gateway request body bound65536, generated upload WebP not in pinned static list, uploads/ads/new not created by old bundle. | Future harness adds exactly one multipart photo action and3 mutation assertions, owned upload/temp paths and strict media-reader allowlist for native-generated IDs/files only. Preserve65536 via tiny PNG; no generic static/PHP escape. No product edits. | next assigned harness executor |
| FULL_UI_CLOSURE / BLOCKED | Native template/cats helper/UI assets absent. Pinned template requires VsCatTree; vscatBuild SELECT includes categories.icon absent from QA17 CREATE. Native full UI config/location/cats/draft autosave is wider than prior3-route allowlist. | Accept exact unchanged full UI file manifest and expanded synthetic read contract before claiming full UI acceptance; categories.icon proposal must be explicit test-only. Do not suppress native requests or replace originals with mocks. | root release integration |
| PHOTO_SECURITY_PIPELINE_COVERAGE / OPEN | Native _lk_common explicitly describes GD fallback without watermark/pHash. Current source-only audit cannot prove full v1.1 photo pipeline or acceptance of production content protections. | Report actual native branch. Source/path for a connected vslPhotoPipeline is not found within retained149; full upstream absence is not claimed. A new original or product change requires separately pinned package, not workaround. | product integration owner |

### Нативная схема фото

Это состав для будущей одноразовой БД, не выполненный SQL. Источник CREATE — 29_Форма подачи объявления/1_Файлы_для_сайта/sql/addad_install.sql; исходная миграция — lib/listings/VsListingPublicationMigration.php. Оба файла прочитаны на00d… и сверены по SHA256/Git blob.

| Поле | Исходный контракт |
|---|---|
| id | BIGINT UNSIGNED NOT NULL AUTO_INCREMENT |
| user_id | BIGINT UNSIGNED NOT NULL |
| file | VARCHAR(64) NOT NULL |
| listing_id | BIGINT UNSIGNED NULL |
| created_at | DATETIME NOT NULL |
| position | SMALLINT UNSIGNED NOT NULL DEFAULT 0 [native migration] |
| rotation | SMALLINT UNSIGNED NOT NULL DEFAULT 0 [native migration] |

Индексы: PRIMARY KEY(id); KEY idx_user(user_id,listing_id); KEY idx_orphan(listing_id,created_at); KEY idx_listing_position(listing_id,position,id) [native migration]. InnoDB, utf8mb4, utf8mb4_unicode_ci; новых FK/CHECK/уникальных ограничений не изобретаем. Фото-строку создаёт только штатный upload, не fixture INSERT.

### Файлы, обработка и очистка

- Original vslImage: uploaded-file identity required; error UPLOAD_ERR_OK; bytes<=10*1024*1024; sides1..6000,area<=24000000; native GD fallback supports JPEG/PNG/WebP; output longest side<=1600, WebP quality82.
- Original vsfPhotoUpload: addad_photo rate60/hour and unbound photos<100; fallback additionally native photo rate60/hour. One synthetic PNG stays below existing65536B test gateway body bound.
- Publication validates native photo maximum via vsAddMaxPhotos; default10 only if listing.max_photos absent and no connected media43 override. Future preflight must preserve and record actual branch, no limit edits.
- Files must be real regular files under canonical DOCUMENT_ROOT/uploads/ads/new; uploads/ads/new parents cannot be symlinks. Native stage .stage-32hex is cleaned on finally and shutdown; final32hex.webp. DB owner/association checks remain unchanged.
- Private fixture input outside webroot owner0400/0600; PHP upload temporary dir bound within own runtime0700; generated WebP may be public only on owned loopback host; no external image serving. No generated name/hash is an authentication secret; never export tokens/cookies/credentials or full network HMAC.

Обвязка сохраняет ограничение тела65536B: достаточно маленького PNG, например32×32 без EXIF/людей/надписей. Сначала фиксируются hash/размер исходника, затем полученный native id/url и hash/размер/WebP выходного файла. Корень uploads/ads/new создаётся внутри отдельного0700 runtime; upload_tmp_dir проверяется на тот же принадлежащий запуску контур. Stage генерирует и чистит исходный vsfPhotoUpload. Общий teardown удаляет только owned paths и процессы; пинованные source-файлы сравниваются отдельно от новых media-файлов.

## Восемь прежних исходников: байты остаются неизменными

| Путь и источник | Git blob | SHA256 |
|---|---|---|
| [lib/listings/VsListingRuntime.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingRuntime.php) | a2a8ede60061837f8a4ad770ce9cf515efc3c41e | f342b9e86bddbfbb1f70d940df084f478deeee69642872e17a5e611a6ab8b326 |
| [api/v7/lk-addad.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-addad.php) | a4db8241a49453f6ec3dfad28ed25928f3f0de68 | b7f48e06d3959c4ee829bfb5315072700c0d6350c6caeec0a662d492bc212223 |
| [lib/listings/VsListingForm.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingForm.php) | e97c071d51e304a3f53f30f4f3be066854256435 | ac5e8979c6f437c9e411b0d4d97d7be94a076c5b1f3be811436eead3ac2aa366 |
| [lib/listings/VsListingPublish.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingPublish.php) | 717726dadff788bce90693bd53e20c35fef0f8aa | 46782cca97f9b14df8200fa011dd5e41211ab4dbb8e8a9aa53ce238f91168d9c |
| [api/v7/lk-addad-legacy-lib.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-addad-legacy-lib.php) | c4c8f919e38385508b51c11593b32c1ffe486d4d | 1c00ac4a236f1e2ed357a86c0f767688b4cf064457d8f903d9c1782c245887f1 |
| [api/v7/lk-location.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-location.php) | c32c8148e86f7aaf7ece5cb23b1c252956b68b76 | 10c9cf9ddbf8da82c52663c7b701357d2fadbfa3db160adc392cd6e2f0c0b58f |
| [lib/VsCitySuggest.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/VsCitySuggest.php) | 42f144c34446bbe0cb2bd58d86815eb1cda6201b | b1deabfcaa005d637e1b41cb434ca29c5e54e63a43e69ec940de100e389d75b7 |
| [api/v7/addad_schemas.json](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/addad_schemas.json) | 6a20bf23d31403bb6b9c081b5b0bd0ee957d09ec | 04c5a8650ff1a1c2ac89457d03bd9169a8bc2d86ce08399ac46af9708fa40914 |

## Дополнительные исходные доказательства

| Путь и источник | Git blob | SHA256 |
|---|---|---|
| [api/v7/_lk_common.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/_lk_common.php) | 52528a40045e8aa420cb4a76d39900747a84f11a | 78ac37139fbe22f6cd71710d7811831b1bc0c39b1918e1783df9e1efecdb5b8e |
| [lib/listings/VsListingPublicationMigration.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingPublicationMigration.php) | 717fec1196fdcf98f1363278b344e44d0ef5c714 | c6f3834ba5b9b6d26b5a1cb93f517b6be8a137b4f480960b269fcf5055ab731d |
| [29_Форма подачи объявления/1_Файлы_для_сайта/sql/addad_install.sql](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/29_%D0%A4%D0%BE%D1%80%D0%BC%D0%B0%20%D0%BF%D0%BE%D0%B4%D0%B0%D1%87%D0%B8%20%D0%BE%D0%B1%D1%8A%D1%8F%D0%B2%D0%BB%D0%B5%D0%BD%D0%B8%D1%8F/1_%D0%A4%D0%B0%D0%B9%D0%BB%D1%8B_%D0%B4%D0%BB%D1%8F_%D1%81%D0%B0%D0%B9%D1%82%D0%B0/sql/addad_install.sql) | 6559536272f4c81533117e4a42c929fca043e75d | 8ed037d55566afff2c8181cd30f4f472941d0061b6c4b7d007e78839addccc6e |
| [bootstrap.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/bootstrap.php) | daaea61933308bf40f21d3256cb847e5a0804ded | bd2e682af2a5d2f3923d5d9a2d6b72b39fadf4e50852eeb18b301ee5306b3ea3 |
| [lib/dash/VsDash.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/dash/VsDash.php) | b6998cabc6fc577008be5667b84661fbb4acc5e7 | e54b5613f649841abcfcf986155163178a2f4d3f56dd017a0c58068746845571 |
| [lib/dash/config59.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/dash/config59.php) | f077ae18a3d0b8a9f6de7d686db0bc3eae64afd0 | c77bb9248add8906940a8069303c1735ab8d33625f1709789ec79a09b5699204 |

## Полный экран: найденные оригиналы и граница достоверности

26 оригиналов прочитаны по pinned-ref;8 из них уже есть в кандидате и совпадают с эталоном по Git blob,18 отсутствуют. Среди отсутствующих есть условные media/support-зависимости — это не предложение автоматически подключить их. Для полного экрана нужен отдельный принятый manifest; для минимальной API+photo цепи эти UI-добавления не требуются. Полный каталог чтений находится в UPSTREAM-READ-RECEIPTS.json.

| Путь | Git blob или результат | В кандидате141 |
|---|---|---|
| [templates/account-addad.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/templates/account-addad.php) | 1ccafbd47d1e0638686418625b1368fe2fc6b3e2 | нет |
| [lib/VsCatTree.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/VsCatTree.php) | 75ecf6db2a0e2ba2059053819dcac033e95d669e | нет |
| [js/vs-lk-addad.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-addad.min.js) | 920434a7b9d73b2ce0c7f6cbb673900e69c37e45 | нет |
| [js/vs-lk-addad-extra.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-addad-extra.min.js) | 82101872f1952b1ad7220c26a14c03fd20aeedad | нет |
| [js/vs-lk-location.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-location.min.js) | e1b9630f7225ed8d04f7c206f469539a9f502736 | нет |
| [css/vs-lk-core.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-lk-core.min.css) | 456654c78ddd77a067d7ce25829aef5a89f6869a | да |
| [css/vs-lk-location.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-lk-location.min.css) | 7d9ab96d02758650e2e352a28b2ab109fd0e7e6e | нет |
| [css/vs-lk-addad.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-lk-addad.min.css) | 807fff87a0ea9ed995da8e1768174d5e3f5bd792 | нет |
| [css/vs-lk-contact.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-lk-contact.min.css) | 1853b9c5d999cbdcee5c8cda7d5997d9adf8ff1a | нет |
| [css/vs-lk-video.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-lk-video.min.css) | 96478a405d01e35144d8a248703b0982fd7558f1 | нет |
| [css/vs-suggest.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-suggest.min.css) | 5daf0811ecdfdeb0b3715ef1e1d223da3cd4c87e | да |
| [css/vs-pick.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-pick.min.css) | e5f719d73fc6c1c5c24e464038478c4f90bf7c81 | да |
| [css/vs-catpick.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-catpick.min.css) | 97837da52d164a7330115b70a2bc3b31ff217574 | да |
| [lib/media/VsMediaRules.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/media/VsMediaRules.php) | b1cf7d709c7f20788e3dd7da7b0084f63b610c59 | нет |
| [css/vs-support.min.css](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/css/vs-support.min.css) | c82a64aa078dfb8fd2a0200c738d73ceb1e11a98 | нет |
| [js/vs-support.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-support.min.js) | 8663aaf5c61b2d0c6e50d1c80792ada26b3f206e | нет |
| [js/vs-lk-core.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-core.min.js) | 7afa4f68ff64b5f25f9360b8abbd978e6b381c82 | да |
| [js/vs-lk-contact.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-contact.min.js) | 341c8067cdcfe19e9f8caa091b515bce1afa1bfc | нет |
| [js/vs-lk-video.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-video.min.js) | f38c7567d79f7f9d7aa7afe64f857b9e466ec9b0 | нет |
| [js/vs-suggest.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-suggest.min.js) | 5ab8d83deb6d0edba0894919bece18228d0fa509 | да |
| [js/vs-pick.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-pick.min.js) | 6c2c903f4458acbc7fb5f5423cb3e808e3d9bce6 | да |
| [js/vs-veh.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-veh.min.js) | 61c2ff9849f02f87c1cac5c390e54e7ca6073ba4 | нет |
| [js/vs-catpick.min.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-catpick.min.js) | 3a7d3c00f56716df185f5fa893f08af7ca59f52a | да |
| [js/vs-lk-draft-select.js](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/js/vs-lk-draft-select.js) | c3e0e6e2882812d0d2fae03ffef4e9215506f864 | нет |
| [api/v7/cats.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/cats.php) | 7458329baba045699dadee2c32f7d75db3f3033e | нет |
| [api/v7/addad_hints.json](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/addad_hints.json) | 404 NOT_FOUND | нет |
| [content/cat-synonyms.json](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/content/cat-synonyms.json) | 7f6030086142445ee73a40ecaea86b5a61a0602e | нет |

VsCatTree.php обязателен для найденного account-addad.php. Bootstrap штатно связывает его с categories/active=1. Запрос vscatBuild читает icon; QA17 CREATE categories этого поля не содержит. Схема для полной формы потому несовместима без явно предложенного тестового расширения. Файл api/v7/addad_hints.json вернул404 на pinned-ref; штатный обработчик использует[] — это не блокер для выбранного native API.

Recursive tree API github.fetch дважды вернул Transport closed; прямые pinned fetch_file работали. Отсутствие vslPhotoPipeline доказано только для восстановленных149 исходников, а не для всего репозитория COPY-VikSale.

## Минимальный план следующего единственного ADSRC-прогона

1. Do not dispatch ADSRC now. Read successful browser-stage receipt first; retain old BLOCKED.
2. Freeze a new test-input manifest over candidate141 unchanged + eight native originals unchanged; attach only future approved photo schema and harness deltas. For full-screen variant first close FULL_UI_CLOSURE. Do not silently call API proof full UI.
3. Run fresh one-use DB preflight including native photo table/index/default metadata, ordinary seller and moderator roles, no event rows, unchanged legal source and feature flags, exact current sus_min behavior; existing no-egress namespace and owned process/file boundaries.
4. Create one tiny metadata-free fictional PNG in private input path. Native seller login, one multipart /photo POST, record owned native WebP/id, one schema GET, one draft POST using returned photo ID, one publish POST. No manually inserted source, photo association, replay or moderation approval.
5. SELECT-only correlation across ads/draft/photo/ext/consent/source; ordinary moderator login; one Today/API/DOM source-card check with safe before/after capture invariants. Require exact agreement; any unavailable data/changed field is FAIL or BLOCKED by actual cause.
6. Record timeMSK, checkout/input/candidate/upstream hashes, browser phase/exit, bounded request evidence, primary JSON and redacted source-card/media evidence, owned cleanup receipt. Stop on first unmet capability/schema/ownership/security prerequisite; no installs, product changes or weakened guards.

Условия остановки: браузер не прошёл диагностику; схема или SHA не совпали; нужный уже установленный image handler не доступен; tmp/media path выходит из owned root; нужны установка, новый продуктовый код или ослабление защит; SQL/API/DOM не дают точного согласования. Исправляются только собственные тестовые дополнения. При фактическом стопе сохраняются phase, safe reason, exit code и cleanup.

## Статусы и владелец следующего шага

- ADSRC-01: BLOCKED, исходный run47613284132 не заменён новым PASS.
- ACT-01: принят в QA74-12, не повторялся.
- GROWTH-01: OPEN, отдельное направление чтения; никаких общих записывающих БД.
- Timeweb: HOLD, без обращений этого агента.
- Владелец: root-интегратор; следующий шаг — сверить диагностический browser receipt и принять точную photo-добавку только к будущей тестовой обвязке.

Отчёт и локальные manifest-файлы — единственные созданные этим агентом файлы. Продукт, GitHub, БД и настройки не изменялись.
