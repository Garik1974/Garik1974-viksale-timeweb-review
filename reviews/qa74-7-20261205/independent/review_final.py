"""Independent, read-only reconciliation of QA747 primary receipts and final reports.

Writes only this review directory. Never starts the application, browser or database.
Run once for the verdict, then --final after root regenerates direction8 as PASS.
"""
import hashlib,io,json,re,sys,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=Path(__file__).resolve().parent
FINAL='--final' in sys.argv
def read(p):return json.loads((R/p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def compact(v):return json.dumps(v,ensure_ascii=True,separators=(',',':')).encode()
def pin(p):
 b=(R/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':sha(b)}
def msk(s):return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=3)))
def msklabel(s):return msk(s).strftime('%d.%m.%Y %H:%M:%S МСК') if s else 'не зафиксировано'
def check(ok,label):
 if not ok:raise AssertionError(label)
C=read('candidate/CANDIDATE-PINS.json');S=read('STEP-MATRIX.json');D=read('DIRECTION-MATRIX.json')
K=read('CHECKLIST-QA74-7.json');I=read('SOURCE-AND-INPUT-INDEX.json');T=read('NEXT-STEPS.json')
REPORT=(R/'QA74-7-REPORT.md').read_text();JOURNAL=(R/'BUILD-JOURNAL-ENTRY.md').read_text()
remote=read('independent/CONTINUATION-003-REMOTE-READBACK.json')
pre=read('independent/PRE-CONTINUATION-003-REVIEW.json')
runids={'001':47568510203,'002':47570067021,'003':47571565958}
resultsha={'001':'799066f3711ffa7f2cc671a5beff4eedf328d9162606d663d89d3a20327cff74','002':'6a307cc24ab19fb9368eace22a6424980919b7852f64931857825aa91ebd422e','003':'e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9'}
E={r:read(f'evidence/{r}/QA747-EXECUTOR-RESULT.json') for r in runids}
e=E['003'];b=e['browser'];n=e['native'];steps={s['step']:s for s in b['steps']}
check(remote['workflow']['id']==47571565958 and remote['workflow']['head_sha']==e['workflow_commit']=='c60a20099bef46688df190f5f56f2f4d3a3b6f37','003 workflow/head')
check(remote['workflow']['status']=='completed' and remote['workflow']['conclusion']=='success' and remote['workflow']['run_attempt']==1,'003 workflow result')
check(remote['result_commit']=='9c1135d5dbb6211358ec243a162a8fc953e042ef','003 result commit')
raw=(R/'evidence/003/QA747-EXECUTOR-RESULT.json').read_bytes()
check(sha(raw)==remote['result']['sha256']==resultsha['003'] and len(raw)==remote['result']['bytes']==170296 and gitsha(raw)==remote['result']['git_blob'],'003 exact remote bytes')
inp=read('runs/003/INPUT-RECEIPT.json')
for x in remote['execution_inputs']:
 p='runs/003/'+Path(x['path']).name;v=(R/p).read_bytes();q=inp['input_files'][Path(p).name]
 check(len(v)==x['bytes']==q['bytes'] and gitsha(v)==x['git_blob'] and sha(v)==q['sha256'],p)
v=(R/'runs/003/qa747-shop-browser-candidate-20261205-003.json').read_bytes()
check(len(v)==remote['execution_inbox']['bytes'] and gitsha(v)==remote['execution_inbox']['git_blob'],'003 inbox bytes')
check(sha(v)==remote['execution_inbox']['sha256']==pre['inbox_sha256']==inp['inbox_sha256'],'003 inbox pin')
check(e['attachment_sha256']==pre['attachment']['sha256']==inp['input_files']['qa747-attachment.zip']['sha256']=='3a73dec592dbf19d7112071230dad4113298e901796e6e67958424804c69116a','003 executed frozen input')
check(datetime.fromisoformat(pre['checked_at_utc'])<datetime.fromisoformat(remote['workflow']['created_at'].replace('Z','+00:00')),'independent gate before dispatch')

# Reconstruct the native140 tree from the accepted136 and the explicit five changes.
outer=Path('/workspace/scratch/1f8ebefdf500/branches/board-schema/work/qa65-inputs-v2.zip').read_bytes()
check(sha(outer)=='41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0','QA65 outer source')
with zipfile.ZipFile(io.BytesIO(outer)) as z:inner=z.read('extras/p55-source-136.zip')
check(sha(inner)==C['baseline_inner_sha256'],'QA65 inner source')
with zipfile.ZipFile(io.BytesIO(inner)) as z:native={p:z.read(p) for p in z.namelist()}
check(len(native)==136,'native136')
original_auth={p:sha(v) for p,v in native.items() if p.startswith('lib/auth/') or p in ('index.php','api/v7/admin-login.php','lib/dash/VsAdminGuard.php','lib/dash/VsDashAccess.php')}
for x in C['changes']:
 v=(R/'candidate'/x['path']).read_bytes()
 check(len(v)==x['bytes'] and sha(v)==x['sha256'],'candidate delta '+x['path'])
 check(x['before_sha256']==(sha(native[x['path']]) if x['path'] in native else None),'candidate before '+x['path'])
 native[x['path']]=v
files=[{'path':'public_html/'+p,'bytes':len(v),'sha256':sha(v)} for p,v in sorted(native.items())]
check(files==C['files'] and len(files)==C['file_count']==140,'candidate140 byte inventory')
tree=sha(json.dumps(files,separators=(',',':'),sort_keys=True).encode())
check(tree==C['candidate_tree_sha256']=='8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9','native candidate tree')
check(all(sha(native[p])==h for p,h in original_auth.items()),'native index/auth unchanged')
check(len(C['changes'])==5 and len(C['synthetic_media_fixtures'])==1,'five native changes plus separate fixture')
archives={r:zipfile.ZipFile(R/('submission/qa747-attachment.zip' if r=='001' else f'runs/{r}/qa747-attachment.zip')) for r in runids}
immutable_members=[p for p in archives['001'].namelist() if p.startswith(('candidate/','fixture/')) or p in ('environment/customer-auth-ddl.sql','environment/synthetic-fixture-supplement.sql','environment/mail_receiver.py','environment/mail_preflight.php','environment/native-observer.php')]
for p in immutable_members:check(archives['001'].read(p)==archives['002'].read(p)==archives['003'].read(p),'unchanged candidate/policy/mail member '+p)
for r,z in archives.items():
 manifest=json.loads(z.read('MANIFEST.json'))
 check(len(z.namelist())==19 and set(z.namelist())=={x['path'] for x in manifest['files']}|{'MANIFEST.json'},r+' exact archive members')
 for x in manifest['files']:
  v=z.read(x['path']);check(len(v)==x['bytes'] and sha(v)==x['sha256'],r+' manifest pin '+x['path'])
 z.close()

# All three histories are compared row by row to their own immutable primary.
check(S['main_order_run']=='003' and S['main_order_status']=='PASS' and S['native_today_source_run']=='001' and not S['cross_run_orders_combined'],'main order/history scope')
row_count=0;run_facts=[]
for r in runids:
 v=E[r];bb=v['browser'];nn=v['native'];raw=(R/f'evidence/{r}/QA747-EXECUTOR-RESULT.json').read_bytes()
 check(sha(raw)==resultsha[r],r+' primary pin')
 check(bb['candidate_sha256']==nn['sources']['candidate_tree_sha256']==tree and nn['source_after_run']=={'files':141,'all_exact':True,'compared_to':'QA747_NATIVE_CANDIDATE_PLUS_EXPLICIT_SYNTHETIC_MEDIA'},r+' runtime tree unchanged')
 rr=next(x for x in S['runs'] if x['run']==r);meta=next(x for x in I['runs'] if x['run']==r)
 check(len(rr['rows'])==len(bb['steps']),r+' history length')
 for idx,(s,row) in enumerate(zip(bb['steps'],rr['rows'])):
  check(row['id']==s['step'] and row['status']==s['status'] and row['attempted']==s.get('attempted',True),r+' step status '+str(idx))
  check(row['facts']==s.get('facts',{}),r+' step facts '+str(idx))
  for k in ('observed_quote_http','observed_public_quote_contract','reason','exception_class','minimum_next_step','finished_at_utc'):check(row[k]==s.get(k),r+' step field '+k)
  check(row['finished_at_moscow']==msklabel(s.get('finished_at_utc')) and row['json_pointer']==f'/browser/steps/{idx}',r+' timestamp/pointer')
  check(row['run']==r and row['evidence']==f'evidence/{r}/QA747-EXECUTOR-RESULT.json' and row['primary_url']==meta['primary_url'] and row['execution_commit']==v['workflow_commit'] and row['candidate_tree_sha256']==tree,r+' row source')
  row_count+=1
 check(meta['run_id']==runids[r] and meta['execution_commit']==v['workflow_commit'] and meta['primary_sha256']==sha(raw),r+' source index')
 check(meta['status']==v['status'] and meta['step_counts']==bb['step_counts'] and meta['attachment_sha256']==v['attachment_sha256'],r+' indexed result')
 check(meta['started_at_moscow']==msklabel(v['started_at_utc']) and meta['finished_at_moscow']==msklabel(v['finished_at_utc']),r+' index timezone')
 check(meta['native_environment']==nn['environment'] and meta['chrome_version']==bb['chrome_version'] and meta['playwright_version']==bb['playwright_version'],r+' index environment')
 check(nn['fixture']==n['fixture'],r+' exact synthetic policy/SQL receipt')
 check(nn['native_http']['all_source_pins_match'] and nn['native_http']['unknown_includes']==nn['native_http']['fatal_requests']==0,r+' native include pins')
 check(nn['mail_preflight']['status']=='PASS' and nn['mail_receiver']['accepted_by_purpose']=={'auth_code':1,'login_code':1},r+' native local OTP')
 check(v['wsl_cleanup_ok'] and v['chrome_job_cleanup_ok'] and all(nn['cleanup'].values()),r+' cleanup')
 check(all(v[k]==0 for k in ('timeweb_requests','external_mail_sent','real_payments')) and not v['production_data_used'] and not v['seeded_sessions'],r+' side effects')
 run_facts.append({'run':r,'run_id':runids[r],'status':v['status'],'step_counts':bb['step_counts'],'result_sha256':sha(raw),'execution_commit':v['workflow_commit'],'started_at_moscow':msk(v['started_at_utc']).isoformat(),'finished_at_moscow':msk(v['finished_at_utc']).isoformat()})
check(row_count==45 and S['main_rows']==next(x for x in S['runs'] if x['run']=='003')['rows'],'45 exact historical rows /16 exact main rows')
check(S['same_candidate_all_runs'] and K['same_candidate_all_runs'],'same candidate declaration')
check(b['step_counts']=={'PASS':16,'BLOCKED':0} and list(steps)==pre['expected_steps'],'003 prescribed16 steps')
check(e['status']==b['status']==n['status']=='PASS' and e['browser_exit_code']==e['native_exit_code']==0,'003 actual pass')
check(b['cod_checkout_executed'] and b['same_order_acceptance_executed'] and b['separate_fresh_browser_contexts'],'native COD /separate contexts')
check(not b['previous_today_summary_repeated'] and not b['previous_qa_suites_repeated'] and not b['native_fast_navigation_race_repaired'],'003 restricted continuation')
check(not b['direct_api_test_bypass'] and not b['native_application_javascript_modified'] and not b['seeded_sessions'],'no UI/auth bypass')
expected_order={'id':1,'number':'VS-261205-19058','status':'new','pay':'on_receipt','p55_visible':True}
check(b['order']==expected_order,'003 order')
check(n['database_postconditions']['orders']==[{k:v for k,v in expected_order.items() if k!='p55_visible'}] and n['database_postconditions']['counts']=={'orders':1,'items':1,'checkouts':1,'reserved_units':1},'same SQL order and1/1/1/1')
for s in ('P55_NATIVE_CHECKOUT_CONFIRMATION','P55_NATIVE_ORDER_VISIBLE','P55_P59_SAME_ORDER_NUMBER_AND_STATUS'):check(steps[s]['facts']['number']==expected_order['number'],s+' same number')
check(steps['P55_P59_SAME_ORDER_NUMBER_AND_STATUS']['facts']['p55_status']==steps['P55_P59_SAME_ORDER_NUMBER_AND_STATUS']['facts']['p59_status']=='new','native matching new status')
check(steps['P55_NATIVE_COD_CHECKOUT']['facts']['native_ui_submit'] and not steps['P55_NATIVE_COD_CHECKOUT']['facts']['online_payment_needed'],'ordinary COD submit')
quote=steps['P55_NATIVE_CART_AND_QUOTE']['observed_public_quote_contract']
check(quote=={'groups':1,'selected_synthetic_pid':32055,'selected_quantity':1,'totals':{'n':1,'items_full':1599,'disc':0,'promo':0,'delivery':0,'total':1599},'quote_id_shape_valid':True,'private_service_fields_absent':True,'cod_available':True,'stage':2},'003 numeric quote')
check(steps['P55_NATIVE_PRODUCT_ADD_TO_CART']['facts']['native_product_feedback_ready'] and steps['P55_NATIVE_PRODUCT_ADD_TO_CART']['facts']['canonical_product_route']=='/market/p/qa32-32055/','observed product completion/canonical route')
check(b['browser_script_error_counts']=={'customer':0,'staff':0} and b['script_error_diagnostics']==[] and b['console_error_categories']==[],'003 JS observed errors0')
check(n['gateway']['errors']==[] and n['gateway']['error_diagnostics']==[] and n['gateway']['requests']==175 and n['gateway']['listener_queue_size']==128,'003 gateway observations')
check(n['native_http']['requests']==len(n['native_http']['traces'])==41 and not n['native_http']['traces_truncated'],'003 native41 retained')
check(len(n['gateway']['rows'])==100 and n['gateway']['rows_truncated'] and not b['http_observations_truncated'] and not b['readiness_lifecycle_truncated'],'003 explicit evidence limits')
http404=[x for x in b['http_observations'] if x['http']==404]
check({x['path'] for x in http404}=={'/assets/auth-original/original-shell.css','/assets/auth-original/theme-button.js','/api/v7/shop/summary'} and len(http404)==3,'all three actual404 retained')
check(not any(x.get('failure_category')=='net::ERR_PROXY_CONNECTION_FAILED' for x in b['readiness_lifecycle']),'003 no observed proxy connection failures')
check(b['closed_browser_transport']['forwarded_nonloopback']==0 and not b['closed_browser_transport']['os_kernel_browser_egress_filter_claimed'],'fixed-loopback transport with no global firewall claim')
check(n['fixture']['staff_role']=='moderator' and n['fixture']['staff_active_pass'] and not n['fixture']['additional_owner_device_challenge'] and not n['fixture']['setup_mode'],'explicit QA746002 policy scope')
check(n['mail_preflight']['sapi']=='cgi-fcgi' and all(n['mail_preflight']['disabled_functions'].values()),'web CGI closed capability preflight')
check(n['mail_receiver']['transport']=='LOCAL_FIFO_RECEIVER' and not any(n['mail_receiver'][k] for k in ('tcp_listener','relay','forwarding','queue_or_spool','persistent_message_storage','raw_mail_or_otp_exported')),'FIFO no outward mail')
check(len(compact(b))<60000 and len(compact(n))<60000 and len(compact({'event':'BROWSER_STOPPED','report':b}))+1<65536 and len(compact({'event':'STOPPED','report':n}))+1<65536,'actual evidence frames within bounds')

# Verify images against raw SHA256 and independently fetched immutable Git blobs.
image_checks=[];remote_art={Path(x['path']).name:x for x in remote['artifacts']}
for x in e['screenshots']:
 v=(R/'evidence/003'/x['path']).read_bytes();rr=remote_art[x['path']]
 check(sha(v)==x['sha256'] and len(v)==x['bytes']==rr['bytes'] and gitsha(v)==rr['git_blob'],'PNG '+x['path'])
 image_checks.append({'path':'evidence/003/'+x['path'],'bytes':len(v),'sha256':sha(v),'git_blob':gitsha(v),'visually_inspected':True})
check(len(image_checks)==4,'four exact screenshots')
for x in b['visual_checks']:
 check(x['status']==x['capture_status']==x['rendering_status']=='PASS' and not x['dom_or_theme_modified'] and not x['approved_green_theme_verified'] and not x['design_reference_match_claimed'],'visual scope '+x['actor'])
 for c in x['captures']:
  check(c['contact_inputs_footer_and_address_text_masked'] and c['metrics']['document_overflow_px']==0,'capture projection')
  if x['actor']=='P59':check(c['native_readiness']['ready_stylesheet_count']==c['native_readiness']['expected_stylesheet_count']==18 and c['native_readiness']['bounded_wait_satisfied'],'P59 CSSOM18')

# Privacy validation covers projected evidence, not source contracts/code artifacts.
forbidden={'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies','session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body','stack','message'}
def privacy(v):
 if isinstance(v,dict):
  for k,x in v.items():check(k not in forbidden,'forbidden field '+k);privacy(x)
 elif isinstance(v,list):
  for x in v:privacy(x)
 elif isinstance(v,str):check(not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',v),'address absent from projection')
privacy(b);privacy(n)

# The author of device/hosting is not its independent reviewer.
cross=read('independent/DEVICE-HOSTING-CROSS-REVIEW.json')
check(cross['status']=='PASS' and cross['reviewer']=='/root/panel' and not cross['author_of_reviewed_device_or_hosting_files'] and cross['own_panel_appearance_excluded'],'direction5/7 independent reviewer')
for x in cross['reviewed_files']:check(pin(x['path'])==x,'cross-review file pin '+x['path'])
check(len(read('hosting/REQUIRED-TIMEWEB-RECEIPTS.json')['receipts'])==6,'six deduplicated Timeweb receipts')
check([x['status'] for x in D['rows'][:7]]==['PASS','PASS','PASS','BLOCKED','BLOCKED','PASS','PASS'],'direction1-7 scope')
check(D['rows']==K['eight_directions'] and [x['id'] for x in D['rows']]==list(range(1,9)),'all8 directions/checklist agree')
check(D['rows'][7]['status'] in ('PASS','BLOCKED'),'direction8 report state')
if FINAL:check(D['rows'][7]['status']=='PASS','final direction8 promotion')
check(K['linked_order']=='PASS' and K['linked_order_run']=='003' and K['full_candidate_admission']==K['default_device_policy']==K['visual_acceptance']=='BLOCKED','scoped PASS/full admission BLOCKED')
check(K['native_fast_navigation_race']=='BLOCKED_OPEN' and K['Timeweb']=='HOLD' and K['target_gates_closed']==0 and K['target_gates_required']==6,'open race/hosting')
expected_next={'P55_FAST_NAVIGATION_RACE','P55_ACCOUNT_SUMMARY_ROUTE','P55_P59_ACCEPTED_APPEARANCE','P59_ORIGINAL_DEVICE_POLICY','P59_FULL_SUMMARY_SOURCES','TIMEWEB_SIX_RECEIPTS'}
check({x['id'] for x in T['rows']}==expected_next and all(x['status']=='BLOCKED' for x in T['rows']) and T['full_prior_suites_to_repeat']==[],'minimum future scope')
for fragment in ('Сквозной заказ: PASS (прогон 003)','Полный допуск кандидата: BLOCKED','06.12.2026 00:31:01 МСК','06.12.2026 00:34:40 МСК','VS-261205-19058','GET /api/v7/shop/summary','Гонка быстрой навигации остаётся открытой','Загружаем…','около112px','10','sec_dev_code=0','cgi-fcgi','HOLD'):
 check(fragment in REPORT,'report required statement '+fragment)
check('VS-261205-19058' in JOURNAL and '003' in JOURNAL and 'BLOCKED' in JOURNAL and 'HOLD' in JOURNAL,'journal scoped conclusion')
jr=read('JOURNAL-APPEND-RECEIPT.json');before=(R/'publication/JOURNAL-BEFORE.md').read_bytes();entry=(R/'BUILD-JOURNAL-ENTRY.md').read_bytes();combined=(R/'publication/BUILD-JOURNAL-QA72.md').read_bytes()
check(combined==before+entry and len(before)==jr['prefix_bytes'] and sha(before)==jr['prefix_sha256'] and len(entry)==jr['appended_bytes'] and sha(entry)==jr['appended_sha256'] and len(combined)==jr['combined_bytes'] and sha(combined)==jr['combined_sha256'],'journal exact append')
check(jr['prefix_preserved_byte_exact'] and not jr['duplicate_stage_entry'],'journal preserves prior evidence')

when=datetime.now(timezone.utc)
reviewed_paths=['QA74-7-REPORT.md','DIRECTION-MATRIX.json','STEP-MATRIX.json','CHECKLIST-QA74-7.json','SOURCE-AND-INPUT-INDEX.json','NEXT-STEPS.json','BUILD-JOURNAL-ENTRY.md','JOURNAL-APPEND-RECEIPT.json','publication/BUILD-JOURNAL-QA72.md','candidate/CANDIDATE-PINS.json','runs/003/INPUT-RECEIPT.json','runs/003/EXECUTION-PUBLICATION.json','appearance/RUNTIME-RESOURCES.json','appearance/RUNTIME-003-DIAGNOSIS.json','e2e/RESULT-003.json','readiness/RESULT-003.json','quote/SUMMARY-ROUTE-GAP.json','independent/DEVICE-HOSTING-CROSS-REVIEW.json','independent/CONTINUATION-003-REMOTE-READBACK.json']
reviewed_paths += ['quote/REPORT.md','quote/QUOTE-CONTRACT.json','quote/SOURCE-PINS.json','panel/REPORT.md','panel/SOURCE-PINS.json','panel/COMPATIBILITY.json','panel/RUNTIME-RESULTS.json','appearance/REPORT.md','appearance/RESOURCE-MATRIX.json','appearance/MISSING-INPUTS.json','appearance/SOURCE-PINS.json','appearance/FIXTURE-PINS.json','readiness/REPORT.md','readiness/continuation003/REPORT.md','e2e/REPORT.md','e2e/ACCEPTANCE-CONTRACT.json','independent/SOURCE-READBACK.json','independent/BYTECHECKS.json','independent/PRE-EXECUTION-REVIEW.json','independent/PRE-DIAGNOSTIC-002-REVIEW.json','independent/PRE-CONTINUATION-003-REVIEW.json','independent/PREEXEC-003-FINDINGS.json','independent/PRIMARY-001-REVIEW.json','independent/DIAGNOSTIC-002-RESULT-REVIEW.json']
checks=[
 {'id':'IMMUTABLE_PRIMARY_AND_EXECUTION_003','status':'PASS','finding':'Exact remote result and inbox bytes, workflow completed/success head and attempt, plus execution input blobs verified independently.'},
 {'id':'CANDIDATE_SOURCES_AND_ONE_ENVIRONMENT','status':'PASS','finding':'140 native files reconstructed from accepted136 plus5 declared changes; all runs same tree plus1 explicit media fixture. Native auth/index and all policy/SQL/FIFO bytes unchanged between runs. Runtime141/141 exact after each run.'},
 {'id':'NATIVE_COD_SAME_ORDER_003','status':'PASS','finding':'16/16 prescribed native steps; separate clean sessions, quote1599, native COD submit and confirmation; VS-261205-19058/new/on_receipt matches P55,P59 and one fresh SQL database; counts1/1/1/1.'},
 {'id':'HISTORICAL_ROWS_AND_SCOPES','status':'PASS','finding':'45 historical rows and16 main rows compared to exact primary pointers/facts/times. 00112/5,00211/1,00316/0 remain distinct. Today evidence stays001; no cross-run order synthesis.'},
 {'id':'ARTIFACT_PRIVACY_MAIL_AND_CLEANUP','status':'PASS','finding':'Actual browser/native frames below60000; projection contains no forbidden secret/body/message fields or addresses. Exact closed web-CGI/FIFO preflight, one customer/staff native OTP each, no external forwarding or Timeweb/payments; owned cleanup confirmed.'},
 {'id':'FOUR_PNG_AND_VISUAL_LIMITS','status':'PASS','finding':'All four PNG match raw SHA256 and remote Git blob metadata and were visually inspected. Native purple CSS applied; P59 desktop still loading at capture and mobile sidebar overlaps content. These limits are preserved; visual acceptance remainsBLOCKED.'},
 {'id':'SOURCE_INFERENCES_NOT_PROMOTED','status':'PASS','finding':'Fast-navigation race remains open; observed native completion is a run condition, not an app fix. TLS/backlog tests do not retrospectively prove earlier failures. Three404s including account summary retained.'},
 {'id':'DEFAULT_DEVICE_AND_HOSTING_CROSS_REVIEW','status':'PASS','finding':'Different reviewer panel cross-checked device/hosting. Exact reviewed hashes still match. Draft device migration/preflight not executed; native default policy remainsBLOCKED. Six target gates remain open,0closed,TimewebHOLD.'},
 {'id':'REPORT_CHECKLIST_JOURNAL','status':'PASS','finding':'Directions/checklist/next steps agree with raw scoped facts. Real Moscow date is06.12.2026. Existing journal prefix preserved byte-for-byte; only the declared entry appended.'}
]
result={'schema':'viksale.qa747.independent-final-review/v1','status':'PASS','status_scope':'Accuracy, provenance, same-candidate correspondence and bounded claims of the reviewed QA747 evidence/report; not full candidate admission.','reviewer':'/root/device','checked_at_utc':when.isoformat(),'checked_at_moscow':when.astimezone(timezone(timedelta(hours=3))).isoformat(),'final_root_document_hashes':FINAL,'root_direction8_status_at_review':D['rows'][7]['status'],'root_regeneration_required':not FINAL,'candidate_tree_sha256':tree,'candidate_commit':'d73ce56fdaad3289db40def536579aef23e077d8','main_order_run':'003','main_order_status':'PASS','full_candidate_admission':'BLOCKED','Timeweb':'HOLD_UNCHANGED','run_history':run_facts,'main_execution_commit':e['workflow_commit'],'main_result_commit':remote['result_commit'],'main_attachment_sha256':e['attachment_sha256'],'step_matrix_historical_rows_verified':row_count,'main_rows_verified':16,'checks':checks,'blocking_review_findings':[],'functional_open_items':sorted(expected_next),'measured_order':expected_order,'measured_quote':quote,'database_postconditions':n['database_postconditions'],'actual_http404':http404,'visual_evidence':image_checks,'independence':{'candidate_runtime_browser_authors':'quote/panel/root; not this reviewer','device_and_hosting_author':'this reviewer','device_and_hosting_independent_reviewer':'/root/panel','cross_review':'independent/DEVICE-HOSTING-CROSS-REVIEW.json','cross_review_file_sha256':sha((R/'independent/DEVICE-HOSTING-CROSS-REVIEW.json').read_bytes())},'observation_limits':{'browser_payload_bytes':len(compact(b)),'native_payload_bytes':len(compact(n)),'browser_http_rows':len(b['http_observations']),'browser_http_truncated':b['http_observations_truncated'],'gateway_rows':len(n['gateway']['rows']),'gateway_requests':n['gateway']['requests'],'gateway_rows_truncated':n['gateway']['rows_truncated'],'native_trace_rows':len(n['native_http']['traces']),'native_traces_truncated':n['native_http']['traces_truncated'],'global_kernel_firewall_claimed':False,'approved_green_theme_verified':False,'default_device_policy_tested':False,'fast_navigation_race_fixed':False},'historical_preexecution_findings_preserved':['Evidence-frame bound corrected before001 dispatch, pure stress proof in PRE-EXECUTION-REVIEW.json.','003 canonical URL defect and CSP observer defect corrected before inbox; inert128201B source never executed.'],'reviewed_files':[pin(p) for p in reviewed_paths],'publication_scope':'This review binds the listed local document bytes and independently read published source/input/result commits. Final report publication commit/readback is performed by root and is not preclaimed.','reviewer_actions':{'application_browser_or_database_execution':0,'timeweb_requests':0,'mail':0,'payments':0,'candidate_or_root_report_edits':0,'only_independent_review_files_written':True}}
(O/'FINAL-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
table='\n'.join('| '+x['id']+' | '+x['status']+' | '+x['finding']+' |' for x in checks)
md=f'''# QA74-7 — итоговая независимая сверка

**Достоверность первичек, источников, матриц и отчёта: PASS. Сквозной заказ003: PASS. Полный допуск кандидата: BLOCKED; Timeweb: HOLD.**

Проверка выполнена `{result['checked_at_moscow']}` МСК. Reviewer `/root/device` не писал кандидат, browser или runtime. Его собственные направления5/7 отдельно проверил `/root/panel`; совпадение всех перечисленных в cross-review файлов перепроверено. Новых запусков приложения, БД или браузера эта сверка не выполняла.

## Закрепление

- Кандидат commit `d73ce56fdaad3289db40def536579aef23e077d8`, дерево `{tree}`:140 native файлов и1 отдельная synthetic WebP.
- Основной запуск [47571565958](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47571565958), execution `{e['workflow_commit']}`, result commit `{remote['result_commit']}`. GitHub independently reports completed/success,attempt1.
- [Первичка003](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/{remote['result_commit']}/{remote['result']['path']}):170296байт,SHA-256 `{resultsha['003']}`. Содержимое GitHub и локальное совпало. Inbox и два новых input blob также проверены на execution commit.
- Фактическое время003 **06.12.2026 00:31:01–00:34:40 МСК**. Дата05.12 в task/order identifier не подменяет дату наблюдения.

## Что подтверждено

| Проверка | Итог | Область |
|---|---|---|
{table}

Заказ **VS-261205-19058**,status **new**,payment **on_receipt** подтверждён вП55,П59 иSQL одной свежей БД. Backend quote:32055×1,items_full1599,discount/promo/delivery0,total1599,stage2,CODavailable. SQL counts:orders1,items1,checkouts1,reserved_units1. Все16 необходимых шагов выполнены через native UI; реальная оплата не запускалась.

001 и002 не переписаны успехом003:001 остаётся12PASS/5BLOCKED с остановкойUI послеquote200;002 остаётся11PASS/1BLOCKED с числовымquote,TypeError и5CSS proxy failures. Всего45 исторических строк и16 основных строк проверены по JSON pointers, фактам и времени. СводкаToday привязана к001; её неполные native метрики не объявлены полными.

## Непогашенные ограничения

1. Быстрая навигацияП55 после добавления товара остаётся открытой native гонкой. 003 ждёт наблюдаемого завершенияUI; исходныйJS не исправлялся.
2. `GET /api/v7/shop/summary` в003 дал404. Сохранены и два известных404 authCSS/JS.16PASS выбранной цепочки не означает успех всех запросов.
3. Снимки003 показывают применение native сиреневого оформления. П59desktop ещё содержит«Загружаем…»; последующая проверка карточки заказа выполнена после capture. MobileП59 имеет перекрывающую часть содержимого полосуsidebar около112px. Overflow0/CSSOM18/18 не закрывают визуальную приёмку; согласованная зелёная тема и эталон отсутствуют.
4. П59PASS ограничен прежней явной policy sec_dev_code=0,setup_mode=0,moderator,activepass,пароль+собственныйOTP. Исходная owner-device policy и её executable migration не подтверждены. Отдельный synthetic draft не внедрялся.
5. Шесть условийTimeweb остаютсяBLOCKED,закрыто0из6. Список квитанций подготовлен; новых target запросов или писем не было.

## Пределы доказательств и финальная публикация

Raw browser HTTP175 строк без усечения; native traces41/41;gateway100из175 с явным флагом. Payloadbrowser{len(compact(b))}B,native{len(compact(n))}B,оба помещаются в60k bound/65536frame. В003JS/gateway errors0,141pins точны,очистка подтверждена. Глобальный kernel firewall не заявлен.

ЧетыреPNG прочитаны визуально и сверены поSHA-256 с первичкой иGit blob с независимой immutable directory квитанцией. Файлы не копировались вreview повторно. Новые поля прошли проверку на отсутствие запрещённых credential/session/body/message полей иemail.

Окончательные корневые hashes: **{'зафиксированы после регенерации направления8' if FINAL else 'ожидают однократной регенерации направления8 из текущего PASS'}**. В [FINAL-REVIEW.json](FINAL-REVIEW.json) перечислены точные проверенные байты. Self-reference и будущий publication commit не включены в собственный hash-набор: root отдельно публикует и проверяет итоговый commit. Старый journal prefix сохранён byte-for-byte.
'''
(O/'FINAL-REVIEW.md').write_text(md)
owned=sorted(p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in owned))
print(json.dumps({'status':result['status'],'full_candidate_admission':'BLOCKED','final_root_document_hashes':FINAL,'historical_rows':row_count,'main_rows':16,'reviewed_files':len(reviewed_paths),'browser_payload_bytes':len(compact(b)),'native_payload_bytes':len(compact(n)),'final_review_sha256':sha((O/'FINAL-REVIEW.json').read_bytes())}))
