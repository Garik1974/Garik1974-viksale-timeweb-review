"""QA7421 inner coordinator: one future ADSRC only after explicit private acceptance."""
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
import tempfile
import time
import zipfile

ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
CASES=[('ADSRC-01','native-publication-to-p59')]
CURRENT=None
TERMINATING=False
SOURCE_OWNER_UID=None
def now():return datetime.now(timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,label):
    if not ok:raise RuntimeError(label)
def label(e):return str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_COORDINATOR_FAILURE'
def terminate(*_):
    global TERMINATING
    if TERMINATING:return
    TERMINATING=True
    raise RuntimeError('OWNED_COORDINATOR_TERMINATED')
def command(argv,timeout=10):
    r=subprocess.run(argv,env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout)
    need(r.returncode==0 and len(r.stdout)<20000,'NAMESPACE_COMMAND_FAILED');return r.stdout
def process_snapshot(pid):
    path=Path('/proc')/str(pid)
    raw=(path/'stat').read_text()
    fields=raw.split(') ',1)[1].split()
    before={'pid':pid,'state':fields[0],'pgrp':int(fields[2]),'session':int(fields[3]),
            'start_ticks':fields[19],'uid':path.stat().st_uid,
            'netns':os.readlink(path/'ns/net')}
    again=(path/'stat').read_text().split(') ',1)[1].split()
    need(again[19]==before['start_ticks'],'PROCESS_IDENTITY_CHANGED_DURING_READ')
    return before
def namespace_members(ns):
    rows=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit() or int(p.name)==os.getpid():continue
        try:
            if os.readlink(p/'ns/net')!=ns:continue
            row=process_snapshot(int(p.name))
            if row['netns']==ns and row['state']!='Z':rows.append(row)
        except (FileNotFoundError,ProcessLookupError):pass
        except PermissionError:raise RuntimeError('NAMESPACE_PROCESS_SCAN_PERMISSION_UNKNOWN') from None
        except (OSError,ValueError,IndexError):raise RuntimeError('NAMESPACE_PROCESS_SCAN_COVERAGE_UNKNOWN') from None
    return rows
def same_process(a,b):
    return all(a[k]==b[k] for k in ('pid','start_ticks','netns','pgrp','session','uid'))
def signal_verified(row,ns,sig):
    need(row['netns']==ns and row['pid']!=os.getpid(),'OWNED_NAMESPACE_SIGNAL_SCOPE')
    need(hasattr(os,'pidfd_open') and hasattr(signal,'pidfd_send_signal'),'PIDFD_REQUIRED_FOR_OWNED_CLEANUP')
    try:
        # pidfd pins the process instance; never signal a recycled numeric PID.
        fd=os.pidfd_open(row['pid'],0)
    except ProcessLookupError:return 'ALREADY_EXITED'
    try:
        current=process_snapshot(row['pid'])
        if current['state']=='Z':return 'ALREADY_EXITED'
        need(same_process(row,current) and current['netns']==ns,'OWNED_CLEANUP_IDENTITY_CHANGED')
        signal.pidfd_send_signal(fd,sig,None,0)
        return 'SIGNALED'
    except (FileNotFoundError,ProcessLookupError):return 'ALREADY_EXITED'
    finally:os.close(fd)
def _drain_namespace(ns):
    before=namespace_members(ns);failures=[];term=0;killed=0
    identities={row['pid']:row for row in before}
    for row in before:
        try:term+=signal_verified(row,ns,signal.SIGTERM)=='SIGNALED'
        except Exception as error:failures.append(label(error))
    deadline=time.monotonic()+6
    while namespace_members(ns) and time.monotonic()<deadline:time.sleep(.1)
    remaining=namespace_members(ns)
    for row in remaining:
        try:
            previous=identities.get(row['pid'])
            need(previous is not None and same_process(previous,row),'OWNED_CLEANUP_NEW_OR_CHANGED_PROCESS')
            killed+=signal_verified(previous,ns,signal.SIGKILL)=='SIGNALED'
        except Exception as error:failures.append(label(error))
    deadline=time.monotonic()+3
    while namespace_members(ns) and time.monotonic()<deadline:time.sleep(.1)
    return {'residual_processes_before_cleanup':len(before),'term_signal_count':term,
            'forced_kill_count':killed,'remaining_processes':len(namespace_members(ns)),
            'identity_failures':failures,'process_instance_bound_with_pidfd':True,
            'scope':'VERIFIED_FRESH_NAMESPACE_PID_START_UID_GROUP_IDENTITY_ONLY'}
def drain_namespace(ns):
    try:return _drain_namespace(ns)
    except Exception as error:
        return {'residual_processes_before_cleanup':None,'term_signal_count':None,
                'forced_kill_count':None,'remaining_processes':None,
                'identity_failures':[label(error)],'scope':'UNKNOWN_RETAIN_OWNED_PATHS',
                'process_instance_bound_with_pidfd':True,'scan_complete':False}
OUTPUT_ALLOWLIST={
    'QA7417-ADSRC.json','ADSRC-NATIVE-RESULT.json',
    'ADSRC-source-card-before.png','ADSRC-source-card-after.png',
    'ADSRC-source-card-readiness-before.png','ADSRC-source-card-readiness-after.png',
}
PRIVATE_KEYS={'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies',
    'session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body',
    'receiver_token','VS_STAT_KEY','VS_DASH_SALT','net_h'}
def safe_projection(value):
    if isinstance(value,dict):
        return all(k not in PRIVATE_KEYS and safe_projection(v) for k,v in value.items())
    if isinstance(value,list):return all(safe_projection(v) for v in value)
    if isinstance(value,str):
        return re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',value) is None
    return value is None or isinstance(value,(bool,int,float))
def audit_output(directory):
    if not directory.exists():return {'status':'PASS','files':[],'excluded_files':0}
    need(directory.is_dir() and not directory.is_symlink(),'OUTPUT_DIRECTORY_SCOPE')
    excluded=0;rows=[]
    for path in sorted(directory.iterdir()):
        safe=path.name in OUTPUT_ALLOWLIST and path.is_file() and not path.is_symlink()
        raw=b''
        if safe:
            raw=path.read_bytes();safe=len(raw)<=1500000
            if safe and path.suffix=='.json':
                try:safe=safe_projection(json.loads(raw))
                except (ValueError,TypeError):safe=False
            elif safe:safe=raw.startswith(b'\x89PNG\r\n\x1a\n')
        if safe:rows.append({'path':path.name,'bytes':len(raw),'sha256':sha(raw)})
        else:
            excluded+=1
            if path.is_dir() and not path.is_symlink():shutil.rmtree(path)
            else:path.unlink()
    return {'status':'PASS' if excluded==0 else 'BLOCKED','files':rows,'excluded_files':excluded,
        'raw_outputs_published':False,'unknown_outputs_removed_before_publisher':True}
def x11_parent_identity():
    path=Path('/tmp/.X11-unix')
    value=path.lstat()
    need(stat.S_ISDIR(value.st_mode) and not path.is_symlink() and path.resolve(strict=True)==path
         and value.st_uid==0 and stat.S_IMODE(value.st_mode)==0o1777,
         'EXISTING_X11_SHARED_DIRECTORY_REQUIRED')
    return [value.st_dev,value.st_ino,value.st_uid,value.st_gid,stat.S_IMODE(value.st_mode)]
def verify_xvfb_absence(out,primary):
    result={'status':'BLOCKED','shared_parent_modified_by_harness':False,'resources':[]}
    try:
        path=out/primary
        need(path.is_file() and not path.is_symlink(),'XVFB_RESOURCE_RECEIPT_MISSING')
        raw=path.read_bytes();need(len(raw)<600000,'XVFB_RESOURCE_RECEIPT_BOUND')
        source=json.loads(raw).get('xvfb_resources')
        need(isinstance(source,dict) and source.get('status')=='PASS'
             and source.get('same_fresh_namespace') is True
             and source.get('capture_before_sql') is True,'XVFB_OWNERSHIP_NOT_CAPTURED')
        number=source.get('display')
        need(type(number) is int and 1<=number<=65535,'XVFB_RECEIPT_DISPLAY')
        rows=source.get('resources')
        paths=['/tmp/.X'+str(number)+'-lock','/tmp/.X11-unix/X'+str(number)]
        need(isinstance(rows,list) and len(rows)==2 and [x.get('path') for x in rows]==paths,
             'XVFB_EXACT_TWO_OWNED_PATHS')
        for row in rows:
            p=Path(row['path']);exists=p.exists() or p.is_symlink()
            item={'path':row['path'],'absent':not exists,'removal_by_harness_attempted':False}
            if exists:
                current=p.lstat()
                item['matches_captured_identity']=(current.st_dev,current.st_ino,current.st_uid)==(
                    row.get('dev'),row.get('ino'),row.get('uid'))
            result['resources'].append(item)
        need(all(x['absent'] for x in result['resources']),'XVFB_OWNED_PATH_RESIDUE')
        result.update(status='PASS',display=number,shared_parent_removed=False)
    except Exception as error:result['reason']=label(error)
    return result
def await_owned_xvfb_exit(out,primary,ns):
    result={'status':'BLOCKED','timeout_seconds':3,'observation_only':True,'signals_sent':0}
    try:
        path=out/primary
        need(path.is_file() and not path.is_symlink(),'XVFB_RESOURCE_RECEIPT_MISSING')
        raw=path.read_bytes();need(len(raw)<600000,'XVFB_RESOURCE_RECEIPT_BOUND')
        source=json.loads(raw).get('xvfb_resources')
        need(isinstance(source,dict) and source.get('status')=='PASS'
             and source.get('namespace_sha256')==sha(ns.encode()),'XVFB_EXIT_RECEIPT_SCOPE')
        expected=source.get('xvfb')
        need(isinstance(expected,dict) and type(expected.get('pid')) is int
             and expected['pid']>0 and expected.get('uid')==0,'XVFB_EXIT_PROCESS_IDENTITY')
        deadline=time.monotonic()+3
        while True:
            try:current=process_snapshot(expected['pid'])
            except (FileNotFoundError,ProcessLookupError):
                result.update(status='PASS',exited=True);break
            need(all(current[k]==expected[k] for k in ('pid','start_ticks','uid','pgrp','session'))
                 and current['netns']==ns,'XVFB_EXIT_IDENTITY_CHANGED')
            if current['state']=='Z':
                result.update(status='PASS',exited=True);break
            need(time.monotonic()<deadline,'OWNED_XVFB_EXIT_TIMEOUT')
            time.sleep(.025)
    except Exception as error:result['reason']=label(error)
    return result
def worker_group_identity(child,ns):
    row=process_snapshot(child.pid)
    need(row['netns']==ns and row['uid']==0
         and row['pgrp']==row['session']==child.pid,'WORKER_CREATED_GROUP_IDENTITY')
    return row
def signal_worker_group(child,identity,ns,sig):
    if child.poll() is not None:
        return {'signalled':0,'leader_reaped':True,'remaining_groups_deferred_to_namespace_receipt':True}
    need(identity is not None,'WORKER_GROUP_IDENTITY_UNAVAILABLE')
    current=process_snapshot(child.pid)
    need(same_process(identity,current) and current['netns']==ns
         and current['uid']==0,'WORKER_GROUP_IDENTITY_CHANGED')
    rows=[row for row in namespace_members(ns)
          if row['pgrp']==identity['pgrp'] and row['session']==identity['session']]
    need(all(row['uid']==0 for row in rows),'WORKER_GROUP_OWNER_CHANGED')
    count=sum(signal_verified(row,ns,sig)=='SIGNALED' for row in rows)
    return {'signalled':count,'leader_reaped':False,'signal':int(sig),
            'process_instance_bound_with_pidfd':True,'same_verified_fresh_namespace':True}
def run_worker(argv,out,primary,timeout,ns,child_env,runtime_root):
    global CURRENT
    out.mkdir(parents=True,exist_ok=True)
    need(runtime_root.is_dir() and not runtime_root.is_symlink() and not any(runtime_root.iterdir()),'OWNED_RUNTIME_ROOT_EMPTY')
    item={'status':'BLOCKED','timed_out':False,'group_signal_receipts':[]}
    worker_identity=None
    try:
        CURRENT=subprocess.Popen(argv,env=child_env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
        worker_identity=worker_group_identity(CURRENT,ns)
        item['worker_group_identity_captured']=True
        try:stdout,_=CURRENT.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            item['timed_out']=True
            item['group_signal_receipts'].append(signal_worker_group(CURRENT,worker_identity,ns,signal.SIGTERM))
            try:stdout,_=CURRENT.communicate(timeout=35)
            except subprocess.TimeoutExpired:
                item['group_signal_receipts'].append(signal_worker_group(CURRENT,worker_identity,ns,signal.SIGKILL))
                stdout,_=CURRENT.communicate(timeout=5)
        item['return_code']=CURRENT.returncode
        need(len(stdout)<=4096,'CHILD_STDOUT_BOUND')
        if stdout.strip():
            try:diagnostic=json.loads(stdout)
            except ValueError:diagnostic=None
            accepted=(isinstance(diagnostic,dict) and set(diagnostic)<={'status','reason','error_type','phase'}
                and diagnostic.get('status')=='BLOCKED'
                and isinstance(diagnostic.get('reason'),str)
                and re.fullmatch(r'[A-Z0-9_]{1,100}',diagnostic['reason']) is not None
                and all(isinstance(diagnostic.get(k),str) and re.fullmatch(r'[A-Za-z0-9_]{1,100}',diagnostic[k])
                        for k in ('error_type','phase') if k in diagnostic))
            need(accepted,'WORKER_STDOUT_NONSTANDARD')
            item['bounded_worker_diagnostic']=diagnostic
        p=out/primary
        if p.is_file():
            raw=p.read_bytes();need(len(raw)<600000,'PRIMARY_BOUND');r=json.loads(raw)
            item.update(status=r['status'],primary_file=primary,primary_bytes=len(raw),primary_sha256=sha(raw),cleanup=r.get('cleanup'),reason=r.get('reason'))
            if r.get('steps') is not None:item['step_statuses']={x['step']:x['status'] for x in r['steps']}
            if r.get('native_result') is not None:item['native_result']=r['native_result']
            expected_exit={'PASS':0,'FAIL':1,'BLOCKED':2}.get(item['status'])
            item['status_exit_consistent']=expected_exit is not None and CURRENT.returncode==expected_exit
            if item['timed_out'] or not item['status_exit_consistent']:
                item['status']='BLOCKED';item['reason']='WORKER_STATUS_EXIT_MISMATCH_OR_TIMEOUT'
        else:item['reason']=item.get('bounded_worker_diagnostic',{}).get('reason','WORKER_RECEIPT_MISSING')
    except Exception as e:
        item['status']='BLOCKED';item['reason']=label(e)
    finally:
        if CURRENT is not None and CURRENT.poll() is None:
            try:
                item['group_signal_receipts'].append(signal_worker_group(CURRENT,worker_identity,ns,signal.SIGTERM))
                CURRENT.wait(timeout=10)
            except Exception as error:
                item.setdefault('group_signal_failures',[]).append(label(error))
                try:
                    item['group_signal_receipts'].append(signal_worker_group(CURRENT,worker_identity,ns,signal.SIGKILL))
                    CURRENT.wait(timeout=5)
                except Exception as second:item['group_signal_failures'].append(label(second))
        if item.get('group_signal_failures'):item['status']='BLOCKED'
        item['xvfb_exit_observation']=await_owned_xvfb_exit(out,primary,ns)
        if item['xvfb_exit_observation']['status']!='PASS':item['status']='BLOCKED'
        item['namespace_cleanup']=drain_namespace(ns)
        if CURRENT is not None:
            try:CURRENT.wait(timeout=2)
            except Exception:pass
        CURRENT=None
        item['xvfb_resource_cleanup']=verify_xvfb_absence(out,primary)
        if item['xvfb_resource_cleanup']['status']!='PASS':item['status']='BLOCKED'
        leftovers=list(runtime_root.iterdir())
        item['owned_temporary_paths_remaining_before_cleanup']=len(leftovers)
        removed=0
        if item['namespace_cleanup']['remaining_processes']==0 and not item['namespace_cleanup']['identity_failures']:
            need(shutil.rmtree.avoids_symlink_attacks,'FD_SAFE_RMTREE_REQUIRED')
            for path in leftovers:
                if path.is_symlink() or path.is_file():path.unlink()
                elif path.is_dir():shutil.rmtree(path)
                else:path.unlink()
                if not path.exists() and not path.is_symlink():removed+=1
        item['emergency_private_roots_removed']=removed
        item['emergency_private_roots_remaining']=len(list(runtime_root.iterdir()))
        if item['namespace_cleanup']['residual_processes_before_cleanup'] or item['namespace_cleanup']['remaining_processes'] or item['namespace_cleanup']['identity_failures'] or leftovers:
            item['status']='BLOCKED'
    if TERMINATING:raise RuntimeError('OWNED_COORDINATOR_TERMINATED')
    return item
def validate_input_chain(repo,package,owner):
    need(repo.is_absolute() and package.is_relative_to(repo) and owner>0,'COORDINATOR_INPUT_ROOT_SCOPE')
    current=Path('/');chain=[current]
    for part in package.parts[1:]:
        current=current/part;chain.append(current)
    for path in chain:
        value=path.lstat()
        need(stat.S_ISDIR(value.st_mode) and not path.is_symlink() and path.resolve(strict=True)==path
             and value.st_uid in (0,owner) and stat.S_IMODE(value.st_mode)&0o022==0,
             'COORDINATOR_INPUT_ANCESTOR_OWNER_MODE_OR_SYMLINK')
    need(repo.stat().st_uid==owner and package.stat().st_uid==owner,'COORDINATOR_INPUT_OWNER')
def checked_source(base,relative,expected,maximum):
    parts=PurePosixPath(relative)
    need(isinstance(relative,str) and not parts.is_absolute() and '..' not in parts.parts
         and parts.as_posix()==relative and chr(92) not in relative,'PRIVATE_INPUT_PATH')
    path=base/relative
    current=base
    for part in parts.parts:
        current=current/part
        need(not current.is_symlink() and current.resolve(strict=True)==current,'PRIVATE_INPUT_CANONICAL')
    value=path.lstat()
    need(stat.S_ISREG(value.st_mode) and value.st_uid==SOURCE_OWNER_UID and 0<value.st_size<=maximum
         and stat.S_IMODE(value.st_mode)&0o022==0,'PRIVATE_INPUT_TYPE_MODE_BOUND')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        opened=os.fstat(stream.fileno())
        need((opened.st_dev,opened.st_ino,opened.st_size)==(value.st_dev,value.st_ino,value.st_size),'PRIVATE_INPUT_IDENTITY')
        raw=stream.read(maximum+1)
    need(len(raw)==value.st_size,'PRIVATE_INPUT_LENGTH')
    if expected:
        need(len(raw)==expected['bytes'] and sha(raw)==expected['sha256'],'PRIVATE_INPUT_HASH')
        need(hashlib.sha1(b'blob '+str(len(raw)).encode()+bytes([0])+raw).hexdigest()==expected['git_blob'],
             'PRIVATE_INPUT_GIT_BLOB')
    return raw

def owned_identity(path,kind):
    need(path.parent==Path('/tmp') and path.is_absolute(),'OUTER_OWNED_SCOPE')
    pattern=r'qa743-shop-qa7417-owned-[A-Za-z0-9_-]{8}' if kind=='php' else r'q21-[A-Za-z0-9_-]{8}'
    value=path.lstat()
    need(re.fullmatch(pattern,path.name) and not path.is_symlink() and path.resolve(strict=True)==path
         and stat.S_ISDIR(value.st_mode) and value.st_uid==0
         and stat.S_IMODE(value.st_mode)==0o700,'OUTER_OWNED_IDENTITY')
    return [value.st_dev,value.st_ino,value.st_uid,value.st_gid,stat.S_IMODE(value.st_mode)]

def main():
    global SOURCE_OWNER_UID
    signal.signal(signal.SIGTERM,terminate)
    p=argparse.ArgumentParser()
    for n in ('repo','package','out'):p.add_argument('--'+n,type=Path,required=True)
    for n in ('manifest-sha256','commit','chrome','chromedriver','outer-netns','ip','xvfb-run'):p.add_argument('--'+n,required=True)
    p.add_argument('--owner-uid',type=int,required=True)
    p.add_argument('--owner-gid',type=int,required=True)
    args=p.parse_args()
    SOURCE_OWNER_UID=args.owner_uid
    validate_input_chain(args.repo,args.package,SOURCE_OWNER_UID)
    need(args.repo.is_absolute() and args.repo.is_dir() and not args.repo.is_symlink(),'CHECKOUT_DIRECTORY_SCOPE')
    need(args.package==args.repo/'reviews/qa74-21-20261206/package'
         and args.package.resolve(strict=True)==args.package,'EXACT_PACKAGE_DIRECTORY')
    need(args.out.parent==args.repo/'reviews/qa74-21-20261206/future-results'
         and re.fullmatch(r'qa7421-adsrc-[a-z0-9-]{1,60}',args.out.name)
         and not args.out.is_symlink() and args.out.resolve(strict=True)==args.out,
         'EXACT_OUTPUT_DIRECTORY')
    need(args.out.stat().st_uid==args.owner_uid and args.out.stat().st_gid==args.owner_gid
         and args.owner_uid>0 and args.owner_gid>0,'OUTPUT_CALLER_OWNERSHIP')
    args.out.mkdir(parents=True,exist_ok=True);args.out.chmod(0o700)
    report={'schema':'viksale.qa7421.execution/v1','status':'BLOCKED','started_utc':now(),'checkout_commit':args.commit,
        'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,
        'timeweb_admission':'HOLD_UNCHANGED','full_order_chain_repeated':False,'historical_qa747_8_preserved':True,
        'unproven_metrics':'UNAVAILABLE_EXCEPT_EXPLICIT_ADSRC_PROOF','ACT_01_repeated':False,'GROWTH_01_executed':False,
        'selected_cases':[{'case':c,'variant':v} for c,v in CASES],
        'canonical_reference_in_private_input':True,'original_static_legal_reference_used':False,
        'production_business_rows_used':False,'cases':[]}
    owned=None;browser_owned=None;ns=None;own_identity=None;browser_identity=None;verified_ns=False;x11_identity=None
    image_keys=('ImageOS','ImageVersion','RUNNER_OS','RUNNER_ARCH')
    try:
        need(os.geteuid()==0,'OWNED_ROOT_CONTEXT')
        ns=os.readlink('/proc/self/ns/net')
        need(ns!=args.outer_netns,'FRESH_NETWORK_NAMESPACE_REQUIRED')
        need(namespace_members(ns)==[],'FRESH_NAMESPACE_MUST_START_EMPTY')
        verified_ns=True
        os.umask(0o077)
        command([args.ip,'link','set','lo','up'])
        links=json.loads(command([args.ip,'-j','link','show']))
        route4=json.loads(command([args.ip,'-j','route','show','table','all']))
        route6=json.loads(command([args.ip,'-j','-6','route','show','table','all']))
        need(len(links)==1 and links[0].get('ifname')=='lo' and 'UP' in links[0].get('flags',[]),'ONLY_LOOPBACK_INTERFACE_REQUIRED')
        need(all(r.get('dev')=='lo' and r.get('dst')!='default' for r in route4+route6),'NO_EXTERNAL_ROUTE_REQUIRED')
        report['network_namespace']={'status':'PASS','different_from_dispatcher':True,'interfaces':['lo'],
            'loopback_up':True,'non_loopback_interfaces':0,'default_routes':0,'routes_loopback_only':True,
            'external_connectivity_before_workload':'KERNEL_NAMESPACE_HAS_NO_EXTERNAL_INTERFACE_OR_ROUTE',
            'namespace_fingerprint':sha(ns.encode()),'inherited_environment_keys':sorted(os.environ)}
        need(not any(k.startswith(('GITHUB_','ACTIONS_')) or 'TOKEN' in k or 'SECRET' in k for k in os.environ),'CHILD_ENV_CREDENTIAL_ABSENCE')
        need(re.fullmatch(r'[a-f0-9]{40}',args.commit)
             and re.fullmatch(r'[a-f0-9]{64}',args.manifest_sha256),'EXECUTION_PINS')
        manifest_raw=checked_source(args.package,'MANIFEST.json',None,200000)
        need(sha(manifest_raw)==args.manifest_sha256,'PACKAGE_MANIFEST_PIN')
        manifest=json.loads(manifest_raw)
        need(manifest['schema']=='viksale.qa7421.private-adsrc-package/v1'
             and manifest['selected_cases']==[{'case':c,'variant':v} for c,v in CASES],
             'EXACT_ONE_ADSRC_PACKAGE')
        image={key:os.environ.get(key) for key in image_keys}
        need(image==manifest['runtime']['image'],'ACTUAL_IMAGE_METADATA_MISMATCH')
        report['image']=image
        inputs=manifest['package_files']
        need(0<len(inputs)<160 and len({x['path'] for x in inputs})==len(inputs),
             'PACKAGE_INPUT_COUNT_OR_DUPLICATE')
        for row in inputs:
            checked_source(args.package,row['path'],row,4000000)
        report['package_manifest_sha256']=args.manifest_sha256
        report['package_inputs_verified']=len(inputs)
        x11_identity=x11_parent_identity()
        report['shared_x11_parent_before']={'existed':True,'identity':x11_identity,'modified_by_harness':False}
        owned=Path(tempfile.mkdtemp(prefix='qa743-shop-qa7417-owned-',dir='/tmp'));owned.chmod(0o700)
        own_identity=owned_identity(owned,'php')
        package=owned/'package';package.mkdir(mode=0o700)
        runtime_root=owned/'runtime';runtime_root.mkdir(mode=0o700)
        browser_owned=Path(tempfile.mkdtemp(prefix='q21-',dir='/tmp'));browser_owned.chmod(0o700)
        browser_identity=owned_identity(browser_owned,'browser')
        browser_root=browser_owned/'r';browser_root.mkdir(mode=0o700)
        child_env={**ENV,**image,'TMPDIR':str(runtime_root),'QA7417_OWNED_ROOT':str(runtime_root),
                   'QA7421_BROWSER_ROOT':str(browser_root)}
        expected={}
        for row in manifest['runtime_files']:
            rel=row['path'];parts=PurePosixPath(rel)
            need(not parts.is_absolute() and '..' not in parts.parts and parts.as_posix()==rel
                 and chr(92) not in rel and rel not in expected,'RUNTIME_DESTINATION_SCOPE')
            source=next((x for x in inputs if x['path']==row['source']),None)
            need(source is not None and row['sha256']==source['sha256']
                 and row['bytes']==source['bytes'],'RUNTIME_SOURCE_CLOSURE')
            raw=checked_source(args.package,row['source'],source,4000000)
            destination=package/rel
            destination.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as stream:stream.write(raw)
            need(destination.stat().st_uid==0 and stat.S_IMODE(destination.stat().st_mode)==0o600,
                 'RUNTIME_PRIVATE_FILE_MODE')
            expected[rel]=row
        need(set(expected)==set(manifest['runtime_required_paths']),'COMPLETE_RUNTIME_CLOSURE')
        report['bundle_members_verified']=len(expected)
        report['candidate_tree_sha256']=json.loads((package/'candidate/CANDIDATE-PINS.json').read_bytes())['candidate_tree_sha256']
        need(report['candidate_tree_sha256']=='b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71','CANDIDATE_TREE_PIN')
        commerce=args.package/'inputs/commerce.zip'
        qa65=args.package/'inputs/qa65.zip'
        gate=package/'preflight/CGI-GATE.json'
        gate_sha=manifest['accepted_diagnostics']['cgi_gate_sha256']
        adsrcout=args.out/'adsrc'
        item=run_worker([args.xvfb_run,'-a','-s','-screen 0 1280x900x24 -nolisten tcp',
            '/usr/bin/python3','-I','-B',str(package/'adsrc_worker.py'),'--commerce',str(commerce),'--qa65',str(qa65),
            '--out',str(adsrcout),'--chrome',args.chrome,'--chromedriver',args.chromedriver,'--commit',args.commit,
            '--photo-cgi-gate',str(gate),'--photo-cgi-gate-sha256',gate_sha],
            adsrcout,'QA7417-ADSRC.json',480,ns,child_env,runtime_root)
        item.update(case='ADSRC-01',variant='native-publication-to-p59',path='adsrc');report['cases'].append(item)
        worker_primary=adsrcout/'QA7417-ADSRC.json'
        if worker_primary.is_file() and not worker_primary.is_symlink():
            worker_value=json.loads(worker_primary.read_bytes())
            report['original_static_legal_reference_used']=bool(worker_value.get('adsrc_schema',{}).get('legal_reference'))
        report['input_members_after_run_exact']=all((package/x['path']).is_file() and sha((package/x['path']).read_bytes())==x['sha256'] for x in manifest['runtime_files'])
        for row in manifest['package_files']:
            checked_source(args.package,row['path'],row,4000000)
        report['source_package_inputs_after_run_exact']=True
        if not report['input_members_after_run_exact']:
            report['status']='BLOCKED';report['reason']='INPUT_MEMBER_INTEGRITY_CHANGED'
        else:
            report['status']='PASS' if all(x['status']=='PASS' for x in report['cases']) else ('FAIL' if any(x['status']=='FAIL' for x in report['cases']) else 'BLOCKED')
    except Exception as e:report['reason']=label(e)
    finally:
        if verified_ns:
            report['final_namespace_cleanup']=drain_namespace(ns)
            try:
                final_links=json.loads(command([args.ip,'-j','link','show']))
                final_routes=json.loads(command([args.ip,'-j','route','show','table','all']))+json.loads(command([args.ip,'-j','-6','route','show','table','all']))
                need(len(final_links)==1 and final_links[0].get('ifname')=='lo'
                     and all(r.get('dev')=='lo' and r.get('dst')!='default' for r in final_routes),
                     'FINAL_NAMESPACE_TOPOLOGY_CHANGED')
                report['final_network_isolation']='PASS'
            except Exception:
                report['status']='BLOCKED';report['final_network_isolation']='BLOCKED'
        try:
            report['output_audit']=audit_output(args.out/'adsrc')
            if report['output_audit']['status']!='PASS':
                report['status']='BLOCKED';report['reason']='OUTPUT_SANITIZATION_GATE'
        except Exception:
            report['status']='BLOCKED';report['reason']='OUTPUT_AUDIT_FAILED'
            unsafe=args.out/'adsrc'
            if unsafe.is_symlink() or unsafe.is_file():unsafe.unlink()
            elif unsafe.is_dir():shutil.rmtree(unsafe)
        if x11_identity is not None:
            try:
                need(x11_parent_identity()==x11_identity,'SHARED_X11_PARENT_CHANGED')
                report['shared_x11_parent_after']={'identity_unchanged':True,'modified_by_harness':False}
            except Exception as error:
                report['shared_x11_parent_after']={'identity_unchanged':False,'reason':label(error)}
                report['status']='BLOCKED'
        final_cleanup=report.get('final_namespace_cleanup',{})
        can_remove=verified_ns and final_cleanup.get('remaining_processes')==0 and not final_cleanup.get('identity_failures')
        report['owned_cleanup']=[]
        for path,identity,kind in ((owned,own_identity,'php'),(browser_owned,browser_identity,'browser')):
            item={'kind':kind,'allocated':path is not None,'removed':path is None}
            if path is not None:
                try:
                    need(can_remove,'PROCESS_CLEANUP_MUST_PRECEDE_PATH_REMOVAL')
                    need(identity is not None and owned_identity(path,kind)==identity,'OUTER_CLEANUP_IDENTITY')
                    need(shutil.rmtree.avoids_symlink_attacks,'FD_SAFE_RMTREE_REQUIRED')
                    shutil.rmtree(path)
                    item['removed']=not path.exists() and not path.is_symlink()
                except Exception as error:item['reason']=label(error)
            report['owned_cleanup'].append(item)
        report['owned_package_removed']=all(x['removed'] for x in report['owned_cleanup'])
        if not report['owned_package_removed'] or final_cleanup.get('identity_failures') or any(final_cleanup.get(k,0) for k in ('residual_processes_before_cleanup','forced_kill_count','remaining_processes')):
            report['status']='BLOCKED';report['cleanup_reason']='OWNED_CLEANUP_NOT_CLEAN'
        report['finished_utc']=now()
        output=args.out/'QA7421-EXECUTION.json'
        output.write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
        output.chmod(0o600)
        # Only sanitized, allowlisted outputs are handed back to the original caller.
        for directory in (args.out/'adsrc',args.out):
            if directory.exists() and not directory.is_symlink():
                for path in directory.iterdir():
                    if path.is_file() and not path.is_symlink():
                        path.chmod(0o600);os.chown(path,args.owner_uid,args.owner_gid)
                directory.chmod(0o700);os.chown(directory,args.owner_uid,args.owner_gid)
    print(json.dumps({'status':report['status'],'cases':len(report['cases']),'installations':0}))
    return 0 if report['status']=='PASS' else (1 if report['status']=='FAIL' else 2)
if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'status':'BLOCKED','reason':label(error),'phase':'PRE_RECEIPT'}))
        raise SystemExit(2)

