# -*- coding: utf-8 -*-
"""Controlled VACL runtime service bridging live Teacher/Admin step edits, curation, training, evaluation, and rollback.

Design invariants:
- Reuses existing `vacl-core/1` modules (`edit_bridge`, `preference_bridge`, `curator`, `trainer`, `evaluator`, `registry`).
- Keeps shipped production Model 2 champion (`v5_shipped`) and frozen research baseline (`Rel98` / Candidate 177)
  byte-for-byte immutable on disk.
- Never opens or reads sealed `H-1` samples; rejects any protected evaluation identifier/text/hash fail-closed
  before Source Gate, Planner, extraction, or `raw_feedback_events` persistence.
- `VACL_MODE=off` performs zero disk I/O (no directory creation or SQLite initialization).
- Strictly separates 5 operational states in all status/audit responses:
  1. `vacl_activated`
  2. `feedback_intake` (`feedback_accepted_successfully` strictly requires eligible verified feedback)
  3. `improvement_cycle`
  4. `runtime_promotion`
  5. `research_effectiveness`
"""
from __future__ import annotations

import atexit
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import threading
from types import SimpleNamespace
from typing import Any, Callable
import uuid

from .. import policy as P
from ..bridge import bridge_verified_facts_to_construction_input
from ..planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.geometry_functions.step_editor import is_step_deletion_request
from . import VACL_CORE_VERSION, resolve_vacl_mode
from .curator import VACLCuratorStore
from .edit_bridge import (
    _PRIVILEGE_ESCALATION_KEYS,
    _classify_refusal,
    _compute_frame_group_key,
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
    PreferenceSampleRecord,
    RawFeedbackEvent,
    VerifiedCorrectionRecord,
    canonical_sha256,
    construction_method_key,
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
    "vmmu",
    "holdout150",
    "holdout69",
    "holdout",
    "fresh56",
)
_PROTECTED_H1_BOUNDARY_RE = re.compile(r"(?<![a-z0-9])h-1(?![a-z0-9])")

_RUNTIME_CACHE_LOCK = threading.Lock()
_RUNTIME_INSTANCES: dict[str, "VACLRuntimeService"] = {}
_PYTEST_ROOT_TMP = Path(tempfile.gettempdir()) / f"axo_vacl_pytest_{os.getpid()}"
_PYTEST_CLEANUP_REGISTERED = False


def _cleanup_pytest_tmp_dir() -> None:
    if _PYTEST_ROOT_TMP.exists() and not _PYTEST_ROOT_TMP.is_symlink():
        shutil.rmtree(_PYTEST_ROOT_TMP, ignore_errors=True)


def resolve_vacl_state_dir(explicit_dir: Path | str | None = None) -> Path:
    """Resolve durable isolated VACL state directory without dirtying Git or leaking across pytest cases."""
    global _PYTEST_CLEANUP_REGISTERED
    if explicit_dir is not None and str(explicit_dir).strip():
        return Path(explicit_dir).resolve()
    env_dir = (os.environ.get("VACL_STATE_DIR") or "").strip()
    if env_dir:
        return Path(env_dir).resolve()
    pytest_node = (os.environ.get("PYTEST_CURRENT_TEST") or "").strip()
    if pytest_node:
        if not _PYTEST_CLEANUP_REGISTERED:
            atexit.register(_cleanup_pytest_tmp_dir)
            _PYTEST_CLEANUP_REGISTERED = True
        node_key = hashlib.sha256(pytest_node.split(" ", 1)[0].encode("utf-8")).hexdigest()[:16]
        return (_PYTEST_ROOT_TMP / node_key).resolve()
    return (_BACKEND_DIR / "data" / "vacl_state").resolve()


def _is_protected_identifier(
    problem_id: str,
    problem_group_key: str,
    problem_text: str = "",
) -> str | None:
    hay = f"{problem_id or ''} {problem_group_key or ''} {problem_text or ''}".strip().lower()
    for tok in _PROTECTED_ID_TOKENS:
        if tok in hay:
            return f"PROTECTED_EVALUATION_TOKEN:{tok}"
    if _PROTECTED_H1_BOUNDARY_RE.search(hay):
        return "PROTECTED_EVALUATION_TOKEN:h-1"
    return None


def _scan_forbidden_client_payload(payload: Any) -> tuple[str | None, list[str]]:
    """Recursively scan `client_payload` for privilege-escalation keys and forged server-assertion fields."""
    priv_hits: set[str] = set()
    assert_hits: set[str] = set()

    def _walk(node: Any, depth: int) -> None:
        if depth > 16:
            return
        if isinstance(node, dict):
            for k, v in node.items():
                lk = str(k).strip().lower()
                if lk in _PRIVILEGE_ESCALATION_KEYS:
                    priv_hits.add(lk)
                if lk in FORBIDDEN_CLIENT_ASSERTION_FIELDS:
                    assert_hits.add(lk)
                _walk(v, depth + 1)
        elif isinstance(node, (list, tuple)):
            for item in node:
                _walk(item, depth + 1)

    _walk(payload, 0)
    if priv_hits:
        return "FORGED_ROLE_CLAIM", sorted(priv_hits)
    if assert_hits:
        return "FORGED_VERIFICATION_RECEIPT", sorted(assert_hits)
    return None, []


def _shipped_champion_info() -> dict[str, Any]:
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


def off_mode_ingestion_result() -> dict[str, Any]:
    """Zero-I/O fail-closed ingestion result returned immediately when `VACL_MODE=off`."""
    return {
        "active": False,
        "vacl_mode": "off",
        "ingested": False,
        "recorded_for_diagnostics": False,
        "curation_status": "VACL_MODE_OFF",
        "reason": "VACL_MODE_OFF",
    }


def off_mode_status_snapshot() -> dict[str, Any]:
    """Zero-I/O 5-state VACL status returned when `VACL_MODE=off` (creates no directories or SQLite DBs)."""
    return {
        "vacl_core_version": VACL_CORE_VERSION,
        "vacl_mode": "off",
        "supported_modes": sorted(frozenset({"off", "isolated_test"})),
        "states": {
            "vacl_activated": False,
            "feedback_accepted_successfully": False,
            "verified_improvement_achieved": False,
            "candidate_promoted_to_isolated_registry": False,
            "candidate_promoted_to_production_runtime": False,
            "continual_learning_research_confirmed": False,
        },
        "feedback_intake": {
            "eligible_samples": 0,
            "eligible_receipts": 0,
            "live_edits_awaiting_extraction": 0,
            "unique_problem_groups": 0,
            "unique_families": 0,
            "unique_sources": 0,
            "families": [],
            "groups": [],
            "total_raw_events": 0,
            "quarantined_count": 0,
            "negative_fixtures_count": 0,
        },
        "improvement_cycle": {
            "candidates_trained_count": 0,
            "last_cycle": None,
        },
        "runtime_promotion": {
            "shipped_runtime_champion": _shipped_champion_info(),
            "isolated_registry_generation": 0,
            "isolated_registry_active_entry_id": None,
            "isolated_registry_baseline_entry_id": None,
            "isolated_registry_previous_qualified_entry_id": None,
            "rollback_available": False,
            "recent_lifecycle_events": [],
        },
        "research_effectiveness": {
            "status": "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED",
            "h1_sealed_untouched": True,
            "frozen_candidate_preserved": 177,
        },
    }


def actor_digests(actor_id: str) -> set[str]:
    """The pseudonyms one account can have: its role may have changed since it sent something."""
    return {source_actor_digest(role, str(actor_id)) for role in AUTHORIZED_TRAINING_ROLES}


def _method_identity(intent: dict[str, Any] | None, text: str) -> str:
    """The parsed construction, or the wording itself when the step was not parsed."""
    return construction_method_key(intent) or f"text:{normalize_vi_text_key(text)}"


def _structural_family(verified_facts: dict[str, Any]) -> str:
    """Training weighs a family down as it fills up, so its name comes from facts the Source Gate checked."""
    return str(((verified_facts.get("solids") or [{}])[0]).get("solid_type") or "polyhedral")


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _lesson(sample: PreferenceSampleRecord) -> frozenset[tuple[float, ...]]:
    """All that Model 2 sees of a sample: its two feature vectors."""
    return frozenset((tuple(sample.preferred_features_98), tuple(sample.comparison_features_98)))


def _judges_candidates(sample: PreferenceSampleRecord) -> bool:
    """One lesson in five judges candidates. Its own content decides, so lessons that arrive later do not move it."""
    return int(canonical_sha256(sorted(_lesson(sample))), 16) % 5 == 0


def _held_out_feedback(samples: list[PreferenceSampleRecord]) -> list[dict[str, Any]]:
    """The lessons kept out of training: whether a candidate chooses as teachers do shows only on those it was not taught.

    Samples of one problem, or with the same content, belong together. Otherwise a problem copied under other lengths would
    be taught in one copy and judged in the other.
    """
    groups: list[tuple[set[Any], list[int]]] = []
    for i, sample in enumerate(samples):
        marks, own = {sample.problem_group_key, _lesson(sample)}, [i]
        for joined in [g for g in groups if g[0] & marks]:
            groups.remove(joined)
            marks, own = marks | joined[0], own + joined[1]
        groups.append((marks, own))
    held = []
    for _, own in sorted(groups, key=lambda g: min(g[1])):
        if not _judges_candidates(samples[min(own)]):
            continue
        pairs = sorted({(tuple(samples[i].preferred_features_98), tuple(samples[i].comparison_features_98)) for i in own})
        held.append({
            "sample_ids": [samples[i].sample_id for i in own],
            "candidates": [{"features_98": features} for pair in pairs for features in pair],
            "preference_pairs": [{"pref_idx": 2 * i, "other_idx": 2 * i + 1} for i in range(len(pairs))],
        })
    return held


def _builtin_disjoint_eval_cohorts(
    excluded_group_keys: set[str] | frozenset[str] = frozenset(),
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Multi-family programmatic disjoint evaluation & regression cohorts using canonical TypedFactNext /2.

    Excludes items by BOTH `case_id` AND canonical structural `_compute_frame_group_key(frame, goal_specs)`.
    Zero dependency on `docs/evaluation/` and zero access to sealed `H-1` artifacts.
    """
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

    def _tri_pyr_tfn(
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
            f"Cho hình chóp {s_name} có đáy {b_name} là tam giác đều cạnh {side}, "
            f"{apex}{base[0]} vuông góc với ({b_name}) và {apex}{base[0]} = {height}. {goal_quote}."
        )
        return pt, {
            "schema_version": "typed-fact-next/2",
            "problem_text": pt,
            "length_unit": unit,
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": s_name, "quote": f"Cho hình chóp {s_name}"}],
            "premises": [
                {"kind": "regular_polygon", "args": {"vertices": base, "side": side}, "quote": f"đáy {b_name} là tam giác đều cạnh {side}", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": [apex, base[0]], "plane": base}, "quote": f"{apex}{base[0]} vuông góc với ({b_name})", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": [apex, base[0]], "value": height}, "quote": f"{apex}{base[0]} = {height}", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": f"Cho hình chóp {s_name}"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": goal_type, "target": target, "solid_id": "s1", "quote": goal_quote}],
            "described_points": [],
        }

    def _right_prism_tfn(
        *,
        bot: list[str],
        top: list[str],
        side: str,
        height: str,
        shape_phrase: str,
        goal_type: str,
        target: dict[str, Any],
        goal_quote: str,
        unit: str = "a",
    ) -> tuple[str, dict[str, Any]]:
        b_name = "".join(bot)
        t_name = "".join(top)
        s_name = f"{b_name}.{t_name}"
        pt = (
            f"Cho hình lăng trụ đứng {s_name} có đáy {b_name} là {shape_phrase} cạnh {side} "
            f"và {bot[0]}{top[0]} = {height}. {goal_quote}."
        )
        return pt, {
            "schema_version": "typed-fact-next/2",
            "problem_text": pt,
            "length_unit": unit,
            "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": s_name, "quote": f"Cho hình lăng trụ đứng {s_name}"}],
            "premises": [
                {"kind": "right_prism", "args": {}, "quote": f"hình lăng trụ đứng {s_name}", "solid_id": "s1"},
                {"kind": "regular_polygon", "args": {"vertices": bot, "side": side}, "quote": f"đáy {b_name} là {shape_phrase} cạnh {side}", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": [bot[0], top[0]], "value": height}, "quote": f"{bot[0]}{top[0]} = {height}", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": f"Cho hình lăng trụ đứng {s_name}"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": goal_type, "target": target, "solid_id": "s1", "quote": goal_quote}],
            "described_points": [],
        }

    # Independent cohort (4 distinct structural families)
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
    pt_i3, tfn_i3 = _tri_pyr_tfn(
        apex="S", base=["A", "B", "C"], side="2a", height="3a",
        goal_type="distance", target={"point": "A", "plane": ["S", "B", "C"]},
        goal_quote="Tính khoảng cách từ A đến (SBC)",
    )
    pt_i4, tfn_i4 = _right_prism_tfn(
        bot=["A", "B", "C"], top=["A'", "B'", "C'"], side="2a", height="3a",
        shape_phrase="tam giác đều",
        goal_type="angle", target={"line": ["A'", "B"], "plane": ["A", "B", "C"]},
        goal_quote="Tính góc giữa A'B và (ABC)",
    )

    # Regression cohort (3 distinct structural families)
    pt_r1, tfn_r1 = _sq_pyr_tfn(
        apex="S", base=["A", "B", "C", "D"], side="4a", height="4a",
        goal_type="distance", target={"point": "A", "plane": ["S", "C", "D"]},
        goal_quote="Tính khoảng cách từ A đến (SCD)",
    )
    pt_r2, tfn_r2 = _tri_pyr_tfn(
        apex="S", base=["A", "B", "C"], side="4a", height="2a",
        goal_type="angle", target={"line": ["S", "B"], "plane": ["A", "B", "C"]},
        goal_quote="Tính góc giữa SB và (ABC)",
    )
    pt_r3, tfn_r3 = _right_prism_tfn(
        bot=["A", "B", "C", "D"], top=["A'", "B'", "C'", "D'"], side="2a", height="4a",
        shape_phrase="hình vuông",
        goal_type="distance", target={"point": "A", "plane": ["A'", "B", "D"]},
        goal_quote="Tính khoảng cách từ A đến (A'BD)",
    )

    specs: list[tuple[str, str, str, str, dict[str, Any]]] = [
        ("independent", "vacl_eval_ind_sq_pyr_dist_01", "pyramid_square_distance", pt_i1, tfn_i1),
        ("independent", "vacl_eval_ind_sq_pyr_ang_02", "pyramid_square_angle", pt_i2, tfn_i2),
        ("independent", "vacl_eval_ind_tri_pyr_dist_03", "pyramid_triangle_distance", pt_i3, tfn_i3),
        ("independent", "vacl_eval_ind_tri_prism_ang_04", "prism_triangle_angle", pt_i4, tfn_i4),
        ("regression", "vacl_eval_reg_sq_pyr_dist_01", "pyramid_square_distance", pt_r1, tfn_r1),
        ("regression", "vacl_eval_reg_tri_pyr_ang_02", "pyramid_triangle_angle", pt_r2, tfn_r2),
        ("regression", "vacl_eval_reg_sq_prism_dist_03", "prism_square_distance", pt_r3, tfn_r3),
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
        struct_group_key = _compute_frame_group_key(br.frame, br.goal_specs)
        if cid in excluded_group_keys or struct_group_key in excluded_group_keys:
            continue
        item = {
            "case_id": cid,
            "problem_group_key": struct_group_key,
            "family": fam,
            "expected_positive": True,
            "frame": br.frame,
            "goal_specs": br.goal_specs,
        }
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
        self._cycle_lock = threading.RLock()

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

    def _quarantine_protected_without_raw_write(
        self,
        *,
        feedback_id: str,
        problem_id: str,
        problem_group_key: str,
        reason: str,
    ) -> dict[str, Any]:
        """Fail-closed quarantine for protected evaluation problems without writing raw/verified/eligibility rows."""
        with self._lock:
            with self.curator._connect() as conn:
                q = self.curator._quarantine(
                    conn,
                    feedback_id=feedback_id,
                    reason_code="PROTECTED_EVALUATION_EXCLUDED",
                    detail=reason,
                    payload={"problem_id": problem_id, "group": problem_group_key},
                )
                conn.commit()
        return q

    def revoke_feedback(self, feedback_id: str, *, reason: str = "EDIT_CANCELLED") -> bool:
        """Withdraw one submission: the teacher undid it, a reviewer rejected it, or its account is gone."""
        return bool(self.withdraw({feedback_id: reason}))

    def withdraw(self, reasons: dict[str, str]) -> int:
        with self._lock:
            return self.curator.withdraw_feedback(reasons)

    def withdraw_actors(self, actor_ids: list[str]) -> None:
        """Withdraw everything deleted accounts sent, on either intake path."""
        digests = set().union(*map(actor_digests, actor_ids))
        self.withdraw({row[0]: "ACCOUNT_DELETED" for row in self.curator.standing_feedback() if row[2] in digests})

    def _drop_models_trained_on_withdrawn_feedback(self) -> None:
        """What a withdrawn edit taught must neither stay active nor be passed on to the next model."""
        standing = {row[0] for row in self.curator.standing_feedback()}

        def learned_from_withdrawn(entry: dict[str, Any]) -> bool:
            try:
                artifact = json.loads(Path(entry["artifact_path"]).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return True
            snapshot = self.curator.get_snapshot(str(artifact.get("snapshot_id")))
            return snapshot is None or not standing.issuperset(snapshot.eligible_feedback_ids)  # unknown lessons may be withdrawn ones

        while any(map(learned_from_withdrawn, self.registry.active_lineage())):
            self.rollback_active(trigger_code="TRAINING_FEEDBACK_WITHDRAWN", detail="Feedback this model learned from was withdrawn.")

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
        scene_step_text: str = "",
        previous_intent: dict[str, Any] | None = None,
        edited_intent: dict[str, Any] | None = None,
        has_earlier_edits: bool = False,
        explicit_mode: str | None = None,
    ) -> dict[str, Any]:
        """Record a live `/api/simulation/steps/edit` outcome after server verification.

        Every valid edit is kept, whatever other teachers chose for the same step. An eligible edit is stored with its
        problem text; `extract_pending_live_samples` turns it into training samples when a cycle runs, so the teacher's
        request never waits for it. `previous_intent` is the step as the scene states it, not as the client claims.
        """
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return off_mode_ingestion_result()

        role_low = str(actor_role or "").strip().lower()
        now_utc = datetime.now(timezone.utc).isoformat()
        actor_dig = source_actor_digest(role_low, str(actor_id))

        # 1. Fail-closed protected evaluation exclusion FIRST — zero raw_feedback_events writes!
        prot_hit = _is_protected_identifier(problem_id, problem_group_key, problem_text) or self.curator.is_protected_problem(
            problem_id=problem_id,
            problem_text=problem_text,
            problem_group_key=problem_group_key,
        )
        if prot_hit is not None:
            self._quarantine_protected_without_raw_write(
                feedback_id=feedback_id,
                problem_id=problem_id or problem_group_key,
                problem_group_key=problem_group_key,
                reason=prot_hit,
            )
            return {
                "active": True,
                "vacl_mode": mode,
                "ingested": False,
                "recorded_for_diagnostics": False,
                "feedback_id": feedback_id,
                "classification": "NOT_TRAINING_ELIGIBLE",
                "eligibility_status": "EXCLUDED_PROTECTED",
                "curation_status": "NOT_TRAINING_ELIGIBLE",
                "reason": prot_hit,
                "negative_fixture_recorded": False,
            }

        ver_id = f"ver_{uuid.uuid4().hex[:16]}"
        rcp_id = f"rcp_{uuid.uuid4().hex[:16]}"
        has_pii, _ = contains_pii({"instruction": edited_instruction})
        effective_perm = (role_low in AUTHORIZED_TRAINING_ROLES) and (not has_pii)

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

        if is_step_deletion_request(edited_instruction):  # nothing to rebuild; whether the goal can do without the step is checked at extraction
            cls = "REDUNDANT_STEP_REPORT"
            attribution = "MODEL2"
            eligible = effective_perm
            elig_status = "ELIGIBLE" if effective_perm else "INELIGIBLE"
            excl_reason: str | None = None if effective_perm else ("PRIVACY_PII_REJECTED" if has_pii else "UNAUTHORIZED_ROLE")
            neg_eligible = False
            pref_eligible = effective_perm
        elif not validation_passed:
            # A sentence the editor cannot read says nothing about its mathematics: only a proven mistake is a negative
            cls, attribution = _classify_refusal(error_code or "", learner_error or "", student_proposal=None)
            eligible = False
            neg_eligible = cls == "VERIFIED_INVALID"
            elig_status = "DIAGNOSTIC_AND_NEGATIVE_VALIDATION_ONLY" if neg_eligible else "INELIGIBLE"
            excl_reason = error_code or cls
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
            cls = "VERIFIED_CORRECTION"
            attribution = "MODEL2"
            eligible = effective_perm
            elig_status = "ELIGIBLE" if effective_perm else "INELIGIBLE"
            excl_reason = None if effective_perm else ("PRIVACY_PII_REJECTED" if has_pii else "UNAUTHORIZED_ROLE")
            neg_eligible = False
            pref_eligible = effective_perm

        cur_ops = sorted(str(op) for op in (registry_operations or ()))
        before_method = _method_identity(previous_intent, previous_instruction)
        after_method = _method_identity(edited_intent, edited_instruction)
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
            proposed_action={
                "edited_instruction": edited_instruction,
                "registry_operations": cur_ops,
                "before_method": before_method,
                "after_method": after_method,
            },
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

        # How the edit relates to other teachers is information only. Whether two of them contradict each other is decided
        # on the samples the server extracts itself, never on what a client says the step used to be.
        relations: set[str] = set()
        with self._lock:
            if validation_passed and premise_preserved and effective_perm:
                with self.curator._connect() as conn:
                    priors = conn.execute(
                        """
                        SELECT v.payload_json FROM raw_feedback_events r
                        JOIN eligibility_receipts e ON e.feedback_id = r.feedback_id
                        JOIN verified_correction_records v ON v.feedback_id = r.feedback_id
                        WHERE r.problem_group_key = ? AND r.step_id = ? AND r.actor_digest != ? AND e.eligible = 1
                        """,
                        (problem_group_key, step_id, actor_dig),
                    ).fetchall()
                for (payload,) in priors:
                    prior = json.loads(payload or "{}").get("proposed_action") or {}
                    prior_before, prior_after = prior.get("before_method"), prior.get("after_method")
                    if prior_after == after_method:
                        relations.add("EQUIVALENT_PHRASING")
                    elif prior_after == before_method and prior_before == after_method:
                        relations.add("OPPOSITE_CHOICE")
                    elif prior_after:
                        relations.add("ALTERNATIVE_VALID_METHOD")
            relation = next(
                (r for r in ("OPPOSITE_CHOICE", "EQUIVALENT_PHRASING", "ALTERNATIVE_VALID_METHOD") if r in relations), None
            )

            rcp_no_sig = LearningEligibilityReceipt(
                receipt_id=rcp_id,
                feedback_id=feedback_id,
                verification_id=ver_id,
                classification=cls,
                eligible=eligible,
                eligibility_status=elig_status,
                eligibility_reasons=("verified_live_step_edit",) if eligible else (excl_reason or cls,),
                exclusion_reason=excl_reason,
                duplicate_of_feedback_id=None,
                quarantine_reason=None,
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
            if neg_eligible and not has_pii:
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

            extraction_reason = (
                "FEEDBACK_NOT_ELIGIBLE"
                if not eligible
                else "PROBLEM_TEXT_MISSING"
                if not problem_text.strip()
                else "PROBLEM_TEXT_HAS_PII"
                if contains_pii({"problem": problem_text})[0]
                else "EARLIER_EDIT_IN_SESSION"
                if has_earlier_edits
                else None
            )
            ing = self.curator.ingest_feedback_and_samples(
                raw_event=raw_event,
                verified_record=ver_rec,
                eligibility_receipt=rcp,
                preference_samples=[],
                negative_fixtures=neg_fixtures,
                problem_text=problem_text,
                live_source=(problem_text, scene_step_text) if extraction_reason is None else None,
            )
            cur_status = str(ing.get("curation_status") or "")
            cur_reason = ing.get("reason")
            admitted = eligible and cur_reason is None
            if cur_reason is not None:
                extraction_reason = "FEEDBACK_NOT_ELIGIBLE"
            return {
                "active": True,
                "vacl_mode": mode,
                "ingested": admitted,
                "recorded_for_diagnostics": cur_reason is None,
                "feedback_id": feedback_id,
                "verification_id": ver_id,
                "receipt_id": rcp_id,
                "classification": cls,
                "eligibility_status": elig_status if cur_reason is None else "INELIGIBLE",
                "curation_status": cur_status,
                "reason": cur_reason,
                "relation_to_prior": relation,
                "training_extraction": "PENDING" if extraction_reason is None else "DIAGNOSTIC_ONLY",
                "training_extraction_reason": extraction_reason,
                "negative_fixture_recorded": bool(neg_fixtures),
            }

    def extract_pending_live_samples(self) -> dict[str, int]:
        """Turn queued live edits into 98D preference samples by re-verifying each one on the server's own plan.

        An edit whose extraction breaks down gets one more try in the next cycle.
        """
        counts = {"extracted": 0, "diagnostic_only": 0}
        verified: dict[tuple[str, ...], tuple[list[PreferenceSampleRecord], str]] = {}
        for row in self.curator.pending_live_edits():
            edited = json.loads(row["raw_payload"])["proposed_instruction"]
            same_edit = (row["problem_id"], row["problem_text"], row["step_id"], row["step_text"], edited)
            if same_edit not in verified:
                try:
                    verified[same_edit] = self._live_edit_samples(row, edited)
                except Exception as exc:  # one unusable record must not block every later cycle
                    verified[same_edit] = [], f"EXTRACTION_FAILED:{type(exc).__name__}"
            samples, detail = verified[same_edit]
            if detail.startswith("EXTRACTION_FAILED") and not row["extraction_detail"]:
                self.curator.postpone_live_edit(row["feedback_id"], detail)
                continue
            own = [
                replace(
                    sample,
                    sample_id=f"ps_{uuid.uuid4().hex[:16]}",
                    feedback_id=row["feedback_id"],
                    verification_id=row["verification_id"],
                    eligibility_receipt_id=row["receipt_id"],
                    source_actor_digest=row["actor_digest"],
                )
                for sample in samples
            ]
            with self._lock:
                stored = self.curator.settle_live_edit(row["feedback_id"], own, detail)
            counts["extracted" if stored else "diagnostic_only"] += 1
        return counts

    def _live_edit_samples(self, row: dict[str, Any], edited: str) -> tuple[list[PreferenceSampleRecord], str]:
        from app.ai.local_geometry_parser import parse_geometry_problem_locally

        text = row["problem_text"]
        parsed = parse_geometry_problem_locally(text)
        if parsed.payload is None:
            return [], f"PROBLEM_NOT_PARSED:{parsed.status}"
        bridged = bridge_verified_facts_to_construction_input(
            case_id=row["problem_id"], problem_text=text, raw_facts_payload=parsed.payload
        )
        if not bridged.accepted or bridged.frame is None or not bridged.goal_specs:
            return [], bridged.source_gate_code or "SOURCE_GATE_REFUSED"
        protected = self.curator.is_protected_problem(
            problem_id=row["problem_id"],
            problem_text=text,
            problem_group_key=_compute_frame_group_key(bridged.frame, bridged.goal_specs),
        )
        if protected is not None:
            return [], protected
        planned = DynamicConstructionPlanner(mode="v2").plan(
            frame=bridged.frame, goal_specs=bridged.goal_specs, budget=SearchBudget(max_plans=3)
        )
        active = self.registry.status_snapshot()["active"]
        original_step = normalize_vi_text_key(row["step_text"])
        for plan in planned.plans if planned.status == "GOAL_VERIFIED" else ():
            ctx = build_edit_context_from_plan_result(
                problem_id=row["problem_id"],
                problem_text=text,
                structural_family=_structural_family(parsed.payload),
                frame=bridged.frame,
                goal_specs=bridged.goal_specs,
                plan_result=SimpleNamespace(status=planned.status, best_plan=plan),
                active_model_id=f"{active['model_id']}@{active['model_version']}",
                active_weights_sha256=str(active["weights_sha256"]),
            )
            step = next(
                (s for s in (ctx.scene3d.get("formation") or {}).get("steps") or () if row["step_id"] in (s.get("created_ids") or ())),
                None,
            )
            if step is None or normalize_vi_text_key(str(step.get("learner_text") or "")) != original_step:
                continue
            outcome = apply_verified_b7b_step_edit(
                ctx,
                step_id=str(step["step_id"]),
                edited_instruction=edited,
                actor_role=row["actor_role"],
                actor_id=row["feedback_id"],
                revision_id=ctx.revision_id,
                training_permission=True,
                source_kind="live_step_edit_router",
                auth_context=issue_trusted_actor_context(row["actor_role"], row["feedback_id"]),
                require_auth_context=True,
            )
            policy = P.load_policy_artifact(active["artifact_path"], expected_sha256=active["artifact_sha256"])
            found = extract_98d_preference_samples(ctx, outcome, policy_for_scores=policy)
            samples = found["preference_samples"]
            return samples, "" if samples else str(found.get("excluded_reason") or outcome.verified_record.diagnostic_code or "")
        return [], "STEP_NOT_IN_MODEL2_PLAN"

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
        revision_id: str = "rev-1",
        client_payload: dict[str, Any] | None = None,
        explicit_mode: str | None = None,
    ) -> dict[str, Any]:
        """Run full B7b verification + genuine 98D preference extraction (`candidate_features_v5_batch`) + curation.

        Phrasing-only edits are excluded (`PHRASING_ONLY_NOT_MODEL2_PREFERENCE`); verified changes of construction and
        reports of a redundant step give 98D preference pairs.
        """
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return {"active": False, "vacl_mode": "off", "accepted": False, "reason": "VACL_MODE_OFF"}

        role_low = str(actor_role or "").strip().lower()
        if role_low not in AUTHORIZED_TRAINING_ROLES:
            return {"active": True, "vacl_mode": mode, "accepted": False, "reason": "UNAUTHORIZED_ROLE"}

        # 1. Recursively reject forged server assertions AND privilege-escalation keys BEFORE running Source Gate/Planner!
        if client_payload is not None:
            forged_reason, forged_fields = _scan_forbidden_client_payload(client_payload)
            if forged_reason is not None:
                return {
                    "active": True,
                    "vacl_mode": mode,
                    "accepted": False,
                    "reason": forged_reason,
                    "forged_fields": forged_fields,
                }

        # 2. Fail-closed protected evaluation check BEFORE Source Gate/Planner/extraction/raw writes!
        early_prot = _is_protected_identifier(problem_id, "", problem_text) or self.curator.is_protected_problem(
            problem_id=problem_id,
            problem_text=problem_text,
            problem_group_key="",
        )
        if early_prot is not None:
            fb_id = f"fb_prot_{uuid.uuid4().hex[:14]}"
            self._quarantine_protected_without_raw_write(
                feedback_id=fb_id,
                problem_id=problem_id,
                problem_group_key="",
                reason=early_prot,
            )
            return {
                "active": True,
                "vacl_mode": mode,
                "accepted": False,
                "feedback_id": fb_id,
                "classification": "NOT_TRAINING_ELIGIBLE",
                "eligibility_status": "EXCLUDED_PROTECTED",
                "reason": early_prot,
                "preference_samples_extracted": 0,
                "negative_fixtures_extracted": 0,
            }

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

        # Check structural group key against protected set before planner/extraction
        struct_group_key = _compute_frame_group_key(bridge_res.frame, bridge_res.goal_specs)
        group_prot = self.curator.is_protected_problem(
            problem_id=problem_id,
            problem_text=problem_text,
            problem_group_key=struct_group_key,
        )
        if group_prot is not None:
            fb_id = f"fb_prot_{uuid.uuid4().hex[:14]}"
            self._quarantine_protected_without_raw_write(
                feedback_id=fb_id,
                problem_id=problem_id,
                problem_group_key=struct_group_key,
                reason=group_prot,
            )
            return {
                "active": True,
                "vacl_mode": mode,
                "accepted": False,
                "feedback_id": fb_id,
                "problem_group_key": struct_group_key,
                "classification": "NOT_TRAINING_ELIGIBLE",
                "eligibility_status": "EXCLUDED_PROTECTED",
                "reason": group_prot,
                "preference_samples_extracted": 0,
                "negative_fixtures_extracted": 0,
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
            structural_family=_structural_family(raw_facts_payload),
            frame=bridge_res.frame,
            goal_specs=bridge_res.goal_specs,
            plan_result=plan_res,
            revision_id=revision_id,
            active_model_id=f"{active_row['model_id']}@{active_row['model_version']}",
            active_weights_sha256=str(active_row["weights_sha256"]),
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
            protected_evaluation_match=None,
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
        epochs: int = 40,  # with 4 the weights move but no choice of the model does
        lr: float = 0.012,
        anchor_lambda: float = 0.02,
        feedback_upweight: float = 2.0,
        allow_promote: bool = False,
        eval_policy: PreregisteredEvaluationPolicy | None = None,
        explicit_mode: str | None = None,
        host_contended: bool = True,
        recheck_feedback: Callable[[], None] = lambda: None,
    ) -> dict[str, Any]:
        """Train a 98D candidate on verified curated feedback, evaluate vs champion on disjoint cohorts, and promote ONLY if all gates pass.

        Uses `_cycle_lock` so training & multi-family evaluation never block concurrent live teacher step edits.
        `recheck_feedback` withdraws what no longer stands in the main database; it runs before training and again before
        the decision, because teachers go on editing meanwhile.
        """
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return {"executed": False, "vacl_mode": "off", "reason": "VACL_MODE_OFF"}

        with self._cycle_lock:
            recheck_feedback()
            self._drop_models_trained_on_withdrawn_feedback()
            self.extract_pending_live_samples()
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
                replay_sha = (
                    _file_sha256(Path(amocl_replay_path))
                    if (amocl_replay_path and Path(amocl_replay_path).is_file())
                    else "none"
                )
                snap = self.curator.create_training_snapshot(
                    parent_model_id=f"{active_row['model_id']}@{active_row['model_version']}",
                    parent_weights_sha256=str(active_row["weights_sha256"]),
                    normalization_sha256=str(active_row["normalization_sha256"]),
                    historical_replay_source_ref="<AMOCL_REPLAY>" if amocl_replay_path else "<ISOLATED_FEEDBACK_ONLY>",
                    historical_replay_sha256=replay_sha,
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
                last = self._read_last_cycle() or {}
                if last.get("promoted_in_isolated_registry") and set(last["eligible_sample_ids"]) == set(snap.eligible_sample_ids):
                    return {
                        "executed": False,
                        "vacl_mode": mode,
                        "reason": "NO_NEW_FEEDBACK_SINCE_PROMOTION",
                        "snapshot_id": snap.snapshot_id,
                    }

            if independent_preference_groups is None:
                independent_preference_groups = _held_out_feedback(fb_samples)
                kept_out = {sample_id for g in independent_preference_groups for sample_id in g["sample_ids"]}
                if len(kept_out) < len(fb_samples):
                    fb_samples = [s for s in fb_samples if s.sample_id not in kept_out]
                else:  # the first lessons of all: they teach, and nothing judges yet
                    independent_preference_groups = []

            # Evaluate strictly on disjoint cohorts (excluded by BOTH case_id and structural group key; never H-1)
            if independent_items is None or regression_items is None:
                bi_ind, bi_reg = _builtin_disjoint_eval_cohorts(set(snap.unique_problem_groups))
                eff_ind = bi_ind if independent_items is None else independent_items
                eff_reg = bi_reg if regression_items is None else regression_items
            else:
                eff_ind = independent_items
                eff_reg = regression_items

            # Fail-closed guard: empty cohorts must NEVER silently pass hard gates!
            if not eff_ind or not eff_reg:
                return {
                    "executed": False,
                    "vacl_mode": mode,
                    "reason": "EMPTY_EVALUATION_COHORT",
                    "snapshot_id": snap.snapshot_id,
                    "independent_count": len(eff_ind),
                    "regression_count": len(eff_reg),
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

            champ_pol = P.load_policy_artifact(Path(active_row["artifact_path"]), expected_sha256=active_row["artifact_sha256"])
            ep = eval_policy or PreregisteredEvaluationPolicy()
            with self._lock:
                cand_entry = self.registry.register_candidate(
                    entry_id=f"cand_{cand_tag}",
                    artifact_path=Path(tr_rcp.artifact_path),
                    parent_entry_id=active_row["model_entry_id"],
                )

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

            recheck_feedback()
            with self._lock:
                promoted = False
                # Teachers and the admin were free to act while the candidate was trained and evaluated
                standing = {sample.sample_id for sample in self.curator.list_eligible_samples()}
                moved = (
                    "FEEDBACK_CHANGED_DURING_CYCLE"
                    if not standing.issuperset(snap.eligible_sample_ids)
                    else "STALE_GENERATION"
                    if int(self.registry.status_snapshot()["generation"]) != int(reg_snap["generation"])
                    else None
                )
                if moved is not None:
                    eval_rcp = {**eval_rcp, "promote_eligible": False, "decision": "REJECTED", "rejection_reason": moved}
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
                    models = sorted((self.state_dir / "candidates").glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
                    for old in models[ep.max_retained_rejections:]:
                        if self.registry.can_delete_artifact(old):
                            old.unlink(missing_ok=True)

                out = {
                    "executed": True,
                    "vacl_mode": mode,
                    "snapshot_id": snap.snapshot_id,
                    "eligible_feedback_ids": list(snap.eligible_feedback_ids),
                    "eligible_sample_ids": list(snap.eligible_sample_ids),
                    "candidate_entry_id": cand_entry["model_entry_id"],
                    "weights_changed": tr_rcp.weights_sha256 != str(active_row["weights_sha256"]),
                    "train_receipt": {**tr_rcp.to_dict(), "artifact_path": Path(tr_rcp.artifact_path).name},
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
            last_cycle = self._read_last_cycle()
            if isinstance(last_cycle, dict):
                last_cycle["verified_improvement_achieved"] = False
                last_cycle["promoted_in_isolated_registry"] = False
                last_cycle["rolled_back_at_utc"] = datetime.now(timezone.utc).isoformat()
                last_cycle["rollback_trigger_code"] = trigger_code
                self._write_last_cycle(last_cycle)
            return {
                **res,
                "shipped_runtime_champion_preserved": True,
            }

    def status_snapshot(self, *, explicit_mode: str | None = None) -> dict[str, Any]:
        """Return strictly separated 5-state VACL operational status."""
        mode = resolve_vacl_mode(explicit_mode)
        if mode == "off":
            return off_mode_status_snapshot()
        pool = self.curator.eligible_pool_summary()
        with self.curator._connect() as conn:
            eligible_receipts_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM eligibility_receipts WHERE eligible = 1 AND eligibility_status = 'ELIGIBLE'"
                ).fetchone()[0]
            )
        pool_with_receipts = {
            **pool,
            "eligible_receipts": eligible_receipts_count,
            "live_edits_awaiting_extraction": len(self.curator.pending_live_edits()),
        }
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
                "feedback_accepted_successfully": (eligible_receipts_count > 0) or (int(pool["eligible_samples"]) > 0),
                "verified_improvement_achieved": bool(last_cycle and last_cycle.get("verified_improvement_achieved")),
                "candidate_promoted_to_isolated_registry": promoted_in_isolated,
                "candidate_promoted_to_production_runtime": False,
                "continual_learning_research_confirmed": False,
            },
            "feedback_intake": pool_with_receipts,
            "improvement_cycle": {
                "candidates_trained_count": len(cand_versions),
                "last_cycle": {
                    "snapshot_id": last_cycle.get("snapshot_id"),
                    "candidate_entry_id": last_cycle.get("candidate_entry_id"),
                    "weights_changed": last_cycle.get("weights_changed"),
                    "decision": (last_cycle.get("eval_receipt") or {}).get("decision"),
                    "rejection_reason": (last_cycle.get("eval_receipt") or {}).get("rejection_reason"),
                    "rolled_back_at_utc": last_cycle.get("rolled_back_at_utc"),
                    "completed_at_utc": last_cycle.get("completed_at_utc"),
                } if last_cycle else None,
            },
            "runtime_promotion": {
                "shipped_runtime_champion": _shipped_champion_info(),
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
