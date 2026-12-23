# -*- coding: utf-8 -*-
"""Automatic VACL Data Curation, Deduplication, Poisoning Controls, Privacy & Immutable Snapshots (Workstream E)."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any
import uuid

from .. import policy as P
from .schema import (
    AUTHORIZED_TRAINING_ROLES,
    LearningEligibilityReceipt,
    PreferenceSampleRecord,
    RawFeedbackEvent,
    TrainingSnapshotManifest,
    VerifiedCorrectionRecord,
    canonical_sha256,
    contains_pii,
    normalize_vi_text_key,
    verify_server_receipt,
)


class VACLCuratorStore:
    """Durable SQLite store managing immutable feedback records, quarantine, protection & snapshots.

    Every submission is kept with its own verdict. Which samples count is derived from the feedback that still stands
    (`_settle_samples`), so one teacher can neither shadow nor silence another, and a withdrawal undoes its effects.
    """

    def __init__(
        self,
        db_path: Path,
        *,
        protected_case_ids: set[str] | frozenset[str] = frozenset(),
        protected_text_hashes: set[str] | frozenset[str] = frozenset(),
        protected_group_keys: set[str] | frozenset[str] = frozenset(),
        max_submissions_per_source_window: int = 25,
        max_events_per_source_window: int = 250,
        submission_window_hours: float = 24.0,
        max_source_share_in_snapshot: float = 0.50,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.protected_case_ids = set(protected_case_ids)
        self.protected_text_hashes = set(protected_text_hashes)
        self.protected_group_keys = set(protected_group_keys)
        self.max_submissions_per_source_window = int(max_submissions_per_source_window)
        self.max_events_per_source_window = int(max_events_per_source_window)
        self.submission_window_hours = float(submission_window_hours)
        self.max_source_share_in_snapshot = float(max_source_share_in_snapshot)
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
                CREATE TABLE IF NOT EXISTS raw_feedback_events (
                    feedback_id TEXT PRIMARY KEY,
                    problem_id TEXT NOT NULL,
                    revision_id TEXT NOT NULL,
                    problem_group_key TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    actor_digest TEXT NOT NULL,
                    source_kind TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    normalized_submission_sha256 TEXT NOT NULL,
                    normalized_text TEXT NOT NULL,
                    training_permission INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS verified_correction_records (
                    verification_id TEXT PRIMARY KEY,
                    feedback_id TEXT NOT NULL,
                    problem_group_key TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    failure_attribution TEXT NOT NULL,
                    server_receipt_sig TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    verified_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS eligibility_receipts (
                    receipt_id TEXT PRIMARY KEY,
                    feedback_id TEXT NOT NULL,
                    verification_id TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    eligible INTEGER NOT NULL,
                    eligibility_status TEXT NOT NULL,
                    exclusion_reason TEXT,
                    server_receipt_sig TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    decided_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS preference_samples (
                    sample_id TEXT PRIMARY KEY,
                    feedback_id TEXT NOT NULL,
                    problem_id TEXT NOT NULL,
                    problem_group_key TEXT NOT NULL,
                    structural_family TEXT NOT NULL,
                    state_sig TEXT NOT NULL,
                    preferred_action_id TEXT NOT NULL,
                    comparison_action_id TEXT NOT NULL,
                    canonical_action_key TEXT NOT NULL,
                    preference_semantic TEXT NOT NULL,
                    source_actor_digest TEXT NOT NULL,
                    training_permission INTEGER NOT NULL,
                    curation_status TEXT NOT NULL,
                    exclusion_reason TEXT,
                    payload_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS negative_fixtures (
                    fixture_id TEXT PRIMARY KEY,
                    feedback_id TEXT NOT NULL,
                    problem_group_key TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS quarantined_records (
                    quarantine_id TEXT PRIMARY KEY,
                    feedback_id TEXT,
                    reason_code TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS live_edit_sources (
                    feedback_id TEXT PRIMARY KEY,
                    problem_text TEXT NOT NULL,
                    step_text TEXT NOT NULL,
                    extraction_status TEXT NOT NULL,
                    extraction_detail TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS training_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    dataset_sha256 TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS ix_verified_feedback ON verified_correction_records (feedback_id);
                CREATE INDEX IF NOT EXISTS ix_receipts_feedback ON eligibility_receipts (feedback_id);
                CREATE INDEX IF NOT EXISTS ix_samples_feedback ON preference_samples (feedback_id);
                CREATE INDEX IF NOT EXISTS ix_samples_group ON preference_samples (problem_group_key);
                """
            )
            conn.commit()

    def _over_limit(self, conn: sqlite3.Connection, actor_digest: str, *, eligible: bool) -> str | None:
        """Why one source must wait: too much accepted feedback that still stands, or too many events of any kind."""
        since = (datetime.now(timezone.utc) - timedelta(hours=self.submission_window_hours)).isoformat()
        events, standing = conn.execute(
            """
            SELECT COUNT(*), COUNT(DISTINCT CASE WHEN e.eligible = 1 THEN r.normalized_submission_sha256 END)
            FROM raw_feedback_events r LEFT JOIN eligibility_receipts e ON e.feedback_id = r.feedback_id
            WHERE r.actor_digest = ? AND r.created_at_utc >= ?
            """,
            (actor_digest, since),
        ).fetchone()
        if events >= self.max_events_per_source_window:
            return f"actor_events={events}"
        if eligible and standing >= self.max_submissions_per_source_window:
            return f"actor_submissions={standing}"
        return None

    def is_protected_problem(self, *, problem_id: str, problem_text: str, problem_group_key: str) -> str | None:
        if problem_id in self.protected_case_ids:
            return "PROTECTED_CASE_ID"
        if problem_group_key in self.protected_group_keys:
            return "PROTECTED_STRUCTURAL_GROUP"
        norm = " ".join((problem_text or "").split()).strip().lower()
        if norm:
            h = canonical_sha256(norm)
            # Check raw text sha256 match
            import hashlib
            raw_h = hashlib.sha256(norm.encode("utf-8")).hexdigest()
            if raw_h in self.protected_text_hashes or h in self.protected_text_hashes:
                return "PROTECTED_HOLDOUT_TEXT_HASH"
        return None

    def _quarantine(self, conn: sqlite3.Connection, *, feedback_id: str | None, reason_code: str, detail: str, payload: Any) -> dict[str, Any]:
        qid = f"quar_{uuid.uuid4().hex[:14]}"
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT INTO quarantined_records (quarantine_id, feedback_id, reason_code, detail, payload_json, created_at_utc) VALUES (?, ?, ?, ?, ?, ?)",
            (qid, feedback_id, reason_code, detail, json.dumps(payload, ensure_ascii=False), now),
        )
        return {"status": reason_code, "quarantine_id": qid, "detail": detail}

    def ingest_feedback_and_samples(
        self,
        *,
        raw_event: RawFeedbackEvent,
        verified_record: VerifiedCorrectionRecord,
        eligibility_receipt: LearningEligibilityReceipt,
        preference_samples: list[PreferenceSampleRecord],
        negative_fixtures: list[dict[str, Any]] | None = None,
        problem_text: str = "",
        raw_extra_payload: dict[str, Any] | None = None,
        live_source: tuple[str, str] | None = None,
    ) -> dict[str, Any]:
        """Validate receipts, guard poisoning/privacy/protected data, and store atomically.

        `live_source` is the problem text and the plan's own step text of a live edit; they wait here, in the same
        transaction, until the next training cycle extracts its samples.
        """
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            # 0. Defense-in-depth Teacher/Admin-only RBAC guard (student & unauthorized roles quarantined before any write)
            role_norm = str(raw_event.actor_role or "").strip().lower()
            src_norm = str(raw_event.source_kind or "").strip().lower()
            if role_norm in ("student", "student_proposal") or src_norm == "student_proposal":
                q = self._quarantine(
                    conn,
                    feedback_id=raw_event.feedback_id,
                    reason_code="STUDENT_TRAINING_DISABLED",
                    detail=f"Runtime student training/proposal disabled (role={raw_event.actor_role!r}, source={raw_event.source_kind!r})",
                    payload={"feedback_id": raw_event.feedback_id, "actor_role": raw_event.actor_role},
                )
                conn.commit()
                return {"accepted": False, "curation_status": "NOT_TRAINING_ELIGIBLE", "reason": "STUDENT_TRAINING_DISABLED", "quarantine": q}
            if role_norm not in AUTHORIZED_TRAINING_ROLES:
                q = self._quarantine(
                    conn,
                    feedback_id=raw_event.feedback_id,
                    reason_code="UNAUTHORIZED_TRAINING_ROLE",
                    detail=f"Actor role {raw_event.actor_role!r} not in AUTHORIZED_TRAINING_ROLES",
                    payload={"feedback_id": raw_event.feedback_id, "actor_role": raw_event.actor_role},
                )
                conn.commit()
                return {"accepted": False, "curation_status": "NOT_TRAINING_ELIGIBLE", "reason": "UNAUTHORIZED_TRAINING_ROLE", "quarantine": q}

            # 1. PII & permission safety check
            has_pii, pii_reasons = contains_pii({
                "instruction": raw_event.proposed_instruction,
                "extra": raw_extra_payload or {},
            })
            if has_pii:
                q = self._quarantine(conn, feedback_id=raw_event.feedback_id, reason_code="PRIVACY_PII_REJECTED", detail=",".join(pii_reasons), payload={"feedback_id": raw_event.feedback_id})
                conn.commit()
                return {"accepted": False, "curation_status": "NOT_TRAINING_ELIGIBLE", "reason": "PRIVACY_PII_REJECTED", "quarantine": q}

            # 2. Validate server-issued cryptographic receipts (reject forged receipts / forged features!)
            if not verify_server_receipt(verified_record.signing_payload(), verified_record.server_receipt_sig):
                q = self._quarantine(conn, feedback_id=raw_event.feedback_id, reason_code="FORGED_VERIFICATION_RECEIPT", detail="Verification signature invalid", payload={"verification_id": verified_record.verification_id})
                conn.commit()
                return {"accepted": False, "curation_status": "CONFLICT_QUARANTINED", "reason": "FORGED_VERIFICATION_RECEIPT", "quarantine": q}
            if not verify_server_receipt(eligibility_receipt.signing_payload(), eligibility_receipt.server_receipt_sig):
                q = self._quarantine(conn, feedback_id=raw_event.feedback_id, reason_code="FORGED_ELIGIBILITY_RECEIPT", detail="Eligibility signature invalid", payload={"receipt_id": eligibility_receipt.receipt_id})
                conn.commit()
                return {"accepted": False, "curation_status": "CONFLICT_QUARANTINED", "reason": "FORGED_ELIGIBILITY_RECEIPT", "quarantine": q}

            # 3. Protected evaluation exclusion (§9 E5)
            prot = self.is_protected_problem(
                problem_id=raw_event.problem_id,
                problem_text=problem_text,
                problem_group_key=raw_event.problem_group_key,
            )
            if prot is not None:
                q = self._quarantine(conn, feedback_id=raw_event.feedback_id, reason_code="PROTECTED_EVALUATION_EXCLUDED", detail=prot, payload={"problem_id": raw_event.problem_id, "group": raw_event.problem_group_key})
                conn.commit()
                return {"accepted": False, "curation_status": "NOT_TRAINING_ELIGIBLE", "reason": prot, "quarantine": q}

            # 4. The same submission delivered twice is one submission
            if conn.execute("SELECT 1 FROM raw_feedback_events WHERE feedback_id = ?", (raw_event.feedback_id,)).fetchone():
                return {"accepted": False, "curation_status": "DUPLICATE_FEEDBACK", "reason": "DUPLICATE_FEEDBACK"}

            # 5. Rate limit per actor digest
            usable = eligibility_receipt.eligible and eligibility_receipt.preference_training_eligible
            over_limit = self._over_limit(conn, raw_event.actor_digest, eligible=usable)
            if over_limit is not None:  # one note per source, renewed: whoever floods the store must not fill it with notes either
                conn.execute(
                    "INSERT OR REPLACE INTO quarantined_records (quarantine_id, feedback_id, reason_code, detail, payload_json, created_at_utc) VALUES (?, ?, 'RATE_LIMIT_EXCEEDED', ?, ?, ?)",
                    (f"quar_rate_{raw_event.actor_digest}", raw_event.feedback_id, over_limit, json.dumps({"actor_digest": raw_event.actor_digest}), now),
                )
                conn.commit()
                return {"accepted": False, "curation_status": "NOT_TRAINING_ELIGIBLE", "reason": "RATE_LIMIT_EXCEEDED"}

            # Insert immutable raw + verified + eligibility logs. The signed receipt in `payload_json` never changes; the
            # columns beside it carry the current state.
            conn.execute(
                "INSERT INTO raw_feedback_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    raw_event.feedback_id,
                    raw_event.problem_id,
                    raw_event.revision_id,
                    raw_event.problem_group_key,
                    raw_event.actor_role,
                    raw_event.actor_digest,
                    raw_event.source_kind,
                    raw_event.step_id,
                    raw_event.normalized_submission_sha256,
                    normalize_vi_text_key(raw_event.proposed_instruction),
                    1 if raw_event.training_permission else 0,
                    json.dumps(raw_event.to_dict(), ensure_ascii=False),
                    raw_event.created_at_utc,
                ),
            )
            conn.execute(
                "INSERT OR IGNORE INTO verified_correction_records VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    verified_record.verification_id,
                    verified_record.feedback_id,
                    verified_record.problem_group_key,
                    verified_record.classification,
                    verified_record.failure_attribution,
                    verified_record.server_receipt_sig,
                    json.dumps(verified_record.to_dict(), ensure_ascii=False),
                    verified_record.verified_at_utc,
                ),
            )
            conn.execute(
                "INSERT OR IGNORE INTO eligibility_receipts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    eligibility_receipt.receipt_id,
                    eligibility_receipt.feedback_id,
                    eligibility_receipt.verification_id,
                    eligibility_receipt.classification,
                    1 if usable else 0,
                    eligibility_receipt.eligibility_status,
                    eligibility_receipt.exclusion_reason,
                    eligibility_receipt.server_receipt_sig,
                    json.dumps(eligibility_receipt.to_dict(), ensure_ascii=False),
                    eligibility_receipt.decided_at_utc,
                ),
            )

            for nf in (negative_fixtures or ()):
                conn.execute(
                    "INSERT OR IGNORE INTO negative_fixtures VALUES (?, ?, ?, ?, ?)",
                    (nf["fixture_id"], raw_event.feedback_id, raw_event.problem_group_key, json.dumps(nf, ensure_ascii=False), now),
                )

            if live_source is not None:
                conn.execute(
                    "INSERT INTO live_edit_sources VALUES (?, ?, ?, 'PENDING', '')", (raw_event.feedback_id, *live_source)
                )

            quarantined_ids = self._store_samples(conn, preference_samples)
            current = self._sample_states(conn, raw_event.feedback_id)
            conn.commit()
            admitted_ids = [sample_id for sample_id, status in current.items() if status == "ELIGIBLE"]
            status = (
                "ELIGIBLE_ADMITTED"
                if admitted_ids
                else "CONFLICT_QUARANTINED"
                if quarantined_ids or "CONFLICT_QUARANTINED" in current.values()
                else "DUPLICATE_FEEDBACK"
                if "DUPLICATE_FEEDBACK" in current.values()
                else "NEGATIVE_FIXTURE_ONLY"
                if negative_fixtures
                else verified_record.classification
            )
            return {
                "accepted": bool(admitted_ids),
                "curation_status": status,
                "admitted_sample_ids": admitted_ids,
                "quarantined_ids": quarantined_ids,
            }

    def _sample_states(self, conn: sqlite3.Connection, feedback_id: str) -> dict[str, str]:
        return {
            str(row[0]): str(row[1])
            for row in conn.execute(
                "SELECT sample_id, curation_status FROM preference_samples WHERE feedback_id = ? ORDER BY rowid", (feedback_id,)
            )
        }

    def _settle_samples(self, conn: sqlite3.Connection, groups: set[str]) -> None:
        """Derive which samples of these problems count from the feedback that still stands: one per action pair, none
        while two contradict."""
        rows = [
            row
            for group in sorted(groups)
            for row in conn.execute(
                """
                SELECT s.sample_id, s.feedback_id, s.problem_group_key, s.state_sig, s.preferred_action_id, s.comparison_action_id,
                       s.curation_status, e.eligible, e.exclusion_reason
                FROM preference_samples s JOIN eligibility_receipts e ON e.feedback_id = s.feedback_id
                WHERE s.problem_group_key = ? ORDER BY s.rowid
                """,
                (group,),
            )
        ]
        first: dict[tuple[str, ...], str] = {}
        for row in rows:
            if row["eligible"]:
                first.setdefault(tuple(row)[2:6], row["sample_id"])
        for row in rows:
            group, state, preferred, comparison = tuple(row)[2:6]
            opposite = first.get((group, state, comparison, preferred))
            holder = first.get((group, state, preferred, comparison))
            if not row["eligible"]:
                status, reason = "INELIGIBLE", row["exclusion_reason"]
            elif opposite is not None:
                status, reason = "CONFLICT_QUARANTINED", f"CONFLICT_WITH:{opposite}"
            elif holder != row["sample_id"]:
                status, reason = "DUPLICATE_FEEDBACK", f"DUPLICATE_OF:{holder}"
            else:
                status, reason = "ELIGIBLE", None
            if status == row["curation_status"]:
                continue
            conn.execute(
                "UPDATE preference_samples SET curation_status = ?, exclusion_reason = ? WHERE sample_id = ?",
                (status, reason, row["sample_id"]),
            )
            if status == "CONFLICT_QUARANTINED":
                self._quarantine(
                    conn,
                    feedback_id=row["feedback_id"],
                    reason_code=status,
                    detail=f"Contradicts sample {opposite} on the same (state_sig, action_pair)",
                    payload={"sample_id": row["sample_id"], "conflicting_sample_id": opposite},
                )

    def withdraw_feedback(self, reasons: dict[str, str]) -> int:
        """Take submissions out, each for its own reason: their samples, the conflicts and duplicates they caused, and
        their stored problem texts. Returns how many were found."""
        found, groups = 0, set()
        with self._connect() as conn:
            for feedback_id, reason in reasons.items():
                found += conn.execute(
                    "UPDATE eligibility_receipts SET eligible = 0, eligibility_status = 'INELIGIBLE', exclusion_reason = ? WHERE feedback_id = ?",
                    (reason, feedback_id),
                ).rowcount
                conn.execute(
                    "UPDATE live_edit_sources SET problem_text = '', extraction_status = 'WITHDRAWN', extraction_detail = ? WHERE feedback_id = ?",
                    (reason, feedback_id),
                )
                groups.update(
                    row[0]
                    for row in conn.execute("SELECT problem_group_key FROM preference_samples WHERE feedback_id = ?", (feedback_id,))
                )
            self._settle_samples(conn, groups)
            conn.commit()
        return found

    def standing_feedback(self) -> list[tuple[str, str, str]]:
        """Feedback that training may still use: (feedback_id, source_kind, actor_digest)."""
        with self._connect() as conn:
            return [
                tuple(row)
                for row in conn.execute(
                    "SELECT r.feedback_id, r.source_kind, r.actor_digest FROM raw_feedback_events r "
                    "JOIN eligibility_receipts e ON e.feedback_id = r.feedback_id WHERE e.eligible = 1 ORDER BY r.rowid"
                )
            ]

    def _store_samples(self, conn: sqlite3.Connection, preference_samples: list[PreferenceSampleRecord]) -> list[str]:
        """Store verified samples and settle which ones count; returns the quarantine ids of malformed ones."""
        quarantined_ids: list[str] = []
        for ps in preference_samples:
            # Reject schema mismatch or tampered feature length / non-finite numbers
            if ps.feature_schema != P.POLICY_FEATURE_SCHEMA_V5 or len(ps.preferred_features_98) != 98 or len(ps.comparison_features_98) != 98 or not ps.training_permission:
                q = self._quarantine(conn, feedback_id=ps.feedback_id, reason_code="SCHEMA_OR_PERMISSION_REJECTED", detail=f"schema={ps.feature_schema}, perm={ps.training_permission}", payload={"sample_id": ps.sample_id})
                quarantined_ids.append(q["quarantine_id"])
                continue

            canon_act_key = canonical_sha256({
                "group": ps.problem_group_key,
                "state": ps.state_sig,
                "pref": ps.preferred_action_id,
                "comp": ps.comparison_action_id,
            })[:24]
            conn.execute(
                "INSERT INTO preference_samples VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    ps.sample_id,
                    ps.feedback_id,
                    ps.problem_id,
                    ps.problem_group_key,
                    ps.structural_family,
                    ps.state_sig,
                    ps.preferred_action_id,
                    ps.comparison_action_id,
                    canon_act_key,
                    ps.preference_semantic,
                    ps.source_actor_digest,
                    1 if ps.training_permission else 0,
                    "INELIGIBLE",
                    None,
                    json.dumps(ps.to_dict(), ensure_ascii=False),
                    ps.created_at_utc,
                ),
            )
        self._settle_samples(conn, {ps.problem_group_key for ps in preference_samples})
        return quarantined_ids

    def pending_live_edits(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(row) for row in conn.execute(
                """
                SELECT s.feedback_id, s.problem_text, s.step_text, s.extraction_detail, r.problem_id, r.step_id, r.actor_role, r.actor_digest,
                       r.payload_json AS raw_payload, v.verification_id, e.receipt_id
                FROM live_edit_sources s
                JOIN raw_feedback_events r ON r.feedback_id = s.feedback_id
                JOIN verified_correction_records v ON v.feedback_id = s.feedback_id
                JOIN eligibility_receipts e ON e.feedback_id = s.feedback_id
                WHERE s.extraction_status = 'PENDING' AND e.eligible = 1 AND e.eligibility_status = 'ELIGIBLE'
                ORDER BY r.created_at_utc, s.feedback_id
                """
            ).fetchall()]

    def postpone_live_edit(self, feedback_id: str, detail: str) -> None:
        """Keep a queued edit whose extraction failed for the next cycle."""
        with self._connect() as conn:
            conn.execute("UPDATE live_edit_sources SET extraction_detail = ? WHERE feedback_id = ? AND extraction_status = 'PENDING'", (detail, feedback_id))
            conn.commit()

    def settle_live_edit(self, feedback_id: str, samples: list[PreferenceSampleRecord], detail: str) -> bool:
        """Close a queued live edit and drop its problem text; samples are kept only while the feedback is still eligible."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM eligibility_receipts WHERE feedback_id = ? AND eligible = 1 AND eligibility_status = 'ELIGIBLE'",
                (feedback_id,),
            ).fetchone()
            if row is None:
                return False
            self._store_samples(conn, samples)
            stored = bool(self._sample_states(conn, feedback_id))
            conn.execute(
                "UPDATE live_edit_sources SET problem_text = '', extraction_status = ?, extraction_detail = ? WHERE feedback_id = ?",
                ("EXTRACTED" if stored else "DIAGNOSTIC_ONLY", detail, feedback_id),
            )
            conn.commit()
        return stored

    def list_eligible_samples(self) -> list[PreferenceSampleRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM preference_samples WHERE curation_status = 'ELIGIBLE' AND training_permission = 1 ORDER BY created_at_utc, sample_id"
            ).fetchall()
        out: list[PreferenceSampleRecord] = []
        for r in rows:
            d = json.loads(r[0])
            d["feature_names"] = tuple(d["feature_names"])
            d["preferred_features_98"] = tuple(d["preferred_features_98"])
            d["comparison_features_98"] = tuple(d["comparison_features_98"])
            d["preferred_features_v5_161"] = tuple(d["preferred_features_v5_161"])
            d["comparison_features_v5_161"] = tuple(d["comparison_features_v5_161"])
            out.append(PreferenceSampleRecord(**d))
        return out

    def eligible_pool_summary(self) -> dict[str, Any]:
        samples = self.list_eligible_samples()
        groups = sorted({s.problem_group_key for s in samples})
        families = sorted({s.structural_family for s in samples})
        actors = sorted({s.source_actor_digest for s in samples})
        with self._connect() as conn:
            total_raw = int(conn.execute("SELECT COUNT(*) FROM raw_feedback_events").fetchone()[0])
            total_quar = int(conn.execute("SELECT COUNT(*) FROM quarantined_records").fetchone()[0])
            total_neg = int(conn.execute("SELECT COUNT(*) FROM negative_fixtures").fetchone()[0])
        return {
            "eligible_samples": len(samples),
            "unique_problem_groups": len(groups),
            "unique_families": len(families),
            "unique_sources": len(actors),
            "families": families,
            "groups": groups,
            "total_raw_events": total_raw,
            "quarantined_count": total_quar,
            "negative_fixtures_count": total_neg,
        }

    def create_training_snapshot(
        self,
        *,
        parent_model_id: str,
        parent_weights_sha256: str,
        normalization_sha256: str,
        historical_replay_source_ref: str,
        historical_replay_sha256: str,
        historical_replay_group_count: int,
        training_config: dict[str, Any],
        enforce_source_cap: bool = True,
    ) -> TrainingSnapshotManifest:
        """Create an immutable training snapshot referencing eligible samples & bounded replay without duplicating replay data."""
        samples = self.list_eligible_samples()
        # Apply per-source cap when multiple sources exist so one actor cannot hijack training (§9 E3)
        by_actor: dict[str, int] = {}
        kept: list[PreferenceSampleRecord] = []
        excluded: dict[str, str] = {}
        unique_actors = {s.source_actor_digest for s in samples}
        max_per_actor = max(3, int(len(samples) * self.max_source_share_in_snapshot)) if (enforce_source_cap and len(unique_actors) >= 3) else len(samples) + 1
        for s in samples:
            c = by_actor.get(s.source_actor_digest, 0)
            if c >= max_per_actor:
                excluded[s.sample_id] = "PER_SOURCE_CONTRIBUTION_CAP"
                continue
            by_actor[s.source_actor_digest] = c + 1
            kept.append(s)

        sample_ids = tuple(s.sample_id for s in kept)
        fb_ids = tuple(sorted({s.feedback_id for s in kept}))
        groups = tuple(sorted({s.problem_group_key for s in kept}))
        families = tuple(sorted({s.structural_family for s in kept}))

        dataset_payload = {
            "sample_ids": list(sample_ids),
            "replay_sha256": historical_replay_sha256,
            "replay_groups": historical_replay_group_count,
            "normalization_sha256": normalization_sha256,
            "parent_weights_sha256": parent_weights_sha256,
        }
        ds_sha = canonical_sha256(dataset_payload)
        snap = TrainingSnapshotManifest(
            snapshot_id=f"snap_{ds_sha[:16]}",
            dataset_sha256=ds_sha,
            eligible_sample_ids=sample_ids,
            eligible_feedback_ids=fb_ids,
            unique_problem_groups=groups,
            unique_families=families,
            historical_replay_source_ref=historical_replay_source_ref,
            historical_replay_sha256=historical_replay_sha256,
            historical_replay_group_count=historical_replay_group_count,
            excluded_record_reasons=excluded,
            feature_schema=P.POLICY_FEATURE_SCHEMA_V5,
            normalization_sha256=normalization_sha256,
            parent_model_id=parent_model_id,
            parent_weights_sha256=parent_weights_sha256,
            training_config=dict(training_config),
            data_use_provenance={
                "all_samples_permission_verified": all(s.training_permission for s in kept),
                "protected_evaluation_excluded": True,
                "manual_admin_approval_bypassed_by_design": True,
            },
            created_at_utc=datetime.now(timezone.utc).isoformat(),
        )
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO training_snapshots VALUES (?, ?, ?, ?)",
                (snap.snapshot_id, snap.dataset_sha256, json.dumps(snap.to_dict(), ensure_ascii=False), snap.created_at_utc),
            )
            conn.commit()
        return snap

    def get_snapshot(self, snapshot_id: str) -> TrainingSnapshotManifest | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM training_snapshots WHERE snapshot_id = ?", (snapshot_id,)).fetchone()
        if row is None:
            return None
        d = json.loads(row[0])
        for tk in ("eligible_sample_ids", "eligible_feedback_ids", "unique_problem_groups", "unique_families"):
            d[tk] = tuple(d[tk])
        return TrainingSnapshotManifest(**d)

    def get_samples_by_ids(self, sample_ids: tuple[str, ...] | list[str]) -> list[PreferenceSampleRecord]:
        id_set = set(sample_ids)
        return [s for s in self.list_eligible_samples() if s.sample_id in id_set]
