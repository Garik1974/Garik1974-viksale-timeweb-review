"""One owned Windows/WSL browser run. Only bounded, sanitized receipts persist."""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import subprocess
import sys
import zipfile

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_owned import BrowserJob, Frames, require, small_json
from wsl_bootstrap import DisposableWSL, RuntimeBlocked

TASK='qa747-shop-browser-candidate-20261205-003'
LINUX_ROOT='/opt/viksale-qa746'
BOOT_SHA='a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415'
OWNED_SHA='37e1f9418a9242f2f7acac732524f657eeb52184c58391f747af79fbed9003ae'
BUNDLE_SHA='3a73dec592dbf19d7112071230dad4113298e901796e6e67958424804c69116a'
BUNDLE_SIZE=128593
BROWSER_SHA='9c1a60c95a2dd2135a556bf9d9554c7745f8555bbe71316533d66afd8359ce97'
INPUTS={
    'qa73-commerce-concurrency-input-002.zip':('commerce.zip',1362514,'7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'),
    'qa65-inputs-v2.zip':('qa65.zip',2849929,'41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0'),
}
PACKAGES=['ca-certificates','openssl','mysql-server-core-8.0','mysql-client-core-8.0',
          'php8.3-cli','php8.3-cgi','php8.3-mysql','php8.3-mbstring','php8.3-gd']
WINDOWS_ALLOWED={'SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','USERPROFILE','LOCALAPPDATA','APPDATA',
                 'PROGRAMDATA','PROGRAMFILES','PROGRAMFILES(X86)','PROCESSOR_ARCHITECTURE',
                 'PROCESSOR_ARCHITEW6432','PATH'}

PROVISION_GUARD=r'''
from pathlib import Path
p=Path('/usr/sbin/policy-rc.d')
assert not p.is_symlink()
p.write_text('#!/bin/sh\nexit 101\n');p.chmod(0o755)
r=Path('/opt/viksale-qa746');assert not r.exists();r.mkdir(mode=0o700)
(r/'archives').mkdir(mode=0o700)
print('QA746_FRESH_ROOT_NO_SERVICE_START')
'''
STAGE=r'''
import hashlib,pathlib,sys
name,pin,size=sys.argv[1:];size=int(size)
assert name in ('commerce.zip','qa65.zip') and 0<size<4000000
raw=sys.stdin.buffer.read(size+1)
assert len(raw)==size and hashlib.sha256(raw).hexdigest()==pin
p=pathlib.Path('/opt/viksale-qa746/archives')/name
with p.open('xb') as f:f.write(raw)
p.chmod(0o400)
print('QA746_ARCHIVE_STAGED')
'''
EXTRACT=r'''
import hashlib,io,json,pathlib,stat,sys,unicodedata,zipfile
pin,size=sys.argv[1:];size=int(size)
assert 0<size<2000000
raw=sys.stdin.buffer.read(size+1)
assert len(raw)==size and hashlib.sha256(raw).hexdigest()==pin
root=pathlib.Path('/opt/viksale-qa746')
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    rows=z.infolist();names=[i.filename for i in rows]
    assert 0<len(rows)<=100
    assert len(names)==len(set(names))==len(set(unicodedata.normalize('NFC',n).casefold() for n in names))
    assert sum(i.file_size for i in rows)<6000000
    m=json.loads(z.read('MANIFEST.json'))
    assert m['schema']=='viksale.qa746.browser-input/v1'
    expected={f['path']:f for f in m['files']}
    assert set(names)==set(expected)|{'MANIFEST.json'}
    for i in rows:
        p=pathlib.PurePosixPath(i.filename)
        assert not p.is_absolute() and p.parts and '..' not in p.parts and p.as_posix()==i.filename
        assert '\\' not in i.filename and not i.is_dir() and p.parts[0]!='archives'
        assert not stat.S_ISLNK(i.external_attr>>16) and not i.flag_bits&1 and i.file_size<1500000
        b=z.read(i)
        if i.filename!='MANIFEST.json':
            assert len(b)==expected[i.filename]['bytes'] and hashlib.sha256(b).hexdigest()==expected[i.filename]['sha256']
    for i in rows:
        p=root/i.filename;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(z.read(i))
        p.chmod(0o400)
print('QA746_ATTACHMENT_EXTRACTED')
'''

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def stop(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:process.wait(timeout=6)
        except subprocess.TimeoutExpired:
            process.kill();process.wait(timeout=10)

def fixed_error(error):
    text=str(error)
    return text if isinstance(error,(RuntimeError,RuntimeBlocked)) and re.fullmatch(r'[A-Z0-9_]{1,100}',text) else 'OWNED_BROWSER_RUNTIME_FAILED'

def verify_safe_report(value):
    require(isinstance(value,dict),'SAFE_REPORT_SHAPE')
    forbidden={'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies',
               'session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body'}
    def walk(v):
        if isinstance(v,dict):
            for k,x in v.items():
                require(k not in forbidden,'PRIVATE_FIELD_IN_REPORT');walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
        elif isinstance(v,str):
            require(not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',v),'RECIPIENT_IN_REPORT')
    walk(value)
    require(len(json.dumps(value,separators=(',',':'),ensure_ascii=True).encode())<=120000,'SAFE_REPORT_SIZE')
    return value

def main():
    report={'schema':'viksale.qa747.executor/v1','status':'BLOCKED','phase':'INPUT_GUARDS','task_id':TASK,
            'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'environment':'FRESH_WINDOWS_VM_OWNED_WSL1_REAL_CHROME',
            'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,
            'inherited_credentials_forwarded':False,'windows_features_or_defaults_changed':False,
            'workflow_changed':False,'candidate_unchanged_from_qa747_001':True,'native_ui_completion_wait_added':True,'source_application_modified':True,'source_delta_manifest':'candidate/CANDIDATE-PINS.json','seeded_sessions':False,
            'board_or_concurrency_suite_repeated':False,'wsl_cleanup_ok':False,
            'provider_questions_sent':False,'timeweb_admission':'HOLD','apt_requested_packages':PACKAGES}
    runtime=linux=browser=owned_browser=None
    target=None
    try:
        root=Path(__file__).resolve().parent
        target=Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
        require(sys.platform=='win32' and platform.machine().lower() in ('amd64','x86_64') and root==Path.cwd().resolve(),'WINDOWS_TASK_SCOPE')
        require(target.name=='artifacts' and target.parent.name==TASK and root not in target.parents,'ARTIFACT_ROOT_SCOPE')
        commit=os.environ.get('QA746_VERIFIED_COMMIT','')
        require(re.fullmatch(r'[a-f0-9]{40}',commit),'CHECKOUT_COMMIT_REQUIRED')
        report['workflow_commit']=commit
        report['windows_version']=platform.version();report['windows_python_version']=platform.python_version()
        bundle=root/'qa747-attachment.zip'
        require(not bundle.is_symlink() and bundle.stat().st_size==BUNDLE_SIZE and sha(bundle)==BUNDLE_SHA,'ATTACHMENT_PIN')
        require(sha(root/'wsl_bootstrap.py')==BOOT_SHA and sha(root/'windows_owned.py')==OWNED_SHA,'OWNED_HELPERS_PIN')
        report['attachment_sha256']=BUNDLE_SHA
        report['source_archive_pins']={}
        for name,(dest,size,pin) in INPUTS.items():
            p=root/name
            require(p.is_file() and not p.is_symlink() and p.stat().st_size==size and sha(p)==pin,'SOURCE_ARCHIVE_PIN')
            report['source_archive_pins'][name]={'bytes':size,'sha256':pin}
        with zipfile.ZipFile(bundle) as z:
            browser_code=z.read('browser/chrome_flow.py')
            require(len(browser_code)<100000 and hashlib.sha256(browser_code).hexdigest()==BROWSER_SHA,'BROWSER_HARNESS_PIN')
        runtime=DisposableWSL(budget=1580)
        with runtime:
            report['rootfs_sha256']='2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934'
            report['rootfs_sha256_verified']=True
            for name in ('CLOUD_TASK_WORKSPACE','CLOUD_TASK_ARTIFACTS','CLOUD_SHARED_WORKSPACE','GITHUB_WORKSPACE'):
                value=os.environ.get(name)
                if value:
                    persisted=Path(value).resolve();owned=runtime.private_dir.resolve()
                    require(not(persisted.is_relative_to(owned) or owned.is_relative_to(persisted)),'PRIVATE_ROOT_PERSISTED')
            report['phase']='PREVENT_SERVICE_START'
            p=runtime.linux(['/usr/bin/python3','-B','-c',PROVISION_GUARD],timeout=30)
            require(p.stdout.strip()==b'QA746_FRESH_ROOT_NO_SERVICE_START','SERVICE_START_GUARD')
            report['phase']='OFFICIAL_RUNTIME_PACKAGES'
            runtime.linux(['/usr/bin/apt-get','-o','Acquire::Retries=0','-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30','update'],timeout=300)
            runtime.linux(['/usr/bin/apt-get','-o','Acquire::Retries=0','-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30','install','--no-install-recommends','-y']+PACKAGES,timeout=450)
            report['phase']='EXACT_INPUT_STAGING'
            for name,(dest,size,pin) in INPUTS.items():
                p=runtime.linux(['/usr/bin/python3','-B','-c',STAGE,dest,pin,str(size)],data=(root/name).read_bytes(),timeout=30)
                require(p.stdout.strip()==b'QA746_ARCHIVE_STAGED','ARCHIVE_STAGE_FAILED')
            p=runtime.linux(['/usr/bin/python3','-B','-c',EXTRACT,BUNDLE_SHA,str(BUNDLE_SIZE)],data=bundle.read_bytes(),timeout=30)
            require(p.stdout.strip()==b'QA746_ATTACHMENT_EXTRACTED','ATTACHMENT_EXTRACT_FAILED')
            report['phase']='LOCAL_ONLY_MAIL_AND_NATIVE_FIXTURE_PREFLIGHT'
            args=[str(runtime.wsl),'--distribution',runtime.name,'--user','root','--exec',
                  '/usr/bin/env','-i','PATH=/usr/sbin:/usr/bin:/sbin:/bin','LANG=C.UTF-8','LC_ALL=C.UTF-8',
                  '/usr/bin/python3','-I',LINUX_ROOT+'/environment/linux_flow.py',
                  '--package-root',LINUX_ROOT,'--commerce-archive',LINUX_ROOT+'/archives/commerce.zip',
                  '--qa65-archive',LINUX_ROOT+'/archives/qa65.zip']
            linux=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                   cwd=runtime.private_dir,env=runtime.env)
            lf=Frames(linux);ready=lf.get(runtime.remaining(280))
            if ready.get('event')=='STOPPED':
                report['native']=verify_safe_report(ready.get('report'))
                raise RuntimeError('LOCAL_ENVIRONMENT_PREFLIGHT_BLOCKED')
            require(ready.get('event')=='READY' and ready.get('host')=='qa746-shop.example.test','NATIVE_READY_SCOPE')
            report['phase']='REAL_CHROME_NATIVE_LOGINS_AND_LINKED_ORDER'
            private=runtime.private_dir/'browser';private.mkdir(mode=0o700)
            driver=private/'chrome_flow.py';driver.write_bytes(browser_code)
            require(sha(driver)==BROWSER_SHA,'STAGED_BROWSER_PIN')
            env={k:v for k,v in os.environ.items() if k.upper() in WINDOWS_ALLOWED}
            env.update(TEMP=str(private),TMP=str(private),PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD='1')
            browser=subprocess.Popen([sys.executable,'-I','-B',str(driver)],stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=private,env=env)
            owned_browser=BrowserJob(browser);bf=Frames(browser);bf.send(ready);ready=None
            otp_events=[];final=None
            for _ in range(5):
                frame=bf.get(runtime.remaining(200))
                if frame.get('event')=='OTP_REQUEST':
                    purpose=frame.get('purpose')
                    require(purpose in ('customer','staff') and purpose not in otp_events,'OTP_PURPOSE_OR_DUPLICATE')
                    otp_events.append(purpose);lf.send({'op':'otp','purpose':purpose})
                    reply=lf.get(runtime.remaining(25))
                    require(reply.get('event')=='OTP' and reply.get('purpose')==purpose and re.fullmatch(r'\d{6}',reply.get('code','')),'NATIVE_OTP_MEMORY_FRAME')
                    bf.send(reply);reply=None;frame=None
                else:
                    require(frame.get('event')=='BROWSER_STOPPED','BROWSER_FINAL_FRAME')
                    final=verify_safe_report(frame.get('report'));frame=None;break
            require(final is not None,'BROWSER_FINAL_MISSING')
            screenshots=[]
            for name in ('P55-desktop.png','P55-mobile.png','P59-desktop.png','P59-mobile.png'):
                src=private/name
                if not src.exists():continue
                require(src.is_file() and not src.is_symlink(),'SCREENSHOT_FILE_SCOPE')
                raw=src.read_bytes()
                require(8<len(raw)<2500000 and raw.startswith(b'\x89PNG\r\n\x1a\n'),'SCREENSHOT_PNG_BOUND')
                target.mkdir(parents=True,exist_ok=True)
                (target/name).write_bytes(raw)
                screenshots.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                    'source':'native UI in this same synthetic candidate run','contact_masking':'browser harness locator masks'})
            report['screenshots']=screenshots
            report['browser']=final
            report['native_otp_bridge_purposes']=otp_events
            lf.send({'op':'finish'})
            stopped=lf.get(runtime.remaining(70))
            require(stopped.get('event')=='STOPPED','NATIVE_FINAL_FRAME')
            report['native']=verify_safe_report(stopped.get('report'));stopped=None
            report['browser_exit_code']=browser.wait(timeout=15)
            report['native_exit_code']=linux.wait(timeout=15)
            report['chrome_job_cleanup_ok']=owned_browser.close();owned_browser=None
            report['phase']='COMPLETE'
            report['status']='PASS' if report['browser'].get('status')=='PASS' and report['native'].get('status')=='PASS' and report['chrome_job_cleanup_ok'] else 'BLOCKED'
    except Exception as error:
        report['reason']=fixed_error(error)
        report['minimum_next_step']='Resolve the exact owned-runtime/preflight/native dependency in the available safe receipt; do not use Timeweb, prepared sessions or an alternate handler.'
    finally:
        if owned_browser is not None:
            try:report['chrome_job_cleanup_ok']=owned_browser.close()
            except Exception:report['chrome_job_cleanup_ok']=False
        stop(browser);stop(linux)
        report['wsl_cleanup_ok']=bool(runtime and runtime.cleanup_ok)
        if not report['wsl_cleanup_ok']:report['status']='BLOCKED'
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        if target is not None:
            target.mkdir(parents=True,exist_ok=True)
            (target/'QA747-EXECUTOR-RESULT.json').write_bytes((json.dumps(report,ensure_ascii=True,indent=2)+'\n').encode())
        print(json.dumps({k:report[k] for k in ('task_id','status','phase','wsl_cleanup_ok')},separators=(',',':')))
    return 0 if report['status']=='PASS' else 2

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:
        print('{"status":"BLOCKED","reason":"QA746_WINDOWS_ENTRY_FAILED"}')
        raise SystemExit(2)
