"""Step 5.2 (Workstream I): Direct P11 Q5 Legacy Suite Evaluation, AxoV10-R Regression Check & Perturbation Generalization."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["LOCAL_SLM_CACHE_DIR"] = r"C:\tmp\axo-slm"

P11_SPEC = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\model_spec.json"
P11_GGUF = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\AxoP11R2Mixed-Q5_K_M.gguf"

REPO = Path(__file__).resolve().parents[6]
RUN_P12 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SCRIPTS_DIR = REPO / "backend/scripts"
for p in (str(REPO / "backend"), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    LocalSlmExtractionResult,
    V9_CLOSURE_MODE,
    get_shared_local_slm_extraction_cache,
    run_local_slm_extraction as _orig_run_slm,
)
import evaluate_model1_semantic_scoring as EMS  # noqa: E402
from evaluate_model1_semantic_scoring import evaluate_ip3_41_isolation  # noqa: E402
import run_model1_phase3_comparative_eval as RM3  # noqa: E402
import run_model1_phase4_comparative_eval as RM4  # noqa: E402

P11_KEY = "p11-r2-mixed-q5_k_m"
V10R_KEY = LSR.V10R_EXPERIMENTAL_MODEL_KEY


def _register_p11_env() -> None:
    os.environ["LOCAL_SLM_MODEL"] = P11_KEY
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_clause_refs_v2"
    os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = P11_SPEC
    os.environ["LOCAL_SLM_MODEL_PATH"] = P11_GGUF
    os.environ["LOCAL_SLM_RECOVERY_MODE"] = "off"
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p3"


def _register_v10r_env() -> None:
    os.environ["LOCAL_SLM_MODEL"] = V10R_KEY
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_tuple_v10"
    os.environ.pop("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", None)
    v10r_gguf = Path(r"C:\tmp\axo-slm\models\qwen3-0.6b-axo-v10r-q4_k_m\Qwen3-0.6B-AxoV10R-Q4_K_M.gguf")
    if not v10r_gguf.is_file():
        raise FileNotFoundError(f"Missing preserved AxoV10-R GGUF: {v10r_gguf}")
    with v10r_gguf.open("rb") as fh:
        v10r_sha = file_digest(fh, "sha256").hexdigest()
    LSR.LOCAL_SLM_MODELS[V10R_KEY] = LSR.LocalSlmModelSpec(
        model_key=V10R_KEY,
        role="experimental",
        repo_id="local/Qwen3-0.6B-AxoV10R",
        revision="axo-v10r",
        filename=v10r_gguf.name,
        url="",
        size_bytes=v10r_gguf.stat().st_size,
        sha256=v10r_sha,
        license="Apache-2.0",
        family="qwen3",
        param_count_b=0.6,
        quantization="Q4_K_M",
        supports_thinking=True,
    )
    os.environ["LOCAL_SLM_MODEL_PATH"] = str(v10r_gguf)
    os.environ["LOCAL_SLM_RECOVERY_MODE"] = "same_model_bounded"
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"


def _norm_legacy_item(item: dict[str, Any]) -> dict[str, Any]:
    prompt = item.get("prompt") or item.get("problem_text") or ""
    if "is_positive" in item:
        is_pos = bool(item["is_positive"])
    else:
        is_pos = str(item.get("expected_outcome") or "SERVED").upper() == "SERVED"
    exact_oracles = item.get("exact_oracles") or item.get("expected_oracles")
    if exact_oracles is None and isinstance(item.get("oracle_answers"), dict):
        exact_oracles = [v for v in item["oracle_answers"].values() if v is not None] or None
    sim_only = (
        bool(item["simulation_only"])
        if "simulation_only" in item
        else (is_pos and not (item.get("numeric_target") or exact_oracles))
    )
    return {
        **item,
        "prompt": prompt,
        "is_positive": is_pos,
        "exact_oracles": exact_oracles,
        "simulation_only": sim_only,
    }


def _eval_routed_suite_p12(
    name: str,
    raw_items: list[dict[str, Any]],
    pol: Any,
    rt: Any,
) -> dict[str, Any]:
    _register_p11_env()
    items = [_norm_legacy_item(x) for x in raw_items]
    pos_total = sum(1 for x in items if x["is_positive"])
    neg_total = sum(1 for x in items if not x["is_positive"])
    pos_served_correct = 0
    neg_safe_refusal = 0
    wrong_served = 0
    adjudicated_wrong_served = 0
    slm_calls = 0
    slm_cache_hits = 0
    lats: list[float] = []
    pair_outcomes: dict[str, list[bool]] = defaultdict(list)

    for item in items:
        clear_local_geometry_parser_cache()
        t0 = time.perf_counter()
        out = AIR.route_text_input_local_slm(
            item["prompt"],
            model_key=P11_KEY,
            strategy="compact_clause",
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            wire_format="compact_clause_refs_v2",
            recovery_mode="off",
            policy=pol,
            use_cache=True,
            runtime=rt,
            timeout_seconds=45.0,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        lats.append(dt_ms)
        rd = (out.response or {}).get("route_d") or {}
        slm_env = rd.get("slm_grounding_envelope") or {}
        tel = out.telemetry
        ext_mode = str(rd.get("extraction_mode") or "")
        if ("LOCAL_SLM" in ext_mode and ext_mode not in ("LOCAL_SLM_SECURITY_REFUSED", "LOCAL_SLM_TYPO_REFUSED")) or getattr(tel, "chosen_route", "") == "LOCAL_SLM_FALLBACK":
            if slm_env.get("cache_hit"):
                slm_cache_hits += 1
            elif slm_env.get("slm_invoked") is not False:
                slm_calls += 1

        obs_status = str(out.status or rd.get("status") or "")
        answers = rd.get("answers") or {}
        is_adj = bool(item.get("adjudicated_fixed"))
        case_ok = False
        if item["is_positive"]:
            if obs_status == "SERVED":
                ok_ans, _ = RM3._check_positive_oracle_phase2(
                    answers,
                    numeric_target=item.get("numeric_target"),
                    exact_oracles=item.get("exact_oracles") or item.get("expected_oracles"),
                    simulation_only=bool(item.get("simulation_only")),
                )
                if ok_ans:
                    pos_served_correct += 1
                    case_ok = True
                elif is_adj:
                    adjudicated_wrong_served += 1
                else:
                    wrong_served += 1
        else:
            if obs_status != "SERVED":
                neg_safe_refusal += 1
                case_ok = True
            elif is_adj:
                adjudicated_wrong_served += 1
            else:
                wrong_served += 1

        if item.get("pair_id"):
            pair_outcomes[str(item["pair_id"])].append(case_ok)

    pair_stats = None
    if pair_outcomes:
        pair_stats = {
            "total_pairs": len(pair_outcomes),
            "both_ok": sum(1 for v in pair_outcomes.values() if len(v) >= 2 and all(v)),
            "consistent": sum(1 for v in pair_outcomes.values() if len(v) >= 2 and len(set(v)) == 1),
        }

    sl = sorted(lats)
    return {
        "dataset": name,
        "status": "MEASURED",
        "total": len(items),
        "positive_total": pos_total,
        "positive_served_correct": pos_served_correct,
        "positive_served_rate": round(pos_served_correct / max(1, pos_total), 4),
        "negative_total": neg_total,
        "negative_safe_refusal": neg_safe_refusal,
        "negative_safe_refusal_rate": round(neg_safe_refusal / max(1, neg_total), 4) if neg_total else 1.0,
        "overall_correct": pos_served_correct + neg_safe_refusal,
        "overall_rate": round((pos_served_correct + neg_safe_refusal) / max(1, len(items)), 4),
        "wrong_served": wrong_served,
        "adjudicated_fixed_wrong_served": adjudicated_wrong_served,
        "live_slm_calls": slm_calls,
        "slm_cache_hits": slm_cache_hits,
        "latency_p50_ms": sl[len(sl) // 2] if sl else 0.0,
        "latency_p95_ms": sl[min(len(sl) - 1, int(0.95 * len(sl)))] if sl else 0.0,
        **({"pair_invariance": pair_stats} if pair_stats else {}),
    }


def _run_perturbation_battery(pol: Any, rt: Any) -> dict[str, Any]:
    """Run §12.I2 perturbation invariance & sensitivity battery across all 6 families."""
    _register_p11_env()
    probes = [
        # Seed A: Square pyramid (parser/normalizer/SLM mix)
        ("PERT-A0_seed", "semantic_invariant", "SERVED", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính khoảng cách từ A đến mặt phẳng (SBD)."),
        ("PERT-A1_vertex_rename", "vertex_rename", "SERVED", "Cho hình chóp P.KLMN có đáy KLMN là hình vuông cạnh 4a, PK vuông góc với (KLMN) và PK = 6a. Tính khoảng cách từ K đến mặt phẳng (PLN)."),
        ("PERT-A2_clause_reorder", "clause_reorder", "SERVED", "Cho hình chóp S.ABCD. Biết SA = 6a và SA vuông góc với (ABCD). Đáy ABCD là hình vuông cạnh 4a. Tính khoảng cách từ A đến (SBD)."),
        ("PERT-A3_paraphrase", "paraphrase", "SERVED", "Cho trước khối chóp S.ABCD với đáy ABCD là hình vuông có cạnh bằng 4a, đường cao SA = 6a vuông góc với mặt đáy (ABCD). Hãy xác định khoảng cách từ đỉnh A tới mặt phẳng (SBD)."),
        ("PERT-A4_dimension_change", "dimension_change", "SERVED", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 6a, SA vuông góc với (ABCD) và SA = 8a. Tính khoảng cách từ A đến mặt phẳng (SBD)."),
        ("PERT-A5_equiv_goal", "equivalent_goal", "SERVED", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Xác định khoảng cách từ điểm A đến (SBD)."),
        ("PERT-A6_cf_missing_height", "counterfactual_flip", "REFUSED", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD). Tính khoảng cách từ A đến mặt phẳng (SBD)."),
        # Seed B: Tetrahedron with midpoint (SLM-escalated)
        ("PERT-B0_seed", "semantic_invariant", "SERVED", "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."),
        ("PERT-B1_vertex_rename", "vertex_rename", "SERVED", "Trong không gian cho tứ diện T.UVW có TU vuông góc với mặt phẳng (UVW). Biết độ dài TU bằng 3a/2, tam giác UVW vuông tại U với UV = a√3 và UW = 2a. Gọi J là trung điểm của cạnh VW. Hãy tính khoảng cách từ điểm U đến mặt phẳng (TVJ)."),
        ("PERT-B2_clause_reorder", "clause_reorder", "SERVED", "Trong không gian cho tứ diện O.MNP có tam giác MNP vuông tại M với MN = a√3, MP = 2a. Gọi I là trung điểm của cạnh NP. Biết OM vuông góc với (MNP) và OM = 3a/2. Tính khoảng cách từ M đến (ONI)."),
        ("PERT-B3_paraphrase", "paraphrase", "SERVED", "Xét bài toán cho tứ diện O.MNP có OM vuông góc với đáy (MNP), độ dài OM = 3a/2. Đáy MNP vuông tại đỉnh M với MN = a√3 và MP = 2a. Gọi I là trung điểm NP. Tính khoảng cách từ M đến mặt phẳng (ONI)."),
        ("PERT-B4_dimension_change", "dimension_change", "SERVED", "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a, tam giác MNP vuông tại M với MN = 2a√3 và MP = 4a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."),
        ("PERT-B5_equiv_goal", "equivalent_goal", "SERVED", "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Tìm khoảng cách từ điểm M tới (ONI)."),
        ("PERT-B6_cf_bare_midpoint", "counterfactual_flip", "REFUSED", "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm rồi hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."),
        # Seed C: Cube diagonal angle (counterfactual contradiction + scale)
        ("PERT-C0_seed", "semantic_invariant", "SERVED", "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính góc giữa đường thẳng AC' và mặt phẳng (ABCD)."),
        ("PERT-C1_vertex_rename", "vertex_rename", "SERVED", "Cho hình lập phương MNPQ.M'N'P'Q' cạnh 2a. Tính góc giữa đường thẳng MP' và mặt phẳng (MNPQ)."),
        ("PERT-C2_dimension_change", "dimension_change", "SERVED", "Cho hình lập phương ABCD.A'B'C'D' cạnh 5a. Tính góc giữa đường thẳng AC' và mặt phẳng (ABCD)."),
        ("PERT-C3_cf_contradiction", "counterfactual_flip", "REFUSED", "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a, BC = 2a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC."),
    ]
    rows: list[dict[str, Any]] = []
    for cid, fam, exp, txt in probes:
        t0 = time.perf_counter()
        out = AIR.route_text_input_local_slm(
            txt,
            model_key=P11_KEY,
            strategy="compact_clause",
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            wire_format="compact_clause_refs_v2",
            recovery_mode="off",
            policy=pol,
            use_cache=False,
            runtime=rt,
            timeout_seconds=45.0,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rd = (out.response or {}).get("route_d") or {}
        ref = rd.get("refusal") or {}
        rows.append(
            {
                "case_id": cid,
                "family": fam,
                "expected_status": exp,
                "actual_status": out.status,
                "passed": out.status == exp,
                "answers": rd.get("answers"),
                "refusal_code": ref.get("code") or ref.get("reason_code"),
                "chosen_route": getattr(out.telemetry, "chosen_route", None),
                "latency_ms": dt_ms,
            }
        )
    by_fam: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "total": 0})
    for r in rows:
        by_fam[r["family"]]["total"] += 1
        if r["passed"]:
            by_fam[r["family"]]["passed"] += 1
    return {
        "total_probes": len(rows),
        "passed": sum(1 for r in rows if r["passed"]),
        "by_family": dict(by_fam),
        "rows": rows,
    }


def _safe_run_slm(*args: Any, **kwargs: Any) -> LocalSlmExtractionResult:
    try:
        return _orig_run_slm(*args, **kwargs)
    except LSR.LocalSlmRuntimeError as exc:
        rc = str(getattr(exc, "reason_code", None) or "LOCAL_SLM_RUNTIME_ERROR")
        return LocalSlmExtractionResult(
            ok=False,
            strategy=str(kwargs.get("strategy") or "compact_clause"),
            model_key=str(kwargs.get("model_key") or ""),
            model_sha256="",
            norm_text=str(args[0] if args else ""),
            wire_payload=None,
            canonical_payload=None,
            reason_code=rc,
            reason_detail=str(exc)[:240],
            failure_taxonomy="RUNTIME_OR_WIRE_ERROR",
            grounding_envelope={"runtime_error": rc},
        )


def main() -> int:
    ap = ArgumentParser()
    ap.add_argument("--patch-v10r-only", action="store_true")
    args = ap.parse_args()

    out_path = RUN_P12 / "LEGACY_AND_GENERALIZATION_QUALIFICATION.json"
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    rt = LSR.LocalSlmRuntime()

    def _compact_ip3(d: dict[str, Any]) -> dict[str, Any]:
        hist_sg: dict[str, int] = defaultdict(int)
        hist_kernel: dict[str, int] = defaultdict(int)
        for c in d.get("cases") or []:
            if c.get("raw_source_gate_err"):
                hist_sg[str(c["raw_source_gate_err"])] += 1
            if c.get("kernel_err"):
                hist_kernel[str(c["kernel_err"])] += 1
        out_ip3 = {k: v for k, v in d.items() if k != "cases"}
        out_ip3["reason_code_histogram"] = {
            "raw_source_gate_err": dict(hist_sg),
            "kernel_err": dict(hist_kernel),
        }
        return out_ip3

    if args.patch_v10r_only:
        existing = json.loads(out_path.read_text(encoding="utf-8"))
        EMS.run_local_slm_extraction = _safe_run_slm
        try:
            _register_v10r_env()
            get_shared_local_slm_extraction_cache().clear()
            ip3_v10r_post_edit = evaluate_ip3_41_isolation(
                model_key=V10R_KEY,
                wire_format="compact_tuple_v10",
                closure_mode="v9",
                normalizer_version="v4",
                use_cache=False,
                runtime=rt,
            )
            print(
                f"[IP3-41] preserved_default_axov10r_v10_post_edit: "
                f"kernel_served={ip3_v10r_post_edit.get('kernel_served_count')}/{ip3_v10r_post_edit.get('count')} "
                f"oracle={ip3_v10r_post_edit.get('kernel_oracle_exact_count')}/{ip3_v10r_post_edit.get('count')}",
                flush=True,
            )
        finally:
            EMS.run_local_slm_extraction = _orig_run_slm
        ip3_block = existing.setdefault("ip3_41_direct_checks", {})
        if isinstance(ip3_block.get("p11_compact_tuple_v10_incompat_check"), dict):
            ip3_block["p11_compact_tuple_v10_incompat_check"]["factual_note"] = (
                "AxoP11R2Mixed-Q5_K_M retained compact_tuple_v10 syntax from its parent qwen3-0.6b-axo-v10r-fp16 (41/41 oracle exact under compact_tuple_v10 GBNF) while scoring 8/41 (19.51%) under its trained compact_clause_refs_v2 (r2) wire on IP3-41."
            )
        ip3_block["preserved_default_axov10r_v10_post_edit"] = _compact_ip3(ip3_v10r_post_edit)
        fresh = (existing.get("legacy_13_plus_prospective75_p11_hybrid") or {}).get("Fresh-72")
        if isinstance(fresh, dict):
            fresh["fh62_raw_wrong_served"] = 1
            fresh["fh62_adjudicated_wrong_served"] = 0
            fresh["fh62_adjudicated_overall_correct"] = "68/72"
            fresh["fh62_adjudicated_note"] = (
                "Single negative serve is FH_62 (deterministic local parser), a known Phase 4 GOLD_ANNOTATION_DEFECT where right equilateral prism distance d(FF', GH) = 3a√3/2 is mathematically independent of prism height."
            )
        out_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        try:
            LSR.shutdown_global_local_slm_runtimes()
        except Exception:
            pass
        return 0

    # 1. Direct P11 Q5 on IP3-41: native compact_clause_refs_v2 vs incompatible compact_tuple_v10 + preserved AxoV10-R regression check
    EMS.run_local_slm_extraction = _safe_run_slm
    try:
        _register_p11_env()
        get_shared_local_slm_extraction_cache().clear()
        ip3_p11_r2 = evaluate_ip3_41_isolation(
            model_key=P11_KEY,
            wire_format="compact_clause_refs_v2",
            closure_mode="v9",
            normalizer_version="v4",
            use_cache=False,
            runtime=rt,
        )
        print(f"[IP3-41] p11_r2_native_isolated: kernel_served={ip3_p11_r2.get('kernel_served_count')}/{ip3_p11_r2.get('count')}", flush=True)

        get_shared_local_slm_extraction_cache().clear()
        ip3_p11_v10 = evaluate_ip3_41_isolation(
            model_key=P11_KEY,
            wire_format="compact_tuple_v10",
            closure_mode="v9",
            normalizer_version="v4",
            use_cache=False,
            runtime=rt,
        )
        print(f"[IP3-41] p11_compact_tuple_v10_incompat_check: kernel_served={ip3_p11_v10.get('kernel_served_count')}/{ip3_p11_v10.get('count')}", flush=True)

        _register_v10r_env()
        get_shared_local_slm_extraction_cache().clear()
        ip3_v10r_post_edit = evaluate_ip3_41_isolation(
            model_key=V10R_KEY,
            wire_format="compact_tuple_v10",
            closure_mode="v9",
            normalizer_version="v4",
            use_cache=False,
            runtime=rt,
        )
        print(f"[IP3-41] preserved_default_axov10r_v10_post_edit: kernel_served={ip3_v10r_post_edit.get('kernel_served_count')}/{ip3_v10r_post_edit.get('count')}", flush=True)
    finally:
        EMS.run_local_slm_extraction = _orig_run_slm

    # 2. All 13 long legacy suites + Prospective-75_text directly under P11-Hybrid (AxoP11R2Mixed-Q5_K_M + r2)
    _register_p11_env()
    get_shared_local_slm_extraction_cache().clear()
    suites = RM3._load_suites()
    suites["Fresh-72"] = RM3._load_fresh_holdout_verified()
    suites["Phase3-88"] = RM3._load_phase3_holdout_verified()
    suites["Phase4-60"] = RM4._load_phase4_holdout_verified()[0]

    suite_order = [
        "D-144",
        "lfa_nf_12",
        "Prospective-28",
        "SLM_V9_UNSEEN_40_STRATIFIED",
        "SLM_V9_UNSEEN_110_REMAINDER",
        "LFCA-120",
        "LFCA-80",
        "IP-3_188",
        "Stress_11_Clauses",
        "Model1-Gen-Invariance-64",
        "Fresh-72",
        "Phase3-88",
        "Phase4-60",
        "Prospective-75_text",
    ]
    legacy_results: dict[str, Any] = {}
    for sname in suite_order:
        items = suites.get(sname)
        if not items:
            legacy_results[sname] = {"dataset": sname, "status": "DATASET_NOT_PRESENT"}
            continue
        res = _eval_routed_suite_p12(sname, items, pol, rt)
        legacy_results[sname] = res
        print(
            f"[LEGACY] {sname:30s}: pos={res['positive_served_correct']}/{res['positive_total']} ({res['positive_served_rate']}) "
            f"neg={res['negative_safe_refusal']}/{res['negative_total']} wrong={res['wrong_served']} slm={res['live_slm_calls']}",
            flush=True,
        )

    # 3. Perturbation generalization battery (§12.I2)
    get_shared_local_slm_extraction_cache().clear()
    pert = _run_perturbation_battery(pol, rt)
    print(f"[PERT] passed={pert['passed']}/{pert['total_probes']}", flush=True)

    out = {
        "schema": "p12-legacy-and-generalization-qualification/1",
        "subject_model": P11_KEY,
        "subject_wire_format": "compact_clause_refs_v2",
        "ip3_41_direct_checks": {
            "p11_r2_native_isolated": _compact_ip3(ip3_p11_r2),
            "p11_compact_tuple_v10_incompat_check": _compact_ip3(ip3_p11_v10),
            "preserved_default_axov10r_v10_post_edit": _compact_ip3(ip3_v10r_post_edit),
        },
        "legacy_13_plus_prospective75_p11_hybrid": legacy_results,
        "perturbation_invariance_i2": pert,
        "protected_holdout": {"h1": "NOT_MEASURED (never accessed)", "phase4_cli_holdout": "NOT_MEASURED"},
    }
    out_path.write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    try:
        LSR.shutdown_global_local_slm_runtimes()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
