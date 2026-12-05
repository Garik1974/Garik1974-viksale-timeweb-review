"""Render independent pre-execution decision from byte checks and manual review."""
import json
import hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
def read(name): return json.loads((R/name).read_bytes())
def sha(b): return hashlib.sha256(b).hexdigest()
checks=read('BYTECHECKS.json')
inputs={Path(x['path']).name:x for x in checks['inputs']}
python={x['path']:x for x in checks['python_ast']}
rows=[
 ('BASELINE_AND_LINEAGE','PASS','136 native files verified from pinned QA65; QA65 assembly → QA33 contracts → COPY-VikSale exact origin00d76fdd0c078e675ad673cdfffe02339e819c48.'),
 ('CANDIDATE_CLOSURE','PASS','140 native files reconstructed independently; one router replacement, two exact PHP additions, two exact PNG additions; separate explicit synthetic WebP fixture.'),
 ('ORIGIN_READBACK','PASS','Both PHP bodies independently refetched with SHA-256 and Git blob equality. Both binary PNGs checked using exact-ref Git blob/size metadata against locally computed Git blobs; binary fetch_file was unsupported.'),
 ('INPUT_AND_ARCHIVE_PINS','PASS','Six input files, 19 ZIP entries including manifest, all 18 members, task entry and inbox pins agree. No duplicate/normalized duplicate/traversal/symlink/encrypted entry.'),
 ('PYTHON_SYNTAX','PASS','Ten Python sources plus embedded staging/extraction/provision snippets parsed without execution.'),
 ('AUTH_ROLE_AND_POLICY','PASS','Auth/native index bytes unchanged; clean browser contexts, ordinary native forms and native OTPs; no prepared session/device. Moderator and accepted QA746002 explicit sec_dev_code=0 fixture unchanged. Original default device branch remains BLOCKED.'),
 ('MAIL_AND_EXECUTION_BOUNDARY','PASS','QA746002 observer, allowlist/preflight, FIFO receiver, policy fixture and owned helper bytes unchanged. No external transport fallback, secrets inherited from parent environment or Timeweb operations added.'),
 ('NATIVE_TRANSPORT_CORRECTIONS','PASS','TLS handshake in owned worker avoids accept-loop blockage. Idempotency-Key only forwarded from the native UI request, with no manufactured value. New candidate routes remain source dispatcher changes, not gateway fallback.'),
 ('BROWSER_AND_ORDER_CONTRACT','PASS','Separate clean customer/staff contexts; UI product/cart/quote/COD/order steps; P59 ordinary summary and same-number/status read. Staff checks continue after P55 stop. All unattempted steps remain BLOCKED.'),
 ('SAFE_EVIDENCE_AND_FRAME_LIMITS','PASS','No body/header/cookie/OTP/raw account data exported. Source/policy/mail aggregates retained. Browser/native report bounds independently tested by extracting only pure limiter functions; PREEXEC_001 corrected.'),
 ('RUNTIME_ACCEPTANCE','BLOCKED','Not yet executed by this reviewer. A static PASS is permission to dispatch the exact reviewed sandbox input after remote readback; it is not browser/SQL/visual/order acceptance.'),
 ('ORIGINAL_DEVICE_POLICY','BLOCKED','Native scope=device migration and original owner-code profile remain open; synthetic draft is not integrated.'),
 ('HOSTING','BLOCKED','QA74-5 six Timeweb gates remain open; no live hosting probes, changes, mail or provider messages were performed.'),
]
result={
 'schema':'viksale.qa747.independent-preexecution-review/v1','status':'PASS','decision':'PASS_FOR_EXACT_ISOLATED_SANDBOX_DISPATCH_AFTER_REMOTE_INPUT_READBACK',
 'reviewer':'/root/device','independence':{'authored_candidate':False,'authored_browser':False,'authored_runtime':False,'authored_device_and_hosting_reports':True,
   'scope':'Independent candidate/runtime input and safety review; not independent authorship review of own direction5/7 reports.'},
 'checked_at_utc':checks['checked_at_utc'],'checked_at_moscow':checks['checked_at_moscow'],
 'environment':checks['environment'],'baseline_results_commit':'19d21143d6f97b720732bd04b94f79b848591639',
 'baseline_application_commit':'091b28cd09cf3536104310331c02996f45da9808','native_origin_commit':'00d76fdd0c078e675ad673cdfffe02339e819c48',
 'candidate_tree_sha256':checks['candidate_tree_sha256'],'attachment':inputs['qa747-attachment.zip'],'runner':inputs['run_qa747.py'],
 'browser':python['browser/chrome_flow.py'],'linux_environment':python['environment/linux_flow.py'],'inbox_sha256':checks['inbox_sha256'],
 'rows':[{'check':k,'status':s,'finding':f} for k,s,f in rows],
 'corrected_findings':[{'id':'PREEXEC_001_NATIVE_FINAL_FRAME_OVERFLOW','status':'PASS_FIXED_BY_ROOT',
   'before':'Legal trace/row caps could create a STOPPED frame above65536 bytes; failure would discard the detailed final receipt.',
   'fix':'Root added bounded_native_report: deduplicate changed asset URLs, bounded payload60000, explicit row removal counters/flags, retained critical sections.',
   'independent_test':checks['pure_native_report_limiter']}],
 'browser_frame_test':checks['pure_browser_report_limiter'],
 'limits':['No application/browser/SQL scenario was run by this reviewer.',
   'Official dependency provisioning uses network before application run; application mail/network closure is separate. No OS-kernel browser egress filter is claimed.',
   'Gateway/native trace lists can be truncated explicitly; counts, source union and integrity aggregates are retained. The final report must disclose truncation.',
   'Unavailable native summary metrics must remain null/unavailable and cannot be reported as zero or as complete metric coverage.',
   'Screenshot masking is checked in source; actual images and mobile/green-theme results require post-run visual inspection.',
   'The reviewed sec_dev_code=0 policy does not prove original new-device owner-code compatibility.',
   'Exact remote publication and executed workflow commit must be verified by root before dispatch/reporting.'],
 'evidence':['BYTECHECKS.json','SOURCE-READBACK.json','verify_preexecution.py'],
 'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'application_executed':False,'prior_suite_repeated':False,
}
(R/'PRE-EXECUTION-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
table='\n'.join('| '+k+' | '+s+' | '+f+' |' for k,s,f in rows)
native=checks['pure_native_report_limiter'];browser=checks['pure_browser_report_limiter']
md=f'''# QA74-7 — независимая проверка перед запуском

**Решение: PASS для запуска именно закреплённого входа в изолированной песочнице после удалённой сверки опубликованных входов.** Браузерная приёмка, оформление и сквозной заказ этим решением не закрываются: reviewer не запускал приложение, SQL или Chrome.

Проверка: **{checks['checked_at_moscow']} МСК**. Среда: локальное чтение закреплённых файлов и подключённый GitHub для повторного чтения origin. Reviewer `/root/device` не писал кандидат, браузерный сценарий или среду запуска. Он ранее подготовил материалы направлений5/7; настоящее заключение не выдаёт их авторскую проверку за независимую.

## Точные входы

| Объект | SHA-256 / commit |
|---|---|
| Подтверждённые результаты QA74-5/6 | `19d21143d6f97b720732bd04b94f79b848591639` |
| Базовое приложение | `091b28cd09cf3536104310331c02996f45da9808` |
| Родной origin | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Полное дерево140 родных файлов | `{checks['candidate_tree_sha256']}` |
| Attachment, {inputs['qa747-attachment.zip']['bytes']} байт | `{inputs['qa747-attachment.zip']['sha256']}` |
| Runner | `{inputs['run_qa747.py']['sha256']}` |
| Chrome harness | `{python['browser/chrome_flow.py']['sha256']}` |
| Linux environment | `{python['environment/linux_flow.py']['sha256']}` |
| Inbox JSON | `{checks['inbox_sha256']}` |

Дата в идентификаторе задания сохраняет принятую дату QA74-7; фактическое время проверки приведено отдельно. Commit будущего исполненного workflow здесь не придуман: root должен сверить опубликованные входы и записать его из результата.

## Матрица проверки

| Проверка | Статус | Подтверждение / предел |
|---|---|---|
{table}

## Кандидат и происхождение

Независимо восстановлены136 базовых файлов из внутреннего ZIP QA65 и применены ровно пять объявленных изменений: замена диспетчера `lib/VsPublicBrowse.php`, восстановление `api/v7/admin-dash.php` и `lib/dash/VsDashLegacy.php`, два родных логотипа. Получены140 файлов и указанный хеш полного дерева. Отдельная WebP-картинка является синтетической фикстурой и не включена в заявление о родном дереве.

Проверена цепочка QA65 → закреплённая QA33 → `evidence/contracts.json` → точный origin COPY-VikSale. Оба PHP-файла повторно получены из origin самим reviewer: совпали содержимое, SHA-256 и Git blob. Для PNG прямое получение binary через fetch_file не поддержано; независимо получены Git blob и размеры каталога на точном origin, затем они сопоставлены с вычисленным Git blob локального бинарного файла. Тела и заявленные размеры совпали. Версия Доски не подставлена.

Изменение маршрутов ограничено штатными П55 `POST quote`, чтением `checkout-info`, страницами корзины и подтверждения. `index.php`, функции авторизации, коды доступа и бизнес-обработчики остались байт-в-байт базовыми. Шлюз передаёт `REQUEST_URI` в родной front controller; альтернативного quote/checkout handler не добавлено.

## Вход, доставка и предел среды

Прочитаны штатные переходы двух входов, код UI оформления, шлюз CGI/TLS, подготовка базы, очистка и координатор. Фикстура с ролью moderator, активным пропуском, выключенной наладкой и явно заданным `sec_dev_code=0` полностью совпадает с принятой QA746002. Ни этот прогон, ни статическая проверка не закрывают исходную политику нового устройства. Предложенная synthetic device migration из направления5 в attachment отсутствует.

В Chrome создаются два новых отдельных контекста с пустыми cookies. OTP получает родной генератор, доставка идёт через закреплённый локальный FIFO; код передаётся по закрытому процессному каналу и вводится в родную форму. Session/cookie/device заранее не создаются. При остановке П55 независимая ветка входа сотрудника, панель и сводка продолжаются.

PHP transport closure, локальная allowlist, native-call-chain проверка, FIFO receiver и preflight байт-в-байт совпадают с QA746002. Внешний отправитель отсутствует; неизвестные цели/адресаты отвергаются до транспорта. На стадии подготовки изолированной среды допускается официальный provisioning зависимостей. Приложение и браузер ограничены заданным synthetic origin и loopback; утверждение об OS-kernel фильтре всего браузерного трафика намеренно не делается.

Idempotency-Key только передаётся из исходного запроса родного JS; значение не синтезируется. Изменение TLS переносит handshake в собственный рабочий поток с таймаутом и не меняет авторизацию/маршруты приложения. Timeweb, внешняя почта, оплаты и provider messages этим входом не выполняются.

## Исправленное замечание PREEXEC_001

Reviewer обнаружил, что допустимые лимиты70 native traces,100 gateway rows и до250 повторных changed asset rows могли превысить65536 байт итогового кадра. Тогда среда теряла подробную STOPPED-квитанцию и оставляла только общий отказ. Это статический воспроизводимый дефект предельного размера; он не выдаётся за событие браузерного прогона.

Root исправил только test harness: повторные changed asset URLs сводятся к уникальным; native payload ограничивается60000 байт; при необходимости удаляются транспортные строки с явными счётчиками и флагами усечения. Статусы, заказы, pins, mail closure, числовые агрегаты и union включённых файлов остаются.

Reviewer извлёк две чистые функции ограничения отчётов через AST, без импорта/старта приложения и среды. Native стресс-кадр **{native['input_frame_bytes']} → {native['output_frame_bytes_including_newline']} байт с newline**; critical sections и native aggregates совпали до/после. Повторные changed asset rows удалены в количестве{native['retention']['duplicate_changed_asset_rows_removed']}, gateway rows — {native['retention']['gateway_rows_removed']}. Отдельно проверено fail-closed поведение при чрезмерном размере самих критических данных. Browser стресс-кадр **{browser['input_frame_bytes']} → {browser['output_frame_bytes_including_newline']} байт**; явный truncation присутствует. Лимит транспорта65536 не увеличен.

## Что остаётся после этого решения

Нужно получить результат именно этого кандидата и текущих входных SHA; сверить реальный workflow commit и окружение; прочитать первые различающиеся наблюдения при остановке; проверить изображения мобильного экрана и принятой зелёной темы. При усечении строк итоговый отчёт обязан показать флаг и предел наблюдения. Штатные `null/unavailable` метрики сводки не превращаются в нули и не означают полное покрытие источников.

Исходная политика нового устройства остаётся **BLOCKED**. Шесть квитанций Timeweb из QA74-5 остаются **BLOCKED**, допуск — **HOLD**. Статический pre-execution PASS относится только к подготовленному изолированному входу.

Артефакты воспроизведения: `BYTECHECKS.json`, `SOURCE-READBACK.json`, `verify_preexecution.py`, `PRE-EXECUTION-REVIEW.json`. Скрипт проверки пишет только в эту независимую папку; приложение, runtime, browser и внешние сервисы он не запускает.
'''
(R/'PRE-EXECUTION-REVIEW.md').write_text(md)
files=sorted(p for p in R.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt')
(R/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in files))
print(json.dumps({'status':result['status'],'attachment_sha256':result['attachment']['sha256'],'artifacts':len(files)}))
