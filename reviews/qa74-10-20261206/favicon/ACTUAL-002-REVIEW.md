# QA74-10: разбор фактического прогона favicon 002

**Favicon — PASS, 4/4. Общий прогон 002 остаётся BLOCKED из-за добавленного harness-критерия завершения всех изображений документа.** В этом прогоне `me/tree/home` завершились HTTP 200, PHP in-flight — 0, gateway errors — 0. Конкретное незавершённое изображение не идентифицировано; его принадлежность к lazy-загрузке не доказана.

Это разбор автором направления собственной проверки, а не независимая аттестация своего probe. Изменений приложения и запусков автор разбора не выполнял.

## Первичка и точная версия

[Прогон 47584919679](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47584919679), execution commit `e4ef7956334e3a1088e5fdaef0b5965110d17233`, result commit `33ae86094b0963130ad6c9b41b54427319a9fbd2`. МСК: **06.12.2026 02:55:04.462184–02:55:45.929836**.

| Артефакт | Байт | SHA-256 |
|---|---:|---|
| [QA7410-FAVICON.json](../evidence/run-002/favicon/QA7410-FAVICON.json) | 47237 | `7dc5bc72eb6e509bc5558512c3c0cce37e2d48e3a53a4867a1caeb3357b58690` |
| [FAVICON-BROWSER-RECEIPT.json](../evidence/run-002/favicon/FAVICON-BROWSER-RECEIPT.json) | 6756 | `4eb2a170885d79916c8bcc8fae0799a8cc8953cf3eea668a0f1d349d4610c8af` |

Прочитан точный input 002: 265168 байт / `6e1a6348f9131efbbc3be46d5caeb3b31be3022c2c76f14dadbb2165f19aebf5`, совпадающий с REQUEST-002. Worker внутри: 14391 байт / `96b3563f5c48e3e355a9f73e095960c53680d6d4e07c3b0be8f48f8f3a541e84`. Кандидат и probe неизменны: tree `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`, probe `67c99830d31985b86330d80306ae1a8b590f5f9cbdd0aaac232a905b790031d2`.

## Что наблюдалось

| Проверка | Результат 002 |
|---|---|
| Native `/market/` и canonical icon link в HTML/DOM | PASS |
| Автоматический favicon GET Chrome | PASS; HTTP 200, дополнительного fetch нет |
| Тело того же ответа | PASS; 7522 байта, MIME `image/vnd.microsoft.icon`, SHA `f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684` |
| Gateway static source correlation | PASS |
| `me`, `tree`, `home`: ResourceTiming завершён | Все три — true |
| Те же native GET в terminal gateway ledger | По одному HTTP 200 для каждого пути |
| Native heading / существующая feed-проверка / fonts | Все true; ограничение feed-проверки разобрано ниже |
| PHP in-flight / gateway errors | 0 / 0 |
| `Array.from(document.images).every(i=>i.complete)` | **false** |
| Cleanup, отсутствие новых аккаунтов/заказов/писем | PASS |

Наблюдение продолжалось с **02:55:19.779076** до **02:55:44.811877 МСК**, 25032.831 мс и 594 опроса. После timeout браузер закрывался **02:55:44.816128–02:55:44.956816**. Итоговый reason: `GUEST_NATIVE_BOOT_NOT_SETTLED_BEFORE_TEARDOWN`. В отличие от 001, финальной ошибки записи ответа gateway в 002 нет. Это подтверждает конкретные завершённые API-запросы 002; не доказывает задним числом точную TLS-причину 001.

## Почему blanket image-критерий избыточен

Повторно сверены 138610 байт принятого `js/vs-shop.min.js`, SHA-256 `1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c`:

- `card(p,opt)` выставляет `loading` в `eager` или `lazy` по `opt.eager`.
- `grid(items,cls,eager)` передаёт `eager && i<4` каждой карточке.
- `vHome()` вызывает `grid(..., true)`: первые четыре карточки домашней ленты — eager, последующие могут быть lazy.
- В других native экранах lazy применяется к миниатюрам галереи, фото отзывов, изображениям корзины и заказа. Эти ветки прочитаны как исходник и в данном гостевом сценарии не запускались.

Таким образом, штатное оформление допускает разные политики загрузки изображений. Общая готовность всех `document.images` — добавленное harness-условие, выходящее за контракт конкретного favicon и завершения трёх native API. Его удаление из acceptance не означает принятия всех картинок или визуального оформления.

**Нельзя утверждать, что незавершённая картинка 002 была lazy.** В первичке есть только общий false. Не сохранены путь, loading, число pending, событие начала её запроса или связь с ResourceTiming. Более того, первые четыре native home-карточки имеют eager — это не позволяет подменить неизвестное объяснением про lazy.

Дополнительно обнаружена точность DOM-критерия: `feed_settled` сейчас принимает `.vss-grid` или `.vsl-empty`; native `skel()` тоже создаёт `.vss-grid`, а `errBox()` — `.vsl-empty`. Сам этот boolean не отличает skeleton/ошибку от успешной ленты. Для следующего узкого прогона достаточно уточнить его до успешной native grid без `.vss-card--sk`; для закреплённой фикстуры одного товара — наличия её native карточки. Это наблюдение не объявляется фактической причиной BLOCKED 002.

## Минимальная корректировка только harness

Из acceptance следует убрать общий `every(document.images.complete)`, оставив четыре favicon assertions, source pin, native heading и точный успешный feed-критерий, ResourceTiming и terminal gateway GET 200 для `me/tree/home`, PHP in-flight 0, fonts loaded и конечный 25-секундный предел.

Изображения оставить диагностикой: total/complete и pending по `lazy/eager/unspecified`; для pending — безопасный same-origin pathname, loading, complete, положительные natural dimensions, количество совпавших завершённых ResourceTiming и отдельный статус наблюдения request-start. Отсутствие завершённого ResourceTiming **не доказывает**, что запрос не начинался; без полного start-capture требуется UNKNOWN. Один `currentSrc` также не является сетевой квитанцией.

Никаких scroll/click/fetch, reload, изменения `loading/src`, CSS или native JS для принудительной загрузки дополнительных картинок. Все ошибки gateway, включая возникшие при закрытии браузера, сохраняют силу блокера. Если уже начавшийся ресурс даст write error, его нельзя исключить как «безопасную lazy-картинку».

Новый результат должен быть отдельной квитанцией 003 только гостевого favicon-кейса. 001 и 002 остаются неизменными историческими BLOCKED; метрики, входы, заказ и Timeweb не повторяются.

## Сохранение артефактов

Native source pins после 002 совпали, PHP fatal и unknown includes — 0. В свежей базе users/orders/items/checkouts/reserved units — 0; принятых писем и новых browser mail events — 0; исходные две prebrowser MAIL_DENIED сохранены. Cleanup завершён.

Автор добавил только [ACTUAL-002-REVIEW.json](ACTUAL-002-REVIEW.json) и этот файл. Source/probe [DELIVERY-FREEZE.json](DELIVERY-FREEZE.json) и разбор 001 не изменены. Это рекомендация к узкой проверке runtime; успешный 003 здесь не заявляется.
