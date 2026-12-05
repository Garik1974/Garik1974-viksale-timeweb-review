"""Build two independently pinned QA743 executors from the reviewed QA742 wrapper."""
from pathlib import Path
import argparse, ast, hashlib, json, re, shutil

BASE=Path('/workspace/scratch/1f8ebefdf500')
FROZEN=BASE/'output/VikSale-QA74-2'
SOURCES={
 'native':('qa73-native-account-input.zip','native.zip'),
 'board':('qa73-board-input-003.zip','board.zip'),
 'mail':('qa741-mail-input.zip','mail.zip'),
 'commerce':('qa73-commerce-concurrency-input-002.zip','commerce.zip'),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def replace_once(text,old,new):
 assert text.count(old)==1,(old,text.count(old))
 return text.replace(old,new,1)

def build(branch,bundle,attempt):
 root=BASE/'qa74-3/runtime'/branch;root.mkdir(parents=True,exist_ok=True)
 task=f'qa743-{branch}-http-20261205-{attempt:03d}'
 bundle=Path(bundle).resolve(); raw=bundle.read_bytes()
 inputs={}
 for key in (('native','board','mail') if branch=='board' else ('commerce',)):
  name,dest=SOURCES[key]; p=FROZEN/'candidate/inputs'/name;b=p.read_bytes()
  inputs[name]=(dest,len(b),sha(b))
 wrapper=(FROZEN/'runtime/run_qa742_restore.py').read_text()
 wrapper=wrapper.replace('QA74-2: restore fixed synthetic inputs in one fresh, owned WSL1 sandbox.',f'QA74-3: {branch} HTTP acceptance in a fresh, owned WSL1 sandbox.')
 wrapper=wrapper.replace('QA742','QA743').replace('qa742','qa743')
 wrapper=wrapper.replace('qa743-clean-restore-20261205-001',task)
 wrapper=wrapper.replace('/opt/viksale-qa743-restore',f'/opt/viksale-qa743-{branch}')
 wrapper=wrapper.replace('/opt/viksale-qa743-results',f'/opt/viksale-qa743-{branch}-results')
 wrapper=wrapper.replace('qa743-restore-input.zip',f'qa743-{branch}-input.zip')
 wrapper=re.sub(r'^BUNDLE_SHA = .*$',f'BUNDLE_SHA = {sha(raw)!r}',wrapper,flags=re.M)
 wrapper=re.sub(r'^BUNDLE_SIZE = .*$',f'BUNDLE_SIZE = {len(raw)}',wrapper,flags=re.M)
 wrapper=re.sub(r'^INPUTS = \{.*?^\}', 'INPUTS = '+repr(inputs),wrapper,flags=re.M|re.S,count=1)
 wrapper=wrapper.replace("assert name in ('native.zip','board.zip','shop.zip','mail.zip')",'assert name in '+repr(tuple(v[0] for v in inputs.values())))
 wrapper=wrapper.replace("assert 0<len(files)<=200","assert 0<len(files)<=50")
 wrapper=wrapper.replace("0<len(names)<=200","0<len(names)<=50")
 old="ok=(len(p.relative_to(root).parts)==1 and p.suffix=='.json') or (name.startswith('RESTORE-SQL/') and p.suffix=='.sql') or (name.startswith('RESTORE-MEDIA/') and p.suffix in ('.png','.webp','.json'))"
 new="ok=(len(p.relative_to(root).parts)==1 and p.suffix=='.json') or (len(p.relative_to(root).parts)==2 and name.startswith('MEDIA/') and p.suffix in ('.png','.webp'))"
 wrapper=replace_once(wrapper,old,new)
 old="allowed=(len(rel.parts)==1 and rel.suffix=='.json') or (rel.parts[0]=='RESTORE-SQL' and rel.suffix=='.sql') or (rel.parts[0]=='RESTORE-MEDIA' and rel.suffix in ('.png','.webp','.json'))"
 new="allowed=(len(rel.parts)==1 and rel.suffix=='.json') or (len(rel.parts)==2 and rel.parts[0]=='MEDIA' and rel.suffix in ('.png','.webp'))"
 wrapper=replace_once(wrapper,old,new)
 wrapper=wrapper.replace('QA743-RESTORE-RESULT.json',f'QA743-{branch.upper()}-RESULT.json')
 wrapper=wrapper.replace('QA743-EXECUTOR-RESULT.json',f'QA743-{branch.upper()}-EXECUTOR.json')
 wrapper=wrapper.replace("'viksale.qa743.disposable-executor/v1'",repr(f'viksale.qa743.{branch}-executor/v1'))
 wrapper=wrapper.replace("LINUX_ROOT+'/harness/restore.py'","LINUX_ROOT+'/harness/run.py'")
 wrapper=wrapper.replace("'CLEAN_SYNTHETIC_RESTORE'",repr(f'{branch.upper()}_HTTP_ACCEPTANCE'))
 start=wrapper.index("            outcome=json.loads(collected[")
 end=wrapper.index("            report['status']=outcome['status']",start)
 block=f'''            outcome=json.loads(collected['QA743-{branch.upper()}-RESULT.json'])
            require(outcome.get('schema')=='viksale.qa743.{branch}-http/v1','RESULT_SCHEMA')
            require(outcome.get('status') in ('PASS','FAIL','BLOCKED'),'RESULT_STATUS')
            require(outcome.get('status')==summary['status'],'RESULT_SUMMARY_MATCH')
            steps=outcome.get('outcome',{{}}).get('steps',[])
            require(outcome.get('timeweb_requests')==0 and outcome.get('production_data_read') is False
                and outcome.get('production_database_dumped') is False and outcome.get('external_mail_sent')==0
                and outcome.get('real_payments') is False,'AUTHORIZED_SCOPE')
            if outcome['status']=='PASS':
                require(outcome.get('cleanup',{{}}).get('completed') is True,'OWNED_CLEANUP')
                require(steps and all(s.get('status')=='PASS' for s in steps),'HTTP_ACCEPTANCE_COMPLETE')
'''
 wrapper=wrapper[:start]+block+wrapper[end:]
 wrapper=wrapper.replace("'restore_steps'","'http_steps'")
 wrapper=wrapper.replace("'restore_bundle_sha256'","'http_bundle_sha256'")
 wrapper=wrapper.replace("'RESTORE_OWNED_CLEANUP'","'OWNED_CLEANUP'")
 wrapper=wrapper.replace('# The small restore bundle is pinned only after the independent harness is final.','# The branch input bundle is pinned after independent preparation and source review.')
 ast.parse(wrapper)
 wrapper_name=f'run_qa743_{branch}.py'
 (root/wrapper_name).write_text(wrapper,encoding='utf-8')
 shutil.copy2(FROZEN/'runtime/wsl_bootstrap.py',root/'wsl_bootstrap.py')
 files={name:FROZEN/'candidate/inputs'/name for name in inputs}
 files[f'qa743-{branch}-input.zip']=bundle
 files[wrapper_name]=root/wrapper_name
 files['wsl_bootstrap.py']=root/'wsl_bootstrap.py'
 pins={name:sha(path.read_bytes()) for name,path in sorted(files.items())}
 entry=(FROZEN/'runtime/task_entry.py').read_text().replace('QA74-2 disposable restore','QA74-3 isolated HTTP').replace('QA742','QA743')
 entry=entry.replace('qa742-clean-restore-20261205-001',task).replace('run_qa742_restore.py',wrapper_name)
 entry=re.sub(r'^PINS = \{.*?^\}', 'PINS = '+repr(pins),entry,flags=re.M|re.S,count=1)
 entry=entry.replace('len(PINS)==7',f'len(PINS)=={len(pins)}').replace("'restore_steps'","'http_steps'")
 ast.parse(entry);(root/'task_entry.py').write_text(entry,encoding='utf-8')
 manifest={'version':1,'name':f'QA74-3 {branch} native HTTP; separate disposable sandbox; no Timeweb','workers':1,'timeout_seconds':1800,'tasks':[{'id':task,'name':f'QA743 {branch}: native HTTP synthetic acceptance','code':entry,'files':{name:{'repository_path':f'uploads/{task}/{name}'} for name in files},'env':{},'max_retries':0,'timeout_seconds':1800}]}
 (root/(task+'.json')).write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 rows=[{'file':name,'local_path':str(path),'repository_path':f'uploads/{task}/{name}','bytes':path.stat().st_size,'sha256':pins[name],'git_blob_sha1':hashlib.sha1(b'blob '+str(path.stat().st_size).encode()+b'\0'+path.read_bytes()).hexdigest()} for name,path in files.items()]
 (root/'INPUT-PINS.json').write_text(json.dumps({'schema':'viksale.qa743.executor-inputs/v1','task_id':task,'branch':branch,'files':rows},ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'branch':branch,'task_id':task,'inputs':len(rows),'wrapper_sha256':pins[wrapper_name],'bundle_sha256':sha(raw),'manifest':str(root/(task+'.json'))}))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('branch',choices=['board','shop']);p.add_argument('bundle');p.add_argument('--attempt',type=int,default=1);a=p.parse_args();build(a.branch,a.bundle,a.attempt)
