# QA74-22 — изоляция HTTP, БД, файлов и сети

**PASS — только независимая статическая сверка направления 5. Исполнение ADSRC не проводилось. Допуск запуска: BLOCKED_NEW_CALLER_AV_REQUIRED. Timeweb HOLD.**

Среда проверки: закрытый GitHub connector, чтение точных blobs и вычисление хешей в памяти. Локальная файловая система, shell, Python, CGI, браузер, SQL, Timeweb, публичный репозиторий и DeepSeek не использовались. Проверка завершена 2026-12-06T12:57:07+03:00 (2026-12-06T09:57:07Z).

## Закреплённые входы

| Вход | Ревизия или SHA-256 |
|---|---|
| Кандидат | 869d56919c50f5c4c6a6ab443ed977cff8d6d767 |
| COPY-VikSale | 00d76fdd0c078e675ad673cdfffe02339e819c48 |
| Пакет / независимая приёмка | 7e81ebe21901c57f88ad105d83c39564930d59bd / 306853ce38cafbdbe42bf1355637f7e191c701b5 |
| Закрытый QA74-21 | d934e304c0d1443e8f12bfe553c3606ac7bd3d9b |
| MANIFEST.json | df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202 |
| Проверенный новый caller | f1ac3406b37cf6a62db35a4d62404acfeaa01642 |
| CALLER-FILES.json | fefe83938cde813f97df48fa8ce30d5b33d8fd4985b3df098ecc166fab86cd56 |

Пересчитаны полные байты, SHA-256, Git blob и размеры 16 файлов принятого пакета/приёмки и всех 10 файлов caller; отдельно проверена закрытая нормализованная квитанция базового AV. Вложенный bootstrap workflow совпадает с bootstrap.py байт в байт. Все 2086 прежних blobs сохранены; дельта caller содержит ровно 10 новых файлов в caller/. Активного workflow, ACTIVATE.json и claim в проверенном tree нет. Проверена v2: добавлены строгие AV-ноли suspicious/skipped/errors, installed scanner, exact inventory 10 файлов и byte-exact workflow alias; блоки runtime/environment и cleanup совпадают с v1 байт в байт. Дополнительно к 10 файлам caller имеются 4 новых caller-review metadata; они не исполняются.

## Подтверждённая статическая граница

| Узел | Что проверено | Первичный исходник |
|---|---|---|
| GitHub control plane | Фиксированный private репозиторий и отдельная ветка; API до/после сценария; redirects запрещены; token только в окружении внешнего control plane; askpass не содержит сохранённого token. | [bootstrap.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/f1ac3406b37cf6a62db35a4d62404acfeaa01642/reviews/qa74-22-20261206/caller/bootstrap.py), [caller.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/f1ac3406b37cf6a62db35a4d62404acfeaa01642/reviews/qa74-22-20261206/caller/caller.py) |
| Передача окружения | entry получает явный allowlist без control/git token; фактические Image* пересылаются без подмены; затем sudo env -i. | [entry.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/entry.py) |
| Сеть сценария | Fresh unshare --net отличается от внешнего namespace; до и после требуется единственный lo без внешних/default routes. | [coordinator.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/coordinator.py) |
| HTTP и браузер | Gateway/driver/tunnel слушают 127.0.0.1. Tunnel принимает только штатный вымышленный host:443 и соединяется с loopback. DNS/background flags сохранены. | [linux_flow.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/environment/linux_flow.py), [webdriver.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/webdriver.py) |
| MySQL | Собственные datadir/socket/admin.cnf/logs; no-defaults; свежая БД, отдельный случайный пользователь и CRUD только этой БД; конфигурация содержит literal loopback. | [baseline_shop_runtime.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/environment/baseline_shop_runtime.py) |
| Штатный вход и доставка | Закрытый FIFO receiver, 0700/0600, whitelist роли/получателя/вызова, OTP только в RAM; mail/сетевая отправка PHP отключены. | [mail_receiver.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/environment/mail_receiver.py) |
| Файлы | Уникальный checkout под GITHUB_WORKSPACE; canonical/UID/mode/no-symlink; собственные photo/upload/temp/media и короткие профили; общие родители не chmod. | [photo_support.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/overlay/qa20/photo_support.py), [short_browser_paths.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/runtime/short_browser_paths.py) |
| Очистка | PID/start/UID/group/session/netns и pidfd; unknown даёт BLOCKED. Own Xvfb lock/socket захвачены отдельно, общий /tmp/.X11-unix сохранён. FD-safe удаление только своих подтверждённых ресурсов. | [resource_guard.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/runtime/resource_guard.py) |

Новый caller заменяет FUTURE-REQUEST.json только в собственной временной рабочей копии после проверок и create-only claim; исходный отключённый Git blob и manifest сохраняются. Перед удалением checkout требуется точное восстановление запроса, подтверждение внутренней очистки и публикация разрешённых JSON/обезличенных PNG. Сырые stdout/stderr приложения, mail/OTP, cookies, CSRF и пароль в доказательства не включаются.

Проверки QA74-21 по этим же неизменённым хешам зачтены. Шесть прежних статических замечаний в safety-review отмечены resolved; новых блокирующих замечаний по изоляции в текущем caller не найдено. [Предыдущая независимая квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/safety-review/SAFETY-REVIEW.json).

## Что ещё не измерено

Фактическое состояние нового runner, образ, binary/module hashes, владельцы путей, namespace, маршруты и завершение процессов пока не наблюдались. Эти условия проверяет неизменённый entry/coordinator в единственном будущем запуске. Принятые отдельные CGI 47625804628 и browser 47621420411 не повторялись.

Граница состоит из отдельного сетевого namespace и собственных ресурсов одноразового runner. Отдельный PID/mount namespace, chroot, host-wide firewall или защита от произвольного враждебного кода этим пакетом не заявлены. Исключение token из child environment не является утверждением об изоляции всей памяти и файлов хоста. Запрещённые попытки браузерных фоновых запросов нельзя выдавать за отсутствие самих попыток; требуется отсутствие внешней доставки и соответствующие будущие квитанции.

Базовый AV принят как квитанция владельца: Kaspersky, Valid, базы 06.12.2026 08:55, 12:45:16–12:45:20 МСК; 355 файлов / 649 объектов / 649 OK / 0 обнаружений, подозрений, пропусков и ошибок / код 0. Полный локальный журнал здесь независимо не открывался. [Нормализованная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4fe77e04e70485a42046287a1dfdb3788082a235/reviews/qa74-22-20261206/integration/BASE-AV-RECEIPT.json).

Новые caller/workflow и сопутствующие файлы этой квитанцией не покрываются. Нужна отдельная проверка конечных закреплённых байтов контролирующим Codex. Статический PASS не заменяет AV и не разрешает запуск.

## Контроль попытки и следующий шаг

На 2026-12-06T12:57:07+03:00 отдельная ветка указывает на d934e304c0d1443e8f12bfe553c3606ac7bd3d9b; Actions по ней: 0. Наших ref updates, claim/activation и запусков: 0. В проверенном caller нет автоматического триггера. Сохранены один ADSRC, один multipart, один draft, одна публикация; ACT/GROWTH вне запуска.

Владелец следующего шага — root-интегратор и контролирующий Codex/Игорь Владимирович. Сначала получить отдельную установленную AV-квитанцию для конечного caller и независимую приёмку; затем root сверяет все остальные условия и отсутствие предшествующей попытки. Из этого отчёта ничего не запускать. Timeweb HOLD.
