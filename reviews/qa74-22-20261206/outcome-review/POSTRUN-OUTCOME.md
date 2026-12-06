# QA74-22 — независимая классификация единственной попытки

**Итог ADSRC-01: BLOCKED — INSTALLED_COMPONENT_UNTRUSTED.** Это ранний отказ проверки доверия установленному компоненту; прикладной результат SQL/API/DOM не измерялся и FAIL продукта не установлен.

Проверяющий: /root/qa22_outcome. Сверка 2026-12-06T13:36:22.000+03:00, private GitHub и хеширование в памяти. Новых сценариев или диагностик этот проверяющий не запускал.

## Фактический запуск

| Поле | Подтверждённое значение |
|---|---|
| GitHub run / attempt | 47638566450 / 1, push, completed/failure |
| Run created/started | 06.12.2026 13:27:48 МСК |
| Run updated | 13:28:06 МСК; это updated_at, не отдельное поле completed_at |
| Job | 146047406008, 13:27:51–13:28:05 МСК, failure |
| Код | 2, подтверждён actual job log и caller_exit |
| Activation/head SHA | 7c3a112f07ef2053a140a1910f075498dda404a8 |
| Фактический образ | ubuntu24 / 20261129.29.1 / Linux / X64; четыре поля совпали с ожиданием |
| Принятый кандидат | 869d56919c50f5c4c6a6ab443ed977cff8d6d767 |
| Runtime launches / entry calls | 0 / 1 |

[Run](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47638566450) · [Caller primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-CALLER.json) · [Bootstrap cleanup](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-BOOTSTRAP.json)

Безопасный фактический журнал: в 10:28:04.2008199Z bootstrap сообщил BLOCKED, INSTALLED_COMPONENT_UNTRUSTED, caller_exit=2, owned_checkout_removed=true, receipt commit6eab…. В 10:28:04.2136184Z записано: **Process completed with exit code 2.**

Проверена цепочка родителей: activation7c3a… → claim a84cfaa9b2c344dbe9d9a35f2a98b3e9c18adb95 → caller result e9a7cbbbfab8fcd466d6bfe36d5b39987bb07064 → отдельная bootstrap receipt6eabfed015fbd2bfc9bb6cae13fc425edff36e33.

## Где произошла остановка

Точный entry.py на activation SHA совпал с принятым: SHA256269c06123ac9e329b77e46ec3fffd89e23299c20a576dd987f00600f05151322. component_paths() проверяет14 установленных инструментов. Исходные alternatives могут быть симлинками; после разрешения пути canonical target и его предки должны иметь UID0, не быть симлинками и не иметь group/world-write (mode &022 =0).

Причина не содержит имени инструмента, пути предка, фактического UID/mode или конкретного нарушенного условия. **Какой компонент не прошёл, по сохранённым первичным данным неизвестно.** Нельзя подставлять догадку о ChromeDriver, PHP или другом инструменте. Это также не установленное несовпадение версии: команды чтения версий после component_paths не достигнуты.

В наборе источника: php_cli, php_cgi, mysql, mysqld, openssl, chrome, chromedriver, python, sudo, unshare, Xvfb, xvfb-run, xauth и ip (последний через shutil.which с закреплённым PATH). Точные configured paths приведены в JSON.

## Почему нет entry и native JSON

В entry переменная out первоначально None. component_paths вызывается до создания future-results/request_id и до coordinator Popen. Finally пишет QA7421-ENTRY.json только при существующем out. Поэтому именно этот ранний отказ сохраняется как bounded stdout, перехваченный caller; отсутствие QA7421-ENTRY.json, QA7421-EXECUTION.json и native JSON/PNG соответствует достигнутой фазе.

Tree итогового6eab… действительно содержит только claim и два QA7422 JSON; caller.primary_files пуст. Это не потеря уже измеренных SQL/API/DOM. Multipart, draft, publish, native login, SQL, П59 API/DOM и браузер не достигнуты: количество операций0 следует из точного control flow и measured runtime_launches=0, а не из выдуманных SQL-снимков.

## Попытка, очистка и AV

Claim фиксирует consumed_even_if_blocked=true и actual run47638566450. В ветке найден ровно один Actions run attempt1. **Разрешённая попытка израсходована; повтор этого ADSRC не допускается.**

Caller подтвердил восстановление точных исходных bytes FUTURE-REQUEST и runtime_cleanup_confirmed=true. Bootstrap подтвердил checkout_created=true и owned_checkout_removed=true. Внутренние DB/CGI/browser/profiles не создавались; их остановка или удаление не выдаются за измеренный PASS. Подтверждена очистка реально созданного внешнего checkout.

NEW AV теперь закрыт: прочитана CLEAN квитанция2dec93ec7921f4010dc5533b99f7037e90ae6868/antivirus/AV-RECEIPT.json, SHA6bc14be103b28977ea3ad241ae205e5d8ae2831e9430bf3326273dc51811df19. Kaspersky CLI21.27.6.532, подпись Valid,10/10 OK,exit0, обнаружения/подозрения/пропуски/ошибки0,13:20:10–13:20:12 МСК. Это подтверждённая квитанция владельца; сырой локальный AV-журнал здесь не читался. Антивирус новых исходников не являлся подтверждением владельцев установленных системных бинарников.

Все2086 прежних blobs, окончательные10 caller-файлов и byte-identical workflow alias совпали. Предыдущий OUTCOME-REVIEW с MISSING_NEW_AV остаётся исторической статической записью; данная послепрогонная квитанция фиксирует последующее закрытие AV и новый фактический блокер.

## Минимальный следующий вход

Отдельная **read-only квитанция метаданных14 установленных компонентов**: configured path, фактический ip resolution, canonical target, lstat kind/UID/GID/mode/symlink каждого проверяемого предка, конкретный failed predicate, actual image и время. Владелец следующего шага — root в отдельно определённом диагностическом объёме.

Этот вход не требует повторять ADSRC, SQL, multipart, draft, publish или запускать браузер/CGI. Установки, подмена компонентов, chmod/chown и ослабление trust guard не предлагаются. В текущей проверке metadata-диагностика не запускалась. **Timeweb HOLD; ACT и GROWTH вне запуска.**
