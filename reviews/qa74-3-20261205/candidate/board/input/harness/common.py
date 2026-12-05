"""Pinned-input validation and safe fixed-reason helpers for QA743."""
from __future__ import annotations
import hashlib,json,re,stat,zipfile
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone

class Blocked(RuntimeError): pass

class Failed(RuntimeError): pass

def need(condition, reason):
    if not condition: raise Blocked(reason)

def require(condition, reason):
    if not condition: raise Failed(reason)

def digest(body): return hashlib.sha256(body).hexdigest()

def utc(): return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')

ARCHIVES = {'native': {'name': 'qa73-native-account-input.zip',
            'bytes': 1384375,
            'files': 405,
            'sha256': 'b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1'},
 'board': {'name': 'qa73-board-input-003.zip',
           'bytes': 1325553,
           'files': 407,
           'sha256': '164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48'},
 'mail': {'name': 'qa741-mail-input.zip',
          'bytes': 21355,
          'files': 11,
          'sha256': '409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81'}}

BOARD_ORDER = [
    "schema.local.sql", "client-security-history.local.sql", "release/board_chat_privacy.sql",
    "release/board_draft_settlements.sql", "placement-location.sql", "release/board_placement_identity.sql",
    "release/board_listing_ext.sql", "placement-quota.sql", "release/board_reviewed_photos.sql",
    "client-notifications.local.sql", "public-grants.local.sql", "public-ad-settlements.local.sql",
    "public-local-test-photo-view.local.sql", "public-approved-photos.local.sql", "placement-new-seller.local.sql",
]

PACKAGES = ["ca-certificates", "openssl", "mysql-server-core-8.0", "mysql-client-core-8.0",
            "php8.3-cli", "php8.3-cgi", "php8.3-mysql", "php8.3-mbstring", "php8.3-gd",
            "lighttpd", "lighttpd-mod-openssl"]

REQUIRED_RELATIONS = ["geo_settlements", "vs_ad_review_photos", "vs_device", "vs_device_users",
                      "vs_listing_ext", "vs_notifications", "vs_placement_quota", "vs_public_ad_settlements",
                      "vs_public_ads", "vs_public_bound_photos", "vs_public_categories", "vs_settings"]

def safe_relative(name):
    # Exact pinned app archives contain Cyrillic/spaces in private/local-source.
    # Permit those names only as paths; no input name enters shell/config text.
    need(isinstance(name, str) and 1 <= len(name.encode("utf-8")) <= 4096
         and not any(ord(c) < 32 or ord(c) == 127 or c in "\\:" for c in name), "INPUT_PATH_CHARACTERS")
    path = PurePosixPath(name)
    need(not path.is_absolute() and all(part not in ("", ".", "..") for part in name.split("/")), "INPUT_PATH_SCOPE")
    return path

def read_file(root, name, maximum=4 * 1024 * 1024):
    relative = safe_relative(name)
    path = root.joinpath(*relative.parts)
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root), "INPUT_FILE_SCOPE")
    need(path.stat().st_size <= maximum, "INPUT_FILE_SIZE")
    return path.read_bytes()

def pin(root, entry):
    body = read_file(root, entry["path"])
    need(len(body) == entry["bytes"] and digest(body) == entry["sha256"], "INPUT_FILE_PIN")
    return body

def write_private(path, body):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(body)
    path.chmod(0o600)

def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

def extract(package, work, role):
    expected = ARCHIVES[role]
    archive = read_file(package, "archives/" + role + ".zip")
    need(len(archive) == expected["bytes"] and digest(archive) == expected["sha256"], "ARCHIVE_PIN_" + role.upper())
    root = work / role
    root.mkdir(mode=0o700)
    import io
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        entries = zipped.infolist()
        need(len(entries) == expected["files"] and sum(e.file_size for e in entries) <= 16 * 1024 * 1024, "ARCHIVE_INVENTORY")
        names = set()
        for entry in entries:
            relative = safe_relative(entry.filename)
            mode = entry.external_attr >> 16
            need(not entry.is_dir() and entry.filename not in names and not (entry.flag_bits & 1)
                 and not stat.S_ISLNK(mode) and stat.S_IFMT(mode) in (0, stat.S_IFREG)
                 and entry.file_size <= 4 * 1024 * 1024, "ARCHIVE_ENTRY_SCOPE")
            names.add(entry.filename)
            write_private(root.joinpath(*relative.parts), zipped.read(entry))
    return root, {"role": role, "package_path": "archives/" + role + ".zip", "original_name": expected["name"],
                  "bytes": len(archive), "sha256": digest(archive), "materialized_files": len(names),
                  "separate_root": True, "archive_verified": True}

def verify_entries(root, entries):
    need(isinstance(entries, list) and 1 <= len(entries) <= 1000, "MANIFEST_ENTRIES")
    names = set()
    for entry in entries:
        need(entry["path"] not in names, "MANIFEST_DUPLICATE")
        names.add(entry["path"])
        pin(root, entry)
    return len(names)

def guard_sql(sql):
    need(not re.search(r"(?im)^\s*(?:USE\b|SOURCE\b(?![ \t]+ENUM[ \t]*\()|\\[!.]|DROP\s+DATABASE\b|LOAD\s+DATA\b|SET\s+GLOBAL\b)", sql), "DDL_SCHEMA_ESCAPE")
    need(not re.search(r"(?i)\b(?:INTO\s+(?:OUTFILE|DUMPFILE)|LOAD_FILE\s*\()", sql), "DDL_FILE_ESCAPE")

