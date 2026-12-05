"""QA73 isolated concurrency continuation; no Site Handler or target-host calls."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import zipfile

TASK_ID = 'qa73-commerce-concurrency-20261205-002'
BASE_PIN = 'ff5fae4ebef5ee6794182fc04e0301a7ed88da5583467ba2e214fb73e5f6dc2c'


def fail(reason):
    raise RuntimeError(reason)


def prepare_archive(base_path, out_path, overrides):
    if hashlib.sha256(base_path.read_bytes()).hexdigest() != BASE_PIN:
        fail('QA72_INPUT_PIN_MISMATCH')
    with zipfile.ZipFile(base_path) as z:
        entries = z.infolist()
        if len(entries) != len({x.filename for x in entries}) or len(entries) > 126:
            fail('QA72_INPUT_MEMBER_LIST')
        payload = {}
        for item in entries:
            p = PurePosixPath(item.filename)
            if (p.is_absolute() or '..' in p.parts or '\\' in item.filename
                    or p.parts[0] not in ('runtime','harness','inputs')
                    or stat.S_ISLNK(item.external_attr >> 16) or item.flag_bits & 1
                    or item.file_size > 2 * 1024 * 1024 or item.is_dir()):
                fail('QA72_INPUT_MEMBER_UNSAFE')
            payload[item.filename] = z.read(item)
    if set(overrides) != {'harness/run.py','harness/concurrency.py'}:
        fail('OVERRIDE_SCOPE')
    payload.update(overrides)
    with zipfile.ZipFile(out_path, 'x', compression=zipfile.ZIP_STORED) as z:
        for name, body in sorted(payload.items()):
            info = zipfile.ZipInfo(name, date_time=(2026,12,5,0,0,0))
            info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            z.writestr(info, body, compress_type=zipfile.ZIP_STORED)
    return payload


def main():
    if sys.platform != 'win32' or Path(__file__).name != '_cloud_task.py':
        fail('EXISTING_WINDOWS_INBOX_REQUIRED')
    artifacts = Path(os.environ.get('CLOUD_TASK_ARTIFACTS','')).resolve()
    if artifacts.name != 'artifacts' or artifacts.parent.name != TASK_ID:
        fail('INBOX_CONTEXT_MISMATCH')
    base = Path('qa72-commerce-shop-retry-inputs.zip').resolve(strict=True)
    overrides = {}
    overlay_pins = json.loads(os.environ['QA73_OVERLAY_PINS'])
    if set(overlay_pins) != {'harness/run.py','harness/concurrency.py'}:
        fail('OVERLAY_MANIFEST_SCOPE')
    for name,pin in overlay_pins.items():
        raw = (Path('qa73') / Path(name).name).read_bytes()
        if len(raw) > 40000 or hashlib.sha256(raw).hexdigest() != pin:
            fail('OVERLAY_PIN_MISMATCH')
        overrides[name] = raw
    archive = Path('qa73-commerce-concurrency-input.zip').resolve()
    payload = prepare_archive(base, archive, overrides)
    pin = hashlib.sha256(archive.read_bytes()).hexdigest()
    if pin != os.environ['QA73_PREPARED_INPUTS_SHA256']:
        fail('PREPARED_INPUT_PIN_MISMATCH')
    helpers_dir = Path('qa73-commerce-tools')
    helpers_dir.mkdir(mode=0o700)
    for name in ('runtime/windows_http_bridge.py','runtime/wsl_bootstrap.py'):
        with (helpers_dir / Path(name).name).open('xb') as f:
            f.write(payload[name])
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
    if (checkout.returncode or not re.fullmatch(r'[a-f0-9]{40}',commit)
            or os.environ.get('GITHUB_SHA') != commit):
        fail('CHECKOUT_COMMIT_MISMATCH')
    environment['QA72_COMMERCE_VERIFIED_COMMIT'] = commit
    source_manifest = json.loads(payload['inputs/manifest.json'])
    source_pins = {x['path']:x['sha256'] for x in source_manifest['files']}
    for path,source_pin in source_pins.items():
        if hashlib.sha256(payload['inputs/site/'+path]).hexdigest() != source_pin:
            fail('APPLICATION_SOURCE_PIN_MISMATCH')
    provenance = {
        'schema':'viksale.qa73.commerce.provenance/v1',
        'source_repo':'Garik1974/Garik1974-viksale-timeweb-review',
        'source_report_commit':'7d988dd1ee0fe626c6937d6f7c504486d5a09112',
        'base_input_sha256':BASE_PIN,'prepared_input_sha256':pin,
        'workflow_commit':commit,'overlay_sha256':overlay_pins,
        'application_file_count':len(source_pins),'application_file_pins':source_pins,
        'application_files_modified':False,'runtime_files_modified':False,
        'timeweb_requests':0,'external_mail_requested':False,'real_payments_requested':False,
        'github_token_forwarded':False,'site_handler_secret_forwarded':False,
        'original_sequential_checkout_loop_replaced':True,
        'supersedes_only':'QA72 sequential checkout limitation',
        'prior_observer_run':47532985190,
        'observer_correction':'Resolve lock owners via engine transaction IDs; P_S thread is lock-object creator',
    }
    (artifacts/'QA73-COMMERCE-SOURCE-PROVENANCE.json').write_text(
        json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    child = subprocess.run([sys.executable,'-I',str(helpers_dir/'windows_http_bridge.py'),
                            '--input-archive',str(archive),'--sha256',pin],
                           stdin=subprocess.DEVNULL,capture_output=True,env=environment,timeout=1700)
    if len(child.stdout) > 4096:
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
