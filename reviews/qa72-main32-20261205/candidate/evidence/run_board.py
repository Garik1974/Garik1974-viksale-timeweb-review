#!/usr/bin/env python3
"""Prepare or run the board scenario against a fresh synthetic QA63 runtime."""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import time
import zipfile

from board_http import ORIGIN, ScenarioBlocked, need, run_scenario, validate_runtime


QA65_SHA256 = "374bf5103b41130e71206d1f5bc4981266d75b03ebb43ab1973a87e971af0279"
DDL = {
    "schema.local.sql": "3b7684b52cf254142e6fa88dbcdaf92153e5af3ec4fda939e59246f364e9dc77",
    "client-security-history.local.sql": "39a6cf39c3e3fa4564ae2e22905737561abe22d590acdef6b3d207ac0615ad4d",
}
REQUIRED_RELATIONS = (
    "geo_settlements", "vs_ad_review_photos", "vs_device", "vs_device_users", "vs_listing_ext",
    "vs_notifications", "vs_placement_quota", "vs_public_ad_settlements", "vs_public_ads",
    "vs_public_bound_photos", "vs_public_categories", "vs_settings",
)
BINARIES = ("/usr/bin/php8.3", "/usr/bin/php-cgi8.3", "/usr/sbin/mysqld", "/usr/bin/mysql",
            "/usr/sbin/lighttpd")
OWNER_ID, STAFF_ID = 32001, 32002
EMAIL = "qa72-author@board.example.test"
VERIFIED = "2026-01-01 05:00:00"
UA = "VikSale synthetic Board acceptance"
SITE = "VikSale-QA65/site/"


def digest(body):
    return hashlib.sha256(body).hexdigest()


def sha256_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_exact(source, expected):
    need(source.is_file() and not source.is_symlink() and source.stat().st_size <= 2 * 1024 * 1024,
         "INPUT_FILE_TYPE_OR_SIZE")
    data = source.read_bytes()
    need(digest(data) == expected, "INPUT_PIN_MISMATCH")
    return data


def frozen_inputs(source, archive, ddl_root):
    need(sha256_file(archive) == QA65_SHA256, "QA65_EXACT_ARCHIVE_REQUIRED")
    needed = ["public_html/__viksale_dispatch.php", "public_html/customer-dispatch.php",
              "public_html/board-dispatch.php", "public_html/staff-dispatch.php",
              "public_html/admin2/review.php", "private/placement-photos/PlacementPhotoModeration.php"]
    files = []
    with zipfile.ZipFile(archive) as original:
        for path in sorted(source.rglob("*")):
            need(not path.is_symlink(), "SOURCE_SYMLINK")
            if not path.is_file():
                continue
            relative = path.relative_to(source).as_posix()
            body = path.read_bytes()
            need(body == original.read(SITE + relative), "QA65_SOURCE_PIN_MISMATCH")
            files.append({"path": relative, "size": len(body), "sha256": digest(body)})
        need(0 < len(files) <= 256 and set(needed) <= {entry["path"] for entry in files}, "SOURCE_CLOSURE")
        manifests = {name: original.read(SITE + "config/" + name)
                     for name in ("source-pins.json", "private-web-files.json")}
    ddls = [read_exact(ddl_root / name, sha).decode("utf-8-sig") for name, sha in DDL.items()]
    inferred = sorted(set(re.findall(r"(?im)^\s*CREATE\s+(?:TABLE|VIEW)\s+(?:IF\s+NOT\s+EXISTS\s+)?`?([A-Za-z0-9_]+)", "\n".join(ddls))))
    return {"files": files}, manifests, ddls, sorted(set(REQUIRED_RELATIONS) - set(inferred))


def private_file(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)


def php_serialize(value):
    if type(value) is int:
        return f"i:{value};".encode()
    if type(value) is str:
        data = value.encode("utf-8")
        return f's:{len(data)}:"'.encode() + data + b'";'
    if type(value) is dict:
        items = b"".join(php_serialize(key) + php_serialize(item) for key, item in value.items())
        return f"a:{len(value)}:{{".encode() + items + b"}"
    raise ScenarioBlocked("FIXTURE_SESSION_SHAPE")


def fixtures(runtime, manifests, ddls, sql, draft):
    database = "qa72board_" + secrets.token_hex(6)
    validate_runtime(runtime, database)
    needed = runtime._run(runtime.php_cli_args + ["-d", "extension=gd", "-r",
                            'echo (int)(function_exists("imagewebp") && (imagetypes() & IMG_WEBP));']).stdout
    need(needed == b"1", "GD_WEBP_REQUIRED")
    runtime.php_flags.extend(["-d", "extension=gd", "-d", "allow_url_fopen=0", "-d", "allow_url_include=0",
                              "-d", "sendmail_path=/bin/false", "-d", "disable_functions=mail,mb_send_mail,fsockopen,pfsockopen,stream_socket_client,socket_connect,curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open"])
    runtime.admin(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    for data in [*ddls, sql]:
        need(not re.search(r"(?im)^\s*(?:USE\b|SOURCE\b|\\[!.])", data), "DDL_SCHEMA_ESCAPE")
        runtime.admin(data, database=database)
    actual_relations = set(runtime.admin("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();",
                                         database=database).splitlines())
    need(set(REQUIRED_RELATIONS) <= actual_relations, "BOARD_FIXTURE_RELATIONS_MISSING")
    accounts = {}
    for role in ("client", "placement", "staff", "security_writer", "public"):
        user, password = "qa72_" + secrets.token_hex(6), secrets.token_hex(32)
        principal = f"'{user}'@'127.0.0.1'"
        privileges = "SELECT" if role == "public" else "SELECT,INSERT,UPDATE,DELETE"
        runtime.admin(f"CREATE USER {principal} IDENTIFIED BY '{password}'; "
                      f"GRANT {privileges} ON `{database}`.* TO {principal};")
        accounts[role] = {"username": user, "password": password, "grant_host": "127.0.0.1"}
    storage = {}
    for name in ("client-sessions", "staff-sessions", "draft-photos", "tmp", "logs", "shop-strip-media"):
        path = runtime.private_dir / "state" / name
        path.mkdir(mode=0o700, parents=True)
        storage[name] = str(path)
    keys = {name: secrets.token_hex(32) for name in ("customer", "staff", "device", "placement", "remember",
                                                    "customer_sso", "staff_sso")}
    config = {"version": 1, "enabled": True, "board_origin": ORIGIN, "shop_origin": runtime.shop_origin,
              "storage": storage, "keys": keys, "mail": {"enabled": False, "send": None},
              "database": {"name": database, "host": "127.0.0.1", "port": runtime.mysql_port, "accounts": accounts},
              "features": {"customer_security": {"enabled": True, "device_actions": False, "login_review": False},
                           "placement": {"enabled": True, "policy": {"mode": "force_off",
                                         "start": "2026-01-01 00:00:00", "until": "2026-01-02 00:00:00"}}},
              "registration": {"enabled": False, "mode": "HOSTED_NATIVE_EMAIL"}}
    encoded = base64.b64encode(json.dumps(config, separators=(",", ":")).encode())
    private_file(runtime.app_root / "config/full-board.php",
                 b"<?php declare(strict_types=1); return json_decode(base64_decode('" + encoded
                 + b"', true), true, 512, JSON_THROW_ON_ERROR);\n")
    for name, body in manifests.items():
        private_file(runtime.app_root / "config" / name, body)
    (runtime.app_root / "private/web-files").mkdir(mode=0o700)
    private_file(runtime.app_root / "public_html/config/database.php",
                 b"<?php declare(strict_types=1); function boardPublicDatabase(): PDO { return vsFullBoardDatabase('public'); }\n")

    password_hash = runtime._run(runtime.php_cli_args + ["-r",
                                 "echo password_hash(stream_get_contents(STDIN), PASSWORD_BCRYPT);"],
                                 data=secrets.token_bytes(32).hex().encode()).stdout.decode()
    need(re.fullmatch(r"\$2y\$[0-9]{2}\$[./A-Za-z0-9]{53}", password_hash) is not None, "FIXTURE_PASSWORD_HASH")
    owner_sid, staff_sid = secrets.token_hex(24), secrets.token_hex(24)
    token, owner_csrf = secrets.token_hex(32), secrets.token_hex(32)
    password_hash_sql = "CONVERT(X'" + password_hash.encode().hex() + "' USING utf8mb4)"
    runtime.admin(f"INSERT INTO user_accounts(id,email,password_hash,display_name,email_verified_at,phone,phone_verified_at,is_active,seller_type) "
                  f"VALUES ({OWNER_ID},'{EMAIL}',{password_hash_sql},'QA72 Fixture Owner','{VERIFIED}',"
                  f"'+70000000000','{VERIFIED}',1,'private'); "
                  f"INSERT INTO users(id,name,email,password_hash,role,is_active) VALUES ({STAFF_ID},'QA72 Fixture Staff',"
                  f"'qa72-moderator@board.example.test',{password_hash_sql},'admin',1); "
                  f"INSERT INTO vs_admin_roles(admin_id,role) VALUES ({STAFF_ID},'moderator');",
                  database=database)
    runtime.admin(f"INSERT INTO vs_user_sessions(user_id,sid_hash,device_type,os,browser,created_at,last_seen) "
                  f"VALUES ({OWNER_ID},'{digest(token.encode())}','desktop','unknown','unknown',UTC_TIMESTAMP(),UTC_TIMESTAMP());",
                  database=database)

    # Reproduce the standard PHP session record shapes using synthetic identities only.
    extract = hmac.new(b"viksale-board-hosted-v1", bytes.fromhex(keys["customer"]), hashlib.sha256).digest()
    binding_key = hmac.new(extract, b"VikSale/board-client/20261115/binding\x01", hashlib.sha256).digest()
    owner_data = json.dumps([OWNER_ID, EMAIL, VERIFIED], separators=(",", ":")).encode()
    binding = hmac.new(binding_key, owner_data, hashlib.sha256).hexdigest()
    staff_key = keys["staff"].encode()
    now = int(time.time())
    staff_hmac = lambda label, message: hmac.new(staff_key + b"|" + label, message, hashlib.sha256).hexdigest()
    sid_hash = staff_hmac(b"sid", staff_sid.encode())
    runtime.admin(f"INSERT INTO vs_sec_sessions(sid_h,admin_id,role,device,ip_mask,started_at,last_at) VALUES "
                  f"('{sid_hash}',{STAFF_ID},'moderator','fixture','local',UTC_TIMESTAMP(),UTC_TIMESTAMP());", database=database)
    owner_state = {"user_account_id": OWNER_ID, "customer_identity": {"id": OWNER_ID, "binding": binding},
                   "vss_token": token, "csrf": {"client_auth": owner_csrf}}
    staff_state = {"vsag": {"id": STAFF_ID, "role": "moderator", "ua": staff_hmac(b"ua", UA.encode()),
                             "password_fp": staff_hmac(b"password", password_hash.encode()), "at": now,
                             "act": now, "twofa_at": now},
                   "vsd_code_admin": STAFF_ID, "vsd_code": {"login": now}}
    for role, sid, state in (("client-sessions", owner_sid, owner_state), ("staff-sessions", staff_sid, staff_state)):
        private_file(Path(storage[role]) / ("sess_" + sid),
                     b"".join(name.encode() + b"|" + php_serialize(value) for name, value in state.items()))
    return {"database": database, "owner_id": OWNER_ID, "author_cookie": "vs_client_full_preview=" + owner_sid,
            "staff_cookie": "vs_board_adm_full_preview=" + staff_sid, "author_csrf": owner_csrf,
            "user_agent": UA, "draft_data": draft}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("source", "archive", "ddl", "runtime", "report"):
        parser.add_argument("--" + path, type=Path, required=True)
    parser.add_argument("--fixture", type=Path, help="directory with reviewed fixture-pins.json, board.sql and draft.json")
    args = parser.parse_args()
    report = {"schema": "viksale.qa72.board-photo-moderation/v1", "status": "BLOCKED",
              "timeweb_requests": 0, "external_mail_sent": False, "native_login_exercised": False,
              "native_scenario_started": False, "service_writes_scope": "fresh private fixture only"}
    runtime = None
    try:
        manifest, configs, ddls, missing = frozen_inputs(args.source.resolve(), args.archive.resolve(), args.ddl.resolve())
        report["exact_qa65_source_files"] = len(manifest["files"])
        report["qa65_archive_sha256"] = QA65_SHA256
        report["base_qa63_ddl_missing_relations"] = missing
        report["missing_runtime_binaries"] = [Path(path).name for path in BINARIES if not shutil.which(path)]
        report["supplemental_fixture_supplied"] = args.fixture is not None
        report["gd_webp_capability_measured"] = False
        if args.fixture is None or report["missing_runtime_binaries"]:
            raise ScenarioBlocked("SYNTHETIC_DDL_INPUT_OR_LOCAL_RUNTIME_UNAVAILABLE")
        pins = json.loads((args.fixture / "fixture-pins.json").read_text())
        need(pins.keys() == {"board.sql", "draft.json"} and
             all(re.fullmatch(r"[a-f0-9]{64}", x) for x in pins.values()), "FIXTURE_PIN_MANIFEST")
        sql = read_exact(args.fixture / "board.sql", pins["board.sql"]).decode("utf-8-sig")
        draft = json.loads(read_exact(args.fixture / "draft.json", pins["draft.json"]))
        sys.path.insert(0, str(args.runtime.resolve(strict=True)))
        from native_runtime import NativeRuntime
        runtime = NativeRuntime(args.source.resolve(strict=True), manifest)
        with runtime:
            prepared = fixtures(runtime, configs, ddls, sql, draft)
            report["gd_webp_capability_measured"] = True
            runtime.start_site()
            report["native_scenario_started"] = True
            run_scenario(runtime, report=report, **prepared)
            report["status"] = "PASS_NATIVE_HTTP_AND_SQL"
    except ScenarioBlocked as error:
        report["reason"] = str(error)
    except Exception as error:
        label = str(error) if type(error).__name__ == "RuntimeFailure" else ""
        report["reason"] = label if re.fullmatch(r"[A-Z0-9_]{1,70}", label) else "BOARD_RUNNER_INPUT_OR_IO_ERROR"
    if runtime is not None:
        report["cleanup_ok"] = runtime.cleanup_ok
        if not runtime.cleanup_ok:
            report.update(status="BLOCKED", reason="CLEANUP_FAILED")
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"status": report["status"], "reason": report.get("reason")}))
    return 0 if report["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
