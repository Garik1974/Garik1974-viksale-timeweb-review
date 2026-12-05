"""Read-only evidence consistency audit; this does not execute any test scenario."""
import hashlib,json,re
from datetime import datetime,timezone,timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'evidence/001/QA746-EXECUTOR-RESULT.json';raw=path.read_bytes();x=json.loads(raw);b=x['browser'];n=x['native'];p=n['mail_preflight'];rows={r['step']:r for r in b['steps']}
checks=[]
def add(name,condition,**facts):checks.append({'check':name,'status':'PASS' if condition else 'BLOCKED','facts':facts})
def stamp(s):return datetime.fromisoformat(s)
def http(actor,method,path,status,action=None):
 return any(r['actor']==actor and r['method']==method and r['path']==path and r['http']==status and (action is None or r['action']==action) for r in b['http_observations'])
add('Primary artifact exact hash',hashlib.sha256(raw).hexdigest()=='a9343f9fc5538cd16f7c6471c58403982aebe52ad4699881226528b665876fb1'
    and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='f417119cf5cf25f415091bd8f0599550fd9ed6c2')
add('Run uses pinned checkout and attachment',x['workflow_commit']=='f7fdc87c2b3e551173509362a5ea9ea860c6ba3c' and x['attachment_sha256']=='ac318d78bf0cdafb3f2923a2c9c54512cbc2a19e27cd8680c45914a9c21163a8')
add('Source before/after unchanged',n['sources']['full_source_files']==136 and n['sources']['accepted_native_overlap']==46 and n['source_after_run']=={'files':136,'all_exact':True} and n['native_http']['all_source_pins_match'] and n['native_http']['unknown_includes']==0)
add('Measured PHP web and CLI match',p['php']==n['environment']['php_cli']['version']=='8.3.6' and p['sapi']=='cgi-fcgi' and n['environment']['php_cli']['sapi']=='cli' and all(p['modules'].values()) and all(n['environment']['php_cli']['extensions'].values()),php=p['php'],web_sapi=p['sapi'],mysql=n['environment']['mysql'],chrome=b['chrome_version'],playwright=b['playwright_version'])
add('Preflight precedes both send actions',stamp(p['observed_at_utc'])<stamp(b['started_at_utc']) and all(stamp(p['observed_at_utc'])<stamp(rows[k]['started_at_utc']) for k in ('CUSTOMER_NATIVE_CODE_SEND','STAFF_NATIVE_PASSWORD_AND_CODE_SEND')))
add('Both purpose local-only controls measured',p['status']=='PASS' and all(all(v.values()) for v in p['purposes'].values()) and all(p['disabled_functions'].values()) and all(p[k] for k in ('allow_url_fopen_disabled','allow_url_include_disabled','sendmail_path_disabled','adapter_selected','local_fifo_pair_type_owner_mode')))
add('Denied recipients did not reach receiver',p['receiver']['accepted_by_purpose']=={'auth_code':0,'login_code':0} and p['outbound_transport_calls']==0 and sum(e['event']=='MAIL_DENIED' and e.get('before_transport') is True for e in n['mail_events'])==2)
add('Receiver remains closed and RAM-only',n['mail_receiver']['transport']=='LOCAL_FIFO_RECEIVER' and all(n['mail_receiver'][k] is False for k in ('tcp_listener','relay','forwarding','queue_or_spool','persistent_message_storage','raw_mail_or_otp_exported')) and n['mail_receiver']['otp_storage']=='RAM_ONLY' and n['mail_receiver']['protocol_errors']==0)
add('Two real fresh browser contexts without session seed',b['separate_fresh_browser_contexts'] and not b['seeded_sessions'] and not n['fixture']['seeded_sessions'] and n['fixture']['initial_session_files']==0)
add('Customer native browser login supported by HTTP and session',b['customer_native_login']=='PASS' and http('customer','POST','/api/v7/auth/enter/send',200) and http('customer','POST','/api/v7/auth/enter/check',200) and http('customer','GET','/market/',200) and http('customer','GET','/api/v7/shop/me',200) and rows['CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION']['facts']['native_authenticated_session'] and any(t['path']=='/api/v7/shop/me' and t['customer_authenticated'] for t in n['native_http']['traces']))
add('Customer actual local native delivery',n['mail_receiver']['accepted_by_purpose']['auth_code']==1 and x['native_otp_bridge_purposes']==['customer'] and any(e['event']=='MAIL_RESULT' and e['purpose']=='auth_code' and e['accepted'] and e['source_caller_pin_match'] and 'vseMailSend' in e['native_callers'] for e in n['mail_events']))
add('Native add-to-cart succeeded',rows['P55_NATIVE_PRODUCT_ADD_TO_CART']['status']=='PASS' and http('customer','POST','/api/v7/shop/cart-set',200))
add('Quote blocker is observed not inferred-only',rows['P55_NATIVE_CART_AND_QUOTE']['status']=='BLOCKED' and rows['P55_NATIVE_CART_AND_QUOTE']['observed_quote_http']==404 and rows['P55_NATIVE_CART_AND_QUOTE']['safe_native_error']=='INDEX_ROUTE_NOT_FOUND' and http('customer','POST','/api/v7/shop/quote',404))
add('No fabricated linked order or reserve',b['order'] is None and n['database_postconditions']['orders']==[] and all(v==0 for v in n['database_postconditions']['counts'].values()) and rows['P55_P59_SAME_ORDER_NUMBER_AND_STATUS']['status']=='BLOCKED')
add('Staff independent form attempted after customer blocker',rows['STAFF_NATIVE_LOGIN_FORM']['status']=='PASS' and stamp(rows['STAFF_NATIVE_LOGIN_FORM']['started_at_utc'])>=stamp(rows['P55_NATIVE_CART_AND_QUOTE']['finished_at_utc']))
add('Staff 500 is not credited as OTP login',b['staff_native_login']=='BLOCKED' and http('staff','POST','/admin2/api/login',500,'password') and n['mail_receiver']['accepted_by_purpose']['login_code']==0 and rows['STAFF_NATIVE_CODE_CHECK_AND_SESSION']['status']=='BLOCKED' and rows['STAFF_NATIVE_CODE_CHECK_AND_SESSION']['attempted'] is False)
add('All 16 step statuses and totals consistent',len(rows)==len(b['steps'])==16 and b['step_counts']=={'PASS':8,'BLOCKED':8} and sum(r['status']=='PASS' for r in rows.values())==8 and sum(r['status']=='BLOCKED' for r in rows.values())==8)
add('Native dispatch unchanged and no API bypass',not b['native_dispatch_modified'] and not b['direct_api_test_bypass'] and n['gateway']['native_index_unchanged'] and not n['gateway']['missing_api_routes_added'] and not n['gateway']['direct_handler_fallbacks_added'])
add('Browser transport scope bounded, no firewall overclaim',b['closed_browser_transport']['forwarded_nonloopback']==0 and b['closed_browser_transport']['synthetic_origin_only'] and b['closed_browser_transport']['os_kernel_browser_egress_filter_claimed'] is False,denied_connects=b['closed_browser_transport']['denied_connects'])
add('Cleanup is confirmed',x['wsl_cleanup_ok'] and x['chrome_job_cleanup_ok'] and all(n['cleanup'].values()))
add('External/old-suite/target boundaries preserved',x['timeweb_requests']==x['external_mail_sent']==x['real_payments']==0 and not x['board_or_concurrency_suite_repeated'] and not x['provider_questions_sent'] and x['timeweb_admission']=='HOLD')
forbidden={'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies','session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body'}
violations=[]
def walk(v,path='$'):
 if isinstance(v,dict):
  for k,val in v.items():
   if k in forbidden:violations.append(path+'.'+k)
   walk(val,path+'.'+k)
 elif isinstance(v,list):
  for i,val in enumerate(v):walk(val,path+'[]')
 elif isinstance(v,str) and (re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',v) or re.fullmatch(r'\d{6}',v) or 'BEGIN PRIVATE KEY' in v):violations.append(path)
walk(x);add('No OTP/password/session/address payload in artifact',not violations)
now=datetime.now(timezone.utc);out={'schema':'viksale.qa746.independent-runtime-audit/v1','run':47564008320,'attempt':'001','status':'PASS' if all(c['status']=='PASS' for c in checks) else 'BLOCKED','scope':'EVIDENCE_CONSISTENCY_AUDIT_APPLICATION_RESULT_REMAINS_PARTIAL_BLOCKED','reviewer':'qa746_independent','reviewed_at_utc':now.isoformat(),'reviewed_at_msk':now.astimezone(timezone(timedelta(hours=3))).isoformat(),'primary':'evidence/001/QA746-EXECUTOR-RESULT.json','checks':checks,'counts':{'PASS':sum(c['status']=='PASS' for c in checks),'BLOCKED':sum(c['status']=='BLOCKED' for c in checks)},'application':{'customer_login':'PASS','staff_login':'BLOCKED','linked_order':'BLOCKED','browser_steps':{'PASS':8,'BLOCKED':8}},'interpretation_limits':['No exact runtime SQLSTATE for staff 500; source inference must be labelled','No complete visual/media acceptance: five distinct resources return404; one customer script error','No target Timeweb acceptance'],'must_fix':[]}
(ROOT/'independent/RUNTIME-AUDIT-001.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':out['status'],'counts':out['counts'],'blocked':[c['check'] for c in checks if c['status']!='PASS']}))
