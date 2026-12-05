# QA74-10 — контракт узкой браузерной проверки favicon

## Интерфейс и владельцы

`run_favicon_probe(browser, runtime, report, out)` использует существующий QA748 `Browser`: методы `command`, `cdp`, `js`, `async_js`. Он не создаёт стенд, браузер, аккаунт, сессию сотрудника или SQL-фикстуру. Root отвечает за свежую capability-квитанцию уже установленных PHP/MySQL/Chrome/ChromeDriver, гостевую изолированную среду, проверку кандидата, закрытую доставку и cleanup. Установки и загрузки браузера не предусмотрены.

`runtime.http` — существующий ограниченный gateway-журнал. Для static-строки ожидаются `path`, `method`, `status`, `dispatch=PINNED_STATIC` и `static.{bytes,sha256,content_type}`. Root использует только отдельную гостевую shop/core-фикстуру; старый bootstrap с staff-policy не вызывается. Приёмник должен подтвердить 0 принятых сообщений в общей квитанции.

Probe — единственный читатель WebDriver performance log на время вызова. Одновременный `browser.drain()` недопустим, поскольку чтение журнала потребляет события. После возврата root может получить оставшиеся наблюдения и cleanup через обычный Browser. Gateway независимо сохраняет свои строки.

Результат записывается в `out/FAVICON-BROWSER-RECEIPT.json`, помещается в `report['favicon']`, четыре шага добавляются к `report['steps']`; функция возвращает тот же объект. Результат ограничен 60 KB. В нём нет raw HTML, response body, cookies, OTP, паролей, заголовков авторизации и произвольных URL.

## Четыре независимых шага

| Шаг | Критерий PASS |
|---|---|
| `FAVICON_NATIVE_HTML_LINK` | Единственная top-level навигация на гостевой `/market/`; Document HTTP200, `text/html`, окончание загрузки, native `#vss` и точный текущий route. В полученном через CDP исходном HTML и в реальном DOM совпадает единственный head `rel=icon`, href `/assets/img/favicon/favicon.ico`, sizes `48x48`; base-tag отсутствует |
| `FAVICON_AUTOMATIC_BROWSER_REQUEST` | До диагностического fetch Chrome сам зарегистрировал exact canonical GET как Other/Image с initiator other/parser; HTTP200, поддерживаемый ICO MIME и `loadingFinished`, без redirect, disk cache или Service Worker |
| `FAVICON_BROWSER_RESPONSE_BYTES` | `Network.getResponseBody` конкретного записанного requestId даёт 7 522 байта и SHA-256 `f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684`. Источник body — automatic request либо явно отдельный diagnostic browser fetch |
| `FAVICON_GATEWAY_CORRELATION` | Gateway завершил соответствующие canonical static GET и зафиксировал PINNED_STATIC, HTTP200, те же размер/SHA-256 и фактический Content-Type; строки не усечены |

Для ICO допускаются `image/vnd.microsoft.icon` и `image/x-icon`. В квитанцию попадают **реальные** header Content-Type и CDP mimeType; серверный MIME не переписывается. Расчёт native tree соответствует прежнему манифесту: SHA-256 от отсортированных JSON-строк `{bytes,path,sha256}` без пробелов. Synthetic media в native tree не включается.

## Автоматическая загрузка и fallback

Probe ждёт фактическое завершение Document, затем до восьми секунд ожидает событие автоматической загрузки favicon. Это условное ожидание события с пределом, без принудительного запроса или изменения `<link>` до окончания этой фазы.

Если auto event не наблюдается либо его body нельзя прочитать через CDP, разрешён ровно один дополнительный `fetch` **реального href существующего native link** в том же браузере. Он использует GET, same-origin, credentials omit, cache no-store, redirect error. Полученные bytes проверяются и через CDP конкретного Fetch requestId, и SHA-256 браузерного WebCrypto. Нового DOM-узла, `Image`, ссылки или alias не создаётся.

Fallback имеет отдельные request/body поля. При отсутствии автоматического event его шаг остаётся **BLOCKED_AUTO**, даже если диагностический fetch имеет PASS. Aggregate остаётся BLOCKED, указывается первый незакрытый шаг и предел наблюдения headless Chrome. Если automatic network event есть, но его CDP body недоступно, факт этой недоступности сохраняется; отдельный диагностический ответ не выдаётся за body автоматического запроса. При полученных противоречивых bytes автоматического ответа fallback не используется для замены результата.

Событие загрузки ресурса не доказывает отображение favicon в браузерной панели: UI pixels Chrome здесь не проверяются. `/favicon.ico`, если Chrome сам его запросит, записывается отдельно и не становится alias canonical-файла.

## Границы

Probe делает одну штатную гостевую навигацию и максимум один дополнительный диагностический GET favicon. Он не вызывает login/password/code, cart/quote/order, Timeweb или внешнюю доставку. Обычные запросы native гостевой страницы сохраняют свой исходный код; их полный gateway-журнал и нулевую доставку проверяет общая runtime-квитанция. При сбое сохраняются точный первый шаг, безопасные network enums и scoped результаты; целые QA747/QA748 не повторяются.
