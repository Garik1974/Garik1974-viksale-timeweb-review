#!/usr/bin/env python3
"""QA742 clean synthetic restore, not a replay of the QA73 acceptance suites.

Only a fresh disposable WSL1 import is accepted. Four exact archives are
materialized separately. No Timeweb connection, login, POST, mail or payment.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

sys.dont_write_bytecode = True

SCHEMA = "viksale.qa742.clean-restore/v1"
PACKAGE = Path("/opt/viksale-qa742-restore")
ARTIFACTS = Path("/opt/viksale-qa742-results")
ARCHIVES = {
    "native": {"name": "qa73-native-account-input.zip", "bytes": 1384375, "files": 405,
               "sha256": "b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1"},
    "board": {"name": "qa73-board-input-003.zip", "bytes": 1325553, "files": 407,
              "sha256": "164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48"},
    "shop": {"name": "qa73-commerce-concurrency-input-002.zip", "bytes": 1362514, "files": 83,
             "sha256": "7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6"},
    "mail": {"name": "qa741-mail-input.zip", "bytes": 21355, "files": 11,
             "sha256": "409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81"},
}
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


class RestoreBlocked(RuntimeError):
    pass


def need(condition, reason):
    if not condition:
        raise RestoreBlocked(reason)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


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


def emit(artifacts, name, body):
    need(re.fullmatch(r"[A-Za-z0-9._/-]{1,250}", name) is not None, "ARTIFACT_PATH_CHARACTERS")
    relative = safe_relative(name)
    need((len(relative.parts) == 1 and relative.suffix == ".json")
         or (len(relative.parts) == 2 and relative.parts[0] == "RESTORE-SQL" and relative.suffix == ".sql")
         or (len(relative.parts) == 2 and relative.parts[0] == "RESTORE-MEDIA" and relative.suffix in (".png", ".webp", ".json")),
         "ARTIFACT_ALLOWLIST")
    need(len(body) <= 4 * 1024 * 1024, "ARTIFACT_SIZE")
    target = artifacts.joinpath(*relative.parts)
    need(not target.exists(), "ARTIFACT_OVERWRITE")
    write_private(target, body)
    return {"path": name, "bytes": len(body), "sha256": digest(body)}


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


def manifests(roots):
    native = json.loads(read_file(roots["native"], "MANIFEST.json"))
    n = verify_entries(roots["native"], native["files"])
    need(n == 404, "NATIVE_MANIFEST_CLOSURE")
    native_app = json.loads(read_file(roots["native"], "APP-MANIFEST.json"))
    na = verify_entries(roots["native"] / "app", native_app["app"])
    need(na == 383, "NATIVE_APP_CLOSURE")
    board_root = roots["board"] / "inputs"
    board = json.loads(read_file(board_root, "manifest.json"))
    need(board["source_commit"] == "7d988dd1ee0fe626c6937d6f7c504486d5a09112"
         and board["application_php_changes"] == 0, "BOARD_SOURCE_PIN")
    ba = verify_entries(board_root / "app", board["app"])
    bd = verify_entries(board_root, board["ddl"])
    need(ba == 382 and bd == 15 and set(x["path"] for x in board["ddl"]) == {"ddl/" + x for x in BOARD_ORDER}, "BOARD_MANIFEST_CLOSURE")
    for name, sha in board["config"].items():
        need(digest(read_file(board_root / "config", name)) == sha, "BOARD_CONFIG_PIN")
    need(len(board["config"]) == 2, "BOARD_CONFIG_CLOSURE")
    shop_root = roots["shop"] / "inputs"
    shop = json.loads(read_file(shop_root, "manifest.json"))
    sa = verify_entries(shop_root / "site", shop["files"])
    sd = verify_entries(shop_root, [dict(path=n, **v) for n, v in shop["other_files"].items()])
    need(sa == 47 and sd == 27 and set(shop["ddl_order"]) == set(shop["other_files"])
         and len(shop["ddl_order"]) == 27, "SHOP_MANIFEST_CLOSURE")
    mail = json.loads(read_file(roots["mail"], "INPUT-MANIFEST.json"))
    ma = verify_entries(roots["mail"], mail["files"])
    need(ma == 10, "MAIL_MANIFEST_CLOSURE")
    return board, shop, {"native": {"file_pins": n, "app_file_pins": na, "runtime_executed": False},
                         "board": {"app_file_pins": ba, "ddl_file_pins": bd, "config_file_pins": 2},
                         "shop": {"app_file_pins": sa, "ddl_file_pins": sd, "checkout_executed": False},
                         "mail": {"file_pins": ma, "archive_members": 11, "callback_activated": False, "mail_executed": False}}


def load_runtime(board_root):
    # This file is covered by the exact Board003 archive SHA. No old run.py or
    # board_http.py is imported; no prior acceptance suite can be called here.
    path = board_root / "runtime/native_runtime.py"
    spec = importlib.util.spec_from_file_location("qa742_pinned_native_runtime", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def runtime_type(native):
    class RestoreRuntime(native.NativeRuntime):
        def __init__(self, source_dir, manifest, artifacts):
            super().__init__(source_dir, manifest)
            self.artifacts = artifacts
            self.sql_records = []
            self._sql_seen = {}
            self.execution_aliases = {}
            self.last_child_failure = None

        def alias(self, value, label):
            need(re.fullmatch(r"[A-Za-z0-9_]{1,64}", value) and re.fullmatch(r"[A-Z0-9_]{1,64}", label)
                 and value not in self.execution_aliases, "EXECUTION_ALIAS_SHAPE")
            self.execution_aliases[value] = label
            return value

        def _copy_source(self):
            for entry in self.manifest["app"]:
                path = safe_relative(entry["path"])
                need(path.parts[0] in ("private", "public_html"), "BOARD_APP_SCOPE")
                body = pin(self.source_dir, entry)
                target = self.app_root.joinpath(*path.parts)
                write_private(target, body)
                if path.parts[0] == "public_html":
                    target.chmod(0o644)
            self._source_paths = []  # prior QA72/QA73 source lint is inherited.
            self.app_source_files = len(self.manifest["app"])

        def _run(self, argv, **kwargs):
            check = kwargs.pop("check", True)
            result = super()._run(argv, check=False, **kwargs)
            if check and result.returncode:
                self.last_child_failure = {"binary": Path(str(argv[0])).name, "exit_code": result.returncode}
                match = re.search(rb"ERROR ([0-9]{3,5}) \(([A-Z0-9]{5})\)", result.stderr)
                if match:
                    self.last_child_failure.update(mysql_error=int(match[1]), sqlstate=match[2].decode("ascii"))
                    missing = re.search(rb"Field '([A-Za-z_][A-Za-z0-9_]{0,63})' doesn't have a default value", result.stderr)
                    if int(match[1]) == 1364 and missing:
                        self.last_child_failure["missing_required_column"] = missing[1].decode("ascii")
                raise native.RuntimeFailure("PRIVATE_CHILD_NONZERO")
            if check:
                self.last_child_failure = None
            return result

        def admin(self, sql, database=None):
            # Every harness-issued statement is retained, except credential
            # literals. App read SELECTs are documented by pinned PHP sources.
            sanitized, substitutions = re.subn(r"(?i)(IDENTIFIED\s+BY\s+)'[a-f0-9]{64}'", r"\1'<EPHEMERAL_SECRET_OMITTED>'", sql)
            need("IDENTIFIED BY" not in sql.upper() or substitutions == 1, "AUTH_SQL_REDACTION_SHAPE")
            identifier_redactions = []
            for value, label in self.execution_aliases.items():
                if value in sanitized:
                    sanitized = sanitized.replace(value, label)
                    identifier_redactions.append(label)
            body = (sanitized.rstrip() + "\n").encode("utf-8")
            key = (database, body)
            if key not in self._sql_seen:
                number = len(self.sql_records) + 1
                record = emit(self.artifacts, f"RESTORE-SQL/executed-{number:03d}.sql", body)
                need(database is None or database in self.execution_aliases, "SQL_DATABASE_ALIAS_REQUIRED")
                record.update(sequence=number, database_scope=self.execution_aliases.get(database, "OWNED_SERVER_METADATA_OR_AUTH"),
                              ephemeral_auth_literal_redacted=bool(substitutions), execution_identifier_aliases=identifier_redactions,
                              executed_sql_sha256=None if substitutions else digest(sql.encode("utf-8")),
                              executed_sql_hash_omission_reason="AUTH_SECRET_LITERAL" if substitutions else None,
                              artifact_is_exact_executed_bytes=body == sql.encode("utf-8") and not substitutions and not identifier_redactions,
                              artifact_representation="SAFE_SQL_WITH_STABLE_IDENTIFIER_ALIASES_AND_NORMALIZED_FINAL_NEWLINE",
                              attempted=0, succeeded=0)
                self.sql_records.append(record)
                self._sql_seen[key] = record
            record = self._sql_seen[key]
            record["attempted"] += 1
            value = super().admin(sql, database=database)
            record["succeeded"] += 1
            return value

        def __enter__(self):
            # Same pinned runtime process/HTTP implementation, with a narrow
            # fresh-MySQL setup. The previous SMTP listener is never started.
            self.private_dir = Path(tempfile.mkdtemp(prefix="qa63-native-", dir="/tmp")).resolve()
            self.private_dir.chmod(0o700)
            self.app_root = self.private_dir / "app"
            self.app_root.mkdir(mode=0o700)
            (self.private_dir / "tmp").mkdir(mode=0o700)
            try:
                self.phase = "SOURCE_RESTORE"
                self._copy_source()
                self.php_flags = ["-n", "-d", "display_errors=0", "-d", "log_errors=1",
                                  "-d", "error_log=" + str(self.private_dir / "php.log")]
                for module in (*native.PHP_MODULES, "gd"):
                    self.php_flags += ["-d", "extension=" + module]
                self.php_flags += ["-d", "allow_url_fopen=0", "-d", "allow_url_include=0",
                                   "-d", "sendmail_path=/bin/false", "-d", "disable_functions=mail,mb_send_mail,fsockopen,pfsockopen,stream_socket_client,socket_connect,curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open"]
                self.php_cli_args = [self.php_cli, *self.php_flags]
                self.phase = "PHP_CAPABILITIES"
                raw = self._run(self.php_cli_args + ["-r", "echo json_encode(['version'=>PHP_VERSION,'sapi'=>PHP_SAPI,'required'=>array_map('extension_loaded',['PDO','pdo_mysql','mbstring','ctype','json','session','hash','openssl','filter','fileinfo','gd']),'webp'=>(bool)(imagetypes() & IMG_WEBP)]);"]).stdout
                caps = json.loads(raw)
                need(re.fullmatch(r"8\.3\.\d+", caps.get("version", "")) and caps.get("sapi") == "cli"
                     and caps.get("required") == [True] * 11 and caps.get("webp") is True, "PHP_CAPABILITIES")
                self.php_version = caps["version"]
                self.php_linted_files = 0
                self.phase = "FRESH_MYSQL_INITIALIZE"
                data = self.private_dir / "data"
                data.mkdir(mode=0o700)
                self.mysql_port = native._port()
                while self.mysql_port == 13316:
                    self.mysql_port = native._port()
                self.mysql_socket = str(self.private_dir / "mysql.sock")
                self._root_cnf = self.private_dir / "admin.cnf"
                write_private(self._root_cnf, ("[client]\nprotocol=SOCKET\nuser=root\nsocket=" + self.mysql_socket + "\n").encode())
                self._run(["/usr/sbin/mysqld", "--no-defaults", "--initialize-insecure", "--user=root",
                           "--datadir=" + str(data), "--log-error=" + str(self.private_dir / "mysql-init.log"),
                           "--innodb-use-native-aio=OFF"], timeout=90)
                self.phase = "FRESH_MYSQL_START"
                args = ["/usr/sbin/mysqld", "--no-defaults", "--user=root", "--datadir=" + str(data),
                        "--bind-address=127.0.0.1", "--port=" + str(self.mysql_port), "--socket=" + self.mysql_socket,
                        "--mysqlx=OFF", "--skip-log-bin", "--skip-name-resolve", "--event-scheduler=OFF",
                        "--default-time-zone=+00:00", "--local-infile=0", "--secure-file-priv=NULL",
                        "--innodb-use-native-aio=OFF", "--tmpdir=" + str(self.private_dir / "tmp"),
                        "--log-error=" + str(self.private_dir / "mysql.log"), "--pid-file=" + str(self.private_dir / "mysql.pid")]
                self._db = subprocess.Popen(args, cwd=self.private_dir, env=self._env(),
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                deadline = time.monotonic() + 40
                while time.monotonic() < deadline:
                    need(self._db.poll() is None, "FRESH_MYSQL_EXITED")
                    try:
                        if self.admin("SELECT 1;") == "1":
                            break
                    except native.RuntimeFailure:
                        pass
                    time.sleep(0.15)
                else:
                    raise RestoreBlocked("FRESH_MYSQL_START_TIMEOUT")
                password = secrets.token_hex(32)
                self.admin("ALTER USER 'root'@'localhost' IDENTIFIED BY '" + password + "';")
                self._root_cnf.write_text("[client]\nprotocol=SOCKET\nuser=root\nsocket=" + self.mysql_socket + "\npassword=" + password + "\n")
                self._root_cnf.chmod(0o600)
                del password
                self.mysql_version = self.admin("SELECT VERSION();")
                need(re.fullmatch(r"8\.0\.\d+[-+.A-Za-z0-9]*", self.mysql_version) is not None, "MYSQL_80_REQUIRED")
                ident = self.admin("SELECT @@datadir, @@port;").split("\t")
                need(len(ident) == 2 and Path(ident[0]).resolve(strict=True).is_relative_to(self.private_dir)
                     and ident[1] == str(self.mysql_port) and Path(self.mysql_socket).resolve().is_relative_to(self.private_dir), "NONPRIVATE_MYSQL")
                self.phase = "FRESH_PRIVATE_RUNTIME_READY"
                return self
            except Exception:
                self.close()
                raise
    return RestoreRuntime


def guard_sql(sql):
    need(not re.search(r"(?im)^\s*(?:USE\b|SOURCE\b(?![ \t]+ENUM[ \t]*\()|\\[!.]|DROP\s+DATABASE\b|LOAD\s+DATA\b|SET\s+GLOBAL\b)", sql), "DDL_SCHEMA_ESCAPE")
    need(not re.search(r"(?i)\b(?:INTO\s+(?:OUTFILE|DUMPFILE)|LOAD_FILE\s*\()", sql), "DDL_FILE_ESCAPE")


def board_restore(runtime, root, manifest, snapshot_root, snapshot, artifacts, report):
    database = runtime.alias("qa742board_" + secrets.token_hex(6), "OWNED_BOARD_SCHEMA")
    runtime.admin(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    need(runtime.admin("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();", database=database) == "0", "BOARD_SCHEMA_NOT_EMPTY")
    accounts = {}
    for role in ("client", "placement", "staff", "security_writer", "public"):
        user = runtime.alias("qa742_" + secrets.token_hex(6), "ROLE_BOARD_" + role.upper())
        password = secrets.token_hex(32)
        runtime.admin(f"CREATE USER '{user}'@'127.0.0.1' IDENTIFIED BY '{password}';")
        # Source DDL grants its required object privileges. No blanket DML grant
        # is needed for restore/public-read acceptance; imports use owned admin.
        accounts[role] = {"username": user, "password": password, "grant_host": "127.0.0.1"}
    bindings = {"viksale_board_20261115": database,
                "vs_board_public_view": runtime.alias("qa742view_" + secrets.token_hex(6), "ROLE_BOARD_VIEW_DEFINER"),
                "vs_board_placement_edges": runtime.alias("qa742edge_" + secrets.token_hex(6), "ROLE_BOARD_EDGE_DEFINER"),
                **{"vs_new_board_" + role: account["username"] for role, account in accounts.items()}}
    receipt = {"fresh_empty_schema_verified": True, "ddl": [],
               "binding_adaptations": {old: runtime.execution_aliases[new] for old, new in bindings.items()},
               "prepared_snapshot_imported": False, "application_php_changed": False,
               "native_creation_or_moderation_reexecuted": False, "native_login_executed": False}
    report["board"] = receipt
    entries = {e["path"]: e for e in manifest["ddl"]}
    for index, name in enumerate(BOARD_ORDER, 1):
        runtime.phase = "BOARD_DDL_" + str(index)
        raw = pin(root, entries["ddl/" + name])
        source = emit(artifacts, f"RESTORE-SQL/board-source-{index:02d}-{name.replace('/', '-')}", raw)
        sql = raw.decode("utf-8-sig")
        for old, new in bindings.items():
            sql = sql.replace(old, new)
        need("viksale_board_20261115" not in sql and "vs_new_board_" not in sql, "BOARD_BINDING_NOT_ADAPTED")
        guard_sql(sql)
        runtime.admin(sql, database=database)
        receipt["ddl"].append({"source_path": name, "source_sha256": digest(raw),
                               "executed_sha256": digest(sql.encode("utf-8")), "source_artifact": source["path"], "status": "PASS"})
    relations = runtime.admin("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME;", database=database).splitlines()
    need(set(REQUIRED_RELATIONS) <= set(relations), "BOARD_RELATION_CLOSURE")
    receipt["relation_count"] = len(relations)
    receipt["required_relation_closure"] = {name: True for name in REQUIRED_RELATIONS}
    runtime.phase = "BOARD_SNAPSHOT_IMPORT"
    sql_body = pin(snapshot_root, snapshot["sql"])
    guard_sql(sql_body.decode("utf-8"))
    runtime.admin(sql_body.decode("utf-8"), database=database)
    receipt["prepared_snapshot_imported"] = True
    receipt["snapshot_sql_sha256"] = digest(sql_body)
    storage = {}
    for name in ("client-sessions", "staff-sessions", "draft-photos", "tmp", "logs", "shop-strip-media"):
        path = runtime.private_dir / "state" / name
        path.mkdir(mode=0o700, parents=True)
        storage[name] = str(path)
    receipt["media"] = []
    for entry in snapshot["media"]:
        body = pin(snapshot_root, entry)
        evidence = emit(artifacts, "RESTORE-MEDIA/" + Path(entry["path"]).name, body)
        if entry["storage_name"] is not None:
            need(re.fullmatch(r"[a-f0-9]{32}\.webp", entry["storage_name"]) is not None, "MEDIA_STORAGE_NAME")
            target = Path(storage["draft-photos"]) / entry["storage_name"]
            write_private(target, body)
            need(digest(target.read_bytes()) == entry["sha256"], "RESTORED_MEDIA_PIN")
        receipt["media"].append({**evidence, "role": entry["role"], "copied_to_private_store": entry["storage_name"] is not None})
    keys = {name: secrets.token_hex(32) for name in ("customer", "staff", "device", "placement", "remember", "customer_sso", "staff_sso")}
    config = {"version": 1, "enabled": True, "board_origin": runtime.origin, "shop_origin": runtime.shop_origin,
              "storage": storage, "keys": keys, "mail": {"enabled": False, "send": None},
              "database": {"name": database, "host": "127.0.0.1", "port": runtime.mysql_port,
                           "server_version": runtime.mysql_version, "accounts": accounts},
              "features": {}, "registration": {"enabled": False, "mode": "HOSTED_NATIVE_EMAIL"}}
    encoded = base64.b64encode(json.dumps(config, separators=(",", ":")).encode())
    write_private(runtime.app_root / "config/full-board.php", b"<?php declare(strict_types=1); return json_decode(base64_decode('" + encoded + b"', true), true, 512, JSON_THROW_ON_ERROR);\n")
    for name in manifest["config"]:
        write_private(runtime.app_root / "config" / name, read_file(root / "config", name))
    (runtime.app_root / "private/web-files").mkdir(mode=0o700, exist_ok=True)
    write_private(runtime.app_root / "public_html/config/database.php", b"<?php declare(strict_types=1); function boardPublicDatabase(): PDO { return vsFullBoardDatabase('public'); }\n")
    receipt["runtime_configuration"] = {"fresh_generated_keys": True, "keys_exported": False, "credentials_exported": False,
                                        "source_loader_replaced_only_in_disposable_copy": True,
                                        "mail_enabled": False, "registration_enabled": False, "sessions_seeded": False,
                                        "all_feature_gates_default_closed": True, "public_principal_uses_exact_source_view_grants": True}
    return database


def shop_restore(runtime, root, manifest, report):
    database = runtime.alias("qa742shop_" + secrets.token_hex(6), "OWNED_SHOP_SCHEMA")
    runtime.admin(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    need(runtime.admin("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();", database=database) == "0", "SHOP_SCHEMA_NOT_EMPTY")
    receipt = {"fresh_empty_schema_verified": True, "ddl": [], "checkout_executed": False,
               "native_http_executed": False, "app_root_separate_from_board": True, "synthetic_source_seeds_only": True}
    report["shop"] = receipt
    for index, name in enumerate(manifest["ddl_order"], 1):
        runtime.phase = "SHOP_DDL_" + str(index)
        body = pin(root, dict(path=name, **manifest["other_files"][name]))
        source = emit(runtime.artifacts, f"RESTORE-SQL/shop-source-{index:02d}-{name.removeprefix('ddl/').replace('/', '-')}", body)
        sql = body.decode("utf-8-sig")
        guard_sql(sql)
        runtime.admin(sql, database=database)
        receipt["ddl"].append({"source_path": name, "source_sha256": digest(body),
                               "executed_sha256": digest(sql.encode("utf-8")), "source_artifact": source["path"], "status": "PASS"})
    tables = runtime.admin("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME;", database=database).splitlines()
    need({"vs_shop_checkouts", "vs_biz_orders", "vs_biz_order_items", "vs_biz_products", "vs_biz_stock", "users", "admins"} <= set(tables), "SHOP_RELATION_CLOSURE")
    counts = runtime.admin("SELECT (SELECT COUNT(*) FROM vs_shop_checkouts),(SELECT COUNT(*) FROM vs_biz_orders),(SELECT COUNT(*) FROM vs_biz_order_items),(SELECT COALESCE(SUM(reserved),0) FROM vs_biz_stock),(SELECT COUNT(*) FROM vs_biz_products p JOIN vs_biz_stock s ON s.product_id=p.id AND s.company_id=p.company_id WHERE p.id=32055 AND s.wh_id=32100 AND s.qty=6);", database=database)
    need(counts == "0\t0\t0\t0\t1", "SHOP_RESTORED_SEED_STATE")
    receipt.update(relation_count=len(tables), checks={"orders": 0, "items": 0, "checkouts": 0, "reserved_units": 0,
                                                      "prepared_product_stock_link": 1}, status="PASS_SCHEMA_AND_SYNTHETIC_SEED_RESTORE")


def board_readback(runtime, database, snapshot, artifacts, report):
    ids = snapshot["ids"]
    a, d, p, m, o = (ids[k] for k in ("listing", "draft", "photo", "moderation", "owner"))
    approved = next(e for e in snapshot["media"] if e["role"] == "approved_webp")
    counts = snapshot["expected_counts"]
    count_sql = "SELECT " + ",".join("(SELECT COUNT(*) FROM " + name + ")" for name in counts) + ";"
    need(runtime.admin(count_sql, database=database) == "\t".join(str(v) for v in counts.values()), "RESTORE_LINK_COUNTS")
    sql = ("SELECT a.id,a.status,d.id,p.id,m.id,m.action,r.file_sha256,r.source_sha256=p.file_sha256,"
           "r.owner_id=a.user_account_id,r.draft_id=d.id,r.photo_position=1,r.source_rotation=0 "
           "FROM ads a JOIN vs_addad_drafts d ON d.listing_id=a.id AND d.user_id=a.user_account_id "
           "JOIN vs_addad_photos p ON p.draft_id=d.id AND p.listing_id=a.id AND p.user_id=d.user_id "
           "JOIN ad_moderation m ON m.ad_id=a.id "
           "JOIN vs_ad_review_photos r ON r.ad_id=a.id AND r.moderation_id=m.id AND r.photo_id=p.id "
           f"WHERE a.id={a} AND a.user_account_id={o};")
    expected = "\t".join((str(a), "active", str(d), str(p), str(m), "approve", approved["sha256"], "1", "1", "1", "1", "1"))
    need(runtime.admin(sql, database=database) == expected, "RESTORE_SAME_ID_LINKAGE")
    need(runtime.admin(f"SELECT COUNT(*),MIN(photo_id),MIN(file_sha256) FROM vs_public_approved_photos WHERE ad_id={a};", database=database)
         == "\t".join(("1", str(p), approved["sha256"])), "RESTORE_APPROVED_VIEW")
    need(runtime.admin(f"SELECT chat_only_private,settlement_id,JSON_UNQUOTE(JSON_EXTRACT(custom_data,'$.local_test')) FROM ads WHERE id={a};", database=database)
         == "1\t33001\tfalse", "RESTORE_NORMAL_PUBLIC_VISIBILITY")
    runtime.phase = "RESTORED_PUBLIC_HTTP"
    runtime.start_site()
    card, image = f"/ad/{a}/", f"/ad/{a}/photo/{p}.webp"
    http = []
    for name, path in (("restored_public_card", card), ("restored_public_photo", image)):
        status, headers, body = runtime.exchange("GET", path, headers={"User-Agent": "VikSale synthetic restore readback"})
        http.append({"step": name, "method": "GET", "path": path, "status": status,
                     "response_bytes": len(body), "response_sha256": digest(body)})
        report["board"]["http"] = http
        need(status == 200, "RESTORE_PUBLIC_HTTP_STATUS")
        if name == "restored_public_card":
            need(snapshot["title"].encode() in body and image.encode() in body, "RESTORE_CARD_PHOTO_LINK")
        else:
            values = [value for key, value in headers if key.lower() == "content-type"]
            need(values == ["image/webp"] and len(body) == approved["bytes"] and digest(body) == approved["sha256"]
                 and body[:4] == b"RIFF" and body[8:12] == b"WEBP", "RESTORE_PUBLIC_PHOTO_BYTES")
            emit(artifacts, "RESTORE-MEDIA/restored-public-http.webp", body)
    need(runtime.admin(count_sql, database=database) == "\t".join(str(v) for v in counts.values()), "RESTORE_READBACK_CHANGED_COUNTS")
    report["board"].update(status="PASS_PREPARED_SNAPSHOT_RESTORE_AND_PUBLIC_READ", ids=ids,
                           linkage_counts=counts, same_listing_id=True, public_image_exact_snapshot_bytes=True,
                           local_test_used=False, native_http_requests=2, native_http_methods=["GET"],
                           login_upload_publish_moderation_requests=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--isolation-mode", required=True)
    args = parser.parse_args()
    report = {"schema": SCHEMA, "status": "BLOCKED", "phase": "GUARDS", "started_at_utc": utc(),
              "outcome": {"steps": []}, "timeweb_requests": 0, "production_data_read": False,
              "production_database_dumped": False, "external_mail_sent": False, "mail_runtime_executed": False,
              "real_payments": False, "prior_acceptance_suites_reexecuted": False,
              "isolation": {"mode": "DISPOSABLE_VM_LOOPBACK", "fresh_owned_mysql_only": True,
                            "service_bind": "127.0.0.1", "external_php_network_and_shell_functions_disabled": True,
                            "kernel_egress_firewall_claimed": False},
              "cleanup": {"completed": False}, "secrets_emitted": False}
    runtime = None
    work = None
    artifacts = None
    native = None
    try:
        need(args.isolation_mode == "DISPOSABLE_VM_LOOPBACK" and os.name == "posix" and os.getuid() == 0
             and "microsoft" in os.uname().release.lower(), "DISPOSABLE_WSL1_REQUIRED")
        need(args.package_root == PACKAGE and PACKAGE.resolve(strict=True) == PACKAGE and not PACKAGE.is_symlink()
             and args.artifact_dir == ARTIFACTS and not ARTIFACTS.is_symlink(), "RUNTIME_ROOT_SCOPE")
        os_release = Path("/etc/os-release").read_text()
        need(re.search(r"^ID=ubuntu$", os_release, re.M) and re.search(r'^VERSION_ID="24\.04"$', os_release, re.M), "UBUNTU_2404_REQUIRED")
        ARTIFACTS.mkdir(mode=0o700, exist_ok=True)
        need(ARTIFACTS.resolve(strict=True) == ARTIFACTS and not any(ARTIFACTS.iterdir()), "ARTIFACT_ROOT_NOT_FRESH")
        artifacts = ARTIFACTS
        own_manifest = json.loads(read_file(PACKAGE, "RESTORE-INPUT-MANIFEST.json"))
        verify_entries(PACKAGE, own_manifest["files"])
        report["input_manifest_sha256"] = digest(read_file(PACKAGE, "RESTORE-INPUT-MANIFEST.json"))
        work = Path(tempfile.mkdtemp(prefix="qa742-restore-inputs-", dir="/tmp")).resolve()
        roots, archive_receipts = {}, []
        for role in ARCHIVES:
            roots[role], receipt = extract(PACKAGE, work, role)
            archive_receipts.append(receipt)
        board_manifest, shop_manifest, manifests_receipt = manifests(roots)
        emit(artifacts, "RESTORE-MATERIALIZATION.json", json_bytes({"archives": archive_receipts, "manifests": manifests_receipt}))
        report["outcome"]["steps"].append({"name": "FOUR_EXACT_ARCHIVES_MATERIALIZED_AND_PINNED", "status": "PASS", "files": sum(x["materialized_files"] for x in archive_receipts)})
        report["component_scope"] = manifests_receipt
        report["outcome"]["steps"].append({"name": "NATIVE_FILES_RESTORED_SEPARATE_ROOT", "status": "PASS", "app_files": 383, "runtime_reexecuted": False})
        report["outcome"]["steps"].append({"name": "MAIL_CANDIDATE_MATERIALIZED_ONLY", "status": "PASS", "files": 11, "activated": False})
        snapshot_root = PACKAGE / "snapshot"
        snapshot = json.loads(read_file(snapshot_root, "SNAPSHOT.json"))
        need(snapshot["schema"] == "viksale.qa742.synthetic-snapshot/v1"
             and snapshot["production_data_read"] is False and snapshot["historical_qa73_rows_reconstructed"] is False, "SNAPSHOT_SCOPE")
        pin(snapshot_root, snapshot["sql"])
        for entry in snapshot["media"]:
            pin(snapshot_root, entry)
        emit(artifacts, "RESTORE-MEDIA/SNAPSHOT.json", read_file(snapshot_root, "SNAPSHOT.json"))
        native = load_runtime(roots["board"])
        cls = runtime_type(native)
        runtime = cls(roots["board"] / "inputs/app", board_manifest, artifacts)
        report["phase"] = "RUNTIME"
        with runtime:
            versions = runtime.safe_versions()
            versions.pop("timeweb_php_observed", None)
            cgi_raw = runtime._run([runtime.php_cgi, "-n", "-v"], timeout=15).stdout
            cgi_version = re.search(rb"^PHP (8\.3\.[0-9]+) \(cgi-fcgi\)", cgi_raw)
            need(cgi_version is not None, "CGI_VERSION_SHAPE")
            versions.update(php_cgi=cgi_version[1].decode("ascii"), php_cgi_sapi="cgi-fcgi",
                            cgi_version_measured_from_binary=True)
            versions.update(python=sys.version.split()[0], prior_php_lint_repeated=False,
                            timeweb_web_runtime_proven=False, smtp_listener_started=False)
            raw = runtime._run(["/usr/bin/dpkg-query", "-W", "-f", "${Package}\t${Version}\n", *PACKAGES], timeout=20).stdout
            package_versions = {}
            for line in raw.decode("ascii", "strict").splitlines():
                parts = line.split("\t")
                need(len(parts) == 2 and parts[0] in PACKAGES and re.fullmatch(r"[A-Za-z0-9.+:~_-]{1,100}", parts[1]), "PACKAGE_VERSION_SHAPE")
                package_versions[parts[0]] = parts[1]
            need(set(package_versions) == set(PACKAGES), "PACKAGE_VERSION_SET")
            versions["packages"] = package_versions
            report["runtime"] = versions
            emit(artifacts, "RESTORE-VERSIONS.json", json_bytes(versions))
            report["phase"] = "BOARD_RESTORE"
            database = board_restore(runtime, roots["board"] / "inputs", board_manifest, snapshot_root, snapshot, artifacts, report)
            report["outcome"]["steps"].append({"name": "BOARD_SCHEMA_AND_PREPARED_SYNTHETIC_SNAPSHOT_RESTORED", "status": "PASS", "ddl_files": 15, "snapshot_sql_sha256": snapshot["sql"]["sha256"]})
            report["phase"] = "SHOP_RESTORE"
            shop_restore(runtime, roots["shop"] / "inputs", shop_manifest, report)
            report["outcome"]["steps"].append({"name": "SHOP_SCHEMA_AND_EXISTING_SYNTHETIC_SEED_RESTORED", "status": "PASS", "ddl_files": 27, "checkout_reexecuted": False})
            report["phase"] = "BOARD_PUBLIC_READBACK"
            board_readback(runtime, database, snapshot, artifacts, report)
            report["outcome"]["steps"].append({"name": "RESTORED_ONE_ID_PUBLIC_CARD_AND_EXACT_PHOTO", "status": "PASS", "http_gets": 2})
            need(runtime.inbox.accepted == 0 and runtime._smtp is None, "UNEXPECTED_MAIL_RUNTIME")
            report["status"] = "PASS"
    except Exception as error:
        safe = str(error)
        known = isinstance(error, RestoreBlocked) or (native is not None and isinstance(error, native.RuntimeFailure))
        report["reason"] = safe if known and re.fullmatch(r"[A-Z0-9_]{1,100}", safe) else "RESTORE_INPUT_OR_RUNTIME_ERROR"
        report["exception_class"] = type(error).__name__
        report["status"] = "FAIL" if runtime is not None and report["phase"] not in ("GUARDS", "RUNTIME") else "BLOCKED"
        report["outcome"]["steps"].append({"name": report["phase"], "status": report["status"], "reason": report["reason"]})
    finally:
        runtime_cleanup = {"attempted": False, "processes_stopped": True, "private_tree_removed": True, "otp_ram_cleared": True}
        if runtime is not None:
            # Safe and idempotent even when __enter__ failed and cleaned itself.
            if not runtime.cleanup_ok:
                runtime.close()
            runtime_cleanup = runtime.cleanup_report
            report["runtime_phase"] = runtime.phase
            if runtime.last_child_failure:
                report["last_child_failure"] = runtime.last_child_failure
            if artifacts is not None:
                emit(artifacts, "RESTORE-SQL-LEDGER.json", json_bytes({"scope": "All harness-issued SQL, safely aliased. Native public SQL (including connection SET SESSION) follows pinned unchanged PHP and is not captured here.",
                     "auth_literals_redacted": True, "no_working_database_rows": True, "statements": runtime.sql_records}))
        input_cleanup = True
        if work is not None:
            try:
                shutil.rmtree(work)
                input_cleanup = not work.exists()
            except OSError:
                input_cleanup = False
        completed = input_cleanup and (runtime is None or runtime.cleanup_ok)
        report["cleanup"] = {"completed": completed, "materialized_input_tree_removed": input_cleanup,
                              "runtime": runtime_cleanup, "windows_wsl_removal_requires_separate_executor_receipt": True}
        if not completed:
            report.update(status="BLOCKED", reason="CLEANUP_FAILED")
        report["finished_at_utc"] = utc()
        report["limits"] = ["Scenario source packages, not a complete working-site backup",
                            "Native and mail: verified file restore only; previous accepted runtime results inherited",
                            "Shop: fresh schema and existing synthetic seed import; no new checkout or UI acceptance",
                            "Board: prepared synthetic SQL/media snapshot restored; two public GETs only; no new login/upload/moderation acceptance",
                            "No Timeweb web/database/recipient-route readiness claim", "No offline OS/package cache supplied"]
        if artifacts is not None:
            inventory = []
            for path in sorted(artifacts.rglob("*")):
                if path.is_file():
                    body = path.read_bytes()
                    inventory.append({"path": str(path.relative_to(artifacts)), "bytes": len(body), "sha256": digest(body)})
            need(len(inventory) < 198 and sum(x["bytes"] for x in inventory) < 11 * 1024 * 1024, "ARTIFACT_TOTAL_LIMIT")
            emit(artifacts, "RESTORE-ARTIFACTS.json", json_bytes({"files": inventory}))
            emit(artifacts, "QA742-RESTORE-RESULT.json", json_bytes(report))
    print(json.dumps({"status": report["status"], "artifact": "QA742-RESTORE-RESULT.json",
                      "steps": len(report["outcome"]["steps"]), "cleanup": report["cleanup"]["completed"]}, separators=(",", ":")), flush=True)
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        # A failed evidence write must not emit a traceback, local paths or
        # incidental child/output values. The outer wrapper retains artifacts.
        print(json.dumps({"status": "BLOCKED", "artifact": "QA742-RESTORE-RESULT.json", "steps": 0, "cleanup": False}, separators=(",", ":")), flush=True)
        exit_code = 2
    raise SystemExit(exit_code)
