# QA74-22 — независимая сверка фото, направление 7

**PASS — только статический контракт фото. ADSRC не исполнен.** Проверка завершена **06.12.2026 13:06:07 МСК**, начало 13:03:05. Среда: обычный Чат, private GitHub connector, чтение raw blobs и хеширование в памяти. Никаких SQL, CGI, браузера, локальных файлов или установок.

## Закреплённые входы

Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; принятый пакет `7e81ebe21901c57f88ad105d83c39564930d59bd`; QA21 `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b`; независимая приёмка `306853ce38cafbdbe42bf1355637f7e191c701b5`; COPY-VikSale `00d76fdd0c078e675ad673cdfffe02339e819c48`.

MANIFEST SHA256: `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202`. Полностью прочитаны и сверены **28 входов**; точные пути/размеры/SHA256/Git blobs — в [INPUT-PINS.json](INPUT-PINS.json). Проверены 12 статических условий, расхождений, блокирующих единственное фото, не найдено.

## Схема

Исторический CREATE: COPY `29_Форма подачи объявления/1_Файлы_для_сайта/sql/addad_install.sql`, SHA256 `8ed037d55566afff2c8181cd30f4f472941d0061b6c4b7d007e78839addccc6e`. Дополнение: `lib/listings/VsListingPublicationMigration.php`, SHA256 `c6f3834ba5b9b6d26b5a1cb93f517b6be8a137b4f480960b269fcf5055ab731d`. Оба оригинала прочитаны заново на закреплённой ревизии.

Синтетический `06-native-photo-table.sql` содержит семь колонок: id BIGINT UNSIGNED AUTO_INCREMENT PK; user_id BIGINT UNSIGNED NOT NULL; file VARCHAR(64) NOT NULL; listing_id BIGINT UNSIGNED NULL; created_at DATETIME NOT NULL без DEFAULT; position/rotation SMALLINT UNSIGNED NOT NULL DEFAULT0. Вторичные индексы: idx_user(user_id,listing_id), idx_orphan(listing_id,created_at), idx_listing_position(listing_id,position,id). InnoDB/utf8mb4_unicode_ci. Новых FK/CHECK и уникальности file нет. Полная миграция не вызывается, строки фото не подставляются, created_at записывает штатный gmdate UTC.

## PNG, multipart и пределы

| Вход | Байты | SHA256 |
|---|---:|---|
| fixtures/qa7419-photo.png | 99 | `9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f` |
| fixtures/qa7419-photo-multipart.bin | 263 | `2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87` |

PNG:32×32,8-bit RGB, только IHDR/IDAT/IEND, CRC всех трёх чанков совпали, метаданных нет. Multipart содержит ровно один Content-Disposition: поле photo, имя qa7419-photo.png, Content-Type image/png; тело равно99 исходным байтам, CRLF и завершающая boundary корректны.

Сохраняются PHP upload2MiB/post8MiB/max20, gateway65536B, native10MiB/6000px/24Мп, addad_photo60 за3600с, незакреплённых фото строго меньше100. Никаких повышений пределов и отрицательных тестов границ не было.

**Уточнение PHOTO-DESCRIPTION-01:** в принятом CURRENT-SCENARIO-CONTRACT поле названо native_draft_max_photos=10. Фактически vsfDraftSave→vsfPhotoList допускает структурно список до100, а config и штатная проверка публикации дают выбранный предел10. Сценарий использует1 фото; оно удовлетворяет обоим условиям. Это уточнение описания, не блокер и не изменение исходного манифеста.

## Штатная цепочка и доказательства будущего прогона

1. Один авторизованный браузер продавца32002 использует same-origin credentials и штатный CSRF. API дополнительно проверяет uid, метод, Origin и CSRF. Отправляется ровно один263B multipart; is_uploaded_file сохраняется штатным.
2. vsfPhotoUpload проверяет лимиты/пользователя, canonical media и отсутствие симлинков, создаёт собственный .stage-<32hex>, вызывает неизменный vslImage и регистрирует файл транзакционно. P берётся из фактического photo.id; listing_id=NULL, position=rotation=0.
3. Один draft D сохраняет photos=[{id:P,rot:0}]. Повторно проверяется принадлежность P пользователю и допустимость unbound-фото; публикации/события ещё нет.
4. Один publish создаёт A. Штатный vspPublish связывает photo.listing_id, draft.listing_id и ext.listing_id с A; существующий postcommit hook пишет source.ad_id=A. D и A различаются по смыслу, численно могут совпасть.
5. Корреляция требует одну строку фото и один собственный WebP, URL /uploads/ads/new/<32hex>.webp, RIFF/chunk-структуру и32×32, неизменные SHA/байты от upload до финала, нулевой остаток upload temp и staging. Будущие P/D/A, имя и SHA результата не выдумываются.
6. _http записывает попытку до вызова, запрещает повтор того же POST и требует один наблюдённый200; финальный gateway trace допускает только photo→draft→publish, всего3 штатных POST. Событие не подставляется.

Штатная GD-ветвь vslImage сохраняет WebP quality82 и максимальную длинную сторону1600; наличие optional vslPhotoPipeline проверяется самим неизменным кодом. Свежий широкий поиск отсутствия адаптера этим направлением не заявлен. Обработка водяного знака/pHash и поворот не входят в приёмку одного PNG с rot0.

## CGI и временные ресурсы

Зачтён [CGI-CAPABILITY.json, run47625804628](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/integration/primary/CGI-CAPABILITY.json), SHA256 `e006217acdcc34afb97b3c4881354134648e6a59fd80a514a327677ff659533b`, время11:02:36 МСК. Он подтверждает PHP8.3.6/cgi-fcgi/GD2.3.3, decode PNG→resample→encode WebP82 и чтение результата; `webp_decoded=false`. Это не доказательство HTTP upload/fullADSRC. Диагностика не повторялась.

Read/hash-only CGI gate расположен до runtime/SQL; привязка фактических CGI flags и upload/temp выполняется после подготовки схемы, но до HTTP. Речь об имеющемся бинарнике/модулях, без установки и замены. Внутри собственного runtime создаются private/f,input; private/u,upload_tmp; private/t,sys_temp; media=app/public_html/uploads/ads/new. Private roots0700, входы0600, проверки UID/canonical/no-symlink/identity сохранены.

Штатная очистка staging через finally/shutdown отделена от полного teardown собственной среды. Будущая квитанция требует отсутствие input/upload/temp/media/private после завершения своих процессов. **Фактическая очистка сейчас NOT_APPLICABLE: среды и файлов этим направлением не создано.**

## Допуск и следующий шаг

BASE AV355 зачтён по квитанции владельца; сырой локальный журнал я не открывал. Для нового caller нужна отдельная проверка точных конечных файлов. ROOT завершает другие направления и итоговую приёмку caller; только ROOT вправе активировать единственную попытку после всех условий. При несовпадении среды или неполной квитанции — BLOCKED без подмены/повтора.

Полная форма UI, HTTP GET картинки, WebP decoder, верхние границы файлов, watermark/pHash и модерационное одобрение этим отчётом не приняты. ACT и GROWTH не повторяются. **Timeweb HOLD.**
