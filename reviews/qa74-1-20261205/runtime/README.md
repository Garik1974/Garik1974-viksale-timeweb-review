# Одноразовый почтовый запуск QA74-1

Фактический результат находится в `../mail/evidence/run-47545143550/`. Run 47545143550 завершён одной попыткой: 9/9 PASS и оба cleanup PASS. Полный runtime input и candidate находятся в `../mail/input/` и `../mail/qa741-mail-input.zip`.

`task_entry.py` — точный inline код задачи; `run_qa741_mail.py` и `wsl_bootstrap.py` — точные Windows/WSL helper-файлы. Они сверяют input pins, убирают наследуемые credentials, импортируют новую WSL1, устанавливают только PHP CLI/mbstring в одноразовой системе и удаляют собственную систему после теста. Конфигурация и исходники Timeweb не изменяются.

Для воспроизведения нужны существующий разрешённый Sandbox v1 Windows runner, WSL1 и доступ к официальным Ubuntu rootfs/package источникам. Корневой образ закреплён SHA256 внутри helper; изменение байтов upstream должно остановить запуск. Наличие внешних зависимостей не скрыто. Kernel-level egress isolation не заявляется.

Манифест `qa741-mail-20261205-001.json` — историческая исполненная задача. **Не изменять и не подавать её повторно.** Для новой разрешённой проверки назначаются новые job/task IDs с соответствующей проверкой task-context в helper. Входные файлы загружаются первыми, новый manifest — последним. На этой стадии нового прогона не требуется.

Источники протокола и workflow на исходном commit:

- [TASK_SUBMISSION_PROTOCOL.md](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/docs/TASK_SUBMISSION_PROTOCOL.md)
- [cloud-sandbox-dispatch.yml](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/.github/workflows/cloud-sandbox-dispatch.yml)
- [dispatch_worker.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/sandbox/dispatch_worker.py)

Надписи `PENDING` в замороженном input provenance описывают момент подготовки ZIP и не редактировались после исполнения. Текущий результат определяют первичная квитанция runtime, `QA741-MAIL-FINAL.json` и итоговый отчёт.
