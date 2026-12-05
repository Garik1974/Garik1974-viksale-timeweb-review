"""Standard inbox -> disposable WSL1 transport -> full Linux QEMU guest.

The reviewed private rename probe executes in the guest on private tmpfs.
No PHP/MySQL/mail/auth/application execution or Timeweb calls are involved.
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

TASK_ID = "qa69-three-file-transaction-20261205-003"
GUEST_REPORT_NAME = "linux-kernel-guest.json"
EXPECTED_CASES = {
    "private_three_call_sequence", "existing_probe_refused_without_changes",
}
EXPECTED_STAGES = [
    {"stage": "NOREPLACE_EXISTING", "flag": 1, "return_code": -1, "errno": 17, "postcondition": True},
    {"stage": "EXCHANGE", "flag": 2, "return_code": 0, "errno": 0, "postcondition": True},
    {"stage": "NOREPLACE_ABSENT", "flag": 1, "return_code": 0, "errno": 0, "postcondition": True},
]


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
            or p.parts[0] not in ("runtime","harness","diagnostics","review",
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
    required={"runtime/wsl_bootstrap.py","runtime/windows_transaction_bridge.py","runtime/linux_kernel_guest.py",
              "harness/run.py","harness/harness-manifest.json","diagnostics/probe_private_rename.py"}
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


def write_artifacts(destination, archive, bridge, result, guest):
    output = Path(destination)
    output.mkdir(parents=True, exist_ok=True)
    encode = lambda value: (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    members = {"evidence/QA69-WINDOWS-TRANSACTION-BRIDGE.json": encode(bridge)}
    (output / "QA69-WINDOWS-TRANSACTION-BRIDGE.json").write_bytes(encode(bridge))
    if result is not None:
        members["evidence/QA69-PRIVATE-RENAME-PROBE-TESTS.json"] = encode(result)
        (output / "QA69-PRIVATE-RENAME-PROBE-TESTS.json").write_bytes(encode(result))
    if guest is not None:
        members["evidence/QA69-LINUX-KERNEL-GUEST.json"] = encode(guest)
        (output / "QA69-LINUX-KERNEL-GUEST.json").write_bytes(encode(guest))
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith(("diagnostics/", "review/")) or name in (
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
    inventory = {"schema": "viksale.qa69.private-probe-artifact-manifest/v1", "task_id": TASK_ID,
        "status": bridge["status"], "host_changed": False, "manifest_self_excluded": True,
        "files": [{"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                  for name, raw in sorted(members.items())]}
    members["MANIFEST.json"] = encode(inventory)
    package = output / "VikSale-QA69-Private-rename-probe.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo("VikSale-QA69-Private-rename-probe/" + name, (2026, 12, 5, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw)
    raw = package.read_bytes()
    (output / "QA69-PACKAGE-RECEIPT.json").write_bytes(encode({
        "schema": "viksale.qa69.private-probe-package-receipt/v1", "task_id": TASK_ID,
        "status": bridge["status"], "package": package.name, "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(), "files": len(members),
        "contains_private_probe_source": True, "contains_installer_source": False,
        "contains_host_config_or_fixture_values": False,
        "timeweb_changed": False, "application_runtime_acceptance": False,
        "contains_full_linux_guest_receipt": guest is not None,
        "fixture_execution_environment": "full Linux QEMU TCG guest; WSL1 transport only",
    }))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    report = {"schema": "viksale.qa69.windows-filesystem-validation/v1", "task_id": TASK_ID,
        "status": "BLOCKED", "phase": "INPUT_ARCHIVE", "timeweb_requests": 0,
        "host_changed": False, "application_tests_executed": False,
        "php_sql_auth_http_mail_executed": False, "fixture_model": "private-rename-probe-sentinels",
        "workload": "PRIVATE_RENAME_PROBE", "installer_executed": False,
        "runtime_package_provisioning": "inside-owned-WSL-only", "github_credentials_used_by_runtime": False,
        "workflow_changed": False, "windows_features_changed": False,
        "reboot_requested": False, "wsl_version_requested": 1, "wsl_cleanup_ok": False,
        "fixture_execution_environment": "full Linux QEMU TCG guest; WSL1 transport only",
        "full_linux_kernel": False, "guest_tmpfs": False,
        "qemu_cleanup_ok": False, "guest_private_cleanup_ok": False}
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
    guest = None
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
            report["phase"] = "FULL_LINUX_KERNEL_GUEST"
            tested = runtime.linux([
                "/usr/bin/python3", "-I", payload + "/runtime/linux_kernel_guest.py",
                "--source-root", payload, "--report", linux_root + "/reports/" + GUEST_REPORT_NAME,
            ], timeout=1050, check=False)
            summary = small_json(tested.stdout, 4096)
            if summary.get("artifact") != GUEST_REPORT_NAME:
                raise RuntimeBlocked("GUEST_REPORT_NOT_PRODUCED")
            observed = small_json(runtime.linux([
                "/bin/cat", linux_root + "/reports/" + GUEST_REPORT_NAME,
            ], timeout=15).stdout, 131072)
            if (observed.get("schema") != "viksale.qa69.full-linux-guest/v1"
                    or observed.get("status") not in ("PASS", "BLOCKED", "FAIL")
                    or summary.get("status") != observed.get("status")
                    or observed.get("secrets_emitted") is not False
                    or observed.get("timeweb_requests") != 0
                    or observed.get("workload") != "PRIVATE_RENAME_PROBE"
                    or observed.get("installer_executed") is not False
                    or observed.get("probe_executed_in_wsl_parent") is not False
                    or observed.get("php_sql_auth_http_mail_executed") is not False):
                raise RuntimeBlocked("GUEST_REPORT_CONTRACT")
            candidate_result = observed.get("harness_result")
            if candidate_result is not None and (
                    not isinstance(candidate_result, dict)
                    or candidate_result.get("schema") != "viksale.qa69.private-rename-probe-tests/v1"
                    or candidate_result.get("secrets_emitted") is not False
                    or candidate_result.get("timeweb_requests") != 0
                    or candidate_result.get("application_tests_executed") is not False
                    or candidate_result.get("installer_executed") is not False
                    or candidate_result.get("production_cli_executed") is not False
                    or candidate_result.get("os_functions_monkeypatched") is not False
                    or candidate_result.get("php_sql_auth_http_mail_executed") is not False):
                raise RuntimeBlocked("HARNESS_REPORT_CONTRACT")
            guest, result = observed, candidate_result
            report["guest_status"] = guest["status"]
            for key in ("full_linux_kernel", "guest_tmpfs", "qemu_cleanup_ok"):
                report[key] = guest.get(key) is True
            report["guest_private_cleanup_ok"] = guest.get("private_cleanup_ok") is True
            cases = result.get("cases", {}) if result is not None else {}
            cleanup = result.get("cleanup", {}) if result is not None else {}
            all_cases = (isinstance(cases, dict) and set(cases) == EXPECTED_CASES
                         and all(isinstance(row, dict) and row.get("status") == "PASS" for row in cases.values()))
            sequence = cases.get("private_three_call_sequence", {}) if isinstance(cases, dict) else {}
            refusal = cases.get("existing_probe_refused_without_changes", {}) if isinstance(cases, dict) else {}
            probe_facts = (isinstance(sequence, dict) and isinstance(refusal, dict)
                and sequence.get("stages") == EXPECTED_STAGES and sequence.get("rename_calls") == 3
                and sequence.get("private_marker_bytes_written") == 12
                and sequence.get("three_target_and_old_backup_sentinels_unchanged") is True
                and refusal.get("reason") == "PROBE_DIRECTORY_EXISTS" and refusal.get("rename_calls") == 0
                and refusal.get("private_marker_bytes_written") == 0 and refusal.get("creation_attempted") is False
                and refusal.get("stages") == [] and refusal.get("all_fixture_bytes_and_identities_unchanged") is True)
            report["harness_status"] = result.get("status") if result is not None else None
            report["probe_cases_completed"] = (result is not None
                and result.get("probe_cases_completed") is True
                and result.get("fixture_count") == 1 and result.get("case_count") == 2
                and result.get("rename_calls") == 3 and all_cases and probe_facts
                and isinstance(cleanup, dict) and cleanup.get("own_private_roots_removed") is True)
            passed = (tested.returncode == 0 and guest["status"] == "PASS"
                and guest.get("harness_exitcode") == 0 and report["harness_status"] == "PASS"
                and report["probe_cases_completed"] and report["full_linux_kernel"]
                and report["guest_tmpfs"] and report["qemu_cleanup_ok"] and report["guest_private_cleanup_ok"])
            report["status"] = "PASS" if passed else "BLOCKED" if guest["status"] == "BLOCKED" else "FAIL"
            if not passed:
                report["reason"] = "GUEST_COMPLETION_GATE_NOT_PASSED"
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
    write_artifacts(destination, archive, report, result, guest)
    print(json.dumps({"task_id": TASK_ID, "status": report["status"],
                     "wsl_cleanup_ok": report["wsl_cleanup_ok"], "timeweb_changed": False}, separators=(",", ":")))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeBlocked as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error)}, separators=(",", ":")))
        raise SystemExit(2)
