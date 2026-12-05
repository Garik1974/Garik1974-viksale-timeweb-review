#!/usr/bin/env python3
"""Read-only QA749 artifact checks. Does not execute application, SQL or browser code."""
from pathlib import Path
import argparse, datetime, hashlib, io, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent / "qa74-8"
EXPECTED_TREE = "62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3"
REPORT_BASIS = "b0d3d633c57da52902bab0ad54bb9b8e90131f08"
CANDIDATE_COMMIT = "34fd008722d29e4439fcf76f853f04951302b502"

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def read(path):
    return json.loads(Path(path).read_text())

def pin(path):
    b = Path(path).read_bytes()
    return {"path": str(Path(path).relative_to(ROOT)), "bytes": len(b), "sha256": sha(b)}

def check_file(path, expected):
    b = Path(path).read_bytes()
    assert len(b) == expected["bytes"], str(path) + ": byte count"
    assert sha(b) == expected["sha256"], str(path) + ": SHA256"
    return True

def reconstruct_candidate():
    outer = Path("/workspace/scratch/1f8ebefdf500/branches/board-schema/work/qa65-inputs-v2.zip")
    assert sha(outer.read_bytes()) == "41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0"
    with zipfile.ZipFile(outer) as z:
        inner = z.read("extras/p55-source-136.zip")
    assert len(inner) == 1294689
    assert sha(inner) == "01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7"
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        # Candidate manifest uses its original public_html/ namespace.
        sources = {"public_html/" + n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    assert len(sources) == 136
    reconstruction = read(ROOT / "baseline/CANDIDATE-PRESERVATION.json")
    assert len(reconstruction["overlay_files"]) == 6
    for row in reconstruction["overlay_files"]:
        path = BASE / "candidate" / row["path"]
        check_file(path, row)
        sources["public_html/" + row["path"]] = path.read_bytes()
    rows = [{"path": p, "bytes": len(b), "sha256": sha(b)} for p, b in sorted(sources.items())]
    manifest = read(BASE / "candidate/CANDIDATE-PINS.json")
    assert rows == manifest["files"]
    digest = sha(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode())
    assert len(rows) == 140 and digest == EXPECTED_TREE == manifest["candidate_tree_sha256"]
    assert manifest["policy_modified"] is False
    return {"native_files": len(rows), "tree_sha256": digest, "overlay_files": 6,
            "namespace": "public_html/", "all_rows_exact": True, "source_extracted": False}

def historical():
    receipts = read(ROOT / "baseline/PRESERVED-SOURCE-READBACK.json")["source_pins"]
    for row in receipts:
        path = row["path"]
        if path.startswith("reviews/qa74-8-20261206/"):
            local = BASE / path.removeprefix("reviews/qa74-8-20261206/")
        else:
            local = ROOT.parent / "qa74-7" / path.removeprefix("reviews/qa74-7-20261205/")
        check_file(local, row)
    for case, run, steps in [("candidate-race", "002", 6), ("summary", "002", 11), ("p59", "003", 4)]:
        x = read(BASE / "evidence" / run / case / "QA748-SCENARIO.json")
        assert x["status"] == "PASS"
        assert len(x["steps"]) == steps and all(v["status"] == "PASS" for v in x["steps"])
        assert x["sources"]["candidate_tree_sha256"] == EXPECTED_TREE
        assert x["full_order_chain_repeated"] is False
        assert x["default_device_policy_deployed"] is False
        assert x["access_policy_changed"] is False
    aggregate002 = read(BASE / "evidence/002/QA748-REGRESSION.json")
    aggregate003 = read(BASE / "evidence/003/QA748-REGRESSION.json")
    assert aggregate002["status"] == "BLOCKED"
    assert aggregate003["status"] == "PASS"
    clarification = read(ROOT / "baseline/POINTER-CLARIFICATION.json")
    assert len(clarification["corrections"]) == 2
    for row in clarification["corrections"]:
        assert row["historical_file_modified"] is False
        assert row["runtime_result_changed"] is False
        source = read(BASE / row["source"]["path"].removeprefix("reviews/qa74-8-20261206/"))
        assert source["run"]["input_bundle"]["path"] == row["historical_value"]
        assert source["run"]["input_bundle"]["sha256"] == row["versioned_review_archive"]["sha256"]
        assert source["run"]["input_bundle"]["bytes"] == row["versioned_review_archive"]["bytes"]
        check_file(BASE / row["corrected_versioned_relative_path"], row["versioned_review_archive"])
    return {"primary_and_input_pins": len(receipts), "selected_steps": 21,
            "aggregate002_stays_BLOCKED": True, "aggregate003_PASS": True,
            "input_pointer_corrections": 2, "historical_files_changed": False}

def hosting():
    x = read(ROOT / "hosting/TW-EVIDENCE-MATRIX.json")
    assert len(x["rows"]) == 6 and all(v["status"] == "BLOCKED" for v in x["rows"])
    assert all(v["closed_by_QA749"] is False for v in x["rows"])
    assert x["gates_closed"] == 0 and x["fresh_Timeweb_observations"] == 0
    assert x["mode_preserved"] == "Chat"
    assert x["decision"] == "HOLD_UNCHANGED"
    actual = [v for r in x["rows"] for v in r["observations"] if v["evidence_kind"] == "TARGET_RETAINED_OBSERVATION"]
    for o in actual:
        assert o["new_Timeweb_measurement"] is False
        a = datetime.datetime.fromisoformat(o["observed_at_utc"].replace("Z", "+00:00"))
        b = datetime.datetime.fromisoformat(o["observed_at_moscow"])
        assert a == b and a.utcoffset() == datetime.timedelta(0)
        assert b.utcoffset() == datetime.timedelta(hours=3)
    workflow = read(ROOT / "hosting/GITHUB-CONSUMERS-READONLY.json")
    assert len(workflow["workflows"]) == 13
    assert all(v["state"] == "active" for v in workflow["workflows"])
    assert all(v["total_count"] == 0 for v in workflow["status_counts"])
    assert workflow["publication_push_matches_any_observed_workflow"] is False
    assert workflow["workflows_dispatched"] == workflow["Timeweb_requests"] == 0
    access = read(ROOT / "hosting/READ-ACCESS-LIMIT.json")
    assert access["browser_initialized"] is False and access["mode_switched"] is False
    assert access["Timeweb_requests"] == 0 and access["provider_draft_sent"] is False
    return {"gates": 6, "closed": 0, "target_observation_time_pairs_exact": len(actual),
            "GitHub_source_workflows": 13, "snapshot_status_filters": 5, "new_Timeweb_reads": 0}

def freezes():
    out = []
    for dirname in ["appearance", "metrics"]:
        f = ROOT / dirname / "DELIVERY-FREEZE.json"
        if not f.exists():
            out.append({"scope": dirname, "status": "AWAITING_FREEZE"})
            continue
        x = read(f)
        rows = x.get("publish_files", x.get("files", []))
        assert rows, dirname + ": empty freeze"
        for row in rows:
            target = ROOT / row["path"] if row["path"].startswith(dirname + "/") else f.parent / row["path"]
            check_file(target, row)
        out.append({"scope": dirname, "status": "EXACT_FREEZE", "files": len(rows), "pin": pin(f)})
    return out

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    source = read(ROOT / "independent/SOURCE-READBACK.json")
    assert all(v["match"] and v["actual_bytes"] == v["bytes"] and
               v["actual_sha256"] == v["sha256"] and v["actual_git_blob"] == v["git_blob"]
               for v in source["files"])
    result = {"scope": "READ_ONLY_ARTIFACT_CHECKS_NOT_APPLICATION_TESTS",
              "candidate": reconstruct_candidate(), "historical": historical(),
              "hosting": hosting(), "actor_freezes": freezes(),
              "independent_remote_exact_reads": len(source["files"]),
              "own_policy_semantic_review_excluded": True,
              "app_browser_database_runs": 0, "installations": 0, "Timeweb_requests": 0}
    if args.final:
        assert all(v["status"] == "EXACT_FREEZE" for v in result["actor_freezes"])
        names = ["QA74-9-REPORT.md", "DIRECTION-MATRIX.json", "CHECKLIST-QA74-9.json",
                 "NEXT-STEPS.json", "SOURCE-AND-INPUT-INDEX.json", "ENVIRONMENT.json",
                 "BUILD-JOURNAL-ENTRY.md"]
        result["final_root_pins"] = [pin(ROOT / name) for name in names]
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

