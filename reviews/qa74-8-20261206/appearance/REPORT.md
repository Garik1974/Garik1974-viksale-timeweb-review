# QA74-8 — оформление и устойчивое состояние П59

**В QA74-8/003 узкий сценарий П59 принят: 4/4 шага PASS, gateway без ошибок, родной список загружен, 18 CSS готовы, перекрытия sidebar и горизонтального переполнения документа нет. Точный принятый эталон и исходник зелёной темы остаются BLOCKED.** QA74-7@`2bf5173aaf7e85de7754b29c79cacfb7645771a2` и его дерево `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9` служат неизменной исходной базой. Runtime 002 и 003 используют одно дерево кандидата `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`. Исторический 002 сохраняет свой общий BLOCKED и scoped appearance PASS. В направлении оформления приложение не менялось.

Исходная проверка — локальное чтение пяти ранее полученных закреплённых архивов. Все пять SHA-256 совпали; время UTC/МСК записано в SOURCE-PINS.json. Затем рассмотрены результаты разрешённого isolated runner root на уже существующих компонентах Ubuntu/PHP/MySQL/Chrome. Автор этого направления runtime не запускал. Установки ПО, внешних писем, платежей и действий Timeweb нет.

## Итог узкого повтора QA74-8/003

Исполнение `0c88e0b929276375ef79cabc36ffdfdc88fce84e`, run `47577647072`, результат `4ebf5cf5a66b35fcd1b5b60aab60883a215a827b`. Время: **06.12.2026 01:34:30–01:34:46 МСК**. Первичка [QA748-SCENARIO.json](../evidence/003/p59/QA748-SCENARIO.json), 129 506 байт, SHA-256 `34e106576e00fc90c235ddf80c78631d5c24d39c0e40b7909850b1815aed98f1`. Полное извлечение и границы результата — [RUNTIME-003-RESULT.json](RUNTIME-003-RESULT.json) и [RUNTIME-003-RESULT.md](RUNTIME-003-RESULT.md).

Текущий probe `d03efc0da722ef0b5c452b99be91ec6df41dacbb19d982fdb2344a8bb1d7fe24` побайтно совпал с member исполненного bundle `1dbe6958bae02c346c01fc55640a801005e927c509c93972162c328d0ed67255`. Зафиксировано `REUSE_EXACT_NATIVE_ORDERS_DOCUMENT`: один GET `/admin2/`, дополнительный переход не выполнялся, resource timeline не очищалась. Все прежние readiness и capture gates сохранены.

В 003 gateway обработал 66 запросов без ошибок; все четыре шага PASS, PHP fatal — 0, browser JS errors — 0, 141 файл совпал после исполнения, cleanup завершён. База свежая, заказов 0. Принятый native empty Orders loaded сохраняется в обоих viewport; это не повтор сквозного заказа и не проверка заполненных строк.

Desktop 1280×900 и responsive mobile 390×844 вновь имеют 18/18 готовых CSS, загруженные шрифты, четыре стабильных кадра, overlap 0 и document overflow 0. У mobile наблюдены transitionend и finished promise, settled measurement — 288.1 ms, sidebar за левым краем. Внутренний horizontal scroll native таблицы — 22/635 px. Readiness и геометрия после screenshot прежние. Обе новые masked картинки просмотрены: [desktop](../evidence/003/p59/P59-settled-desktop.png), SHA-256 `80e125a48c5c58f7f496c976738530c7a14c1edfcfbf022f211d883be3231f76`; [mobile](../evidence/003/p59/P59-settled-mobile.png), SHA-256 `12e4788255cf4663021a60b11973cfe4df27750e2fafedcdeb55b49ff240e431`.

Это PASS разрешённого узкого сценария на desktop Chrome responsive viewport. Сиреневая palette, маски `#FF00FF`, отсутствие точного зелёного/визуального эталона и предел физического телефона сохранены. Отсутствие повторной навигации и ошибок в 003 не восстанавливает точный незафиксированный SSL exception 002; предыдущая первичка не переписана. Новых CSS/app правок и дополнительных прогонов этим направлением не требуется.

## Сохранённое наблюдение QA74-8/002

Исполнение `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20`, run `47576743571`, результат `31dcc4785823ee4faabbd157b32e829148c6b627`. Время сценария: **06.12.2026 01:26:00–01:26:12 МСК**. Первичка [QA748-SCENARIO.json](../evidence/002/p59/QA748-SCENARIO.json), SHA-256 `ac65ff7212abc5d5b7e515ca645cd65631e3d73c179bb46dc3ed86b3f8f5a7ad`; отдельная квитанция [P59-SETTLED-APPEARANCE.json](../evidence/002/p59/P59-SETTLED-APPEARANCE.json), SHA-256 `29391e90080265c06803cfc2b295e35ca4662fcdf17ab662fe9c75ddc6a24d59`.

| Наблюдение | Desktop 1280×900 | Responsive mobile 390×844 |
|---|---:|---:|
| CSS с читаемым CSSOM и завершённой загрузкой | 18/18 | 18/18 |
| Родной Orders response / loaded empty state | PASS | PASS |
| Стабильные кадры после завершения анимаций | 4 | 4 |
| `is-menu` | false | false |
| Ширина перекрытия sidebar/content | 0 px | 0 px |
| Горизонтальное переполнение документа | 0 px | 0 px |
| Внутреннее переполнение таблицы | 22 px | 635 px |
| Readiness и геометрия после screenshot | прежние | прежние |

В fresh синтетической базе этого отдельного сценария заказов нет: родной список дошёл до `empty_state=true`, `row_count=0`, без loader/error box. Поэтому снимки доказывают готовое пустое состояние, а не расположение заполненных строк и не новый сквозной заказ. Горизонтальный scroll находится внутри штатной таблицы шириной 980 px; скроллирование документа по горизонтали не требуется.

Mobile trace непосредственно фиксирует движение sidebar от частичного попадания в viewport до `left=-326.4/right=-6.4`, один `transitionend` и одно завершение animation promise. Через 289.4 ms измерения probe и четыре стабильных кадра панель полностью вне viewport. Это подтверждает действительное окончание transition в 002. Причина старого промежуточного кадра QA74-7/003 остаётся исторически не доказанной.

Оба masked PNG просмотрены: [desktop](../evidence/002/p59/P59-settled-desktop.png) и [mobile](../evidence/002/p59/P59-settled-mobile.png). Их SHA-256 — соответственно `3b00d37010b11109ac49135f6ee6057fa083e7ddd52729b450f88fffe6a3aaad` и `4bcc61c02891f2ebea54c9b9c69e6f65a68920c8066da6f4005f85479ea3563c`. Розовые прямоугольники `#FF00FF` — маски доказательных кадров. Реальная native dark palette осталась сиреневой: `--acc:#A99FFF`, `--bg:#17172B`, CTA `#6C5CBC → #5D4DB2`; это не приёмка зелёной темы. Viewport снят desktop Chrome с mouse, не физическим телефоном.

Все четыре шага П59 имеют PASS, PHP fatal — 0, browser JavaScript errors — 0, 141 файл после запуска совпал с закреплёнными байтами, cleanup выполнен. Однако gateway записал один `response-write /admin2/api/dash / UNCLASSIFIED`, поэтому итог сценария **BLOCKED**. Эта ошибка не исключена из критерия. Детали и пределы — [RUNTIME-002-DIAGNOSIS.json](RUNTIME-002-DIAGNOSIS.json).

## Что установлено по источнику

Native `admin2/_layout.php` включает 18 буквальных stylesheet. В `vs-dash-shop.min.js` список `shop_orders` создаёт таблицу `.vd-table` только после разрешения native GET `orders` и обработки `items`; пустой результат получает `.vds-empty`. Наличие одного заголовка страницы не доказывает готовность списка. Родной загрузчик оставляет `p.vd-mute` со словами «Загружаем…», обработчик ошибки создаёт `.vd-note--bad` либо `.vd-note--info`. Конкретные файлы и хеши — в SOURCE-PINS.json.

При ширине до 1023 px `.vd-side` получает `position:fixed`, `transform:translateX(-102%)` и `transition:transform .22s ease-out`; только `.vd.is-menu` возвращает её на экран. Таблица списка имеет native min-width 980 px и внутренний `.vd-tw {overflow-x:auto}`. Переполнение этой таблицы учитывается отдельно от переполнения документа и перекрытия sidebar.

В QA74-7/003 desktop-кадр снят до загрузки списка, mobile-кадр содержит видимую полосу sidebar. Два animation frame из старого harness не были доказательством завершения transition. Существование transition позволяет сформулировать проверяемую гипотезу, но не устанавливает причину прежнего кадра. Новый probe измеряет состояние после настоящего завершения анимаций и стабильной геометрии. До такого наблюдения CSS/JS-патча нет.

## Новый probe

`browser_probe.py` принимает уже авторизованную owned W3C-сессию. После 002 подготовлена и исполнена в 003 узкая правка: если текущий документ уже имеет точные origin, pathname `/admin2/`, query `?s=shop_orders` без других параметров, пустой fragment и native guarded root без login-формы, probe использует этот документ. Иначе выполняется прежний native GET Orders. Решение сохраняется в bounded `navigation` receipt; неизвестные query значения не выгружаются. Текущая принятая ревизия SHA-256 `d03efc0da722ef0b5c452b99be91ec6df41dacbb19d982fdb2344a8bb1d7fe24`, 27 275 байт. Исполненный в 002 predecessor сохранён отдельно: `336eb6bb80a18be93712e83c48d766ca6e22feba4c731846d06dc8b3ae120a0c`.

Причина узкой правки подтверждена источником и трассой. `staff_login` уже возвращает на Orders, но ждёт только native guarded root; frozen probe сразу запускал повторную навигацию. Второй GET `/admin2/` начался при ещё незавершённых запросах первого документа. Такая навигация может прервать ответы и правдоподобно связана с gateway write failure, однако точный SSL exception/cause первичка 002 не сохранила. Тестовый runner уточняется отдельно; CSS и приложение не меняются.

В каждой из двух ширин probe по-прежнему требует loaded table/empty state, отсутствие загрузчика и error box, завершённый native Orders response, все 18 CSS с читаемым CSSOM и завершённой resource timing записью, complete document и загруженные шрифты. Затем наблюдает native animations и их finished/cancel completion, проверяя геометрию каждый animation frame. Завершение — четыре подряд стабильных кадра без активных конечных анимаций; 15 секунд являются только пределом отказа. Произвольного sleep, принудительного reduced motion и замены стилей нет.

После этого измеряются sidebar/content intersection, occlusion samples, actual viewport, scroll документа и внутренний scroll таблицы. Readiness и геометрия сверяются также до и после screenshot. Внешнее окно W3C не принимается автоматически за нужную ширину; actual innerWidth/innerHeight обязательны. Root может передать ChromeDriver viewport setter. Такой результат маркируется как desktop Chrome с responsive viewport и mouse, без утверждения о физическом телефоне.

Снимок W3C хранится в RAM, stdlib-декодер PNG накладывает маски на DOM bounds полей и контактных узлов. На диск записывается только masked PNG. DOM, CSS, JS, тема, роли, cookies и storage приложения не меняются и не выгружаются. При неготовности, изменении геометрии, несовпадении viewport или неподдержанном PNG результат BLOCKED.

Интерфейс и критерии: PROBE-CONTRACT.json. Для текущей правки Python AST и четыре JS function body прошли parsing. Три readiness/settle/snapshot JS побайтно прежние; AST маскирования и сравнения геометрии также не изменились. Маскирование ранее проверено на закреплённом настоящем Chrome PNG. Static validation и новый runtime receipt 003 имеют отдельные записи в VALIDATION.json.

## Источник темы и точный эталон

Повторная ограниченная проверка FULL136, QA33, QA58, QA55 и QA65_OUTER не обнаружила закреплённого принятого raster/design эталона или зелёного theme override. Пять архивов перечитаны локально и сверены по SHA-256. Попадания слов «зелёный/эталон» в `menu59.json` касаются самотеста водяных знаков; остальные reference-попадания — технических квитанций и источников. Это не утверждение об отсутствии таких материалов во всей истории репозиториев.

Родной primary accent — `#A99FFF` (dark) / `#5047C9` (light); CTA — `#6C5CBC → #5D4DB2`. Зелёный `--ok` — цвет состояния. Авторский repaint не выполнен. Требуются точный approved theme source/hash и принятый visual reference с условиями viewport/theme.

После локальной проверки выполнены три точечных чтения той же разрешённой исходной линии `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`: протокол П59, протокол «00_Единый стиль» и CSS демо П59. Протоколы сохраняют тёмную палитру и описывают последовательно светлую «кофе с молоком» и «В2 Капучино»; зелёный относится к статусам. CSS демо также содержит сиреневый акцент, но отличается байтами от native full136 и не подставляется. Это уточняет происхождение, не подтверждая запрошенную принятую зелёную тему. SHA-256, Git blob, точные пути и граница вывода — ORIGIN-THEME-READBACK.json; полные документы с частными исходными значениями не перепубликовываются.

Два auth-ресурса `original-shell.css` и `theme-button.js` также отсутствуют по точному path/suffix в этих архивах; QA55 README уже прямо фиксировал этот пробел. QA747 exact-origin404 сохранён как прежнее наблюдение, повторным remote чтением не объявляется. В первичках QA748002 отдельно наблюдены HTTP404 этих двух auth URL и `/favicon.ico`, `/assets/img/favicon/favicon.ico`. Для favicon это ограниченное runtime-наблюдение, не новый вывод о всей исходной истории; непроверенные replacements не добавлены. Точные сценарии и pins — [OBSERVED-RESOURCE-GAPS-002.json](OBSERVED-RESOURCE-GAPS-002.json). Полная граница поиска — SOURCE-SEARCH.json; необходимые входы — MISSING-INPUTS.json.

## Статусы направления

| Проверка | Статус | Предел |
|---|---|---|
| Повторная идентификация согласованных локальных источников | PASS | Пять архивов и точные native файлы |
| Подготовка bounded W3C probe без установки ПО | PASS | Текущая ревизия прошла static validation и узкий runtime 003 |
| Native Orders loaded + все CSS finished + settled desktop/mobile overlap | PASS | 003: родной пустой список, responsive viewport; зелёный эталон сюда не входит |
| Итог отдельного сценария П59/003 | PASS | 4/4 шага; gateway errors 0; PHP fatal 0; cleanup выполнен |
| Исторический итог отдельного сценария П59/002 | BLOCKED | Одна gateway response-write ошибка; исходная первичка сохранена |
| Зелёная тема и точный принятый эталон | BLOCKED | Исходник/визуальный pin не установлен |
| Два отсутствующих auth ресурса | BLOCKED | Точные исходные тела и хеши не установлены |
| Два favicon URL | BLOCKED | Наблюдён HTTP404; принятый источник/route mapping пока не закреплён |

В этом направлении изменений приложения нет; папка appearance/candidate не создавалась. Изменён только проверочный probe.
