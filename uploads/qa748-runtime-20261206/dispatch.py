"""QA748 separate no-install entry. Does not use the Windows inbox dispatcher."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'cloud-sandbox-output'
SAFE_ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}

def now(): return datetime.now(timezone.utc).isoformat()
def run(argv, timeout=15):
    return subprocess.run(argv,cwd=ROOT,env=SAFE_ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=True).stdout.decode('utf-8','replace').strip()
def need(ok,label):
    if not ok: raise RuntimeError(label)
def write(name,value):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_bytes((json.dumps(value,ensure_ascii=True,indent=2)+'\n').encode())
def capability():
    required={'php_cli':'/usr/bin/php8.3','php_cgi':'/usr/bin/php-cgi8.3','mysql':'/usr/bin/mysql','mysqld':'/usr/sbin/mysqld','openssl':'/usr/bin/openssl','python':'/usr/bin/python3'}
    required['chrome']=shutil.which('google-chrome',path=SAFE_ENV['PATH']) or ''
    required['chromedriver']=shutil.which('chromedriver',path=SAFE_ENV['PATH']) or ''
    checks={k:{'path':v,'exists':bool(v and Path(v).is_file() and os.access(v,os.X_OK))} for k,v in required.items()}
    result={'status':'BLOCKED','scope':'READ_ONLY_EXISTING_COMPONENTS_AND_PHP_CLI_ONLY','components':checks,'installations':0,'downloads':0,'services_started':0,'database_writes':0,'browser_launched':False,'web_cgi_profile_tested':False,'chrome_driver_session_tested':False}
    try:
        need(all(v['exists'] for v in checks.values()),'EXISTING_COMPONENT_MISSING')
        for k in ('php_cli','php_cgi','mysql','mysqld','openssl','chrome','chromedriver'):
            result['stage']='VERSION_'+k.upper()
            flag='version' if k=='openssl' else '--version'
            checks[k]['version']=run([required[k],flag]).splitlines()[0][:300]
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

def main():
    report={'schema':'viksale.qa748.no-install-preflight/v1','status':'BLOCKED','started_utc':now(),'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,'original_inbox_dispatcher_used':False,'timeweb_admission':'HOLD_UNCHANGED'}
    try:
        commit=run(['git','rev-parse','HEAD']);before=os.environ.get('QA748_EVENT_BEFORE','')
        need(re.fullmatch(r'[a-f0-9]{40}',commit) and commit==os.environ.get('GITHUB_SHA'),'CHECKOUT_SHA')
        need(re.fullmatch(r'[a-f0-9]{40}',before) and before!='0'*40,'BEFORE_SHA')
        lines=run(['git','diff','--name-status',before,commit,'--','qa748-requests/']).splitlines()
        need(len(lines)==1 and lines[0].startswith('A\t'),'ONE_NEW_REQUEST_REQUIRED')
        name=lines[0].split('\t')[1]
        need(re.fullmatch(r'qa748-requests/qa748-[a-z0-9-]+\.json',name),'REQUEST_PATH')
        req=json.loads((ROOT/name).read_bytes());need(req.get('version')==1 and req.get('task') in ['capabilities','regression'],'REQUEST_CONTRACT')
        report['request']=name;report['checkout_commit']=commit
        report['capabilities']=capability()
        need(report['capabilities']['status']=='PASS','EXISTING_COMPONENT_MISSING')
        if req['task']=='regression':
            need(False,'REGRESSION_INPUT_NOT_YET_PREPARED')
        report['status']='PASS'
    except Exception as e:
        report['reason']=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_PREFLIGHT_FAILURE'
    report['finished_utc']=now();write('QA748-NO-INSTALL-CAPABILITIES.json',report)
    write('summary.json',{'status':'success' if report['status']=='PASS' else 'blocked','qa748_status':report['status'],'installations':0})
    (OUT/'summary.md').write_text('# QA74-8 no-install preflight\n\n'+report['status']+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'installations':0}))
    return 0 if report['status']=='PASS' else 2
if __name__=='__main__': raise SystemExit(main())
