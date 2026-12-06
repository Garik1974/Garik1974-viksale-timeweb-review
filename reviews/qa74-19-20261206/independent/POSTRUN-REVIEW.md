# QA74-19 — независимая сверка единственного запуска

**Сверка PASS; фактическая браузерная диагностика PASS.** Проверено 2026-12-06T10:11:42.538591+03:00 МСК.

Run [47621420411 / attempt1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47621420411); execution `1e6434f8c8dfd6d5cea61b1628888e766e2afb31`; result `278f19f41588522ce85da10ac56d43cb6b7b3c88`; preparation `82548abddf4549292bdc46b7cbaec9dd94eaac0b`. Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; COPY `00d76fdd0c078e675ad673cdfffe02339e819c48`.

Среда: отдельный GitHub Actions Ubuntu24/image20261129.29.1, Linux/X64, установленный Xvfb, Chrome/ChromeDriver158.0.8127.88, Python3.12.3, OpenSSL3.0.13. Coordinator **2026-12-06T10:09:22.327000+03:00–2026-12-06T10:09:26.015255+03:00**, worker **2026-12-06T10:09:22.544200+03:00–2026-12-06T10:09:25.941375+03:00**.

## Первичные доказательства

Все9 прочитанных Git blobs проверены независимо. Все6 файлов PERSISTENCE_MANIFEST, **34076B**, совпали по размеру и SHA256; artifact_only/excluded0. Входные SHA4/3 совпали с ранее проверенным request/пакетом; после запуска входы неизменны. Worker/coordinator/dispatcher/summary/Actions согласованы:PASS/exit0/completed-success. Один workflow, один attempt, один worker, одна session.

- [PERSISTENCE_MANIFEST.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/PERSISTENCE_MANIFEST.json), 1642B, SHA256 `0e4372cb1d3efb2f08c5b8c43c0f946c4cc010272ad94bfa3ae5533346cfa73e`.
- [QA7419-BROWSER.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER.json), 22018B, SHA256 `5fc20f34e5fb39e7d0af9d50fdee6dc1d55d89bd95df5b8890d62e806ee7f3a8`.
- [QA7419-BROWSER-EXECUTION.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER-EXECUTION.json), 3833B, SHA256 `baa1a495138f33bd291d82bc52974230859bbe17a092ba5f3f0136077b497f81`.
- [QA7419-BROWSER-PHASES.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER-PHASES.json), 4379B, SHA256 `b76d8330c7a44b362a4daea6eb3b035b8d4199586c0478f93930c6b586808263`.

## Фазы

|Фаза|Исход|мс|
|---|---|---:|
|CHROMEDRIVER_SPAWN|PASS|18.698|
|WEBDRIVER_NEW_SESSION|PASS|1560.227|
|CDP_Network_enable|PASS|112.26|
|CDP_Network_setCacheDisabled|PASS|12.702|
|CDP_Network_setBypassServiceWorker|PASS|12.685|
|CDP_Page_addScriptToEvaluateOnNewDocument|PASS|7.101|
|CDP_Emulation_setDeviceMetricsOverride|PASS|206.411|
|OWN_EMPTY_PAGE_NAVIGATION|PASS|103.26|
|OWN_EMPTY_PAGE_DOM|PASS|24.413|
|WEBDRIVER_DELETE_SESSION|PASS|98.253|

Readiness: две краткие URLError при старте, затем ready=true. Единственный POST/session **1560.227мс**, штатные пять CDP и загрузка/DOM прошли. Final active phase DELETE_SESSION соответствует очистке; последняя функциональная фаза OWN_EMPTY_PAGE_DOM.

Собственный HTML103B сохраняет прежний SHA и контрольный titleQA7418_EMPTY. DOM exact: bodyChildren0/bodyTextLength0, свой host/path, webdriver=true, ChromeUA=true, headlessUA=false. Одна загрузка страницы, отказов собственному HTTP0.

Измерены runtime30B, browser TMPDIR32B, profile40B. До session и после session подтверждены uid0,0700,canonical,no-symlink в используемой цепочке; XAUTHORITY0600 со своим родителем. Версии/Chrome flags/timeouts сохранены.

## Изоляция, журнал и очистка

Namespace толькоlo, внешних маршрутов0; proxy принял2 соединения к своему loopback и **отклонил4 других попытки**, наружу переслано0. Чистое окружение:LANG/LC_ALL/PATH/PYTHONDONTWRITEBYTECODE. Product/SQL/Timeweb/уведомления/платежи/установки0; ACT/ADSRC/GROWTH не повторялись.

Безопасная проекция rawlog222300B, SHA256`49b8d1b766af04c581851f378ce62a872039b806a65c3e0e1f5ecbb5e1904972`. Byte scan не усечён, но **список событий достиг лимита80**: он не является полным перечислением всех событий журнала. Rawlog не экспортирован. Записаны успешные InitSession response и DevTools responses; функциональный PASS основан на командах/DOM/exit/cleanup.

Очистка **PASS**: Browser group отсутствует, TLS остановлен,206 собственных descendants удалены, осталось0; fd-safe rmtree и повторный scopecheck прошли. Namespace residual/forced/remaining0/0/0, Xvfb lock/socket отсутствуют, root/package/runtime удалены, rawlog/key/profile удалены. Driver exit−15 — собственный SIGTERM при штатной очистке; worker/coordinator exit0. Output-файлы возвращены владельцу output-каталога.

Actions artifact15975498010:8669B, API digest`d197532badff4c81b8f1eb60b4dea7f7654b2d1e7f06e394753151d99cd645c6`; metadata проверены, архив отдельно не скачивался. Все первичные файлы доступны в GitHub и прочитаны напрямую.

Поля capabilities.browser_launched=false и RUN_STATE.dispatch_report_available=false относятся соответственно к prelaunch-проверке установленных инструментов и отсутствию generic dispatcher filename; они не отрицают подтверждённую session/собственную custom primary.

Старые QA18/QA17 BLOCKED сохранены, принятый ACT не повторялся. **Этот PASS закрывает только узкую браузерную диагностику; ADSRC/GROWTH/выпуск не закрываются. Timeweb HOLD.**
