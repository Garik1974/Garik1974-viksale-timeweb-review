"""Assemble the QA68 checkpoint from verified evidence; no runtime operations."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/Garik1974/Garik1974-viksale-timeweb-review"
RUN = 47505330363
TASK = "qa68-native-mail-20261205-001"
HEAD = "e0dbd3eca57e3156fc52bb82bb6ca083fe3d0aae"
RESULTS = REPO + "/blob/sandbox-results/run-47505330363-attempt-1/persistent-results/47505330363/tasks/" + TASK


def read(name):
    return json.loads((ROOT / name).read_bytes())


def save(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def local_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y %H:%M:%S МСК")


def main():
    verified = read("ARTIFACT-VERIFICATION.json")
    completed = read("ACTIONS-COMPLETION.json")
    native_name = "actions/tasks/" + TASK + "/artifacts/QA68-NATIVE-MAIL-HTTP.json"
    native = read(native_name)
    meta = read("host-readiness/TIMEWEB-SECURITY-METADATA.json")
    meta_prov = read("host-readiness/TIMEWEB-SECURITY-METADATA-provenance.json")
    plan = read("host-change-plan/TIMEWEB-HOST-CHANGE-PLAN.json")
    plan_prov = read("host-change-plan/TIMEWEB-HOST-CHANGE-PLAN-provenance.json")
    peer = read("review/QA68-ACTUAL-RESULT-REVIEW.json")
    assert verified["status"] == native["status"] == "PASS"
    assert completed["head_sha"] == HEAD and completed["conclusion"] == "success"
    assert str(peer["status"]).startswith("PASS")
    assert meta["status"] == "COMPLETE_METADATA_OBSERVATION" and meta["native_security_metadata_requirements_match"] is True
    assert plan["status"] == "COMPLETE_DRY_RUN_PLAN" and plan["site_written"] is False
    assert plan["callback_presence"]["file_exists"] is False
    targets = {row["path"]: row for row in plan["files"]}
    assert set(targets) == {"config/full-board.php", "config/source-pins.json", "private/customer-mail/CustomerLoginMail.php"}
    checkpoint = {
        "schema": "viksale.qa68.final-checkpoint/v1",
        "stage": "ISOLATED_MAIL_PASS_HOST_METADATA_MATCH_EXACT_PATCH_PLANNED_NOT_APPLIED",
        "owner_sender_mailbox": "OWNER_CONFIRMED_NONE",
        "actions": {"run_id": RUN, "url": REPO + "/actions/runs/" + str(RUN),
                    "test_commit": HEAD, "status": "completed", "conclusion": "success",
                    "run_attempt": 1, "task_id": TASK, "task_exit_code": 0,
                    "task_duration_seconds": verified["task_duration_seconds"],
                    "all_job_steps_success": True, "remaining_quota": "NOT_MEASURED_BY_THIS_RUN"},
        "package": {"name": verified["inner_package"], "bytes": verified["inner_package_bytes"],
                    "sha256": verified["inner_package_sha256"], "files": verified["inner_entries_verified"],
                    "whole_archive_host_deployable": False},
        "source_bundle_sha256": read("INPUT-PREPARATION-RECEIPT.json")["sha256"],
        "native_mail": {"php_builtin_called": True, "owned_local_queue_only": True,
                        "new_adapter_attempts": 5, "new_adapter_accepted": 4, "controlled_refusals": 1,
                        "rollback_legacy_acceptances": 1, "mime_matches": 5,
                        "external_messages": 0, "host_delivery": "NOT_TESTED"},
        "isolated_owner_overview": {"A": {"total": 2, "needs_fix": 1}, "B": {"total": 3, "needs_fix": 2},
                                    "C": {"total": 0, "needs_fix": 0}, "foreign_owner_override": "IGNORED",
                                    "guest_GET_HEAD_foreign_id": 401},
        "host_metadata": {"observed_at_utc": meta_prov["observed_at_utc"], "prerequisites_match": True,
                          "profile": meta["reviewed_profile"], "new_sql_principal_needed_for_observed_requirements": False,
                          "grant_changes_needed_for_observed_requirements": False,
                          "actual_native_security_write_tested": False,
                          "scope": meta["match_scope"], "database_isolation": "PARTIAL_UNCHANGED"},
        "host_change_plan": {"observed_at_utc": plan_prov["observed_at_utc"], "status": plan["status"],
                             "files": plan["files"], "callback_presence": plan["callback_presence"],
                             "site_written": False, "configuration_enabled": False,
                             "separate_owner_approval_required": True},
        "remaining": {"native_owner_acceptance_on_Timeweb": "PENDING", "actual_mail_delivery": "PENDING",
                      "stateful_server_acceptance_scope": "SEPARATE_OWNER_DECISION_REQUIRED",
                      "p55_p59_same_order_Timeweb": "PENDING", "production_acceptance": "OPEN"},
        "boundaries": {"timeweb_current_scope": "READ_ONLY_EXCEPT_ALREADY_COMPLETED_QA66",
                       "protected_config_db": "EXCLUDED_CONTENT_METADATA_HASH_EXECUTION",
                       "no_support_contact": True, "new_keys_or_passwords_requested": False,
                       "live_records_migrations_grants_domain_payments_changed": False},
    }
    save("CHECKPOINT.json", checkpoint)
    dispatch = read("DISPATCH-RECEIPT.json")
    dispatch.update(test_result="PASS", run_id=RUN, all_job_steps_success=True)
    save("DISPATCH-RECEIPT.json", dispatch)
    loader = targets["config/full-board.php"]
    pins = targets["config/source-pins.json"]
    callback = targets["private/customer-mail/CustomerLoginMail.php"]
    file_table = "\n".join(
        "| `" + name + "` | " + (str(row.get("before_bytes")) if "before_bytes" in row else "Отсутствовал")
        + " | " + str(row["after_bytes"]) + " | `" + row["after_sha256"] + "` |"
        for name, row in targets.items())
    text = f"""# ВикСейл — итог QA68 и подготовленное изменение хостинга

Состояние на 5 декабря 2026 года. **QA68 прошёл штатный GitHub Actions.** Проверен новый модуль клиентского письма через настоящий PHP `mail()`, включая отказ почтовой очереди и откат подключения. На Timeweb чтением подтверждены видимые предпосылки структуры и прав существующего подключения для штатной защиты входа. Для следующей операции рассчитаны точные изменения трёх файлов; они **не применены**.

Производственная приёмка остаётся открытой. Отсутствие у владельца ящика отправителя учтено: вариант использует штатный почтовый механизм хостинга и не содержит нового SMTP-пароля или API-ключа.

## 1. Запуск и проверка происхождения

- [GitHub Actions {RUN}]({REPO}/actions/runs/{RUN}): completed / success, attempt 1; все шаги job завершились успешно.
- Проверяемый коммит: [`{HEAD}`]({REPO}/commit/{HEAD}). Это коммит испытания; последующий коммит данного отчёта отдельный.
- Task: `{TASK}`; exit 0, без тайм-аута и повторов.
- Исполнение task: **{local_time(verified['task_started_at_utc'])} — {local_time(verified['task_finished_at_utc'])}**, {verified['task_duration_seconds']} секунды.
- Входной ZIP: 151 092 байта, SHA-256 `04743105a588d5eef0728a940f48eb62340940332f13cdb518c8e00ea09d77be`, 60 файлов.
- Сверены SHA-256 и размер внешнего артефакта, CRC и все 15 файлов с опубликованным PERSISTENCE_MANIFEST. Все 15 сохранены в ветке результатов; artifact-only файлов нет.
- Исполненный entrypoint совпадает после нормализации LF, bridge и входной ZIP совпадают побайтно. Проверены все 63 файла итогового пакета и соответствие его исходников входному архиву.

GitHub подтвердил доступность и завершение этого запуска. Остаток квоты Actions этим фактом не измерен. Новая установка Cloud Sandbox и изменение workflow не выполнялись.

## 2. Сценарии песочницы — фактические результаты

| Сценарий | Сырой факт | Вывод |
|---|---|---|
| Клиент A | Форма / отправка / проверка OTP: 200 / 200 / 200; overview 200, total=2, needs_fix=1 | Штатный вход и собственная сводка прошли |
| Другой клиент B | 200 / 200 / 200; overview 200, total=3, needs_fix=2 | Другой владелец видит свои данные |
| Пустой кабинет C | 200 / 200 / 200; overview 200, total=0, needs_fix=0 | Реально пустая синтетическая выборка; недоступное число нулём не заменялось |
| Чужой owner_id | Для A/B/C прежние владельцы, counts и own_bound_refs | Параметр запроса не заменяет владельца сессии |
| Гость | GET / HEAD / foreign-id: 401 / 401 / 401; тело HEAD пустое | Данные владельцев не выданы |
| Управляемый отказ очереди | 503 SEND_FAILED; failed challenge=1, sent=0, sessions=0, successful login log=0 | Ложного успеха отправки и входа нет |
| Сессия после отказа | Overview 401 AUTH | Отказ не создаёт авторизацию |
| Откат mail-привязки в стенде | Точные исходные байты сгенерированной конфигурации восстановлены; B снова 200 / 200 / 200 и 3/2 | Предыдущий callback работоспособен после возврата |
| Повторное подключение кандидата | C: 200 / 200 / 200, сводка 0/0 | Новый callback снова подключается |
| Завершение | Оба стенда: процессы остановлены, private tree удалён, OTP RAM очищена; WSL cleanup=true | Временные секреты и окружение не оставлены |

`needs_fix` соответствует объявлениям со статусом `rejected`, а не числу активных объявлений. Native SQL остался прежним: агрегат `ads` ограничен текущим `user_account_id`. Прежний исторический MySQL 1143 не использован как основание переписать рабочий запрос или расширить права.

Вызван настоящий PHP `mail()`, который запускал собственный private executable и передавал письмо закрытому приёмнику на loopback. По финальным снимкам двух стендов: **5 вызовов нового транспорта, 4 принятия и 1 управляемый отказ**. Все 5 MIME-проверок подтвердили русский subject, точный текст и шестизначный OTP; invalid messages=0. Прежний callback при откате отдельно принял 1 сообщение. Промежуточные накопительные снимки повторно не суммировались.

Полный сырой отчёт: [QA68-NATIVE-MAIL-HTTP.json]({RESULTS}/artifacts/QA68-NATIVE-MAIL-HTTP.json). Оболочка исполнения: [QA68-WINDOWS-MAIL-BRIDGE.json]({RESULTS}/artifacts/QA68-WINDOWS-MAIL-BRIDGE.json). Независимое семантическое ревью находится в `review/QA68-ACTUAL-RESULT-REVIEW.json`.

Стенд использовал PHP 8.3.6 и MySQL 8.0.46, два свежих экземпляра с синтетическими записями. Исторический Timeweb PHP 8.4.28 не объявлен совпадающим окружением. Штатные HTTP-пути выполнялись через прямой native front controller; правила веб-сервера Timeweb этим прогоном не воспроизводились. `timeweb_requests=0`, `external_messages=0`.

## 3. Что подтверждено на Timeweb

Наблюдение выполнено **{local_time(meta_prov['observed_at_utc'])}** в существующей консоли Timeweb. Это отдельная проверка чтением, а не SQL из Actions.

Использован закреплённый штатный factory текущего `client` подключения. Он выполнил свой identity SELECT и один session-only `SET SESSION time_zone`. Затем выполнены ровно четыре metadata-команды: TABLES, COLUMNS и STATISTICS только для `vs_user_sessions` / `vs_login_log`, а также SHOW GRANTS текущего аккаунта. Бизнес-строки не запрашивались; raw metadata, имя БД, SQL-пользователь и реквизиты не экспортировались.

| Предпосылка | Наблюдение |
|---|---|
| Тестовый root, origin и native identity guard | Успех |
| Обе таблицы InnoDB, необходимые видимые колонки и индексы | Соответствуют проверяемому профилю |
| Дополнительные непроверенные unique-индексы | Нет |
| `vs_user_sessions` | Прямые SELECT / INSERT / UPDATE подтверждены |
| `vs_login_log` | Прямые SELECT / INSERT подтверждены |
| Роли, partial REVOKE, неизвестные формы GRANT | Не обнаружены |
| Исходники и конфигурации | Проверенные байты и anchored paths не изменились |

**Для наблюдавшихся предпосылок не нужен новый SQL-пользователь или GRANT.** Предлагается привязать логическую роль `security_writer` к уже существующему `client` подключению. Само назначение роли пока не выполнено.

Результат относится к профилю `customer_security: enabled=true, device_actions=false, login_review=false`. Он не доказывает успешный INSERT/UPDATE: triggers, FK/CHECK, фактические данные и поведение записи этим наблюдением не проверялись. Отдельность тестовой и основной базы остаётся **PARTIAL**. Данные и права БД не изменялись.

Факт и ограничения: `host-readiness/TIMEWEB-SECURITY-METADATA.json`; независимая интерпретация: `review/QA68-SECURITY-METADATA-INTERPRETATION.json`.

## 4. Точный подготовленный состав изменения

Dry-run выполнен **{local_time(plan_prov['observed_at_utc'])}**. Прочитаны только два закреплённых файла: `config/full-board.php` и `config/source-pins.json`. Состояние нового каталога и callback проверено только по metadata. Преобразование loader и обратное преобразование рассчитаны в private RAM, исходники до/после разобраны PHP tokenizer без исполнения конфигурации.

| Файл относительно корня тестового сайта | До, байт | После, байт | SHA-256 после |
|---|---:|---:|---|
{file_table}

До изменения loader: SHA-256 `{loader['before_sha256']}`. До изменения манифеста: `{pins['before_sha256']}`.

Назначение трёх файлов:

1. Новый callback вне веб-корня принимает только `customer_login`, проверяет одиночного адресата и UTF-8, формирует MIME и вызывает PHP `mail()` с четырьмя аргументами.
2. В source-pins добавляется одна запись callback; все прежние 617 записей и их байты сохраняются.
3. В loader заменяется единственное отключённое mail-подключение; перед конечным return добавляется `security_writer = accounts.client` и проверяемый профиль customer_security. Остальные байты loader сохранены, обратное преобразование в RAM даёт точное before.

На момент dry-run callback отсутствовал. Нужен новый private каталог: **{str(plan['callback_presence']['optional_new_private_directory']).lower()}**. Никакие файлы, каталоги, резервные копии или новые доступы на хосте этим dry-run не создавались. Подробный результат: `host-change-plan/TIMEWEB-HOST-CHANGE-PLAN.json`; алгоритм: `host-change-plan/plan_host_change.py`.

## 5. Применение и откат — для отдельного решения владельца

Предлагаемая операция касается только тестового корня `/home/c/cc131013/viksale-review-20261203` и трёх перечисленных файлов. Перед применением необходимо повторно сверить exact before, типы/владельцев/атрибуты, отсутствие callback и неизменность путей. При расхождении операция останавливается.

Полные before-копии loader и manifest сохраняются на хосте вне public_html с их атрибутами и проверкой SHA. Последовательность установки: новый callback → манифест → loader последним. After loader вычисляется тем же алгоритмом и обязан совпасть с рассчитанным размером/SHA.

Порядок отката: сначала точный before loader, затем before manifest; только потом удаляется callback, доказанно созданный этой операцией и совпадающий с её after. Неизвестные новые изменения не перезаписываются. Созданный private каталог удаляется лишь если он пуст и сохранена его идентичность. Подробности и обработка частичного сбоя: `host-change-plan/ROLLBACK-DESIGN.md`.

Это подготовленный состав и дизайн операции, а не подтверждение её выполнения. **Действующее ограничение владельца на Timeweb — только чтение**, поэтому требуется отдельное решение на изменение трёх файлов и включение клиентского входа. После включения штатные запросы входа смогут создавать служебные коды, сеансы и аудит в существующей БД. Сами приёмочные входы, синтетические записи и пробное внешнее письмо требуют отдельно согласованного объёма; данные для этого не создавались.

## 6. Почта и оставшиеся границы приёмки

Timeweb документирует PHP `mail()` через локальный Exim и серверного отправителя по умолчанию. Этим можно подготовить и проверять клиентский транспорт без SMTP-пароля. Серверный отправитель не является доступным владельцу ящиком и не обеспечивает DKIM этого типа писем. Текущий код не выдумывает From и не добавляет MTA-параметр `-f`.

На прошлом этапе группа аккаунта `customers` была наблюдена как отсутствие документированного группового запрета почты. Это не заменяет проверку web PHP, очереди и фактического получения письма. В QA68 внешних писем не было.

PHP `mail()` true означает принятие для дальнейшей доставки. Получение письма адресатом подтверждается отдельно. Поэтому пакет не объявлен полностью готовым к производственной эксплуатации только на основании зелёного Actions.

Следующий рекомендуемый шаг — отдельно разрешить рассчитанное включение клиентского входа в трёх файлах тестового сайта. После применения сначала сверяются файлы и эффективная конфигурация; затем согласуется конкретный пробный адрес/отправка и допустимый объём служебных записей для штатного входа. Пароли и ключи в чат не нужны.

Открытые пункты: фактическая доставка и native-вход владельцев на Timeweb; отдельность/согласованный объём работы с текущей БД; приёмка одного синтетического заказа между П55 и П59 на хостинге; общая производственная приёмка. Исторический песочный заказ VS-261204-00385 не выдаётся за повторно проверенный серверный заказ.

## 7. Пакет и источники

Итоговый архив **{verified['inner_package']}**: {verified['inner_package_bytes']} байт, 63 файла, SHA-256:

`{verified['inner_package_sha256']}`

[Архив в ветке результатов]({RESULTS}/artifacts/{verified['inner_package']}). Весь архив предназначен для проверки и хранения исходников; загружать его целиком в web root не нужно. Подготовленная операция использует только три целевых файла по отдельному плану.

Основные подтверждения: `ACTIONS-COMPLETION.json`, `ARTIFACT-VERIFICATION.json`, `PERSISTENCE_MANIFEST.json`, `CHECKPOINT.json`, сырые структурированные HTTP-результаты и наблюдения Timeweb. Секретные runtime-конфигурации, реальные записи и журналы в эту контрольную точку не включаются.

Официальные технические источники:

- [PHP mail — параметры и смысл результата](https://www.php.net/manual/en/function.mail.php).
- [Timeweb: работа с PHP mail](https://timeweb.com/ru/docs/pochta/osnovnye-voprosy-po-rabote-s-pochtoj/rabota-s-php-mail/).
- [MySQL: SHOW GRANTS](https://dev.mysql.com/doc/refman/8.4/en/show-grants.html).
- [MySQL: partial revokes](https://dev.mysql.com/doc/refman/8.4/en/partial-revokes.html).
"""
    (ROOT / "VikSale-QA68-RESULT.md").write_text(text, encoding="utf-8")
    print(json.dumps({"checkpoint": "CHECKPOINT.json", "report": "VikSale-QA68-RESULT.md",
                      "report_bytes": len(text.encode("utf-8")), "status": checkpoint["stage"]}))


if __name__ == "__main__":
    main()
