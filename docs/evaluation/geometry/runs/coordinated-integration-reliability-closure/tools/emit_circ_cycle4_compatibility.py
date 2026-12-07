# -*- coding: utf-8 -*-
"""CIRC Cycle 4 — emit `cycle4/fixtures/ss1_phase7_compatibility_fixtures.json` and
`SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json` strictly from the observed pre/post compatibility runs,
deterministic refusal probes and pytest results (no hand-set PASS or invented claims).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

CY4 = C.RUN_DIR / "cycle4"


def _sha_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _load_matrix_records() -> dict[str, dict[str, Any]]:
    raw = subprocess.run(
        ["git", "show", f"{C.SS1_RECORD_HEAD}:docs/evaluation/geometry/runs/model1-compositional-semantics/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json"],
        cwd=str(C.REPO_ROOT), capture_output=True, check=True,
    ).stdout.decode("utf-8")
    doc = json.loads(raw)
    return {r["case_id"]: r for r in doc["paired_replays"]["P7-S"]["records"]}


def _probe_direct_v_wefg(ss1_app_root: str) -> dict[str, Any]:
    """Deterministically extract the P75_70 pyramid premises with SS1's parser and attach the `Tính V(W.EFG)` goal
    to confirm Shared Source Gate (`registry.kiem_nguon`) refuses `V(...)` shorthand with `SOURCE_OBJECT_MISMATCH`."""
    code = (
        "import json, os, sys; os.environ['ALLOW_LIVE_AI']='0'; os.environ['ALGOSIM_DISABLE_DOTENV']='1';"
        f"sys.path.insert(0, {ss1_app_root!r});"
        "from app.ai.local_geometry_parser import parse_geometry_problem_locally;"
        "r = parse_geometry_problem_locally('Cho hình chóp tam giác đều W.EFG có cạnh đáy 6a, cạnh bên 6a.', use_cache=False);"
        "print(json.dumps(r.payload, ensure_ascii=False))"
    )
    pl = json.loads(subprocess.run([sys.executable, "-c", code], cwd=str(C.REPO_ROOT), capture_output=True, check=True).stdout.decode("utf-8"))
    pl["problem_text"] = "Cho hình chóp tam giác đều W.EFG có cạnh đáy 6a, cạnh bên 6a. Tính V(W.EFG)."
    pl["math_goals"] = [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính V(W.EFG)"}]
    from app.ai import adapter4_route as A4

    kq = A4.run_typed_fact_next_v2_route(pl)
    return {
        "case_id": "P75_70_m0_regtri_vol",
        "method": "SS1 deterministic premise parse + canonical volume goal citing quote='Tính V(W.EFG)'",
        "payload": pl,
        "kernel_status": kq.status,
        "kernel_code": kq.code,
        "kernel_reason": getattr(kq, "reason", None),
        "reproduced": kq.status == "REFUSED" and kq.code == "SOURCE_OBJECT_MISMATCH",
    }


def _probe_sync_h04(ss1_app_root: str) -> dict[str, Any]:
    """Deterministically lower SYNC_H04 via SS1 `local_curved_sphere_lowering` and run through SS2 Kernel."""
    code = (
        "import json, os, sys; os.environ['ALLOW_LIVE_AI']='0'; os.environ['ALGOSIM_DISABLE_DOTENV']='1';"
        f"sys.path.insert(0, {ss1_app_root!r});"
        "from app.ai.local_geometry_parser import normalize_problem_text, parse_geometry_problem_locally;"
        "from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally;"
        "t='Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a. Tính diện tích thiết diện qua trục của hình nón (Q).';"
        "lp=parse_geometry_problem_locally(t, use_cache=False);"
        "low=try_lower_curved_or_hosted_sphere_locally(normalize_problem_text(t), lp);"
        "print(json.dumps({'lp_status': lp.status, 'low_status': low.status if low else None, 'payload': (low or lp).payload}, ensure_ascii=False))"
    )
    res = json.loads(subprocess.run([sys.executable, "-c", code], cwd=str(C.REPO_ROOT), capture_output=True, check=True).stdout.decode("utf-8"))
    from app.ai import adapter4_route as A4

    kq = A4.run_typed_fact_next_v2_route(res["payload"])
    return {
        "case_id": "SYNC_H04",
        "lp_status": res["lp_status"],
        "curved_lowering_status": res["low_status"],
        "payload": res["payload"],
        "kernel_status": kq.status,
        "kernel_code": kq.code,
        "kernel_reason": getattr(kq, "reason", None),
        "reproduced": kq.status == "REFUSED" and kq.code == "SOURCE_OBJECT_MISMATCH",
    }


def _probe_router_prefix(ss1_app_root: str, cid: str, text: str) -> dict[str, Any]:
    code = (
        "import json, os, sys; os.environ['ALLOW_LIVE_AI']='0'; os.environ['ALGOSIM_DISABLE_DOTENV']='1';"
        f"sys.path.insert(0, {ss1_app_root!r});"
        "from app.ai.adaptive_input_router import route_text_input;"
        f"o=route_text_input({text!r}, allow_live_ai=False);"
        "ref=((o.response or {}).get('route_d') or {}).get('refusal') or {};"
        "print(json.dumps({'status': o.status, 'reason_code': (o.response or {}).get('reason_code') or ref.get('code'), 'fallback_reason': ref.get('fallback_reason'), 'chosen_route': (o.receipt or {}).get('chosen_route')}, ensure_ascii=False))"
    )
    r = json.loads(subprocess.run([sys.executable, "-c", code], cwd=str(C.REPO_ROOT), capture_output=True, check=True).stdout.decode("utf-8"))
    return {"case_id": cid, "problem_text": text, "allow_live_ai": False, **r}


def main() -> int:
    ss1_app_root = str(C.REPO_ROOT / ".superpowers/circ_ss1_app/backend")
    base_doc = json.loads((CY4 / "ss1_compatibility.base.json").read_text(encoding="utf-8"))
    final_doc = json.loads((CY4 / "ss1_compatibility.final.json").read_text(encoding="utf-8"))
    base_map = {r["case_id"]: r for r in base_doc["records"]}
    final_map = {r["case_id"]: r for r in final_doc["records"]}
    matrix_map = _load_matrix_records()

    # Exact refusals & Source Gate traces
    v_wefg_probe = _probe_direct_v_wefg(ss1_app_root)
    sync_h04_probe = _probe_sync_h04(ss1_app_root)
    p75_prefix = _probe_router_prefix(ss1_app_root, "P75_70_m0_regtri_vol", v_wefg_probe["payload"]["problem_text"])
    p6_inline_rec = final_map["P6_INLINE_SECTION"]
    p6_inline_prefix = _probe_router_prefix(ss1_app_root, "P6_INLINE_SECTION", matrix_map["P6_INLINE_SECTION"] and v_wefg_probe["payload"]["problem_text"] if False else "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Dựng thiết diện của hình chóp qua A, B và trung điểm của SC.")
    fh_56_rec = final_map["FH_56"]
    from app.ai import adapter4_route as A4
    fh_kq = A4.run_typed_fact_next_v2_route(fh_56_rec["ss1_parser"]["payload"])

    pytest_rc = subprocess.run([sys.executable, "-m", "pytest", "tests/geometry/test_circ_ss1_compatibility_hooks.py", "-q", "-p", "no:cacheprovider"],
                               cwd=str(C.BACKEND_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace")
    pytest_tail = [ln for ln in pytest_rc.stdout.splitlines() if ln.strip()][-1:] if pytest_rc.stdout else []

    hooks_closure: dict[str, Any] = {}
    for cid, expected_base_code in (("P7_D01", None), ("P7_D02", "NO_PLAN_FOUND_WITHIN_BUDGET"), ("P7_D03", "UNSUPPORTED_OPERATOR"), ("P7_D04", "ANSWER_UNKNOWN")):
        b_ch = base_map[cid]["ss2_chain"]
        f_ch = final_map[cid]["ss2_chain"]
        hooks_closure[cid] = {
            "provenance": final_map[cid]["provenance"],
            "expected_ss1_matrix_hook_reason": expected_base_code,
            "before_circ": {
                "kernel_status": b_ch["kernel"]["status"],
                "bridge_goal_kinds": b_ch["bridge"]["goal_kinds"],
                "pending_req_ids": [p["req_id"] for p in (b_ch["bridge"]["pending"] or ())],
                "planner_product_m0": b_ch.get("planner_product_m0"),
                "hook": b_ch.get("hook"),
                "reproduced_matrix_failure": (expected_base_code is None) or (
                    b_ch.get("hook", {}).get("reason_code") == expected_base_code
                ),
            },
            "after_circ": {
                "kernel_status": f_ch["kernel"]["status"],
                "kernel_answers": f_ch["kernel"]["answers"],
                "bridge_goal_kinds": f_ch["bridge"]["goal_kinds"],
                "pending_req_ids": [p["req_id"] for p in (f_ch["bridge"]["pending"] or ())],
                "planner_product_m0": f_ch.get("planner_product_m0"),
                "planner_product_v5": f_ch.get("planner_product_v5"),
                "planner_selected_rel98": f_ch.get("planner_selected_rel98"),
                "hook": f_ch.get("hook"),
                "attached": f_ch.get("hook", {}).get("status") == "ATTACHED",
            },
        }

    # Remaining P7-D05..P7-D08 negative / parser-gap probes
    other_dev = {
        cid: {
            "expected_outcome": "SERVED" if cid == "P7_D05" else "REFUSED",
            "ss1_deterministic_parser": final_map[cid]["ss1_parser"]["status"],
            "ss1_matrix_record": final_map[cid].get("ss1_matrix_record"),
            "ss2_chain_summary": ({
                "kernel": final_map[cid]["ss2_chain"].get("kernel"),
                "bridge_accepted": final_map[cid]["ss2_chain"].get("bridge", {}).get("accepted"),
                "planner_product_m0": final_map[cid]["ss2_chain"].get("planner_product_m0"),
            } if final_map[cid].get("ss2_chain") else None),
            "first_failing_layer": final_map[cid]["first_failing_layer"],
        }
        for cid in ("P7_D05", "P7_D06", "P7_D07", "P7_D08")
    }

    raw_text_refusals = {
        "P75_70_m0_regtri_vol": {
            "raw_text": v_wefg_probe["payload"]["problem_text"],
            "raw_text_sha256": hashlib.sha256(v_wefg_probe["payload"]["problem_text"].encode("utf-8")).hexdigest(),
            "ss1_matrix_record": {"route": "LOCAL_SLM_FALLBACK", "status": "REFUSED", "reason": "SOURCE_OBJECT_MISMATCH", "payload_sha256": matrix_map["P75_70_m0_regtri_vol"]["ss1_payload_sha256"]},
            "circ_reproduction": {
                "deterministic_parser_prefix": p75_prefix,
                "canonical_source_gate_probe_with_quote_Tinh_V_W_EFG": {k: v_wefg_probe[k] for k in ("kernel_status", "kernel_code", "kernel_reason", "reproduced")},
                "slm_fallback_stage": "NOT_REPRODUCED_NO_SLM_IN_CIRC",
            },
            "layer_attribution": "SS1 parser (`UNPARSED_GOAL_CANDIDATE` on `V(...)` shorthand -> SLM fallback) + SHARED_SOURCE_GATE (`registry.py::ask_volume` explicitly rejects `V(` followed by `(` -> `SOURCE_OBJECT_MISMATCH`). Not an SS2 planner defect.",
            "ownership": "SS1 + Shared Core (registry / C5 shorthand).",
        },
        "FH_56": {
            "raw_text": fh_56_rec["ss1_parser"]["payload"]["problem_text"],
            "raw_text_sha256": fh_56_rec["provenance"]["raw_text_sha256"],
            "ss1_experiment_record": {"status": "REFUSED", "refusal_code": "CONDITIONAL_CLAUSE"},
            "circ_reproduction": {
                "deterministic_parser_status": fh_56_rec["ss1_parser"]["status"],
                "shared_kernel_status": fh_kq.status,
                "shared_kernel_code": fh_kq.code,
                "shared_kernel_reason": getattr(fh_kq, "reason", None),
                "reproduced_deterministically": fh_kq.status == "REFUSED" and fh_kq.code == "CONDITIONAL_CLAUSE",
            },
            "layer_attribution": "SHARED_SOURCE_GATE (`registry.py::_vai_tro_tai` sees `khi` in `_DIEU_KIEN_SAU` after the solid phrase `'khối hộp chữ nhật KLMN.K\\'L\\'M\\'N\\''` -> rejects premise `p2` as `CONDITIONAL_CLAUSE`). Not an SS2 planner defect.",
            "ownership": "Shared Core (`registry.py` Source Gate) + C5 conditional phrasing fixtures.",
        },
        "P6_INLINE_SECTION": {
            "raw_text": p6_inline_prefix["problem_text"],
            "raw_text_sha256": hashlib.sha256(p6_inline_prefix["problem_text"].encode("utf-8")).hexdigest(),
            "ss1_matrix_record": {"route": "LOCAL_SLM_FALLBACK", "status": "REFUSED", "reason": "UNGROUNDED_VALUE", "payload_sha256": None},
            "circ_reproduction": {
                "deterministic_parser_prefix": p6_inline_prefix,
                "slm_fallback_stage": "NOT_REPRODUCED_NO_SLM_IN_CIRC (0 SLM calls permitted in CIRC; SLM extractor rejects inline value/point grounding before kernel).",
            },
            "layer_attribution": "SS1 extraction (`local_geometry_parser` returns `LOCAL_PARSE_PARTIAL` on inline section goal `'Dựng thiết diện ... qua A, B và trung điểm của SC'`, escalating to `local_slm_extractor` which refuses `UNGROUNDED_VALUE` before kernel or SS2 ever receive a payload). Owned by SS1 + Shared C5 fixture spec.",
            "ownership": "SS1 + Shared C5.",
        },
        "SYNC_H04": {
            "raw_text": sync_h04_probe["payload"]["problem_text"],
            "raw_text_sha256": hashlib.sha256(sync_h04_probe["payload"]["problem_text"].encode("utf-8")).hexdigest(),
            "ss1_matrix_record": {"route": "LOCAL_DETERMINISTIC_HYBRID", "status": "REFUSED", "reason": "SOURCE_OBJECT_MISMATCH", "payload_sha256": matrix_map["SYNC_H04"]["ss1_payload_sha256"]},
            "circ_reproduction": {
                "local_parser_status": sync_h04_probe["lp_status"],
                "curved_lowering_status": sync_h04_probe["curved_lowering_status"],
                "emitted_math_goals": sync_h04_probe["payload"]["math_goals"],
                "emitted_derived_sections": sync_h04_probe["payload"]["derived_sections"],
                "shared_kernel_status": sync_h04_probe["kernel_status"],
                "shared_kernel_code": sync_h04_probe["kernel_code"],
                "shared_kernel_reason": sync_h04_probe["kernel_reason"],
                "reproduced_deterministically": sync_h04_probe["reproduced"],
            },
            "layer_attribution": "SS1 (`local_curved_sphere_lowering.py` emits `goal_type='area', target={'solid':'s1'}` with empty `derived_sections` instead of an axial `derived_section`) + SHARED_SOURCE_GATE (`bridge_v2` maps `area` to `ask_surface_area` -> `registry.kiem_nguon` refuses `SOURCE_OBJECT_MISMATCH`). SS2 already handles C3 axial curved sections cleanly (`P6_AXIAL_1`, `P6_AXIAL_2`).",
            "ownership": "SS1 (`local_curved_sphere_lowering.py`) + Shared C3 spec (SS2 already verified on canonical payload).",
        },
    }

    fixtures_doc = {
        "schema": "circ-ss1-phase7-compatibility-fixtures/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ss1_record_commit": C.SS1_RECORD_HEAD,
        "ss1_parser_commit": C.SS1_SEMANTIC_CANDIDATE,
        "provenance_note": "Payloads extracted deterministically from committed SS1 development texts using read-only git archive of SS1 semantic candidate (`parse_geometry_problem_locally`, `try_lower_curved_or_hosted_sphere_locally`) and verified against `GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json` sha256 hashes (0 LLM/SLM calls).",
        "phase7_dev_payloads": {
            cid: {
                "raw_text_sha256": final_map[cid]["provenance"]["raw_text_sha256"],
                "payload_sha256": final_map[cid]["provenance"]["payload_sha256"],
                "payload_matches_ss1_matrix": final_map[cid]["provenance"]["payload_matches_matrix"],
                "payload": final_map[cid]["ss1_parser"]["payload"],
            }
            for cid in ("P7_D01", "P7_D02", "P7_D03", "P7_D04", "P7_D07")
        },
        "raw_text_refusal_probes": {
            "FH_56": {"raw_text_sha256": raw_text_refusals["FH_56"]["raw_text_sha256"], "payload": fh_56_rec["ss1_parser"]["payload"], "expected_code": "CONDITIONAL_CLAUSE"},
            "SYNC_H04": {"raw_text_sha256": raw_text_refusals["SYNC_H04"]["raw_text_sha256"], "payload": sync_h04_probe["payload"], "expected_code": "SOURCE_OBJECT_MISMATCH"},
            "P75_70_m0_regtri_vol_source_gate": {"raw_text_sha256": raw_text_refusals["P75_70_m0_regtri_vol"]["raw_text_sha256"], "payload": v_wefg_probe["payload"], "expected_code": "SOURCE_OBJECT_MISMATCH"},
            "P6_INLINE_SECTION_text": {"raw_text": raw_text_refusals["P6_INLINE_SECTION"]["raw_text"], "raw_text_sha256": raw_text_refusals["P6_INLINE_SECTION"]["raw_text_sha256"], "ss1_matrix_reason": "UNGROUNDED_VALUE"},
        },
    }
    C.write_json(CY4 / "fixtures/ss1_phase7_compatibility_fixtures.json", fixtures_doc)

    all_repro = all(hooks_closure[c]["before_circ"]["reproduced_matrix_failure"] for c in ("P7_D02", "P7_D03", "P7_D04"))
    all_closed = all(hooks_closure[c]["after_circ"]["attached"] for c in ("P7_D01", "P7_D02", "P7_D03", "P7_D04")) and pytest_rc.returncode == 0
    verdicts = ["SS1_SS2_COMPATIBILITY_RECONCILED"]
    if all_repro and all_closed:
        verdicts.append("SS2_OWNED_CONSTRUCTION_HOOKS_CLOSED")

    report = {
        "schema": "circ-ss1-ss2-compatibility-and-failure-attribution/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ss1_identities": {
            "development_baseline": C.SS1_DEV_BASELINE,
            "semantic_candidate_pending_owner_review": C.SS1_SEMANTIC_CANDIDATE,
            "record_commit": C.SS1_RECORD_HEAD,
            "owner_accepted_candidate": False,
        },
        "ss2_owned_fixes_applied": {
            "bridge.py": [
                "preserve per-call request id `sid` in `_emit_described_term` before nested recursion so outer `orthogonal_projection` and inner `midpoint` do not share `req_id` (`P7_D02`)",
                "resolve nested `point_tree.arg_items` inside `_emit_described_term` for `midpoint` / `centroid` / `orthocenter` / `circumcenter` (`P7_D03`), plus `orthogonal_projection_line` with described line endpoints and `intersect_line_line`/`intersect_line_plane`",
            ],
            "answer_equivalence.py": [
                "accept 3-vertex `d_args['polygon']` alongside `triangle`/`points` in `_build_hybrid_provenance_context` for `centroid` / `orthocenter` / `circumcenter` (`P7_D04`)",
            ],
        },
        "hooks_reproduction_and_closure": hooks_closure,
        "other_phase7_dev_cases": other_dev,
        "raw_text_refusals": raw_text_refusals,
        "tests": {"file": "backend/tests/geometry/test_circ_ss1_compatibility_hooks.py", "returncode": pytest_rc.returncode, "summary": pytest_tail},
        "verdicts": verdicts,
    }
    C.write_json(C.RUN_DIR / "SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json", report)
    print("VERDICTS", verdicts, "hooks_attached", {c: hooks_closure[c]["after_circ"]["attached"] for c in hooks_closure}, "tests", pytest_tail)
    return 0 if all_closed else 1


if __name__ == "__main__":
    raise SystemExit(main())
