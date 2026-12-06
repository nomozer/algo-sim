# -*- coding: utf-8 -*-
"""Step 4 (Workstream G): Targeted Learning Decision based strictly on Cycle 1 residuals."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RUN_P13 = Path(__file__).resolve().parents[1]


def main() -> int:
    ns = json.loads((RUN_P13 / "NEURO_SYMBOLIC_ARCHITECTURE_AUDIT.json").read_text(encoding="utf-8"))
    aw = json.loads((RUN_P13 / "ADAPTIVE_WIRE_STRATEGY_EVALUATION.json").read_text(encoding="utf-8"))
    lv = json.loads((RUN_P13 / "LIVE_CYCLE1_DEVELOPMENT_REGRESSION.json").read_text(encoding="utf-8"))

    print(
        "LIVE errors:",
        lv["error_counts"],
        "blocked:",
        lv["network_isolation"]["blocked_external_requests"],
        "leaked:",
        lv.get("leaked_llama_workers_after_teardown"),
    )

    f3_agg = aw["strategy_summaries"]["F3_bounded_fallback_r2_v10"]["aggregate"]
    f4_agg = aw["strategy_summaries"]["F4_AxoV10R_P8S_paired"]["aggregate"]

    dec: dict[str, Any] = {
        "schema": "p13-targeted-learning-decision/1",
        "workstream": "G",
        "decision": "SKIP_SFT_NEURO_SYMBOLIC_CYCLE1_SUFFICIENT",
        "training_triggered": False,
        "sft_runs_executed": 0,
        "selected_candidate_arm": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
        "base_checkpoint": {
            "model_key": "p11-r2-mixed-q5_k_m",
            "artifact_path": "<AXO_SLM>/experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf",
            "note": "Preserved unmodified; zero new LoRA SFT checkpoints trained.",
        },
        "cycle1_evidence_summary": {
            "ip3_41_isolated_r2_baseline_norm_true": ns["ip3_41_isolated_r2_ablation"]["baseline_static_r2_norm_true"]["kernel_served_count"],
            "ip3_41_isolated_r2_cycle1_norm_true": ns["ip3_41_isolated_r2_ablation"]["cycle1_dynamic_r2_norm_true"]["kernel_served_count"],
            "delta_ip3_41_isolated_r2": ns["ip3_41_isolated_r2_ablation"]["delta_norm_true_served"],
            "d4_p12l_slm_01_all_conditions_stable": all(
                c["verdict_stable"] for c in ns["p12l_slm_01_post_fix_reproducibility"]["conditions"]
            ),
            "hybrid_5_workload_f3_aggregate": f3_agg,
            "hybrid_5_workload_f4_baseline_aggregate": f4_agg,
            "pert_abc_f3": aw["strategy_summaries"]["F3_bounded_fallback_r2_v10"]["workloads"]["PERT-ABC"],
            "live_cycle1_browser_summary": lv["summary"],
            "live_cycle1_error_counts": lv["error_counts"],
            "live_cycle1_leaked_llama_workers": lv.get("leaked_llama_workers_after_teardown"),
        },
        "residual_root_cause_audit": {
            "phase12_live_24_remaining_7": [
                {
                    "case_id": "P12L-CON-04",
                    "observed_code": "PLANE_NOT_UNIQUE",
                    "owner": "MATHEMATICALLY_IMPOSSIBLE",
                    "sft_fixable": False,
                    "reason": "Exact vector proof SD.PQ = 8a^2 != 0; plane orthogonal to PQ through S and D does not exist.",
                },
                {
                    "case_id": "P12L-REC-02",
                    "observed_code": "PREVIEW_RESULT_INVALID",
                    "owner": "SS2_INTEGRATED_ADAPTER4",
                    "sft_fixable": False,
                    "reason": "Local parser and planner pass; blocked in adapter4 by BLK-P12-ADAPTER4-PRIME-SECTION-LABEL.",
                },
                {
                    "case_id": "P12L-SLM-07",
                    "observed_code": "BRIDGE_UNSUPPORTED_CURVED",
                    "owner": "SS2_BRIDGE_CONTRACT_C1",
                    "sft_fixable": False,
                    "reason": "Unnamed standalone cylinder gated by CONTRACT_C1_UNNAMED_CURVED_SOLIDS.",
                },
                {
                    "case_id": "P12L-SLM-10",
                    "observed_code": "QUESTION_LOCAL_GIVEN_UNVERIFIED",
                    "owner": "SS2_REGISTRY",
                    "sft_fixable": False,
                    "reason": "SS1 emits oblique prism (right=False); blocked by BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH.",
                },
                {
                    "case_id": "P12L-SLM-06",
                    "observed_code": "AMBIGUOUS_REFERENCE",
                    "owner": "SOURCE_INVALID_YESNO_QUESTION",
                    "sft_fixable": False,
                    "reason": "Sentence 1 asks an ungrounded yes/no question before metric calculation; conservative fail-closed.",
                },
                {
                    "case_id": "P12L-SLM-05",
                    "observed_code": "BRIDGE_UNSUPPORTED_MEASUREMENT",
                    "owner": "SS1_SLM_RAW_SECTION_AREA",
                    "sft_fixable": True,
                    "reason": "Under raw escalation, section area target q2 lacked sec1 ref binding.",
                },
                {
                    "case_id": "P12L-CON-01",
                    "observed_code": "SOURCE_OBJECT_MISMATCH",
                    "owner": "SS1_SLM_CONSTRAINED_POINTS",
                    "sft_fixable": True,
                    "reason": "Constraint picked EFGH instead of E,F,M on raw escalation.",
                },
            ],
            "primitives_12_remaining_2": [
                {
                    "case_id": "P13D-COMP-02_unseen_entity_multi_goal",
                    "observed_code": "UNGROUNDED_VALUE",
                    "owner": "SS1_SLM_MULTI_GOAL_SKEW",
                    "sft_fixable": True,
                    "reason": "Skew-line distance plus line-plane angle multi-goal on raw SLM output lacked operand alignment.",
                },
                {
                    "case_id": "P13D-COMP-04_no_numeric_prism_section",
                    "observed_code": "AMBIGUOUS_FACT",
                    "owner": "SOURCE_TYPO_OR_CLAUSE_SYNTAX",
                    "sft_fixable": False,
                    "reason": "Input prompt contains literal clause fragment artifact 'và Gọi I'; conservative AMBIGUOUS_FACT refusal.",
                },
            ],
        },
        "rationale": (
            "Cycle 1 neuro-symbolic fixes increased IP3-41 isolated r2 from 8/41 to 28/41 (+20), eliminated warm KV-cache "
            "nondeterminism on P12L-SLM-01, pushed PERT-ABC to 15/18 SERVED and 18/18 expected_match (5/5 SLM-served), "
            "doubled SLM-served count over AxoV10-R + P8-S (8/43 vs 4/43) with zero wrong_served, and achieved 17/24 "
            "expected match (13/20 SERVED, 4/4 REFUSED, 13/13 WebGL/steps) in real browser E2E. Five of seven remaining "
            "Live-24 cases are external SS2/contract/impossibility blockers; training new LoRA weights to chase 2-3 hard "
            "residuals risks overfitting and catastrophic forgetting on V10/r2."
        ),
    }

    (RUN_P13 / "TARGETED_LEARNING_DECISION.json").write_text(
        json.dumps(dec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("Wrote TARGETED_LEARNING_DECISION.json OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
