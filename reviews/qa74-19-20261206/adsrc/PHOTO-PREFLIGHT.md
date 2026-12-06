# QA74-19 · ADSRC-01: готовый контракт фото-предпрогона

**Подготовка PASS; выполнение ADSRC-01 BLOCKED.** Состав фото-входа определён и проверен статически. SQL, CGI, браузер и продукт этим направлением не запускались; полный ADSRC-прогон не выполнялся. Timeweb HOLD. Для будущего выполнения остаются измерение фактического CGI GD/WebP и согласованные дополнения только тестовой обвязки.

## Версии, среда, время

- Кандидат: `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; дерево141 SHA256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`.
- COPY-VikSale: `00d76fdd0c078e675ad673cdfffe02339e819c48`. Шесть ключевых оригиналов прочитаны повторно через GitHub на закреплённой ревизии; их Git blob совпали с локальными байтами. Восемь прежних добавленных исходников: 8/8 SHA256/размер/blob совпали; изменений нет. Полные квитанции — `SOURCE-PINS.json`.
- Среда этого направления: Chat/scratch, чтение GitHub и исходников, создание только вымышленных бинарных входных данных и отчётов. Время подготовки: **2026-12-06T10:05:24.847883+03:00 МСК**.
- Историческая среда QA17: Actions Ubuntu24, PHP CGI8.3.6 `cgi-fcgi`, MySQL8.0.46, отдельный network namespace и временная БД. [Первичный результат QA17](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/adsrc/QA7417-ADSRC.json) сохранил BLOCKED до первого входа/публикации; общий CGI preflight был пройден, но GD/WebP в нём не проверялись. Время исходного этапа 06.12.2026 08:29:21.716556–08:30:20.735295 МСК.

## 1. Окончательная таблица `vs_addad_photos`

Источник пяти базовых колонок и трёх индексов — [исторический addad_install.sql](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/29_%D0%A4%D0%BE%D1%80%D0%BC%D0%B0%20%D0%BF%D0%BE%D0%B4%D0%B0%D1%87%D0%B8%20%D0%BE%D0%B1%D1%8A%D1%8F%D0%B2%D0%BB%D0%B5%D0%BD%D0%B8%D1%8F/1_%D0%A4%D0%B0%D0%B9%D0%BB%D1%8B_%D0%B4%D0%BB%D1%8F_%D1%81%D0%B0%D0%B9%D1%82%D0%B0/sql/addad_install.sql); ещё две колонки и индекс — [штатная VsListingPublicationMigration.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingPublicationMigration.php). Это контракт только будущей новой синтетической БД; SQL не исполнялся.

| Колонка | Тип | NULL / DEFAULT / дополнительное условие | Источник |
|---|---|---|---|
| `id` | BIGINT UNSIGNED | NOT NULL, AUTO_INCREMENT; явного DEFAULT нет | CREATE |
| `user_id` | BIGINT UNSIGNED | NOT NULL; явного DEFAULT нет | CREATE |
| `file` | VARCHAR(64) | NOT NULL; явного DEFAULT нет | CREATE |
| `listing_id` | BIGINT UNSIGNED | NULL; явного DEFAULT нет, в MySQL metadata NULL | CREATE |
| `created_at` | DATETIME | NOT NULL; явного DEFAULT нет, время передаёт native upload через gmdate UTC | CREATE |
| `position` | SMALLINT UNSIGNED | NOT NULL DEFAULT 0 | Миграция |
| `rotation` | SMALLINT UNSIGNED | NOT NULL DEFAULT 0 | Миграция |

Индексы в точном порядке полей: `PRIMARY KEY(id)`; `idx_user(user_id,listing_id)`; `idx_orphan(listing_id,created_at)`; `idx_listing_position(listing_id,position,id)`. Последний добавляет миграция. Только PRIMARY уникален. ENGINE InnoDB, CHARSET utf8mb4, COLLATE utf8mb4_unicode_ci. FK, CHECK и уникальный индекс `file` в этих источниках не заданы и не предлагаются.

Перед будущим выполнением нужны SELECT-only сверки `information_schema.COLUMNS` (тип, NULL, DEFAULT, EXTRA), `STATISTICS` (индекс, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME), `TABLES` (engine/collation), `TABLE_CONSTRAINTS` (нет непредусмотренных FK/CHECK) и `SELECT COUNT(*) FROM vs_addad_photos` = 0. Не запускать миграцию целиком ради фото: она также затрагивает ads/legal/settings. В новой БД материализуется объявленный контракт; исходные роли и настройки сохраняются.

[VsListingForm.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingForm.php) читает COUNT собственных непривязанных фото, создаёт одну строку `(user_id,file,listing_id,created_at)` и проверяет владельца/принадлежность при чтении по ID. [VsListingPublish.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingPublish.php) связывает фото условным `UPDATE ... WHERE id=? AND user_id=? AND listing_id IS NULL`, устанавливая listing_id/position/rotation. При rowCount≠1 выдаёт PHOTO_CONFLICT. Фото-строк в фикстуре нет; единственный INSERT выполняет исходный upload.

## 2. PNG и ровно один multipart

Подготовлены `fixtures/qa7419-photo.png`, его побайтовое base64-представление в `PHOTO-FIXTURE.json` и детерминированное тело `fixtures/qa7419-photo-multipart.bin`.

| Свойство | Значение |
|---|---|
| Изображение | Одноцветная вымышленная PNG32×32, RGB8, без людей/текста/EXIF и других метаданных |
| PNG | **99 байт**, SHA256 `9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f` |
| Структура | Только IHDR, IDAT, IEND; CRC каждого chunk и zlib round-trip проверены стандартной библиотекой |
| Multipart | **263 байта**, одна часть `photo`, filename `qa7419-photo.png`, MIME image/png |
| Multipart SHA256 | `2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87` |
| Content-Type | `multipart/form-data; boundary=----qa7419-photo-00000001` |
| Request | `POST /api/v7/lk/addad/photo`, только один раз, без retry |

Для браузерного запроса используется это точное бинарное тело (Blob/Uint8Array) и совпадающий Content-Type с boundary; `Content-Length` вычисляет браузер. `credentials: same-origin`, `Accept: application/json`, X-CSRF-Token — из штатной страницы текущего вошедшего продавца; Origin и Cookie выставляет браузер. Значения сессии/CSRF не сохраняются в пакете. Не вставлять фиктивные токены или Cookie. Это настоящий multipart, который CGI разбирает в `$_FILES['photo']`; `is_uploaded_file` остаётся обязательной проверкой. Listing ID в upload не передаётся: фото до публикации непривязано.

[Маршрут lk-addad.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-addad.php) сохраняет штатные vslUid/vsfUser, точное HTTPS Origin==Host, CSRF, метод POST и multipart Content-Type. [vslImage в _lk_common.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/_lk_common.php) требует UPLOAD_ERR_OK и `is_uploaded_file`, максимум10485760B, стороны1..6000, площадь≤24000000; тип JPEG/PNG/WebP. Фикстура меньше лимита gateway65536B **вместе с multipart-обвязкой**. Фактические CGI upload_max_filesize/post_max_size/file_uploads также надо измерить; их не повышаем.

Сохраняются addad_photo60/час, нативный fallback photo60/час, менее100 непривязанных фото и действующий предел публикации `vsAddMaxPhotos` (не подменять тариф/override). Для неизменённого состава149 не найдена функция vslPhotoPipeline, поэтому выбран штатный GD fallback: longest side≤1600, WebP quality82. Это не доказательство подключения полной защиты v1.1 (watermark/pHash); иной upstream исходник здесь не добавляется.

## 3. Точная read-only проверка CGI GD/WebP — подготовлена, НЕ исполнена

Проверять необходимо `/usr/bin/php-cgi8.3`, SAPI строго `cgi-fcgi`, с `-n` и теми же установленными extension-флагами, которые будут у HTTP CGI. Исторический список: `pdo`, `mysqlnd`, `pdo_mysql`, `mbstring`, `ctype`, `fileinfo`, `iconv`. `gd` там явно не загружен. Успех CLI или наличие пакета в списке не заменяют этот результат.

Автор будущей обвязки размещает чистый диагностический PHP-файл вне webroot под проверенным owned root. У него нет include/require, bootstrap, SQL, сессии, обработки картинки или записи в файл. Тело проверяет только возможности:

```php
<?php
declare(strict_types=1);
$functions = ['getimagesize','imagecreatefrompng','imagecreatetruecolor',
    'imagealphablending','imagesavealpha','imagecopyresampled','imagewebp',
    'imagedestroy','gd_info','imagetypes'];
$f = []; foreach ($functions as $name) $f[$name] = function_exists($name);
$gd = $f['gd_info'] ? gd_info() : [];
$types = $f['imagetypes'] ? imagetypes() : 0;
$upload = (string)ini_get('upload_tmp_dir');
$st = $upload !== '' ? @lstat($upload) : false;
$expected = (string)getenv('QA19_UPLOAD_TMP');
$root = (string)getenv('QA19_OWNED_ROOT');
$resolved = $upload !== '' ? realpath($upload) : false;
$private = is_array($st) && ($st['mode'] & 0170000) === 0040000
    && ($st['mode'] & 0777) === 0700
    && $st['uid'] === (int)getenv('QA19_EXPECT_UID')
    && !is_link($upload) && $resolved === $upload && $upload === $expected
    && str_starts_with($upload, $root . DIRECTORY_SEPARATOR);
header('Content-Type: application/json');
echo json_encode([
    'sapi'=>PHP_SAPI,'php'=>PHP_VERSION,'host_ini_loaded'=>php_ini_loaded_file()!==false,
    'gd_loaded'=>extension_loaded('gd'),'functions'=>$f,
    'png_support'=>($gd['PNG Support']??false)===true,
    'webp_support'=>($gd['WebP Support']??false)===true,
    'imagetypes_png'=>defined('IMG_PNG') && ($types & IMG_PNG)!==0,
    'imagetypes_webp'=>defined('IMG_WEBP') && ($types & IMG_WEBP)!==0,
    'file_uploads'=>filter_var(ini_get('file_uploads'),FILTER_VALIDATE_BOOLEAN),
    'enable_post_data_reading'=>filter_var(ini_get('enable_post_data_reading'),FILTER_VALIDATE_BOOLEAN),
    'upload_max_filesize'=>ini_get('upload_max_filesize'),
    'post_max_size'=>ini_get('post_max_size'),'max_file_uploads'=>ini_get('max_file_uploads'),
    'upload_tmp_private'=>$private,'upload_tmp_writable'=>is_writable($upload)
], JSON_THROW_ON_ERROR);
```

Точная форма запуска: `env -i` с PATH=/usr/bin:/bin, LANG=C.UTF-8, LC_ALL=C.UTF-8, GATEWAY_INTERFACE=CGI/1.1, REQUEST_METHOD=GET, REDIRECT_STATUS=200, SCRIPT_FILENAME=<owned probe>, SERVER_PROTOCOL=HTTP/1.1, SERVER_NAME=qa746-shop.example.test, HTTP_HOST=qa746-shop.example.test, HTTPS=on, SERVER_PORT=443, REMOTE_ADDR=127.0.0.1, SERVER_ADDR=127.0.0.1 и QA19_* из проверенного текущего root/uid. Затем argv:

```text
/usr/bin/php-cgi8.3 -n
 -d extension=pdo -d extension=mysqlnd -d extension=pdo_mysql
 -d extension=mbstring -d extension=ctype -d extension=fileinfo -d extension=iconv
 -d display_errors=0 -d log_errors=1 -d error_log=<owned_root>/probe.log
 -d allow_url_fopen=0 -d allow_url_include=0 -d sendmail_path=/bin/false
 -d disable_functions=mail,mb_send_mail,fsockopen,pfsockopen,stream_socket_client,stream_socket_server,stream_socket_accept,socket_create,socket_create_listen,socket_connect,socket_send,socket_sendto,socket_sendmsg,curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open,pcntl_exec,dl
 -d open_basedir=<owned_root>
 -d sys_temp_dir=<owned_root>/t -d upload_tmp_dir=<owned_root>/u
 -d cgi.force_redirect=0 -f <owned_root>/probe/photo-capabilities.php
```

`DISABLED` — точная константа закреплённого `environment/linux_flow.py`, SHA256 `b9aa933a0ca8e579f30163cc8a177f7b33cc7e83b9229d865c0bb0c6393d85ac`; в ней блокированы mail/network/process/dl. Чистый probe не загружает продуктовый bootstrap/observer; будущий HTTP wrapper сохраняет observer и обязан иметь тот же проверенный CGI binary/extension-профиль. Сохранить exit code, дату, версии, булевы результаты и хеш argv без абсолютных конфигурационных путей. Тайм-аут22s совпадает с текущим CGI transport. Проверка не подтверждает успешное WebP-кодирование; это измерит только штатный будущий upload.

Критерий probe PASS: exit0, sapi=cgi-fcgi, PHP8.3.6 без host ini, все перечисленные функции и PNG/WebP признаки true, file_uploads/enable_post_data_reading true, max_file_uploads≥1, upload_tmp_private/writable true, интерпретированные upload_max_filesize≥99B и post_max_size≥263B. Прочие guards действующей обвязки сохраняются. Любой false или несовпадение профиля — конкретный BLOCKED, без запуска публикации.

Если GD не загружен, допускается только заранее проверенный **уже установленный** совместимый regular non-symlink gd.so в системном extension_dir и отдельная явно зафиксированная опция `-d extension=<canonical existing gd.so>` временной обвязки. Сначала подтвердить владельца/путь/хеш модуля; применить тот же профиль к probe и будущему HTTP CGI. Не устанавливать модуль и не подменять обработчик. При отсутствии модуля или PNG/WebP-функций — BLOCKED с конкретным недостающим признаком. В QA74-19 этот вариант не исполнялся и не применялся.

## 4. Принадлежность, ID и очистка

Вход: `<fresh_owned_runtime>/f/qa7419-photo.png`, вне webroot, private parent0700/file0600. PHP upload_tmp_dir `<fresh_owned_runtime>/u`, sys_temp_dir `<fresh_owned_runtime>/t`, owner runtime, mode0700. Все предки от проверенного owned root — реальные canonical каталоги без симлинков; не принимать простую строковую проверку prefix без lstat/realpath родителей.

`DOCUMENT_ROOT/uploads/ads/new` должен заранее существовать внутри собственного runtime; его три компонента проверяются на canonical/no-symlink/owner. Native код создаёт `.stage-<32hex>` mode0755 **внутри закрытого родителя**, обработанный промежуточный WebP, затем конечный `<32hex>.webp`. Штатные права stage не переписываются; граница доступа обеспечивается private ancestors. Native finally + shutdown удаляют только свой stage по dev/ino/canonical identity; полный teardown удаляет весь принадлежащий запуску контур.

Корреляция будущего единственного сценария:

1. Штатный seller32002 (`role=user`, `account_type=private`, active, verified email, contact=chat) загружает одно фото. Ответ upload.id=P, url соответствует нативному WebP; SQL: `id=P,user_id=32002,listing_id=NULL,position=0,rotation=0`. Никаких INSERT фото фикстурой.
2. В собственный native draft включается `photos:[{id:P,rot:0}]`. `draft.id=D` — самостоятельный ID черновика, **D не означает ads.id**.
3. Native publish получает этот draft и создаёт одно объявление, возвращая `publish.id=A`. Именно A должны совпасть с `ads.id`, `photo.listing_id`, `draft.listing_id`, `vs_listing_ext.listing_id` и `vs_dash_ad_src.ad_id`. P — прежнее фото, owner32002, position0, rotation0. Публикация moderation/hidden1, без public timestamp и без одобрения модератором.
4. Старый harness допускает только JSON schema/draft/publish и ожидает2 mutation POST; будущая дельта должна добавить ровно один multipart и ожидать3 (`photo,draft,publish`). Generated WebP разрешается только по совпавшим native response + owned DB row + exact file path/hash, без общего обхода static/script allowlist. Эта дельта здесь не внесена.
5. Сразу после upload: stage residue0, один final WebP и одна строка. После сценария: PNG, multipart copy, upload_tmp, stage/final WebP, sessions/runtime удалены, собственные процессы0, исходники141+8 неизменны. Квитанция должна различать native stage cleanup и полный teardown; фактической runtime cleanup-квитанции сейчас нет, поскольку прогона нет.

Проверки SQL/API/DOM П59 и sus_min не меняются: отсутствующий feature.dash.sus_min при текущем bool-feature даёт0, а не предполагаемый5. ACT-01 не повторяется; GROWTH-01 OPEN. Следующий владелец — интегратор и назначенный автор тестовой обвязки: сначала потребить результат браузерной диагностики, подготовить/сверить указанные temp/media/multipart изменения и получить фактический CGI receipt; только затем отдельным согласованным этапом один полный ADSRC.
