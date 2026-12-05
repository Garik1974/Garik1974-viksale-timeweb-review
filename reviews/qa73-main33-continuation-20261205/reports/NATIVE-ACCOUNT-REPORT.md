# QA73 · браузерный кабинет после QA72

**Итог: PASS в изолированной копии.** Точная причина воспроизведённого исключения — `page.wait_for_function` пытался выполнить строку JavaScript через eval, а штатная CSP кабинета запрещает `unsafe-eval`. Приложение и его CSP не менялись. После замены способа ожидания в тесте штатный кабинет, выход кнопкой и отказ после выхода прошли.

Среда: GitHub Actions Windows Server 2025, одноразовая WSL1 с Ubuntu 24.04, Apache 2.4.58, PHP 8.3.6 CGI, MySQL 8.0.46, Chrome 158.0.8127.89, Playwright 1.65.3. Chrome и Playwright совпадают с версиями исходного QA72. Значение PHP 8.4.28 для Timeweb взято только из исторического поля QA72. Текущая версия PHP площадки этим прогоном не измерена; допуск площадки не подтверждён.

## Исходное доказательство

Артефакт запуска [47531345524](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47531345524) имеет `chrome.status=FAIL`, `phase=NATIVE_ACCOUNT_WIDGET`, `exception_type=Error`. Сообщение и стек исключения не записаны: общий обработчик в `chrome_flow.py` сохранил лишь тип. Поэтому одного старого JSON недостаточно для дословного восстановления ошибки.

Архив исходного прогона `uploads/qa72-candidate-native-20261205-005/qa72-native-candidate-input.zip` получен из commit `7d988dd1ee0fe626c6937d6f7c504486d5a09112`; 1 378 916 байт, SHA‑256 `68f2c64ff6504631c62a8a4531081d6654a66fe1cbe7f12236be1a8fe6c4d39e`. Он совпадает с SHA в первичном артефакте. Git blob `eb32a5f97c75d854facef6edd337690c80fe9fa3`.

## Узкая диагностика

Фаза состоит из трёх вызовов: ожидание видимости `#vslOverview`, ожидание формы `/account/logout`, затем строковый `page.wait_for_function("document.querySelector('#vslOverview') && !document.querySelector('.vsl-skel')")` (строка 229 исходного скрипта).

Штатный `customer-bootstrap.php:13` устанавливает `Content-Security-Policy` со `script-src 'self'`, без `unsafe-eval`. В новом прогоне сначала успешно подтверждены единственный виджет и единственная форма выхода, затем точный старый вызов воспроизвёл `Error` с `EvalError` и прямым указанием на запрет `unsafe-eval`. Причина подтверждена новым наблюдением при неизменных приложении, вызове и версиях браузера/Playwright. Старый артефакт не сохранял само сообщение; дословный текст первоначального исключения восстановить из него нельзя.

## Продолжение для изолированного прогона

Задание `qa73-native-account-20261205-001` переиспользует неизменный исходный архив. Две небольшие накладки меняют только браузерный тест и идентификатор/имя отчёта. Приложение, CSP, PHP-маршруты, шаблоны, CSS и JS не меняются.

Для нового одноразового профиля одна штатная форма создаёт синтетическую сессию через уже проверенный закрытый приёмник. Это подготовка состояния к продолжению. Проверка кнопки витрины, девять GET/HEAD CSS/JS, визуальные сравнения, QA71 и откат не повторяются.

Новый тест разделил каждый из трёх вызовов на отдельный шаг, повторил исходный `wait_for_function` и сохранил безопасную первую строку ошибки при подтверждённом CSP-отказе. Затем ожидания DOM через локаторы прошли без изменения политики приложения. Вложенное `qa72_exception_reproduction.status=FAIL` фиксирует намеренное воспроизведение старой ошибки; итог нового браузерного сценария и приложения — `PASS`.

Условия приёмки: штатный виджет показывает синтетического владельца; API обзора возвращает его данные; кнопка «Выйти» отправляет штатную форму; `POST /account/logout` даёт 303; повторный `GET /account/` даёт 303 на `/account/login`; `GET /account/api/overview` после выхода даёт 401; отдельная проверка в одноразовой БД показывает ноль активных и одну отозванную сессию. Транспорт браузера принимает только CONNECT к фиксированному собственному loopback Apache. Доставка писем за пределы одноразового приёмника выключена унаследованным стендом.

## Фактический результат

[Actions 47532889516](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47532889516), attempt 1, завершён 5 декабря 2026 года в 17:56 МСК: `success`. Исходный commit `8fdfdae7a395a3ce2434dbebb403476e75ed9911`; commit доказательств `43c675f3e71b9ae8beb1120f47658a4205167211`.

| Шаг | Статус | Наблюдение |
| --- | --- | --- |
| Точная диагностика старого вызова | PASS | `Error` / `EvalError`, `csp_eval_rejected=true`, `PLAYWRIGHT_STRING_EVALUATION_REJECTED_BY_NATIVE_CSP` |
| Штатный кабинет | PASS | Документ 200; один `#vslOverview`; skeleton 0; штатная оболочка видима; заголовок `h1.vsl-h1` содержит синтетического владельца |
| Штатный API обзора | PASS | 200; синтетический владелец подтверждён; два объявления как в фикстуре |
| Выход кнопкой | PASS | Единственная видимая штатная кнопка отправила форму; `POST /account/logout` — 303 на `/account/login` |
| Повторный доступ после выхода | PASS | `GET /account/` — 303 на `/account/login`; `GET /account/api/overview` — 401 |
| Сессия после выхода | PASS | В одноразовой MySQL: active 0, revoked 1 |
| Изоляция этого прогона и очистка | PASS | Только loopback Apache/MySQL/SMTP; одно письмо в RAM-приёмнике; external delivery false; временные процессы и каталоги удалены |

Первичная безопасная строка ошибки начинается с `Page.wait_for_function: EvalError: Evaluating a string as JavaScript` и указывает `unsafe-eval` / `script-src 'self'`. SHA‑256 полного сообщения: `3d2eef06bdad3e05d462df9757a98671f711a679264467f5cc50205eb7e3a37f`.

### Доказательства

- [Фактический JSON кабинета и выхода](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/43c675f3e71b9ae8beb1120f47658a4205167211/persistent-results/47532889516/tasks/qa73-native-account-20261205-001/artifacts/QA73-NATIVE-CONTINUATION.json).
- [Квитанция входных байтов](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/43c675f3e71b9ae8beb1120f47658a4205167211/persistent-results/47532889516/tasks/qa73-native-account-20261205-001/artifacts/QA73-NATIVE-INPUT-RECEIPT.json): исходный архив QA72 неизменен, `application_files_changed=0`, производный архив SHA‑256 `b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1`.
- [Манифест сохранённых доказательств](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/43c675f3e71b9ae8beb1120f47658a4205167211/persistent-results/47532889516/PERSISTENCE_MANIFEST.json).
- [Фактически исполненный браузерный тест](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/43c675f3e71b9ae8beb1120f47658a4205167211/persistent-results/47532889516/tasks/qa73-native-account-20261205-001/workspace/overlay/chrome_flow.py).

### Проверка байтов и пределы

Три файла ветки сверены по Git blob SHA и по манифесту. Долговременные Git-файлы имеют LF, манифест содержит размеры и SHA‑256 исходных Windows CRLF. Единственная обратимая замена LF → CRLF даёт точное совпадение всех трёх размеров и хешей. Actions ZIP отдельно не скачивался. Для основного JSON: Git LF — 9 289 байт, SHA‑256 `4e7024b4243dc903d73eab16e3a764d550c0052bbb141ca7946899154aff9d93`; Windows CRLF по манифесту — 9 559 байт, SHA‑256 `3b574dbccefeb9fbc5b66d5f5c4b6f967bd0c862cc1fef085ff6340f39fc3c9d`. Подробности — `actual/QA73-NATIVE-ARTIFACT-VERIFICATION.json`.

Никакой серверный фикс для этого исключения не нужен. Приёмка на Timeweb остаётся отдельной: сначала требуются доказательства изоляции фактических веб-PHP/БД и закрытой почты. Набор QA72 по девяти CSS/JS, оформлению и откату переиспользован; заново его не запускали.
