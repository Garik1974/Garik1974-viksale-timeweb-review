# QA74-10 — отдельный кандидат с оригинальным canonical favicon

**Кандидат подготовлен: добавлен ровно один оригинальный файл, прежние 140 native-файлов сохранены побайтно.** Новый кандидат содержит 141 файл, SHA-256 дерева — `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`. Браузерная квитанция будет отдельным результатом узкого root-owned прогона; подготовка исходников не объявляется runtime PASS.

Источник и публикации повторно сверены 06.12.2026 в **02:37:26 МСК** (05.12.2026 23:37:26 UTC). Владение этого направления ограничено `qa74-10/favicon/`; remote-прогоны, общую среду и публикацию ведёт root.

## Точная добавка

| Поле | Закреплённое значение |
|---|---|
| Репозиторий | `Garik1974/COPY-VikSale` |
| Коммит | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Родной путь | `assets/img/favicon/favicon.ico` |
| Размер | 7 522 байта |
| SHA-256 | `f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684` |
| Git blob | `7de9cb3ff98de76a6ff374386a2e977e66898b6e` |
| Overlay | [candidate/assets/img/favicon/favicon.ico](candidate/assets/img/favicon/favicon.ico) |

Байты заново получены через подключённый GitHub по [точному источнику](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/assets/img/favicon/favicon.ico); base64 декодирован, размер, SHA-256, Git blob и ICO-структура проверены. Внутри — три PNG 16×16, 32×32 и 48×48; offsets/границы корректны. Никакой переработки изображения не было.

Свежими чтениями @`c29b64f74c22d48e76c36bba3b5cb381f42616b5` сверены QA749 favicon contract, appearance SOURCE-PINS/REPORT и общий QA74-9-REPORT; опубликованные тела совпали с локальными. Список remote pins — [SOURCE-PINS.json](SOURCE-PINS.json).

## Сохранение базового кандидата

База — опубликованный QA748 manifest @`34fd008722d29e4439fcf76f853f04951302b502`, SHA-256 `1b10df0cf61031d0d350b2a62bf33915c9f73ee71656148f5553dc24bf2ac404`, native tree `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`.

В памяти восстановлены FULL136 и шесть ранее принятых QA748 изменений. Все 140 строк совпали с закреплённым manifest, его tree hash воспроизведён. После добавления favicon каждое из прежних 140 тел побайтно совпало с базой; замен и удалений нет. Квитанция — [BASELINE-PRESERVATION.json](BASELINE-PRESERVATION.json).

[Новый CANDIDATE-PINS.json](candidate/CANDIDATE-PINS.json) сохраняет совместимость с прежним source loader: поле `changes` содержит семь cumulative изменений относительно FULL136, включая шесть уже принятых. **QA7410-only delta от QA748 — ровно одна строка в `qa7410_changes`**, добавление favicon. При сборке root сохраняет прежние шесть overlay-файлов из QA748 и добавляет этот один файл. Принятые PHP/JS, CSS, роли, политика, маршруты и фикстуры не изменяются этой добавкой.

## Родной потребитель и проверка

Принятый `lib_layout.php` уже содержит `rel=icon`, href `$basePrefix . assets/img/favicon/favicon.ico`, sizes `48x48`. Его SHA-256 `6a5ffd04fcf913d986b8cffc618a7e97735cd1806036eee76d3250afdfde5579` сохранён. Гостевой `/market/` проходит принятый `VsPublicBrowse → templates/market.php → vsBrowseRenderPage → vsPage`; вход клиента или сотрудника для этого HTML не нужен. Источник старого root `lib_layout.php` не подставлялся вместо принятого.

[browser_probe.py](browser_probe.py) использует существующий QA748 stdlib WebDriver и один гостевой `/market/`. Он независимо сравнивает полученный native HTML и реальный DOM link, ждёт Chrome network request canonical favicon, получает bytes через CDP и сверяет gateway static receipt. HTTP, MIME, bytes и SHA фиксируются для конкретных запросов. Полный интерфейс, пределы и критерии — [PROBE-CONTRACT.md](PROBE-CONTRACT.md); машинный контракт — [FAVICON-CONTRACT.json](FAVICON-CONTRACT.json).

Автоматический browser request и возможный диагностический browser-fetch разделены. Если автоматическая загрузка headless Chrome не наблюдается, соответствующий шаг и aggregate остаются BLOCKED; успешный дополнительный fetch не заменяет этот факт. Raw HTML с динамическими значениями не сохраняется.

## Незакрытые границы

Отдельный `/favicon.ico` не добавлен, не перенаправлен и не назначен alias: его родное назначение прежним поиском не установлено. Находка и добавление canonical-файла не закрывают auth CSS/JS, зелёную тему, точный принятый visual reference, исходную device-policy, полные native metrics и условия Timeweb.

Полные login/order прогоны не повторяются. Направление не запускало приложение, БД, браузер или Actions; установок, писем/SMS, платежей, изменений доступа, домена и боевых данных нет. **Timeweb HOLD сохранён.**
