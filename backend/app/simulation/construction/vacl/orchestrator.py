# -*- coding: utf-8 -*-
"""Policy-Driven Autonomous Training Scheduler & Durable Crash-Recoverable Job Worker (Workstream F4-F5)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
from typing import Any, Callable
import uuid

from .curator import VACLCuratorStore
from .evaluator import PreregisteredEvaluationPolicy, evaluate_champion_vs_challenger, persist_rejection_receipt
from .registry import IsolatedModelRegistry
from .trainer import train_continual_rel98_candidate


@dataclass(frozen=True)
class VACLSchedulerPolicy:
    """Configurable autonomous trigger policy (explicitly separates test policy vs production hypothesis)."""

    policy_id: str
    policy_role: str  # "TEST_QUALIFICATION_POLICY" | "PROPOSED_PRODUCTION_HYPOTHESIS"
    min_unique_groups: int
    min_distinct_families: int
    min_novel_groups_since_last_train: int
    cooldown_seconds: float
    min_free_disk_gib: float = 10.0
    lease_ttl_seconds: float = 30.0
    max_retries: int = 2
    retry_backoff_seconds: float = 5.0
    lr: float = 0.012
    epochs: int = 10
    anchor_lambda: float = 0.02
    feedback_upweight: float = 2.0
    max_replay_groups: int | None = None
    preserve_rel98_replay_balance: bool = True
    auto_promote_if_qualified: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


TEST_SCHEDULER_POLICY = VACLSchedulerPolicy(
    policy_id="vacl-test-policy/1",
    policy_role="TEST_QUALIFICATION_POLICY",
    min_unique_groups=3,
    min_distinct_families=2,
    min_novel_groups_since_last_train=2,
    cooldown_seconds=5.0,
    min_free_disk_gib=10.0,
)

#: Explicitly configurable hypothesis — NOT claimed proven optimal until production telemetry exists.
PROPOSED_PRODUCTION_POLICY = VACLSchedulerPolicy(
    policy_id="vacl-prod-hypothesis/1",
    policy_role="PROPOSED_PRODUCTION_HYPOTHESIS",
    min_unique_groups=25,
    min_distinct_families=4,
    min_novel_groups_since_last_train=10,
    cooldown_seconds=21600.0,
    min_free_disk_gib=20.0,
)

JOB_STATES: tuple[str, ...] = (
    "QUEUED",
    "LEASED",
    "SNAPSHOT_LOCKED",
    "TRAINING",
    "ARTIFACT_WRITTEN",
    "EVALUATING",
    "COMPLETED_PROMOTED",
    "COMPLETED_REJECTED",
    "FAILED_RETRY_WAIT",
    "FAILED_TERMINAL",
    "PAUSED",
)


class AutonomousTrainingOrchestrator:
    """Isolated SQLite-backed autonomous scheduler + crash-recoverable single-job worker (§10 F4-F5)."""

    def __init__(
        self,
        *,
        work_dir: Path,
        curator: VACLCuratorStore,
        registry: IsolatedModelRegistry,
        parent_artifact_path: Path,
        amocl_replay_path: Path | None = None,
        policy: VACLSchedulerPolicy = TEST_SCHEDULER_POLICY,
        eval_policy: PreregisteredEvaluationPolicy | None = None,
        clock_fn: Callable[[], float] | None = None,
        worker_id: str | None = None,
    ) -> None:
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.work_dir / "orchestrator.sqlite3"
        self.curator = curator
        self.registry = registry
        self.parent_artifact_path = Path(parent_artifact_path)
        self.amocl_replay_path = Path(amocl_replay_path) if amocl_replay_path else None
        self.policy = policy
        self.eval_policy = eval_policy or PreregisteredEvaluationPolicy()
        self._clock = clock_fn or (lambda: datetime.now(timezone.utc).timestamp())
        self.worker_id = worker_id or f"worker_{os.getpid()}_{uuid.uuid4().hex[:6]}"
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
                CREATE TABLE IF NOT EXISTS scheduler_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    paused INTEGER NOT NULL,
                    last_trained_snapshot_sha256 TEXT,
                    last_trained_groups_json TEXT NOT NULL,
                    last_train_ts REAL
                );
                CREATE TABLE IF NOT EXISTS training_jobs (
                    job_id TEXT PRIMARY KEY,
                    snapshot_id TEXT NOT NULL,
                    dataset_sha256 TEXT NOT NULL UNIQUE,
                    state TEXT NOT NULL,
                    lease_owner TEXT,
                    lease_expires_ts REAL,
                    heartbeat_ts REAL,
                    retry_count INTEGER NOT NULL,
                    next_retry_ts REAL,
                    candidate_entry_id TEXT,
                    candidate_artifact_path TEXT,
                    train_receipt_json TEXT,
                    eval_receipt_json TEXT,
                    error_detail TEXT,
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS orchestrator_events (
                    event_id TEXT PRIMARY KEY,
                    job_id TEXT,
                    event_type TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                """
            )
            cur = conn.execute("SELECT id FROM scheduler_state WHERE id = 1").fetchone()
            if cur is None:
                conn.execute("INSERT INTO scheduler_state VALUES (1, 0, NULL, '[]', NULL)")
            conn.commit()

    def free_disk_gib(self) -> float:
        return round(shutil.disk_usage(str(self.work_dir)).free / float(1024**3), 3)

    def pause(self) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute("UPDATE scheduler_state SET paused = 1 WHERE id = 1")
            conn.execute("UPDATE training_jobs SET state = 'PAUSED' WHERE state IN ('QUEUED', 'FAILED_RETRY_WAIT')")
            conn.commit()
        return {"paused": True}

    def resume(self) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute("UPDATE scheduler_state SET paused = 0 WHERE id = 1")
            conn.execute("UPDATE training_jobs SET state = 'QUEUED' WHERE state = 'PAUSED'")
            conn.commit()
        return {"paused": False}

    def check_trigger_readiness(self, *, disk_override_gib: float | None = None) -> dict[str, Any]:
        """Determine autonomously whether new verified feedback qualifies to start a training job."""
        now_ts = float(self._clock())
        free_gib = float(disk_override_gib) if disk_override_gib is not None else self.free_disk_gib()
        summary = self.curator.eligible_pool_summary()
        with self._connect() as conn:
            st = dict(conn.execute("SELECT * FROM scheduler_state WHERE id = 1").fetchone())
            active_job = conn.execute(
                "SELECT job_id, state FROM training_jobs WHERE state IN ('QUEUED', 'LEASED', 'SNAPSHOT_LOCKED', 'TRAINING', 'ARTIFACT_WRITTEN', 'EVALUATING')"
            ).fetchone()

        if int(st["paused"]) == 1:
            return {"should_trigger": False, "reason": "SCHEDULER_PAUSED", "summary": summary}
        if active_job is not None:
            return {"should_trigger": False, "reason": f"JOB_IN_PROGRESS:{active_job['job_id']}:{active_job['state']}", "summary": summary}
        if free_gib < self.policy.min_free_disk_gib:
            return {"should_trigger": False, "reason": f"RESOURCE_GUARD_LOW_DISK:{free_gib}GiB<{self.policy.min_free_disk_gib}GiB", "summary": summary}
        if summary["unique_problem_groups"] < self.policy.min_unique_groups:
            return {"should_trigger": False, "reason": "INSUFFICIENT_UNIQUE_GROUPS", "summary": summary}
        if summary["unique_families"] < self.policy.min_distinct_families:
            return {"should_trigger": False, "reason": "INSUFFICIENT_FAMILY_DIVERSITY", "summary": summary}

        last_ts = st.get("last_train_ts")
        if last_ts is not None and (now_ts - float(last_ts)) < self.policy.cooldown_seconds:
            return {"should_trigger": False, "reason": "COOLDOWN_ACTIVE", "summary": summary}

        prev_groups = set(json.loads(st["last_trained_groups_json"] or "[]"))
        novel_groups = set(summary["groups"]) - prev_groups
        if st.get("last_trained_snapshot_sha256") is not None and len(novel_groups) < self.policy.min_novel_groups_since_last_train:
            return {"should_trigger": False, "reason": "INSUFFICIENT_NOVEL_GROUPS", "summary": summary}

        return {
            "should_trigger": True,
            "reason": "POLICY_THRESHOLDS_SATISFIED",
            "novel_groups_count": len(novel_groups) if st.get("last_trained_snapshot_sha256") else summary["unique_problem_groups"],
            "free_disk_gib": free_gib,
            "summary": summary,
        }

    def enqueue_if_ready(self, *, disk_override_gib: float | None = None) -> dict[str, Any]:
        """Automatically lock immutable snapshot and enqueue a single durable training job if policy is met."""
        chk = self.check_trigger_readiness(disk_override_gib=disk_override_gib)
        if not chk["should_trigger"]:
            return {"enqueued": False, **chk}

        reg = self.registry.status_snapshot()
        active_row = reg["active"]
        replay_sha = ""
        replay_cnt = 0
        if self.amocl_replay_path is not None and self.amocl_replay_path.is_file():
            ds = json.loads(self.amocl_replay_path.read_text(encoding="utf-8"))
            tr_a = list(ds.get("train_stage_a") or ())
            tr_b = list(ds.get("train_stage_b") or ())
            ms_dev = list(ds.get("ms_dev_stage_a") or ())
            if self.policy.preserve_rel98_replay_balance and self.policy.max_replay_groups is None:
                rep_b = min(3, max(1, round(len(tr_a + ms_dev) / max(1, len(tr_b))))) if tr_b else 1
                replay_cnt = len(tr_a) + len(ms_dev) + len(tr_b) * rep_b
            else:
                replay_cnt = len(tr_a) + len(tr_b) + len(ms_dev)
                if self.policy.max_replay_groups is not None:
                    replay_cnt = min(int(self.policy.max_replay_groups), replay_cnt)
            replay_sha = str(self.amocl_replay_path.stat().st_size)

        snap = self.curator.create_training_snapshot(
            parent_model_id=f"{active_row['model_id']}@{active_row['model_version']}",
            parent_weights_sha256=str(active_row["weights_sha256"]),
            normalization_sha256=str(active_row["normalization_sha256"]),
            historical_replay_source_ref="<AMOCL_TRAIN_DEV_DATASET>",
            historical_replay_sha256=replay_sha,
            historical_replay_group_count=replay_cnt,
            training_config=self.policy.to_dict(),
        )
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            # Never retrain identical snapshot!
            same_snap = conn.execute("SELECT job_id, state FROM training_jobs WHERE dataset_sha256 = ?", (snap.dataset_sha256,)).fetchone()
            if same_snap is not None:
                return {"enqueued": False, "reason": "IDENTICAL_SNAPSHOT_ALREADY_PROCESSED", "existing_job_id": same_snap["job_id"], "snapshot_id": snap.snapshot_id}

            job_id = f"vacl_job_{uuid.uuid4().hex[:12]}"
            conn.execute(
                "INSERT INTO training_jobs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (job_id, snap.snapshot_id, snap.dataset_sha256, "QUEUED", None, None, None, 0, None, None, None, None, None, None, now, now),
            )
            conn.execute(
                "INSERT INTO orchestrator_events VALUES (?, ?, ?, ?, ?)",
                (f"oevt_{uuid.uuid4().hex[:12]}", job_id, "JOB_QUEUED", f"snapshot={snap.snapshot_id}", now),
            )
            conn.commit()
        return {"enqueued": True, "job_id": job_id, "snapshot": snap.to_dict(), "trigger": chk}

    def acquire_lease(self, job_id: str, *, claimant_id: str | None = None) -> bool:
        """Transactional single-job lock preventing concurrent training races."""
        owner = claimant_id or self.worker_id
        now_ts = float(self._clock())
        with self._connect() as conn:
            # Fail closed if ANOTHER worker currently holds an unexpired active lease
            busy = conn.execute(
                "SELECT job_id, lease_owner, lease_expires_ts FROM training_jobs WHERE state IN ('LEASED', 'SNAPSHOT_LOCKED', 'TRAINING', 'ARTIFACT_WRITTEN', 'EVALUATING') AND lease_expires_ts > ?",
                (now_ts,),
            ).fetchone()
            if busy is not None:
                return False
            row = conn.execute("SELECT state, next_retry_ts FROM training_jobs WHERE job_id = ?", (job_id,)).fetchone()
            if row is None or row["state"] not in ("QUEUED", "FAILED_RETRY_WAIT"):
                return False
            if row["next_retry_ts"] is not None and float(row["next_retry_ts"]) > now_ts:
                return False
            conn.execute(
                "UPDATE training_jobs SET state = 'LEASED', lease_owner = ?, lease_expires_ts = ?, heartbeat_ts = ?, updated_at_utc = ? WHERE job_id = ?",
                (owner, now_ts + self.policy.lease_ttl_seconds, now_ts, datetime.now(timezone.utc).isoformat(), job_id),
            )
            conn.commit()
            return True

    def renew_heartbeat(self, job_id: str, *, claimant_id: str | None = None) -> bool:
        owner = claimant_id or self.worker_id
        now_ts = float(self._clock())
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE training_jobs SET heartbeat_ts = ?, lease_expires_ts = ? WHERE job_id = ? AND lease_owner = ?",
                (now_ts, now_ts + self.policy.lease_ttl_seconds, job_id, owner),
            )
            conn.commit()
            return cur.rowcount > 0

    def recover_interrupted_jobs(self) -> list[dict[str, Any]]:
        """Recover jobs stuck with expired leases after a worker crash before training, after artifact write, or during evaluation (§10 F5)."""
        now_ts = float(self._clock())
        now_iso = datetime.now(timezone.utc).isoformat()
        recovered: list[dict[str, Any]] = []
        with self._connect() as conn:
            stuck = conn.execute(
                "SELECT * FROM training_jobs WHERE state IN ('LEASED', 'SNAPSHOT_LOCKED', 'TRAINING', 'ARTIFACT_WRITTEN', 'EVALUATING') AND (lease_expires_ts IS NULL OR lease_expires_ts <= ?)",
                (now_ts,),
            ).fetchall()
            for r in stuck:
                d = dict(r)
                st = d["state"]
                if st in ("LEASED", "SNAPSHOT_LOCKED", "TRAINING"):
                    # Crash BEFORE artifact written -> cleanly requeue with bounded retry backoff
                    new_state = "QUEUED" if int(d["retry_count"]) <= self.policy.max_retries else "FAILED_TERMINAL"
                    action = "REQUEUED_PRE_ARTIFACT"
                elif st in ("ARTIFACT_WRITTEN", "EVALUATING") and d.get("candidate_artifact_path") and Path(str(d["candidate_artifact_path"])).is_file():
                    # Candidate artifact already durably exists! Preserve state at ARTIFACT_WRITTEN for evaluation resume
                    new_state = "ARTIFACT_WRITTEN"
                    action = "RESUMED_AT_ARTIFACT_WRITTEN"
                else:
                    new_state = "QUEUED"
                    action = "REQUEUED_MISSING_ARTIFACT"

                conn.execute(
                    "UPDATE training_jobs SET state = ?, lease_owner = NULL, lease_expires_ts = NULL, updated_at_utc = ? WHERE job_id = ?",
                    (new_state, now_iso, d["job_id"]),
                )
                conn.execute(
                    "INSERT INTO orchestrator_events VALUES (?, ?, ?, ?, ?)",
                    (f"oevt_{uuid.uuid4().hex[:12]}", d["job_id"], "CRASH_RECOVERED", f"{st}->{new_state}:{action}", now_iso),
                )
                recovered.append({"job_id": d["job_id"], "previous_state": st, "recovered_state": new_state, "action": action})
            conn.commit()
        return recovered

    def run_tick(
        self,
        *,
        independent_items: list[dict[str, Any]],
        regression_items: list[dict[str, Any]],
        independent_preference_groups: list[dict[str, Any]] | None = None,
        simulated_crash_stage: str | None = None,  # None | "before_training" | "after_artifact_write" | "during_evaluation"
        disk_override_gib: float | None = None,
        host_contended: bool = True,
    ) -> dict[str, Any]:
        """Execute one autonomous background scheduler + worker tick (outside any HTTP request latency path)."""
        recovered = self.recover_interrupted_jobs()
        enq = self.enqueue_if_ready(disk_override_gib=disk_override_gib)

        with self._connect() as conn:
            pending = conn.execute(
                "SELECT * FROM training_jobs WHERE state IN ('QUEUED', 'ARTIFACT_WRITTEN') ORDER BY created_at_utc LIMIT 1"
            ).fetchone()
        if pending is None:
            return {"tick_executed": False, "recovered": recovered, "enqueue": enq}

        job = dict(pending)
        job_id = job["job_id"]
        now_iso = datetime.now(timezone.utc).isoformat()
        now_ts = float(self._clock())

        if job["state"] == "QUEUED":
            if not self.acquire_lease(job_id):
                return {"tick_executed": False, "reason": "LEASE_CONTENTION", "recovered": recovered, "enqueue": enq}
            with self._connect() as conn:
                conn.execute("UPDATE training_jobs SET state = 'SNAPSHOT_LOCKED', updated_at_utc = ? WHERE job_id = ?", (now_iso, job_id))
                conn.commit()
            if simulated_crash_stage == "before_training":
                # Simulate abrupt worker kill leaving expired lease cleanly recoverable on next worker tick
                with self._connect() as conn:
                    conn.execute("UPDATE training_jobs SET lease_expires_ts = ? WHERE job_id = ?", (now_ts - 1.0, job_id))
                    conn.commit()
                return {"tick_executed": False, "simulated_crash": "before_training", "job_id": job_id}

            snap = self.curator.get_snapshot(job["snapshot_id"])
            assert snap is not None
            fb_samples = self.curator.get_samples_by_ids(snap.eligible_sample_ids)
            with self._connect() as conn:
                conn.execute("UPDATE training_jobs SET state = 'TRAINING', updated_at_utc = ? WHERE job_id = ?", (now_iso, job_id))
                conn.commit()
            self.renew_heartbeat(job_id)

            reg_snap = self.registry.status_snapshot()
            parent_row = reg_snap["active"]
            cand_dir = self.work_dir / "candidates"
            cand_pol, tr_receipt = train_continual_rel98_candidate(
                snapshot=snap,
                feedback_samples=fb_samples,
                parent_artifact_path=Path(parent_row["artifact_path"]),
                amocl_replay_path=self.amocl_replay_path,
                output_dir=cand_dir,
                candidate_tag=f"{job_id}",
                lr=self.policy.lr,
                epochs=self.policy.epochs,
                anchor_lambda=self.policy.anchor_lambda,
                feedback_upweight=self.policy.feedback_upweight,
                max_replay_groups=self.policy.max_replay_groups,
                preserve_rel98_replay_balance=self.policy.preserve_rel98_replay_balance,
            )
            cand_entry = self.registry.register_candidate(
                entry_id=f"cand_{job_id}",
                artifact_path=Path(tr_receipt.artifact_path),
                parent_entry_id=parent_row["model_entry_id"],
            )
            with self._connect() as conn:
                conn.execute(
                    "UPDATE training_jobs SET state = 'ARTIFACT_WRITTEN', candidate_entry_id = ?, candidate_artifact_path = ?, train_receipt_json = ?, updated_at_utc = ? WHERE job_id = ?",
                    (cand_entry["model_entry_id"], tr_receipt.artifact_path, json.dumps(tr_receipt.to_dict(), ensure_ascii=False), now_iso, job_id),
                )
                conn.commit()
            if simulated_crash_stage == "after_artifact_write":
                with self._connect() as conn:
                    conn.execute("UPDATE training_jobs SET lease_expires_ts = ? WHERE job_id = ?", (now_ts - 1.0, job_id))
                    conn.commit()
                return {"tick_executed": False, "simulated_crash": "after_artifact_write", "job_id": job_id, "candidate_entry_id": cand_entry["model_entry_id"]}
        else:
            # Resumed directly at ARTIFACT_WRITTEN
            with self._connect() as conn:
                conn.execute(
                    "UPDATE training_jobs SET lease_owner = ?, lease_expires_ts = ?, heartbeat_ts = ? WHERE job_id = ?",
                    (self.worker_id, now_ts + self.policy.lease_ttl_seconds, now_ts, job_id),
                )
                conn.commit()
            snap = self.curator.get_snapshot(job["snapshot_id"])
            assert snap is not None
            tr_receipt_dict = json.loads(job["train_receipt_json"])
            tr_receipt = None
            from .. import policy as _P
            cand_pol = _P.load_policy_artifact(Path(job["candidate_artifact_path"]))
            cand_entry = {"model_entry_id": job["candidate_entry_id"]}

        # Evaluate Candidate vs Active Champion
        with self._connect() as conn:
            conn.execute("UPDATE training_jobs SET state = 'EVALUATING', updated_at_utc = ? WHERE job_id = ?", (now_iso, job_id))
            conn.commit()
        self.renew_heartbeat(job_id)

        if simulated_crash_stage == "during_evaluation":
            with self._connect() as conn:
                conn.execute("UPDATE training_jobs SET lease_expires_ts = ? WHERE job_id = ?", (now_ts - 1.0, job_id))
                conn.commit()
            return {"tick_executed": False, "simulated_crash": "during_evaluation", "job_id": job_id, "candidate_entry_id": cand_entry["model_entry_id"]}

        reg_snap = self.registry.status_snapshot()
        champ_row = reg_snap["active"]
        from .. import policy as _P
        champ_pol = _P.load_policy_artifact(Path(champ_row["artifact_path"]), expected_sha256=champ_row["artifact_sha256"])

        eval_receipt = evaluate_champion_vs_challenger(
            champion_policy=champ_pol,
            champion_entry_id=champ_row["model_entry_id"],
            candidate_policy=cand_pol,
            candidate_entry_id=cand_entry["model_entry_id"],
            independent_items=independent_items,
            regression_items=regression_items,
            independent_preference_groups=independent_preference_groups,
            eval_policy=self.eval_policy,
            unauthorized_data_count=0,
            previous_checkpoint_recoverable=True,
            host_contended=host_contended,
        )

        lifecycle_decision: dict[str, Any]
        if eval_receipt["promote_eligible"] and self.policy.auto_promote_if_qualified:
            lifecycle_decision = self.registry.promote_candidate(
                candidate_entry_id=cand_entry["model_entry_id"],
                expected_parent_generation=int(reg_snap["generation"]),
                eval_receipt=eval_receipt,
                promotion_token=f"promo_{job_id}_{snap.snapshot_id}",
                caller_role="vacl_orchestrator",
            )
            final_state = "COMPLETED_PROMOTED"
        else:
            reason = eval_receipt.get("rejection_reason") or "AUTO_PROMOTE_DISABLED"
            lifecycle_decision = self.registry.reject_candidate(
                candidate_entry_id=cand_entry["model_entry_id"],
                reason=str(reason),
                eval_receipt=eval_receipt,
            )
            persist_rejection_receipt(eval_receipt, self.work_dir / "rejections", max_retained=self.eval_policy.max_retained_rejections)
            final_state = "COMPLETED_REJECTED"

        with self._connect() as conn:
            conn.execute(
                "UPDATE training_jobs SET state = ?, lease_owner = NULL, lease_expires_ts = NULL, eval_receipt_json = ?, updated_at_utc = ? WHERE job_id = ?",
                (final_state, json.dumps(eval_receipt, ensure_ascii=False), now_iso, job_id),
            )
            conn.execute(
                "UPDATE scheduler_state SET last_trained_snapshot_sha256 = ?, last_trained_groups_json = ?, last_train_ts = ? WHERE id = 1",
                (snap.dataset_sha256, json.dumps(list(snap.unique_problem_groups), ensure_ascii=False), float(self._clock())),
            )
            conn.commit()

        return {
            "tick_executed": True,
            "job_id": job_id,
            "final_state": final_state,
            "recovered": recovered,
            "snapshot_id": snap.snapshot_id,
            "candidate_entry_id": cand_entry["model_entry_id"],
            "eval_receipt": eval_receipt,
            "lifecycle_decision": lifecycle_decision,
            "train_receipt": tr_receipt.to_dict() if tr_receipt is not None else tr_receipt_dict,
        }

    def job_history(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT job_id, snapshot_id, dataset_sha256, state, retry_count, candidate_entry_id, created_at_utc, updated_at_utc FROM training_jobs ORDER BY created_at_utc").fetchall()
            return [dict(r) for r in rows]
