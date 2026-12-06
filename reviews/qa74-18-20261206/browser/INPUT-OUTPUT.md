# QA74-18 — контракт одной диагностики браузера

Состояние подготовки: **PASS (статическая проверка)**. Диагностический запуск здесь не выполнялся. Запуск и публикация результата принадлежат root. Полный ADSRC-01, ACT-01, GROWTH-01 и SQL отсутствуют в пакете.

## Вход

Три исполняемых входа, закреплённые SHA-256 в `MANIFEST.json`:

1. `diagnostic.py` — координатор и один worker.
2. `driver_launch.py` — exec-адаптер установленного `/usr/bin/chromedriver`; единственное изменение аргументов драйвера — включение диагностического журнала в своём временном каталоге.
3. `webdriver.py` — неизменённые байты исходной обвязки QA74-17; SHA-256 `4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d`.

Продукт, исходные архивы приложения, фикстуры, MySQL/PHP, пароли, данные пользователей и настройки Timeweb пакету не передаются.

Внешний dispatch обязан до единственного вызова:

- сверить checkout SHA, SHA трёх файлов и собственный SHA;
- проверить установленную среду QA74-17 без установок: Ubuntu24/image `20261129.29.1`, Linux/X64, Python `3.12.3`, Chrome и ChromeDriver `158.0.8127.88`, OpenSSL `3.0.13`; существующие `ip`, `unshare`, Xvfb, xvfb-run, xauth;
- создать **пустой отдельный** каталог вывода `0700`, принадлежащий публикующему runner;
- создать свежий network namespace через существующий `sudo -n env -i ... unshare --net`; в argv передать namespace внешнего dispatch;
- передать только чистые `PATH`, `LANG`, `LC_ALL`, `PYTHONDONTWRITEBYTECODE`; не передавать GitHub/ACTIONS/TOKEN/SECRET.

Интерфейс координатора внутри уже созданного namespace:

```text
/usr/bin/python3 -I -B <package>/diagnostic.py
  --out <absolute-empty-output-directory>
  --commit <40-hex-execution-checkout-SHA>
  --outer-netns <outer-dispatcher-network-namespace>
  --chrome /usr/bin/google-chrome
  --chromedriver /usr/bin/chromedriver
  --ip <existing-absolute-ip-path>
  --xvfb-run /usr/bin/xvfb-run
```

`--worker` является внутренним интерфейсом координатора; отдельно его не вызывают. Координатор сам проверяет новый namespace, включает только `lo` и отвергает внешние интерфейсы/маршруты. Worker запускается один раз под существующим `xvfb-run -a -s '-screen 0 1280x900x24 -nolisten tcp'`; создание W3C-сессии не повторяется. Worker ограничен 180 секундами; внешний dispatch — 240 секундами. 50-секундный transport timeout исходного WebDriver сохранён.

## Сохраняемая семантика

Временной корень создаётся заново; имя-префикс, длина случайного суффикса и вложенность сохранены по QA74-17:

```text
/tmp/qa743-shop-qa7417-owned-<8>/runtime/qa7417-runtime-<8>/browser-customer
```

Это новый принадлежащий диагностике каталог, а не каталог старого запуска. `TMPDIR` ChromeDriver/Chrome равен `browser-customer`; profile находится в его дочернем `profile`. Длины путей записываются без случайных компонентов. Никакого сокращения пути в данном baseline-запуске нет.

Конструктор Browser, Chrome flags, `pageLoadStrategy=eager`, тайм-ауты 45000/25000/0, headed-дисплей, native `navigator.webdriver`, user-agent, порядок пяти CDP-команд, proxy allowlist и SPKI-ограничение остаются исходными. Унаследованный `--no-sandbox` относится только к одноразовому изолированному runner; новых ослаблений фильтров нет. Нет скрытия автоматизации, headless-режима, повторного профиля, fallback-флагов или обхода согласия/авторизации.

Отличия диагностики явно записаны в результате: инструментирование границ WebDriver-команд; журнал ChromeDriver; собственная пустая TLS-страница вместо продукта. Существующий OpenSSL создаёт одноразовый локальный ключ/сертификат. CONNECT допускает только прежний синтетический хост `qa746-shop.example.test:443`, направляемый в собственный IPv4 loopback server. Kernel namespace не содержит внешнего интерфейса. Страница содержит пустой body, постоянный title и не содержит внешних ресурсов; только `/__qa7418_blank.html` возвращает страницу, `/favicon.ico` — пустой 204. Остальные пути не являются приложением.

## Фазы и критерий

Последовательно фиксируются spawn, readiness, `POST /session`, `Network.enable`, `Network.setCacheDisabled`, `Network.setBypassServiceWorker`, `Page.addScriptToEvaluateOnNewDocument`, `Emulation.setDeviceMetricsOverride`, переход на пустую страницу, DOM-чтение и удаление сессии.

Для каждой команды сохраняются UTC-время начала/конца, длительность, method, ограничение времени, статус и безопасный класс ошибки. Не сохраняются URL WebDriver-сессии, ID сессии, payload запросов, полные ошибки или capabilities. Временный readiness-отказ остаётся в журнале своей попытки и не подменяет итоговую причину. Первая содержательная ошибка сохраняется отдельно от последующей очистки.

**PASS** требует единственной сессии, прохождения всех фаз, ровно одного GET пустой страницы, точного DOM (`QA7418_EMPTY`, пустой body, нужный синтетический host/path, `navigator.webdriver === true`, обычный Chrome UA без HeadlessChrome), отсутствие отвергнутых собственным сервером запросов и подтверждённую очистку. Расхождение DOM — **FAIL**. Инфраструктурная ошибка/тайм-аут, нарушение входных условий, неполная очистка — **BLOCKED**. PASS этой диагностики не означает PASS ADSRC-01.

## Выход и очистка

Разрешены только:

| Файл | Назначение |
|---|---|
| `QA7418-BROWSER.json` | Первичный результат worker: фазы, negotiated versions, безопасная проекция driver log, DOM и очистка |
| `QA7418-BROWSER-PHASES.json` | Перезаписываемый безопасный checkpoint перед/после команды; позволяет определить фазу при внешней остановке |
| `QA7418-BROWSER-EXECUTION.json` | Координатор: namespace, версии, SHA входов/primary, exit/status, количество запусков, namespace/путевая очистка |

Координатор проверяет exact allowlist/regular file/no symlink/JSON/revision/размер ≤200000 и возвращает владельцу каталога ownership только этих файлов; ownership каталога не меняет. Внешний dispatch дополнительно выполняет свою рекурсивную проверку безопасного JSON до публикации.

Сырой лог остаётся внутри `browser-customer`, в результат попадают только ограниченные метки известных событий, номера строк, время драйвера, длина/хеш просканированного фрагмента и номера неклассифицированных ERROR-строк. Текст сообщения, аргументы, session IDs, TLS SPKI, окружение и пути не экспортируются.

Удаляются сессия, принадлежащая Browser группа процессов, TLS-сервер, одноразовый ключ, профиль и все runtime descendants. Координатор проверяет уход Xvfb lock/socket для собственного дисплея, затем считает и очищает оставшиеся процессы только своего network namespace и удаляет собственный корень. Любой emergency residual/forced kill/неудалённый runtime понижает итог до BLOCKED. Системные/чужие каталоги и процессы не очищаются.

Коды завершения: `0=PASS`, `1=FAIL`, `2=BLOCKED`. stdout координатора содержит только status/count/installations. Сырое stderr и сырые журналы не публикуются.

## Проверка совместимости интеграции

Прочитаны, но не изменены root-файлы `qa74-18/integration/dispatch.py` и `workflow.yml`. CLI, 3-file output allowlist, root/runner ownership, fresh netns, 240s outer bound и 4-file request pins (с включением root dispatch) совместимы. Код не исполнялся; проверены AST и SHA. Решение о запуске принимает root после независимого ревью.
