# QA74-7 — итоговая независимая сверка

**Достоверность первичек, источников, матриц и отчёта: PASS. Сквозной заказ003: PASS. Полный допуск кандидата: BLOCKED; Timeweb: HOLD.**

Проверка выполнена `2026-12-06T00:41:41.819427+03:00` МСК. Reviewer `/root/device` не писал кандидат, browser или runtime. Его собственные направления5/7 отдельно проверил `/root/panel`; совпадение всех перечисленных в cross-review файлов перепроверено. Новых запусков приложения, БД или браузера эта сверка не выполняла.

## Закрепление

- Кандидат commit `d73ce56fdaad3289db40def536579aef23e077d8`, дерево `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`:140 native файлов и1 отдельная synthetic WebP.
- Основной запуск [47571565958](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47571565958), execution `c60a20099bef46688df190f5f56f2f4d3a3b6f37`, result commit `9c1135d5dbb6211358ec243a162a8fc953e042ef`. GitHub independently reports completed/success,attempt1.
- [Первичка003](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/9c1135d5dbb6211358ec243a162a8fc953e042ef/persistent-results/47571565958/tasks/qa747-shop-browser-candidate-20261205-003/artifacts/QA747-EXECUTOR-RESULT.json):170296байт,SHA-256 `e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9`. Содержимое GitHub и локальное совпало. Inbox и два новых input blob также проверены на execution commit.
- Фактическое время003 **06.12.2026 00:31:01–00:34:40 МСК**. Дата05.12 в task/order identifier не подменяет дату наблюдения.

## Что подтверждено

| Проверка | Итог | Область |
|---|---|---|
| IMMUTABLE_PRIMARY_AND_EXECUTION_003 | PASS | Exact remote result and inbox bytes, workflow completed/success head and attempt, plus execution input blobs verified independently. |
| CANDIDATE_SOURCES_AND_ONE_ENVIRONMENT | PASS | 140 native files reconstructed from accepted136 plus5 declared changes; all runs same tree plus1 explicit media fixture. Native auth/index and all policy/SQL/FIFO bytes unchanged between runs. Runtime141/141 exact after each run. |
| NATIVE_COD_SAME_ORDER_003 | PASS | 16/16 prescribed native steps; separate clean sessions, quote1599, native COD submit and confirmation; VS-261205-19058/new/on_receipt matches P55,P59 and one fresh SQL database; counts1/1/1/1. |
| HISTORICAL_ROWS_AND_SCOPES | PASS | 45 historical rows and16 main rows compared to exact primary pointers/facts/times. 00112/5,00211/1,00316/0 remain distinct. Today evidence stays001; no cross-run order synthesis. |
| ARTIFACT_PRIVACY_MAIL_AND_CLEANUP | PASS | Actual browser/native frames below60000; projection contains no forbidden secret/body/message fields or addresses. Exact closed web-CGI/FIFO preflight, one customer/staff native OTP each, no external forwarding or Timeweb/payments; owned cleanup confirmed. |
| FOUR_PNG_AND_VISUAL_LIMITS | PASS | All four PNG match raw SHA256 and remote Git blob metadata and were visually inspected. Native purple CSS applied; P59 desktop still loading at capture and mobile sidebar overlaps content. These limits are preserved; visual acceptance remainsBLOCKED. |
| SOURCE_INFERENCES_NOT_PROMOTED | PASS | Fast-navigation race remains open; observed native completion is a run condition, not an app fix. TLS/backlog tests do not retrospectively prove earlier failures. Three404s including account summary retained. |
| DEFAULT_DEVICE_AND_HOSTING_CROSS_REVIEW | PASS | Different reviewer panel cross-checked device/hosting. Exact reviewed hashes still match. Draft device migration/preflight not executed; native default policy remainsBLOCKED. Six target gates remain open,0closed,TimewebHOLD. |
| REPORT_CHECKLIST_JOURNAL | PASS | Directions/checklist/next steps agree with raw scoped facts. Real Moscow date is06.12.2026. Existing journal prefix preserved byte-for-byte; only the declared entry appended. |

Заказ **VS-261205-19058**,status **new**,payment **on_receipt** подтверждён вП55,П59 иSQL одной свежей БД. Backend quote:32055×1,items_full1599,discount/promo/delivery0,total1599,stage2,CODavailable. SQL counts:orders1,items1,checkouts1,reserved_units1. Все16 необходимых шагов выполнены через native UI; реальная оплата не запускалась.

001 и002 не переписаны успехом003:001 остаётся12PASS/5BLOCKED с остановкойUI послеquote200;002 остаётся11PASS/1BLOCKED с числовымquote,TypeError и5CSS proxy failures. Всего45 исторических строк и16 основных строк проверены по JSON pointers, фактам и времени. СводкаToday привязана к001; её неполные native метрики не объявлены полными.

## Непогашенные ограничения

1. Быстрая навигацияП55 после добавления товара остаётся открытой native гонкой. 003 ждёт наблюдаемого завершенияUI; исходныйJS не исправлялся.
2. `GET /api/v7/shop/summary` в003 дал404. Сохранены и два известных404 authCSS/JS.16PASS выбранной цепочки не означает успех всех запросов.
3. Снимки003 показывают применение native сиреневого оформления. П59desktop ещё содержит«Загружаем…»; последующая проверка карточки заказа выполнена после capture. MobileП59 имеет перекрывающую часть содержимого полосуsidebar около112px. Overflow0/CSSOM18/18 не закрывают визуальную приёмку; согласованная зелёная тема и эталон отсутствуют.
4. П59PASS ограничен прежней явной policy sec_dev_code=0,setup_mode=0,moderator,activepass,пароль+собственныйOTP. Исходная owner-device policy и её executable migration не подтверждены. Отдельный synthetic draft не внедрялся.
5. Шесть условийTimeweb остаютсяBLOCKED,закрыто0из6. Список квитанций подготовлен; новых target запросов или писем не было.

## Пределы доказательств и финальная публикация

Raw browser HTTP175 строк без усечения; native traces41/41;gateway100из175 с явным флагом. Payloadbrowser53944B,native51357B,оба помещаются в60k bound/65536frame. В003JS/gateway errors0,141pins точны,очистка подтверждена. Глобальный kernel firewall не заявлен.

ЧетыреPNG прочитаны визуально и сверены поSHA-256 с первичкой иGit blob с независимой immutable directory квитанцией. Файлы не копировались вreview повторно. Новые поля прошли проверку на отсутствие запрещённых credential/session/body/message полей иemail.

Окончательные корневые hashes: **зафиксированы после регенерации направления8**. В [FINAL-REVIEW.json](FINAL-REVIEW.json) перечислены точные проверенные байты. Self-reference и будущий publication commit не включены в собственный hash-набор: root отдельно публикует и проверяет итоговый commit. Старый journal prefix сохранён byte-for-byte.
