# QA74-10: favicon 003 — итог направления

**PASS: 5/5 — четыре проверки favicon и завершение штатной гостевой инициализации перед закрытием браузера.** Принято единственное добавление оригинального `assets/img/favicon/favicon.ico` в отдельный изолированный кандидат. Это не приёмка всей графики или темы и не изменение допуска Timeweb.

## Закреплённый прогон

[Run 47585517070](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47585517070), execution commit `b9f7bc7ae763212d6ddb869426238825ed6fc057`, result commit `07e89d181fbfa69e0dce74642b6124841328fd8f`. МСК: **06.12.2026 03:01:45.045128–03:02:00.181568**. Изолированный Ubuntu/native CGI/Chrome через loopback; Chrome и ChromeDriver 158.0.8127.88, PHP 8.3.6. Установок — 0.

| Артефакт | Байт | SHA-256 |
|---|---:|---|
| [QA7410-FAVICON.json](../evidence/run-003/favicon/QA7410-FAVICON.json) | 48618 | `fe73dc6d349cd71c6a64a9e6be98206427cae481307647dc76c3b1bcbdcea417` |
| [FAVICON-BROWSER-RECEIPT.json](../evidence/run-003/favicon/FAVICON-BROWSER-RECEIPT.json) | 6754 | `1e7e693b9af240ab285915aed321f2b1264e32413b040be1f1a0d1e7d2a47c9b` |

Точный input 003: **265997 байт**, SHA-256 `3588fd64a797047518d810501a3a5b17d4f6febf30c8c8fec7425ea7017e50f0`, совпадает с REQUEST-003. Прочитан worker внутри: **16547 байт**, SHA-256 `1a3c309dd52c2aff2ab89b9943a2834364f2389f7e8c21cdbb297491a450e1a1`.

Кандидат: **141 native-файл**, tree SHA-256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`. Прежние 140 файлов сохранены; единственное native-добавление — canonical favicon. Корневой `/favicon.ico` не добавлялся. После исполнения точны 142 файла: 141 native и ранее закреплённое отдельное синтетическое изображение товара. Favicon-probe неизменён: `67c99830d31985b86330d80306ae1a8b590f5f9cbdd0aaac232a905b790031d2`.

## Браузерное доказательство

| Шаг | Статус | Факт |
|---|---|---|
| Native HTML и DOM link | PASS | Гостевой `/market/` — 200; единственный canonical rel=icon с sizes `48x48`. |
| Автоматический запрос Chrome | PASS | GET `/assets/img/favicon/favicon.ico`, requestId **2498.87**, HTTP 200; загрузка завершена. |
| Тело того же ответа через CDP | PASS | **7522 байта**, MIME **image/vnd.microsoft.icon**, SHA-256 **f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684**. |
| Static source correlation | PASS | Gateway PINNED_STATIC: 200, тот же размер, SHA и MIME. |
| Native guest settlement | PASS | `me/tree/home` завершились в ResourceTiming и gateway GET 200; native home heading, реальная grid без skeleton, error-state отсутствует; fonts loaded, PHP in-flight 0. |

Дополнительного browser fetch нет; автоматический запрос и прочитанное тело связаны одним requestId. Сырые HTML/тела ответов не опубликованы.

Settlement занял **222.725 мс, 4 опроса** при пределе 25 секунд. Завершился **03:01:59.000469 МСК**; закрытие браузера — **03:01:59.009375–03:01:59.478493**. Новых запросов приложения или DOM-изменений helper не выполнял. Наблюдавшихся после probe незавершённых запросов — 0; это ограниченная область захвата, не заявление о реконструкции всех более ранних событий.

## Диагностика изображения и предел вывода

В 003 из 19 DOM-изображений одно оставалось incomplete: **`/assets/img/logo-text-light.webp`, loading=lazy**. Eager/auto pending — 0. После probe начало запроса этой картинки не наблюдалось; фаза до probe явно **UNKNOWN**. Нулевое число завершённых ResourceTiming не доказывает отсутствия запроса. Изображение оставлено диагностикой, а не критерием favicon.

Это наблюдение относится только к **003**. Оно не идентифицирует неизвестную pending-картинку 002 и не доказывает причину прежнего тайм-аута. Приёмка всей графики, принятой зелёной темы и визуального эталона этим прогоном не закрывается.

## Итог и сохранение истории

После закрытия браузера: **gateway 51 запрос / 0 ошибок; PHP fatal 0; unknown includes 0; все native pins точны; cleanup PASS**. Users/orders/items/checkouts/reserved units — 0. Принятых писем и новых browser mail events — 0; две ожидаемые prebrowser MAIL_DENIED сохранены. Действий Timeweb, реальных платежей, изменений доступа и повторного полного заказа нет.

Исторические результаты **001 BLOCKED** и **002 BLOCKED** сохранены. Новый **003 PASS** завершает направление оригинального favicon на закреплённом изолированном кандидате. Полные pins и ограничения — в [ACTUAL-003-REVIEW.json](ACTUAL-003-REVIEW.json).

Этот разбор выполнен автором направления и не назван независимой проверкой собственного probe. Добавлены только два review-файла 003; исходный freeze, probe, кандидат, runtime и прежние review-файлы не изменены. Дополнительных запусков и тестов автор не выполнял.
