# QA74-7 — независимая сверка результата диагностики002

**Первичка002 подтверждена. Расчёт backend — PASS; UI корзины, сквозной заказ и визуальная приёмка остаются BLOCKED.** Время проверки: **2026-12-06T00:22:14.068914+03:00 МСК**.

## Закрепление

- Run[47570067021](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47570067021), independently completed/failure,attempt1,head `eac5f5b64fbbc2a81fbf3b7a16ec37a416ffe1cb`.
- Result commit `7d47f6063df7c59442d759155fc3ef40a7338c58`; SHA-256 `6a307cc24ab19fb9368eace22a6424980919b7852f64931857825aa91ebd422e`,153774байт. [Закреплённая квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7d47f6063df7c59442d759155fc3ef40a7338c58/persistent-results/47570067021/tasks/qa747-shop-browser-candidate-20261205-002/artifacts/QA747-EXECUTOR-RESULT.json). GitHub содержимое совпало с локальным.
- Кандидат `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`; attachment `dbc2a7dadd5fabdde1e0de2f5d7c2e6de203915ddb71490d850bdb6dec820a63`. Два input blob и inbox повторно проверены на execution commit; это тот же кандидат140native+1fixture, что в001.
- Период **2026-12-06T00:15:17.964755+03:00 — 2026-12-06T00:18:45.685869+03:00 МСК**. Runtime versions совпадают с001; задача диагностическая, не полный повтор.

## Матрица фактов

| Проверка | Статус | Область и предел |
|---|---|---|
| EXACT_PUBLISHED_INPUT_RESULT | PASS | Result, workflow head, exact execution input blobs and inbox independently read back; same candidate and141 runtime pins exact. |
| NARROW_DIAGNOSTIC_SCOPE | PASS | 12steps11PASS/1BLOCKED. No checkout, same-order, Today or screenshots executed. Native logins used only as prerequisites. |
| QUOTE_BACKEND_CONTRACT | PASS | POST quote200; one32055 item×1;1599 subtotal and total,zero discount/promo/delivery;stage2;CODavailable;public-field contract valid. |
| CART_UI | BLOCKED | No cart container/markup/order button at stop; customer TypeError at pinned vs-shop.min.js210:226 and209:15. Raw message/category beyond UNCLASSIFIED not available. |
| P59_CSS_LOAD_002 | PASS | 18native CSS references in protected document and18readable CSSOM sheets; two pinned dashboard CSS bodies200 text/css. Does not prove green-theme visual acceptance or retroactively repair001screenshots. |
| P55_STYLES_TRANSPORT | BLOCKED | Five base stylesheets ERR_PROXY_CONNECTION_FAILED, their CSSOM reads SecurityError. Five generic gateway failures recorded; exact common cause not measured. |
| COD_AND_SAME_ORDER | BLOCKED | Intentionally outside diagnostic scope; orders/items/checkouts/reserve0. No success can be inferred from quote. |
| LOCAL_MAIL_SOURCE_CLEANUP | PASS | One native customer/staff FIFO code each,no external forwarding;141exact sources;owned runtime cleanup confirmed. |
| ORIGINAL_DEVICE_AND_TIMEWEB | BLOCKED | Default owner device policy not covered; same explicit staff policy. TimewebHOLD,no hosting requests. |

## Новые доказательства расчёта и остановки

Теперь числовой результат сохранён отдельно до ожидания UI: одна группа, synthetic product32055×1, items_full1599,discount0,promo0,delivery0,total1599,stage2. Quote id имеет утверждённую форму; внутренние service fields отсутствуют; COD доступен. HTTP200 одновременно подтверждён native authenticated trace.

UI шага остался BLOCKED. На `/market/cart/` нет cart container,cart markup,summary или order button; известные функцииVSL существуют. Единственная клиентская TypeError записана во время шага корзины со stack location `/js/vs-shop.min.js:210:226` и`:209:15`. В закреплённом исходнике210:226 находится возле `box.innerHTML`; это поддерживает гипотезу отсутствующего контейнера/сбоя render, но не является записью исходного сообщения ошибки или доказательством точной гонки. Category в квитанции — UNCLASSIFIED.

Checkout,confirmation,Today,сверка номера и screenshots намеренно не выполнялись. Orders/items/checkouts/reserve0. СводкаП59 остаётся доказательством001;002 её не перепроверяет и не улучшает.

## CSS и транспорт: разные наблюдения двух прогонов

В защищённом документеП59 найдены18из18ожидаемых stylesheet link. Все18 внешних CSSOM sheets доступны,невыключены и имеют положительное число правил. `vs-dash.min.css` даёт333rules,shopCSS217rules; оба отдельно подтверждены шлюзом как200,text/css,с точными SHA. Это не восстанавливает задним числом оформление на некорректных кадрах001 и не доказывает принятую зелёную тему: новых изображений и theme-metrics в002 нет.

НаП55 пять базовых stylesheet загрузок завершились `net::ERR_PROXY_CONNECTION_FAILED`; для этих же путей CSSOM чтение вернулоSecurityError. В nativegateway записаны пятьgeneric `BOUNDED_GATEWAY_FAILURE`, без точной причины. Совпадение количества не доказывает общую причину; failurecategory — факт, дальнейшая транспортная гипотеза должна иметь отдельную квитанцию. Пустой список CSS/CSP consolecategories тоже не означает отсутствия всех transportошибок.

## Границы и безопасность

141runtime pin точен;35/35native traces сохранены,unknown includes0,fatalrequests0. BrowserHTTP/lifecycle неусечены. Gateway сохранён100из163 с явным флагом;filter separately сохраняет нужныеCSS/media. Payloadbrowser46668B,native49003B. Локальная delivery по одномуnativecode каждому,forwarded_nonloopback0,внешняяпочта/Timeweb/платежи0. ОчисткаChrome/WSL/private tree подтверждена. Новые поля прошли проверку на отсутствие запрещённых credential/session/body/message/stackполей и email.

Итоговая матрица/отчёт ещё ожидаются. Исходная политика нового устройства и Timeweb остаютсяBLOCKED/HOLD; положительный результат диагностики отдельных зависимостей их не закрывает.
