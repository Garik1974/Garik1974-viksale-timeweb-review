"""Verify exact Git artifacts; keep any pre-Git newline proof separate."""
from pathlib import Path
import argparse,base64,hashlib,json

def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

p=argparse.ArgumentParser();p.add_argument('envelope');p.add_argument('destination');args=p.parse_args()
envelope=json.loads(Path(args.envelope).read_text());root=Path(args.destination);root.mkdir(parents=True,exist_ok=True)
rows=[]
for row in envelope['files']:
 data=base64.b64decode(row['content']);assert git(data)==row['git_blob_sha1'],row['name']
 rel=Path(row['name']);assert not rel.is_absolute() and '..' not in rel.parts
 target=root/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 rows.append({'path':row['name'],'bytes':len(data),'sha256':sha(data),'git_blob_sha1':git(data)})
manifest=json.loads((root/'PERSISTENCE_MANIFEST.json').read_text())
prefix='tasks/'+envelope['task_id']+'/artifacts/'
prior={x['path'][len(prefix):]:x for x in manifest['persisted_files'] if x['path'].startswith(prefix)}
artifacts=[x for x in rows if x['path'] in prior]
assert len(artifacts)==len(prior)
exact=0;newline=[]
for row in artifacts:
 old=prior[row['path']];raw=(root/row['path']).read_bytes()
 if sha(raw)==old['sha256'] and len(raw)==old['size_bytes']:
  exact+=1;row['pre_git_manifest']='EXACT';continue
 assert row['path'].endswith('-EXECUTOR.json'),row['path']
 reconstructed=raw.replace(b'\n',b'\r\n')
 assert len(reconstructed)==old['size_bytes'] and sha(reconstructed)==old['sha256'],row['path']
 assert reconstructed.replace(b'\r\n',b'\n')==raw
 target=root/'pre-git-newline-proof'/row['path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(reconstructed)
 row['pre_git_manifest']='CRLF_TO_LF_ONLY_PROVEN'
 newline.append({'path':row['path'],'pre_git_bytes':len(reconstructed),'pre_git_sha256':sha(reconstructed),'git_published_sha256':sha(raw),'proof_path':target.relative_to(root).as_posix()})
receipt={'schema':'viksale.qa743.git-artifact-integrity/v1','status':'PASS_EXACT_GIT_AND_PRE_GIT_RECONCILIATION','repository':envelope['repository'],'run_id':envelope['run_id'],'task_id':envelope['task_id'],'source_commit':manifest['source_commit'],'result_commit':envelope['result_commit'],'artifact_count':len(artifacts),'all_git_blobs_exact':True,'pre_git_exact':exact,'newline_only_reconciled':newline,'published_primary_bytes_modified':False,'rows':rows}
(root/'INTEGRITY.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'run_id':envelope['run_id'],'status':receipt['status'],'artifacts':len(artifacts),'exact_pre_git':exact,'newline_only':len(newline),'result_commit':envelope['result_commit']}))
