"""QA65 v2 isolated source assembly with sealed host exports and clean P55 source.

No PHP/application runtime, SQL, mail, host access or deployment is executed.
"""
import base64
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath

SNAPSHOT = '46105bb9a701213448588f85b8f21bbd7f4aa0e3'
SNAPSHOT_DIR = 'backups/2026-12-04/'
ARCHIVES = {
    'public': ('VikSale-Timeweb-source-reviewed.zip', 38439050, '655db506f707bddb45641f4e4dabe728b3a99dc0ba9d5d33936cfb1f99d0e4ef'),
    'server': ('VikSale-Timeweb-server-code-2026-12-04.zip', 47075, '942616a74420694c3eb9449b5c3542481c7291fb91da11d92d6ab5428933a4af'),
    'qa58': ('VikSale-QA58-P55-P59.zip', 139493, '485ff80c5f38f3be37cc902fd23bd1ed1997e3ac4be2a6b9dc0abb3e7e242277'),
}
PRIVATE_WEB_PIN = 'd2dfdeda3d7c71061b24de631b24ee74517d247b33a115e1632069033b2c715c'
FULL_SOURCE_PIN = 'b1339787ad55e90cc9c8d6e4a5646a79ede7bcdcb42fb7c94273f76230857797'
RECONCILED_FULL_SOURCE_PIN = '469d80a23dd79fa701c5ae624466b059bfb633e59ca6c3a15a8b20a11ed25193'
HOST_ALLOWLIST_PIN = 'ae213fbf327481843bace96eb1f865dab7a8052ef3bcefc972e46a138ae8f629'
HOST_PHASE3_ALLOWLIST_PIN = '2dd3ab4f77a855c16a713d150eca081cca3bad13c29d5c51113471a101c9da9e'
HOST_PHASE4_ALLOWLIST_PIN = '40beec581ce66ff2ddc8c4f59d060a3dcfbd80324cf42a850af48f512e72c4ca'
HOST_PHASE5_POLICY_PIN = 'ed78633b01c28a3118f27dd2b0a73fd2551acd55375fbe53b0df2882b379fc48'
HOST_PHASE5_ALLOWLIST_PIN = '13054ad9de84d41f776be7c64b178a3be04d0da18c4e5762862a6ca8c8933646'
HOST_PHASE4_RECEIPT_PIN = '06009c27d4770d94ad865f2b17b2eca9c7a38a4ec090038ed659f03c0f1156fb'
WRAPPER_BASELINE_PROOF_PIN = '9e222d82b2ec5068ee5b7132208b7b5dcea00254be110772ad85ce33495e9772'
HTACCESS_OBSERVED_PIN = '152b0b813a2442fdc7b397e9e9c02c17b3db62b60946daa9c24e0ed4e3751a57'
DEPENDENCY_ANALYSIS_PIN = '8052846d408a49d51a5d34644a83d2caf948258a99a33db3d6e0e0c2a19866d4'
HOST_ONLY_SOURCE_NAMES = frozenset({'www/config/database.php', 'www/config/public.php'})
P55_ZIP_PIN = '01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7'
P55_INVENTORY_PIN = 'c056a3515ce179e35fe14aa8b9563625ad740d9a8eab40809db6f3b7502821f8'
P55_TREE_PIN = '7c285937ae8fd6640d8493780bd21f31dc1fadd28680d1d09f1e053cc0fae2f0'
INPUT_LIMIT = 20 * 1024 * 1024
HOST_INITIAL_BYTES = 2198249
HOST_PHASE3_BYTES = 8 * 1024 * 1024
HOST_PHASE4_BYTES = 8 * 1024 * 1024
HOST_MAX_BYTES = HOST_INITIAL_BYTES + HOST_PHASE3_BYTES + HOST_PHASE4_BYTES
HOST_MAX_FILES = 134 + 87 + 9
DISPATCHER = 'public_html/__viksale_dispatch.php'
BEFORE = 'a65145b48bd1a88c3492a0c91678fd8dd0881d82e442edd6d04fbb854f0cf826'
AFTER = '83c8ae624d50a6984b5b726b22808cab8d29e0cfad1809855c1dfa156781ee31'
ROOT = Path.cwd()
OUT = Path(os.environ['CLOUD_TASK_ARTIFACTS']).resolve()
REPO = Path(os.environ['CLOUD_SANDBOX_HELPERS']).resolve().parent
ENV = {k: v for k, v in os.environ.items() if k.upper() in {'PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'COMSPEC', 'PATHEXT'}}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def safe_path(value):
    require(isinstance(value, str) and 0 < len(value) < 800 and '\\' not in value and '\x00' not in value, 'UNSAFE_PATH')
    parts = value.split('/')
    require(not value.startswith('/') and all(p not in {'', '.', '..'} for p in parts), 'UNSAFE_PATH')
    require(all(':' not in part for part in parts), 'UNSAFE_PATH')
    return value


def protected_path(path):
    p = PurePosixPath(path.lower())
    return tuple(p.parts[-2:]) == ('config', 'db.php') or p.name == '.env' or p.name.startswith('.env.') or p.suffix in {'.pem', '.key', '.log'}


def zip_entries(data, maximum=400000000):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = [i for i in archive.infolist() if not i.is_dir()]
        require(len(infos) <= 10000 and sum(i.file_size for i in infos) <= maximum, 'ARCHIVE_LIMIT')
        names = set()
        for info in infos:
            path = safe_path(info.filename)
            require(path not in names and not info.flag_bits & 1, 'ARCHIVE_DUPLICATE_OR_ENCRYPTED')
            names.add(path)
            kind = stat.S_IFMT(info.external_attr >> 16)
            require(kind in {0, stat.S_IFREG}, 'ARCHIVE_NON_REGULAR_MEMBER')
            if protected_path(path):
                yield path, None, info.file_size
            else:
                body = archive.read(info)
                require(len(body) == info.file_size, 'ARCHIVE_MEMBER_SIZE')
                yield path, body, info.file_size


def repository_archive(kind):
    name, size, pin = ARCHIVES[kind]
    proc = subprocess.run(['git', '-C', str(REPO), 'show', SNAPSHOT + ':' + SNAPSHOT_DIR + name], env=ENV, stdin=subprocess.DEVNULL, capture_output=True, timeout=100)
    require(proc.returncode == 0, 'SNAPSHOT_OBJECT_UNAVAILABLE_' + kind)
    require(len(proc.stdout) == size and sha(proc.stdout) == pin, 'SNAPSHOT_PIN_MISMATCH_' + kind)
    return proc.stdout


def strict_json(data, label):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'JSON_DUPLICATE_KEY:' + label)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=unique_pairs)


def clean_p55_source(inputs):
    raw = inputs['extras/p55-source-136.zip']
    inventory_raw = inputs['extras/p55-inventory.json']
    require(len(raw) == 1294689 and sha(raw) == P55_ZIP_PIN, 'P55_CLEAN_ZIP_PIN')
    require(len(inventory_raw) == 24506 and sha(inventory_raw) == P55_INVENTORY_PIN, 'P55_INVENTORY_PIN')
    inventory = strict_json(inventory_raw, 'P55_INVENTORY')
    require(inventory['schema'] == 'viksale.qa65.p55-p59.source-136-inventory/v1'
            and inventory['declared_assembly_route'] == 'QA65_NATIVE_TARGET_PINS_V1'
            and inventory['tree_sha256'] == P55_TREE_PIN, 'P55_INVENTORY_CONTRACT')
    require(inventory['archive']['sha256'] == P55_ZIP_PIN
            and inventory['archive']['bytes'] == len(raw)
            and inventory['archive']['file_entries'] == 136, 'P55_ARCHIVE_DECLARATION')
    records = {}
    require(isinstance(inventory['files'], list) and len(inventory['files']) == 136, 'P55_TARGET_COUNT')
    for row in inventory['files']:
        require(set(row) == {'path', 'bytes', 'sha256'}, 'P55_TARGET_SHAPE')
        path = safe_path(row['path'])
        require(not protected_path(path) and PurePosixPath(path).suffix.lower() not in {'.zip', '.sql'}, 'P55_PROTECTED_MEMBER')
        require(path not in records and type(row['bytes']) is int and 0 <= row['bytes'] <= 2000000
                and re.fullmatch('[a-f0-9]{64}', row['sha256']), 'P55_TARGET_RECORD')
        records[path] = row
    files = {}
    for path, body, size in zip_entries(raw, 20000000):
        require(body is not None and path in records and path not in files, 'P55_UNEXPECTED_MEMBER')
        row = records[path]
        require(size == row['bytes'] and sha(body) == row['sha256'], 'P55_TARGET_PIN:' + path)
        files[path] = body
    require(len(files) == 136 and set(files) == set(records), 'P55_FINAL_INVENTORY')
    for path in files:
        require(not any(parent.as_posix() in files for parent in PurePosixPath(path).parents
                        if parent.as_posix() != '.'), 'P55_FILE_DIRECTORY_CONFLICT')
    stream = ''.join(f'{path}\0{records[path]["sha256"]}\0{records[path]["bytes"]}\n'
                     for path in sorted(records)).encode('utf-8')
    require(sha(stream) == P55_TREE_PIN, 'P55_TREE_PIN')
    receipt = {
        'schema': 'viksale.qa65.p55-clean-cloud-verification.v1',
        'status': 'PASS_SOURCE_BYTES', 'files': 136, 'zip_bytes': len(raw),
        'zip_sha256': P55_ZIP_PIN, 'inventory_sha256': P55_INVENTORY_PIN,
        'tree_sha256': P55_TREE_PIN, 'declared_assembly_route': inventory['declared_assembly_route'],
        'component_target': 'components/p55-p59/source/', 'active_webroot_overlay': False,
        'verification_scope': 'Sealed clean source ZIP, exact inventory, all136 target bytes and tree hash.',
        'original_input_archives_replayed_in_cloud': False,
        'stock_optional_archive_guard_replayed_in_cloud': False,
        'local_provenance': inventory['local_provenance'],
        'application_or_sql_or_http_executed': False, 'live_acceptance': 'NOT_RUN',
    }
    return files, receipt, inventory_raw


def initial_host_allowlist(inputs, web):
    raw = inputs['restoration/host-source-read-allowlist.json']
    require(sha(raw) == HOST_ALLOWLIST_PIN, 'INITIAL_HOST_ALLOWLIST_PIN')
    policy = strict_json(raw, 'HOST_ALLOWLIST')
    require(policy['schema'] == 'viksale.qa65.host-source-read-allowlist.v1'
            and policy['test_root'] == '/home/c/cc131013/viksale-review-20261203'
            and policy['ui_base'] == 'private/web-files', 'HOST_ALLOWLIST_BINDING')
    gate = policy['manifest_gate']
    require(gate['path'] == 'config/private-web-files.json' and gate['bytes'] == 68591
            and gate['sha256'] == PRIVATE_WEB_PIN and gate['files_count'] == 345,
            'HOST_ALLOWLIST_MANIFEST_GATE')
    require(len(policy['ui']) == 104 and len(policy['php']) == 30, 'HOST_ALLOWLIST_COUNTS')
    ui, php = {}, {}
    for row in policy['ui']:
        path = safe_path(row['path'])
        require(path not in ui and path in web['files'], 'HOST_UI_ALLOWLIST_DUPLICATE_OR_UNKNOWN')
        record = web['files'][path]
        require(set(record) == {'access', 'bytes', 'sha256'}
                and row['bytes'] == record['bytes'] and row['sha256'] == record['sha256']
                and row['access'] == record['access'], 'HOST_UI_ALLOWLIST_MANIFEST_MISMATCH')
        ui[path] = record
    excluded = {row['path'] for row in policy['php_unobserved'] + policy['excluded_portable_missing']}
    for row in policy['php']:
        path = safe_path(row['path'])
        require(path not in php and path not in excluded and path.startswith('private/')
                and not path.startswith('private/web-files/') and path.endswith('.php')
                and not protected_path(path), 'HOST_PHP_ALLOWLIST_PATH')
        require(type(row['expected_bytes']) is int and 0 < row['expected_bytes'] <= 131072
                and row['expected_bytes'] == row['max_bytes'] and row['sha256'] is None
                and row['read_policy'] == 'READ_ONLY_IF_EXACT_HISTORICAL_SIZE_AND_FILE_GUARDS_PASS',
                'HOST_PHP_ALLOWLIST_CONTRACT')
        php[path] = row['expected_bytes']
    require(len(ui) == 104 and len(php) == 30
            and sum(r['bytes'] for r in ui.values()) == 2055935
            and sum(php.values()) == 142314, 'HOST_ALLOWLIST_BUDGET')
    require(not set(php) & {'private/web-files/' + p for p in ui}, 'HOST_ALLOWLIST_CLASS_COLLISION')
    return ui, php


def phase3_host_allowlist(inputs, full_source_raw, initial_php):
    raw = inputs['restoration/host-source-phase3-pinned-allowlist.json']
    require(len(raw) == 128654 and sha(raw) == HOST_PHASE3_ALLOWLIST_PIN, 'HOST_PHASE3_ALLOWLIST_PIN')
    require(len(full_source_raw) == 73843 and sha(full_source_raw) == FULL_SOURCE_PIN, 'HOST_PHASE3_FULL_MANIFEST_PIN')
    source = strict_json(full_source_raw, 'PHASE3_FULL_MANIFEST')
    require(source['schema'] == 'viksale.full-board-source-pins.v1' and len(source['files']) == 617,
            'HOST_PHASE3_FULL_MANIFEST_SHAPE')
    policy = strict_json(raw, 'HOST_PHASE3_ALLOWLIST')
    require(policy['schema'] == 'viksale.qa65.full-pin-phase3-allowlist.v1'
            and policy['test_root'] == '/home/c/cc131013/viksale-review-20261203'
            and policy['ui'] == [] and len(policy['php']) == 87, 'HOST_PHASE3_ALLOWLIST_SHAPE')
    gate = policy['manifest_gate']
    require(gate['path'] == 'config/source-pins.json' and gate['bytes'] == 73843
            and gate['sha256'] == FULL_SOURCE_PIN and gate['entries'] == 617, 'HOST_PHASE3_MANIFEST_GATE')
    require(policy['budget']['hard_total_source_bytes'] == HOST_PHASE3_BYTES
            and policy['budget']['per_file_max_bytes'] == 131072, 'HOST_PHASE3_BUDGET')
    result = {}
    excluded = {row['path'] for row in policy['excluded_portable_missing']}
    for row in policy['php']:
        path = safe_path(row['path'])
        require(path not in result and path not in initial_php and path not in excluded
                and path.startswith('private/') and not path.startswith('private/web-files/')
                and path.endswith('.php') and not protected_path(path), 'HOST_PHASE3_PATH')
        require(row['expected_bytes'] is None and row['max_bytes'] == 131072
                and re.fullmatch('[a-f0-9]{64}', row['sha256'])
                and row['sha256'] == source['files'].get(path)
                and row['source_pin_manifest_sha256'] == FULL_SOURCE_PIN,
                'HOST_PHASE3_EXACT_MANIFEST_PIN:' + path)
        result[path] = {'sha256': row['sha256'], 'max_bytes': row['max_bytes']}
    require(len(result) == 87, 'HOST_PHASE3_UNIQUE_COUNT')
    return result


def phase4_host_allowlist(inputs, full_source_raw, initial_php, phase3_php):
    raw = inputs['restoration/host-source-phase4-runtime-allowlist.json']
    require(len(raw) == 29167 and sha(raw) == HOST_PHASE4_ALLOWLIST_PIN, 'HOST_PHASE4_ALLOWLIST_PIN')
    require(len(full_source_raw) == 73843 and sha(full_source_raw) == FULL_SOURCE_PIN,
            'HOST_PHASE4_FULL_MANIFEST_PIN')
    source = strict_json(full_source_raw, 'PHASE4_FULL_MANIFEST')
    policy = strict_json(raw, 'HOST_PHASE4_ALLOWLIST')
    require(policy['schema'] == 'viksale.qa65.phase4-static-runtime-source-allowlist.v1'
            and policy['status'] == 'FIXED_READ_ONLY_SOURCE_LIST_READY'
            and policy['test_root'] == '/home/c/cc131013/viksale-review-20261203'
            and len(policy['files']) == 9, 'HOST_PHASE4_ALLOWLIST_SHAPE')
    gate = policy['manifest_gate']
    require(gate['path'] == 'config/source-pins.json' and gate['bytes'] == 73843
            and gate['sha256'] == FULL_SOURCE_PIN and gate['entries'] == 617,
            'HOST_PHASE4_MANIFEST_GATE')
    require(policy['budget']['hard_total_source_bytes'] == HOST_PHASE4_BYTES
            and policy['budget']['files'] == 9, 'HOST_PHASE4_BUDGET')
    excluded = {row['path'] for row in policy['excluded_from_active_runtime_capture']}
    require(len(excluded) == 8 and all(row['read_or_package_in_phase4'] is False
                                    for row in policy['excluded_from_active_runtime_capture']),
            'HOST_PHASE4_EXCLUSIONS')
    result = {}
    kinds = defaultdict(int)
    for row in policy['files']:
        path = safe_path(row['path'])
        source_key = safe_path(row['source_pin_key'])
        require(path not in result and path not in initial_php and path not in phase3_php
                and path not in excluded and not protected_path(path)
                and row['target_in_candidate'] == path and row['business_record_dump'] is False,
                'HOST_PHASE4_PATH')
        require(row['expected_bytes'] is None and re.fullmatch('[a-f0-9]{64}', row['sha256'])
                and row['sha256'] == source['files'].get(source_key), 'HOST_PHASE4_SOURCE_PIN:' + path)
        if row['kind'] == 'STATIC_RUNTIME_JSON':
            require(path.startswith('private/') and not path.startswith('private/web-files/')
                    and path.endswith('.json') and source_key == path and row['max_bytes'] == 1048576,
                    'HOST_PHASE4_JSON_PATH')
        else:
            require(row['kind'] == 'HTACCESS_ROUTING_SOURCE_REVIEW'
                    and path in {'private/.htaccess', 'public_html/.htaccess'}
                    and source_key == ('www/.htaccess' if path.startswith('public_html/') else path)
                    and row['max_bytes'] == 65536 and row['candidate_replacement_automatic'] is False,
                    'HOST_PHASE4_HTACCESS_PATH')
        kinds[row['kind']] += 1
        result[path] = {'sha256': row['sha256'], 'max_bytes': row['max_bytes'],
                        'source_pin_key': source_key, 'classification': row['classification']}
    require(kinds == {'STATIC_RUNTIME_JSON': 7, 'HTACCESS_ROUTING_SOURCE_REVIEW': 2},
            'HOST_PHASE4_KIND_COUNTS')
    return result, policy['excluded_from_active_runtime_capture']


def phase5_ui_policy(inputs, allowed_ui):
    raw = inputs['restoration/reviewed-ui-contact-policy-phase5.json']
    allowlist_raw = inputs['restoration/host-contact-diagnostic-allowlist.json']
    require(len(raw) == 5354 and sha(raw) == HOST_PHASE5_POLICY_PIN, 'HOST_PHASE5_POLICY_PIN')
    require(len(allowlist_raw) == 2559 and sha(allowlist_raw) == HOST_PHASE5_ALLOWLIST_PIN,
            'HOST_PHASE5_ALLOWLIST_PIN')
    policy = strict_json(raw, 'HOST_PHASE5_POLICY')
    allowlist = strict_json(allowlist_raw, 'HOST_PHASE5_ALLOWLIST')
    require(policy['schema'] == 'viksale.qa65.reviewed-ui-contact-policy/v1' and policy['phase'] == 5
            and policy['ui_allowlist_sha256'] == HOST_PHASE5_ALLOWLIST_PIN
            and allowlist['schema'] == 'viksale.qa65.contact-diagnostic-allowlist/v1'
            and allowlist['php'] == [] and policy['exact_ui'] == allowlist['ui']
            and len(policy['exact_ui']) == 7, 'HOST_PHASE5_POLICY_SHAPE')
    require(policy['base_public_contact_proof_sha256'] == allowlist['approved_public_contact_proof_sha256']
            and policy['source_and_output']['raw_source_bytes_preserved'] is True
            and policy['source_and_output']['exact_manifest_sha_and_size_required'] is True
            and policy['source_and_output']['other_secret_markers_unchanged'] is True
            and policy['source_and_output']['php_read_paths'] == []
            and policy['source_and_output']['network_or_application_execution'] is False,
            'HOST_PHASE5_SOURCE_SCOPE')
    result = {}
    for row in policy['exact_ui']:
        require(set(row) == {'path', 'bytes', 'sha256', 'access'}, 'HOST_PHASE5_UI_RECORD')
        path = safe_path(row['path'])
        require(path not in result and path in allowed_ui
                and {k: row[k] for k in ('bytes', 'sha256', 'access')} == allowed_ui[path],
                'HOST_PHASE5_UI_NOT_EXACT_INITIAL_PIN:' + path)
        result[path] = row
    require(sum(r['bytes'] for r in result.values()) == 357277, 'HOST_PHASE5_UI_BUDGET')
    return result, policy


def host_source_exports(inputs, web, full_source_raw):
    allowed_ui, allowed_php = initial_host_allowlist(inputs, web)
    phase3_php = phase3_host_allowlist(inputs, full_source_raw, allowed_php)
    phase4_resources, excluded_resources = phase4_host_allowlist(inputs, full_source_raw, allowed_php, phase3_php)
    phase5_ui, phase5_policy = phase5_ui_policy(inputs, allowed_ui)
    exports = sorted(path for path in inputs if path.startswith('host/') and path.endswith('.json'))
    receipt_paths = sorted(path for path in inputs if path.startswith('host-receipts/') and path.endswith('.json'))
    require(exports and receipt_paths, 'HOST_EXPORT_AND_RECEIPTS_REQUIRED')
    files, rows, export_provenance = {}, [], []
    for export_path in exports:
        raw = inputs[export_path]
        document = strict_json(raw, export_path)
        require(set(document) == {'schema', 'files'}
                and document['schema'] == 'viksale.qa65.host-source-export/v1'
                and isinstance(document['files'], list) and 0 < len(document['files']) <= HOST_MAX_FILES,
                'HOST_EXPORT_SHAPE:' + export_path)
        count_before = len(files)
        exported_bytes = 0
        for row in document['files']:
            require(set(row) == {'path', 'bytes', 'sha256', 'data_b64', 'source', 'pin_kind'}, 'HOST_SOURCE_ROW_SHAPE')
            path = safe_path(row['path'])
            require(path not in files, 'DUPLICATE_HOST_EXPORT_PATH:' + path)
            require(not protected_path(path) and type(row['bytes']) is int and 0 < row['bytes'] <= 2097152
                    and isinstance(row['sha256'], str) and re.fullmatch('[a-f0-9]{64}', row['sha256']),
                    'HOST_SOURCE_ROW_IDENTITY')
            require(row['source'] == 'timeweb-fixed-allowlist'
                    and isinstance(row['data_b64'], str)
                    and len(row['data_b64']) == 4 * ((row['bytes'] + 2) // 3), 'HOST_SOURCE_ROW_ENCODING')
            if path.startswith('private/web-files/'):
                relative = path[len('private/web-files/'):]
                require(relative in allowed_ui, 'HOST_UI_NOT_INITIAL_ALLOWLIST:' + path)
                expected = allowed_ui[relative]
                require(row['bytes'] == expected['bytes'] and row['sha256'] == expected['sha256']
                        and row['pin_kind'] == 'manifest-sha256', 'HOST_UI_MANIFEST_PIN:' + path)
                kind = 'private-ui-phase5' if relative in phase5_ui else 'private-ui'
                access = expected['access']
            elif path in allowed_php:
                require(path in allowed_php, 'HOST_PHP_NOT_INITIAL_ALLOWLIST:' + path)
                require(row['bytes'] == allowed_php[path]
                        and row['pin_kind'] == 'historical-size-current-source', 'HOST_PHP_SIZE_GUARD:' + path)
                kind = 'private-php'
                access = None
            elif path in phase3_php:
                expected = phase3_php[path]
                require(row['bytes'] <= expected['max_bytes'] and row['sha256'] == expected['sha256']
                        and row['pin_kind'] == 'full-source-manifest-sha256', 'HOST_PHASE3_SOURCE_PIN:' + path)
                kind = 'private-php-phase3'
                access = None
            else:
                require(path in phase4_resources, 'HOST_SOURCE_NOT_APPROVED_ALLOWLIST:' + path)
                expected = phase4_resources[path]
                require(row['bytes'] <= expected['max_bytes'] and row['sha256'] == expected['sha256']
                        and row['pin_kind'] == 'full-source-manifest-sha256', 'HOST_PHASE4_SOURCE_PIN:' + path)
                kind = 'runtime-resource-phase4'
                access = None
            body = base64.b64decode(row['data_b64'], validate=True)
            require(len(body) == row['bytes'] and sha(body) == row['sha256'], 'HOST_SOURCE_BYTES:' + path)
            files[path] = body
            exported_bytes += len(body)
            rows.append({'path': path, 'kind': kind, 'bytes': len(body), 'sha256': row['sha256'],
                         'access': access, 'export_input': export_path, 'export_sha256': sha(raw),
                         'claimed_source': row['source'], 'pin_kind': row['pin_kind'],
                         'source': 'sealed-host-export:' + export_path + ':' + path})
        export_provenance.append({'input': export_path, 'sha256': sha(raw),
                                  'files': len(files) - count_before, 'source_bytes': exported_bytes})
    initial_rows = [r for r in rows if r['kind'].startswith('private-ui') or r['kind'] == 'private-php']
    phase3_rows = [r for r in rows if r['kind'] == 'private-php-phase3']
    phase4_rows = [r for r in rows if r['kind'] == 'runtime-resource-phase4']
    phase5_rows = [r for r in rows if r['kind'] == 'private-ui-phase5']
    require(len(initial_rows) <= 134 and sum(r['bytes'] for r in initial_rows) <= HOST_INITIAL_BYTES,
            'HOST_INITIAL_EXPORT_BUDGET')
    require(len(phase3_rows) <= 87 and sum(r['bytes'] for r in phase3_rows) <= HOST_PHASE3_BYTES,
            'HOST_PHASE3_EXPORT_BUDGET')
    require(len(phase4_rows) <= 9 and sum(r['bytes'] for r in phase4_rows) <= HOST_PHASE4_BYTES,
            'HOST_PHASE4_EXPORT_BUDGET')
    require(len(phase5_rows) == 7 and sum(r['bytes'] for r in phase5_rows) == 357277,
            'HOST_PHASE5_EXACT_UI_EXPORTS')
    require(len(files) <= HOST_MAX_FILES and sum(len(b) for b in files.values()) <= HOST_MAX_BYTES,
            'HOST_EXPORT_TOTAL_BUDGET')
    receipts = []
    for path in receipt_paths:
        document = strict_json(inputs[path], path)
        require(document['schema'] == 'viksale.qa65.host-source-receipt/v1'
                and document['status'] == 'COMPLETE' and document['stable_and_source_read_only'] is True,
                'HOST_RECEIPT_STATUS:' + path)
        for flag in ('application_executed', 'sql_executed', 'http_executed',
                     'host_files_written', 'protected_config_db_accessed'):
            require(document.get(flag) is False, 'HOST_RECEIPT_WRITE_OR_UNKNOWN:' + flag)
        require(type(document['exported_files']) is int and 0 < document['exported_files'] <= HOST_MAX_FILES
                and type(document['exported_source_bytes']) is int
                and 0 < document['exported_source_bytes'] <= HOST_MAX_BYTES, 'HOST_RECEIPT_EXPORT_COUNTS')
        phase = document.get('phase', 1)
        require(type(phase) is int and phase in {1, 2, 3, 4, 5}, 'HOST_RECEIPT_UNKNOWN_PHASE')
        if phase == 3:
            require(document['source_manifest_sha256'] == FULL_SOURCE_PIN
                    and document['allowlist_sha256'] == HOST_PHASE3_ALLOWLIST_PIN, 'HOST_PHASE3_RECEIPT_PIN')
        elif phase == 4:
            require(document['source_manifest_sha256'] == FULL_SOURCE_PIN
                    and document['allowlist_sha256'] == HOST_PHASE4_ALLOWLIST_PIN
                    and document['selected_runtime_resources'] == 9
                    and document['selected_ui'] == 0 and document['selected_php'] == 0,
                    'HOST_PHASE4_RECEIPT_PIN')
        elif phase == 5:
            require(document['allowlist_sha256'] == HOST_PHASE5_ALLOWLIST_PIN
                    and document['reviewed_contact_policy_sha256'] == HOST_PHASE5_POLICY_PIN
                    and document['base_public_contact_proof_sha256'] == phase5_policy['base_public_contact_proof_sha256']
                    and document['every_contact_requires_reviewed_policy'] is True
                    and document['selected_ui'] == 7 and document['selected_php'] == 0
                    and document['skipped'] == [], 'HOST_PHASE5_RECEIPT_PIN')
        receipts.append({'input': path, 'sha256': sha(inputs[path]), 'receipt': document})
    require(sum(r['receipt']['exported_files'] for r in receipts) == len(files)
            and sum(r['receipt']['exported_source_bytes'] for r in receipts) == sum(len(b) for b in files.values()),
            'HOST_RECEIPT_TOTALS_DO_NOT_MATCH_EXPORTS')
    for phase, selected_rows in ((3, phase3_rows), (4, phase4_rows), (5, phase5_rows)):
        selected_receipts = [r['receipt'] for r in receipts if r['receipt'].get('phase') == phase]
        require(sum(r['exported_files'] for r in selected_receipts) == len(selected_rows)
                and sum(r['exported_source_bytes'] for r in selected_receipts) == sum(r['bytes'] for r in selected_rows),
                'HOST_PHASE' + str(phase) + '_RECEIPTS_DO_NOT_MATCH_EXPORTS')
    report = {'schema': 'viksale.qa65.host-source-assembly-provenance.v1',
              'status': 'SEALED_SOURCE_BYTES_VERIFIED', 'initial_allowlist_sha256': HOST_ALLOWLIST_PIN,
              'export_files': export_provenance, 'files': rows,
              'ui_sources': sum(r['kind'].startswith('private-ui') for r in rows),
              'php_sources': sum(r['kind'].startswith('private-php') for r in rows),
              'initial_php_sources': sum(r['kind'] == 'private-php' for r in rows),
              'phase3_php_sources': len(phase3_rows), 'phase3_allowlist_sha256': HOST_PHASE3_ALLOWLIST_PIN,
              'phase4_runtime_sources': len(phase4_rows), 'phase4_allowlist_sha256': HOST_PHASE4_ALLOWLIST_PIN,
              'phase5_ui_sources': len(phase5_rows), 'phase5_policy_sha256': HOST_PHASE5_POLICY_PIN,
              'phase5_allowlist_sha256': HOST_PHASE5_ALLOWLIST_PIN,
              'excluded_runtime_capture_sources': excluded_resources,
              'private_php_scope': 'Only initial30 exact historical-size paths and explicitly approved phase3 87 exact full-manifest-pinned paths; any other PHP is excluded.',
              'duplicate_export_paths': 0, 'host_contacted_by_builder': False,
              'receipt_scope': 'Read-only host observations are preserved from sealed inputs; this runner checks their structural flags/totals and source bytes, without re-performing host reads.'}
    return files, report, receipts


def reconcile_full_source_pins(raw, inputs, site, baseline, web, host_receipts):
    require(len(raw) == 73843 and sha(raw) == FULL_SOURCE_PIN, 'RECONCILE_ORIGINAL_MANIFEST_PIN')
    original = strict_json(raw, 'RECONCILE_ORIGINAL_MANIFEST')
    require(set(original) == {'schema', 'files'}
            and original['schema'] == 'viksale.full-board-source-pins.v1'
            and len(original['files']) == 617, 'RECONCILE_ORIGINAL_MANIFEST_SHAPE')
    proof_raw = inputs['restoration/wrapper-current-baseline.json']
    require(len(proof_raw) == 293 and sha(proof_raw) == WRAPPER_BASELINE_PROOF_PIN,
            'RECONCILE_WRAPPER_BASELINE_PROOF_PIN')
    proof = strict_json(proof_raw, 'WRAPPER_CURRENT_BASELINE')
    require(proof == {'path': DISPATCHER, 'bytes': 1378, 'sha256': BEFORE,
                      'qa63_before_matches': True, 'stable': True, 'read_only': True,
                      'php_sql_http_executed': False, 'protected_config_db_accessed': False},
            'RECONCILE_WRAPPER_BASELINE_PROOF')
    phase4 = [r for r in host_receipts if r['receipt'].get('phase') == 4]
    require(len(phase4) == 1 and phase4[0]['sha256'] == HOST_PHASE4_RECEIPT_PIN,
            'RECONCILE_PHASE4_OBSERVATION_PIN')
    require(phase4[0]['receipt']['skipped'] == [
        {'path': 'public_html/.htaccess', 'categories': ['EXPECTED_SOURCE_PIN_CHANGED'],
         'bytes': 5153, 'observed_sha256': HTACCESS_OBSERVED_PIN}],
        'RECONCILE_HTACCESS_READONLY_OBSERVATION')
    require('.htaccess' not in web['files'] and '__viksale_dispatch.php' not in web['files'],
            'RECONCILE_UNEXPECTED_PRIVATE_WEB_MAPPING')
    require(len(site['public_html/.htaccess']) == 5153
            and sha(site['public_html/.htaccess']) == HTACCESS_OBSERVED_PIN
            and baseline['public_html/.htaccess']['bytes'] == 5153
            and baseline['public_html/.htaccess']['sha256'] == HTACCESS_OBSERVED_PIN,
            'RECONCILE_HTACCESS_CANDIDATE_AND_SNAPSHOT_PIN')
    require(baseline[DISPATCHER]['bytes'] == 1378 and baseline[DISPATCHER]['sha256'] == BEFORE
            and len(site[DISPATCHER]) == 1530 and sha(site[DISPATCHER]) == AFTER,
            'RECONCILE_WRAPPER_BEFORE_AND_REVIEWED_AFTER')
    changes = {
        'www/.htaccess': ('d726490c289a2f5af91e146f4731faf2abb32bd4e1174eb4cef399d288b8be82',
                         HTACCESS_OBSERVED_PIN),
        'www/__viksale_dispatch.php': ('da4602f886bd42fc253a271404bc99cac7aae5f6b7b12cecc1a283160b7d53bf',
                                      AFTER),
    }
    replacements = []
    for key, (old, new) in changes.items():
        require(original['files'].get(key) == old, 'RECONCILE_ORIGINAL_KEY_PIN:' + key)
        pattern = rb'"' + re.escape(key.encode('ascii')) + rb'"\s*:\s*"([a-f0-9]{64})"'
        matches = list(re.finditer(pattern, raw))
        require(len(matches) == 1 and matches[0].group(1) == old.encode('ascii'),
                'RECONCILE_UNIQUE_RAW_VALUE:' + key)
        start, end = matches[0].span(1)
        require(end - start == 64, 'RECONCILE_EXACT_SHA_SPAN')
        replacements.append((start, end, new.encode('ascii'), key))
    parts, cursor = [], 0
    for start, end, new, _ in sorted(replacements):
        require(start >= cursor, 'RECONCILE_NONOVERLAPPING_VALUES')
        parts.extend((raw[cursor:start], new))
        cursor = end
    parts.append(raw[cursor:])
    updated = b''.join(parts)
    require(len(updated) == len(raw) == 73843 and sha(updated) == RECONCILED_FULL_SOURCE_PIN,
            'RECONCILE_INDEPENDENT_EXPECTED_MANIFEST_PIN')
    original_mask, updated_mask = bytearray(raw), bytearray(updated)
    for start, end, _, _ in replacements:
        original_mask[start:end] = updated_mask[start:end] = b'\x00' * 64
    require(original_mask == updated_mask, 'RECONCILE_BYTES_OUTSIDE_TWO_SHA_VALUES_CHANGED')
    candidate = strict_json(updated, 'RECONCILED_FULL_MANIFEST')
    require(set(candidate) == set(original) and candidate['schema'] == original['schema']
            and set(candidate['files']) == set(original['files']), 'RECONCILE_MANIFEST_KEYS_CHANGED')
    semantic_changed = sorted(key for key in original['files']
                              if original['files'][key] != candidate['files'][key])
    require(semantic_changed == sorted(changes)
            and all(candidate['files'][key] == new for key, (_, new) in changes.items())
            and sum(candidate['files'][key] == old for key, old in original['files'].items()) == 615,
            'RECONCILE_EXACT_TWO_SEMANTIC_CHANGES')
    receipt = {
        'schema': 'viksale.qa65.explicit-source-pin-reconciliation.v1',
        'status': 'TWO_APPROVED_VALUES_RECONSTRUCTED',
        'scope': 'Isolated candidate only; root explicitly authorized these two source-pin corrections.',
        'original_manifest_bytes': len(raw), 'original_manifest_sha256': FULL_SOURCE_PIN,
        'candidate_manifest_bytes': len(updated), 'candidate_manifest_sha256': sha(updated),
        'independent_expected_candidate_sha256': RECONCILED_FULL_SOURCE_PIN,
        'semantic_changed_keys': semantic_changed, 'semantic_changed_key_count': 2,
        'unchanged_pin_count': 615, 'raw_sha_value_spans': 2, 'bytes_per_sha_span': 64,
        'bytes_outside_two_sha_values_identical': True, 'json_reserialized': False,
        'pins_regenerated': False, 'public_htaccess_bytes_changed': False,
        'changes': [{'source_name': key, 'before_sha256': old, 'after_sha256': new}
                    for key, (old, new) in changes.items()],
        'prerequisites': {'wrapper_live_before': proof, 'wrapper_proof_sha256': sha(proof_raw),
                          'htaccess_phase4_receipt_sha256': phase4[0]['sha256'],
                          'htaccess_live_and_snapshot_sha256': HTACCESS_OBSERVED_PIN,
                          'candidate_wrapper_reviewed_after_sha256': AFTER,
                          'source_bytes_asserted_before_reconciliation': True},
        'rollback': {'path': 'rollback/config/source-pins.json', 'bytes': len(raw), 'sha256': FULL_SOURCE_PIN},
        'original_evidence': 'evidence/ORIGINAL-SOURCE-PINS.json',
        'host_written': False, 'application_sql_or_http_executed': False,
        'runtime_acceptance': 'NOT_RUN',
    }
    return updated, receipt


def full_source_pin_comparison(raw, site, baseline, web, excluded_resources, reconciliation=None):
    expected_pin = FULL_SOURCE_PIN if reconciliation is None else RECONCILED_FULL_SOURCE_PIN
    require(len(raw) == 73843 and sha(raw) == expected_pin, 'FULL_SOURCE_MANIFEST_PIN')
    document = strict_json(raw, 'FULL_SOURCE_MANIFEST')
    require(set(document) == {'schema', 'files'}
            and document['schema'] == 'viksale.full-board-source-pins.v1'
            and len(document['files']) == 617, 'FULL_SOURCE_MANIFEST_SHAPE')
    exclusions = {row['path']: row for row in excluded_resources}
    require(len(exclusions) == 8 and all(row['read_or_package_in_phase4'] is False
                                      and row['sha256'] == document['files'].get(path)
                                      for path, row in exclusions.items()), 'FULL_SOURCE_EXCLUSION_PINS')
    matched, missing, mismatched, host_only, intentionally_omitted = [], [], [], [], []
    counts = {'private': 0, 'www': 0}
    for name, pin in document['files'].items():
        safe_path(name)
        require(re.fullmatch(r'(?:www|private)/[A-Za-z0-9_./-]+', name)
                and '..' not in name and not protected_path(name)
                and re.fullmatch('[a-f0-9]{64}', pin), 'FULL_SOURCE_MANIFEST_RECORD')
        prefix, relative = name.split('/', 1)
        counts[prefix] += 1
        if name in HOST_ONLY_SOURCE_NAMES:
            target = 'public_html/' + relative
            require(target not in site, 'HOST_ONLY_CONFIGURATION_IN_CANDIDATE:' + name)
            host_only.append({'source_name': name, 'resolved_target': target, 'manifest_sha256': pin,
                              'classification': 'HOST_ONLY_CONFIGURATION_NOT_CAPTURED',
                              'content_or_metadata_lookup': False, 'values_generated': False})
            continue
        if prefix == 'www':
            target = ('private/web-files/' if relative in web['files'] else 'public_html/') + relative
        else:
            target = name
        row = {'source_name': name, 'resolved_target': target, 'manifest_sha256': pin}
        if name in exclusions:
            require(target not in site, 'INTENTIONALLY_UNSELECTED_RESOURCE_IN_CANDIDATE:' + name)
            intentionally_omitted.append({**row, 'classification': exclusions[name]['classification'],
                                          'contents_read_or_packaged': False,
                                          'runtime_blocker_asserted': False})
        elif target not in site:
            missing.append(row)
        elif sha(site[target]) == pin:
            matched.append(row)
        else:
            mismatched.append({**row, 'candidate_sha256': sha(site[target]),
                               'baseline_sha256': baseline.get(target, {}).get('sha256'),
                               'guest_patch_target': target == DISPATCHER})
    require(counts == {'private': 152, 'www': 465}, 'FULL_SOURCE_MANIFEST_PREFIX_COUNTS')
    private_php_names = {name for name in document['files'] if name.startswith('private/') and name.endswith('.php')}
    private_php_matched = sum(row['source_name'] in private_php_names for row in matched)
    require(len(private_php_names) == 136 and len(host_only) == 2 and len(intentionally_omitted) == 8
            and len(matched) + len(missing) + len(mismatched) + len(host_only) + len(intentionally_omitted) == 617,
            'FULL_SOURCE_CLASSIFICATION_COUNTS')
    return {'schema': 'viksale.qa65.full-source-pin-comparison.v1',
            'status': 'MATCHED_SELECTED_SOURCE_BYTES_WITH_EXCLUSIONS' if not missing and not mismatched else 'OPEN_MISSING_OR_MISMATCHED',
            'manifest_bytes': len(raw), 'manifest_sha256': sha(raw), 'entries': 617,
            'original_manifest_sha256': FULL_SOURCE_PIN,
            'manifest_preserved_exactly': reconciliation is None,
            'pins_regenerated': False, 'explicitly_reconciled_pin_count': 0 if reconciliation is None else 2,
            'resolution_basis': 'Reviewed native vsFullBoardSourcePath: www entries known to private-web manifest resolve to private/web-files, remaining www to public_html, private unchanged.',
            'matched_count': len(matched), 'missing_count': len(missing), 'mismatch_count': len(mismatched),
            'host_only_count': len(host_only), 'intentionally_omitted_count': len(intentionally_omitted),
            'private_php_expected': len(private_php_names), 'private_php_matched': private_php_matched,
            'matched': matched, 'missing': missing, 'mismatched': mismatched,
            'host_only': host_only, 'intentionally_omitted': intentionally_omitted,
            'runtime_verified': False,
            'limit': 'Structural candidate-byte comparison only. The original manifest is preserved in rollback/evidence; exactly two approved SHA values are reconciled for the isolated candidate. Any other mismatch remains open, never automatically repinned.'}


def dependency_scope_review(inputs, missing):
    raw = inputs['restoration/restored-dependency-analysis-after-phase3.json']
    require(len(raw) == 649594 and sha(raw) == DEPENDENCY_ANALYSIS_PIN, 'DEPENDENCY_ANALYSIS_PIN')
    document = strict_json(raw, 'DEPENDENCY_ANALYSIS')
    require(document['schema'] == 'viksale.qa65.restored-dependency-inventory.v1'
            and document['status'] == 'STATIC_INVENTORY_WITH_LIMITS'
            and document['runtime_completeness_confirmed'] is False,
            'DEPENDENCY_ANALYSIS_SCOPE')
    for operation in ('php_execution', 'site_changes', 'sql', 'http', 'host_calls'):
        require(document['operations'][operation] == 0, 'DEPENDENCY_REVIEW_OPERATION')
    portable = {row['path']: row for row in document['missing_paths']}
    require(len(portable) == 7 and len(missing) == 7 and {row['path'] for row in missing} == set(portable)
            and all(row['classification'] == 'PORTABLE_ALTERNATIVE_REFERENCE'
                    and row['global_site_blocker_asserted'] is False for row in portable.values()),
            'DEPENDENCY_REMAINDER_NOT_EXACT_SEVEN_PORTABLE_PATHS')
    require(len(document['dynamic_unknown']) == document['summary']['dynamic_unknown_sites'] == 22
            and document['summary']['scanned_private_php_sources'] == 136
            and document['summary']['new_unique_missing_paths'] == 0, 'DEPENDENCY_REVIEW_COUNTS')
    return {'schema': 'viksale.qa65.dependency-scope-review.v1',
            'source_analysis_sha256': sha(raw), 'source_analysis_bytes': len(raw),
            'known_required_paths_missing': len(missing), 'portable_alternative_only_missing': 7,
            'unexpected_known_required_paths_missing': 0,
            'portable_paths': [{'path': path, 'classification': row['classification'],
                                'hosted_runtime_blocker_asserted': False} for path, row in sorted(portable.items())],
            'dynamic_include_sites': document['dynamic_unknown'], 'dynamic_include_site_count': 22,
            'dynamic_analysis_recomputed_in_this_run': False,
            'basis': 'Pinned prior static PHP source inventory; the candidate independently has all136 full-manifest private PHP source pins.',
            'runtime_completeness_confirmed': False, 'actual_host_acceptance': 'NOT_RUN',
            'limit': 'Seven portable-variant files are not current hosted blockers. Dynamic includes, enabled routes, host-only values, schema and runtime behavior still need acceptance.'}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    head_check = subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], env=ENV, stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    require(head_check.returncode == 0, 'CHECKOUT_HEAD_UNAVAILABLE')
    checkout_head = head_check.stdout.decode('ascii').strip()
    require(re.fullmatch('[a-f0-9]{40}', checkout_head), 'CHECKOUT_HEAD_FORMAT')
    input_path = ROOT / 'qa65-inputs.zip'
    input_bytes = input_path.read_bytes()
    require(0 < len(input_bytes) <= INPUT_LIMIT, 'INPUT_BUNDLE_SIZE')
    require(sha(input_bytes) == os.environ['QA65_INPUTS_SHA256'], 'INPUT_BUNDLE_PIN')
    inputs = {}
    for path, body, _ in zip_entries(input_bytes, INPUT_LIMIT):
        require(body is not None, 'PROTECTED_INPUT')
        inputs[path] = body
    require('review/assemble_site_v2.py' in inputs, 'V2_REVIEW_SOURCE_REQUIRED')
    require(inputs['review/assemble_site_v2.py'].replace(b'\r\n', b'\n')
            == Path(__file__).read_bytes().replace(b'\r\n', b'\n'), 'EXECUTED_V2_SOURCE_PIN')
    pins = json.loads(inputs['board/source-pins.json'])
    requirements = json.loads(inputs['restoration/known-required-paths.json'])
    web_raw = inputs['restoration/private-web-files.json']
    require(len(web_raw) == 68591 and sha(web_raw) == PRIVATE_WEB_PIN, 'PRIVATE_WEB_MANIFEST_PIN')
    web = json.loads(web_raw)
    require(set(web) == {'schema', 'files'} and web['schema'] == 'viksale.private-web-files.v1' and len(web['files']) == 345, 'PRIVATE_WEB_MANIFEST_SHAPE')
    p55_files, p55_receipt, p55_inventory_raw = clean_p55_source(inputs)
    full_source_raw = inputs['restoration/full-source-pins.json']
    require(len(full_source_raw) == 73843 and sha(full_source_raw) == FULL_SOURCE_PIN, 'FULL_SOURCE_MANIFEST_PIN')
    host_files, host_provenance, host_receipts = host_source_exports(inputs, web, full_source_raw)
    # Raw QA58 remains a reference in the private snapshot. This revision only
    # consumes its reviewed clean136 source component, not historical evidence.
    archives = {kind: repository_archive(kind) for kind in ('public', 'server')}
    site, origins, pool, duplicates, omitted = {}, {}, {}, [], []

    def remember(body, origin):
        digest = sha(body)
        if digest not in pool:
            pool[digest] = (body, origin)

    def add(path, body, origin):
        safe_path(path)
        require(not protected_path(path), 'PROTECTED_TARGET')
        if path in site:
            require(site[path] == body, 'SOURCE_CONFLICT:' + path)
            duplicates.append({'path': path, 'existing': origins[path], 'same_bytes_from': origin})
        else:
            site[path] = body
            origins[path] = origin
        remember(body, origin)

    public_entries = list(zip_entries(archives['public']))
    require(len(public_entries) == 2631, 'PUBLIC_ENTRY_COUNT')
    for member, body, _ in public_entries:
        prefix = 'viksale-review-20261203/'
        require(member.startswith(prefix + 'public_html/'), 'PUBLIC_MEMBER_ROOT')
        target = member[len(prefix):]
        if body is None:
            omitted.append({'path': target, 'reason': 'HOST_ONLY_OR_PROTECTED_FILE_NOT_READ'})
            continue
        add(target, body, 'snapshot-public:' + member)
    server_entries = list(zip_entries(archives['server'], 2000000))
    require(len(server_entries) == 13, 'SERVER_ENTRY_COUNT')
    for member, body, _ in server_entries:
        require(member.startswith('hosting/') and member.endswith('.php') and body is not None, 'SERVER_MEMBER')
        add('private/' + member, body, 'snapshot-server:' + member)
    require(pins['source_count'] == len(pins['baseline_files']) == 23, 'BASELINE_COUNT')
    for row in pins['baseline_files']:
        path = row['path']
        body = inputs['board/baseline/' + path]
        require(len(body) == row['bytes'] and sha(body) == row['sha256'], 'BASELINE_PIN:' + path)
        add(path, body, 'qa63-pinned23:' + path)
    baseline_count = len(site)
    baseline_sources = {p: {'bytes': len(b), 'sha256': sha(b), 'source': origins[p]} for p, b in sorted(site.items())}

    # Inspect already-approved nested archives only as a content pool. Never execute them.
    nested_skipped = []
    nested_bytes = 0
    nested_candidates = [(path, body) for path, body in sorted(site.items()) if path.lower().endswith('.zip')]
    for path, body in nested_candidates:
        # Source ZIPs remain available in the pinned backup branch. Do not publish
        # opaque archives in the active webroot or reintroduce a skipped secret member.
        del site[path]
        del origins[path]
        pool.pop(sha(body), None)
        omitted.append({'path': path, 'reason': 'SOURCE_ZIP_NOT_INCLUDED_IN_ACTIVE_WEBROOT', 'source_preserved_in_snapshot': True})
        try:
            for member, content, length in zip_entries(body, 200000000):
                if content is None:
                    continue
                if member.lower().endswith('.zip'):
                    nested_skipped.append({'path': path + '!' + member, 'reason': 'DEEPER_ARCHIVE_NOT_COPIED_OR_USED'})
                    continue
                nested_bytes += length
                require(nested_bytes <= 500000000, 'NESTED_TOTAL_LIMIT')
                remember(content, 'nested-snapshot:' + path + '!' + member)
        except (RuntimeError, zipfile.BadZipFile, NotImplementedError) as exc:
            nested_skipped.append({'path': path, 'reason': str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__})

    # The P55 source stays a separate component. Its exact bytes may satisfy a
    # private UI manifest hash, without transplanting its runtime into this site.
    for path, body in sorted(p55_files.items()):
        remember(body, 'p55-clean-source:' + path)
    host_rows = {row['path']: row for row in host_provenance['files']}
    for path, body in sorted(host_files.items()):
        row = host_rows[path]
        if row['kind'].startswith('private-php') or row['kind'] == 'runtime-resource-phase4':
            add(path, body, row['source'])
        else:
            # UI targets are written only by the exact manifest loop below,
            # retaining its access classification and private location.
            if path in site:
                require(site[path] == body, 'HOST_UI_EXISTING_TARGET_CONFLICT:' + path)
            remember(body, row['source'])
    ui_found, ui_missing = [], []
    for path, record in web['files'].items():
        safe_path(path)
        require(set(record) == {'access', 'bytes', 'sha256'} and type(record['bytes']) is int and re.fullmatch('[a-f0-9]{64}', record['sha256']) and re.fullmatch('[A-Z_]{1,48}', record['access']), 'UI_RECORD')
        found = pool.get(record['sha256'])
        if found is None:
            ui_missing.append({'path': path, **record})
            continue
        body, origin = found
        require(len(body) == record['bytes'], 'UI_SIZE')
        target = 'private/web-files/' + path
        add(target, body, origin)
        ui_found.append({'path': path, 'target': target, 'access': record['access'], 'bytes': len(body), 'sha256': record['sha256'], 'source': origin})
    require(len(ui_found) == 345 and not ui_missing, 'FINAL_PRIVATE_UI_NOT_COMPLETE_345')
    add('config/private-web-files.json', web_raw, 'qa65-readonly-verified-structural-manifest')
    require(sha(site[DISPATCHER]) == BEFORE and len(site[DISPATCHER]) == 1378, 'DISPATCHER_BASELINE')
    after = inputs['board/overlay/' + DISPATCHER]
    reverse = inputs['board/rollback/' + DISPATCHER]
    require(sha(after) == AFTER and len(after) == 1530 and reverse == site[DISPATCHER], 'PATCH_OR_ROLLBACK_PIN')
    site[DISPATCHER] = after
    origins[DISPATCHER] = 'qa63-verified-guest-patch'
    original_pin_comparison = full_source_pin_comparison(
        full_source_raw, site, baseline_sources, web, host_provenance['excluded_runtime_capture_sources'])
    reconciled_source_raw, reconciliation_receipt = reconcile_full_source_pins(
        full_source_raw, inputs, site, baseline_sources, web, host_receipts)
    add('config/source-pins.json', reconciled_source_raw, 'qa65-explicit-two-value-source-pin-reconciliation')
    full_pin_comparison = full_source_pin_comparison(
        reconciled_source_raw, site, baseline_sources, web,
        host_provenance['excluded_runtime_capture_sources'], reconciliation_receipt)
    require(full_pin_comparison['matched_count'] == 607
            and full_pin_comparison['host_only_count'] == 2
            and full_pin_comparison['intentionally_omitted_count'] == 8
            and full_pin_comparison['missing_count'] == 0 and full_pin_comparison['mismatch_count'] == 0
            and full_pin_comparison['private_php_matched'] == 136,
            'FINAL_SOURCE_PIN_CLASSIFICATION_NOT_607_2_8')
    missing, present = [], []
    candidates_by_name = defaultdict(list)
    for digest, (body, origin) in pool.items():
        candidates_by_name[origin.rsplit('/', 1)[-1]].append({'source': origin, 'bytes': len(body), 'sha256': digest})
    for row in requirements['missing_private_paths']:
        if row['path'] in site:
            present.append({'path': row['path'], 'source': origins[row['path']]})
        else:
            missing.append({**row, 'same_basename_candidates_not_applied': candidates_by_name.get(PurePosixPath(row['path']).name, [])[:20]})
    dependency_review = dependency_scope_review(inputs, missing)

    definite_secrets = [rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----', rb'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b', rb'\bAKIA[0-9A-Z]{16}\b']
    findings = []
    for path, body in site.items():
        if PurePosixPath(path).suffix.lower() in {'.php', '.js', '.json', '.html', '.htm', '.md', '.txt', '.ini', '.conf', '.sql', '.env'}:
            for index, pattern in enumerate(definite_secrets):
                if re.search(pattern, body):
                    findings.append({'path': path, 'category': index})
    for path, body in p55_files.items():
        if PurePosixPath(path).suffix.lower() in {'.php', '.js', '.json', '.html', '.htm', '.md', '.txt', '.ini', '.conf'}:
            for index, pattern in enumerate(definite_secrets):
                if re.search(pattern, body):
                    findings.append({'path': 'components/p55-p59/source/' + path, 'category': index})
    if findings:
        (OUT / 'SOURCE-SCAN-FINDINGS.json').write_text(json.dumps(findings, indent=2) + '\n', encoding='utf-8')
    require(not findings, 'SOURCE_REQUIRES_PRIVATE_REVIEW')
    receipt = {
        'schema': 'viksale.qa65.site-build-result.v2',
        'status': 'ASSEMBLED_WITH_OPEN_REQUIREMENTS',
        'source_snapshot_commit': SNAPSHOT,
        'workflow_commit': checkout_head,
        'archives': {k: {'name': ARCHIVES[k][0], 'bytes': ARCHIVES[k][1], 'sha256': ARCHIVES[k][2]}
                     for k in archives},
        'inputs_sha256': sha(input_bytes),
        'assembler_source_sha256': sha(inputs['review/assemble_site_v2.py']),
        'assembler_revision': 2,
        'executed_source_matches_review_after_only_crlf_normalization': True,
        'public_archive_files': len(public_entries), 'server_archive_files': len(server_entries),
        'pinned_board_sources': 23, 'baseline_unique_files': baseline_count,
        'same_byte_duplicate_count': len(duplicates), 'site_files': len(site),
        'guest_patch': {'changed_paths': [DISPATCHER], 'before_sha256': BEFORE, 'after_sha256': AFTER, 'reverse_exact': True},
        'private_web': {'manifest_bytes': len(web_raw), 'manifest_sha256': PRIVATE_WEB_PIN, 'expected': 345, 'recovered': len(ui_found), 'missing': len(ui_missing), 'reader_unchanged': True, 'new_resources_outside_webroot': True,
                        'recovered_from_clean_p55_pool': sum(r['source'].startswith('p55-clean-source:') for r in ui_found),
                        'recovered_from_host_pool': sum(r['source'].startswith('sealed-host-export:') for r in ui_found),
                        'routing_and_access_runtime_tested': False},
        'full_source_pins': {'manifest_bytes': len(reconciled_source_raw), 'manifest_sha256': sha(reconciled_source_raw), 'entries': 617,
                             'original_manifest_sha256': FULL_SOURCE_PIN,
                             'matched': full_pin_comparison['matched_count'], 'missing': full_pin_comparison['missing_count'],
                             'mismatched': full_pin_comparison['mismatch_count'],
                             'host_only_configurations': full_pin_comparison['host_only_count'],
                             'intentionally_omitted_resources': full_pin_comparison['intentionally_omitted_count'],
                             'private_php_expected': full_pin_comparison['private_php_expected'],
                             'private_php_matched': full_pin_comparison['private_php_matched'],
                             'original_preserved_exactly_in_rollback_and_evidence': True,
                             'explicitly_reconciled_pin_count': 2, 'other615_pins_and_bytes_unchanged': True,
                             'pins_regenerated': False, 'runtime_verified': False},
        'source_pin_reconciliation': reconciliation_receipt,
        'host_sources': {'export_files': len(host_provenance['export_files']), 'ui': host_provenance['ui_sources'],
                         'php': host_provenance['php_sources'], 'source_bytes': sum(len(b) for b in host_files.values()),
                         'initial_php_sources': host_provenance['initial_php_sources'],
                         'phase3_php_sources': host_provenance['phase3_php_sources'],
                         'phase4_runtime_resources': host_provenance['phase4_runtime_sources'],
                         'phase5_ui_sources': host_provenance['phase5_ui_sources'],
                         'approved_phase_allowlists_only': True,
                         'receipt_count': len(host_receipts), 'runner_contacted_host': False},
        'private_dependency_targets_missing': len(missing),
        'private_dependency_targets_recovered': len(present),
        'private_dependency_count_scope': 'The exact remaining seven known-required paths are portable-variant alternatives, not current hosted blockers. Dynamic runtime closure is not asserted.',
        'portable_alternative_only_missing': dependency_review['portable_alternative_only_missing'],
        'unexpected_known_required_paths_missing': dependency_review['unexpected_known_required_paths_missing'],
        'dynamic_include_sites_pending_runtime_review': dependency_review['dynamic_include_site_count'],
        'dependency_scope': dependency_review,
        'qa58': {'original_archive_repackaged': False, 'retained_in_private_snapshot': True,
                 'original_archive_read_in_this_run': False,
                 'original_archive_reference': {'commit': SNAPSHOT, 'path': SNAPSHOT_DIR + ARCHIVES['qa58'][0],
                                                'bytes': ARCHIVES['qa58'][1], 'sha256': ARCHIVES['qa58'][2]},
                 'clean_source_136_included_as_component': True, 'active_webroot_overlay': False, 'sql_executed': False},
        'p55_source_component': p55_receipt,
        'protected_or_host_only_omissions': omitted,
        'nested_archive_scans': len(nested_candidates), 'nested_skipped': nested_skipped,
        'secret_scan': {'definite_pattern_findings': findings, 'scope': 'bounded text-pattern scan plus approved snapshot and reviewed exact inputs; not proof about all possible personal data'},
        'runtime': {'application_executed': False, 'database_connections': 0, 'site_http_calls': 0, 'mail_or_external_messages': 0, 'deployed': False, 'host_credential_files_added': False, 'configuration_values_generated': False},
        'historical_http': {'run_id': 47440387932, 'head_sha': 'ee9ebff2e6bd65092260cda64d95d589817ffaa2', 'result': 'PASS_ISOLATED_SYNTHETIC_ENVIRONMENT', 'rerun': False},
        'production_ready': False,
        'open_requirements': ['Review 22 dynamic include sites and actual enabled-route reachability',
                              'Validate private resource routing and runtime access',
                              'Host-only configuration and mail/security readiness', 'Schema compatibility',
                              'Separately authorized server deployment and actual runtime acceptance'],
    }
    payload = {'site/' + p: b for p, b in site.items()}
    payload['rollback/' + DISPATCHER] = reverse
    payload['rollback/config/source-pins.json'] = full_source_raw
    payload['evidence/ORIGINAL-SOURCE-PINS.json'] = full_source_raw
    (OUT / 'ORIGINAL-SOURCE-PINS.json').write_bytes(full_source_raw)
    for path, body in sorted(p55_files.items()):
        payload['components/p55-p59/source/' + path] = body
    payload['components/p55-p59/SOURCE-136-INVENTORY.json'] = p55_inventory_raw
    for path, body in inputs.items():
        if path.startswith('host-receipts/') and path.endswith('.json'):
            payload['evidence/' + path] = body
    for path, body in inputs.items():
        if path.startswith('review/'):
            payload[path] = body
    for path in ('restoration/host-source-phase4-runtime-allowlist.json',
                 'restoration/reviewed-ui-contact-policy-phase5.json',
                 'restoration/host-contact-diagnostic-allowlist.json',
                 'restoration/wrapper-current-baseline.json',
                 'restoration/restored-dependency-analysis-after-phase3.json'):
        payload['evidence/approved-inputs/' + PurePosixPath(path).name] = inputs[path]
    evidence = {'BUILD-RESULT.json': receipt, 'BASELINE-SOURCES.json': baseline_sources, 'MERGE-DUPLICATES.json': duplicates,
                'PRIVATE-WEB-RECOVERED.json': ui_found, 'PRIVATE-WEB-MISSING.json': ui_missing,
                'PRIVATE-DEPENDENCIES-MISSING.json': missing, 'PRIVATE-DEPENDENCIES-RECOVERED.json': present,
                'HOST-SOURCE-PROVENANCE.json': host_provenance, 'HOST-READONLY-RECEIPTS.json': host_receipts,
                'FULL-SOURCE-PIN-COMPARISON-ORIGINAL.json': original_pin_comparison,
                'FULL-SOURCE-PIN-COMPARISON.json': full_pin_comparison,
                'SOURCE-PIN-RECONCILIATION.json': reconciliation_receipt,
                'DEPENDENCY-SCOPE-REVIEW.json': dependency_review, 'P55-SOURCE-VERIFICATION.json': p55_receipt}
    for name, obj in evidence.items():
        raw = (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        payload['evidence/' + name] = raw
        (OUT / name).write_bytes(raw)
    handoff = f'''# ВикСейл — сборка QA65, версия 2

## 1. Собранные исходники

В отдельном кандидате {len(site)} файлов сайта. Основа — snapshot {SNAPSHOT}: {len(public_entries)} файлов webroot, 13 серверных PHP и 23 закреплённых исходника Доски. Восстановлены все {len(ui_found)} из 345 UI-ресурсов в private/web-files/ и все {full_pin_comparison['private_php_matched']} из 136 private PHP полного манифеста. Из разрешённых запечатанных экспортов получены {host_provenance['ui_sources']} UI, {host_provenance['php_sources']} PHP и {host_provenance['phase4_runtime_sources']} статических runtime-ресурсов. Runner проверил их байты и квитанции, сам к хосту не обращался.

## 2. Два исправленных пина и точный откат

В изолированной копии применён ранее проверенный гостевой wrapper. В config/source-pins.json изменены ровно два SHA-256: www/.htaccess сопоставлен с подтверждёнными байтами live/snapshot, www/__viksale_dispatch.php — с проверенным патчем. Байтам самого .htaccess изменение не потребовалось. Остальные 615 значений и все байты вне двух SHA сохранены.

Исходный манифест {FULL_SOURCE_PIN} лежит побайтно в rollback/config/source-pins.json и evidence/ORIGINAL-SOURCE-PINS.json; новый SHA — {sha(reconciled_source_raw)}. Исходный wrapper также сохранён в rollback/. Доказательства: evidence/SOURCE-PIN-RECONCILIATION.json. На сервер эти изменения не применены.

## 3. Полнота выбранного состава

После исправления двух значений полный манифест разделяется на {full_pin_comparison['matched_count']} точных совпадений, {full_pin_comparison['host_only_count']} host-only конфигурации и {full_pin_comparison['intentionally_omitted_count']} намеренно не выбранных ресурсов. Иных пропусков: {full_pin_comparison['missing_count']}; несовпадений: {full_pin_comparison['mismatch_count']}. Подробности — evidence/FULL-SOURCE-PIN-COMPARISON.json.

Две конфигурации — www/config/database.php и www/config/public.php: их значения не извлекались и не создавались. Ещё восемь ресурсов — шесть JSON локального loopback fixture, README и возможный travel import seed. Они перечислены отдельно с основанием исключения. Семь файлов из прежнего known-required-paths относятся к альтернативному portable-варианту; они не обозначены блокерами текущего hosted-контура.

## 4. П55 и П59

Компонент из 136 точных исходников находится отдельно в components/p55-p59/source/. Проверены чистый ZIP, каждый файл и tree SHA. На основной магазин он не наложен. QA33/QA55 остаются приватными исходными архивами; их исходная optional-проверка в Actions не повторялась. QA58 сохранён в закрытой резервной ветке. Миграции и операции с заказами не выполнялись; совместимость схемы и приёмка П55/П59 на Timeweb остаются отдельным этапом.

## 5. Что подтверждено и что открыто

Эта сборка проверяет состав, точные исходники, безопасное объединение, пины, откат и целостность ZIP. Приложение PHP, SQL, HTTP и отправка сообщений здесь не выполнялись. Успешный прежний HTTP-прогон QA63 не повторялся и не считается проверкой этой полной копии.

Статический анализ оставляет {dependency_review['dynamic_include_site_count']} мест динамического подключения PHP и проверку реально включённых маршрутов. Требуются приёмка маршрутизации и доступа к ресурсам, совместимость схемы и существующей host-only конфигурации, работа входа и доставки сообщений. Значения реквизитов, записи БД, сеансы и журналы в комплект не добавлены; новые ключи или подключения к БД не создавались. Статус: ASSEMBLED_WITH_OPEN_REQUIREMENTS.

## 6. Следующий шаг

Проверять собранный кандидат в изолированном контуре через штатный workflow, фиксируя коммит, артефакты и фактический результат каждого нового сценария. Публикация и конкретные изменения Timeweb требуют отдельного поручения; текущая работа на хосте ограничена чтением.
'''
    payload['HANDOFF.md'] = handoff.encode('utf-8')
    (OUT / 'HANDOFF.md').write_text(handoff, encoding='utf-8')
    manifest = {'schema': 'viksale.qa65.build-files.v1', 'files': [{'path': p, 'bytes': len(b), 'sha256': sha(b)} for p, b in sorted(payload.items())]}
    manifest_raw = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    payload['MANIFEST.json'] = manifest_raw
    (OUT / 'BUILD-FILES-MANIFEST.json').write_bytes(manifest_raw)
    package = OUT / 'VikSale-QA65-Site-candidate-v2.zip'
    with zipfile.ZipFile(package, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, body in sorted(payload.items()):
            info = zipfile.ZipInfo('VikSale-QA65/' + path, date_time=(2026, 12, 5, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, body)
    with zipfile.ZipFile(package) as archive:
        require(archive.testzip() is None, 'OUTPUT_CRC')
        for row in manifest['files']:
            body = archive.read('VikSale-QA65/' + row['path'])
            require(len(body) == row['bytes'] and sha(body) == row['sha256'], 'OUTPUT_MANIFEST')
    package_receipt = {'schema': 'viksale.qa65.package-receipt.v1', 'path': package.name, 'bytes': package.stat().st_size, 'sha256': sha(package.read_bytes()), 'zip_entries': len(payload), 'manifest_entries_verified': len(manifest['files']), 'crc': 'PASS'}
    (OUT / 'qa65-inputs.zip').write_bytes(input_bytes)
    (OUT / 'PACKAGE-RECEIPT.json').write_text(json.dumps(package_receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': receipt['status'], 'site_files': len(site), 'ui_recovered': len(ui_found), 'ui_missing': len(ui_missing), 'private_targets_missing': len(missing), 'package': package_receipt}, separators=(',', ':')))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        OUT.mkdir(parents=True, exist_ok=True)
        error = {'schema': 'viksale.qa65.build-error.v1', 'status': 'BLOCKED', 'reason': str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__, 'site_modified': False, 'sql_executed': False, 'external_messages': False}
        (OUT / 'BUILD-ERROR.json').write_text(json.dumps(error, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(error, separators=(',', ':')))
        raise SystemExit(1)
