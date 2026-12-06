"""QA7421 private ADSRC entry. Parked request refuses before allocating a runtime.

This file is inert repository content. No workflow, trigger, queue or publisher
is supplied. A separate owner authorization and independent acceptance are
mandatory before a future caller may explicitly invoke this entry.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import stat
import subprocess
import sys

PACKAGE=Path(__file__).resolve().parent
REPO=PACKAGE.parents[2]
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
     'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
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

def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def reason(error):
    return str(error) if isinstance(error,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(error)) else 'BOUNDED_ENTRY_FAILURE'
def validate_checkout_chain():
    need(REPO.is_absolute() and PACKAGE.is_relative_to(REPO),'CHECKOUT_PACKAGE_SCOPE')
    current=Path('/')
    chain=[current]
    for part in PACKAGE.parts[1:]:
        current=current/part;chain.append(current)
    for path in chain:
        value=path.lstat()
        need(stat.S_ISDIR(value.st_mode) and not path.is_symlink() and path.resolve(strict=True)==path
             and value.st_uid in (0,os.geteuid()) and stat.S_IMODE(value.st_mode)&0o022==0,
             'CHECKOUT_ANCESTOR_OWNER_MODE_OR_SYMLINK')
    need(REPO.stat().st_uid==os.geteuid() and PACKAGE.stat().st_uid==os.geteuid(),
         'CHECKOUT_AND_PACKAGE_CALLER_OWNER')
def group_receipt(pid):
    rows=[];uncertain=False
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():continue
        try:
            fields=(path/'stat').read_text().split(') ',1)[1].split()
            if int(fields[2])==pid and int(fields[3])==pid and fields[0]!='Z':
                rows.append({'pid':int(path.name),'start_ticks':fields[19],'uid':path.stat().st_uid})
        except (FileNotFoundError,ProcessLookupError):pass
        except (PermissionError,OSError,ValueError,IndexError):uncertain=True
    return {'created_group':pid,'live_members':rows,'scan_permission_unknown':uncertain,
            'does_not_cover_detached_worker_groups':True}
def read_file(relative,maximum=4000000):
    p=PurePosixPath(relative)
    need(not p.is_absolute() and p.as_posix()==relative and '..' not in p.parts
         and chr(92) not in relative,'ENTRY_INPUT_PATH')
    current=PACKAGE
    for part in p.parts:
        current=current/part
        need(not current.is_symlink() and current.resolve(strict=True)==current,'ENTRY_INPUT_CANONICAL')
    value=current.lstat()
    need(stat.S_ISREG(value.st_mode) and value.st_uid==os.geteuid()
         and stat.S_IMODE(value.st_mode)&0o022==0 and 0<value.st_size<=maximum,
         'ENTRY_INPUT_OWNER_MODE_BOUND')
    fd=os.open(current,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        opened=os.fstat(stream.fileno())
        need((opened.st_dev,opened.st_ino,opened.st_size)==(value.st_dev,value.st_ino,value.st_size),
             'ENTRY_INPUT_IDENTITY')
        raw=stream.read(maximum+1)
    need(len(raw)==value.st_size,'ENTRY_INPUT_LENGTH')
    return raw
def run(argv,timeout=15):
    p=subprocess.run(argv,cwd=REPO,env=ENV,stdin=subprocess.DEVNULL,
                     stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout)
    need(p.returncode==0 and len(p.stdout)<=20000,'VERSION_OR_GIT_COMMAND_FAILED')
    return p.stdout.decode('utf-8','strict').strip()
def git_content(commit,path,maximum):
    need(re.fullmatch(r'[a-f0-9]{40}',commit) and path.startswith('reviews/qa74-21-20261206/'),
         'ACCEPTANCE_GIT_OBJECT_SCOPE')
    p=subprocess.run(['git','show',commit+':'+path],cwd=REPO,env=ENV,
                     stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=15)
    need(p.returncode==0 and 0<len(p.stdout)<=maximum,'ACCEPTANCE_GIT_OBJECT_UNAVAILABLE')
    return p.stdout
def component_paths():
    paths={'php_cli':'/usr/bin/php8.3','php_cgi':'/usr/bin/php-cgi8.3',
           'mysql':'/usr/bin/mysql','mysqld':'/usr/sbin/mysqld','openssl':'/usr/bin/openssl',
           'chrome':'/usr/bin/google-chrome','chromedriver':'/usr/bin/chromedriver',
           'python':'/usr/bin/python3','sudo':'/usr/bin/sudo','unshare':'/usr/bin/unshare',
           'Xvfb':'/usr/bin/Xvfb','xvfb-run':'/usr/bin/xvfb-run','xauth':'/usr/bin/xauth',
           'ip':shutil.which('ip',path=ENV['PATH']) or ''}
    for name,value in paths.items():
        path=Path(value)
        need(value and path.is_absolute() and path.is_file() and os.access(path,os.X_OK),
             'EXISTING_COMPONENT_MISSING')
        # Installed alternatives may be symlinks; canonical target and all
        # ancestors must belong to root and be non-group/world-writable.
        resolved=path.resolve(strict=True)
        for ancestor in [Path('/'),*reversed(resolved.parents[:-1]),resolved]:
            s=ancestor.lstat()
            need(not ancestor.is_symlink() and s.st_uid==0
                 and stat.S_IMODE(s.st_mode)&0o022==0,'INSTALLED_COMPONENT_UNTRUSTED')
    return paths
def snapshot(pid):
    raw=(Path('/proc')/str(pid)/'stat').read_text()
    fields=raw.split(') ',1)[1].split()
    return {'pid':pid,'start_ticks':fields[19],'pgrp':int(fields[2]),'session':int(fields[3]),
            'uid':(Path('/proc')/str(pid)).stat().st_uid}
def stop_group(process,identity,which):
    if process.poll() is not None:return {'requested':False,'already_reaped':True}
    need(identity['pid']==identity['pgrp']==identity['session'],'ENTRY_CREATED_PROCESS_GROUP')
    # Only the group created by this entry, guarded by PID/start time. No
    # name-based process killing and no host-wide cleanup.
    code=("import os,sys,signal; p=int(sys.argv[1]); "
          "f=open('/proc/'+str(p)+'/stat').read().split(') ',1)[1].split(); "
          "assert f[19]==sys.argv[2] and int(f[2])==p and int(f[3])==p and os.stat('/proc/'+str(p)).st_uid==int(sys.argv[4]); "
          "os.killpg(p,int(sys.argv[3]))")
    sig=signal.SIGTERM if which=='TERM' else signal.SIGKILL
    command=[ '/usr/bin/sudo','-n','/usr/bin/env','-i','PATH='+ENV['PATH'],
              '/usr/bin/python3','-I','-B','-c',code,str(process.pid),identity['start_ticks'],str(int(sig)),str(identity['uid'])]
    p=subprocess.run(command,cwd=REPO,env=ENV,stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
    return {'requested':True,'signal':which,'identity_guard_exit':p.returncode,
            'scope':'ENTRY_CREATED_SUDO_WRAPPER_GROUP_OUTSIDE_WORKER_NAMESPACE',
            'guards':['PID','start_ticks','PGRP','SID','UID']}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--request',default='FUTURE-REQUEST.json')
    args=parser.parse_args()
    report={'schema':'viksale.qa7421.private-entry/v1','status':'BLOCKED','started_utc':now(),
            'installations':0,'downloads':0,'diagnostics_repeated':False,'runtime_launches':0,
            'Timeweb':'HOLD','external_delivery':False,'automatic_publisher':False}
    out=None;process=None;identity=None;execution=None
    try:
        need(PACKAGE==REPO/'reviews/qa74-21-20261206/package'
             and PACKAGE.resolve(strict=True)==PACKAGE,'PRIVATE_PACKAGE_LOCATION')
        validate_checkout_chain()
        need(args.request=='FUTURE-REQUEST.json','STATIC_REQUEST_LOCATION')
        raw=read_file(args.request,20000)
        request=json.loads(raw)
        need(request.get('schema')=='viksale.qa7421.future-adsrc-request/v1','REQUEST_SCHEMA')
        # Deliberately first: no versions, directories, services, SQL or browser
        # may be touched by the QA74-21 parked request.
        need(request.get('execution_authorized') is True
             and request.get('owner_approved') is True,'REQUEST_PARKED_NO_EXECUTION')
        need(request.get('repository')=='Garik1974/Garik1974-viksale-timeweb-review'
             and request.get('repository_visibility')=='private','PRIVATE_REPOSITORY_ONLY')
        need(os.environ.get('GITHUB_ACTIONS')=='true'
             and os.environ.get('GITHUB_REPOSITORY')==request['repository']
             and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','PRIVATE_FIRST_ACTIONS_ATTEMPT_ONLY')
        need(os.geteuid()>0 and os.getegid()>0,'ORIGINAL_NONROOT_CALLER_REQUIRED')
        for field in ('accepted_package_commit','independent_review_commit'):
            need(re.fullmatch(r'[a-f0-9]{40}',request.get(field) or ''),'ACCEPTANCE_COMMIT_REQUIRED')
        need(request.get('selected_cases')==[{'case':'ADSRC-01','variant':'native-publication-to-p59'}]
             and request.get('scenario_limit')==1 and request.get('publication_limit')==1
             and request.get('multipart_limit')==1 and request.get('retry_count')==0,'EXACT_ONE_SCENARIO')
        need(re.fullmatch(r'qa7421-adsrc-[a-z0-9-]{1,60}',request.get('request_id','')),'REQUEST_ID')
        manifest_raw=read_file('MANIFEST.json',200000)
        need(sha(manifest_raw)==request.get('manifest_sha256'),'MANIFEST_REQUEST_PIN')
        manifest=json.loads(manifest_raw)
        need(manifest['schema']=='viksale.qa7421.private-adsrc-package/v1','MANIFEST_SCHEMA')
        for row in manifest['package_files']:
            body=read_file(row['path'])
            need(len(body)==row['bytes'] and sha(body)==row['sha256']
                 and hashlib.sha1(b'blob '+str(len(body)).encode()+bytes([0])+body).hexdigest()==row['git_blob'],
                 'PACKAGE_INPUT_PIN')
        need(manifest['runtime']['image']==PINNED_IMAGE
             and {key:os.environ.get(key) for key in PINNED_IMAGE}==PINNED_IMAGE
             and sys.version.split()[0]=='3.12.3','PINNED_IMAGE_OR_PYTHON_MISMATCH')
        need(hasattr(os,'pidfd_open') and hasattr(signal,'pidfd_send_signal'),'PIDFD_CLEANUP_SUPPORT_REQUIRED')
        actual_image={key:os.environ[key] for key in PINNED_IMAGE}
        paths=component_paths()
        report['existing_component_versions']={}
        for name,expected in PINNED_COMPONENT_VERSIONS.items():
            value=run([paths[name],'version' if name=='openssl' else '--version']).splitlines()[0]
            need(value==expected,'EXISTING_COMPONENT_VERSION_MISMATCH')
            report['existing_component_versions'][name]=value
        commit=run(['git','rev-parse','HEAD'])
        need(re.fullmatch(r'[a-f0-9]{40}',commit) and commit==os.environ.get('GITHUB_SHA'),'CHECKOUT_SHA')
        run(['git','merge-base','--is-ancestor',request['accepted_package_commit'],commit])
        run(['git','merge-base','--is-ancestor',request['independent_review_commit'],commit])
        accepted_manifest=git_content(request['accepted_package_commit'],
            'reviews/qa74-21-20261206/package/MANIFEST.json',200000)
        need(accepted_manifest==manifest_raw and sha(accepted_manifest)==request['manifest_sha256'],
             'ACCEPTED_COMMIT_MANIFEST_MISMATCH')
        acceptance_raw=git_content(request['independent_review_commit'],
            'reviews/qa74-21-20261206/safety-review/ACCEPTANCE.json',100000)
        acceptance=json.loads(acceptance_raw)
        need(acceptance.get('schema')=='qa7421.independent-acceptance/v1'
             and acceptance.get('status')=='PASS' and acceptance.get('scope')=='STATIC_PACKAGE_ONLY'
             and acceptance.get('accepted_package_commit')==request['accepted_package_commit']
             and acceptance.get('accepted_manifest_sha256')==request['manifest_sha256']
             and acceptance.get('execution_authorized') is False
             and type(acceptance.get('runtime_executions')) is int
             and acceptance['runtime_executions']==0,'INDEPENDENT_ACCEPTANCE_NOT_EXACT_STATIC_PASS')
        report['acceptance']={'package_commit':request['accepted_package_commit'],
            'review_commit':request['independent_review_commit'],'acceptance_sha256':sha(acceptance_raw),
            'exact_manifest_and_review_verified':True,'static_acceptance_is_not_execution_authorization':True}
        parent=REPO/'reviews/qa74-21-20261206/future-results'
        if not parent.exists():parent.mkdir(mode=0o700)
        need(parent.resolve(strict=True)==parent and not parent.is_symlink()
             and parent.stat().st_uid==os.geteuid() and stat.S_IMODE(parent.stat().st_mode)==0o700,
             'PRIVATE_OUTPUT_PARENT')
        out=parent/request['request_id']
        need(not out.exists() and not out.is_symlink(),'REQUEST_ALREADY_HAS_OUTPUT_NO_RETRY')
        out.mkdir(mode=0o700)
        report.update(request_id=request['request_id'],checkout_commit=commit,
                      manifest_sha256=sha(manifest_raw),image=actual_image)
        cmd=[paths['sudo'],'-n','/usr/bin/env','-i',
             *[key+'='+value for key,value in {**ENV,**actual_image}.items()],
             paths['unshare'],'--net',paths['python'],'-I','-B',str(PACKAGE/'coordinator.py'),
             '--repo',str(REPO),'--package',str(PACKAGE),'--out',str(out),
             '--manifest-sha256',sha(manifest_raw),'--commit',commit,
             '--outer-netns',os.readlink('/proc/self/ns/net'),'--ip',paths['ip'],
             '--chrome',paths['chrome'],'--chromedriver',paths['chromedriver'],'--xvfb-run',paths['xvfb-run'],
             '--owner-uid',str(os.geteuid()),'--owner-gid',str(os.getegid())]
        process=subprocess.Popen(cmd,cwd=REPO,env=ENV,stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
        report['runtime_launches']=1
        identity=snapshot(process.pid)
        need(identity['pgrp']==identity['session']==process.pid,'ENTRY_GROUP_IDENTITY')
        try:
            stdout,_=process.communicate(timeout=720)
        except subprocess.TimeoutExpired:
            report['timeout']=True
            report.setdefault('stop_receipts',[]).append(stop_group(process,identity,'TERM'))
            try:stdout,_=process.communicate(timeout=45)
            except subprocess.TimeoutExpired:
                report['stop_receipts'].append(stop_group(process,identity,'KILL'))
                stdout,_=process.communicate(timeout=10)
        need(len(stdout)<=4096,'ENTRY_STDOUT_BOUND')
        primary=out/'QA7421-EXECUTION.json'
        if not primary.is_file():
            try:diagnostic=json.loads(stdout)
            except (ValueError,TypeError):diagnostic=None
            if (isinstance(diagnostic,dict) and set(diagnostic)<=set(('status','reason','phase'))
                and diagnostic.get('status')=='BLOCKED' and diagnostic.get('phase')=='PRE_RECEIPT'
                and isinstance(diagnostic.get('reason'),str)
                and re.fullmatch(r'[A-Z0-9_]{1,100}',diagnostic['reason'])):
                report['coordinator_bounded_diagnostic']=diagnostic
                raise RuntimeError(diagnostic['reason'])
        need(primary.is_file() and not primary.is_symlink() and primary.stat().st_uid==os.geteuid(),
             'OWNED_EXECUTION_RECEIPT_REQUIRED')
        body=primary.read_bytes()
        need(len(body)<200000,'EXECUTION_RECEIPT_BOUND')
        execution=json.loads(body)
        report['primary']={'path':primary.name,'bytes':len(body),'sha256':sha(body),
                           'status':execution.get('status'),'exit_code':process.returncode}
        need(execution.get('checkout_commit')==commit
             and execution.get('package_manifest_sha256')==sha(manifest_raw),'EXECUTION_RECEIPT_PINS')
        need(not report.get('timeout') and process.returncode=={'PASS':0,'FAIL':1,'BLOCKED':2}.get(execution.get('status')),
             'EXECUTION_STATUS_EXIT_OR_TIMEOUT')
        report['status']=execution['status']
    except Exception as error:
        report['reason']=reason(error)
    finally:
        if process is not None and process.poll() is None:
            try:
                if identity is not None:report.setdefault('stop_receipts',[]).append(stop_group(process,identity,'TERM'))
                process.wait(timeout=45)
            except Exception:
                report['cleanup_scope']='UNKNOWN_RETAIN_OWNED_PATHS_FOR_RECEIPT'
                report['status']='BLOCKED'
        if process is not None:
            report['created_process_group_after']=group_receipt(process.pid)
            if identity is None or report['created_process_group_after']['live_members'] or report['created_process_group_after']['scan_permission_unknown']:
                report['cleanup_scope']='UNKNOWN_RETAIN_OWNED_PATHS_FOR_RECEIPT'
                report['status']='BLOCKED'
            report['namespace_cleanup_confirmed']=bool(execution and
                execution.get('final_namespace_cleanup',{}).get('remaining_processes')==0
                and not execution.get('final_namespace_cleanup',{}).get('identity_failures')
                and execution.get('owned_package_removed') is True)
            if not report['namespace_cleanup_confirmed']:
                report['cleanup_scope']='UNKNOWN_RETAIN_OWNED_PATHS_FOR_RECEIPT'
                report['status']='BLOCKED'
        report['child_reaped']=process is None or process.poll() is not None
        if not report['child_reaped']:report['status']='BLOCKED'
        report['finished_utc']=now()
        if out is not None and out.is_dir() and not out.is_symlink():
            path=out/'QA7421-ENTRY.json'
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'w') as stream:stream.write(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
        print(json.dumps({'status':report['status'],'reason':report.get('reason'),
                          'runtime_launches':report['runtime_launches'],'new_diagnostic_runs':0}))
    return {'PASS':0,'FAIL':1,'BLOCKED':2}[report['status']]
if __name__=='__main__':raise SystemExit(main())
