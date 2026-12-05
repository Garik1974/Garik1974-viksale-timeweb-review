"""Independent static gate for the final003 continuation; no app/runtime launch."""
import ast,copy,hashlib,json,re,stat,unicodedata,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path,PurePosixPath
from urllib.parse import urlsplit,parse_qs
R=Path(__file__).resolve().parents[1];O=Path(__file__).resolve().parent;D=R/'runs/003'
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def size(v):return len(json.dumps(v,ensure_ascii=True,separators=(',',':')).encode())
def need(c,r):
    if not c:raise AssertionError(r)
def consts(p):
    out={}
    for n in ast.parse(p.read_text()).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            try:out[n.targets[0].id]=ast.literal_eval(n.value)
            except (TypeError,ValueError):pass
    return out
I=read(D/'INPUT-RECEIPT.json');P=read(O/'BYTECHECKS.json');bundle=D/'qa747-attachment.zip'
assert len(bundle.read_bytes())==128593 and sha(bundle.read_bytes())=='3a73dec592dbf19d7112071230dad4113298e901796e6e67958424804c69116a'
assert I['candidate_tree_sha256']==P['candidate_tree_sha256']
with zipfile.ZipFile(R/'runs/002/qa747-attachment.zip') as z:old={n:z.read(n) for n in z.namelist()}
with zipfile.ZipFile(bundle) as z:
    info=z.infolist();names=[x.filename for x in info]
    assert len(names)==19 and len(names)==len(set(names))==len(set(unicodedata.normalize('NFC',n).casefold() for n in names))
    assert set(names)==set(old)
    new={n:z.read(n) for n in names};manifest=json.loads(new['MANIFEST.json']);assert manifest==I['attachment']
    pins={x['path']:x for x in manifest['files']}
    for item in info:
        p=PurePosixPath(item.filename)
        assert not p.is_absolute() and '..' not in p.parts and '\\' not in item.filename and not item.is_dir()
        assert not stat.S_ISLNK(item.external_attr>>16) and not item.flag_bits&1 and item.file_size<1500000
        if item.filename!='MANIFEST.json':
            b=new[item.filename];pin=pins[item.filename]
            assert len(b)==pin['bytes'] and sha(b)==pin['sha256'] and b==(D/item.filename).read_bytes()
changes=sorted(n for n in names if old[n]!=new[n]);assert changes==['MANIFEST.json','browser/chrome_flow.py','environment/linux_flow.py']
browser=new['browser/chrome_flow.py'].decode();assert sha(browser.encode())==I['final_browser_sha256']=='9c1a60c95a2dd2135a556bf9d9554c7745f8555bbe71316533d66afd8359ce97'
author=(R/'readiness/continuation003/chrome_flow.py').read_bytes();assert sha(author)==I['browser_source_sha256']=='5c7ee36f79a0a28fe8f03511aacc30ade9a4edb6e76ef717bad7d1b878b308f2'
needle='class Tunnel(socketserver.ThreadingTCPServer):\n    allow_reuse_address = False\n    daemon_threads = True'
assert browser==author.decode().replace(needle,needle+'\n    request_queue_size = 128')
builder_ast=ast.parse((R/'prepare_continuation_003.py').read_text())
replacements=next(ast.literal_eval(n.value) for n in builder_ast.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='replacements')
assert len(replacements)==8
env=old['environment/linux_flow.py'].decode()
for before,after in replacements.items():assert env.count(before)==1;env=env.replace(before,after)
assert env.encode()==new['environment/linux_flow.py']
assert 'request_queue_size=128' in env and 'if len(rt.gateway_error_diagnostics)<12:' in env
assert "'safe_reason':label" in env and "operation='response-write'" in env and 'status=502' in env
runner=D/'run_qa747.py';c=consts(runner)
assert c['BUNDLE_SHA']==sha(bundle.read_bytes()) and c['BUNDLE_SIZE']==len(bundle.read_bytes()) and c['BROWSER_SHA']==sha(browser.encode())
assert consts(D/'task_entry.py')['PINS']=={k:v['sha256'] for k,v in I['input_files'].items()}
task_path=D/(I['task_id']+'.json');task=read(task_path)
assert sha(task_path.read_bytes())==I['inbox_sha256'] and task['workers']==1 and len(task['tasks'])==1
assert task['tasks'][0]['max_retries']==0 and task['tasks'][0]['env']=={} and task['tasks'][0]['code']==(D/'task_entry.py').read_text()
for name in ('qa747-attachment.zip','run_qa747.py'):
    b=(D/name).read_bytes();assert sha(b)==I['input_files'][name]['sha256'] and len(b)==I['input_files'][name]['bytes']
oldinputs={Path(x['path']).name:x for x in P['inputs']}
for name,x in I['input_files'].items():
    if name not in ('qa747-attachment.zip','run_qa747.py'):assert x['sha256']==oldinputs[name]['sha256'] and x['bytes']==oldinputs[name]['bytes']
asts=[]
for p in [R/'prepare_continuation_003.py',R/'transport/reproduce_connect_backlog.py',D/'run_qa747.py',D/'task_entry.py']+list((D/'browser').glob('*.py'))+list((D/'environment').glob('*.py')):
    b=p.read_bytes();a=ast.parse(b.decode());asts.append({'path':p.relative_to(R).as_posix(),'sha256':sha(b),'ast':'PASS'})
    for n in a.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('STAGE','EXTRACT','PROVISION_GUARD'):ast.parse(ast.literal_eval(n.value))
a=ast.parse(browser);f={n.name:n for n in a.body if isinstance(n,ast.FunctionDef)}
assert consts(D/'browser/chrome_flow.py')['CONTINUATION_ONLY'] is True and 'staff_summary' not in f
expected=next(ast.literal_eval(n.value) for n in ast.walk(f['main']) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='expected')
assert len(expected)==16 and 'P59_NATIVE_GENERAL_SUMMARY' not in expected
assert "need(page.url == canonical_product_url, 'P55_PRODUCT_ROUTE_BEFORE_CART')" in browser
assert "need(page.url == ORIGIN + frame['productPath'], 'P55_PRODUCT_ROUTE_BEFORE_CART')" not in browser
assert not any(isinstance(n,ast.Attribute) and n.attr=='wait_for_function' for n in ast.walk(f['native_staff_style_state']))
assert "'CSP_EVALUATION_BLOCKED'" in ast.get_source_segment(browser,f['native_staff_style_state'])
assert 'bypass_csp' not in browser and 'add_init_script' not in browser and 'add_cookies' not in browser and 'storage_state=' not in browser

# Extract exactly the new canonical validation block, without navigation/runtime.
body=f['customer_order'].body
goto_try=next(n for n in body if isinstance(n,ast.Try) and any(isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='canonical_product_url' for t in x.targets) for x in n.body))
nodes=goto_try.body;start=next(i for i,n in enumerate(nodes) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='canonical_product_url' for t in n.targets))
guard=nodes[start:start+4];assert isinstance(guard[-1],ast.Expr)
ns={'urlsplit':urlsplit,'parse_qs':parse_qs,'re':re,'need':need,'HOST':'qa746-shop.example.test','product':32055}
class Page:pass
page=Page();ns['page']=page
cases=[]
for url,allowed in [('https://qa746-shop.example.test/market/p/32055/?v=32055',True),('https://qa746-shop.example.test/market/p/qa32-32055/?v=32055',True),('https://qa746-shop.example.test/market/p/qa32-32055/',True),('https://outside.invalid/market/p/qa32-32055/',False),('https://qa746-shop.example.test/market/p/qa32-32056/',False),('https://user:pass@qa746-shop.example.test/market/p/32055/',False),('https://qa746-shop.example.test/market/p/32055/?v=1',False)]:
    page.url=url
    try:exec(compile(ast.Module(body=guard,type_ignores=[]),'<independent-native-canonical-guard>','exec'),ns);accepted=True
    except AssertionError:accepted=False
    assert accepted==allowed;cases.append({'case':'accepted_native_product' if allowed else 'rejected_outside_scope','expected':allowed,'observed':accepted})

# AST-only exercise of the fixed P59 observer and existing bounded report.
ns={'json':json,'need':need,'P59_STYLESHEET_PATHS':consts(D/'browser/chrome_flow.py')['P59_STYLESHEET_PATHS']}
exec(compile(ast.Module(body=[f['native_staff_style_state'],f['bound_report'],f['page_observer']],type_ignores=[]),'<independent-continuation-pure-observers>','exec'),ns)
class Clock:
    value=0
    @classmethod
    def monotonic(cls):return cls.value
class StylePage:
    calls=0
    def evaluate(self,projection,paths):
        self.calls+=1
        return {'stylesheet_readiness_passed':self.calls==3,'expected_stylesheet_count':18,'ready_stylesheet_count':18 if self.calls==3 else 0,'approved_green_theme_verified':False,'design_reference_match_claimed':False}
    def wait_for_timeout(self,t):assert 0<=t<=100;Clock.value+=t/1000
ns['time']=Clock;style=StylePage();fixed=ns['native_staff_style_state'](style)
assert fixed['bounded_wait_satisfied'] and fixed['readiness_poll_count']==3 and not fixed['readiness_deadline_hit']
class CSPError(Exception):message='Content Security Policy unsafe-eval secret-value-999 owner@private.invalid'
class ErrorPage:
    def evaluate(self,*a):raise CSPError()
bad=ns['native_staff_style_state'](ErrorPage())
assert bad['readiness_error']=='CSP_EVALUATION_BLOCKED' and 'secret-value' not in json.dumps(bad) and 'owner@' not in json.dumps(bad)
stress=read(R/'evidence/002/QA747-EXECUTOR-RESULT.json')['browser']
stress['steps']=[{'step':n,'status':'BLOCKED','attempted':True,'minimum_next_step':'Resolve exact native dependency without bypass.'} for n in expected]
stress['visual_checks']=[{'actor':actor,'capture_status':'PASS','rendering_status':'PASS','approved_green_theme_verified':False,'captures':[{'file':actor+'-'+v+'.png','sha256':'a'*64,'bytes':100000,'native_readiness':fixed,'metrics':{'root_width':1280,'viewport_width':1280}} for v in ('desktop','mobile')]} for actor in ('P55','P59')]
stress['http_observations']=[{'http':200,'resource_type':'stylesheet','path':'/admin2/assets/vs-dash.min.css','safe_padding':'a'*240} for _ in range(240)]
stress['readiness_lifecycle']=[{'event':'requestfinished','path':'/market/','safe_padding':'a'*180} for _ in range(100)]
before=size({'event':'BROWSER_STOPPED','report':stress})+1;ns['bound_report'](stress);after=size({'event':'BROWSER_STOPPED','report':stress})+1
assert after<65536 and len(stress['visual_checks'])==2 and len(stress['native_dom_diagnostics'])==2
findings=read(O/'PREEXEC-003-FINDINGS.json')
for x in findings['findings']:x['status']='PASS_FIXED_BEFORE_INBOX';x['fixed_browser_sha256']=sha(browser.encode())
findings['final_attachment_sha256']=sha(bundle.read_bytes());findings['final_inbox_sha256']=I['inbox_sha256']
(O/'PREEXEC-003-FINDINGS.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2)+'\n')
when=datetime.now(timezone.utc)
result={'schema':'viksale.qa747.pre-continuation003-review/v1','status':'PASS','decision':'PASS_FOR_EXACT_COD_CONTINUATION_AFTER_REMOTE_READBACK',
 'reviewer':'/root/device','checked_at_utc':when.isoformat(),'checked_at_moscow':when.astimezone(timezone(timedelta(hours=3))).isoformat(),
 'candidate_tree_sha256':I['candidate_tree_sha256'],'attachment':{'bytes':len(bundle.read_bytes()),'sha256':sha(bundle.read_bytes()),'git_blob':gitsha(bundle.read_bytes())},
 'browser_sha256':sha(browser.encode()),'runner_sha256':sha((D/'run_qa747.py').read_bytes()),'inbox_sha256':I['inbox_sha256'],
 'changed_archive_members':changes,'native_candidate_auth_policy_SQL_mail_FiFO_unchanged':True,'expected_steps':expected,'step_count':len(expected),
 'reviewed_changes':['Observable native product feedback barrier before cart click; no DOM/app mutation.',
   'Canonical native redirect accepted and final validated product URL held stable.',
   'One native COD chain with separate customer/staff sessions; no Today/Board/concurrency repeat.',
   'Native home/content and bounded P59 CSSOM readiness before targeted desktop/mobile captures; theme/reference acceptance explicitly false.',
   'Owned fixed-loopback proxy/gateway queue128; fixed safe gateway operation/class/reason projections; accurate502 error receipt.'],
 'fixed_preexecution_findings':findings['findings'],'canonical_guard_AST_cases':cases,
 'P59_CSP_safe_observer_AST_tests':{'readiness_after_three_polls':'PASS','safe_CSP_error_projection':'PASS','CSP_bypass':False},
 'frame_test':{'input_frame_bytes':before,'output_frame_bytes_including_newline':after,'pipe_limit':65536,'payload_bound':60000,'output_bound':stress['output_bound'],'diagnostics_and_captures_preserved':True},
 'python_AST':asts,'limits':['Source fast-navigation race remains unresolved; waiting for native completion is a harness operating condition, not application repair.',
   'Controlled backlog test does not retrospectively prove earlier proxy failure causes.',
   'Runtime/browser/COD/visual outcomes are not yet observed by this review.','Green theme and design reference remain open regardless of capture/rendering success.',
   'Original new-device policy and Timeweb gates remain BLOCKED/HOLD.'],
 'application_executed_by_reviewer':False,'Timeweb':'HOLD_UNCHANGED'}
(O/'PRE-CONTINUATION-003-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
md=f'''# QA74-7 — независимая проверка продолжения003

**PASS для точного закреплённого входа после удалённой сверки.** Проверка {result['checked_at_moscow']} МСК. Приложение, браузер и БД reviewer не запускал.

| Объект | Проверенное значение |
|---|---|
| Полное родное дерево | `{I['candidate_tree_sha256']}` |
| Attachment | {len(bundle.read_bytes())} байт; `{sha(bundle.read_bytes())}` |
| Browser | `{sha(browser.encode())}` |
| Runner | `{result['runner_sha256']}` |
| Inbox | `{I['inbox_sha256']}` |

В ZIP19 entries; относительно002 меняются только manifest, browser и environment. Остальные16 членов идентичны; родной кандидат140файлов, отдельная фикстура, auth, moderator/явная политика, SQL, allowlist/preflight/FIFO и guarded dispatcher неизменны. Builder и конечные файлы сверены; Python AST и embedded snippets валидны.

## Область и условия

Предусмотрено16 шагов: обычные входы как условия единственной незавершённой COD-цепочки, расчёт, оформление при получении, подтверждение/видимость заказа и один номер/статус вП59. Today, Доска и concurrency suites не повторяются. Targeted screenshots повторяют проблемную область после native content/style readiness.

Product barrier только наблюдает завершённый native UI: ссылка в корзину в controls товара, количество1шт и исчезновение toCart. Приложение, callback, session, DOM и API не подменены. Однако ранняя быстрая навигация всё ещё может попадать в прежнюю native race. Успех003 докажет цепочку при дождённом native completion; он не закроет дефект быстрой навигации.

## Замечания, устранённые до запуска

Первоначальная inert заморозка `{findings['initial_attachment']['sha256']}` опубликована в `{findings['initial_inert_commit']}`, но не отправлялась в inbox и не исполнялась. Reviewer заблокировал её из-за exact equality с pre-redirect product URL, несовместимой с native301, уже доказанным001/002.

Теперь фактический конечный URL после goto проверяется по собственному origin, родной product grammar/id, допустимой variant query и отсутствию userinfo/fragment; после add completion сравнивается именно с ним. AST-only тесты приняли оба родных вида URL и отвергли чужой origin/id/credentials/variant.

Второе замечание касалось строкового wait_for_function наП59 с enforced CSP. Observer заменён на read-only page.evaluate с монотонным8с deadline, интервалом до100мс и явной безопасной error category. CSP не изменён и не обходится. AST-only проверки подтвердили успешное завершение через3polls и безопасную обработку synthetic CSP-error без raw message/контакта.

## Транспорт, privacy и квитанции

Queue128 добавлена только двум собственным loopback listeners. Новые назначения, TCP relay, права PHP или внешняя доставка не добавлены. Gateway error details ограничены12 строками с path без query, фиксированным operation, whitelist exception class и безопасным reason label; raw exception/headers/body не выходят. Native502 теперь отражается в error receipt.

Контролируемый backlog тест наLinux показал6из40 против40из40 соединений при намеренно остановленном accept. Это доказательство ёмкости в эксперименте; причина ошибок001/002 по нему задним числом не устанавливается.

Browser frame stress с сохранёнными CSSOM/error diagnostics и captures: **{before} → {after} байт с newline**, ниже65536; payload ограничен60000. Критические разделы и новая диагностическая информация сохранены, усечение транспортных строк явно отмечено. Ранее проверенный native limiter остаётся.

Capture success, native rendering и design/theme acceptance разделены: `approved_green_theme_verified=false`, reference match не заявлен. Прежние001/002 и известная fast-navigation race сохраняются. Оригинальная политика нового устройства и Timeweb остаютсяBLOCKED/HOLD.

Машинная квитанция: `PRE-CONTINUATION-003-REVIEW.json`; история исправлений: `PREEXEC-003-FINDINGS.json`; воспроизведение: `review_continuation_003.py`.
'''
(O/'PRE-CONTINUATION-003-REVIEW.md').write_text(md)
files=sorted(p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in files))
print(json.dumps({'status':result['status'],'attachment_sha256':result['attachment']['sha256'],'browser_sha256':result['browser_sha256'],'steps':len(expected),'frame_bytes':after,'fixed_findings':len(findings['findings'])}))
