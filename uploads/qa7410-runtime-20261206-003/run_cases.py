"""QA7410 coordinator, entered only after unshare creates a fresh network namespace."""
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
CASES=[('ACT-01','positive'),('ACT-01','bot'),('ACT-01','no_session'),('ACT-01','absent'),('ADSRC-01','positive'),
       ('GROWTH-01','positive'),('GROWTH-01','legacy_only'),('GROWTH-01','anonymous_only'),('GROWTH-01','time_flag_off'),('GROWTH-01','valid_zero')]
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
def tmp_roots():
    return {p for prefix in ('qa743-shop-','qa7410-source-') for p in Path('/tmp').glob(prefix+'*') if p.is_dir() and not p.is_symlink()}
def run_worker(argv,out,primary,timeout,ns):
    global CURRENT
    out.mkdir(parents=True,exist_ok=True)
    before=tmp_roots()
    item={'status':'BLOCKED','timed_out':False}
    try:
        CURRENT=subprocess.Popen(argv,env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
        try:stdout,_=CURRENT.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            item['timed_out']=True;os.killpg(CURRENT.pid,signal.SIGTERM)
            try:stdout,_=CURRENT.communicate(timeout=35)
            except subprocess.TimeoutExpired:
                os.killpg(CURRENT.pid,signal.SIGKILL);stdout,_=CURRENT.communicate(timeout=5)
        item['return_code']=CURRENT.returncode
        need(len(stdout)<=4096,'CHILD_STDOUT_BOUND')
        p=out/primary
        if p.is_file():
            raw=p.read_bytes();need(len(raw)<600000,'PRIMARY_BOUND');r=json.loads(raw)
            item.update(status=r['status'],primary_file=primary,primary_bytes=len(raw),primary_sha256=sha(raw),cleanup=r.get('cleanup'),reason=r.get('reason'))
            if r.get('steps') is not None:item['step_statuses']={x['step']:x['status'] for x in r['steps']}
            if r.get('native_result') is not None:item['native_result']=r['native_result']
            if item['timed_out'] or CURRENT.returncode not in (0,2):item['status']='BLOCKED'
        else:item['reason']='WORKER_RECEIPT_MISSING'
    except Exception as e:item['reason']=label(e)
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
        added=tmp_roots()-before
        for path in added:shutil.rmtree(path,ignore_errors=True)
        item['emergency_private_roots_removed']=len(added)
        item['emergency_private_roots_remaining']=sum(p.exists() for p in added)
        if item['namespace_cleanup']['residual_processes_before_cleanup'] or item['namespace_cleanup']['remaining_processes'] or added:
            item['status']='BLOCKED'
    if TERMINATING:raise RuntimeError('OWNED_COORDINATOR_TERMINATED')
    return item
def main():
    signal.signal(signal.SIGTERM,terminate)
    p=argparse.ArgumentParser()
    for n in ('repo','bundle','out'):p.add_argument('--'+n,type=Path,required=True)
    for n in ('sha256','commit','chrome','chromedriver','outer-netns','ip'):p.add_argument('--'+n,required=True)
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    report={'schema':'viksale.qa7410.execution/v1','status':'BLOCKED','started_utc':now(),'checkout_commit':args.commit,
        'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,
        'timeweb_admission':'HOLD_UNCHANGED','full_order_chain_repeated':False,'historical_qa747_8_preserved':True,
        'ten_unproven_metrics':'UNAVAILABLE_UNCHANGED','cases':[]}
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
        owned=Path(tempfile.mkdtemp(prefix='qa7410-owned-',dir='/tmp'));owned.chmod(0o700)
        package=owned/'package'
        with zipfile.ZipFile(args.bundle) as z:
            rows=z.infolist();names=[x.filename for x in rows]
            need(0<len(rows)<130 and len(names)==len(set(names)) and sum(x.file_size for x in rows)<8000000,'BUNDLE_BOUNDS')
            manifest=json.loads(z.read('MANIFEST.json'));expected={x['path']:x for x in manifest['files']}
            need(manifest['schema']=='viksale.qa7410.no-install-input/v1' and set(names)==set(expected)|{'MANIFEST.json'},'BUNDLE_MANIFEST')
            need(manifest['selected_metric_variants'] in ([],[{'case':c,'variant':v} for c,v in CASES]),'FINITE_VARIANTS_PIN')
            selected=[(x['case'],x['variant']) for x in manifest['selected_metric_variants']]
            report['selected_metric_variants']=manifest['selected_metric_variants']
            report['favicon_selected']=True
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
        lint=None
        if selected:
            lint=subprocess.run(['/usr/bin/php8.3','-n','-l',str(package/'metrics/run_case.php')],env=ENV,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
            report['metrics_executor_php_lint']='PASS' if lint.returncode==0 else 'BLOCKED'
        else:report['metrics_executor_php_lint']='NOT_REPEATED_ALREADY_PASS_001'
        favout=args.out/'favicon'
        item=run_worker(['/usr/bin/python3','-I','-B',str(package/'favicon_worker.py'),'--commerce',str(commerce),'--qa65',str(qa65),
            '--out',str(favout),'--chrome',args.chrome,'--chromedriver',args.chromedriver,'--commit',args.commit],favout,'QA7410-FAVICON.json',240,ns)
        item.update(case='FAVICON',variant='guest',path='favicon');report['cases'].append(item)
        for case,variant in selected:
            name=case.lower()+'-'+variant;out=args.out/name
            if lint.returncode!=0:item={'status':'BLOCKED','reason':'EXISTING_PHP_EXECUTOR_LINT_FAILED'}
            else:item=run_worker(['/usr/bin/python3','-I','-B',str(package/'metrics_worker.py'),'--package',str(package/'metrics'),
                '--private',str(owned/('m-'+name)),'--out',str(out),'--case',case,'--variant',variant,'--commit',args.commit],out,'QA7410-METRIC-WRAPPER.json',190,ns)
            item.update(case=case,variant=variant,path=name);report['cases'].append(item)
        report['input_members_after_run_exact']=all((package/x['path']).is_file() and sha((package/x['path']).read_bytes())==x['sha256'] for x in manifest['files'])
        report['status']='PASS' if all(x['status']=='PASS' for x in report['cases']) and report['input_members_after_run_exact'] else 'BLOCKED'
    except Exception as e:report['reason']=label(e)
    finally:
        if ns and ns!=args.outer_netns:report['final_namespace_cleanup']=drain_namespace(ns)
        if owned:shutil.rmtree(owned,ignore_errors=True)
        report['owned_package_removed']=owned is None or not owned.exists()
        if not report['owned_package_removed'] or report.get('final_namespace_cleanup',{}).get('remaining_processes',0):report['status']='BLOCKED'
        report['finished_utc']=now()
        (args.out/'QA7410-EXECUTION.json').write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'cases':len(report['cases']),'installations':0}))
    return 0 if report['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
