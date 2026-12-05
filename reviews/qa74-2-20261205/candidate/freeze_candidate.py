"""Read exact prior packages and write byte-preserving QA74-2 copies; no app/runtime execution."""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent
BASELINE = 'b6a0dd66855619a27188d5a808480c294fdaa397'
REPO = 'Garik1974/Garik1974-viksale-timeweb-review'


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def blob(b: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()


def write(path: pathlib.Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw, 'FROZEN_DESTINATION_DIFFERS'
    else:
        path.write_bytes(raw)
    assert path.read_bytes() == raw


def json_write(name: str, data: object) -> None:
    write(OUT / name, (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())


def pin(raw: bytes) -> dict:
    return {'bytes': len(raw), 'sha256': sha(raw), 'git_blob_sha1': blob(raw)}


def main() -> None:
    tree = json.loads((OUT / 'BASELINE-BLOB-PINS.json').read_text())
    by_path = {r['path']: r for r in tree['entries']}
    spec = [
        ('qa72_native_source', 'branches/native-account/qa72-native-candidate-input.zip', 'qa72-native-candidate-input.zip',
         1378916, '68f2c64ff6504631c62a8a4531081d6654a66fe1cbe7f12236be1a8fe6c4d39e',
         'uploads/qa72-candidate-native-20261205-005/qa72-native-candidate-input.zip', '7d988dd1ee0fe626c6937d6f7c504486d5a09112'),
        ('qa73_native', 'output/VikSale-QA73-Continuation/tests/native/qa73-native-account-input.zip', 'qa73-native-account-input.zip',
         1384375, 'b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1', None, '8fdfdae7a395a3ce2434dbebb403476e75ed9911'),
        ('qa73_board', 'output/VikSale-QA73-Continuation/tests/board/qa73-board-input-003.zip', 'qa73-board-input-003.zip',
         1325553, '164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48',
         'uploads/qa73-board-20261205-003/qa73-board-input.zip', 'f7f2fb0ded61477d814a69a7f8c9c497da832e58'),
        ('qa73_commerce', 'output/VikSale-QA73-Continuation/tests/shop/qa73-commerce-concurrency-input-002.zip', 'qa73-commerce-concurrency-input-002.zip',
         1362514, '7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6', None, '7846cbc8fd396e9ec6976e241adb48584e86564e'),
        ('qa741_mail', 'qa74-1/mail/qa741-mail-input.zip', 'qa741-mail-input.zip',
         21355, '409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81',
         'reviews/qa74-1-20261205/mail/qa741-mail-input.zip', '77421c5f578be7403ba079fdaef57dff73ad49ad'),
        ('qa72_native_login_candidate', 'sources/VikSale-QA72-Native-Route-UI-Test-Candidate.zip', 'VikSale-QA72-Native-Route-UI-Test-Candidate.zip',
         99336, '27102a8ae34f455a88ec4ff579dc2998d6b6492ec3be46c7440775e5c5b7b7fb',
         'reviews/qa72-main32-20261205/candidate/VikSale-QA72-Native-Route-UI-Test-Candidate.zip', '6ad14fe4b0ab0f15d2c2ed219b07bca91e88448e'),
    ]
    archives = []
    members = []
    opened = {}
    for label, src, dest, length, digest, repo_path, source_commit in spec:
        raw = (ROOT / src).read_bytes()
        assert len(raw) == length and sha(raw) == digest, label
        if repo_path:
            target = by_path[repo_path]
            assert target['sha'] == blob(raw) and target['size'] == len(raw)
        write(OUT / 'inputs' / dest, raw)
        z = zipfile.ZipFile(OUT / 'inputs' / dest)
        entries = z.infolist()
        assert len(entries) == len({e.filename for e in entries})
        for e in entries:
            assert not e.is_dir()
            n = pathlib.PurePosixPath(e.filename)
            assert not n.is_absolute() and '..' not in n.parts and '\\' not in e.filename
            data = z.read(e)
            members.append({'archive': label, 'member': e.filename, **pin(data)})
        opened[label] = z
        archives.append({'id': label, 'frozen_path': 'inputs/' + dest, **pin(raw),
                         'member_count': len(entries), 'source_commit': source_commit,
                         'repo_path': repo_path, 'baseline_git_blob_verified': bool(repo_path),
                         'baseline_commit': BASELINE})
    validated = []
    for label in ('qa72_native_source', 'qa73_native'):
        z = opened[label]
        m = json.loads(z.read('MANIFEST.json'))
        for r in m['files']:
            raw = z.read(r['path'])
            assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
        assert set(z.namelist()) == {r['path'] for r in m['files']} | {'MANIFEST.json'}
        am = json.loads(z.read('APP-MANIFEST.json'))
        for r in am['app']:
            raw = z.read('app/' + r['path'])
            assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
        validated.append({'archive': label, 'input_manifest_members_checked': len(m['files']),
                          'application_members_checked': len(am['app'])})
    base = opened['qa72_native_source']
    native = opened['qa73_native']
    unchanged_app = [n for n in base.namelist() if n.startswith('app/')]
    assert all(base.read(n) == native.read(n) for n in unchanged_app)
    assert base.read('APP-MANIFEST.json') == native.read('APP-MANIFEST.json')
    board = opened['qa73_board']
    bm = json.loads(board.read('inputs/manifest.json'))
    for r in bm['app']:
        raw = board.read('inputs/app/' + r['path'])
        assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
    for r in bm['ddl']:
        raw = board.read('inputs/' + r['path'])
        assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
    for name, digest in bm['config'].items():
        assert sha(board.read('inputs/config/' + name)) == digest
    validated.append({'archive': 'qa73_board', 'application_members_checked': len(bm['app']),
                      'ddl_members_checked': len(bm['ddl']), 'config_members_checked': len(bm['config'])})
    commerce = opened['qa73_commerce']
    cm = json.loads(commerce.read('inputs/manifest.json'))
    for r in cm['files']:
        raw = commerce.read('inputs/site/' + r['path'])
        assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
    for name, r in cm['other_files'].items():
        raw = commerce.read('inputs/' + name)
        assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
    validated.append({'archive': 'qa73_commerce', 'site_members_checked': len(cm['files']),
                      'other_members_checked': len(cm['other_files'])})
    candidate = opened['qa72_native_login_candidate']
    c = json.loads(candidate.read('CANDIDATE-PINS.json'))
    candidates = []
    for r in c['files']:
        for side in ('before', 'after'):
            raw = candidate.read(side + '/' + r['path'])
            assert len(raw) == r[side]['bytes'] and sha(raw) == r[side]['sha256']
        raw = candidate.read('after/' + r['path'])
        assert native.read('app/' + r['path']) == raw
        # Board relocates its two source/config manifests for fixture assembly.
        board_path = 'inputs/' + r['path'] if r['path'].startswith('config/') else 'inputs/app/' + r['path']
        assert board.read(board_path) == raw
        dst = 'frozen/native-login-after/' + r['path']
        write(OUT / dst, raw)
        candidates.append({'path': r['path'], 'frozen_path': dst, 'kind': r['scope'], **pin(raw),
                           'from_archive': 'qa72_native_login_candidate', 'member': 'after/' + r['path'],
                           'matches_native_scenario': True, 'matches_board_scenario': True})
    mail = opened['qa741_mail']
    mm = json.loads(mail.read('INPUT-MANIFEST.json'))
    mailrows = mm['files'] if isinstance(mm, dict) and 'files' in mm else mm
    if isinstance(mailrows, dict):
        mailrows = [{'path': k, **v} for k, v in mailrows.items()]
    for r in mailrows:
        raw = mail.read(r['path'])
        assert len(raw) == r['bytes'] and sha(raw) == r['sha256']
    mailpins = []
    for n in mail.namelist():
        raw = mail.read(n)
        local = ROOT / 'qa74-1/mail/input' / n
        assert local.read_bytes() == raw
        repo_path = 'reviews/qa74-1-20261205/mail/input/' + n
        t = by_path[repo_path]
        assert t['sha'] == blob(raw) and t['size'] == len(raw)
        write(OUT / 'frozen/closed-mail' / n, raw)
        row = {'member': n, 'frozen_path': 'frozen/closed-mail/' + n, **pin(raw),
               'matches_tested_zip': True, 'matches_baseline_blob': True}
        if n.startswith('native/'):
            row['matches_qa73_native_gateway_dependency'] = native.read('app/' + n[len('native/'):]) == raw
            assert row['matches_qa73_native_gateway_dependency']
        mailpins.append(row)
    validated.append({'archive': 'qa741_mail', 'input_members_checked': len(mailrows),
                      'baseline_blobs_checked': len(mailpins)})
    selected = ['public_html/.htaccess', 'public_html/__viksale_dispatch.php', 'public_html/board-dispatch.php',
                'public_html/customer-dispatch.php', 'public_html/client-entry.php', 'public_html/customer-bootstrap.php',
                'public_html/lib/ClientPage.php', 'public_html/lib/NativeOtp.php', 'public_html/lib/ClientRuntime.php',
                'private/client-local-adapter.php', 'public_html/staff-dispatch.php', 'public_html/api/v7/admin-login.php',
                'public_html/bootstrap.php', 'public_html/lib/dash/VsDashAccess.php',
                'private/hosting/FullBoardEnvironment.php', 'private/hosting/PrivateWebFiles.php', 'private/board-database.php']
    sourcepins = [{'path': n, 'archive': 'qa73_native', 'member': 'app/' + n, **pin(native.read('app/' + n))} for n in selected]
    json_write('QA742-ARCHIVE-MEMBER-PINS.json', {'schema': 'viksale.qa742.archive-member-pins/v1',
                                               'members': members})
    json_write('QA742-CANDIDATE-PINS.json', {
        'schema': 'viksale.qa742.candidate-freeze/v1', 'status': 'PASS', 'baseline_commit': BASELINE,
        'repository': REPO, 'observation_kind': 'LOCAL_BYTE_READ_ONLY',
        'archives': archives, 'manifest_validation': validated,
        'qa73_native_application_members_equal_qa72': len(unchanged_app),
        'native_login_agreed_candidate': candidates, 'closed_mail_exact_input': mailpins,
        'native_login_source_chain_pins': sourcepins,
        'additional_agreed_login_files_outside_pinned_packages': 'NOT_IDENTIFIED',
        'future_combined_http_runtime_status': 'NOT_RUN',
        'product_code_changed': False, 'old_archives_modified': False, 'timeweb_accessed': False,
        'php_mysql_or_application_executed': False, 'new_jobs_submitted': False,
        'stale_native_archive_excluded_sha256': '6086672ad002be3dca55ac37f1842f9911d8edf380fbfa00d3181bbd8cb4d4e7',
        'scenario_namespaces_must_remain_separate': True,
    })
    print(json.dumps({'status': 'PASS', 'archives': len(archives), 'members': len(members),
                      'native_login_candidate_files': len(candidates), 'mail_input_files': len(mailpins),
                      'source_chain_files': len(sourcepins), 'runtime_executed': False}))


if __name__ == '__main__':
    main()
