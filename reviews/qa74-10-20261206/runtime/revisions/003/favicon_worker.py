"""QA7410 guest-only native favicon acceptance; no authentication fixture."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import sys
import tempfile
import time

sys.dont_write_bytecode = True
PACKAGE = Path(__file__).resolve().parent
sys.path[:0] = [str(PACKAGE), str(PACKAGE/'environment')]
import linux_flow as native
from webdriver import Browser, Stop, need, now
from browser_probe import run_favicon_probe

TERMINATING = False
GUEST_IMPORTS = [
    'ddl/qa33/biz_install.sql', 'ddl/qa33/shop_install.sql',
    'ddl/qa33/shop_brand_install.sql', 'ddl/qa33/core-dependencies.sql',
    'ddl/qa33/note.sql', 'ddl/qa33/case.sql', 'ddl/qa33/complaints-structure.sql',
    'ddl/qa33/local-synthetic-seed.sql', 'ddl/qa63-users.sql',
]

def terminate(*_):
    global TERMINATING
    TERMINATING = True
    raise Stop('OWNED_WORKER_TERMINATED')

def label(error):
    text = str(error)
    return text if re.fullmatch(r'[A-Z0-9_]{1,100}', text) else 'BOUNDED_FAVICON_FAILURE'

def guest_policy_tables_absent(runtime,database):
    tables=set(runtime.admin('SHOW TABLES',database=database).splitlines())
    # Native Guard/Access families, including vs_dash_devices/login_codes/staff
    # and vs_sec_passes/sessions/trust. No authentication schema is required here.
    commerce_tables={'vs_dash_shop_note','vs_dash_shop_case'}
    return 'admins' not in tables and not any(
        name.startswith(('vs_dash_','vs_sec_','vs_admin_','vs_auth_')) and name not in commerce_tables
        for name in tables)

def guest_bootstrap(runtime, archive, manifest, report):
    need(manifest['ddl_order'][:9] == GUEST_IMPORTS, 'GUEST_EXACT_IMPORT_ORDER')
    suffix = secrets.token_hex(7)
    database = 'qa7410f' + suffix
    user = 'qa7410g' + suffix
    secret = secrets.token_hex(24)
    runtime.admin(f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;')
    ledger = []
    for path in GUEST_IMPORTS:
        raw = archive.read('inputs/'+path)
        sql = raw.decode('utf-8-sig')
        need(not re.search(r'(?im)^\s*(USE\b|SOURCE\b|\\[.!])', sql), 'GUEST_DDL_SCOPE')
        runtime.admin(sql, database=database)
        ledger.append({'source': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
    # Test-safety inputs only. No account, role, pass or device-policy rows exist.
    runtime.admin("INSERT INTO vs_settings(k,v) VALUES ('feature.shop.pay_online',CAST('false' AS JSON)),('feature.integrations_goods_allowed',CAST('false' AS JSON)) ON DUPLICATE KEY UPDATE v=VALUES(v)", database=database)
    need(runtime.admin('SELECT COUNT(*) FROM users', database=database) == '0', 'GUEST_USERS_EMPTY')
    need(guest_policy_tables_absent(runtime,database), 'GUEST_AUTH_POLICY_SCHEMA_ABSENT')
    runtime.admin(f"CREATE USER '{user}'@'127.0.0.1' IDENTIFIED BY '{secret}'")
    runtime.admin(f"GRANT SELECT,INSERT,UPDATE,DELETE ON `{database}`.* TO '{user}'@'127.0.0.1'")
    private = runtime.app_root/'private'
    private.mkdir(mode=0o700)
    sessions = private/'sessions'; sessions.mkdir(mode=0o700)
    admin_sessions = private/'admin-sessions'; admin_sessions.mkdir(mode=0o700)
    pepper = private/'viksale-auth'; pepper.mkdir(mode=0o700)
    native.write_private(pepper/'pepper.key', secrets.token_bytes(32))
    values = {'VS_PRIVATE_DIR':str(private), 'VS_DB_HOST':'127.0.0.1',
        'VS_DB_PORT':str(runtime.mysql_port), 'VS_DB_NAME':database, 'VS_DB_USER':user,
        'VS_DB_PASS':secret, 'VS_DASH_SALT':secrets.token_hex(24),
        'VS_ADMIN_SESS_DIR':str(admin_sessions), 'VS_RATE_SALT':secrets.token_hex(24),
        'VS_SHOP_PD_KEY':base64.b64encode(secrets.token_bytes(32)).decode()}
    native.write_private(private/'vs.env', ''.join(f'{k}={v}\n' for k,v in values.items()).encode())
    del values, secret
    runtime.php_flags += ['-d','session.save_path='+str(sessions),'-d','session.use_strict_mode=1','-d','session.use_only_cookies=1']
    need(not any(sessions.iterdir()) and not any(admin_sessions.iterdir()), 'GUEST_NO_SEEDED_SESSIONS')
    report['fixture'] = {'kind':'GUEST_ONLY_ACCEPTED_COMMERCE_FIXTURE', 'fresh_database':True,
        'source_ddl_count':9, 'sql_ledger':ledger, 'synthetic_accounts':0,
        'account_password_role_device_policy_seeded':False, 'native_security_code_changed':False,
        'seeded_sessions':False, 'initial_session_files':0, 'online_payment_flags_disabled':True,
        'accepted_commerce_seed_feature_flags':['shop.enabled','dash.enabled','dash.shop_module','dash.iso'],
        'database_transport':'NAMESPACE_LOOPBACK', 'credentials_exported':False,
        'database_fingerprint':hashlib.sha256(database.encode()).hexdigest()}
    report['sources']['synthetic_sql_supplement_explicit'] = False
    return database

def write_report(path, report):
    forbidden = {'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies',
        'session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body'}
    def check(value):
        if isinstance(value,dict):
            for k,v in value.items():
                need(k not in forbidden, 'PRIVATE_FIELD_IN_REPORT'); check(v)
        elif isinstance(value,list):
            for v in value: check(v)
        elif isinstance(value,str):
            need(not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', value), 'RECIPIENT_IN_REPORT')
    check(report)
    raw = (json.dumps(report,ensure_ascii=True,indent=2)+'\n').encode()
    need(len(raw)<500000, 'FAVICON_REPORT_BOUND')
    path.write_bytes(raw)

def settle_native_guest_before_teardown(browser,runtime,report):
    """Observe the native boot already started by /market/; issue no app request."""
    started=now();begin=time.monotonic();deadline=begin+25;polls=0;last=None
    paths=['/api/v7/shop/me','/api/v7/shop/tree','/api/v7/shop/home']
    row={'step':'GUEST_NATIVE_BOOT_SETTLED_BEFORE_TEARDOWN','status':'BLOCKED','started_utc':started}
    report['steps'].append(row)
    while True:
        polls+=1
        # The favicon probe has finished; its performance collector is no longer active.
        # Track only requests actually observed after that boundary, never infer a
        # request from an unrequested lazy/hidden DOM image.
        browser.drain()
        dom=browser.js('''
const paths=arguments[0];
const resources=performance.getEntriesByType('resource');
const completed=new Set(resources.filter(e=>e.responseEnd>0).map(e=>{
 try { const u=new URL(e.name);return u.origin===location.origin?u.pathname:''; } catch{return '';}
}));
const feed=document.querySelector('#vssMain [data-feed]');
const imgs=Array.from(document.images), pending=imgs.filter(i=>!i.complete);
const pendingRows=pending.slice(0,20).map(i=>{
 const src=i.currentSrc||i.getAttribute('src')||'';
 let same=false,path=null;
 try { const u=new URL(src,location.href);same=!!src&&u.origin===location.origin;
  if(same&&/^\\/[A-Za-z0-9_./-]{1,220}$/.test(u.pathname))path=u.pathname;
 }catch{}
 const timing=src?resources.filter(e=>e.name===src&&e.responseEnd>0).length:0;
 return {loading:['lazy','eager'].includes(i.loading)?i.loading:'auto',complete:i.complete,
  natural_width_positive:i.naturalWidth>0,source_selected:!!i.currentSrc,
  declared_source_present:!!i.getAttribute('src'),same_origin:same,path,
  completed_resource_timing_entries:timing};
});
return {native_home_heading:!!document.querySelector('#vssMain #vssHelloH'),
 feed_settled:!!feed&&!!feed.querySelector('.vss-grid')&&!feed.querySelector('.vss-card--sk'),
 feed_error_present:!!feed&&!!feed.querySelector('.vsl-empty'),
 native_resource_completed:Object.fromEntries(paths.map(p=>[p,completed.has(p)])),
 images_complete:pending.length===0,
 image_audit:{total:imgs.length,pending:pending.length,
  lazy_pending:pending.filter(i=>i.loading==='lazy').length,
  eager_or_auto_pending:pending.filter(i=>i.loading!=='lazy').length,
  pending_rows:pendingRows,rows_truncated:pending.length>20,
  acceptance_gate:false,missing_resource_timing_means:'UNKNOWN_NOT_PROOF_OF_NO_REQUEST'},
 fonts_loaded:!document.fonts||document.fonts.status==='loaded'};
''',paths)
        with runtime.http_lock:
            completed={p:sum(r['method']=='GET' and r['path']==p and r['status']==200 for r in runtime.http) for p in paths}
        with runtime.process_lock:inflight=len(runtime.php_processes)
        observed_pending=[r for r in browser.http if r.get('finished_t') is None and not r.get('failed')]
        for image_row in dom.get('image_audit',{}).get('pending_rows',[]):
            observed=[r for r in browser.http if image_row['path'] is not None and r['path']==image_row['path']]
            image_row['request_start_observed_after_probe']=bool(observed)
            image_row['request_start_before_probe']='UNKNOWN_THIS_PHASE_DOES_NOT_RECONSTRUCT_PRIOR_EVENTS'
        last={'dom':dom,'native_gateway_completed_200':completed,'php_inflight':inflight,
              'observed_after_probe_pending_network_requests':len(observed_pending),
              'gateway_error_count':len(runtime.gateway_errors)}
        ready=(dom.get('native_home_heading') and dom.get('feed_settled')
            and all(dom.get('native_resource_completed',{}).get(p) for p in paths)
            and dom.get('fonts_loaded') and not observed_pending
            and all(completed.values()) and inflight==0 and not runtime.gateway_errors)
        if ready or time.monotonic()>=deadline:break
        time.sleep(.04)
    report['guest_teardown_boundary']={'status':'PASS' if ready else 'BLOCKED','started_utc':started,'finished_utc':now(),
        'deadline_seconds':25,'elapsed_ms':round((time.monotonic()-begin)*1000,3),'polls':polls,
        'observations':last,'extra_application_requests':0,'dom_mutations':0,'fixed_sleep_before_probe':False,
        'all_DOM_images_complete_is_acceptance_gate':False,
        'image_observation_scope':'Diagnostic only; no full visual acceptance and no inferred lazy cause for prior002.',
        'scope':'Only observe the original guest boot and completed writes before closing the browser; not full storefront acceptance.'}
    row.update(status='PASS' if ready else 'BLOCKED',finished_utc=now(),facts=last)
    need(ready,'GUEST_NATIVE_BOOT_NOT_SETTLED_BEFORE_TEARDOWN')

def main():
    signal.signal(signal.SIGTERM, terminate)
    p = argparse.ArgumentParser()
    for key in ('commerce','qa65','out'): p.add_argument('--'+key,type=Path,required=True)
    for key in ('chrome','chromedriver','commit'): p.add_argument('--'+key,required=True)
    args = p.parse_args()
    need(os.geteuid()==0 and PACKAGE.is_relative_to(Path('/tmp')), 'OWNED_GUEST_WORKER_SCOPE')
    need(re.fullmatch(r'[a-f0-9]{40}',args.commit) is not None, 'CHECKOUT_PIN')
    args.out.mkdir(parents=True,exist_ok=True)
    report = {'schema':'viksale.qa7410.favicon-scenario/v1','status':'BLOCKED','started_utc':now(),
        'checkout_commit':args.commit,'steps':[],'environment':'OWNED_UBUNTU_NATIVE_CGI_CHROME_LOOPBACK_NET_NAMESPACE',
        'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,
        'production_data_used':False,'access_policy_changed':False,'full_order_chain_repeated':False,
        'timeweb_admission':'HOLD_UNCHANGED','guest_only':True}
    runtime = stage = database = browser = None
    preflight_mail = None
    try:
        stage = Path(tempfile.mkdtemp(prefix='qa7410-source-',dir='/tmp')); stage.chmod(0o700)
        full, manifest, archive, source_manifest = native.source_inputs(
            argparse.Namespace(commerce_archive=args.commerce,qa65_archive=args.qa65),stage,report)
        need(report['sources']['candidate_tree_sha256']=='b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71','QA7410_CANDIDATE_PIN')
        runtime = native.make_runtime(full,manifest); runtime.__enter__()
        database = guest_bootstrap(runtime,archive,source_manifest,report)
        report['environment_versions']={'php_cli':runtime.cli_profile,'mysql':runtime.mysql_version,'php_lint_files':runtime.php_linted_files}
        runtime.setup_mail(); report['mail_preflight']=runtime.preflight()
        preflight_mail=[json.loads(line) for line in runtime.trace_path.read_bytes().splitlines()]
        preflight_mail=[row for row in preflight_mail if row['event']!='HTTP_FINISH']
        expected_denials=[{'event':'MAIL_DENIED','purpose':kind,'reason':'RECIPIENT_OR_PURPOSE','before_transport':True}
            for kind in ('auth_code','login_code')]
        need(preflight_mail==expected_denials and all(x==0 for x in runtime.receiver.accepted.values()),'EXACT_PREFLIGHT_MAIL_DENIALS')
        report['prebrowser_mail_boundary']={'expected_rejected_calls':2,'reason':'RECIPIENT_OR_PURPOSE',
            'before_transport':True,'accepted':0,'raw_addresses_exported':False}
        runtime.start_gateway()
        try:
            browser = Browser(runtime.private_dir/'browser-guest',runtime.tls_port,runtime.spki,args.chrome,args.chromedriver,'guest')
        except Exception as e:
            report['browser_initialization_cleanup_confirmed']=getattr(e,'browser_cleanup_confirmed',False)
            raise
        report['browser_version']=browser.versions
        receipt=run_favicon_probe(browser,runtime,report,args.out)
        need(receipt.get('status')=='PASS','FAVICON_BROWSER_NOT_PASS')
        settle_native_guest_before_teardown(browser,runtime,report)
        report['status']='PASS'
    except Exception as e:
        report['reason']=label(e); report['runtime_phase']=getattr(runtime,'phase',None)
    finally:
        if browser:
            try:
                if not TERMINATING: report['browser_receipt']=browser.safe_observations()
            except Exception: report['browser_receipt']={'reason':'FINAL_BROWSER_RECEIPT_UNAVAILABLE'}
            report['browser_close_started_utc']=now()
            if not browser.close(): report['status']='BLOCKED'
            report['browser_close_finished_utc']=now()
        if not TERMINATING and runtime and database and getattr(runtime,'trace_path',None):
            try:
                native.postconditions(runtime,database,report)
                need(all(x==0 for x in report['database_postconditions']['counts'].values()),'GUEST_UNEXPECTED_COMMERCE_WRITE')
                need(runtime.admin('SELECT COUNT(*) FROM users',database=database)=='0','GUEST_ACCOUNT_WRITE')
                need(guest_policy_tables_absent(runtime,database),'GUEST_AUTH_POLICY_SCHEMA_CREATED')
                need(preflight_mail is not None and report['mail_events']==preflight_mail
                    and all(x==0 for x in runtime.receiver.accepted.values()),'GUEST_UNEXPECTED_MAIL')
                need(report['native_http']['fatal_requests']==0 and not report['gateway']['errors'],'GUEST_NATIVE_RUNTIME_ERROR')
                report['guest_postconditions']={'users':0,'orders':0,'items':0,'checkouts':0,'reserved_units':0,
                    'mail_accepted':0,'expected_prebrowser_denials':2,'new_browser_mail_events':0,'auth_policy_fixture':False,
                    'guard_access_table_families_absent':True,
                    'accepted_commerce_table_exceptions':['vs_dash_shop_case','vs_dash_shop_note']}
            except Exception as e:
                report['postcondition_reason']=label(e); report['status']='BLOCKED'
        if runtime:
            try: runtime.close()
            except Exception: report['status']='BLOCKED'
        if stage: shutil.rmtree(stage,ignore_errors=True)
        browser_clean=(browser is None or browser.cleanup_ok) and report.get('browser_initialization_cleanup_confirmed',True)
        report['cleanup']={'native':runtime.cleanup_report if runtime else None,'browser_closed':browser_clean,
            'browser_details':browser.cleanup_details if browser else None,'staging_removed':stage is None or not stage.exists(),
            'completed':bool(runtime and runtime.cleanup_ok and browser_clean and stage and not stage.exists())}
        report['terminated']=TERMINATING
        if not report['cleanup']['completed']: report['status']='BLOCKED'
        report['finished_utc']=now()
        write_report(args.out/'QA7410-FAVICON.json',report)
    return 0 if report['status']=='PASS' else 2

if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception:
        print('{"status":"BLOCKED","reason":"BOUNDED_FAVICON_WORKER_FAILURE"}')
        raise SystemExit(2)
