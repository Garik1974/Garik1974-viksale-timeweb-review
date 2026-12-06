"""QA7422 workflow bootstrap; exact source embedded in inert workflow template.
Only preinstalled Python/git are used. This source is not executed during QA7422
preparation. Root must verify the installed-antivirus receipt before activation.
"""
import base64, hashlib, json, os, re, shutil, stat, subprocess, sys
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

REPOSITORY='Garik1974/Garik1974-viksale-timeweb-review'
BRANCH='qa74-22-adsrc-20261206-001'
ROOT='reviews/qa74-22-20261206/'
API='https://api.github.com/repos/'+REPOSITORY
PATH='/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
TOKEN=os.environ.get('QA7422_CONTROL_TOKEN','')
ASKPASS=b'#!/usr/bin/python3\nimport os,sys\nprint("x-access-token" if "Username" in sys.argv[1] else os.environ["QA7422_GIT_TOKEN"])\n'
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise RuntimeError('CONTROL_REDIRECT_FORBIDDEN')
def need(ok,why):
    if not ok:raise RuntimeError(why)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def api(path,method='GET',body=None):
    need(path=='' or (path.startswith('/') and '..' not in path),'CONTROL_PATH')
    raw=None if body is None else json.dumps(body,ensure_ascii=True).encode()
    r=Request(API+path,data=raw,method=method,headers={'Accept':'application/vnd.github+json',
        'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28'})
    with build_opener(NoRedirect()).open(r,timeout=30) as f:
        raw=f.read(2000000);need(len(raw)<2000000,'CONTROL_RESPONSE_BOUND')
    return json.loads(raw)
def contents(commit,path):
    need(re.fullmatch('[a-f0-9]{40}',commit) and path.startswith(ROOT)
         and '..' not in path.split('/'),'EVIDENCE_OBJECT_SCOPE')
    obj=api('/contents/'+path+'?ref='+commit)
    need(obj.get('encoding')=='base64' and obj.get('type')=='file','EVIDENCE_FORMAT')
    raw=base64.b64decode(obj['content'],validate=False)
    need(len(raw)==obj['size'] and len(raw)<1000000,'EVIDENCE_BOUND')
    return raw
def safe_reason(e):
    return str(e) if isinstance(e,RuntimeError) and re.fullmatch('[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_BOOTSTRAP_FAILURE'
def main():
    control=None;checkout=None;control_identity=None
    report={'schema':'qa7422.bootstrap/v1','status':'BLOCKED','entry_calls':0,
        'checkout_created':False,'installations':0,'dependency_downloads':0,'Timeweb':'HOLD'}
    try:
        need(TOKEN and os.environ.get('GITHUB_ACTIONS')=='true'
             and os.environ.get('GITHUB_REPOSITORY')==REPOSITORY
             and os.environ.get('GITHUB_REF')=='refs/heads/'+BRANCH
             and os.environ.get('GITHUB_EVENT_NAME')=='push'
             and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','EXACT_PRIVATE_BRANCH_FIRST_ATTEMPT')
        commit=os.environ.get('GITHUB_SHA','');run_id=os.environ.get('GITHUB_RUN_ID','')
        need(re.fullmatch('[a-f0-9]{40}',commit) and re.fullmatch('[0-9]{1,20}',run_id),'RUN_IDENTITY')
        need(api('').get('private') is True,'REPOSITORY_NOT_PRIVATE')
        need(api('/git/ref/heads/'+BRANCH)['object']['sha']==commit,'BRANCH_MOVED_BEFORE_CHECKOUT')
        activation=json.loads(contents(commit,ROOT+'activation/ACTIVATE.json'))
        need(activation.get('schema')=='qa7422.activation/v1'
             and activation.get('execution_authorized') is True
             and activation.get('owner_authorization')=='Разрешаю ADSRC'
             and activation.get('branch')==BRANCH,'ACTIVATION_NOT_AUTHORIZED')
        avraw=contents(activation['antivirus_receipt_commit'],activation['antivirus_receipt_path'])
        need(digest(avraw)==activation['antivirus_receipt_sha256'],'AV_RECEIPT_PIN')
        av=json.loads(avraw)
        need(av.get('status')=='CLEAN' and av.get('scope')=='FIXED_EXECUTABLE_SOURCE_AND_ARCHIVE_MEMBERS'
             and av.get('all_inventory_files_scanned') is True
             and av.get('scan',{}).get('completed') is True
             and type(av.get('scan',{}).get('exit_code')) is int
             and av['scan']['exit_code']==0
             and type(av.get('scan',{}).get('threats')) is int
             and av['scan']['threats']==0
             and all(type(av.get('scan',{}).get(k)) is int and av['scan'][k]==0
                     for k in ('suspicious','skipped','errors'))
             and av.get('scanner',{}).get('installed') is True
             and av.get('exclusions')==[] and av.get('uncovered_active_executable_sources')==[],
             'CONFIRMED_ANTIVIRUS_SCAN_REQUIRED')
        ws=Path(os.environ['GITHUB_WORKSPACE'])
        need(ws.is_absolute() and ws.resolve(strict=True)==ws,'WORKSPACE_CANONICAL')
        for p in [Path('/'),*reversed(ws.parents[:-1]),ws]:
            s=p.lstat()
            need(stat.S_ISDIR(s.st_mode) and not p.is_symlink() and s.st_uid in (0,os.geteuid())
                 and stat.S_IMODE(s.st_mode)&0o022==0,'WORKSPACE_ANCESTOR_OWNER_MODE')
        need(os.geteuid()>0 and ws.stat().st_uid==os.geteuid(),'NONROOT_WORKSPACE_OWNER')
        os.umask(0o077)
        control=ws/('qa7422-owned-'+run_id+'-a1')
        control.mkdir(mode=0o700)
        c=control.stat();control_identity=(c.st_dev,c.st_ino,c.st_uid,c.st_gid,stat.S_IMODE(c.st_mode))
        checkout=control/'repo';checkout.mkdir(mode=0o700)
        askpass=control/'git-askpass'
        fd=os.open(askpass,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o700)
        with os.fdopen(fd,'wb') as f:f.write(ASKPASS)
        git_env={'PATH':PATH,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1',
                 'GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_ASKPASS':str(askpass),
                 'QA7422_GIT_TOKEN':TOKEN}
        commands=[['git','init','--quiet',str(checkout)],
            ['git','-C',str(checkout),'remote','add','origin','https://github.com/'+REPOSITORY+'.git'],
            ['git','-C',str(checkout),'-c','credential.helper=','-c','core.hooksPath=/dev/null',
             'fetch','--no-tags','--recurse-submodules=no','origin',commit],
            ['git','-C',str(checkout),'-c','core.hooksPath=/dev/null','checkout','--detach','--force',commit]]
        try:
            for cmd in commands:
                p=subprocess.run(cmd,env=git_env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL,timeout=120)
                need(p.returncode==0,'SOURCE_CHECKOUT_FAILED')
        finally:
            need(askpass.is_file() and not askpass.is_symlink()
                 and askpass.stat().st_uid==os.geteuid() and askpass.read_bytes()==ASKPASS,
                 'ASKPASS_IDENTITY')
            askpass.unlink()
            git_env.pop('QA7422_GIT_TOKEN',None)
        report['checkout_created']=True
        env={k:os.environ[k] for k in ('GITHUB_ACTIONS','GITHUB_REPOSITORY','GITHUB_REF',
            'GITHUB_EVENT_NAME','GITHUB_SHA','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT',
            'ImageOS','ImageVersion','RUNNER_OS','RUNNER_ARCH') if k in os.environ}
        env.update(PATH=PATH,LANG='C.UTF-8',LC_ALL='C.UTF-8',PYTHONDONTWRITEBYTECODE='1',
                   QA7422_CONTROL_TOKEN=TOKEN)
        caller=checkout/ROOT/'caller/caller.py'
        pins_raw=(checkout/ROOT/'caller/CALLER-FILES.json').read_bytes()
        need(digest(pins_raw)==activation['caller_files_sha256'],'CALLER_FILES_PIN')
        pins=json.loads(pins_raw)
        row=next(x for x in pins['files'] if x['path']==ROOT+'caller/caller.py')
        need(caller.is_file() and not caller.is_symlink()
             and digest(caller.read_bytes())==row['sha256'],'CALLER_SOURCE_PIN')
        # No retry, no timeout-kill of the accepted entry. Its own bounded
        # coordinator/cleanup controls remain authoritative; job hard timeout
        # is reported as BLOCKED without claiming cleanup if receipts are absent.
        p=subprocess.run(['/usr/bin/python3','-I','-B',str(caller)],cwd=checkout,env=env,
                         stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        need(len(p.stdout)<4000,'CALLER_STDOUT_BOUND')
        projected=json.loads(p.stdout)
        need(set(projected)<=set(('status','reason','entry_calls','published_commit','cleanup_confirmed'))
             and projected.get('status') in ('PASS','FAIL','BLOCKED'),'CALLER_STDOUT_SCHEMA')
        report.update(projected);report['caller_exit']=p.returncode
        need(p.returncode=={'PASS':0,'FAIL':1,'BLOCKED':2}[report['status']],'CALLER_EXIT_MISMATCH')
        if projected.get('cleanup_confirmed') is True:
            need(shutil.rmtree.avoids_symlink_attacks and control.is_dir() and not control.is_symlink()
                 and (control.stat().st_dev,control.stat().st_ino,control.stat().st_uid,control.stat().st_gid,
                      stat.S_IMODE(control.stat().st_mode))==control_identity,
                 'CONTROL_CLEANUP_IDENTITY')
            shutil.rmtree(control)
            report['owned_checkout_removed']=not control.exists()
        else:report['owned_checkout_retained']=True
    except Exception as e:
        report['status']='BLOCKED';report['reason']=safe_reason(e)
        if control is not None:report['owned_checkout_retained']=True
    if report.get('published_commit'):
        try:
            need(api('/git/ref/heads/'+BRANCH)['object']['sha']==report['published_commit'],
                 'BRANCH_MOVED_BEFORE_BOOTSTRAP_RECEIPT')
            target=ROOT+'execution/run-'+os.environ['GITHUB_RUN_ID']+'-attempt-1/QA7422-BOOTSTRAP.json'
            raw=(json.dumps(report,ensure_ascii=True,indent=2)+'\n').encode()
            saved=api('/contents/'+target,'PUT',{'branch':BRANCH,
                'message':'QA74-22 own checkout cleanup receipt; no rerun',
                'content':base64.b64encode(raw).decode()})
            report['bootstrap_receipt_commit']=saved['commit']['sha']
        except Exception as e:
            report['status']='BLOCKED';report['receipt_reason']=safe_reason(e)
    print(json.dumps(report,ensure_ascii=True))
    return {'PASS':0,'FAIL':1,'BLOCKED':2}[report['status']]
if __name__=='__main__':raise SystemExit(main())
