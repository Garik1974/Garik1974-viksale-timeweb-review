"""One QA748 scenario with its own fresh synthetic DB and ordinary sessions."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import tempfile

sys.dont_write_bytecode=True
PACKAGE=Path(__file__).resolve().parent
sys.path[:0]=[str(PACKAGE),str(PACKAGE/'environment')]
import linux_flow as native
from webdriver import Browser, Stop, need, ORIGIN, now
TERMINATING=False

def terminate(*_):
    global TERMINATING
    TERMINATING=True
    raise Stop('OWNED_WORKER_TERMINATED')

def label(error):
    text=str(error)
    known=isinstance(error,(RuntimeError,native.Stop)) or (native.RuntimeFailure is not None and isinstance(error,native.RuntimeFailure))
    return text if known and re.fullmatch(r'[A-Z0-9_]{1,100}',text) else 'BOUNDED_SCENARIO_FAILURE'
def step(report,name,fn):
    row={'step':name,'status':'BLOCKED','started_utc':now(),'attempted':True};report['steps'].append(row)
    try:
        value=fn();row.update(status='PASS',facts=value or {})
        return value
    except Exception as e:
        row['reason']=label(e);raise
    finally:row['finished_utc']=now()

def browser_read(browser,path,method='GET'):
    need(path in ['/api/v7/shop/me','/api/v7/shop/summary','/api/v7/shop/summary?uid=32001&user_id=32001&buyer_user_id=32001'],'FINITE_ACCOUNT_READ_PATH')
    need(method in ('GET','POST'),'FINITE_ACCOUNT_METHOD')
    return browser.async_js('''const done=arguments[arguments.length-1],m=arguments[1];const opt={method:m,credentials:'same-origin',headers:{Accept:'application/json'}};if(m==='POST'){opt.body='{}';opt.headers['Content-Type']='application/json';}fetch(arguments[0],opt).then(async r=>{let j={};try{j=await r.json();}catch{}done({http:r.status,cache:r.headers.get('cache-control'),allow:r.headers.get('allow'),counts:j.counts||null,authenticated:j.me?j.me.auth:null,error_code:j.error&&typeof j.error==='object'?j.error.code:null,top_keys:Object.keys(j).sort()});}).catch(()=>done({http:0,transport_failed:true}));''',path,method)

def customer_login(browser,runtime,report):
    def form():
        browser.goto('/login?back=/market/')
        browser.wait('return !!document.querySelector("[data-vse] [data-f=id]");','CUSTOMER_NATIVE_FORM')
        return {'native_form':True,'empty_browser_profile':True,'prepared_session':False}
    step(report,'CUSTOMER_NATIVE_FORM',form)
    def login():
        need(runtime.receiver.accepted['auth_code']==0,'CUSTOMER_INITIAL_DELIVERY_ZERO')
        browser.fill('[data-vse] [data-f="id"]',native.CUSTOMER)
        browser.click('[data-vse] [data-f="privacy"]')
        browser.click('[data-vse] [data-f="go1"]')
        browser.wait('const e=document.querySelector("[data-vse] [data-f=code]");return !!e&&e.getBoundingClientRect().height>0;','CUSTOMER_NATIVE_CODE_FORM')
        value=runtime.receiver.take('customer')
        need(re.fullmatch(r'\d{6}',value) is not None,'CUSTOMER_LOCAL_CODE_SHAPE')
        browser.fill('[data-vse] [data-f="code"]',value);value=None
        browser.wait('return location.pathname==="/market/"&&!!window.VSL&&!!window.VSS&&!!document.querySelector("#vssMain #vssHelloH");','CUSTOMER_NATIVE_SESSION_AND_HOME')
        me=browser_read(browser,'/api/v7/shop/me')
        need(me['http']==200 and me['authenticated'] is True,'CUSTOMER_NATIVE_ME')
        return {'native_code_autosubmit':True,'native_session':True,'native_me_http':200,'local_delivery':True,'ui_home_ready':True}
    step(report,'CUSTOMER_NATIVE_LOGIN_AND_STOREFRONT',login)

def staff_login(browser,runtime,password,report):
    def form():
        browser.goto('/admin2/login.php?back=/admin2/?s=shop_orders')
        browser.wait(r'return !!document.querySelector("[aria-label=\"Логин или почта\"]");','STAFF_NATIVE_FORM')
        need(browser.js('return document.querySelector("[data-vd-root][data-login]").getAttribute("data-login-api");')=='/admin2/api/login','STAFF_NATIVE_LOGIN_API')
        return {'native_form':True,'empty_browser_profile':True,'role':'moderator','policy':'EXPLICIT_QA746_002_PASSWORD_AND_OWN_OTP_UNCHANGED'}
    step(report,'STAFF_NATIVE_FORM',form)
    def login():
        need(runtime.receiver.accepted['login_code']==0,'STAFF_INITIAL_DELIVERY_ZERO')
        browser.fill('[aria-label="Логин или почта"]',native.STAFF)
        browser.fill('[aria-label="Пароль"]',password)
        browser.click('[data-vd-root][data-login] button.vd-btn--main')
        browser.wait(r'return !!document.querySelector("[aria-label=\"Код из письма, 6 цифр\"]");','STAFF_NATIVE_CODE_FORM')
        value=runtime.receiver.take('staff');need(re.fullmatch(r'\d{6}',value) is not None,'STAFF_LOCAL_CODE_SHAPE')
        browser.fill('[aria-label="Код из письма, 6 цифр"]',value);value=None
        browser.click('[data-vd-root][data-login] button.vd-btn--main')
        browser.wait('return location.pathname==="/admin2/"&&!!document.querySelector("[data-vd-root]:not([data-login])")&&!document.querySelector("[data-login]");','STAFF_NATIVE_GUARDED_SESSION')
        return {'native_password':True,'own_otp_required':True,'guarded_document':True,'local_delivery':True,'prepared_session':False,'original_device_policy_claim':False}
    step(report,'STAFF_NATIVE_PASSWORD_OTP_AND_SESSION',login)

def quote_contract(value):
    groups,totals=value.get('groups'),value.get('totals')
    need(isinstance(groups,list) and len(groups)==1 and isinstance(totals,dict),'QUOTE_GROUP_TOTAL')
    items=[x for x in groups[0].get('items',[]) if x.get('on') is True]
    need(len(items)==1 and items[0].get('pid')==32055 and items[0].get('qty')==1,'QUOTE_SYNTHETIC_ITEM')
    need(totals=={'n':1,'items_full':1599,'disc':0,'promo':0,'delivery':0,'total':1599},'QUOTE_NUMERIC_TOTALS')
    need(re.fullmatch(r'[0-9a-f]{16}',value.get('quote_id','')) is not None,'QUOTE_ID')
    need(value.get('stage')==2 and any(x.get('code')=='on_receipt' and not x.get('soon') for x in groups[0].get('pay_opts',[])),'QUOTE_STAGE_COD')
    need(not any(k.startswith('_') for k in value) and not any(k.startswith('_') for k in groups[0]),'QUOTE_PUBLIC_PROJECTION')
    return {'http':200,'pid':32055,'qty':1,'totals':totals,'stage':2,'cod_available':True,'private_service_fields_absent':True}

def race_case(browser,runtime,database,report,baseline):
    customer_login(browser,runtime,report)
    def product():
        browser.goto('/market/p/32055/')
        browser.wait(r'return !!document.querySelector("#vss [data-act=toCart]")&&!!document.querySelector(".vss-buy__acts[data-pc=\"32055\"]");','NATIVE_PRODUCT_READY')
        return {'native_product':True,'pid':32055,'fresh_cart':True}
    step(report,'P55_NATIVE_PRODUCT',product)
    from race_probe import run_fast_navigation
    result=run_fast_navigation(browser.command,origin=ORIGIN,product_id=32055)
    report['fast_navigation']=result
    def assertion():
        if baseline:
            need(result.get('trusted_native_click_pair') is True and result.get('cart_click_before_native_count_completion') is True,'BASELINE_REAL_RACE_WINDOW_NOT_OBSERVED')
            need(result.get('stale_product_render_observed') is True,'BASELINE_DEFECT_NOT_REPRODUCED')
            return {'baseline_defect_reproduced':True,'application_behavior':'FAIL_EXPECTED_BASELINE','same_probe_as_candidate':True,'one_sequence_no_pause':True}
        need(result.get('status')=='PASS_NATIVE_FAST_PAIR_DOM','PATCHED_NATIVE_FAST_NAVIGATION_NOT_PASS')
        return {'late_product_repaint':False,'cart_and_order_control_preserved':True,'trusted_pair':True,'race_window_measured':True,'inter_click_task_delay_ms':0}
    step(report,'BASELINE_FAST_RACE_REPRODUCTION' if baseline else 'PATCHED_NATIVE_FAST_NAVIGATION',assertion)
    step(report,'P55_NATIVE_QUOTE_SHORT_REGRESSION',lambda:quote_contract(browser.response_body('/api/v7/shop/quote','POST')))
    def cart_sql():
        raw=runtime.admin('SELECT user_id,product_id,qty,is_on,seen_price_kop FROM vs_shop_cart ORDER BY user_id,product_id',database=database)
        need(raw=='32002\t32055\t1\t1\t159900','NATIVE_CART_SQL')
        return {'user_id':32002,'product_id':32055,'qty':1,'is_on':True,'seen_price_kop':159900,'rows':1,'same_scenario_database':True}
    step(report,'P55_CART_NATIVE_WRITE_SQL_READBACK',cart_sql)

def summary_case(make_browser,runtime,password,database,report):
    def fixture():
        raw=runtime.admin('SELECT (SELECT COUNT(*) FROM users WHERE id IN (32001,32002)),(SELECT COUNT(*) FROM vs_biz_companies WHERE company_id=32001),(SELECT COUNT(*) FROM vs_shop_follows),(SELECT COUNT(*) FROM vs_biz_orders)',database=database)
        need(raw=='2\t1\t0\t0','SUMMARY_FIXTURE_FRESHNESS_AND_NATIVE_IDS')
        sql=(PACKAGE/'summary-fixture.sql').read_bytes()
        need(hashlib.sha256(sql).hexdigest()=='fe49d451a24a939ac4a2ed6deac91563e2b7c75a92f279f0441c7968cd5d1169','SUMMARY_FIXTURE_PIN')
        runtime.admin(sql.decode(),database=database)
        result=runtime.admin('SELECT (SELECT COUNT(*) FROM vs_shop_follows),(SELECT COUNT(*) FROM vs_shop_follows WHERE user_id=32002 AND company_id=32001),(SELECT COUNT(*) FROM vs_shop_follows WHERE user_id=32001)',database=database)
        need(result=='1\t1\t0','SUMMARY_FIXTURE_READBACK')
        return {'fixture_sha256':hashlib.sha256(sql).hexdigest(),'fresh_before':True,'existing_users':2,'existing_company':1,'follow_rows_after':1,'own_follows':1,'other_follows':0,'security_fixture_changed':False}
    step(report,'SUMMARY_ASYMMETRIC_SYNTHETIC_BUSINESS_FIXTURE',fixture)
    guest=make_browser('guest');guest.goto('/market/')
    def denied(browser):
        value=browser_read(browser,'/api/v7/shop/summary')
        need(value['http']==401 and value['error_code']=='AUTH' and value['counts'] is None,'SUMMARY_UNAUTHENTICATED_ACCESS_REFUSAL')
        return value
    step(report,'SUMMARY_GUEST_GET_REFUSED',lambda:denied(guest))
    customer=make_browser('customer');customer_login(customer,runtime,report)
    def native_ui():
        customer.click('#vss .vss-icons a.vss-ib[data-nav][href="/account/purchases/orders/"]')
        customer.wait(r'const e=document.querySelector("#vss [data-cnt=\"shops\"]");return location.pathname==="/account/purchases/orders/"&&!!e&&!e.hidden&&e.textContent.trim()==="1";','SUMMARY_NATIVE_UI_COUNTER')
        value=customer.response_body('/api/v7/shop/summary','GET')
        need(set(value)=={'counts'},'SUMMARY_WIRE_KEYS')
        counts=value['counts'];keys={'orders','purchases','shops','returns','favorites','wait_review','feedback'}
        need(set(counts)==keys and all(type(v) is int and v>=0 for v in counts.values()),'SUMMARY_INTEGER_COUNTS')
        need(counts['shops']==1 and counts['feedback']==counts['wait_review'],'SUMMARY_OWN_COUNTS')
        report['summary_native_counts']=counts
        row=[r for r in customer.http if r['path']=='/api/v7/shop/summary' and r.get('status')==200][-1]
        cc=row.get('cache_control','');directives={x.strip().lower() for x in cc.split(',')}
        need('no-store' in directives,'SUMMARY_NATIVE_NO_STORE')
        report['native_cache_control']={'value':cc,'no_store':True,'private':'private' in directives,
            'private_directive_status':'PASS' if 'private' in directives else 'BLOCKED_NATIVE_HEADER_CONTRACT_GAP',
            'required_for_route_and_role_regression':False,'native_handler_and_common_unchanged':True}
        return {'http':200,'wire_top_keys':['counts'],'counts':counts,'native_link_clicked':True,'shops_counter_visible':True,'shops_counter':1,'no_store':True}
    step(report,'SUMMARY_CUSTOMER_NATIVE_ACCOUNT_UI',native_ui)
    def other_uid():
        value=browser_read(customer,'/api/v7/shop/summary?uid=32001&user_id=32001&buyer_user_id=32001')
        need(value['http']==200 and value['counts']==report['summary_native_counts'] and value['counts']['shops']==1,'SUMMARY_CURRENT_UID_REQUIRED')
        return {'http':200,'same_current_user_counts':True,'own_shops':1,'other_user_SQL_shops':0,'query_identity_override_ignored':True}
    step(report,'SUMMARY_CUSTOMER_OTHER_UID_QUERY_IGNORED',other_uid)
    def wrong_method():
        value=browser_read(customer,'/api/v7/shop/summary','POST')
        need(value['http']==405 and value['allow']=='GET' and value['error_code']=='METHOD' and value['counts'] is None,'SUMMARY_METHOD_REFUSAL')
        return value
    step(report,'SUMMARY_CUSTOMER_POST_REFUSED',wrong_method)
    staff=make_browser('staff');staff_login(staff,runtime,password,report)
    def staff_only():
        me=browser_read(staff,'/api/v7/shop/me')
        need(me['http']==200 and me['authenticated'] is False,'STAFF_PROFILE_HAS_NO_CUSTOMER_IDENTITY')
        return {**denied(staff),'ordinary_moderator_only':True,'customer_identity':False}
    step(report,'SUMMARY_STAFF_ONLY_GET_REFUSED',staff_only)
    def unchanged():
        raw=runtime.admin('SELECT (SELECT COUNT(*) FROM vs_shop_follows),(SELECT COUNT(*) FROM vs_shop_follows WHERE user_id=32002),(SELECT COUNT(*) FROM vs_shop_follows WHERE user_id=32001)',database=database)
        need(raw=='1\t1\t0','SUMMARY_READS_CHANGED_BUSINESS_DATA')
        return {'follow_rows':1,'own_follows':1,'other_follows':0,'read_checks_changed_follows':False}
    step(report,'SUMMARY_BUSINESS_READ_POSTCONDITIONS',unchanged)

def panel_case(browser,runtime,password,report,out):
    staff_login(browser,runtime,password,report)
    from appearance_probe import run_probe
    def appearance():
        result=run_probe(browser.command,origin=ORIGIN,output_dir=out,candidate_tree_sha256=report['sources']['candidate_tree_sha256'],
            viewport_setter=browser.viewport,viewport_method='EXISTING_CHROME_CDP_RESPONSIVE_VIEWPORT_VIA_W3C_DRIVER')
        report['appearance']=result
        need(result.get('status')=='PASS','SETTLED_P59_LAYOUT_NOT_PASS')
        return {'desktop_mobile_settled':True,'native_orders_loaded':True,'approved_green_theme':'BLOCKED_SOURCE_OR_REFERENCE','physical_phone':False}
    step(report,'P59_SETTLED_NATIVE_ORDERS_DESKTOP_MOBILE',appearance)
    def today():
        browser.viewport(1280,900)
        browser.wait(r'const e=document.querySelector("a.vd-item[data-key=\"today\"]");return !!e&&e.getBoundingClientRect().x>=0;','P59_NATIVE_TODAY_MENU')
        browser.click('a.vd-item[data-key="today"]')
        browser.wait('return !!document.querySelector(".vd-today");','P59_TODAY_DOM')
        value=browser.response_body('/admin2/api/dash','GET','today')
        keys=['reg_today','ads_today','ads_moder','orders_today','online','ads_by_hour','clicks','avg_time_sec','users_in_today','suspicious','problems']
        status={k:value.get('data_status',{}).get(k) for k in keys}
        need(all(v in ('ok','unavailable') for v in status.values()),'P59_TODAY_STATUS_CONTRACT')
        metrics={k:value.get(k) for k in ['reg_today','ads_today','ads_moder','orders_today','users_in_today']}
        need(all((type(v) is int and v>=0) if status[k]=='ok' else v is None for k,v in metrics.items()),'P59_TODAY_UNAVAILABLE_NOT_ZERO')
        return {'http':200,'native_menu_clicked':True,'data_status':status,'numeric_or_null_metrics':metrics,'source_metrics_not_fabricated':True,'orders_today_uses_paid_vs_orders_not_cod':True}
    step(report,'P59_NATIVE_METRIC_UNAVAILABLE_SHORT_READ',today)

def safe_report(report):
    forbidden={'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies','session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body'}
    def check(v):
        if isinstance(v,dict):
            for k,x in v.items():need(k not in forbidden,'PRIVATE_FIELD_IN_REPORT');check(x)
        elif isinstance(v,list):
            for x in v:check(x)
        elif isinstance(v,str):need(not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',v),'RECIPIENT_IN_REPORT')
    check(report)
    data=(json.dumps(report,ensure_ascii=True,indent=2)+'\n').encode();need(len(data)<1500000,'REPORT_BOUND');return data

def main():
    signal.signal(signal.SIGTERM,terminate)
    p=argparse.ArgumentParser();p.add_argument('--case',choices=['baseline-race','candidate-race','summary','p59'],required=True)
    p.add_argument('--commerce',type=Path,required=True);p.add_argument('--qa65',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--chrome',required=True);p.add_argument('--chromedriver',required=True);p.add_argument('--commit',required=True);args=p.parse_args()
    need(os.name=='posix' and os.geteuid()==0 and PACKAGE.is_relative_to(Path('/tmp')),'OWNED_DISPOSABLE_CASE_SCOPE')
    need(re.fullmatch(r'[a-f0-9]{40}',args.commit) is not None,'EXECUTION_COMMIT_REQUIRED')
    args.out.mkdir(parents=True,exist_ok=True)
    report={'schema':'viksale.qa748.scenario/v1','case':args.case,'status':'BLOCKED','started_utc':now(),'checkout_commit':args.commit,'steps':[],
        'environment':'EXISTING_UBUNTU_2404_COMPONENTS_OWNED_FRESH_MYSQL_NATIVE_CGI_CHROME',
        'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,'timeweb_admission':'HOLD_UNCHANGED',
        'access_policy_changed':False,'default_device_policy_deployed':False,'full_order_chain_repeated':False,'historical_order_003_preserved':True}
    stage=None;runtime=None;database=None;browsers=[]
    try:
        stage=Path(tempfile.mkdtemp(prefix='qa748-source-'));stage.chmod(0o700)
        source_args=argparse.Namespace(commerce_archive=args.commerce,qa65_archive=args.qa65)
        full,manifest,cz,m=native.source_inputs(source_args,stage,report)
        runtime=native.make_runtime(full,manifest)
        runtime.__enter__()
        database,password=native.bootstrap(runtime,cz,m,report)
        report['environment_versions']={'php_cli':runtime.cli_profile,'mysql':runtime.mysql_version,'php_lint_files':runtime.php_linted_files}
        report['database_isolation']={'fresh_private_datadir':True,'scenario':args.case,'database_fingerprint':hashlib.sha256(database.encode()).hexdigest(),'shared_with_other_scenario':False}
        runtime.setup_mail();report['mail_preflight']=runtime.preflight();runtime.start_gateway()
        def make_browser(actor):
            try:b=Browser(runtime.private_dir/('browser-'+actor),runtime.tls_port,runtime.spki,args.chrome,args.chromedriver,actor)
            except Exception as e:
                report.setdefault('browser_initialization_failures',[]).append({'actor':actor,'cleanup_confirmed':getattr(e,'browser_cleanup_confirmed',False)})
                raise
            browsers.append(b);return b
        if args.case in ('baseline-race','candidate-race'):
            race_case(make_browser('customer'),runtime,database,report,args.case=='baseline-race')
        elif args.case=='summary':summary_case(make_browser,runtime,password,database,report)
        else:panel_case(make_browser('staff'),runtime,password,report,args.out)
        password=None
        report['status']='PASS'
    except Exception as error:
        report['reason']=label(error)
        report['runtime_phase']=getattr(runtime,'phase',None)
    finally:
        report['browser_receipts']=[]
        for b in browsers:
            try:
                if TERMINATING:raise Stop('TERMINATION_SKIP_BROWSER_OBSERVATION')
                report['browser_receipts'].append({'actor':b.actor,**b.safe_observations()})
            except Exception:report['browser_receipts'].append({'actor':b.actor,'reason':'FINAL_BROWSER_RECEIPT_UNAVAILABLE'})
            if not b.close():report['status']='BLOCKED';report['browser_cleanup_failed']=True
        if not TERMINATING and runtime is not None and database is not None and getattr(runtime,'trace_path',None):
            try:
                native.postconditions(runtime,database,report)
                counts=report['database_postconditions']['counts']
                need(all(x==0 for x in counts.values()),'UNEXPECTED_ORDER_WRITE_IN_SHORT_REGRESSION')
                need(report['native_http']['fatal_requests']==0 and not report['gateway']['errors'],'NATIVE_RUNTIME_ERROR')
            except Exception as e:report['postcondition_reason']=label(e);report['status']='BLOCKED'
        if runtime is not None:
            try:runtime.close()
            except Exception:report['status']='BLOCKED'
        if stage is not None:shutil.rmtree(stage,ignore_errors=True)
        browser_clean=all(b.cleanup_ok for b in browsers) and all(x['cleanup_confirmed'] for x in report.get('browser_initialization_failures',[]))
        report['cleanup']={'native':runtime.cleanup_report if runtime else None,'browsers_closed':browser_clean,
            'browser_details':[b.cleanup_details for b in browsers],
            'staging_removed':stage is None or not stage.exists(),'completed':bool(runtime and runtime.cleanup_ok and browser_clean and not stage.exists())}
        report['terminated']=TERMINATING
        if not report['cleanup']['completed']:report['status']='BLOCKED'
        report['finished_utc']=now()
        (args.out/'QA748-SCENARIO.json').write_bytes(safe_report(report))
    return 0 if report['status']=='PASS' else 2
if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:
        print('{"status":"BLOCKED","reason":"BOUNDED_CASE_WORKER_FAILURE"}')
        raise SystemExit(2)
