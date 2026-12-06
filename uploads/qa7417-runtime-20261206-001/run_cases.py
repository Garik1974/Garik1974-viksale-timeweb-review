"""QA7417 coordinator, entered only after unshare creates a fresh network namespace."""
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
def now():return datetime.now(timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,label):
    if not ok:raise RuntimeError(label)
def label(e):return str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_COORDINATOR_FAILURE'
def terminate(*_):
    global TERMINATING
    TERMINATING=True
    raise RuntimeError('OWNED_COORDINATOR_TERMINATED')
def command(argv,timeout=10):
    r=subprocess.run(argv,env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout)
    need(r.returncode==0 and len(r.stdout)<20000,'NAMESPACE_COMMAND_FAILED');return r.stdout
def namespace_members(ns):
    rows=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit() or int(p.name)==os.getpid():continue
        try:
            if os.readlink(p/'ns/net')==ns:
                # Zombies have no work or listeners. The parent reaps workers separately.
                state=(p/'stat').read_text().split(') ',1)[1].split()[0]
                if state!='Z': rows.append(int(p.name))
        except (FileNotFoundError,PermissionError,ProcessLookupError):pass
    return rows
def drain_namespace(ns):
    before=namespace_members(ns)
    for pid in before:
        try:os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:pass
    deadline=time.monotonic()+6
    while namespace_members(ns) and time.monotonic()<deadline:time.sleep(.1)
    remaining=namespace_members(ns)
    for pid in remaining:
        try:os.kill(pid,signal.SIGKILL)
        except ProcessLookupError:pass
    deadline=time.monotonic()+3
    while namespace_members(ns) and time.monotonic()<deadline:time.sleep(.1)
    return {'residual_processes_before_cleanup':len(before),'forced_kill_count':len(remaining),'remaining_processes':len(namespace_members(ns))}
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
def run_worker(argv,out,primary,timeout,ns,child_env,runtime_root):
    global CURRENT
    out.mkdir(parents=True,exist_ok=True)
    need(runtime_root.is_dir() and not runtime_root.is_symlink() and not any(runtime_root.iterdir()),'OWNED_RUNTIME_ROOT_EMPTY')
    item={'status':'BLOCKED','timed_out':False}
    try:
        CURRENT=subprocess.Popen(argv,env=child_env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
        try:stdout,_=CURRENT.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            item['timed_out']=True;os.killpg(CURRENT.pid,signal.SIGTERM)
            try:stdout,_=CURRENT.communicate(timeout=35)
            except subprocess.TimeoutExpired:
                os.killpg(CURRENT.pid,signal.SIGKILL);stdout,_=CURRENT.communicate(timeout=5)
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
            try:os.killpg(CURRENT.pid,signal.SIGTERM);CURRENT.wait(timeout=10)
            except Exception:
                try:os.killpg(CURRENT.pid,signal.SIGKILL);CURRENT.wait(timeout=5)
                except Exception:pass
        item['namespace_cleanup']=drain_namespace(ns)
        if CURRENT is not None:
            try:CURRENT.wait(timeout=2)
            except Exception:pass
        CURRENT=None
        leftovers=list(runtime_root.iterdir())
        item['owned_temporary_paths_remaining_before_cleanup']=len(leftovers)
        for path in leftovers:
            if path.is_symlink() or path.is_file():path.unlink()
            elif path.is_dir():shutil.rmtree(path)
            else:path.unlink()
        item['emergency_private_roots_removed']=len(leftovers)
        item['emergency_private_roots_remaining']=len(list(runtime_root.iterdir()))
        if item['namespace_cleanup']['residual_processes_before_cleanup'] or item['namespace_cleanup']['remaining_processes'] or leftovers:
            item['status']='BLOCKED'
    if TERMINATING:raise RuntimeError('OWNED_COORDINATOR_TERMINATED')
    return item
def main():
    signal.signal(signal.SIGTERM,terminate)
    p=argparse.ArgumentParser()
    for n in ('repo','bundle','out'):p.add_argument('--'+n,type=Path,required=True)
    for n in ('sha256','commit','chrome','chromedriver','outer-netns','ip','xvfb-run'):p.add_argument('--'+n,required=True)
    args=p.parse_args()
    need(args.repo.is_absolute() and args.repo.is_dir() and not args.repo.is_symlink(),'CHECKOUT_DIRECTORY_SCOPE')
    need(args.out==args.repo/'cloud-sandbox-output' and not args.out.is_symlink(),'EXACT_OUTPUT_DIRECTORY')
    args.out.mkdir(parents=True,exist_ok=True);args.out.chmod(0o700)
    report={'schema':'viksale.qa7417.execution/v1','status':'BLOCKED','started_utc':now(),'checkout_commit':args.commit,
        'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,
        'timeweb_admission':'HOLD_UNCHANGED','full_order_chain_repeated':False,'historical_qa747_8_preserved':True,
        'unproven_metrics':'UNAVAILABLE_EXCEPT_EXPLICIT_ADSRC_PROOF','ACT_01_repeated':False,'GROWTH_01_executed':False,
        'selected_cases':[{'case':c,'variant':v} for c,v in CASES],
        'canonical_reference_in_private_input':True,'original_static_legal_reference_used':False,
        'production_business_rows_used':False,'cases':[]}
    owned=None;ns=None
    try:
        need(os.geteuid()==0,'OWNED_ROOT_CONTEXT')
        ns=os.readlink('/proc/self/ns/net')
        need(ns!=args.outer_netns,'FRESH_NETWORK_NAMESPACE_REQUIRED')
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
        need(re.fullmatch(r'[a-f0-9]{40}',args.commit) and re.fullmatch(r'[a-f0-9]{64}',args.sha256),'EXECUTION_PINS')
        need(args.bundle.is_relative_to(args.repo/'uploads') and not args.bundle.is_symlink(),'BUNDLE_SCOPE')
        raw=args.bundle.read_bytes();need(len(raw)<3000000 and sha(raw)==args.sha256,'BUNDLE_PIN')
        report['input_bundle']={'bytes':len(raw),'sha256':sha(raw),'path':args.bundle.relative_to(args.repo).as_posix()}
        owned=Path(tempfile.mkdtemp(prefix='qa743-shop-qa7417-owned-',dir='/tmp'));owned.chmod(0o700)
        package=owned/'package'
        runtime_root=owned/'runtime';runtime_root.mkdir(mode=0o700)
        child_env={**ENV,'TMPDIR':str(runtime_root),'QA7417_OWNED_ROOT':str(runtime_root)}
        with zipfile.ZipFile(args.bundle) as z:
            rows=z.infolist();names=[x.filename for x in rows]
            need(0<len(rows)<130 and len(names)==len(set(names)) and sum(x.file_size for x in rows)<8000000,'BUNDLE_BOUNDS')
            manifest=json.loads(z.read('MANIFEST.json'));expected={x['path']:x for x in manifest['files']}
            need(manifest['schema']=='viksale.qa7417.no-install-input/v1' and set(names)==set(expected)|{'MANIFEST.json'},'BUNDLE_MANIFEST')
            need(manifest['selected_cases']==[{'case':c,'variant':v} for c,v in CASES],'FINITE_VARIANTS_PIN')
            selected=[(x['case'],x['variant']) for x in manifest['selected_cases']]
            report['selected_cases']=manifest['selected_cases']
            report['favicon_selected']=False;report['previous_metric_helper_variants_repeated']=False
            for entry in rows:
                path=PurePosixPath(entry.filename)
                need(not path.is_absolute() and '..' not in path.parts and path.as_posix()==entry.filename and '\\' not in entry.filename
                    and not entry.is_dir() and not stat.S_ISLNK(entry.external_attr>>16) and not entry.flag_bits&1,'BUNDLE_ENTRY_PATH')
                b=z.read(entry)
                if entry.filename!='MANIFEST.json':need(len(b)==expected[entry.filename]['bytes'] and sha(b)==expected[entry.filename]['sha256'],'BUNDLE_MEMBER_PIN')
                dest=package/entry.filename;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(0o400)
        report['bundle_members_verified']=len(expected)
        report['candidate_tree_sha256']=json.loads((package/'candidate/CANDIDATE-PINS.json').read_bytes())['candidate_tree_sha256']
        need(report['candidate_tree_sha256']=='b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71','CANDIDATE_TREE_PIN')
        commerce=args.repo/'uploads/qa743-shop-http-20261205-002/qa73-commerce-concurrency-input-002.zip'
        qa65=args.repo/'uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip'
        for file,size,pin in [(commerce,1362514,'7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'),(qa65,2849929,'41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0')]:
            b=file.read_bytes();need(len(b)==size and sha(b)==pin,'BASELINE_ARCHIVE_PIN')
        adsrcout=args.out/'adsrc'
        item=run_worker([args.xvfb_run,'-a','-s','-screen 0 1280x900x24 -nolisten tcp',
            '/usr/bin/python3','-I','-B',str(package/'adsrc_worker.py'),'--commerce',str(commerce),'--qa65',str(qa65),
            '--out',str(adsrcout),'--chrome',args.chrome,'--chromedriver',args.chromedriver,'--commit',args.commit],
            adsrcout,'QA7417-ADSRC.json',480,ns,child_env,runtime_root)
        item.update(case='ADSRC-01',variant='native-publication-to-p59',path='adsrc');report['cases'].append(item)
        worker_primary=adsrcout/'QA7417-ADSRC.json'
        if worker_primary.is_file() and not worker_primary.is_symlink():
            worker_value=json.loads(worker_primary.read_bytes())
            report['original_static_legal_reference_used']=bool(worker_value.get('adsrc_schema',{}).get('legal_reference'))
        report['input_members_after_run_exact']=all((package/x['path']).is_file() and sha((package/x['path']).read_bytes())==x['sha256'] for x in manifest['files'])
        if not report['input_members_after_run_exact']:
            report['status']='BLOCKED';report['reason']='INPUT_MEMBER_INTEGRITY_CHANGED'
        else:
            report['status']='PASS' if all(x['status']=='PASS' for x in report['cases']) else ('FAIL' if any(x['status']=='FAIL' for x in report['cases']) else 'BLOCKED')
    except Exception as e:report['reason']=label(e)
    finally:
        if ns and ns!=args.outer_netns:report['final_namespace_cleanup']=drain_namespace(ns)
        try:
            report['output_audit']=audit_output(args.out/'adsrc')
            if report['output_audit']['status']!='PASS':
                report['status']='BLOCKED';report['reason']='OUTPUT_SANITIZATION_GATE'
        except Exception:
            report['status']='BLOCKED';report['reason']='OUTPUT_AUDIT_FAILED'
            unsafe=args.out/'adsrc'
            if unsafe.is_symlink() or unsafe.is_file():unsafe.unlink()
            elif unsafe.is_dir():shutil.rmtree(unsafe)
        if owned:shutil.rmtree(owned,ignore_errors=True)
        report['owned_package_removed']=owned is None or not owned.exists()
        final_cleanup=report.get('final_namespace_cleanup',{})
        if not report['owned_package_removed'] or any(final_cleanup.get(k,0) for k in ('residual_processes_before_cleanup','forced_kill_count','remaining_processes')):
            report['status']='BLOCKED';report['cleanup_reason']='OWNED_CLEANUP_NOT_CLEAN'
        report['finished_utc']=now()
        (args.out/'QA7417-EXECUTION.json').write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'cases':len(report['cases']),'installations':0}))
    return 0 if report['status']=='PASS' else (1 if report['status']=='FAIL' else 2)
if __name__=='__main__':raise SystemExit(main())

