from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent
e=R/'evidence/001'
m=json.loads((e/'PERSISTENCE_MANIFEST.json').read_text())
p=json.loads((e/'QA747-EXECUTOR-RESULT.json').read_text())
s=json.loads((e/'summary.json').read_text())
commit='3b54b0b0334ab4178b9f84f0e5d7bf37e93b43e7'
prefix='persistent-results/47568510203/'
rows=[]
for row in m['persisted_files']:
    name=Path(row['path']).name;local=e/name
    if local.is_file():
        b=local.read_bytes()
        exact=len(b)==row['size_bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
        gitsha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        if not exact:
            assert name=='summary.json' and gitsha=='e4a9cb987734fa4edcd17859ed35839fc3330f40'
            crlf=b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            assert len(crlf)==row['size_bytes'] and hashlib.sha256(crlf).hexdigest()==row['sha256']
        rows.append({'file':name,'repository_path':prefix+row['path'],'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
         'git_blob_sha1':gitsha,'original_artifact_bytes':row['size_bytes'],'original_artifact_sha256':row['sha256'],
         'artifact_byte_exact':exact,'git_crlf_to_lf_normalization':not exact,'verified':True})
primary=next(x for x in rows if x['file']=='QA747-EXECUTOR-RESULT.json')
d={'schema':'viksale.qa747.actions-receipt/v1','run_id':47568510203,'job_id':145825717632,'task_id':p['task_id'],
 'source_execution_commit':m['source_commit'],'results_commit':commit,'results_branch':m['results_branch'],
 'workflow_conclusion':'failure','executor_status':p['status'],'exit_code':s['tasks'][0]['exit_code'],'timed_out':s['tasks'][0]['timed_out'],
 'persistence_status':m['status'],'primary_url':'https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/'+commit+'/'+primary['repository_path'],
 'primary':primary,'primary_git_blob_sha1':'72d800e46a6ee0e25c15c4b50fb656f31c6b4858','attachment_sha256':p['attachment_sha256'],
 'candidate_tree_sha256':p['native']['sources']['candidate_tree_sha256'],'artifacts':rows,
 'started_at_utc':p['started_at_utc'],'finished_at_utc':p['finished_at_utc'],
 'browser_steps':{'PASS':sum(x['status']=='PASS' for x in p['browser']['steps']),'BLOCKED':sum(x['status']=='BLOCKED' for x in p['browser']['steps'])},
 'source_after_run_exact':p['native']['source_after_run']['all_exact'],'wsl_cleanup_ok':p['wsl_cleanup_ok'],'chrome_job_cleanup_ok':p['chrome_job_cleanup_ok']}
(e/'ACTIONS-RECEIPT.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'artifacts_verified':len(rows),'exit_code':d['exit_code'],'steps':d['browser_steps']}))
