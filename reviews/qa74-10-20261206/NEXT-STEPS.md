# QA74-10 — оставшиеся входы

Два заданных направления QA74-10 закрыты в ограниченном объёме. Дополнительных прогонов в этом объёме не требуется. Timeweb — **HOLD**.

1. **METRIC_INTEGRATION — BLOCKED.** Подтвердить точные связи производителей, схем и кандидата для 10 показателей приложения. PASS ограниченных функций сохранён. Заказы с оплатой при получении из vs_biz_orders не заменяют оплаченные vs_orders. [Точная исходная запись](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c29b64f74c22d48e76c36bba3b5cb381f42616b5/reviews/qa74-9-20261206/metrics/CONTRACTS.json).

2. **VISUAL_REFERENCES — BLOCKED.** Нужны утверждённые зелёные CSS/JS с ревизией и SHA-256; точные desktop/mobile эталоны с состоянием, viewport и DPR; исходники original-shell.css/theme-button.js либо согласованный контракт извлечения. [Точная исходная запись](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c29b64f74c22d48e76c36bba3b5cb381f42616b5/reviews/qa74-9-20261206/appearance/MISSING-INPUTS.json).

3. **ROOT_FAVICON_INTENT — BLOCKED.** Если потребуется маршрут /favicon.ico, нужен оригинальный файл или документированное назначение маршрута. Canonical favicon уже PASS; alias не создавался. [Точная исходная запись](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c29b64f74c22d48e76c36bba3b5cb381f42616b5/reviews/qa74-9-20261206/appearance/FAVICON-CONTRACT.json).

4. **DEVICE_POLICY — BLOCKED.** Нужны совместимая миграция scope=device, происхождение эффективных owner/policy/channel входов, контракт локального приёмника для этой цели и доказательство исходной ветки. В QA74-10 политика и проверки доступа не менялись. [Точная исходная запись](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c29b64f74c22d48e76c36bba3b5cb381f42616b5/reviews/qa74-9-20261206/policy/MISSING-INPUTS.json).

5. **TIMEWEB_TW01_TW06 — BLOCKED.** Получить датированные квитанции целевой среды по шести условиям и затем решение владельца для точной описи. Подготовленный ранее запрос провайдеру остаётся неотправленным. [Точная исходная запись](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c29b64f74c22d48e76c36bba3b5cb381f42616b5/reviews/qa74-9-20261206/hosting/TW-EVIDENCE-MATRIX.json).

6. **SUMMARY_PRIVATE_HEADER — BLOCKED.** В отдельном согласованном изменении разрешить расхождение private,no-store обработчика и no-store общего writer. Ранее подтверждённые no-store и отказы доступа обычных ролей сохранены. [Точная исходная запись](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b0d3d633c57da52902bab0ad54bb9b8e90131f08/reviews/qa74-8-20261206/summary/RUNTIME-RESULT.json).

Полные подтверждённые сценарии QA74-7/8 не повторять. Исходная история и статусы 001/002 сохраняются.
