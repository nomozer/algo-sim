# -*- coding: utf-8 -*-
"""Deterministic domain-designed handcrafted ranking baselines (`B2a` pure, `B2b` dev-tuned) for RQ2.

Operates over the exact same pre-execution, label-invariant 98D `construction-policy-features/5`
representation (`V5_RELATIONAL_FEATURE_NAMES`) available to learned policies (`Rel98`, `ResMLP16`),
returning a validated `ConstructionPolicy` and `PolicyGuide` with identical search controller
settings and zero oracle, answer, or external-test information.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

from app.simulation.construction.policy import (
    POLICY_ARTIFACT_SCHEMA,
    POLICY_FEATURE_SCHEMA_V5,
    V5_RELATIONAL_FEATURE_NAMES,
    ConstructionPolicy,
    PolicyGuide,
    operator_contract_hash_v2,
    validate_policy_artifact,
    weights_payload_sha256,
)

# Fixed domain-prior weights designed purely from symbolic planning semantics (before Stage B evaluation).
PURE_HANDCRAFTED_WEIGHTS_98D: dict[str, float] = {
    # Group 1 — Prerequisite & Frontier Progress
    "g6_prereq_direct_goal_unlock": 2.0,
    "v3_cand_enables_unmet_goal_prereq": 1.8,
    "g6_prereq_and_frontier_completion": 1.5,
    "g6_prereq_pending_chain_unblock": 1.5,
    "g3_top_pending_exact_match": 1.0,
    "g6_prereq_shared_subgoal_cover": 0.8,
    "v3_cand_multi_goal_bridge": 0.8,
    "g6_prereq_acyclicity_and_novelty": 0.5,
    # Group 2 — Goal Operand & Geometric Alignment
    "g1_all_inputs_goal_operand": 1.2,
    "g1_cand_rel_overlaps_unmet_goal": 1.0,
    "inputs_goal_operand_frac": 0.8,
    "v3_seg_gram_right_angle_subtended_frac": 0.6,
    "g1_inputs_on_target_plane_frac": 0.5,
    "g1_inputs_on_target_line_frac": 0.5,
    "g1_apex_base_bridge_binding": 0.5,
    # Group 3 — Structural Reuse, Parsimony & Anti-Redundancy
    "v3_reuses_verified_perp_or_parallel": 1.0,
    "g2_bound_inputs_rel_degree": 0.8,
    "g2_bound_inputs_perp_degree": 0.6,
    "g2_novel_rel_for_inputs": 0.6,
    "g3_canonical_input_tuple_unseen": 0.5,
    "inputs_from_last_step": 0.4,
    "v3_cand_redundant_with_state": -2.0,
    "op_uses_in_lineage": -0.8,
    "g4_op_estimated_cost_norm": -0.8,
    "g4_aux_budget_impact": -0.4,
    # Group 4 — Stage-B Multi-Method Novelty
    "v5_cand_novel_op_vs_accepted": 1.4,
    "v5_cand_novel_method_family_proxy": 1.2,
    "v5_cand_op_seen_in_accepted": -1.0,
    "v5_cand_op_freq_in_accepted": -0.8,
}

HANDCRAFTED_FEATURE_GROUPS: dict[str, tuple[str, ...]] = {
    "prereq": (
        "g6_prereq_direct_goal_unlock",
        "v3_cand_enables_unmet_goal_prereq",
        "g6_prereq_and_frontier_completion",
        "g6_prereq_pending_chain_unblock",
        "g3_top_pending_exact_match",
        "g6_prereq_shared_subgoal_cover",
        "v3_cand_multi_goal_bridge",
        "g6_prereq_acyclicity_and_novelty",
    ),
    "goal_align": (
        "g1_all_inputs_goal_operand",
        "g1_cand_rel_overlaps_unmet_goal",
        "inputs_goal_operand_frac",
        "v3_seg_gram_right_angle_subtended_frac",
        "g1_inputs_on_target_plane_frac",
        "g1_inputs_on_target_line_frac",
        "g1_apex_base_bridge_binding",
    ),
    "reuse_cost": (
        "v3_reuses_verified_perp_or_parallel",
        "g2_bound_inputs_rel_degree",
        "g2_bound_inputs_perp_degree",
        "g2_novel_rel_for_inputs",
        "g3_canonical_input_tuple_unseen",
        "inputs_from_last_step",
        "v3_cand_redundant_with_state",
        "op_uses_in_lineage",
        "g4_op_estimated_cost_norm",
        "g4_aux_budget_impact",
    ),
    "stage_b": (
        "v5_cand_novel_op_vs_accepted",
        "v5_cand_novel_method_family_proxy",
        "v5_cand_op_seen_in_accepted",
        "v5_cand_op_freq_in_accepted",
    ),
}


def build_handcrafted_policy_artifact(
    *,
    group_scales: Mapping[str, float] | None = None,
    model_id: str = "axo-handcrafted-pure-98d",
    model_version: str = "b2a_pure_1",
) -> dict[str, Any]:
    """Construct a validated linear `construction-policy-artifact/1` over `V5_RELATIONAL_FEATURE_NAMES`."""
    scales = dict(group_scales or {})
    feat_to_group: dict[str, str] = {}
    for grp, names in HANDCRAFTED_FEATURE_GROUPS.items():
        for fname in names:
            feat_to_group[fname] = grp

    fnames = list(V5_RELATIONAL_FEATURE_NAMES)
    dim = len(fnames)
    weights_vec: list[float] = []
    for fname in fnames:
        base_w = float(PURE_HANDCRAFTED_WEIGHTS_98D.get(fname, 0.0))
        grp = feat_to_group.get(fname)
        mult = float(scales.get(grp, 1.0)) if grp is not None else 1.0
        weights_vec.append(round(base_w * mult, 8))

    art: dict[str, Any] = {
        "schema_version": POLICY_ARTIFACT_SCHEMA,
        "model_id": model_id,
        "model_version": model_version,
        "feature_schema": POLICY_FEATURE_SCHEMA_V5,
        "feature_names": fnames,
        "operator_contract": operator_contract_hash_v2(),
        "architecture": {"type": "linear", "hidden": 0},
        "normalization": {
            "mean": [0.0] * dim,
            "std": [1.0] * dim,
        },
        "weights": {
            "b": 0.0,
            "w": weights_vec,
        },
    }
    art["weights_sha256"] = weights_payload_sha256(art)
    validate_policy_artifact(art)
    return art


def build_handcrafted_policy(
    *,
    group_scales: Mapping[str, float] | None = None,
    model_id: str = "axo-handcrafted-pure-98d",
    model_version: str = "b2a_pure_1",
) -> ConstructionPolicy:
    """Instantiate a validated `ConstructionPolicy` from handcrafted domain priors."""
    art = build_handcrafted_policy_artifact(
        group_scales=group_scales,
        model_id=model_id,
        model_version=model_version,
    )
    raw = json.dumps(art, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return ConstructionPolicy(artifact=art, file_sha256=hashlib.sha256(raw).hexdigest())


def make_research_policy_guide(
    policy: ConstructionPolicy,
    *,
    fast_linear_scoring: bool = True,
    timeout_mode: str = "work_units",
    max_call_work_units: int = 4096,
) -> PolicyGuide:
    """Create a `PolicyGuide` matching `unified_rel98_consolidated` search controller parity."""
    return PolicyGuide(
        policy=policy,
        beta=0.75,
        first_plan_only=False,
        goal_scoped_first_plan_only=True,
        rekey_frontier_on_stop=True,
        post_first_plan_max_calls=None,
        stall_expansions=36,
        warmup_m0_expansions=0,
        share_operator_results=True,
        fast_linear_scoring=fast_linear_scoring,
        skip_single_candidate=True,
        local_offset_only=True,
        calibrated_adaptive_gate=True,
        min_candidates=2,
        m0_ambiguity_margin=1.5,
        enforce_trained_domain_guard=False,
        mixed_domain_mode="selective_normalized",
        timeout_mode=timeout_mode,
        max_call_work_units=max_call_work_units,
    )
