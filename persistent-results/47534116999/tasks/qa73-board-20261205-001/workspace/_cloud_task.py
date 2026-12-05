"""QA73 Board: pinned source and synthetic data in one disposable runner."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import zipfile

TASK_ID = 'qa73-board-20261205-001'

def fail(reason):
    raise RuntimeError(reason)

def main():
    if sys.platform != 'win32' or Path(__file__).name != '_cloud_task.py':
        fail('EXISTING_WINDOWS_INBOX_REQUIRED')
    artifacts = Path(os.environ.get('CLOUD_TASK_ARTIFACTS', '')).resolve()
    if artifacts.name != 'artifacts' or artifacts.parent.name != TASK_ID:
        fail('INBOX_CONTEXT_MISMATCH')
    archive = Path('qa73-board-input.zip').resolve(strict=True)
    raw = archive.read_bytes()
    pin = os.environ.get('QA73_BOARD_INPUT_SHA256', '')
    if (archive.is_symlink() or not re.fullmatch(r'[a-f0-9]{64}', pin)
            or len(raw) != int(os.environ['QA73_BOARD_INPUT_BYTES'])
            or len(raw) > 8 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != pin):
        fail('INPUT_ARCHIVE_PIN_MISMATCH')
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        if (not entries or len(entries) > 512
                or len(entries) != len({e.filename for e in entries})
                or sum(e.file_size for e in entries) > 16 * 1024 * 1024):
            fail('INPUT_MEMBER_LIST')
        for e in entries:
            p = PurePosixPath(e.filename)
            if (p.is_absolute() or '..' in p.parts or '\\' in e.filename
                    or p.as_posix() != e.filename or e.is_dir()
                    or p.parts[0] not in ('runtime', 'harness', 'inputs')
                    or '__pycache__' in p.parts or e.flag_bits & 1
                    or stat.S_ISLNK(e.external_attr >> 16)
                    or e.file_size > 2 * 1024 * 1024):
                fail('INPUT_MEMBER_UNSAFE')
        source = json.loads(z.read('inputs/manifest.json'))
        for e in source['app']:
            body = z.read('inputs/app/' + e['path'])
            if len(body) != e['bytes'] or hashlib.sha256(body).hexdigest() != e['sha256']:
                fail('APPLICATION_SOURCE_PIN_MISMATCH')
        for e in source['ddl']:
            body = z.read('inputs/' + e['path'])
            if len(body) != e['bytes'] or hashlib.sha256(body).hexdigest() != e['sha256']:
                fail('DDL_SOURCE_PIN_MISMATCH')
        helpers_dir = Path('qa73-board-tools')
        helpers_dir.mkdir(mode=0o700)
        for name in ('runtime/windows_board_bridge.py', 'runtime/wsl_bootstrap.py'):
            with (helpers_dir / Path(name).name).open('xb') as f:
                f.write(z.read(name))
    allowed = {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','PATHEXT',
               'USERPROFILE','LOCALAPPDATA','APPDATA','PROGRAMDATA','PROGRAMFILES',
               'PROGRAMFILES(X86)','PROCESSOR_ARCHITECTURE','PROCESSOR_ARCHITEW6432',
               'CLOUD_TASK_WORKSPACE','CLOUD_TASK_ARTIFACTS','CLOUD_SHARED_WORKSPACE',
               'CLOUD_SANDBOX_HELPERS','GITHUB_WORKSPACE','GITHUB_SHA'}
    environment = {k:v for k,v in os.environ.items() if k.upper() in allowed}
    helpers = Path(os.environ['CLOUD_SANDBOX_HELPERS']).resolve()
    checkout = subprocess.run(['git','-C',str(helpers.parent),'rev-parse','HEAD'],
                              stdin=subprocess.DEVNULL,capture_output=True,env=environment,timeout=15)
    commit = checkout.stdout.decode('ascii').strip()
    if (checkout.returncode or not re.fullmatch(r'[a-f0-9]{40}', commit)
            or os.environ.get('GITHUB_SHA') != commit):
        fail('CHECKOUT_COMMIT_MISMATCH')
    provenance = {
        'schema':'viksale.qa73.board.provenance/v1',
        'source_repo':'Garik1974/Garik1974-viksale-timeweb-review',
        'source_report_commit':'7d988dd1ee0fe626c6937d6f7c504486d5a09112',
        'input_archive_sha256':pin, 'input_archive_bytes':len(raw),
        'workflow_commit':commit, 'input_files':len(entries),
        'application_file_count':len(source['app']), 'ddl_file_count':len(source['ddl']),
        'application_php_changes':0, 'original_missing_relations_recovered':11,
        'timeweb_requests':0, 'external_mail_requested':False, 'real_payments_requested':False,
        'production_data_requested':False, 'github_token_forwarded':False,
        'site_handler_secret_forwarded':False,
    }
    (artifacts / 'QA73-BOARD-SOURCE-PROVENANCE.json').write_text(
        json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    child = subprocess.run([sys.executable,'-I',str(helpers_dir / 'windows_board_bridge.py'),
                            '--input-archive',str(archive),'--sha256',pin],
                           stdin=subprocess.DEVNULL,capture_output=True,env=environment,timeout=1740)
    if len(child.stdout) > 16384:
        fail('BRIDGE_SUMMARY_LIMIT')
    summary = json.loads(child.stdout.decode('utf-8'))
    print(json.dumps({'task_id':TASK_ID,'status':summary.get('status'),
                      'exit_code':child.returncode,'workflow_commit':commit,
                      'timeweb_changed':False,'production_ready':False},separators=(',',':')))
    return child.returncode

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        reason = str(error) if isinstance(error,RuntimeError) and re.fullmatch(r'[A-Z0-9_]+',str(error)) else 'QA73_ENTRYPOINT_FAILED'
        print(json.dumps({'task_id':TASK_ID,'status':'BLOCKED','reason':reason},separators=(',',':')))
        raise SystemExit(2)
