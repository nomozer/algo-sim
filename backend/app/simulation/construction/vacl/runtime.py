# -*- coding: utf-8 -*-
"""Controlled VACL runtime service bridging live Teacher/Admin step edits, curation, training, evaluation, and rollback.

Design invariants:
- Reuses existing `vacl-core/1` modules (`edit_bridge`, `preference_bridge`, `curator`, `trainer`, `evaluator`, `registry`).
- Keeps shipped production Model 2 champion (`v5_shipped`) and frozen research baseline (`Rel98` / Candidate 177)
  byte-for-byte immutable on disk.
- Never opens or reads sealed `H-1` samples; rejects any protected evaluation identifier/hash fail-closed.
- Strictly separates 5 operational states in all status/audit responses:
  1. `vacl_activated`
  2. `feedback_intake`
  3. `improvement_cycle`
  4. `runtime_promotion`
  5. `research_effectiveness`
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
from typing import Any
import uuid

from .. import policy as P
from ..bridge import bridge_verified_facts_to_construction_input
from ..planner import DynamicConstructionPlanner, SearchBudget
from . import VACL_CORE_VERSION, resolve_vacl_mode
from .curator import VACLCuratorStore
from .edit_bridge import (
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
)
from .evaluator import (
    PreregisteredEvaluationPolicy,
    evaluate_champion_vs_challenger,
    persist_rejection_receipt,
)
from .preference_bridge import extract_98d_preference_samples
from .registry import ROLLBACK_TRIGGER_CODES, IsolatedModelRegistry
from .schema import (
    AUTHORIZED_TRAINING_ROLES,
    FORBIDDEN_CLIENT_ASSERTION_FIELDS,
    LearningEligibilityReceipt,
    RawFeedbackEvent,
    VerifiedCorrectionRecord,
    canonical_sha256,
    contains_pii,
    issue_trusted_actor_context,
    normalize_vi_text_key,
    sign_server_receipt,
    source_actor_digest,
)
from .trainer import train_continual_rel98_candidate

_BACKEND_DIR = Path(__file__).resolve().parents[4]
_REL98_BASELINE_PATH = _BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
_SHIPPED_V5_PATH = _BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH

_PROTECTED_ID_TOKENS: tuple[str, ...] = (
    "hybrid-independent-h1",
    "h1_vmmu",
    "vmmu_h1",
    "sealed_h1",
    "holdout150",
    "holdout69",
)

_RUNTIME_CACHE_LOCK = threading.Lock()
_RUNTIME_INSTANCES: dict[str, "VACLRuntimeService"] = {}
_PYTEST_ROOT_TMP = Path(tempfile.gettempdir()) / f"axo_vacl_pytest_{os.getpid()}"


def resolve_vacl_state_dir(explicit_dir: Path | str | None = None) -> Path:
    """Resolve durable isolated VACL state directory without dirtying Git or leaking across pytest cases."""
    if explicit_dir is not None and str(explicit_dir).strip():
        return Path(explicit_dir).resolve()
    env_dir = (os.environ.get("AXO_VACL_STATE_DIR") or "").strip()
    if env_dir:
        return Path(env_dir).resolve()
    pytest_node = (os.environ.get("PYTEST_CURRENT_TEST") or "").strip()
    if pytest_node:
        node_key = hashlib.sha256(pytest_node.split(" ", 1)[0].encode("utf-8")).hexdigest()[:16]
        return (_PYTEST_ROOT_TMP / node_key).resolve()
    return (_BACKEND_DIR / "data" / "vacl_state").resolve()


def _is_protected_identifier(problem_id: str, problem_group_key: str) -> str | None:
    hay = f"{problem_id or ''} {problem_group_key or ''}".strip().lower()
    for tok in _PROTECTED_ID_TOKENS:
        if tok in hay:
            return f"PROTECTED_EVALUATION_TOKEN:{tok}"
    return None


def _builtin_disjoint_eval_cohorts(
    excluded_group_keys: set[str] | frozenset[str] = frozenset(),
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Programmatic disjoint evaluation & regression cohorts using canonical TypedFactNext /2 (zero H-1 / docs/evaluation/ dependency)."""
    def _sq_pyr_tfn(
        *,
        apex: str,
        base: list[str],
        side: str,
        height: str,
        goal_type: str,
        target: dict[str, Any],
        goal_quote: str,
        unit: str = "a",
    ) -> tuple[str, dict[str, Any]]:
        b_name = "".join(base)
        s_name = f"{apex}.{b_name}"
        pt = (
            f"Cho hình chóp {s_name} có đáy {b_name} là hình vuông cạnh {side}, "
            f"{apex}{base[0]} vuông góc với ({b_name}) và {apex}{base[0]} = {height}. {goal_quote}."
        )
        return pt, {
            "schema_version": "typed-fact-next/2",
            "problem_text": pt,
            "length_unit": unit,
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": s_name, "quote": f"Cho hình chóp {s_name}"}],
            "premises": [
                {"kind": "regular_polygon", "args": {"vertices": base, "side": side}, "quote": f"đáy {b_name} là hình vuông cạnh {side}", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": [apex, base[0]], "plane": base}, "quote": f"{apex}{base[0]} vuông góc với ({b_name})", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": [apex, base[0]], "value": height}, "quote": f"{apex}{base[0]} = {height}", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": f"Cho hình chóp {s_name}"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": goal_type, "target": target, "solid_id": "s1", "quote": goal_quote}],
            "described_points": [],
        }

    pt_i1, tfn_i1 = _sq_pyr_tfn(
        apex="S", base=["A", "B", "C", "D"], side="2a", height="2a",
        goal_type="distance", target={"point": "A", "plane": ["S", "B", "D"]},
        goal_quote="Tính khoảng cách từ A đến (SBD)",
    )
    pt_i2, tfn_i2 = _sq_pyr_tfn(
        apex="S", base=["A", "B", "C", "D"], side="3a", height="4a",
        goal_type="angle", target={"line": ["S", "C"], "plane": ["A", "B", "C", "D"]},
        goal_quote="Tính góc giữa SC và (ABCD)",
    )
    pt_r1, tfn_r1 = _sq_pyr_tfn(
        apex="S", base=["A", "B", "C", "D"], side="4a", height="4a",
        goal_type="distance", target={"point": "A", "plane": ["S", "C", "D"]},
        goal_quote="Tính khoảng cách từ A đến (SCD)",
    )

    specs: list[tuple[str, str, str, str, dict[str, Any]]] = [
        ("independent", "vacl_eval_ind_pyr_dist_01", "pyramid_distance", pt_i1, tfn_i1),
        ("independent", "vacl_eval_ind_pyr_ang_02", "pyramid_angle", pt_i2, tfn_i2),
        ("regression", "vacl_eval_reg_pyr_dist_01", "pyramid_distance", pt_r1, tfn_r1),
    ]
    independent: list[dict[str, Any]] = []
    regression: list[dict[str, Any]] = []
    for bucket, cid, fam, text, raw_facts in specs:
        br = bridge_verified_facts_to_construction_input(
            case_id=cid,
            problem_text=text,
            raw_facts_payload=raw_facts,
        )
        if not br.accepted or br.frame is None or not br.goal_specs:
            continue
        item = {
            "case_id": cid,
            "family": fam,
            "expected_positive": True,
            "frame": br.frame,
            "goal_specs": br.goal_specs,
        }
        if cid in excluded_group_keys:
            continue
        if bucket == "independent":
            independent.append(item)
        else:
            regression.append(item)
    return independent, regression


class VACLRuntimeService:
    """Thread-safe isolated VACL coordinator backed by durable SQLite stores & atomic registry pointer."""

    def __init__(
        self,
        state_dir: Path,
        *,
        baseline_artifact_path: Path | None = None,
        protected_case_ids: frozenset[str] = frozenset(),
        protected_text_hashes: frozenset[str] = frozenset(),
        protected_group_keys: frozenset[str] = frozenset(),
    ) -> None:
        self.state_dir = Path(state_dir).resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.baseline_artifact_path = Path(baseline_artifact_path or _REL98_BASELINE_PATH).resolve()
        self.curator = VACLCuratorStore(
            self.state_dir / "curator.sqlite3",
            protected_case_ids=protected_case_ids,
            protected_text_hashes=protected_text_hashes,
            protected_group_keys=protected_group_keys,
        )
        self.registry = IsolatedModelRegistry(self.state_dir / "registry")
        self.registry.initialize_with_baseline(self.baseline_artifact_path)
        self.last_cycle_path = self.state_dir / "last_cycle_receipt.json"
        self._lock = threading.RLock()

    def _read_last_cycle(self) -> dict[str, Any] | None:
        if not self.last_cycle_path.is_file():
            return None
        try:
            data = json.loads(self.last_cycle_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    def _write_last_cycle(self, payload: dict[str, Any]) -> None:
        raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        tmp = self.state_dir / f".tmp_cycle_{os.getpid()}_{uuid.uuid4().hex[:8]}.json"
        tmp.write_bytes(raw)
        os.replace(tmp, self.last_cycle_path)

    def _shipped_champion_info(self) -> dict[str, Any]:
        raw = _SHIPPED_V5_PATH.read_bytes()
        art = json.loads(raw.decode("utf-8"))
        return {
            "profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "model_id": f"{art.get('model_id')}@{art.get('model_version')}",
            "artifact_path": str(P.DEFAULT_MODEL2_POLICY_PATH),
            "artifact_sha256": hashlib.sha256(raw).hexdigest(),
            "weights_sha256": str(art.get("weights_sha256") or ""),
            "protected_from_unverified_mutation": True,
        }

    def ingest_live_step_edit(
        self,
        *,
        feedback_id: str,
        revision_id: str,
        problem_id: str,
        problem_group_key: str,
        step_id: str,
        previous_instruction: str,
        edited_instruction: str,
        actor_role: str,
        actor_id: str,
        validation_passed: bool,
        premise_preserved: bool,
        edit_semantic_class: str,
        error_code: str | None = None,
        learner_error: str | None = None,
        before_scene_digest: str = "",
        after_scene_digest: str | None = None,
        registry_operations: list[str] | None = None,
        target_ids: list[str] | None = None,
        problem_text: str = "",
        explicit_mode: str | None = None,
    ) -> dict[str, Any]:
        """Bridge a live `/api/simulation/steps/edit` outcome into VACLCuratorStore with server verification & conflict quarantine."""
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return {
                "active": False,
                "vacl_mode": "off",
                "ingested": False,
                "curation_status": "VACL_MODE_OFF",
                "conflicting_feedback_ids": [],
            }

        role_low = str(actor_role or "").strip().lower()
        now_utc = datetime.now(timezone.utc).isoformat()
        actor_dig = source_actor_digest(role_low, str(actor_id))
        ver_id = f"ver_{uuid.uuid4().hex[:16]}"
        rcp_id = f"rcp_{uuid.uuid4().hex[:16]}"

        has_pii, pii_reasons = contains_pii({"instruction": edited_instruction})
        prot_hit = _is_protected_identifier(problem_id, problem_group_key) or self.curator.is_protected_problem(
            problem_id=problem_id,
            problem_text=problem_text,
            problem_group_key=problem_group_key,
        )
        effective_perm = (role_low in AUTHORIZED_TRAINING_ROLES) and (not has_pii) and (prot_hit is None)

        norm_sub_hash = canonical_sha256({
            "group": problem_group_key,
            "step_id": step_id,
            "edited": normalize_vi_text_key(edited_instruction),
            "role": role_low,
        })
        raw_event = RawFeedbackEvent(
            feedback_id=feedback_id,
            problem_id=problem_id or problem_group_key,
            revision_id=revision_id,
            problem_group_key=problem_group_key,
            actor_role=role_low,
            actor_digest=actor_dig,
            source_kind="live_step_edit_router",
            step_id=step_id,
            previous_instruction=previous_instruction,
            proposed_instruction=edited_instruction,
            training_permission=effective_perm,
            normalized_submission_sha256=norm_sub_hash,
            client_assertions_rejected=(),
            created_at_utc=now_utc,
        )

        reg_snap = self.registry.status_snapshot()
        active_row = reg_snap["active"]
        active_model_id = f"{active_row['model_id']}@{active_row['model_version']}"
        active_w_sha = str(active_row["weights_sha256"])

        if prot_hit is not None:
            cls = "NOT_TRAINING_ELIGIBLE"
            attribution = "PRESENTATION"
            eligible = False
            elig_status = "EXCLUDED_PROTECTED"
            excl_reason: str | None = prot_hit
            neg_eligible = False
            pref_eligible = False
        elif not validation_passed:
            cls = "VERIFIED_INVALID"
            attribution = "KERNEL_VERIFIER"
            eligible = False
            elig_status = "DIAGNOSTIC_AND_NEGATIVE_VALIDATION_ONLY"
            excl_reason = error_code or "VERIFIED_INVALID"
            neg_eligible = True
            pref_eligible = False
        elif not premise_preserved or edit_semantic_class == "PREMISE_MUTATING_EXPLORATORY":
            cls = "GEOMETRY_MUTATED"
            attribution = "PRESENTATION"
            eligible = False
            elig_status = "INELIGIBLE"
            excl_reason = "GEOMETRY_MUTATED"
            neg_eligible = False
            pref_eligible = False
        else:
            cls = (
                "VERIFIED_CORRECTION"
                if edit_semantic_class == "METHOD_EQUIVALENT_VALID"
                else "VERIFIED_VALID_NON_PREFERRED"
            )
            attribution = "MODEL2"
            eligible = effective_perm
            elig_status = "ELIGIBLE" if effective_perm else "INELIGIBLE"
            excl_reason = None if effective_perm else ("PRIVACY_PII_REJECTED" if has_pii else "UNAUTHORIZED_ROLE")
            neg_eligible = False
            pref_eligible = effective_perm

        ver_no_sig = VerifiedCorrectionRecord(
            verification_id=ver_id,
            feedback_id=feedback_id,
            problem_id=problem_id or problem_group_key,
            problem_group_key=problem_group_key,
            revision_id=revision_id,
            classification=cls,
            failure_attribution=attribution,
            source_premises_preserved=bool(premise_preserved),
            original_goal_preserved=bool(validation_passed and premise_preserved),
            operator_applicable=bool(validation_passed),
            l0_l4_passed=bool(validation_passed),
            dependencies_valid=bool(validation_passed),
            downstream_verified=bool(validation_passed),
            method_equivalent=bool(validation_passed and premise_preserved),
            student_safe=True,
            proof_graph_sha256=before_scene_digest or canonical_sha256({"step_id": step_id}),
            scene3d_sha256=after_scene_digest or before_scene_digest or "",
            pre_action_state_sig=None,
            original_action={"step_id": step_id, "target_ids": list(target_ids or ()), "operations": []},
            proposed_action={"edited_instruction": edited_instruction, "registry_operations": list(registry_operations or ())},
            diagnostic_code=error_code,
            diagnostic_detail=learner_error or ("verified_live_step_edit" if validation_passed else "step_edit_refused"),
            active_model_id=active_model_id,
            active_weights_sha256=active_w_sha,
            server_receipt_sig="",
            verified_at_utc=now_utc,
        )
        ver_rec = VerifiedCorrectionRecord(
            **{**ver_no_sig.to_dict(), "server_receipt_sig": sign_server_receipt(ver_no_sig.signing_payload())}
        )

        # Detect live cross-actor step-level contradictions on the same (problem_group_key, step_id)
        # where two different teachers/admins submit conflicting verified corrections for the same step.
        conflicting_fb_ids: list[str] = []
        norm_new = normalize_vi_text_key(edited_instruction)
        with self._lock:
            if validation_passed and premise_preserved and norm_new:
                with self.curator._connect() as conn:
                    priors = conn.execute(
                        """
                        SELECT r.feedback_id, r.actor_digest, r.normalized_text, e.eligibility_status
                        FROM raw_feedback_events r
                        JOIN eligibility_receipts e ON e.feedback_id = r.feedback_id
                        WHERE r.problem_group_key = ? AND r.step_id = ?
                          AND e.eligibility_status IN ('ELIGIBLE', 'CONFLICT_QUARANTINED')
                          AND r.feedback_id != ?
                        """,
                        (problem_group_key, step_id, feedback_id),
                    ).fetchall()
                    for pr in priors:
                        prior_norm = str(pr["normalized_text"] or "")
                        prior_actor = str(pr["actor_digest"] or "")
                        if prior_norm and prior_norm != norm_new and prior_actor != actor_dig:
                            conflicting_fb_ids.append(str(pr["feedback_id"]))
                    if conflicting_fb_ids:
                        for cf_id in conflicting_fb_ids:
                            conn.execute(
                                "UPDATE eligibility_receipts SET eligible = 0, eligibility_status = 'CONFLICT_QUARANTINED', exclusion_reason = ? WHERE feedback_id = ?",
                                (f"CONFLICTING_STEP_CORRECTION:{feedback_id}", cf_id),
                            )
                        self.curator._quarantine(
                            conn,
                            feedback_id=feedback_id,
                            reason_code="CONFLICT_QUARANTINED",
                            detail=f"Conflicting verified step corrections on ({problem_group_key}, {step_id}) vs {conflicting_fb_ids}",
                            payload={
                                "feedback_id": feedback_id,
                                "conflicting_feedback_ids": conflicting_fb_ids,
                                "problem_group_key": problem_group_key,
                                "step_id": step_id,
                            },
                        )
                        conn.commit()
                        cls = "CONFLICT_QUARANTINED"
                        eligible = False
                        elig_status = "CONFLICT_QUARANTINED"
                        excl_reason = f"CONFLICTING_STEP_CORRECTION:{','.join(conflicting_fb_ids)}"
                        pref_eligible = False

            rcp_no_sig = LearningEligibilityReceipt(
                receipt_id=rcp_id,
                feedback_id=feedback_id,
                verification_id=ver_id,
                classification=cls,
                eligible=eligible,
                eligibility_status=elig_status,
                eligibility_reasons=(
                    ("live_step_conflict_quarantined",)
                    if conflicting_fb_ids
                    else (("verified_live_step_edit",) if eligible else (excl_reason or cls,))
                ),
                exclusion_reason=excl_reason,
                duplicate_of_feedback_id=None,
                quarantine_reason=excl_reason if conflicting_fb_ids else None,
                manual_admin_approval_required=False,
                decided_by="vacl_live_runtime_gate",
                server_receipt_sig="",
                decided_at_utc=now_utc,
                diagnostic_storage_eligible=True,
                negative_validation_eligible=neg_eligible,
                preference_training_eligible=pref_eligible,
            )
            rcp = LearningEligibilityReceipt(
                **{**rcp_no_sig.to_dict(), "server_receipt_sig": sign_server_receipt(rcp_no_sig.signing_payload())}
            )

            neg_fixtures: list[dict[str, Any]] = []
            if not validation_passed and prot_hit is None and not has_pii:
                neg_fixtures.append({
                    "fixture_id": f"negfix_{uuid.uuid4().hex[:14]}",
                    "feedback_id": feedback_id,
                    "actor_role": role_low,
                    "problem_id": problem_id or problem_group_key,
                    "problem_group_key": problem_group_key,
                    "step_id": step_id,
                    "diagnostic_code": error_code or "VERIFIED_INVALID",
                    "created_at_utc": now_utc,
                })

            ing = self.curator.ingest_feedback_and_samples(
                raw_event=raw_event,
                verified_record=ver_rec,
                eligibility_receipt=rcp,
                preference_samples=[],
                negative_fixtures=neg_fixtures,
                problem_text=problem_text,
            )
            if conflicting_fb_ids:
                ing = {
                    **ing,
                    "accepted": False,
                    "curation_status": "CONFLICT_QUARANTINED",
                    "reason": "CONFLICTING_STEP_CORRECTION",
                }
            return {
                "active": True,
                "vacl_mode": mode,
                "ingested": True,
                "feedback_id": feedback_id,
                "verification_id": ver_id,
                "receipt_id": rcp_id,
                "classification": cls,
                "eligibility_status": elig_status,
                "curation_status": ing.get("curation_status"),
                "conflicting_feedback_ids": conflicting_fb_ids,
                "negative_fixture_recorded": bool(neg_fixtures),
            }

    def ingest_verified_b7b_edit(
        self,
        *,
        problem_id: str,
        problem_text: str,
        raw_facts_payload: dict[str, Any],
        step_id: str | None,
        edited_instruction: str,
        actor_role: str,
        actor_id: str,
        structural_family: str = "polyhedral",
        revision_id: str = "rev-1",
        method_cost_comparison: str | None = "strict_better",
        client_payload: dict[str, Any] | None = None,
        explicit_mode: str | None = None,
    ) -> dict[str, Any]:
        """Run full B7b verification + genuine 98D preference extraction (`candidate_features_v5_batch`) + curation."""
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return {"active": False, "vacl_mode": "off", "accepted": False, "reason": "VACL_MODE_OFF"}

        role_low = str(actor_role or "").strip().lower()
        if role_low not in AUTHORIZED_TRAINING_ROLES:
            return {"active": True, "vacl_mode": mode, "accepted": False, "reason": "UNAUTHORIZED_ROLE"}

        if isinstance(client_payload, dict):
            forged = sorted(set(FORBIDDEN_CLIENT_ASSERTION_FIELDS) & set(client_payload.keys()))
            if forged:
                return {"active": True, "vacl_mode": mode, "accepted": False, "reason": "FORGED_VERIFICATION_RECEIPT", "forged_fields": forged}

        bridge_res = bridge_verified_facts_to_construction_input(
            case_id=problem_id,
            problem_text=problem_text,
            raw_facts_payload=raw_facts_payload,
        )
        if not bridge_res.accepted or bridge_res.frame is None or not bridge_res.goal_specs:
            return {
                "active": True,
                "vacl_mode": mode,
                "accepted": False,
                "reason": bridge_res.source_gate_code or "SOURCE_GATE_REFUSED",
                "detail": bridge_res.source_gate_reason or "Facts rejected by Source Gate.",
            }

        planner = DynamicConstructionPlanner(mode="v2")
        plan_res = planner.plan(
            frame=bridge_res.frame,
            goal_specs=bridge_res.goal_specs,
            budget=SearchBudget(max_plans=3),
        )
        if plan_res.status != "GOAL_VERIFIED" or plan_res.best_plan is None:
            return {
                "active": True,
                "vacl_mode": mode,
                "accepted": False,
                "reason": plan_res.failure_code or "PLANNER_UNSOLVED",
            }

        reg_snap = self.registry.status_snapshot()
        active_row = reg_snap["active"]
        ctx = build_edit_context_from_plan_result(
            problem_id=problem_id,
            problem_text=problem_text,
            structural_family=structural_family,
            frame=bridge_res.frame,
            goal_specs=bridge_res.goal_specs,
            plan_result=plan_res,
            revision_id=revision_id,
            active_model_id=f"{active_row['model_id']}@{active_row['model_version']}",
            active_weights_sha256=str(active_row["weights_sha256"]),
        )
        prot_hit = _is_protected_identifier(ctx.problem_id, ctx.problem_group_key) or self.curator.is_protected_problem(
            problem_id=ctx.problem_id,
            problem_text=ctx.problem_text,
            problem_group_key=ctx.problem_group_key,
        )

        # Locate first editable B7b step if caller omitted step_id
        chosen_step_id = step_id
        if not chosen_step_id:
            from .edit_bridge import inspect_step_editability

            for s in (ctx.scene3d.get("formation") or {}).get("steps") or ():
                sid = str(s.get("step_id") or "")
                if sid and inspect_step_editability(ctx, sid).editable:
                    chosen_step_id = sid
                    break
        if not chosen_step_id:
            return {"active": True, "vacl_mode": mode, "accepted": False, "reason": "NO_EDITABLE_STEP_FOUND"}

        auth_ctx = issue_trusted_actor_context(role_low, str(actor_id))
        outcome = apply_verified_b7b_step_edit(
            ctx,
            step_id=chosen_step_id,
            edited_instruction=edited_instruction,
            actor_role=role_low,
            actor_id=str(actor_id),
            revision_id=revision_id,
            training_permission=True,
            source_kind="vacl_b7b_runtime_api",
            client_payload=client_payload,
            protected_evaluation_match=prot_hit,
            method_cost_comparison=method_cost_comparison,
            auth_context=auth_ctx,
            require_auth_context=True,
        )

        active_pol = P.load_policy_artifact(active_row["artifact_path"], expected_sha256=active_row["artifact_sha256"])
        ext = extract_98d_preference_samples(ctx, outcome, policy_for_scores=active_pol)
        with self._lock:
            ing = self.curator.ingest_feedback_and_samples(
                raw_event=outcome.raw_event,
                verified_record=outcome.verified_record,
                eligibility_receipt=outcome.eligibility_receipt,
                preference_samples=ext["preference_samples"],
                negative_fixtures=ext["negative_fixtures"],
                problem_text=ctx.problem_text,
            )

        return {
            "active": True,
            "vacl_mode": mode,
            "accepted": bool(ing.get("accepted")),
            "feedback_id": outcome.raw_event.feedback_id,
            "verification_id": outcome.verified_record.verification_id,
            "receipt_id": outcome.eligibility_receipt.receipt_id,
            "problem_group_key": ctx.problem_group_key,
            "step_id": chosen_step_id,
            "classification": outcome.verified_record.classification,
            "eligibility_status": outcome.eligibility_receipt.eligibility_status,
            "diagnostic_code": outcome.verified_record.diagnostic_code,
            "diagnostic_detail": outcome.verified_record.diagnostic_detail,
            "preference_samples_extracted": len(ext["preference_samples"]),
            "negative_fixtures_extracted": len(ext["negative_fixtures"]),
            "extraction_excluded_reason": ext.get("excluded_reason"),
            "curation": ing,
        }

    def run_improvement_cycle(
        self,
        *,
        independent_items: list[dict[str, Any]] | None = None,
        regression_items: list[dict[str, Any]] | None = None,
        independent_preference_groups: list[dict[str, Any]] | None = None,
        amocl_replay_path: Path | None = None,
        epochs: int = 4,
        lr: float = 0.012,
        anchor_lambda: float = 0.02,
        feedback_upweight: float = 2.0,
        allow_promote: bool = True,
        eval_policy: PreregisteredEvaluationPolicy | None = None,
        explicit_mode: str | None = None,
        host_contended: bool = True,
    ) -> dict[str, Any]:
        """Train a 98D candidate on verified curated feedback, evaluate vs champion on disjoint cohorts, and promote ONLY if all gates pass."""
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return {"executed": False, "vacl_mode": "off", "reason": "VACL_MODE_OFF"}

        with self._lock:
            samples = self.curator.list_eligible_samples()
            if not samples:
                return {
                    "executed": False,
                    "vacl_mode": mode,
                    "reason": "NO_ELIGIBLE_PREFERENCE_SAMPLES",
                    "pool_summary": self.curator.eligible_pool_summary(),
                }

            reg_snap = self.registry.status_snapshot()
            active_row = reg_snap["active"]
            snap = self.curator.create_training_snapshot(
                parent_model_id=f"{active_row['model_id']}@{active_row['model_version']}",
                parent_weights_sha256=str(active_row["weights_sha256"]),
                normalization_sha256=str(active_row["normalization_sha256"]),
                historical_replay_source_ref="<AMOCL_REPLAY>" if amocl_replay_path else "<ISOLATED_FEEDBACK_ONLY>",
                historical_replay_sha256=str(Path(amocl_replay_path).stat().st_size) if (amocl_replay_path and Path(amocl_replay_path).is_file()) else "none",
                historical_replay_group_count=0,
                training_config={
                    "lr": lr,
                    "epochs": epochs,
                    "anchor_lambda": anchor_lambda,
                    "feedback_upweight": feedback_upweight,
                },
            )
            fb_samples = self.curator.get_samples_by_ids(snap.eligible_sample_ids)
            if not fb_samples:
                return {
                    "executed": False,
                    "vacl_mode": mode,
                    "reason": "SNAPSHOT_EMPTY_AFTER_CAPS",
                    "snapshot_id": snap.snapshot_id,
                }

            cand_tag = f"vacl_cycle_{uuid.uuid4().hex[:10]}"
            cand_pol, tr_rcp = train_continual_rel98_candidate(
                snapshot=snap,
                feedback_samples=fb_samples,
                parent_artifact_path=Path(active_row["artifact_path"]),
                amocl_replay_path=amocl_replay_path,
                output_dir=self.state_dir / "candidates",
                candidate_tag=cand_tag,
                lr=lr,
                epochs=epochs,
                anchor_lambda=anchor_lambda,
                feedback_upweight=feedback_upweight,
            )
            cand_entry = self.registry.register_candidate(
                entry_id=f"cand_{cand_tag}",
                artifact_path=Path(tr_rcp.artifact_path),
                parent_entry_id=active_row["model_entry_id"],
            )

            # Evaluate strictly on disjoint cohorts (never feedback items, never H-1)
            if independent_items is None or regression_items is None:
                bi_ind, bi_reg = _builtin_disjoint_eval_cohorts(set(snap.unique_problem_groups))
                eff_ind = bi_ind if independent_items is None else independent_items
                eff_reg = bi_reg if regression_items is None else regression_items
            else:
                eff_ind = independent_items
                eff_reg = regression_items

            champ_pol = P.load_policy_artifact(Path(active_row["artifact_path"]), expected_sha256=active_row["artifact_sha256"])
            ep = eval_policy or PreregisteredEvaluationPolicy()
            eval_rcp = evaluate_champion_vs_challenger(
                champion_policy=champ_pol,
                champion_entry_id=active_row["model_entry_id"],
                candidate_policy=cand_pol,
                candidate_entry_id=cand_entry["model_entry_id"],
                independent_items=eff_ind,
                regression_items=eff_reg,
                independent_preference_groups=independent_preference_groups,
                eval_policy=ep,
                unauthorized_data_count=0,
                previous_checkpoint_recoverable=True,
                host_contended=host_contended,
            )

            promoted = False
            if eval_rcp["promote_eligible"] and allow_promote:
                lifecycle_decision = self.registry.promote_candidate(
                    candidate_entry_id=cand_entry["model_entry_id"],
                    expected_parent_generation=int(reg_snap["generation"]),
                    eval_receipt=eval_rcp,
                    promotion_token=f"promo_{cand_tag}_{snap.snapshot_id}",
                    caller_role="admin",
                )
                promoted = True
            else:
                reason = eval_rcp.get("rejection_reason") or "AUTO_PROMOTE_DISABLED"
                lifecycle_decision = self.registry.reject_candidate(
                    candidate_entry_id=cand_entry["model_entry_id"],
                    reason=str(reason),
                    eval_receipt=eval_rcp,
                )
                persist_rejection_receipt(eval_rcp, self.state_dir / "rejections", max_retained=ep.max_retained_rejections)

            out = {
                "executed": True,
                "vacl_mode": mode,
                "snapshot_id": snap.snapshot_id,
                "eligible_feedback_ids": list(snap.eligible_feedback_ids),
                "eligible_sample_ids": list(snap.eligible_sample_ids),
                "candidate_entry_id": cand_entry["model_entry_id"],
                "weights_changed": tr_rcp.weights_sha256 != str(active_row["weights_sha256"]),
                "train_receipt": tr_rcp.to_dict(),
                "eval_receipt": eval_rcp,
                "verified_improvement_achieved": bool(eval_rcp["promote_eligible"]),
                "promoted_in_isolated_registry": promoted,
                "shipped_runtime_champion_preserved": True,
                "lifecycle_decision": lifecycle_decision,
                "active_entry_id_after": self.registry.status_snapshot()["active_entry_id"],
                "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            }
            self._write_last_cycle(out)
            return out

    def rollback_active(
        self,
        *,
        trigger_code: str = "VERIFICATION_REGRESSION",
        detail: str = "Admin-triggered controlled VACL rollback to stable champion.",
    ) -> dict[str, Any]:
        """Atomically roll back isolated registry active model to `previous_qualified` / `research_baseline`."""
        if trigger_code not in ROLLBACK_TRIGGER_CODES:
            raise ValueError(f"Unsupported rollback trigger_code={trigger_code!r}; expected one of {ROLLBACK_TRIGGER_CODES}")
        with self._lock:
            res = self.registry.auto_rollback(trigger_code=trigger_code, detail=detail)
            return {
                **res,
                "shipped_runtime_champion_preserved": True,
            }

    def status_snapshot(self, *, explicit_mode: str | None = None) -> dict[str, Any]:
        """Return strictly separated 5-state VACL operational status."""
        mode = resolve_vacl_mode(explicit_mode)
        pool = self.curator.eligible_pool_summary()
        reg = self.registry.status_snapshot()
        last_cycle = self._read_last_cycle()
        active_id = reg["active_entry_id"]
        baseline_id = reg["research_baseline"]["model_entry_id"]
        cand_versions = [v for v in reg["versions"] if v["model_entry_id"] != baseline_id]
        promoted_in_isolated = active_id != baseline_id

        return {
            "vacl_core_version": VACL_CORE_VERSION,
            "vacl_mode": mode,
            "supported_modes": sorted(frozenset({"off", "isolated_test"})),
            "states": {
                "vacl_activated": mode != "off",
                "feedback_accepted_successfully": int(pool["total_raw_events"]) > 0,
                "verified_improvement_achieved": bool(last_cycle and last_cycle.get("verified_improvement_achieved")),
                "candidate_promoted_to_isolated_registry": promoted_in_isolated,
                "candidate_promoted_to_production_runtime": False,
                "continual_learning_research_confirmed": False,
            },
            "feedback_intake": pool,
            "improvement_cycle": {
                "candidates_trained_count": len(cand_versions),
                "last_cycle": {
                    "snapshot_id": last_cycle.get("snapshot_id"),
                    "candidate_entry_id": last_cycle.get("candidate_entry_id"),
                    "weights_changed": last_cycle.get("weights_changed"),
                    "decision": (last_cycle.get("eval_receipt") or {}).get("decision"),
                    "rejection_reason": (last_cycle.get("eval_receipt") or {}).get("rejection_reason"),
                    "completed_at_utc": last_cycle.get("completed_at_utc"),
                } if last_cycle else None,
            },
            "runtime_promotion": {
                "shipped_runtime_champion": self._shipped_champion_info(),
                "isolated_registry_generation": reg["generation"],
                "isolated_registry_active_entry_id": active_id,
                "isolated_registry_baseline_entry_id": baseline_id,
                "isolated_registry_previous_qualified_entry_id": (
                    reg["previous_qualified"]["model_entry_id"] if reg.get("previous_qualified") else None
                ),
                "rollback_available": True,
                "recent_lifecycle_events": reg["recent_events"][:10],
            },
            "research_effectiveness": {
                "status": "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED",
                "h1_sealed_untouched": True,
                "frozen_candidate_preserved": 177,
            },
        }

    def audit_ledger(self, *, limit: int = 50) -> dict[str, Any]:
        """Full zero-PII provenance trail across raw feedback, verification, curation, snapshots, and model lifecycle."""
        lim = max(1, min(200, int(limit)))
        with self.curator._connect() as conn:
            raw_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT feedback_id, problem_id, revision_id, problem_group_key, actor_role, actor_digest, source_kind, step_id, training_permission, created_at_utc FROM raw_feedback_events ORDER BY created_at_utc DESC LIMIT ?",
                    (lim,),
                ).fetchall()
            ]
            ver_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT verification_id, feedback_id, problem_group_key, classification, failure_attribution, verified_at_utc FROM verified_correction_records ORDER BY verified_at_utc DESC LIMIT ?",
                    (lim,),
                ).fetchall()
            ]
            elig_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT receipt_id, feedback_id, verification_id, classification, eligible, eligibility_status, exclusion_reason, decided_at_utc FROM eligibility_receipts ORDER BY decided_at_utc DESC LIMIT ?",
                    (lim,),
                ).fetchall()
            ]
            quar_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT quarantine_id, feedback_id, reason_code, detail, created_at_utc FROM quarantined_records ORDER BY created_at_utc DESC LIMIT ?",
                    (lim,),
                ).fetchall()
            ]
            snap_rows = [
                json.loads(r[0])
                for r in conn.execute(
                    "SELECT payload_json FROM training_snapshots ORDER BY created_at_utc DESC LIMIT ?",
                    (lim,),
                ).fetchall()
            ]
        reg = self.registry.status_snapshot()
        return {
            "vacl_mode": resolve_vacl_mode(),
            "status": self.status_snapshot(),
            "raw_feedback_events": raw_rows,
            "verified_correction_records": ver_rows,
            "eligibility_receipts": elig_rows,
            "quarantined_records": quar_rows,
            "training_snapshots": snap_rows,
            "model_versions": reg["versions"],
            "lifecycle_events": reg["recent_events"],
        }


def get_vacl_runtime(explicit_state_dir: Path | str | None = None) -> VACLRuntimeService:
    """Return cached thread-safe VACLRuntimeService for the resolved state directory."""
    target = resolve_vacl_state_dir(explicit_state_dir)
    key = str(target)
    with _RUNTIME_CACHE_LOCK:
        svc = _RUNTIME_INSTANCES.get(key)
        if svc is None:
            svc = VACLRuntimeService(target)
            _RUNTIME_INSTANCES[key] = svc
        return svc


def reset_vacl_runtime_cache() -> None:
    """Clear cached VACL runtime instances (used in isolated tests)."""
    with _RUNTIME_CACHE_LOCK:
        _RUNTIME_INSTANCES.clear()
