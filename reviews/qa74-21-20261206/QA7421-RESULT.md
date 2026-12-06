# QA74-21 — закрытый ADSRC-пакет и независимая статическая приёмка

**PASS — статическая подготовка и независимая приёмка пакета. ADSRC-01 OPEN / NOT EXECUTED. Timeweb HOLD.**

Сводка root: **06.12.2026 11:55:14 МСК**. Рабочая среда — обычный Чат, подключённый закрытый GitHub и обработка текстов/хешей в памяти. Локальная песочница не использовалась.

| Закреплённая сущность | Значение |
|---|---|
| Основа QA74-20 | `529fb291db956c50b9224a376fd049ed77b1b5e1` |
| Неизменный кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` |
| COPY-VikSale | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Статически принятый пакет | `7e81ebe21901c57f88ad105d83c39564930d59bd` |
| Независимая приёмка | `306853ce38cafbdbe42bf1355637f7e191c701b5` |
| SHA256 MANIFEST | `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202` |

[Пакет](package/README.md) · [Манифест](package/MANIFEST.json) · [Отключённый запрос](package/FUTURE-REQUEST.json) · [ACCEPTANCE.json](safety-review/ACCEPTANCE.json) · [Машиночитаемый итог](QA7421-RESULT.json) · [Опись всех результатов](integration/REPORT-MANIFEST.json)

## Восемь направлений и фактические исполнители

Все восемь субагентов действительно запущены; одновременно не более трёх. Только qa21_integrator редактировал package/. Остальные писали в отдельные области отчётов; root сверил первичные доказательства и собирает точные blobs. Приёмка каждого отчёта — по полному SHA/Git blob.

| № / исполнитель | Среда | Время МСК 06.12.2026 | Статус и область | Коммит / результат | Минимальное следующее действие |
|---|---|---|---|---|---|
| 1 / qa21_integrator | Закрытый GitHub; сборка текстов/архивов в памяти, без локальной песочницы | 11:49:48 | PASS — STATIC_PACKAGE_ONLY | [`7e81ebe21901c57f88ad105d83c39564930d59bd`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7e81ebe21901c57f88ad105d83c39564930d59bd/reviews/qa74-21-20261206/package/README.md) | владелец / будущий независимый исполнитель ADSRC: Отдельно принять точный package+acceptance для будущего разрешённого caller; текущий request оставить выключенным. |
| 2 / qa21_photo | Закрытый GitHub; статическое чтение исходников, SQL-шаблонов и fixtures | 11:24:52 | PASS — STATIC_PHOTO_CONTRACT | [`abb19456a007ec9cc0005fb13d3262c6baf60dc3`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/abb19456a007ec9cc0005fb13d3262c6baf60dc3/reviews/qa74-21-20261206/photo-review/PHOTO-REVIEW.md) | root / будущий независимый исполнитель ADSRC: Использовать принятый пакет без seed фото/источника; при отдельном разрешении проверить нулевое состояние и один P→D→A. |
| 3 / qa21_runtime | Закрытый GitHub; первичные CGI/browser receipts и manifest | 11:23:32 | PASS — STATIC_RUNTIME_MANIFEST_ALIGNMENT | [`d40ca0b1e7792538efc6f4f7d6ced72a88ff7831`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d40ca0b1e7792538efc6f4f7d6ced72a88ff7831/reviews/qa74-21-20261206/runtime-review/RUNTIME-REVIEW.md) | будущий исполнитель ADSRC: Считать фактические версии/хеши/образ/владельцев на будущем частном runner; при отличии BLOCKED, без замены среды и повторения диагностик. |
| 4 / qa21_safety | Закрытый GitHub; независимое чтение финального пакета и хеширование | 11:53:11 | PASS — STATIC_PACKAGE_ONLY | [`306853ce38cafbdbe42bf1355637f7e191c701b5`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/306853ce38cafbdbe42bf1355637f7e191c701b5/reviews/qa74-21-20261206/safety-review/SAFETY-REVIEW.md) | root, затем будущий независимый исполнитель: Публиковать только принятые blobs; при будущем preflight соблюдать PASS/FAIL/BLOCKED gates без ослаблений. |
| 5 / qa21_growth | Закрытый GitHub; оригинальный счётчик/consent/UI и прошлые pins | 11:28:00 | OPEN — OWNER_POLICY_DECISION; CHAIN_BLOCKED | [`01340fe70f50e9442a217c306686e7e276e458ad`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/01340fe70f50e9442a217c306686e7e276e458ad/reviews/qa74-21-20261206/growth/GROWTH-CHOICE.md) | владелец продукта: Выбрать A с точным раскрытием c=0 или B с запуском после согласия и остановкой при отзыве; затем согласовать настоящий consent source и lifecycle. |
| 6 / qa21_tw_board | Сохранённые первичные данные Timeweb только из закрытого GitHub; живое чтение панели не выполнялось | 11:30:12 | BLOCKED — TW01_BOARD_RUNTIME | [`f8a1444971a27a474e8741a2fa724b24fe35ec21`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/f8a1444971a27a474e8741a2fa724b24fe35ec21/reviews/qa74-21-20261206/timeweb-board/TW01-BOARD.md) | владелец / хостер: Дать датированную привязку Board-vhost→фактические web-PHP/SAPI/модули→root/entry→worker/UID→границы изоляции. |
| 7 / qa21_tw_shop | Отдельные сохранённые квитанции Shop из закрытого GitHub; доказательства Board не переносятся | 11:30:22 | BLOCKED — TW01_SHOP_RUNTIME; MAPPING_OPEN | [`d417271ca73587d0c995477e6a3125a71e7a8452`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d417271ca73587d0c995477e6a3125a71e7a8452/reviews/qa74-21-20261206/timeweb-shop/TW01-SHOP.md) | владелец, затем хостер: Выбрать привязку Shop к П55/П59; отдельно подтвердить её web-runtime, root/bootstrap, worker и изоляцию. |
| 8 / qa21_release | Закрытый GitHub; закреплённые первичные приёмочные отчёты и манифесты | 11:37:12 | PASS — STATIC_RELEASE_QUEUE; EXECUTION_OPEN | [`aecde52541f2e8f8279ca7ea52f29569010dac2d`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/aecde52541f2e8f8279ca7ea52f29569010dac2d/reviews/qa74-21-20261206/release/RELEASE-QUEUE.md) | root / владелец продукта / хостер по пунктам: После отдельного ADSRC-прогона выполнять очередь по конечным входам и собственным изолированным средам; TW-gates и полный откат до установки. |

Ранний runtime-review принимал исходный контракт и оставлял финальную сборку ожидающей. Это ожидание закрыто final safety review и [RUNTIME-FINAL-ALIGNMENT.json](integration/RUNTIME-FINAL-ALIGNMENT.json): все12 сопоставлений совпали. Замечание photo-review об устаревшем QA17 описании закрыто текущим contract при сохранённых исторических bytes.

## Принятые первичные PASS сохранены

- CGI **47625804628**, **11:02:36.074088–11:02:36.671641 МСК**: [закрытый primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/integration/primary/CGI-CAPABILITY.json). Это GD/PNG/WebP encode и header-readback; не новая приёмка upload/публикации.
- Browser **47621420411**, worker **10:09:22.544200–10:09:25.941375 МСК**: [primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER.json). Внешний coordinator имеет отдельное окно10:09:22.327000–10:09:26.015255; [разделение временных окон](integration/BROWSER-TIME-SCOPES.json).
- ACT **47595589351 PASS** сохранён; прежние BLOCKED **47589083488 /47613284132 /47619294827** не переписаны. Ни один из этих сценариев не повторялся.

## GitHub Actions

На **11:51:28 МСК** в закрытом репозитории те же57 run IDs, активных0, последний47621420411; у final package commit push-runs0. [Квитанция перед публикацией](integration/NO-RUN-PREPUBLICATION.json). Все18 workflow прочитаны и хешированы: [проверка фильтров](integration/WORKFLOW-NO-TRIGGER-REVIEW.json).

Все новые пути ограничены reviews/qa74-21-20261206/ и не совпадают с существующими push-фильтрами. Workflow, dispatch, очередь, активные request-каталоги и автоматический publisher не добавлялись. После единственного обновления main root перечитывает head и Actions; фактическое время этой последней проверки указывается в итоговом сообщении. Эта сохранённая квитанция не выдаётся за будущую проверку.

## Смысл статического PASS

PASS в QA74-21 означает проверенный состав закрытого пакета, совпадение закреплённых входов и независимую статическую сверку. Новый ADSRC-01 не исполнялся; его результат остаётся OPEN. Новые Python-файлы не запускались и не проверялись интерпретатором. Фактическая доступность следующего runner, модулей, прав и ресурсов должна быть проверена будущим разрешённым preflight.

Пакет содержит entry, coordinator, manifest, отключённый запрос и конечную карту исполнения. 61 вход закреплён путём, размером, SHA256 и Git blob; карта содержит 50 уникальных runtime-файлов. Всего65 файлов. Все восемь файлов дельты QA74-20 и восемь исходных файлов COPY сохранены побайтно. 141 файл кандидата не изменён; подключение восьми оригиналов образует прежний конечный набор149. Существующий штатный postcommit-вызов vsdAdSource остаётся единственным источником события.

Root повторно прочитал критические конечные файлы и отчёты, сопоставил61 pin с Git tree,50 mapping с источниками,8 QA20 blob с базой,8 оригиналов с SOURCE-MAP и два исходных архива целиком по SHA256/Git blob. Safety независимо пересчитал все61 вход. Исторические файлы/отчёты и18 workflow сохранены.

## Контракт будущего единственного ADSRC

Синтетический пользователь32002 user/private/active проходит штатный вход; сотрудник32003 имеет обычную moderator-роль и собственный OTP в закрытом receiver. Права, CSRF, Origin, legal-версия2026-10-10, лимиты, скрытость до модерации и проверки принадлежности не ослаблены.

До сценария обязаны быть нулевыми объявления, черновики, ext, source, фото, согласия публикации, сегодняшняя сводка источника и собственные медиа/доставка. Сценарий: один multipart photo → P; один draft с P → D; один штатный publish с D → A; исходный postcommit→source; затем SQL/API/DOM П59. P, D и A обозначают разные сущности, но числовое D=A разрешено. Source.ad_id, ads.id и ссылки photo/draft/ext должны связываться с фактическим A. Прямой seed фото или события запрещён.

Фикстура PNG:32×32,99B; multipart263B, поле photo, одна отправка. CGI upload2MiB/post8MiB/max20; gateway65536B; штатные photo10MiB, сторона6000,24MP, q82, rate60/час, unbound<100 и max10 остаются прежними. PhotoDDL содержит id,user_id,file,listing_id,created_at,position,rotation; PRIMARY и idx_user/idx_orphan/idx_listing_position, без нового FK/CHECK/file-unique. created_at задаёт штатный gmdate, а не новый DEFAULT.

Ожидается одна публикация в moderation, hidden1, edited=false, duplicate отсутствует, after_approval; published/expires/firstpublished остаются NULL. SQL-source: одна строка, uid32002, net_h8B. sus_min отсутствует→штатное false→0, порог5 не вводится. API: sus_uid.n1 и sus_ip.n1/accounts1; DOM: плитка «Много объявлений с одной сети или одного аккаунта», строки «один аккаунт»/«одна сеть», значения «1 объявл.», обезличенные подписи. SQL/API/DOM сопоставляются строго, включая label/value/caption и положение/размер с прежним допуском<0.25CSSpx; при рассогласовании сохраняется точное поле и безопасные снимки.

Это проверка карточки источников. Полная UI-форма, HTTP-выдача фото, approval модератором и остальные плитки не объявляются принятыми этим сценарием. Исторические QA17 примеры photos=[]/cond и excluded_branches сохранены; актуальные значения однозначно вынесены в CURRENT-SCENARIO-CONTRACT.json.

## Среда, изоляция и очистка

Требуется установленный Ubuntu24, ImageVersion20261129.29.1, Linux/X64, Python3.12.3, PHP CGI8.3.6/cgi-fcgi, GD2.3.3, Chrome/ChromeDriver158.0.8127.88, MySQL8.0.46-0ubuntu0.24.04.5. CGI/GD/семь модулей/profile/gate закреплены хешами. Исторические binary SHA Chrome/driver не измерялись и отмечены null. Совпадение диагностических версий не объявляется доказательством той же физической VM.

Сохранён webdriver SHA4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d, параметры Chrome и50s. PHP root остаётся /tmp/qa743-shop-qa7417-owned-<8>/runtime; отдельные browser-каталоги /tmp/q21-<8>/r/w-<8>/b, TMPDIR≤32B/profile≤40B. Владелец/режим0700, файлы0600, inode/device, реальные предки и отсутствие симлинков проверяются. XAUTHORITY0600 находится в собственном PHP-root.

Будущий entry требует закрытый GitHub Actions caller, attempt1, точный checkout и неизменные фактические метаданные образа. Отдельный свежий network namespace содержит только loopback; product CGI и browser-proxy не доставляют наружу. Принимается отсутствие внешней доставки, а не выдуманное отсутствие всех попыток: в прежнем browser receipt четыре внешние попытки были отклонены, forwarded_nonloopback=0.

Очищаются только собственные процессы/DB/datadir/media/temp/profiles. Сигналы worker связаны с PID/start ticks/namespace/UID/PGRP/SID и pidfd. Недоступные сведения о процессе не превращаются в нулевой остаток: BLOCKED, ограниченная квитанция и сохранение каталогов. До SQL фиксируется свой Xvfb; после его завершения проверяются собственные lock/socket, общий /tmp/.X11-unix не изменяется. Добавлено ограниченное3s наблюдение за завершением уже идентифицированного Xvfb; сценарий/тайм-аут webdriver не повторяются и не меняются.

Guard разрешает разрушительную часть неизменного baseline close только после остановки/reap собственных процессов и обработчиков. Неизвестная принадлежность или незавершённый процесс запрещают удаление. Сохраняются только разрешённые ограниченные JSON и обезличенные PNG; OTP, пароли, cookies, CSRF, полные тела запросов/ответов и сырые журналы исключены.

## Решение до будущего запуска

| Итог проверки | Условие | Действие |
|---|---|---|
| PASS статической приёмки | Точные package/manifest/acceptance hashes, неизменные входы, конечная карта, закрытый disabled request, замечания устранены | Сохранить пакет; это не разрешение исполнения |
| BLOCKED preflight | Нет отдельного разрешения, частного caller, принятого SHA; несовпадают версия/хеш/schema/роль/owner; недоступны namespace/pidfd/CGI/лимиты либо охват очистки неизвестен | Не начинать соответствующую фазу; ограниченная фактическая квитанция, без установки/подмены/повтора |
| FAIL сценария | Разрешённый сценарий дошёл до сравнения, но штатная публикация/принадлежность/одиночность источника/SQL/API/DOM нарушены | Сохранить обезличенные факты и своё cleanup evidence; не ослаблять проверку |
| PASS сценария | Все штатные шаги и строгие значения совпали, источник относится к A, нет внешней доставки и очистка доказана | Впервые принять ADSRC по новому primary; сейчас такого результата нет |

FUTURE-REQUEST.json остаётся execution_authorized=false, owner_approved=false, accepted_package_commit=null, independent_review_commit=null, request_is_trigger=false. Будущее разрешение должно ссылаться на точные commit пакета и независимого ACCEPTANCE.json; entry проверяет их предков и содержимое Git objects. Полная история этих коммитов должна быть доступна будущему checkout. Workflow/caller для запуска в QA74-21 не создан.

## GROWTH — решение владельца

| Вариант | Данные | UI и отзыв |
|---|---|---|
| A: события c=0 | До согласия/после отзыва продолжаются pv/tm с пустым vh; возможны путь/referrer/UTM и daily-salt IP hash; _all растёт, consented-метрики не должны расти | Нужен точный текст о продолжающемся минимальном сборе; обещание полного отключения неверно |
| B: после согласия | До согласия0 отправок; после отзыва прекращаются новые события; исторические принятые данные автоматически не удаляются | Соответствует обещанию «не загружать до согласия/сразу отключить», но требует настоящего stop/reset/lifecycle, отсутствующего в исходном счётчике |

Короткий вопрос владельцу: «Выбираем A с раскрытием событий c=0 до согласия и после отзыва, или B с запуском счётчика только после согласия и остановкой при отзыве?» Решение не выбрано за владельца. В обоих случаях default=false; учитываются обе UI-поверхности, вкладки/смена аккаунта, локальное отключение, серверный ACK и уже отправленные запросы. Для c=0 возможна строка нулевого consented coverage, поэтому критерий — отсутствие прироста consented pv/sec/visitors, а не отсутствие строки. Не найден готовый согласованный guest consent source/store/bridge/lifecycle. Фильтры webdriver сохранены; интеграции и нового агрегаторного прогона нет.

## TW-01 — два независимых вопроса

Доска: viksale-review-cc131013.tw1.ru. Последнее сохранённое наблюдение панели05.12.2026 22:37:38.748МСК подтверждает настройку PHP8.4/ionCube/isolation=true. Оно не подтверждает фактический web-PHP/SAPI/модули, root/entry/manifest, worker/pool/UID и filesystem/process/DB/mail boundary. CLI8.4.28/cli и provider-версия без SAPI не заменяют web-квитанцию. Требуются общий набор10 PHP-модулей и GD/WebP.

Вопрос по Доске: «Дайте для этого vhost датированную существующую read-only квитанцию фактического web-PHP и SAPI/модулей, root/entry/manifest, обслуживающего процесса/pool/OS-роли и точных границ файловой, процессной, DB и mail изоляции; для недоступного поля — причину и охват наблюдения». Новую диагностическую страницу, raw phpinfo, секреты и дампы не запрашиваем.

Магазин: viksale-shop-review-cc131013.tw1.ru. Собственное последнее наблюдение панели05.12.2026 22:38:14.483МСК подтверждает только его настройки PHP8.4/ionCube/isolation=true. Имеющийся process snapshot прямо ограничен BOARD_ROOT_ONLY: охват Shop worker равен0. Существуют отдельные статические root/factory/DB-schema/principal-alias материалы, но нет доказанного фактического web-runtime, pool/UID/границ.

Первый вопрос владельцу по Магазину: «Какую точную цепочку vhost→root→entrypoint/bootstrap→manifest revision→native loader/role→principal alias→literal test schema alias назначаем для будущих П55/П59?» После выбора хостер подтверждает именно эту цепочку, её web-PHP/SAPI/worker/изоляцию. Для П55/П59 дополнительно нужны iconv/sodium/secretbox. Доказательства Доски к Магазину не переносятся.

Чтение сохранённых квитанций не обновляет время наблюдения хостинга. Нового чтения панели, обращений владельцу через внешние каналы или сообщений хостеру не выполнялось. Матрица TW-01–TW-06 остаётся0/6 закрыто, BLOCKED/HOLD. Выбор Shop mapping и TW-01 закрывают неопределённость цели прежде остальных проверок; сами по себе не принимают TW-02–TW-06.

## Очередь после ADSRC

1. Параллельно — TW-01 двух vhost и Shop mapping; полный before/rollback планируется до установки.
2. Полная форма/create/edit/moderation: конечные templates/JS/CSS/routes/media/schema, обычные роли, собственные и чужие объявления/фото, hidden→approval, аудит и одинаковые ID. ADSRC source-card этого не покрывает.
3. Вход/OTP/logout, заказ и site↔П55/П59: сохранить принятые QA747/748, сначала определить реальную дельту. Новый COD-сценарий — только для этой дельты и отдельного разрешения; отсутствие реальной оплаты/доставки.
4. GROWTH: выбор A/B и конечные consent/bootstrap/route/spool/cron/schema/П59; отдельный кандидат/DB. ACT и модуль агрегатора не повторять.
5. Боты: конечные endpoint/JS/registry/schema/config/executable/cron/consumer inputs и синтетическая heartbeat при закрытом транспорте; штатные auth/2FA/roles/подтверждения.
6. Путешествия/Билеты: полные public/admin routes/templates/JS/libs/schema и legal/provider fixture; конкретный ticket-route/контракт, feature-off404, CSRF/rate и redirect-host checks.
7. Полный откат до установки:100% code/config/media/DB/roles/DEFINER/links/runtime/mail/consumers, согласованная закрытая копия, before/after/inverse и отсутствие смешанной ревизии worker/OPcache.

Отдельные пробелы сохранены: QA748 summary no-store=true/private=false; непринятая owner-new-device policy; viewport не равен физическому телефону; COD on_receipt не равен оплаченному vs_orders; прежний rollback6/6 относится к4 файлам без HTTP/DB/mail и без точного времени primary. Синтетическая очистка и target rollback — разные доказательства. Каждый будущий сценарий с записью требует своей DB/datadir/media/profile/spool/locks; read-only проверки могут идти параллельно.

## Неизменные границы

Локальная песочница, очередь DeepSeek, публичный репозиторий, SQL, новые CGI/browser/ACT/ADSRC/GROWTH прогоны, установки и внешние сообщения не использовались. Timeweb, действующие БД, основной домен, настройки, продуктовый код, платёжная и почтовая доставка не изменялись. Все новые материалы расположены только в закрытом reviews/qa74-21-20261206/. Timeweb HOLD.

Первичное измеренное FAIL-свидетельство будущего сценария сохраняется даже тогда, когда последующая ошибка очистки делает общий итог BLOCKED. Статический PASS этого пакета не предрешает будущий результат.
