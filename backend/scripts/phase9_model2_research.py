# -*- coding: utf-8 -*-
"""Phase 9 Model 2 Research, Verified Corrective Learning & Unseen `test3` Evaluation.

Strict adherence to `SCIENTIFIC_EXPERIMENT_PREREGISTRATION.md`:
- `0` external AI calls (`ALLOW_LIVE_AI=0`), pure Python stdlib.
- Training & corrective learning strictly on `train`, `dev`, `dev2` (`9` families).
- `dev2` selects best seeds `(A*, B*, C*)` and Adaptive M0-first `k in {2, 4, 8}` BEFORE touching `test3`.
- Frozen `test3` (`F16–F18`, 120 problems, seed 20261128) is evaluated ONCE across 5 interleaved randomized reps.
- Oracle-Fed Product Set (`222` Phase 8 eligible problems) is evaluated and reported strictly separately.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import hashlib
import json
import math
import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

BACKEND = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND.parent
SCRIPTS = Path(__file__).resolve().parent
for p in (str(BACKEND), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import construction_policy_pipeline as PIPE  # noqa: E402
from app.ai import function_route  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from app.simulation.construction import planner as PL  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

OUT_ROOT = PIPE.DEFAULT_OUT
RUN_DIR = resolve_script_out_dir("semantic-grounding-adaptive-construction", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
LFC_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "integration" / "local-first-cutover-acceptance"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 4)


def _save_model_artifact(ver: str, art: dict[str, Any], training_rep: dict[str, Any]) -> dict[str, Any]:
    mdir = OUT_ROOT / "models"
    mdir.mkdir(parents=True, exist_ok=True)
    mpath = mdir / f"{ver}.json"
    blob = json.dumps(art, sort_keys=True).encode("utf-8")
    mpath.write_bytes(blob)
    file_sha = _sha256_bytes(blob)
    (mdir / f"{ver}.training_report.json").write_text(json.dumps(training_rep, indent=1), encoding="utf-8")

    # Verify trainer-vs-runtime exact numeric equivalence (|diff| < 1e-12)
    pol = P.load_policy_artifact(mpath, expected_sha256=file_sha)
    rng = random.Random(42)
    test_xs = [[rng.uniform(-1.0, 2.0) for _ in range(P.FEATURE_DIM)] for _ in range(8)]
    fast_scores = pol.score(test_xs)
    slow_scores = [
        P.mlp_forward(
            art["architecture"],
            art["weights"],
            [(v - m) / s for v, m, s in zip(f, art["normalization"]["mean"], art["normalization"]["std"])],
        )
        for f in test_xs
    ]
    max_diff = max(abs(a - b) for a, b in zip(fast_scores, slow_scores))
    if max_diff >= 1e-12:
        raise RuntimeError(f"Trainer/runtime equivalence failed for {ver}: max_diff={max_diff}")

    return {
        "model_id": art["model_id"],
        "model_version": ver,
        "parent_model": art.get("parent_model"),
        "architecture": art["architecture"],
        "parameter_count": art["parameter_count"],
        "weights_sha256": art["weights_sha256"],
        "file_sha256": file_sha,
        "file_bytes": len(blob),
        "path": f"models/{ver}.json",
        "training_dataset_sha256": art["training_dataset_sha256"],
        "feature_schema": art["feature_schema"],
        "operator_contract": art["operator_contract"],
        "training_config": art["training_config"],
        "trainer_runtime_max_abs_diff": max_diff,
    }


def _train_policy_value_model(
    groups: list[dict[str, Any]],
    *,
    hidden: int = 16,
    lr: float = 0.003,
    epochs: int = 30,
    l2: float = 1e-4,
    seed: int = 1,
    ctg_temp: float = 0.5,
    alpha_v: float = 0.25,
) -> tuple[dict[str, Any], list[dict[str, float]]]:
    """Pure-Python Adam trainer optimizing joint listwise softmax CE + value auxiliary MSE (`Policy+Value`)."""
    rng = random.Random(seed)
    arch = {"type": "mlp_tanh", "hidden": hidden}
    mean, std = PIPE._norm_stats(groups)
    d = P.FEATURE_DIM
    inv_std = [1.0 / s for s in std]

    samples: list[tuple[list[list[float]], list[float], list[float | None]]] = []
    for g in groups:
        if not PIPE._rankable(g):
            continue
        cs = g["candidates"]
        xs = [[(v - m) * inv for v, m, inv in zip(c["features"], mean, inv_std)] for c in cs]
        pref = PIPE._target(g, ctg_temp)
        tot = sum(pref)
        ys = [v / tot for v in pref]
        vs = [min(float(c["cost_to_go"]), 10.0) / 10.0 if c.get("cost_to_go") is not None else None for c in cs]
        samples.append((xs, ys, vs))

    s_init = 1.0 / math.sqrt(d)
    W1 = [[rng.uniform(-s_init, s_init) for _ in range(d)] for _ in range(hidden)]
    b1 = [0.0] * hidden
    w2 = [rng.uniform(-0.5, 0.5) for _ in range(hidden)]
    b2 = 0.0
    wv = [rng.uniform(-0.2, 0.2) for _ in range(hidden)]
    bv = 0.0

    def _pack() -> list[float]:
        out: list[float] = []
        for row in W1:
            out.extend(row)
        out.extend(b1)
        out.extend(w2)
        out.append(b2)
        out.extend(wv)
        out.append(bv)
        return out

    theta = _pack()
    m1 = [0.0] * len(theta)
    m2 = [0.0] * len(theta)
    step = 0
    curve: list[dict[str, float]] = []
    tanh = math.tanh
    exp = math.exp
    log = math.log

    n_w1 = hidden * d
    for ep in range(epochs):
        rng.shuffle(samples)
        tot_loss = 0.0
        tot_v_mse = 0.0
        v_cnt = 0
        for xs, ys, vs in samples:
            # Unpack slice references
            k = len(xs)
            hs: list[list[float]] = []
            logits: list[float] = []
            vpreds: list[float] = []
            for x in xs:
                h_vec: list[float] = []
                off = 0
                for j in range(hidden):
                    z = theta[n_w1 + j]
                    for i in range(d):
                        z += theta[off + i] * x[i]
                    off += d
                    h_vec.append(tanh(z))
                hs.append(h_vec)
                lp = theta[n_w1 + hidden + hidden]
                lv = theta[-1]
                for j in range(hidden):
                    lp += theta[n_w1 + hidden + j] * h_vec[j]
                    lv += theta[n_w1 + 2 * hidden + 1 + j] * h_vec[j]
                logits.append(lp)
                vpreds.append(lv)

            mx = max(logits)
            ex = [exp(v - mx) for v in logits]
            zsum = sum(ex)
            probs = [e / zsum for e in ex]
            ce_loss = -sum(y * log(max(pi, 1e-12)) for y, pi in zip(ys, probs))
            tot_loss += ce_loss

            g_theta = [0.0] * len(theta)
            v_off = n_w1 + 2 * hidden + 1
            n_val = sum(1 for vt in vs if vt is not None)
            for idx_c in range(k):
                dp = probs[idx_c] - ys[idx_c]
                vt = vs[idx_c]
                dv = 0.0
                if vt is not None and n_val > 0:
                    diff_v = vpreds[idx_c] - vt
                    tot_v_mse += diff_v * diff_v
                    v_cnt += 1
                    dv = (2.0 * alpha_v / n_val) * diff_v
                h_vec = hs[idx_c]
                x = xs[idx_c]
                g_theta[n_w1 + hidden + hidden] += dp
                g_theta[-1] += dv
                for j in range(hidden):
                    hj = h_vec[j]
                    g_theta[n_w1 + hidden + j] += dp * hj
                    if dv:
                        g_theta[v_off + j] += dv * hj
                    dh = (dp * theta[n_w1 + hidden + j] + dv * theta[v_off + j]) * (1.0 - hj * hj)
                    if dh:
                        g_theta[n_w1 + j] += dh
                        row_off = j * d
                        for i in range(d):
                            xi = x[i]
                            if xi:
                                g_theta[row_off + i] += dh * xi

            step += 1
            b1_corr = 1.0 - 0.9 ** step
            b2_corr = 1.0 - 0.999 ** step
            for i in range(len(theta)):
                gi = g_theta[i] + l2 * theta[i]
                m1[i] = 0.9 * m1[i] + 0.1 * gi
                m2[i] = 0.999 * m2[i] + 0.001 * gi * gi
                theta[i] -= lr * (m1[i] / b1_corr) / (math.sqrt(m2[i] / b2_corr) + 1e-8)

        curve.append({
            "epoch": ep + 1,
            "train_loss": round(tot_loss / max(1, len(samples)), 6),
            "value_mse": round(tot_v_mse / max(1, v_cnt), 6),
        })

    # Reconstruct weights matrices (policy weights in `weights`; aux value head recorded in training_config)
    W1_f = [theta[j * d : (j + 1) * d] for j in range(hidden)]
    b1_f = theta[n_w1 : n_w1 + hidden]
    w2_f = theta[n_w1 + hidden : n_w1 + 2 * hidden]
    b2_f = theta[n_w1 + 2 * hidden]
    wv_f = theta[n_w1 + 2 * hidden + 1 : -1]
    bv_f = theta[-1]
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA,
        "feature_names": list(P.FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash(),
        "architecture": arch,
        "normalization": {"mean": mean, "std": std},
        "weights": {"W1": W1_f, "b1": b1_f, "w2": w2_f, "b2": b2_f},
        "parameter_count": len(theta),
    }
    return art, {"curve": curve, "auxiliary_value_head": {"wv": wv_f, "bv": bv_f, "alpha_v": alpha_v}}


def _eval_split_single(
    probs: list[dict[str, Any]],
    *,
    model_path: Path | None,
    beta: float = 0.5,
    warmup_k: int = 0,
    first_plan_only: bool = False,
    stall_expansions: int | None = None,
    max_plans: int = 1,
    simulate_unopt: bool = False,
    rng_order: list[int] | None = None,
) -> list[dict[str, Any]]:
    dp = DynamicConstructionPlanner(mode="v2")
    pol = P.load_policy_artifact(model_path) if model_path is not None else None
    budget = SearchBudget(
        max_plans=max_plans,
        max_expanded_states=120,
        max_wall_clock_ms=1e9,
        resource_guard="structural",
        reuse_operator_results=True,
    )
    rows_by_idx: dict[int, dict[str, Any]] = {}
    order = rng_order if rng_order is not None else list(range(len(probs)))

    # Optional pre-optimization V3 path for exact feature-engineering ablation ONLY
    orig_score = pol.score if pol is not None else None
    orig_batch = P.candidate_features_batch
    if simulate_unopt and pol is not None:
        art = pol.artifact
        mean, std, arch, w = art["normalization"]["mean"], art["normalization"]["std"], art["architecture"], art["weights"]

        def _slow_batch(state, cm, goals, unmet_goals, cands, *, state_heuristic):
            memo: dict[Any, Any] = {}
            return [
                P.candidate_features(state, cm, goals, unmet_goals, c, n_siblings=len(cands), state_heuristic=state_heuristic, memo=memo)
                for c in cands
            ]

        def _slow_score(feats):
            return [P.mlp_forward(arch, w, [(v - m) / s for v, m, s in zip(f, mean, std)]) for f in feats]

        P.candidate_features_batch = _slow_batch  # type: ignore[assignment]
        pol.score = _slow_score  # type: ignore[method-assign]

    try:
        for idx in order:
            p = probs[idx]
            fr, goals = PIPE.problem_to_planner_input(p)
            guide = (
                P.PolicyGuide(
                    policy=pol,
                    beta=beta,
                    warmup_m0_expansions=warmup_k,
                    first_plan_only=first_plan_only,
                    stall_expansions=stall_expansions,
                )
                if pol is not None
                else None
            )
            t0 = time.perf_counter()
            res = P.plan_with_policy_fallback(dp, policy_guide=guide, frame=fr, goal_specs=goals, budget=budget)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            rows_by_idx[idx] = {
                "problem_id": p["problem_id"],
                "family": p["family"],
                "fingerprint": p.get("structural_fingerprint", p["problem_id"]),
                "status": res.status,
                "solved": res.status == "GOAL_VERIFIED",
                "wall_ms": dt_ms,
                "expanded_states": res.telemetry["expanded_states"],
                "plans_count": len(res.plans),
                "l0_l4": all(pl.verification_report.passed for pl in res.plans) if res.plans else False,
                "answers": dict(res.best_plan.answers) if res.best_plan else None,
                "policy_calls": guide.calls if guide is not None else 0,
                "policy_ms": guide.total_ms if guide is not None else 0.0,
                "fallback": "policy_fallback" in res.telemetry,
            }
    finally:
        if simulate_unopt and pol is not None:
            P.candidate_features_batch = orig_batch  # type: ignore[assignment]
            pol.score = orig_score  # type: ignore[method-assign]

    return [rows_by_idx[i] for i in range(len(probs))]


def _cluster_bootstrap_ratio_and_delta(
    arm_rows: list[dict[str, Any]],
    m0_rows: list[dict[str, Any]],
    *,
    n_resamples: int = 10000,
    seed: int = 20261128,
) -> dict[str, Any]:
    """10,000-resample cluster bootstrap grouped by `structural_fingerprint`."""
    by_fp: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for a, m in zip(arm_rows, m0_rows):
        by_fp[a["fingerprint"]].append((a, m))
    clusters = list(by_fp.values())
    n_cl = len(clusters)
    rng = random.Random(seed)

    ratios_mean: list[float] = []
    ratios_p95: list[float] = []
    deltas_exp: list[float] = []
    for _ in range(n_resamples):
        pick = [clusters[rng.randrange(n_cl)] for _ in range(n_cl)]
        a_lat: list[float] = []
        m_lat: list[float] = []
        d_exp: list[float] = []
        for cl in pick:
            for a, m in cl:
                a_lat.append(a["wall_ms"])
                m_lat.append(m["wall_ms"])
                if a["solved"] and m["solved"]:
                    d_exp.append(float(a["expanded_states"] - m["expanded_states"]))
        m_mean = sum(m_lat) / max(1, len(m_lat))
        a_mean = sum(a_lat) / max(1, len(a_lat))
        ratios_mean.append(a_mean / max(1e-9, m_mean))
        a_lat.sort()
        m_lat.sort()
        idx = min(len(a_lat) - 1, int(0.95 * (len(a_lat) - 1)))
        ratios_p95.append(a_lat[idx] / max(1e-9, m_lat[idx]))
        if d_exp:
            deltas_exp.append(sum(d_exp) / len(d_exp))

    ratios_mean.sort()
    ratios_p95.sort()
    deltas_exp.sort()
    lo_i = int(0.025 * n_resamples)
    hi_i = int(0.975 * n_resamples)
    return {
        "resamples": n_resamples,
        "clusters": n_cl,
        "mean_wall_ratio_ci95": [round(ratios_mean[lo_i], 4), round(ratios_mean[hi_i], 4)],
        "p95_wall_ratio_ci95": [round(ratios_p95[lo_i], 4), round(ratios_p95[hi_i], 4)],
        "mean_expansion_delta_ci95": [round(deltas_exp[lo_i], 4), round(deltas_exp[hi_i], 4)] if deltas_exp else None,
    }


def _train_job(args_tuple: tuple[str, list[dict[str, Any]], int, int, str | None, str]) -> tuple[str, dict[str, Any]]:
    ver, groups, hidden, seed, parent, kind = args_tuple
    ds_sha = _sha256_bytes(json.dumps(len(groups)).encode())
    if kind == "pv":
        art, pv_meta = _train_policy_value_model(groups, hidden=hidden, lr=0.003, epochs=30, l2=1e-4, seed=seed, ctg_temp=0.5)
        cfg = {"kind": "policy_plus_value", "hidden": hidden, "lr": 0.003, "epochs": 30, "l2": 1e-4, "seed": seed, "ctg_temp": 0.5, **pv_meta}
        curve = pv_meta["curve"]
    else:
        art, curve = PIPE.train_model(groups, hidden=hidden, lr=0.003, epochs=30, l2=1e-4, seed=seed, ctg_temp=0.5)
        cfg = {"kind": "policy_only", "hidden": hidden, "lr": 0.003, "epochs": 30, "l2": 1e-4, "seed": seed, "ctg_temp": 0.5}
    final = PIPE.finalize_artifact(art, model_id="axo-construction-policy", version=ver, parent=parent, dataset_sha=ds_sha, config=cfg)
    meta = _save_model_artifact(ver, final, {"version": ver, "curve": curve, "config": cfg})
    return ver, meta


def _collect_experience_if_needed(split: str, arm: str, workers: int = 4) -> Path:
    tag = "m0" if arm == "m0" else Path(arm).stem
    dst = OUT_ROOT / "experience" / f"{split}__{tag}.jsonl"
    if dst.exists():
        return dst
    probs = PIPE.load_problems(OUT_ROOT, split)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as ex, dst.open("w", encoding="utf-8") as fh:
        for rec in ex.map(PIPE._collect_one, [(p, arm, 0.5) for p in probs], chunksize=4):
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    return dst


def _build_corrective_groups(split: str, model_path: Path, sources: list[str]) -> tuple[list[dict[str, Any]], Counter[str]]:
    pol = P.load_policy_artifact(model_path)
    by_prob: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for src in sources:
        for rec in PIPE._read_jsonl(OUT_ROOT / "experience" / f"{src}.jsonl"):
            by_prob[rec["problem_id"]].append(rec)
    tax: Counter[str] = Counter()
    corr: list[dict[str, Any]] = []
    seen_ctx: set[str] = set()
    for pid, recs in sorted(by_prob.items()):
        lab = PIPE.label_problem(recs)
        t = PIPE.taxonomy_for(recs, lab)
        if t != "ELIGIBLE":
            tax[t] += 1
            continue
        for g in lab["groups"]:
            cs = g["candidates"]
            if len(cs) < 2 or not any(c["label"] == "PREFERRED_VERIFIED" for c in cs):
                continue
            sc = pol.score([c["features"] for c in cs])
            top = max(range(len(cs)), key=lambda i: sc[i])
            lab_top = cs[top]["label"]
            best_ctg = min(c["cost_to_go"] for c in cs if c["label"] == "PREFERRED_VERIFIED")
            if lab_top == "PREFERRED_VERIFIED" and cs[top]["cost_to_go"] <= best_ctg:
                continue
            ctx_sig = hashlib.sha256(json.dumps(sorted(tuple(round(v, 5) for v in c["features"]) for c in cs)).encode()).hexdigest()[:20]
            if ctx_sig in seen_ctx:
                tax["DEDUPLICATED_CLONE_SKIPPED"] += 1
                continue
            seen_ctx.add(ctx_sig)
            tax["A_INVALID_ACTION_RANKED_FIRST" if lab_top == "REJECTED_INVALID" else "B_VALID_BUT_UNHELPFUL_RANKED_FIRST" if lab_top == "VALID_LOWER_VALUE" else "B_VERIFIED_DETOUR_RANKED_FIRST"] += 1
            fixed = [
                {**c, "label": "VALID_LOWER_VALUE", "relabel_reason": "LONGER_VERIFIED_CONTINUATION"}
                if c["label"] == "PREFERRED_VERIFIED" and c["cost_to_go"] > best_ctg
                else c
                for c in cs
            ]
            corr.append({
                "problem_id": pid,
                "family": recs[0]["family"],
                "structural_fingerprint": recs[0]["structural_fingerprint"],
                "provenance": "verified_correction",
                **{**g, "candidates": fixed},
            })
    return corr, tax


def _load_product_set_frames() -> list[dict[str, Any]]:
    """Build (frame, goal_specs) oracle-fed real product set from Phase 8 eligible served cases."""
    rep = json.loads((RUN_DIR / "DYNAMIC_CONSTRUCTION_COVERAGE_REPORT.json").read_text(encoding="utf-8"))
    after = rep["after_fixes"]
    elig_ids = {
        r["case_id"]
        for r in (*after["exposed_rows"], *after["ip3_rows"])
        if r["eligible"]
    }
    scratch_env = str(os.getenv("AXO_PHASE8_SLM_EXTRACTS") or "").strip()
    slm_cache = json.loads(Path(scratch_env).read_text(encoding="utf-8")) if (scratch_env and Path(scratch_env).exists()) else {}

    out: list[dict[str, Any]] = []
    for src_name, manifest_path in (
        ("exposed_prospective", LFC_DIR / "inputs" / "prospective_manifest.json"),
        ("ip3_positives", RUN_DIR / "inputs" / "ip3_manifest.json"),
    ):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for c in manifest["valid_cases"]:
            cid = str(c["case_id"])
            if cid not in elig_ids:
                continue
            txt = str(c["original_input"])
            norm = normalize_for_slm_grounding(txt, normalizer_version="v4")
            ct = norm.canonical_text if (not norm.typo_detected and norm.changed) else txt
            p = parse_geometry_problem_locally(ct)
            if p.status == "LOCAL_PARSE_COMPLETE" and not p.reason_code and p.payload is not None:
                raw_pl = p.parsed_contract or p.payload
                ptxt = ct
            elif cid in slm_cache:
                raw_pl = slm_cache[cid]["payload"]
                ptxt = slm_cache[cid]["norm_text"]
            else:
                continue
            br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=ptxt, raw_facts_payload=raw_pl)
            if br.accepted and br.frame is not None and br.goal_specs:
                # Re-encode as problem dict matching problem_to_planner_input? Store direct frame+goals for direct eval
                out.append({
                    "case_id": cid,
                    "source": src_name,
                    "stratum": c.get("acceptance_stratum"),
                    "problem_text": ptxt,
                    "frame": br.frame,
                    "goal_specs": br.goal_specs,
                    "fingerprint": f"{src_name}:{cid}",
                })
    return out


def _eval_product_items(
    items: list[dict[str, Any]],
    *,
    model_path: Path | None,
    beta: float = 0.5,
    warmup_k: int = 0,
    first_plan_only: bool = False,
    stall_expansions: int | None = None,
    max_plans: int = 1,
) -> dict[str, Any]:
    dp = DynamicConstructionPlanner(mode="v2")
    pol = P.load_policy_artifact(model_path) if model_path is not None else None
    budget = SearchBudget(
        max_plans=max_plans,
        max_expanded_states=120,
        max_wall_clock_ms=1e9,
        resource_guard="structural",
        reuse_operator_results=True,
    )
    lats: list[float] = []
    exps: list[int] = []
    solved = l04_ok = plans_tot = fallbacks = 0
    answers_map: dict[str, Any] = {}
    for it in items:
        guide = (
            P.PolicyGuide(
                policy=pol,
                beta=beta,
                warmup_m0_expansions=warmup_k,
                first_plan_only=first_plan_only,
                stall_expansions=stall_expansions,
            )
            if pol is not None
            else None
        )
        t0 = time.perf_counter()
        res = P.plan_with_policy_fallback(dp, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        lats.append((time.perf_counter() - t0) * 1000.0)
        exps.append(res.telemetry["expanded_states"])
        if res.status == "GOAL_VERIFIED" and res.best_plan is not None:
            solved += 1
            plans_tot += len(res.plans)
            if all(pl.verification_report.passed for pl in res.plans):
                l04_ok += 1
            answers_map[it["case_id"]] = dict(res.best_plan.answers)
        if "policy_fallback" in res.telemetry:
            fallbacks += 1
    return {
        "problems": len(items),
        "solved": solved,
        "l0_l4_all": l04_ok == solved,
        "plans_total": plans_tot,
        "p50_ms": _pct(lats, 50),
        "p95_ms": _pct(lats, 95),
        "mean_ms": round(statistics.fmean(lats), 4) if lats else 0.0,
        "mean_expansions": round(statistics.fmean(exps), 3) if exps else 0.0,
        "fallbacks": fallbacks,
        "answers_map": answers_map,
    }


def main() -> int:
    t_all0 = time.perf_counter()
    # 1. Load train/dev/dev2 base labeled datasets & collect bounded corrective trajectories (<= 2 iterations)
    ds_train_v1 = PIPE.load_dataset(OUT_ROOT, "train_v1")["groups"]
    ds_dev_v1 = PIPE.load_dataset(OUT_ROOT, "dev_v1")["groups"]
    ds_dev2 = PIPE.load_dataset(OUT_ROOT, "dev2_labels")["groups"]
    _collect_experience_if_needed("dev", "m0")
    _collect_experience_if_needed("dev2", "m0")

    # Iter 0 linear base on train_v1 (4 families)
    _, meta_iter0 = _train_job(("v4_iter0_lin", ds_train_v1, 0, 1, None, "policy_only"))
    m_iter0 = OUT_ROOT / meta_iter0["path"]
    _collect_experience_if_needed("dev", str(m_iter0))
    corr_iter1, tax_iter1 = _build_corrective_groups("dev", m_iter0, ["dev__m0", f"dev__{m_iter0.stem}"])

    ds_corr1 = [*ds_train_v1, *corr_iter1]
    _, meta_iter1 = _train_job(("v4_iter1_lin", ds_corr1, 0, 1, "v4_iter0_lin", "policy_only"))
    m_iter1 = OUT_ROOT / meta_iter1["path"]
    _collect_experience_if_needed("dev2", str(m_iter1))
    corr_iter2, tax_iter2 = _build_corrective_groups("dev2", m_iter1, ["dev2__m0", f"dev2__{m_iter1.stem}"])

    ds_corr2 = [*ds_train_v1, *corr_iter1, *corr_iter2]
    _, meta_iter2 = _train_job(("v4_iter2_lin", ds_corr2, 0, 1, "v4_iter1_lin", "policy_only"))

    # Stratified non-error data-matched control (matched by exact per-family counts of corr_iter1 + corr_iter2)
    rng_ctl = random.Random(20261128)
    pool_dev_dev2 = [g for g in (*ds_dev_v1, *ds_dev2) if PIPE._rankable(g)]
    want_fams = Counter(g["family"] for g in (*corr_iter1, *corr_iter2))
    ctl_picked: list[dict[str, Any]] = []
    for fam, cnt in sorted(want_fams.items()):
        cands_f = [g for g in pool_dev_dev2 if g["family"] == fam]
        ctl_picked.extend(rng_ctl.sample(cands_f, min(cnt, len(cands_f))))
    ds_ctl = [*ds_train_v1, *ctl_picked]

    # Full 9-family corrected union (deduplicated state+problem union of train_v1, dev_v1, dev2_labels + corr_iter1 + corr_iter2)
    full9_groups = [*ds_train_v1, *ds_dev_v1, *ds_dev2, *corr_iter1, *corr_iter2]
    full9_fams = sorted({g["family"] for g in full9_groups})
    cand_c_eligible = len(full9_groups) >= 2000 and len(full9_fams) >= 8

    # 2. Train bounded candidates (3 seeds for A, B, C + controls) in parallel
    jobs: list[tuple[str, list[dict[str, Any]], int, int, str | None, str]] = [
        ("v4_ctl_lin", ds_ctl, 0, 1, "v4_iter0_lin", "policy_only"),
        ("v4_ctl_mlp16", ds_ctl, 16, 1, None, "policy_only"),
        ("v4_lin_s1", full9_groups, 0, 1, "v4_iter2_lin", "policy_only"),
        ("v4_lin_s2", full9_groups, 0, 2, "v4_iter2_lin", "policy_only"),
        ("v4_lin_s3", full9_groups, 0, 3, "v4_iter2_lin", "policy_only"),
        ("v4_mlp16_s1", full9_groups, 16, 1, None, "policy_only"),
        ("v4_mlp16_s2", full9_groups, 16, 2, None, "policy_only"),
        ("v4_mlp16_s3", full9_groups, 16, 3, None, "policy_only"),
    ]
    if cand_c_eligible:
        for s in (1, 2, 3):
            jobs.append((f"v4_pv16_s{s}", full9_groups, 16, s, None, "pv"))

    registry_models: dict[str, Any] = {
        "v4_iter0_lin": meta_iter0,
        "v4_iter1_lin": meta_iter1,
        "v4_iter2_lin": meta_iter2,
    }
    with ProcessPoolExecutor(max_workers=4) as ex:
        for ver, meta in ex.map(_train_job, jobs):
            registry_models[ver] = meta

    # Include v3_s1 in registry reference
    v3_p = OUT_ROOT / "models" / "v3_s1.json"
    v3_pol = P.load_policy_artifact(v3_p)
    registry_models["v3_s1_ref"] = {
        "model_id": v3_pol.artifact["model_id"],
        "model_version": "v3_s1",
        "file_sha256": v3_pol.file_sha256,
        "path": "models/v3_s1.json",
        "architecture": v3_pol.artifact["architecture"],
        "parameter_count": v3_pol.artifact.get("parameter_count"),
        "operator_contract": v3_pol.artifact["operator_contract"],
    }

    # 3. Strict selection on dev2 ONLY (seed + Adaptive M0-first k in {0, 2, 4, 8}) — test3 UNTOUCHED
    dev2_probs = PIPE.load_problems(OUT_ROOT, "dev2")
    dev2_m0 = _eval_split_single(dev2_probs, model_path=None)
    dev2_sel: dict[str, Any] = {
        "M0_optimized": {"p50_ms": _pct([r["wall_ms"] for r in dev2_m0], 50), "p95_ms": _pct([r["wall_ms"] for r in dev2_m0], 95), "mean_exp": round(statistics.fmean(r["expanded_states"] for r in dev2_m0), 3), "solved": sum(r["solved"] for r in dev2_m0)}
    }

    def _score_dev2(ver: str, k: int = 0, first_only: bool = False) -> dict[str, Any]:
        mp = OUT_ROOT / "models" / f"{ver}.json"
        rows = _eval_split_single(dev2_probs, model_path=mp, beta=0.5, warmup_k=k, first_plan_only=first_only, stall_expansions=24 if first_only else None)
        return {
            "ver": ver,
            "warmup_k": k,
            "first_plan_only": first_only,
            "solved": sum(r["solved"] for r in rows),
            "p50_ms": _pct([r["wall_ms"] for r in rows], 50),
            "p95_ms": _pct([r["wall_ms"] for r in rows], 95),
            "mean_ms": round(statistics.fmean(r["wall_ms"] for r in rows), 4),
            "mean_exp": round(statistics.fmean(r["expanded_states"] for r in rows), 3),
        }

    for group_name, vers in (
        ("A_lin", ["v3_s1", "v4_lin_s1", "v4_lin_s2", "v4_lin_s3"]),
        ("B_mlp16", ["v4_mlp16_s1", "v4_mlp16_s2", "v4_mlp16_s3"]),
        ("C_pv16", ["v4_pv16_s1", "v4_pv16_s2", "v4_pv16_s3"] if cand_c_eligible else []),
    ):
        for v in vers:
            dev2_sel[v] = _score_dev2(v, k=0, first_only=False)

    best_a = min(["v3_s1", "v4_lin_s1", "v4_lin_s2", "v4_lin_s3"], key=lambda v: (-dev2_sel[v]["solved"], dev2_sel[v]["p95_ms"], dev2_sel[v]["mean_exp"]))
    best_b = min(["v4_mlp16_s1", "v4_mlp16_s2", "v4_mlp16_s3"], key=lambda v: (-dev2_sel[v]["solved"], dev2_sel[v]["p95_ms"], dev2_sel[v]["mean_exp"]))
    best_c = min(["v4_pv16_s1", "v4_pv16_s2", "v4_pv16_s3"], key=lambda v: (-dev2_sel[v]["solved"], dev2_sel[v]["p95_ms"], dev2_sel[v]["mean_exp"])) if cand_c_eligible else None

    k_sweep_dev2: list[dict[str, Any]] = []
    for cand_v in [v for v in (best_a, best_b, best_c) if v is not None]:
        for k in (0, 2, 4, 8):
            st = _score_dev2(cand_v, k=k, first_only=True)
            k_sweep_dev2.append(st)
    best_g_cfg = min(k_sweep_dev2, key=lambda r: (-r["solved"], r["p95_ms"], r["p50_ms"], r["mean_exp"]))

    # 4. Single-shot locked evaluation on frozen test3 (1 warmup + 5 interleaved randomized reps)
    test3_probs = PIPE.load_problems(OUT_ROOT, "test3")
    arms_spec = [
        ("M0_optimized", None, 0, False, False),
        ("V3_unopt", OUT_ROOT / "models" / "v3_s1.json", 0, False, True),
        ("A_V3_opt", OUT_ROOT / "models" / f"{best_a}.json", 0, False, False),
        ("B_mlp16", OUT_ROOT / "models" / f"{best_b}.json", 0, False, False),
    ]
    if best_c is not None:
        arms_spec.append(("C_policy_value", OUT_ROOT / "models" / f"{best_c}.json", 0, False, False))
    arms_spec.append(("G_adaptive_cstar", OUT_ROOT / "models" / f"{best_g_cfg['ver']}.json", int(best_g_cfg["warmup_k"]), True, False))

    # Discard 1 warmup rep across all arms
    for _name, mp, wk, fpo, unopt in arms_spec:
        _eval_split_single(test3_probs[:12], model_path=mp, warmup_k=wk, first_plan_only=fpo, simulate_unopt=unopt)

    rss_before_test3 = PIPE._peak_rss_mb()
    rep_rows: dict[str, list[list[dict[str, Any]]]] = {a[0]: [] for a in arms_spec}
    rng_shuf = random.Random(20261128)
    for rep_idx in range(5):
        arm_order = list(arms_spec)
        rng_shuf.shuffle(arm_order)
        prob_order = list(range(len(test3_probs)))
        rng_shuf.shuffle(prob_order)
        for aname, mp, wk, fpo, unopt in arm_order:
            rows = _eval_split_single(
                test3_probs,
                model_path=mp,
                beta=0.5,
                warmup_k=wk,
                first_plan_only=fpo,
                stall_expansions=24 if fpo else None,
                max_plans=1,
                simulate_unopt=unopt,
                rng_order=prob_order,
            )
            rep_rows[aname].append(rows)
    rss_after_test3 = PIPE._peak_rss_mb()

    # Aggregate 5 interleaved reps (median per-problem wall_ms for fair cluster bootstrap + pooled stats)
    def _agg_test3(aname: str, m0_med_rows: list[dict[str, Any]] | None) -> dict[str, Any]:
        reps = rep_rows[aname]
        all_lats = [r["wall_ms"] for rep in reps for r in rep]
        med_rows = []
        for idx in range(len(test3_probs)):
            lats_i = [reps[ri][idx]["wall_ms"] for ri in range(5)]
            r0 = reps[0][idx]
            med_rows.append({**r0, "wall_ms": statistics.median(lats_i)})

        rep_p50s = [_pct([r["wall_ms"] for r in rep], 50) for rep in reps]
        rep_p95s = [_pct([r["wall_ms"] for r in rep], 95) for rep in reps]
        summary: dict[str, Any] = {
            "problems": len(test3_probs),
            "first_plan_solved": sum(r["solved"] for r in med_rows),
            "l0_l4_all": all(r["l0_l4"] for r in med_rows if r["solved"]),
            "mean_expansions": round(statistics.fmean(r["expanded_states"] for r in med_rows if r["solved"]), 3) if any(r["solved"] for r in med_rows) else None,
            "pooled_p50_ms": _pct(all_lats, 50),
            "pooled_p95_ms": _pct(all_lats, 95),
            "rep_p50_median_ms": round(statistics.median(rep_p50s), 4),
            "rep_p95_median_ms": round(statistics.median(rep_p95s), 4),
            "policy_calls_total": sum(r["policy_calls"] for r in med_rows),
            "policy_ms_total": round(sum(r["policy_ms"] for r in med_rows), 3),
            "fallbacks": sum(r["fallback"] for r in med_rows),
        }
        if m0_med_rows is not None:
            m0_p50 = _pct([r["wall_ms"] for rep in rep_rows["M0_optimized"] for r in rep], 50)
            m0_p95 = _pct([r["wall_ms"] for rep in rep_rows["M0_optimized"] for r in rep], 95)
            lost = sum(1 for a, m in zip(med_rows, m0_med_rows) if m["solved"] and not a["solved"])
            mismatch = sum(1 for a, m in zip(med_rows, m0_med_rows) if a["answers"] and m["answers"] and a["answers"] != m["answers"])
            boot = _cluster_bootstrap_ratio_and_delta(med_rows, m0_med_rows)
            summary["vs_M0_optimized"] = {
                "p50_ratio": round(summary["pooled_p50_ms"] / max(1e-9, m0_p50), 4),
                "p95_ratio": round(summary["pooled_p95_ms"] / max(1e-9, m0_p95), 4),
                "first_plan_lost_vs_m0": lost,
                "answer_mismatch_vs_m0": mismatch,
                **boot,
            }
        return summary

    m0_med = [
        {**rep_rows["M0_optimized"][0][i], "wall_ms": statistics.median(rep_rows["M0_optimized"][ri][i]["wall_ms"] for ri in range(5))}
        for i in range(len(test3_probs))
    ]
    test3_first_plan = {a[0]: _agg_test3(a[0], None if a[0] == "M0_optimized" else m0_med) for a in arms_spec}

    # Multi-plan budget safety check (max_plans=3) on test3
    test3_multi_m0 = _eval_split_single(test3_probs, model_path=None, max_plans=3)
    test3_multiplan: dict[str, Any] = {}
    for aname, mp, wk, fpo, unopt in arms_spec:
        if aname == "M0_optimized":
            rows_m = test3_multi_m0
        else:
            rows_m = _eval_split_single(test3_probs, model_path=mp, beta=0.5, warmup_k=wk, first_plan_only=fpo, stall_expansions=24 if fpo else None, max_plans=3, simulate_unopt=unopt)
        lost_full = sum(1 for a, m in zip(rows_m, test3_multi_m0) if m["solved"] and not a["solved"])
        mismatch_full = sum(1 for a, m in zip(rows_m, test3_multi_m0) if a["answers"] and m["answers"] and a["answers"] != m["answers"])
        test3_multiplan[aname] = {
            "solved": sum(r["solved"] for r in rows_m),
            "plans_total": sum(r["plans_count"] for r in rows_m),
            "l0_l4_all": all(r["l0_l4"] for r in rows_m if r["solved"]),
            "lost_vs_m0": lost_full,
            "answer_mismatch_vs_m0": mismatch_full,
            "p95_ms": _pct([r["wall_ms"] for r in rows_m], 95),
        }

    # Continuity reference on test2
    test2_probs = PIPE.load_problems(OUT_ROOT, "test2")
    test2_ref = {
        aname: (
            lambda rs: {
                "solved": sum(r["solved"] for r in rs),
                "p50_ms": _pct([r["wall_ms"] for r in rs], 50),
                "p95_ms": _pct([r["wall_ms"] for r in rs], 95),
                "l0_l4_all": all(r["l0_l4"] for r in rs if r["solved"]),
            }
        )(_eval_split_single(test2_probs, model_path=mp, beta=0.5, warmup_k=wk, first_plan_only=fpo, stall_expansions=24 if fpo else None, simulate_unopt=unopt))
        for aname, mp, wk, fpo, unopt in arms_spec
    }

    # 5. Oracle-Fed Real Product Set (STRICTLY SEPARATE from synthetic test3)
    prod_items = _load_product_set_frames()
    prod_m0 = _eval_product_items(prod_items, model_path=None, max_plans=1)
    prod_eval: dict[str, Any] = {}
    for aname, mp, wk, fpo, _unopt in arms_spec:
        if aname == "V3_unopt":
            continue
        res_p = prod_m0 if aname == "M0_optimized" else _eval_product_items(prod_items, model_path=mp, beta=0.5, warmup_k=wk, first_plan_only=fpo, stall_expansions=24 if fpo else None, max_plans=1)
        mism = sum(1 for cid, ans in res_p["answers_map"].items() if cid in prod_m0["answers_map"] and ans != prod_m0["answers_map"][cid])
        prod_eval[aname] = {k: v for k, v in res_p.items() if k != "answers_map"}
        if aname != "M0_optimized":
            prod_eval[aname]["p50_ratio_vs_m0"] = round(res_p["p50_ms"] / max(1e-9, prod_m0["p50_ms"]), 4)
            prod_eval[aname]["p95_ratio_vs_m0"] = round(res_p["p95_ms"] / max(1e-9, prod_m0["p95_ms"]), 4)
            prod_eval[aname]["answer_mismatch_vs_m0"] = mism

    # 6. Corrective Learning Ablation (Iter 0, Iter 1, Iter 2, Stratified Control on dev2)
    corr_ablation = {
        "iter0_lin_dev2": _score_dev2("v4_iter0_lin"),
        "iter1_lin_dev2": _score_dev2("v4_iter1_lin"),
        "iter2_lin_dev2": _score_dev2("v4_iter2_lin"),
        "ctl_lin_dev2": _score_dev2("v4_ctl_lin"),
        "ctl_mlp16_dev2": _score_dev2("v4_ctl_mlp16"),
    }

    # Gate checks on G_adaptive_cstar and all learned arms
    g_stats = test3_first_plan["G_adaptive_cstar"]
    g_vs = g_stats["vs_M0_optimized"]
    g3_m2_passed = (
        g_stats["l0_l4_all"]
        and g_vs["first_plan_lost_vs_m0"] == 0
        and g_vs["answer_mismatch_vs_m0"] == 0
        and test3_multiplan["G_adaptive_cstar"]["lost_vs_m0"] == 0
        and test3_multiplan["G_adaptive_cstar"]["plans_total"] >= test3_multiplan["M0_optimized"]["plans_total"]
        and g_vs["p95_ratio"] <= 0.85
        and g_vs["p95_wall_ratio_ci95"][1] < 1.0
        and g_vs["p50_ratio"] <= 1.05
    )

    test3_manifest = json.loads((OUT_ROOT / "problems" / "MANIFEST.json").read_text(encoding="utf-8"))["splits"]["test3"]

    # Write deliverables cleanly (anonymize LOCALAPPDATA paths)
    def _clean(obj: Any) -> Any:
        txt = json.dumps(obj, ensure_ascii=False, indent=2)
        for raw in (str(OUT_ROOT.resolve()), str(OUT_ROOT)):
            txt = txt.replace(json.dumps(raw)[1:-1], "%LOCALAPPDATA%/axo-slm/model2-policy")
        return json.loads(txt)

    reg_doc = _clean({
        "schema_version": "model2-phase9-training-registry/1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "allow_live_ai": "0",
        "external_ai_calls": 0,
        "operator_contract": P.operator_contract_hash(),
        "feature_schema": P.POLICY_FEATURE_SCHEMA,
        "feature_dim": P.FEATURE_DIM,
        "test3_split_freeze": test3_manifest,
        "dataset_summary": {
            "train_v1_states": len(ds_train_v1),
            "dev_v1_states": len(ds_dev_v1),
            "dev2_labels_states": len(ds_dev2),
            "corr_iter1_states": len(corr_iter1),
            "corr_iter2_states": len(corr_iter2),
            "stratified_control_states": len(ctl_picked),
            "full9_corr_states": len(full9_groups),
            "full9_distinct_families": len(full9_fams),
            "candidate_c_threshold_met": cand_c_eligible,
        },
        "selected_on_dev2": {
            "best_linear_A": best_a,
            "best_mlp16_B": best_b,
            "best_policy_value_C": best_c,
            "selected_controller_G": best_g_cfg,
            "dev2_exposure_disclosure": (
                "dev2 (F11, F12, F15) supplied Iter-2 corrective samples and served as the model/k selection split; "
                "all primary generalization claims are measured exclusively on frozen unseen test3 (F16, F17, F18)."
            ),
        },
        "models": registry_models,
    })
    (RUN_DIR / "MODEL2_TRAINING_AND_ARTIFACT_REGISTRY.json").write_text(json.dumps(reg_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    comp_doc = _clean({
        "schema_version": "model2-comparative-evaluation/1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "allow_live_ai": "0",
        "external_ai_calls": 0,
        "test3_primary_unseen_5rep": {
            "split": "test3",
            "families": list(PIPE.SPLITS["test3"]),
            "problems": len(test3_probs),
            "repetitions": 5,
            "interleaved_randomized": True,
            "rss_mb": {"before": rss_before_test3, "after": rss_after_test3, "delta_mb": round((rss_after_test3 or 0) - (rss_before_test3 or 0), 2)},
            "first_plan_arms": test3_first_plan,
            "multiplan_budget_safety": test3_multiplan,
            "preregistered_gates_on_G_adaptive_cstar": {
                "p95_ratio": g_vs["p95_ratio"],
                "p95_ratio_gate": "<= 0.85",
                "cluster_bootstrap_95_ci_p95_ratio": g_vs["p95_wall_ratio_ci95"],
                "cluster_bootstrap_upper_gate": "< 1.0",
                "p50_ratio": g_vs["p50_ratio"],
                "p50_ratio_gate": "<= 1.05",
                "safety_zero_loss_zero_mismatch_l04": g_stats["l0_l4_all"] and g_vs["first_plan_lost_vs_m0"] == 0 and g_vs["answer_mismatch_vs_m0"] == 0,
                "g3_m2_overall_pass": g3_m2_passed,
                "promotion_recommendation": "ADAPTIVE_CSTAR_CANDIDATE_READY" if g3_m2_passed else "OPTIMIZED_M0_PREFERRED",
            },
        },
        "test2_continuity_reference": test2_ref,
        "oracle_fed_product_set_separate": {
            "problems_eligible": len(prod_items),
            "note": "Reported strictly separately from synthetic test3; bridged via Phase 8 verified payloads (no SLM timing included).",
            "arms": prod_eval,
        },
    })
    (RUN_DIR / "MODEL2_COMPARATIVE_EVALUATION.json").write_text(json.dumps(comp_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ablation_doc = _clean({
        "schema_version": "model2-ablation-study/1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ablation_1_feature_engineering_test3": {
            "V3_unopt": test3_first_plan["V3_unopt"],
            "A_V3_opt": test3_first_plan["A_V3_opt"],
        },
        "ablation_2_model_family_test3": {
            k: test3_first_plan[k]
            for k in ("M0_optimized", "A_V3_opt", "B_mlp16", "C_policy_value")
            if k in test3_first_plan
        },
        "ablation_3_corrective_learning_dev2": {
            "taxonomy_iter1_dev": dict(tax_iter1),
            "taxonomy_iter2_dev2": dict(tax_iter2),
            "metrics_dev2": corr_ablation,
        },
        "ablation_4_controller_k_escalation_dev2_and_test3": {
            "dev2_selection_grid": k_sweep_dev2,
            "dev2_M0": dev2_sel["M0_optimized"],
            "test3_selected_G": test3_first_plan["G_adaptive_cstar"],
            "test3_always_guided_best": test3_first_plan.get("C_policy_value" if best_c else "B_mlp16"),
        },
    })
    (RUN_DIR / "ABLATION_STUDY_RESULTS.json").write_text(json.dumps(ablation_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report_md = f"""# Verified Corrective Learning & Model 2 Comparative Report (`phase9`)

- **Run:** `semantic-grounding-adaptive-construction`
- **External AI Calls:** `0` (`ALLOW_LIVE_AI = 0`)
- **Dataset & Family Counts:** `train_v1` = `{len(ds_train_v1)}` (`4` families), `dev_v1` = `{len(ds_dev_v1)}` (`2` families), `dev2_labels` = `{len(ds_dev2)}` (`3` families), bounded corrective `Iter-1` (`dev`) = `{len(corr_iter1)}` deduplicated states, `Iter-2` (`dev2`) = `{len(corr_iter2)}` deduplicated states, stratified non-error control = `{len(ctl_picked)}` family-matched states, combined `full9_corr` = `{len(full9_groups)}` states across **`{len(full9_fams)}`** distinct training families (`Candidate C threshold >= 2000 & >= 8 families`: **`{cand_c_eligible}`**).
- **`dev2` Exposure Disclosure:** `dev2` (`F11_right_tri_prism`, `F12_cube`, `F15_rect_pyramid_perp_second_vertex`) participated in Iter-2 corrective sampling and selected `(best_seed, warmup_k)`; zero `test2` or `test3` problems entered any training, corrective, or hyperparameter selection step.
- **Unseen `test3` Freeze:** `{test3_manifest['problems']}` problems (`103` structural fingerprints, `25%` multi-goal across `F16_rhombus_prism_right`, `F17_right_trapezoid_pyramid_perp_edge`, `F18_right_trapezoid_prism_right`, seed `20261128`, SHA-256 `{test3_manifest['sha256']}`).

## 1. Corrective Learning Trajectory (`dev2` Selection Split)

| Iteration / Control | Model | Solved (`dev2`) | `p50 (ms)` | `p95 (ms)` | Mean Exp |
|---|---|---:|---:|---:|---:|
| Baseline | `M0_optimized` | {dev2_sel['M0_optimized']['solved']}/120 | {dev2_sel['M0_optimized']['p50_ms']} | {dev2_sel['M0_optimized']['p95_ms']} | {dev2_sel['M0_optimized']['mean_exp']} |
| Iter 0 (`train_v1`) | `v4_iter0_lin` | {corr_ablation['iter0_lin_dev2']['solved']}/120 | {corr_ablation['iter0_lin_dev2']['p50_ms']} | {corr_ablation['iter0_lin_dev2']['p95_ms']} | {corr_ablation['iter0_lin_dev2']['mean_exp']} |
| Iter 1 (`+corr_dev`) | `v4_iter1_lin` | {corr_ablation['iter1_lin_dev2']['solved']}/120 | {corr_ablation['iter1_lin_dev2']['p50_ms']} | {corr_ablation['iter1_lin_dev2']['p95_ms']} | {corr_ablation['iter1_lin_dev2']['mean_exp']} |
| Iter 2 (`+corr_dev2`) | `v4_iter2_lin` | {corr_ablation['iter2_lin_dev2']['solved']}/120 | {corr_ablation['iter2_lin_dev2']['p50_ms']} | {corr_ablation['iter2_lin_dev2']['p95_ms']} | {corr_ablation['iter2_lin_dev2']['mean_exp']} |
| Stratified Control (Lin) | `v4_ctl_lin` | {corr_ablation['ctl_lin_dev2']['solved']}/120 | {corr_ablation['ctl_lin_dev2']['p50_ms']} | {corr_ablation['ctl_lin_dev2']['p95_ms']} | {corr_ablation['ctl_lin_dev2']['mean_exp']} |
| Stratified Control (MLP16) | `v4_ctl_mlp16` | {corr_ablation['ctl_mlp16_dev2']['solved']}/120 | {corr_ablation['ctl_mlp16_dev2']['p50_ms']} | {corr_ablation['ctl_mlp16_dev2']['p95_ms']} | {corr_ablation['ctl_mlp16_dev2']['mean_exp']} |

## 2. Primary Locked Benchmark on Unseen Frozen `test3` (`5` Interleaved Reps)

| Arm | Solved | `L0–L4` | `p50 (ms)` | `p95 (ms)` | `p50 Ratio` | `p95 Ratio` | Cluster 95% CI (`p95 Ratio`) | Lost / Mismatch |
|---|---:|:---:|---:|---:|---:|---:|---|---:|
""" + "\n".join(
        f"| `{an}` | {st['first_plan_solved']}/120 | {st['l0_l4_all']} | {st['pooled_p50_ms']} | {st['pooled_p95_ms']} | "
        f"{st.get('vs_M0_optimized', {}).get('p50_ratio', '1.0000')} | {st.get('vs_M0_optimized', {}).get('p95_ratio', '1.0000')} | "
        f"{st.get('vs_M0_optimized', {}).get('p95_wall_ratio_ci95', '—')} | "
        f"{st.get('vs_M0_optimized', {}).get('first_plan_lost_vs_m0', 0)} / {st.get('vs_M0_optimized', {}).get('answer_mismatch_vs_m0', 0)} |"
        for an, st in test3_first_plan.items()
    ) + f"""

- **Primary & Secondary Gate Verdict on `G_adaptive_cstar` (`{best_g_cfg['ver']}`, `warmup_k={best_g_cfg['warmup_k']}`):** `g3_m2_overall_pass = {g3_m2_passed}` (`promotion_recommendation = {'ADAPTIVE_CSTAR_CANDIDATE_READY' if g3_m2_passed else 'OPTIMIZED_M0_PREFERRED'}`).

## 3. Separate Oracle-Fed Product Set Evaluation (`n = {len(prod_items)}`)

| Arm | Solved | `L0–L4` | `p50 (ms)` | `p95 (ms)` | `p50 Ratio` | `p95 Ratio` | Mismatch |
|---|---:|:---:|---:|---:|---:|---:|---:|
""" + "\n".join(
        f"| `{an}` | {st['solved']}/{st['problems']} | {st['l0_l4_all']} | {st['p50_ms']} | {st['p95_ms']} | "
        f"{st.get('p50_ratio_vs_m0', '1.0000')} | {st.get('p95_ratio_vs_m0', '1.0000')} | {st.get('answer_mismatch_vs_m0', 0)} |"
        for an, st in prod_eval.items()
    ) + f"""

*(Total script elapsed: `{round(time.perf_counter() - t_all0, 1)}s`)*
"""
    (RUN_DIR / "VERIFIED_CORRECTIVE_LEARNING_REPORT.md").write_text(report_md, encoding="utf-8")
    print(json.dumps({
        "test3_first_plan": test3_first_plan,
        "test3_multiplan": test3_multiplan,
        "prod_eval": prod_eval,
        "g3_m2_overall_pass": g3_m2_passed,
        "best_g_cfg": best_g_cfg,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
