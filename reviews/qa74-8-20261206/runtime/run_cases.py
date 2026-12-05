"""No-install regression coordinator. Each case owns a separate fresh database."""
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
import zipfile

def now():return datetime.now(timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,label):
    if not ok:raise RuntimeError(label)
def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--sha256',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--commit',required=True)
    p.add_argument('--chrome',required=True);p.add_argument('--chromedriver',required=True);args=p.parse_args()
    report={'schema':'viksale.qa748.regression/v1','status':'BLOCKED','started_utc':now(),'checkout_commit':args.commit,
        'installations':0,'timeweb_requests':0,'external_mail_sent':0,'real_payments':0,'production_data_used':False,
        'timeweb_admission':'HOLD_UNCHANGED','fresh_database_per_case':True,'order_qa747_003_preserved':True,'full_order_chain_repeated':False,'cases':[]}
    owned=None
    try:
        need(os.name=='posix' and os.geteuid()==0,'DISPOSABLE_LINUX_CONTEXT')
        need(re.fullmatch(r'[a-f0-9]{40}',args.commit) is not None and re.fullmatch(r'[a-f0-9]{64}',args.sha256) is not None,'EXECUTION_PINS')
        need(args.bundle.is_relative_to(args.repo/'uploads') and not args.bundle.is_symlink(),'BUNDLE_REPOSITORY_SCOPE')
        raw=args.bundle.read_bytes();need(len(raw)<2000000 and sha(raw)==args.sha256,'BUNDLE_PIN')
        report['input_bundle']={'bytes':len(raw),'sha256':sha(raw)}
        args.out.mkdir(parents=True,exist_ok=True)
        owned=Path(tempfile.mkdtemp(prefix='qa748-owned-'));owned.chmod(0o700)
        with zipfile.ZipFile(args.bundle) as z:
            rows=z.infolist();names=[i.filename for i in rows]
            need(0<len(rows)<=100 and len(names)==len(set(names)) and sum(x.file_size for x in rows)<6000000,'BUNDLE_BOUNDS')
            manifest=json.loads(z.read('MANIFEST.json'));expected={x['path']:x for x in manifest['files']}
            need(manifest['schema']=='viksale.qa748.no-install-input/v1' and set(names)==set(expected)|{'MANIFEST.json'},'BUNDLE_MANIFEST')
            cases=manifest.get('selected_cases',['baseline-race','candidate-race','summary','p59'])
            need(cases in (['baseline-race','candidate-race','summary','p59'],['p59']),'FINITE_CASE_SELECTION')
            report['selected_cases']=cases
            for i in rows:
                path=PurePosixPath(i.filename)
                need(not path.is_absolute() and path.parts and '..' not in path.parts and path.as_posix()==i.filename and '\\' not in i.filename and not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16) and not i.flag_bits&1,'BUNDLE_PATH')
                b=z.read(i)
                if i.filename!='MANIFEST.json':need(len(b)==expected[i.filename]['bytes'] and sha(b)==expected[i.filename]['sha256'],'BUNDLE_MEMBER_PIN')
                dest=owned/'template'/i.filename;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(0o600)
        commerce=args.repo/'uploads/qa743-shop-http-20261205-002/qa73-commerce-concurrency-input-002.zip'
        qa65=args.repo/'uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip'
        for path,size,pin in [(commerce,1362514,'7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'),(qa65,2849929,'41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0')]:
            b=path.read_bytes();need(len(b)==size and sha(b)==pin,'BASELINE_ARCHIVE_PIN')
        report['candidate_tree_sha256']=json.loads((owned/'template/candidate/CANDIDATE-PINS.json').read_bytes())['candidate_tree_sha256']
        report['baseline_tree_sha256']=json.loads((owned/'template/baseline-candidate/CANDIDATE-PINS.json').read_bytes())['candidate_tree_sha256']
        for case in cases:
            case_root=owned/case;shutil.copytree(owned/'template',case_root)
            if case=='baseline-race':
                shutil.rmtree(case_root/'candidate');shutil.copytree(case_root/'baseline-candidate',case_root/'candidate')
            out=args.out/case;out.mkdir()
            env={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
            cmd=['/usr/bin/python3','-I','-B',str(case_root/'case_worker.py'),'--case',case,'--commerce',str(commerce),'--qa65',str(qa65),
                '--out',str(out),'--chrome',args.chrome,'--chromedriver',args.chromedriver,'--commit',args.commit]
            process=subprocess.Popen(cmd,cwd=case_root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
            timed_out=False
            try:stdout,_=process.communicate(timeout=180)
            except subprocess.TimeoutExpired:
                timed_out=True;os.killpg(process.pid,signal.SIGTERM)
                try:stdout,_=process.communicate(timeout=60)
                except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);stdout,_=process.communicate(timeout=10)
            need(len(stdout)<=4096,'CHILD_STDOUT_BOUND')
            primary=out/'QA748-SCENARIO.json'
            item={'case':case,'return_code':process.returncode,'timed_out':timed_out,'status':'BLOCKED'}
            if primary.is_file():
                b=primary.read_bytes();need(len(b)<1500000,'SCENARIO_REPORT_BOUND');r=json.loads(b)
                item.update(status=r['status'],primary_path=case+'/QA748-SCENARIO.json',primary_bytes=len(b),primary_sha256=sha(b),
                    candidate_tree_sha256=r.get('sources',{}).get('candidate_tree_sha256'),steps=len(r.get('steps',[])),
                    step_statuses={x['step']:x['status'] for x in r.get('steps',[])},cleanup=r.get('cleanup'))
                if timed_out or process.returncode not in (0,2):item['status']='BLOCKED'
            else:item['reason']='SCENARIO_RECEIPT_MISSING'
            report['cases'].append(item)
        report['status']='PASS' if all(x['status']=='PASS' for x in report['cases']) else 'BLOCKED'
    except Exception as e:
        report['reason']=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_COORDINATOR_FAILURE'
    finally:
        if owned:shutil.rmtree(owned,ignore_errors=True)
        report['owned_package_removed']=owned is None or not owned.exists()
        if not report['owned_package_removed']:report['status']='BLOCKED'
        report['finished_utc']=now()
        (args.out/'QA748-REGRESSION.json').write_bytes((json.dumps(report,ensure_ascii=True,indent=2)+'\n').encode())
    print(json.dumps({'status':report['status'],'cases':len(report['cases']),'installations':0}))
    return 0 if report['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
