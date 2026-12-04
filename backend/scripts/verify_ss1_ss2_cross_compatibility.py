# -*- coding: utf-8 -*-
"""Read-only Cross-Session SS1 <-> SS2 Compatibility Verifier (Phase G).

Runs in two strictly isolated stages:
1. Stage 1 (SS1 worktree): obtains SS1 canonical TypedFactNext/2 payloads + SS1 Exact Kernel answers
   for core polyhedra, all 14 Phase 3 SERVED-unattached probes, and Phase 4 C2/C3/C4 expansions.
2. Stage 2 (read-only subprocess against SS2 worktree): feeds those exact SS1 payloads into SS2's
   `Source Gate -> Registry -> Exact Kernel -> Model 2 / Dynamic Construction Planner -> Scene3D`
   under `optimized` (`v5_shipped`), `optimized-prereq`, and `optimized-deep-prereq`.

Reads SS2 through Git and runs the extracted snapshot in a temporary directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any
from unittest.mock import patch


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.ai import adapter4_route as A4  # noqa: E402
from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.adaptive_input_router import route_text_input, route_text_input_local_slm  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    run_local_slm_extraction,
)
import probe_model1_phase3_capability_matrix as P3M  # noqa: E402


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration"
)
OUT_JSON = RUN_DIR / "SS1_SS2_CROSS_COMPATIBILITY.json"
DEFAULT_SS2_WORKTREE = Path(__file__).resolve().parents[3] / "geometry-model2-development"

PHASE3_14_UNATTACHED_IDS: tuple[str, ...] = (
    "ENT_CYLINDER_NAMED",
    "ENT_CONE_NAMED",
    "ENT_SPHERE_NAMED",
    "SEC_CURVED_AXIAL",
    "SEC_CONE_RATIO_SUBSOLID",
    "SEC_SPHERE_AT_DIST",
    "SEC_SPHERE_THROUGH_CENTER",
    "SEC_CURVED_PARALLEL_DIST",
    "GOAL_RESIDUAL_VOLUME",
    "GOAL_LENGTH_RATIO",
    "ENT_OBLIQUE_PRISM",
    "ENT_HOSTED_INSCRIBED_SPHERE",
    "ENT_MULTI_SOLID",
    "QTY_SEGMENT_RATIO",
)


def _redact(s: str) -> str:
    s_n = str(s).replace("\\", "/")
    s_n = re.sub(r"[A-Za-z]:/(?:Users|Documents)/[^\s\"']+", "<LOCAL_PATH_REDACTED>", s_n)
    return s_n


def _build_cross_compat_cases() -> list[dict[str, Any]]:
    p3_by_id = {c["cap_id"]: c for c in P3M.build_capability_probes()}
    cases: list[dict[str, Any]] = []

    # 1. Core attached polyhedra controls
    for cid in (
        "ENT_PYRAMID",
        "ENT_REGULAR_PYRAMID",
        "ENT_RIGHT_PRISM",
        "QTY_DIHEDRAL",
        "SEC_POLY_PAR_PLANE",
        "REL_POINT_REFLECTION",
        "GOAL_DIST_LINE_PLANE",
        "GOAL_MULTI_3",
    ):
        c = p3_by_id[cid]
        cases.append({
            "case_id": cid,
            "stratum": "core_polyhedra_control",
            "problem_text": c["problem_text"],
            "fallback_payload": c.get("oracle_payload"),
            "is_phase3_unattached_14": False,
        })

    # 2. All 14 exact Phase 3 SERVED-unattached probes
    for cid in PHASE3_14_UNATTACHED_IDS:
        c = p3_by_id[cid]
        cases.append({
            "case_id": cid,
            "stratum": "phase3_14_unattached",
            "problem_text": c["problem_text"],
            "fallback_payload": c.get("oracle_payload"),
            "is_phase3_unattached_14": True,
        })

    # 3. Phase 4 newly supported C2/C3/C4 capabilities
    p4_new = [
        (
            "P4_C2_AXIS_POINT_SECTION",
            "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9. Mặt phẳng (P) song song với đáy và cắt trục SO tại M sao cho SM/SO = 1/3 cắt hình nón theo một đường tròn. Tính diện tích thiết diện.",
        ),
        (
            "P4_C2_AXIS_RATIO_FRUSTUM",
            "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9. Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ 2/3 tính từ đỉnh S cắt hình nón theo một đường tròn. Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt. Tính thể tích khối nón cụt.",
        ),
        (
            "P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG",
            "Cho hình nón đỉnh S, đáy là đường tròn tâm O, điểm B thuộc đường tròn đáy, chiều cao SO = 12, bán kính đáy OB = 5. Tính diện tích toàn phần của hình nón.",
        ),
        (
            "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER",
            "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 3 và chiều cao h = 4. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O. Tính bán kính mặt cầu (I).",
        ),
        (
            "P4_C4_HOSTED_POLY_EXPLICIT_CENTER",
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B với AB = 3, BC = 4, SA vuông góc với (ABC) và SA = 5. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp S.ABC. Tính bán kính mặt cầu (I).",
        ),
    ]
    for cid, ptxt in p4_new:
        cases.append({
            "case_id": cid,
            "stratum": "phase4_expanded_capability",
            "problem_text": ptxt,
            "fallback_payload": None,
            "is_phase3_unattached_14": False,
        })

    return cases


_SS2_WORKER_CODE = r'''
import hashlib, json, os, sys
from pathlib import Path
from unittest.mock import patch

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"

ss2_be = sys.argv[1]
if ss2_be not in sys.path:
    sys.path.insert(0, ss2_be)

from app.ai import adapter4_route as A4
from app.simulation.construction import integration as construction, policy as P, model2_advisor as M2A
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

req = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
results = {}
hook = construction.verified_construction_for_served_result
hook_results = []

def trace_hook(*args, **kwargs):
    report = hook(*args, **kwargs)
    hook_results.append(report)
    return report

for eng in req["engines"]:
    os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = eng
    eng_rows = []
    for item in req["items"]:
        payload = item["ss1_payload"]
        if not payload:
            eng_rows.append({
                "case_id": item["case_id"], "ss2_kernel_status": "NO_SS1_PAYLOAD",
                "bridge_accepted": False, "bridge_reason_code": None, "bridge_goal_kinds": [],
                "dc_status": "NOT_EVALUATED", "dc_reason_code": None, "scene3d_valid": None,
            })
            continue
        br = bridge_verified_facts_to_construction_input(
            case_id=item["case_id"],
            problem_text=payload.get("problem_text") or item["problem_text"],
            raw_facts_payload=payload,
        )
        hook_results.clear()
        with patch.object(construction, "verified_construction_for_served_result", trace_hook):
            r = A4.run_typed_fact_next_v2_route(payload)
        rd = r.route_d or {}
        dc = (r.details or {}).get("dynamic_construction") or {}
        hook_result = hook_results[0] if len(hook_results) == 1 else {}
        dc_inner = dc.get("dynamic_construction") or {}
        objects = (r.scene3d or {}).get("objects") or []
        ids = {obj.get("id") for obj in objects}
        scene_ok = bool(objects and None not in ids and len(ids) == len(objects) and all(
            obj.get("type") and set(obj.get("depends") or ()) <= ids for obj in objects
        ))
        cont_steps = len(((r.scene3d or {}).get("formation") or {}).get("steps") or ())
        plans = dc.get("alternative_plans") or []
        scene = r.scene3d or {}
        eng_rows.append({
            "case_id": item["case_id"],
            "bridge_accepted": bool(br.accepted),
            "bridge_source_gate_status": br.source_gate_status,
            "bridge_has_frame": br.frame is not None,
            "bridge_reason_code": getattr(br, "reason_code", None) or getattr(br, "source_gate_code", None),
            "bridge_unsupported_goals": [g.goal_kind for g in (br.goal_specs or ()) if g.goal_kind == "unsupported_goal"],
            "bridge_goal_kinds": [g.goal_kind for g in (br.goal_specs or ())],
            "bridge_goal_specs": [g.to_dict() for g in (br.goal_specs or ())],
            "ss2_kernel_status": r.status,
            "ss2_kernel_code": (rd.get("refusal") or {}).get("code") or getattr(r, "code", None),
            "ss2_answers": rd.get("answers"),
            "dc_status": dc.get("status") or ("NOT_SERVED" if r.status != "SERVED" else "ABSENT"),
            "dc_hook_status": hook_result.get("status"),
            "dc_reason_code": dc.get("reason_code") or hook_result.get("reason_code"),
            "dc_comparator_reason": hook_result.get("comparator_reason"),
            "dc_plans_count": dc_inner.get("plans_count") or len(plans),
            "dc_proof_graph_id": dc_inner.get("proof_graph_id"),
            "dc_answer_agreement": dc_inner.get("answer_agreement"),
            "scene3d_valid": scene_ok,
            "scene_objects_sha256": hashlib.sha256(json.dumps(objects, ensure_ascii=False, sort_keys=True).encode()).hexdigest() if objects else None,
            "formation_continuity_issue_codes": sorted({issue["code"] for issue in validate_construction_continuity(scene)}) if scene else None,
            "formation_steps_count": cont_steps,
            "search_engine": eng,
        })
    results[eng] = eng_rows

meta = {
    "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
    "qualified_engines_requested": req["engines"],
    "advisor_mode": M2A.resolve_model2_advisor_mode(None),
    "trained_policy_cache_identity": P.trained_policy_cache_identity(),
    "supported_goal_kinds_count": len(P.SUPPORTED_GOAL_KINDS) if hasattr(P, "SUPPORTED_GOAL_KINDS") else None,
    "operator_contract_v2": P.operator_contract_hash_v2(),
    "goal_kinds": sorted(getattr(P, "SUPPORTED_GOAL_KINDS", ())),
}
print(json.dumps({"meta": meta, "results": results}, ensure_ascii=False))
'''


def _classify_unattached_root_cause(ss2_row: dict[str, Any]) -> str:
    dc_st = str(ss2_row.get("dc_status") or "")
    if dc_st == "ATTACHED":
        return "ATTACHED_IN_LATEST_SS2"
    rc = str(ss2_row.get("dc_reason_code") or ss2_row.get("bridge_reason_code") or "")
    gk = list(ss2_row.get("bridge_goal_kinds") or ())
    if not ss2_row.get("bridge_accepted"):
        if "CURVED" in rc or "FRUSTUM" in rc or "RATIO" in rc or "MULTI" in rc or "SEGMENT" in rc or "PRISM" in rc:
            return "MISSING_REPRESENTATION"
        return "BRIDGE_REJECTED" if rc else "DOWNSTREAM_CAUSE_UNRESOLVED"
    if "unsupported_goal" in gk:
        return "UNSUPPORTED_BRIDGE_GOAL"
    if "INSUFFICIENT" in rc or "BUDGET" in rc or "DEAD_END" in rc or "NO_PLAN" in rc or "PREREQ" in rc:
        return "MISSING_PLANNER_RULE"
    if "SCENE" in rc or "CONTINUITY" in rc:
        return "SCENE3D_LIMITATION"
    if "UNSUPPORTED" in rc:
        return "UNSUPPORTED_CONSTRUCTION"
    return "DOWNSTREAM_CAUSE_UNRESOLVED"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ss2-commit", default="HEAD")
    parser.add_argument("--inputs", type=Path, help="JSON list of raw cases to evaluate instead of the default probes")
    parser.add_argument("--output", type=Path, default=OUT_JSON)
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--optimized-only", action="store_true", help="Evaluate only the shipped search engine")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path to preserve existing evidence.")
    ss2_root = DEFAULT_SS2_WORKTREE
    if not (ss2_root / "backend/app/simulation/construction").is_dir():
        raise FileNotFoundError(f"Missing read-only SS2 worktree at expected path")

    import io
    import tarfile

    git_ss2 = ["git", "-c", f"safe.directory={ss2_root.as_posix()}", "-C", str(ss2_root)]
    ss2_branch = subprocess.run([*git_ss2, "branch", "--show-current"], capture_output=True, text=True, check=True).stdout.strip()
    ss2_head = subprocess.run(
        [*git_ss2, "rev-parse", "--verify", "--end-of-options", f"{args.ss2_commit}^{{commit}}"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    ss2_status_snapshot = subprocess.run([*git_ss2, "status", "--short"], capture_output=True, text=True, check=True).stdout.strip()

    cases = json.loads(args.inputs.read_text(encoding="utf-8")) if args.inputs else _build_cross_compat_cases()
    if len({case["case_id"] for case in cases}) != len(cases):
        parser.error("Case IDs must be unique.")

    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"
    os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
    os.environ["LOCAL_SLM_P3_EXPANSION"] = "1"
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_tuple_v10"
    os.environ["LOCAL_SLM_MODEL"] = LSR.V10R_EXPERIMENTAL_MODEL_KEY
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    rt = LSR.LocalSlmRuntime(cache_dir=args.runtime_dir)
    stage1_items: list[dict[str, Any]] = []
    replay_extractor = AIR.ReplayExtractor
    captured: list[dict[str, Any]] = []

    def trace_replay(outputs):
        captured.extend(outputs.values())
        return replay_extractor(outputs)

    try:
        for c in cases:
            clear_local_geometry_parser_cache()
            captured.clear()
            with patch.object(AIR, "ReplayExtractor", trace_replay):
                out = route_text_input_local_slm(
                    c["problem_text"],
                    model_key=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
                    closure_mode=V9_CLOSURE_MODE,
                    normalizer_version="v4",
                    policy=pol,
                    use_cache=False,
                    runtime=rt,
                    recovery_mode="same_model_bounded",
                )
            rd = (out.response or {}).get("route_d") or {}
            payload = captured[-1] if captured else None
            payload_origin = "routed_typed_facts" if payload is not None else None
            if payload is None and args.inputs is None and c.get("fallback_payload") is not None:
                payload = c["fallback_payload"]
                payload_origin = "legacy_oracle_payload"
            if payload is None and out.status == "SERVED" and args.inputs is None:
                ext_s = run_local_slm_extraction(
                    c["problem_text"],
                    model_key=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
                    runtime=rt,
                    allow_download=False,
                    use_cache=False,
                    allow_parser_reconcile=True,
                    closure_mode=V9_CLOSURE_MODE,
                    wire_format="compact_tuple_v10",
                    recovery_mode="same_model_bounded",
                )
                payload = ext_s.canonical_payload
                payload_origin = "separate_slm_extraction" if payload is not None else None
            # Always run SS1 Exact Kernel directly on the SS1 payload so answer agreement is strictly comparable
            ss1_k = A4.run_typed_fact_next_v2_route(payload) if payload else None
            objects = ((ss1_k.scene3d or {}).get("objects") or []) if ss1_k else []
            stage1_items.append({
                "case_id": c["case_id"],
                "stratum": c.get("stratum"),
                "expected_outcome": c.get("expected_outcome"),
                "is_phase3_unattached_14": c.get("is_phase3_unattached_14", False),
                "problem_text": c["problem_text"],
                "ss1_routed_status": out.status,
                "ss1_chosen_route": getattr(out.telemetry, "chosen_route", None),
                "ss1_routed_answers": rd.get("answers"),
                "ss1_routed_reason": (rd.get("refusal") or {}).get("code"),
                "ss1_source_gate": out.receipt.get("source_gate"),
                "ss1_kernel_status": ss1_k.status if ss1_k else "NO_PAYLOAD",
                "ss1_kernel_answers": (ss1_k.route_d or {}).get("answers") if ss1_k else None,
                "ss1_scene3d_emitted": bool(ss1_k and ss1_k.scene3d),
                "ss1_scene_objects_sha256": hashlib.sha256(json.dumps(objects, ensure_ascii=False, sort_keys=True).encode()).hexdigest() if objects else None,
                "ss1_payload_sha256": hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest() if payload else None,
                "ss1_payload_origin": payload_origin,
                "ss1_payload": payload,
            })
    finally:
        rt.shutdown()
        LSR.shutdown_global_local_slm_runtimes()

    # Stage 2: run read-only subprocess against immutable `git archive` snapshot of SS2 HEAD (zero writes to SS2 worktree)
    import tempfile
    engines = [
        "optimized",
        "optimized-prereq",
        "optimized-s2-prereq",
        "optimized-deep-prereq",
        "optimized-s2-deep-prereq",
    ]
    if args.inputs:
        engines.append("optimized-deep-prereq-certified")
    if args.optimized_only:
        engines = ["optimized"]
    sub_env = dict(os.environ)
    sub_env["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        snap_dir = Path(td) / "ss2_snap"
        snap_dir.mkdir(parents=True, exist_ok=True)
        arch = subprocess.run(
            [*git_ss2, "archive", "--format=tar", ss2_head, "backend/app", "backend/cache_identity.lock.json"],
            capture_output=True,
            check=True,
        )
        snapshot_sha256 = hashlib.sha256(arch.stdout).hexdigest()
        with tarfile.open(fileobj=io.BytesIO(arch.stdout), mode="r:") as tf:
            tf.extractall(path=snap_dir, filter="data")
        ss2_snap_be = str(snap_dir / "backend")
        sub_env["PYTHONPATH"] = ss2_snap_be
        req_file = Path(td) / "ss1_to_ss2_req.json"
        req_file.write_text(
            json.dumps({"engines": engines, "items": stage1_items}, ensure_ascii=False),
            encoding="utf-8",
        )
        sp = subprocess.run(
            [sys.executable, "-c", _SS2_WORKER_CODE, ss2_snap_be, str(req_file)],
            capture_output=True,
            encoding="utf-8",
            env=sub_env,
        )
        if sp.returncode:
            lines = sp.stderr.strip().splitlines()
            raise RuntimeError(f"SS2 verification worker failed: {_redact(lines[-1]) if lines else sp.returncode}")
    ss2_out = json.loads([ln for ln in sp.stdout.splitlines() if ln.strip().startswith("{")][-1])

    # Summarize cross-compatibility and classify all 14 unattached Phase 3 probes
    summary_by_engine: dict[str, Any] = {}
    phase3_14_classification: list[dict[str, Any]] = []

    ss1_by_id = {x["case_id"]: x for x in stage1_items}
    for eng in engines:
        rows = ss2_out["results"][eng]
        kernel_served = sum(1 for r in rows if r["ss2_kernel_status"] == "SERVED")
        answer_agree = sum(
            1
            for r in rows
            if r["ss2_kernel_status"] == "SERVED"
            and r["ss2_answers"] == ss1_by_id[r["case_id"]]["ss1_kernel_answers"]
        )
        dc_attached = sum(1 for r in rows if r["dc_status"] == "ATTACHED")
        dc_equiv = sum(1 for r in rows if r["dc_status"] == "ATTACHED" and r["dc_answer_agreement"] == "EQUIVALENT")
        scene_valid = sum(1 for r in rows if r["scene3d_valid"])
        summary_by_engine[eng] = {
            "total_cases": len(rows),
            "ss2_kernel_served": kernel_served,
            "ss1_ss2_answer_agreement": answer_agree,
            "dc_attached": dc_attached,
            "dc_answer_equivalent": dc_equiv,
            "scene3d_valid": scene_valid,
            "identical_scene_objects": sum(
                bool(r.get("scene_objects_sha256"))
                and r["scene_objects_sha256"] == ss1_by_id[r["case_id"]]["ss1_scene_objects_sha256"]
                for r in rows
            ),
            "formation_continuity_valid": sum(r.get("formation_continuity_issue_codes") == [] for r in rows),
        }

    # Detailed probe classification using `optimized-prereq` and `optimized`
    opt_by_id = {r["case_id"]: r for r in ss2_out["results"]["optimized"]}
    prereq_by_id = {r["case_id"]: r for r in ss2_out["results"].get("optimized-prereq", [])}
    deep_by_id = {r["case_id"]: r for r in ss2_out["results"].get("optimized-deep-prereq", [])}

    for cid in PHASE3_14_UNATTACHED_IDS:
        if cid not in opt_by_id:
            continue
        r_opt = opt_by_id[cid]
        r_pre = prereq_by_id.get(cid, {"dc_status": "NOT_EVALUATED"})
        r_deep = deep_by_id.get(cid, {"dc_status": "NOT_EVALUATED"})
        phase3_14_classification.append({
            "cap_id": cid,
            "ss1_status": ss1_by_id[cid]["ss1_routed_status"],
            "ss1_answers": ss1_by_id[cid]["ss1_routed_answers"],
            "ss2_optimized_dc": r_opt["dc_status"],
            "ss2_prereq_dc": r_pre["dc_status"],
            "ss2_deep_prereq_dc": r_deep["dc_status"],
            "bridge_accepted": r_opt["bridge_accepted"],
            "bridge_reason_code": r_opt["bridge_reason_code"],
            "bridge_goal_kinds": r_opt["bridge_goal_kinds"],
            "dc_reason_code": r_opt["dc_reason_code"],
            "root_cause_classification": _classify_unattached_root_cause(r_deep if r_deep["dc_status"] == "ATTACHED" else r_opt),
        })

    doc = {
        "schema_version": "axo-ss1-ss2-cross-compatibility/1",
        "ss2_readonly_snapshot": {
            "branch": ss2_branch,
            "head_sha": ss2_head,
            "backend_archive_sha256": snapshot_sha256,
            "read_only_snapshot_method": "git_archive_tempdir_no_worktree_writes",
            "concurrent_ss2_worktree_dirty": bool(ss2_status_snapshot),
            **ss2_out["meta"],
        },
        "summary_by_engine": summary_by_engine,
        "phase3_14_unattached_classification": phase3_14_classification,
        "stage1_ss1_items": [{k: v for k, v in x.items() if k != "ss1_payload"} for x in stage1_items],
        "stage2_ss2_results": ss2_out["results"],
    }
    raw = _redact(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    if any(x in raw for x in ("D:" + "\\Documents", "C:" + "\\Users", "D:" + "/Documents", "C:" + "/Users")):
        raise AssertionError("Local path leaked into cross-compatibility JSON!")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(raw, encoding="utf-8")
    print("[STEP7] SS1<->SS2 Cross-Compatibility Summary:")
    print(json.dumps({"ss2_head": ss2_head, "summary_by_engine": summary_by_engine}, indent=2, ensure_ascii=False))
    print("Phase 3 14-probe classification:")
    for p in phase3_14_classification:
        print(f"  {p['cap_id']:28s} opt={p['ss2_optimized_dc']:8s} pre={p['ss2_prereq_dc']:8s} deep={p['ss2_deep_prereq_dc']:8s} cls={p['root_cause_classification']} br={p['bridge_reason_code']} dc={p['dc_reason_code']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
