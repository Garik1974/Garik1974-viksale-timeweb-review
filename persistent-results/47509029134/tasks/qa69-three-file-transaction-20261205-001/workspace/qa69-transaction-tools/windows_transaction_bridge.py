"""Standard inbox -> pinned disposable WSL1 -> filesystem transaction tests.

No PHP/MySQL/mail/auth/application provisioning or host calls. The fixture
installer core runs only against freshly generated private Linux trees.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wsl_bootstrap import DisposableWSL, RuntimeBlocked

TASK_ID = "qa69-three-file-transaction-20261205-001"
REPORT_NAME = "qa69-filesystem-transactions.json"


class IsolatedWSL(DisposableWSL):
    def run_windows(self, argv, **kwargs):
        private = self.private_dir.resolve()
        persisted = [Path.cwd().resolve()]
        for key in ("CLOUD_TASK_WORKSPACE", "CLOUD_TASK_ARTIFACTS", "CLOUD_SHARED_WORKSPACE", "GITHUB_WORKSPACE"):
            if os.environ.get(key):
                persisted.append(Path(os.environ[key]).resolve())
        if os.environ.get("CLOUD_SANDBOX_HELPERS"):
            persisted.append(Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve().parent)
        if any(private.is_relative_to(path) or path.is_relative_to(private) for path in persisted):
            raise RuntimeBlocked("PRIVATE_IMPORT_OVERLAPS_PERSISTED_WORKSPACE")
        return super().run_windows(argv, **kwargs)


EXTRACT_INPUT = r'''
import hashlib,json,pathlib,re,stat,sys,tempfile,zipfile
archive,expected=sys.argv[1:]
if not re.fullmatch(r"[a-f0-9]{64}",expected):raise SystemExit(2)
body=pathlib.Path(archive).read_bytes()
if len(body)>8*1024*1024 or hashlib.sha256(body).hexdigest()!=expected:raise SystemExit(2)
root=pathlib.Path(tempfile.mkdtemp(prefix="qa69-inputs-",dir="/tmp"));root.chmod(0o700)
payload=root/"payload";payload.mkdir(mode=0o700)
with zipfile.ZipFile(archive) as z:
    infos=z.infolist();names=set();total=0
    if not infos or len(infos)>128:raise SystemExit(2)
    for item in infos:
        name=item.filename;p=pathlib.PurePosixPath(name)
        if (p.is_absolute() or "\\" in name or p.as_posix()!=name or item.is_dir()
            or any(x in ("",".","..") or ":" in x for x in name.split("/")) or name in names
            or stat.S_IFMT(item.external_attr>>16) not in (0,stat.S_IFREG) or item.flag_bits&1
            or p.parts[0] not in ("runtime","harness","deployment","verification","review",
                                  "README.md","AUTHORIZATION.md","REPOSITORY-STATE.json","MANIFEST.json")):
            raise SystemExit(2)
        names.add(name);total+=item.file_size
        if item.file_size>2*1024*1024 or total>16*1024*1024:raise SystemExit(2)
    manifest=json.loads(z.read("MANIFEST.json"));expected_names=set()
    for item in manifest["files"]:
        name=item["path"]
        if name in expected_names or name=="MANIFEST.json" or name not in names:raise SystemExit(2)
        expected_names.add(name);raw=z.read(name)
        if len(raw)!=item["bytes"] or hashlib.sha256(raw).hexdigest()!=item["sha256"]:raise SystemExit(2)
    if names!=expected_names|{"MANIFEST.json"}:raise SystemExit(2)
    required={"runtime/wsl_bootstrap.py","runtime/windows_transaction_bridge.py",
              "harness/run.py","harness/harness-manifest.json","deployment/implement.py"}
    if not required<=names:raise SystemExit(2)
    for item in infos:
        target=payload.joinpath(*pathlib.PurePosixPath(item.filename).parts)
        target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with target.open("xb") as out:out.write(z.read(item))
        target.chmod(0o600)
(root/"reports").mkdir(mode=0o700)
print(json.dumps({"root":str(root),"files":len(names),"source_sha256_verified":True},separators=(",",":")))
'''


def small_json(raw, maximum):
    if not isinstance(raw, bytes) or len(raw) > maximum:
        raise RuntimeBlocked("SANITIZED_REPORT_SIZE")
    try:
        result = json.loads(raw.decode("utf-8"))
    except Exception:
        raise RuntimeBlocked("SANITIZED_REPORT_INVALID_JSON") from None
    if not isinstance(result, dict):
        raise RuntimeBlocked("SANITIZED_REPORT_SHAPE")
    return result


def write_artifacts(destination, archive, bridge, result):
    output = Path(destination)
    output.mkdir(parents=True, exist_ok=True)
    encode = lambda value: (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    members = {"evidence/QA69-WINDOWS-TRANSACTION-BRIDGE.json": encode(bridge)}
    (output / "QA69-WINDOWS-TRANSACTION-BRIDGE.json").write_bytes(encode(bridge))
    if result is not None:
        members["evidence/QA69-FILESYSTEM-TRANSACTIONS.json"] = encode(result)
        (output / "QA69-FILESYSTEM-TRANSACTIONS.json").write_bytes(encode(result))
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith(("deployment/", "verification/", "review/")) or name in (
                    "README.md", "AUTHORIZATION.md", "REPOSITORY-STATE.json"):
                target = name
            elif name.startswith(("runtime/", "harness/")):
                target = "testing/" + name
            elif name == "MANIFEST.json":
                target = "evidence/INPUT-MANIFEST.json"
            else:
                raise RuntimeBlocked("ARTIFACT_MEMBER_SCOPE")
            if target in members:
                raise RuntimeBlocked("ARTIFACT_MEMBER_COLLISION")
            members[target] = z.read(name)
    inventory = {"schema": "viksale.qa69.transaction-artifact-manifest/v1", "task_id": TASK_ID,
        "status": bridge["status"], "host_changed": False, "manifest_self_excluded": True,
        "files": [{"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                  for name, raw in sorted(members.items())]}
    members["MANIFEST.json"] = encode(inventory)
    package = output / "VikSale-QA69-Three-file-installation.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo("VikSale-QA69-Three-file-installation/" + name, (2026, 12, 5, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw)
    raw = package.read_bytes()
    (output / "QA69-PACKAGE-RECEIPT.json").write_bytes(encode({
        "schema": "viksale.qa69.transaction-package-receipt/v1", "task_id": TASK_ID,
        "status": bridge["status"], "package": package.name, "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(), "files": len(members),
        "contains_installer_source": True, "contains_host_config_or_fixture_values": False,
        "timeweb_changed": False, "application_runtime_acceptance": False,
    }))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    report = {"schema": "viksale.qa69.windows-filesystem-validation/v1", "task_id": TASK_ID,
        "status": "BLOCKED", "phase": "INPUT_ARCHIVE", "timeweb_requests": 0,
        "host_changed": False, "application_tests_executed": False,
        "php_sql_auth_http_mail_executed": False, "fixture_model": "private-synthetic-filesystem",
        "additional_packages_installed": False, "github_credentials_used_by_runtime": False,
        "workflow_changed": False, "windows_features_changed": False,
        "reboot_requested": False, "wsl_version_requested": 1, "wsl_cleanup_ok": False}
    destination = os.environ.get("CLOUD_TASK_ARTIFACTS", "")
    archive = args.input_archive.resolve(strict=True)
    if (args.input_archive.is_symlink() or not archive.is_file()
            or not re.fullmatch(r"[a-f0-9]{64}", args.sha256)
            or archive.stat().st_size > 8 * 1024 * 1024
            or hashlib.sha256(archive.read_bytes()).hexdigest() != args.sha256
            or Path(destination).name != "artifacts" or Path(destination).parent.name != TASK_ID):
        raise RuntimeBlocked("INPUT_ARCHIVE_OR_TASK_CONTEXT")
    report["input_archive_sha256"] = args.sha256
    commit = os.environ.get("QA69_VERIFIED_COMMIT", "")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise RuntimeBlocked("CHECKOUT_COMMIT_NOT_VERIFIED")
    report["workflow_commit"] = commit
    runtime = IsolatedWSL(budget=1300)
    result = None
    try:
        report["phase"] = "WSL1_BOOT"
        with runtime:
            report["phase"] = "INPUT_TRANSFER"
            mapped = runtime.linux(["/usr/bin/wslpath", "-a", str(archive)], timeout=15).stdout.decode("utf-8", "strict").strip()
            if not mapped.startswith("/mnt/") or any(char in mapped for char in ("\r", "\n", "\0")):
                raise RuntimeBlocked("INPUT_MOUNT_PATH_INVALID")
            extracted = small_json(runtime.linux([
                "/usr/bin/python3", "-I", "-c", EXTRACT_INPUT, mapped, args.sha256,
            ], timeout=30).stdout, 2048)
            linux_root = extracted.get("root", "")
            if not re.fullmatch(r"/tmp/qa69-inputs-[A-Za-z0-9_-]+", linux_root):
                raise RuntimeBlocked("LINUX_PRIVATE_PATH_INVALID")
            payload = linux_root + "/payload"
            report["phase"] = "FILESYSTEM_TRANSACTION_HARNESS"
            tested = runtime.linux([
                "/usr/bin/python3", "-I", payload + "/harness/run.py",
                "--deployment", payload + "/deployment", "--artifacts", linux_root + "/reports",
            ], timeout=300, check=False)
            summary = small_json(tested.stdout, 4096)
            if summary.get("artifact") != REPORT_NAME:
                raise RuntimeBlocked("HARNESS_REPORT_NOT_PRODUCED")
            result = small_json(runtime.linux([
                "/bin/cat", linux_root + "/reports/" + REPORT_NAME,
            ], timeout=15).stdout, 131072)
            if (result.get("schema") != "viksale.qa69.filesystem-transactions/v1"
                    or result.get("secrets_emitted") is not False or result.get("timeweb_requests") != 0
                    or result.get("application_tests_executed") is not False
                    or result.get("php_sql_auth_http_mail_executed") is not False):
                raise RuntimeBlocked("HARNESS_REPORT_CONTRACT")
            report["harness_status"] = result.get("status")
            report["transaction_cases_completed"] = result.get("transaction_cases_completed") is True
            report["status"] = ("PASS" if tested.returncode == 0 and result.get("status") == "PASS"
                                and report["transaction_cases_completed"] else "FAIL")
        report["phase"] = "FINISHED"
    except RuntimeBlocked as error:
        report["reason"] = str(error)
        report["runtime_phase"] = runtime.phase
        report["tool_exit"] = runtime.tool_exit
    except Exception:
        report["reason"] = "TRANSACTION_BRIDGE_FAILED"
    finally:
        report["wsl_cleanup_ok"] = runtime.cleanup_ok
        if report["status"] == "PASS" and not runtime.cleanup_ok:
            report.update(status="FAIL", reason="OWNED_RUNTIME_CLEANUP_FAILED")
    write_artifacts(destination, archive, report, result)
    print(json.dumps({"task_id": TASK_ID, "status": report["status"],
                     "wsl_cleanup_ok": report["wsl_cleanup_ok"], "timeweb_changed": False}, separators=(",", ":")))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeBlocked as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error)}, separators=(",", ":")))
        raise SystemExit(2)
