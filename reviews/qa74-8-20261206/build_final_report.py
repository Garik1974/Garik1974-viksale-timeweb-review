"""Assemble QA748 reports from immutable scenario receipts, not from assumptions."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json

R=Path(__file__).resolve().parent
REPO='https://github.com/Garik1974/Garik1974-viksale-timeweb-review'
BASE='2bf5173aaf7e85de7754b29c79cacfb7645771a2'
CANDIDATE_COMMIT='34fd008722d29e4439fcf76f853f04951302b502'
CANDIDATE='62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3'
OLD='8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9'
MSK=timezone(timedelta(hours=3))
def read(p):return json.loads((R/p).read_bytes())
def write(p,v):(R/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def msk(s):return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(MSK).isoformat(timespec='milliseconds')
def link(commit,path):return REPO+'/blob/'+commit+'/'+path
def bq(v):return chr(96)+str(v)+chr(96)

meta=[];runs=[];all_scenarios={}
for seq in ['001','002','003']:
    ex=read('publication/EXECUTION-'+seq+'.json');rr=read('publication/RESULT-'+seq+'.json')
    primary=read('evidence/'+seq+'/QA748-REGRESSION.json')
    assert primary['checkout_commit']==ex['execution_commit']==rr['execution_commit']
    assert sha('evidence/'+seq+'/QA748-REGRESSION.json')==rr['primary_sha256']
    assert primary['candidate_tree_sha256']==CANDIDATE
    caps=read('evidence/'+seq+'/QA748-NO-INSTALL-CAPABILITIES.json')
    row={**ex,**rr,'started_moscow':msk(primary['started_utc']),'finished_moscow':msk(primary['finished_utc']),
         'result_url':link(rr['result_commit'],rr['primary_repository_path']),
         'capabilities_status':caps['capabilities']['status'],'image':caps['capabilities']['image'],
         'selected_cases':[x['case'] for x in primary['cases']]}
    meta.append(row)
    cases=[]
    for c in primary['cases']:
        p='evidence/'+seq+'/'+c['primary_path'];d=read(p)
        assert sha(p)==c['primary_sha256'] and (R/p).stat().st_size==c['primary_bytes']
        expected=OLD if c['case']=='baseline-race' else CANDIDATE
        assert d['sources']['candidate_tree_sha256']==expected==c['candidate_tree_sha256']
        assert d['checkout_commit']==ex['execution_commit']
        all_scenarios[(seq,c['case'])]=d
        cases.append({
          'case':c['case'],'status':d['status'],'reason':d.get('reason'),'postcondition_reason':d.get('postcondition_reason'),
          'candidate_tree_sha256':expected,'primary_path':p,'primary_sha256':c['primary_sha256'],
          'primary_url':link(rr['result_commit'],'persistent-results/'+str(rr['run_id'])+'/'+c['primary_path']),
          'started_utc':d['started_utc'],'started_moscow':msk(d['started_utc']),
          'finished_utc':d['finished_utc'],'finished_moscow':msk(d['finished_utc']),
          'steps':d['steps'],'database_isolation':d['database_isolation'],
          'postconditions':{'order_counts':d['database_postconditions']['counts'],
             'native_fatal_requests':d['native_http']['fatal_requests'],'unknown_includes':d['native_http']['unknown_includes'],
             'source_pins_match':d['native_http']['all_source_pins_match'],'source_after_run':d['source_after_run'],
             'gateway_errors':d['gateway']['errors'],'gateway_error_diagnostics':d['gateway']['error_diagnostics'],
             'cleanup':d['cleanup']},
          'baseline_negative_control':c['case']=='baseline-race'
        })
    runs.append({'sequence':seq,'status':primary['status'],'execution_commit':ex['execution_commit'],
                 'result_commit':rr['result_commit'],'environment':row['image'],'cases':cases})
assert len({d['database_isolation']['database_fingerprint'] for d in all_scenarios.values()})==len(all_scenarios)
before=all_scenarios[('002','baseline-race')]
after=all_scenarios[('002','candidate-race')]
summary=all_scenarios[('002','summary')]
panel=all_scenarios[('003','p59')]
assert all(x['status']=='PASS' for x in [before,after,summary,panel])
assert panel['gateway']['errors']==[] and panel['cleanup']['completed']
assert all(all(n==0 for n in d['database_postconditions']['counts'].values()) for d in all_scenarios.values())
selected=[{'sequence':s,'case':c,'status':'PASS','application_candidate':c!='baseline-race',
           'evidence':'evidence/'+s+'/'+c+'/QA748-SCENARIO.json'} for s,c in [
             ('002','baseline-race'),('002','candidate-race'),('002','summary'),('003','p59')]]
write('RUN-LEDGER.json',{'schema':'viksale.qa748.run-ledger/v1','capability':read('runtime/CAPABILITY-RECEIPT.json'),
                       'runs':meta,'selected_regression_receipts':selected,'full_prior_order_suite_repeated':False})
write('STEP-MATRIX.json',{'schema':'viksale.qa748.step-matrix/v1','candidate_tree_sha256':CANDIDATE,
    'status':'PASS_SELECTED_SCOPED_REGRESSION','historical_failed_receipts_preserved':True,
    'same_application_candidate_for_selected_positive_cases':True,'same_execution_or_database_claimed':False,
    'selected_receipts':selected,'runs':runs,'full_candidate_admission':'BLOCKED','Timeweb':'HOLD'})

directions=[
 {'id':1,'title':'Быстрая навигация П55','author':'quote','wave':1,'status':'PASS',
  'scope':'Два настоящих быстрых клика, воспроизведение старого дефекта, новый callback сохраняет корзину; quote и SQL сверены.',
  'evidence':['race/REPORT.md','race/RUNTIME-RESULT.json','evidence/002/candidate-race/QA748-SCENARIO.json'],
  'candidate_files':['js/vs-shop.min.js']},
 {'id':2,'title':'Сводка П55 и доступ','author':'quote','wave':2,'status':'PASS',
  'scope':'Штатный GET подключён к существующему handler; native UI, guest/customer/staff-only и неверный метод проверены.',
  'evidence':['summary/REPORT.md','summary/RUNTIME-RESULT.json','evidence/002/summary/QA748-SCENARIO.json'],
  'candidate_files':['lib/VsPublicBrowse.php'],'open':['Явная private-директива заменяется общим writer; фактически no-store.']},
 {'id':3,'title':'Оформление и мобильный П59','author':'panel','wave':1,'status':'BLOCKED',
  'scope':'Settled desktop/mobile PASS; готовое пустое Orders-состояние,18CSS,нулевое перекрытие. Принятый эталон/зелёная тема не установлены.',
  'evidence':['appearance/REPORT.md','appearance/MISSING-INPUTS.json','evidence/003/p59/P59-SETTLED-APPEARANCE.json'],
  'candidate_files':[],'functional_mobile_status':'PASS','visual_acceptance':'BLOCKED'},
 {'id':4,'title':'Источники показателей П59','author':'panel','wave':2,'status':'PASS',
  'scope':'Сверены 11 контрактов,14 таблиц и совместимый consent collector. Native Today сохраняет 1 ok и10 unavailable.',
  'evidence':['metrics/REPORT.md','metrics/TABLE-CONTRACTS.json','metrics/COHORT-CONTRACT.json','evidence/003/p59/QA748-SCENARIO.json'],
  'candidate_files':[],'complete_operational_metrics':'BLOCKED'},
 {'id':5,'title':'Происхождение политики нового устройства','author':'device; cross-review panel','wave':1,'status':'PASS',
  'scope':'Документальная сверка происхождения и четырёх недостающих входов. Политика, роли, SQL и доставка этой ветки не изменены.',
  'evidence':['policy/REPORT.md','policy/MISSING-INPUTS.json','independent/POLICY-CROSS-REVIEW.json'],
  'candidate_files':[],'original_device_policy_runtime':'BLOCKED','policy_deployment':False},
 {'id':6,'title':'Независимая сверка и публикация','author':'device; integration root','wave':2,'status':'PASS',
  'scope':'Независимые входные/фактические сверки, короткая регрессия, матрица и публикация с новым pin. Полный допуск не заявлен.',
  'evidence':['independent/FINAL-REVIEW.json','STEP-MATRIX.json','RUN-LEDGER.json','ARTIFACT-MANIFEST.json'],
  'candidate_files':[]}
]
write('DIRECTION-MATRIX.json',{'schema':'viksale.qa748.directions/v1','max_simultaneous_subagents':3,
    'rows':directions,'full_candidate_admission':'BLOCKED','Timeweb':'HOLD'})
write('CHECKLIST-QA74-8.json',{'schema':'viksale.qa748.checklist/v1','candidate_input_commit':CANDIDATE_COMMIT,
    'candidate_tree_sha256':CANDIDATE,'baseline_tree_sha256':OLD,'candidate_files':140,
    'modified_from_QA747':2,'unchanged_from_QA747':138,'six_directions':directions,'selected_regression':selected,
    'summary_no_store':'PASS','summary_explicit_private':'BLOCKED_NATIVE_HEADER_CONTRACT_GAP',
    'historical_QA747_003_order':'PASS_PRESERVED_ON_ITS_ORIGINAL_CANDIDATE',
    'full_order_on_QA748':'NOT_REPEATED_NOT_CLAIMED','fresh_database_instances_in_QA748_regression':len(all_scenarios),
    'all_owned_cleanup_complete':all(d['cleanup']['completed'] for d in all_scenarios.values()),
    'target_gates_closed':0,'target_gates_required':6,'full_candidate_admission':'BLOCKED','Timeweb':'HOLD',
    'software_installations':0,'external_mail_sent':0,'real_payments':0,'Timeweb_requests':0,
    'production_changes':False,'domain_changes':False,'access_policy_changes':False})

open_items=[
 {'id':'VISUAL_REFERENCE_AND_GREEN_THEME','status':'BLOCKED','required':'Точный принятый desktop/mobile эталон и исходник зелёной темы с путём, ревизией, SHA-256 и условиями темы/viewport.',
  'source':'appearance/MISSING-INPUTS.json','minimum_next':'Сверить представленный оригинал с тем же кандидатом; CSS менять только по подтверждённому отличию.'},
 {'id':'ORIGINAL_AUTH_AND_FAVICON_ASSETS','status':'BLOCKED','required':'Исходники original-shell.css, theme-button.js; выяснить предусмотренное происхождение favicon URL, вернувших404.',
  'source':'appearance/OBSERVED-RESOURCE-GAPS-002.json','minimum_next':'Точечная сверка оригинальных ресурсов/manifest, без заглушек.'},
 {'id':'P59_COMPLETE_METRIC_BINDINGS','status':'BLOCKED','required':'Родные ads и paid vs_orders, совместимая связка найденных14таблиц, модулей, producers и consent-cohort pipeline.',
  'source':'metrics/MISSING-INPUTS.json','minimum_next':'Отдельно закрепить source/schema/config/producers. Сохранять unavailable/null до фактической проверки; COD не подставлять в paid метрику.'},
 {'id':'P59_ORIGINAL_DEVICE_POLICY','status':'BLOCKED','required':'Четыре входа ND-01…ND-04: executable scope=device migration, исходные policy/owner-channel binding, purpose-specific local receiver/preflight, отдельная native browser receipt.',
  'source':'policy/MISSING-INPUTS.json','minimum_next':'Только работа в будущей явно согласованной области. QA748 не изменяет и не развёртывает политику.'},
 {'id':'SUMMARY_PRIVATE_HEADER_CONTRACT','status':'BLOCKED','required':'Решение по несоответствию handler private,no-store и общего JSON writer no-store.',
  'source':'summary/RUNTIME-RESULT.json','minimum_next':'Не расширять текущий route-only patch; фактический no-store и role refusals уже подтверждены.'},
 {'id':'TIMEWEB_SIX_TARGET_RECEIPTS','status':'BLOCKED','required':'TW-01…TW-06 с прежними критериями; целевых условий закрыто0/6.',
  'source':'hosting/STATUS.json','minimum_next':'Только предусмотренное чтение существующих источников, без нового endpoint, писем, изменений домена, приложения или данных.'}
]
write('NEXT-STEPS.json',{'schema':'viksale.qa748.next-steps/v1','candidate_tree_sha256':CANDIDATE,
    'closed':['P55_FAST_NAVIGATION_RACE','P55_ACCOUNT_SUMMARY_ROUTE','P59_SETTLED_CLOSED_MENU_OVERLAP_CHECK'],
    'preserve_confirmed_runs':True,'full_prior_suites_to_repeat':[],'rows':open_items,'Timeweb':'HOLD'})

cap=read('evidence/003/QA748-NO-INSTALL-CAPABILITIES.json')['capabilities']
env={'schema':'viksale.qa748.environment/v1','candidate_tree_sha256':CANDIDATE,
 'hosting':'Private GitHub Actions disposable ubuntu-24.04 runner; owned loopback native PHP-CGI/MySQL/Chrome',
 'image':cap['image'],'existing_components':cap['components'],'python_version':cap['python_version'],
 'web_php':panel['mail_preflight']['php'],'web_sapi':panel['mail_preflight']['sapi'],
 'web_php_modules':panel['mail_preflight']['modules'],'host_ini_loaded':panel['environment_versions']['php_cli']['host_ini_loaded'],
 'chrome_driver_versions':panel['browser_receipts'][0]['versions'],
 'transport_scope':panel['browser_receipts'][0]['transport'],
 'fixture':{'staff_role':'moderator','staff_active_pass':True,'accepted_staff_policy':'QA746002 native password + own OTP, sec_dev_code=0, setup_mode=0, SMS disabled',
            'policy_unchanged_from_QA747':True,'seeded_authenticated_sessions':False,'default_device_policy_tested':False,
            'business_follow_fixture':'summary only, existing32002→32001, one row','new_full_order':False},
 'isolated_database_fingerprints':[{'sequence':s,'case':c,**d['database_isolation']} for (s,c),d in all_scenarios.items()],
 'nine_databases_claimed':len(all_scenarios)==9,
 'selected_positive_cases_same_application_manifest':True,'same_process_or_database_claimed':False,
 'same_environment_as_QA747_claimed':False,
 'QA747_environment_difference':'Prior QA747 Windows/WSL and Chrome158.0.8127.89; QA748 preinstalled Linux Chrome158.0.8127.88. Source identity is separately pinned.',
 'software_installations':0,'external_mail_sent':0,'real_payments':0,'Timeweb_requests':0,
 'production_or_domain_changes':False,'timeweb_admission':'HOLD',
 'first_capability_moscow':msk(read('runtime/QA748-NO-INSTALL-CAPABILITIES.json')['started_utc']),
 'last_scenario_moscow':msk(panel['finished_utc'])}
write('ENVIRONMENT.json',env)
write('SOURCE-AND-INPUT-INDEX.json',{'schema':'viksale.qa748.source-input-index/v1','repository':REPO,
 'baseline_report':link(BASE,'reviews/qa74-7-20261205/QA74-7-REPORT.md'),
 'preserved_baseline':'baseline/PRESERVED-QA747.json','candidate_input_commit':CANDIDATE_COMMIT,
 'candidate_directory':REPO+'/tree/'+CANDIDATE_COMMIT+'/candidates/qa74-8-20261206',
 'candidate_pins':'candidate/CANDIDATE-PINS.json','delta':'candidate/QA748-DELTA.json',
 'candidate_tree_sha256':CANDIDATE,'baseline_tree_sha256':OLD,
 'approved_origin_repository':'Garik1974/COPY-VikSale','approved_origin_commit':'00d76fdd0c078e675ad673cdfffe02339e819c48',
 'source_receipts':['race/SOURCE-PINS.json','summary/SOURCE-PINS.json','appearance/SOURCE-PINS.json','appearance/ORIGIN-THEME-READBACK.json',
                    'metrics/SOURCE-PINS.json','metrics/REMOTE-SOURCE-READBACK.json','policy/SOURCE-PINS.json','policy/REMOTE-READBACK.json'],
 'capability':read('runtime/CAPABILITY-RECEIPT.json'),'runtime_runs':meta,
 'actor_file_ownership':'ASSIGNMENTS.json','environment':'ENVIRONMENT.json','open_inputs':'NEXT-STEPS.json',
 'historical_order_current_candidate_claim':False,'target_Timeweb':'HOLD'})

def event(d,name):
    return next(x['at'] for x in d['fast_navigation']['observation']['state']['events'] if x['event']==name)
def resource(d,path):
    return next(x['end'] for x in d['fast_navigation']['observation']['resources'] if x['path']==path)
ap=panel['appearance'];views=ap['viewports']; mobile=next(x for x in views if x['label']=='mobile');desktop=next(x for x in views if x['label']=='desktop')
today=next(x['facts'] for x in panel['steps'] if x['step']=='P59_NATIVE_METRIC_UNAVAILABLE_SHORT_READ')
rows='\n'.join('| '+str(x['id'])+' | '+x['title']+' | '+x['author']+' | '+x['status']+' | '+x['scope']+' |' for x in directions)
runrows='\n'.join('| '+x['sequence']+' | '+x['status']+' | '+x['started_moscow']+' — '+x['finished_moscow']+' | ['+str(x['workflow_run_id'])+']('+x['workflow_url']+') | '+bq(x['execution_commit'])+' |' for x in meta)
twrows='\n'.join('| '+x['id']+' | '+x['title']+' | BLOCKED |' for x in read('hosting/STATUS.json')['receipts'])
metricrows='\n'.join('| '+k+' | '+v+' | '+(json.dumps(today['numeric_or_null_metrics'][k],ensure_ascii=False) if k in today['numeric_or_null_metrics'] else 'см. контракт источника')+' |' for k,v in today['data_status'].items())
report=f"""# QA74-8 — Магазин П55/П59

## Результат

**Два узких изменения П55 подтверждены настоящим Chrome: гонка быстрого перехода устранена, штатная сводка восстановлена с сохранением проверенных правил доступа.** П59 проверен после завершения загрузки и анимации: закрытое меню не перекрывает мобильный контент. Финальный отдельный П59-повтор прошёл также строгие постусловия шлюза и очистки.

Полный допуск кандидата остаётся **BLOCKED**, Timeweb — **HOLD**. Не установлены принятый визуальный эталон и зелёная тема, сохраняются отсутствующие ресурсы, неполные источники operational метрик, исходная политика нового устройства и шесть целевых условий Timeweb.

Кандидат опубликован в commit **{CANDIDATE_COMMIT}**: [каталог кандидата]({REPO}/tree/{CANDIDATE_COMMIT}/candidates/qa74-8-20261206). SHA-256 дерева 140 файлов: **{CANDIDATE}**. От QA74-7 отличаются ровно два файла; остальные 138 совпадают. [Опись](candidate/CANDIDATE-PINS.json), [дельта](candidate/QA748-DELTA.json).

Времена ниже приведены по МСК, дата исполнения — **06.12.2026**. Начальное измерение доступных компонентов: {env['first_capability_moscow']}; последняя браузерная квитанция: {env['last_scenario_moscow']}.

## Исполнители и границы работы

Работали три субагента в две волны. Первая: quote — гонка, panel — оформление, device — происхождение политики. Вторая: quote — summary, panel — метрики, device — независимая сверка; panel отдельно проверил policy-документы device. Root собирал кандидат, выполнял интеграцию и публикацию. Один автор на файл; для каждой проверки с записью использована отдельная свежая БД. [Назначения](ASSIGNMENTS.json).

| № | Направление | Исполнитель | PASS/BLOCKED в указанной области | Доказанная область |
|---|---|---|---|---|
{rows}

PASS документальной сверки направлений 4/5 и независимой проверки не означает готовность всех метрик, исходной device policy или допуска Timeweb.

## 1. Быстрый переход в корзину

Причина найдена в штатном callback ACT.toCart: после cart-set и refreshCart поздний paintProd повторно рисовал прежнюю карточку, даже когда пользователь уже перешёл в корзину. Узкое изменение оставляет перерисовку только пока исходная кнопка находится в текущем main:

~~~diff
-toast('Товар в корзине');paintProd();
+toast('Товар в корзине');if(main.contains(b))paintProd();
~~~

Изменён только js/vs-shop.min.js: 138590 → 138610 байт; итоговый SHA-256 **1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c**. Не добавлены таймеры, задержки или иной расчёт корзины. Native cart-set, refreshCart, count, toast и обычное поведение при оставшейся открытой карточке сохранены. Контролируемая проверка extracted native handlers дополнительно охватывает неизменный обычный путь и отказ cart-set; она не заменяет браузерную квитанцию.

На двух отдельных свежих БД выполнен один и тот же probe: одна W3C pointer-команда с двумя настоящими trusted кликами, без ожидания между ними, без JS click, перехвата сети или подмены DOM/quote. Реальное окно гонки измерено по уникальной связанной паре cart-set/count и завершению native callback.

| Событие, мс одного документа | Прежний кандидат | Новый кандидат |
|---|---:|---:|
| Добавить | {event(before,'ADD_CLICK'):.1f} | {event(after,'ADD_CLICK'):.1f} |
| Перейти в корзину | {event(before,'CART_CLICK'):.1f} | {event(after,'CART_CLICK'):.1f} |
| Завершение связанного count | {resource(before,'/api/v7/shop/cart-count'):.1f} | {resource(after,'/api/v7/shop/cart-count'):.1f} |
| Наблюдение native callback | {event(before,'NATIVE_ADD_CALLBACK'):.1f} | {event(after,'NATIVE_ADD_CALLBACK'):.1f} |
| Поздняя перерисовка | Да; корзина исчезла | Нет |
| Native JS ошибка | NULL_PROPERTY_SET / TypeError | Нет |

У baseline PASS означает **успешное воспроизведение дефекта**, а не корректную работу старой версии. У кандидата сохранены контейнер корзины и видимая кнопка оформления. Native POST quote вернул HTTP200, SKU32055, количество1, итог1599, stage2 и доступную оплату при получении. DOM и SQL той же БД совпали: одна выбранная строка, seen_price_kop=159900. Заказ не создавался.

Доказательства: [авторская сверка](race/RUNTIME-RESULT.md), [baseline](evidence/002/baseline-race/QA748-SCENARIO.json), [кандидат](evidence/002/candidate-race/QA748-SCENARIO.json).

## 2. Сводка П55 и правила доступа

В конечный список GET-маршрутов VsPublicBrowse добавлено только summary — существующий vssA_summary, vslUid и общий writer сохранены. Файл lib/VsPublicBrowse.php: 8177 → 8187 байт; SHA-256 **b6635b9063b705470dd74da63df16d1a22e22206d326ff373332045694d5bfe4**.

Для доказательной разницы пользователей в отдельной БД добавлена одна явно синтетическая подписка существующего customer32002 на company32001. Свежесть, существующие ID и отсутствие заказов проверены до INSERT. У текущего пользователя одна подписка, у второго — ноль. Это business fixture; роли, правила и подготовленные сессии не добавлялись.

| Проверка | Результат |
|---|---|
| Гость, GET summary | 401 AUTH, counts отсутствуют |
| Штатный вход клиента и ссылка «Покупки» | HTTP200; видимый native shops=1 |
| Контракт ответа | Только counts, семь неотрицательных целых значений |
| Query с тремя чужими UID-параметрами | Собственные counts сохраняются: shops1, а не чужой0 |
| POST вместо GET | 405 METHOD, Allow: GET, counts отсутствуют |
| Штатно вошедший moderator без клиентской сессии | me.auth=false; summary401 AUTH |
| Итоговая проверка БД | Подписки1/свои1/чужие0; чтения их не изменили |

Все 11 именованных шагов — PASS. Wire body имеет верхний counts; data добавляется клиентской обёрткой, а не сервером. Фактические счётчики: {json.dumps(summary['summary_native_counts'],ensure_ascii=False)}.

Отдельно измерен существующий **header gap**: handler задаёт private,no-store, затем общий JSON writer заменяет значение на no-store. Native no-store — PASS; явный private — BLOCKED_NATIVE_HEADER_CONTRACT_GAP. Это не переименовано в успешную проверку и не исправлялось расширением route-only patch. [Первичка](evidence/002/summary/QA748-SCENARIO.json), [контракт и результаты](summary/RUNTIME-RESULT.md).

## 3. Оформление П59

В финальной проверке использован документ, уже открытый штатным входом на Orders. Перед измерением подтверждены native ответ списка и готовое пустое состояние, все 18 CSS с CSSOM и завершёнными загрузками, document complete и fonts ready, завершение конечных анимаций и четыре стабильных кадра. После снимка повторно сверены геометрия, overflow и готовность. Физический телефон не заявлен: это responsive Chrome1280×900 и390×844, DPR1.

На обоих размерах перекрытие sidebar/content равно0, горизонтальное переполнение документа равно0. На мобильном закрытая sidebar полностью вне видимой области: left={mobile['snapshot']['geometry']['rects']['sidebar']['left']}, right={mobile['snapshot']['geometry']['rects']['sidebar']['right']}. Таблица сохраняет внутренний горизонтальный scroll; это не наложение меню. CSS приложения не изменялись.

В 002 дополнительно наблюдался реальный transition 0.22s с transitionend и завершённым animation promise. Это подтверждает settled состояние текущего прогона; причина старого кадра QA747003 задним числом не объявляется установленной.

Native палитра остаётся сиреневой, accent #A99FFF. Исходные документы найденной разрешённой линии описывают тёмную палитру и светлые варианты «кофе с молоком»/«В2 Капучино». Зелёный цвет статуса не доказывает принятую зелёную тему. Точный утверждённый desktop/mobile эталон не найден в проверенном покрытии; demo CSS отличается байтами и не подставлен.

Сохраняются auth404: assets/auth-original/original-shell.css, assets/auth-original/theme-button.js. В 002 отдельно зафиксированы /favicon.ico и /assets/img/favicon/favicon.ico. Их наблюдение не является полным поиском всей истории и не оправдывает произвольную замену. [Исходники/пробелы](appearance/MISSING-INPUTS.json), [наблюдения404](appearance/OBSERVED-RESOURCE-GAPS-002.json).

Снимки: [desktop](evidence/003/p59/P59-settled-desktop.png), [mobile](evidence/003/p59/P59-settled-mobile.png), [измерения](evidence/003/p59/P59-SETTLED-APPEARANCE.json). Яркие magenta-прямоугольники — маски приватных участков доказательств, не стили продукта; немаскированные PNG не сохранялись.

## 4. Источники показателей П59

Сверены все 11 ключей Today, 22 точных source-readback, 10 SQL-файлов и определения 14 таблиц с колонками потребителя. Найдены исходники P59 online/seen-day/ad-source/cache, P53 native advertising, P41 creatives/campaigns/impressions, P56 bots, admin notifications и P57 stat-day.

Уточнена совместимость collector: packaged P57 Stat.php не содержит _consented и не принят как совместимый producer. Exact-origin root lib/growth/Stat.php содержит versioned consent cohort; соответствующий public/st.php задаёт cv=1 сервером. Это источник контракта, а не доказанная рабочая конфигурация сборщика.

Родные базовые ads и paid vs_orders не найдены в названном покрытии. Требуются совместимые module/schema/config bindings, producers, hooks, flags/spool и отдельные квитанции. Пустые придуманные таблицы и прямое заполнение _consented не создавались. COD vs_biz_orders не подставлен в paid orders_today.

Штатный переход Today на том же кандидате дал HTTP200:

| Ключ | data_status | Измеренный скаляр, если предусмотрен |
|---|---|---|
{metricrows}

Недоступные значения сохранены как unavailable/null; итог operational сводки остаётся BLOCKED. [Контракты](metrics/METRIC-MATRIX.json), [источники](metrics/SOURCE-PINS.json), [недостающие входы](metrics/MISSING-INPUTS.json), [независимая сверка](independent/METRICS-SOURCE-REVIEW.json).

## 5. Происхождение политики нового устройства

Документально перепроверены восемь закреплённых baseline-файлов, три native PHP-файла, старый DDL и lineage. В проверенном ограниченном покрытии не найден executable original migration для literal scope=device. Старый ENUM его не поддерживает. Исходный owner-code путь vsagDeviceCodeNeeded → vsagDeliver → vsdMailSystem отличается от собственного staff OTP через vsdCodeSend; одинаковый kind=login_code не делает назначения взаимозаменяемыми.

Зафиксированы четыре отсутствующих входа: ND-01 original executable migration; ND-02 исходные policy/owner-channel bindings; ND-03 отдельный purpose-specific закрытый sender/receiver и effective preflight; ND-04 отдельная native browser receipt. В исходной ветке owner code заменяет собственный staff OTP, а не добавляет второй такой OTP.

QA748 не менял и не развёртывал политику, роли, permissions, SQL этой ветки или receiver allowlist. Браузерная регрессия повторно использует прежнюю явно синтетическую QA746002 policy: moderator с действующим pass, password + собственный OTP, sec_dev_code=0, setup_mode=0, SMS выключен. Это не доказательство исходной sec_dev_code=1 policy. [Отчёт](policy/REPORT.md), [входы ND-01…04](policy/MISSING-INPUTS.json), [независимая проверка другим исполнителем](independent/POLICY-CROSS-REVIEW.json).

## 6. Исполнения, среда и независимая сверка

| Прогон | Итог самого прогона | Интервал МСК | Actions | Execution commit |
|---|---|---|---|---|
{runrows}

001 остановился до загрузки native форм: effective PHP-CGI/local receiver PASS, но Chrome не установил ни одного CONNECT к локальному proxy. Исправление ограничено исключением literal127.0.0.1 из catch-all host resolver. Добавлены только конечные категории диагностик. Raw ошибка001 не сохранена: источник подтверждает гипотезу, а первое различие002 — реальные CONNECT и успешная native загрузка. Результат001 сохранён BLOCKED.

002 подтвердил baseline reproduction6, candidate6, summary11 и четыре функциональных шага П59. Общий П59/002 остался BLOCKED из-за одного response-write UNCLASSIFIED шлюза. Первичка не перекрашена. Код и трасса установили лишний повторный переход на тот же Orders при ещё незавершённых запросах первой страницы; точная SSL-причина002 не заявлена доказанной.

003 повторил **только П59** после узкого изменения probe: повторно использован уже открытый точный native Orders document. Добавлена ограниченная диагностика шлюза; критерий отказа при gateway errors не ослаблен. Строгие постусловия пройдены, ошибок шлюза нет. Три подтверждённых сценария П55 и прежний сквозной заказ не повторялись.

Итоговая выбранная регрессия — 002 baseline-race, candidate-race, summary и003 p59. У положительных кейсов один manifest140, но разные свежие БД и исполнения; единая сессия или одна БД для них не заявлены. Все девять созданных в001–003 БД имеют разные fingerprints; все order/item/checkout/reserve counters нулевые, все owned cleanup receipts завершены. Во всех первичках141 проверяемый файл (140 native + прежний synthetic WebP) совпал после исполнения.

Среда: приватный GitHub Actions ubuntu-24.04, image {cap['image']['ImageVersion']}; предустановленные Python{cap['python_version']}, PHP{panel['mail_preflight']['php']} cgi-fcgi, MySQL{panel['environment_versions']['mysql']}, Chrome/ChromeDriver{panel['browser_receipts'][0]['versions']['browser']}. Host ini не загружен, требуемые PHP modules/sodium и закрытый FIFO transport измерены effective web-CGI preflight. Установок ПО0; старый Windows inbox с установками не использовался. Это новая среда, отличная от QA747 Windows/WSL/Chrome.89; совместимость доказывается отдельными source pins и фактическими квитанциями.

Внешняя почта, реальные платежи, обращения/изменения Timeweb, домена и боевых данных —0. Native PHP имеет закрытые mail/socket/curl/process/URL пути; browser использует fixed CONNECT к owned IPv4 loopback и исключение TLS только для собственного SPKI. Область этих утверждений указана в ENVIRONMENT.json; host-wide kernel firewall или Chrome sandbox не заявлены.

Независимый device проверил байты входов, native источники, отдельность БД, helper/cleanup contracts, результат и матрицу. Авторские runtime reviews quote/panel отделены от независимых. Policy-документы device дополнительно проверены panel. [Независимый итог](independent/FINAL-REVIEW.json), [матрица каждого шага и постусловий](STEP-MATRIX.json), [среда](ENVIRONMENT.json), [все commits/хеши результатов](RUN-LEDGER.json).

## Сохранённый сквозной заказ QA74-7/003

Сохраняется подтверждённый заказ **VS-261205-19058**, id1, status new, pay on_receipt: тот же номер/статус в П55, П59 и SQL. Это16PASS на прежнем кандидате {OLD}. SHA-256 первички **e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9**.

Результат взят из immutable commit9c1135d5dbb6211358ec243a162a8fc953e042ef; [исходная опубликованная первичка]({link(BASE,'reviews/qa74-7-20261205/evidence/003/QA747-EXECUTOR-RESULT.json')}). [Сверенные исторические pins](baseline/PRESERVED-QA747.json). Полный заказ QA748 не повторён и не заявлен как новый PASS.

## Timeweb и оставшиеся пункты

Закрыто **0 из6** прежних целевых условий. Новых действий на Timeweb в QA748 нет. Один прежний список квитанций с критериями сохранён по ссылке из [hosting/STATUS.json](hosting/STATUS.json); новые требования для обхода HOLD не вводятся.

| Квитанция | Условие | Статус |
|---|---|---|
{twrows}

Открытые входы и минимальное продолжение перечислены в [NEXT-STEPS.json](NEXT-STEPS.json). Новый callback, route summary и settled mobile проверка закрыты в своей области; визуальная приёмка, полные метрики, исходная device policy и целевой допуск остаются открытыми.

## Навигация по артефактам

[Чек-лист](CHECKLIST-QA74-8.json) · [Направления](DIRECTION-MATRIX.json) · [Источники/входы](SOURCE-AND-INPUT-INDEX.json) · [Журнал исполнений](RUN-LEDGER.json) · [Запись строительного журнала](BUILD-JOURNAL-ENTRY.md) · [Опись всех файлов отчёта](ARTIFACT-MANIFEST.json).
"""
(R/'QA74-8-REPORT.md').write_text(report)
entry=f"""## QA74-8 — 06.12.2026 МСК

Работа в изолированной песочнице на синтетических данных. Два изменения П55: поздний paintProd выполняется только при сохранённой исходной кнопке в main; finite GET summary подключён к существующему vssA_summary. Кандидат140файлов, SHA-256 {CANDIDATE}; input commit {CANDIDATE_COMMIT}; ровно2изменения отQA747, остальные138exact.

002: baseline6PASS как воспроизведение дефекта; новый race6PASS (настоящие быстрые клики с измеренным окном, корзина/quote/SQL1×1599); summary11PASS (native UI, guest/staff401, customer200/shops1, queryUIDignored, POST405). Header no-store подтверждён, явныйprivate остаётся отдельным native contract gap.

П59: settled desktop/mobile18CSS, нулевое наложение меню; Today reg2/ok и10unavailable. 0024functionalPASS при общемBLOCKED из-за gateway response-write. 003P59-only завершён PASS после удаления лишней повторной навигации изprobe; строгие gateway/cleanup gates сохранены, app/CSS unchanged. Последняя квитанция МСК {env['last_scenario_moscow']}. Execution003 {meta[-1]['execution_commit']}, result {meta[-1]['result_commit']}.

Найдены исходные контракты14таблиц и совместимый consent collector; operational metrics открыты. Источники/эталон зелёной темы и auth/favicon gaps открыты. Политика нового устройства только документально сверена, изменений/развёртывания нет. Исторический QA747003 заказ VS-261205-19058 new/on_receipt сохранён с прежним SHA; полный заказ не повторён.

Ubuntu24 existing components, PHP8.3.6 CGI, Chrome/ChromeDriver158.0.8127.88; установок0. Для каждого write-case отдельная свежаяБД; 9distinct fingerprints, order/reservation0, cleanup завершён. Внешней почты/платежей/боевых и доменных изменений/Timeweb requests0. Независимая сверка выполнена device; policy cross-review panel. До3субагентов,2волны,один автор на файл.

Отчёт reviews/qa74-8-20261206/QA74-8-REPORT.md; чек-лист CHECKLIST-QA74-8.json, STEP-MATRIX.json, SOURCE-AND-INPUT-INDEX.json, RUN-LEDGER.json, ARTIFACT-MANIFEST.json. Полный допуск BLOCKED; Timeweb HOLD,0/6целевыхквитанций закрыто.
"""
(R/'BUILD-JOURNAL-ENTRY.md').write_text(entry)
base=(R/'publication/BUILD-JOURNAL-BASE.md').read_bytes()
assert hashlib.sha1(b'blob '+str(len(base)).encode()+b'\0'+base).hexdigest()=='453b1b9135bbd6247ea6752eb334d22a11cc8105'
combined=base+b'\n\n'+entry.encode()
(R/'publication/BUILD-JOURNAL-QA72.md').write_bytes(combined)
write('publication/JOURNAL-APPEND-CHECK.json',{'schema':'viksale.qa748.journal-append/v1','original_prefix_preserved':True,
 'original_git_blob':'453b1b9135bbd6247ea6752eb334d22a11cc8105','original_sha256':hashlib.sha256(base).hexdigest(),
 'original_bytes':len(base),'new_bytes':len(combined),'new_sha256':hashlib.sha256(combined).hexdigest(),
 'entry_sha256':sha('BUILD-JOURNAL-ENTRY.md'),'canonical_path':'reviews/qa72-main32-20261205/BUILD-JOURNAL-QA72.md'})
print(json.dumps({'report_bytes':(R/'QA74-8-REPORT.md').stat().st_size,'scenario_receipts':len(all_scenarios),
 'named_steps':sum(len(d['steps']) for d in all_scenarios.values()),'selected_positive_steps':sum(len(x['steps']) for x in [after,summary,panel]),
 'selected_baseline_steps':len(before['steps']),'distinct_databases':len(all_scenarios),'candidate':CANDIDATE}))
