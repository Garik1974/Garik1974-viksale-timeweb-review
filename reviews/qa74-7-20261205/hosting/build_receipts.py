"""Compile QA74-7's six target receipt requirements from accepted QA74-5 evidence.
Read-only local inputs. No Timeweb connection, application or database execution.
"""
import hashlib
import json
import pathlib
from datetime import datetime, timezone, timedelta

HERE = pathlib.Path(__file__).resolve().parent
OLD = pathlib.Path('/workspace/scratch/1f8ebefdf500/qa74-5')
MATRIX = pathlib.Path('/workspace/scratch/1f8ebefdf500/output/VikSale-QA74-5/READINESS-MATRIX.json')
ROOT = HERE.parent
REF = '19d21143d6f97b720732bd04b94f79b848591639'
REPO = 'Garik1974/Garik1974-viksale-timeweb-review'
raw = MATRIX.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'f09edeeb3c28500145489b066fd80556c7a06c46a318caa10b0dc9210068401e'
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == 'cb7c1be9ec1ce5ea2edd3eac6972e0de01c07ce8'
matrix = json.loads(raw)
remote = json.loads((ROOT/'baseline/LOCAL-REMOTE-VERIFICATION.json').read_text())
assert remote['commit'] == REF
verified = {x['repository_path']: x for x in remote['files'] if x['match']}
now = datetime.now(timezone.utc)
common = ['PDO','pdo_mysql','mbstring','ctype','json','session','hash','openssl','filter','fileinfo']
rows = [
    {
        'id':'TW-01', 'gate_id':'TARGET_EFFECTIVE_WEB_PHP', 'title':'Фактический web-PHP и связь каждого vhost с worker',
        'targets':['BOARD_TEST','SHOP_TEST_PROPOSED'],
        'required_fields':['exact_vhost','observed_at_utc','effective_full_php_version','effective_sapi','worker_pool_alias','runtime_identity_equality','root_policy_alias','site_isolation_scope','extension_booleans','feature_booleans','source_and_coverage'],
        'profile_contract':{'BOARD_TEST':{'extensions':common+['gd'],'features':['gd_webp']},'SHOP_TEST_PROPOSED':{'extensions':common+['iconv','sodium'],'features':['sodium_crypto_secretbox']}},
        'available_evidence':['live/SITE-PHP-SETTINGS-READONLY.json','live/ISOLATION-INTERPRETATION.json','php/FACTS.json','php/READ-ONLY-CHECK-PLAN.json'],
        'retained_fact':'05.12.2026 22:37:38.748 / 22:38:14.483 МСК: в настройках двух exact сайтов выбраны PHP 8.4 + ionCube и isolation=true. Это настройка, не effective web measurement.',
        'missing_fact':'Full version/SAPI/modules и vhost→worker/pool/identity не подтверждены одним site-specific источником.',
        'safe_read_source':'Уже существующий штатный site-specific metadata view или датированная операторская квитанция. Не запускать новый endpoint; доступность чистого existing handler устанавливается по его исходнику до запроса.',
        'acceptance':'Все обязательные поля относятся к тому же actual web worker каждого exact vhost. N/A для FPM допустимо только при доказанной альтернативной архитектуре. CLI/provider phpinfo не подставляются; конкретное расхождение профиля получает ограниченную проверку в песочнице.',
        'reference_reuse':'Общая runtime/root/identity квитанция используется TW-02…TW-06 по одному ID без повторного сбора.',
    },
    {
        'id':'TW-02', 'gate_id':'BOARD_EFFECTIVE_WEB_BINDING_AND_RIGHTS', 'title':'Доска: фактический loader, SQL-роль и границы прав',
        'targets':['BOARD_TEST'], 'depends_on':['TW-01'],
        'required_fields':['web_entry_source_hash','loader_chain_hash','role_to_principal_schema_aliases','literal_test_schema_boundary','own_direct_grants','active_default_available_roles','transitive_definer_object_scope','grant_option_scope','source_and_coverage'],
        'available_evidence':['board/FACTS.json','board/CORRECTION-PROPOSAL.md','board/HASHES.json'],
        'retained_fact':'Статические public/client/security_writer используют один tuple; loader пересоздаёт accounts; staff/placement в прежнем наблюдении отсутствуют. Разобран один underscore wildcard; другие БД не проверялись.',
        'missing_fact':'Не установлены effective web selection всех требуемых ролей и полный прямой/ролевой/DEFINER scope.',
        'safe_read_source':'Существующие site-specific loader metadata и own-grants/roles/DEFINER квитанция оператора для заранее подтверждённого тестового principal. Только собственные metadata при подтверждённой области; не открывать неопознанную схему и не проверять рабочие БД.',
        'acceptance':'Для каждой выбранной роли установлена actual цепь web→loader→principal→literal test schema; транзитивные операции остаются внутри согласованной тестовой границы. Неустранённый wildcard/неизвестный DEFINER scope сохраняет BLOCKED.',
    },
    {
        'id':'TW-03', 'gate_id':'SHOP_EFFECTIVE_WEB_BINDING_AND_RIGHTS', 'title':'Магазин: текущий source context и привязка предлагаемого П55/П59',
        'targets':['SHOP_TEST_PROPOSED'], 'depends_on':['TW-01'],
        'required_fields':['current_tree_alias_and_revision','confirmed_target_mapping','finite_root_landing_routes','candidate_after_manifest','effective_factory_loader_chain','test_schema_principal_aliases','own_grants_roles_definers','isolation_path_closure','source_and_coverage'],
        'available_evidence':['shop/WORKING-DECISION.json','shop/IMPLEMENTATION-RECOMMENDATION.json','shop/SOURCE-PINS.json','shop/FACTS.json'],
        'retained_fact':'Доска /shop/ static, установленный отдельный native Shop и кандидат П55/П59 — разные contexts. Native full136/accepted46 совпали; реальная DB привязка П55 не доказана.',
        'missing_fact':'Нет source-bound effective factory/schema/principal/grants для выбранного target; существующий native Shop нельзя объявить П55 по совпадению vhost.',
        'safe_read_source':'Существующие source/factory/loader metadata текущего отдельного Shop vhost и операторская привязка подтверждённой тестовой схемы. Кандидат и его hashes берутся из QA74-7, не из предположения о текущей установке.',
        'acceptance':'Текущий и будущий source contexts явно разделены; конечный P55/P59 manifest и маршруты закреплены; все назначенные factories/principals и объекты укладываются в exact test boundary. Неизвестные includes/links вне site root не допускаются.',
        'reference_reuse':'Метаданные runtime берутся TW-01, полный объектный before/after и copy coverage — TW-06.',
    },
    {
        'id':'TW-04', 'gate_id':'BACKGROUND_COMPLETE_REGISTRY_AND_ENVIRONMENT', 'title':'Полный scoped реестр фоновых и внешних потребителей',
        'targets':['BOARD_TEST','SHOP_TEST_PROPOSED'], 'depends_on':['TW-01','TW-02','TW-03'],
        'required_fields':['authoritative_scope_statement','consumer_safe_id','enabled_disabled_unknown','trigger_last_observed_run','source_hash_or_alias','php_sapi_root_identity_aliases','db_principal_schema_binding','mail_policy_binding','external_actors_coverage','queue_instance_ownership'],
        'available_evidence':['background/CONSUMER-REGISTRY.json','background/REPORT.md','background/GITHUB-CONSUMERS-READONLY.json'],
        'retained_fact':'Имеется source-backed реестр97 consumers и scoped GitHub snapshot12 active workflows/0 nonterminal выбранных запусков. Полнота Timeweb account/system/DB-event/manual/external scopes не доказана.',
        'missing_fact':'Неизвестны полный перечень действующих consumers и actual PHP/root/test DB/mail tuple каждого.',
        'safe_read_source':'Уже существующие панели cron/service/process manager, операторский scope registry, DB event metadata и реестр внешних actors владельца. Queue только при заранее установленном instance/ownership; не запускать constructor/server/client или задания.',
        'acceptance':'Каждая область имеет явный охват и полный перечень либо авторитетный ноль. Каждый сохраняемый active consumer связан с нужным root/runtime/test DB/mail; неизвестных включённых consumers и старых Shop references нет. Snapshot ps или пустой Crontab не равны полноте.',
    },
    {
        'id':'TW-05', 'gate_id':'TARGET_CLOSED_MAIL_ROUTE_AND_EXTERNAL_DENIAL', 'title':'Целевой почтовый путь клиента/сотрудника и запрет внешней доставки',
        'targets':['BOARD_TEST','SHOP_TEST_PROPOSED'], 'depends_on':['TW-01','TW-04'],
        'required_fields':['exact_entry_caller_purpose','effective_callback_source_hash','worker_policy_version','synthetic_allowlist_count_disjoint_manifest_equality','transport_receiver_binding','relay_forward_queue_retry_bounce_fallback_scope','external_deny_before_transport','alerts_chief_sms_policy','source_and_coverage'],
        'available_evidence':['codes/REPORT.md','codes/MAIL-ROUTE-MATRIX.json','codes/SOURCE-PINS.json'],
        'retained_fact':'QA74-6 доказал LOCAL_FIFO sandbox preflight и scoped customer/staff native deliveries; он не измерял Timeweb SMTP/MTA. Доска и П55 имеют разные signature/caller contracts; fallback PHP mail известен в source.',
        'missing_fact':'Нет effective customer/staff-specific target caller→transport→receiver квитанции и полного внешнего deny для всех reachable fallback paths.',
        'safe_read_source':'Существующие site-specific binding/policy metadata и operator receiver/MTA/queue/relay configuration projection с явным охватом. Без отправки письма, просмотра ящика, OTP или очереди сообщений.',
        'acceptance':'Обе требуемые цепи выбирают один предусмотренный закрытый receiver по своему назначению; адресаты вне точного синтетического allowlist отвергаются до транспорта; все достижимые альтернативные выходы закрыты. Default owner-device policy остаётся отдельной веткой направления5.',
        'reference_reuse':'Root/worker/изоляция — TW-01; фоновые producer/consumer scopes — TW-04; версии policy для before/rollback — TW-06.',
    },
    {
        'id':'TW-06', 'gate_id':'TARGET_RELEASE_AND_ROLLBACK_READINESS', 'title':'Полный before, существующая закрытая копия и проверяемый обратный порядок',
        'targets':['BOARD_TEST','SHOP_TEST_PROPOSED'], 'depends_on':['TW-01','TW-02','TW-03','TW-04','TW-05'],
        'required_fields':['fresh_before_file_type_size_sha256_or_absent','owner_mode_acl_link_closure_aliases','private_carrier_opaque_versions','closed_copy_id_timestamp_consistency','coverage_of_every_changed_object','database_definitions_test_state_roles_definers','candidate_exact_after_hashes','complete_inverse_steps','coherent_worker_opcache_activation_rollback_method','source_and_coverage'],
        'available_evidence':['deploy/REQUIRED-INPUTS.json','deploy/BACKUP-COVERAGE.json','deploy/INSTALLATION-MANIFEST-DRAFT.json','deploy/ROLLBACK-PLAN-DRAFT.md','deploy/REPORT.md'],
        'retained_fact':'Исторические four-file rollback6/6 и synthetic restore6/6 относятся к прежнему scope. Заголовок панели26copies подтверждает только наличие списка копий аккаунта.',
        'missing_fact':'Нет свежего объектного before и полного подтверждённого покрытия существующей закрытой копией для новой установки; final target after и cache/worker consistency не закреплены.',
        'safe_read_source':'Существующий target file/property inventory без bootstrap, metadata выбранной закрытой копии и operator release/cache method receipt. Новую копию, установку и восстановление в текущем чтении не выполнять.',
        'acceptance':'100% планируемых code/config/media/DB/rights/links/runtime/mail/consumer изменений покрыты согласованным before и доступной копией в одной точке согласованности; after hashes конечны; полный обратный порядок и отсутствие смешанной runtime revision проверяемы. Пробел любого обязательного объекта сохраняет HOLD.',
        'local_complement':'QA74-7 готовит candidate evidence. Публикация candidate/report не разрешает Timeweb installation; авторизация будет относиться к конкретному полностью reviewable manifest, если пользователь даст её отдельным этапом.',
    },
]
assert [x['gate_id'] for x in rows] == matrix['mandatory_gate_ids']
source_names = sorted(set(n for row in rows for n in row['available_evidence']))
sources=[]
for name in source_names:
    path=OLD/name
    b=path.read_bytes()
    rp='reviews/qa74-5-20261205/'+name
    item=verified[rp]
    assert len(b)==item['bytes'] and hashlib.sha256(b).hexdigest()==item['sha256']
    sources.append({'path':name,'repository_path':rp,'source_commit':REF,'bytes':len(b),
                    'sha256':item['sha256'],'git_blob':item['git_blob'],'remote_match':True,
                    'url':f'https://github.com/{REPO}/blob/{REF}/{rp}'})
for row in rows:
    row.update(status='BLOCKED',new_target_evidence=False)
result={
 'schema':'viksale.qa747.required-timeweb-receipts/v1','status':'PASS_LIST_PREPARED',
 'decision':'HOLD_UNCHANGED','target_gates_closed':[],
 'baseline_application_commit':'091b28cd09cf3536104310331c02996f45da9808',
 'readback_commit':REF,'compiled_at_utc':now.isoformat(),
 'compiled_at_moscow':now.astimezone(timezone(timedelta(hours=3))).isoformat(),
 'environment':'READ_ONLY_PINNED_QA745_REPORTS_AND_GITHUB_METADATA',
 'targets':{'BOARD_TEST':'viksale-review-cc131013.tw1.ru','SHOP_TEST_PROPOSED':'viksale-shop-review-cc131013.tw1.ru'},
 'target_mapping_limit':'Shop vhost is proposed for P55/P59; current installed native Shop is not this candidate.',
 'receipt_common_fields':['receipt_id','observed_at_utc','observed_at_moscow','exact_vhost_or_consumer','source_id','coverage','opaque_stable_aliases','explicit_UNKNOWN_or_NA_reason'],
 'privacy':'Metadata only. No raw configs/env/DSNs/keys, credential hashes, real addresses, OTP/body/cookies or production rows. Native source and nonsensitive hashes allowed; private carriers use opaque version/equality.',
 'read_scope':'Existing allowed sources only; no new target probes performed. Reuse shared receipts by ID; unknown required field stays BLOCKED.',
 'receipts':rows,
 'source_pins':sources,
 'matrix_pin':{'repository_path':'reviews/qa74-5-20261205/READINESS-MATRIX.json','source_commit':REF,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':'cb7c1be9ec1ce5ea2edd3eac6972e0de01c07ce8','remote_match':True},
 'actions':{'new_live_timeweb_reads':0,'target_application_calls':0,'database_connections':0,'target_changes':0,'provider_messages_sent':0,'external_mail':0,'payments':0},
 'not_an_outgoing_message':True
}
(HERE/'REQUIRED-TIMEWEB-RECEIPTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'receipts':len(rows),'source_files_verified':len(sources),'target_gates_closed':0,'decision':result['decision']}))
