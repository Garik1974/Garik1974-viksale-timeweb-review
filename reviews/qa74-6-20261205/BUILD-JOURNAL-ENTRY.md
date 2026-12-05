

## QA74-6 · 05.12.2026 · браузерный вход П55/П59, только песочница

Срез: 05.12.2026 23:25:10 МСК. База native source `091b28cd09cf3536104310331c02996f45da9808`; 136/136 файлов после обоих прогонов неизменны. [Отчёт](../qa74-6-20261205/QA74-6-REPORT.md), [пошаговая матрица](../qa74-6-20261205/STEP-MATRIX.json), [точные входы](../qa74-6-20261205/SOURCE-AND-INPUT-INDEX.json).

- 001, Actions 47564008320: 8 PASS / 8 BLOCKED; реальный native вход клиента PASS; default new-device staff profile BLOCKED до mail (HTTP 500; source inference scope=device/ENUM, SQLSTATE не сохранён).
- 002, Actions 47564856531: 8 PASS / 8 BLOCKED; клиент BLOCKED, сотрудник PASS только при явно закреплённой native policy sec_dev_code=0, setup0, пароль+собственный OTP. Default owner-device результат не заменён.
- CGI local-only preflight выполнен до обоих purpose; LOCAL_FIFO_RECEIVER, native callers pinned, доставки 001=1/0, 002=1/1; коды/пароли/сессии не экспортированы.
- Заказ BLOCKED: в 001 native POST quote → 404; в 002 до корзины не дошли из-за отсутствия ожидаемого frontend shop/me после native check200/market200. В обоих стендах 0 заказов/позиций/checkout/резервов. Нужен отдельный native routing-кандидат; скрытого checkout/подготовленного заказа нет. [Следующие действия](../qa74-6-20261205/NEXT-STEPS.json).
- PHP 8.3.6 CGI/CLI, MySQL 8.0.46-0ubuntu0.24.04.5, Chrome 158.0.8127.89, Playwright 1.65.3, отдельные свежие Windows/WSL. Synthetic email_verified_at migration и неполные assets обозначены; полная visual/media приёмка не заявлена.
- Независимая сверка: [REVIEW](../qa74-6-20261205/independent/REVIEW.md). Cleanup собственных Chrome/WSL PASS. Прежние QA74-1/2/3 сохранены, Доска и конкурентность не повторялись.
- Timeweb/live-site запросов, установок и внешних писем/платежей: 0. Домены не переключались. Provider drafts не отправлены. **HOLD Timeweb неизменен.**
