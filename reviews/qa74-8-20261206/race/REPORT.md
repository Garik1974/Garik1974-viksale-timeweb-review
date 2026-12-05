# QA74-8 · Направление 1 — native гонка после toCart

**Минимальный patch подтверждён в native Chrome: в 002 дефект воспроизведён на исходнике, быстрый переход на кандидате прошёл.** Контролируемая проверка native handlers также PASS. Общий runtime исполнил root; владелец направления проверил первичные квитанции в авторской области, отдельно от независимой сверки device. Код и probe после исполнения не изменялись.

## Фактический результат 002

На двух отдельных свежих synthetic DB выполнены по шесть выбранных шагов. В baseline PASS означает воспроизведение ожидаемого дефекта приложения: после открытия cart поздняя карточка удалила `[data-co]`, native `paintCo` получил `TypeError / NULL_PROPERTY_SET` на 210:226. Candidate имеет `PASS_NATIVE_FAST_PAIR_DOM`: trusted cart click прошёл до завершения связанного cart-count, native callback завершился, корзина/оформление сохранились, JS ошибок нет.

Кандидат показал одну выбранную позицию SKU32055, qty1, total1599; native quote HTTP200 и SQL того же стенда совпали. Намеренных задержек между кликами не было. Фактический интервал между наблюдёнными click-событиями составил 131,2 мс на baseline и 22,2 мс на candidate.

Исполнение: `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20`, application tree `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`, Actions `47576743571`, 06.12.2026 01:25:01–01:25:42 МСК. Полные pins, event timing, первички и ограничения — [RUNTIME-RESULT.md](RUNTIME-RESULT.md) и [RUNTIME-RESULT.json](RUNTIME-RESULT.json). Общий aggregate002 остаётся BLOCKED вне наших кейсов; четыре auth/favicon 404 не закрыты. Полный QA74-7/003 заказ сохранён и не повторялся.

## Исходник и изменение

Основа — QA74-7 commit `2bf5173aaf7e85de7754b29c79cacfb7645771a2`, application tree `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`. Native `js/vs-shop.min.js`: 138590 bytes, SHA-256 `d10893b77bbbd8fd70d74b337add05e03c75f00e55d47226512df47f15bf5549`. Read-only файлы QA74-7 не изменялись.

После `cart-set` native `setQty` ещё выполняет `refreshCart` → `cart-count` → `paintStep`. Только затем callback `ACT.toCart` вызывает `paintProd`. Если пользователь уже открыл cart, старый callback безусловно перезаписывает `main.innerHTML` товаром. Вслед за этим `paintCo` не находит созданный `vCart` контейнер `[data-co]` и падает при `box.innerHTML`.

Изменена одна строка `ACT.toCart`:

```js
toast('Товар в корзине');if(main.contains(b))paintProd();
```

`b` — исходная native кнопка, уже захваченная callback. `vCart` и другое отображение заменяют содержимое main, удаляя старую кнопку. Поздний результат сохраняет cart-set, обновление счётчиков и toast, но не перерисовывает покинутый вид. На исходной карточке кнопка остаётся в main: native paintStep ищет `add` и существующий `data-step`, detail-кнопку `toCart` он не заменяет. Поэтому обычный repaint сохраняется. Проверка привязана к конкретному исходному DOM, а не только к имени маршрута.

Кандидат: 138610 bytes, SHA-256 `1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c`. Разница — **20 bytes**, [patch](QA748-NATIVE-CART-RACE.patch). Таймеров, задержек, новой логики расчёта, прав или входа нет.

## Контролируемый тест native handlers

[deferred_native_handlers.mjs](deferred_native_handlers.mjs) использует только существующий Node v24.22.3 и встроенные модули. Из обоих файлов извлекаются exact native `refreshCart/setQty/paintStep`, `ACT.toCart`, `vCart`, `quote/paintCo`, `paintProd` и skeleton-функция. API promises и минимальная DOM-containment модель управляются тестом; это прямо не считается браузером, БД или расчётом приложения.

В контролируемом порядке открытие native vCart идёт до завершения add; ответ cart и начало quote идут до позднего cart-count callback:

| Сценарий | До | После |
|---|---|---|
| Cart открыт, затем заканчивается add callback, затем quote | Product перезаписывает cart; TypeError `NULL_PROPERTY_SET`; order control нет | Product repaint подавлен; cart/order control сохраняются; ошибок нет |
| Пользователь остался на товаре | Один native repaint | Тот же результат и последовательность событий |
| Native cart-set вернул ошибку | Native ask, без repaint | Тот же результат и последовательность событий |

[UNIT-REGRESSION.json](UNIT-REGRESSION.json) сохраняет хеши извлечений, ограниченные события и фактический Node runtime. `node --check` кандидата и `py_compile` probe — PASS. Установок ПО, сетевых запросов и БД в этом тесте нет. Локальный `/usr/bin/chromium` оказался wrapper без исполняемого Chromium; браузерная проверка не подменена unit-тестом.

## Основная native приёмка

[browser_probe.py](browser_probe.py) принимает `command(method, session_relative_path, payload)`, возвращающий распакованное W3C value. Root вызывает `run_fast_navigation(command, origin=ORIGIN, product_id=32055)` после настоящего клиентского входа и открытия native карточки. Предыдущий профиль с ожиданием add не используется.

Модуль отправляет **один** W3C pointer-actions запрос: нативный toCart click и сразу cart-link click, без pauses, `.click()` injection, перехвата запросов или ожидания ответа между действиями. В общей `performance` шкале нужны два `isTrusted` click и факт `cart click < responseEnd` последующего cart-count. Если окно не было задетo, результат BLOCKED — успешный спокойный переход не выдаётся за регрессионную проверку.

Наблюдения после пары кликов не меняют DOM или fetch. MutationObserver сохраняет только виды native содержимого и отмечает даже краткий product repaint на cart-route. После завершения запросов требуются native cart/order control, одна выбранная позиция SKU32055, количество 1, total1599 и отсутствие native ошибки. Root отдельно сверяет HTTP/public quote и SQL на раздельных fresh synthetic DB baseline/candidate. Раннее чтение cart до подтверждённой серверной записи также не замалчивается: если оно оставит неполную корзину, это будет точным BLOCKED, а driver не станет ждать мутацию перед кликом для получения PASS.

Точный протокол, selectors, scope и критерии — [BROWSER-CONTRACT.json](BROWSER-CONTRACT.json). Формат pointer actions основан на [W3C WebDriver draft 26.11.2026](https://www.w3.org/TR/2026/WD-webdriver2-20261126/#actions). Условия native поведения установлены закреплённым исходником, а не документацией WebDriver.

## Инструкции и границы

Прочитаны START_HERE, SECURITY_RULES и фактический TASK_SUBMISSION_PROTOCOL. В snapshot manifest 1.2.7 проверены размеры/SHA всех девяти документов. Работа не выдаётся за site CloudAgent job; отсутствующий корневой mirror не создавался. Новое требование пользователя **без установок** действует и для общего runner. Timeweb, внешняя почта, платежи и auth fixtures не затрагиваются.


Перед runtime independent gate уточнил связь timing: выбирается только единственный cart-count, начавшийся после responseEnd единственного post-click cart-set. Native callback дополнительно подтверждается фиксированным VSL toast «Товар в корзине»; он находится непосредственно перед repaint/guard, а observer вызывается после синхронного callback. Ошибка stale product отмечается только после реально наблюдавшегося native cart shell. Это устраняет раннюю положительную оценку по одним заголовкам/ресурсам; между input-кликами по-прежнему нет ни одного ожидания.
