"""Read-only independent review of narrow diagnostic002; no runtime is started."""
from __future__ import annotations
import ast,copy,hashlib,json,re,stat,unicodedata,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path,PurePosixPath
R=Path(__file__).resolve().parents[1];O=Path(__file__).resolve().parent;D=R/'runs/002'
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def size(v):return len(json.dumps(v,ensure_ascii=True,separators=(',',':')).encode())
def need(condition,reason):
    if not condition:raise AssertionError(reason)
def consts(p):
    tree=ast.parse(p.read_text());out={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            try:out[n.targets[0].id]=ast.literal_eval(n.value)
            except (TypeError,ValueError):pass
    return out
I=read(D/'INPUT-RECEIPT.json');pre=read(O/'BYTECHECKS.json')
assert I['candidate_tree_sha256']==pre['candidate_tree_sha256']
with zipfile.ZipFile(R/'submission/qa747-attachment.zip') as z:old={n:z.read(n) for n in z.namelist()}
assert sha((R/'submission/qa747-attachment.zip').read_bytes())==I['source_001_attachment_sha256']=='cb131e09c206d018cfedbfe58cba5241827ca3f8bb6d1efec7864a5d6cde603b'
bundle=D/'qa747-attachment.zip';pin=I['input_files']['qa747-attachment.zip']
assert bundle.stat().st_size==pin['bytes']==127365 and sha(bundle.read_bytes())==pin['sha256']=='dbc2a7dadd5fabdde1e0de2f5d7c2e6de203915ddb71490d850bdb6dec820a63'
with zipfile.ZipFile(bundle) as z:
    entries=z.infolist();names=[i.filename for i in entries]
    assert len(entries)==19 and len(names)==len(set(names))==len(set(unicodedata.normalize('NFC',n).casefold() for n in names))
    assert set(names)==set(old)
    new={n:z.read(n) for n in names}
    assert json.loads(new['MANIFEST.json'])==I['attachment']
    expected={f['path']:f for f in I['attachment']['files']}
    for e in entries:
        p=PurePosixPath(e.filename)
        assert not p.is_absolute() and '..' not in p.parts and '\\' not in e.filename and not e.is_dir()
        assert not stat.S_ISLNK(e.external_attr>>16) and not e.flag_bits&1 and e.file_size<1500000
        if e.filename!='MANIFEST.json':
            b=new[e.filename];f=expected[e.filename]
            assert b==(D/e.filename).read_bytes() and len(b)==f['bytes'] and sha(b)==f['sha256']
changed=sorted(n for n in new if new[n]!=old[n])
assert changed==['MANIFEST.json','browser/chrome_flow.py','environment/linux_flow.py']
filter_old="('/admin2/assets/viksale-logo-text-293x88.png','/admin2/assets/viksale-logo-text-293x88-light.png','/uploads/biz/p/qa32-sample.webp')"
filter_new="('/admin2/assets/viksale-logo-text-293x88.png','/admin2/assets/viksale-logo-text-293x88-light.png','/uploads/biz/p/qa32-sample.webp','/admin2/assets/vs-dash.min.css','/admin2/assets/vs-dash-shop.min.css')"
assert new['environment/linux_flow.py'].decode()==old['environment/linux_flow.py'].decode().replace(filter_old,filter_new)
assert old['environment/linux_flow.py'].decode().count(filter_old)==1
runner=D/'run_qa747.py';rt=runner.read_text();baseline=(R/'runtime/run_qa747.py').read_text()
expect=baseline.replace('qa747-shop-browser-candidate-20261205-001',I['task_id']).replace("'phase']='REAL_CHROME_NATIVE_LOGINS_AND_LINKED_ORDER'","'phase']='REAL_CHROME_CART_STYLES_DIAGNOSTIC'").replace("'workflow_changed':False,","'workflow_changed':False,'diagnostic_only':True,'candidate_unchanged_from_qa747_001':True,")
for k,v in {'BUNDLE_SHA':sha(bundle.read_bytes()),'BROWSER_SHA':sha(new['browser/chrome_flow.py'])}.items():expect=re.sub(r'^'+k+r"='[^']*'",k+'='+repr(v),expect,flags=re.M)
expect=re.sub(r'^BUNDLE_SIZE=\d+',f'BUNDLE_SIZE={bundle.stat().st_size}',expect,flags=re.M)
assert rt==expect and len(runner.read_bytes())==I['input_files']['run_qa747.py']['bytes'] and sha(runner.read_bytes())==I['input_files']['run_qa747.py']['sha256']
entry=consts(D/'task_entry.py');assert entry['PINS']=={k:v['sha256'] for k,v in I['input_files'].items()}
task_path=D/(I['task_id']+'.json');task=read(task_path)
assert sha(task_path.read_bytes())==I['inbox_sha256'] and task['workers']==1 and len(task['tasks'])==1
assert task['tasks'][0]['max_retries']==0 and task['tasks'][0]['env']=={} and task['tasks'][0]['code']==(D/'task_entry.py').read_text()
oldinputs={Path(x['path']).name:x for x in pre['inputs']}
for n,row in I['input_files'].items():
    if n not in ('run_qa747.py','qa747-attachment.zip'):
        assert row['sha256']==oldinputs[n]['sha256'] and row['bytes']==oldinputs[n]['bytes']
asts=[]
for p in [R/'prepare_diagnostic_002.py',runner,D/'task_entry.py']+sorted((D/'browser').glob('*.py'))+sorted((D/'environment').glob('*.py')):
    b=p.read_bytes();a=ast.parse(b.decode());asts.append({'path':p.relative_to(R).as_posix(),'sha256':sha(b),'ast':'PASS'})
    for n in a.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('STAGE','EXTRACT','PROVISION_GUARD'):ast.parse(ast.literal_eval(n.value))
browser_ast=ast.parse(new['browser/chrome_flow.py'].decode())
functions={n.name:n for n in browser_ast.body if isinstance(n,ast.FunctionDef)}
assert consts(D/'browser/chrome_flow.py')['DIAGNOSTIC_ONLY'] is True
assert sum(isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id=='DIAGNOSTIC_ONLY' for n in ast.walk(browser_ast))==1
run_calls={n.func.id for n in ast.walk(functions['run']) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
assert 'staff_summary' not in run_calls
assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='visual_snapshot' for n in ast.walk(browser_ast))
main_expected=next(ast.literal_eval(n.value) for n in ast.walk(functions['main']) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='expected')
assert len(main_expected)==12 and not set(main_expected)&{'P55_NATIVE_COD_CHECKOUT','P55_NATIVE_CHECKOUT_CONFIRMATION','P55_NATIVE_ORDER_VISIBLE','P55_NATIVE_GENERAL_SUMMARY','P55_P59_SAME_ORDER_NUMBER_AND_STATUS','P59_NATIVE_GENERAL_SUMMARY'}

# Only extracted pure report classification/limiting functions are executed.
ns={'json':json,'re':re,'need':need,'now':lambda:'2026-12-05T00:00:00+00:00','ORIGIN':'https://qa746-shop.example.test'}
exec(compile(ast.Module(body=[functions['bound_report'],functions['page_observer'],functions['protected_stylesheet_response']],type_ignores=[]),'<independent-pure-diagnostic-fields>','exec'),ns)
class Page:
    def __init__(self):self.handlers={}
    def on(self,k,fn):self.handlers[k]=fn
class Clock:
    @staticmethod
    def monotonic():return 0
ns['time']=Clock
report={'browser_script_error_counts':{'customer':0,'staff':0},'script_error_diagnostics':[],'console_error_categories':[],
 'phase':'P55_NATIVE_CART_AND_QUOTE','readiness_lifecycle':[],'http_observations':[],'observer_shape_rejections':0}
page=Page();ns['page_observer'](page,'customer',report)
class Error:
    name='TypeError'
    message='V.q is not a function; password secret-value-999 owner@private.invalid'
    stack='TypeError secret-value-999 owner@private.invalid\n at paintCo (https://qa746-shop.example.test/js/vs-shop.min.js?token=secret-value-999:122:45)\n at https://outside.invalid/private.js:4:2'
page.handlers['pageerror'](Error())
assert report['script_error_diagnostics'][0]['native_symbol']=='V.q'
assert report['script_error_diagnostics'][0]['frames']==[{'path':'/js/vs-shop.min.js','line':122,'column':45}]
assert all(x not in json.dumps(report) for x in ('secret-value','owner@','outside.invalid','token='))
class Console:
    type='error';text='Refused to apply style: MIME error owner@private.invalid secret-value-999'
page.handlers['console'](Console())
assert report['console_error_categories'][0]['category']=='CSS_MIME_REJECTION'
assert 'secret-value' not in json.dumps(report)
class Response:
    status=200
    def body(self):return b'<link rel="stylesheet" href="/admin2/assets/vs-dash.min.css?v=1"><input value="secret-value-999 owner@private.invalid">'
ns['protected_stylesheet_response'](Response(),report)
assert report['protected_document_stylesheets']['expected_stylesheets'][0]['link_tag_occurrences']==1
assert all(x not in json.dumps(report) for x in ('secret-value','owner@','<input','href='))

path='/admin2/assets/vs-dash-rates-expiry.css'
dom={'actor':'staff','checkpoint':'native_orders_stylesheet_state','at_utc':'2026-12-05T00:00:00+00:00','path':'/admin2/',
 'facts':{'stylesheet_links':[{'path':path,'version':'2026.12.05','disabled':False,'media':'','sheet_present':True} for _ in range(40)],
 'stylesheets':[{'path':path,'inline':False,'disabled':False,'rules':1000,'error':None} for _ in range(50)],
 'stylesheet_resource_timings':[{'path':path,'response_complete':True} for _ in range(40)],
 'VSL_functions':{k:True for k in ('esc','safeUrl','safeImg','ic','num','rub','pl','date','q')},
 'body_known_classes':{'vd':True,'vds':False,'vsl':False,'vss':False,'shop':False},'root_known_classes':{'vd':True,'vds':False,'vsl':False,'vss':False,'shop':False},
 'ready_state':'complete','main_present':True,'cart_container_present':True,'order_button_count':0,'visible_order_buttons':0,
 'cart_markup_present':True,'cart_group_count':1,'summary_markup_present':False}}
stress=copy.deepcopy(report)
stress['native_dom_diagnostics']=[copy.deepcopy(dom) for _ in range(2)]
err=copy.deepcopy(report['script_error_diagnostics'][0]);err['frames']=err['frames']*6
stress['script_error_diagnostics']=[copy.deepcopy(err) for _ in range(12)]
stress['console_error_categories']=[copy.deepcopy(report['console_error_categories'][0]) for _ in range(20)]
stress['http_observations']=[{'http':200,'resource_type':'stylesheet','path':path,'safe_padding':'a'*240} for _ in range(240)]
stress['readiness_lifecycle']=[{'event':'requestfinished','path':'/market/','safe_padding':'a'*180} for _ in range(100)]
stress['steps']=[{'step':x,'status':'BLOCKED','attempted':True,'minimum_next_step':'Resolve precise native dependency without bypass.'} for x in main_expected]
before=size({'event':'BROWSER_STOPPED','report':stress})+1
ns['bound_report'](stress)
after=size({'event':'BROWSER_STOPPED','report':stress})+1
assert after<65536
assert len(stress['native_dom_diagnostics'])==2 and len(stress['script_error_diagnostics'])==12
when=datetime.now(timezone.utc)
result={'schema':'viksale.qa747.pre-diagnostic002-review/v1','status':'PASS','reviewer':'/root/device',
 'checked_at_utc':when.isoformat(),'checked_at_moscow':when.astimezone(timezone(timedelta(hours=3))).isoformat(),
 'decision':'PASS_FOR_EXACT_NARROW_DIAGNOSTIC_INPUT_AFTER_REMOTE_READBACK','candidate_tree_sha256':I['candidate_tree_sha256'],
 'attachment':{'bytes':bundle.stat().st_size,'sha256':sha(bundle.read_bytes()),'git_blob':gitsha(bundle.read_bytes())},
 'browser_sha256':sha(new['browser/chrome_flow.py']),'runner_sha256':sha(runner.read_bytes()),'inbox_sha256':I['inbox_sha256'],
 'changed_archive_members':changed,'candidate_and_fixture_unchanged':True,'mail_policy_auth_ddl_receiver_unchanged':True,
 'environment_delta':'Only two fixed native CSS URL paths added to filtered static receipt; payload limiter and transport unchanged.',
 'diagnostic_steps':main_expected,'step_count':len(main_expected),
 'scope_review':{'native_logins_only_as_fresh_session_prerequisites':True,'customer_cart_and_quote_only':True,'P59_orders_styles_only':True,
   'checkout_unreachable_with_fixed_DIAGNOSTIC_ONLY':True,'staff_summary_not_called':True,'same_order_check_unreachable':True,'screenshots_not_called':True,
   'unused_baseline_function_definitions_retained':True,'prepared_sessions_or_direct_API_calls_added':False,'candidate_code_or_permissions_changed':False},
 'privacy_review':{'script_error_raw_text_and_stack_not_exported':True,'exception_class_and_symbol_property_enum_only':True,
   'script_frames_same_origin_static_path_line_column_only':True,'queries_and_contacts_omitted':True,'console_categories_only':True,
   'protected_HTML_only_fixed_stylesheet_counts_exported':True,'CSSOM_read_only_paths_counts_flags_functions_only':True,
   'pure_sentinel_tests':'PASS','raw_response_or_DOM_persisted':False},
 'frame_test':{'kind':'AST-only pure report limiter, diagnostic caps and static known-path records','input_frame_bytes':before,
   'output_frame_bytes_including_newline':after,'pipe_limit_bytes':65536,'payload_bound':60000,'output_bound':stress['output_bound'],
   'diagnostic_sections_retained':True,'application_runtime_executed':False},
 'python_ast':asts,'limits':['Static scope/privacy review only; diagnostics may still return BLOCKED.',
   'Retained unused checkout/summary functions are unreachable under the single fixed DIAGNOSTIC_ONLY=True guard.',
   'Native business/schema/green-theme changes require new supported source and cannot be inferred as accepted from diagnostic success.',
   'Default device policy and Timeweb gates remain open.'],
 'Timeweb':'HOLD_UNCHANGED','external_mail_or_payments':False}
(O/'PRE-DIAGNOSTIC-002-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
md=f'''# QA74-7 — независимая проверка узкого диагностического входа002

**PASS для отправки именно закреплённого диагностического входа после удалённой сверки.** Время: **{result['checked_at_moscow']} МСК**. Проверка не запускает приложение/браузер/БД и не закрывает BLOCKED исходного прогона001.

## Закрепление

| Объект | Значение |
|---|---|
| Полное родное дерево | `{I['candidate_tree_sha256']}` |
| Attachment | {bundle.stat().st_size}B, `{sha(bundle.read_bytes())}` |
| Browser | `{result['browser_sha256']}` |
| Runner | `{result['runner_sha256']}` |
| Inbox | `{result['inbox_sha256']}` |
| Изменённые ZIP members относительно001 | MANIFEST, browser/chrome_flow.py, environment/linux_flow.py |

Все остальные16членов ZIP совпадают байт-в-байт с001, включая140-file candidate pins, пять изменений кандидата, отдельную WebP-фикстуру, SQL, auth/mail observer, allowlist/preflight и FIFO receiver. Полный native кандидат остаётся прежним. Environment изменён ровно в одном списке: добавлены два конкретных CSS URL для сохранения их MIME/размера/SHA. Transport, политика входа, роли, SQL, лимит кадра и native source observer не менялись.

## Узкая область исполнения

Список expected состоит ровно из12шагов. Новые чистые customer/staff native входы нужны для воспроизведения двух защищённых экранов в новой одноразовой среде. Далее клиент проверяет товар/корзину/quote и наблюдаемую остановку; сотрудник — родной раздел заказов и стили.

Константа `DIAGNOSTIC_ONLY=True` устанавливается один раз и проверяется в началеrun. При успехе cart controls функция возвращает до checkout; при отказе также возвращает. Staff orders возвращает до сверки заказа. Вызов Today удалён; вызовов screenshot нет. Старые определения функций оформления/сводки остаются в файле, но в этом входе недостижимы. Ровно необходимые ветки пререквизитов повторены; полного сквозного сценария или прежних suites нет.

## Privacy новых наблюдений

Ошибка JS сохраняется как whitelist имени/категории/известного native-symbol/property и до6кадров с собственным статическим path/line/column; raw message/stack/query не экспортируются. Console выдаёт только известные CSS/CSP категории. Защищённый HTML временно читается в памяти и сводится к количеству вхождений18фиксированных stylesheet paths и link tags; HTML/значения форм не сохраняются.

DOM/CSSOM чтение возвращает флаги, количество правил/кнопок, наличие известных функций, class-membership фиксированного списка, собственные пути CSS и безопасную числовую version. DOM, session, CSS и функции приложения не изменяются; запросы к альтернативным обработчикам не добавлены.

Reviewer отдельно выполнил только извлечённые AST функции классификации с synthetic sentinel password/email/query. В выходе остались утверждённые категории и static path/line/column; sentinel, контакты, query и raw HTML отсутствовали. Приложение или Playwright этим тестом не запускались.

## Лимит кадра

Для чистой функции ограничения browser report построен стресс-набор с2DOM/CSSOM snapshots,12ошибками по6кадров,20console categories,240HTTProws и100lifecycle rows. Кадр **{before} → {after} байт с newline**. Диагностические разделы сохранились; транспортные строки удалены с явными счётчиками. Payload<60000, frame<65536. Native limiter уже проверен в001 и в002 побайтово неизменен.

Исправлений родного приложения нет. Выводы диагностики могут остаться BLOCKED; её успех не равен сквозному заказу или принятому оформлению. Исходная политика нового устройства и Timeweb остаются BLOCKED/HOLD.

Воспроизводимая проверка: `review_diagnostic_002.py`; машинная квитанция: `PRE-DIAGNOSTIC-002-REVIEW.json`. Удалённая сверка опубликованных blob/inbox должна предшествовать dispatch; этот документ её не подменяет.
'''
(O/'PRE-DIAGNOSTIC-002-REVIEW.md').write_text(md)
print(json.dumps({'status':result['status'],'attachment_sha256':result['attachment']['sha256'],'browser_sha256':result['browser_sha256'],'frame_bytes':after,'diagnostic_steps':len(main_expected)}))
