# QA74-5 · вопросы Timeweb о web-PHP

**DRAFT_NOT_SENT. Не отправлено.** Подготовлено 2026-12-05T19:36:33.472507+00:00. Это точное описание недостающего read-only доказательства. Запрос не содержит просьбы изменить PHP, права, конфигурацию, перезапустить процессы или создать диагностические файлы.

## Объекты и контекст

Нужны метаданные текущего исполнения отдельно для `viksale-review-cc131013.tw1.ru` и `viksale-shop-review-cc131013.tw1.ru`. В штатной панели 05.12.2026 19:12:35 UTC для обоих виден выбор PHP 8.4. Общая страница provider PHP показала 8.4.28; CLI отдельно показал 8.4.28 / cli. Эти наблюдения не дают full version/SAPI/modules именно целевых vhost. Источники: [PANEL](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/live/SITES-READONLY.json), [PROVIDER_WEB](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-PROVIDER-WEB-PHP.json), [CLI](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json).

Второй vhost рассматривается только как предложенная площадка будущего закреплённого П55/П59; текущая установленная реализация native Shop не объявляется этим кандидатом. Подтверждение фактов текущего vhost не должно называться проверкой ещё не установленного кандидата.

## Вопросы, по каждому vhost отдельно

1. Какова **фактически исполняемая полная версия PHP** (включая patch) и **SAPI**? Укажите время наблюдения и источник: конкретный existing site-specific runtime view или операторская metadata-квитанция. Если доступны только выбранные настройки, просим явно обозначить это и оставить effective поля неизвестными.
2. Как запрос именно этого vhost связан с PHP worker/pool? Достаточны неперсональные aliases `BOARD_WEB` / `SHOP_WEB`, вид архитектуры (например FPM pool или CGI worker) и boolean/equality labels: принадлежат ли version/modules этому же worker, разделены ли execution identities и охватывает ли контекст только согласованные тестовые сайты. Реальные UID, usernames, полный путь корня, socket path и конфиг не нужны. Если FPM не используется, укажите альтернативный механизм и его source-backed связь с vhost; N/A без объяснения не закрывает вопрос.
3. В текущем web worker Доски доступны ли `PDO`, `pdo_mysql`, `mbstring`, `ctype`, `json`, `session`, `hash`, `openssl`, `filter`, `fileinfo`, `gd`? Нужны только булевы значения по каждой позиции. Есть ли подтверждённая поддержка WebP в GD именно в этом контексте, без обработки или записи изображения?
4. В текущем web worker предложенной Shop-площадки доступны ли `PDO`, `pdo_mysql`, `mbstring`, `ctype`, `json`, `session`, `hash`, `openssl`, `filter`, `fileinfo`, `iconv`, `sodium`, и доступна ли `sodium_crypto_secretbox`? Нужны только version/module/function bool. Этот список — контракт принятого П55/П59 API-сценария; он не утверждает исчерпывающий состав возможностей полного Shop UI/media.
5. Есть ли в уже подключённом доступе **существующий штатный способ чтения** этих site-specific данных? Просим назвать страницу/metadata-источник и минимальную роль только на его чтение, если текущая роль её не видит. Создавать новый доступ/endpoint, публиковать phpinfo, менять runtime или запускать обработчики с побочными действиями не просим. Если источник недоступен, достаточно указать конкретное отсутствующее поле и ограничение охвата.

## Формат достаточного ответа

| Поле | Board | Предложенная Shop-площадка |
|---|---|---|
| `observed_at_utc` и existing source/receipt | Обязательно | Обязательно |
| exact vhost | `viksale-review-cc131013.tw1.ru` | `viksale-shop-review-cc131013.tw1.ru` |
| effective full PHP version и SAPI | Версия + строка SAPI либо явное UNKNOWN | Версия + строка SAPI либо явное UNKNOWN |
| extension bool | 11 перечисленных | 12 перечисленных |
| feature bool | GD WebP | sodium secretbox |
| runtime↔worker↔vhost linkage | Неперсональный alias + equality/scope | Неперсональный alias + equality/scope |
| worker isolation coverage | Известные same/different/unknown и граница источника | Известные same/different/unknown и граница источника |
| observation scope | CURRENT_TARGET_RUNTIME | CURRENT_TARGET_RUNTIME; candidate not yet installed |

## Приёмка ответа

**PASS для получения runtime metadata** возможен, когда все обязательные поля имеют источник и время для каждого vhost, относятся к реальному web worker и не являются подстановкой CLI/provider-данных. N/A для FPM pool допустим только при доказанной CGI/иной архитектуре и наличии альтернативной связи worker с vhost. UNKNOWN/невидимый модуль/неустановленная связь оставляет соответствующий факт BLOCKED.

Затем сопоставляется профиль с принятыми песочницами PHP 8.3.6 / CGI: у Доски common10+GD; у П55/П59 common10+iconv+sodium+secretbox. Отличие версии само по себе не объявляется несовместимостью. Если обнаружено существенное отличие, фиксируются конкретное свойство и минимальная проверка затронутого сценария в разрешённой песочнице; полная прежняя матрица автоматически не повторяется.

**Не включать в ответ:** полный phpinfo, env или конфигурационные значения, DSN, логины/пароли/ключи, usernames, персональные данные, рабочие таблицы или их содержимое. Не требуется писать файлы, обращаться к рабочей БД, запускать приложение, отправлять письма либо менять любой параметр Timeweb.
