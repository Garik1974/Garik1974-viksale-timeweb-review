"""QA7422 single-use private caller. Preparation does not execute this file.
The accepted QA7421 package, manifest and Git request remain unchanged.
"""
import base64, hashlib, json, os, re, stat, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

REPOSITORY='Garik1974/Garik1974-viksale-timeweb-review'
BRANCH='qa74-22-adsrc-20261206-001'
ROOT='reviews/qa74-22-20261206/'
PACKAGE_ROOT='reviews/qa74-21-20261206/package/'
PACKAGE_COMMIT='7e81ebe21901c57f88ad105d83c39564930d59bd'
REVIEW_COMMIT='306853ce38cafbdbe42bf1355637f7e191c701b5'
BASE_COMMIT='d934e304c0d1443e8f12bfe553c3606ac7bd3d9b'
MANIFEST_SHA='df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202'
PARKED_SHA='7ab7887b6ab2c4da5be5220459c744976f7f40906ec6542c20d30adb4ba63065'
REQUEST_ID='qa7421-adsrc-qa7422-001'
CLAIM=ROOT+'execution/ATTEMPT-CLAIM.json'
API='https://api.github.com/repos/'+REPOSITORY
TOKEN=os.environ.get('QA7422_CONTROL_TOKEN','')
REPO=Path(__file__).resolve().parents[3]
ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
     'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1',
     'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'}
IMAGE={'ImageOS':'ubuntu24','ImageVersion':'20261129.29.1','RUNNER_OS':'Linux','RUNNER_ARCH':'X64'}
ALLOW={'QA7421-ENTRY.json','QA7421-EXECUTION.json','adsrc/QA7417-ADSRC.json',
       'adsrc/ADSRC-NATIVE-RESULT.json','adsrc/ADSRC-source-card-before.png',
       'adsrc/ADSRC-source-card-after.png','adsrc/ADSRC-source-card-readiness-before.png',
       'adsrc/ADSRC-source-card-readiness-after.png'}
PRIVATE={'otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies',
         'session_id','session_data','session_token','authorization','csrf','headers',
         'request_body','response_body','receiver_token','VS_STAT_KEY','VS_DASH_SALT','net_h'}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise RuntimeError('CONTROL_REDIRECT_FORBIDDEN')
def need(ok,why):
    if not ok:raise RuntimeError(why)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def bounded(e):
    return str(e) if isinstance(e,RuntimeError) and re.fullmatch('[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_CALLER_FAILURE'
def api(path,method='GET',body=None):
    need(path=='' or (path.startswith('/') and '..' not in path),'CONTROL_API_PATH')
    raw=None if body is None else json.dumps(body,ensure_ascii=True).encode()
    req=Request(API+path,data=raw,method=method,headers={'Accept':'application/vnd.github+json',
        'Content-Type':'application/json','Authorization':'Bearer '+TOKEN,'X-GitHub-Api-Version':'2022-11-28'})
    try:
        with build_opener(NoRedirect()).open(req,timeout=30) as f:
            value=f.read(3000000);need(len(value)<3000000,'CONTROL_RESPONSE_BOUND')
        return json.loads(value)
    except HTTPError as e:
        if e.code==404:return {'_not_found':True}
        raise RuntimeError('CONTROL_HTTP_'+str(e.code)) from None
def git(argv,limit=4000000):
    p=subprocess.run(['git',*argv],cwd=REPO,env=ENV,stdin=subprocess.DEVNULL,
                     stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20)
    need(p.returncode==0 and len(p.stdout)<=limit,'GIT_OBJECT_CHECK_FAILED')
    return p.stdout
def read(relative,maximum=4000000):
    p=PurePosixPath(relative)
    need(not p.is_absolute() and p.as_posix()==relative and '..' not in p.parts
         and chr(92) not in relative,'LOCAL_INPUT_SCOPE')
    current=REPO
    for part in p.parts:
        current=current/part
        need(not current.is_symlink() and current.resolve(strict=True)==current,'LOCAL_INPUT_CANONICAL')
    st=current.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid==os.geteuid()
         and stat.S_IMODE(st.st_mode)&0o022==0 and 0<st.st_size<=maximum,'LOCAL_INPUT_OWNER_BOUND')
    fd=os.open(current,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        opened=os.fstat(f.fileno())
        need((opened.st_dev,opened.st_ino,opened.st_size)==(st.st_dev,st.st_ino,st.st_size),'LOCAL_INPUT_IDENTITY')
        raw=f.read(maximum+1)
    need(len(raw)==st.st_size,'LOCAL_INPUT_LENGTH')
    return raw
def immutable(commit,path,expected,as_json=True):
    need(re.fullmatch('[a-f0-9]{40}',commit) and path.startswith(ROOT)
         and '..' not in path.split('/') and re.fullmatch('[a-f0-9]{64}',expected),'EVIDENCE_PIN')
    body=git(['show',commit+':'+path],1000000)
    need(digest(body)==expected,'EVIDENCE_DIGEST')
    return json.loads(body) if as_json else body
def safe_json(value):
    if isinstance(value,dict):
        return not any(k in PRIVATE for k in value) and all(safe_json(v) for v in value.values())
    if isinstance(value,list):return all(safe_json(v) for v in value)
    return value is None or isinstance(value,(str,int,float,bool))
def replace_request(expected,replacement):
    target=REPO/PACKAGE_ROOT/'FUTURE-REQUEST.json'
    need(read(PACKAGE_ROOT+'FUTURE-REQUEST.json')==expected,'RUNTIME_REQUEST_CHANGED')
    tmp=target.parent/'QA7422-OWNED-REQUEST.tmp'
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(replacement);f.flush();os.fsync(f.fileno())
    need(read(PACKAGE_ROOT+'FUTURE-REQUEST.json')==expected,'RUNTIME_REQUEST_RACE')
    os.replace(tmp,target)
    need(read(PACKAGE_ROOT+'FUTURE-REQUEST.json')==replacement,'RUNTIME_REQUEST_WRITE')
def publish(parent,files):
    need(re.fullmatch('[a-f0-9]{40}',parent),'PUBLISH_PARENT')
    need(api('/git/ref/heads/'+BRANCH)['object']['sha']==parent,'BRANCH_MOVED_BEFORE_RESULT')
    commit=api('/git/commits/'+parent);tree=[]
    for path,raw in sorted(files.items()):
        need(path.startswith(ROOT+'execution/run-') and len(raw)<=1000000,'RESULT_PATH_BOUND')
        result=api('/git/blobs','POST',{'content':base64.b64encode(raw).decode(),'encoding':'base64'})
        tree.append({'path':path,'mode':'100644','type':'blob','sha':result['sha']})
    value=api('/git/trees','POST',{'base_tree':commit['tree']['sha'],'tree':tree})
    new=api('/git/commits','POST',{'message':'QA74-22 bounded ADSRC evidence; no retry',
        'tree':value['sha'],'parents':[parent]})
    # force=false rejects a concurrent divergent head; no retry or force push.
    api('/git/refs/heads/'+BRANCH,'PATCH',{'sha':new['sha'],'force':False})
    need(api('/git/ref/heads/'+BRANCH)['object']['sha']==new['sha'],'RESULT_REF_READBACK')
    return new['sha']
def main():
    report={'schema':'qa7422.caller-result/v1','status':'BLOCKED','started_utc':now(),
        'entry_calls':0,'claim_created':False,'original_request_restored':False,
        'runtime_cleanup_confirmed':False,'installations':0,'diagnostics_repeated':False,'Timeweb':'HOLD'}
    files={};claim_commit=None;original=None;replacement=None;request_changed=False
    head=os.environ.get('GITHUB_SHA','');run_id=os.environ.get('GITHUB_RUN_ID','')
    target=ROOT+'execution/run-'+run_id+'-attempt-1/'
    may_publish=False
    try:
        need(TOKEN and os.environ.get('GITHUB_ACTIONS')=='true'
             and os.environ.get('GITHUB_REPOSITORY')==REPOSITORY
             and os.environ.get('GITHUB_REF')=='refs/heads/'+BRANCH
             and os.environ.get('GITHUB_EVENT_NAME')=='push'
             and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
             and re.fullmatch('[0-9]{1,20}',run_id) and re.fullmatch('[a-f0-9]{40}',head),
             'EXACT_FIRST_PRIVATE_BRANCH_RUN')
        need(api('').get('private') is True,'REPOSITORY_NOT_PRIVATE')
        need(git(['rev-parse','HEAD'],100).decode().strip()==head,'CHECKOUT_SHA')
        need(api('/git/ref/heads/'+BRANCH)['object']['sha']==head,'BRANCH_MOVED')
        may_publish=True
        a=json.loads(read(ROOT+'activation/ACTIVATE.json',20000))
        need(a.get('schema')=='qa7422.activation/v1' and a.get('execution_authorized') is True
             and a.get('owner_authorization')=='Разрешаю ADSRC' and a.get('branch')==BRANCH,
             'ACTIVATION_AUTHORIZATION')
        pins_raw=read(ROOT+'caller/CALLER-FILES.json',200000)
        need(digest(pins_raw)==a.get('caller_files_sha256'),'CALLER_FILES_PIN')
        need(re.fullmatch('[a-f0-9]{40}',a.get('caller_source_commit') or ''),'CALLER_SOURCE_COMMIT_FORMAT')
        need(git(['show',a['caller_source_commit']+':'+ROOT+'caller/CALLER-FILES.json'])==pins_raw,
             'CALLER_IMMUTABLE_MANIFEST')
        pins=json.loads(pins_raw)
        for row in pins['files']:
            body=read(row['path'])
            need(len(body)==row['bytes'] and digest(body)==row['sha256'],'CALLER_FILE_PIN')
        need(read('.github/workflows/qa7422-adsrc.yml')==read(ROOT+'caller/workflow-template.yml'),
             'ACTIVE_WORKFLOW_NOT_EXACT_TEMPLATE')
        accepted=immutable(a['caller_acceptance_commit'],a['caller_acceptance_path'],a['caller_acceptance_sha256'])
        need(accepted.get('schema')=='qa7422.caller-acceptance/v1'
             and accepted.get('status')=='PASS' and accepted.get('scope')=='STATIC_CALLER_ONLY'
             and accepted.get('caller_files_sha256')==digest(pins_raw)
             and accepted.get('execution_authorized') is False,'CALLER_INDEPENDENT_ACCEPTANCE')
        av=immutable(a['antivirus_receipt_commit'],a['antivirus_receipt_path'],a['antivirus_receipt_sha256'])
        need(av.get('schema')=='qa7422.antivirus-receipt/v1' and av.get('status')=='CLEAN'
             and av.get('scope')=='FIXED_EXECUTABLE_SOURCE_AND_ARCHIVE_MEMBERS'
             and av.get('caller_files_manifest_sha256')==digest(pins_raw)
             and av.get('package_manifest_sha256')==MANIFEST_SHA,'CONFIRMED_AV_RECEIPT_REQUIRED')
        scan=av.get('scan',{});scanner=av.get('scanner',{})
        need(scan.get('completed') is True and type(scan.get('exit_code')) is int
             and scan['exit_code']==0 and type(scan.get('threats')) is int and scan['threats']==0
             and all(type(scan.get(k)) is int and scan[k]==0 for k in ('suspicious','skipped','errors'))
             and all(isinstance(scanner.get(k),str) and scanner[k].strip() for k in ('name','definitions'))
             and scanner.get('installed') is True
             and scan.get('scope')=='NEW_CALLER_FILES_ONLY'
             and all(isinstance(scan.get(k),str) and scan[k] for k in ('started_utc','finished_utc'))
             and av.get('all_inventory_files_scanned') is True and av.get('exclusions')==[]
             and av.get('uncovered_active_executable_sources')==[],'AV_SCOPE_INCOMPLETE_OR_DETECTION')
        # The owner did not require a command-line scanner. Preserve the actual
        # invocation method; a GUI/report attestation must never invent argv.
        method=scan.get('method')
        if method=='CLI':
            need(isinstance(scan.get('command_argv'),list) and scan['command_argv']
                 and all(isinstance(arg,str) and arg for arg in scan['command_argv']),
                 'ACTUAL_AV_CLI_ARGUMENTS_REQUIRED')
        elif method=='GUI':
            need(isinstance(scan.get('source'),str) and scan['source'].strip()
                 and scan.get('command_argv') in (None,[]),
                 'ACTUAL_AV_GUI_SOURCE_REQUIRED')
        else:raise RuntimeError('ACTUAL_AV_SCAN_METHOD_REQUIRED')
        new_inventory=None
        for field in ('inventory','primary_report'):
            evidence=av[field]
            value=immutable(evidence['commit'],evidence['path'],evidence['sha256'],as_json=(field=='inventory'))
            if field=='inventory':new_inventory=value
        need(new_inventory.get('schema')=='qa7422.new-caller-scan-scope/v1'
             and new_inventory.get('scope')=='NEW_CALLER_FILES_ONLY'
             and new_inventory.get('repository')==REPOSITORY
             and new_inventory.get('caller_source_commit')==a['caller_source_commit']
             and new_inventory.get('caller_files_manifest_sha256')==digest(pins_raw)
             and new_inventory.get('package_manifest_sha256')==MANIFEST_SHA,
             'NEW_AV_INVENTORY_IDENTITY')
        expected_files={row['path']:(row['bytes'],row['sha256'],row['git_blob']) for row in pins['files']}
        manifest_path=ROOT+'caller/CALLER-FILES.json'
        manifest_blob=hashlib.sha1(b'blob '+str(len(pins_raw)).encode()+bytes([0])+pins_raw).hexdigest()
        need(manifest_path not in expected_files and len(expected_files)==len(pins['files']),
             'CALLER_MANIFEST_SELF_OR_DUPLICATE')
        expected_files[manifest_path]=(len(pins_raw),digest(pins_raw),manifest_blob)
        actual_files={}
        for row in new_inventory.get('files',[]):
            need(isinstance(row,dict) and row.get('source_commit')==a['caller_source_commit']
                 and type(row.get('bytes')) is int and row['bytes']>0
                 and isinstance(row.get('path'),str) and row['path'] not in actual_files,
                 'NEW_AV_INVENTORY_ROW')
            actual_files[row['path']]=(row.get('bytes'),row.get('sha256'),row.get('git_blob'))
        need(type(new_inventory.get('file_count')) is int
             and new_inventory['file_count']==len(expected_files)
             and actual_files==expected_files,'NEW_AV_INVENTORY_EXACT_FILE_SET')
        template_path=ROOT+'caller/workflow-template.yml'
        template_pin=expected_files[template_path]
        need(new_inventory.get('deployment_aliases')==[{
             'source':template_path,'target':'.github/workflows/qa7422-adsrc.yml',
             'sha256':template_pin[1],'bytes':template_pin[0]}],
             'NEW_AV_DEPLOYMENT_ALIAS_SCOPE')
        need(av.get('inventory')==a.get('antivirus_inventory'),'AV_INVENTORY_PIN')
        base_scan=av.get('base_scan',{})
        need(av.get('coverage_mode')=='UNION_OF_UNCHANGED_BASE_AND_NEW_CALLER'
             and base_scan.get('status')=='CLEAN'
             and base_scan.get('package_manifest_sha256')==MANIFEST_SHA
             and base_scan.get('acceptance_sha256')=='8d85a1cc2df530cf2628985e13a1822823fd7e5d24fd30f0d2920541feda38bd',
             'ACCEPTED_BASE_AV_COVERAGE_REQUIRED')
        proof=base_scan['evidence']
        base_proof=immutable(proof['commit'],proof['path'],proof['sha256'])
        need(base_proof.get('schema')=='qa7422.owner-attested-base-antivirus/v1'
             and base_proof.get('status')=='ACCEPTED_OWNER_ATTESTATION'
             and base_proof.get('base_gate')=='CLOSED_FOR_EXACT_UNCHANGED_BYTES'
             and base_proof.get('manifest_sha256')==MANIFEST_SHA
             and base_proof.get('acceptance_sha256')==base_scan['acceptance_sha256'],
             'BASE_AV_ATTESTATION_SCOPE')
        report['antivirus']={'receipt_sha256':a['antivirus_receipt_sha256'],
            'scope':av['scope'],'installed_runtime_binaries_scanned':av.get('installed_runtime_binaries_scanned'),
            'no_broad_runtime_scan_claim':True}
        report['actual_image']={k:os.environ.get(k) for k in IMAGE}
        report['expected_image']=IMAGE
        need(report['actual_image']==IMAGE,'ACTUAL_IMAGE_MISMATCH')
        need(sys.version.split()[0]=='3.12.3' and os.geteuid()>0,'PYTHON_OR_CALLER_UID_MISMATCH')
        need(read(PACKAGE_ROOT+'MANIFEST.json')==git(['show',PACKAGE_COMMIT+':'+PACKAGE_ROOT+'MANIFEST.json'])
             and digest(read(PACKAGE_ROOT+'MANIFEST.json'))==MANIFEST_SHA,'ACCEPTED_PACKAGE_MANIFEST')
        original=read(PACKAGE_ROOT+'FUTURE-REQUEST.json')
        need(digest(original)==PARKED_SHA and json.loads(original)['execution_authorized'] is False,
             'ORIGINAL_PARKED_REQUEST_REQUIRED')
        need(git(['show',PACKAGE_COMMIT+':'+PACKAGE_ROOT+'FUTURE-REQUEST.json'])==original,
             'ORIGINAL_REQUEST_GIT_PROOF')
        replacement=read(ROOT+'caller/REQUEST.json')
        request=json.loads(replacement)
        need(request.get('request_id')==REQUEST_ID and request.get('accepted_package_commit')==PACKAGE_COMMIT
             and request.get('independent_review_commit')==REVIEW_COMMIT
             and request.get('manifest_sha256')==MANIFEST_SHA
             and request.get('execution_authorized') is True and request.get('owner_approved') is True
             and request.get('selected_cases')==[{'case':'ADSRC-01','variant':'native-publication-to-p59'}]
             and request.get('scenario_limit')==request.get('publication_limit')==request.get('multipart_limit')==1
             and request.get('retry_count')==0,'ONE_EXACT_NATIVE_SCENARIO')
        for c in (BASE_COMMIT,PACKAGE_COMMIT,REVIEW_COMMIT,a['caller_source_commit'],a['caller_acceptance_commit']):
            need(re.fullmatch('[a-f0-9]{40}',c),'ANCESTOR_SHA_FORMAT')
            git(['merge-base','--is-ancestor',c,head],100)
        history=api('/actions/runs?branch='+BRANCH+'&per_page=100')
        need(history.get('total_count')==1 and len(history.get('workflow_runs',[]))==1
             and str(history['workflow_runs'][0]['id'])==run_id
             and history['workflow_runs'][0].get('run_attempt')==1,'PRIOR_OR_DUPLICATE_BRANCH_RUN')
        need(api('/contents/'+CLAIM+'?ref='+BRANCH).get('_not_found') is True,'ATTEMPT_ALREADY_CLAIMED')
        claim={'schema':'qa7422.single-attempt-claim/v1','request_id':REQUEST_ID,'run_id':run_id,
               'attempt':1,'checkout_commit':head,'claimed_utc':now(),'consumed_even_if_blocked':True}
        # Atomic create-only Contents API: sha is deliberately absent. Existing
        # path/conflict/network uncertainty => no entry call and no write retry.
        created=api('/contents/'+CLAIM,'PUT',{'message':'QA74-22 consume exactly one ADSRC attempt',
            'branch':BRANCH,'content':base64.b64encode((json.dumps(claim,sort_keys=True)+'\n').encode()).decode()})
        claim_commit=created['commit']['sha'];report['claim_created']=True
        actual=api('/git/commits/'+claim_commit)
        need([p['sha'] for p in actual['parents']]==[head]
             and api('/git/ref/heads/'+BRANCH)['object']['sha']==claim_commit,'CLAIM_PARENT_OR_BRANCH_RACE')
        report['claim_commit']=claim_commit
        replace_request(original,replacement);request_changed=True
        child_env={**ENV,**{k:os.environ[k] for k in (*IMAGE,'GITHUB_ACTIONS','GITHUB_REPOSITORY',
            'GITHUB_SHA','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT')}}
        # Token, git credentials, activation/AV file paths and host secrets never
        # enter the scenario. Exactly one call, no retry and no alternative case.
        report['entry_calls']=1
        child=subprocess.run(['/usr/bin/python3','-I','-B',str(REPO/PACKAGE_ROOT/'entry.py')],
            cwd=REPO,env=child_env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        need(len(child.stdout)<4096,'ENTRY_STDOUT_BOUND')
        report['entry_exit']=child.returncode
        diagnostic=json.loads(child.stdout)
        need(isinstance(diagnostic,dict)
             and set(diagnostic)<=set(('status','reason','runtime_launches','new_diagnostic_runs'))
             and diagnostic.get('status') in ('PASS','FAIL','BLOCKED')
             and type(diagnostic.get('runtime_launches')) is int
             and diagnostic['runtime_launches'] in (0,1)
             and (diagnostic.get('reason') is None or
                  isinstance(diagnostic['reason'],str) and re.fullmatch('[A-Z0-9_]{1,100}',diagnostic['reason'])),
             'ENTRY_STDOUT_SCHEMA')
        report['bounded_entry_diagnostic']=diagnostic
        if diagnostic['runtime_launches']==0:report['runtime_cleanup_confirmed']=True
        directory=REPO/'reviews/qa74-21-20261206/future-results'/REQUEST_ID
        if directory.is_dir() and not directory.is_symlink():
            for path in directory.rglob('*'):
                if path.is_dir() and not path.is_symlink():continue
                relative=path.relative_to(directory).as_posix()
                need(relative in ALLOW and not path.is_symlink(),'OUTPUT_ALLOWLIST')
                data=read(path.relative_to(REPO).as_posix(),1000000)
                need((path.suffix=='.json' and safe_json(json.loads(data)))
                     or (path.suffix=='.png' and data.startswith(b'\x89PNG\r\n\x1a\n')),
                     'OUTPUT_PRIVACY_GATE')
                files[target+relative]=data
        key=target+'QA7421-ENTRY.json'
        if key not in files:
            raise RuntimeError(diagnostic.get('reason') or 'ENTRY_PRIMARY_MISSING')
        entry=json.loads(files[key])
        need(entry.get('status') in ('PASS','FAIL','BLOCKED')
             and child.returncode=={'PASS':0,'FAIL':1,'BLOCKED':2}[entry['status']],
             'ENTRY_RESULT_EXIT_MISMATCH')
        report['measured_entry_status']=entry['status'];report['status']=entry['status']
        report['runtime_cleanup_confirmed']=bool(entry.get('child_reaped') is True
            and (entry.get('runtime_launches')==0 or entry.get('namespace_cleanup_confirmed') is True)
            and not entry.get('created_process_group_after',{}).get('live_members')
            and not entry.get('created_process_group_after',{}).get('scan_permission_unknown'))
        need(report['runtime_cleanup_confirmed'],'RUNTIME_CLEANUP_UNCONFIRMED')
    except Exception as e:
        report['status']='BLOCKED';report['reason']=bounded(e)
    finally:
        if original is not None:
            try:
                if request_changed:replace_request(replacement,original)
                report['original_request_restored']=read(PACKAGE_ROOT+'FUTURE-REQUEST.json')==original
                need(report['original_request_restored'],'ORIGINAL_REQUEST_NOT_RESTORED')
            except Exception:
                report['status']='BLOCKED';report['request_restore_reason']='REQUEST_RESTORE_UNCONFIRMED'
        if report['entry_calls']==0:report['runtime_cleanup_confirmed']=True
        report['finished_utc']=now()
        report['request_id']=REQUEST_ID;report['checkout_commit']=head
        report['package_commit']=PACKAGE_COMMIT;report['manifest_sha256']=MANIFEST_SHA
        report['primary_files']=[{'path':p,'bytes':len(v),'sha256':digest(v)} for p,v in sorted(files.items())]
        report['control_checkout_cleanup']='bootstrap verifies and removes only its owned checkout after publication; separate receipt'
        raw=(json.dumps(report,ensure_ascii=True,indent=2)+'\n').encode()
        files[target+'QA7422-CALLER.json']=raw
        if may_publish:
            try:report['published_commit']=publish(claim_commit or head,files)
            except Exception as e:
                report['status']='BLOCKED';report['publication_reason']=bounded(e)
        clean=report['runtime_cleanup_confirmed'] and (
            original is None or report['original_request_restored'])
        print(json.dumps({'status':report['status'],'reason':report.get('reason') or report.get('publication_reason'),
            'entry_calls':report['entry_calls'],'published_commit':report.get('published_commit'),
            'cleanup_confirmed':bool(clean and report.get('published_commit'))},ensure_ascii=True))
    return {'PASS':0,'FAIL':1,'BLOCKED':2}[report['status']]
if __name__=='__main__':raise SystemExit(main())
