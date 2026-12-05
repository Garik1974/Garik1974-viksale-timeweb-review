"""QA74-2: restore fixed synthetic inputs in one fresh, owned WSL1 sandbox."""
import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import sys
import zipfile

TASK = 'qa742-clean-restore-20261205-001'
BOOT_SHA = 'a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415'
LINUX_ROOT = '/opt/viksale-qa742-restore'
LINUX_RESULT = '/opt/viksale-qa742-results'
# The small restore bundle is pinned only after the independent harness is final.
BUNDLE_SHA = 'b7d4062bbd5ad215e46a92f6dc4df099efe0bcdebb1d74606a1eeab08cff61f4'
BUNDLE_SIZE = 22896
INPUTS = {
    'qa73-native-account-input.zip': ('native.zip', 1384375, 'b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1'),
    'qa73-board-input-003.zip': ('board.zip', 1325553, '164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48'),
    'qa73-commerce-concurrency-input-002.zip': ('shop.zip', 1362514, '7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'),
    'qa741-mail-input.zip': ('mail.zip', 21355, '409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81'),
}
PACKAGES = [
    'ca-certificates', 'openssl', 'mysql-server-core-8.0', 'mysql-client-core-8.0',
    'php8.3-cli', 'php8.3-cgi', 'php8.3-mysql', 'php8.3-mbstring', 'php8.3-gd',
    'lighttpd', 'lighttpd-mod-openssl',
]

PROVISION_GUARD = r'''
from pathlib import Path
p=Path('/usr/sbin/policy-rc.d')
assert not p.is_symlink()
p.write_text('#!/bin/sh\nexit 101\n')
p.chmod(0o755)
r=Path('/opt/viksale-qa742-restore')
assert not r.exists()
r.mkdir(mode=0o700)
(r/'archives').mkdir(mode=0o700)
print('QA742_FRESH_ROOT_NO_SERVICE_START')
'''

STAGE = r'''
import hashlib,pathlib,sys
name,pin,size=sys.argv[1:]
assert name in ('native.zip','board.zip','shop.zip','mail.zip')
size=int(size)
assert 0<size<2000000
raw=sys.stdin.buffer.read(size+1)
assert len(raw)==size and hashlib.sha256(raw).hexdigest()==pin
p=pathlib.Path('/opt/viksale-qa742-restore/archives')/name
with p.open('xb') as f:f.write(raw)
p.chmod(0o400)
print('QA742_ARCHIVE_STAGED')
'''

EXTRACT = r'''
import hashlib,io,pathlib,stat,sys,unicodedata,zipfile
pin,size=sys.argv[1:]
size=int(size)
assert 0<size<2000000
raw=sys.stdin.buffer.read(size+1)
assert len(raw)==size and hashlib.sha256(raw).hexdigest()==pin
root=pathlib.Path('/opt/viksale-qa742-restore')
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    rows=z.infolist()
    names=[i.filename for i in rows]
    assert 0<len(rows)<=100
    assert len(names)==len(set(names))==len(set(unicodedata.normalize('NFC',n).casefold() for n in names))
    assert sum(i.file_size for i in rows)<4000000
    for i in rows:
        p=pathlib.PurePosixPath(i.filename)
        assert not p.is_absolute() and p.parts and '..' not in p.parts
        assert '\\' not in i.filename and not i.is_dir() and p.parts[0]!='archives'
        assert not stat.S_ISLNK(i.external_attr>>16) and i.file_size<1500000
    for i in rows:
        p=root/i.filename
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(z.read(i))
        p.chmod(0o400)
print('QA742_RESTORE_BUNDLE_EXTRACTED')
'''

COLLECT = r'''
import io,pathlib,re,stat,sys,zipfile
root=pathlib.Path('/opt/viksale-qa742-results')
assert root.is_dir() and not root.is_symlink()
files=sorted(p for p in root.rglob('*') if p.is_file())
assert 0<len(files)<=200
total=0
for p in files:
    assert not p.is_symlink() and all(not x.is_symlink() for x in p.parents)
    name=p.relative_to(root).as_posix()
    assert re.fullmatch(r'[A-Za-z0-9._/-]+',name)
    ok=(len(p.relative_to(root).parts)==1 and p.suffix=='.json') or (name.startswith('RESTORE-SQL/') and p.suffix=='.sql') or (name.startswith('RESTORE-MEDIA/') and p.suffix in ('.png','.webp','.json'))
    assert ok
    total+=p.stat().st_size
    assert p.stat().st_size<=4000000 and total<=12*1024*1024
assert (root/'QA742-RESTORE-RESULT.json').is_file()
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.writestr(p.relative_to(root).as_posix(),p.read_bytes())
assert buf.tell()<=12*1024*1024
sys.stdout.buffer.write(buf.getvalue())
'''


def require(value, label):
    if not value:
        raise RuntimeError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = {
        'schema': 'viksale.qa742.disposable-executor/v1', 'status': 'BLOCKED',
        'task_id': TASK, 'phase': 'INPUT_GUARDS',
        'observed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'timeweb_requests': 0, 'timeweb_mutations': 0, 'external_mail_sent': 0,
        'mode': 'DISPOSABLE_VM_LOOPBACK', 'kernel_egress_denial_claimed': False,
        'workflow_changed': False, 'wsl_features_or_defaults_changed': False,
        'inherited_credentials_forwarded': False, 'wsl_cleanup_ok': False,
        'qa73_matrix_repeated': False, 'qa741_mail_matrix_repeated': False,
        'apt_requested_packages': PACKAGES,
    }
    runtime = None
    outcome = None
    artifacts = None
    collected = {}
    try:
        require(sys.platform == 'win32' and platform.machine().lower() in ('amd64','x86_64'), 'WINDOWS_AMD64_REQUIRED')
        root = Path(__file__).resolve().parent
        require(root == Path.cwd().resolve(), 'TASK_WORKSPACE_REQUIRED')
        artifacts = Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
        require(artifacts.name == 'artifacts' and artifacts.parent.name == TASK, 'TASK_ARTIFACT_GUARD')
        require(artifacts != root and root not in artifacts.parents, 'ARTIFACTS_OUTSIDE_INPUT')
        commit=os.environ.get('QA742_VERIFIED_COMMIT','')
        require(re.fullmatch(r'[a-f0-9]{40}',commit) is not None, 'CHECKOUT_COMMIT_REQUIRED')
        report['workflow_commit'] = commit
        report['windows_version'] = platform.version()
        report['windows_python_version'] = platform.python_version()
        boot = root/'wsl_bootstrap.py'
        bundle = root/'qa742-restore-input.zip'
        require(not boot.is_symlink() and sha(boot) == BOOT_SHA, 'BOOTSTRAP_PIN')
        require(not bundle.is_symlink() and bundle.stat().st_size == BUNDLE_SIZE and sha(bundle) == BUNDLE_SHA, 'RESTORE_BUNDLE_PIN')
        report['restore_bundle_sha256'] = BUNDLE_SHA
        report['bootstrap_sha256'] = BOOT_SHA
        report['archive_pins'] = {}
        for name,(_,size,pin) in INPUTS.items():
            p=root/name
            require(not p.is_symlink() and p.stat().st_size==size and sha(p)==pin,'SCENARIO_ARCHIVE_PIN')
            report['archive_pins'][name]={'bytes':size,'sha256':pin}
        spec = importlib.util.spec_from_file_location('qa742_owned_bootstrap', boot)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        runtime = module.DisposableWSL(budget=1500)
        with runtime:
            report['rootfs_sha256_verified'] = True
            report['rootfs_sha256'] = module.ROOTFS_SHA256
            runtime.phase = 'PREVENT_SERVICE_START'
            p=runtime.linux(['/usr/bin/python3','-B','-c',PROVISION_GUARD],timeout=30)
            require(p.stdout.strip()==b'QA742_FRESH_ROOT_NO_SERVICE_START','SERVICE_START_GUARD')
            runtime.phase = 'PACKAGE_INDEX'
            runtime.linux(['/usr/bin/apt-get','-o','Acquire::Retries=0','-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30','update'],timeout=300)
            runtime.phase = 'INSTALL_ISOLATED_RUNTIME'
            runtime.linux(['/usr/bin/apt-get','-o','Acquire::Retries=0','-o','Acquire::http::Timeout=30','-o','Acquire::https::Timeout=30','install','--no-install-recommends','-y']+PACKAGES,timeout=450)
            runtime.phase = 'STAGE_EXACT_SCENARIO_ARCHIVES'
            for name,(dest,size,pin) in INPUTS.items():
                p=runtime.linux(['/usr/bin/python3','-B','-c',STAGE,dest,pin,str(size)],data=(root/name).read_bytes(),timeout=30)
                require(p.stdout.strip()==b'QA742_ARCHIVE_STAGED','ARCHIVE_STAGING_FAILED')
            runtime.phase = 'EXTRACT_PINNED_RESTORE_BUNDLE'
            p=runtime.linux(['/usr/bin/python3','-B','-c',EXTRACT,BUNDLE_SHA,str(BUNDLE_SIZE)],data=bundle.read_bytes(),timeout=30)
            require(p.stdout.strip()==b'QA742_RESTORE_BUNDLE_EXTRACTED','RESTORE_EXTRACTION_FAILED')
            runtime.phase = 'CLEAN_SYNTHETIC_RESTORE'
            p=runtime.linux(['/usr/bin/python3','-B',LINUX_ROOT+'/harness/restore.py','--package-root',LINUX_ROOT,
                '--artifact-dir',LINUX_RESULT,'--isolation-mode','DISPOSABLE_VM_LOOPBACK'],timeout=480,check=False)
            report['harness_exit_code'] = p.returncode
            require(len(p.stdout)<=2048,'HARNESS_SUMMARY_BOUND')
            summary=json.loads(p.stdout)
            require(set(summary)=={'status','artifact','steps','cleanup'} and summary['artifact']=='QA742-RESTORE-RESULT.json','HARNESS_SUMMARY_SHAPE')
            runtime.phase = 'COLLECT_SAFE_ARTIFACTS'
            result=runtime.linux(['/usr/bin/python3','-B','-c',COLLECT],timeout=30)
            require(0<len(result.stdout)<=12*1024*1024,'RESULT_ARCHIVE_BOUND')
            with zipfile.ZipFile(io.BytesIO(result.stdout)) as z:
                rows=z.infolist()
                names=[x.filename for x in rows]
                require(0<len(names)<=200 and len(set(n.casefold() for n in names))==len(names),'RESULT_ENTRY_COUNT')
                require(sum(x.file_size for x in rows)<=12*1024*1024,'RESULT_EXPANSION_BOUND')
                for item in rows:
                    rel=PurePosixPath(item.filename)
                    require(not rel.is_absolute() and '..' not in rel.parts and '\\' not in item.filename and not item.is_dir() and not stat.S_ISLNK(item.external_attr>>16),'RESULT_SAFE_PATH')
                    require(re.fullmatch(r'[A-Za-z0-9._/-]+',item.filename) is not None,'RESULT_NAME')
                    allowed=(len(rel.parts)==1 and rel.suffix=='.json') or (rel.parts[0]=='RESTORE-SQL' and rel.suffix=='.sql') or (rel.parts[0]=='RESTORE-MEDIA' and rel.suffix in ('.png','.webp','.json'))
                    require(allowed,'RESULT_ARTIFACT_ALLOWLIST')
                    collected[item.filename]=z.read(item)
            outcome=json.loads(collected['QA742-RESTORE-RESULT.json'])
            require(outcome.get('schema')=='viksale.qa742.clean-restore/v1','RESULT_SCHEMA')
            require(outcome.get('status') in ('PASS','FAIL','BLOCKED'),'RESULT_STATUS')
            require(outcome.get('status')==summary['status'],'RESULT_SUMMARY_MATCH')
            steps=outcome.get('outcome',{}).get('steps',[])
            if outcome['status']=='PASS':
                require(outcome.get('cleanup',{}).get('completed') is True,'RESTORE_OWNED_CLEANUP')
                require(steps and all(s.get('status')=='PASS' for s in steps),'RESTORE_ACCEPTANCE_COMPLETE')
                require([s.get('name') for s in steps]==[
                    'FOUR_EXACT_ARCHIVES_MATERIALIZED_AND_PINNED',
                    'NATIVE_FILES_RESTORED_SEPARATE_ROOT',
                    'MAIL_CANDIDATE_MATERIALIZED_ONLY',
                    'BOARD_SCHEMA_AND_PREPARED_SYNTHETIC_SNAPSHOT_RESTORED',
                    'SHOP_SCHEMA_AND_EXISTING_SYNTHETIC_SEED_RESTORED',
                    'RESTORED_ONE_ID_PUBLIC_CARD_AND_EXACT_PHOTO',
                ],'RESTORE_REQUIRED_STEPS')
                board=outcome.get('board',{})
                require(board.get('ids',{}).get('listing')==74201 and board.get('ids',{}).get('photo')==74203
                    and board.get('public_image_exact_snapshot_bytes') is True
                    and board.get('native_http_requests')==2,'RESTORE_ONE_CARD_PHOTO_PROOF')
                require(outcome.get('timeweb_requests')==0 and outcome.get('production_data_read') is False
                    and outcome.get('mail_runtime_executed') is False
                    and outcome.get('prior_acceptance_suites_reexecuted') is False,'RESTORE_AUTHORIZED_SCOPE')
            report['status']=outcome['status']
            report['phase']='FINISHED'
            report['restore_steps']=len(steps)
            report['collected_artifacts']=[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(collected.items())]
            require((p.returncode==0)==(outcome['status']=='PASS'),'HARNESS_EXIT_MATCH')
    except Exception as error:
        safe = str(error)
        report['reason'] = safe if re.fullmatch(r'[A-Z0-9_]{1,100}',safe) else 'EXECUTOR_PRIVATE_ERROR_NO_RAW_OUTPUT'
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
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        if artifacts is not None:
            artifacts.mkdir(parents=True,exist_ok=True)
            for name,data in collected.items():
                p=artifacts.joinpath(*PurePosixPath(name).parts)
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data)
            (artifacts/'QA742-EXECUTOR-RESULT.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:report.get(key) for key in ('status','phase','restore_steps','wsl_cleanup_ok','reason')}))
    return 0 if report['status']=='PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
