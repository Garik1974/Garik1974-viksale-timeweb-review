# QA74-9 — происхождение оформления П55/П59

**Дополнительный поиск дал два конкретных результата: найден оригинальный canonical favicon и закреплён исходный P47 HTML с предшественниками отсутствующих auth CSS/theme handler. Родные CSS/JS П55/П59 сопоставлены с текущим кандидатом. Принятая зелёная тема, точная самостоятельная пара auth-файлов и утверждённая привязка desktop/mobile эталона остаются BLOCKED.** Кандидат, браузер и стенды не изменялись.

Основа: отчёт QA74-8@`b0d3d633c57da52902bab0ad54bb9b8e90131f08`; candidate input @`34fd008722d29e4439fcf76f853f04951302b502`; дерево `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`. Новый поиск использует только `Garik1974/COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`, разрешённый review repo и ранее полученные закреплённые архивы. Время UTC/МСК, свежие readbacks и полный набор хешей — [SOURCE-PINS.json](SOURCE-PINS.json).

## Что найдено

| Объект | Итог | Точный смысл |
|---|---|---|
| Native CSS/JS П55/П59 | PASS по происхождению | Оригинальные root blobs сверены с FULL136 и manifest текущего кандидата |
| `/assets/img/favicon/favicon.ico` | PASS по источнику | Оригинальные байты и native link contract установлены; в кандидат файл не добавлен |
| `/favicon.ico` | BLOCKED | Отдельный root asset/alias не закреплён; fresh exact-path404 |
| Auth CSS и theme JS | Найден предшественник; exact dependencies BLOCKED | P47 demo содержит совпадающие shell selectors и `#thBtn`, но standalone файлы отсутствуют в проверенном scope |
| Принятая зелёная тема П59 | BLOCKED | Проверенные native и demo sources не устанавливают такую принятую тему |
| Принятый точный desktop/mobile эталон | BLOCKED по привязке | Найдены исходные demos, общие v7 PNG и исторические наблюдения; их статус current P55/P59 golden не подтверждён |

### Native CSS/JS и ограничения замены

Свежим чтением установлены:

| Путь в COPY@`00d76fdd…` | SHA-256 |
|---|---|
| `css/vs-shop.min.css` | `0f25255962dfaa7fff9c74e5273b20dd6b301f3798ef4be0028cd474c1f4fae2` |
| `admin2/assets/vs-dash.min.css` | `d66ed819798a872c3180820b3d52bff7f9631dc19bf572238688feeaeb409d8a` |
| `admin2/assets/vs-dash-shop.min.css` | `bd1d33b8238cfe75c4155d2921a90fb10e4ff2dc9b8f085bb25da9a5bff3aa44` |
| `assets/css/vs-theme-fix.css` | `0392373db09ebc9275af039c750e0529ad40587bfac266f34bc639cb84cdcd83` |
| `assets/theme-boot.min.js` | `3cb39b293a3ded453ba5db1586d24e19f048c7d749ee09d028343ae001ac7cf9` |

Для native `vs-dash.min.js`, `vs-dash-shop.min.js` и исходного `vs-shop.min.js` дополнительно пересчитаны локальные SHA-256/Git blobs и сопоставлены со свежей origin tree metadata. Точные файлы, размеры, различия и текущие candidate pins — [NATIVE-STYLE-MATRIX.json](NATIVE-STYLE-MATRIX.json).

У П55 текущий JS сохраняет принятую QA74-8 правку навигации: SHA-256 `1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c`; старый original base имеет `d10893b77bbbd8fd70d74b337add05e03c75f00e55d47226512df47f15bf5549`. Подмена им откатила бы принятую правку. `_layout.php`/`lib_layout.php` в закреплённой сборке тоже имеют зафиксированные отличия от origin root; они не заменяются. Все действия здесь — чтение и сравнение.

### Canonical favicon

Исходник `assets/img/favicon/favicon.ico` найден непосредственно в COPY@`00d76fdd…`: **7 522 байта**, SHA-256 **`f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684`**, Git blob `7de9cb3ff98de76a6ff374386a2e977e66898b6e`. Тот же Git blob находится в `44_Главная — варианты дизайна/Вариант_1_Витрина/assets/img/favicon/favicon.ico`.

Это ICO с PNG-вариантами 16×16, 32×32 и 48×48; длины и смещения корректны. Принятый `lib_layout.php` уже содержит `rel="icon"` на `$basePrefix . assets/img/favicon/favicon.ico`, `sizes="48x48"`; `$basePrefix` определяется `VS_BASE_PATH`. Таким образом, источник соответствует canonical ссылке. Бинарные байты использованы только для хеширования и проверки формата, затем удалены из рабочего вывода. Доставка ресурса не менялась и повторно не проверялась.

Отдельного `/favicon.ico` в root tree нет, свежий exact-path read вернул 404; native alias не установлен. Этот маршрут не закрывается автоматически находкой другого пути. Подробный контракт — [FAVICON-CONTRACT.json](FAVICON-CONTRACT.json).

### Предшественник двух auth-зависимостей

P47 `2_Демо/Демо_Вход_или_регистрация.html` имеет **106 580 байт**, SHA-256 **`00453af80039942ca6a24dbdfb126852658fc1ba778aeb647bc707cf07e2ab90`**. В нём присутствуют те же `.top`, `.logo`, `.vse-wrap`, `[data-vse]`, `body.vs-bg-pattern` и `#thBtn`, которые использует принятый `templates/auth-original-page.php`.

Inline style[0]: 13 090 байт, SHA-256 `1e0863e8dcda5cf0d0e79d7a8d46574bf4ce841d3e96bfcbb867a4b00ec9edd5`; style[1]: 25 858 байт, SHA-256 `4574f71586532fad9dc9b1ee43da30b2e5230ae9b76de208475a730303f9e4bf`. Script[0] содержит обработчик `#thBtn`, который согласованно переключает `html[data-theme]` и `body.light-theme`, но тот же блок обслуживает демонстрационное состояние. CSS также содержит `.demo-bar`. Протокол P47 прямо отделяет demo от файлов для сайта.

Fresh reads `assets/auth-original/original-shell.css`, `assets/auth-original/theme-button.js` и origin `templates/auth-original-page.php` вернули 404. При этом принятый wrapper присутствует в FULL136 и текущем manifest. Значит, найден проверяемый исходный предшественник, но canonical build/extraction receipt двух самостоятельных файлов пока нет. Из demo ничего не извлекалось в кандидат; демонстрационный вход не используется. Найденный `assets/theme-boot.min.js` обслуживает `#themeKey`/`[data-vp-theme]`, а не `#thBtn`, поэтому по совпадению назначения его не подставляют. Пины блоков и нужный контракт — [AUTH-SOURCE-CONTRACT.json](AUTH-SOURCE-CONTRACT.json).

## Тема и визуальные материалы

Native П59 задаёт primary accent `#A99FFF` в dark и `#5047C9` в light, CTA `#6C5CBC → #5D4DB2`; зелёный `--ok` является статусным цветом. Дополнительно прочитаны unified-style CSS, theme-fix, P55/P59 demos и протокол P55. Они не устанавливают принятую зелёную тему текущей панели. Пометка «эталон /001» в `vs-theme-fix.css` описывает сиреневую палитру и исправления public layout, а не утверждение зелёного P59.

Pinned demos найдены и прочитаны: P55 storefront, P55 old admin и P59 new dashboard. P55 использует встроенные стили и demo routes; P59 подключает mock scripts и старую packaged версию core CSS. Эти точные источники полезны для сравнения, но их нельзя автоматически назначить golden текущей native сборки.

Дополнительно перечитан локальный `original-v7.zip`: **56 752 559 байт**, SHA-256 `08ae3f57383fac4812ebdb167af3748ef1b5cbee12ea6e44363f577e6c7c3298`; Git blob совпал с закреплённым COPY-путём. Просмотрена опись всех 241 файла, прочитаны все 56 HTML/HTM/CSS в пределах 2 MB на файл; пропусков по этому пределу нет. Внутри найдены общие макеты v7 и screenshots:

| Исходный макет | Размер PNG | SHA-256 |
|---|---:|---|
| `скриншоты/ПК_1280px_светлая_тема.png` | 1280×7200 | `925e20d0661be60c5cd5b5f7a2e21bcca6f0dda009c16a98d8ad6c2ddc5ccd17` |
| `скриншоты/ПК_1280px_тёмная_тема.png` | 1280×7200 | `a3e2b1fb34edf20384f2a46fe68f46936c9ba27d94b3c16bd4082bd29229ce90` |
| `скриншоты/Телефон_375px.png` | 375×8600 | `36d698b57d7e5023d9cdd70d8d39c070480dd31305ddcfdc84ea9e61fd34378b` |

Полные archive member paths и остальные шесть screenshot pins — [ORIGINAL-V7-SEARCH.json](ORIGINAL-V7-SEARCH.json). Для всех девяти PNG проверены байты, SHA-256 и IHDR-размеры. **Точный desktop dark и mobile PNG дополнительно просмотрены через `view_image` 06.12.2026 в 02:14 МСК; остальные семь PNG проверены только по байтам и IHDR.** Два временно извлечённых оригинала после просмотра удалены; новых изображений и браузерного рендера нет.

На обоих просмотренных изображениях заголовок «ВикСейл/VikSale v7 — макеты новых блоков» и строка «Для Виктора · 10.10.2026». Это дата внутри документа; она не доказывает время съёмки или утверждения. Видны аннотированные примеры ВикКойн/бонусов, подачи объявлений, карточек, продвижения и кошелька. Desktop содержит все 12 секций; mobile складывает панели вертикально, оставляет две малые карточки рядом с отдельным широким XL-примером и **заканчивается внутри секции 9** о бизнес-подписках. Мобильное продолжение секций 10–12 этот bitmap не показывает.

Оба просмотра показывают тёмные фиолетовые/сине-фиолетовые панели, оранжево-фиолетовые CTA, бирюзовые контуры и отдельные зелёные счётчики/статусы/значки XL. На них нет native П55 storefront/cart/checkout и native П59 sidebar/таблицы Orders; зелёная тема панели ими не подтверждается. Содержание соответствует семейству общих блоков закреплённого `02_Макеты_интерфейса.html`, но pixel equivalence не проверялась. HTML primary accents — `#00D9FF`/`#0369a1`; отдельная плашка поддержки тоже содержит green CSS. Для назначения этих материалов точным current P55/P59 golden всё ещё нужна связь с принятой native страницей, ревизией и состоянием.

Исторические video-аудиты и AP009 component screenshots тоже имеют source pins. Проверены их metadata/index/review, а не оригинальные видео или изображения. AP009 использует отдельную synthetic component fixture; video sample E16 фиксирует заблокированный магазин бизнес-кабинета. Они не объявляются принятыми native P55/P59 эталонами. Ссылки на другие репозитории в старых материалах не превращались в неограниченный новый поиск.

## Что нужно для точного сравнения

[MISSING-INPUTS.json](MISSING-INPUTS.json) содержит пять конкретных входов владельца: canonical CSS auth, canonical `#thBtn` JS, принятый green theme source, привязку точного desktop/mobile reference и отдельный root favicon mapping. Для auth уже указаны точные возможные исходные блоки; для visual — существующие pinned demos/макеты, среди которых владелец может указать задуманный эталон либо предоставить отсутствующий материал.

План [VISUAL-COMPARISON-CONDITIONS.json](VISUAL-COMPARISON-CONDITIONS.json) фиксирует route, role, данные/пустое состояние, theme, viewport, DPR, шрифты, dynamic exclusions и критерии готовности. Прежний QA748003 mobile/desktop proof 1280×900 и 390×844 переносится только ссылкой как historical PASS на том же кандидате. Новых снимков или браузерных запусков нет; historical proof не становится утверждённым golden.

## Покрытие и границы

Новый поиск прочитал recursive metadata 17 выбранных поддеревьев COPY — 7 990 элементов — и `reviews`/`docs` review repo; `truncated=false`. В COPY выполнены 30 точных file reads: 26 тел, включая favicon, и четыре 404. Свежие review reads подтвердили baseline index, candidate manifest и связанные source/visual receipts. Полные списки, одна успешно повторённая connector-ошибка чтения core tree и границы архивного сканирования — [SEARCH-COVERAGE.json](SEARCH-COVERAGE.json).

Это ограниченный поиск по именованным версиям и телам. Остальная git history, 11 вложенных старых ZIP, PDF/текст/JS внутри original-v7 и исходные video frames не проверены исчерпывающе. Глобальное отсутствие эталона или ресурсов не заявляется. Установок, Timeweb-чтений, внешней доставки, платежей, изменений домена, данных или прав нет.
