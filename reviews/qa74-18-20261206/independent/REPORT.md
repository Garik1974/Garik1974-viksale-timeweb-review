# QA74-18 — независимая сверка

**Итог сверки: PASS. Фактический диагностический прогон: BLOCKED. Timeweb: HOLD, закрыто 0 из 6 условий.**

Проверка подготовки выполнена 06.12.2026 в 09:41:27 МСК; удалённые байты перепроверены в 09:43:34 МСК. Первичные результаты нового запуска сверены 2026-12-06T09:46:08.443311+03:00. Среда этой проверки — чтение GitHub и локальный пересчёт хешей; ревьюер не выполнял браузер, SQL, приложение, установку либо запись в GitHub/Timeweb. Его область записи — только `qa74-18/verify/`.

## Версии и сохранённые результаты

Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`, эталон COPY-VikSale `00d76fdd0c078e675ad673cdfffe02339e819c48`. Пересчитаны все исходные 141 файла: дерево `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`. Восемь прежних оригинальных дополнений ADSRC совпадают по размеру, SHA-256 и Git blob; расширение149 даёт `c82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9`. Несовпадений0. Одна синтетическая media-фикстура считается отдельно; это150 runtime-файлов QA17, а не новый установленный продукт.

| Исторический результат | Фактическое наблюдение МСК | Сохранённый статус |
|---|---|---|
| [QA11, run47589083488](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/32b96349b3347dbe5dbddfa05fefaa7f9a1af3ce/persistent-results/47589083488/QA7411-EXECUTION.json) | 06.12,03:41:34.113173–03:41:57.282573 | BLOCKED / ACT_METRIC_CHANGED_DURING_CAPTURE |
| [QA12, run47595589351](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/QA7411-EXECUTION.json) | 06.12,04:56:09.492876–04:56:32.516098 | PASS; accepted ACT unchanged |
| [QA17, run47613284132](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-EXECUTION.json) | 06.12,08:29:21.716556–08:30:20.735295 | BLOCKED; первый Browser до входа/публикации |

Первички перечитаны по неизменным ссылкам; Git blob и SHA пересчитаны. Ни один старый исход не переписан. ACT не повторялся.

## Единственная диагностика QA18

Prep `d075da854109c21cbc5eb6abaf80d02f63d6a36f`, execution `6e2dc311522e8305cd711ef172ac9b3177df3975`, run **47619294827 / attempt1**, workflow442735486, job145986490601. Первичный result commit **`c53c182875c8bd8c999e2400a143ebfd22b81919`**. Coordinator: **09:43:15.651346–09:44:07.738945 МСК**; worker:09:43:16.424126–09:44:07.681401.

Среда: ubuntu24/image20261129.29.1, Linux/X64; Chrome и ChromeDriver158.0.8127.88, Python3.12.3, OpenSSL3.0.13, существующий Xvfb. Все версии точно совпали с QA17. Свежий kernel network namespace: только lo, внешних маршрутов0; дочернее окружение содержит только LANG/LC_ALL/PATH/PYTHONDONTWRITEBYTECODE.

Spawn PASS; readiness достигла ready=true после6 кратких URLError при старте. **Одна** попытка `POST /session` завершилась `TimeoutError` за **50049.439мс**. Фаза — **WEBDRIVER_NEW_SESSION**, код worker/coordinator2. Driver exit−15 означает его остановку собственной очисткой. Это BLOCKED инфраструктурной диагностики; красный workflow не является FAIL приложения.

Безопасный журнал5270B, SHA-256 `59e620084f429b09ea3c0747969499e3ecfbf99f1f1b4e32c3b66a93e4c2492d`, содержит DRIVER_STARTED, INIT_SESSION_COMMAND, CHROME_LAUNCH_RECORDED, внутреннюю DEVTOOLS_COMMAND и **UNIX_DOMAIN_SOCKET_PATH_TOO_LONG на строке91**. TMPDIR длиной86B, profile94B. Пять последующих CDP-команд обвязки, переход и DOM пустой страницы не достигнуты. Сам Chrome был запущен; утверждать обратное нельзя.

Cleanup PASS: browser group ушла, TLS остановлен,26 собственных descendants удалены, осталось0; namespace residual/forced/remaining0; собственные Xvfb lock/socket отсутствуют; runtime и package удалены. Raw log, TLS-ключ и профиль не опубликованы. Product requests/SQL/Timeweb/внешние уведомления/платежи/установки0.

[Primary worker](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-BROWSER.json) · [Coordinator](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/QA7418-BROWSER-EXECUTION.json) · [Persistence manifest](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c53c182875c8bd8c999e2400a143ebfd22b81919/persistent-results/47619294827/PERSISTENCE_MANIFEST.json).

Шесть опубликованных файлов,18235B, совпали с manifest по размерам/SHA-256 и с GitHub по Git blob. Coordinator→worker и dispatch→coordinator bindings, request→input hashes, input after hashes, статусы и exit согласованы. Artifact15974439119,6978B; API digest `sha256:33967ee20e709c785b0a7fb2a0c01b022028b01433ad68e197b015e7be661d00` — проверена метаинформация, архив отдельно не скачивался.

**Следующий владелец: root/исполнитель тестовой обвязки.** Минимальная правка — отдельный короткий принадлежащий запуску TMPDIR для Chrome/ChromeDriver, с той же проверкой принадлежности и очисткой. Код продукта, Chrome flags, фильтры, native webdriver и сеть сохраняются. Исправление ещё не проверено; в этом этапе второго запуска нет. Новый лог локализует текущий сбой, но не восстанавливает задним числом отсутствующий QA17 driver log.

## TW-02–TW-06

[Матрица](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json) составлена06.12 в02:02:45.838167МСК по сохранённым первичным квитанциям. Новых наблюдений Timeweb в текущей проверке0. Во всех строках documentation reconciliation PASS, **target status BLOCKED**.

| Условие | Имеющееся наблюдение | Точный незакрытый вход и владелец |
|---|---|---|
| TW-02, Доска | CLI grants05.12,19:16:25.892500; DB UI22:09:13.695 | Оператор/хостер: actual web→loader→role→principal→literal schema; own roles/grants/DEFINER scope. Известный underscore wildcard не доказывает literal isolation. |
| TW-03, Магазин | Static factory05.12,20:10:41.886816, DB inputs20:16:18.671954, UI22:12:35.145 | Владелец+оператор: назначение P55/P59 vhost, текущий tree отдельно от будущего кандидата, actual factory/roles/root/include/link boundary и after manifest. |
| TW-04, фоновые потребители | Cron UI05.12,22:09:40.558; GitHub registry06.12,01:59:32–02:00:04 | Владелец+хостер: полный/авторитетно нулевой scope cron/services/DB events/manual/external/queues; runtime/DB/mail binding каждого active consumer. |
| TW-05, закрытая почта | Mail UI05.12,22:11:25.209 | Оператор: effective customer/staff caller→purpose→policy→closed receiver, exact synthetic allowlist и deny до транспорта, все relay/forward/queue/retry/bounce/fallback/alert/chief/SMS paths. Писем не отправлять. |
| TW-06, выпуск/откат | Backup UI05.12,22:10:30.433 и22:10:54.749 | Владелец+оператор: полная before-опись, ID/время/согласованность/coverage существующей закрытой копии, finite after и обратный порядок включая worker/OPcache. Восстановление не запускать. |

TW-03 исторически содержит старый140-файловый кандидат34fd008…/62e639…; это не подтверждение нынешнего141-файлового869d569… на Timeweb. TW-04 исторические13 workflows не равны нынешнему16+1 inventory песочницы и не доказывают охват Timeweb. Для допуска должны появиться новые target receipts с правильными версиями; переписывать старые квитанции нельзя.

## Что допустимо параллельно

Одновременно возможны чтение immutable source/hash/route contracts, проверка метаданных существующих квитанций, проектирование схемы фото/ролей и GROWTH consent/cron/fixture, а также browser-only диагностика без SQL в отдельном namespace. Каждый исполнитель сохраняет отчёт в своей области.

Следующий ADSRC и следующий GROWTH должны получить разные новые синтетические БД/datadir, временные файлы и профили; GROWTH дополнительно отдельные spool/lock. Общая БД с записью или общий spool между сценариями не допускаются. Реальные оплаты, доставка, внешние уведомления и изменения Timeweb в этот этап не входят.
