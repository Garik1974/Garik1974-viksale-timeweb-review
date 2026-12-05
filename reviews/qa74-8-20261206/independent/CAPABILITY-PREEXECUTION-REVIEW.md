# QA74-8 — предварительная сверка этапа capabilities без установок

**PASS только для закреплённого этапа чтения capabilities, после проверки опубликованных входов.** Время: **2026-12-06T00:57:50.486904+03:00 МСК**. Проверка не подтверждает наличие инструментов на фактическом runner или готовность регрессионного стенда.

## Закрепление

- Workflow `qa748-no-install.yml`: SHA-256 `1e4afc850673931186f5ebb8bfda098b2458c37b73bde5148e0df3e4bd67e43f`, 1207 байт.
- `dispatch.py`: SHA-256 `fe1bb95a2046990d00d81f1af4ffb7995ce7ba5e9f7891b98140eaa76ce6e6d9`, 5351 байт.
- Существующий `sandbox/publish_results.py` независимо прочитан на QA74-7 commit `2bf5173aaf7e85de7754b29c79cacfb7645771a2`: SHA-256 `c7e234a6e1c337bc5834ac3dd3925da6cc62135048d18cfe8ffe4567e34ebdee`.

Новый trigger ограничен `qa748-requests/**`; прежний Windows/inbox dispatcher не вызывается. Принимается ровно один новый request, checkout проверяется по `GITHUB_SHA`. Для нынешней публикации допустим только `task=capabilities`; ветка regression пока закрыта явным BLOCKED.

Вызовы ограничены чтением git revision/diff, существующих путей/версий PHP CLI/CGI, MySQL/mysqld, OpenSSL, Chrome/ChromeDriver и измерением PHP CLI modules с явным `-n` профилем. Они получают закрытый `SAFE_ENV`. Package manager, загрузка зависимостей, запуск браузерной сессии, сервиса БД или приложения отсутствуют. Publisher использует stdlib/git и отдельную ветку результатов.

## Исправленное замечание

Первоначальная версия теряла накопленную capability-проекцию при исключении. До публикации добавлен внутренний bounded catch: сохраняются components, версии, уже полученный PHP profile, stage и фиксированная причина. Пять чистых AST-моделей проверили успех, отсутствие PHP-CGI, timeout версии, отсутствие PHP-модуля и некорректный JSON. Все файловые/процессные операции в моделях подменены; ни один реальный компонент не запускался. Непредусмотренный текст исключения не попадает в квитанцию.

## Граница PASS

`READ_ONLY_EXISTING_COMPONENTS_AND_PHP_CLI_ONLY` обозначает бинарные version checks и CLI-профиль. Web-CGI и ChromeDriver session явно имеют `tested=false`. Следующий регрессионный этап требует отдельной заморозки и независимой проверки. Отсутствие нужного инструмента означает BLOCKED без установки. Исходная device-policy и Timeweb остаются BLOCKED/HOLD.

Точные pins, модели и границы находятся в [CAPABILITY-PREEXECUTION-REVIEW.json](CAPABILITY-PREEXECUTION-REVIEW.json). Фактический результат runner ещё не получен; этот reviewer ничего не публиковал и Actions не запускал.
