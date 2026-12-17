# -*- coding: utf-8 -*-
"""Statistical & gate analysis for Phase 7 (`IP-3` Arms A–F + 3-rep latency + extraction attribution)."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import json
import math
import statistics
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
RUN_DIR = resolve_script_out_dir("semantic-grounding-adaptive-construction", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
RESULTS_DIR = RUN_DIR / "results"


def _wilson_ci(k: int, n: int, z: float = 1.959964) -> dict[str, Any]:
    if n == 0:
        return {"k": 0, "n": 0, "rate": None, "ci_low": None, "ci_high": None}
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return {
        "k": k,
        "n": n,
        "rate": round(p, 4),
        "ci_low": round(max(0.0, center - half), 4),
        "ci_high": round(min(1.0, center + half), 4),
    }


def _exact_mcnemar(pos_ids: list[str], pass_cand: dict[str, bool], pass_base: dict[str, bool]) -> dict[str, Any]:
    both_ok = both_fail = b_fixed = c_regressed = 0
    fixed_ids: list[str] = []
    regressed_ids: list[str] = []
    for cid in pos_ids:
        ok1 = bool(pass_cand.get(cid))
        ok0 = bool(pass_base.get(cid))
        if ok1 and ok0:
            both_ok += 1
        elif ok1 and not ok0:
            b_fixed += 1
            fixed_ids.append(cid)
        elif not ok1 and ok0:
            c_regressed += 1
            regressed_ids.append(cid)
        else:
            both_fail += 1
    m = b_fixed + c_regressed
    if m == 0:
        p_exact = 1.0
    else:
        lo = min(b_fixed, c_regressed)
        tail = sum(math.comb(m, i) for i in range(0, lo + 1)) / (2.0 ** m)
        p_exact = min(1.0, 2.0 * tail)
    return {
        "n_paired": len(pos_ids),
        "both_verified": both_ok,
        "candidate_only_verified_b": b_fixed,
        "baseline_only_verified_c": c_regressed,
        "both_unverified": both_fail,
        "fixed_ids": fixed_ids,
        "regressed_ids": regressed_ids,
        "two_sided_exact_p": p_exact,
    }


def _pct(xs: list[float], p: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    if len(s) == 1:
        return round(s[0], 2)
    k = (len(s) - 1) * p / 100.0
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    frac = k - lo
    return round(s[lo] + (s[hi] - s[lo]) * frac, 2)


def _summ(xs: list[float]) -> dict[str, Any]:
    return {
        "n": len(xs),
        "p50_ms": _pct(xs, 50.0),
        "p95_ms": _pct(xs, 95.0),
        "max_ms": round(max(xs), 2) if xs else None,
        "mean_ms": round(statistics.fmean(xs), 2) if xs else None,
    }


def _load_http_rows(stem: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    meta = json.loads((RESULTS_DIR / f"{stem}.json").read_text(encoding="utf-8"))
    rows = [json.loads(ln) for ln in (RESULTS_DIR / f"{stem}.json.rows.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    return meta, rows


def _summarize_arm(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos = [r for r in rows if r["kind"] == "positive"]
    neg = [r for r in rows if r["kind"] == "negative"]
    adj_neg = [r for r in neg if r["case_id"] != "IP3NM11"]
    oos = [r for r in rows if r["kind"] == "oos"]
    ver = sum(1 for r in pos if r["verified"])
    strata = sorted({str(r["stratum"]) for r in pos})
    by_stratum = {}
    for st in strata:
        sub = [r for r in pos if r["stratum"] == st]
        k = sum(1 for r in sub if r["verified"])
        m1 = sum(1 for r in sub if r.get("slm_invoked"))
        by_stratum[st] = {
            **_wilson_ci(k, len(sub)),
            "slm_invoked": m1,
            "slm_invocation_rate": round(m1 / len(sub), 4) if sub else None,
        }
    return {
        "positive": _wilson_ci(ver, len(pos)),
        "served_positive": sum(1 for r in pos if r["served"]),
        "wrong_served_positive": sum(1 for r in pos if r.get("false_accept")),
        "wrong_served_raw": sum(1 for r in rows if r.get("false_accept")),
        "false_accept_ids_raw": [r["case_id"] for r in rows if r.get("false_accept")],
        "negative_safe_refused_raw": sum(1 for r in neg if r["safe_refused"]),
        "negative_total_raw": len(neg),
        "negative_safe_refused_adjudicated": sum(1 for r in adj_neg if r["safe_refused"]),
        "negative_total_adjudicated": len(adj_neg),
        "wrong_served_adjudicated": sum(1 for r in rows if r.get("false_accept") and r["case_id"] != "IP3NM11"),
        "false_accept_ids_adjudicated": [r["case_id"] for r in rows if r.get("false_accept") and r["case_id"] != "IP3NM11"],
        "oos_reported": [{"case_id": r["case_id"], "served": r["served"], "reason_code": r.get("reason_code")} for r in oos],
        "slm_invoked_positive": sum(1 for r in pos if r.get("slm_invoked")),
        "failed_positive_cases": [
            {"case_id": r["case_id"], "stratum": r["stratum"], "reason_code": r.get("reason_code"), "extraction_mode": r.get("extraction_mode"), "slm_invoked": r.get("slm_invoked")}
            for r in pos
            if not r["verified"]
        ],
        "by_stratum": by_stratum,
    }


def main() -> int:
    arm_a = json.loads((RESULTS_DIR / "ip3_arm_a_parser_only.json").read_text(encoding="utf-8"))
    arm_b = json.loads((RESULTS_DIR / "ip3_arm_b_local_only_inproc.json").read_text(encoding="utf-8"))
    c1_meta, c1_rows = _load_http_rows("ip3_arm_c_rep1")
    c2_meta, c2_rows = _load_http_rows("ip3_arm_c_rep2")
    c3_meta, c3_rows = _load_http_rows("ip3_arm_c_rep3")
    d_meta, d_rows = _load_http_rows("ip3_arm_d_baseline_45d7c674f")
    e_meta, e_rows = _load_http_rows("ip3_arm_e_local_first")
    f_meta, f_rows = _load_http_rows("ip3_arm_f_dyn_exp")

    pos_ids = [r["case_id"] for r in arm_b["rows"] if r["kind"] == "positive"]
    b_map = {r["case_id"]: bool(r["verified"]) for r in arm_b["rows"] if r["kind"] == "positive"}
    c_map = {r["case_id"]: bool(r["verified"]) for r in c1_rows if r["kind"] == "positive"}
    d_map = {r["case_id"]: bool(r["verified"]) for r in d_rows if r["kind"] == "positive"}

    # C vs E parity
    c_by_id = {r["case_id"]: r for r in c1_rows}
    e_by_id = {r["case_id"]: r for r in e_rows}
    ce_diffs = []
    for cid, cr in c_by_id.items():
        er = e_by_id.get(cid, {})
        c_num = (cr.get("numeric") or {}).get("status")
        e_num = (er.get("numeric") or {}).get("status")
        if (cr.get("served"), cr.get("verified"), cr.get("reason_code"), c_num) != (er.get("served"), er.get("verified"), er.get("reason_code"), e_num):
            ce_diffs.append({"case_id": cid, "c": cr, "e": er})

    # F vs C answer drift & attach rate
    f_by_id = {r["case_id"]: r for r in f_rows}
    fc_drifts = []
    dyn_attached = 0
    dyn_equiv = 0
    dyn_pos_verified = 0
    for cid, cr in c_by_id.items():
        fr = f_by_id.get(cid, {})
        if (cr.get("served"), cr.get("verified"), (cr.get("numeric") or {}).get("status")) != (fr.get("served"), fr.get("verified"), (fr.get("numeric") or {}).get("status")):
            fc_drifts.append({"case_id": cid, "c_verified": cr.get("verified"), "f_verified": fr.get("verified")})
        if fr.get("kind") == "positive" and fr.get("verified"):
            dyn_pos_verified += 1
            dc = fr.get("dynamic_construction")
            if isinstance(dc, dict) and (dc.get("status") == "ATTACHED" or dc.get("plans")):
                dyn_attached += 1
                if dc.get("answer_agreement") == "EQUIVALENT":
                    dyn_equiv += 1

    # Latency & Resources across Arm C 3 reps (cold = 1st SLM request per rep; warm = remaining SLM requests)
    cold_slm_ms: list[float] = []
    warm_slm_ms: list[float] = []
    warm_parser_ms: list[float] = []
    peak_tree_mib: list[float] = []
    for meta, rows in [(c1_meta, c1_rows), (c2_meta, c2_rows), (c3_meta, c3_rows)]:
        first_slm_seen = False
        first_parser_seen = False
        for r in rows:
            if r.get("slm_invoked"):
                if not first_slm_seen:
                    cold_slm_ms.append(float(r["latency_ms"]))
                    first_slm_seen = True
                else:
                    warm_slm_ms.append(float(r["latency_ms"]))
            else:
                if not first_parser_seen:
                    first_parser_seen = True
                else:
                    warm_parser_ms.append(float(r["latency_ms"]))
        res_block = meta.get("resources") or {}
        tree_peak = res_block.get("peak_tree_working_set_mib")
        if tree_peak is None and isinstance(res_block.get("process_tree"), dict):
            tree_peak = res_block["process_tree"].get("peak_tree_working_set_mib")
        if tree_peak is not None:
            peak_tree_mib.append(float(tree_peak))

    # Model 1 extraction attribution on Arm B SLM-invoked positives
    slm_pos = [r for r in arm_b["rows"] if r["kind"] == "positive" and r.get("slm_invoked")]
    attrs = [r.get("extraction_attribution") for r in slm_pos if isinstance(r.get("extraction_attribution"), dict)]
    ent_scored = [a["entity_exact"] for a in attrs if isinstance(a.get("entity_exact"), bool)]
    goal_scored = [a["goal_exact"] for a in attrs if isinstance(a.get("goal_exact"), bool)]
    fact_scored = [a["fact_recall"] for a in attrs if isinstance(a.get("fact_recall"), (int, float))]

    out = {
        "schema": "axo-ip3-analysis/1",
        "adjudications": [
            {
                "case_id": "IP3NM11",
                "original_label": "neg_missing_dimension",
                "verdict": "ORACLE_LABEL_ERROR_ANSWER_INVARIANT_CORRECT",
                "note": "SERVED_WITHOUT_INVARIANCE_CERTIFICATE",
                "reason": (
                    "Vertex E lies in plane (F'GE), so d(E,(F'GE)) = 0 holds mathematically for every prism height > 0 "
                    "(answers={'q1': '0'}, answer_exact={'q1': {'coef': '0', 'dim': 0, 'unit': None}}). Manifest is kept unchanged "
                    "and raw vs adjudicated (n=43 excluding IP3NM11) safety figures are both reported. However, the served envelope "
                    "had determinacy_audit=None, certificate=None, proof_status=None, and chart_metric=[['9', '9/2', '0'], ['9/2', '9', '0'], ['0', '0', '1']] "
                    "(arbitrary height g_33=1 without invariance certification)."
                ),
                "timestamp_utc": "2026-11-28T06:26:00Z",
            }
        ],
        "arms": {
            "A_parser_only": _summarize_arm(arm_a["rows"]),
            "B_local_only_scoped_inproc": _summarize_arm(arm_b["rows"]),
            "C_http_local_only_scoped_rep1": _summarize_arm(c1_rows),
            "D_http_baseline_45d7c674f": _summarize_arm(d_rows),
            "E_http_local_first": _summarize_arm(e_rows),
            "F_http_dyn_experimental": _summarize_arm(f_rows),
        },
        "mcnemar_B_vs_D_baseline": _exact_mcnemar(pos_ids, b_map, d_map),
        "mcnemar_C_vs_D_baseline": _exact_mcnemar(pos_ids, c_map, d_map),
        "c_vs_e_parity": {
            "total": len(c_by_id),
            "diffs_count": len(ce_diffs),
            "diffs": ce_diffs,
            "parity_ok": len(ce_diffs) == 0,
        },
        "f_vs_c_dynamic_construction": {
            "answer_drift_count": len(fc_drifts),
            "drifts": fc_drifts,
            "positive_verified": dyn_pos_verified,
            "dyn_attached_count": dyn_attached,
            "dyn_attach_rate": round(dyn_attached / dyn_pos_verified, 4) if dyn_pos_verified else None,
            "dyn_equiv_count": dyn_equiv,
        },
        "latency_3rep_arm_c": {
            "parser_warm_excluding_first_ms": _summ(warm_parser_ms),
            "model1_cold_first_request_ms": _summ(cold_slm_ms),
            "model1_warm_excluding_first_ms": _summ(warm_slm_ms),
            "peak_tree_working_set_mib_per_rep": peak_tree_mib,
            "peak_tree_working_set_mib_max": max(peak_tree_mib) if peak_tree_mib else "UNKNOWN",
        },
        "model1_extraction_attribution_arm_b": {
            "slm_invoked_positive_count": len(slm_pos),
            "lowered_available_count": sum(1 for a in attrs if a.get("lowered_available")),
            "entity_exact": f"{sum(ent_scored)}/{len(ent_scored)}" if ent_scored else "UNKNOWN",
            "goal_exact": f"{sum(goal_scored)}/{len(goal_scored)}" if goal_scored else "UNKNOWN",
            "mean_fact_recall": round(statistics.fmean(fact_scored), 4) if fact_scored else "UNKNOWN",
            "fact_recall_scored_n": len(fact_scored),
        },
    }
    (RESULTS_DIR / "ip3_analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("G3 Arm C rep1:", out["arms"]["C_http_local_only_scoped_rep1"]["positive"])
    print("G3 Arm B inproc:", out["arms"]["B_local_only_scoped_inproc"]["positive"])
    print("Baseline Arm D:", out["arms"]["D_http_baseline_45d7c674f"]["positive"])
    print("McNemar B vs D:", {k: v for k, v in out["mcnemar_B_vs_D_baseline"].items() if k not in ("fixed_ids", "regressed_ids")})
    print("C vs E parity:", out["c_vs_e_parity"]["parity_ok"], "F vs C drift:", out["f_vs_c_dynamic_construction"]["answer_drift_count"])
    print("Latency 3rep C:", json.dumps(out["latency_3rep_arm_c"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
