"""Freeze the review files and append-only canonical journal for GitHub publication."""
from pathlib import Path
import hashlib,json

R=Path(__file__).resolve().parent
PREFIX='reviews/qa74-8-20261206/'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert json.loads((R/'independent/FINAL-REVIEW.json').read_bytes())['status']=='PASS'
top=['QA74-8-REPORT.md','ASSIGNMENTS.json','STEP-MATRIX.json','DIRECTION-MATRIX.json','CHECKLIST-QA74-8.json',
     'NEXT-STEPS.json','SOURCE-AND-INPUT-INDEX.json','RUN-LEDGER.json','ENVIRONMENT.json','BUILD-JOURNAL-ENTRY.md',
     'build_candidate.py','build_runtime.py','build_final_report.py','make_publication.py']
paths=[R/x for x in top]
for name in ['appearance','baseline','candidate','evidence','hosting','independent','metrics','policy','race','runtime','summary']:
    for p in (R/name).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.pyc']:
            paths.append(p)
for p in (R/'publication').glob('*'):
    if p.is_file() and (p.name.startswith(('EXECUTION-','RESULT-')) or 'READBACK' in p.name
                       or p.name in ['ROOT-RECEIPT-002.json','JOURNAL-APPEND-CHECK.json']):
        paths.append(p)
paths=sorted(set(paths))
assert all(p.is_file() and not p.is_symlink() for p in paths)
rows=[]
for p in paths:
    b=p.read_bytes();rel=p.relative_to(R).as_posix()
    rows.append({'path':rel,'repository_path':PREFIX+rel,'bytes':len(b),'sha256':sha(b),'git_blob':blob(b)})
journal=R/'publication/BUILD-JOURNAL-QA72.md';jb=journal.read_bytes()
external={'path':'reviews/qa72-main32-20261205/BUILD-JOURNAL-QA72.md','bytes':len(jb),'sha256':sha(jb),'git_blob':blob(jb),
          'append_receipt':'publication/JOURNAL-APPEND-CHECK.json'}
manifest={'schema':'viksale.qa748.artifact-manifest/v1','status':'FROZEN_FOR_PUBLICATION',
          'repository_prefix':PREFIX,'files':rows,'file_count_excluding_this_manifest':len(rows),
          'external_canonical_journal':external,'self_hash_excluded_to_avoid_recursion':True,
          'candidate_tree_sha256':'62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3',
          'full_candidate_admission':'BLOCKED','Timeweb':'HOLD'}
mp=R/'ARTIFACT-MANIFEST.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
paths.append(mp)
payload=[]
for p in paths+[journal]:
    b=p.read_bytes()
    path=external['path'] if p==journal else PREFIX+p.relative_to(R).as_posix()
    row={'local':str(p),'path':path,'bytes':len(b),'sha256':sha(b),'git_blob':blob(b)}
    if p.suffix not in ['.png','.webp','.zip']:
        row['content']=b.decode()
    payload.append(row)
(R/'publication/FINAL-PAYLOAD.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n')
print(json.dumps({'report_files':len(paths),'canonical_journal':1,'payload_entries':len(payload),
                  'payload_bytes':(R/'publication/FINAL-PAYLOAD.json').stat().st_size,
                  'binary_entries':[x['path'] for x in payload if 'content' not in x],
                  'manifest_bytes':mp.stat().st_size,'manifest_sha256':sha(mp.read_bytes())}))
