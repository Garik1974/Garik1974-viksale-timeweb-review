"""QA748 policy evidence refresh. Read-only inputs; writes only policy reports.

No application, database, browser, package manager or transport is executed.
The confirmed 63-file SQL source search is deliberately not repeated.
"""
import hashlib,io,json,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=Path(__file__).resolve().parent
B=R.parent/'qa74-7'
COMMIT='2bf5173aaf7e85de7754b29c79cacfb7645771a2'
REPO='Garik1974/Garik1974-viksale-timeweb-review'
BASE=f'https://github.com/{REPO}/blob/{COMMIT}/reviews/qa74-7-20261205/'
ORIGIN='00d76fdd0c078e675ad673cdfffe02339e819c48'
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(n,d):(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
remote=read(O/'REMOTE-READBACK.json');verified=[]
for x in remote['files']:
 v=(B/x['path']).read_bytes()
 assert len(v)==x['bytes'] and sha(v)==x['sha256'] and gitsha(v)==x['git_blob'],x['path']
 verified.append({'path':x['path'],'url':BASE+x['path'],'bytes':len(v),'sha256':sha(v),'git_blob':gitsha(v),'local_equals_published':True})
F=read(B/'device/FINDINGS.json');A=read(B/'device/ORIGIN-SEARCH.json')
C=read(B/'candidate/CANDIDATE-PINS.json');X=read(B/'independent/DEVICE-HOSTING-CROSS-REVIEW.json')
E=read(B/'evidence/003/QA747-EXECUTOR-RESULT.json')
assert X['status']=='PASS' and X['reviewer']=='/root/panel' and A['sql_files_read']==len(A['records'])==63
assert A['source_commit']==ORIGIN and A['native_device_scope_migration']=='NOT_FOUND_IN_LISTED_SCOPE'
for x in X['reviewed_files']:
 if x['path'].startswith('device/'):
  v=(B/x['path']).read_bytes();assert len(v)==x['bytes'] and sha(v)==x['sha256'],x['path']

outer_path=Path('/workspace/scratch/1f8ebefdf500/branches/board-schema/work/qa65-inputs-v2.zip')
outer=outer_path.read_bytes();assert sha(outer)==A['lineage']['qa65_outer_sha256']
with zipfile.ZipFile(io.BytesIO(outer)) as z:
 inner=z.read('extras/p55-source-136.zip');assembly=z.read(A['lineage']['assembly_member'])
assert sha(inner)==C['baseline_inner_sha256']
qa33=Path('/workspace/scratch/0dc23e5eb6be/qa65/recovered-library/VikSale-P55-P59-QA33.zip').read_bytes()
assert sha(qa33)==A['lineage']['qa33_zip_sha256'] and sha(qa33) in assembly.decode()
with zipfile.ZipFile(io.BytesIO(qa33)) as z:contracts=z.read(A['lineage']['qa33_contracts_member'])
assert sha(contracts)==A['lineage']['qa33_contracts_sha256'] and 'Garik1974/COPY-VikSale@'+ORIGIN in contracts.decode()
selected=[]
with zipfile.ZipFile(io.BytesIO(inner)) as z:
 for name in ('api/v7/admin-login.php','lib/dash/VsAdminGuard.php','lib/dash/VsDashAccess.php'):
  v=z.read(name);old=next(x for x in F['native_source_pins'] if x['member']==name)
  candidate=next(x for x in C['files'] if x['path']=='public_html/'+name)
  assert len(v)==old['bytes']==candidate['bytes'] and sha(v)==old['sha256']==candidate['sha256']
  selected.append({'path':name,'bytes':len(v),'sha256':sha(v),'source':'QA65_OUTER!extras/p55-source-136.zip','baseline_candidate_pin_matches':True})
commerce_path=Path('/workspace/scratch/1f8ebefdf500/branches/shop-concurrency/qa73-commerce-concurrency-input-002.zip')
commerce=commerce_path.read_bytes()
assert sha(commerce)==next(x for x in F['archive_pins'] if x['id']=='QA73_COMMERCE')['sha256']
with zipfile.ZipFile(io.BytesIO(commerce)) as z:ddl=z.read('inputs/ddl/qa58/vs_dash_login_codes.sql')
assert sha(ddl)=='14d6c99ccc37062223ac9b9ccb4953cacd379e9984769df87f1590cd102e021c'
assert "ENUM('admin','journal','accounting','login','confirm')" in ddl.decode() and "'device'" not in ddl.decode()
adapter=(B/'environment/native-observer.php').read_bytes()
assert sha(adapter)=='1697a879c65b3e47302f158da9161440c9cc5289e12e5ed5c4160aaa4370e482'
assert "in_array('vsdCodeSend', $functions, true)" in adapter.decode()
assert E['browser']['order']=={'id':1,'number':'VS-261205-19058','status':'new','pay':'on_receipt','p55_visible':True}
assert E['native']['fixture']['staff_policy']=='EXPLICIT_NATIVE_PASSWORD_AND_OWN_LOGIN_OTP'
assert not E['native']['fixture']['additional_owner_device_challenge'] and E['wsl_cleanup_ok']
assert E['native']['cleanup']['private_tree_removed'] and E['native']['source_after_run']['all_exact']

now=datetime.now(timezone.utc);msk=now.astimezone(timezone(timedelta(hours=3)))
write('RECEIPT-VERIFICATION.json',{'schema':'viksale.qa748.policy-receipt-verification/v1','status':'PASS','baseline_commit':COMMIT,'checked_at_utc':now.isoformat(),'checked_at_moscow':msk.isoformat(),'environment':'READ_ONLY_GITHUB_IMMUTABLE_FILES_AND_EXISTING_LOCAL_ARCHIVE_BYTES','remote_readback':'REMOTE-READBACK.json','baseline_files':verified,'prior_cross_review_preserved':{'reviewer':X['reviewer'],'status':X['status'],'device_files_match_all_pins':True},'source_search_scope':{'prior_full_search_reused':True,'prior_sql_files':63,'prior_sql_search_repeated':False,'new_origin_sql_searches':0,'new_direct_archive_member_checks':['3 native PHP files','old login_codes DDL','assembly/contracts lineage members']},'historical_qa747003':{'result_sha256':sha((B/'evidence/003/QA747-EXECUTOR-RESULT.json').read_bytes()),'execution_commit':E['workflow_commit'],'run_id':47571565958,'order_reference':'VS-261205-19058','status':'PASS_SCOPED_HISTORICAL_ONLY','policy':E['native']['fixture']['staff_policy'],'original_device_policy_covered':False,'raw_receipt_modified':False,'runtime_reused':False,'owned_runtime_cleaned_up':True},'actions':{'baseline_edits':0,'policy_or_schema_changes':0,'role_or_SQL_changes':0,'receiver_changes':0,'installations':0,'application_database_browser_runs':0,'actions_dispatches':0,'timeweb_requests':0,'external_mail':0,'payments':0,'deployment':0}})
critical_origin=[{'path':x['path'],'git_blob':x['sha'],'bytes':x['size'],'sha256':x['sha256'],'evidence':'Reused exact published ORIGIN-SEARCH receipt, not a new origin read'} for x in A['records'] if x['path'].endswith(('dash59_install.sql','sec59_install.sql','registration_18-10_sms_email_install.sql','profile_install.sql','security_install.sql'))]
lineage={'qa65_outer':{'bytes':len(outer),'sha256':sha(outer)},'qa65_full136_inner':{'bytes':len(inner),'sha256':sha(inner)},'qa65_assembly_member':{'path':A['lineage']['assembly_member'],'bytes':len(assembly),'sha256':sha(assembly)},'qa33_zip':{'bytes':len(qa33),'sha256':sha(qa33)},'qa33_contracts_member':{'path':A['lineage']['qa33_contracts_member'],'bytes':len(contracts),'sha256':sha(contracts)},'origin_repository':'Garik1974/COPY-VikSale','origin_commit':ORIGIN}
write('SOURCE-PINS.json',{'schema':'viksale.qa748.policy-source-pins/v1','status':'PASS','baseline_report_commit':COMMIT,'baseline_candidate_commit':'d73ce56fdaad3289db40def536579aef23e077d8','baseline_candidate_tree_sha256':C['candidate_tree_sha256'],'lineage':lineage,'native_policy_sources':selected,'old_scope_DDL':{'member':'inputs/ddl/qa58/vs_dash_login_codes.sql','bytes':len(ddl),'sha256':sha(ddl),'scope_values':['admin','journal','accounting','login','confirm'],'supports_device':False},'historically_read_origin_files':critical_origin,'unchanged_test_transport':{'native_observer_sha256':sha(adapter),'mail_receiver_sha256':sha((B/'environment/mail_receiver.py').read_bytes()),'staff_login_code_caller_required':'vsdCodeSend','owner_device_sender_supported_by_current_binding':False},'coverage_receipts':[{'url':BASE+'device/FINDINGS.json','sha256':sha((B/'device/FINDINGS.json').read_bytes())},{'url':BASE+'device/ORIGIN-SEARCH.json','sha256':sha((B/'device/ORIGIN-SEARCH.json').read_bytes())},{'url':BASE+'independent/DEVICE-HOSTING-CROSS-REVIEW.json','sha256':sha((B/'independent/DEVICE-HOSTING-CROSS-REVIEW.json').read_bytes())}]})
missing=[
 {'id':'ND-01_NATIVE_DEVICE_SCOPE_MIGRATION','status':'BLOCKED','needed':'Authorized original executable CREATE/ALTER migration for vs_dash_login_codes.scope supporting literal device, compatible with exact native Guard/Access.','present_evidence':'Old five-value ENUM only; no executable device migration in confirmed bounded coverage.','source_evidence':'SOURCE-PINS.json#/old_scope_DDL; baseline device/ORIGIN-SEARCH.json','acceptance_criterion':['Exact original repository/path/commit and SHA-256; show lineage and compatible schema preconditions.','Preserve existing scope literals and PRIMARY KEY(admin_id,scope); retain admin_id INT UNSIGNED, code_hash CHAR(64), expires_at/sent_at DATETIME, tries TINYINT UNSIGNED default0, nullable blocked_until.','A generated synthetic ALTER is not proof of original migration provenance.'],'qa748_action':'Document only. Do not write, integrate or execute migration.'},
 {'id':'ND-02_ORIGINAL_POLICY_AND_OWNER_CHANNEL_INPUTS','status':'BLOCKED','needed':'Exact source-supported policy/channel fixture inputs for a separate original-device test; secret recipient remains a private synthetic reference.','present_evidence':'Native default sec_dev_code=1, strict when setup_mode!=1; staff password/role/pass checks precede new-device challenge. Existing accepted QA747 runtime deliberately measures different explicit policy.','acceptance_criterion':['Document approved staff role moderator and existing pass scope without elevating rights; setup_mode=0 and original device policy remain explicit.','Read-only settings contract records source/equality for email_owner and sec_ch_owner; primary owner route only, synthetic local recipient distinct from staff/customer; no real address export.','SMS/secondary/accountant/duty delivery must remain closed in an isolated proposal; no policy/config changes in QA748.'],'qa748_action':'Only record the missing binding/setting evidence; current SQL, policy, roles and receiver remain unchanged.'},
 {'id':'ND-03_NATIVE_OWNER_CODE_LOCAL_BINDING','status':'BLOCKED','needed':'Independently reviewed, purpose-specific local owner-code delivery contract and its effective preflight receipt.','present_evidence':'Current unchanged adapter accepts staff login_code only with vsdCodeSend; new-device path uses vsagDeviceCodeNeeded → vsagDeliver → vsdMailSystem → vsMailSystem and does not satisfy this caller condition.','acceptance_criterion':['Pin Guard/Access and transport binding; distinguish owner_device_code from staff_login_code even though both native kind values are login_code.','Verify exact synthetic recipient purpose and native callers; reject cross-purpose, outside-list, malformed and external recipients before transport.','Treat vsagLoginAlert separately: it can also emit login_code but is not the OTP challenge. No fallback or automatic expansion of recipient/caller allowlists.','Before any future native send, measure effective CGI disabled functions, URL wrappers, closed sendmail, private FIFO ownership/mode/inode, and receiver with no TCP/SMTP/forwarding/durable spool.'],'qa748_action':'Contract/gap only; no receiver/adapter changes and no mail send.'},
 {'id':'ND-04_ORIGINAL_DEVICE_BROWSER_RECEIPT','status':'BLOCKED','needed':'A separate native browser receipt for the original owner-device branch after source and sender prerequisites are supplied and execution is allowed.','present_evidence':'QA747003 confirms native password + own staff OTP only. Old QA746001 stopped with HTTP500 before mail; exact historical SQLSTATE was not measured.','acceptance_criterion':['Fresh independent browser context and initial absence of staff sessions, device/trust records and codes; never seed authenticated state.','Native password/role/pass checks → scope=device storage → pending.dev=1 → local owner code → native action=code verification/consumption → native staff session and post-success device record.','Owner code replaces the staff own login OTP in this branch; it is not an extra second staff OTP. Only the exact native-generated code is entered.','Same approved staff role/pass after login, protected shop_orders access and unrelated denial; bounded redacted proof and cleanup.'],'qa748_action':'Do not execute this policy branch in QA748; retain BLOCKED.'}
]
write('MISSING-INPUTS.json',{'schema':'viksale.qa748.original-device-missing-inputs/v1','status':'BLOCKED','baseline_commit':COMMIT,'checked_at_moscow':msk.isoformat(),'rows':missing,'bounded_absence':{'authorized_archive_receipt':BASE+'device/FINDINGS.json','exact_origin_receipt':BASE+'device/ORIGIN-SEARCH.json','sql_files_in_prior_origin_coverage':63,'directories':A['search_directories'],'historical_documents':len(A['documents']),'all_repository_or_all_history_absence_claimed':False,'full_search_repeated_in_QA748':False},'related_schema_gap':{'column':'users.email_verified_at','source_form':'COMMENTED_CONDITIONAL_NATIVE_RECIPE','source_sha256':'c83e1c867de19c355dd5555db083f6227cd63e58ae2a26dc0704dc1e649132ca','scope':'Adjacent users schema provenance; not substituted for device-scope migration.','original_executable_migration':'BLOCKED_IN_CONFIRMED_SCOPE','target_schema_compatibility':'BLOCKED'},'historical_synthetic_fixture':'QA747 device-policy-fixture.sql remains historical, not copied into QA748 as executable input and not integrated.','no_install_runtime_constraint':'Separate existing-tool capability gate is required for any newly authorized runtime. Prior QA747 cleanup succeeded; former fresh WSL plus apt runner is not reusable permission.','current_permissions':{'documents_only':True,'policy_changes':False,'schema_changes':False,'role_changes':False,'SQL_changes':False,'receiver_changes':False,'installations':False,'deploy':False},'Timeweb':'HOLD_UNCHANGED'})
table='\n'.join(f"| `{x['path']}` | `{x['sha256']}` |" for x in selected)
missing_table='\n'.join(f"| {x['id']} | {x['status']} | {x['needed']} |" for x in missing)
report=f'''# QA74-8 · Направление 5 · Исходная политика П59 с нового устройства

**Сверка происхождения и закреплённых квитанций — PASS. Исходная device-policy и её браузерная приёмка — BLOCKED.** В QA74-8 выполнена только документальная проверка; политика, схема, роли, SQL и почтовый приёмник не изменены. Время проверки: **{msk.isoformat()} МСК**.

## Основа и способ проверки

Основа — [QA74-7@{COMMIT[:12]}]({BASE}QA74-7-REPORT.md). Через GitHub повторно прочитаны восемь конкретных опубликованных файлов; SHA-256 и Git blob совпали с локальными. Подтверждённый поиск по 63 SQL-файлам не повторялся. Дополнительно проверены байты трёх native PHP, старого DDL и звеньев цепочки происхождения в существующих архивах. Полная квитанция — [RECEIPT-VERIFICATION.json](RECEIPT-VERIFICATION.json), исходное чтение GitHub — [REMOTE-READBACK.json](REMOTE-READBACK.json).

Цепочка: QA65 outer `{sha(outer)}` → assembly `{sha(assembly)}` → QA33 ZIP `{sha(qa33)}` → contracts `{sha(contracts)}` → `Garik1974/COPY-VikSale@{ORIGIN}`. Full136 имеет SHA-256 `{sha(inner)}`. Native auth-файлы совпали с QA74-7 candidate tree `{C['candidate_tree_sha256']}`. [Все исходные pins](SOURCE-PINS.json).

| Родной файл | SHA-256 |
|---|---|
{table}

## Точный native контракт

При `setup_mode=0`, включённом исходном `sec_dev_code=1`, обычной роли сотрудника и новом устройстве `admin-login.php` сначала проверяет пароль, состояние учётки и `vsagLoginChecks` с пропуском. Затем `vsagDeviceCodeNeeded` проверяет cookie и `vs_dash_devices`, создаёт настоящий код и сохраняет его через `vsagCodeStore(id, 'device', code)`. Запись происходит **до отправки**.

Отправка идёт `vsagDeviceCodeNeeded → vsagDeliver('owner') → vsdMailSystem → vsMailSystem`, native kind — `login_code`. Адресат берётся из основной `email_owner`; дежурный адрес не добавляется. Канал задаёт `sec_ch_owner`. Native реализация поддерживает SMS и fallback; для будущего изолированного теста нужны отдельные проверенные закрытые входы. Текущие настройки ради проверки не менялись.

После отправки native pending имеет `dev=1`. `action=code` проверяет `scope=device`, удаляет использованный код и выдаёт штатную сессию. `vsdlFinish` вызывает `vsdDeviceSeen` после успешного входа. **Код Владельца заменяет собственный login OTP сотрудника в этой ветке**; пароль, роль и пропуск сохраняются. Подготовленные сессии, доверенные устройства или коды не допустимы. Источник и границы прежней проверки: [device/REPORT.md]({BASE}device/REPORT.md), [независимая cross-review]({BASE}independent/DEVICE-HOSTING-CROSS-REVIEW.json).

## Что отсутствует

Старый native DDL `vs_dash_login_codes.sql` имеет SHA-256 `{sha(ddl)}` и `scope` из пяти значений: `admin`, `journal`, `accounting`, `login`, `confirm`. Значение `device` отсутствует. Подтверждённые receipts охватывают пять разрешённых архивов, 63 SQL-файла точного origin в семи названных разделах и два документа П59. В этом покрытии исполняемая исходная migration не найдена. Вывод не распространяется на все исторические репозитории или неизвестные архивы. [Исходная ограниченная опись поиска]({BASE}device/ORIGIN-SEARCH.json).

| Недостающий вход | Статус | Требование |
|---|---|---|
{missing_table}

Русскоязычные критерии в этой записке дополнены точными машинными полями [MISSING-INPUTS.json](MISSING-INPUTS.json). Для migration требуются оригинальные repository/path/commit/SHA и совместимость со старой схемой: прежние scope, ключ `(admin_id,scope)`, поля hash/TTL/tries/block/sent. Новая синтетическая DDL не доказывает исходное происхождение. Исторический проект `device-policy-fixture.sql` из QA74-7 не превращён в вход QA74-8 и не исполнялся.

Текущий test adapter требует `vsdCodeSend` для staff `login_code`. Owner-device вызывает другой native путь, поэтому простое знание адресата не закрывает доставку. Нужна отдельно проверенная purpose/caller binding с точным синтетическим адресатом и отказами до транспорта. `vsagLoginAlert` тоже может использовать kind `login_code`, однако не является OTP: смешивать эти сообщения нельзя. Receiver и adapter в QA74-8 остаются неизменными. [Прежний подготовленный, но не исполненный контракт]({BASE}device/MAIL-PREFLIGHT-CONTRACT.json).

Смежная находка `users.email_verified_at` остаётся условным закомментированным рецептом П47, SHA-256 `c83e1c867de19c355dd5555db083f6227cd63e58ae2a26dc0704dc1e649132ca`. Она поддерживает тип `DATETIME NULL` после проверки наличия поля; исполняемая исходная migration и схема Timeweb этим не подтверждены. Этот рецепт не заменяет migration `scope=device`.

## Сохранение подтверждённого заказа и ограничение среды

[QA747003]({BASE}evidence/003/QA747-EXECUTOR-RESULT.json) остаётся неизменным историческим PASS выбранной цепочки: `VS-261205-19058`, `new`, `on_receipt`; raw SHA-256 `{sha((B/'evidence/003/QA747-EXECUTOR-RESULT.json').read_bytes())}`. Он измерял прежнюю явную staff-policy: пароль и собственный OTP, без owner-device challenge. Его успех не повышает исходную device-policy до PASS.

Первичка подтверждает удаление owned WSL/private tree. Прежняя установка зависимостей QA74-7 не даёт разрешения повторить её: новый запрет **без установок** сохраняется. В этом направлении не выполнялись package managers, импорт или запуск новой среды, приложение, БД, браузер либо Actions. Доступность уже подготовленных инструментов отдельно проверяет координатор чтением capabilities; отсутствие нужного инструмента означает BLOCKED, без автоматической установки.

Изменений на Timeweb, внешних писем, платежей и deployment нет. Реальные контакты, OTP, пароли, cookies, session values и исходные конфигурационные значения в новые документы не перенесены.

## Строка матрицы

| Проверка | Итог |
|---|---|
| Восемь опубликованных baseline-файлов, источник и lineage | PASS |
| Повторное использование подтверждённых receipts без нового полного поиска | PASS |
| Точный список migration/sender/policy/browser входов | PASS — список подготовлен |
| Исходная executable migration и owner-device браузерный сценарий | BLOCKED |
| Применение policy/schema/SQL/receiver изменений | Не выполнялось |
| Установки и выполнение тестовой среды | Не выполнялись |
| QA747003 заказ | Исторический PASS, первичка неизменна |
| Timeweb | HOLD |
'''
(O/'REPORT.md').write_text(report)
files=sorted(p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in files))
print(json.dumps({'status':'PASS_SOURCE_AND_RECEIPTS','original_device_policy':'BLOCKED','baseline_files':len(verified),'prior_sql_search_repeated':False,'new_original_SQL_searches':0,'installations':0,'checked_at_moscow':msk.isoformat()}))
