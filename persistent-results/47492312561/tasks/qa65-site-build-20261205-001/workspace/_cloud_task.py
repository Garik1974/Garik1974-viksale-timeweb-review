"""Assemble an isolated VikSale source candidate. No site, SQL, mail or deployment calls."""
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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    head_check = subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], env=ENV, stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    require(head_check.returncode == 0, 'CHECKOUT_HEAD_UNAVAILABLE')
    checkout_head = head_check.stdout.decode('ascii').strip()
    require(re.fullmatch('[a-f0-9]{40}', checkout_head), 'CHECKOUT_HEAD_FORMAT')
    input_path = ROOT / 'qa65-inputs.zip'
    input_bytes = input_path.read_bytes()
    require(sha(input_bytes) == os.environ['QA65_INPUTS_SHA256'], 'INPUT_BUNDLE_PIN')
    inputs = {}
    for path, body, _ in zip_entries(input_bytes, 2000000):
        require(body is not None, 'PROTECTED_INPUT')
        inputs[path] = body
    pins = json.loads(inputs['board/source-pins.json'])
    requirements = json.loads(inputs['restoration/known-required-paths.json'])
    web_raw = inputs['restoration/private-web-files.json']
    require(len(web_raw) == 68591 and sha(web_raw) == PRIVATE_WEB_PIN, 'PRIVATE_WEB_MANIFEST_PIN')
    web = json.loads(web_raw)
    require(set(web) == {'schema', 'files'} and web['schema'] == 'viksale.private-web-files.v1' and len(web['files']) == 345, 'PRIVATE_WEB_MANIFEST_SHAPE')
    archives = {kind: repository_archive(kind) for kind in ARCHIVES}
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
    add('config/private-web-files.json', web_raw, 'qa65-readonly-verified-structural-manifest')
    require(sha(site[DISPATCHER]) == BEFORE and len(site[DISPATCHER]) == 1378, 'DISPATCHER_BASELINE')
    after = inputs['board/overlay/' + DISPATCHER]
    reverse = inputs['board/rollback/' + DISPATCHER]
    require(sha(after) == AFTER and len(after) == 1530 and reverse == site[DISPATCHER], 'PATCH_OR_ROLLBACK_PIN')
    site[DISPATCHER] = after
    origins[DISPATCHER] = 'qa63-verified-guest-patch'
    missing, present = [], []
    candidates_by_name = defaultdict(list)
    for digest, (body, origin) in pool.items():
        candidates_by_name[origin.rsplit('/', 1)[-1]].append({'source': origin, 'bytes': len(body), 'sha256': digest})
    for row in requirements['missing_private_paths']:
        if row['path'] in site:
            present.append({'path': row['path'], 'source': origins[row['path']]})
        else:
            missing.append({**row, 'same_basename_candidates_not_applied': candidates_by_name.get(PurePosixPath(row['path']).name, [])[:20]})

    definite_secrets = [rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----', rb'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b', rb'\bAKIA[0-9A-Z]{16}\b']
    findings = []
    for path, body in site.items():
        if PurePosixPath(path).suffix.lower() in {'.php', '.js', '.json', '.html', '.htm', '.md', '.txt', '.ini', '.conf', '.sql', '.env'}:
            for index, pattern in enumerate(definite_secrets):
                if re.search(pattern, body):
                    findings.append({'path': path, 'category': index})
    if findings:
        (OUT / 'SOURCE-SCAN-FINDINGS.json').write_text(json.dumps(findings, indent=2) + '\n', encoding='utf-8')
    require(not findings, 'SOURCE_REQUIRES_PRIVATE_REVIEW')
    receipt = {
        'schema': 'viksale.qa65.site-build-result.v1',
        'status': 'ASSEMBLED_WITH_OPEN_REQUIREMENTS',
        'source_snapshot_commit': SNAPSHOT,
        'workflow_commit': checkout_head,
        'archives': {k: {'name': v[0], 'bytes': v[1], 'sha256': v[2]} for k, v in ARCHIVES.items()},
        'inputs_sha256': sha(input_bytes),
        'assembler_source_sha256': sha(inputs['review/assemble_site.py']),
        'public_archive_files': len(public_entries), 'server_archive_files': len(server_entries),
        'pinned_board_sources': 23, 'baseline_unique_files': baseline_count,
        'same_byte_duplicate_count': len(duplicates), 'site_files': len(site),
        'guest_patch': {'changed_paths': [DISPATCHER], 'before_sha256': BEFORE, 'after_sha256': AFTER, 'reverse_exact': True},
        'private_web': {'manifest_bytes': len(web_raw), 'manifest_sha256': PRIVATE_WEB_PIN, 'expected': 345, 'recovered': len(ui_found), 'missing': len(ui_missing), 'reader_unchanged': True, 'new_resources_outside_webroot': True},
        'private_dependency_targets_missing': len(missing),
        'private_dependency_targets_recovered': len(present),
        'qa58': {'included_as_component': True, 'active_webroot_overlay': False, 'sql_executed': False},
        'protected_or_host_only_omissions': omitted,
        'nested_archive_scans': len(nested_candidates), 'nested_skipped': nested_skipped,
        'secret_scan': {'definite_pattern_findings': findings, 'scope': 'bounded text-pattern scan plus approved snapshot and reviewed exact inputs; not proof about all possible personal data'},
        'runtime': {'application_executed': False, 'database_connections': 0, 'site_http_calls': 0, 'mail_or_external_messages': 0, 'deployed': False, 'host_credential_files_added': False, 'configuration_values_generated': False},
        'historical_http': {'run_id': 47440387932, 'head_sha': 'ee9ebff2e6bd65092260cda64d95d589817ffaa2', 'result': 'PASS_ISOLATED_SYNTHETIC_ENVIRONMENT', 'rerun': False},
        'production_ready': False,
        'open_requirements': ['Complete remaining enabled-route source dependencies', 'Validate full private resource coverage and routing', 'Host-only configuration and mail/security readiness', 'Full source-pins manifest and schema compatibility', 'Separately authorized server deployment and acceptance'],
    }
    payload = {'site/' + p: b for p, b in site.items()}
    payload['rollback/' + DISPATCHER] = reverse
    payload['components/p55-p59/VikSale-QA58-P55-P59.zip'] = archives['qa58']
    for path, body in inputs.items():
        if path.startswith('review/'):
            payload[path] = body
    evidence = {'BUILD-RESULT.json': receipt, 'BASELINE-SOURCES.json': baseline_sources, 'MERGE-DUPLICATES.json': duplicates, 'PRIVATE-WEB-RECOVERED.json': ui_found, 'PRIVATE-WEB-MISSING.json': ui_missing, 'PRIVATE-DEPENDENCIES-MISSING.json': missing, 'PRIVATE-DEPENDENCIES-RECOVERED.json': present}
    for name, obj in evidence.items():
        raw = (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        payload['evidence/' + name] = raw
        (OUT / name).write_bytes(raw)
    handoff = f'''# ВикСейл — сборка QA65

Собрана отдельная копия исходников сайта: {len(site)} файлов. Это кандидат для завершения сборки; публикация не выполнена, полная производственная готовность ещё не подтверждена.

- Основа: проверенный snapshot {SNAPSHOT}; {len(public_entries)} файлов webroot и 13 серверных PHP.
- Включены 23 закреплённых исходника Доски; изменён только гостевой wrapper. Точный исходный файл лежит в rollback/.
- Получен подлинный структурный private-web manifest: 345 записей. По точным SHA восстановлено {len(ui_found)} ресурсов в private/web-files/; {len(ui_missing)} пока не найдены в доступных архивных байтах.
- QA58 включён отдельным компонентом без автоматического наложения на магазин и без выполнения миграций.
- Перечень оставшихся серверных зависимостей: evidence/PRIVATE-DEPENDENCIES-MISSING.json. Совпадения по имени не подставлялись вместо подтверждённого кода.

Продолжение: закрывать указанные зависимости и сопоставлять реальные исходники, затем проверять конкретный собранный контур через штатный Actions. Успешный HTTP-прогон QA63 не выдаётся за повторный тест этой полной копии.

Решение владельца от 5 декабря 2026 года: собирать сайт; внешние обращения отменены и не входят в дальнейшую работу. Прежняя рекомендация QA64 об отправке письма больше не действует. Доступы и пароли не запрашивать. На действующем сервере сохраняется режим чтения до отдельного поручения на конкретные изменения.

Секретные конфигурационные значения, записи БД, сеансы, журналы и новые ключи в комплект не добавлялись. Существующие защитные проверки приложения сохранены. Host-only конфигурации не заменены синтетическими настройками.
'''
    payload['HANDOFF.md'] = handoff.encode('utf-8')
    (OUT / 'HANDOFF.md').write_text(handoff, encoding='utf-8')
    manifest = {'schema': 'viksale.qa65.build-files.v1', 'files': [{'path': p, 'bytes': len(b), 'sha256': sha(b)} for p, b in sorted(payload.items())]}
    manifest_raw = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    payload['MANIFEST.json'] = manifest_raw
    (OUT / 'BUILD-FILES-MANIFEST.json').write_bytes(manifest_raw)
    package = OUT / 'VikSale-QA65-Site-candidate.zip'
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
