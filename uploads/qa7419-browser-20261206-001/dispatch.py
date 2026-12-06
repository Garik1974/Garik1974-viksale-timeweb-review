"""One QA7419 browser-only no-install diagnostic; no Cloud Agent inbox job."""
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'cloud-sandbox-output'
ENV = {'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
       'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
CANDIDATE = '869d56919c50f5c4c6a6ab443ed977cff8d6d767'
IMAGE = {'ImageOS':'ubuntu24','ImageVersion':'20261129.29.1','RUNNER_OS':'Linux','RUNNER_ARCH':'X64'}
VERSIONS = {
    'chrome':'Google Chrome 158.0.8127.88',
    'chromedriver':'ChromeDriver 158.0.8127.88 (0cefb18236a23db1ebb6b2bc040fbbaf8cbe759e-refs/branch-heads/8127_36@{#32})',
    'openssl':'OpenSSL 3.0.13 30 Jan 2024 (Library: OpenSSL 3.0.13 30 Jan 2024)',
    'python':'Python 3.12.3',
}
OUTPUTS = {'QA7419-BROWSER.json','QA7419-BROWSER-PHASES.json','QA7419-BROWSER-EXECUTION.json'}
PRIVATE_KEYS = {'session_id','sessionId','session_token','password','cookie','cookies','authorization',
                'csrf','request_body','response_body','headers','private_key','raw_log','VS_STAT_KEY'}

def now(): return datetime.now(timezone.utc).isoformat()
def need(condition, reason):
    if not condition: raise RuntimeError(reason)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def safe_error(error):
    return str(error) if re.fullmatch(r'[A-Z0-9_]{1,100}',str(error)) else 'BOUNDED_PREFLIGHT_FAILURE'
def run(argv, timeout=15):
    result = subprocess.run(argv,cwd=ROOT,env=ENV,stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout)
    need(result.returncode == 0 and len(result.stdout) < 100000,'LOCAL_READ_ONLY_COMMAND_FAILED')
    return result.stdout.decode('utf-8','replace').strip()
def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=True,indent=2)+'\n')
def safe(value):
    if isinstance(value,dict): return all(key not in PRIVATE_KEYS and safe(item) for key,item in value.items())
    if isinstance(value,list): return all(safe(item) for item in value)
    if isinstance(value,str):
        return len(value)<10000 and '-----BEGIN' not in value and re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',value) is None
    return value is None or isinstance(value,(bool,int,float))
def audit():
    rows=[];rejected=[]
    for path in OUT.iterdir():
        accepted=path.name in OUTPUTS and path.is_file() and not path.is_symlink()
        raw=b''
        if accepted:
            try:
                raw=path.read_bytes()
                accepted=len(raw)<250000 and safe(json.loads(raw))
            except Exception: accepted=False
        if accepted: rows.append({'path':path.name,'bytes':len(raw),'sha256':sha(raw)})
        else:
            rejected.append(path.name)
            if path.is_dir() and not path.is_symlink(): shutil.rmtree(path)
            else: path.unlink()
    need(not rejected,'OUTPUT_SAFE_PROJECTION_REJECTED')
    return {'status':'PASS','files':sorted(rows,key=lambda x:x['path']),'raw_logs_exported':False}

def capability():
    paths={'chrome':'/usr/bin/google-chrome','chromedriver':'/usr/bin/chromedriver',
           'python':'/usr/bin/python3','openssl':'/usr/bin/openssl','unshare':'/usr/bin/unshare',
           'ip':shutil.which('ip',path=ENV['PATH']) or '', 'xvfb-run':'/usr/bin/xvfb-run',
           'Xvfb':'/usr/bin/Xvfb','xauth':'/usr/bin/xauth','sudo':'/usr/bin/sudo'}
    result={'status':'BLOCKED','scope':'READ_ONLY_INSTALLED_BROWSER_COMPONENTS','components':{},
            'image':{key:os.environ.get(key) for key in IMAGE},'previous_run':47619294827,
            'installations':0,'downloads':0,'browser_launched':False}
    for key,path in paths.items():
        result['components'][key]={'path':path,'exists':bool(path and Path(path).is_file() and os.access(path,os.X_OK))}
    if not all(row['exists'] for row in result['components'].values()):
        result['reason']='EXISTING_COMPONENT_MISSING';return result
    for key in VERSIONS:
        flag='version' if key=='openssl' else '--version'
        result['components'][key]['version']=run([paths[key],flag]).splitlines()[0][:300]
    result['pinned_version_matches']={key:result['components'][key]['version']==value for key,value in VERSIONS.items()}
    result['pinned_image_matches']={key:result['image'][key]==value for key,value in IMAGE.items()}
    if not all(result['pinned_version_matches'].values()) or not all(result['pinned_image_matches'].values()):
        result['reason']='PINNED_PREVIOUS_ENVIRONMENT_MISMATCH';return result
    result['status']='PASS'
    return result

def main():
    report={'schema':'viksale.qa7419.no-install-dispatch/v1','status':'BLOCKED','started_utc':now(),
            'candidate_commit':CANDIDATE,'installations':0,'database_statements':0,
            'product_code_loaded':False,'timeweb_requests':0,'external_notifications':0,'payments':0,
            'timeweb_admission':'HOLD_UNCHANGED','browser_diagnostic_invocations':0,
            'ACT_01_repeated':False,'ADSRC_01_repeated':False,'GROWTH_01_executed':False}
    process=None
    OUT.mkdir(mode=0o700,exist_ok=True)
    need(not OUT.is_symlink() and not any(OUT.iterdir()),'EMPTY_OWNED_OUTPUT_REQUIRED')
    try:
        commit=run(['git','rev-parse','HEAD']);before=os.environ.get('QA7419_EVENT_BEFORE','')
        need(os.environ.get('GITHUB_EVENT_NAME')=='push' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','FIRST_PUSH_ATTEMPT_ONLY')
        need(re.fullmatch(r'[a-f0-9]{40}',commit) and commit==os.environ.get('GITHUB_SHA'),'CHECKOUT_SHA')
        need(re.fullmatch(r'[a-f0-9]{40}',before) and before!='0'*40,'BEFORE_SHA')
        lines=run(['git','diff','--name-status',before,commit]).splitlines()
        need(len(lines)==1 and lines[0].startswith('A\t'),'ONE_NEW_DIAGNOSTIC_REQUEST')
        request_path=lines[0].split('\t')[1]
        need(request_path=='qa7419-requests/qa7419-browser-20261206-001.json','EXACT_REQUEST_PATH')
        request=json.loads((ROOT/request_path).read_bytes())
        need(request['preparation_commit']==before and request['maximum_attempts']==1
             and request['automatic_retries']==0,'REVIEWED_PREPARATION_ONE_ATTEMPT_ONLY')
        need(request['schema']=='viksale.qa7419.browser-request/v1' and request['candidate_commit']==CANDIDATE
             and request['selected_diagnostics']==['BROWSER-EMPTY-PAGE-01'],'BROWSER_ONLY_REQUEST')
        need(set(request['inputs'])=={'dispatch.py','diagnostic.py','driver_launch.py','webdriver.py'},'EXACT_DIAGNOSTIC_INPUTS')
        for name,pin in request['inputs'].items():
            path=HERE/name
            need(re.fullmatch(r'[a-f0-9]{64}',pin) and path.is_file() and not path.is_symlink()
                 and sha(path.read_bytes())==pin,'DIAGNOSTIC_INPUT_PIN')
        report.update(checkout_commit=commit,request=request_path,input_hashes=request['inputs'])
        report['capabilities']=capability()
        need(report['capabilities']['status']=='PASS',report['capabilities'].get('reason','CAPABILITY_BLOCKED'))
        paths={key:row['path'] for key,row in report['capabilities']['components'].items()}
        argv=[paths['sudo'],'-n','/usr/bin/env','-i',*[key+'='+value for key,value in ENV.items()],
              paths['unshare'],'--net',paths['python'],'-I','-B',str(HERE/'diagnostic.py'),
              '--out',str(OUT),'--commit',commit,'--outer-netns',os.readlink('/proc/self/ns/net'),
              '--chrome',paths['chrome'],'--chromedriver',paths['chromedriver'],'--ip',paths['ip'],'--xvfb-run',paths['xvfb-run']]
        report['browser_diagnostic_invocations']=1
        process=subprocess.Popen(argv,cwd=ROOT,env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            output,_=process.communicate(timeout=240);report['coordinator_timed_out']=False
        except subprocess.TimeoutExpired:
            report['coordinator_timed_out']=True
            os.killpg(process.pid,signal.SIGTERM)
            try: output,_=process.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL);output,_=process.communicate(timeout=5)
        report['coordinator_exit_code']=process.returncode
        need(len(output)<=4096,'BOUNDED_COORDINATOR_STDOUT')
        report['output_audit']=audit()
        primary=OUT/'QA7419-BROWSER-EXECUTION.json'
        need(primary.is_file(),'DIAGNOSTIC_COORDINATOR_RECEIPT_REQUIRED')
        value=json.loads(primary.read_bytes())
        need(value['checkout_commit']==commit and value['candidate_commit']==CANDIDATE
             and value['selected_diagnostics']==['BROWSER-EMPTY-PAGE-01'],'DIAGNOSTIC_RECEIPT_PIN')
        need(not report['coordinator_timed_out'] and process.returncode=={'PASS':0,'FAIL':1,'BLOCKED':2}.get(value['status']),
             'DIAGNOSTIC_STATUS_EXIT_OR_TIMEOUT')
        report['primary']={'path':primary.name,'sha256':sha(primary.read_bytes()),'bytes':primary.stat().st_size}
        report['status']=value['status']
        if value.get('reason'): report['reason']=value['reason']
    except Exception as error:
        report['reason']=safe_error(error);report['error_type']=type(error).__name__
    finally:
        if process is not None and process.poll() is None:
            try: os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=10)
            except Exception:
                try: os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
                except Exception: pass
        report['finished_utc']=now()
        write('QA7419-NO-INSTALL-CAPABILITIES.json',report)
        write('summary.json',{'status':{'PASS':'success','FAIL':'failure','BLOCKED':'blocked'}[report['status']],
                              'qa7419_status':report['status'],'installations':0})
        (OUT/'summary.md').write_text('# QA74-19 browser-only diagnostic\n\n'+report['status']+'\n')
    print(json.dumps({'status':report['status'],'diagnostics':report['browser_diagnostic_invocations'],'installations':0}))
    return {'PASS':0,'FAIL':1,'BLOCKED':2}[report['status']]

if __name__=='__main__': raise SystemExit(main())
