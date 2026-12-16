# -*- coding: utf-8 -*-
"""Workstream H: Train Linear-98-Retrained, MLP16-Rel98, and ResMLP16-Rel98 in PyTorch float64 (3 seeds)
and verify <= 1e-11 numerical parity against pure-stdlib ConstructionPolicy runtime.

Must run using the offline training venv: `<local_slm_cache>/training/.venv/Scripts/python.exe`.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys
import time
from typing import Any

import numpy as np
import torch
import torch.nn as nn

import os

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-neuro-symbolic-learning"
RUN_ID = "construction-intelligence-neuro-symbolic-learning"
REPO_WT = Path(__file__).resolve().parents[6]
BACKEND_DIR = REPO_WT / "backend"
MAIN_REPO_ROOT = Path(os.environ.get("AXO_MAIN_REPO_ROOT") or str(REPO_WT.parents[2]))
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT") or str(MAIN_REPO_ROOT.parents[1] / "axo-storage"))
CINSL_WORK = STORAGE_ROOT / "research" / "SS2" / "cinsl-working"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction import policy as P  # noqa: E402


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json_clean(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    for src, dst in (
        (str(REPO_WT), "<worktree_ss2>"),
        (str(STORAGE_ROOT), "<storage_root>"),
        (str(MAIN_REPO_ROOT), "<repo_root>"),
    ):
        out = out.replace(src, dst).replace(src.replace("\\", "/"), dst).replace(src.replace("\\", "\\\\"), dst)
    out = re.sub(r"[A-Za-z]:[/\\]+[^\"'\s,\]\}]+", lambda m: "<host_path>/" + Path(m.group(0)).name, out)
    path.write_text(out, encoding="utf-8")

SEEDS = (20261201, 20261202, 20261203)
MODEL_CONFIGS = (
    ("Linear-98-Retrained", 0, False),
    ("MLP16-Rel98", 16, False),
    ("ResMLP16-Rel98", 16, True),
)


class CandidateRanker(nn.Module):
    def __init__(self, dim: int, hidden: int, residual: bool) -> None:
        super().__init__()
        self.dim = dim
        self.hidden = hidden
        self.residual = residual
        if hidden == 0:
            self.linear = nn.Linear(dim, 1, dtype=torch.float64)
        else:
            self.fc1 = nn.Linear(dim, hidden, dtype=torch.float64)
            self.fc2 = nn.Linear(hidden, 1, dtype=torch.float64)
            if residual:
                self.skip = nn.Linear(dim, 1, bias=False, dtype=torch.float64)
            else:
                self.skip = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.hidden == 0:
            return self.linear(x).squeeze(-1)
        h = torch.tanh(self.fc1(x))
        out = self.fc2(h).squeeze(-1)
        if self.skip is not None:
            out = out + self.skip(x).squeeze(-1)
        return out


def _eval_groups(model: CandidateRanker, groups: list[dict[str, Any]], mean_t: torch.Tensor, std_t: torch.Tensor) -> dict[str, float]:
    model.eval()
    pair_ok = pair_tot = 0
    g_top1_pos = g_mrr_sum = g_tot = 0
    with torch.no_grad():
        for g in groups:
            x = torch.tensor([cd["features_98"] for cd in g["candidates"]], dtype=torch.float64)
            xn = (x - mean_t) / std_t
            scores = model(xn).tolist()
            for pr in g["preference_pairs"]:
                pi, oi = int(pr["pref_idx"]), int(pr["other_idx"])
                pair_tot += 1
                if scores[pi] > scores[oi]:
                    pair_ok += 1
            pos_set = {cd["idx"] for cd in g["candidates"] if cd.get("is_positive")}
            if pos_set:
                g_tot += 1
                order = sorted(range(len(scores)), key=lambda i: -scores[i])
                if order[0] in pos_set:
                    g_top1_pos += 1
                for rank_i, idx_i in enumerate(order, 1):
                    if idx_i in pos_set:
                        g_mrr_sum += 1.0 / float(rank_i)
                        break
    return {
        "pair_accuracy": round(pair_ok / max(1, pair_tot), 5),
        "pairs_correct": pair_ok,
        "pairs_total": pair_tot,
        "top1_positive_rate": round(g_top1_pos / max(1, g_tot), 5),
        "mrr": round(g_mrr_sum / max(1, g_tot), 5),
        "groups_eval": g_tot,
    }


def _train_one(
    arch_name: str,
    hidden: int,
    residual: bool,
    seed: int,
    train_groups: list[dict[str, Any]],
    val_groups: list[dict[str, Any]],
    mean_np: np.ndarray,
    std_np: np.ndarray,
) -> dict[str, Any]:
    torch.manual_seed(seed)
    np.random.seed(seed)
    random.seed(seed)
    t0 = time.perf_counter()

    dim = len(mean_np)
    mean_t = torch.tensor(mean_np, dtype=torch.float64)
    std_t = torch.tensor(std_np, dtype=torch.float64)

    # Pre-tensorize pair differences/tensors for clean deterministic epoch updates
    grp_tensors = []
    for g in train_groups:
        x = torch.tensor([cd["features_98"] for cd in g["candidates"]], dtype=torch.float64)
        xn = (x - mean_t) / std_t
        pos_idx = torch.tensor([int(pr["pref_idx"]) for pr in g["preference_pairs"]], dtype=torch.long)
        neg_idx = torch.tensor([int(pr["other_idx"]) for pr in g["preference_pairs"]], dtype=torch.long)
        if len(pos_idx) > 0:
            grp_tensors.append((xn, pos_idx, neg_idx))

    model = CandidateRanker(dim=dim, hidden=hidden, residual=residual)
    # Initialize hidden/skip nicely for stability
    with torch.no_grad():
        if hidden > 0:
            nn.init.xavier_uniform_(model.fc1.weight, gain=0.6)
            nn.init.zeros_(model.fc1.bias)
            nn.init.normal_(model.fc2.weight, mean=0.0, std=0.05)
            nn.init.zeros_(model.fc2.bias)
            if model.skip is not None:
                nn.init.zeros_(model.skip.weight)
        else:
            nn.init.zeros_(model.linear.weight)
            nn.init.zeros_(model.linear.bias)

    opt = torch.optim.AdamW(model.parameters(), lr=0.025 if hidden == 0 else 0.018, weight_decay=2e-3)
    max_epochs = 120
    best_score = -1.0
    best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
    best_val_metrics: dict[str, Any] = {}
    best_epoch = 0

    for epoch in range(1, max_epochs + 1):
        model.train()
        order = list(range(len(grp_tensors)))
        random.Random(seed + epoch * 17).shuffle(order)
        epoch_loss = 0.0
        for gi in order:
            xn, pi, ni = grp_tensors[gi]
            opt.zero_grad()
            sc = model(xn)
            diff = sc[pi] - sc[ni]
            # Multi-positive margin softplus ranking loss + gentle output magnitude anchor
            loss = torch.nn.functional.softplus(1.0 - diff).mean() + 2e-4 * (sc ** 2).mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()
            epoch_loss += float(loss.item())

        if epoch % 5 == 0 or epoch == 1:
            vm = _eval_groups(model, val_groups, mean_t, std_t)
            # Composite early-stopping criterion strictly on val_groups (pair accuracy + MRR)
            score_comp = vm["pair_accuracy"] + 0.5 * vm["mrr"] + 0.25 * vm["top1_positive_rate"]
            if score_comp > best_score + 1e-6:
                best_score = score_comp
                best_epoch = epoch
                best_val_metrics = vm
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    train_metrics = _eval_groups(model, train_groups, mean_t, std_t)
    val_metrics = _eval_groups(model, val_groups, mean_t, std_t)
    elapsed_s = round(time.perf_counter() - t0, 3)

    if hidden == 0:
        weights_dict = {
            "w": [float(x) for x in model.linear.weight.detach().squeeze(0).tolist()],
            "b": float(model.linear.bias.detach().item()),
        }
        arch_dict = {"hidden": 0, "activation": "linear", "residual": False}
    else:
        weights_dict = {
            "W1": [[float(x) for x in row] for row in model.fc1.weight.detach().tolist()],
            "b1": [float(x) for x in model.fc1.bias.detach().tolist()],
            "w2": [float(x) for x in model.fc2.weight.detach().squeeze(0).tolist()],
            "b2": float(model.fc2.bias.detach().item()),
        }
        if residual and model.skip is not None:
            weights_dict["w_skip"] = [float(x) for x in model.skip.weight.detach().squeeze(0).tolist()]
        arch_dict = {"hidden": hidden, "activation": "tanh", "residual": residual}

    artifact: dict[str, Any] = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": "axo-construction-policy-rel98-neural-candidate" if residual and hidden > 0 else f"axo-construction-policy-{arch_name.lower()}",
        "model_version": f"cinsl-seed{seed}",
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_names": list(P.V5_RELATIONAL_FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": arch_dict,
        "normalization": {
            "mean": [float(x) for x in mean_np.tolist()],
            "std": [float(x) for x in std_np.tolist()],
        },
        "weights": weights_dict,
    }
    artifact["weights_sha256"] = P.weights_payload_sha256(artifact)
    return {
        "arch_name": arch_name,
        "seed": seed,
        "best_epoch": best_epoch,
        "train_time_s": elapsed_s,
        "train_metrics": train_metrics,
        "val_metrics": val_metrics,
        "artifact": artifact,
        "model": model,
        "mean_t": mean_t,
        "std_t": std_t,
    }


def main() -> None:
    ds_path = CINSL_WORK / "datasets" / "cinsl_rel98_multipos_dataset.json"
    ckpt_dir = CINSL_WORK / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    artifacts_dir = RUN_DIR / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    ds = json.loads(ds_path.read_text(encoding="utf-8"))
    train_groups = ds["train_groups"]
    val_groups = ds["val_groups"]

    # Compute normalization strictly on train_groups ONLY
    all_train_vecs = np.array(
        [cd["features_98"] for g in train_groups for cd in g["candidates"]],
        dtype=np.float64,
    )
    mean_np = all_train_vecs.mean(axis=0)
    raw_std = all_train_vecs.std(axis=0)
    std_np = np.where(raw_std < 1e-6, 1.0, raw_std)

    runs_summary: list[dict[str, Any]] = []
    resmlp_runs: list[dict[str, Any]] = []

    for arch_name, hidden, residual in MODEL_CONFIGS:
        for seed in SEEDS:
            r = _train_one(arch_name, hidden, residual, seed, train_groups, val_groups, mean_np, std_np)
            # Save ResMLP checkpoints + verify exact stdlib parity on ALL val vectors
            art = r["artifact"]
            ckpt_p = ckpt_dir / f"{arch_name.lower().replace('-', '_')}_seed_{seed}.json"
            ckpt_p.write_text(json.dumps(art, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            pol = P.load_policy_artifact(ckpt_p)

            val_vecs = [cd["features_98"] for g in val_groups for cd in g["candidates"]]
            with torch.no_grad():
                xt = (torch.tensor(val_vecs, dtype=torch.float64) - r["mean_t"]) / r["std_t"]
                pt_scores = r["model"](xt).tolist()
            stdlib_scores = pol.score(val_vecs)
            max_diff = max(abs(a - b) for a, b in zip(pt_scores, stdlib_scores))
            assert max_diff <= 1e-11, f"Parity violation {arch_name} seed={seed}: max_diff={max_diff}"

            rec = {
                "arch_name": arch_name,
                "hidden": hidden,
                "residual": residual,
                "seed": seed,
                "best_epoch": r["best_epoch"],
                "train_time_s": r["train_time_s"],
                "train_metrics": r["train_metrics"],
                "val_metrics": r["val_metrics"],
                "max_abs_pytorch_vs_stdlib_diff": max_diff,
                "artifact_sha256": _sha256_file(ckpt_p),
                "weights_sha256": art["weights_sha256"],
                "checkpoint_logical_path": f"<storage_root>/research/SS2/cinsl-working/checkpoints/{ckpt_p.name}",
            }
            runs_summary.append(rec)
            if arch_name == "ResMLP16-Rel98":
                resmlp_runs.append({**rec, "ckpt_path": ckpt_p, "artifact": art})

    # Select best ResMLP16-Rel98 seed strictly by val_groups composite score
    best_res = max(
        resmlp_runs,
        key=lambda x: (
            x["val_metrics"]["pair_accuracy"]
            + 0.5 * x["val_metrics"]["mrr"]
            + 0.25 * x["val_metrics"]["top1_positive_rate"],
            -x["seed"],
        ),
    )
    ship_path = BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-rel98-neural-candidate.json"
    ship_path.write_text(json.dumps(best_res["artifact"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ship_sha = _sha256_file(ship_path)
    pol_ship = P.load_policy_artifact(ship_path, expected_sha256=ship_sha)

    # Also evaluate Rel98 linear artifact + V5 baseline? (Rel98 directly on val_groups)
    rel98_p = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    pol_rel98 = P.load_policy_artifact(rel98_p)
    rel98_pair_ok = rel98_pair_tot = rel98_top1 = rel98_gtot = 0
    rel98_mrr = 0.0
    for g in val_groups:
        vecs = [cd["features_98"] for cd in g["candidates"]]
        sc = pol_rel98.score(vecs)
        for pr in g["preference_pairs"]:
            rel98_pair_tot += 1
            if sc[int(pr["pref_idx"])] > sc[int(pr["other_idx"])]:
                rel98_pair_ok += 1
        pos_set = {cd["idx"] for cd in g["candidates"] if cd.get("is_positive")}
        if pos_set:
            rel98_gtot += 1
            order = sorted(range(len(sc)), key=lambda i: -sc[i])
            if order[0] in pos_set:
                rel98_top1 += 1
            for rk, ii in enumerate(order, 1):
                if ii in pos_set:
                    rel98_mrr += 1.0 / float(rk)
                    break

    manifest = {
        "schema_version": "cinsl-training-manifest/1",
        "campaign_id": RUN_ID,
        "pytorch_version": torch.__version__,
        "cuda_available": bool(torch.cuda.is_available()),
        "device_used": "cpu_float64_exact_parity",
        "dataset_sha256": _sha256_file(ds_path),
        "normalization_source": "train_groups_only",
        "loss_function": "multi_positive_softplus_margin_ranking_plus_l2",
        "seeds": list(SEEDS),
        "shipped_rel98_val_baseline": {
            "pair_accuracy": round(rel98_pair_ok / max(1, rel98_pair_tot), 5),
            "top1_positive_rate": round(rel98_top1 / max(1, rel98_gtot), 5),
            "mrr": round(rel98_mrr / max(1, rel98_gtot), 5),
        },
        "all_training_runs": runs_summary,
        "selected_candidate": {
            "arch_name": best_res["arch_name"],
            "seed": best_res["seed"],
            "model_id": pol_ship.model_id,
            "param_count": 16 * 98 + 16 + 16 + 1 + 98,
            "artifact_rel_path": "app/simulation/construction/policy_artifacts/axo-construction-policy-rel98-neural-candidate.json",
            "artifact_sha256": ship_sha,
            "weights_sha256": best_res["weights_sha256"],
            "val_metrics": best_res["val_metrics"],
            "max_abs_pytorch_vs_stdlib_diff": best_res["max_abs_pytorch_vs_stdlib_diff"],
            "size_bytes": ship_path.stat().st_size,
        },
    }
    out_p = artifacts_dir / "TRAINING_MANIFEST_AND_RECEIPTS.json"
    _write_json_clean(out_p, manifest)
    print(json.dumps({
        "rel98_val": manifest["shipped_rel98_val_baseline"],
        "runs": [(r["arch_name"], r["seed"], r["val_metrics"]["pair_accuracy"], r["val_metrics"]["top1_positive_rate"], r["val_metrics"]["mrr"], r["max_abs_pytorch_vs_stdlib_diff"]) for r in runs_summary],
        "selected_seed": best_res["seed"],
        "selected_sha256": ship_sha,
    }, indent=2))


if __name__ == "__main__":
    main()
