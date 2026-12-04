"""Read one already-reviewed member from the existing snapshot commit. No site access."""
import hashlib
import io
import json
import os
import re
import subprocess
import zipfile
from pathlib import Path

COMMIT = '46105bb9a701213448588f85b8f21bbd7f4aa0e3'
ARCHIVE = 'backups/2026-12-04/VikSale-Timeweb-source-reviewed.zip'
MEMBER = 'viksale-review-20261203/public_html/board-dispatch.php'
PIN = '655db506f707bddb45641f4e4dabe728b3a99dc0ba9d5d33936cfb1f99d0e4ef'
repo = Path(os.environ['CLOUD_SANDBOX_HELPERS']).resolve().parent
out = Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
env = {k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','PATHEXT'}}
receipt = {'schema':'viksale.qa63.source-gap.v1','source_commit':COMMIT,'archive':ARCHIVE,'member':MEMBER,'site_requests':0,'database_connections':0,'business_http_test_executed':False,'repository_source_changed':False}
try:
    proc = subprocess.run(['git','-C',str(repo),'show',COMMIT+':'+ARCHIVE],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=100)
    if proc.returncode != 0:
        raise RuntimeError('SNAPSHOT_OBJECT_UNAVAILABLE')
    data = proc.stdout
    if len(data) != 38439050 or hashlib.sha256(data).hexdigest() != PIN:
        raise RuntimeError('ARCHIVE_PIN_MISMATCH')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info=archive.getinfo(MEMBER)
        if info.file_size !=10992 or info.compress_size!=3408 or info.CRC!=729999067 or info.flag_bits & 1:
            raise RuntimeError('MEMBER_METADATA_MISMATCH')
        raw=archive.read(info)
    source=raw.decode('utf-8')
    blockers=[r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',r'\b(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}',r'\bAKIA[0-9A-Z]{16}\b',r'(?i)\b(?:password|passwd|secret|api_key)\s*[:=]\s*[\"\x27][A-Za-z0-9_+/=-]{12,}[\"\x27]']
    if any(re.search(p,source) for p in blockers):
        raise RuntimeError('SOURCE_REQUIRES_PRIVATE_REVIEW')
    (out/'board-dispatch.php').write_bytes(raw)
    receipt.update(status='PASS',archive_bytes=len(data),archive_sha256=PIN,member_crc32=info.CRC,member_bytes=len(raw),member_sha256=hashlib.sha256(raw).hexdigest(),secret_scan='bounded source-only pattern scan passed; archived member previously approved',full_archive_exported=False)
except Exception as exc:
    code=str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
    receipt.update(status='BLOCKED',reason=code)
finally:
    (out/'source-gap-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('QA63_SOURCE_GAP_'+receipt['status'])
if receipt['status']!='PASS':raise SystemExit(1)
