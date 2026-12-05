# QA74-7 — независимая проверка перед запуском

**Решение: PASS для запуска именно закреплённого входа в изолированной песочнице после удалённой сверки опубликованных входов.** Браузерная приёмка, оформление и сквозной заказ этим решением не закрываются: reviewer не запускал приложение, SQL или Chrome.

Проверка: **2026-12-05T23:58:06.040361+03:00 МСК**. Среда: локальное чтение закреплённых файлов и подключённый GitHub для повторного чтения origin. Reviewer `/root/device` не писал кандидат, браузерный сценарий или среду запуска. Он ранее подготовил материалы направлений5/7; настоящее заключение не выдаёт их авторскую проверку за независимую.

## Точные входы

| Объект | SHA-256 / commit |
|---|---|
| Подтверждённые результаты QA74-5/6 | `19d21143d6f97b720732bd04b94f79b848591639` |
| Базовое приложение | `091b28cd09cf3536104310331c02996f45da9808` |
| Родной origin | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Полное дерево140 родных файлов | `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9` |
| Attachment, 124711 байт | `cb131e09c206d018cfedbfe58cba5241827ca3f8bb6d1efec7864a5d6cde603b` |
| Runner | `62c5eeb96a011db9afd73f6bbe4583cc2c72152687ae6eef6c0e58cdf10b6f2b` |
| Chrome harness | `c8951a83b914c4606e2c49868f464d4c91a1a2203eb565ae8b8809b55c7c1e0c` |
| Linux environment | `e4b65de77357839e82b38014cca47b70179e439d001ae9186089d1d60b563774` |
| Inbox JSON | `9cc81df4b52549194f88a3a2aa1ee6d61f74aca8c2467bb7acd8881f7f344678` |

Дата в идентификаторе задания сохраняет принятую дату QA74-7; фактическое время проверки приведено отдельно. Commit будущего исполненного workflow здесь не придуман: root должен сверить опубликованные входы и записать его из результата.

## Матрица проверки

| Проверка | Статус | Подтверждение / предел |
|---|---|---|
| BASELINE_AND_LINEAGE | PASS | 136 native files verified from pinned QA65; QA65 assembly → QA33 contracts → COPY-VikSale exact origin00d76fdd0c078e675ad673cdfffe02339e819c48. |
| CANDIDATE_CLOSURE | PASS | 140 native files reconstructed independently; one router replacement, two exact PHP additions, two exact PNG additions; separate explicit synthetic WebP fixture. |
| ORIGIN_READBACK | PASS | Both PHP bodies independently refetched with SHA-256 and Git blob equality. Both binary PNGs checked using exact-ref Git blob/size metadata against locally computed Git blobs; binary fetch_file was unsupported. |
| INPUT_AND_ARCHIVE_PINS | PASS | Six input files, 19 ZIP entries including manifest, all 18 members, task entry and inbox pins agree. No duplicate/normalized duplicate/traversal/symlink/encrypted entry. |
| PYTHON_SYNTAX | PASS | Ten Python sources plus embedded staging/extraction/provision snippets parsed without execution. |
| AUTH_ROLE_AND_POLICY | PASS | Auth/native index bytes unchanged; clean browser contexts, ordinary native forms and native OTPs; no prepared session/device. Moderator and accepted QA746002 explicit sec_dev_code=0 fixture unchanged. Original default device branch remains BLOCKED. |
| MAIL_AND_EXECUTION_BOUNDARY | PASS | QA746002 observer, allowlist/preflight, FIFO receiver, policy fixture and owned helper bytes unchanged. No external transport fallback, secrets inherited from parent environment or Timeweb operations added. |
| NATIVE_TRANSPORT_CORRECTIONS | PASS | TLS handshake in owned worker avoids accept-loop blockage. Idempotency-Key only forwarded from the native UI request, with no manufactured value. New candidate routes remain source dispatcher changes, not gateway fallback. |
| BROWSER_AND_ORDER_CONTRACT | PASS | Separate clean customer/staff contexts; UI product/cart/quote/COD/order steps; P59 ordinary summary and same-number/status read. Staff checks continue after P55 stop. All unattempted steps remain BLOCKED. |
| SAFE_EVIDENCE_AND_FRAME_LIMITS | PASS | No body/header/cookie/OTP/raw account data exported. Source/policy/mail aggregates retained. Browser/native report bounds independently tested by extracting only pure limiter functions; PREEXEC_001 corrected. |
| RUNTIME_ACCEPTANCE | BLOCKED | Not yet executed by this reviewer. A static PASS is permission to dispatch the exact reviewed sandbox input after remote readback; it is not browser/SQL/visual/order acceptance. |
| ORIGINAL_DEVICE_POLICY | BLOCKED | Native scope=device migration and original owner-code profile remain open; synthetic draft is not integrated. |
| HOSTING | BLOCKED | QA74-5 six Timeweb gates remain open; no live hosting probes, changes, mail or provider messages were performed. |

## Кандидат и происхождение

Независимо восстановлены136 базовых файлов из внутреннего ZIP QA65 и применены ровно пять объявленных изменений: замена диспетчера `lib/VsPublicBrowse.php`, восстановление `api/v7/admin-dash.php` и `lib/dash/VsDashLegacy.php`, два родных логотипа. Получены140 файлов и указанный хеш полного дерева. Отдельная WebP-картинка является синтетической фикстурой и не включена в заявление о родном дереве.

Проверена цепочка QA65 → закреплённая QA33 → `evidence/contracts.json` → точный origin COPY-VikSale. Оба PHP-файла повторно получены из origin самим reviewer: совпали содержимое, SHA-256 и Git blob. Для PNG прямое получение binary через fetch_file не поддержано; независимо получены Git blob и размеры каталога на точном origin, затем они сопоставлены с вычисленным Git blob локального бинарного файла. Тела и заявленные размеры совпали. Версия Доски не подставлена.

Изменение маршрутов ограничено штатными П55 `POST quote`, чтением `checkout-info`, страницами корзины и подтверждения. `index.php`, функции авторизации, коды доступа и бизнес-обработчики остались байт-в-байт базовыми. Шлюз передаёт `REQUEST_URI` в родной front controller; альтернативного quote/checkout handler не добавлено.

## Вход, доставка и предел среды

Прочитаны штатные переходы двух входов, код UI оформления, шлюз CGI/TLS, подготовка базы, очистка и координатор. Фикстура с ролью moderator, активным пропуском, выключенной наладкой и явно заданным `sec_dev_code=0` полностью совпадает с принятой QA746002. Ни этот прогон, ни статическая проверка не закрывают исходную политику нового устройства. Предложенная synthetic device migration из направления5 в attachment отсутствует.

В Chrome создаются два новых отдельных контекста с пустыми cookies. OTP получает родной генератор, доставка идёт через закреплённый локальный FIFO; код передаётся по закрытому процессному каналу и вводится в родную форму. Session/cookie/device заранее не создаются. При остановке П55 независимая ветка входа сотрудника, панель и сводка продолжаются.

PHP transport closure, локальная allowlist, native-call-chain проверка, FIFO receiver и preflight байт-в-байт совпадают с QA746002. Внешний отправитель отсутствует; неизвестные цели/адресаты отвергаются до транспорта. На стадии подготовки изолированной среды допускается официальный provisioning зависимостей. Приложение и браузер ограничены заданным synthetic origin и loopback; утверждение об OS-kernel фильтре всего браузерного трафика намеренно не делается.

Idempotency-Key только передаётся из исходного запроса родного JS; значение не синтезируется. Изменение TLS переносит handshake в собственный рабочий поток с таймаутом и не меняет авторизацию/маршруты приложения. Timeweb, внешняя почта, оплаты и provider messages этим входом не выполняются.

## Исправленное замечание PREEXEC_001

Reviewer обнаружил, что допустимые лимиты70 native traces,100 gateway rows и до250 повторных changed asset rows могли превысить65536 байт итогового кадра. Тогда среда теряла подробную STOPPED-квитанцию и оставляла только общий отказ. Это статический воспроизводимый дефект предельного размера; он не выдаётся за событие браузерного прогона.

Root исправил только test harness: повторные changed asset URLs сводятся к уникальным; native payload ограничивается60000 байт; при необходимости удаляются транспортные строки с явными счётчиками и флагами усечения. Статусы, заказы, pins, mail closure, числовые агрегаты и union включённых файлов остаются.

Reviewer извлёк две чистые функции ограничения отчётов через AST, без импорта/старта приложения и среды. Native стресс-кадр **128910 → 60024 байт с newline**; critical sections и native aggregates совпали до/после. Повторные changed asset rows удалены в количестве249, gateway rows — 7. Отдельно проверено fail-closed поведение при чрезмерном размере самих критических данных. Browser стресс-кадр **104061 → 59254 байт**; явный truncation присутствует. Лимит транспорта65536 не увеличен.

## Что остаётся после этого решения

Нужно получить результат именно этого кандидата и текущих входных SHA; сверить реальный workflow commit и окружение; прочитать первые различающиеся наблюдения при остановке; проверить изображения мобильного экрана и принятой зелёной темы. При усечении строк итоговый отчёт обязан показать флаг и предел наблюдения. Штатные `null/unavailable` метрики сводки не превращаются в нули и не означают полное покрытие источников.

Исходная политика нового устройства остаётся **BLOCKED**. Шесть квитанций Timeweb из QA74-5 остаются **BLOCKED**, допуск — **HOLD**. Статический pre-execution PASS относится только к подготовленному изолированному входу.

Артефакты воспроизведения: `BYTECHECKS.json`, `SOURCE-READBACK.json`, `verify_preexecution.py`, `PRE-EXECUTION-REVIEW.json`. Скрипт проверки пишет только в эту независимую папку; приложение, runtime, browser и внешние сервисы он не запускает.
