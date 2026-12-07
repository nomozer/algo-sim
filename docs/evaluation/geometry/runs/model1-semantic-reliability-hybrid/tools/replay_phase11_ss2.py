"""Workstream H: Read-only SS2 compatibility replay against immutable git snapshot fc9a4bf662."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"
P10_TOOLS = RUN.parent / "model1-semantic-learning-generalization/tools"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
P11_STUDY = STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(P10_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from verify_ss1_ss2_cross_compatibility import _SS2_WORKER_CODE  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _run_ss2_batch(be_dir: Path, snap_dir: Path, items: list[tuple[str, str, dict[str, Any], str]]) -> dict[str, Any]:
    if not items:
        return {"counts": {"tested": 0, "served": 0, "answers_agree": 0, "dc_equivalent": 0, "same_scene_objects": 0, "scene_continuity": 0, "missing_goal_failures": 0}, "rows": []}
    local: dict[str, Any] = {}
    request: list[dict[str, Any]] = []
    for cid, text, payload, group in items:
        res = run_typed_fact_next_v2_route(payload)
        scene = (res.scene3d or {}).get("objects") or []
        local[cid] = {
            "status": res.status,
            "code": res.code,
            "answers": res.answers,
            "group": group,
            "objects_sha256": sha256(json.dumps(scene, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if scene else None,
        }
        request.append({"case_id": cid, "problem_text": text, "ss1_payload": payload})

    inp = snap_dir / "request.json"
    inp.write_text(json.dumps({"engines": ["optimized"], "items": request}, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(be_dir), "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run(
        [sys.executable, "-c", _SS2_WORKER_CODE, str(be_dir), str(inp)],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=300,
    )
    report = json.loads([line for line in done.stdout.splitlines() if line.startswith("{")][-1])
    rows = report["results"]["optimized"]
    for row in rows:
        orig = local[row["case_id"]]
        row["ss1"] = orig
        row["same_kernel_answers"] = row["ss2_kernel_status"] == orig["status"] and (
            orig["status"] != "SERVED" or row["ss2_answers"] == orig["answers"]
        )
        row["same_scene_objects"] = (
            row["scene_objects_sha256"] == orig["objects_sha256"]
            if orig["status"] == "SERVED"
            else (row["ss2_kernel_status"] == "REFUSED" and not row["scene_objects_sha256"])
        )
    counts = {
        "tested": len(rows),
        "served": sum(r["ss2_kernel_status"] == "SERVED" for r in rows),
        "refused": sum(r["ss2_kernel_status"] == "REFUSED" for r in rows),
        "answers_agree": sum(r["same_kernel_answers"] for r in rows),
        "dc_equivalent": sum(r["dc_status"] == "ATTACHED" and r["dc_answer_agreement"] == "EQUIVALENT" for r in rows),
        "same_scene_objects": sum(r["same_scene_objects"] for r in rows),
        "scene_continuity": sum(r["formation_continuity_issue_codes"] == [] for r in rows),
        "missing_goal_failures": sum(r.get("dc_reason_code") == "MISSING_GOAL" or "MISSING_GOAL" in str(r) for r in rows),
    }
    return {"counts": counts, "meta": report["meta"], "rows": rows}


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--ss2-repo", type=Path, default=REPO.parent / "geometry-model2-development")
    p.add_argument("--subject-sha", default="fc9a4bf66211437ebc23011ffb1b673ae6703a6b")
    p.add_argument("--work-dir", type=Path, default=Path(r"C:\tmp\p11-scratch\ss2_replay"))
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")
    argv = ["git", "-C", str(args.ss2_repo)]
    commit = subprocess.check_output([*argv, "rev-parse", f"{args.subject_sha}^{{commit}}"], text=True).strip()
    archive = subprocess.check_output([*argv, "archive", "--format=tar", commit, "backend/app", "backend/cache_identity.lock.json"])
    tar_sha = sha256(archive).hexdigest()

    if args.work_dir.exists():
        shutil.rmtree(args.work_dir, ignore_errors=True)
    snap = args.work_dir / "subject"
    snap.mkdir(parents=True)
    try:
        with tarfile.open(fileobj=BytesIO(archive), mode="r:") as tf:
            tf.extractall(path=snap, filter="data")
        be_dir = snap / "backend"

        p9_dir = STORAGE_ROOT / "research/SS1/semantic-representation-20261206"
        p9_items: list[tuple[str, str, dict[str, Any], str]] = []
        seen_g: set[str] = set()
        for path in [p9_dir / f"learning/{s}.jsonl" for s in ("train", "validation", "holdout")] + [p9_dir / "curved/holdout.jsonl"]:
            for row in _read_jsonl(path):
                if row["group"] not in seen_g and row.get("expected_status") == "SERVED":
                    seen_g.add(row["group"])
                    p9_items.append((row["case_id"], row["text"], row["canonical"], row["group"]))

        p10_hold = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/dataset/holdout.jsonl"
        p10_items, seen_p10 = [], set()
        for row in _read_jsonl(p10_hold):
            if row.get("expected_status") == "SERVED" and row["group"] not in seen_p10:
                seen_p10.add(row["group"])
                p10_items.append((row["case_id"], row["text"], row["canonical"], row["group"]))

        p11_hold = P11_STUDY / "datasets/holdout_p11.jsonl"
        p11_rows = _read_jsonl(p11_hold)
        p11_pos = [(r["case_id"], r["text"], r["canonical"], r["group"]) for r in p11_rows if r.get("expected_status") == "SERVED"]
        p11_neg = [(r["case_id"], r["text"], r["canonical"], r["group"]) for r in p11_rows if r.get("expected_status") != "SERVED"]
        p11_const_only = [item for item in p11_pos if not (item[2].get("math_goals"))]
        p11_multi_goal = [item for item in p11_pos if len(item[2].get("math_goals") or []) >= 2]

        # P11 self-generated grounded outputs if available
        eval_full = json.loads((P11_STUDY / "eval_holdout_full.json").read_text(encoding="utf-8"))
        m1_gen = [
            (r["case_id"], r["grounded_payload"]["problem_text"], r["grounded_payload"], r.get("stratum", "p11_gen"))
            for r in eval_full["locked_p11_100"]["p11_selected_isolated"]["rows"]
            if r.get("grounded_payload") and r.get("expected_status") == "SERVED" and r.get("correct_route")
        ]

        res_p9 = _run_ss2_batch(be_dir, args.work_dir, p9_items)
        res_p10 = _run_ss2_batch(be_dir, args.work_dir, p10_items)
        res_p11_pos = _run_ss2_batch(be_dir, args.work_dir, p11_pos)
        res_p11_neg = _run_ss2_batch(be_dir, args.work_dir, p11_neg)
        res_p11_gen = _run_ss2_batch(be_dir, args.work_dir, m1_gen)

        const_fixtures = [
            {
                "case_id": r["case_id"],
                "group": r["ss1"]["group"],
                "problem_text": next(x[1] for x in p11_pos if x[0] == r["case_id"]),
                "canonical_payload": next(x[2] for x in p11_pos if x[0] == r["case_id"]),
                "ss2_dc_status": r.get("dc_status"),
                "ss2_dc_reason_code": r.get("dc_reason_code"),
                "ss2_kernel_status": r.get("ss2_kernel_status"),
            }
            for r in res_p11_pos["rows"]
            if any(x[0] == r["case_id"] for x in p11_const_only)
        ]
        (RUN / "inputs/ss2_construction_only_fixtures.json").write_text(
            json.dumps({"schema": "p11-ss2-construction-only-fixtures/1", "ss2_commit": commit, "ss2_archive_sha256": tar_sha, "fixtures": const_fixtures}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Compact sanitized rows (strip heavy raw/absolute paths)
        full_storage = {
            "ss2_commit": commit,
            "ss2_archive_sha256": tar_sha,
            "p9_gold": res_p9,
            "p10_gold": res_p10,
            "p11_gold_pos": res_p11_pos,
            "p11_gold_neg": res_p11_neg,
            "p11_m1_self_generated": res_p11_gen,
        }
        (P11_STUDY / "ss2_replay_full.json").write_text(json.dumps(full_storage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        report = {
            "schema": "p11-ss2-compatibility-replay/1",
            "ss2_commit": commit,
            "ss2_archive_sha256": tar_sha,
            "read_only_worktree_guarantee": True,
            "summary": {
                "p9_gold": res_p9["counts"],
                "p10_gold": res_p10["counts"],
                "p11_gold_positive": res_p11_pos["counts"],
                "p11_gold_negative": res_p11_neg["counts"],
                "p11_m1_self_generated": res_p11_gen["counts"],
                "p11_construction_only_count": len(p11_const_only),
                "p11_multi_goal_count": len(p11_multi_goal),
                "missing_goal_fixture_count": sum(1 for f in const_fixtures if f.get("ss2_dc_reason_code") == "MISSING_GOAL"),
            },
        }
        (RUN / "SS2_COMPATIBILITY_REPLAY.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    finally:
        if args.work_dir.exists():
            shutil.rmtree(args.work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
