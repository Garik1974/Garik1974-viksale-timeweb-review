"""Standard inbox -> existing pinned WSL1 helper -> Apache route-only evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wsl_bootstrap import DisposableWSL, RuntimeBlocked

TASK_ID = "qa66-apache-route-20261205-001"


class IsolatedWSL(DisposableWSL):
    def run_windows(self, argv, **kwargs):
        private = self.private_dir.resolve()
        persisted = [Path.cwd().resolve()]
        for key in ("CLOUD_TASK_WORKSPACE", "CLOUD_TASK_ARTIFACTS", "CLOUD_SHARED_WORKSPACE", "GITHUB_WORKSPACE"):
            if os.environ.get(key):
                persisted.append(Path(os.environ[key]).resolve())
        if os.environ.get("CLOUD_SANDBOX_HELPERS"):
            persisted.append(Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve().parent)
        if any(private.is_relative_to(p) or p.is_relative_to(private) for p in persisted):
            raise RuntimeBlocked("PRIVATE_IMPORT_OVERLAPS_PERSISTED_WORKSPACE")
        return super().run_windows(argv, **kwargs)


EXTRACT_INPUT = r'''
import hashlib,json,pathlib,re,stat,sys,tempfile,zipfile
archive,expected=sys.argv[1:]
raw=pathlib.Path(archive).read_bytes()
if len(raw)>2*1024*1024 or hashlib.sha256(raw).hexdigest()!=expected: raise SystemExit(2)
root=pathlib.Path(tempfile.mkdtemp(prefix="qa66-route-inputs-",dir="/tmp"));root.chmod(0o700)
payload=root/"payload";payload.mkdir(mode=0o700)
with zipfile.ZipFile(archive) as z:
    infos=z.infolist();names=set();total=0
    if not infos or len(infos)>64: raise SystemExit(2)
    for item in infos:
        name=item.filename;p=pathlib.PurePosixPath(name)
        if (p.is_absolute() or "\\" in name or p.as_posix()!=name or item.is_dir()
            or any(x in ("",".","..") for x in name.split("/")) or name in names
            or stat.S_IFMT(item.external_attr>>16) not in (0,stat.S_IFREG) or item.flag_bits&1
            or p.parts[0] not in ("runtime","harness","inputs","patch","evidence","MANIFEST.json")):
            raise SystemExit(2)
        names.add(name);total+=item.file_size
        if item.file_size>200000 or total>2*1024*1024: raise SystemExit(2)
        target=payload.joinpath(*p.parts);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with target.open("xb") as out:out.write(z.read(item))
        target.chmod(0o600)
    required={"harness/linux_route.py","inputs/before.htaccess","inputs/after.htaccess","inputs/rollback.htaccess"}
    if not required<=names:raise SystemExit(2)
(root/"reports").mkdir(mode=0o700)
print(json.dumps({"root":str(root),"files":len(names),"source_sha256_verified":True},separators=(",",":")))
'''


def small_json(raw, maximum):
    if len(raw) > maximum:
        raise RuntimeBlocked("SANITIZED_REPORT_SIZE")
    try:
        result = json.loads(raw.decode("utf-8"))
    except Exception:
        raise RuntimeBlocked("SANITIZED_REPORT_INVALID_JSON") from None
    if not isinstance(result, dict):
        raise RuntimeBlocked("SANITIZED_REPORT_SHAPE")
    return result


def write_artifacts(destination, archive, bridge, routing):
    output = Path(destination)
    output.mkdir(parents=True, exist_ok=True)
    encode = lambda x: (json.dumps(x, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    members = {"evidence/QA66-WINDOWS-APACHE-BRIDGE.json": encode(bridge)}
    if routing is not None:
        members["evidence/QA66-APACHE-ROUTE-RESULT.json"] = encode(routing)
        (output / "QA66-APACHE-ROUTE-RESULT.json").write_bytes(encode(routing))
    (output / "QA66-WINDOWS-APACHE-BRIDGE.json").write_bytes(encode(bridge))
    # Only the reviewed source archive and structured reports are persisted.
    # Apache logs, WSL files, request/response bodies and download URLs stay out.
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith("patch/"):
                target = name[len("patch/"):]
            elif name.startswith("evidence/"):
                target = name
            elif name.startswith(("runtime/", "harness/", "inputs/")):
                target = "testing/" + name
            elif name == "MANIFEST.json":
                target = "evidence/INPUT-MANIFEST.json"
            else:
                raise RuntimeBlocked("ARCHIVE_MEMBER_SCOPE")
            if target in members:
                raise RuntimeBlocked("ARTIFACT_MEMBER_COLLISION")
            members[target] = z.read(name)
    file_manifest = {"schema": "viksale.qa66.route-patch-artifact-manifest/v1", "task_id": TASK_ID,
                     "status": bridge["status"], "manifest_self_excluded": True,
                     "files": [{"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                               for name, raw in sorted(members.items())]}
    members["MANIFEST.json"] = encode(file_manifest)
    package = output / "VikSale-QA66-Guest-route-patch.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo("VikSale-QA66-Guest-route-patch/" + name, (2026, 12, 5, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw)
    body = package.read_bytes()
    receipt = {"schema": "viksale.qa66.route-patch-package-receipt/v1", "task_id": TASK_ID,
               "status": bridge["status"], "package": package.name, "bytes": len(body),
               "sha256": hashlib.sha256(body).hexdigest(), "files": len(members),
               "manifest": "VikSale-QA66-Guest-route-patch/MANIFEST.json",
               "timeweb_deployed": False, "guest_401_acceptance": False}
    (output / "QA66-PACKAGE-RECEIPT.json").write_bytes(encode(receipt))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    report = {"schema": "viksale.qa66.windows-apache-route/v1", "task_id": TASK_ID,
              "status": "BLOCKED", "phase": "INPUT_ARCHIVE", "timeweb_requests": 0,
              "php_or_application_executed": False, "database_started": False,
              "wsl_version_requested": 1, "wsl_cleanup_ok": False,
              "guest_401_acceptance": False, "production_ready": False,
              "windows_features_changed": False, "workflow_changed": False, "reboot_requested": False}
    archive = args.input_archive.resolve(strict=True)
    destination = os.environ.get("CLOUD_TASK_ARTIFACTS", "")
    if (not re.fullmatch(r"[a-f0-9]{64}", args.sha256) or not archive.is_file()
            or archive.stat().st_size > 2 * 1024 * 1024
            or hashlib.sha256(archive.read_bytes()).hexdigest() != args.sha256
            or Path(destination).name != "artifacts" or Path(destination).parent.name != TASK_ID):
        raise RuntimeBlocked("INPUT_ARCHIVE_OR_TASK_CONTEXT")
    report["input_archive_sha256"] = args.sha256
    commit = os.environ.get("QA66_VERIFIED_COMMIT", "")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise RuntimeBlocked("CHECKOUT_COMMIT_NOT_VERIFIED")
    report["workflow_commit"] = commit
    runtime = IsolatedWSL(budget=1570)
    routing = None
    try:
        report["phase"] = "WSL_BOOT"
        with runtime:
            report["phase"] = "INPUT_TRANSFER"
            mapped = runtime.linux(["/usr/bin/wslpath", "-a", str(archive)], timeout=15).stdout.decode("utf-8").strip()
            if not mapped.startswith("/mnt/") or any(c in mapped for c in ("\r", "\n", "\0")):
                raise RuntimeBlocked("INPUT_MOUNT_PATH_INVALID")
            extracted = small_json(runtime.linux(["/usr/bin/python3", "-I", "-c", EXTRACT_INPUT, mapped, args.sha256], timeout=30).stdout, 2048)
            linux_root = extracted.get("root", "")
            if not re.fullmatch(r"/tmp/qa66-route-inputs-[A-Za-z0-9_-]+", linux_root):
                raise RuntimeBlocked("LINUX_PRIVATE_PATH_INVALID")
            report["phase"] = "APACHE_ROUTE_HARNESS"
            tested = runtime.linux(["/usr/bin/python3", "-I", linux_root + "/payload/harness/linux_route.py",
                                    "--qa66-disposable-wsl1"], timeout=800, check=False)
            summary = small_json(tested.stdout, 4096)
            if summary.get("artifact") != "QA66-APACHE-ROUTE-RESULT.json":
                raise RuntimeBlocked("HARNESS_REPORT_NOT_PRODUCED")
            routing = small_json(runtime.linux(["/bin/cat", linux_root + "/reports/QA66-APACHE-ROUTE-RESULT.json"], timeout=15).stdout, 65536)
            if (routing.get("schema") != "viksale.qa66.apache-route-only/v1"
                    or routing.get("timeweb_requests") != 0 or routing.get("route_markers_only") is not True
                    or routing.get("application_executed") is not False):
                raise RuntimeBlocked("HARNESS_REPORT_CONTRACT")
            report["harness_status"] = routing.get("status")
            report["status"] = "PASS_APACHE_ROUTE_ONLY" if tested.returncode == 0 and routing.get("status") == "PASS_APACHE_ROUTE_ONLY" else "FAIL_APACHE_ROUTE_ONLY"
        report["phase"] = "FINISHED"
    except RuntimeBlocked as error:
        report["reason"] = str(error)
        report["runtime_phase"] = runtime.phase
        report["tool_exit"] = runtime.tool_exit
    except Exception:
        report["reason"] = "APACHE_BRIDGE_FAILED"
    finally:
        report["wsl_cleanup_ok"] = runtime.cleanup_ok
        if report["status"] == "PASS_APACHE_ROUTE_ONLY" and not runtime.cleanup_ok:
            report.update(status="FAIL_CLEANUP", reason="OWNED_RUNTIME_CLEANUP_FAILED")
    write_artifacts(destination, archive, report, routing)
    print(json.dumps({"task_id": TASK_ID, "status": report["status"],
                      "wsl_cleanup_ok": report["wsl_cleanup_ok"], "guest_401_acceptance": False,
                      "timeweb_deployed": False}, separators=(",", ":")))
    return 0 if report["status"] == "PASS_APACHE_ROUTE_ONLY" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeBlocked as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error)}, separators=(",", ":")))
        raise SystemExit(2)
