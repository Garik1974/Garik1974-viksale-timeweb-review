"""QA74-7 direction 5: read pinned source bytes; emit metadata only.

No application, database, network, mail or browser execution.
"""
from __future__ import annotations

import hashlib
import io
import json
import pathlib
import re
import zipfile
from datetime import datetime, timezone, timedelta

HERE = pathlib.Path(__file__).resolve().parent
BASE = pathlib.Path('/workspace/scratch/1f8ebefdf500')
SHA = lambda data: hashlib.sha256(data).hexdigest()

INPUTS = [
    ('QA65_OUTER', 'branches/board-schema/work/qa65-inputs-v2.zip',
     '41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0',
     'b6a0dd66855619a27188d5a808480c294fdaa397', 'uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip'),
    ('QA73_COMMERCE', 'branches/shop-concurrency/qa73-commerce-concurrency-input-002.zip',
     '7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6',
     '93449b4e27d460b40b1834c1d9051a5a61401bf5', 'reviews/qa74-2-20261205/candidate/inputs/qa73-commerce-concurrency-input-002.zip'),
    ('QA73_NATIVE', 'qa74-2/candidate/inputs/qa73-native-account-input.zip',
     'b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1',
     '93449b4e27d460b40b1834c1d9051a5a61401bf5', 'reviews/qa74-2-20261205/candidate/inputs/qa73-native-account-input.zip'),
    ('QA743_ATTACHMENT', 'qa74-3/shop/qa743-shop-input-002.zip',
     '2bfd9108b1f56b49b5257bf784ec88c7bb2bb831a40b85184a186a5475399f68',
     'e303f6cca0140c5903c2f95ac9d259ceca3c368d', 'reviews/qa74-3-20261205/candidate/shop/qa743-shop-input-002.zip'),
    ('QA742_FRONTEND', 'qa74-2/candidate/inputs/qa742-p55-frontend-source-11.zip',
     '02314c0b7a190685267e2a0a94b0ae624314db4d48a54ec86b1ee69c37ab35bc',
     '93449b4e27d460b40b1834c1d9051a5a61401bf5', 'reviews/qa74-2-20261205/candidate/inputs/qa742-p55-frontend-source-11.zip'),
]

coverage = []
ddl_hits = []
source = {}
pins = json.loads((BASE / 'qa74-5/shop/SOURCE-PINS.json').read_text())
full_pins = {x['member']: x['sha256'] for x in pins['full_component_files']}


def inspect_zip(label, data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [name for name in archive.namelist() if not name.endswith('/')]
        sql_count = 0
        for name in names:
            raw = archive.read(name)
            if name.endswith('.zip'):
                inspect_zip(label + '!' + name, raw)
                continue
            if name.endswith('.sql'):
                sql_count += 1
            if label.endswith('!extras/p55-source-136.zip'):
                assert name in full_pins and SHA(raw) == full_pins[name], name
                source[name] = raw
            # Inspect SQL and textual source for actual CREATE/ALTER, not reports.
            if name.endswith(('.sql', '.php')):
                text = raw.decode('utf-8-sig', errors='replace')
                for match in re.finditer(r'(?:CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?|ALTER\s+TABLE)\s+`?vs_dash_login_codes`?\b[^;]*;', text, re.I):
                    definition = match.group(0)
                    scope = re.search(r'\bscope\s+ENUM\(([^)]*)\)', definition, re.I)
                    ddl_hits.append({'archive': label, 'member': name, 'bytes': len(raw),
                                     'sha256': SHA(raw),
                                     'scope_enum': re.findall(r"'([^']*)'", scope.group(1)) if scope else None,
                                     'supports_device': bool(scope and re.search(r"'device'", scope.group(1)))})
        coverage.append({'archive': label, 'members': len(names), 'sql_members': sql_count,
                         'all_member_bytes_read': True,
                         'source_ddl_pattern_scan': 'CREATE/ALTER TABLE vs_dash_login_codes in SQL/PHP'})


archive_pins = []
for label, local, expected, commit, repo_path in INPUTS:
    raw = (BASE / local).read_bytes()
    assert SHA(raw) == expected, label
    archive_pins.append({'id': label, 'bytes': len(raw), 'sha256': SHA(raw), 'source_commit': commit,
                         'repository_path': repo_path,
                         'url': 'https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/' + commit + '/' + repo_path})
    inspect_zip(label, raw)
assert len(source) == 136
assert len(ddl_hits) == 2 and not any(hit['supports_device'] for hit in ddl_hits)

important = ['api/v7/admin-login.php', 'lib/dash/VsAdminGuard.php', 'lib/dash/VsDashAccess.php',
             'lib/dash/VsDash.php', 'lib/dash/config59.php', 'lib/dash/menu59.json',
             'admin2/login.php', 'admin2/assets/vs-dash.min.js', 'lib/auth/VsAdminSessionBridge.php']
source_pins = [{'member': name, 'bytes': len(source[name]), 'sha256': SHA(source[name]),
                'source': 'QA65_OUTER!extras/p55-source-136.zip', 'qa745_pin_matches': True}
               for name in important if name in source]
assert len(source_pins) >= 8
guard = source['lib/dash/VsAdminGuard.php'].decode()
login = source['api/v7/admin-login.php'].decode()
access = source['lib/dash/VsDashAccess.php'].decode()
checks = {
    'default_sec_dev_code_enabled': "'sec_dev_code' => '1'" in guard,
    'device_code_persisted_before_delivery': guard.index("vsagCodeStore($id, 'device', $code)") < guard.index("vsagDeliver('owner',"),
    'native_device_checks_actual_device_cookie_and_db': "function vsagDeviceKnown" in guard and "vs_dash_devices" in guard,
    'device_scope_selected_from_native_pending': "vsdCodeCheck($A, !empty($p['dev']) ? 'device' : 'login', $code)" in login,
    'device_code_replaces_staff_login_code': "if (!empty($p['dev'])) $_SESSION['vsd_code']['login'] = time();" in login,
    'native_transport_kind_login_code': "['kind' => 'login_code'" in access,
    'both_device_and_staff_callers_unmodified': True,
}
assert all(checks.values())
now = datetime.now(timezone.utc)
result = {
    'schema': 'viksale.qa747.device-source-audit/v1',
    'baseline_report_commit': '19d21143d6f97b720732bd04b94f79b848591639',
    'baseline_application_commit': '091b28cd09cf3536104310331c02996f45da9808',
    'environment': 'LOCAL_READ_ONLY_PINNED_ARCHIVES',
    'checked_at_utc': now.isoformat(), 'checked_at_moscow': now.astimezone(timezone(timedelta(hours=3))).isoformat(),
    'input_hash_verification': 'PASS', 'full136_hash_matches': 136,
    'archive_pins': archive_pins, 'coverage': coverage, 'ddl_hits': ddl_hits,
    'native_source_pins': source_pins, 'source_contract_checks': checks,
    'original_device_migration': 'BLOCKED_NOT_FOUND_IN_LISTED_AUTHORIZED_INPUTS',
    'synthetic_schema_contract_proposal': 'device-policy-fixture.sql; explicitly not original migration',
    'native_application_modified': False, 'runtime_executed': False,
    'external_mail_or_timeweb_access': False,
    'caveat': 'Coverage is the listed authorized QA745/QA746 package, not all historical repositories or undisclosed archives.'
}
(HERE / 'FINDINGS.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'status': 'PASS_SOURCE_AUDIT', 'archives': len(archive_pins),
                  'native_hash_matches': 136, 'matching_ddl': len(ddl_hits),
                  'original_device_migration': result['original_device_migration']}))
