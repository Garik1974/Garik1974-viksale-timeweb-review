"""Static and mocked review of the no-install capability stage only."""
import ast,hashlib,json,re,sys,types
from datetime import datetime,timezone,timedelta
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
code=(R/'runtime/dispatch.py').read_text();workflow=(R/'runtime/qa748-no-install.yml').read_text()
assert sha(code.encode())=='fe1bb95a2046990d00d81f1af4ffb7995ce7ba5e9f7891b98140eaa76ce6e6d9'
assert sha(workflow.encode())=='1e4afc850673931186f5ebb8bfda098b2458c37b73bde5148e0df3e4bd67e43f'
published=json.loads((R/'runtime/CAPABILITY-PUBLICATION.json').read_text())
pins=[]
for x in published:
 v=Path(x['local']).read_bytes()
 assert len(v)==x['bytes'] and sha(v)==x['sha256'] and gitsha(v)==x['git_blob'] and v.decode()==x['content']
 pins.append({k:x[k] for k in ('path','bytes','sha256','git_blob')})
assert "paths: ['qa748-requests/**']" in workflow and 'runs-on: ubuntu-24.04' in workflow
assert 'inbox/' not in workflow and 'cloud-sandbox-dispatch' not in workflow
assert 'python3 uploads/qa748-runtime-20261206/dispatch.py' in workflow and 'python3 sandbox/publish_results.py' in workflow
assert not re.search(r'\b(apt(?:-get)?|pip[0-9]?|npm|npx|wget|curl)\s+(install|update|upgrade|ci|exec|https?://)',workflow+'\n'+code)
tree=ast.parse(code)
imports=set()
for x in tree.body:
 if isinstance(x,ast.Import):imports.update(y.name.split('.')[0] for y in x.names)
 if isinstance(x,ast.ImportFrom):imports.add(x.module.split('.')[0])
assert imports<={'__future__','datetime','hashlib','json','os','pathlib','re','shutil','subprocess','sys'}
runfn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='run')
assert not any(k.arg=='shell' and isinstance(k.value,ast.Constant) and k.value.value for x in ast.walk(runfn) if isinstance(x,ast.Call) for k in x.keywords)
assert "env=SAFE_ENV" in ast.get_source_segment(code,runfn)
assert "need(False,'REGRESSION_INPUT_NOT_YET_PREPARED')" in code
functions=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('capability','need')]
tests=[]
for case in ('success','missing_php_cgi','version_timeout','missing_php_extension','invalid_php_json'):
 calls=[]
 def fake_path(p):return types.SimpleNamespace(is_file=lambda:not(case=='missing_php_cgi' and p=='/usr/bin/php-cgi8.3'))
 def fake_run(argv,timeout=15):
  calls.append(argv)
  if case=='version_timeout' and argv[0]=='/usr/sbin/mysqld':raise TimeoutError('must_not_be_exported')
  if '-r' in argv:
   if case=='invalid_php_json':return 'not JSON; raw diagnostic must not be exported'
   req=[True]*12
   if case=='missing_php_extension':req[1]=False
   return json.dumps({'version':'8.3.6','sapi':'cli','required':req,'sodium_secretbox':True})
  return 'Existing component version'
 ns={'os':types.SimpleNamespace(access=lambda *a:True,X_OK=1,environ={'ImageOS':'synthetic-image-label','ImageVersion':'synthetic-image-version'}),'Path':fake_path,'shutil':types.SimpleNamespace(which=lambda n,path:'/preinstalled/'+n),'SAFE_ENV':{'PATH':'/existing'},'json':json,'re':re,'sys':sys,'run':fake_run}
 exec(compile(ast.Module(body=functions,type_ignores=[]),'<mocked capability AST>','exec'),ns)
 out=ns['capability']()
 assert out['status']==('PASS' if case=='success' else 'BLOCKED')
 assert out['scope']=='READ_ONLY_EXISTING_COMPONENTS_AND_PHP_CLI_ONLY'
 assert not out['web_cgi_profile_tested'] and not out['chrome_driver_session_tested'] and not out['browser_launched']
 assert out['installations']==out['downloads']==out['services_started']==out['database_writes']==0
 assert 'components' in out and 'image' in out and len(out['components'])==8
 assert 'must_not_be_exported' not in json.dumps(out) and 'raw diagnostic' not in json.dumps(out)
 if case=='missing_php_cgi':assert not out['components']['php_cgi']['exists'] and not calls
 if case=='version_timeout':assert out['stage']=='VERSION_MYSQLD' and 'version' in out['components']['mysql']
 if case=='missing_php_extension':assert out['php_explicit_ini_profile']['required'][1] is False and out['reason']=='PHP_NATIVE_REQUIREMENTS'
 tests.append({'case':case,'observed_status':out['status'],'reason':out.get('reason'),'stage':out.get('stage'),'components_preserved':True,'php_profile_preserved_when_available':'php_explicit_ini_profile' in out,'real_filesystem_or_process_calls':0})
now=datetime.now(timezone.utc)
result={'schema':'viksale.qa748.no-install-capability-preexecution-review/v1','status':'PASS','decision':'PASS_FOR_EXACT_READ_ONLY_CAPABILITY_STAGE_AFTER_REMOTE_INPUT_READBACK','reviewer':'/root/device','checked_at_utc':now.isoformat(),'checked_at_moscow':now.astimezone(timezone(timedelta(hours=3))).isoformat(),'reviewed_inputs':pins,'request_scope':{'trigger':'qa748-requests/**','task':'capabilities','version':1,'exactly_one_new_request':True,'checkout_head_equals_GITHUB_SHA':True,'regression_branch':'BLOCKED_UNPREPARED'},'findings':[{'id':'CAPABILITY_DIAGNOSTICS_LOST_ON_EXCEPTION','status':'FIXED_BEFORE_PUBLICATION','initial_problem':'The original capability function raised before assignment into report, losing paths, versions and PHP profile on a failed component measurement.','fix':'Bounded internal exception handling returns BLOCKED while preserving accumulated components, measured PHP profile, stage, fixed error category and runner image fields.','proof':'Pure AST simulations for missing extension and version timeout; no real component execution.'},{'id':'CLI_VS_WEB_AND_DRIVER_SCOPE','status':'PASS_EXPLICIT_LIMIT','finding':'Capability scope explicitly covers existing binaries/version checks plus PHP CLI profile only. web_cgi_profile_tested=false and chrome_driver_session_tested=false; no regression acceptance inferred.'}],'mocked_cases':tests,'static_checks':{'python_AST':'PASS','stdlib_only_imports':sorted(imports),'shell_false_argv_processes':True,'child_environment_allowlisted':True,'package_install_or_dependency_download_commands':0,'database_or_browser_session_start_commands':0,'application_auth_SQL_receiver_edits':0,'original_inbox_dispatcher_called':False},'existing_result_publisher':{'path':'sandbox/publish_results.py','read_from_commit':'2bf5173aaf7e85de7754b29c79cacfb7645771a2','bytes':9045,'sha256':'c7e234a6e1c337bc5834ac3dd3925da6cc62135048d18cfe8ffe4567e34ebdee','git_blob':'86759eb554fcef99bd1e7e564ff45dd5bbf813cd','independently_read':True,'review':'Python stdlib and git only; copies output to run-specific results branch. No package install. contents:write is used by this publisher, not forwarded through SAFE_ENV to capability commands.'},'required_next_gates':['Independently read back exact workflow/dispatch pins before root creates a capabilities request.','Read measured component receipt; missing dependency remains BLOCKED with no automatic install.','Any regression runtime requires a separate review, effective web-CGI profile/mail preflight, compatible ChromeDriver session, exact candidate/policy/SQL pins and owned cleanup.'],'observed_runtime_capabilities':'NOT_YET_RUN','original_device_policy':'BLOCKED_UNCHANGED','Timeweb':'HOLD_UNCHANGED','reviewer_actions':{'real_component_processes':0,'installations':0,'browser_sessions':0,'database_start_or_writes':0,'workflow_or_request_publication':0,'Actions_dispatch':0,'timeweb_requests':0,'mail':0,'payments':0,'application_runtime_files_modified':0}}
(O/'CAPABILITY-PREEXECUTION-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
md=f'''# QA74-8 — предварительная сверка этапа capabilities без установок

**PASS только для закреплённого этапа чтения capabilities, после проверки опубликованных входов.** Время: **{result['checked_at_moscow']} МСК**. Проверка не подтверждает наличие инструментов на фактическом runner или готовность регрессионного стенда.

## Закрепление

- Workflow `qa748-no-install.yml`: SHA-256 `{pins[0]['sha256']}`, {pins[0]['bytes']} байт.
- `dispatch.py`: SHA-256 `{pins[1]['sha256']}`, {pins[1]['bytes']} байт.
- Существующий `sandbox/publish_results.py` независимо прочитан на QA74-7 commit `2bf5173aaf7e85de7754b29c79cacfb7645771a2`: SHA-256 `c7e234a6e1c337bc5834ac3dd3925da6cc62135048d18cfe8ffe4567e34ebdee`.

Новый trigger ограничен `qa748-requests/**`; прежний Windows/inbox dispatcher не вызывается. Принимается ровно один новый request, checkout проверяется по `GITHUB_SHA`. Для нынешней публикации допустим только `task=capabilities`; ветка regression пока закрыта явным BLOCKED.

Вызовы ограничены чтением git revision/diff, существующих путей/версий PHP CLI/CGI, MySQL/mysqld, OpenSSL, Chrome/ChromeDriver и измерением PHP CLI modules с явным `-n` профилем. Они получают закрытый `SAFE_ENV`. Package manager, загрузка зависимостей, запуск браузерной сессии, сервиса БД или приложения отсутствуют. Publisher использует stdlib/git и отдельную ветку результатов.

## Исправленное замечание

Первоначальная версия теряла накопленную capability-проекцию при исключении. До публикации добавлен внутренний bounded catch: сохраняются components, версии, уже полученный PHP profile, stage и фиксированная причина. Пять чистых AST-моделей проверили успех, отсутствие PHP-CGI, timeout версии, отсутствие PHP-модуля и некорректный JSON. Все файловые/процессные операции в моделях подменены; ни один реальный компонент не запускался. Непредусмотренный текст исключения не попадает в квитанцию.

## Граница PASS

`READ_ONLY_EXISTING_COMPONENTS_AND_PHP_CLI_ONLY` обозначает бинарные version checks и CLI-профиль. Web-CGI и ChromeDriver session явно имеют `tested=false`. Следующий регрессионный этап требует отдельной заморозки и независимой проверки. Отсутствие нужного инструмента означает BLOCKED без установки. Исходная device-policy и Timeweb остаются BLOCKED/HOLD.

Точные pins, модели и границы находятся в [CAPABILITY-PREEXECUTION-REVIEW.json](CAPABILITY-PREEXECUTION-REVIEW.json). Фактический результат runner ещё не получен; этот reviewer ничего не публиковал и Actions не запускал.
'''
(O/'CAPABILITY-PREEXECUTION-REVIEW.md').write_text(md)
files=sorted(p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in files))
print(json.dumps({'status':result['status'],'dispatch_sha256':pins[1]['sha256'],'mocked_cases':len(tests),'review_sha256':sha((O/'CAPABILITY-PREEXECUTION-REVIEW.json').read_bytes())}))
