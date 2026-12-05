"""QA63 disposable WSL1 boot probe. No application, credentials, or HTTP to a site.

Run inside the existing Windows inbox worker. This module deliberately does not
enable Windows features, change WSL defaults, install a Store app, or reboot.
Only its freshly named import is terminated/unregistered. All raw tool output
is retained in memory and discarded; the one report contains fixed fields.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import uuid


ROOTFS_URL = (
    "https://cloud-images.ubuntu.com/wsl/releases/noble/current/"
    "ubuntu-noble-wsl-amd64-24.04lts.rootfs.tar.gz"
)
ROOTFS_SHA256 = "2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934"
ROOTFS_LIMIT = 450 * 1024 * 1024
BOOT_BUDGET_SECONDS = 660


class RuntimeBlocked(Exception):
    """Fixed, non-secret reason only."""


def windows_env(private_dir):
    allowed = (
        "SystemRoot", "SYSTEMROOT", "WINDIR", "USERPROFILE", "LOCALAPPDATA",
        "APPDATA", "PROGRAMDATA", "ProgramFiles", "ProgramFiles(x86)",
        "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432", "COMSPEC",
    )
    result = {key: os.environ[key] for key in allowed if key in os.environ}
    root = os.environ.get("SystemRoot", r"C:\Windows")
    result.update({
        "PATH": str(Path(root) / "System32") + ";" + root,
        "TEMP": str(private_dir), "TMP": str(private_dir),
        "WSL_UTF8": "1",
    })
    return result


class _CanonicalRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.parse import urlsplit
        parsed = urlsplit(newurl)
        if (parsed.scheme != "https" or parsed.hostname != "cloud-images.ubuntu.com"
                or parsed.username or parsed.password or parsed.port not in (None, 443)):
            raise RuntimeBlocked("DOWNLOAD_REDIRECT_OUTSIDE_PUBLISHER")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class DisposableWSL:
    """Scoped disposable import; use one context for provisioning + a full test."""
    def __init__(self, budget=BOOT_BUDGET_SECONDS):
        self.deadline = time.monotonic() + budget
        self.private_dir = None
        self.name = "VikSale-QA63-" + uuid.uuid4().hex
        self.import_attempted = False
        self.imported = False
        self.cleanup_ok = False
        self.phase = "INITIALIZE"
        self.tool_exit = None

    def remaining(self, cap):
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise RuntimeBlocked("TOTAL_BUDGET_EXHAUSTED")
        return min(cap, left)

    def run_windows(self, argv, *, timeout=60, data=None, check=True):
        try:
            proc = subprocess.run(
                [str(x) for x in argv], input=data, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env=self.env, cwd=self.private_dir,
                timeout=self.remaining(timeout), check=False,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeBlocked("CHILD_TIMEOUT") from None
        except OSError:
            raise RuntimeBlocked("CHILD_START_FAILED") from None
        self.tool_exit = proc.returncode
        if check and proc.returncode != 0:
            raise RuntimeBlocked("CHILD_NONZERO")
        return proc

    def linux(self, argv, *, timeout=60, data=None, check=True):
        # env -i strips WSLENV and all inherited job/application credentials.
        command = [self.wsl, "--distribution", self.name, "--user", "root", "--exec",
                   "/usr/bin/env", "-i", "PATH=/usr/sbin:/usr/bin:/sbin:/bin",
                   "LANG=C.UTF-8", "LC_ALL=C.UTF-8", "HOME=/root",
                   "DEBIAN_FRONTEND=noninteractive"] + list(argv)
        return self.run_windows(command, timeout=timeout, data=data, check=check)

    def __enter__(self):
        if platform.system() != "Windows" or platform.machine().lower() not in ("amd64", "x86_64"):
            raise RuntimeBlocked("WINDOWS_AMD64_REQUIRED")
        self.private_dir = Path(tempfile.mkdtemp(prefix="viksale-qa63-wsl-"))
        self.env = windows_env(self.private_dir)
        self.wsl = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "wsl.exe"
        try:
            self.phase = "WSL_STATUS"
            self.run_windows([self.wsl, "--status"], timeout=30)
            self.phase = "ROOTFS_DOWNLOAD"
            image = self.private_dir / "ubuntu-rootfs.tar.gz"
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _CanonicalRedirect())
            digest = hashlib.sha256()
            total = 0
            with opener.open(ROOTFS_URL, timeout=self.remaining(30)) as response, image.open("xb") as out:
                if response.status != 200:
                    raise RuntimeBlocked("ROOTFS_HTTP_STATUS")
                while True:
                    self.remaining(300)
                    part = response.read(1024 * 1024)
                    if not part:
                        break
                    total += len(part)
                    if total > ROOTFS_LIMIT:
                        raise RuntimeBlocked("ROOTFS_SIZE_LIMIT")
                    digest.update(part)
                    out.write(part)
            if digest.hexdigest() != ROOTFS_SHA256:
                raise RuntimeBlocked("ROOTFS_SHA256_MISMATCH")
            self.phase = "WSL1_IMPORT"
            install = self.private_dir / "distro"
            install.mkdir()
            self.import_attempted = True
            self.run_windows([self.wsl, "--import", self.name, install, image,
                              "--version", "1"], timeout=240)
            self.imported = True
            self.phase = "LINUX_BOOT"
            # Fixed command, no application includes, no environment dump.
            probe = self.linux([
                "/bin/sh", "-c",
                "test \"$(uname -s)\" = Linux && test \"$(uname -m)\" = x86_64 "
                "&& test -x /usr/bin/python3 && test -x /usr/bin/apt-get "
                "&& printf 'QA63_LINUX_BOOT_OK\\n'",
            ], timeout=60)
            if probe.stdout.strip() != b"QA63_LINUX_BOOT_OK":
                raise RuntimeBlocked("LINUX_BOOT_CONTRACT_FAILED")
            self.phase = "LINUX_BOOT_READY"
            return self
        except RuntimeBlocked:
            self.close()
            raise
        except Exception:
            self.close()
            raise RuntimeBlocked("BOOTSTRAP_IO_FAILED") from None

    def close(self):
        # A separate bounded cleanup budget remains even after a child timeout.
        if self.private_dir is None:
            return
        cleanup = True
        if self.import_attempted:
            for operation in ("--terminate", "--unregister"):
                try:
                    proc = subprocess.run(
                        [str(self.wsl), operation, self.name], cwd=self.private_dir,
                        env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        timeout=45, check=False,
                    )
                    # Terminate can say "not running" after a failed import.
                    if operation == "--unregister" and proc.returncode != 0:
                        cleanup = False
                except Exception:
                    cleanup = False
        try:
            shutil.rmtree(self.private_dir)
        except OSError:
            cleanup = False
        self.cleanup_ok = cleanup
        self.private_dir = None

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


def main():
    report = {
        "kind": "QA63_WSL1_BOOT_ONLY", "status": "BLOCKED", "phase": "INITIALIZE",
        "wsl_version_requested": 1, "linux_boot": False, "rootfs_sha256_verified": False,
        "application_executed": False, "site_http": False, "database_started": False,
        "windows_features_changed": False, "reboot_requested": False,
        "workflow_changed": False, "cleanup_ok": False,
    }
    runtime = DisposableWSL()
    try:
        with runtime:
            report.update(status="PASS", phase=runtime.phase, linux_boot=True,
                          rootfs_sha256_verified=True)
    except RuntimeBlocked as exc:
        report.update(phase=runtime.phase, reason=str(exc), tool_exit=runtime.tool_exit)
    finally:
        report["cleanup_ok"] = runtime.cleanup_ok
    if report["status"] == "PASS" and not report["cleanup_ok"]:
        report.update(status="BLOCKED", reason="OWNED_RUNTIME_CLEANUP_FAILED")
    output = json.dumps(report, sort_keys=True, separators=(",", ":"))
    destination = os.environ.get("CLOUD_TASK_ARTIFACTS")
    if destination:
        folder = Path(destination)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "qa63-wsl-boot.json").write_text(output + "\n", encoding="utf-8")
    print(output, flush=True)
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
