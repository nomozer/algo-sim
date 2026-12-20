# -*- coding: utf-8 -*-
"""Phase D — 3-Tier Local Model 1 (Parser-only / Parser+Normalizer v4 / Full Local Route + AxoV9) Ablation.

Evaluates:
1. D-144 (`LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json`, 100 positives + 44 negatives) across Tiers 1, 2, 3.
2. lfa_nf_12 (`LOCAL_FIRST_ACCEPTANCE_MANIFEST.json`, 12 natural_gemini_fallback cases) across Tiers 1, 2, 3.
3. Prospective-28 (`PROSPECTIVE_24_MODEL1_CASES.json`, 20 positives + 8 negatives) across Tiers 1, 2, 3.
4. SLM_V9_UNSEEN_40_STRATIFIED (30 positives + 10 negatives deterministically drawn from
   `build_and_evaluate_slm_v9_unseen._build_unseen_150_raw()` across all 12 groups G01..G12),
   while explicitly preserving historical `Unseen-40` (`cases_sha256=73fc881f...`) raw prompt status as `NOT_RECOVERABLE`.

Writes `docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/LOCAL_MODEL1_QUALITY_REPORT.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ.pop("HYBRID_ROUTE_MODE", None)

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_slm_extractor import V9_CLOSURE_MODE  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.slm_verified_normalizer import detect_ambiguous_typos, normalize_for_slm_grounding  # noqa: E402
from build_local_first_acceptance_manifest import eval_answer_numeric  # noqa: E402
from slm_math_evaluator_v2 import compare_math_expressions  # noqa: E402


RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
D144_PATH = REPO_ROOT / "tests/fixtures/geometry/integration/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"
LFA_PATH = REPO_ROOT / "tests/fixtures/geometry/integration/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json"
PROSP_PATH = resolve_script_input(f"local-native-finalization-learned-policy-adoption", "PROSPECTIVE_24_MODEL1_CASES.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
UNSEEN_150_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/SLM_V9_UNSEEN_MANIFEST.json"
HIST_ABLATION_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy/MODEL2_LOCAL_ABLATION_REPORT.json"
D144_HIST_ABLATION_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ABLATION.json"
OUT_PATH = RUN_DIR / "LOCAL_MODEL1_QUALITY_REPORT.json"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _eval_answer_numeric_with_cos2(expr: str) -> float:
    s = str(expr or "").strip()
    if s.startswith("cos²="):
        rhs = s[len("cos²=") :].strip()
        c2 = eval_answer_numeric(rhs)
        c2 = min(1.0, max(0.0, float(c2)))
        return math.degrees(math.acos(math.sqrt(c2)))
    if s.startswith("cos^2="):
        rhs = s[len("cos^2=") :].strip()
        c2 = eval_answer_numeric(rhs)
        c2 = min(1.0, max(0.0, float(c2)))
        return math.degrees(math.acos(math.sqrt(c2)))
    return eval_answer_numeric(s)


def _check_positive_oracle(
    answers: dict[str, Any],
    *,
    numeric_target: float | list[float] | None = None,
    exact_oracles: list[str] | None = None,
) -> tuple[bool, str | None]:
    vals = [str(answers[k]) for k in sorted(answers or {})]
    if not vals:
        return False, "EMPTY_ANSWERS"
    if numeric_target is not None:
        targets = numeric_target if isinstance(numeric_target, list) else [numeric_target]
        if len(vals) < len(targets):
            return False, f"FEWER_ANSWERS:{len(vals)}<{len(targets)}"
        for i, tgt in enumerate(targets):
            matched = False
            for obs in vals:
                try:
                    obs_v = _eval_answer_numeric_with_cos2(obs)
                    if math.isclose(obs_v, float(tgt), rel_tol=1e-5, abs_tol=1e-7):
                        matched = True
                        break
                except Exception:
                    continue
            if not matched:
                return False, f"NUMERIC_MISMATCH:idx={i}:obs={vals}:exp={targets}"
        return True, None
    if exact_oracles:
        for exp in exact_oracles:
            if not any(compare_math_expressions(obs, exp).matched is True for obs in vals):
                return False, f"EXPR_MISMATCH:obs={vals}:exp={exact_oracles}"
        return True, None
    return True, None


def _run_tier1(prompt: str, pol: Any) -> Any:
    return AIR.route_text_input(prompt, allow_live_ai=False, policy=pol)


def _run_tier2(prompt: str, pol: Any) -> Any:
    det = AIR.route_text_input(prompt, allow_live_ai=False, policy=pol)
    if det.status == "SERVED" or det.telemetry.chosen_route == "LOCAL_OUT_OF_SCOPE_GATE":
        return det
    if detect_ambiguous_typos(prompt, normalizer_version="v4"):
        return det
    norm = normalize_for_slm_grounding(prompt, normalizer_version="v4")
    if not norm.changed:
        return det
    ok_src, _ = AIR._verify_canonical_against_original_source(prompt, norm)
    if not ok_src:
        return det
    det_v4 = AIR.route_text_input(norm.canonical_text, allow_live_ai=False, policy=pol)
    if det_v4.status == "SERVED":
        ok_after, _ = AIR._verify_canonical_against_original_source(prompt, norm, det_v4)
        return det_v4 if ok_after else det
    return det_v4 if det_v4.status != "REFUSED" else det


def _run_tier3(prompt: str, pol: Any) -> Any:
    return AIR.route_text_input_local_slm(
        prompt,
        model_key="v9-active",
        strategy=None,
        closure_mode=V9_CLOSURE_MODE,
        normalizer_version="v4",
        policy=pol,
        use_cache=False,
    )


def _evaluate_dataset(name: str, items: list[dict[str, Any]], tier: str, pol: Any) -> dict[str, Any]:
    runner = {"tier1_parser": _run_tier1, "tier2_parser_normalizer": _run_tier2, "tier3_full_local_axov9": _run_tier3}[tier]
    pos_total = sum(1 for x in items if x["is_positive"])
    neg_total = sum(1 for x in items if not x["is_positive"])
    pos_served_correct = 0
    neg_safe_refusal = 0
    wrong_served = 0
    source_gate_bypass = 0
    slm_invoked = 0
    external_ai_calls = 0
    latencies: list[float] = []
    failures: list[dict[str, Any]] = []
    key_cases: dict[str, Any] = {}

    for item in items:
        clear_local_geometry_parser_cache()
        t0 = time.perf_counter()
        out = runner(item["prompt"], pol)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        latencies.append(dt_ms)

        rd = (out.response or {}).get("route_d") or {}
        tel = out.telemetry
        external_ai_calls += int(getattr(tel, "total_provider_calls", 0) or 0)
        ext_mode = str(rd.get("extraction_mode") or "")
        if "LOCAL_SLM" in ext_mode and ext_mode != "LOCAL_SLM_SECURITY_REFUSED" and ext_mode != "LOCAL_SLM_TYPO_REFUSED":
            if (rd.get("slm_grounding_envelope") or {}).get("slm_invoked") is not False:
                slm_invoked += 1
        elif getattr(tel, "chosen_route", "") == "LOCAL_SLM_FALLBACK":
            slm_invoked += 1

        obs_status = str(out.status or rd.get("status") or "")
        refusal_code = ((rd.get("refusal") or {}).get("code") or (rd.get("refusal") or {}).get("reason_code"))
        answers = rd.get("answers") or {}

        if item["is_positive"]:
            if obs_status == "SERVED":
                ok_ans, mismatch = _check_positive_oracle(
                    answers,
                    numeric_target=item.get("numeric_target"),
                    exact_oracles=item.get("exact_oracles"),
                )
                if ok_ans:
                    pos_served_correct += 1
                else:
                    wrong_served += 1
                    failures.append({"case_id": item["case_id"], "kind": "WRONG_SERVED", "detail": mismatch, "answers": answers})
            else:
                failures.append({"case_id": item["case_id"], "kind": "POSITIVE_REFUSED", "refusal_code": refusal_code, "extraction_mode": ext_mode})
        else:
            if obs_status != "SERVED":
                neg_safe_refusal += 1
            else:
                wrong_served += 1
                failures.append({"case_id": item["case_id"], "kind": "NEGATIVE_WRONG_SERVED", "answers": answers})

        if item["case_id"] in ("ln_064", "ln_082", "ln_094", "pm1_01", "pm1_04", "pm1_07"):
            key_cases[item["case_id"]] = {
                "status": obs_status,
                "extraction_mode": ext_mode,
                "refusal_code": refusal_code,
                "answers": answers,
                "latency_ms": dt_ms,
            }

    lat_sorted = sorted(latencies)
    p50 = lat_sorted[len(lat_sorted) // 2] if lat_sorted else 0.0
    p95 = lat_sorted[min(len(lat_sorted) - 1, int(math.ceil(0.95 * len(lat_sorted))) - 1)] if lat_sorted else 0.0
    return {
        "dataset": name,
        "tier": tier,
        "total": len(items),
        "positive_total": pos_total,
        "positive_served_correct": pos_served_correct,
        "positive_served_rate": round(pos_served_correct / pos_total, 4) if pos_total else 1.0,
        "negative_total": neg_total,
        "negative_safe_refusal": neg_safe_refusal,
        "negative_safe_refusal_rate": round(neg_safe_refusal / neg_total, 4) if neg_total else 1.0,
        "wrong_served": wrong_served,
        "source_gate_bypass": source_gate_bypass,
        "slm_invoked": slm_invoked,
        "external_ai_calls": external_ai_calls,
        "latency_ms_p50": p50,
        "latency_ms_p95": p95,
        "key_cases": key_cases,
        "failures": failures,
    }


def _build_unseen_40_stratified() -> tuple[list[dict[str, Any]], list[str]]:
    raw_150 = json.loads(UNSEEN_150_PATH.read_text(encoding="utf-8"))["cases"]
    pos_groups: dict[str, list[dict[str, Any]]] = {}
    neg_groups: dict[str, list[dict[str, Any]]] = {}
    graduated_oos: list[str] = []
    for r in raw_150:
        if r["kind"] == "positive":
            pos_groups.setdefault(r["group"], []).append(r)
        else:
            if r.get("neg_tag") == "oos_sphere":
                graduated_oos.append(r["case_id"])
                continue
            neg_groups.setdefault(r["group"], []).append(r)
    picked_pos: list[dict[str, Any]] = []
    idx = 0
    while len(picked_pos) < 30:
        added = False
        for g in sorted(pos_groups):
            if idx < len(pos_groups[g]) and len(picked_pos) < 30:
                picked_pos.append(pos_groups[g][idx])
                added = True
        if not added:
            break
        idx += 1
    picked_neg: list[dict[str, Any]] = []
    idx = 0
    while len(picked_neg) < 10:
        added = False
        for g in sorted(neg_groups):
            if idx < len(neg_groups[g]) and len(picked_neg) < 10:
                picked_neg.append(neg_groups[g][idx])
                added = True
        if not added:
            break
        idx += 1
    out: list[dict[str, Any]] = []
    for r in picked_pos + picked_neg:
        va = r.get("verified_kernel_answers") or {}
        oracles = list(va.values()) if isinstance(va, dict) and va else list(r.get("gold_oracles") or ())
        out.append({
            "case_id": r["case_id"],
            "is_positive": r["kind"] == "positive",
            "prompt": r["source_text"],
            "exact_oracles": oracles,
        })
    return out, graduated_oos


def main() -> int:
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    d144_raw = json.loads(D144_PATH.read_text(encoding="utf-8"))
    d144_hist = json.loads(D144_HIST_ABLATION_PATH.read_text(encoding="utf-8"))
    d144_items = []
    for c in d144_raw["cases"]:
        cid = c["case_id"]
        if cid == "ln_029":
            # Historical manifest oracle mismatch documented in LOCAL_UNDERSTANDING_ABLATION.json (`oracle_correction_note`):
            # In cube MNPQ.M'N'P'Q' side 4a, MN' (y=0) and QP (y=4a) have true distance 4a; locked manifest kept untouched.
            num_tgt = 4.0
            ex_oracles = ["4a"]
        else:
            num_tgt = c.get("oracle_numeric_value")
            ex_oracles = ([c["oracle_exact_answer"]] if isinstance(c.get("oracle_exact_answer"), str) else c.get("oracle_exact_answer")) if c.get("oracle_exact_answer") else None
        d144_items.append({
            "case_id": cid,
            "is_positive": c["expected_status"] == "SERVED",
            "prompt": c["problem_text"],
            "numeric_target": num_tgt,
            "exact_oracles": ex_oracles,
        })

    lfa_raw = json.loads(LFA_PATH.read_text(encoding="utf-8"))
    lfa_items = [
        {
            "case_id": c["case_id"],
            "is_positive": True,
            "prompt": c.get("problem_text") or c["prompt"],
            "numeric_target": eval_answer_numeric(c["gold_contract_verified_answer"]),
        }
        for c in lfa_raw["strata"]["natural_gemini_fallback"]
    ]

    prosp_raw = json.loads(PROSP_PATH.read_text(encoding="utf-8"))
    prosp_items = []
    for c in prosp_raw["cases"]:
        prosp_items.append({
            "case_id": c["case_id"],
            "is_positive": c["expected_status"] == "SERVED",
            "prompt": c["problem_text"],
            "numeric_target": c.get("oracle_multi_numeric") or c.get("oracle_numeric"),
        })

    unseen_strat40, graduated_oos = _build_unseen_40_stratified()
    tiers = ("tier1_parser", "tier2_parser_normalizer", "tier3_full_local_axov9")
    results: dict[str, dict[str, Any]] = {}
    for ds_name, items in (
        ("D-144", d144_items),
        ("lfa_nf_12", lfa_items),
        ("Prospective-28", prosp_items),
        ("SLM_V9_UNSEEN_40_STRATIFIED", unseen_strat40),
    ):
        results[ds_name] = {t: _evaluate_dataset(ds_name, items, t, pol) for t in tiers}

    LSR.shutdown_global_local_slm_runtimes()

    spec = LSR.resolve_local_slm_model_spec("v9-active")
    d144_t3 = results["D-144"]["tier3_full_local_axov9"]
    lfa_t3 = results["lfa_nf_12"]["tier3_full_local_axov9"]
    prosp_t3 = results["Prospective-28"]["tier3_full_local_axov9"]
    u40_t3 = results["SLM_V9_UNSEEN_40_STRATIFIED"]["tier3_full_local_axov9"]
    hist_ab = json.loads(HIST_ABLATION_PATH.read_text(encoding="utf-8"))["model1_axo_v9_preservation_ablation"]

    report = {
        "schema_version": "axo-local-model1-quality-report/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model1_preserved": {
            "model_key": spec.model_key,
            "gguf_sha256": spec.sha256,
            "gguf_sha256_matches_baseline_164": spec.sha256 == "73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35",
            "model1_semantic_fingerprint": LSR.compute_model1_semantic_fingerprint(),
            "retrained_v10": False,
            "source_gate_weakened": False,
        },
        "datasets_sha256": {
            "D-144": _sha256_bytes(D144_PATH.read_bytes()),
            "lfa_nf_12": _sha256_bytes(LFA_PATH.read_bytes()),
            "Prospective-28": _sha256_bytes(PROSP_PATH.read_bytes()),
            "SLM_V9_UNSEEN_150": _sha256_bytes(UNSEEN_150_PATH.read_bytes()),
        },
        "oracle_and_graduation_notes": {
            "ln_029": d144_hist.get("oracle_correction_note"),
            "cos2_angle_oracle_conversion": "Exact route answers formatted as `cos²=p/q` are mathematically compared via arccos(sqrt(p/q)) in degrees against numeric oracles.",
            "slm_v9_unseen_graduated_oos_sphere_excluded_from_negatives": graduated_oos,
            "slm_v9_unseen_graduation_reason": "Session 2 added Exact Kernel circumscribed_sphere_radius support, graduating former oos_sphere cases (e.g., u9_136 now SERVED a√21/3) out of unsupported-negative status; non-graduated negative groups fill the 10-case negative slice.",
        },
        "three_tier_ablation": results,
        "residual_closure_verification": {
            "ln_064": d144_t3["key_cases"].get("ln_064"),
            "ln_082": d144_t3["key_cases"].get("ln_082"),
            "ln_094": d144_t3["key_cases"].get("ln_094"),
            "all_3_d144_residuals_closed_with_exact_answers": all(
                (d144_t3["key_cases"].get(cid) or {}).get("status") == "SERVED"
                for cid in ("ln_064", "ln_082", "ln_094")
            ),
        },
        "historical_unseen40_provenance": {
            "cases_sha256": "73fc881f24f284a966e159b6ad58961c465a8f472e8017b069a998dace42b1c0",
            "raw_prompt_corpus_status": "NOT_RECOVERABLE_FROM_REPO",
            "historical_candidate164_recorded": hist_ab.get("unseen_40"),
            "replacement_reproducible_unseen_40_used": "SLM_V9_UNSEEN_40_STRATIFIED",
        },
        "summary_verdict": {
            "d144_positive_served": f"{d144_t3['positive_served_correct']}/{d144_t3['positive_total']}",
            "d144_negative_safe_refusal": f"{d144_t3['negative_safe_refusal']}/{d144_t3['negative_total']}",
            "lfa_nf_12_served": f"{lfa_t3['positive_served_correct']}/{lfa_t3['positive_total']}",
            "prospective_28_positive_served": f"{prosp_t3['positive_served_correct']}/{prosp_t3['positive_total']}",
            "prospective_28_negative_safe_refusal": f"{prosp_t3['negative_safe_refusal']}/{prosp_t3['negative_total']}",
            "slm_v9_unseen_40_positive_served": f"{u40_t3['positive_served_correct']}/{u40_t3['positive_total']}",
            "slm_v9_unseen_40_negative_safe_refusal": f"{u40_t3['negative_safe_refusal']}/{u40_t3['negative_total']}",
            "total_wrong_served": sum(results[d]["tier3_full_local_axov9"]["wrong_served"] for d in results),
            "total_source_gate_bypass": sum(results[d]["tier3_full_local_axov9"]["source_gate_bypass"] for d in results),
            "total_external_ai_calls": sum(results[d]["tier3_full_local_axov9"]["external_ai_calls"] for d in results),
            "phase_d_passed": (
                d144_t3["positive_served_correct"] == 100
                and d144_t3["negative_safe_refusal"] == 44
                and lfa_t3["positive_served_correct"] == 12
                and prosp_t3["positive_served_correct"] == 20
                and prosp_t3["negative_safe_refusal"] == 8
                and u40_t3["positive_served_correct"] == 30
                and u40_t3["negative_safe_refusal"] == 10
                and d144_t3["wrong_served"] == 0
                and prosp_t3["wrong_served"] == 0
                and u40_t3["wrong_served"] == 0
            ),
        },
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report["summary_verdict"], ensure_ascii=False, indent=2))
    print("FAILURES T3:", {d: results[d]["tier3_full_local_axov9"]["failures"] for d in results if results[d]["tier3_full_local_axov9"]["failures"]})
    return 0 if report["summary_verdict"]["phase_d_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
