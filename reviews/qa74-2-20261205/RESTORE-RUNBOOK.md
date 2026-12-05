# QA74-2 · воспроизводимый порядок чистого восстановления

Порядок фактически выполнен в [run 47549801147](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47549801147) с результатом **PASS, 6/6**, 5 декабря 2026 года. Scope: exact scenario files, свежие синтетические schemas, подготовленный SQL/media-снимок Доски и два публичных GET. Timeweb не участвует. Итог и ограничения — [QA74-2-REPORT.md](QA74-2-REPORT.md).

Закрытое место итоговой публикации подтверждено повторно: `Garik1974/Garik1974-viksale-timeweb-review`, каталог `reviews/qa74-2-20261205/`. Эта инструкция фиксирует уже выполненный запуск 47549801147; при завершении публикации повторного запуска нет. [Квитанция](runtime/PRIVATE-DESTINATION.json).

## 1. Получить и проверить входы

Источник фактического исполнения — commit `701ddf5fbc4bb546f9a33c113e84cf684f0ad64b`, каталог `uploads/qa742-clean-restore-20261205-001/`. [INPUT-PINS.json](runtime/INPUT-PINS.json) содержит точные размеры, SHA-256 и Git blob каждого из семи файлов. Это три материализованных ZIP QA73, неизменный mail ZIP QA74-1, новый restore ZIP, Windows launcher и pinned bootstrap.

Small bundle хранится в отчёте как `restore/qa742-restore-harness-input.zip`; имя передачи исполнителю — `qa742-restore-input.zip`. Это одинаковые 22 896 байт, SHA `b7d4062bbd5ad215e46a92f6dc4df099efe0bcdebb1d74606a1eeab08cff61f4`. В нём девять файлов: harness, README, manifest и заранее подготовленный snapshot/media.

Не подставлять derived ZIP под старое имя QA72 base input. Не смешивать app roots Native, Доски и Магазина. Mail ZIP — отдельный исходный компонент; в этом профиле callback не подключается.

Использованная исходная инструкция: [QA74 HANDOFF](baseline/qa74-instructions/HANDOFF.md) и [RESTORE-READINESS](baseline/qa74-instructions/RESTORE-READINESS.md), commit `4cb96d75e0dc90d7562f4c029a70a1990abd3584`. Байты подтверждены [instruction pins](baseline/qa74-instructions/INSTRUCTION-SOURCE-PINS.json). Другого нового вложения в контексте не было.

## 2. Создать новый disposable исполнитель

Использовать существующий Sandbox v1 по проверенному протоколу. Каждое новое исполнение получает новый job/task ID и свежую Windows VM. Сохранённый `inbox/qa742-clean-restore-20261205-001.json` — историческая квитанция; его не изменять и не переподавать.

При отдельном будущем повторе обновляются **только launcher task IDs** в `run_qa742_restore.py`, `task_entry.py`, `finalize_submission.py` и новый manifest; затем заново фиксируются launcher hashes. Сам harness, application ZIP, SQL и media остаются указанными exact inputs. Сначала публикуются файлы `uploads/<new-id>/`, последним отдельным commit — новый `inbox/<new-id>.json`. `workers=1`, `timeout_seconds=1800`, `max_retries=0`. Никакого Timeweb task в manifest нет.

Launcher принимает только Windows AMD64 inbox context, сверяет commit и все входы, передаёт дочернему процессу разрешённый набор переменных без workflow/site/browser credentials. Pinned `DisposableWSL` импортирует новый UUID WSL1; не меняет Windows features/defaults и не трогает другие дистрибутивы. Ubuntu 24.04 rootfs загружается с официального адреса, обязательный SHA — `2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934`. Несовпадение SHA останавливает запуск; более новый `/current/` image молча не подставляется.

В fresh WSL создаётся `policy-rc.d`, запрещающий автозапуск сервисов во время provision. Затем официальные apt repositories предоставляют:

```text
ca-certificates openssl
mysql-server-core-8.0 mysql-client-core-8.0
php8.3-cli php8.3-cgi php8.3-mysql php8.3-mbstring php8.3-gd
lighttpd lighttpd-mod-openssl
```

Пакеты не вложены в комплект; фактически разрешившиеся версии — в [RESTORE-VERSIONS.json](evidence/run-47549801147/RESTORE-VERSIONS.json). Будущее изменение версии или SAPI надо записать как другой профиль, а не перенести на него старый PASS автоматически. Стандартный workflow также устанавливает Playwright/cryptography и проверяет Chrome; новый restore harness ими не пользуется. Самостоятельный offline OS replay не обеспечен.

## 3. Материализовать отдельные корни

В owned WSL каталоге `/opt/viksale-qa742-restore/` находятся:

```text
archives/native.zip
archives/board.zip
archives/shop.zip
archives/mail.zip
harness/restore.py
snapshot/board-data.sql
snapshot/SNAPSHOT.json
snapshot/media/...
RESTORE-INPUT-MANIFEST.json
```

Transport-имена проверяются по SHA исходных ZIP. Harness проверяет ZIP paths, отсутствие symlinks и внутренние manifests. Кириллические имена допускаются в закреплённых исходных ZIP; outputs используют фиксированные безопасные имена. В фактическом запуске восстановлены 906 файлов: Native405, Board407, Shop83, Mail11. Native app383, Board app382/DDL15/config2, Shop app47/DDL27 и mail10 manifest pins совпали.

Invocation используется только внутри указанного свежего disposable окружения:

```text
python3 -B /opt/viksale-qa742-restore/harness/restore.py \
  --package-root /opt/viksale-qa742-restore \
  --artifact-dir /opt/viksale-qa742-results \
  --isolation-mode DISPOSABLE_VM_LOOPBACK
```

## 4. Восстановить MySQL и Доску

Создать новый private datadir/socket, стартовать собственный MySQL с `--no-defaults`, bind127.0.0.1, отключёнными event scheduler, binlog, local infile и file exports. После инициализации назначить свежий admin password; значения не выводить. Проверить, что datadir/socket принадлежат собственному временному каталогу. Дождаться `SELECT 1`; его краткие ошибки до готовности сервера не являются retry импорта.

Измерить CLI/CGI PHP и MySQL. Guard требует PHP8.3.x, MySQL8.0.x, нужные11 extensions и GD WebP. Фактически получены CLI8.3.6, CGI8.3.6/cgi-fcgi, MySQL8.0.46-0ubuntu0.24.04.5.

Создать пустую Board schema и одноразовые роли. Выполнить 15 исходных DDL **в порядке таблицы ниже**. Разрешённые adaptations — только identifiers новой schema и principals; колонки, ограничения, SQL views/procedures не меняются. Импорт производится owned admin; публичный reader использует исходные view grants.

Затем импортировать [board-data.sql](restore/input/snapshot/board-data.sql), SHA `0f6a79024e70a50c15e16121c2e30315b8c343793bb3562fd89cb852f33c7a3b`. Это 14 INSERT, подготовленные до job, с непригодными для входа password markers и без reusable sessions. Copy двух WebP в private media store вне DocumentRoot, сверить bytes/SHA по [SNAPSHOT.json](restore/input/snapshot/SNAPSHOT.json). Оригинальный PNG сохраняется как происхождение media; новый runtime encoder не вызывается.

Создать отдельные ephemeral configuration/key/DB bindings только в disposable copy. Mail, registration и feature gates выключены. Добавляемый test database loader отсутствует в исходном app manifest, поэтому продуктовый PHP-код не перезаписывается. Конфигурация и ключи не экспортируются.

## 5. Восстановить магазин отдельно

В другой пустой schema импортировать 27 файлов `ddl_order` существующего Shop manifest — порядок ниже. Сохранить исходные synthetic seeds. Проверить наличие нужных orders/products/stock/security tables и одну подготовленную связь product↔stock. Ожидаемые orders/items/checkouts/reserved units — **0/0/0/0**. Не запускать checkout и не повторять QA73 concurrency matrix.

## 6. Проверить один пример карточка → фото

SQL должен связать listing74201, draft74202, photo74203, moderation74204 и того же owner. Требуются `active`, последняя `approve`, `local_test=false`, правильные source/reviewed hashes, photo position1 и rotation0. По каждой из восьми проверенных связанных таблиц — одна синтетическая запись.

Стартовать loopback HTTPS/Lighttpd с pinned Board dispatcher и PHP CGI. Выполнить ровно:

```text
GET /ad/74201/
GET /ad/74201/photo/74203.webp
```

Требовать HTTP200/200, ссылку на это фото в карточке, MIME `image/webp`, 136 байт и SHA `d9313bbc034c921cac3fc25e09e6f4808a9249c1361be44fd4dab0d122e15ca8`. После чтения сравнить количества связанных строк. Upload/login/publish/moderation HTTP не выполнять.

## 7. Сохранить доказательства и удалить стенд

Сохранить согласованные JSON, исходные SQL, безопасный SQL ledger, исходные media и фактически полученный public WebP. Raw config, keys, passwords, SQL error text, server logs и HTML body не публиковать. В PHP отключены mail/network/shell functions; SMTP listener не запускается. Profile — disposable VM/loopback, не заявленный kernel egress firewall.

Остановить собственные процессы, удалить временные app/data/config/media/input roots; затем Windows launcher должен terminate/unregister только свой UUID WSL и удалить его каталог. **PASS требует обеих cleanup квитанций.** Фактически обе получены.

Сохранённые в Git текстовые артефакты могут иметь LF после publisher normalization. Для точных schema input bytes использовать pinned ZIP, а не подменять их экспортом SQL из Git. В текущем результате 99/116 persistence matches точны; 17 newline-only различий доказаны отдельно. [ALL-ARTIFACT-INTEGRITY](evidence/run-47549801147/ALL-ARTIFACT-INTEGRITY.json).

## Фактически выполненные ручные и автоматические шаги

До запуска координатор выбрал прежние готовые scenario archives, подготовил новый синтетический SQL/media-снимок, закрепил harness и launcher, получил независимые source reviews и сделал два последовательных commits: входы, затем manifest. После старта job **ручных SQL-команд, правок стенда или дозагрузки данных не было**. Все установки пакетов, imports, копирование media, два GET и cleanup выполнила сохранённая обвязка.

PNG построен прежним чистым synthetic generator; готовые source/reviewed WebP созданы заранее Pillow13.0.0/libwebp1.6.0. Их не надо регенерировать для повторного восстановления. Персональные/рабочие записи, платежи, почтовая доставка и Timeweb в подготовке и исполнении не участвовали.

## Исходный SQL: фактический порядок и pins

Каждая строка ниже имеет `PASS` в первичном runtime result. В исходных SHA учтены оригинальные line endings. Значения временных schema/principals и секретов здесь не приводятся.

### Доска — 15 DDL

| № | Исходный файл | SHA-256 |
|---:|---|---|
| 1 | `schema.local.sql` | `3b7684b52cf254142e6fa88dbcdaf92153e5af3ec4fda939e59246f364e9dc77` |
| 2 | `client-security-history.local.sql` | `39a6cf39c3e3fa4564ae2e22905737561abe22d590acdef6b3d207ac0615ad4d` |
| 3 | `release/board_chat_privacy.sql` | `ad0aafa8fa2b9fd17c037392fa66978c09d81d20c3a802f6213c884fcb89ee04` |
| 4 | `release/board_draft_settlements.sql` | `4c17a9fcf3d7e1ce73a4399a34d8a42593dc7ff1588c58aee51c2fb6e890e484` |
| 5 | `placement-location.sql` | `d0e88520ab8ad9ba9a18dad76b707f0f3d78e56cbf4577d07c9bf77f17314a7e` |
| 6 | `release/board_placement_identity.sql` | `457e51e9a3e5e226d7560329cf545636b429d5e115ed2bfecb6313f180233b1c` |
| 7 | `release/board_listing_ext.sql` | `5c06567e4f5e01518827d38face2d4207b75c4334ccd8ad46e8b441e2f5cdd8b` |
| 8 | `placement-quota.sql` | `a65aa36480a5d9967c1d2a5df06b3a1766aa9ec3c29835a4e22906ca52a1afcd` |
| 9 | `release/board_reviewed_photos.sql` | `36565ef0826d4eaa3a663523683797f96be684e1676fcba4a55e7a52698c0ead` |
| 10 | `client-notifications.local.sql` | `e05523aec705ab234eabb926cff47d87ede6e7edda8ad77bc6fcc3a55cf640cd` |
| 11 | `public-grants.local.sql` | `a41959d0cf55bd87369d25b8538b59c3552e01e793d7d1a0e23847504cf76f99` |
| 12 | `public-ad-settlements.local.sql` | `adf51add6996a51e8c2aee997889efc386ee88510314ffe21c9c5a662fa62f90` |
| 13 | `public-local-test-photo-view.local.sql` | `bbdbb247c7c0c329e5f498f567afde44520337161a99fb592c5a79b15d27cd7b` |
| 14 | `public-approved-photos.local.sql` | `3293d3db4e943701b1c16a1a561fb153f41c760c03d10f88d58a9dcc4efabc51` |
| 15 | `placement-new-seller.local.sql` | `7070d367f4817d56c6c8d1c182961ce37d4978a9e296120917c0c381b0f75897` |

### Магазин — 27 DDL/seed файлов

| № | Исходный файл | SHA-256 |
|---:|---|---|
| 1 | `ddl/qa33/biz_install.sql` | `3ecb76358e6727acbaa19d45b698c6d792c19cea362a3e744cdb9b59735a144a` |
| 2 | `ddl/qa33/shop_install.sql` | `f95cd731b4ae481f79ad229260f374aed3cc14fa93c425819486be534924f23d` |
| 3 | `ddl/qa33/shop_brand_install.sql` | `3d63ece79c5a973c6230913af7681beac038e42354c356216a251340fdeef8fb` |
| 4 | `ddl/qa33/core-dependencies.sql` | `6af895da8c0a21af77aaeb5f9b8b0160e90ee1515f0847a3de05a64679221e02` |
| 5 | `ddl/qa33/note.sql` | `8aecac5130fad18c664f32143b976f6de058140f433db60b984def295cb87311` |
| 6 | `ddl/qa33/case.sql` | `20b21aca08e99fcc9d00a0f72053af7a542b00c28a2ef7ab5a1c17bf3f2245f7` |
| 7 | `ddl/qa33/complaints-structure.sql` | `921d1f47d0e51e56086b88c544d17ebab45a4d1db3d4c9d01d6af28bf3022399` |
| 8 | `ddl/qa33/local-synthetic-seed.sql` | `65fa83e0b81c970e32dbd6b713b33120cdf56bc69d33ee9a5cf240d0a805c768` |
| 9 | `ddl/qa63-users.sql` | `e0b7db5a86c8bcf24877588f3fc27be495afbda21ff92b5bec541e9fdfe85035` |
| 10 | `ddl/qa58/admins.sql` | `2b8a5e936b7368974a9625f875707ee0bd9d65ff3bfb4c53939e44c54fc8a577` |
| 11 | `ddl/qa58/vs_admin_roles.sql` | `9b0212e6726bc9c71c5db3adcf959b4bf292c35564b0eca1746d3a7e3801df90` |
| 12 | `ddl/qa58/vs_dash_devices.sql` | `e8eff0cdb9171b4a8d7d9a6e605e8570bf27b4257eab8bfb95251717d088d5b6` |
| 13 | `ddl/qa58/vs_dash_log.sql` | `6b7eb05b0a8c04303973dfca242212a8ec04e6bcf541bf5591667bf1b84b6d0a` |
| 14 | `ddl/qa58/vs_dash_login_codes.sql` | `14d6c99ccc37062223ac9b9ccb4953cacd379e9984769df87f1590cd102e021c` |
| 15 | `ddl/qa58/vs_dash_login_fail.sql` | `7d986bb6d96459390363398d63c1ca270862bbddbab3f37565cff4fc2851258d` |
| 16 | `ddl/qa58/vs_dash_owner_audit.sql` | `430951bcf003fe84d6e1a6a91e34cad68ebf5248b4a8edad794b64a944fa6914` |
| 17 | `ddl/qa58/vs_dash_settings.sql` | `206a9bf63b66e2d04d2ffde9d11e212afdd54e935b0fd5b10bb19b87ab190663` |
| 18 | `ddl/qa58/vs_dash_staff.sql` | `7313683361ff1002ce91cbfdcc7f851a469bfdcdfa5e2eac2b032eccbec5b17d` |
| 19 | `ddl/qa58/vs_sec_ack.sql` | `1666b74730284dc53a2f227b3e88151e617ea26e7aa1d356539e9fba69a6cd56` |
| 20 | `ddl/qa58/vs_sec_events.sql` | `68acc7663f25e1c5e09f9ee9c4051f214d2a64cb41e887befc0cac2b4fd178d5` |
| 21 | `ddl/qa58/vs_sec_geo.sql` | `3fb9dcfce3b981c025fe79a461170c09cc165ef0d24352532e24c6c73edd3180` |
| 22 | `ddl/qa58/vs_sec_links.sql` | `01582d14826934a93acc223824c358223b4dc610981ee92f078fa0860dc2028d` |
| 23 | `ddl/qa58/vs_sec_owner_reset.sql` | `1eaf7730471fd9daab9784ca74f384634a3932f9e4c02f3e85e54583eca46afe` |
| 24 | `ddl/qa58/vs_sec_passes.sql` | `46613a140211dc1e849d2646f0fecc25dcedd36d341c16a76999386ec0d615db` |
| 25 | `ddl/qa58/vs_sec_pwver.sql` | `44326f848b4692d3bdc69de368552778bb31dbe3a386b28dae0a1f76bf7a65f7` |
| 26 | `ddl/qa58/vs_sec_sessions.sql` | `693a0aa89a01e81b4887051c45042f33170ade85ff8ae8512a0211ae56c078aa` |
| 27 | `ddl/qa72-synthetic.sql` | `fff309c1dd7099686201c07232222369ef26db3b0053f30edb0cb11c63ff91a2` |

Полный порядок безопасных SQL-вызовов, числа attempted/succeeded и отметки редактирования — [RESTORE-SQL-LEDGER.json](evidence/run-47549801147/RESTORE-SQL-LEDGER.json). Фактические исходные и преобразованные артефакты — каталог `evidence/run-47549801147/RESTORE-SQL/`. Native PHP SELECT/SET SESSION не перехватывались и остаются закреплены исходными PHP files.
