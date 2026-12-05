"""Assemble two assigned edits over the immutable QA747 native candidate."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'qa74-7/runs/003/candidate'
OUT=ROOT/'candidate'
sha=lambda b:hashlib.sha256(b).hexdigest()
base=json.loads((OLD/'CANDIDATE-PINS.json').read_bytes())
assert base['candidate_tree_sha256']=='8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9'
shutil.copytree(OLD,OUT,dirs_exist_ok=True)
rows={x['path'].removeprefix('public_html/'):dict(x) for x in base['files']}
changes={x['path']:dict(x) for x in base['changes']}
new=[]
specs=[('js/vs-shop.min.js',ROOT/'race/candidate/js/vs-shop.min.js','quote','native late product repaint guard'),
       ('lib/VsPublicBrowse.php',ROOT/'summary/candidate/lib/VsPublicBrowse.php','quote','finite existing summary GET route')]
for path,src,owner,why in specs:
    b=src.read_bytes();old=rows[path]
    new.append({'path':path,'owner':owner,'operation':'replace','before_sha256':old['sha256'],'before_bytes':old['bytes'],'sha256':sha(b),'bytes':len(b),'purpose':why})
    dst=OUT/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
    prior=changes.get(path)
    changes[path]={'path':path,'operation':'replace','before_sha256':prior['before_sha256'] if prior else old['sha256'],'sha256':sha(b),'bytes':len(b),'source':'QA748 authored narrow edit over immutable QA747; see QA748-DELTA.json'}
    rows[path]={'path':'public_html/'+path,'bytes':len(b),'sha256':sha(b)}
files=sorted(rows.values(),key=lambda x:x['path']);digest=sha(json.dumps(files,separators=(',',':'),sort_keys=True).encode())
assert len(files)==140 and len(new)==2
pin={**base,'schema':'viksale.qa748.candidate/v1','qa747_baseline_report_commit':'2bf5173aaf7e85de7754b29c79cacfb7645771a2',
     'qa747_baseline_candidate_tree_sha256':base['candidate_tree_sha256'],'candidate_tree_sha256':digest,'file_count':len(files),
     'changes':list(changes.values()),'files':files,'qa748_delta_files':2,'native_php_auth_and_commerce_handlers_modified':False,
     'frontend_navigation_modified':True,'dispatcher_summary_binding_added':True,'policy_modified':False,'approved_visual_theme_restored':False}
pin.pop('native_auth_and_business_logic_modified',None)
(OUT/'CANDIDATE-PINS.json').write_text(json.dumps(pin,ensure_ascii=False,indent=2)+'\n')
(OUT/'QA748-DELTA.json').write_text(json.dumps({'schema':'viksale.qa748.delta/v1','baseline_tree_sha256':base['candidate_tree_sha256'],
    'candidate_tree_sha256':digest,'changes':new,'other_138_files_exact':True,'synthetic_media_outside_app_tree_unchanged':base['synthetic_media_fixtures']},ensure_ascii=False,indent=2)+'\n')
target=ROOT/'runtime/package/candidate';shutil.rmtree(target);shutil.copytree(OUT,target)
shutil.copyfile(ROOT/'summary/synthetic-summary-follow.sql',ROOT/'runtime/package/summary-fixture.sql')
print(json.dumps({'candidate_tree_sha256':digest,'files':len(files),'delta':new},ensure_ascii=False))
