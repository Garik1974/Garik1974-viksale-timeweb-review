"""QA7417 separate no-install entry. Does not use the Windows inbox dispatcher."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'cloud-sandbox-output'
SAFE_ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
PINNED_COMPONENT_VERSIONS={
    'php_cli':'PHP 8.3.6 (cli) (built: Nov 18 2026 23:42:07) (NTS)',
    'php_cgi':'PHP 8.3.6 (cgi-fcgi) (built: Nov 18 2026 23:42:07)',
    'mysql':'/usr/bin/mysql  Ver 8.0.46-0ubuntu0.24.04.5 for Linux on x86_64 ((Ubuntu))',
    'mysqld':'/usr/sbin/mysqld  Ver 8.0.46-0ubuntu0.24.04.5 for Linux on x86_64 ((Ubuntu))',
    'openssl':'OpenSSL 3.0.13 30 Jan 2024 (Library: OpenSSL 3.0.13 30 Jan 2024)',
    'chrome':'Google Chrome 158.0.8127.88',
    'chromedriver':'ChromeDriver 158.0.8127.88 (0cefb18236a23db1ebb6b2bc040fbbaf8cbe759e-refs/branch-heads/8127_36@{#32})',
}
PINNED_IMAGE={'ImageOS':'ubuntu24','ImageVersion':'20261129.29.1','RUNNER_OS':'Linux','RUNNER_ARCH':'X64'}

def now(): return datetime.now(timezone.utc).isoformat()
def run(argv, timeout=15):
    return subprocess.run(argv,cwd=ROOT,env=SAFE_ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=True).stdout.decode('utf-8','replace').strip()
def need(ok,label):
    if not ok: raise RuntimeError(label)
def write(name,value):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_bytes((json.dumps(value,ensure_ascii=True,indent=2)+'\n').encode())
def capability():
    required={'php_cli':'/usr/bin/php8.3','php_cgi':'/usr/bin/php-cgi8.3','mysql':'/usr/bin/mysql','mysqld':'/usr/sbin/mysqld','openssl':'/usr/bin/openssl','python':'/usr/bin/python3','unshare':'/usr/bin/unshare','ip':shutil.which('ip',path=SAFE_ENV['PATH']) or ''}
    required['chrome']=shutil.which('google-chrome',path=SAFE_ENV['PATH']) or ''
    required['chromedriver']=shutil.which('chromedriver',path=SAFE_ENV['PATH']) or ''
    for key in ("Xvfb","xvfb-run","xauth"):
        required[key]=shutil.which(key,path=SAFE_ENV["PATH"]) or ""
    checks={k:{'path':v,'exists':bool(v and Path(v).is_file() and os.access(v,os.X_OK))} for k,v in required.items()}
    result={'status':'BLOCKED','scope':'READ_ONLY_EXISTING_COMPONENTS_AND_PHP_CLI_ONLY','components':checks,'installations':0,'downloads':0,'services_started':0,'database_writes':0,'browser_launched':False,'web_cgi_profile_tested':False,'chrome_driver_session_tested':False}
    try:
        need(all(v['exists'] for v in checks.values()),'EXISTING_COMPONENT_MISSING')
        for k in ('php_cli','php_cgi','mysql','mysqld','openssl','chrome','chromedriver'):
            result['stage']='VERSION_'+k.upper()
            flag='version' if k=='openssl' else '--version'
            checks[k]['version']=run([required[k],flag]).splitlines()[0][:300]
        result['stage']='PINNED_PREVIOUS_ENVIRONMENT_COMPARISON'
        result['previous_environment_run']=47595589351
        result['pinned_component_matches']={k:checks[k]['version']==v for k,v in PINNED_COMPONENT_VERSIONS.items()}
        result['pinned_image_matches']={k:os.environ.get(k)==v for k,v in PINNED_IMAGE.items()}
        result['pinned_python_matches']=sys.version.split()[0]=='3.12.3'
        need(all(result['pinned_component_matches'].values()) and all(result['pinned_image_matches'].values())
             and result['pinned_python_matches'],'PINNED_PREVIOUS_ENVIRONMENT_MISMATCH')
        flags=['-n']
        for m in ['pdo','mysqlnd','pdo_mysql','mbstring','ctype','fileinfo','iconv']: flags+=['-d','extension='+m]
        result['stage']='PHP_CLI_EXPLICIT_MODULES'
        code='echo json_encode(["version"=>PHP_VERSION,"sapi"=>PHP_SAPI,"required"=>array_map("extension_loaded",["PDO","pdo_mysql","mbstring","ctype","json","session","hash","openssl","filter","fileinfo","iconv","sodium"]),"sodium_secretbox"=>function_exists("sodium_crypto_secretbox")]);'
        caps=json.loads(run([required['php_cli'],*flags,'-r',code]))
        result['php_explicit_ini_profile']=caps
        need(re.fullmatch(r'8\.3\.\d+',caps['version']) and caps['sapi']=='cli' and len(caps['required'])==12 and all(caps['required']) and caps['sodium_secretbox'],'PHP_NATIVE_REQUIREMENTS')
        result['status']='PASS';result['stage']='COMPLETE'
    except Exception as e:
        result['reason']=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_COMPONENT_MEASUREMENT_FAILURE'
    result['image']={k:os.environ.get(k) for k in ['ImageOS','ImageVersion','RUNNER_OS','RUNNER_ARCH']}
    result['python_version']=sys.version.split()[0]
    return result

def execution(req,commit,caps):
    entry=ROOT/'uploads/qa7417-runtime-20261206-001/run_cases.py'
    need(re.fullmatch(r'[a-f0-9]{64}',req.get('entry_sha256','')) is not None,'EXECUTION_ENTRY_PIN_REQUIRED')
    need(entry.is_file() and not entry.is_symlink() and hashlib.sha256(entry.read_bytes()).hexdigest()==req['entry_sha256'],'EXECUTION_ENTRY_PIN')
    path=req.get('bundle_path','')
    need(re.fullmatch(r'uploads/qa7417-checks-20261206-[0-9]{3}/qa7417-input.zip',path) is not None,'EXECUTION_BUNDLE_PATH')
    need(re.fullmatch(r'[a-f0-9]{64}',req.get('bundle_sha256','')) is not None,'EXECUTION_BUNDLE_PIN_REQUIRED')
    bundle=ROOT/path;need(bundle.is_file() and not bundle.is_symlink() and hashlib.sha256(bundle.read_bytes()).hexdigest()==req['bundle_sha256'],'EXECUTION_BUNDLE_PIN')
    cmd=['sudo','-n','/usr/bin/env','-i','PATH='+SAFE_ENV['PATH'],'LANG=C.UTF-8','LC_ALL=C.UTF-8','PYTHONDONTWRITEBYTECODE=1',
        '/usr/bin/unshare','--net','/usr/bin/python3','-I','-B',str(entry),'--repo',str(ROOT),'--bundle',str(bundle),'--sha256',req['bundle_sha256'],
        '--out',str(OUT),'--commit',commit,'--outer-netns',os.readlink('/proc/self/ns/net'),'--ip',caps['components']['ip']['path'],'--chrome',caps['components']['chrome']['path'],'--chromedriver',caps['components']['chromedriver']['path'],'--xvfb-run',caps['components']['xvfb-run']['path']]
    process=subprocess.Popen(cmd,cwd=ROOT,env=SAFE_ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
    timed_out=False
    try: output,_=process.communicate(timeout=720)
    except subprocess.TimeoutExpired:
        timed_out=True;os.killpg(process.pid,signal.SIGTERM)
        try:output,_=process.communicate(timeout=45)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL);output,_=process.communicate(timeout=10)
    need(len(output)<=4096 and process.returncode in (0,1,2) and not timed_out,'EXECUTION_COORDINATOR_RESULT')
    primary=OUT/'QA7417-EXECUTION.json';need(primary.is_file(),'EXECUTION_PRIMARY_MISSING')
    raw=primary.read_bytes();need(len(raw)<100000,'EXECUTION_PRIMARY_BOUND')
    value=json.loads(raw);need(value['checkout_commit']==commit,'EXECUTION_PRIMARY_COMMIT')
    need(value.get('selected_cases')==[{'case':'ADSRC-01','variant':'native-publication-to-p59'}]
         and len(value.get('cases',[])) in (0,1)
         and (value.get('status')!='PASS' or len(value.get('cases',[]))==1),'EXACT_ONE_ADSRC_CASE')
    need(process.returncode=={'PASS':0,'FAIL':1,'BLOCKED':2}.get(value.get('status')),'EXECUTION_STATUS_EXIT_CONSISTENCY')
    return {'status':value['status'],'primary_sha256':hashlib.sha256(raw).hexdigest(),'primary_bytes':len(raw),'case_count':len(value['cases']),'return_code':process.returncode}

def main():
    report={'schema':'viksale.qa7417.no-install-preflight/v1','status':'BLOCKED','started_utc':now(),'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,'original_inbox_dispatcher_used':False,'timeweb_admission':'HOLD_UNCHANGED'}
    try:
        commit=run(['git','rev-parse','HEAD']);before=os.environ.get('QA7417_EVENT_BEFORE','')
        need(os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1',
             'FIRST_PUSH_ATTEMPT_ONLY')
        need(re.fullmatch(r'[a-f0-9]{40}',commit) and commit==os.environ.get('GITHUB_SHA'),'CHECKOUT_SHA')
        need(re.fullmatch(r'[a-f0-9]{40}',before) and before!='0'*40,'BEFORE_SHA')
        lines=run(['git','diff','--name-status',before,commit,'--','qa7417-requests/']).splitlines()
        need(len(lines)==1 and lines[0].startswith('A\t'),'ONE_NEW_REQUEST_REQUIRED')
        name=lines[0].split('\t')[1]
        need(re.fullmatch(r'qa7417-requests/qa7417-[a-z0-9-]+\.json',name),'REQUEST_PATH')
        req=json.loads((ROOT/name).read_bytes());need(req.get('version')==1 and req.get('task') in ['capabilities','execution'],'REQUEST_CONTRACT')
        report['request']=name;report['checkout_commit']=commit
        report['capabilities']=capability()
        need(report['capabilities']['status']=='PASS','EXISTING_COMPONENT_MISSING')
        if req['task']=='execution':
            OUT.mkdir(exist_ok=True)
            report['execution']=execution(req,commit,report['capabilities'])
            report['status']=report['execution']['status']
            if report['status']!='PASS':report['reason']='EXECUTION_PRIMARY_'+report['status']
        else:report['status']='PASS'
    except Exception as e:
        report['reason']=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_PREFLIGHT_FAILURE'
    report['finished_utc']=now();write('QA7417-NO-INSTALL-CAPABILITIES.json',report)
    write('summary.json',{'status':{'PASS':'success','FAIL':'failure','BLOCKED':'blocked'}[report['status']],'qa7417_status':report['status'],'installations':0})
    (OUT/'summary.md').write_text('# QA74-17 no-install preflight\n\n'+report['status']+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'installations':0}))
    return {'PASS':0,'FAIL':1,'BLOCKED':2}[report['status']]
if __name__=='__main__': raise SystemExit(main())

