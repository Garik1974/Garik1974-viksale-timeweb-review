"""Freeze the completed small bundle and prepare a new v1 inbox manifest.

This utility only writes local input metadata. It neither publishes nor starts a job.
Run once the independent reviews report no remaining must-fix issues.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

TASK = 'qa742-clean-restore-20261205-001'
BASELINE = 'b6a0dd66855619a27188d5a808480c294fdaa397'
REPO = 'Garik1974/Garik1974-viksale-timeweb-review'


def sha(body):
    return hashlib.sha256(body).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bundle',type=Path,required=True)
    args=parser.parse_args()
    runtime=Path(__file__).resolve().parent
    task_root=runtime.parent
    bundle=args.bundle.resolve(strict=True)
    body=bundle.read_bytes()
    assert 0<len(body)<2000000 and bundle.suffix=='.zip'
    wrapper=runtime/'run_qa742_restore.py'
    source=wrapper.read_text()
    source,count=re.subn(r"(?m)^BUNDLE_SHA = '[A-Z_a-f0-9]+'$", "BUNDLE_SHA = '"+sha(body)+"'",source)
    assert count==1
    source,count=re.subn(r'(?m)^BUNDLE_SIZE = [0-9]+$', 'BUNDLE_SIZE = '+str(len(body)),source)
    assert count==1
    ast.parse(source)
    wrapper.write_text(source)
    files={
        'qa742-restore-input.zip':bundle,
        'run_qa742_restore.py':wrapper,
        'wsl_bootstrap.py':runtime/'wsl_bootstrap.py',
        **{name:task_root/'candidate/inputs'/name for name in (
            'qa73-native-account-input.zip','qa73-board-input-003.zip',
            'qa73-commerce-concurrency-input-002.zip','qa741-mail-input.zip')},
    }
    pins={}; rows=[]
    for name,path in files.items():
        raw=path.read_bytes()
        assert 0<len(raw)<2000000 and not path.is_symlink()
        pins[name]=sha(raw)
        rows.append({'name':name,'bytes':len(raw),'sha256':sha(raw),
                     'git_blob_sha1':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
                     'local_path':str(path),'repository_path':'uploads/'+TASK+'/'+name})
    entry=runtime/'task_entry.py'
    source=entry.read_text()
    tree=ast.parse(source)
    assignments=[node for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PINS' for t in node.targets)]
    assert len(assignments)==1
    node=assignments[0];lines=source.splitlines(keepends=True)
    source=''.join(lines[:node.lineno-1])+'PINS = '+json.dumps(pins,indent=4,sort_keys=True)+'\n'+''.join(lines[node.end_lineno:])
    ast.parse(source)
    entry.write_text(source)
    manifest={'version':1,'name':'QA74-2 clean synthetic restore; fixed QA73 inputs; no Timeweb',
              'workers':1,'timeout_seconds':1800,'tasks':[{
                  'id':TASK,'name':'Fresh disposable WSL1: native source, Board snapshot/media, Shop schema, mail source only',
                  'code':source,'files':{name:{'repository_path':'uploads/'+TASK+'/'+name} for name in files},
                  'env':{},'max_retries':0,'timeout_seconds':1800}]}
    metadata={'schema':'viksale.qa742.submission-inputs/v1','repository':REPO,'private_repository_required':True,
              'baseline_commit':BASELINE,'task_id':TASK,'files':rows,'task_entry_sha256':sha(source.encode()),
              'timeweb_access':False,'prior_suite_replay':False,'manifest_to_be_published_last':True,'max_retries':0}
    (runtime/'INPUT-PINS.json').write_text(json.dumps(metadata,indent=2)+'\n')
    manifest_path=runtime/(TASK+'.json')
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    raw=manifest_path.read_bytes()
    print(json.dumps({'bundle_bytes':len(body),'bundle_sha256':sha(body),'task_id':TASK,'input_count':len(rows),
                      'manifest_sha256':sha(raw),'manifest_bytes':len(raw),'no_publication_performed':True}))


if __name__=='__main__':
    main()
