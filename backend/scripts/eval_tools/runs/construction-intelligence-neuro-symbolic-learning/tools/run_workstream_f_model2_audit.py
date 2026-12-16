# -*- coding: utf-8 -*-
"""Workstream F: Comprehensive Model 2 Architecture, Weights & Linear-Cancellation Audit."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402


def _inspect_artifact(rel_path: str) -> dict[str, Any]:
    p = CC.BACKEND_DIR / rel_path
    art = json.loads(p.read_text(encoding="utf-8"))
    arch = art["architecture"]
    w = art["weights"]
    fnames = list(art["feature_names"])
    hidden = int(arch["hidden"])
    res: dict[str, Any] = {
        "file_name": p.name,
        "file_sha256": CC.sha256_file(p),
        "weights_sha256": art.get("weights_sha256"),
        "model_id": art.get("model_id"),
        "feature_schema": art.get("feature_schema"),
        "feature_dim": len(fnames),
        "architecture": arch,
    }
    if hidden == 0:
        vec = list(w["w"])
        nz = [(fnames[i], round(float(vec[i]), 6)) for i in range(len(vec)) if abs(float(vec[i])) > 1e-12]
        zeros = [fnames[i] for i in range(len(vec)) if abs(float(vec[i])) <= 1e-12]
        res["param_count"] = len(vec) + 1
        res["nonzero_weight_count"] = len(nz)
        res["zero_weight_count"] = len(zeros)
        res["rel_predicate_state_zero_count"] = sum(1 for n in zeros if n.startswith("rel_predicate_state:"))
        res["top_abs_weights"] = sorted(nz, key=lambda kv: -abs(kv[1]))[:15]
    else:
        W1 = w["W1"]
        b1 = w["b1"]
        w2 = w["w2"]
        res["param_count"] = len(W1) * len(W1[0]) + len(b1) + len(w2) + 1 + (len(w.get("w_skip") or ()) if "w_skip" in w else 0)
        res["hidden_units"] = len(W1)
    return res


def main() -> None:
    dirs = CC.ensure_dirs()
    artifacts = [
        _inspect_artifact("app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"),
        _inspect_artifact("app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"),
        _inspect_artifact("app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"),
        _inspect_artifact("app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"),
        _inspect_artifact("app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"),
    ]

    # Empirical verification on Rel98 weights over state-only vs candidate features
    rel98_raw = json.loads((CC.BACKEND_DIR / CC.POL.UNIFIED_REL98_MODEL2_POLICY_PATH).read_text(encoding="utf-8"))
    fnames = list(rel98_raw["feature_names"])
    w_vec = list(rel98_raw["weights"]["w"])
    state_only_prefixes = (
        "state_depth",
        "state_aux_count",
        "state_pending_count",
        "unmet_goals",
        "total_goals",
        "h_norm",
        "n_candidates",
        "rel_predicate_state:",
        "g4_state_",
        "g5_state_",
        "v5_stage_",
        "v5_rem_",
        "v5_multi_plan_requested",
    )
    state_invariant_zeros = [
        (i, fnames[i], float(w_vec[i]))
        for i in range(len(fnames))
        if fnames[i].startswith(state_only_prefixes) or abs(float(w_vec[i])) <= 1e-12
    ]
    exact_zero_names = [fnames[i] for i, val in enumerate(w_vec) if abs(float(val)) <= 1e-12]
    nz_state_only = [(fnames[i], round(float(w_vec[i]), 6)) for i in range(len(fnames)) if fnames[i].startswith(state_only_prefixes) and abs(float(w_vec[i])) > 1e-12]

    # Load Rel98 provenance receipt if present
    srfra_prov_p = CC._FIXTURES_RUNS_DIR / "scientific-research-freeze-reproducibility-audit" / "REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json"
    srfra_prov = json.loads(srfra_prov_p.read_text(encoding="utf-8")) if srfra_prov_p.is_file() else {}

    report = {
        "schema_version": "cinsl-model2-architecture-audit/1",
        "campaign_id": CC.RUN_ID,
        "shipped_artifacts_inventory": artifacts,
        "rel98_critical_audit": {
            "feature_schema": rel98_raw["feature_schema"],
            "dim": len(fnames),
            "architecture": rel98_raw["architecture"],
            "total_nonzero_weights": len(fnames) - len(exact_zero_names),
            "total_zero_weights": len(exact_zero_names),
            "exact_zero_feature_names": exact_zero_names,
            "nonzero_state_only_weights": nz_state_only,
            "algebraic_cancellation_proof": (
                "For any linear scorer s(x_state, x_cand) = b + w_s^T x_state + w_c^T x_cand, every pairwise ranking difference "
                "within decision state s satisfies s(s, c_i) - s(s, c_j) = (b + w_s^T x_state + w_c^T x_i) - (b + w_s^T x_state + w_c^T x_j) "
                "= w_c^T (x_i - x_j). Thus gradient dL/dw_s === 0 identically across all intra-state pairs; under zero-init + L2/ranking "
                "regularization, all pure state weights including all 18 `rel_predicate_state:*` dimensions remain strictly 0.0 and "
                "cannot express state-conditioned operator-selection gates (e.g., depth/stage/predicate interactions)."
            ),
            "amocl_repro_provenance_summary": {
                k: srfra_prov.get(k)
                for k in ("parity_verified", "dataset_groups", "dataset_pairs", "selected_model")
                if k in srfra_prov
            },
        },
        "v5_shipped_audit": {
            "feature_schema": "construction-policy-features/1",
            "dim": 86,
            "architecture": {"hidden": 16, "activation": "tanh"},
            "param_count": 1409,
            "limitations": [
                "Depends explicitly on fixed `op=...` (33) and `goal=...` (29) vocabulary one-hot slots, blocking schema-free transfer to unseen operators/goals.",
                "Lacks Group G6 (prerequisite DAG lookahead), Group G5 (goal gap/shared prereq), Group G7 (Stage-B novelty/budget awareness), and relational degree/depth comparisons.",
                "Uses pure 1-layer tanh MLP without a linear residual skip path or calibrated multi-positive ranking loss.",
            ],
        },
        "hypotheses_for_cinsl_neural_candidate": {
            "H1_expressivity_via_state_cand_interaction": "Adding a bounded tanh hidden layer (ResMLP16-Rel98: 98 -> 16 tanh + linear skip = 1,707 params) breaks the intra-state linear cancellation wall so state predicates, depth, unmet goals, and Stage-B context can modulate candidate preference.",
            "H2_multipositive_non_penalization": "Training only on strict verified-vs-nonpreferred / suboptimal pairs while explicitly masking ties between distinct verified optimal or distinct-method positive plans avoids penalizing valid alternative mathematical strategies.",
            "H3_linear_residual_safety": "Combining a direct regularized linear skip pathway (`w_skip^T x`) with a residual nonlinear branch stabilizes convergence on small exact geometry datasets and guarantees pure-stdlib inference matches PyTorch float64 within <= 1e-11.",
            "H4_neuro_symbolic_completeness": "Because Model 2 only adjusts frontier ordering inside DynamicConstructionPlanner and M0 stall/exhaustion fallback + L0-L4 verifier guard every plan, accuracy and mathematical soundness remain strictly invariant or improved.",
        },
    }
    out_p = dirs["artifacts"] / "MODEL2_ARCHITECTURE_AND_RESEARCH_AUDIT.json"
    CC.write_json_clean(out_p, report)
    print(json.dumps({
        "wrote": str(out_p),
        "artifacts_audited": len(artifacts),
        "rel98_nonzero": report["rel98_critical_audit"]["total_nonzero_weights"],
        "rel98_zero": report["rel98_critical_audit"]["total_zero_weights"],
    }, indent=2))


if __name__ == "__main__":
    main()
