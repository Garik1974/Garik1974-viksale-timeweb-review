# QA73 · Доска: точные исходные определения и совместимость

## Результат

**Ветка Доска: PASS в изолированной среде.** Все 11 исходных определений найдены и сверены с неизменённым PHP QA72; 15 SQL-файлов вместе с зависимостями успешно применены. В запуске 003 полностью пройден штатный путь «фото → объявление → модерация → публичная карточка» для `ad_id=1`, `draft_id=1`, `photo_id=1`. Схема Timeweb, фактические права его пользователей и установленная там версия PHP этим исследованием не подтверждаются.

Исходники найдены в авторизованном source-only артефакте `BOARD_SQL_SOURCE.json` задания `d9206ffad84c44dda81f611d99afa484`, зафиксированном commit `f6371e3c8669c0254ce4200ade1bafca4822c1f3`. В нём явно стоит `executed: false`. Все 74 вложенных файла совпадают с собственными размером и SHA256; parent/root проверил это независимо. Исходный artifact имеет 322207 байт и SHA256 `a89f4faf563c591b153dfcbacd94489d51bf99b238b8a0b9a998c8533696ebd1`.

[Точный исходный набор](https://github.com/Garik1974/chatgpt-cloud-agent/blob/f6371e3c8669c0254ce4200ade1bafca4822c1f3/artifacts/d9206ffad84c44dda81f611d99afa484/BOARD_SQL_SOURCE.json) · [Отчёт QA72](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7d988dd1ee0fe626c6937d6f7c504486d5a09112/reviews/qa72-main32-20261205/candidate/QA72-CANDIDATE-REPORT.md).

## Фактический результат 003

[Actions 47535676570](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47535676570), source commit `f7f2fb0ded61477d814a69a7f8c9c497da832e58`, immutable result commit `c7304059fae4776388eec947c445fc0ed2b8cd4b`. Первичные доказательства: [native HTTP и SQL](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c7304059fae4776388eec947c445fc0ed2b8cd4b/persistent-results/47535676570/tasks/qa73-board-20261205-003/artifacts/qa73-board.json), [изолированная среда и очистка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c7304059fae4776388eec947c445fc0ed2b8cd4b/persistent-results/47535676570/tasks/qa73-board-20261205-003/artifacts/qa73-board-windows.json), [происхождение входных файлов](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c7304059fae4776388eec947c445fc0ed2b8cd4b/persistent-results/47535676570/tasks/qa73-board-20261205-003/artifacts/QA73-BOARD-SOURCE-PROVENANCE.json), [manifest сохранения](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c7304059fae4776388eec947c445fc0ed2b8cd4b/persistent-results/47535676570/PERSISTENCE_MANIFEST.json).

Native результат — `PASS_NATIVE_HTTP_AND_SQL`, Windows wrapper — `PASS`, оба в фазе `FINISHED`. Измеренная среда: одноразовая WSL1, Ubuntu 24.04, PHP **8.3.6 CGI**, MySQL **8.0.46-0ubuntu0.24.04.5**, lighttpd **1.4.74**, loopback TLS с проверкой сертификата. Поддержка GD/WebP подтверждена реальной загрузкой и отдачей фото. Приложение работало со свежим datadir и собственной случайной схемой. Фактическая версия PHP Timeweb не сравнивалась.

| Шаг | Штатный путь | Ожидание / факт |
|---|---|---|
| Получение scope | `GET /account/api/addad/scope-v3` | 200 / 200 |
| Черновик | `POST /account/api/addad/create-v3` | 200 / 200 |
| Загрузка фото | `POST /account/api/addad/photo-upload-v1` | 200 / 200 |
| Фото автора | `GET /account/api/addad/photo-preview-v1?draft_id=1&photo_id=1` | 200 / 200 |
| Подача объявления | `POST /account/api/addad/publish` | 200 / 200 |
| Карточка до модерации | `GET /ad/1/` | 404 / 404 |
| Фото до модерации | `GET /ad/1/photo/1.webp` | 404 / 404 |
| Форма модерации | `GET /admin2/review.php?id=1` | 200 / 200 |
| Фото модератора | `GET /admin2/review.php?id=1&photo=1` | 200 / 200 |
| Штатное одобрение | `POST /admin2/review.php?id=1` | 303 / 303 |
| Публичная карточка | `GET /ad/1/` | 200 / 200 |
| Публичное фото | `GET /ad/1/photo/1.webp` | 200 / 200 |

Финальная проверка SQL установила `same_id=true`, статус `active`, ровно одну строку в каждом звене: объявление, черновик, фото, модерация и `review_photos`. Одна квота имеет `status=used`, `source=free`; `local_test=false`. SHA256 публично полученного WebP совпал с привязанным к одобрению файлом: `e924a2926b8b0201b5e899776bac66663f4bae08bbf93c02c0480b0e200e0f16`. Это обычное одобрение объявления, с сохранённой проверкой связанных профилей и исходными public views.

Все 15 `original_sha256` в фактическом отчёте дополнительно совпали с замороженными SQL-входами 003. Исходный PHP не менялся; сессии автора и модератора созданы синтетически, поэтому native login в этой ветке не повторялся. `timeweb_requests=0`, `production_data_read=false`, `external_mail_sent=false`, `closed_mail_accepted=0`, `real_payments=false`. Приватные процессы и дерево удалены (`cleanup_ok=true`), WSL удалена (`wsl_cleanup_ok=true`).

Git blob каждого полученного JSON проверен по байтам. Для summary и трёх artifact JSON восстановление LF→CRLF точно совпало с размером и SHA256 manifest: публикация нормализовала окончания строк. Например, native результат опубликован как 10636 байт, SHA256 `0548cfa9a345e078f3f2d6e4d3b7ca5ce0eff0eae33c0b2dd741ccfc756a45d2`; его исходные Windows-байты — 10933, SHA256 `7e0bec19fb854f2ab37db24a7a1ec4e1c1c1c870dc6780635146ae92fb4cb418`. Проверка и итог приёмки сохранены в `evidence/run-47535676570/RESULT-INTEGRITY.json` и `ACCEPTANCE.json`.

## Все 11 объектов

Для каждой строки источник — зафиксированный артефакт выше, путь — точный вложенный member. Полные SHA256, пути и SHA256 потребляющего PHP приведены в `QA73-BOARD-SOURCE-MAPPING.json`.

| Объект | Исходный member в install/ | SHA256 member | Статус |
|---|---|---|---|
| `vs_ad_review_photos` | `release/board_reviewed_photos.sql` | `36565ef0826d4eaa3a663523683797f96be684e1676fcba4a55e7a52698c0ead` | PASS |
| `vs_device` | `release/board_placement_identity.sql` | `457e51e9a3e5e226d7560329cf545636b429d5e115ed2bfecb6313f180233b1c` | PASS |
| `vs_device_users` | `release/board_placement_identity.sql` | `457e51e9a3e5e226d7560329cf545636b429d5e115ed2bfecb6313f180233b1c` | PASS |
| `vs_listing_ext` | `release/board_listing_ext.sql` | `5c06567e4f5e01518827d38face2d4207b75c4334ccd8ad46e8b441e2f5cdd8b` | PASS |
| `vs_notifications` | `client-notifications.local.sql` | `e05523aec705ab234eabb926cff47d87ede6e7edda8ad77bc6fcc3a55cf640cd` | PASS |
| `vs_placement_quota` | `placement-quota.sql` | `a65aa36480a5d9967c1d2a5df06b3a1766aa9ec3c29835a4e22906ca52a1afcd` | PASS |
| `vs_public_ad_settlements` | `public-ad-settlements.local.sql` | `adf51add6996a51e8c2aee997889efc386ee88510314ffe21c9c5a662fa62f90` | PASS |
| `vs_public_ads` | `public-grants.local.sql` | `a41959d0cf55bd87369d25b8538b59c3552e01e793d7d1a0e23847504cf76f99` | PASS |
| `vs_public_bound_photos` | `public-approved-photos.local.sql` | `3293d3db4e943701b1c16a1a561fb153f41c760c03d10f88d58a9dcc4efabc51` | PASS |
| `vs_public_categories` | `public-grants.local.sql` | `a41959d0cf55bd87369d25b8538b59c3552e01e793d7d1a0e23847504cf76f99` | PASS |
| `vs_settings` | `release/board_placement_identity.sql` | `457e51e9a3e5e226d7560329cf545636b429d5e115ed2bfecb6313f180233b1c` | PASS |

Дополнительное подтверждение происхождения: шесть исходных таблиц (`vs_device`, `vs_device_users`, `vs_listing_ext`, `vs_notifications`, `vs_placement_quota`, `vs_settings`) также найдены в оригинальном архиве ТЗ v7 в COPY-VikSale на commit `00d76fdd0c078e675ad673cdfffe02339e819c48`. Архив имеет SHA256 `08ae3f57383fac4812ebdb167af3748ef1b5cbee12ea6e44363f577e6c7c3298`, вложенный исходный документ — `7f2c8320f93ab5e8cb0b612f4433090d60df93be08d3b6fee0c654470260d76a`. Все шесть определений совпали с native source после удаления только комментариев, пробелов и служебного IF NOT EXISTS; точные блоки и ссылки включены в JSON. Остальные пять объектов получены из исходного native установочного набора, без восстановления по догадкам.

## Что проверено против конкретного PHP

Применяется приложение из QA72-005, архив `qa72-native-candidate-input.zip` SHA256 `68f2c64ff6504631c62a8a4531081d6654a66fe1cbe7f12236be1a8fe6c4d39e`. PHP приложения не изменён. Два недостающих файла данных формы взяты из уже авторизованного QA65 source input, а их SHA256 совпадают с `config/source-pins.json`: `addad_schemas.json` — `04c5a8650ff1a1c2ac89457d03bd9169a8bc2d86ce08399ac46af9708fa40914`, `addad_hints.json` — `aa02b406182107632618c622e4016c16b9f52068ab1d0f5a29874ec9164e214d`. Это кодовые данные формы, без строк рабочей БД.

- **vs_ad_review_photos**: Нативный INSERT передаёт все исходные поля: объявление, решение модерации, фото, черновик, владельца, позицию, поворот и два SHA256. Диапазон позиции 1–10 и повороты 0/90/180/270 соответствуют CHECK; уникальность позиции и файла привязывает доказательство к решению.
- **vs_device**: Запись UUID устройства, SHA256 браузера, IP в VARBINARY(16) и времён совпадает с PlacementDevice; RelatedProfiles использует те же имена при обходе связей.
- **vs_device_users**: Составной PRIMARY KEY(device_id,user_id) соответствует идемпотентной записи связей и последующему обходу профилей. BIGINT UNSIGNED принимает ID пользователя; входные ID PHP ограничены signed INT.
- **vs_listing_ext**: Подача записывает собственника, категорийный limit_key/item_kind, группы goods и placement_source. Модерация сверяет те же значения для free и меняет first_published_at; поля, enum и defaults исходного определения подходят.
- **vs_notifications**: Нативная модерация вставляет user_id/type/title/body/link/dedup_key/created_at; исходное определение содержит их и уникальный dedup_key. Значение email_sent по умолчанию 0 само по себе не подтверждает почтовый транспорт.
- **vs_placement_quota**: В исходных enum имеются источник free и переход reserved → used. listing_id/user_id, limit_key/item_kind, published_at и counts_until совпадают с транзакцией обычной модерации и запросами скользящего окна.
- **vs_public_ad_settlements**: Поля ad_id,id,name,type_short,region_name,district_id,district_name точно соответствуют публичной проекции PHP. Условие исходного view показывает географию только активных, неистёкших, не chat-private объявлений. Тестовое объявление chat-private; его география публично не раскрывается.
- **vs_public_ads**: Присутствуют все поля, читаемые PublicAdProvider и связанными карточками. Исходный фильтр active/unexpired скрывает pending; CASE скрывает город и имя продавца для chat-only объявлений.
- **vs_public_bound_photos**: Поля ad_id/photo_id/file/file_sha256/position/rotation совпадают с PublishedListingPhotos. Ветка approved связывает владельца, черновик, SHA исходного фото, актуальное решение модерации и JSON выбора фото. Учебная ветка UNION сохранена дословно; сценарий отдельно требует local_test=false.
- **vs_public_categories**: Поля id,parent_id,title,slug,icon_svg,path,sort_order соответствуют публичным соединениям категорий. Фильтр is_active=1 сохранён.
- **vs_settings**: JSON v с ключом VARCHAR190 подходит для launch-настроек и числовой политики нового продавца. Исходный placement-new-seller.local.sql задаёт JSON числа 3 и 7; fixture config включает обычный бесплатный режим.

## Замыкание зависимостей

Самих 11 определений недостаточно для их установки и нативного пути. В пакет вошли исходные `schema.local.sql` и `client-security-history.local.sql`, затем исходные зависимости: `board_chat_privacy.sql` для `ads.chat_only_private`, `placement-location.sql` для `ads.settlement_id`, `board_draft_settlements.sql` для `geo_areas`, `geo_settlements`, `vs_city_suggest_cfg`; исходная процедура `vs_placement_moderation_peers` и её закрытый definer из `placement-new-seller.local.sql`. Процедура нужна при одобрении объявления нового продавца; её замену заглушкой не делали.

`vs_public_bound_photos` требует `vs_local_active_photos`. Этот source view отдельно получен byte-exact через GitHub blob `c4f238e71b1d0400d2960459b1b94f1403ed609e`: 1391 байт, SHA256 `bbdbb247c7c0c329e5f498f567afde44520337161a99fb592c5a79b15d27cd7b`. [Исходный view](https://github.com/Garik1974/chatgpt-cloud-agent/blob/f6371e3c8669c0254ce4200ade1bafca4822c1f3/artifacts/c3619dca63ca44c7997fc2a7ce041f55/public-local-test-photo-view.local.sql). Он сохранён без изменения условия `local_test`; тест создаёт обычное объявление, и итоговый SQL отдельно требует `local_test=false`.

Географический источник дополнительно сверён с COPY-VikSale `00d76fdd0c078e675ad673cdfffe02339e819c48`: `settlements_install.sql` SHA256 `0210509146ad50d4ed5287721bbe51123ea5f9a1f5d647f12c93dc355f454f4f` совпадает с находкой QA72. В пакет применяется более узкий, точный исходный `board_draft_settlements.sql`, поэтому импорт географии, reindex и загрузка любых справочных/рабочих строк не требуются.

Синтаксис JSON_TABLE, REGEXP_LIKE, проверочные ограничения и блокировки FOR SHARE привязан к MySQL 8.0. Для PHP нужны PDO MySQL, mbstring, fileinfo и GD/WebP. Запуск 003 подтвердил работу с PHP 8.3.6/MySQL 8.0.46/GD в новой среде; совместимость с фактическим PHP Timeweb нельзя выводить из такого прогона.

## Изолированные данные и сценарий

Успешный замороженный пакет — `qa73-input-003/`: только pinned source bytes, точные DDL, тестовые данные и обвязка. Предшествующие пакеты 001 и 002 сохранены отдельно. Новая база получает случайное имя `qa72board_<12 hex>`, отдельный datadir и socket внутри `/tmp/qa63-native-*`; предварительная проверка требует loopback, частный datadir, фактическую версию MySQL 8.0 и порт собственной копии. В оригинальном SQL заменяются только имя исходной схемы и имена application/locked-definer principals. Для каждого выполненного файла сохраняются исходный и адаптированный SHA256.

Фикстуры — один synthetic автор, один synthetic модератор, три узла категории по исходному каталогу «Для дома и дачи → Растения → Комнатные растения», два synthetic географических узла и один synthetic населённый пункт. Фото генерируется самим тестом как PNG 64×64. Сессии создаются только в изолированном приватном каталоге в штатном формате; вход с письмом здесь не повторяется. Почта выключена, сетевые/почтовые PHP функции отключены.

Последовательность native routes: scope → создание черновика → upload фото → просмотр автором → подача → проверка 404 у публичной карточки и фото → открытие формы модерации → просмотр фото модератором → штатный POST approve → карточка и фото 200. Финальный SQL связывает один `ad_id` с одним `draft_id`, одним `photo_id`, одной записью модерации и одной записью reviewed-photo; SHA256 публично полученного WebP должен совпасть с SHA256 записи review. Дополнительно требуется одна квота со статусом `used`, источником `free`, обычное `local_test=false`.

Обвязка QA72 уточнена под прочитанный native контракт: `location` передаётся на верхнем уровне запроса create-v3, в generated config записывается реально измеренный `database.server_version`, для фото добавлен GD. Проверки приложения и его код от этого не изменены. Прежние QA72 preflight, вход до /account/, девять CSS/JS, внешний вид и откат переиспользуются.

**Ограничение проверки прав:** synthetic client/placement/staff/security_writer имеют DML в своей свежей базе; public получает точные source grants на views. Это тест работы кода и DDL, а не утверждение о фактических правах Timeweb.

## Фактический запуск 001 и точная причина остановки

[Actions 47534116999](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47534116999), входной commit `167d9507546fb5fd6cecadfc08d9dc6d50dce39b`, immutable result commit `cdc03717b222f799646a3db80e21e36c239e05b0`. [Первичный результат Board](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/cdc03717b222f799646a3db80e21e36c239e05b0/persistent-results/47534116999/tasks/qa73-board-20261205-001/artifacts/qa73-board.json).

**BLOCKED до HTTP, `DDL_SCHEMA_ESCAPE`.** Семь исходных DDL успешно применены к новой базе; проверка следующего `placement-quota.sql` ошибочно приняла исходную колонку `source ENUM(...) NOT NULL,` за служебную mysql-команду `SOURCE`. Поэтому native HTTP-сценарий ещё не стартовал; это отказ обвязки, а не доказанный дефект SQL или PHP. Запись `last_child_failure = mysql 2002` осталась от раннего ожидания запуска MySQL; после неё прошли семь DDL. Она не является причиной итоговой остановки.

Private datadir, процессы, сессии и WSL удалены: оба уровня очистки `true`. Первичные JSON получены через GitHub base64; их Git blob SHA совпадают. Publisher заменяет CRLF на LF: обратное восстановление LF→CRLF для summary и трёх artifact JSON точно совпало с размером и SHA256 PERSISTENCE_MANIFEST. Это зафиксировано в `evidence/run-47534116999/RESULT-INTEGRITY.json`; причина — в `DIAGNOSIS.json`.

Повтор 002 подготовлен в отдельной копии. В `fixture_setup.py` распознавание SOURCE отличает SQL-колонку `source ENUM(`, сохраняя запреты на остальные SOURCE-команды, USE, клиентские команды и DROP DATABASE; текущая фаза ставится до guard. В `run.py` успешный дочерний вызов очищает устаревшую диагностику. Исходные SQL, приложение и runtime не менялись. Узкая проверка приняла все 15 исходных SQL, отклонила шесть примеров запрещённых команд и разобрала три Python-файла без ошибок. Diff и протокол: `QA73-BOARD-002-HARNESS.diff`, `QA73-BOARD-002-GUARD-CHECK.json`.

## Фактический запуск 002 и полнота синтетических записей

[Actions 47534823353](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47534823353), входной commit `25a75e522a6e1a23566c1dd6b60af7977703d95c`, result commit `fba59638f0172abe551bea40e4e527f3b26480ba`. [Первичный результат Board](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/fba59638f0172abe551bea40e4e527f3b26480ba/persistent-results/47534823353/tasks/qa73-board-20261205-002/artifacts/qa73-board.json).

**Применение исходного SQL: PASS — 15/15, включая все 11 ранее недостающих объектов, public views и процедуру связанных профилей.** Затем результат остановился до HTTP на `SYNTHETIC_FIXTURES`, MySQL `1364 / HY000`, `PRIVATE_CHILD_NONZERO`. Сверка INSERT со всеми восемью seed-таблицами установила единственный пропуск: исходная QA72 fixture не передавала `users.username`, хотя точная схема требует `VARCHAR(60) NOT NULL` без DEFAULT. В первичке зафиксирован код 1364; имя колонки установлено отдельной проверкой исходной схемы и fixture INSERT, а не процитировано из первичного error message.

В отдельном повторе 003 добавлено только искусственное `username='qa73_moderator'`. NOT NULL, defaults, исходный SQL и приложение не менялись. Все восемь CREATE и ALTER независимо проверены вторым агентом; третий агент проверил контракты create/upload/publish, owner/staff сессий и формы approve. Дополнительных пропусков не найдено. Добавлены точные стадии фикстур и безопасная диагностика MySQL1364: только имя колонки из ограниченного ASCII-выражения, без исходного SQL или stderr.

Оба уровня очистки 002 — PASS. Git blob и восстановление CRLF для четырёх первичных JSON снова совпали с manifest. Доказательства: `evidence/run-47534823353/RESULT-INTEGRITY.json`, `DIAGNOSIS.json`, `QA73-BOARD-003-FIXTURE-CHECK.json`, `QA73-BOARD-003-HARNESS.diff`.

Третий запуск: [Actions 47535676570](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47535676570), source commit `f7f2fb0ded61477d814a69a7f8c9c497da832e58`, архив 1325553 байт, SHA256 `164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48`.

## Ближайший шаг

Изолированная проверка Доски завершена — дополнительных прогонов для этого сценария не требуется. Ближайший шаг для переноса результата на целевую площадку: штатным чтением подтвердить тестовые привязки Timeweb, фактические версии PHP/MySQL и права веб-PHP, фоновых задач, а также закрытый почтовый приёмник без внешней пересылки. Пока эти факты не подтверждены, установки, записи и отправки писем на Timeweb не выполняются. Эта зависимость отражается отдельно от PASS изолированного пути Доски.

Ни одного обращения к рабочей БД, выгрузки её строк, установки или записи на Timeweb, письма наружу либо переключения домена в этой ветке не было.
