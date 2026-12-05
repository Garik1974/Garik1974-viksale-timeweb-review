"""QA74-1: fresh WSL1, pinned mail input, no Timeweb request or credential."""
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import sys

TASK = 'qa741-mail-20261205-001'
INPUT_SHA = '409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81'
BOOT_SHA = 'a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415'
INPUT_SIZE = 21355
LINUX_ROOT = '/opt/viksale-qa741-mail'
LINUX_RESULT = '/opt/viksale-qa741-results'

EXTRACT = r'''
import hashlib,io,json,os,pathlib,stat,sys,zipfile
raw=sys.stdin.buffer.read(21356)
assert len(raw)==21355
assert hashlib.sha256(raw).hexdigest()=='409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81'
root=pathlib.Path('/opt/viksale-qa741-mail')
assert not root.exists()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    entries=z.infolist()
    names=[i.filename for i in entries]
    assert len(entries)==len(set(names))==11
    assert sum(i.file_size for i in entries)<200000
    for i in entries:
        p=pathlib.PurePosixPath(i.filename)
        assert not p.is_absolute() and p.parts and '..' not in p.parts
        assert '\\' not in i.filename and not i.is_dir()
        assert not stat.S_ISLNK(i.external_attr>>16) and i.file_size<50000
    root.mkdir(mode=0o700)
    for i in entries:
        p=root/i.filename
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(z.read(i))
        p.chmod(0o400)
print('QA741_INPUT_EXTRACTED')
'''

PROVISION_GUARD = r'''
from pathlib import Path
p=Path('/usr/sbin/policy-rc.d')
assert not p.is_symlink()
p.write_text('#!/bin/sh\nexit 101\n')
p.chmod(0o755)
print('QA741_NO_SERVICE_START')
'''

READ_RESULT = r'''
from pathlib import Path
import sys
p=Path('/opt/viksale-qa741-results/QA741-MAIL-RESULT.json')
assert not p.is_symlink() and p.is_file() and p.stat().st_size<=65536
sys.stdout.buffer.write(p.read_bytes())
'''


def require(value, label):
    if not value:
        raise RuntimeError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = {
        'schema': 'viksale.qa741.disposable-executor/v1', 'status': 'BLOCKED',
        'task_id': TASK, 'phase': 'INPUT_GUARDS',
        'observed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'timeweb_requests': 0, 'timeweb_mutations': 0,
        'mode': 'DISPOSABLE_VM_LOOPBACK', 'kernel_egress_denial_claimed': False,
        'workflow_changed': False, 'wsl_features_or_defaults_changed': False,
        'inherited_credentials_forwarded': False, 'wsl_cleanup_ok': False,
    }
    runtime = None
    outcome = None
    artifacts = None
    try:
        require(sys.platform == 'win32' and platform.machine().lower() in ('amd64','x86_64'), 'WINDOWS_AMD64_REQUIRED')
        root = Path(__file__).resolve().parent
        require(root == Path.cwd().resolve(), 'TASK_WORKSPACE_REQUIRED')
        artifacts = Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
        require(artifacts.name == 'artifacts' and artifacts.parent.name == TASK, 'TASK_ARTIFACT_GUARD')
        require(artifacts != root and root not in artifacts.parents, 'ARTIFACTS_OUTSIDE_INPUT')
        require(re.fullmatch(r'[a-f0-9]{40}', os.environ.get('QA741_VERIFIED_COMMIT','')) is not None, 'CHECKOUT_COMMIT_REQUIRED')
        report['workflow_commit'] = os.environ['QA741_VERIFIED_COMMIT']
        report['windows_version'] = platform.version()
        report['windows_python_version'] = platform.python_version()
        inp = root/'qa741-mail-input.zip'
        boot = root/'wsl_bootstrap.py'
        require(not inp.is_symlink() and inp.stat().st_size == INPUT_SIZE and sha(inp) == INPUT_SHA, 'INPUT_ZIP_PIN')
        require(not boot.is_symlink() and sha(boot) == BOOT_SHA, 'BOOTSTRAP_PIN')
        report['input_archive_sha256'] = INPUT_SHA
        report['bootstrap_sha256'] = BOOT_SHA
        spec = importlib.util.spec_from_file_location('qa741_owned_bootstrap', boot)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        runtime = module.DisposableWSL(budget=1500)
        with runtime:
            report['rootfs_sha256_verified'] = True
            report['rootfs_sha256'] = module.ROOTFS_SHA256
            runtime.phase = 'PREVENT_SERVICE_START'
            p=runtime.linux(['/usr/bin/python3','-B','-c',PROVISION_GUARD],timeout=30)
            require(p.stdout.strip()==b'QA741_NO_SERVICE_START','SERVICE_START_GUARD')
            runtime.phase = 'PACKAGE_INDEX'
            runtime.linux(['/usr/bin/apt-get','-o','Acquire::Retries=0','-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30','update'],timeout=300)
            runtime.phase = 'INSTALL_ISOLATED_PHP'
            runtime.linux(['/usr/bin/apt-get','-o','Acquire::Retries=0','-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30','install','--no-install-recommends','-y','php8.3-cli','php8.3-mbstring'],timeout=450)
            runtime.phase = 'EXTRACT_PINNED_INPUT'
            p=runtime.linux(['/usr/bin/python3','-B','-c',EXTRACT],data=inp.read_bytes(),timeout=30)
            require(p.stdout.strip()==b'QA741_INPUT_EXTRACTED','INPUT_EXTRACTION_FAILED')
            runtime.phase = 'MAIL_ACCEPTANCE'
            p=runtime.linux(['/usr/bin/python3','-B',LINUX_ROOT+'/harness/run.py','--package-root',LINUX_ROOT,
                '--artifact-dir',LINUX_RESULT,'--isolation-mode','DISPOSABLE_VM_LOOPBACK'],timeout=180,check=False)
            report['harness_exit_code'] = p.returncode
            require(len(p.stdout)<=2048,'HARNESS_SUMMARY_BOUND')
            summary=json.loads(p.stdout)
            require(set(summary)=={'status','artifact','steps','cleanup'} and summary['artifact']=='QA741-MAIL-RESULT.json','HARNESS_SUMMARY_SHAPE')
            runtime.phase = 'COLLECT_SAFE_RESULT'
            result=runtime.linux(['/usr/bin/python3','-B','-c',READ_RESULT],timeout=30)
            require(len(result.stdout)<=65536,'RESULT_BOUND')
            outcome=json.loads(result.stdout)
            require(outcome.get('schema')=='viksale.qa74-1.closed-test-mail-acceptance/v1','RESULT_SCHEMA')
            require(outcome.get('status') in ('PASS','FAIL','BLOCKED'),'RESULT_STATUS')
            require(outcome.get('status')==summary['status'],'RESULT_SUMMARY_MATCH')
            if outcome['status']=='PASS':
                require(outcome.get('cleanup',{}).get('completed') is True,'MAIL_OWNED_CLEANUP')
                require(len(outcome.get('steps',[]))==9 and all(s.get('status')=='PASS' for s in outcome['steps']),'MAIL_ACCEPTANCE_COMPLETE')
                require(outcome.get('receiver',{}).get('counts',{}).get('accepted_messages')==2,'MAIL_RECEIPT_COUNT')
            report['status']=outcome['status']
            report['phase']='FINISHED'
            report['mail_steps']=len(outcome.get('steps',[]))
            require((p.returncode==0)==(outcome['status']=='PASS'),'HARNESS_EXIT_MATCH')
    except Exception as error:
        safe = str(error)
        report['reason'] = safe if re.fullmatch(r'[A-Z0-9_]{1,80}',safe) else 'EXECUTOR_PRIVATE_ERROR_NO_RAW_OUTPUT'
        report['status']='BLOCKED' if outcome is None else 'FAIL'
        if runtime is not None:
            report['phase']=runtime.phase
            report['tool_exit_code']=runtime.tool_exit
    finally:
        if runtime is not None:
            report['wsl_cleanup_ok']=runtime.cleanup_ok
        if report['status']=='PASS' and not report['wsl_cleanup_ok']:
            report['status']='BLOCKED'
            report['reason']='OWNED_RUNTIME_CLEANUP_FAILED'
        if artifacts is not None:
            artifacts.mkdir(parents=True,exist_ok=True)
            if outcome is not None:
                (artifacts/'QA741-MAIL-RESULT.json').write_text(json.dumps(outcome,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
            (artifacts/'QA741-EXECUTOR-RESULT.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:report.get(key) for key in ('status','phase','mail_steps','wsl_cleanup_ok','reason')}))
    return 0 if report['status']=='PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
