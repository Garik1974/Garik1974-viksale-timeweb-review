# QA74-10: разбор фактического прогона favicon 001

**Favicon — PASS, 4/4. Общий прогон 001 остаётся BLOCKED.** Автоматическая загрузка оригинального значка доказана; остановка относится к завершению фонового гостевого запроса `/api/v7/shop/me`. Этот разбор — интерпретация автором направления собственной проверки, а не независимая аттестация своего probe.

## Закреплённая первичка

[Прогон 47584248654](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47584248654), execution commit `07145da6f87e692db53eb941e295d3ceb44b3478`, result commit `c98be3bc81e245471d2b907b3efc5f6215db4e60`. Время МСК: **06.12.2026 02:47:17.767528–02:47:34.113771**. Среда: изолированный Ubuntu/native CGI/Chrome через loopback; Chrome и ChromeDriver 158.0.8127.88, PHP 8.3.6. Установок ПО — 0.

| Артефакт | Байт | SHA-256 |
|---|---:|---|
| [QA7410-FAVICON.json](../evidence/run-001/favicon/QA7410-FAVICON.json) | 42125 | `fbf52e9c1253cd0ee521aaf65d40cab05217b6008c66bc49533c1f0b2447ff5a` |
| [FAVICON-BROWSER-RECEIPT.json](../evidence/run-001/favicon/FAVICON-BROWSER-RECEIPT.json) | 6752 | `d89b3bedbe856898f7c3312a50c77aab92701551abaa36568b8a2f2ad2373cf9` |

Кандидат: 141 native-файл, tree SHA-256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`. Единственное добавление к принятым 140 файлам — `assets/img/favicon/favicon.ico`; корневой `/favicon.ico` не добавлен и не переадресован. После исполнения точны 142 файла: 141 native и ранее закреплённое отдельное синтетическое изображение товара.

## Что доказано браузером

| Шаг | Статус | Наблюдение |
|---|---|---|
| Native HTML и связь `<link rel="icon">` с DOM | PASS | Гостевой `/market/` — HTTP 200; единственная ссылка в head и в DOM ведёт на `/assets/img/favicon/favicon.ico`, sizes `48x48`. |
| Автоматический запрос Chrome | PASS | GET того же пути, requestId `2438.87`, тип `Other`, initiator `other`; ответ 200, загрузка завершена. |
| Байты именно этого ответа | PASS | `Network.getResponseBody`, 7522 байта, SHA-256 `f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684`; фактический MIME `image/vnd.microsoft.icon`. |
| Связь со static ledger | PASS | Gateway записал `PINNED_STATIC`, 200, тот же размер, SHA и MIME. |

Дополнительный browser fetch **не выполнялся**. Ручной запрос не выдаётся за автоматический. Сетевой `encoded_data_length=7695` не подменяет длину тела 7522 байта. Исходный HTML и тело ответа не сохранялись в отчёт.

## Первое различающееся наблюдение

| Событие | Время МСК 06.12.2026 |
|---|---|
| Gateway начал штатный `/api/v7/shop/me` | 02:47:32.485521 |
| Probe завершил все четыре favicon-проверки | 02:47:32.558291 |
| Gateway зафиксировал ошибку записи ответа `/me` | 02:47:32.586914 |

`/me` начался за **72.770 мс до** окончания probe; `SSLEOFError` возник на `response-write` через **28.623 мс после** него. PHP успел сформировать статус 200, но terminal gateway row имеет 502. Это первая незакрытая граница: favicon уже получен, а успешная доставка фонового ответа гостевой инициализации ещё не доказана.

В точном worker из выполненного bundle после `run_favicon_probe` идут `browser.safe_observations()`, `browser.close()`, затем строгие postconditions. Пустой финальный `browser_receipt.http` не доказывает простой сети: probe читает performance events и сохраняет только свои target paths; более ранний requestWillBeSent для `/me` мог быть уже потреблён до последнего Browser.drain.

**Гонка закрытия браузера — обоснованная версия причины, а не полностью доказанная причина TLS-ошибки.** В 001 нет точной wall-clock отметки `browser.close`; `safe_reason=UNCLASSIFIED`, `ssl_reason=null`. Ошибка не исключается из проверки, статус 001 не переписывается.

## Минимальное условие перед завершением следующего узкого прогона

Сверен неизменный native `js/vs-shop.min.js`: 138610 байт, SHA-256 `1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c`. `frame()` создаёт оболочку до окончания bootstrap. Затем `boot()` вызывает `me`; у гостя `refreshCart()` и `loadFav()` завершаются локально. После `render()`/`vHome()` появляется `#vssMain #vssHelloH`, запускаются native `tree` и `home`, а результат `home` заменяет skeleton ленты. Поэтому `readyState=complete`, наличие `#vss` и успешный favicon сами по себе не подтверждают окончание native boot.

После favicon assertions, **до `browser.close`**, достаточно ограниченного 25 секундами наблюдения:

1. В том же гостевом документе появился `#vssMain #vssHelloH`; native лента вышла из состояния загрузки и достигла ожидаемого успешного состояния.
2. Для точных same-origin путей `me`, `tree`, `home` есть ResourceTiming с `responseEnd > 0` и соответствующие завершённые gateway GET 200 без ошибок.
3. Под имеющимся process lock нет активного native PHP; отображённые native изображения завершились, шрифты загружены.
4. Сохраняются времена начала/окончания ожидания и закрытия браузера. По timeout — точное незавершённое условие и BLOCKED, затем обязательная очистка.

Пустой `php_processes` отдельно недостаточен: runtime убирает CGI из этого набора **до записи ответа**. Условие завершённых gateway rows нужно сохранить. Если добавляется счётчик активных gateway handlers, его граница должна охватывать запись ответа до terminal `finally`, без требования закрыть все idle keepalive-соединения.

Это наблюдение фактического завершения штатной страницы: без нового GET/fetch, reload, кликов, изменения DOM/CSS, перенаправления сети или фиксированной задержки, выдаваемой за доказательство. Повторяется только гостевой favicon-кейс на том же кандидате и неизменном probe. Проверки всех gateway errors, PHP fatal, источников, отсутствия записей/писем и очистки остаются строгими. Parent сообщил о подготовке такого runtime gate; данный разбор 001 не аттестует новую реализацию или ещё не полученный результат 002.

## Сохранённые границы

В 001 PHP fatal — 0, неизвестных includes — 0, native source pins совпали. В свежей базе orders/items/checkouts/reserved units — 0. Локальный приёмник принял 0 писем; в журнале сохранены только две ожидаемые prebrowser `MAIL_DENIED`. Cleanup завершён. Итоговый объект `guest_postconditions` не записан: проверка останавливается раньше на `GUEST_NATIVE_RUNTIME_ERROR`; успех этого объекта не заявляется.

Новых запусков, изменений кандидата/probe/runtime, действий Timeweb, писем или платежей автор разбора не выполнял. Существующий [DELIVERY-FREEZE.json](DELIVERY-FREEZE.json) остаётся 2267 байт / `c2fae42213a5bdadf8fc2eb7710e44cb6cde5edc0aa61d7ebedc40d8ac3ed52d`. Эти два review-файла — дополнение вне прежней source/probe freeze. Полные pins выполненного bundle и прочитанного кода приведены в [ACTUAL-001-REVIEW.json](ACTUAL-001-REVIEW.json).
