"""QA74-17 isolated schema assembly. Importing this module performs no SQL or IO.

Only the designated root-run worker may call prepare() once, after its accepted
baseline bootstrap and before any application request. verify() performs reads.
No native publication event, source-hook row, role change, or session is seeded.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path


class SchemaContractError(RuntimeError):
    def __init__(self, reason, details=None):
        super().__init__(reason)
        self.details = details


def _need(value, reason):
    if not value:
        raise SchemaContractError(reason)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _contract():
    folder = Path(__file__).resolve().parent
    raw = (folder / 'SCHEMA-CONTRACT.json').read_bytes()
    c = json.loads(raw)
    _need(c['schema'] == 'viksale.qa7420.ads-source-photo-schema-contract/v1', 'SCHEMA_CONTRACT_VERSION')
    _need(c['candidate_commit'] == '869d56919c50f5c4c6a6ab443ed977cff8d6d767', 'SCHEMA_CANDIDATE_PIN')
    _need(c['upstream_commit'] == '00d76fdd0c078e675ad673cdfffe02339e819c48', 'SCHEMA_UPSTREAM_PIN')
    _need(list(c['new_tables']) == ['ads', 'categories', 'cities', 'geo_cities', 'geo_countries',
                                  'vs_addad_drafts', 'vs_listing_ext', 'vs_dash_ad_src', 'vs_addad_photos'], 'SCHEMA_TABLE_SCOPE')
    _need([x['path'] for x in c['sql_files']] == [
        '00-users-account-type.sql', '01-ads-historical.sql', '02-lookups-test-fixture.sql',
        '03-native-publication-tables.sql', '04-legal-editions.sql', '05-synthetic-inputs.sql',
        '06-native-photo-table.sql'], 'SCHEMA_FILE_SCOPE')
    for item in c['sql_files'] + [c['fixture_file']]:
        p = folder / item['path']
        _need(p.is_file() and not p.is_symlink() and p.resolve().parent == folder, 'SCHEMA_INPUT_PATH')
        data = p.read_bytes()
        _need(len(data) == item['bytes'] and _sha(data) == item['sha256'], 'SCHEMA_INPUT_PIN')
    return folder, c, _sha(raw)


def _owned(runtime, database):
    value = os.environ.get('QA7417_OWNED_ROOT', '')
    _need(bool(value) and os.geteuid() == 0, 'SCHEMA_OWNED_RUNTIME_REQUIRED')
    root = Path(value)
    _need(root.is_absolute() and root.is_dir() and not root.is_symlink(), 'SCHEMA_OWNED_ROOT_PATH')
    _need(root.resolve() == root and root != Path('/tmp') and root.is_relative_to(Path('/tmp')),
          'SCHEMA_OWNED_ROOT_SCOPE')
    # Keep the existing mail observer's legacy-compatible outer pathname.
    _need(re.fullmatch(r'/tmp/qa743-shop-qa7417-owned-[A-Za-z0-9_-]+/runtime', str(root)) is not None,
          'SCHEMA_OWNED_ROOT_ID')
    _need(root.stat().st_uid == os.geteuid() and stat.S_IMODE(root.stat().st_mode) == 0o700,
          'SCHEMA_OWNED_ROOT_PERMISSIONS')
    outer = root.parent
    _need(outer.resolve() == outer and not outer.is_symlink() and outer.stat().st_uid == os.geteuid()
          and stat.S_IMODE(outer.stat().st_mode) == 0o700, 'SCHEMA_OWNED_OUTER_PERMISSIONS')
    for p in (Path(runtime.private_dir), Path(runtime.app_root)):
        _need(p.is_dir() and not p.is_symlink() and p.resolve() == p and p != root
              and p.is_relative_to(root) and p.stat().st_uid == os.geteuid()
              and stat.S_IMODE(p.stat().st_mode) == 0o700, 'SCHEMA_RUNTIME_PATH_OWNERSHIP')
    _need(re.fullmatch(r'qa(?:746|7417)_[0-9a-f]{14}', database) is not None, 'SCHEMA_DATABASE_SCOPE')


def _legal_reference(runtime, path):
    """Read an original immutable text reference, not a fictional legal edition."""
    p = Path(path)
    outer = Path(os.environ['QA7417_OWNED_ROOT']).parent
    _need(p.is_absolute() and p.is_file() and not p.is_symlink() and p.resolve() == p,
          'SCHEMA_LEGAL_REFERENCE_PATH')
    _need(p.is_relative_to(outer) and not p.is_relative_to(Path(runtime.app_root))
          and p.parent.name == 'reference' and p.name == 'publication-consent.2026-10-10.txt',
          'SCHEMA_LEGAL_REFERENCE_SCOPE')
    _need(p.stat().st_uid == os.geteuid() and stat.S_IMODE(p.stat().st_mode) in (0o400, 0o600),
          'SCHEMA_LEGAL_REFERENCE_PERMISSIONS')
    body = p.read_bytes()
    _need(len(body) == 7288 and _sha(body) == '9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25',
          'SCHEMA_LEGAL_REFERENCE_PIN')
    body.decode('utf-8', 'strict')
    return body


def _insert_legal_reference(runtime, database, body):
    # Contact-bearing static text is never duplicated into an SQL file or report.
    title = 'Согласие на распространение персональных данных'.encode().hex()
    sql = ("SET NAMES utf8mb4;\nSTART TRANSACTION;\n"
           "INSERT INTO vs_legal_versions(slug,version,sha256,title,body,published_at,effective_at,accept_mode,audience) "
           "VALUES ('publication-consent','2026-10-10','9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25',"
           "CONVERT(0x" + title + " USING utf8mb4),CONVERT(0x" + body.hex() + " USING utf8mb4),"
           "'2026-10-10 00:00:00','2026-10-10 00:00:00','accept','all');\nCOMMIT;\n")
    sql_hash = _sha(sql.encode())
    runtime.admin(sql, database=database)
    del sql
    return {'type': 'ORIGINAL_STATIC_LEGAL_REFERENCE', 'version': '2026-10-10',
            'bytes': len(body), 'sha256': _sha(body), 'memory_only_statement_sha256': sql_hash,
            'body_exported': False, 'body_copied_to_webroot': False, 'fictional_source_constant_claim': False}


def _read(runtime, database, sql):
    # Only this transient SQL client's character set changes; no global setting.
    out = runtime.admin('SET NAMES utf8mb4;\n' + sql, database=database)
    _need(isinstance(out, str) and len(out.encode()) <= 131072, 'SCHEMA_RECEIPT_BOUNDS')
    return out.strip()


def _eq(runtime, database, sql, expected, code):
    _need(_read(runtime, database, sql) == str(expected), code)


def _in_names(names):
    _need(all(re.fullmatch(r'[a-z][a-z0-9_]*', x) for x in names), 'SCHEMA_IDENTIFIER_SCOPE')
    return ','.join("'" + x + "'" for x in names)


def _policy_snapshot(runtime, database):
    queries = {
        'staff_policy': "SELECT k,v FROM vs_dash_settings WHERE k IN ('setup_mode','sec_dev_code','sec_sms','sec_level','sec_ch_owner','email_owner','email_accountant') ORDER BY k",
        'roles': 'SELECT admin_id,role FROM vs_admin_roles ORDER BY admin_id,role',
        'feature_policy': "SELECT k,CAST(v AS CHAR) FROM vs_settings WHERE k IN ('feature.dash.enabled','feature.dash.iso','feature.shop.pay_online','feature.integrations_goods_allowed','feature.lk_reg.enter_window','feature.lk_reg.email_confirm_phone','feature.lk_reg.sms_code','feature.lk_reg.phone_call') ORDER BY k",
    }
    return {name: _sha(_read(runtime, database, sql).encode()) for name, sql in queries.items()}


def _column_canonical(row):
    out = dict(row)
    default = out['default']
    if isinstance(default, str) and re.fullmatch(r'current_timestamp(?:\(\))?', default, re.I):
        out['default'] = 'CURRENT_TIMESTAMP'
    extra = ' '.join(out['extra'].lower().split())
    out['extra'] = re.sub(r'current_timestamp\(\)', 'current_timestamp', extra)
    return out


def _expected_metadata(runtime, database, contract):
    column_count = index_count = 0
    for table, expected_map in contract['expected_column_metadata'].items():
        column_scope = " AND COLUMN_NAME='account_type'" if table == 'users' else ''
        sql = ("SELECT JSON_OBJECT('name',COLUMN_NAME,'type',COLUMN_TYPE,'nullable',IS_NULLABLE,"
               "'default',COLUMN_DEFAULT,'extra',EXTRA) FROM information_schema.COLUMNS "
               "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='" + table + "'" + column_scope +
               ' ORDER BY ORDINAL_POSITION')
        observed = [_column_canonical(json.loads(line)) for line in _read(runtime, database, sql).splitlines()]
        expected = [dict(name=name, **spec) for name, spec in expected_map.items()]
        if len(observed) != len(expected):
            raise SchemaContractError('SCHEMA_EXPECTED_COLUMN_COUNT',
                                      {'table': table, 'expected': len(expected), 'observed': len(observed)})
        for want, got in zip(expected, observed):
            for field in ('name', 'type', 'nullable', 'default', 'extra'):
                if got[field] != want[field]:
                    raise SchemaContractError('SCHEMA_EXPECTED_COLUMN_METADATA',
                                              {'table': table, 'column': want['name'], 'field': field,
                                               'expected': want[field], 'observed': got[field]})
        column_count += len(expected)
    for table, expected in contract['expected_index_metadata'].items():
        sql = ("SELECT JSON_OBJECT('name',INDEX_NAME,'non_unique',NON_UNIQUE,'position',SEQ_IN_INDEX,"
               "'column',COLUMN_NAME,'prefix_length',SUB_PART,'type',INDEX_TYPE,'visible',IS_VISIBLE) "
               "FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='" + table +
               "' ORDER BY BINARY INDEX_NAME,SEQ_IN_INDEX")
        observed = [json.loads(line) for line in _read(runtime, database, sql).splitlines()]
        if observed != expected:
            raise SchemaContractError('SCHEMA_EXPECTED_INDEX_METADATA',
                                      {'table': table, 'expected': expected, 'observed': observed})
        index_count += len(expected)
    return {'status': 'PASS', 'column_records_compared': column_count, 'index_records_compared': index_count,
            'expected_contract': 'COLUMN_TYPE_NULLABLE_DEFAULT_EXTRA_AND_COMPLETE_INDEX_LIST'}


def _baseline_preflight(runtime, database, report, c):
    _need(report.get('fixture', {}).get('fresh_database') is True, 'SCHEMA_BASELINE_NOT_FRESH')
    _need(report.get('fixture', {}).get('source_ddl_count') == 27, 'SCHEMA_BASELINE_DDL_SCOPE')
    _need(report.get('fixture', {}).get('seeded_sessions') is False, 'SCHEMA_PRESEEDED_SESSION')
    _need(report.get('sources', {}).get('candidate_tree_sha256') == c['candidate_tree_sha256'],
          'SCHEMA_BASE_CANDIDATE_TREE')
    _need(not getattr(runtime, 'http', []), 'SCHEMA_APPLICATION_ALREADY_REQUESTED')
    _eq(runtime, database, 'SELECT DATABASE()', database, 'SCHEMA_SELECTED_DATABASE')
    absent = list(c['new_tables']) + c['absent_unselected_tables']
    _eq(runtime, database, 'SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() '
        'AND TABLE_NAME IN (' + _in_names(absent) + ')', 0, 'SCHEMA_EXPECTED_ABSENT_TABLE_PRESENT')
    _eq(runtime, database, "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
        "AND TABLE_NAME='users' AND COLUMN_NAME='account_type'", 0, 'SCHEMA_ACCOUNT_TYPE_ALREADY_PRESENT')
    legal_columns = c['ddl_scope']['legal_new_columns']
    _eq(runtime, database, "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
        "AND TABLE_NAME='vs_legal_versions' AND COLUMN_NAME IN (" + _in_names(legal_columns) + ')', 0,
        'SCHEMA_LEGAL_COLUMNS_ALREADY_PRESENT')
    _eq(runtime, database, "SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() "
        "AND EVENT_OBJECT_TABLE='vs_legal_versions'", 0, 'SCHEMA_LEGAL_TRIGGER_ALREADY_PRESENT')
    _eq(runtime, database, "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
        "AND TABLE_NAME='users' AND COLUMN_NAME IN ('id','email_verified_at','phone','phone_verified_at','status')",
        5, 'SCHEMA_BASELINE_USER_COLUMNS')
    _eq(runtime, database, "SELECT COUNT(*) FROM users WHERE id=32002 AND role='user' AND status='active' "
        "AND is_active=1 AND email_verified_at IS NOT NULL AND phone_verified_at IS NOT NULL", 1,
        'SCHEMA_BASELINE_CUSTOMER')
    _eq(runtime, database, "SELECT COUNT(*) FROM admins a JOIN vs_admin_roles r ON r.admin_id=a.id "
        "WHERE a.id=32003 AND a.active=1 AND r.role='moderator'", 1, 'SCHEMA_BASELINE_STAFF')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_consents WHERE type='publication'", 0,
        'SCHEMA_PRESEEDED_PUBLICATION_CONSENT')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_legal_versions WHERE slug='publication-consent'", 0,
        'SCHEMA_PUBLICATION_LEGAL_ALREADY_PRESENT')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_settings WHERE k='tariff.listing_days.default'", 0,
        'SCHEMA_PUBLICATION_TERM_ALREADY_PRESENT')
    return {'status': 'PASS', 'fresh_baseline': True, 'application_requests_before_prepare': 0,
            'new_tables_preexisted': False, 'publication_consent_rows_before': 0,
            'owner_scope_verified': True, 'source_ddl_files': 27}


def verify(runtime, database):
    """Read-only verification; permits native scenario event rows after prepare()."""
    _owned(runtime, database)
    _, c, pin = _contract()
    _eq(runtime, database, 'SELECT DATABASE()', database, 'SCHEMA_SELECTED_DATABASE')
    table_names = list(c['new_tables'])
    names = _in_names(table_names)
    _eq(runtime, database, 'SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() '
        "AND ENGINE='InnoDB' AND TABLE_NAME IN (" + names + ')', len(table_names), 'SCHEMA_TABLE_COUNT_ENGINE')
    for table, spec in c['new_tables'].items():
        _eq(runtime, database, "SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
            "AND TABLE_NAME='" + table + "' ORDER BY ORDINAL_POSITION", '\n'.join(spec['columns']),
            'SCHEMA_COLUMNS_' + table.upper())
    _eq(runtime, database, 'SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() '
        "AND CONSTRAINT_TYPE IN ('FOREIGN KEY','CHECK') AND TABLE_NAME IN (" + names + ')', 0,
        'SCHEMA_UNDECLARED_CONSTRAINT')
    _eq(runtime, database, 'SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() '
        'AND TABLE_NAME IN (' + _in_names(c['absent_unselected_tables']) + ')', 0,
        'SCHEMA_UNSELECTED_TABLE_PRESENT')
    _eq(runtime, database, "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
        "AND TABLE_NAME='users' AND COLUMN_NAME='account_type' AND COLUMN_TYPE=\"enum('private','business')\" "
        "AND IS_NULLABLE='NO' AND COLUMN_DEFAULT='private'", 1, 'SCHEMA_ACCOUNT_TYPE_CONTRACT')
    _eq(runtime, database, "SELECT COUNT(*) FROM users WHERE id=32002 AND role='user' AND account_type='private' "
        "AND status='active' AND is_active=1 AND email_verified_at IS NOT NULL AND phone_verified_at IS NOT NULL",
        1, 'SCHEMA_CUSTOMER_CONTRACT')
    _eq(runtime, database, "SELECT COUNT(*) FROM admins a JOIN vs_admin_roles r ON r.admin_id=a.id "
        "WHERE a.id=32003 AND a.active=1 AND r.role='moderator'", 1, 'SCHEMA_STAFF_CONTRACT')
    _eq(runtime, database, "SELECT CONCAT((SELECT v FROM vs_dash_settings WHERE k='setup_mode'),'|',"
        "(SELECT v FROM vs_dash_settings WHERE k='sec_dev_code'),'|',(SELECT v FROM vs_dash_settings WHERE k='sec_sms'))",
        '0|0|off', 'SCHEMA_NATIVE_AUTH_POLICY')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_settings WHERE k IN ('feature.dash.enabled','feature.dash.iso',"
        "'feature.lk_reg.enter_window','feature.lk_reg.email_confirm_phone') AND JSON_TYPE(v)='BOOLEAN' AND v=CAST('true' AS JSON)",
        4, 'SCHEMA_REQUIRED_BASELINE_FLAGS')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_settings WHERE k IN ('feature.shop.pay_online',"
        "'feature.integrations_goods_allowed','feature.lk_reg.sms_code','feature.lk_reg.phone_call') "
        "AND JSON_TYPE(v)='BOOLEAN' AND v=CAST('false' AS JSON)", 4, 'SCHEMA_EXTERNAL_DELIVERY_FLAGS')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_settings WHERE k IN ('feature.dash.sus_min',"
        "'feature.growth.stat','feature.growth.stat_collect','feature.growth.stat_time')", 0,
        'SCHEMA_UNEXPECTED_THRESHOLD_OR_GROWTH_FLAG')
    _eq(runtime, database, "SELECT COUNT(*) FROM categories", 2, 'SCHEMA_CATEGORY_COUNT')
    _eq(runtime, database, "SELECT COUNT(*) FROM categories WHERE (id=741301 AND parent_id IS NULL "
        "AND name='Учебные товары QA7415' AND slug='qa7415-goods' AND sort=0 AND active=1) OR "
        "(id=741302 AND parent_id=741301 AND name='Учебный предмет QA7415' AND slug='qa7415-item' AND sort=1 AND active=1)",
        2, 'SCHEMA_GOODS_CATEGORY_MAPPING')
    _eq(runtime, database, 'SELECT COUNT(*) FROM cities', 1, 'SCHEMA_LEGACY_CITY_COUNT')
    _eq(runtime, database, "SELECT COUNT(*) FROM cities WHERE id=741502 AND name='QA7415 Тестоград' "
        'AND lat IS NULL AND lng IS NULL', 1, 'SCHEMA_LEGACY_CITY_MAPPING')
    _eq(runtime, database, 'SELECT COUNT(*) FROM geo_cities', 1, 'SCHEMA_GEO_CITY_COUNT')
    _eq(runtime, database, 'SELECT COUNT(*) FROM geo_countries', 1, 'SCHEMA_GEO_COUNTRY_COUNT')
    _eq(runtime, database, "SELECT COUNT(*) FROM geo_cities c JOIN cities legacy ON legacy.id=c.id "
        "JOIN geo_countries g ON g.id=c.country_id WHERE c.id=741502 AND c.country_id=741501 "
        "AND c.status=1 AND c.suggest_off=0 AND g.status='active' AND c.name='QA7415 Тестоград' "
        "AND legacy.name=c.name", 1, 'SCHEMA_NATIVE_CITY_BINDING')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_settings WHERE k='tariff.listing_days.default' "
        "AND JSON_TYPE(v)='INTEGER' AND CAST(v AS CHAR)='30'", 1, 'SCHEMA_NATIVE_TERM_INTEGER')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_legal_versions WHERE slug='publication-consent'", 1,
        'SCHEMA_LEGAL_VERSION_COUNT')
    _eq(runtime, database, "SELECT COUNT(*) FROM vs_legal_versions WHERE slug='publication-consent' "
        "AND version='2026-10-10' AND sha256='9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25' "
        "AND SHA2(body,256)=sha256 AND OCTET_LENGTH(body)=7288 AND title='Согласие на распространение персональных данных' "
        "AND published_at='2026-10-10 00:00:00' AND effective_at='2026-10-10 00:00:00' "
        "AND accept_mode='accept' AND audience='all' AND summary IS NULL AND notify_started IS NULL", 1,
        'SCHEMA_LEGAL_SOURCE_AND_POLICY')
    _eq(runtime, database, "SELECT CONCAT(TRIGGER_NAME,':',ACTION_TIMING,':',EVENT_MANIPULATION) "
        "FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE='vs_legal_versions' "
        "ORDER BY TRIGGER_NAME", 'vs_legal_versions_bd:BEFORE:DELETE\nvs_legal_versions_bu:BEFORE:UPDATE',
        'SCHEMA_LEGAL_TRIGGER_SET')
    _eq(runtime, database, "SELECT TABLE_COLLATION FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() "
        "AND TABLE_NAME='vs_addad_photos'", 'utf8mb4_unicode_ci', 'SCHEMA_PHOTO_COLLATION')
    expected_metadata = _expected_metadata(runtime, database, c)
    metadata_queries = {
        'columns': 'SELECT TABLE_NAME,COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,COALESCE(COLUMN_DEFAULT,\'<NULL>\'),EXTRA,COLLATION_NAME '
                   'FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND (TABLE_NAME IN (' + names + ") OR "
                   "(TABLE_NAME='users' AND COLUMN_NAME='account_type') OR TABLE_NAME='vs_legal_versions') "
                   'ORDER BY TABLE_NAME,ORDINAL_POSITION',
        'indexes': 'SELECT TABLE_NAME,INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS '
                   'WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN (' + names + ",'users','vs_legal_versions') "
                   'ORDER BY TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX',
        'legal_triggers': "SELECT TRIGGER_NAME,ACTION_TIMING,EVENT_MANIPULATION,ACTION_STATEMENT FROM information_schema.TRIGGERS "
                          "WHERE TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE='vs_legal_versions' ORDER BY TRIGGER_NAME",
    }
    snapshot = {name: _sha(_read(runtime, database, sql).encode()) for name, sql in metadata_queries.items()}
    snapshot.update(_policy_snapshot(runtime, database))
    before = getattr(runtime, '_qa7417_schema_snapshot', None)
    if before is not None:
        _need(before == snapshot, 'SCHEMA_OR_POLICY_CHANGED_DURING_SCENARIO')
    return {'status': 'PASS', 'verified_utc': _now(), 'contract_sha256': pin,
            'expected_metadata_comparison': expected_metadata,
            'schema_and_policy_fingerprints': snapshot, 'new_tables': table_names,
            'fixture_lookup_and_legal_contract': 'PASS', 'native_role_and_auth_policy_preserved': True,
            'cache_table_present': False, 'cache_behavior': 'NATIVE_UNCACHED_FALLBACK',
            'sus_min_feature_row_present': False, 'today_effective_min_source_expected': 0,
            'today_effective_min_measured_by_schema_helper': False, 'problems_explicit_min_source': 6,
            'new_act_tables': 0, 'growth_executed': False, 'production_schema_claim': False}


def prepare(runtime, database, report, *, legal_reference):
    """One assembly attempt on the fresh owned DB. Never retries or seeds events."""
    _owned(runtime, database)
    folder, c, pin = _contract()
    _need(not getattr(runtime, '_qa7417_schema_prepare_attempted', False), 'SCHEMA_PREPARE_ALREADY_ATTEMPTED')
    runtime._qa7417_schema_prepare_attempted = True
    receipt = {'status': 'BLOCKED', 'started_utc': _now(), 'contract_sha256': pin,
               'assembly_only': True, 'sql_ledger': [], 'event_rows_preseeded': False,
               'role_writes': 0, 'native_auth_policy_writes': 0, 'growth_operations': 0,
               'production_data_used': False, 'timeweb_requests': 0, 'installations': 0}
    report['adsrc_schema'] = receipt
    try:
        # Validate and read the private source before any schema/fixture mutation.
        body = _legal_reference(runtime, legal_reference)
        receipt['preflight'] = _baseline_preflight(runtime, database, report, c)
        policy_before = _policy_snapshot(runtime, database)
        for item in c['sql_files']:
            receipt['current_input'] = item['path']
            text = (folder / item['path']).read_text()
            _need(not re.search(r'(?im)^\s*(USE\b|SOURCE\b|\\[.!])', text), 'SCHEMA_SQL_SCOPE_ESCAPE')
            runtime.admin('SET NAMES utf8mb4;\n' + text, database=database)
            receipt['sql_ledger'].append(dict(item))
        receipt['current_input'] = 'reference/publication-consent.2026-10-10.txt'
        receipt['legal_reference'] = _insert_legal_reference(runtime, database, body)
        del body
        for table in c['event_tables_initially_empty']:
            _eq(runtime, database, 'SELECT COUNT(*) FROM ' + table, 0, 'SCHEMA_EVENT_SEEDED_' + table.upper())
        _eq(runtime, database, "SELECT COUNT(*) FROM vs_consents WHERE type='publication'", 0,
            'SCHEMA_PUBLICATION_CONSENT_SEEDED')
        verified = verify(runtime, database)
        _need(policy_before == _policy_snapshot(runtime, database), 'SCHEMA_BASELINE_POLICY_CHANGED')
        runtime._qa7417_schema_snapshot = verified['schema_and_policy_fingerprints']
        receipt.update(status='PASS', verification=verified, baseline_policy_fingerprints=policy_before,
                       event_counts_before={table: 0 for table in c['event_tables_initially_empty']},
                       publication_consent_rows_before=0, completed_utc=_now())
        receipt.pop('current_input', None)
        return receipt
    except Exception as error:
        receipt.update(status='BLOCKED', failed_utc=_now(), error_type=type(error).__name__)
        if isinstance(error, SchemaContractError):
            receipt['stop_code'] = str(error)
            if error.details is not None:
                receipt['metadata_mismatch'] = error.details
        else:
            receipt['stop_code'] = 'SCHEMA_ASSEMBLY_OR_READBACK_FAILED'
        raise
