"""Step 5.1 (Workstream G): Read-only Dual-Snapshot SS2 Compatibility Replay (fc9a4bf662 & 9a7c73c5e)."""
from __future__ import annotations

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

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["LOCAL_SLM_CACHE_DIR"] = r"C:\tmp\axo-slm"

P11_SPEC = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\model_spec.json"
P11_GGUF = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\AxoP11R2Mixed-Q5_K_M.gguf"
os.environ["LOCAL_SLM_MODEL"] = "p11-r2-mixed-q5_k_m"
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_clause_refs_v2"
os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = P11_SPEC
os.environ["LOCAL_SLM_MODEL_PATH"] = P11_GGUF

REPO = Path(__file__).resolve().parents[6]
RUN_P12 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SS2_REPO = REPO.parent / "geometry-model2-development"
WORK_DIR = Path(r"C:\tmp\p12-scratch\ss2_replay")

for p in (str(REPO / "backend"), str(REPO / "backend/scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai.adaptive_input_router import route_text_input_local_slm  # noqa: E402
from app.ai.hybrid_offline import hybrid_offline_policy  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.ai.local_slm_runtime import shutdown_global_local_slm_runtimes  # noqa: E402
from verify_ss1_ss2_cross_compatibility import _SS2_WORKER_CODE  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _run_ss2_batch(be_dir: Path, tmp_dir: Path, items: list[tuple[str, str, dict[str, Any], str]]) -> dict[str, Any]:
    if not items:
        return {
            "counts": {
                "tested": 0, "served": 0, "refused": 0, "answers_agree": 0,
                "dc_equivalent": 0, "dc_attached": 0, "same_scene_objects": 0,
                "scene_continuity": 0, "missing_goal_failures": 0,
            },
            "rows": [],
        }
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

    inp = tmp_dir / "request.json"
    inp.write_text(json.dumps({"engines": ["optimized"], "items": request}, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(be_dir), "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run(
        [sys.executable, "-c", _SS2_WORKER_CODE, str(be_dir), str(inp)],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=420,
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
        "dc_attached": sum(r["dc_status"] == "ATTACHED" for r in rows),
        "dc_equivalent": sum(r["dc_status"] == "ATTACHED" and r["dc_answer_agreement"] == "EQUIVALENT" for r in rows),
        "same_scene_objects": sum(r["same_scene_objects"] for r in rows),
        "scene_continuity": sum(r["formation_continuity_issue_codes"] == [] for r in rows),
        "missing_goal_failures": sum(r.get("dc_reason_code") == "MISSING_GOAL" for r in rows),
    }
    return {"counts": counts, "meta": report["meta"], "rows": rows}


def _collect_p12_served_payloads() -> list[tuple[str, str, dict[str, Any], str]]:
    lock_cases = json.loads((RUN_P12 / "inputs" / "phase12-live-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]
    live_rows = {r["case_id"]: r for r in json.loads((RUN_P12 / "LIVE_BROWSER_E2E_EVALUATION.json").read_text(encoding="utf-8"))["cases"]}
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    items: list[tuple[str, str, dict[str, Any], str]] = []
    for c in lock_cases:
        cid = c["case_id"]
        if (live_rows.get(cid) or {}).get("route_d_status") != "SERVED":
            continue
        out = route_text_input_local_slm(
            c["text"],
            model_key="p11-r2-mixed-q5_k_m",
            wire_format="compact_clause_refs_v2",
            closure_mode="v9",
            normalizer_version="v4",
            recovery_mode="off",
            use_cache=False,
            allow_download=False,
            policy=policy,
            timeout_seconds=60.0,
        )
        rd = (out.response or {}).get("route_d") or {}
        if out.status != "SERVED":
            continue
        # Reconstruct verified canonical payload via deterministic parser or SLM cache-free payload capture
        from app.ai.local_geometry_parser import parse_geometry_problem_locally
        from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
        from app.ai.local_slm_extractor import run_local_slm_extraction
        payload = None
        if rd.get("extraction_mode") == "LOCAL_DETERMINISTIC_PARSER":
            payload = parse_geometry_problem_locally(c["text"]).payload
        elif rd.get("extraction_mode") == "LOCAL_PARSER_AFTER_V3_NORMALIZER":
            vn = normalize_for_slm_grounding(c["text"], normalizer_version="v4")
            payload = parse_geometry_problem_locally(vn.canonical_text).payload
        else:
            slm_res = run_local_slm_extraction(
                c["text"],
                model_key="p11-r2-mixed-q5_k_m",
                strategy="compact_clause",
                closure_mode="v9",
                normalizer_version="v4",
                use_verified_normalizer=False,
                wire_format="compact_clause_refs_v2",
                recovery_mode="off",
                use_cache=False,
                allow_download=False,
                timeout_s=60.0,
            )
            payload = slm_res.canonical_payload
        if payload:
            items.append((cid, payload.get("problem_text") or c["text"], payload, c["stratum"]))
    try:
        shutdown_global_local_slm_runtimes()
    except Exception:
        pass
    return items


def main() -> int:
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR, ignore_errors=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    p11_study = STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206"
    p11_rows = _read_jsonl(p11_study / "datasets/holdout_p11.jsonl")
    p11_pos = [(r["case_id"], r["text"], r["canonical"], r["group"]) for r in p11_rows if r.get("expected_status") == "SERVED"]
    p11_neg = [(r["case_id"], r["text"], r["canonical"], r["group"]) for r in p11_rows if r.get("expected_status") != "SERVED"]

    # Locate the exact 7 legacy midpoint MISSING_GOAL cases + 1 Phase 12 highlight case
    missing_ids = {
        "P8L-square_pyramid-midpoint_construction-1",
        "P8L-tetrahedron-midpoint_construction-1",
        "P8L-oblique_prism-midpoint_construction-1",
        "P8L-cube-midpoint_construction-1",
        "P8L-cuboid-midpoint_construction-1",
        "P8L-right_prism-midpoint_construction-1",
        "P10H-S1-cuboid-midpoint_construction-9",
    }
    midpoint_7: list[tuple[str, str, dict[str, Any], str]] = []
    p9_dir = STORAGE_ROOT / "research/SS1/semantic-representation-20261206"
    for path in [p9_dir / f"learning/{s}.jsonl" for s in ("train", "validation", "holdout")] + [p9_dir / "curved/holdout.jsonl"]:
        for r in _read_jsonl(path):
            if r["case_id"] in missing_ids:
                midpoint_7.append((r["case_id"], r["text"], r["canonical"], r["group"]))
    p10_hold = STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/dataset/holdout.jsonl"
    for r in _read_jsonl(p10_hold):
        if r["case_id"] in missing_ids:
            midpoint_7.append((r["case_id"], r["text"], r["canonical"], r["group"]))

    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    m01_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD), SA = 6a. Gọi M là trung điểm của SC. Dựng điểm M."
    m01_pl = parse_geometry_problem_locally(m01_txt).payload
    midpoint_plus_m01 = list(midpoint_7) + ([("P12D-M01_midpoint_only_with_len", m01_txt, m01_pl, "highlight_geometry_p12")] if m01_pl else [])

    p12_served_items = _collect_p12_served_payloads()

    snapshots = [
        ("ss2_fc9a4bf662_historical", REPO, "fc9a4bf66211437ebc23011ffb1b673ae6703a6b"),
        ("ss2_9a7c73c5e_latest_verified", SS2_REPO, "9a7c73c5e"),
    ]

    snapshot_results: dict[str, Any] = {}
    midpoint_fixture_rows: dict[str, dict[str, Any]] = {}
    try:
        for label, git_repo, rev in snapshots:
            argv = ["git", "-C", str(git_repo)]
            commit = subprocess.check_output([*argv, "rev-parse", f"{rev}^{{commit}}"], text=True).strip()
            archive = subprocess.check_output([*argv, "archive", "--format=tar", commit, "backend/app", "backend/cache_identity.lock.json"])
            tar_sha = sha256(archive).hexdigest()
            snap_dir = WORK_DIR / label
            snap_dir.mkdir(parents=True, exist_ok=True)
            with tarfile.open(fileobj=BytesIO(archive), mode="r:") as tf:
                tf.extractall(path=snap_dir, filter="data")
            be_dir = snap_dir / "backend"
            tmp_req_dir = WORK_DIR / f"req_{label}"
            tmp_req_dir.mkdir(parents=True, exist_ok=True)

            res_p11_pos = _run_ss2_batch(be_dir, tmp_req_dir, p11_pos)
            res_p11_neg = _run_ss2_batch(be_dir, tmp_req_dir, p11_neg)
            res_p12_live = _run_ss2_batch(be_dir, tmp_req_dir, p12_served_items)
            res_mid7 = _run_ss2_batch(be_dir, tmp_req_dir, midpoint_plus_m01)

            for row in res_mid7["rows"]:
                cid = row["case_id"]
                item_tup = next(x for x in midpoint_plus_m01 if x[0] == cid)
                ent = midpoint_fixture_rows.setdefault(
                    cid,
                    {
                        "case_id": cid,
                        "group": item_tup[3],
                        "problem_text": item_tup[1],
                        "canonical_payload": item_tup[2],
                        "snapshots": {},
                    },
                )
                ent["snapshots"][label] = {
                    "commit": commit,
                    "bridge_accepted": row["bridge_accepted"],
                    "bridge_goal_kinds": row["bridge_goal_kinds"],
                    "ss2_kernel_status": row["ss2_kernel_status"],
                    "dc_status": row["dc_status"],
                    "dc_reason_code": row["dc_reason_code"],
                    "dc_plans_count": row["dc_plans_count"],
                }

            snapshot_results[label] = {
                "commit": commit,
                "archive_sha256": tar_sha,
                "meta": res_p11_pos["meta"],
                "datasets": {
                    "p11_gold_positive": res_p11_pos["counts"],
                    "p11_gold_negative": res_p11_neg["counts"],
                    "p12_live_self_generated_served": res_p12_live["counts"],
                    "midpoint_7_plus_p12_m01": res_mid7["counts"],
                },
                "p12_live_rows": [
                    {
                        "case_id": r["case_id"],
                        "ss2_kernel_status": r["ss2_kernel_status"],
                        "same_kernel_answers": r["same_kernel_answers"],
                        "dc_status": r["dc_status"],
                        "dc_answer_agreement": r.get("dc_answer_agreement"),
                        "dc_reason_code": r.get("dc_reason_code"),
                        "dc_plans_count": r["dc_plans_count"],
                        "same_scene_objects": r["same_scene_objects"],
                        "formation_steps_count": r["formation_steps_count"],
                    }
                    for r in res_p12_live["rows"]
                ],
            }

        fixtures_out = {
            "schema": "p12-ss2-midpoint-missing-goal-fixtures/1",
            "historical_7_missing_goal_ids": sorted(missing_ids),
            "p12_added_highlight_probe": "P12D-M01_midpoint_only_with_len",
            "ss2_root_cause_location": "backend/app/simulation/construction/bridge.py:1061 (_NO_NEW_FACT_GOALS / missing GoalSpec on highlight_geometry)",
            "fixtures": list(midpoint_fixture_rows.values()),
        }
        (RUN_P12 / "inputs" / "ss2_midpoint_missing_goal_fixtures.json").write_text(
            json.dumps(fixtures_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        replay_out = {
            "schema": "p12-ss2-compatibility-replay/1",
            "read_only_worktree_guarantee": True,
            "snapshots": snapshot_results,
            "comparison_summary": {
                k: {
                    lbl: snapshot_results[lbl]["datasets"][k]
                    for lbl in snapshot_results
                }
                for k in ("p11_gold_positive", "p11_gold_negative", "p12_live_self_generated_served", "midpoint_7_plus_p12_m01")
            },
        }
        (RUN_P12 / "SS2_COMPATIBILITY_REPLAY.json").write_text(
            json.dumps(replay_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(json.dumps(replay_out["comparison_summary"], indent=2, ensure_ascii=False))
    finally:
        if WORK_DIR.exists():
            shutil.rmtree(WORK_DIR, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
