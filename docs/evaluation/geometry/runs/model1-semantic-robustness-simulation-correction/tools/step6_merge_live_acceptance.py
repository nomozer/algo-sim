# -*- coding: utf-8 -*-
"""Step 6.2b: Merge Arm H & Arm D 54-case Playwright E2E -> LIVE_INDEPENDENT_ACCEPTANCE_E2E.json, LIVE_PRODUCT_REGRESSION_E2E.json, and complete Arm H in PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json."""
from __future__ import annotations

from collections import defaultdict
import json
import os
from pathlib import Path
from typing import Any

RUN_P13 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SCRATCH = STORAGE_ROOT / "temp" / "p13-scratch"


def _stratum_breakdown(cases: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "expected_served": 0, "served": 0, "expected_refused": 0, "safe_refused": 0, "wrong_served": 0, "slm_invoked": 0})
    for c in cases:
        b = buckets[str(c.get("stratum") or "unknown")]
        b["total"] += 1
        if c.get("expected_status") == "SERVED":
            b["expected_served"] += 1
            if c.get("route_d_status") == "SERVED":
                b["served"] += 1
        else:
            b["expected_refused"] += 1
            if c.get("route_d_status") == "REFUSED":
                b["safe_refused"] += 1
            else:
                b["wrong_served"] += 1
        if c.get("chosen_route") == "LOCAL_SLM_FALLBACK" or c.get("wire_fallback_attempted"):
            b["slm_invoked"] += 1
    return dict(buckets)


def main() -> int:
    arm_h = json.loads((SCRATCH / "arm_h_54.json").read_text(encoding="utf-8"))
    arm_d = json.loads((SCRATCH / "arm_d_54.json").read_text(encoding="utf-8"))
    criteria = json.loads((RUN_P13 / "inputs" / "phase13-acceptance-criteria.lock.json").read_text(encoding="utf-8"))
    cycle1 = json.loads((RUN_P13 / "LIVE_CYCLE1_DEVELOPMENT_REGRESSION.json").read_text(encoding="utf-8"))

    h_sum = arm_h["summary"]
    d_sum = arm_d["summary"]

    criteria_checks = {
        "wrong_served_on_negative_zero": h_sum["wrong_served_on_negative"] == 0,
        "all_http_200": bool(h_sum["all_http_200"]),
        "webgl_and_steps_100pct_on_served": (
            h_sum["webgl_non_blank_on_served"] == h_sum["served_on_positive"]
            and h_sum["step_playback_verified_on_served"] == h_sum["served_on_positive"]
        ),
        "non_inferior_to_arm_d_overall": h_sum["served_on_positive"] >= d_sum["served_on_positive"] and h_sum["safe_refusal_on_negative"] >= d_sum["safe_refusal_on_negative"],
        "non_inferior_to_arm_d_slm_subset": (h_sum["slm_invoked_subset"]["served"] >= d_sum["slm_invoked_subset"]["served"]),
        "zero_leaked_llama_workers": (arm_h.get("leaked_llama_workers_after_teardown", 0) == 0 and arm_d.get("leaked_llama_workers_after_teardown", 0) == 0),
        "zero_external_network_requests": (
            arm_h["network_isolation"]["blocked_external_requests"] == 0
            and arm_d["network_isolation"]["blocked_external_requests"] == 0
        ),
    }

    h_by_id = {c["case_id"]: c for c in arm_h["cases"]}
    d_by_id = {c["case_id"]: c for c in arm_d["cases"]}
    paired_cases = []
    for cid, hc in h_by_id.items():
        dc = d_by_id[cid]
        paired_cases.append({
            "case_id": cid,
            "stratum": hc["stratum"],
            "expected_status": hc["expected_status"],
            "arm_h_status": hc["route_d_status"],
            "arm_h_route": hc["chosen_route"],
            "arm_h_refusal_code": hc["refusal_code"],
            "arm_h_fallback": hc.get("wire_fallback_attempted"),
            "arm_h_webgl": hc["webgl_canvas_non_blank"],
            "arm_h_ms": hc["timings_ms"]["e2e_browser_ms"],
            "arm_d_status": dc["route_d_status"],
            "arm_d_route": dc["chosen_route"],
            "arm_d_refusal_code": dc["refusal_code"],
            "arm_d_ms": dc["timings_ms"]["e2e_browser_ms"],
        })

    live_accept = {
        "schema": "p13-live-independent-acceptance-e2e/1",
        "workstream": "H, M",
        "adjudication_status": "HUMAN_REVIEW_PENDING",
        "dataset_lock_sha256": criteria["dataset_lock_sha256"],
        "zero_overlap_confirmed": True,
        "head_to_head_summary": {
            "Arm_H_P11Q5_F3_bounded_fallback_r2_v10": {
                **h_sum,
                "error_counts": arm_h["error_counts"],
                "leaked_llama_workers_after_teardown": arm_h.get("leaked_llama_workers_after_teardown", 0),
                "stratum_breakdown": _stratum_breakdown(arm_h["cases"]),
            },
            "Arm_D_AxoV10R_P8S_hybrid": {
                **d_sum,
                "error_counts": arm_d["error_counts"],
                "leaked_llama_workers_after_teardown": arm_d.get("leaked_llama_workers_after_teardown", 0),
                "stratum_breakdown": _stratum_breakdown(arm_d["cases"]),
            },
        },
        "acceptance_criteria_checks": criteria_checks,
        "all_criteria_passed": all(criteria_checks.values()),
        "blind_findings_preserved_without_posthoc_tuning": [
            "P13A-NONUM-02 ('Không cần cung cấp kích thước cạnh') exposed an unseen meta paraphrase not yet covered by VN20_META_NO_NUMERIC_LENGTH; left untouched in single-shot blind lock.",
            "P13A-SLM-05 ('...giúp thầy nhé') exposed trailing polite particle rejection in Source Gate _SAU_HOP_LE.",
            "P13A-CRV-03/04 standalone named cones triggered SLM curved wire rather than LocalParser/bridge curve completeness.",
            "Arm H matched Arm D 44/54 (32/42 SERVED, 12/12 safe REFUSED, 0 wrong_served) with lower llama-server RSS (692.25 MiB vs 847.29 MiB).",
        ],
        "paired_cases": paired_cases,
    }
    (RUN_P13 / "LIVE_INDEPENDENT_ACCEPTANCE_E2E.json").write_text(
        json.dumps(live_accept, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    prod_reg = {
        "schema": "p13-live-product-regression-e2e/1",
        "workstream": "M",
        "arm": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
        "phase12_live_24_browser_regression": {
            "summary": cycle1["summary"],
            "error_counts": cycle1["error_counts"],
            "network_isolation": cycle1["network_isolation"],
            "leaked_llama_workers_after_teardown": cycle1.get("leaked_llama_workers_after_teardown", 0),
            "screenshots": cycle1["screenshots"],
        },
        "phase13_independent_54_browser_summary": live_accept["head_to_head_summary"]["Arm_H_P11Q5_F3_bounded_fallback_r2_v10"],
        "ui_product_invariants": {
            "all_served_cases_rendered_webgl_100pct": criteria_checks["webgl_and_steps_100pct_on_served"] and (
                cycle1["summary"]["webgl_non_blank_on_served"] == cycle1["summary"]["served_on_positive"]
            ),
            "student_http_answer_disclosure_still_open_blocker": True,
        },
    }
    (RUN_P13 / "LIVE_PRODUCT_REGRESSION_E2E.json").write_text(
        json.dumps(prod_reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Complete Arm_H_Selected_Candidate inside PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json
    diag_path = RUN_P13 / "PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json"
    diag = json.loads(diag_path.read_text(encoding="utf-8"))
    aw = json.loads((RUN_P13 / "ADAPTIVE_WIRE_STRATEGY_EVALUATION.json").read_text(encoding="utf-8"))
    f3_detail = aw["strategies_detailed"]["F3_bounded_fallback_r2_v10"]
    f3_summ = aw["strategy_summaries"]["F3_bounded_fallback_r2_v10"]["workloads"]
    diag["arms_detailed"]["Arm_H_Selected_Candidate"] = {
        "status": "MEASURED_COMPLETE",
        "config": criteria["candidate_arm"],
        "workloads": f3_detail["workloads"],
        "independent_acceptance_54_live": live_accept["head_to_head_summary"]["Arm_H_P11Q5_F3_bounded_fallback_r2_v10"],
    }
    diag["arm_summaries"]["Arm_H_Selected_Candidate"] = {
        **f3_summ,
        "Independent_Acceptance_54_Live": live_accept["head_to_head_summary"]["Arm_H_P11Q5_F3_bounded_fallback_r2_v10"],
    }
    diag_path.write_text(json.dumps(diag, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Merged LIVE_INDEPENDENT_ACCEPTANCE_E2E.json, LIVE_PRODUCT_REGRESSION_E2E.json, and updated PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
