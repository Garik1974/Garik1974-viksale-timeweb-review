"""Produce the independent review from saved input and runtime evidence only."""
import hashlib
import json
import re
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent
audit_names = ['INPUT-AUDIT.json', 'INPUT-AUDIT-002.json', 'RUNTIME-AUDIT-001.json', 'RUNTIME-AUDIT-002-AND-REPORT.json']
audits = [json.loads((ROOT / 'independent' / name).read_text()) for name in audit_names]
assert all(a['status'] == 'PASS' and not a.get('must_fix') for a in audits)

with zipfile.ZipFile(WORK / 'qa74-2/source-cache/qa65-p55-source-136.zip') as source:
    index = source.read('index.php')
    access = source.read('lib/dash/VsDashAccess.php').decode()
    missing_p59_module = 'api/v7/admin-dash.php' not in source.namelist()
    required_second_scope = bool(re.search(r'function\s+vsdGate\(\s*array\s+\$\w+\s*,\s*string\s+\$scope\s*[,)]', access))
with zipfile.ZipFile(WORK / 'qa74-2/candidate/inputs/qa73-native-account-input.zip') as source:
    board_module = source.read('app/public_html/api/v7/admin-dash.php')
with zipfile.ZipFile(WORK / 'qa74-2/candidate/inputs/qa73-commerce-concurrency-input-002.zip') as source:
    users = source.read('inputs/ddl/qa63-users.sql').decode()
    sql = '\n'.join(source.read(name).decode() for name in source.namelist() if name.endswith('.sql'))
board_source = board_module.decode()
compatibility_facts = {
    'full136_has_no_api_v7_admin_dash_php': missing_p59_module,
    'native_index_maps_missing_module': b"'/admin2/api/dash'" in index and b"'/api/v7/admin-dash.php'" in index,
    'native_index_sha256': hashlib.sha256(index).hexdigest(),
    'Board_module_bytes': len(board_module),
    'Board_module_sha256': hashlib.sha256(board_module).hexdigest(),
    'Board_calls_vsdGate_with_one_argument': bool(re.search(r'vsdGate\(\s*\$admin\s*\)', board_source)),
    'P59_requires_second_scope_argument': required_second_scope,
    'commerce_users_role_and_is_active_exist': bool(re.search(r'\brole\b', users) and re.search(r'\bis_active\b', users)),
    'Board_handler_uses_users_and_ads': 'users' in board_source and 'ads' in board_source,
    'commerce_ddl_does_not_create_ads': not bool(re.search(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?ads`?\s*\(', sql, re.I)),
    'compatible_drop_in': False,
}
assert all(compatibility_facts[k] for k in ['full136_has_no_api_v7_admin_dash_php', 'native_index_maps_missing_module',
    'Board_calls_vsdGate_with_one_argument', 'P59_requires_second_scope_argument',
    'commerce_users_role_and_is_active_exist', 'Board_handler_uses_users_and_ads', 'commerce_ddl_does_not_create_ads'])
assert compatibility_facts['Board_module_sha256'] == 'edbdca8278d6bf7f40ec6c6dad5bf2cc5ac3e144f8af5b648d0e8341c5db0417'

file_names = ['QA74-6-REPORT.md', 'STEP-MATRIX.json', 'NEXT-STEPS.json', 'SOURCE-AND-INPUT-INDEX.json',
              'BUILD-JOURNAL-ENTRY.md', 'browser/RUNTIME-ANALYSIS.md', 'environment-002/RUNTIME-FINDINGS.md',
              'routes/INPUT-PINS.json', 'routes/NATIVE-ROUTES.json', 'environment/FULL-SOURCE-PINS.json',
              'environment/SQL-PROVENANCE.json', 'environment/ATTACHMENT-FILES.json',
              'environment-002/ATTACHMENT-FILES.json', 'browser/chrome_flow.py',
              'evidence/001/QA746-EXECUTOR-RESULT.json', 'evidence/001/ACTIONS-RECEIPT.json',
              'evidence/002/QA746-EXECUTOR-RESULT.json', 'evidence/002/ACTIONS-RECEIPT.json',
              'independent/POLICY-REVIEW.md'] + ['independent/' + n for n in audit_names]
reviewed_files = []
for name in file_names:
    data = (ROOT / name).read_bytes()
    reviewed_files.append({'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
assert not any('private-source' in path.parts for path in (ROOT / 'independent').rglob('*'))
now = datetime.now(timezone.utc)
msk = now.astimezone(timezone(timedelta(hours=3)))
checks = [
    ('FROZEN_INPUTS', 'PASS', '136 original source pins; 46 accepted commerce overlaps; 27 SQL inputs and five original CREATE blocks match. Exact frozen browser and adapter pins are retained.', ['INPUT-AUDIT.json', 'INPUT-AUDIT-002.json']),
    ('MAIL_BOUNDARY', 'PASS', 'Both purpose preflights precede native sends. Actual receiver counts are001=1/0 and002=1/1; native callers and source pins match. FIFO only, no SMTP/relay/spool.', ['RUNTIME-AUDIT-001.json', 'RUNTIME-AUDIT-002-AND-REPORT.json']),
    ('NATIVE_LOGIN_SCOPE', 'PASS', 'Customer001 PASS; customer002 browser criterion BLOCKED despite authenticated server traces. Staff001 default-device BLOCKED; staff002 native own-code policy PASS. No session injection.', ['POLICY-REVIEW.md', 'RUNTIME-AUDIT-001.json', 'RUNTIME-AUDIT-002-AND-REPORT.json']),
    ('LINKED_ORDER_SCOPE', 'PASS', 'Observed native quote404 in001; quote not reached in002. Both databases have zero orders/items/checkouts/reserve. No end-to-end PASS is claimed.', ['RUNTIME-AUDIT-001.json', 'RUNTIME-AUDIT-002-AND-REPORT.json']),
    ('P59_DEPENDENCIES', 'PASS', 'Three ancillary dash500/fatal_type1 observations retained. Required module absent from full136; available Board file is independently confirmed incompatible.', ['../environment-002/RUNTIME-FINDINGS.md', '../NEXT-STEPS.json']),
    ('MATRIX_RECEIPTS_AND_TIMES', 'PASS', 'All32 rows match primary facts, attempts, statuses, immutable source URLs and JSON pointers; MSK conversions and both receipt/input hashes agree.', ['RUNTIME-AUDIT-002-AND-REPORT.json']),
    ('PRIVACY_AND_CLEANUP', 'PASS', 'Both primary artifacts contain no OTP/password/session/address payload. Owned Chrome/WSL and private tree cleanup confirmed. No host-wide firewall or Timeweb rollback claim.', ['RUNTIME-AUDIT-001.json', 'RUNTIME-AUDIT-002-AND-REPORT.json']),
    ('TARGET_BOUNDARIES', 'PASS', 'No new Timeweb observation, installation, external mail/payment or provider transmission. Previous Board/concurrency suites were not repeated. HOLD remains.', ['../QA74-6-REPORT.md', '../BUILD-JOURNAL-ENTRY.md']),
]
out = {
    'schema': 'viksale.qa746.independent-review/v1',
    'status': 'PASS',
    'status_scope': 'EVIDENCE_AND_CONCLUSION_CONSISTENCY_FOR_REPORT_PUBLICATION_ONLY',
    'application_verdict': 'BLOCKED',
    'Timeweb_admission': 'HOLD_UNCHANGED',
    'reviewer': 'qa746_independent',
    'reviewed_at_utc': now.isoformat(),
    'reviewed_at_msk': msk.isoformat(),
    'independent_application_runs': 0,
    'independent_Timeweb_requests': 0,
    'independent_publications': 0,
    'must_fix': [],
    'checks': [{'id': key, 'status': status, 'finding': finding, 'evidence_relative_to_independent': evidence}
               for key, status, finding, evidence in checks],
    'saved_consistency_audits': [{'path': name, 'status': a['status'], 'counts': a['counts']} for name, a in zip(audit_names, audits)],
    'audit_count_interpretation': '80 input/evidence/report consistency checks; these are not 80 browser acceptance tests or a rerun',
    'facts': {
        'native_application_source_commit': '091b28cd09cf3536104310331c02996f45da9808',
        'native_files_unchanged': 136,
        'browser_sha256': 'da25948f8b6866ee732c1cfb3a3be7240d107fdb749af5d00465e1bfef510c5b',
        'run001': {'id': 47564008320, 'browser': {'PASS': 8, 'BLOCKED': 8}, 'customer_login': 'PASS', 'staff_default_device_login': 'BLOCKED'},
        'run002': {'id': 47564856531, 'browser': {'PASS': 8, 'BLOCKED': 8}, 'customer_browser_readiness': 'BLOCKED',
                   'staff_password_own_OTP_policy': 'PASS', 'additional_owner_device_challenge': False},
        'linked_order_number_and_status': 'BLOCKED',
        'full_visual_media_and_P59_dashboard_acceptance': 'BLOCKED',
        'native_users_email_verified_at_migration': 'NOT_RETRIEVED_SYNTHETIC_SUPPLEMENT_ONLY',
        'P59_dependency_source_crosscheck': compatibility_facts,
    },
    'limitations': [
        '001 device/ENUM/owner-recipient explanation is source inference, not an observed SQLSTATE.',
        '002 native authenticated customer check200/market200 does not replace the missing browser shop/me criterion.',
        'Staff002 PASS applies only to explicit supported native sec_dev_code=0 synthetic policy, not the default owner-device path.',
        '002 general dash500/fatal1 remains a defect; an empty safe classifier does not prove absence of PHP errors.',
        'A complete order was created in neither run; independent successes cannot be combined into an end-to-end pass.',
        'Mail isolation proves PHP CGI and the local FIFO/proxy design used here, not whole-host kernel firewall enforcement or target Timeweb mail.',
        'Original raw source/contact bodies are not included in this reviewer directory or new input attachments.',
    ],
    'reviewed_files': reviewed_files,
}
text = f'''# QA74-6 — независимая сверка

**Результат сверки доказательств и выводов: PASS. Результат приложения: BLOCKED. HOLD для Timeweb сохраняется.** Проверено {msk:%d.%m.%Y %H:%M:%S} МСК. Блокирующих исправлений отчёта перед публикацией не найдено (`must_fix=[]`). Это разрешает публикацию точного отчёта; допуска к установке или нового успешного сквозного прогона этот вывод не создаёт.

Проверяющий `qa746_independent` прочитал закреплённые архивы, тестовую обвязку, оба первичных JSON и итоговые материалы. Повторных запусков приложения/браузера, обращений к Timeweb и внешних записей не выполнял. Точные хеши прочитанных версий отчёта, матрицы, журнала и доказательств приведены в [REVIEW.json](REVIEW.json).

## Сопоставление с первичными результатами

| Условие | Факт и граница зачёта | Вывод |
|---|---|---|
| Клиент, запуск 001 | Реальный native код → штатная проверка200 → `/market/`200 → собственный `/api/v7/shop/me`200, auth=true; товар добавлен штатной кнопкой | **PASS** только в001 |
| Клиент, запуск 002 | Код принят сервером; check200/market200 и server-auth=true. Браузер за25секунд не наблюдал `shop/me` | **BLOCKED** для исходного browser-критерия002. Ошибка OTP не доказана |
| Сотрудник, запуск 001 | Password HTTP500 до первого staff-письма, receiver login_code=0 | **BLOCKED**, исходный default-device путь не принят |
| Сотрудник, запуск 002 | Native пароль → реальный личный код → protected `/admin2/`200; зафиксированы staff-auth, экран заказов и native dash-shop200 | **PASS** для явно выбранной synthetic policy `sec_dev_code=0`, setup0, moderator, действующий native pass. Подготовленной сессии нет |
| Связанный COD-заказ | В001 native POST quote404. В002 до quote не дошли. В обоих БД orders/items/checkouts/reserved=0/0/0/0 | **BLOCKED**; номера и статуса одного заказа вП55/П59 нет |
| Общий каркас П59 | В002 три `/admin2/api/dash`500 с fatal_type1; обязательного `admin-dash.php` нет вfull136 | **BLOCKED** для полного dashboard, при сохранении узкого PASS входа/экрана заказов |
| Визуальная полнота | Недостающие original auth-assets, logo и synthetic photo; один customer pageerror в001 без установленной причины | Полная visual/media приёмка **не заявлена** |

У обоих запусков сохранены **8 PASS / 8 BLOCKED**. Матрица содержит32 исходные строки. Для каждой независимо сверены статус, attempted, facts/reason, время UTC→МСК, JSON pointer и immutable URL первички. Завершение Actions с `failure` соответствует частичному `BLOCKED`, а не утверждению, что все проверки провалились. Шесть PASS native-окружения002 не заменяют browser-сценарии.

Источники: [первичка001](../evidence/001/QA746-EXECUTOR-RESULT.json), [первичка002](../evidence/002/QA746-EXECUTOR-RESULT.json), [матрица](../STEP-MATRIX.json), [разбор браузера](../browser/RUNTIME-ANALYSIS.md). SHA-256 первички001: `a9343f9fc5538cd16f7c6471c58403982aebe52ad4699881226528b665876fb1`; первички002: `2ee2051c759be65faf434a06a9a10a98878fc4c74cc2192769b189496748db07`.

## Входы и ограниченная смена синтетической политики

Все136 native-файлов совпадают с QA74-5 `091b28cd09cf3536104310331c02996f45da9808`, routes/env manifests и измерением после обоих запусков. Сверены46 ранее принятых commerce-файлов,27 SQL-входов и пять точных CREATE-блоков native auth. Браузерный сценарий в обоих запусках неизменён: `da25948f8b6866ee732c1cfb3a3be7240d107fdb749af5d00465e1bfef510c5b`. Прямого API-заказа, изменения native dispatch и инъекции session/device нет.

Дельта frozen attachment002 ограничена synthetic fixture и диагностикой linux_flow; browser и почтовая граница сохранены. `sec_dev_code=0` — поддерживаемый исходным кодом переключатель, который всё ещё требует пароль, собственный OTP, native pass и штатное завершение входа. Это допустимая проверка явно названного профиля; default `sec_dev_code=1` остаётся BLOCKED. Связь HTTP500001 с scope=device/ENUM и отсутствующим owner-recipient — обоснованная гипотеза по исходникам, без сохранённого SQLSTATE; она не объявлена измеренным исключением. [Подробная оценка политики](POLICY-REVIEW.md).

Синтетическое дополнение `users.email_verified_at DATETIME NULL` отдельно отмечено; точная оригинальная migration не получена. Из песочницы не делается вывод о схеме целевого Timeweb.

## Почта, среда и отсутствие утечек

Web-CGI preflight каждой purpose предшествовал обоим действиям отправки:001 **23:14:47 МСК**,002 **23:24:16 МСК**. До отправок receiver0/0, посторонние и cross-purpose адреса отклонены до транспорта; фактические доставки001=customer1/staff0,002=customer1/staff1. Подтверждены native callers и их хеши. Test-only адаптер использует закрытые FIFO, receiver без TCP/SMTP/relay/spool и сOTP только вRAM. Внешние mail/socket/cURL/process capability отключены вPHP CGI; sendmail отключён. В adapter до dispatch отсутствует прежняя зависимость `php://fd`.

Фактические версии совпадают с отчётом:PHP8.3.6 CLI/cg i-fcgi, MySQL8.0.46-0ubuntu0.24.04.5, Chrome158.0.8127.89, Playwright1.65.3; подтверждены12 нужных модулей. Использованы отдельные свежие браузерные контексты в новых disposable Windows/owned WSL1. Прокси допускает единственный synthetic origin на принадлежащий задаче loopback; nonloopback forwarding0. Утверждения о kernel firewall всейVM нет.

Первичные артефакты проверены на отсутствие значений кодов, паролей, session/cookies, адресов и тел сообщений. Unknown source includes0; source pins exact. Cleanup Chrome job, WSL, приватного дерева, staging иOTP RAM подтверждён в обоих запусках. Это cleanup песочницы, а не проверка отката Timeweb.

## Проверка оставшихся зависимостей

Независимо подтверждено отсутствие `api/v7/admin-dash.php` вfull136 при наличии прямого require из закреплённого index. Одноимённый разрешённый Board-файл1524байта, SHA-256 `edbdca8278d6bf7f40ec6c6dad5bf2cc5ac3e144f8af5b648d0e8341c5db0417`, не подходит: вызывает vsdGate с одним аргументом, тогда как П59 требует также scope; использует иную модель staff/users и ads, отсутствующую вcommerce DDL. Поля users.role/is_active **существуют**; их отсутствие не является причиной. Нужен совместимый original P59 module и его зависимости. [RUNTIME-FINDINGS](../environment-002/RUNTIME-FINDINGS.md).

[NEXT-STEPS](../NEXT-STEPS.json) сохраняет отдельные минимальные действия для native quote/checkout-info routing, default device challenge, bounded readiness-диагностики002, совместимого dashboard-handler, оригинальной migration и assets. Пустой безопасный PHP-classifier не стирает наблюдавшиеся три fatal500. Неизмеренные checkout-info и причина frontend-start не названы пройденными или точно диагностированными.

## Решение

Отчёт, журнал и матрица соответствуют первичным фактам. Доказательства приняты в заявленных границах; обязательных исправлений перед публикацией **нет**. Сохраняются BLOCKED связанного заказа, default-device пути, readiness002 и зависимостей полногоUI. Прежние QA74-1/2/3 не переинтерпретированы как результат новой среды; Доска и конкурентность не повторялись.

**Timeweb HOLD неизменен.** Новых фактов целевого окружения, установок, внешних писем, реальных платежей, переключений домена или отправки вопросов провайдеру вQA74-6 нет. Сводные80 проверок в локальных audit JSON — проверки входов/доказательств/отчёта, не80 новых функциональных тестов и не повторный прогон приложения.

Проверки: [входы001](INPUT-AUDIT.json), [дельта002](INPUT-AUDIT-002.json), [первичка001](RUNTIME-AUDIT-001.json), [первичка002 и отчёт](RUNTIME-AUDIT-002-AND-REPORT.json).
'''
text = text.replace('cg i-fcgi', 'cgi-fcgi')
for old, new in {
    'вП55/П59': 'в П55/П59', 'вfull136': 'в full136', 'для исходного browser-критерия002': 'для исходного browser-критерия 002',
    'session/device': 'session/device', 'attachment002': 'attachment 002', 'HTTP500001': 'HTTP 500 в 001',
    'device/ENUM': 'device/ENUM', 'receiver0/0': 'receiver 0/0', 'вRAM': 'в RAM', 'вPHP': 'в PHP',
    'PHP8.3.6': 'PHP 8.3.6', 'MySQL8.0.46': 'MySQL 8.0.46', 'Chrome158.0.8127.89': 'Chrome 158.0.8127.89',
    'Playwright1.65.3': 'Playwright 1.65.3', 'всейVM': 'всей VM', 'forwarding0': 'forwarding 0',
    'иOTP': 'и OTP', 'includes0': 'includes 0', 'вcommerce': 'в commerce', 'handler1524': 'handler 1524',
    'readiness002': 'readiness 002', 'fatal500': 'fatal 500', 'полногоUI': 'полного UI', 'вQA74-6': 'в QA74-6',
    'за25секунд': 'за 25 секунд', 'receiver login_code=0': 'receiver login_code=0',
    'code200': 'code 200', 'check200/market200': 'check 200 / market 200', 'full136': 'full136',
}.items():
    text = text.replace(old, new)
text = re.sub(r'([А-Яа-яЁё])(?=\d)', r'\1 ', text)
text = re.sub(r'(\d)(?=[А-Яа-яЁё])', r'\1 ', text)
(ROOT / 'independent/REVIEW.md').write_text(text)
out['review_markdown_sha256'] = hashlib.sha256(text.encode()).hexdigest()
(ROOT / 'independent/REVIEW.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'status': out['status'], 'application_verdict': out['application_verdict'],
                  'must_fix': out['must_fix'], 'reviewed_files': len(reviewed_files),
                  'review_md_sha256': out['review_markdown_sha256'],
                  'review_json_sha256': hashlib.sha256((ROOT / 'independent/REVIEW.json').read_bytes()).hexdigest()}))
