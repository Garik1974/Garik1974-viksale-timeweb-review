# QA74-21 — TW-01 Магазин отдельно

**Сверка сохранённых доказательств — PASS; TW-01 Магазина — BLOCKED; назначение будущего П55/П59 — OPEN. Timeweb HOLD.**

Среда: обычный Chat, только закрытый GitHub и статический анализ в памяти. Сверка **2026-12-06T11:30:22.000+03:00**. Новых наблюдений Timeweb, браузера, SQL, прогонов, установок и внешних сообщений — **0**.

Основа: **529fb291db956c50b9224a376fd049ed77b1b5e1**. Первичные квитанции: **29be55d76bd8f7ee756483194b1b7047f17d1522**. Кандидат **869d56919c50f5c4c6a6ab443ed977cff8d6d767**; COPY **00d76fdd0c078e675ad673cdfffe02339e819c48**. Установка этого кандидата на целевом Магазине не доказана.

## Что подтверждено и когда

| Источник и время МСК | Подтверждённое | Граница доказательства |
|---|---|---|
| [Настройки отдельного Shop](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-5-20261205/live/SITE-PHP-SETTINGS-READONLY.json), **05.12.2026 22:38:14.483** | Выбрана PHP8.4, присутствует обозначение ionCube, isolation=true | Полная фактическая версия web-PHP, SAPI, модули и worker не показаны |
| [Отдельная панельная привязка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-NATIVE-SHOP-PANEL-BINDING.json), **05.12.2026 20:01:00.920** | Exact href `viksale-shop-review-cc131013.tw1.ru`; каталог совпал с закреплённым native-Shop root | Реальное web-исполнение не наблюдалось; raw root не экспортировался |
| [Factory source projection](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-LIVE-NATIVE-SHOP-FACTORY-003.json), **05.12.2026 20:10:41.886816** | Пины `public_html/shop/index.php` и `public_html/shop/lib/Db.php`; лексические формы подключения и конструктора | Settings/constructor alias и эффективный loader не разрешены; приложение/config/БД не исполнялись. PHP8.4.28 относится к CLI этого наблюдателя |
| [Static DB input](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT-002.json), **05.12.2026 20:16:18.671954** | В статически объявленных входах host/port равны Доске, literal schema/principal отличаются | Это сравнение входных значений; actual connection, factory и права не проверены |
| [Общее provider phpinfo](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/QA741-PROVIDER-WEB-PHP.json), **05.12.2026 19:49:39.628** | Заголовок PHP8.4.28 | SAPI не распознан, связь с целевым Shop worker отсутствует |
| [Process snapshot](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-1-20261205/environment/background/QA741-LIVE-PROCESS-METADATA.json), **05.12.2026 20:03:08.407986** | Один shell текущего UID в ограниченном снимке | В квитанции прямо `CONFIRMED_BOARD_ROOT_ONLY_NOT_SEPARATE_SHOP_ROOT`; **покрытие Shop worker отсутствует** |

Последнее сохранённое Shop-наблюдение остаётся **05.12.2026 22:38:14.483 МСК**. Возраст на момент этой сверки — **46327.517 секунд**. Это описание времени, без придуманного TTL. Повторное чтение GitHub не обновляет время хостового наблюдения; непрерывность настроек после него не доказана. Даже исходная квитанция не закрывала actual runtime.

## Три разных контекста

| Контекст | Что есть | Что нельзя засчитать |
|---|---|---|
| Статический `/shop/` Доски | [Исходники ExactReferenceReader и HTML-форма manifest](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-TARGET-SHOP-ROUTE-V2.json); наблюдение **05.12.2026 19:30:25.384927 МСК** | Это не доказательство PHP/DB/runtime отдельного native Shop |
| Текущий отдельный native Shop | Панельная привязка и два закреплённых source-файла | Нет доказательства его полного исполняемого loader/root/worker/DB-контекста |
| Будущий П55/П59 | Предлагаемый отдельный тестовый Shop vhost | Владелец ещё не закрепил окончательное назначение vhost/root/entrypoint/bootstrap/manifest/test-schema/principal |

[Матрица TW-03](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json) хранит исторический кандидат **34fd008722d29e4439fcf76f853f04951302b502, 140 native files**, без подтверждения установки. Текущий 141-файловый кандидат не подставляется в эту квитанцию как уже установленный.

## Точные оставшиеся входы

| Поле | Минимальное доказательство | Владелец |
|---|---|---|
| Actual web-PHP и SAPI | Полная patch-версия и SAPI того же worker, обслуживающего exact Shop vhost | Хостер либо владелец с существующим site-specific runtime view |
| Модули и функции | Bool для PDO, pdo_mysql, mbstring, ctype, json, session, hash, openssl, filter, fileinfo, iconv, sodium; `sodium_crypto_secretbox` в профиле предлагаемого П55/П59 | Хостер / владелец представления |
| Root, entrypoint, bootstrap, source context | Связь exact vhost → устойчивый root alias → entrypoint/bootstrap → revision/manifest; выясненная цепь native factory/settings | Хостер для webroot; владелец для исходников и назначения |
| Worker/pool/OS identity | Связанные aliases и coverage. Pool N/A допустимо с подтверждённым объяснением архитектуры | Хостер |
| Native loader/роль/principal/schema | Actual loader → native SQL role → principal alias → **literal** test-schema alias. Полные grants/roles/DEFINER остаются отдельным TW-03 | Владелец привязки и хостер |
| Изоляция | Реальный метод и scope filesystem/process/DB/mail-egress; какие ресурсы общие и какие изолированы | Хостер |
| Свежесть и охват | Receipt ID, время UTC/МСК, exact vhost, источник/coverage, версия/непрерывность после старого наблюдения; UNKNOWN/N/A с причиной и владельцем | Поставщик квитанции |
| Назначение П55/П59 | Одна утверждённая владельцем цепочка vhost/root/entrypoint/bootstrap/manifest/schema/principal, с разграничением current и future контекстов | Владелец продукта |

Источник требований — [TW-01/TW-03 матрица](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json) и [закрытый шаблон QA20](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/timeweb/REQUIRED-RECEIPT-TEMPLATE.json). Сам шаблон — перечень неизвестных полей, не наблюдение.

## Два подготовленных вопроса — не отправлены

**Владельцу:**

> Подтвердите или исправьте предложенное назначение будущего П55/П59 для viksale-shop-review-cc131013.tw1.ru: какой текущий source context сохраняется, какой точный root/entrypoint/bootstrap и конечный manifest/commit должны обслуживать П55/П59, и какие отдельные literal test-schema/principal aliases им назначены? Нужна одна явная цепочка vhost → root → entrypoint/bootstrap → manifest revision → native loader/role → principal alias → literal test-schema alias, отдельно от статического /shop/ Доски и установленного native Shop. Установку этим подтверждением не выполнять.

**Хостеру или владельцу существующего представления:**

> Для viksale-shop-review-cc131013.tw1.ru предоставьте датированную квитанцию из уже существующего штатного представления либо ответ оператора: полная фактическая web-PHP/SAPI, перечисленные extension/function booleans того же worker, связь vhost → root/entrypoint → worker/pool → OS identity aliases и реальные границы filesystem/process/DB/mail-egress. Укажите источник, coverage и изменения после 05.12.2026 22:38:14.483 МСК. Если pool неприменим, поясните подтверждённую архитектуру; отсутствующие сведения отметьте UNKNOWN с владельцем. Без конфигураций, credentials, phpinfo/env dump, нового endpoint или исполнения приложения/SQL.

Используются устойчивые обезличенные aliases и отношения равенства, а не значения конфигурации, username/DSN/ключи/cookies/пароли. Никаких новых endpoint, чтения raw phpinfo/env, запуска приложения или SQL не предлагается в рамках этого этапа.

## Приёмка и следующий шаг

Агент может независимо сверить предоставленные квитанции, их даты, exact vhost, aliases, coverage и pinned hashes. Он не может вывести скрытый worker из переключателя изоляции или выбрать назначение будущего Shop за владельца.

Минимально нужно получить **подтверждение назначения П55/П59 от владельца** и **одну полную датированную квитанцию actual Shop runtime от хостера/существующего штатного представления**. После этого агент проверит соответствие выбранной цепи. Ни получение ответа, ни закрытие TW-01 сами по себе не закрывают остальные условия выпуска.

[Матрица](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json) сохраняется: **0/6 закрыто; TW-01–TW-06 BLOCKED; Timeweb HOLD**. Данные Доски, общее provider phpinfo, CLI и принятые GitHub CGI/browser PASS не используются как свидетельство web-runtime Магазина.

## Проверка входов и границы записи

**12 полных приватных чтений:** восемь первичных квитанций и четыре файла QA20. Для восьми primary и трёх QA20-полезных файлов совпали опубликованные bytes/SHA256/Git blob; CHECKSUMS привязан к Git blob закреплённого дерева. Все восемь primary blobs также совпали на текущей основе529. Дерево получено без усечения. Подробности — [INPUT-PINS.json](INPUT-PINS.json).

Автор: `/root/qa21_tw_shop`. Запись ограничена `reviews/qa74-21-20261206/timeweb-shop/`, detached Git objects; refs, workflows, продукт и существующие файлы не меняются. Локальная песочница, очередь DeepSeek и публичный репозиторий не использовались.
