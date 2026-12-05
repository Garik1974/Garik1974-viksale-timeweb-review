"""QA746 owned sandbox entry. Inherited connector credentials are not forwarded."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

TASK='qa747-shop-browser-candidate-20261205-001'
PINS={'qa73-commerce-concurrency-input-002.zip': '7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6', 'qa65-inputs-v2.zip': '41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0', 'wsl_bootstrap.py': 'a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415', 'windows_owned.py': '37e1f9418a9242f2f7acac732524f657eeb52184c58391f747af79fbed9003ae', 'qa747-attachment.zip': 'cb131e09c206d018cfedbfe58cba5241827ca3f8bb6d1efec7864a5d6cde603b', 'run_qa747.py': '62c5eeb96a011db9afd73f6bbe4583cc2c72152687ae6eef6c0e58cdf10b6f2b'}

def require(ok,reason):
    if not ok:raise RuntimeError(reason)

def main():
    require(sys.platform=='win32' and Path(__file__).name=='_cloud_task.py','WINDOWS_INBOX_REQUIRED')
    root=Path.cwd().resolve();target=Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
    require(target.name=='artifacts' and target.parent.name==TASK,'INBOX_TASK_CONTEXT')
    require(len(PINS)==6,'FINALIZED_INPUTS_REQUIRED')
    for name,pin in PINS.items():
        path=root/name
        require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<4000000,'INPUT_BOUND')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==pin,'INPUT_PIN')
    allowed={'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','PATHEXT','USERPROFILE','LOCALAPPDATA','APPDATA',
        'PROGRAMDATA','PROGRAMFILES','PROGRAMFILES(X86)','PROCESSOR_ARCHITECTURE','PROCESSOR_ARCHITEW6432',
        'CLOUD_TASK_WORKSPACE','CLOUD_TASK_ARTIFACTS','CLOUD_SANDBOX_HELPERS','GITHUB_WORKSPACE','GITHUB_SHA'}
    env={k:v for k,v in os.environ.items() if k.upper() in allowed}
    checkout=Path(os.environ['CLOUD_SANDBOX_HELPERS']).resolve().parent
    result=subprocess.run(['git','-C',str(checkout),'rev-parse','HEAD'],stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=15)
    commit=result.stdout.decode('ascii').strip()
    require(result.returncode==0 and re.fullmatch(r'[a-f0-9]{40}',commit) and
        (not os.environ.get('GITHUB_SHA') or os.environ['GITHUB_SHA']==commit),'CHECKOUT_COMMIT_PIN')
    env['QA746_VERIFIED_COMMIT']=commit
    result=subprocess.run([sys.executable,'-I','-B',str(root/'run_qa747.py')],cwd=root,
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=1725)
    require(len(result.stdout)<=2048,'WORKER_SUMMARY_BOUND')
    summary=json.loads(result.stdout)
    require(set(summary)=={'task_id','status','phase','wsl_cleanup_ok'} and summary['task_id']==TASK,'WORKER_SUMMARY_SHAPE')
    print(json.dumps(summary,separators=(',',':')))
    return result.returncode

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        label=str(error) if isinstance(error,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(error)) else 'INBOX_PRIVATE_ERROR_NO_RAW_OUTPUT'
        print(json.dumps({'task_id':TASK,'status':'BLOCKED','reason':label},separators=(',',':')))
        raise SystemExit(2)
