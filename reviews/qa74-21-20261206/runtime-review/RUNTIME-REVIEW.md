# QA74-21 — независимый контракт среды ADSRC

**PASS сверки исходных квитанций и runtime-контракта; OPEN сверки ещё не переданного собранного манифеста. Новый прогон не выполнялся. Timeweb HOLD.**

Сверка: **06.12.2026 11:23:32 МСК**, только закрытый GitHub и статический анализ в памяти Chat. База **529fb291db956c50b9224a376fd049ed77b1b5e1**, кандидат **869d56919c50f5c4c6a6ab443ed977cff8d6d767**, COPY **00d76fdd0c078e675ad673cdfffe02339e819c48**. Ни локальная песочница, ни публичный репозиторий, DeepSeek, SQL или браузер не использовались.

## Принятые доказательства

Побайтно перечитаны и независимо вычислены SHA256 и Git blob для **20 входов**; все совпали с возвращёнными GitHub blobs. **18/18** сопоставлений квитанций — PASS. [Полная опись и проверки](INPUT-PINS.json).

| Доказательство | Сохранённое измерение, МСК | Хеш |
|---|---|---|
| CGI PASS47625804628, private QA20 copy11719B | 06.12 11:02:36.074088–11:02:36.671641 | SHA256 e006217acdcc34afb97b3c4881354134648e6a59fd80a514a327677ff659533b; blob88739ae9fa26d8aebd330eac76be712fc9137747 |
| Derived CGI gate2444B | Выведен из предыдущей квитанции, не новое измерение | SHA256 ab553aa2d07b76fec112ec381d80fd6dfacd5d44fa0a48e322d573829944d31d; blobd735621cef303ebcf21d72f597ee2dbbca9580c3 |
| Shared profile1737B | Тот же профиль capability/будущего native CGI | SHA256 b2bc7681d4a80f5de4cd130792f13ddb331c849c06a248b2abc34ba11066e7a7; blob9e8d4d07d271167346c5c02822c45fa71b957f62 |
| Browser PASS47621420411, primary22018B | 06.12 10:09:22.327000–10:09:26.015255 (coordinator) | SHA2565fc20f34e5fb39e7d0af9d50fdee6dc1d55d89bd95df5b8890d62e806ee7f3a8; blob88325563d1be8df7702fcb1f391289f4d5e260b5 |

CGI прочитан по [закрытой первичной копии](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/integration/primary/CGI-CAPABILITY.json). Браузер прочитан по [закрытому result commit278f19f…](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER.json); его persistent-results путь отсутствует на main529, поэтому путь не подменён сводкой.

## Точные значения для манифеста

| Составляющая | Контракт |
|---|---|
| Runner | label ubuntu-24.04; **ImageOS ubuntu24 / ImageVersion20261129.29.1 / RUNNER_OS Linux / RUNNER_ARCH X64**. Реальные значения передать через очищенное окружение; отсутствие или несовпадение — BLOCKED. |
| CGI | **/usr/bin/php-cgi8.3, PHP8.3.6, cgi-fcgi**, -n, без host/scanned ini; SHA256 **01ab71dd9167c05d9dd7ae807f5be944bc8627592d712956b4d2be61d25844a7**. |
| GD | **/usr/lib/php/20230831/gd.so, GD2.3.3**; SHA256 **914b602acbdf73b123f86f6e30abb1c8815c56651efd8c9c1a13a93d1e82b050**. Семь baseline .so закреплены отдельно в контракте. |
| Профиль | pdo,mysqlnd,pdo_mysql,mbstring,ctype,fileinfo,iconv плюс существующий gd.so; исходные disable_functions, allow_url_*0 и sendmail=/bin/false; **CGI timeout22s**. Native observer/open_basedir из тестовой обвязки сохраняются. |
| Лимиты | Измерены upload2MiB/post8MiB/max20; native10MiB и gateway65536B не повышать. Выбранные PNG99B/multipart263B подходят. Проверка верхних границ/HTTP multipart ещё не выполнялась. |
| Браузер | **/usr/bin/google-chrome и /usr/bin/chromedriver, 158.0.8127.88**; headed Xvfb, webdriver=true, без UA override. webdriver.py18998B SHA256 **4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d** неизменен, transport timeout50s. |
| Поддержка | Python3.12.3, OpenSSL3.0.13 30Jan2024; только уже установленные unshare/ip/xvfb-run/Xvfb/xauth/sudo. |

Исторические SHA бинарников Chrome/ChromeDriver **не измерены** в принятой квитанции; манифест не должен выдумывать их. Исторический CGI SHA до QA20 также неизвестен. Совпадение образа, пути и версии не доказывает одну физическую VM. CGI capability работал uid1001, browser diagnostic — uid0; будущая исходная ADSRC-обвязка требует root в одноразовой VM. Эти identity различаются и относятся к своим контурам.

## Принадлежность коротких путей

Сохранить **QA7417_OWNED_ROOT=/tmp/qa743-shop-qa7417-owned-*/runtime**, вложенный qa7417-runtime-* и ограничение observer на /tmp/qa743-shop-…/qa746.json. Штатные schema/observer guards не ослаблять. XAUTHORITY должен оставаться каноническим root-owned0600 файлом под этим runtime с закрытыми родителями.

Для каждого customer/staff нужен отдельный короткий каталог браузера со всеми родителями0700, без существующего профиля/симлинков. Длина UTF-8 **TMPDIR≤32B, profile≤40B**, TMPDIR равен Browser.private, profile — его собственный /profile. До создания и после сессии проверять владельца и реальный путь. Удалять только свои подтверждённые каталоги после остановки/reap своих процессов; неизвестная identity или оставшиеся процессы означают BLOCKED.

Переименовать весь PHP-root в короткий нельзя: это нарушает исходные guards. Принятый QA19 diagnostic driver_launch.py имеет отдельный q19-regex и включает сырой ALL-журнал; ADSRC не обязан его импортировать. Достаточны неизменный webdriver с OFF/dev/null и проверенная короткая привязка. Chrome flags,50s,нативные признаки браузера сохраняются.

## Найденные до сборки несовместимости

1. Старый coordinator теряет четыре Image* поля при очистке env. Нужно передать фактически считанные и проверенные значения outer→namespace→worker, без константной подстановки отсутствующих значений.
2. Старый ZIP extractor выставляет0400 всем файлам и не задаёт закрытый режим всем родителям. QA20 validate_gate требует package0700, preflight/fixture files0600; это нужно согласовать в новой сборке.
3. Старые browser-customer/browser-staff под длинным PHP-root вызывают прежний риск Unix socket path. Нужен отдельный короткий owned subtree и соответствующая очистка.
4. QA19 diagnostic adapter связан с q19 путями и не является обязательной частью будущего native ADSRC.

Все четыре пункта переданы единственному автору сборки; чужие рабочие файлы не редактировались. Точные исходные linux_flow.py и observer взяты из reviews/qa74-8-20261206/runtime/package/environment/, хеши совпадают с QA17 FROZEN-PACKAGE. Ветка revisions/002/linux_flow.py имеет другой SHA и не подставлена.

## Граница вывода и следующий шаг

[Машиночитаемый runtime-контракт](RUNTIME-CONTRACT.json) фиксирует значения и условия остановки. Подтверждён только **статический контракт среды**, не работоспособность всего ADSRC. После получения пакета независимый reviewer должен перечитать его exact commit, манифест и координатор, проверить все перечисленные привязки и новую область записи. При несовпадении — BLOCKED; установки, fallback версии и повтор диагностики не допускаются.

Новых запусков0, SQL0, внешних обращений0, Timeweb0. **Timeweb HOLD.**
