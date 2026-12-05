"""Verify actual Actions bytes and provenance; never execute application code."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOT = Path(__file__).resolve().parent
TASK = "qa68-native-mail-20261205-001"
RUN = 47505330363
HEAD = "e0dbd3eca57e3156fc52bb82bb6ca083fe3d0aae"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def checked_members(z):
    rows = z.infolist()
    assert rows and len(rows) <= 256
    assert sum(row.file_size for row in rows) <= 16 * 1024 * 1024
    found = {}
    for row in rows:
        name = row.filename
        path = PurePosixPath(name)
        assert not row.is_dir() and not path.is_absolute() and "\\" not in name
        assert path.as_posix() == name and all(x not in ("", ".", "..") for x in name.split("/"))
        assert name not in found and stat.S_IFMT(row.external_attr >> 16) in (0, stat.S_IFREG)
        assert not row.flag_bits & 1 and row.file_size <= 8 * 1024 * 1024
        found[name] = z.read(row)
    assert sum(map(len, found.values())) <= 16 * 1024 * 1024
    return found


def main():
    completed = json.loads((ROOT / "ACTIONS-COMPLETION.json").read_bytes())
    assert completed["run_id"] == RUN and completed["head_sha"] == HEAD
    assert completed["status"] == "completed" and completed["conclusion"] == "success"
    assert completed["run_attempt"] == 1 and completed["all_job_steps_success"] is True
    publication = json.loads((ROOT / "PERSISTENCE_MANIFEST.json").read_bytes())
    assert publication["status"] == "published" and publication["execution_status"] == "success"
    assert publication["source_commit"] == HEAD and int(publication["run_id"]) == RUN
    assert publication["run_attempt"] == 1 and publication["artifact_only_file_count"] == 0
    assert publication["excluded_sensitive_file_count"] == 0
    artifact = (ROOT / "actions-artifact.zip").read_bytes()
    assert len(artifact) == completed["artifact"]["size_in_bytes"]
    assert "sha256:" + sha(artifact) == completed["artifact"]["digest"]
    with zipfile.ZipFile(ROOT / "actions-artifact.zip") as z:
        members = checked_members(z)
    expected = {row["path"] for row in publication["persisted_files"]}
    assert len(expected) == publication["persisted_file_count"] and set(members) == expected
    for row in publication["persisted_files"]:
        raw = members[row["path"]]
        assert len(raw) == row["size_bytes"] and sha(raw) == row["sha256"]

    prefix = "tasks/" + TASK + "/"
    result = json.loads(members[prefix + "result.json"])
    summary = json.loads(members["summary.json"])
    assert summary["status"] == "success" and summary["task_count"] == 1
    assert result["id"] == TASK and result["exit_code"] == 0 and result["timed_out"] is False
    assert result["attempt"] == 1 and summary["tasks"][0]["attempts_used"] == 1
    assert summary["tasks"][0]["max_retries"] == 0
    assert members[prefix + "workspace/qa68-native-mail-inputs.zip"] == (ROOT / "qa68-native-mail-inputs.zip").read_bytes()
    assert members[prefix + "workspace/_cloud_task.py"].replace(b"\r\n", b"\n") == (ROOT / "inbox_entrypoint.py").read_bytes()
    assert members[prefix + "workspace/qa68-mail-tools/windows_mail_bridge.py"] == (ROOT / "runtime/windows_mail_bridge.py").read_bytes()
    assert members[prefix + "stderr.log"] == b""
    bridge = json.loads(members[prefix + "artifacts/QA68-WINDOWS-MAIL-BRIDGE.json"])
    native = json.loads(members[prefix + "artifacts/QA68-NATIVE-MAIL-HTTP.json"])
    receipt = json.loads(members[prefix + "artifacts/QA68-PACKAGE-RECEIPT.json"])
    assert bridge["status"] == native["status"] == receipt["status"] == "PASS"
    assert bridge["workflow_commit"] == HEAD and bridge["wsl_cleanup_ok"] is True
    assert bridge["input_archive_sha256"] == sha((ROOT / "qa68-native-mail-inputs.zip").read_bytes())
    assert native["business_cases_completed"] is True and native["disposable_fixture_count"] == 2
    assert native["timeweb_requests"] == native["external_messages"] == 0
    assert native["secrets_emitted"] is False and all(native["cleanup"].values())
    package_name = "VikSale-QA68-Native-mail-adapter.zip"
    package = members[prefix + "artifacts/" + package_name]
    assert len(package) == receipt["bytes"] and sha(package) == receipt["sha256"]
    assert receipt["host_deployable"] is False

    # Materialize only after the outer archive and published inventory agree.
    for name, raw in members.items():
        target = ROOT / "actions" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (ROOT / package_name).write_bytes(package)
    with zipfile.ZipFile(ROOT / package_name) as z:
        inner = checked_members(z)
    base = "VikSale-QA68-Native-mail-adapter/"
    inventory = json.loads(inner[base + "MANIFEST.json"])
    expected_inner = {base + row["path"] for row in inventory["files"]} | {base + "MANIFEST.json"}
    assert set(inner) == expected_inner and len(inner) == receipt["files"]
    for row in inventory["files"]:
        raw = inner[base + row["path"]]
        assert len(raw) == row["bytes"] and sha(raw) == row["sha256"]
    with zipfile.ZipFile(ROOT / "qa68-native-mail-inputs.zip") as z:
        for name in z.namelist():
            target = ("testing/" + name if name.startswith(("runtime/", "harness/", "inputs/"))
                      else "evidence/INPUT-MANIFEST.json" if name == "MANIFEST.json" else name)
            assert inner[base + target] == z.read(name)
    verification = {
        "schema": "viksale.qa68.artifact-verification/v1", "status": "PASS",
        "run_id": RUN, "head_sha": HEAD, "run_attempt": 1,
        "outer_artifact_bytes": len(artifact), "outer_artifact_sha256": sha(artifact),
        "artifact_files_verified": len(members), "git_persisted_files": len(expected),
        "artifact_only_files": 0, "inner_package": package_name,
        "inner_package_bytes": len(package), "inner_package_sha256": sha(package),
        "inner_entries_verified": len(inner), "input_bundle_exact_match": True,
        "executed_entrypoint_matches_reviewed_lf_normalized": True,
        "executed_bridge_exact_match": True, "native_status": native["status"],
        "both_fixture_cleanup": native["cleanup"], "wsl_cleanup_ok": True,
        "task_duration_seconds": result["duration_seconds"],
        "task_started_at_utc": result["started_at_utc"],
        "task_finished_at_utc": result["finished_at_utc"],
        "host_deployable": False,
    }
    (ROOT / "ARTIFACT-VERIFICATION.json").write_bytes(encode(verification))
    print(json.dumps(verification, separators=(",", ":")))


if __name__ == "__main__":
    main()
