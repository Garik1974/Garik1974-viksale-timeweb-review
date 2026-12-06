# QA74-20 — TW-01: свежесть и охват квитанций

**TW-01 BLOCKED; сверка сохранённых доказательств PASS; Timeweb HOLD.**
Среда — обычный Chat, чтение GitHub и обезличенных первичных квитанций. Сверено **06.12.2026 11:02:16 МСК**. Новых наблюдений Timeweb, браузерных запросов к панели, SQL, прогонов, изменений и внешних обращений — **0**.

Закрытая опора: `7e290b2a4426c75c84298ade1751eb96f7497c6b`; первичные квитанции: `29be55d76bd8f7ee756483194b1b7047f17d1522`. Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; COPY-VikSale `00d76fdd0c078e675ad673cdfffe02339e819c48`. Установка кандидата на Timeweb этими материалами не доказана.

## Последние сохранённые наблюдения — отдельно по сайтам

| Сайт | Наблюдение, МСК | Возраст на момент сверки | Подтверждённый охват |
|---|---|---|---|
| Доска `viksale-review-cc131013.tw1.ru` | **05.12.2026 22:37:38.748** | 12:24:37.252000 | В панели выбран PHP8.4, есть обозначение ionCube, isolation=true; actual web patch/SAPI/modules/worker не раскрыты |
| Магазин `viksale-shop-review-cc131013.tw1.ru` | **05.12.2026 22:38:14.483** | 12:24:01.517000 | Те же configured значения; actual runtime и границы изоляции отдельно не установлены |

Первичная [квитанция настроек](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-5-20261205/live/SITE-PHP-SETTINGS-READONLY.json) проверена по точным байтам, SHA256 и Git blob. Более поздние [сверка QA18](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7e290b2a4426c75c84298ade1751eb96f7497c6b/reviews/qa74-18-20261206/timeweb/TW01-RESULT.json) и [опись QA19](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7e290b2a4426c75c84298ade1751eb96f7497c6b/reviews/qa74-19-20261206/release/RELEASE-DEPENDENCIES.json) не содержат нового измерения Timeweb. Повторное чтение GitHub **не обновляет время наблюдения хоста**. Назначенного срока годности квитанции нет: её возраст указан описательно, без выдуманного TTL. Текущая непрерывность настроек после наблюдения не подтверждена; effective runtime был неизвестен уже при исходном чтении.

Текущее закреплённое дерево просмотрено без усечения:2394 entries;297 путей в указанной тематической области. Все9 выбранных первичек сохраняют прежние Git blobs на `7e290b2…`; дополнительно повторно прочитаны два более поздних отчёта. В этом проверенном наборе более поздняя целевая runtime-квитанция не найдена. Это ограниченная опись опубликованных доказательств, а не утверждение об отсутствии иных сведений у владельца или хостера. [Опись охвата](TREE-COVERAGE.json), [11 точных источников](SOURCE-PINS.json).

## Что есть и что требуется

| Поле | Доска | Магазин | Минимальное доказательство и владелец |
|---|---|---|---|
| **Фактические web-PHP / SAPI** | UNKNOWN. CLI8.4.28/cli относится к другому процессу | UNKNOWN. Общий provider phpinfo8.4.28 не связан с worker этогоvhost; SAPI не распознан | **Хостер / владелец существующего runtime-view:** полная версия и SAPI того же web worker, exact vhost, время, источник иcoverage |
| **Модули / функции** | UNKNOWN: Common10 +gd/WebP | UNKNOWN: Common10 +iconv/sodium/secretbox для предлагаемого П55/П59 | Та же квитанция того же worker, booleans расширений/функций. Агент сверяет профиль |
| **Корень / entrypoint** | Статическая привязка тестового корня и source pins есть; actual DOCUMENT_ROOT не измерен | Отдельный panel binding и известные pins `public_html/shop/index.php`, `public_html/shop/lib/Db.php`; effective factory/root не измерены | **Хостер:** vhost→root alias→worker. **Владелец:** entrypoint/revision/полный installed manifest, назначение контекста |
| **Worker / pool / OS identity** | UNKNOWN. Старый снимок увидел один shell текущегоUID без web-entry binding | UNKNOWN; сведения Доски не переносятся | **Хостер:** устойчивые aliases и связь с тем жеvhost/root; pool=N/A допустим при подтверждённой иной архитектуре |
| **Штатная SQL-роль / тестовая БД** | Static public/client/security_writer используют одинtuple; CLI principal/schema совпали. staff/placement не назначены в прочитанном loader; actual web-role неизвестна | Static host/port как у Доски; schema/principal разные. Actual factory/connection/grants не наблюдались | **Владелец + хостер:** existing web→loader→role→principal alias→literal test-schema alias; полные own grants/roles/DEFINER — самостоятельные TW-02/TW-03 |
| **Изоляция** | Только toggle=true. CLI grant содержит `_` как ONE_CHAR schema-pattern, literal boundary не доказан | Только toggle=true; filesystem/process/DB/mail scope неизвестен | **Хостер + владелец:** конкретный метод, реальные shared/isolated aliases иcoverage каждой границы. Не выводить из переключателя отсутствие выхода наружу |

Common10: `PDO,pdo_mysql,mbstring,ctype,json,session,hash,openssl,filter,fileinfo`.
Доска — `gd` и фактическая поддержка WebP. Предлагаемый П55/П59 — `iconv,sodium` и `sodium_crypto_secretbox`. Это профиль из закреплённой [матрицы TW-01](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json); новые CGI-доказательства GitHub относятся к своему изолированному runtime и не закрывают target Timeweb.

[Board metadata](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json) наблюдалась **05.12 19:16:25.892500 МСК**: приложение/конфиг не исполнялись, native web binding отсутствует. `USAGE` не является глобальным доступом к данным; `GRANT OPTION=false`, roles пусты, пять видимых DEFINER views принадлежат текущему аккаунту. Полный транзитивный scope и чужие объекты не установлены. Wildcard **не доказывает доступ к рабочей БД**: его не проверяли.

[Shop panel](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-NATIVE-SHOP-PANEL-BINDING.json) — **05.12 20:01:00.920**, [factory source projection](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-LIVE-NATIVE-SHOP-FACTORY-003.json) — **20:10:41.886816**, [static DB comparison](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT-002.json) — **20:16:18.671954 МСК**. Это известные статические связи, без исполнения native factory или соединения с Shop DB. [Статический /shop/ Доски](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-TARGET-SHOP-ROUTE-V2.json), отдельный native Shop и будущий П55/П59 — три различаемых контекста. **Владелец должен подтвердить назначение отдельного Shop vhost будущему кандидату**; одного совпадения PHP-настроек недостаточно.

[Provider PHP8.4.28](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-PROVIDER-WEB-PHP.json) — **05.12 19:49:39.628**, [снимок процессов](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/background/QA741-LIVE-PROCESS-METADATA.json) — **20:03:08.407986 МСК**. Первый не связывает версию с целевым worker, второй охватывает только текущийUID и не перечисляет полный набор фоновых/внешних потребителей. Они не заполняют пустые поля TW-01.

## Точный минимальный пакет недостающих доказательств

Получить **по одному отдельному комплекту для каждого exact vhost**, из существующего штатного представления либо датированного ответа хостера:

1. `receipt_id`, время наблюдения UTC/МСК, exactvhost, source_id, coverage; явные UNKNOWN/N_A с причиной и стороной, располагающей сведениями.
2. Полная **effective** версия PHP и SAPI, extension/feature booleans, относящиеся к одному actual web worker.
3. Проверенная связь vhost→webroot alias→entrypoint/source revision→worker/pool alias→OS execution identity alias. При shared identity — указание фактического scope, а не предположение отдельного процесса.
4. Реальные границы filesystem/process/DB/mail-transport; aliases, equality и источник доказательства. Для native role/DB — existing loader→role→principal→literal test-schema связь; дополнительные права/DEFINER остаются отдельными воротами матрицы.
5. Сведения о непрерывности либо изменении настроек после старой квитанции и текущая версия конфигурации. Просто повторить dropdown PHP8.4 недостаточно для effective runtime.
6. Для Магазина — подтверждение владельцем выбранного testvhost/test-schema и manifest/entrypoint будущего П55/П59.

[Машиночитаемый шаблон](REQUIRED-RECEIPT-TEMPLATE.json) содержит UNKNOWN, **не фактическую квитанцию**. Полный phpinfo/env/config, секреты, usernames/DSN, строки рабочих БД и пробные письма не требуются. Создание endpoint, запуск приложения/SQL и изменение настроек этим списком не предлагаются.

**Агент может самостоятельно** проверить уже предоставленные обезличенные квитанции, их SHA, время, vhost иcoverage; прочитать доступное существующее служебное представление в разрешённом режиме, когда оно действительно доступно. В этом направлении доступность live-представления не проверялась и новое чтение панели не выполнялось. **Владелец** подтверждает назначение Shop и предоставляет доступное ему представление; **хостер** подтверждает скрытые worker/runtime/identity/isolation сведения. Обращения наружу не отправлялись.

## Приоритет и сохранённый допуск

**Первым закрыть TW-01 для двух vhost:** фактическая связка runtime/root/worker/identity задаёт контекст всех следующих доказательств. Владелец параллельно может подтвердить будущее назначение Shop. Получение TW-01 само по себе не закрывает TW-02 (Board roles/grants/DEFINER), TW-03 (actualShop/manifest), TW-04 (полный consumer scope), TW-05 (закрытая доставка) и TW-06 (полный before/backup/обратный порядок).

Матрица остаётся **0/6: TW-01–TW-06 BLOCKED; Timeweb HOLD**. Исторический TW-03 ссылается на прежний140-файловый кандидат, а не доказывает установленный нынешний141-файловый. Принятые ACT и браузерный PASS не повторялись. Полный результат — [TW01-FRESHNESS.json](TW01-FRESHNESS.json). Следующий владелец: **владелец/хостер**; действие: два датированных same-worker комплекта из существующих источников, затем сверка агентом.
