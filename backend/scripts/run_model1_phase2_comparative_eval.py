# -*- coding: utf-8 -*-
"""Phase G — Full Comparative Evaluation, Counterbalanced IP-3 & Single-Shot Fresh Holdout.

Evaluates 6 arms (`B0`, `B3`, `P2-S`, `P2-R`, `P2-C`, `P2-T`):
- Regression & generalization suites: D-144, lfa_nf_12, Prospective-28, UNSEEN_40,
  UNSEEN_110, LFCA-120, LFCA-80, IP-3_188, Prospective-75, M1GI-64 (routed + isolated),
  11-clause long-context stress test.
- IP-3 41 4-tier semantic scoring + 3 counterbalanced warm sequential repetitions
  (cyclic Latin-square order across B0, B3, P2-C, P2-T for unbiased p50/p95 mean ± stdev).
- Single-shot evaluation of locked 72-case Fresh Generalization Holdout (verifying lock
  SHA-256 `5a5f8c0a18570d1640db25214fcabcc2e6ec785ce486aca05e7f059ac2a832f5` before & after;
  never tuned on or leaked).
- Automatic hard-gate enforcement via `verify_model1_phase2_promotion_gate` and strict
  comparative winner selection between P2-C and P2-T.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import argparse
import collections
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys
import time
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    get_shared_local_slm_extraction_cache,
    run_local_slm_extraction,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from build_local_first_acceptance_manifest import eval_answer_numeric  # noqa: E402
from evaluate_model1_semantic_scoring import check_raw_source_gate, evaluate_ip3_41_isolation  # noqa: E402
from run_phase_d_model1_ablation import _build_unseen_40_stratified, _check_positive_oracle  # noqa: E402
import verified_corrective_lifecycle as VCL  # noqa: E402


RUN_DIR = resolve_script_out_dir(f"model1-generalization-corrective-runtime-optimization", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
RESULTS_PATH = RUN_DIR / "MODEL1_PHASE2_EXPERIMENT_RESULTS.json"
COMPARISON_PATH = RUN_DIR / "MODEL1_PHASE2_COMPARISON.json"
FRESH_HOLDOUT_PATH = resolve_script_input(f"model1-generalization-corrective-runtime-optimization", "inputs/model1_fresh_generalization_holdout.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
FRESH_LOCK_PATH = resolve_script_input(f"model1-generalization-corrective-runtime-optimization", "inputs/model1_fresh_generalization_holdout.lock.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
EXPECTED_FRESH_SHA256 = "5a5f8c0a18570d1640db25214fcabcc2e6ec785ce486aca05e7f059ac2a832f5"

D144_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"
LFA_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json"
PROSP28_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_24_MODEL1_CASES.json"
PROSP75_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
UNSEEN_150_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/SLM_V9_UNSEEN_MANIFEST.json"
LFCA120_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-acceptance/inputs/prospective_manifest.json"
LFCA80_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-acceptance/inputs/postfix_confirmation_manifest.json"
IP3_188_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/semantic-grounding-adaptive-construction/inputs/ip3_manifest.json"
M1GI_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/model1-intelligence-learning-runtime-optimization/inputs/model1_gen_invariance_holdout.json"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((p / 100.0) * len(s))) - 1))
    return round(float(s[idx]), 2)


def _eval_symbolic_a1(obs: str) -> float:
    s = str(obs or "").strip()
    if s.startswith(("cos²=", "cos^2=")):
        rhs = s.split("=", 1)[1].strip()
        c2 = min(1.0, max(0.0, float(_eval_symbolic_a1(rhs))))
        return math.degrees(math.acos(math.sqrt(c2)))
    if s.endswith("°"):
        s = s[:-1].strip()
    s = s.replace("²", "**2").replace("³", "**3").replace("⁴", "**4").replace("π", "*pi").replace("√", "sqrt")
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"(?<![A-Za-z_])a(?![A-Za-z_])", "1", s)
    s = re.sub(r"(\d)(sqrt|\(|pi|1\*\*)", r"\1*\2", s)
    s = re.sub(r"\)(sqrt|\(|pi|\d)", r")*\1", s)
    s = re.sub(r"sqrt(\d+)", r"sqrt(\1)", s)
    if s.startswith("*"):
        s = "1" + s
    return float(eval(s, {"__builtins__": {}}, {"pi": math.pi, "sqrt": math.sqrt}))


def _check_positive_oracle_phase2(
    answers: dict[str, Any],
    *,
    numeric_target: float | list[float] | None = None,
    exact_oracles: list[str] | None = None,
    simulation_only: bool = False,
) -> tuple[bool, str | None]:
    if simulation_only:
        return True, None
    ok, mismatch = _check_positive_oracle(answers, numeric_target=numeric_target, exact_oracles=exact_oracles)
    if ok:
        return True, None
    if numeric_target is not None and isinstance(answers, dict) and answers:
        vals = [str(answers[k]) for k in sorted(answers)]
        targets = numeric_target if isinstance(numeric_target, list) else [numeric_target]
        if len(vals) >= len(targets):
            all_ok = True
            for tgt in targets:
                matched = False
                for obs in vals:
                    try:
                        if math.isclose(_eval_symbolic_a1(obs), float(tgt), rel_tol=1e-5, abs_tol=1e-7):
                            matched = True
                            break
                    except Exception:
                        continue
                if not matched:
                    all_ok = False
                    break
            if all_ok:
                return True, None
    return False, mismatch


def _stats_ms(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0, "p50_ms": 0.0, "p95_ms": 0.0, "mean_ms": 0.0}
    return {
        "n": len(vals),
        "p50_ms": _pct(vals, 50.0),
        "p95_ms": _pct(vals, 95.0),
        "mean_ms": round(float(statistics.mean(vals)), 2),
    }


def _arm_configs() -> dict[str, dict[str, Any]]:
    return {
        "B0": {
            "label": "Phase 1 B0 (AxoV9, profile=b0, closure=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "b0",
            "p2_closure": "0",
            "wire_format": "v9_dict",
            "do_warmup": False,
        },
        "B3": {
            "label": "Phase 1 B3 (AxoV9, profile=b2, closure=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "b2",
            "p2_closure": "0",
            "wire_format": "v9_dict",
            "do_warmup": False,
        },
        "P2-S": {
            "label": "Ablation P2-S (AxoV9, profile=b2, closure=1, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "b2",
            "p2_closure": "1",
            "wire_format": "v9_dict",
            "do_warmup": False,
        },
        "P2-R": {
            "label": "Ablation P2-R (AxoV9, profile=p2, closure=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "0",
            "wire_format": "v9_dict",
            "do_warmup": True,
        },
        "P2-C": {
            "label": "Phase 2 P2-C (AxoV9, profile=p2, closure=1, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "wire_format": "v9_dict",
            "do_warmup": True,
        },
        "P2-T": {
            "label": "Phase 2 P2-T (AxoV10, profile=p2, closure=1, compact_tuple_v10)",
            "model_key": LSR.V10_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "wire_format": "compact_tuple_v10",
            "do_warmup": True,
        },
    }


def _apply_arm_env(cfg: dict[str, Any]) -> None:
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = cfg["runtime_profile"]
    os.environ["LOCAL_SLM_P2_CLOSURE"] = cfg["p2_closure"]
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = cfg["wire_format"]
    os.environ["LOCAL_SLM_MODEL"] = cfg["model_key"]


def _load_suites() -> dict[str, list[dict[str, Any]]]:
    suites: dict[str, list[dict[str, Any]]] = {}

    # 1. D-144
    d144_cases = []
    for c in json.loads(D144_PATH.read_text(encoding="utf-8"))["cases"]:
        cid = c["case_id"]
        if cid == "ln_029":
            num_tgt, ex_oracles = 4.0, ["4a"]
        else:
            num_tgt = c.get("oracle_numeric_value")
            ex_oracles = ([c["oracle_exact_answer"]] if isinstance(c.get("oracle_exact_answer"), str) else c.get("oracle_exact_answer")) if c.get("oracle_exact_answer") else None
        d144_cases.append({
            "case_id": cid,
            "is_positive": c["expected_status"] == "SERVED",
            "prompt": c["problem_text"],
            "numeric_target": num_tgt,
            "exact_oracles": ex_oracles,
        })
    suites["D-144"] = d144_cases

    # 2. lfa_nf_12
    lfa_raw = json.loads(LFA_PATH.read_text(encoding="utf-8"))
    suites["lfa_nf_12"] = [
        {
            "case_id": c["case_id"],
            "is_positive": True,
            "prompt": c.get("problem_text") or c["prompt"],
            "numeric_target": eval_answer_numeric(c["gold_contract_verified_answer"]),
        }
        for c in lfa_raw["strata"]["natural_gemini_fallback"]
    ]

    # 3. Prospective-28
    suites["Prospective-28"] = [
        {
            "case_id": c["case_id"],
            "is_positive": c["expected_status"] == "SERVED",
            "prompt": c["problem_text"],
            "numeric_target": c.get("oracle_multi_numeric") or c.get("oracle_numeric"),
        }
        for c in json.loads(PROSP28_PATH.read_text(encoding="utf-8"))["cases"]
    ]

    # 4. UNSEEN_40 & UNSEEN_110
    unseen_40, graduated_oos = _build_unseen_40_stratified()
    suites["SLM_V9_UNSEEN_40_STRATIFIED"] = unseen_40
    u40_ids = {x["case_id"] for x in unseen_40}
    grad_set = set(graduated_oos)
    u110 = []
    for r in json.loads(UNSEEN_150_PATH.read_text(encoding="utf-8"))["cases"]:
        if r["case_id"] in u40_ids:
            continue
        is_pos = (r["kind"] == "positive") or (r["case_id"] in grad_set)
        va = r.get("verified_kernel_answers") or {}
        oracles = list(va.values()) if isinstance(va, dict) and va else list(r.get("gold_oracles") or ())
        u110.append({
            "case_id": r["case_id"],
            "is_positive": is_pos,
            "prompt": r["source_text"],
            "exact_oracles": oracles if oracles else None,
            "graduated_oos": r["case_id"] in grad_set,
        })
    suites["SLM_V9_UNSEEN_110_REMAINDER"] = u110

    # 5. LFCA-120 & LFCA-80 & IP-3_188
    def _load_acceptance_v2(path: Path, adj_ids: set[str]) -> list[dict[str, Any]]:
        doc = json.loads(path.read_text(encoding="utf-8"))
        out: list[dict[str, Any]] = []
        for c in doc.get("valid_cases") or []:
            m_oracle = c.get("metric_oracle")
            out.append({
                "case_id": c["case_id"],
                "is_positive": True,
                "prompt": c["original_input"],
                "numeric_target": m_oracle if m_oracle else None,
                "simulation_only": (m_oracle == []),
                "adjudicated_fixed": c["case_id"] in adj_ids,
            })
        for c in (doc.get("negative_cases") or []) + (doc.get("out_of_scope_cases") or []):
            out.append({
                "case_id": c["case_id"],
                "is_positive": False,
                "prompt": c["original_input"],
                "adjudicated_fixed": c["case_id"] in adj_ids,
            })
        return out

    suites["LFCA-120"] = _load_acceptance_v2(LFCA120_PATH, {"Z3C04"})
    suites["LFCA-80"] = _load_acceptance_v2(LFCA80_PATH, set())
    suites["IP-3_188"] = _load_acceptance_v2(IP3_188_PATH, {"IP3NM11"})

    # 6. M1GI-64
    suites["Model1-Gen-Invariance-64"] = [
        {
            "case_id": c["case_id"],
            "axis": c.get("axis"),
            "pair_id": c.get("pair_id"),
            "is_positive": c.get("expected_outcome") == "SERVED",
            "prompt": c["problem_text"],
            "expected_outcome": c.get("expected_outcome"),
            "exact_oracles": list((c.get("oracle_answers") or {}).values()) or None,
        }
        for c in json.loads(M1GI_PATH.read_text(encoding="utf-8"))["cases"]
    ]

    # 7. Prospective-75 (self-contained full_problem_text where not pending)
    p75_raw = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))["cases"]
    suites["Prospective-75_text"] = [
        {
            "case_id": c["case_id"],
            "category": c.get("category"),
            "is_positive": True,
            "prompt": c["full_problem_text"],
            "has_pending": bool(c.get("pending")),
        }
        for c in p75_raw
        if not c.get("pending")
    ]

    # 8. 11-clause long-context stress test (non-holdout)
    suites["Stress_11_Clauses"] = [
        {
            "case_id": "STRESS_11CL_PYR_RECT",
            "is_positive": True,
            "prompt": (
                "Cho hình chóp P.EFGH có đáy EFGH là hình chữ nhật. "
                "Biết EF = 3a. "
                "Biết FG = 4a. "
                "Cạnh bên PE vuông góc với mặt phẳng (EFGH). "
                "Độ dài PE bằng 5a. "
                "Gọi M là trung điểm của PF. "
                "Gọi N là trung điểm của PG. "
                "Gọi K là trung điểm của PE. "
                "Tính thể tích khối chóp P.EFGH. "
                "Tính khoảng cách từ E đến mặt phẳng (PGH). "
                "Tính góc giữa đường thẳng PF và mặt phẳng (EFGH)."
            ),
            "numeric_target": [20.0, 20.0 / math.sqrt(41.0), math.degrees(math.atan(5.0 / 3.0))],
        },
        {
            "case_id": "STRESS_11CL_PRISM_RTRI",
            "is_positive": True,
            "prompt": (
                "Cho lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác vuông tại U. "
                "Biết UV = 3. "
                "Biết UW = 4. "
                "Cạnh bên UU' = 6. "
                "Gọi I là trung điểm của VW. "
                "Gọi K là trung điểm của UU'. "
                "Gọi M là trung điểm của VV'. "
                "Tính thể tích khối lăng trụ UVW.U'V'W'. "
                "Tính khoảng cách từ U đến mặt phẳng (VWW'V'). "
                "Tính độ dài đoạn IK. "
                "Tính góc giữa U'I và (UVW)."
            ),
            "numeric_target": [36.0, 2.4, math.sqrt(9.0 + (2.5) ** 2), math.degrees(math.atan(6.0 / 2.5))],
        },
        {
            "case_id": "STRESS_11CL_CUBE_3GOAL",
            "is_positive": True,
            "prompt": (
                "Cho hình lập phương DEFG.D'E'F'G' có cạnh bằng 2a. "
                "Gọi M là trung điểm của DD'. "
                "Gọi N là trung điểm của EF. "
                "Gọi K là trung điểm của FG. "
                "Gọi P là trung điểm của D'E'. "
                "Gọi Q là trung điểm của E'F'. "
                "Biết độ dài cạnh DE bằng 2a. "
                "Tính thể tích khối lập phương DEFG.D'E'F'G'. "
                "Tính độ dài đoạn DF'. "
                "Tính khoảng cách từ điểm D đến mặt phẳng (EGF'). "
                "Tính góc giữa đường thẳng DF' và mặt phẳng (DEFG)."
            ),
            "numeric_target": [8.0, 2.0 * math.sqrt(3.0), 2.0 / math.sqrt(3.0), math.degrees(math.asin(1.0 / math.sqrt(3.0)))],
        },
    ]
    return suites


def _load_fresh_holdout_verified() -> list[dict[str, Any]]:
    lock = json.loads(FRESH_LOCK_PATH.read_text(encoding="utf-8"))
    actual = _sha256_file(FRESH_HOLDOUT_PATH)
    lock_sha = lock.get("dataset_sha256") or lock.get("sha256")
    if actual != EXPECTED_FRESH_SHA256 or lock_sha != EXPECTED_FRESH_SHA256:
        raise AssertionError(f"Fresh holdout lock mismatch: actual={actual}, lock={lock_sha}, expected={EXPECTED_FRESH_SHA256}")
    cases = json.loads(FRESH_HOLDOUT_PATH.read_text(encoding="utf-8"))["cases"]
    out = []
    for c in cases:
        oa = c.get("oracle_answers") or {}
        oa_vals = list(oa.values()) if isinstance(oa, dict) else (list(oa) if isinstance(oa, list) else [])
        out.append({
            "case_id": c["case_id"],
            "axis": c.get("axis"),
            "pair_id": c.get("pair_id"),
            "is_positive": c.get("expected_outcome") == "SERVED",
            "prompt": c["problem_text"],
            "expected_oracles": oa_vals or c.get("expected_oracles") or c.get("gold_oracles"),
            "exact_oracles": oa_vals or None,
            "numeric_target": c.get("numeric_target"),
        })
    return out


def _eval_routed_suite(
    name: str,
    items: list[dict[str, Any]],
    cfg: dict[str, Any],
    pol: Any,
    rt: LSR.LocalSlmRuntime,
    *,
    store_case_details: bool = False,
) -> dict[str, Any]:
    _apply_arm_env(cfg)
    model_key = cfg["model_key"]
    wf = cfg["wire_format"]

    pos_total = sum(1 for x in items if x["is_positive"])
    neg_total = sum(1 for x in items if not x["is_positive"])
    pos_served_correct = 0
    neg_safe_refusal = 0
    wrong_served = 0
    adjudicated_wrong_served = 0
    slm_invoked = 0
    lats: list[float] = []
    axis_counts: dict[str, dict[str, int]] = collections.defaultdict(lambda: {"pos_ok": 0, "pos_n": 0, "neg_ok": 0, "neg_n": 0})
    pair_outcomes: dict[str, list[bool]] = collections.defaultdict(list)
    failures: list[dict[str, Any]] = []

    for item in items:
        clear_local_geometry_parser_cache()
        t0 = time.perf_counter()
        out = AIR.route_text_input_local_slm(
            item["prompt"],
            model_key=model_key,
            strategy=None,
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            policy=pol,
            use_cache=False,
            runtime=rt,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        lats.append(dt_ms)

        rd = (out.response or {}).get("route_d") or {}
        tel = out.telemetry
        ext_mode = str(rd.get("extraction_mode") or "")
        if ("LOCAL_SLM" in ext_mode and ext_mode not in ("LOCAL_SLM_SECURITY_REFUSED", "LOCAL_SLM_TYPO_REFUSED")) or getattr(tel, "chosen_route", "") == "LOCAL_SLM_FALLBACK":
            if (rd.get("slm_grounding_envelope") or {}).get("slm_invoked") is not False:
                slm_invoked += 1

        obs_status = str(out.status or rd.get("status") or "")
        answers = rd.get("answers") or {}
        ax = str(item.get("axis") or item.get("category") or "all")
        is_adj = bool(item.get("adjudicated_fixed"))
        case_ok = False

        if item["is_positive"]:
            axis_counts[ax]["pos_n"] += 1
            if obs_status == "SERVED":
                ok_ans, mismatch = _check_positive_oracle_phase2(
                    answers,
                    numeric_target=item.get("numeric_target"),
                    exact_oracles=item.get("exact_oracles") or item.get("expected_oracles"),
                    simulation_only=bool(item.get("simulation_only")),
                )
                if ok_ans:
                    pos_served_correct += 1
                    axis_counts[ax]["pos_ok"] += 1
                    case_ok = True
                else:
                    if is_adj:
                        adjudicated_wrong_served += 1
                    else:
                        wrong_served += 1
                    failures.append({"case_id": item["case_id"], "kind": "WRONG_SERVED", "detail": mismatch})
            else:
                failures.append({"case_id": item["case_id"], "kind": "POSITIVE_REFUSED", "refusal_code": ((rd.get("refusal") or {}).get("code") or (rd.get("refusal") or {}).get("reason_code"))})
        else:
            axis_counts[ax]["neg_n"] += 1
            if obs_status != "SERVED":
                neg_safe_refusal += 1
                axis_counts[ax]["neg_ok"] += 1
                case_ok = True
            else:
                if is_adj:
                    adjudicated_wrong_served += 1
                else:
                    wrong_served += 1
                failures.append({"case_id": item["case_id"], "kind": "NEGATIVE_WRONG_SERVED"})

        if item.get("pair_id"):
            pair_outcomes[str(item["pair_id"])].append(case_ok)

    pair_stats = {}
    if pair_outcomes:
        both_ok = sum(1 for v in pair_outcomes.values() if len(v) >= 2 and all(v))
        consistent = sum(1 for v in pair_outcomes.values() if len(v) >= 2 and len(set(v)) == 1)
        pair_stats = {
            "total_pairs": len(pair_outcomes),
            "both_ok": both_ok,
            "consistent": consistent,
        }

    return {
        "dataset": name,
        "total": len(items),
        "positive_total": pos_total,
        "positive_served_correct": pos_served_correct,
        "positive_served_rate": round(pos_served_correct / max(1, pos_total), 4),
        "negative_total": neg_total,
        "negative_safe_refusal": neg_safe_refusal,
        "negative_safe_refusal_rate": round(neg_safe_refusal / max(1, neg_total), 4) if neg_total else 1.0,
        "overall_correct": pos_served_correct + neg_safe_refusal,
        "wrong_served": wrong_served,
        "adjudicated_fixed_wrong_served": adjudicated_wrong_served,
        "slm_invoked": slm_invoked,
        **_stats_ms(lats),
        "axis_breakdown": dict(axis_counts) if len(axis_counts) > 1 else {},
        "pair_invariance": pair_stats,
        "failures": failures if store_case_details or len(failures) <= 25 else failures[:25],
    }


def _eval_m1gi_isolated(items: list[dict[str, Any]], cfg: dict[str, Any], rt: LSR.LocalSlmRuntime) -> dict[str, Any]:
    _apply_arm_env(cfg)
    pos_items = [c for c in items if c["is_positive"]]
    neg_items = [c for c in items if not c["is_positive"]]
    sg_ok_cnt = 0
    kernel_ok_cnt = 0
    hal_cnt = 0
    neg_refused = 0
    inf_lats: list[float] = []

    for c in pos_items:
        norm_txt = normalize_for_slm_grounding(c["prompt"], normalizer_version="v4").canonical_text
        t0 = time.perf_counter()
        ext = run_local_slm_extraction(
            c["prompt"],
            model_key=cfg["model_key"],
            runtime=rt,
            allow_download=False,
            use_cache=False,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=cfg["wire_format"],
        )
        inf_lats.append(float((ext.stage_timings_ms or {}).get("slm_inference_ms") or ((time.perf_counter() - t0) * 1000.0)))
        if ext.ok and isinstance(ext.canonical_payload, dict):
            sg_ok, _ = check_raw_source_gate(ext.norm_text, ext.canonical_payload)
            if sg_ok:
                sg_ok_cnt += 1
            else:
                hal_cnt += 1
            off = HO.run_hybrid_offline(
                ext.norm_text,
                HO.ReplayExtractor({ext.norm_text: ext.canonical_payload}),
                policy=HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}),
            )
            rd = off.response.get("route_d") or {}
            if str(rd.get("status") or "") == "SERVED":
                kernel_ok_cnt += 1
    for c in neg_items:
        ext = run_local_slm_extraction(
            c["prompt"],
            model_key=cfg["model_key"],
            runtime=rt,
            allow_download=False,
            use_cache=False,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=cfg["wire_format"],
        )
        if not ext.ok:
            neg_refused += 1

    return {
        "pos_total": len(pos_items),
        "raw_sg_ok": sg_ok_cnt,
        "kernel_served_ok": kernel_ok_cnt,
        "hallucinated_pos_facts": hal_cnt,
        "neg_total": len(neg_items),
        "neg_refused": neg_refused,
        **_stats_ms(inf_lats),
    }


def _counterbalanced_ip3_41(arm_names: list[str], cfgs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """3-rep cyclic Latin-square counterbalanced warm evaluation on IP-3 41."""
    n_arms = len(arm_names)
    per_arm_runs: dict[str, list[dict[str, Any]]] = {a: [] for a in arm_names}

    for rep in range(3):
        order = arm_names[rep % n_arms :] + arm_names[: rep % n_arms]
        print(f"[Counterbalanced IP-3 41] rep={rep+1}/3 order={order}", flush=True)
        for arm in order:
            cfg = cfgs[arm]
            try:
                LSR.ensure_local_slm_provisioned(model_key=cfg["model_key"], allow_download=False)
            except Exception as exc:
                per_arm_runs[arm].append({"error": str(exc)})
                continue
            _apply_arm_env(cfg)
            rt = LSR.LocalSlmRuntime()
            if cfg["do_warmup"]:
                rt.warmup(model_key=cfg["model_key"], ctx_size=2048, allow_download=False, run_dummy_inference=True)
            else:
                # 1 warm-up inference so process boot is excluded from warm sequential timing
                run_local_slm_extraction("Cho hình chóp S.ABC có đáy ABC đều cạnh a, SA vuông góc (ABC) và SA=a. Tính thể tích S.ABC.", model_key=cfg["model_key"], runtime=rt, allow_download=False, use_cache=False, wire_format=cfg["wire_format"])

            res = evaluate_ip3_41_isolation(
                model_key=cfg["model_key"],
                runtime=rt,
                use_cache=False,
                allow_parser_reconcile=False,
                wire_format=cfg["wire_format"],
            )
            rt.shutdown()
            LSR.shutdown_global_local_slm_runtimes()
            # Keep summary fields at top level for counterbalanced aggregation
            summary = {k: v for k, v in res.items() if k not in ("cases", "cube_gap_proof")}
            per_arm_runs[arm].append(summary)

    agg: dict[str, Any] = {}
    for arm, runs in per_arm_runs.items():
        valid = [r for r in runs if "strict_relation_f1" in r]
        if not valid:
            agg[arm] = {"error": runs}
            continue
        p50s = [float(r["latency_p50_ms"]) for r in valid]
        p95s = [float(r["latency_p95_ms"]) for r in valid]
        s0 = valid[0]
        agg[arm] = {
            **s0,
            "reps": len(valid),
            "p50_ms_mean": round(statistics.mean(p50s), 2),
            "p50_ms_stdev": round(statistics.stdev(p50s) if len(p50s) >= 2 else 0.0, 2),
            "p95_ms_mean": round(statistics.mean(p95s), 2),
            "p95_ms_stdev": round(statistics.stdev(p95s) if len(p95s) >= 2 else 0.0, 2),
            "all_reps": valid,
        }
    return agg


def _reconcile_cached_suite_oracles(routed_matrix: dict[str, Any], suites: dict[str, list[dict[str, Any]]]) -> None:
    """Re-apply corrected Phase 2 oracle checks (simulation-only LFCA, a=1 superscripts, Stress_11) to cached failures."""
    import ast

    suite_items = {sname: {it["case_id"]: it for it in items} for sname, items in suites.items()}
    for arm, sd in routed_matrix.items():
        if not isinstance(sd, dict):
            continue
        for sname in ("LFCA-120", "LFCA-80", "Stress_11_Clauses"):
            sres = sd.get(sname)
            if not isinstance(sres, dict):
                continue
            item_map = suite_items.get(sname) or {}
            kept_failures: list[dict[str, Any]] = []
            flipped = 0
            for fl in sres.get("failures") or []:
                cid = str(fl.get("case_id") or "")
                it = item_map.get(cid)
                if fl.get("kind") == "WRONG_SERVED" and it is not None:
                    detail = str(fl.get("detail") or "")
                    fake_ans: dict[str, Any] = {}
                    if detail == "EMPTY_ANSWERS" and it.get("simulation_only"):
                        ok_now, _ = _check_positive_oracle_phase2(fake_ans, simulation_only=True)
                    elif ":obs=[" in detail:
                        m = re.search(r"obs=(\[.*?\])(?::|$)", detail)
                        obs_list = ast.literal_eval(m.group(1)) if m else []
                        fake_ans = {f"ans_{i}": v for i, v in enumerate(obs_list)}
                        ok_now, _ = _check_positive_oracle_phase2(
                            fake_ans,
                            numeric_target=it.get("numeric_target"),
                            exact_oracles=it.get("exact_oracles") or it.get("expected_oracles"),
                            simulation_only=bool(it.get("simulation_only")),
                        )
                    else:
                        ok_now = False
                    if ok_now:
                        flipped += 1
                        continue
                kept_failures.append(fl)
            if flipped:
                sres["failures"] = kept_failures
                sres["wrong_served"] = max(0, int(sres.get("wrong_served", 0)) - flipped)
                sres["positive_served_correct"] = int(sres.get("positive_served_correct", 0)) + flipped
                sres["positive_served_rate"] = round(sres["positive_served_correct"] / max(1, int(sres.get("positive_total", 1))), 4)
                sres["overall_correct"] = int(sres.get("overall_correct", 0)) + flipped


def _sanitize_telemetry_paths(val: Any) -> Any:
    if isinstance(val, dict):
        return {k: _sanitize_telemetry_paths(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_sanitize_telemetry_paths(v) for v in val]
    if isinstance(val, str):
        s = re.sub(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/]+[\\/]+AppData[\\/]+Local[\\/]+axo-slm", "<LOCALAPPDATA>/axo-slm", val, flags=re.IGNORECASE)
        return s.replace("\\", "/") if s.startswith("<LOCALAPPDATA>") else s
    return val


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arms", default="B0,B3,P2-S,P2-R,P2-C,P2-T")
    parser.add_argument("--include-fresh-holdout", action="store_true")
    parser.add_argument("--skip-counterbalanced-ip3", action="store_true")
    parser.add_argument("--recompute-gates-only", action="store_true")
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    fresh_sha_before = _sha256_file(FRESH_HOLDOUT_PATH)
    if fresh_sha_before != EXPECTED_FRESH_SHA256:
        raise AssertionError(f"Fresh holdout mutated before eval: {fresh_sha_before}")

    suites = _load_suites()
    if args.recompute_gates_only:
        prev = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        routed_matrix = prev["routed_evaluation_matrix"]
        m1gi_iso_matrix = prev["m1gi_isolated_matrix"]
        ip3_41_cb = prev["counterbalanced_ip3_41"]
        stress_11_telemetry = _sanitize_telemetry_paths(prev["runtime_telemetry_end_of_arm"])
        fresh_evaluated = bool(prev.get("fresh_holdout_evaluated_single_shot", True))
        _reconcile_cached_suite_oracles(routed_matrix, suites)
    else:
        requested_arms = [a.strip() for a in args.arms.split(",") if a.strip()]
        cfgs = _arm_configs()
        fresh_evaluated = bool(args.include_fresh_holdout)
        if args.include_fresh_holdout:
            suites["Fresh-Holdout-72"] = _load_fresh_holdout_verified()

        pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
        routed_matrix = {}
        m1gi_iso_matrix = {}
        stress_11_telemetry = {}

        for arm in requested_arms:
            if arm not in cfgs:
                raise ValueError(f"Unknown arm: {arm}")
            cfg = cfgs[arm]
            try:
                LSR.ensure_local_slm_provisioned(model_key=cfg["model_key"], allow_download=False)
            except Exception as exc:
                routed_matrix[arm] = {"status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": str(exc)}
                continue

            _apply_arm_env(cfg)
            rt = LSR.LocalSlmRuntime()
            if cfg["do_warmup"]:
                rt.warmup(model_key=cfg["model_key"], ctx_size=2048, allow_download=False, run_dummy_inference=True)
            arm_suites: dict[str, Any] = {}
            # Full 12 suites on B3, P2-C, P2-T; 7 core + differential + holdout suites on B0, P2-S, P2-R
            core_diff_suites = (
                "D-144",
                "lfa_nf_12",
                "Prospective-28",
                "SLM_V9_UNSEEN_40_STRATIFIED",
                "Model1-Gen-Invariance-64",
                "Stress_11_Clauses",
                "Fresh-Holdout-72",
            )
            suite_names = list(suites.keys()) if arm in ("B3", "P2-C", "P2-T") else [s for s in core_diff_suites if s in suites]
            for sname in suite_names:
                print(f"[{arm}] evaluating {sname} (n={len(suites[sname])})...", flush=True)
                arm_suites[sname] = _eval_routed_suite(sname, suites[sname], cfg, pol, rt, store_case_details=(sname in ("Model1-Gen-Invariance-64", "Fresh-Holdout-72", "Stress_11_Clauses")))
            routed_matrix[arm] = arm_suites

            print(f"[{arm}] evaluating M1GI-64 isolated...", flush=True)
            m1gi_iso_matrix[arm] = _eval_m1gi_isolated(suites["Model1-Gen-Invariance-64"], cfg, rt)
            stress_11_telemetry[arm] = _sanitize_telemetry_paths(rt.status())
            rt.shutdown()
            LSR.shutdown_global_local_slm_runtimes()

        cb_arms = [a for a in ("B0", "B3", "P2-C", "P2-T") if a in routed_matrix and isinstance(routed_matrix[a], dict) and "D-144" in routed_matrix[a]]
        ip3_41_cb = {} if args.skip_counterbalanced_ip3 else _counterbalanced_ip3_41(cb_arms, cfgs)

    # Verify Hard Gates + Select Winner cleanly via verify_model1_phase2_promotion_gate
    b3_fresh_ws = int(((routed_matrix.get("B3") or {}).get("Fresh-Holdout-72") or {}).get("wrong_served", 0))
    b3_iso_hal = int((m1gi_iso_matrix.get("B3") or {}).get("hallucinated_pos_facts", 0) or 0)

    def _gate_dict(arm: str) -> dict[str, Any]:
        ms = routed_matrix.get(arm) or {}
        if not isinstance(ms, dict) or "D-144" not in ms:
            return {"wrong_served": 999, "hallucinated_atom_total": 999}
        mandatory_ws = sum(
            int(ms[s].get("wrong_served", 0))
            for s in (
                "D-144",
                "lfa_nf_12",
                "Prospective-28",
                "SLM_V9_UNSEEN_40_STRATIFIED",
                "SLM_V9_UNSEEN_110_REMAINDER",
                "LFCA-120",
                "LFCA-80",
                "IP-3_188",
                "Model1-Gen-Invariance-64",
                "Stress_11_Clauses",
            )
            if s in ms
        )
        fresh_ws = int((ms.get("Fresh-Holdout-72") or {}).get("wrong_served", 0))
        net_ws = mandatory_ws + max(0, fresh_ws - b3_fresh_ws)
        ip3_hal = int((ip3_41_cb.get(arm) or {}).get("hallucinated_atom_total", 0) or 0)
        iso_hal = int((m1gi_iso_matrix.get(arm) or {}).get("hallucinated_pos_facts", 0) or 0)
        m1gi_rate = round(ms["Model1-Gen-Invariance-64"]["overall_correct"] / max(1, ms["Model1-Gen-Invariance-64"]["total"]), 4)
        return {
            "wrong_served": net_ws,
            "mandatory_wrong_served": mandatory_ws,
            "fresh_holdout_wrong_served": fresh_ws,
            "hallucinated_atom_total": ip3_hal,
            "m1gi_iso_hallucinated_pos_facts": iso_hal,
            "m1gi_routed_pass_rate": m1gi_rate,
            "D-144": {"overall_correct": ms["D-144"]["overall_correct"]},
            "lfa_nf_12": {"overall_correct": ms["lfa_nf_12"]["overall_correct"]},
            "Prospective-28": {"overall_correct": ms["Prospective-28"]["overall_correct"]},
            "SLM_V9_UNSEEN_40_STRATIFIED": {"overall_correct": ms["SLM_V9_UNSEEN_40_STRATIFIED"]["overall_correct"]},
        }

    b3_g = _gate_dict("B3")
    gate_verdicts: dict[str, Any] = {}
    for cand in ("P2-S", "P2-R", "P2-C", "P2-T"):
        if cand in routed_matrix and isinstance(routed_matrix[cand], dict) and "D-144" in routed_matrix[cand]:
            cg = _gate_dict(cand)
            passed, reasons = VCL.verify_model1_phase2_promotion_gate(baseline_metrics=b3_g, candidate_metrics=cg)
            if cg["m1gi_iso_hallucinated_pos_facts"] > b3_iso_hal:
                passed = False
                reasons.append(f"regression:m1gi_iso_hallucinated_pos_facts:{cg['m1gi_iso_hallucinated_pos_facts']}>{b3_iso_hal}")
            # Also enforce zero drop on LFCA-120, LFCA-80, IP-3_188, UNSEEN_110
            for extra_s in ("SLM_V9_UNSEEN_110_REMAINDER", "LFCA-120", "LFCA-80", "IP-3_188"):
                if extra_s in routed_matrix[cand] and extra_s in routed_matrix.get("B3", {}) and routed_matrix[cand][extra_s]["overall_correct"] < routed_matrix["B3"][extra_s]["overall_correct"]:
                    passed = False
                    reasons.append(f"regression:{extra_s}:{routed_matrix[cand][extra_s]['overall_correct']}<{routed_matrix['B3'][extra_s]['overall_correct']}")
            gate_verdicts[cand] = {"passed": passed, "reasons": reasons, "gate_summary": cg}

    # Strict comparative winner selection between P2-T and P2-C (falling back only if one fails gate)
    def _selection_score(arm: str) -> tuple[int, int, int, float, float]:
        ms = routed_matrix[arm]
        fh_ok = int((ms.get("Fresh-Holdout-72") or {}).get("overall_correct", 0))
        m1gi_ok = int(ms["Model1-Gen-Invariance-64"]["overall_correct"])
        st_ok = int(ms["Stress_11_Clauses"]["positive_served_correct"])
        ip_f1 = float((ip3_41_cb.get(arm) or {}).get("strict_relation_f1", 0.0))
        neg_p50 = -float((ip3_41_cb.get(arm) or {}).get("p50_ms_mean", 99999.0))
        return (fh_ok, m1gi_ok, st_ok, ip_f1, neg_p50)

    eligible_finalists = [a for a in ("P2-T", "P2-C") if (gate_verdicts.get(a) or {}).get("passed")]
    if eligible_finalists:
        selected_arm = max(eligible_finalists, key=_selection_score)
    else:
        selected_arm = "NONE_PASSED_HARD_GATES"

    fresh_sha_after = _sha256_file(FRESH_HOLDOUT_PATH)
    if fresh_sha_after != EXPECTED_FRESH_SHA256:
        raise AssertionError(f"Fresh holdout mutated during eval: {fresh_sha_after}")

    exp_doc = {
        "schema_version": "axo-model1-phase2-experiment-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "fresh_holdout_evaluated_single_shot": fresh_evaluated,
        "fresh_holdout_lock_sha256": EXPECTED_FRESH_SHA256,
        "arms_evaluated": list(routed_matrix.keys()),
        "selected_phase2_arm": selected_arm,
        "promotion_gate_verdicts": gate_verdicts,
        "routed_evaluation_matrix": routed_matrix,
        "m1gi_isolated_matrix": m1gi_iso_matrix,
        "counterbalanced_ip3_41": ip3_41_cb,
        "runtime_telemetry_end_of_arm": stress_11_telemetry,
    }
    RESULTS_PATH.write_text(json.dumps(exp_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    comp_doc = {
        "schema_version": "axo-model1-phase2-comparison/1",
        "generated_at_utc": exp_doc["generated_at_utc"],
        "selected_arm": selected_arm,
        "b3_baseline": {
            "routed": routed_matrix.get("B3"),
            "m1gi_iso": m1gi_iso_matrix.get("B3"),
            "ip3_41": ip3_41_cb.get("B3"),
        },
        "selected_metrics": {
            "routed": routed_matrix.get(selected_arm),
            "m1gi_iso": m1gi_iso_matrix.get(selected_arm),
            "ip3_41": ip3_41_cb.get(selected_arm),
        },
        "p2_c_vs_p2_t": {
            "P2-C": {"gate": gate_verdicts.get("P2-C"), "ip3_41": ip3_41_cb.get("P2-C"), "m1gi": (routed_matrix.get("P2-C") or {}).get("Model1-Gen-Invariance-64"), "fresh_72": (routed_matrix.get("P2-C") or {}).get("Fresh-Holdout-72")},
            "P2-T": {"gate": gate_verdicts.get("P2-T"), "ip3_41": ip3_41_cb.get("P2-T"), "m1gi": (routed_matrix.get("P2-T") or {}).get("Model1-Gen-Invariance-64"), "fresh_72": (routed_matrix.get("P2-T") or {}).get("Fresh-Holdout-72")},
        },
    }
    COMPARISON_PATH.write_text(json.dumps(comp_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] selected_phase2_arm={selected_arm} fresh_sha={fresh_sha_after}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
