"""Final QA748 evidence/document reconciliation only. Does not execute app, browser or DB."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import hashlib
import re
import argparse

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'independent';OLD=ROOT.parent/'qa74-7'
CAND='62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3'
BASE='8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9'
def load(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
    b=p.read_bytes();return {'path':str(p.relative_to(ROOT)),'bytes':len(b),'sha256':sha(b)}
def msk(s):return datetime.fromisoformat(s).astimezone(timezone(timedelta(hours=3)))
parser=argparse.ArgumentParser();parser.add_argument('--final',action='store_true');args=parser.parse_args()
docnames=['QA74-8-REPORT.md','STEP-MATRIX.json','DIRECTION-MATRIX.json','CHECKLIST-QA74-8.json','NEXT-STEPS.json','SOURCE-AND-INPUT-INDEX.json','RUN-LEDGER.json','ENVIRONMENT.json','BUILD-JOURNAL-ENTRY.md','publication/BUILD-JOURNAL-QA72.md','publication/JOURNAL-APPEND-CHECK.json','hosting/STATUS.json','baseline/PRESERVED-QA747.json','ASSIGNMENTS.json']
docpins=[pin(ROOT/n) for n in docnames]
assert docpins[0]['sha256']=='291899b2df682a18d87d7e6c4a1e13fc103a81e93c117ec76fbf051f03a2e84d'
assert docpins[1]['sha256']=='b7005e33b1ee2b0c908434186e0d9dd2bf75aae3d3c3fa96c45f625484fe5f33'
cp=load(ROOT/'candidate/CANDIDATE-PINS.json');oldcp=load(OLD/'candidate/CANDIDATE-PINS.json');delta=load(ROOT/'candidate/QA748-DELTA.json')
assert cp['candidate_tree_sha256']==CAND and oldcp['candidate_tree_sha256']==BASE
assert cp['file_count']==len(cp['files'])==140
assert sha(json.dumps(cp['files'],separators=(',',':'),sort_keys=True).encode())==CAND
oldfiles={x['path']:x for x in oldcp['files']};newfiles={x['path']:x for x in cp['files']};assert oldfiles.keys()==newfiles.keys()
diff=[k for k in oldfiles if oldfiles[k]!=newfiles[k]]
assert sorted(diff)==['public_html/js/vs-shop.min.js','public_html/lib/VsPublicBrowse.php']
for x in delta['changes']:
    b=(ROOT/'candidate'/x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
    oldrow=oldfiles['public_html/'+x['path']];assert x['before_sha256']==oldrow['sha256'] and x['before_bytes']==oldrow['bytes']
assert cp['synthetic_media_fixtures']==oldcp['synthetic_media_fixtures']
assert cp['native_php_auth_and_commerce_handlers_modified'] is False and cp['policy_modified'] is False

matrix=load(ROOT/'STEP-MATRIX.json');ledger=load(ROOT/'RUN-LEDGER.json');index=load(ROOT/'SOURCE-AND-INPUT-INDEX.json');env=load(ROOT/'ENVIRONMENT.json');check=load(ROOT/'CHECKLIST-QA74-8.json');dirs=load(ROOT/'DIRECTION-MATRIX.json');nexts=load(ROOT/'NEXT-STEPS.json')
assert matrix['candidate_tree_sha256']==env['candidate_tree_sha256']==index['candidate_tree_sha256']==check['candidate_tree_sha256']==CAND
assert matrix['selected_receipts']==ledger['selected_regression_receipts']==check['selected_regression']
assert ledger['runs']==index['runtime_runs'] and check['six_directions']==dirs['rows']
assert [(x['id'],x['status']) for x in dirs['rows']]==[(1,'PASS'),(2,'PASS'),(3,'BLOCKED'),(4,'PASS'),(5,'PASS'),(6,'PASS')]
assert dirs['rows'][2]['functional_mobile_status']=='PASS' and dirs['rows'][2]['visual_acceptance']=='BLOCKED'
assert dirs['rows'][3]['complete_operational_metrics']=='BLOCKED' and dirs['rows'][4]['original_device_policy_runtime']=='BLOCKED' and dirs['rows'][4]['policy_deployment'] is False
assert matrix['historical_failed_receipts_preserved'] and not matrix['same_execution_or_database_claimed']
assert env['selected_positive_cases_same_application_manifest'] and not env['same_process_or_database_claimed'] and not env['same_environment_as_QA747_claimed']
assert check['full_order_on_QA748']=='NOT_REPEATED_NOT_CLAIMED' and not index['historical_order_current_candidate_claim']
assert all(x['status']=='BLOCKED' for x in nexts['rows']) and not nexts['full_prior_suites_to_repeat']
all_cases={};db=[];actual_steps=0;run_rows=[]
for run,entry in zip(matrix['runs'],ledger['runs']):
    seq=run['sequence'];assert seq==entry['sequence'];reg=load(ROOT/'evidence'/seq/'QA748-REGRESSION.json');cap=load(ROOT/'evidence'/seq/'QA748-NO-INSTALL-CAPABILITIES.json')
    primary=(ROOT/'evidence'/seq/'QA748-REGRESSION.json').read_bytes();assert sha(primary)==entry['primary_sha256'] and len(primary)==entry['primary_bytes']
    assert reg['status']==run['status']==entry['status'];assert reg['checkout_commit']==entry['execution_commit']==run['execution_commit']
    assert reg['input_bundle']['sha256']==entry['bundle_sha256'];assert run['result_commit']==entry['result_commit']
    assert cap['capabilities']['status']=='PASS' and cap['capabilities']['image']==run['environment']==env['image']
    assert abs((msk(entry['started_moscow'])-msk(reg['started_utc'])).total_seconds())<.0011
    assert abs((msk(entry['finished_moscow'])-msk(reg['finished_utc'])).total_seconds())<.0011
    assert entry['selected_cases']==[x['case'] for x in reg['cases']]
    assert len(run['cases'])==len(reg['cases'])
    for row in run['cases']:
        p=ROOT/row['primary_path'];d=load(p);all_cases[(seq,row['case'])]=d;db.append(d['database_isolation']['database_fingerprint']);actual_steps+=len(d['steps'])
        assert sha(p.read_bytes())==row['primary_sha256'];assert row['steps']==d['steps']
        assert row['status']==d['status'] and row['reason']==d.get('reason') and row['postcondition_reason']==d.get('postcondition_reason')
        expectedtree=BASE if d['case']=='baseline-race' else CAND
        assert row['candidate_tree_sha256']==d['sources']['candidate_tree_sha256']==expectedtree
        assert row['baseline_negative_control']==(d['case']=='baseline-race')
        assert row['database_isolation']==d['database_isolation']
        pc=row['postconditions'];assert pc['order_counts']==d['database_postconditions']['counts']=={'orders':0,'items':0,'checkouts':0,'reserved_units':0}
        assert pc['source_after_run']==d['source_after_run']=={'files':141,'all_exact':True,'compared_to':'DECLARED_CASE_CANDIDATE_PLUS_UNCHANGED_SYNTHETIC_MEDIA'}
        assert pc['gateway_errors']==d['gateway']['errors'] and pc['gateway_error_diagnostics']==d['gateway']['error_diagnostics']
        assert pc['cleanup']==d['cleanup'] and d['cleanup']['completed']
        assert all(d['cleanup']['native'].values()) and all(all(x.values()) for x in d['cleanup']['browser_details'])
        assert pc['native_fatal_requests']==d['native_http']['fatal_requests']==0
        assert pc['unknown_includes']==d['native_http']['unknown_includes']==0 and pc['source_pins_match']==d['native_http']['all_source_pins_match'] is True
        assert not any(d[k] for k in ('installations','timeweb_requests','external_mail_sent','real_payments','production_data_used','access_policy_changed','default_device_policy_deployed','full_order_chain_repeated'))
        assert d['historical_order_003_preserved']
    run_rows.append({'sequence':seq,'status':reg['status'],'cases':len(run['cases']),'steps':sum(len(x['steps']) for x in run['cases']),'aggregate_sha256':entry['primary_sha256']})
assert len(db)==len(set(db))==9==check['fresh_database_instances_in_QA748_regression']
assert sorted(db)==sorted(x['database_fingerprint'] for x in env['isolated_database_fingerprints'])
positive=negative=0
for row in matrix['selected_receipts']:
    d=all_cases[(row['sequence'],row['case'])];assert d['status']==row['status']=='PASS'
    if row['application_candidate']:
        assert d['sources']['candidate_tree_sha256']==CAND;positive+=len(d['steps'])
    else:assert row['case']=='baseline-race' and d['sources']['candidate_tree_sha256']==BASE;negative+=len(d['steps'])
assert (positive,negative)==(21,6)
assert all_cases[('002','p59')]['status']=='BLOCKED' and len(all_cases[('002','p59')]['steps'])==4
assert all_cases[('003','p59')]['status']=='PASS' and not all_cases[('003','p59')]['gateway']['errors']
assert check['summary_no_store']=='PASS' and check['summary_explicit_private']=='BLOCKED_NATIVE_HEADER_CONTRACT_GAP'

# Historical evidence remains an immutable source receipt, separate from the new candidate.
preserved=load(ROOT/'baseline/PRESERVED-QA747.json')
for x in preserved['files']:
    b=(OLD/x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
assert preserved['preserved_read_only'] and not preserved['order_003']['current_candidate_claim']
assert preserved['order_003']['result_sha256']=='e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9'
assert preserved['order_003']['number']=='VS-261205-19058'

# Retained six target criteria and journal prefix are compared with their own originals.
hosting=load(ROOT/'hosting/STATUS.json');oldhost=OLD/'hosting/REQUIRED-TIMEWEB-RECEIPTS.json';assert sha(oldhost.read_bytes())==hosting['baseline_receipt_sha256']
assert hosting['target_gates_closed']==check['target_gates_closed']==0 and hosting['target_gates_required']==check['target_gates_required']==6
assert len(hosting['receipts'])==6 and all(x['status']=='BLOCKED' for x in hosting['receipts'])
append=load(ROOT/'publication/JOURNAL-APPEND-CHECK.json');remotejournal=load(OUT/'FINAL-JOURNAL-BASE-READBACK.json')
newjournal=(ROOT/'publication/BUILD-JOURNAL-QA72.md').read_bytes();entry=(ROOT/'BUILD-JOURNAL-ENTRY.md').read_bytes()
assert remotejournal['bytes']==append['original_bytes'] and remotejournal['sha256']==append['original_sha256'] and remotejournal['git_blob']==append['original_git_blob']
assert sha(newjournal[:append['original_bytes']])==remotejournal['sha256'];assert newjournal[append['original_bytes']:]==b'\n\n'+entry
assert len(newjournal)==append['new_bytes'] and sha(newjournal)==append['new_sha256'] and sha(entry)==append['entry_sha256']

freeze_pins=[]
for name in ('appearance','metrics'):
    freeze=load(ROOT/name/'DELIVERY-FREEZE.json')
    for x in freeze['files']:
        b=(ROOT/x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
    freeze_pins.append(pin(ROOT/name/'DELIVERY-FREEZE.json'))
policy=load(OUT/'POLICY-CROSS-REVIEW.json');assert policy['reviewer']=='/root/panel' and policy['policy_author']=='/root/device'
assert policy['original_device_policy_acceptance']=='BLOCKED' and not policy['findings_requiring_correction']
for x in policy['reviewed_files']:
    b=(ROOT/x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
for name in ('RESULT-001-REVIEW.json','RESULT-002-REVIEW.json','RESULT-003-REVIEW.json'):
    review=load(OUT/name)
    expected='PASS_EVIDENCE_INTEGRITY_WITH_REGRESSION_BLOCKED' if name=='RESULT-001-REVIEW.json' else 'PASS'
    assert review['status']==expected
assert load(OUT/'RESULT-002-REVIEW.json')['actual_regression_status']=='BLOCKED'
assert load(OUT/'RESULT-003-REVIEW.json')['actual_case_status']=='PASS'
report_text=(ROOT/'QA74-8-REPORT.md').read_text();assert 'None' not in report_text
for literal in (CAND,BASE,'VS-261205-19058','BLOCKED','HOLD','0 из6','не повторён','NULL_PROPERTY_SET'):
    assert literal in report_text
missing=[]
for url in re.findall(r'\]\(([^)]+)\)',report_text):
    if ':' not in url and not (ROOT/url).exists():missing.append(url)
assert set(missing)<=set(['independent/FINAL-REVIEW.json','ARTIFACT-MANIFEST.json'])
stamp=datetime.now(timezone.utc)
checks=[
('F01_INPUT_AND_NATIVE_LINEAGE','Preexecution, complete remote input readback, exact approved origin and each executed bundle are preserved; no installations or policy/access changes.'),
('F02_CANDIDATE','Native tree recomputed from140 rows; exactly2 file deltas vsQA747,138 exact; real payload hashes and unchanged synthetic WebP verified. CANDIDATE-PINS changes list is cumulative fromQA65; QA748-DELTA is the exact two-file difference fromQA747.'),
('F03_MATRIX','Every recorded step, status, reason, postcondition, SHA, candidate tree, database and cleanup field across9 scenario rows matches the corresponding primary.001 and002 failure results remain BLOCKED.'),
('F04_POSITIVE_SCOPE','21 selected positive steps on62e639 across candidate-race002/summary002/P59003, plus6 expected baseline defect-control steps on8f5550. No claim of one process, one DB or a new full order.'),
('F05_RUNTIME_SAFETY','9 distinct DB fingerprints, all order counters0, measured cleanup complete, no outbound forwarding/mail/payments/Timeweb. PHP-CGI and driver sessions measured separately from initial CLI-only capabilities.'),
('F06_VISUAL_METRICS_POLICY','Settled closed menu PASS with18CSS and exact masked PNGs; accepted green/reference/assets stillBLOCKED. Today1ok/10unavailable. Metrics provenance only; original device policy audit cross-reviewed bypanel and runtime stillBLOCKED.'),
('F07_HISTORY_AND_HOSTING','Immutable QA747003 order and nine baseline artifacts rehashed; historical candidate kept distinct. All6 original Timeweb gates remain open; no new target evidence claimed.'),
('F08_JOURNAL_AND_LINKS','Canonical journal original60757-byte prefix independently re-read from remote and preserved exactly; only reviewed2962-byte entry appended with2newlines. Report links resolve except the manifest to be built after this frozen review.'),
('F09_REPORT_AND_CHECKLIST','Root report, direction/checklist/source/run/environment matrices agree. Five scoped directionsPASS; full visual direction3BLOCKED. Full admissionBLOCKED/HOLD explicit.')]
final={'schema':'viksale.qa748.final-independent-review/v1','status':'PASS','reviewer':'/root/device','checked_at_utc':stamp.isoformat(),'checked_at_moscow':msk(stamp.isoformat()).isoformat(),
    'scope':'Final content/evidence consistency and exact frozen candidate/input/runtime receipts; permission to publish unchanged reviewed artifacts is already user-authorized. This status is not full product or Timeweb admission.',
    'candidate_tree_sha256':CAND,'baseline_tree_sha256':BASE,'native_file_count':140,'modified_files':2,'unchanged_files':138,
    'selected_positive_steps':positive,'baseline_negative_control_steps':negative,'same_candidate_for_selected_positive_cases':True,'same_DB_or_execution_claimed':False,
    'actual_runs':run_rows,'all_recorded_steps_reconciled':actual_steps,'distinct_database_instances':9,'all_owned_cleanup_measured_completed':True,
    'reviewed_root_files':docpins,'reviewed_candidate_files':[pin(ROOT/'candidate/CANDIDATE-PINS.json'),pin(ROOT/'candidate/QA748-DELTA.json')]+[pin(ROOT/'candidate'/x['path']) for x in delta['changes']],
    'author_delivery_freezes':freeze_pins,'checks':[{'id':i,'status':'PASS','finding':s} for i,s in checks],
    'supporting_independent_receipts':[pin(OUT/n) for n in ('CAPABILITY-RESULT-REVIEW.json','INPUT-PUBLICATION-REVIEW.json','INPUT-002-PUBLICATION-REVIEW.json','INPUT-003-PUBLICATION-REVIEW.json','RESULT-001-REVIEW.json','RESULT-002-REVIEW.json','RESULT-003-REVIEW.json','METRICS-SOURCE-REVIEW.json','APPEARANCE-SOURCE-REVIEW.json','POLICY-CROSS-REVIEW.json','FINAL-JOURNAL-BASE-READBACK.json')],
    'full_visual_acceptance':'BLOCKED','complete_operational_metrics':'BLOCKED','default_device_policy':'BLOCKED','summary_explicit_private':'BLOCKED_NATIVE_HEADER_CONTRACT_GAP','Timeweb':'HOLD_UNCHANGED','full_candidate_admission':'BLOCKED',
    'publication_stage':'Reviewed content frozen before final report publication; parent publisher generates an artifact manifest after this file exists and verifies published bytes. No final report commit is invented here.',
    'publisher_remaining_checks':['Generate artifact manifest covering the reviewed final files, excluding only documented self-referential manifest/hash files.','Publish unchanged frozen artifacts and canonical append; re-read complete remote bytes and pins.','Provide actual final report commit and links.'],
    'findings_requiring_correction':[],'reviewer_actions':{'real_browser_application_or_database_runs':0,'installations':0,'Timeweb_requests':0,'external_mail_or_payments':0,'publication_or_dispatch':0,'runtime_or_candidate_edits':0}}
if args.final:
    (OUT/'FINAL-REVIEW.json').write_text(json.dumps(final,ensure_ascii=False,indent=2)+'\n')
    md='''# QA74-8: итоговая независимая сверка\n\n**PASS — достоверность и согласованность замороженного комплекта. Полный admission BLOCKED; Timeweb HOLD.**\n\nПроверяющий `/root/device` не автор двух изменённых файлов кандидата, runtime или browser helpers. Собственные policy-документы отдельно сверил `/root/panel`; его квитанция включена.\n\nКандидат `'''+CAND+'''`: 140 native файлов, ровно два изменения от QA747, остальные138 совпадают. Хеш дерева пересчитан; payload и две дельты совпадают с опубликованными и исполненными входами. Cumulative changes в CANDIDATE-PINS описывают overlay отQA65; отдельный QA748-DELTA точно фиксирует два изменения отQA747.\n\nВыбранное положительное покрытие: candidate-race002 —6 шагов, summary002 —11, P59003 —4. Итого21 на одном manifest приложения, с разными свежими БД и сессиями. Ещё6 шагов baseline002 подтверждают воспроизведение старого дефекта. Прогоны001 и002 не переписаны: их фактические overall статусы BLOCKED сохранены, включая gateway ошибку П59/002. П59/003 прошёл4шага и строгие постусловия; exact-document reuse наблюдён,66gateway/12native requests, ошибок0.\n\nВсе записанные шаги матрицы, статусы, причины, хеши, дерево, БД и postconditions сверены непосредственно с девятью первичками. Девять DB fingerprints различаются; counters orders/items/checkouts/reserve равны0; cleanup измерен завершённым во всех. Установок, Timeweb-действий, внешней почты, реальных платежей, боевых и доменных изменений нет. Статус среды не расширен до kernel firewall или Chrome sandbox.\n\nТекущая закрытая mobile sidebar не перекрывает контент после18CSS/native Orders/завершённой анимации/стабильной геометрии. Независимо просмотрены точные маскированные PNG002 и003. Принятый зелёный эталон, auth/favicon ресурсы, полный runtime показателей, исходная device policy, native private header и шесть целевых квитанций остаются открытыми. Исторический QA747003 заказ сохранён на прежнем дереве и не выдаётся за новый заказ QA748.\n\nПроверены отчёт, обе матрицы, чек-лист, индекс источников, журнал запусков, окружение, NEXT-STEPS, baseline и hosting статусы. Исходный канонический журнал независимо прочитан из remote:60757байт/f676c571…; prefix сохранён, append ровно2962байта записи и два перевода строки. Итог63721байт/a7fe8614… .\n\nТочные SHA-256 всех проверенных корневых файлов приведены в `FINAL-REVIEW.json`. После этой фиксации издатель формирует artifact manifest, публикует неизменённые байты и выполняет обратное чтение окончательного commit. Номер ещё не созданного report commit здесь не подставляется. Проверяющий не исполнял приложение, браузер, БД или Actions и не менял candidate/runtime.\n'''
    (OUT/'FINAL-REVIEW.md').write_text(md)
print(json.dumps({'status':'PASS','final_written':args.final,'candidate_tree_sha256':CAND,'selected_positive_steps':positive,'negative_control_steps':negative,'all_recorded_steps':actual_steps,'distinct_DBs':len(set(db)),'root_documents':len(docpins),'final_pin':pin(OUT/'FINAL-REVIEW.json') if args.final else None},ensure_ascii=False))
