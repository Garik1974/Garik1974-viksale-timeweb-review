# QA74-21 · независимая статическая сверка фото ADSRC-01

**Статический контракт — PASS. Полный ADSRC-01 — OPEN, не запускался.**

Время сверки: **06.12.2026 11:24:52 МСК** (08:24:52 UTC). Среда: обычный Chat, чтение закрытого GitHub и анализ текста/хешей в памяти. Локальная песочница, очередь DeepSeek, публичный репозиторий, SQL, CGI, браузер, продукт и Timeweb не использовались. Проверки синтаксиса исполняемыми Python/PHP/JS средствами не запускались.

Опора — [QA74-20@529fb291](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/QA7420-RESULT.md). Кандидат **869d56919c50f5c4c6a6ab443ed977cff8d6d767**, исходники COPY **00d76fdd0c078e675ad673cdfffe02339e819c48**. Приняты CGI **47625804628** и browser **47621420411**, без повторения. Восемь оригиналов дополнительно прочитаны из закрытого неизменного снимка интегратора **f2abefdc699747a91da7db33d3359691cbfae042**, prefix `reviews/qa74-21-20261206/package/baseline/sources/`.

## Принятые входы

**34/34** файла проверены по фактическим байтам и Git blob; все восемь файлов дельты QA20 и восемь исходных runtime-файлов совпали также с закреплёнными SHA256/размерами. Семь SQL-файлов соответствуют закреплённому контракту. Полная опись находится в `INPUT-PINS.json`.

CGI gate **ab553aa2d07b76fec112ec381d80fd6dfacd5d44fa0a48e322d573829944d31d**, primary **e006217acdcc34afb97b3c4881354134648e6a59fd80a514a327677ff659533b** приняты из [закрытой копии primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/integration/primary/CGI-CAPABILITY.json). Этот PASS подтверждает возможности и профиль CGI, а не публикацию и не настоящий multipart HTTP upload.

Исторический CREATE фото и изменения миграции приняты по закреплённым QA19/QA20 квитанциям в закрытом репозитории. Их исходные тела из другого репозитория в QA21 не запрашивались. Свежо прочитанные native Form/Publish/dispatcher подтверждают текущие чтения, INSERT и условную привязку фото.

## 1. Схема фото

Только новая одноразовая синтетическая БД, без исполнения полной продуктовой миграции.

| Поле | Тип | NULL / DEFAULT |
|---|---|---|
| id | BIGINT UNSIGNED | NOT NULL AUTO_INCREMENT |
| user_id | BIGINT UNSIGNED | NOT NULL |
| file | VARCHAR(64) | NOT NULL |
| listing_id | BIGINT UNSIGNED | NULL |
| created_at | DATETIME | NOT NULL; явного DEFAULT нет, native передаёт gmdate UTC |
| position | SMALLINT UNSIGNED | NOT NULL DEFAULT 0 |
| rotation | SMALLINT UNSIGNED | NOT NULL DEFAULT 0 |

Индексы: PRIMARY(id), idx_user(user_id,listing_id), idx_orphan(listing_id,created_at), idx_listing_position(listing_id,position,id). Только PRIMARY уникален. InnoDB / utf8mb4_unicode_ci; новых FK, CHECK и уникальности file нет.

[DDL дельты](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/adsrc/overlay/schema/06-native-photo-table.sql) и schema runtime проверяют полный порядок и типы колонок, nullable/default/extra, индексы/unique/order/prefix/type/visibility, engine/collation и отсутствие непредусмотренных ограничений. Исторический ads CREATE не объявляется полной актуальной рабочей схемой.

## 2. PNG, multipart и пределы

PNG — вымышленный одноцветный 32×32 RGB8, **99 байт**, SHA256 `9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f`. Только IHDR/IDAT/IEND; сигнатура, размеры, CRC и байты проверены в памяти.

Multipart — **263 байта**, одна часть `photo`, filename `qa7419-photo.png`, MIME image/png, boundary `----qa7419-photo-00000001`; SHA256 `2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87`. Включённый PNG совпадает побайтно.

| Уровень | Сохранённое условие |
|---|---|
| CGI из принятого primary | upload_max_filesize=2MiB, post_max_size=8MiB, max_file_uploads=20 |
| Gateway | тело целиком ≤65536B |
| Native vslImage | файл ≤10MiB; сторона ≤6000; площадь ≤24000000; UPLOAD_ERR_OK и is_uploaded_file обязательны |
| Native fallback | longest side≤1600, WebP quality82; новые pipeline-файлы не добавляются |
| Native rate/ownership | addad_photo60/час и fallback photo60/час; до upload менее100 непривязанных фото |
| Публикация | штатный max_photos, для принятого бесплатного состава10; без тарифного override |

Все пределы выше выбранного малого входа. Верхние границы не испытывались и не повышались. Число76B и SHA WebP из capability-квитанции не навязываются будущему native upload: будущая проверка требует валидный WebP32×32, безопасный размер и неизменность его собственного хеша после upload, publish и окончания.

## 3. Роли, штатные защиты и нулевая база

Seller32002: role=user, account_type=private, active/is_active, подтверждённые email/phone, contact=chat. Staff32003: active moderator, штатный пароль и собственный OTP, отдельный профиль. setup_mode=0, sec_dev_code=0, sec_sms=off сохранены. Действующие настройки и роли не переписываются.

Все три мутации проходят native vslUid/vsfUser, точный HTTPS Origin==Host и CSRF текущей вошедшей страницы. В пакете нет подготовленных session/CSRF/cookie. Native upload читает `$_FILES['photo']`; фото не подставляется SQL.

До первой мутации должны быть нули в ads, vs_addad_drafts, vs_listing_ext, vs_dash_ad_src, vs_addad_photos, publication-consents и сегодняшних source rows; media-directory пуст. Lookup-данные только вымышленные: категория741302 под741301, город741502/страна741501. Источник согласия — закреплённая исходная редакция publication-consent2026-10-10 по хешу, её текст в отчёт не копируется. feature.dash.enabled=true, строки feature.dash.sus_min нет; текущий bool feature возвращает false, приведённое значение **0**, а не5. Исторический default5 функции не подставляется. Cache-таблицы нет; штатный catch/compute fallback сохранён.

## 4. Однозначная связь идентификаторов

**P = upload.id; D = draft.id; A = publish.id.** Это разные сущности, но их числовые значения могут совпасть. Проверку D!=A добавлять нельзя.

| Шаг | Строгое ожидаемое состояние |
|---|---|
| Один photo POST | P, owner32002, listing_id=NULL, position=0, rotation=0; одна photo row и один native WebP. Остальные события0 |
| Один draft POST | D, owner32002, kind=draft, listing_id=NULL; photos=[{id:P,rot:0}], один draft. Источник и publication consent ещё0 |
| Один publish POST | payload draft_id=D; ответ id=A, moderation, edited=false, отсутствует duplicate, /account/ads/, term_starts=after_approval, consent_version2026-10-10 |
| SQL после commit | ads.id=source.ad_id=photo.listing_id=draft.listing_id=ext.listing_id=A; draft.id=D; photo.id=P; owner32002 |
| Состояние объявления | hidden1; published_at/expires_at/first_published_at=NULL; ext own/standard/free; location area/none, без координат |
| Счётчики | ads/draft/ext/source/publication-consent/photo ровно1; net_h8B; UTC created_at внутри окна native запроса; тот же день МСК |

[Native publish](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/f2abefdc699747a91da7db33d3359691cbfae042/reviews/qa74-21-20261206/package/baseline/sources/lib/listings/VsListingPublish.php) проверяет owner и обновляет photo только через id+user_id+listing_id IS NULL; rowCount должен быть1. [Dispatcher](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/f2abefdc699747a91da7db33d3359691cbfae042/reviews/qa74-21-20261206/package/baseline/sources/api/v7/lk-addad.php) после commit вызывает существующий vsdAdSource(published.id,uid), только для нового/неотредактированного объявления и включённого dash. Новый обработчик не требуется.

Ledger разрешает ровно **photo → draft → publish**, по одному POST и без retry. Call-chain/HTTP-trace должны подтвердить именно эти3 мутации. Полная форма публикации и одобрение модератором этим сценарием не проверяются.

## 5. SQL/API/DOM П59

После публикации входит отдельный moderator и выполняет один штатный клик «Сегодня». Ровно один native GET `/admin2/api/dash?action=today`; до выбранного клика Today-запросов нет.

SQL даёт одну user-group32002/n1 и одну network-group/n1/accounts1/net_h8B. API должен вернуть data_status.suspicious=ok и точное равенство:

- sus_uid = [{kind:"uid",uid:32002,n:1,name:"Покупатель Т."}].
- sus_ip = [{kind:"net",net:"<первые4lowercasehex из SQL>…",n:1,accounts:1}].

DOM `/admin2/`, role=moderator: карточка «Много объявлений с одной сети или одного аккаунта», две строки «один аккаунт»/«одна сеть», обе «1 объявл.», подписи «ID 32002 · Покупатель Т.» и «Сеть <prefix>… · аккаунтов: 1». Машинные точные строки зафиксированы в JSON.

Строгие _groups/_today/_safe_api_groups/_capture_one и capture-readiness сохранены. Снимки только source-card before/after, label/value/caption/rect, геометрический допуск0.25CSSpx; при расхождении — безопасный конкретный mismatch, а не принятие другого значения. Full IP/HMAC/секреты не выгружаются.

**Граница доказательства:** ads_today и ads_moder лишь записываются выбранным probe, но не являются его assert-критерием; остальные метрики не принимаются автоматически. Отдельный HTTP GET WebP и визуальный preview не входят в этот сценарий. WebP decode не заявляется.

## 6. Пути и очистка

Фикстуры копируются в собственный private f, upload_tmp в u, sys_temp в t; private-каталоги0700, входы0600, реальные canonical ancestors без симлинков, O_NOFOLLOW и dev/ino/size-проверка. Generated media — только собственный `app_root/public_html/uploads/ads/new`. Native stage .stage-<hex> очищает сам обработчик с identity guards; сразу после upload stage/upload_tmp residue0. Полный teardown должен удалить свои входы, upload/temp, generated WebP, sessions, профили, DB и процессы, сохранив квитанцию. Чужие корни и общая БД недопустимы.

Полная process/DB/browser-cleanup приёмка принадлежит направлению4, после итоговой сборки. Этот отчёт подтверждает фото-контракт и его критерии, а не выполненную очистку будущего ADSRC.

## 7. Найденное расхождение и условия допуска

**F-PHOTO-01:** закреплённый исторический QA17 `FIXTURE-INPUTS.json` содержит photos:[], no_optional_media=true и иной пример title/cond/address. Actual QA20 probe использует фотоP и свой DRAFT_DATA (cond=used, titleQA7417). Исторический SOURCE-MAP также описывает photos:[] и исключённый media upload. Это не дефект native продукта; интегратор уведомлён. Финальный пакет должен содержать явный CURRENT-SCENARIO-CONTRACT, который объявляет точный payload и supersedes старый пример; старый pinned файл не менять молча, поскольку его хеш проверяет schema contract.

Окончательный проверяющий обязан сверить этот документ, неизменные source/schema pins, CGI gate/profile, короткий отдельный browser subtree и сохранённые legacy PHP/DB/root guards. До будущего прогона — фактические runtime/version/owner/schema/zero-state/roles/local-delivery gates. При отсутствии любой опоры — BLOCKED до мутации. Завершившаяся native операция с бизнес-расхождением — FAIL; runtime/transport/capture/cleanup недостаточность — BLOCKED с фактической причиной, без повторного publish.

**Следующий шаг:** интегратор закрывает F-PHOTO-01 и финальные manifest/path/gate привязки; направление4 и root принимают итоговый private package по хешам. Новый прогон сейчас не разрешается и не запускается. ACT принят, GROWTH открыт, **Timeweb HOLD**.
