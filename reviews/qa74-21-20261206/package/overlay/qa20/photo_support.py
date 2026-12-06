"""Future isolated ADSRC photo support; importing does not allocate or execute.

No product edits, SQL writes, credentials, network calls or CGI probe. The root
must supply an approved, hash-pinned capability gate before the future run.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct

PNG_SHA = '9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f'
BODY_SHA = '2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87'
CONTENT_TYPE = 'multipart/form-data; boundary=----qa7419-photo-00000001'
MODULES = ['pdo', 'mysqlnd', 'pdo_mysql', 'mbstring', 'ctype', 'fileinfo', 'iconv']
CGI = Path('/usr/bin/php-cgi8.3')
GD = Path('/usr/lib/php/20230831/gd.so')
EXTENSION_DIR = GD.parent
IMAGE = {'ImageOS': 'ubuntu24', 'ImageVersion': '20261129.29.1',
         'RUNNER_OS': 'Linux', 'RUNNER_ARCH': 'X64'}


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def directory(path, root, *, private=False):
    path, root = Path(path), Path(root)
    need(path.is_absolute() and root.is_absolute() and path.is_relative_to(root), 'PHOTO_DIRECTORY_SCOPE')
    for current in [root, *reversed(path.parents[:len(path.relative_to(root).parts)-1]), path] if path != root else [root]:
        # Inspect actual ancestors, not a string-prefix test. Repeated root is harmless.
        need(current.is_relative_to(root), 'PHOTO_DIRECTORY_ANCESTOR_SCOPE')
        s = current.lstat()
        need(stat.S_ISDIR(s.st_mode) and not current.is_symlink() and current.resolve() == current
             and s.st_uid == os.geteuid(), 'PHOTO_DIRECTORY_OWNERSHIP_OR_SYMLINK')
    if private:
        need(stat.S_IMODE(path.stat().st_mode) == 0o700, 'PHOTO_DIRECTORY_PRIVATE_MODE')
    return path


def regular(path, root, *, maximum=16 * 1024 * 1024, mode=None):
    path = Path(path)
    directory(path.parent, root)
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
         and not path.is_symlink() and path.resolve() == path and 0 < before.st_size <= maximum,
         'PHOTO_REGULAR_FILE_SCOPE')
    if mode is not None:
        need(stat.S_IMODE(before.st_mode) == mode, 'PHOTO_FILE_PRIVATE_MODE')
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as stream:
        after = os.fstat(stream.fileno())
        need((before.st_dev, before.st_ino, before.st_size) == (after.st_dev, after.st_ino, after.st_size),
             'PHOTO_FILE_IDENTITY_CHANGED')
        raw = stream.read(maximum + 1)
    need(len(raw) == before.st_size, 'PHOTO_FILE_LENGTH_CHANGED')
    return raw


def system_pin(path, expected):
    need(re.fullmatch(r'[a-f0-9]{64}', expected or '') is not None, 'PHOTO_SYSTEM_PIN_MISSING')
    for p in [Path('/'), *reversed(path.parents[:-1]), path]:
        s = p.lstat()
        need(not p.is_symlink() and p.resolve() == p and s.st_uid == 0
             and stat.S_IMODE(s.st_mode) & 0o022 == 0, 'PHOTO_SYSTEM_PATH_UNTRUSTED')
    need(path.is_file() and sha(path.read_bytes()) == expected, 'PHOTO_SYSTEM_BINARY_HASH_CHANGED')


def validate_gate(package, gate_path, expected_gate_sha):
    """Read/hash-only gate before runtime/database construction; no CGI execution."""
    package = directory(package, Path(package), private=True)
    # This gate is derived from the ONE capability receipt; never accepts a guessed PASS.
    gate_path = Path(gate_path)
    need(gate_path == package / 'preflight' / 'CGI-GATE.json', 'PHOTO_GATE_PACKAGE_PATH')
    raw = regular(gate_path, package, maximum=16384, mode=0o600)
    need(sha(raw) == expected_gate_sha, 'PHOTO_CAPABILITY_GATE_PIN')
    gate = json.loads(raw)
    profile_raw = regular(package / 'preflight' / 'CGI-PROFILE.json', package, maximum=16384, mode=0o600)
    need(sha(profile_raw) == gate.get('profile_sha256'), 'PHOTO_SHARED_CGI_PROFILE_PIN')
    profile = json.loads(profile_raw)
    need(gate.get('schema') == 'qa7420.adsrc.cgi-gate/v1' and gate.get('status') == 'PASS'
         and gate.get('source_receipt_verified') is True
         and gate.get('php') == '8.3.6' and gate.get('sapi') == 'cgi-fcgi'
         and gate.get('binary') == str(CGI) and gate.get('gd_module') == str(GD)
         and gate.get('host_ini_loaded') is False and gate.get('base_extensions') == MODULES
         and gate.get('png_decoded') is True and gate.get('webp_encoded_readback') is True
         and gate.get('cgi_timeout_seconds') == 22
         and gate.get('file_uploads') is True and gate.get('enable_post_data_reading') is True
         and type(gate.get('max_file_uploads')) is int and gate['max_file_uploads'] >= 1
         and type(gate.get('upload_max_bytes')) is int and gate['upload_max_bytes'] >= 99
         and type(gate.get('post_max_bytes')) is int and gate['post_max_bytes'] >= 263
         and gate.get('capability_cleanup_complete') is True
         and gate.get('capability_network_isolated') is True
         and re.fullmatch(r'[a-f0-9]{64}', gate.get('source_receipt_sha256', '')) is not None,
         'PHOTO_CAPABILITY_GATE_NOT_ACCEPTED')
    need(profile.get('image') == gate.get('image') == IMAGE
         and all(os.environ.get(k) == v for k,v in IMAGE.items()), 'PHOTO_RUNTIME_IMAGE_MISMATCH')
    need(profile.get('binary') == str(CGI) and profile.get('existing_gd_module') == str(GD)
         and profile.get('extension_dir') == str(EXTENSION_DIR)
         and profile.get('baseline_extensions') == MODULES and profile.get('no_ini') is True
         and profile.get('php_version') == '8.3.6' and profile.get('sapi') == 'cgi-fcgi'
         and profile.get('cgi_timeout_seconds') == 22, 'PHOTO_SHARED_PROFILE_CONTRACT')
    system_pin(CGI, gate['binary_sha256'])
    system_pin(GD, gate['gd_module_sha256'])
    module_pins = gate.get('baseline_module_sha256', {})
    need(set(module_pins) == set(MODULES), 'PHOTO_BASELINE_MODULE_PINS_REQUIRED')
    for module in MODULES:
        system_pin(EXTENSION_DIR / (module + '.so'), module_pins[module])
    return gate, profile


def bind(runtime, root, package, gate_path, expected_gate_sha):
    """Bind only verified existing CGI/GD and owned media/temp, before HTTP starts."""
    need(not getattr(runtime, '_qa20_photo_bound', False) and not runtime.http, 'PHOTO_BIND_ONCE_BEFORE_HTTP')
    root = directory(root, root, private=True)
    private = directory(runtime.private_dir, root, private=True)
    app = directory(runtime.app_root, root, private=True)
    gate, profile = validate_gate(package, gate_path, expected_gate_sha)
    package = Path(package)
    need(Path(runtime.php_cgi) == CGI and runtime.php_version == '8.3.6', 'PHOTO_CGI_PROFILE_MISMATCH')
    flags = list(runtime.php_flags)
    need(flags[0] == '-n' and flags.count('-n') == 1, 'PHOTO_HOST_INI_FORBIDDEN')
    extensions = [f.removeprefix('extension=') for f in flags if f.startswith('extension=')]
    need(extensions == MODULES, 'PHOTO_EXTENSION_BASE_PROFILE_MISMATCH')
    directives = dict(item.split('=', 1) for item in flags if '=' in item and not item.startswith('extension='))
    need(directives.get('allow_url_fopen') == directives.get('allow_url_include') == '0'
         and directives.get('sendmail_path') == '/bin/false'
         and directives.get('disable_functions') == profile['ini']['disable_functions']
         and sha(directives.get('disable_functions', '').encode()) == gate['disable_functions_sha256'],
         'PHOTO_CGI_SECURITY_PROFILE_MISMATCH')
    need(not any(f.startswith('upload_tmp_dir=') for f in flags), 'PHOTO_UPLOAD_TMP_ALREADY_BOUND')
    f = private / 'f'; u = private / 'u'; t = private / 't'
    media = app / 'public_html' / 'uploads' / 'ads' / 'new'
    runtime._qa20_photo = {'root': root, 'private': private, 'input': f, 'upload': u, 'temp': t,
                         'media': media, 'gate_sha256': expected_gate_sha}
    for path in (f, u, t):
        need(not path.exists() and not path.is_symlink(), 'PHOTO_RESOURCE_ALREADY_EXISTS')
        path.mkdir(mode=0o700)
        directory(path, root, private=True)
    for name, length, pin in [('qa7419-photo.png', 99, PNG_SHA), ('qa7419-photo-multipart.bin', 263, BODY_SHA)]:
        source = package / 'fixtures' / name
        data = regular(source, package, maximum=263, mode=0o600)
        need(len(data) == length and sha(data) == pin,
             'PHOTO_SYNTHETIC_INPUT_PIN')
        dest = f / name
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        need(regular(dest, root, maximum=263, mode=0o600) == data, 'PHOTO_INPUT_COPY_PIN')
    for path in (media.parent.parent, media.parent, media):
        if not path.exists():
            path.mkdir(mode=0o700)
        directory(path, root)
    need(not list(media.iterdir()), 'PHOTO_MEDIA_MUST_START_EMPTY')
    # setup_mail() has already installed the unchanged observer/open_basedir.
    need('open_basedir' in directives and str(private) in directives['open_basedir'].split(':'),
         'PHOTO_OPEN_BASEDIR_MUST_CONTAIN_OWNED_PRIVATE')
    need('extension_dir' not in directives or directives['extension_dir'] == str(EXTENSION_DIR),
         'PHOTO_EXISTING_EXTENSION_DIR_CONFLICT')
    flags += ['-d', 'extension_dir=' + str(EXTENSION_DIR), '-d', 'extension=' + str(GD),
              '-d', 'sys_temp_dir=' + str(t), '-d', 'upload_tmp_dir=' + str(u)]
    runtime.php_flags = flags
    runtime._qa20_photo_bound = True
    return {'status': 'PASS', 'future_runtime_only': True, 'source_capability_gate_sha256': expected_gate_sha,
            'binary_sha256': gate['binary_sha256'], 'gd_module_sha256': gate['gd_module_sha256'],
            'existing_module_only': True, 'owned_input_and_temp': True, 'initial_media_entries': 0,
            'static_allowlist_expanded': False, 'cgi_timeout_seconds': 22,
            'native_photo_rows_seeded': 0, 'input_bytes': 99, 'multipart_bytes': 263}


def multipart(runtime):
    env = runtime._qa20_photo
    raw = regular(env['input'] / 'qa7419-photo-multipart.bin', env['root'], maximum=263, mode=0o600)
    need(len(raw) == 263 and sha(raw) == BODY_SHA, 'PHOTO_MULTIPART_PIN')
    return {'base64': base64.b64encode(raw).decode('ascii'), 'content_type': CONTENT_TYPE,
            'bytes': len(raw), 'sha256': BODY_SHA}


def webp_dimensions(raw):
    need(len(raw) >= 30 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'
         and struct.unpack('<I', raw[4:8])[0] + 8 == len(raw), 'PHOTO_WEBP_CONTAINER')
    offset = 12
    while offset + 8 <= len(raw):
        tag, length = raw[offset:offset+4], struct.unpack('<I', raw[offset+4:offset+8])[0]
        value = raw[offset+8:offset+8+length]
        need(len(value) == length, 'PHOTO_WEBP_CHUNK_BOUND')
        if tag == b'VP8 ':
            need(len(value) >= 10 and value[3:6] == b'\x9d\x01\x2a', 'PHOTO_WEBP_VP8_FRAME')
            return (int.from_bytes(value[6:8], 'little') & 0x3fff,
                    int.from_bytes(value[8:10], 'little') & 0x3fff)
        if tag == b'VP8L':
            need(len(value) >= 5 and value[0] == 0x2f, 'PHOTO_WEBP_VP8L_FRAME')
            bits = int.from_bytes(value[1:5], 'little')
            return ((bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1)
        if tag == b'VP8X':
            need(len(value) == 10, 'PHOTO_WEBP_VP8X_FRAME')
            return (int.from_bytes(value[4:7], 'little') + 1, int.from_bytes(value[7:10], 'little') + 1)
        offset += 8 + length + (length & 1)
    raise RuntimeError('PHOTO_WEBP_IMAGE_CHUNK_MISSING')


def correlate(runtime, database, photo_id, url, *, listing_id=None, select, business):
    business(type(photo_id) is int and 0 < photo_id < 2**53
         and isinstance(url, str) and re.fullmatch(r'/uploads/ads/new/[a-f0-9]{32}\.webp', url),
         'PHOTO_NATIVE_RESPONSE_SHAPE')
    need(listing_id is None or type(listing_id) is int and 0 < listing_id < 2**53, 'PHOTO_LISTING_ID_SHAPE')
    expected_listing = 'NULL' if listing_id is None else str(listing_id)
    rows = select(runtime, database,
        f"SELECT id,user_id,file,COALESCE(CAST(listing_id AS CHAR),'NULL'),position,rotation "
        f"FROM vs_addad_photos WHERE id={photo_id}").strip().splitlines()
    business(rows == ['\t'.join([str(photo_id), '32002', url.rsplit('/',1)[1], expected_listing, '0', '0'])],
         'PHOTO_OWNER_FILE_OR_LISTING_RELATION')
    env = runtime._qa20_photo
    directory(env['media'], env['root'])
    entries = list(env['media'].iterdir())
    final = env['media'] / url.rsplit('/',1)[1]
    need(entries == [final] and not list(env['upload'].iterdir()), 'PHOTO_NATIVE_STAGE_OR_UPLOAD_RESIDUE')
    data = regular(final, env['root'], maximum=10485760)
    business(webp_dimensions(data) == (32,32), 'PHOTO_NATIVE_OUTPUT_DIMENSIONS')
    receipt = {'photo_id': photo_id, 'user_id': 32002, 'listing_id': listing_id,
               'position': 0, 'rotation': 0, 'url': url, 'sha256': sha(data), 'bytes': len(data),
               'width': 32, 'height': 32, 'format': 'WebP', 'stage_residue': 0, 'upload_tmp_residue': 0,
               'native_url_sql_owned_file_agree': True, 'http_image_get_attempts': 0}
    previous = getattr(runtime, '_qa20_photo_uploaded', None)
    if previous:
        business(all(receipt[k] == previous[k] for k in ('photo_id','user_id','url','sha256','bytes','position','rotation')),
             'PHOTO_CHANGED_AFTER_UPLOAD')
    else:
        runtime._qa20_photo_uploaded = receipt
    return receipt


def cleanup_receipt(runtime):
    env = getattr(runtime, '_qa20_photo', None)
    if not env:
        return {'status': 'NOT_ALLOCATED', 'photo_resources_allocated': False}
    exists = {name: p.exists() or p.is_symlink() for name,p in env.items() if isinstance(p, Path) and name not in ('root',)}
    ok = not any(exists.values())
    return {'status': 'PASS' if ok else 'BLOCKED', 'resource_roots_remaining': exists,
            'input_upload_temp_final_webp_removed': ok, 'native_stage_cleanup_is_separate': True,
            'whole_runtime_owner_teardown_used': True}
