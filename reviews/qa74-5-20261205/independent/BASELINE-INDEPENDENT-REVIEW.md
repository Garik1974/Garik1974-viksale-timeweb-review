# QA74-5 · независимая сверка исходных выводов

Результат статической сверки: **PASS**. Решение о допуске: **HOLD**.

Сверены 253 точечных source/hash/scope условий; PASS 253. Приложения, старые сценарии, Timeweb, БД, SMTP, Actions и браузер не запускались. Полная детализация — [JSON](BASELINE-INDEPENDENT-REVIEW.json).

Подтверждена корректность разграничения panel configuration и target runtime, три контекста магазина, scoped исходных pins, разный Board/P55 auth-mail stack и snapshot-only GitHub counts. Native manifest не заменяет installed inventory. Все шесть target гейтов должны оставаться BLOCKED.

До публикации необходима отдельная сверка проекта применения/отката и точных финальных байтов общей матрицы, отчёта и журнала.
