# -*- coding: utf-8 -*-
"""Isolated Versioned Model Registry, Request Pinning, Cache Identity & Auto-Rollback (Workstream H)."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Callable, Iterator
import uuid

from .. import policy as P
from ..planner import SearchBudget
from .schema import EffectiveVACLCacheIdentity, canonical_sha256

ROLLBACK_TRIGGER_CODES: tuple[str, ...] = (
    "ARTIFACT_MISSING",
    "CHECKSUM_MISMATCH",
    "LOAD_FAILURE",
    "VERIFICATION_REGRESSION",
    "UNEXPECTED_FALLBACK_REGRESSION",
    "ERROR_RATE_BREACH",
    "LATENCY_BREACH",
    "INTERRUPTED_PROMOTION_RECOVERY",
    "CORRUPTED_ACTIVE_POINTER",
    "TRAINING_FEEDBACK_WITHDRAWN",
)


@dataclass(frozen=True)
class PinnedModelHandle:
    """Immutable request-scoped handle guaranteeing zero weight/metadata mixing mid-request (§12 H3)."""

    session_pin_id: str
    model_id: str
    model_version: str
    generation: int
    artifact_path: str
    artifact_sha256: str
    weights_sha256: str
    normalization_sha256: str
    policy: P.ConstructionPolicy
    cache_identity: str


def build_effective_vacl_cache_identity(
    *,
    model1_identity: str,
    model2_artifact_path: Path | None = None,
    model2_policy: P.ConstructionPolicy | None = None,
    search_engine: str = P.DEFAULT_SEARCH_ENGINE,
    timeout_mode: str = "work_units",
    work_units: int = 4096,
    search_budgets: dict[str, Any] | None = None,
    stage_b_progress_window: int = 128,
    student_projection_version: str = "student-construction-bundle/1",
    runtime_flags: dict[str, Any] | None = None,
) -> EffectiveVACLCacheIdentity:
    """Compute complete effective cache/request identity covering all Model 1, Model 2, M0 & W128 knobs (§12 H4)."""
    if model2_policy is not None:
        art = model2_policy.artifact
        m2_id = model2_policy.model_id
        m2_art_sha = str(model2_policy.file_sha256)
    elif model2_artifact_path is not None and Path(model2_artifact_path).is_file():
        raw = Path(model2_artifact_path).read_bytes()
        art = json.loads(raw.decode("utf-8"))
        m2_art_sha = hashlib.sha256(raw).hexdigest()
        m2_id = f"{art['model_id']}@{art['model_version']}"
    else:
        raise ValueError("Either model2_policy or existing model2_artifact_path is required for VACL cache identity.")

    norm_sha = canonical_sha256(art.get("normalization") or {})
    budgets = dict(search_budgets or {
        "max_plans": 3,
        "max_depth": SearchBudget.max_depth,
        "max_expanded_states": 250,
        "max_candidate_operators": 600,
        "max_wall_clock_ms": 2500.0,
    })
    return EffectiveVACLCacheIdentity(
        model1_identity=str(model1_identity),
        model2_model_id=m2_id,
        model2_artifact_sha256=m2_art_sha,
        model2_weights_sha256=str(art.get("weights_sha256") or ""),
        feature_schema=str(art.get("feature_schema") or P.POLICY_FEATURE_SCHEMA_V5),
        normalization_sha256=norm_sha,
        search_engine=str(search_engine),
        timeout_mode=str(timeout_mode),
        work_units=int(work_units),
        search_budgets=budgets,
        stage_b_progress_window=int(stage_b_progress_window),
        operator_contract=str(art.get("operator_contract") or P.operator_contract_hash_v2()),
        student_projection_version=str(student_projection_version),
        runtime_flags=dict(runtime_flags or {"por": False, "proof_fragment_reuse": False}),
    )


class IsolatedModelRegistry:
    """Versioned Model 2 registry completely isolated from production defaults, MAIN, and SS1."""

    def __init__(
        self,
        registry_dir: Path,
        *,
        clock_fn: Callable[[], float] | None = None,
    ) -> None:
        self.registry_dir = Path(registry_dir)
        self.registry_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.registry_dir / "registry.sqlite3"
        self.pointer_path = self.registry_dir / "active_pointer.json"
        self._clock = clock_fn or time.time
        self._pin_lock = threading.Lock()
        self._active_pins: dict[str, dict[str, Any]] = {}
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, isolation_level="EXCLUSIVE")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS model_versions (
                    model_entry_id TEXT PRIMARY KEY,
                    model_id TEXT NOT NULL,
                    model_version TEXT NOT NULL,
                    lifecycle_state TEXT NOT NULL,
                    artifact_path TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    weights_sha256 TEXT NOT NULL,
                    normalization_sha256 TEXT NOT NULL,
                    parent_model_entry_id TEXT,
                    eval_receipt_json TEXT,
                    rejection_reason TEXT,
                    created_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS registry_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    generation INTEGER NOT NULL,
                    research_baseline_entry_id TEXT NOT NULL,
                    active_entry_id TEXT NOT NULL,
                    previous_qualified_entry_id TEXT,
                    shadow_entry_id TEXT,
                    shadow_sessions_observed INTEGER NOT NULL,
                    shadow_min_sessions INTEGER NOT NULL,
                    canary_started_ts REAL,
                    canary_duration_s REAL NOT NULL,
                    updated_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS lifecycle_events (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    entry_id TEXT NOT NULL,
                    token TEXT,
                    payload_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS promotion_tokens (
                    token TEXT PRIMARY KEY,
                    result_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                """
            )
            conn.commit()

    def _write_pointer_atomic(self, state_dict: dict[str, Any], entry_row: dict[str, Any]) -> None:
        payload = {
            "schema_version": "vacl-active-pointer/1",
            "generation": int(state_dict["generation"]),
            "active_entry_id": state_dict["active_entry_id"],
            "research_baseline_entry_id": state_dict["research_baseline_entry_id"],
            "previous_qualified_entry_id": state_dict.get("previous_qualified_entry_id"),
            "shadow_entry_id": state_dict.get("shadow_entry_id"),
            "artifact_path": entry_row["artifact_path"],
            "artifact_sha256": entry_row["artifact_sha256"],
            "weights_sha256": entry_row["weights_sha256"],
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        tmp = self.registry_dir / f".tmp_ptr_{os.getpid()}_{uuid.uuid4().hex[:8]}.json"
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.pointer_path)

    def _entry_dict(self, conn: sqlite3.Connection, entry_id: str) -> dict[str, Any]:
        row = conn.execute("SELECT * FROM model_versions WHERE model_entry_id = ?", (entry_id,)).fetchone()
        if row is None:
            raise KeyError(f"Unknown model_entry_id={entry_id!r}")
        return dict(row)

    def initialize_with_baseline(self, baseline_artifact_path: Path) -> dict[str, Any]:
        """Seed registry once with immutable frozen `Rel98` as `research_baseline` AND initial isolated `active`."""
        p = Path(baseline_artifact_path)
        raw = p.read_bytes()
        art = json.loads(raw.decode("utf-8"))
        art_sha = hashlib.sha256(raw).hexdigest()
        P.load_policy_artifact(p, expected_sha256=art_sha)

        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone()
            if cur is not None:
                return dict(cur)
            base_id = "entry_research_baseline_rel98"
            norm_sha = canonical_sha256(art.get("normalization") or {})
            conn.execute(
                "INSERT INTO model_versions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    base_id,
                    art["model_id"],
                    art["model_version"],
                    "active",
                    str(p),
                    art_sha,
                    art["weights_sha256"],
                    norm_sha,
                    None,
                    json.dumps({"frozen_research_baseline": True}),
                    None,
                    now,
                ),
            )
            state_row = {
                "id": 1,
                "generation": 1,
                "research_baseline_entry_id": base_id,
                "active_entry_id": base_id,
                "previous_qualified_entry_id": None,
                "shadow_entry_id": None,
                "shadow_sessions_observed": 0,
                "shadow_min_sessions": 5,
                "canary_started_ts": None,
                "canary_duration_s": 86400.0,
                "updated_at_utc": now,
            }
            conn.execute(
                "INSERT INTO registry_state VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    1,
                    1,
                    base_id,
                    base_id,
                    None,
                    None,
                    0,
                    5,
                    None,
                    86400.0,
                    now,
                ),
            )
            conn.execute(
                "INSERT INTO lifecycle_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"evt_{uuid.uuid4().hex[:14]}", "INITIALIZED_BASELINE", 1, base_id, None, json.dumps({"art_sha": art_sha}), now),
            )
            self._write_pointer_atomic(state_row, self._entry_dict(conn, base_id))
            conn.commit()
            return state_row

    def active_lineage(self) -> list[dict[str, Any]]:
        """The active model and every model it was trained from, up to the research baseline, which is left out."""
        with self._connect() as conn:
            state = conn.execute("SELECT active_entry_id, research_baseline_entry_id FROM registry_state WHERE id = 1").fetchone()
            entry_id, lineage = state["active_entry_id"], []
            while entry_id and entry_id != state["research_baseline_entry_id"]:
                lineage.append(self._entry_dict(conn, entry_id))
                entry_id = lineage[-1]["parent_model_entry_id"]
        return lineage

    def status_snapshot(self) -> dict[str, Any]:
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            active = self._entry_dict(conn, st["active_entry_id"])
            baseline = self._entry_dict(conn, st["research_baseline_entry_id"])
            prev = self._entry_dict(conn, st["previous_qualified_entry_id"]) if st.get("previous_qualified_entry_id") else None
            versions = [dict(r) for r in conn.execute("SELECT model_entry_id, model_id, model_version, lifecycle_state, artifact_sha256, weights_sha256, rejection_reason FROM model_versions ORDER BY created_at_utc").fetchall()]
            events = [dict(r) for r in conn.execute("SELECT event_type, generation, entry_id, payload_json, created_at_utc FROM lifecycle_events ORDER BY rowid DESC LIMIT 20").fetchall()]
        ptr = json.loads(self.pointer_path.read_text(encoding="utf-8")) if self.pointer_path.is_file() else None
        return {
            "generation": int(st["generation"]),
            "active_entry_id": st["active_entry_id"],
            "active": active,
            "research_baseline": baseline,
            "previous_qualified": prev,
            "shadow_entry_id": st.get("shadow_entry_id"),
            "shadow_sessions_observed": int(st["shadow_sessions_observed"]),
            "shadow_min_sessions": int(st["shadow_min_sessions"]),
            "canary_started_ts": st.get("canary_started_ts"),
            "active_pointer": ptr,
            "versions": versions,
            "recent_events": events,
            "in_flight_pins": len(self._active_pins),
        }

    def register_candidate(
        self,
        *,
        entry_id: str | None = None,
        artifact_path: Path,
        parent_entry_id: str,
        eval_receipt: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        p = Path(artifact_path)
        raw = p.read_bytes()
        art = json.loads(raw.decode("utf-8"))
        art_sha = hashlib.sha256(raw).hexdigest()
        P.validate_policy_artifact(art)
        eid = entry_id or f"cand_{art['model_version']}_{art_sha[:8]}"
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            row = {
                "model_entry_id": eid,
                "model_id": art["model_id"],
                "model_version": art["model_version"],
                "lifecycle_state": "candidate",
                "artifact_path": str(p),
                "artifact_sha256": art_sha,
                "weights_sha256": art["weights_sha256"],
                "normalization_sha256": canonical_sha256(art.get("normalization") or {}),
                "parent_model_entry_id": parent_entry_id,
                "eval_receipt_json": json.dumps(eval_receipt, ensure_ascii=False) if eval_receipt is not None else None,
                "rejection_reason": None,
                "created_at_utc": now,
            }
            conn.execute(
                "INSERT INTO model_versions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                tuple(row.values()),
            )
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            conn.execute(
                "INSERT INTO lifecycle_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"evt_{uuid.uuid4().hex[:14]}", "CANDIDATE_REGISTERED", int(st["generation"]), eid, None, json.dumps({"art_sha": art_sha}), now),
            )
            conn.commit()
        return row

    def reject_candidate(self, *, candidate_entry_id: str, reason: str, eval_receipt: dict[str, Any] | None = None) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            if st["active_entry_id"] == candidate_entry_id:
                raise RuntimeError("Cannot reject currently active entry directly; rollback first.")
            conn.execute(
                "UPDATE model_versions SET lifecycle_state = 'rejected', rejection_reason = ?, eval_receipt_json = COALESCE(?, eval_receipt_json) WHERE model_entry_id = ?",
                (reason, json.dumps(eval_receipt, ensure_ascii=False) if eval_receipt is not None else None, candidate_entry_id),
            )
            if st.get("shadow_entry_id") == candidate_entry_id:
                conn.execute("UPDATE registry_state SET shadow_entry_id = NULL, shadow_sessions_observed = 0, canary_started_ts = NULL WHERE id = 1")
            conn.execute(
                "INSERT INTO lifecycle_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"evt_{uuid.uuid4().hex[:14]}", "CANDIDATE_REJECTED", int(st["generation"]), candidate_entry_id, None, json.dumps({"reason": reason}), now),
            )
            conn.commit()
        return {"candidate_entry_id": candidate_entry_id, "lifecycle_state": "rejected", "reason": reason}

    def start_shadow_and_canary(
        self,
        *,
        candidate_entry_id: str,
        shadow_min_sessions: int = 5,
        canary_duration_s: float = 86400.0,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            conn.execute("UPDATE model_versions SET lifecycle_state = 'shadow' WHERE model_entry_id = ?", (candidate_entry_id,))
            conn.execute(
                "UPDATE registry_state SET shadow_entry_id = ?, shadow_sessions_observed = 0, shadow_min_sessions = ?, canary_started_ts = ?, canary_duration_s = ?, updated_at_utc = ? WHERE id = 1",
                (candidate_entry_id, int(shadow_min_sessions), float(self._clock()), float(canary_duration_s), now),
            )
            conn.execute(
                "INSERT INTO lifecycle_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"evt_{uuid.uuid4().hex[:14]}", "SHADOW_STARTED", int(st["generation"]), candidate_entry_id, None, json.dumps({"shadow_min_sessions": shadow_min_sessions, "canary_duration_s": canary_duration_s}), now),
            )
            conn.commit()
        return self.status_snapshot()

    def record_shadow_and_check_canary(self, *, sessions_delta: int = 1, parity_ok: bool = True) -> dict[str, Any]:
        """Advance controlled-clock shadow/canary observation (test-scoped controlled clock, NOT production SLA)."""
        now_ts = float(self._clock())
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            if not st.get("shadow_entry_id"):
                return {"has_shadow": False, "ready_for_promotion": False}
            if not parity_ok:
                eid = str(st["shadow_entry_id"])
                conn.commit()
                self.reject_candidate(candidate_entry_id=eid, reason="SHADOW_PARITY_FAILED")
                return {"has_shadow": False, "ready_for_promotion": False, "rejected": eid}
            new_sess = int(st["shadow_sessions_observed"]) + int(sessions_delta)
            conn.execute("UPDATE registry_state SET shadow_sessions_observed = ? WHERE id = 1", (new_sess,))
            conn.commit()
            elapsed = now_ts - float(st.get("canary_started_ts") or now_ts)
            ready = new_sess >= int(st["shadow_min_sessions"]) and elapsed >= float(st["canary_duration_s"])
            return {
                "has_shadow": True,
                "shadow_entry_id": st["shadow_entry_id"],
                "shadow_sessions_observed": new_sess,
                "shadow_min_sessions": int(st["shadow_min_sessions"]),
                "canary_elapsed_s": round(elapsed, 3),
                "canary_required_s": float(st["canary_duration_s"]),
                "ready_for_promotion": ready,
                "clock_mode": "controlled_clock_test",
            }

    def promote_candidate(
        self,
        *,
        candidate_entry_id: str,
        expected_parent_generation: int,
        eval_receipt: dict[str, Any],
        promotion_token: str,
        caller_role: str = "vacl_orchestrator",
    ) -> dict[str, Any]:
        """Atomically & idempotently promote an evaluated candidate (§12 H2)."""
        if caller_role.strip().lower() not in ("vacl_orchestrator", "vacl_trusted_internal", "admin"):
            raise PermissionError(f"Caller role {caller_role!r} is NOT authorized to call promote operation.")

        if not bool(eval_receipt.get("promote_eligible")):
            raise ValueError(f"Candidate {candidate_entry_id!r} failed evaluation gate and cannot be promoted.")

        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            # Idempotency check
            prior_tok = conn.execute("SELECT result_json FROM promotion_tokens WHERE token = ?", (promotion_token,)).fetchone()
            if prior_tok is not None:
                res = json.loads(prior_tok[0])
                res["idempotent_replay"] = True
                return res

            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            if int(st["generation"]) != int(expected_parent_generation):
                raise RuntimeError(f"STALE_GENERATION: active={st['generation']} != expected={expected_parent_generation}")

            cand = self._entry_dict(conn, candidate_entry_id)
            p = Path(cand["artifact_path"])
            if not p.is_file():
                raise FileNotFoundError(f"Candidate artifact missing: {p}")
            P.load_policy_artifact(p, expected_sha256=cand["artifact_sha256"])

            prev_active_id = st["active_entry_id"]
            if prev_active_id != st["research_baseline_entry_id"]:
                conn.execute("UPDATE model_versions SET lifecycle_state = 'previous_qualified' WHERE model_entry_id = ?", (prev_active_id,))
            conn.execute(
                "UPDATE model_versions SET lifecycle_state = 'active', eval_receipt_json = ? WHERE model_entry_id = ?",
                (json.dumps(eval_receipt, ensure_ascii=False), candidate_entry_id),
            )
            new_gen = int(st["generation"]) + 1
            new_st = {
                **st,
                "generation": new_gen,
                "active_entry_id": candidate_entry_id,
                "previous_qualified_entry_id": prev_active_id,
                "shadow_entry_id": None if st.get("shadow_entry_id") == candidate_entry_id else st.get("shadow_entry_id"),
                "shadow_sessions_observed": 0,
                "canary_started_ts": None,
                "updated_at_utc": now,
            }
            conn.execute(
                "UPDATE registry_state SET generation = ?, active_entry_id = ?, previous_qualified_entry_id = ?, shadow_entry_id = ?, shadow_sessions_observed = 0, canary_started_ts = NULL, updated_at_utc = ? WHERE id = 1",
                (new_gen, candidate_entry_id, prev_active_id, new_st["shadow_entry_id"], now),
            )
            self._write_pointer_atomic(new_st, cand)
            out = {
                "promoted": True,
                "idempotent_replay": False,
                "generation": new_gen,
                "active_entry_id": candidate_entry_id,
                "previous_qualified_entry_id": prev_active_id,
                "artifact_sha256": cand["artifact_sha256"],
                "weights_sha256": cand["weights_sha256"],
                "promotion_token": promotion_token,
                "manual_admin_approval_required": False,
            }
            conn.execute("INSERT INTO promotion_tokens VALUES (?, ?, ?)", (promotion_token, json.dumps(out, ensure_ascii=False), now))
            conn.execute(
                "INSERT INTO lifecycle_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"evt_{uuid.uuid4().hex[:14]}", "PROMOTED", new_gen, candidate_entry_id, promotion_token, json.dumps(out, ensure_ascii=False), now),
            )
            conn.commit()
            return out

    def auto_rollback(self, *, trigger_code: str, detail: str) -> dict[str, Any]:
        """Automatically roll back active model strictly to `previous_qualified` (never blindly to v5_shipped)."""
        if trigger_code not in ROLLBACK_TRIGGER_CODES:
            raise ValueError(f"Unsupported rollback trigger_code={trigger_code!r}")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            target_id = st.get("previous_qualified_entry_id") or st["research_baseline_entry_id"]
            failing_id = st["active_entry_id"]
            if target_id == failing_id:
                target_id = st["research_baseline_entry_id"]
            target_row = self._entry_dict(conn, target_id)
            P.load_policy_artifact(target_row["artifact_path"], expected_sha256=target_row["artifact_sha256"])

            if failing_id != target_id:
                conn.execute(
                    "UPDATE model_versions SET lifecycle_state = 'rolled_back', rejection_reason = ? WHERE model_entry_id = ?",
                    (f"{trigger_code}:{detail}", failing_id),
                )
            conn.execute("UPDATE model_versions SET lifecycle_state = 'active' WHERE model_entry_id = ?", (target_id,))
            new_gen = int(st["generation"]) + 1
            new_st = {
                **st,
                "generation": new_gen,
                "active_entry_id": target_id,
                "previous_qualified_entry_id": st["research_baseline_entry_id"] if target_id != st["research_baseline_entry_id"] else None,
                "updated_at_utc": now,
            }
            conn.execute(
                "UPDATE registry_state SET generation = ?, active_entry_id = ?, previous_qualified_entry_id = ?, updated_at_utc = ? WHERE id = 1",
                (new_gen, target_id, new_st["previous_qualified_entry_id"], now),
            )
            self._write_pointer_atomic(new_st, target_row)
            out = {
                "rolled_back": True,
                "trigger_code": trigger_code,
                "detail": detail,
                "generation": new_gen,
                "rolled_back_from_entry_id": failing_id,
                "restored_entry_id": target_id,
                "restored_weights_sha256": target_row["weights_sha256"],
                "student_projection_remains_enforced": True,
            }
            conn.execute(
                "INSERT INTO lifecycle_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"evt_{uuid.uuid4().hex[:14]}", "AUTO_ROLLBACK", new_gen, target_id, None, json.dumps(out, ensure_ascii=False), now),
            )
            conn.commit()
            return out

    def check_active_integrity_or_rollback(
        self,
        *,
        verification_passed: bool = True,
        fallback_rate: float = 0.0,
        max_fallback_rate: float = 0.05,
        error_rate: float = 0.0,
        max_error_rate: float = 0.05,
        p95_latency_ms: float | None = None,
        max_latency_ms: float | None = None,
        contended_host: bool = False,
        interrupted_promotion: bool = False,
    ) -> dict[str, Any]:
        """Inspect active model artifact, pointer, and health telemetry; auto-rollback on any H6 trigger."""
        try:
            if interrupted_promotion:
                return self.auto_rollback(trigger_code="INTERRUPTED_PROMOTION_RECOVERY", detail="Recovering interrupted promotion transition.")
            if not self.pointer_path.is_file():
                return self.auto_rollback(trigger_code="CORRUPTED_ACTIVE_POINTER", detail="Active pointer file missing.")
            try:
                ptr = json.loads(self.pointer_path.read_text(encoding="utf-8"))
            except Exception as exc:
                return self.auto_rollback(trigger_code="CORRUPTED_ACTIVE_POINTER", detail=f"Pointer JSON corrupt: {type(exc).__name__}")

            with self._connect() as conn:
                st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
                active = self._entry_dict(conn, st["active_entry_id"])
            if ptr.get("active_entry_id") != active["model_entry_id"] or ptr.get("artifact_sha256") != active["artifact_sha256"]:
                # Check if active artifact itself is corrupt vs pointer corrupt
                return self.auto_rollback(trigger_code="CORRUPTED_ACTIVE_POINTER", detail="Pointer mismatch vs durable registry state.")

            p = Path(active["artifact_path"])
            if not p.is_file():
                return self.auto_rollback(trigger_code="ARTIFACT_MISSING", detail=f"Missing artifact {p.name}")
            actual_sha = hashlib.sha256(p.read_bytes()).hexdigest()
            if actual_sha != active["artifact_sha256"]:
                return self.auto_rollback(trigger_code="CHECKSUM_MISMATCH", detail=f"expected={active['artifact_sha256']} actual={actual_sha}")
            try:
                P.load_policy_artifact(p, expected_sha256=actual_sha)
            except Exception as exc:
                return self.auto_rollback(trigger_code="LOAD_FAILURE", detail=f"{type(exc).__name__}: {exc}")

            if not verification_passed:
                return self.auto_rollback(trigger_code="VERIFICATION_REGRESSION", detail="Mathematical verification regression observed.")
            if fallback_rate > max_fallback_rate:
                return self.auto_rollback(trigger_code="UNEXPECTED_FALLBACK_REGRESSION", detail=f"fallback_rate={fallback_rate:.3f} > {max_fallback_rate:.3f}")
            if error_rate > max_error_rate:
                return self.auto_rollback(trigger_code="ERROR_RATE_BREACH", detail=f"error_rate={error_rate:.3f} > {max_error_rate:.3f}")
            if (not contended_host) and p95_latency_ms is not None and max_latency_ms is not None and p95_latency_ms > max_latency_ms:
                return self.auto_rollback(trigger_code="LATENCY_BREACH", detail=f"p95_ms={p95_latency_ms:.1f} > {max_latency_ms:.1f}")
        except Exception as exc:
            return self.auto_rollback(trigger_code="LOAD_FAILURE", detail=str(exc))

        return {"rolled_back": False, "healthy": True, "active_entry_id": active["model_entry_id"], "generation": int(st["generation"])}

    def can_delete_artifact(self, artifact_path: Path) -> bool:
        target = str(Path(artifact_path).resolve())
        with self._pin_lock:
            for pin in self._active_pins.values():
                if str(Path(pin["artifact_path"]).resolve()) == target:
                    return False
        # A withdrawn lesson is looked up in every ancestor's file; a missing one counts as withdrawn and rolls back.
        if any(str(Path(e["artifact_path"]).resolve()) == target for e in self.active_lineage()):
            return False
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            protected_ids = {x for x in (st["research_baseline_entry_id"], st["active_entry_id"], st.get("previous_qualified_entry_id"), st.get("shadow_entry_id")) if x}
            for eid in protected_ids:
                row = self._entry_dict(conn, eid)
                if str(Path(row["artifact_path"]).resolve()) == target:
                    return False
        return True

    @contextmanager
    def pin_active_session(
        self,
        *,
        model1_identity: str = "model1-frozen-pin",
        search_engine: str = P.DEFAULT_SEARCH_ENGINE,
        work_units: int = 4096,
        search_budgets: dict[str, Any] | None = None,
        stage_b_progress_window: int = 128,
        student_projection_version: str = "student-construction-bundle/1",
    ) -> Iterator[PinnedModelHandle]:
        """Pin exact active model artifact & cache identity for the full duration of one request (§12 H3)."""
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM registry_state WHERE id = 1").fetchone())
            row = self._entry_dict(conn, st["active_entry_id"])
            gen = int(st["generation"])
        pol = P.load_policy_artifact(row["artifact_path"], expected_sha256=row["artifact_sha256"])
        ident = build_effective_vacl_cache_identity(
            model1_identity=model1_identity,
            model2_policy=pol,
            search_engine=search_engine,
            work_units=work_units,
            search_budgets=search_budgets,
            stage_b_progress_window=stage_b_progress_window,
            student_projection_version=student_projection_version,
        )
        pin_id = f"pin_{uuid.uuid4().hex[:14]}"
        handle = PinnedModelHandle(
            session_pin_id=pin_id,
            model_id=row["model_id"],
            model_version=row["model_version"],
            generation=gen,
            artifact_path=row["artifact_path"],
            artifact_sha256=row["artifact_sha256"],
            weights_sha256=row["weights_sha256"],
            normalization_sha256=row["normalization_sha256"],
            policy=pol,
            cache_identity=ident.digest(),
        )
        with self._pin_lock:
            self._active_pins[pin_id] = {"artifact_path": row["artifact_path"], "entry_id": row["model_entry_id"]}
        try:
            yield handle
        finally:
            with self._pin_lock:
                self._active_pins.pop(pin_id, None)
