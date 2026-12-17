"""Offline Model 1 regression evaluation using the frozen Phase 4 comparators."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import time

import run_model1_phase4_comparative_eval as phase4
from run_model1_phase2_comparative_eval import PROSP75_PATH

RUN_DIR = resolve_script_out_dir(f"model1-capability-sync", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
HOLDOUT_PATH = resolve_script_input(f"model1-capability-sync", "inputs/internal-holdout.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
HOLDOUT_LOCK_PATH = resolve_script_input(f"model1-capability-sync", "inputs/internal-holdout.lock.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input


def _vector(values):
    return tuple(Fraction(value) for value in values)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def construction_goal_verified(goal: dict, response: dict) -> bool:
    """Check a requested construction using the exact Scene3D witness or section certificate."""
    route = response.get("route_d") or {}
    if route.get("status") != "SERVED":
        return False
    scene = (response.get("envelope") or {}).get("scene3d") or {}
    objects = {obj["id"]: obj for obj in scene.get("objects") or []}
    operands = goal["operands"]
    if goal["goal_kind"] == "construct_section":
        plane = set(operands["plane"])
        for cert in route.get("sections") or []:
            section = objects.get(cert["section_object_id"], {})
            closure = cert["closure_certificate"]
            if (
                set(cert["plane_points"]) == plane
                and closure.get("verified") is True
                and section.get("closed") is True
                and section.get("polygon") == closure.get("polygon")
            ):
                return True
        return False
    if goal["goal_kind"] != "construct_intersection_line":
        return False
    expected = {frozenset(operands[key]) for key in ("plane1", "plane2")}
    for line in objects.values():
        if line.get("type") != "line3" or line.get("producer") != "intersect_plane_plane":
            continue
        planes = [objects.get(key, {}) for key in line.get("depends", ())]
        if len(planes) != 2 or any(plane.get("type") != "plane3" for plane in planes):
            continue
        labels = {
            frozenset((objects.get(key, {}).get("notation") or key).replace("′", "'") for key in plane["depends"])
            for plane in planes
        }
        if labels != expected:
            continue
        point, direction = _vector(line["point"]), _vector(line["direction"])
        normals = [_vector(plane["normal"]) for plane in planes]
        independent = any(
            normals[0][i] * normals[1][j] != normals[1][i] * normals[0][j]
            for i, j in ((0, 1), (0, 2), (1, 2))
        )
        if independent and any(direction) and all(
            _dot(normal, direction) == 0 and _dot(normal, point) == _dot(normal, _vector(plane["point"]))
            for normal, plane in zip(normals, planes, strict=True)
        ):
            return True
    return False


def prospective_text(suite, cfg, policy, runtime):
    cases = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))["cases"]
    by_id = {case["case_id"]: case for case in cases}
    rows = []
    for item in suite:
        case_id = item["case_id"]
        goals = by_id[case_id]["goal_specs"]
        construction_only = bool(goals) and all(
            goal["goal_kind"] in {"construct_intersection_line", "construct_section"} for goal in goals
        )
        started = time.perf_counter()
        outcome = phase4.route_text_input_local_slm(
            item["prompt"], model_key=cfg["model_key"], closure_mode=phase4.V9_CLOSURE_MODE,
            normalizer_version="v4", policy=policy, use_cache=False, runtime=runtime,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        response = outcome.response or {}
        rd = response.get("route_d") or {}
        legacy = outcome.status == "SERVED" and bool(rd.get("answers"))
        verified = (
            all(construction_goal_verified(goal, response) for goal in goals)
            if construction_only else None
        )
        rows.append({
            "case_id": case_id, "status": outcome.status,
            "route": outcome.telemetry.chosen_route, "reason": (rd.get("refusal") or {}).get("code"),
            "legacy_numeric_output": legacy, "construction_goal_verified": verified,
            "legacy_empty_answers": outcome.status == "SERVED" and not legacy,
            "latency_ms": round(elapsed_ms, 3),
        })
    return {
        "dataset_sha256": hashlib.sha256(PROSP75_PATH.read_bytes()).hexdigest(),
        "total": len(rows),
        "legacy_numeric_output_count": sum(row["legacy_numeric_output"] for row in rows),
        "construction_verified_count": sum(row["construction_goal_verified"] is True for row in rows),
        "served_with_neither_numeric_output_nor_verified_construction": sum(
            row["legacy_empty_answers"] and row["construction_goal_verified"] is not True for row in rows
        ),
        "p50_ms": median(row["latency_ms"] for row in rows),
        "cases": rows,
    }


def evaluate_locked_holdout(lock, cfg, policy, runtime):
    cases = json.loads(HOLDOUT_PATH.read_text(encoding="utf-8"))["cases"]
    records = []
    for case in cases:
        outcome = phase4.route_text_input_local_slm(
            case["problem_text"], model_key=cfg["model_key"], closure_mode=phase4.V9_CLOSURE_MODE,
            normalizer_version="v4", policy=policy, use_cache=False, runtime=runtime,
        )
        response = outcome.response or {}
        rd = response.get("route_d") or {}
        refusal = rd.get("refusal") or {}
        category = (response.get("envelope") or {}).get("failure_category") or rd.get("failure_category")
        answers = rd.get("answers") or {}
        status_ok = outcome.status == case["expected_outcome"]
        if case["expected_outcome"] == "SERVED":
            expected = case["expected_oracles"]
            content_ok = len(answers) == len(expected) and phase4.RM3._check_positive_oracle_phase2(
                answers, exact_oracles=expected
            )[0]
        else:
            content_ok = category == case["expected_refusal_category"]
        records.append({
            "case_id": case["case_id"], "expected_status": case["expected_outcome"],
            "status": outcome.status, "category": category, "reason": refusal.get("code"),
            "answers": answers, "status_match": status_ok, "correct": status_ok and content_ok,
            "route": outcome.telemetry.chosen_route,
        })
    return {"lock": lock, "correct": sum(row["correct"] for row in records), "cases": records}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--runtime-dir", type=Path, required=True)
    parser.add_argument("--suite", choices=("prospective", "regression", "isolated", "holdout"), required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path.")
    cfg = phase4._arm_configs_p4()["P4-R"]
    phase4._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    policy = phase4.HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    runtime = phase4.LSR.LocalSlmRuntime(cache_dir=args.runtime_dir)
    data = {
        "subject": args.subject, "suite": args.suite, "configuration": cfg,
        "semantic_fingerprint": phase4.LSR.compute_model1_semantic_fingerprint(),
        "settings": phase4.LSR.effective_model1_semantic_config(model_key=cfg["model_key"]),
        "results": {},
    }
    results = data["results"]

    def save():
        args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    try:
        if args.suite == "holdout":
            lock = json.loads(HOLDOUT_LOCK_PATH.read_text(encoding="utf-8"))
            if lock["dataset_sha256"] != hashlib.sha256(HOLDOUT_PATH.read_bytes()).hexdigest():
                raise ValueError("Internal holdout dataset changed after lock.")
            if data["semantic_fingerprint"] != lock["semantic_fingerprint"] or data["settings"] != lock["settings"]:
                raise ValueError("Internal holdout configuration changed after lock.")
            results["internal_holdout"] = evaluate_locked_holdout(lock, cfg, policy, runtime)
            save()
        elif args.suite == "isolated":
            results["IP3-41"] = phase4.evaluate_ip3_41_isolation(
                model_key=cfg["model_key"], wire_format=cfg["wire_format"], runtime=runtime
            )
            save()
        elif args.suite == "prospective":
            results["Prospective-75_text"] = prospective_text(
                phase4.RM3._load_suites()["Prospective-75_text"], cfg, policy, runtime
            )
            save()
        else:
            holdout, dataset_sha = phase4._load_phase4_holdout_verified()
            results["Phase4-60"] = phase4._eval_phase4_holdout_single_shot(holdout, cfg, policy, runtime)
            results["Phase4-60"]["dataset_sha256"] = dataset_sha
            save()
            suites = phase4.RM3._load_suites()
            suites["Fresh-72"] = phase4.RM3._load_fresh_holdout_verified()
            suites["Phase3-88"] = phase4.RM3._load_phase3_holdout_verified()
            for name in ("Fresh-72", "Phase3-88", "Model1-Gen-Invariance-64", *phase4.MANDATORY_SUITE_NAMES):
                print(name, flush=True)
                rows = phase4.RM3._eval_routed_suite_p3(name, suites[name], cfg, policy, runtime, store_case_details=True)
                results[name] = phase4._annotate_fresh_72_adjudication(rows) if name == "Fresh-72" else rows
                save()
    finally:
        runtime.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
