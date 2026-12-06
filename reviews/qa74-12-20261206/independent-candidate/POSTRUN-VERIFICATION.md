# QA74-12 — независимая проверка после единственного ACT-прогона

**PASS_BOUNDED_ACT_CANDIDATE_POLICY_ISOLATION_AND_SINGLE_RUN_VERIFIED**

Run **47595589351**, attempt **1**, execution commit `3bb98914ff8271b7efd2b5c6df382d1adfb23034`, results commit `c3749d27758bce7a4e99c730b710dc6ee28d2b73`. Свежий запрос GitHub по execution commit вернул ровно этот run; карточка run подтверждает completed/success и attempt 1. Время исполнения: **06.12.2026 04:56:09.492876–04:56:32.516098 МСК**.

Первичка `QA7411-EXECUTION.json`: **PASS**, 3 750 байт, SHA-256 `755cfdb31338b79ea62ef0445252899ffcf0de519fadec7b5d1eadaf35a2e6cc`. `act/QA7411-ACT.json`: **PASS**, 472 763 байта, SHA-256 `c9e46f857206c4e82fbd5f1ea8f0835a32769e4dbf2ca486864e2b2ca53be1c0`. Native status — `PASS_NATIVE_ACT_TO_P59_SYNTHETIC_ONLY`; **12/12 шагов PASS**. Три свежие первички GitHub побайтно совпали с локальными.

Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767` сохранён: **141 native-файл**, tree SHA-256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`, дельта 0. До прогона все байты независимо пересчитаны; после прогона первичная runtime-квитанция подтверждает exact для 142 файлов — 141 native и одного прежнего синтетического media. Все 22 input member также остались exact. Policy/roles/feature fingerprints before и after равны друг другу и прежнему QA74-11. Политика нового устройства владельца остаётся BLOCKED.

Поле `sources.application_bytes_modified=true` относится к исторической сборке: неизменённый `environment/linux_flow.py` после восстановления FULL136 и применения семи прежних изменений выставляет этот флаг для готового закреплённого кандидата из 141 файла. Исходник проверен побайтно: SHA-256 `b9aa933a0ca8e579f30163cc8a177f7b33cc7e83b9229d865c0bb0c6393d85ac`. Неизменённый worker после проверки tree SHA отдельно записывает `modified_relative_to_pinned_QA7410_candidate=false`. Поэтому этот исторический флаг не означает изменения кандидата в QA74-12; его дельта равна нулю.

Среда: прежние Ubuntu 24.04 image 20261129.29.1, Python 3.12.3, PHP CLI/CGI 8.3.6, MySQL 8.0.46, headed Chrome/ChromeDriver 158.0.8127.88 через Xvfb. Отдельный namespace содержит только lo, внешних интерфейсов/default routes нет. БД — новый приватный datadir; два точных CREATE, нулевая исходная метрика. Закрытая FIFO-почта приняла ровно одно auth_code и одно login_code; внешний транспорт, relay и постоянное хранение OTP отсутствуют.

SQL, API и DOM согласованы: online **3**, guests **2**, users **1**, users_in_today **1**. Capture readiness: три стабильных кадра за **37,6 мс**, без fixed sleep. Сохранены **6 PNG — три пары по двум снимкам на плитку**, и 6 диагностических записей. В каждой записи label/value/caption/rect до и после соответствующего capture совпали, field differences пусты. Побайтовое или попиксельное равенство PNG этим отчётом не утверждается.

Процессы и приватные деревья убраны, браузеры закрыты, остатки namespace и принудительные kill — 0. Установок, Timeweb-запросов, внешних писем, реальных платежей и commerce-записей — 0.

Старый run 47589083488 по свежему ref остаётся на `32b96349b3347dbe5dbddfa05fefaa7f9a1af3ce` со своим **BLOCKED / ACT_METRIC_CHANGED_DURING_CAPTURE**. Новый PASS не доказывает задним числом конкретную причину старого отказа. Приняты только online/users_in_today в этой синтетической фикстуре; восемь иных метрик, ADSRC-01 и GROWTH-01 не повышены. **Timeweb — HOLD.**
