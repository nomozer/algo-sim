# -*- coding: utf-8 -*-
"""Rel98-Compatible Continual Pairwise Linear Trainer (Workstream F1-F3).

- Preserves frozen research baseline `unified_rel98_consolidated` immutably.
- Matches the exact objective and Adam update of `_train_v5_model` (`construction-policy-features/5`, 98D).
- Supports continual fine-tuning with balanced historical replay, L2 regularization, and parent-weight anchoring.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import time
from typing import Any

from .. import policy as P
from .preference_bridge import REL98_COLS
from .schema import PreferenceSampleRecord, TrainingSnapshotManifest, canonical_sha256

REL98_DEFAULT_CONFIG: dict[str, Any] = {
    "hidden": 0,
    "lr": 0.035,
    "epochs": 38,
    "l2": 1e-3,
    "seed": 20261224,
    "beta1": 0.9,
    "beta2": 0.999,
    "eps": 1e-8,
}


def _sigmoid(x: float) -> float:
    if x >= 35.0:
        return 1.0 - 1e-15
    if x <= -35.0:
        return 1e-15
    return 1.0 / (1.0 + math.exp(-x))


def _fit_norm(vecs: list[list[float]], cols: list[int] | tuple[int, ...]) -> tuple[list[float], list[float]]:
    n = max(1, len(vecs))
    d = len(cols)
    mean = [sum(float(v[cols[j]]) for v in vecs) / n for j in range(d)]
    std: list[float] = []
    for j in range(d):
        c = cols[j]
        var = sum((float(v[c]) - mean[j]) ** 2 for v in vecs) / n
        s = math.sqrt(var)
        std.append(s if s > 1e-8 else 1.0)
    return mean, std


def _norm_vec(raw_v: list[float], cols: list[int] | tuple[int, ...], mean: list[float], std: list[float]) -> list[float]:
    return [(float(raw_v[cols[j]]) - mean[j]) / std[j] for j in range(len(cols))]


def _norm_98(vec98: list[float] | tuple[float, ...], mean: list[float], std: list[float]) -> list[float]:
    return [(float(vec98[j]) - mean[j]) / std[j] for j in range(len(mean))]


def _make_pairs_by_key_v5(
    groups: list[dict[str, Any]],
    *,
    feat_key: str = "features_v5",
    seed: int = 20261224,
) -> list[tuple[list[float], list[float], float]]:
    pairs: list[tuple[list[float], list[float], float]] = []
    for g in groups:
        cs = g["candidates"]
        for pr in g.get("preference_pairs") or ():
            pi, oi = pr["pref_idx"], pr["other_idx"]
            kind = str(pr.get("pair_evidence_kind") or "VERIFIED_COST_DOMINANCE")
            margin = float(pr.get("margin_obj") or 1.0)
            if "PROVEN_DEAD_END" in kind or "REJECTED" in kind:
                wt = 1.5
            elif "CENSORED" in kind:
                wt = 0.75
            else:
                wt = min(2.0, 0.75 + 0.35 * max(0.0, margin))
            pairs.append((cs[pi][feat_key], cs[oi][feat_key], wt))
    rng = random.Random(seed)
    rng.shuffle(pairs)
    return pairs


def _pairwise_objective(norm_pairs: list[tuple[list[float], list[float], float]], w: list[float], l2: float, w_anchor: list[float] | None, anchor_lambda: float) -> float:
    if not norm_pairs:
        return 0.0
    total = 0.0
    for xp, xo, wt in norm_pairs:
        logit = sum(w[j] * (xp[j] - xo[j]) for j in range(len(w)))
        p = _sigmoid(logit)
        total += -wt * math.log(max(1e-15, p))
    avg_loss = total / float(len(norm_pairs))
    reg = 0.5 * l2 * sum(wj * wj for wj in w)
    anc = 0.0
    if w_anchor is not None and anchor_lambda > 0.0:
        anc = 0.5 * anchor_lambda * sum((wj - wa) ** 2 for wj, wa in zip(w, w_anchor))
    return avg_loss + reg + anc


def _peak_rss_mb() -> float | None:
    try:
        import ctypes
        from ctypes import wintypes

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        pmc = _PMC()
        pmc.cb = ctypes.sizeof(_PMC)
        if k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            return round(pmc.PeakWorkingSetSize / (1024.0 * 1024.0), 3)
    except Exception:
        return None
    return None


def verify_rel98_trainer_parity(
    amocl_dataset_path: Path,
    frozen_rel98_path: Path,
) -> dict[str, Any]:
    """Verify exact mathematical & Adam parity against frozen `unified_rel98_consolidated` training provenance."""
    orig_art = json.loads(frozen_rel98_path.read_text(encoding="utf-8"))
    ds = json.loads(amocl_dataset_path.read_text(encoding="utf-8"))
    tr_a, tr_b, ms_dev = ds["train_stage_a"], ds["train_stage_b"], ds["ms_dev_stage_a"]
    rep_b = max(1, round(len(tr_a + ms_dev) / max(1, len(tr_b))))
    pool_unified = (tr_a + ms_dev) + (tr_b * min(3, rep_b))

    cols = list(REL98_COLS)
    d = len(cols)
    raw_vecs = [c["features_v5"] for g in pool_unified for c in g["candidates"]]
    pairs = _make_pairs_by_key_v5(pool_unified, feat_key="features_v5", seed=20261224)
    mean, std = _fit_norm(raw_vecs, cols)
    norm_pairs = [(_norm_vec(xp, cols, mean, std), _norm_vec(xo, cols, mean, std), wt) for xp, xo, wt in pairs]

    w = [0.0] * d
    mw, vw = [0.0] * d, [0.0] * d
    t_step = 0
    lr, epochs, l2 = 0.035, 38, 1e-3
    b1, b2, eps = 0.9, 0.999, 1e-8
    rng = random.Random(20261224)

    for _ in range(epochs):
        idxs = list(range(len(norm_pairs)))
        rng.shuffle(idxs)
        for pi in idxs:
            xp, xo, wt = norm_pairs[pi]
            diff = [xp[j] - xo[j] for j in range(d)]
            p = _sigmoid(sum(w[j] * diff[j] for j in range(d)))
            gs = wt * (p - 1.0)
            t_step += 1
            c1, c2 = 1.0 - b1**t_step, 1.0 - b2**t_step
            for j in range(d):
                gj = gs * diff[j] + l2 * w[j]
                mw[j] = b1 * mw[j] + (1.0 - b1) * gj
                vw[j] = b2 * vw[j] + (1.0 - b2) * (gj * gj)
                w[j] -= lr * (mw[j] / c1) / (math.sqrt(vw[j] / c2) + eps)

    repro_art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": orig_art["model_id"],
        "model_version": orig_art["model_version"],
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_names": [P.V5_FEATURE_NAMES[c] for c in cols],
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": 0},
        "normalization": {"mean": mean, "std": std},
        "weights": {"b": 0.0, "w": w},
    }
    repro_weights_sha = P.weights_payload_sha256(repro_art)
    max_w_diff = max(abs(float(a) - float(b)) for a, b in zip(orig_art["weights"]["w"], w))
    max_m_diff = max(abs(float(a) - float(b)) for a, b in zip(orig_art["normalization"]["mean"], mean))
    max_s_diff = max(abs(float(a) - float(b)) for a, b in zip(orig_art["normalization"]["std"], std))

    return {
        "parity_verified": max_w_diff <= 1e-12 and max_m_diff <= 1e-12 and max_s_diff <= 1e-12 and repro_weights_sha == orig_art["weights_sha256"],
        "orig_weights_sha256": orig_art["weights_sha256"],
        "repro_weights_sha256": repro_weights_sha,
        "weights_sha256_exact_match": repro_weights_sha == orig_art["weights_sha256"],
        "max_abs_weight_diff": max_w_diff,
        "max_abs_mean_diff": max_m_diff,
        "max_abs_std_diff": max_s_diff,
        "pool_groups_passed": len(pool_unified),
        "pairs_trained": len(norm_pairs),
    }


@dataclass(frozen=True)
class TrainedCandidateReceipt:
    """Immutable provenance receipt from one VACL continual training run."""

    candidate_id: str
    model_id: str
    model_version: str
    parent_model_id: str
    parent_weights_sha256: str
    artifact_path: str
    artifact_sha256: str
    weights_sha256: str
    normalization_sha256: str
    snapshot_id: str
    dataset_sha256: str
    feature_schema: str
    feedback_groups_count: int
    feedback_samples_count: int
    replay_groups_count: int
    replay_pairs_count: int
    initial_objective: float
    final_objective: float
    weight_l2_diff_from_parent: float
    weight_max_abs_diff_from_parent: float
    wall_time_s: float
    peak_rss_mb: float | None
    training_config: dict[str, Any]
    created_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "parent_model_id": self.parent_model_id,
            "parent_weights_sha256": self.parent_weights_sha256,
            "artifact_path": self.artifact_path,
            "artifact_sha256": self.artifact_sha256,
            "weights_sha256": self.weights_sha256,
            "normalization_sha256": self.normalization_sha256,
            "snapshot_id": self.snapshot_id,
            "dataset_sha256": self.dataset_sha256,
            "feature_schema": self.feature_schema,
            "feedback_groups_count": self.feedback_groups_count,
            "feedback_samples_count": self.feedback_samples_count,
            "replay_groups_count": self.replay_groups_count,
            "replay_pairs_count": self.replay_pairs_count,
            "initial_objective": self.initial_objective,
            "final_objective": self.final_objective,
            "weight_l2_diff_from_parent": self.weight_l2_diff_from_parent,
            "weight_max_abs_diff_from_parent": self.weight_max_abs_diff_from_parent,
            "wall_time_s": self.wall_time_s,
            "peak_rss_mb": self.peak_rss_mb,
            "training_config": self.training_config,
            "created_at_utc": self.created_at_utc,
        }


def train_continual_rel98_candidate(
    *,
    snapshot: TrainingSnapshotManifest,
    feedback_samples: list[PreferenceSampleRecord],
    parent_artifact_path: Path,
    amocl_replay_path: Path | None,
    output_dir: Path,
    candidate_tag: str,
    lr: float = 0.012,
    epochs: int = 12,
    l2: float = 1e-3,
    anchor_lambda: float = 0.02,
    feedback_upweight: float = 2.0,
    max_replay_groups: int | None = None,
    preserve_rel98_replay_balance: bool = True,
    seed: int = 20261231,
    optimizer_mode: str = "adam",
) -> tuple[P.ConstructionPolicy, TrainedCandidateReceipt]:
    """Train a Rel98-compatible 98D candidate from verified feedback samples + bounded historical replay."""
    if not feedback_samples:
        raise ValueError("Cannot execute VACL training without at least 1 verified feedback PreferenceSampleRecord.")
    parent_art = json.loads(Path(parent_artifact_path).read_text(encoding="utf-8"))
    if parent_art.get("feature_schema") != P.POLICY_FEATURE_SCHEMA_V5:
        raise ValueError(f"Unsupported parent feature_schema={parent_art.get('feature_schema')!r}")
    if list(parent_art.get("feature_names") or ()) != list(P.V5_RELATIONAL_FEATURE_NAMES):
        raise ValueError("Parent artifact feature_names do not match Rel98 98D contract.")

    mean = [float(x) for x in parent_art["normalization"]["mean"]]
    std = [float(x) for x in parent_art["normalization"]["std"]]
    w_parent = [float(x) for x in parent_art["weights"]["w"]]
    b_parent = float(parent_art["weights"]["b"])
    d = len(w_parent)

    t0 = time.perf_counter()

    # 1. Build balanced, duplicate-adjusted feedback training pairs in 98D normalized space
    fam_counts: dict[str, int] = {}
    group_counts: dict[str, int] = {}
    for s in feedback_samples:
        fam_counts[s.structural_family] = fam_counts.get(s.structural_family, 0) + 1
        group_counts[s.problem_group_key] = group_counts.get(s.problem_group_key, 0) + 1

    fb_pairs: list[tuple[list[float], list[float], float]] = []
    for s in feedback_samples:
        # Inverse sqrt damping on repeated samples within the same family/group + user-specified feedback boost
        fam_w = 1.0 / math.sqrt(float(max(1, fam_counts[s.structural_family])))
        grp_w = 1.0 / math.sqrt(float(max(1, group_counts[s.problem_group_key])))
        eff_wt = float(s.train_pair_weight) * float(feedback_upweight) * fam_w * grp_w
        fb_pairs.append((_norm_98(s.preferred_features_98, mean, std), _norm_98(s.comparison_features_98, mean, std), eff_wt))

    # 2. Historical AMOCL training replay ONLY (`train_stage_a`, `train_stage_b`, `ms_dev_stage_a`)
    # NEVER includes `dev_stage_a`, `dev_stage_b`, `Fresh56`, `Holdout150`, `holdout69`, or `H-1`.
    replay_pairs: list[tuple[list[float], list[float], float]] = []
    replay_groups_used = 0
    if amocl_replay_path is not None and Path(amocl_replay_path).is_file():
        ds = json.loads(Path(amocl_replay_path).read_text(encoding="utf-8"))
        tr_a = list(ds.get("train_stage_a") or ())
        tr_b = list(ds.get("train_stage_b") or ())
        ms_dev = list(ds.get("ms_dev_stage_a") or ())
        if max_replay_groups == 0:
            replay_pool = []
        elif preserve_rel98_replay_balance and max_replay_groups is None:
            rep_b = min(3, max(1, round(len(tr_a + ms_dev) / max(1, len(tr_b))))) if tr_b else 1
            replay_pool = (tr_a + ms_dev) + (tr_b * rep_b)
        else:
            replay_pool = tr_a + tr_b + ms_dev
            if max_replay_groups is not None and len(replay_pool) > max_replay_groups:
                rng_r = random.Random(seed)
                replay_pool = rng_r.sample(replay_pool, max_replay_groups)
        replay_groups_used = len(replay_pool)
        if replay_pool:
            cols = list(REL98_COLS)
            raw_rep = _make_pairs_by_key_v5(replay_pool, feat_key="features_v5", seed=seed)
            replay_pairs = [(_norm_vec(xp, cols, mean, std), _norm_vec(xo, cols, mean, std), float(wt)) for xp, xo, wt in raw_rep]

    all_pairs = fb_pairs + replay_pairs
    init_obj = _pairwise_objective(all_pairs, w_parent, l2, w_parent, anchor_lambda)

    # 3. Continual updates initialized from parent weights with L2 + parent anchoring
    w = list(w_parent)
    if optimizer_mode == "proximal_anchored":
        total_wt = sum(max(0.0, float(wt)) for _, _, wt in all_pairs) or 1.0
        for _ep in range(epochs):
            grad = [0.0] * d
            for xp, xo, wt in all_pairs:
                diff = [xp[j] - xo[j] for j in range(d)]
                p = _sigmoid(sum(w[j] * diff[j] for j in range(d)))
                gs = wt * (p - 1.0)
                for j in range(d):
                    grad[j] += gs * diff[j]
            for j in range(d):
                gj = (grad[j] / total_wt) + l2 * w[j] + anchor_lambda * (w[j] - w_parent[j])
                w[j] -= lr * gj
    else:
        mw, vw = [0.0] * d, [0.0] * d
        t_step = 0
        b1, b2, eps = 0.9, 0.999, 1e-8
        rng = random.Random(seed)

        for _ep in range(epochs):
            idxs = list(range(len(all_pairs)))
            rng.shuffle(idxs)
            for pi in idxs:
                xp, xo, wt = all_pairs[pi]
                diff = [xp[j] - xo[j] for j in range(d)]
                p = _sigmoid(sum(w[j] * diff[j] for j in range(d)))
                gs = wt * (p - 1.0)
                t_step += 1
                c1, c2 = 1.0 - b1**t_step, 1.0 - b2**t_step
                for j in range(d):
                    gj = gs * diff[j] + l2 * w[j] + anchor_lambda * (w[j] - w_parent[j])
                    mw[j] = b1 * mw[j] + (1.0 - b1) * gj
                    vw[j] = b2 * vw[j] + (1.0 - b2) * (gj * gj)
                    w[j] -= lr * (mw[j] / c1) / (math.sqrt(vw[j] / c2) + eps)

    final_obj = _pairwise_objective(all_pairs, w, l2, w_parent, anchor_lambda)
    l2_diff = math.sqrt(sum((wj - wp) ** 2 for wj, wp in zip(w, w_parent)))
    max_diff = max(abs(wj - wp) for wj, wp in zip(w, w_parent))

    trained_ops = sorted({
        *(str(x) for x in (parent_art.get("trained_ops") or ())),
        *(s.preferred_action_id.split("(", 1)[0] for s in feedback_samples if "(" in s.preferred_action_id),
    })
    trained_goals = sorted({
        *(str(x) for x in (parent_art.get("trained_goals") or ())),
        *(str((s.lifecycle_13_fields.get("goal") or {}).get("goal_kind") or "") for s in feedback_samples if isinstance(s.lifecycle_13_fields, dict)),
    } - {""})

    norm_sha = canonical_sha256({"mean": mean, "std": std})
    art: dict[str, Any] = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": f"axo-vacl-rel98-{candidate_tag}",
        "model_version": f"vacl-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "parent_model_id": f"{parent_art['model_id']}@{parent_art['model_version']}",
        "parent_weights_sha256": str(parent_art["weights_sha256"]),
        "snapshot_id": snapshot.snapshot_id,
        "dataset_sha256": snapshot.dataset_sha256,
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_names": list(P.V5_RELATIONAL_FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash_v2(),
        "trained_ops": trained_ops,
        "trained_goals": trained_goals,
        "architecture": {"hidden": 0},
        "normalization": {"mean": mean, "std": std},
        "weights": {"b": b_parent, "w": w},
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_bytes = (json.dumps(art, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    art_sha = hashlib.sha256(raw_bytes).hexdigest()
    art_path = out_dir / f"{candidate_tag}_{art_sha[:12]}.json"
    tmp_path = out_dir / f".tmp_{candidate_tag}_{os.getpid()}.json"
    tmp_path.write_bytes(raw_bytes)
    os.replace(tmp_path, art_path)

    pol = P.load_policy_artifact(art_path, expected_sha256=art_sha)
    wall_s = round(time.perf_counter() - t0, 4)

    receipt = TrainedCandidateReceipt(
        candidate_id=candidate_tag,
        model_id=art["model_id"],
        model_version=art["model_version"],
        parent_model_id=art["parent_model_id"],
        parent_weights_sha256=art["parent_weights_sha256"],
        artifact_path=str(art_path),
        artifact_sha256=art_sha,
        weights_sha256=art["weights_sha256"],
        normalization_sha256=norm_sha,
        snapshot_id=snapshot.snapshot_id,
        dataset_sha256=snapshot.dataset_sha256,
        feature_schema=P.POLICY_FEATURE_SCHEMA_V5,
        feedback_groups_count=len(snapshot.unique_problem_groups),
        feedback_samples_count=len(feedback_samples),
        replay_groups_count=replay_groups_used,
        replay_pairs_count=len(replay_pairs),
        initial_objective=round(init_obj, 6),
        final_objective=round(final_obj, 6),
        weight_l2_diff_from_parent=round(l2_diff, 8),
        weight_max_abs_diff_from_parent=round(max_diff, 8),
        wall_time_s=wall_s,
        peak_rss_mb=_peak_rss_mb(),
        training_config={
            "lr": lr,
            "epochs": epochs,
            "l2": l2,
            "anchor_lambda": anchor_lambda,
            "feedback_upweight": feedback_upweight,
            "max_replay_groups": max_replay_groups,
            "preserve_rel98_replay_balance": preserve_rel98_replay_balance,
            "seed": seed,
            "normalization_preserved_from_parent": True,
        },
        created_at_utc=datetime.now(timezone.utc).isoformat(),
    )
    return pol, receipt
