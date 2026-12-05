"""Pinned QA74-2 disposable restore task; caller secrets never enter the child."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

TASK = 'qa742-clean-restore-20261205-001'
# Materialized by finalize_submission.py after the restore bundle is immutable.
PINS = {
    "qa73-board-input-003.zip": "164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48",
    "qa73-commerce-concurrency-input-002.zip": "7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6",
    "qa73-native-account-input.zip": "b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1",
    "qa741-mail-input.zip": "409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81",
    "qa742-restore-input.zip": "b7d4062bbd5ad215e46a92f6dc4df099efe0bcdebb1d74606a1eeab08cff61f4",
    "run_qa742_restore.py": "6d81636b8fb505afb4682e959c902ec58a5809414931460d62ebf37b50c95b9b",
    "wsl_bootstrap.py": "a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415"
}


def require(value, label):
    if not value:
        raise RuntimeError(label)


def main():
    require(sys.platform=='win32' and Path(__file__).name=='_cloud_task.py','WINDOWS_INBOX_REQUIRED')
    workspace=Path.cwd().resolve()
    dest=Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
    require(dest.name=='artifacts' and dest.parent.name==TASK,'INBOX_TASK_CONTEXT')
    require(len(PINS)==7,'FINALIZED_INPUTS_REQUIRED')
    for name,pin in PINS.items():
        p=workspace/name
        require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<2000000,'INPUT_BOUND')
        require(hashlib.sha256(p.read_bytes()).hexdigest()==pin,'INPUT_PIN')
    allowed={'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','PATHEXT','USERPROFILE','LOCALAPPDATA','APPDATA',
        'PROGRAMDATA','PROGRAMFILES','PROGRAMFILES(X86)','PROCESSOR_ARCHITECTURE','PROCESSOR_ARCHITEW6432',
        'CLOUD_TASK_WORKSPACE','CLOUD_TASK_ARTIFACTS','CLOUD_SANDBOX_HELPERS','GITHUB_WORKSPACE','GITHUB_SHA'}
    env={k:v for k,v in os.environ.items() if k.upper() in allowed}
    checkout=Path(os.environ['CLOUD_SANDBOX_HELPERS']).resolve().parent
    p=subprocess.run(['git','-C',str(checkout),'rev-parse','HEAD'],stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=15)
    commit=p.stdout.decode('ascii').strip()
    require(p.returncode==0 and re.fullmatch(r'[a-f0-9]{40}',commit) and
        (not os.environ.get('GITHUB_SHA') or os.environ['GITHUB_SHA']==commit),'CHECKOUT_COMMIT_PIN')
    env['QA742_VERIFIED_COMMIT']=commit
    p=subprocess.run([sys.executable,'-I','-B',str(workspace/'run_qa742_restore.py')],
        cwd=workspace,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
        env=env,timeout=1725)
    require(len(p.stdout)<=2048,'WORKER_SUMMARY_BOUND')
    summary=json.loads(p.stdout)
    require(set(summary)=={'status','phase','restore_steps','wsl_cleanup_ok','reason'},'WORKER_SUMMARY_SHAPE')
    print(json.dumps({'task_id':TASK,**summary},separators=(',',':')))
    return p.returncode


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        label=str(error) if isinstance(error,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(error)) else 'INBOX_PRIVATE_ERROR_NO_RAW_OUTPUT'
        print(json.dumps({'task_id':TASK,'status':'BLOCKED','reason':label},separators=(',',':')))
        raise SystemExit(2)
