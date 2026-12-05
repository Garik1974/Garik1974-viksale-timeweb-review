"""One standard inbox task: disposable WSL1 -> official packages -> QA63 HTTP.

Input is a reviewed SHA-pinned ZIP containing only runtime/, harness/, inputs/.
Only the harness's sanitized JSON is copied back. This entry point never asks
for or uses GitHub/Timeweb credentials, changes the workflow, or contacts a site.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wsl_bootstrap import DisposableWSL, RuntimeBlocked


class IsolatedWSL(DisposableWSL):
    def run_windows(self, argv, **kwargs):
        # Called first for WSL_STATUS, after mkdtemp but BEFORE import. Keep
        # the already submitted boot-only source frozen. The full import may
        # later contain private test config/data and must not enter artifacts.
        private = self.private_dir.resolve()
        persisted = [Path.cwd().resolve()]
        for key in ("CLOUD_TASK_WORKSPACE", "CLOUD_TASK_ARTIFACTS",
                    "CLOUD_SHARED_WORKSPACE", "GITHUB_WORKSPACE"):
            if os.environ.get(key):
                persisted.append(Path(os.environ[key]).resolve())
        helpers = os.environ.get("CLOUD_SANDBOX_HELPERS")
        if helpers:
            persisted.append(Path(helpers).resolve().parent)
        for root in persisted:
            if private.is_relative_to(root) or root.is_relative_to(private):
                raise RuntimeBlocked("PRIVATE_IMPORT_OVERLAPS_PERSISTED_WORKSPACE")
        return super().run_windows(argv, **kwargs)


# Executed by the imported distro's isolated Python, not by an application PHP.
EXTRACT_INPUT = r'''
import hashlib,json,os,pathlib,re,stat,sys,tempfile,zipfile
archive,expected=sys.argv[1:]
if not re.fullmatch(r"[a-f0-9]{64}",expected): raise SystemExit(2)
body=pathlib.Path(archive).read_bytes()
if len(body)>8*1024*1024 or hashlib.sha256(body).hexdigest()!=expected: raise SystemExit(2)
root=pathlib.Path(tempfile.mkdtemp(prefix="qa63-inputs-",dir="/tmp"))
root.chmod(0o700)
payload=root/"payload"
payload.mkdir(mode=0o700)
total=0
with zipfile.ZipFile(archive) as z:
    entries=z.infolist()
    if not entries or len(entries)>128: raise SystemExit(2)
    names=set()
    for item in entries:
        name=item.filename
        p=pathlib.PurePosixPath(name)
        if (p.is_absolute() or "\\" in name or p.as_posix()!=name.rstrip("/")
            or any(x in ("", ".", "..") for x in name.rstrip("/").split("/"))
            or p.parts[0] not in ("runtime","harness","inputs") or name in names
            or stat.S_ISLNK(item.external_attr>>16) or item.flag_bits&1): raise SystemExit(2)
        names.add(name)
        total+=item.file_size
        if item.file_size>2*1024*1024 or total>16*1024*1024: raise SystemExit(2)
        target=payload.joinpath(*p.parts)
        if item.is_dir():
            target.mkdir(mode=0o700,parents=True,exist_ok=True)
        else:
            target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with target.open("xb") as out: out.write(z.read(item))
            target.chmod(0o600)
for needed in ("runtime/linux_provision.py","runtime/native_runtime.py","harness/run.py","inputs/manifest.json"):
    if not (payload/needed).is_file(): raise SystemExit(2)
(root/"reports").mkdir(mode=0o700)
print(json.dumps({"root":str(root),"files":len(names),"source_sha256_verified":True},separators=(",",":")))
'''


def _json(raw, limit):
    if not isinstance(raw, bytes) or len(raw) > limit:
        raise RuntimeBlocked("SANITIZED_REPORT_SIZE")
    try:
        result = json.loads(raw.decode("utf-8"))
    except Exception:
        raise RuntimeBlocked("SANITIZED_REPORT_INVALID_JSON") from None
    if not isinstance(result, dict):
        raise RuntimeBlocked("SANITIZED_REPORT_SHAPE")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    report = {"schema": "viksale.qa72.commerce.windows-shop/v1", "status": "BLOCKED",
              "phase": "INPUT_ARCHIVE", "timeweb_requests": False,
              "github_credentials_used": False, "workflow_changed": False,
              "windows_features_changed": False, "reboot_requested": False,
              "wsl_version_requested": 1, "wsl_cleanup_ok": False}
    runtime = None
    board_report = None
    try:
        archive = args.input_archive.resolve(strict=True)
        if (archive.is_symlink() or not archive.is_file()
                or not re.fullmatch(r"[a-f0-9]{64}", args.sha256)
                or archive.stat().st_size > 8 * 1024 * 1024
                or hashlib.sha256(archive.read_bytes()).hexdigest() != args.sha256):
            raise RuntimeBlocked("INPUT_ARCHIVE_PIN_MISMATCH")
        report["input_archive_sha256"] = args.sha256
        runtime = IsolatedWSL(budget=1570)
        report["phase"] = "WSL1_BOOT"
        with runtime:
            report["phase"] = "INPUT_TRANSFER"
            mapped = runtime.linux(["/usr/bin/wslpath", "-a", str(archive)], timeout=15).stdout.decode("utf-8", "strict").strip()
            if not mapped.startswith("/mnt/") or any(c in mapped for c in ("\r", "\n", "\0")):
                raise RuntimeBlocked("INPUT_MOUNT_PATH_INVALID")
            copied = _json(runtime.linux(["/usr/bin/python3", "-I", "-c", EXTRACT_INPUT,
                                           mapped, args.sha256], timeout=30).stdout, 2048)
            linux_root = copied.get("root", "")
            if not re.fullmatch(r"/tmp/qa63-inputs-[A-Za-z0-9_-]+", linux_root):
                raise RuntimeBlocked("LINUX_PRIVATE_PATH_INVALID")
            payload = linux_root + "/payload"
            report["phase"] = "LINUX_PROVISION"
            installed = runtime.linux([
                "/usr/bin/python3", "-I", payload + "/runtime/linux_provision.py",
                "--qa63-disposable-wsl1",
            ], timeout=700, check=False)
            provision = _json(installed.stdout, 16384)
            if provision.get("kind") != "QA63_LINUX_PROVISION":
                raise RuntimeBlocked("PROVISION_REPORT_KIND")
            report["provision"] = provision
            if installed.returncode != 0 or provision.get("status") != "PASS":
                raise RuntimeBlocked("LINUX_PROVISION_NOT_READY")
            report["phase"] = "NATIVE_HTTP_HARNESS"
            tested = runtime.linux([
                "/usr/bin/python3", "-I", payload + "/harness/run.py",
                "--inputs", payload + "/inputs", "--artifacts", linux_root + "/reports",
            ], timeout=330, check=False)
            # stdout is a short status only; raw child stderr is discarded.
            summary = _json(tested.stdout, 4096)
            if summary.get("artifact") != "qa72-commerce-shop.json":
                raise RuntimeBlocked("HARNESS_REPORT_NOT_PRODUCED")
            candidate_report = _json(runtime.linux([
                "/bin/cat", linux_root + "/reports/qa72-commerce-shop.json",
            ], timeout=15).stdout, 131072)
            if (candidate_report.get("schema") != "viksale.qa72.commerce.shop/v1"
                    or candidate_report.get("secrets_emitted") is not False):
                raise RuntimeBlocked("HARNESS_REPORT_CONTRACT")
            board_report = candidate_report
            report["harness_status"] = board_report.get("status")
            report["business_cases_completed"] = board_report.get("p55_p59_number_status_match") is True
            report["status"] = "PASS" if tested.returncode == 0 and board_report.get("status") == "PASS_NATIVE_HTTP_AND_SQL" else "FAIL"
        report["phase"] = "FINISHED"
    except RuntimeBlocked as exc:
        report["reason"] = str(exc)
        if runtime is not None:
            report["runtime_phase"] = runtime.phase
            report["tool_exit"] = runtime.tool_exit
    except Exception:
        report["reason"] = "BRIDGE_IO_FAILED"
    finally:
        if runtime is not None:
            report["wsl_cleanup_ok"] = runtime.cleanup_ok
        if report["status"] == "PASS" and not report["wsl_cleanup_ok"]:
            report.update(status="FAIL", reason="OWNED_RUNTIME_CLEANUP_FAILED")
    destination = os.environ.get("CLOUD_TASK_ARTIFACTS")
    if destination:
        output = Path(destination)
        output.mkdir(parents=True, exist_ok=True)
        (output / "qa72-commerce-windows.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if board_report is not None:
            (output / "qa72-commerce-shop.json").write_text(json.dumps(board_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True, separators=(",", ":")), flush=True)
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
