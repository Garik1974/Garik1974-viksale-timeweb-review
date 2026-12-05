"""Prepare immutable report-tree payload; no remote mutation or execution."""
from pathlib import Path
import base64,hashlib,json
R=Path(__file__).resolve().parent
PREFIX='reviews/qa74-7-20261205/'
O=R/'publication';O.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def included(rel):
    p=Path(rel)
    if '__pycache__' in p.parts or p.suffix in ('.pyc','.b64','.zip'):return False
    if p.name in ('UPLOADS.json','ARTIFACT-MANIFEST.json','build_final_report.py'):return False
    if rel.startswith(('publication/','quote/source/','appearance/work/')):return False
    if rel.startswith('panel/discovery/') and p.suffix!='.json':return False
    if rel.startswith('baseline/') and p.name not in ('LOCAL-REMOTE-VERIFICATION.json','TASK_SUBMISSION_PROTOCOL.md'):return False
    if rel.startswith('instructions/') and p.name not in ('manifest.json','VERIFICATION.json'):return False
    return True
rows=[];payload=[]
for path in sorted(R.rglob('*')):
    if not path.is_file():continue
    rel=path.relative_to(R).as_posix()
    if not included(rel):continue
    assert not path.is_symlink()
    raw=path.read_bytes()
    row={'path':rel,'repository_path':PREFIX+rel,'bytes':len(raw),'sha256':sha(raw),'git_blob_sha1':gitsha(raw)}
    rows.append(row)
    try:content=raw.decode('utf-8');item={'content':content,'encoding':'utf-8'}
    except UnicodeDecodeError:item={'content':base64.b64encode(raw).decode(),'encoding':'base64'}
    payload.append(row|item)
manifest={'schema':'viksale.qa747.artifact-manifest/v1','scope':'Report files and reproducible input/code proofs; source caches and temporary payloads excluded',
 'self_hash_excluded':True,'file_count':len(rows),'total_bytes':sum(x['bytes'] for x in rows),
 'manifest_rows_sha256':sha(json.dumps(rows,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()),'files':rows,
 'canonical_journal_receipt':'JOURNAL-APPEND-RECEIPT.json','native_input_zips_already_published':'See submission/INPUT-RECEIPT.json and runs/002/INPUT-RECEIPT.json'}
raw=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode();(R/'ARTIFACT-MANIFEST.json').write_bytes(raw)
payload.append({'path':'ARTIFACT-MANIFEST.json','repository_path':PREFIX+'ARTIFACT-MANIFEST.json','bytes':len(raw),
 'sha256':sha(raw),'git_blob_sha1':gitsha(raw),'content':raw.decode(),'encoding':'utf-8'})
j=O/'BUILD-JOURNAL-QA72.md';raw=j.read_bytes()
payload.append({'path':'canonical-journal','repository_path':'reviews/qa72-main32-20261205/BUILD-JOURNAL-QA72.md','bytes':len(raw),
 'sha256':sha(raw),'git_blob_sha1':gitsha(raw),'content':raw.decode(),'encoding':'utf-8'})
(O/'PUBLISH-PAYLOAD.json').write_text(json.dumps(payload,ensure_ascii=False)+'\n')
(O/'EXPECTED-READBACK.json').write_text(json.dumps([{k:v for k,v in x.items() if k not in ('content','encoding')} for x in payload],ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'report_files':len(rows)+1,'canonical_journal':True,'payload_entries':len(payload),'artifact_bytes':sum(x['bytes'] for x in payload)}))
