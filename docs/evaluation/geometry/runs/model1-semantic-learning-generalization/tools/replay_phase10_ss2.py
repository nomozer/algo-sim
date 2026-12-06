"""Read-only SS2 compatibility replay against immutable git snapshot fc9a4bf662."""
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

RUN = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[6]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_semantic_wire as w1  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from verify_ss1_ss2_cross_compatibility import _SS2_WORKER_CODE  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _run_ss2_batch(be_dir: Path, snap_dir: Path, items: list[tuple[str, str, dict[str, Any], str]]) -> dict[str, Any]:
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
        row["same_kernel_answers"] = row["ss2_kernel_status"] == "SERVED" and row["ss2_answers"] == orig["answers"]
        row["same_scene_objects"] = bool(row["scene_objects_sha256"] and row["scene_objects_sha256"] == orig["objects_sha256"])
    counts = {
        "tested": len(rows),
        "served": sum(r["ss2_kernel_status"] == "SERVED" for r in rows),
        "answers_agree": sum(r["same_kernel_answers"] for r in rows),
        "dc_equivalent": sum(r["dc_status"] == "ATTACHED" and r["dc_answer_agreement"] == "EQUIVALENT" for r in rows),
        "same_scene_objects": sum(r["same_scene_objects"] for r in rows),
        "scene_continuity": sum(r["formation_continuity_issue_codes"] == [] for r in rows),
        "missing_goal_failures": sum(r.get("dc_reason_code") == "MISSING_GOAL" or "MISSING_GOAL" in str(r) for r in rows),
    }
    return {"counts": counts, "meta": report["meta"], "rows": rows}


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--ss2-repo", required=True, type=Path)
    p.add_argument("--subject-sha", default="fc9a4bf66211437ebc23011ffb1b673ae6703a6b")
    p.add_argument("--p9-learning", required=True, type=Path)
    p.add_argument("--p9-curved", required=True, type=Path)
    p.add_argument("--p10-holdout", required=True, type=Path)
    p.add_argument("--isolated-eval", required=True, type=Path)
    p.add_argument("--hybrid-eval", required=True, type=Path)
    p.add_argument("--work-dir", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")
    argv = ["git", "-C", str(args.ss2_repo)]
    commit = subprocess.check_output([*argv, "rev-parse", f"{args.subject_sha}^{{commit}}"], text=True).strip()
    archive = subprocess.check_output([*argv, "archive", "--format=tar", commit, "backend/app", "backend/cache_identity.lock.json"])

    if args.work_dir.exists():
        shutil.rmtree(args.work_dir, ignore_errors=True)
    snap = args.work_dir / "subject"
    snap.mkdir(parents=True)
    try:
        with tarfile.open(fileobj=BytesIO(archive), mode="r:") as tf:
            tf.extractall(path=snap, filter="data")
        be_dir = snap / "backend"

        # 1. Phase 9 40 gold baseline cases (same selection logic as replay_representation.py)
        p9_items: list[tuple[str, str, dict[str, Any], str]] = []
        seen_groups: set[str] = set()
        for path in [args.p9_learning / f"{s}.jsonl" for s in ("train", "validation", "holdout")] + [args.p9_curved]:
            for row in _read_jsonl(path):
                if row["group"] in seen_groups or row.get("expected_status") != "SERVED":
                    continue
                seen_groups.add(row["group"])
                p9_items.append((row["case_id"], row["text"], row["canonical"], row["group"]))

        # 2. Phase 10 new positive gold cases (1 per distinct group in holdout)
        p10_gold_items: list[tuple[str, str, dict[str, Any], str]] = []
        seen_p10_g: set[str] = set()
        for row in _read_jsonl(args.p10_holdout):
            if row.get("expected_status") == "SERVED" and row["group"] not in seen_p10_g:
                seen_p10_g.add(row["group"])
                p10_gold_items.append((row["case_id"], row["text"], row["canonical"], row["group"]))

        # 3. Model 1 r2 self-generated grounded outputs on P10 holdout
        iso_rows = json.loads(args.isolated_eval.read_text(encoding="utf-8"))["rows"]
        m1_items = [
            (r["case_id"], r["grounded_payload"]["problem_text"], r["grounded_payload"], r.get("group", "m1_grounded"))
            for r in iso_rows
            if r.get("grounded_payload") and r.get("expected_status") == "SERVED"
        ]

        # 4. P10-Hybrid grounded outputs on P10 holdout
        hyb_rows = json.loads(args.hybrid_eval.read_text(encoding="utf-8"))["rows"]
        hyb_items = [
            (r["case_id"], r["grounded_payload"]["problem_text"], r["grounded_payload"], r.get("attribution", "hybrid"))
            for r in hyb_rows
            if r.get("grounded_payload") and r.get("expected_status") == "SERVED"
        ]

        res_p9_gold = _run_ss2_batch(be_dir, args.work_dir, p9_items)
        res_p10_gold = _run_ss2_batch(be_dir, args.work_dir, p10_gold_items)
        res_m1 = _run_ss2_batch(be_dir, args.work_dir, m1_items)
        res_hyb = _run_ss2_batch(be_dir, args.work_dir, hyb_items)

        missing_goal_cases = [
            {"case_id": r["case_id"], "group": r["ss1"]["group"], "dc_status": r.get("dc_status"), "dc_reason_code": r.get("dc_reason_code")}
            for batch in (res_p9_gold, res_p10_gold, res_m1)
            for r in batch["rows"]
            if r.get("dc_status") != "ATTACHED" or r.get("dc_reason_code") == "MISSING_GOAL"
        ]

        out = {
            "schema": "p10-ss2-compatibility-replay/1",
            "ss2_commit": commit,
            "backend_archive_sha256": sha256(archive).hexdigest(),
            "read_only_worktree_guarantee": True,
            "batches": {
                "p9_gold": res_p9_gold,
                "p10_gold": res_p10_gold,
                "p10_m1_self_generated": res_m1,
                "p10_hybrid_grounded": res_hyb,
            },
            "summary": {
                "p9_gold": res_p9_gold["counts"],
                "p10_gold": res_p10_gold["counts"],
                "p10_m1_self_generated": res_m1["counts"],
                "p10_hybrid_grounded": res_hyb["counts"],
                "dc_non_attached_or_missing_goal": missing_goal_cases,
            },
        }
        args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(out["summary"], ensure_ascii=False, indent=2), flush=True)
    finally:
        if args.work_dir.exists():
            shutil.rmtree(args.work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
