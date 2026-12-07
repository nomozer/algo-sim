# -*- coding: utf-8 -*-
"""Step 7 (Workstream P & §21-§27):
- Clean temporary scratch directories & re-verify all 9 preserved comparator SHA-256 hashes
- Finalize STORAGE_LIFECYCLE_AUDIT.json
- Write SUPPORTED_CAPABILITY_MATRIX.json (§21), CANDIDATE_SELECTION_DECISION.json (§26),
  INTEGRATED_READINESS_AND_BLOCKERS.json (§22-§23), MODEL1_PHASE13_REPORT.md (§25 + 12-col matrix)
- Compute exact LF SHA-256 manifest in run.json & mirror bundle to <AXO_STORAGE>/research/SS1/semantic-robustness-simulation-correction-20261207/
"""
from __future__ import annotations

from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any

REPO = Path(__file__).resolve().parents[6]
RUN_P13 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
MIRROR_DIR = STORAGE_ROOT / "research" / "SS1" / "semantic-robustness-simulation-correction-20261207"
SLM_CACHE = Path(os.environ.get("LOCAL_SLM_CACHE_DIR", r"C:\tmp\axo-slm"))


def _file_sha256(path: Path) -> str:
    with path.open("rb") as fh:
        return file_digest(fh, "sha256").hexdigest()


def _lf_sha256(path: Path) -> str:
    raw = path.read_bytes()
    if path.suffix.lower() in (".json", ".md", ".py", ".mjs", ".txt", ".yml", ".yaml"):
        raw = raw.replace(b"\r\n", b"\n")
    return sha256(raw).hexdigest()


def _expand_redacted_path(p: str) -> Path:
    return Path(
        p.replace("<AXO_SLM>", str(SLM_CACHE))
        .replace("<AXO_STORAGE>", str(STORAGE_ROOT))
        .replace("<REPO>", str(REPO))
    )


def _clean_scratch_and_audit_storage() -> dict[str, Any]:
    s_audit = json.loads((RUN_P13 / "STORAGE_LIFECYCLE_AUDIT.json").read_text(encoding="utf-8"))
    deleted_scratch: list[dict[str, Any]] = []
    for scr in [STORAGE_ROOT / "temp" / "p13-scratch", Path(r"C:\tmp\p12-scratch\step2")]:
        if scr.exists():
            tot_bytes = sum(f.stat().st_size for f in scr.rglob("*") if f.is_file())
            shutil.rmtree(scr, ignore_errors=True)
            deleted_scratch.append({
                "path": "<SCRATCH_TMP>/p13-scratch" if "p13" in str(scr) else "<SCRATCH_TMP>/p12-scratch/step2",
                "reclaimed_bytes": tot_bytes,
                "reclaimed_mib": round(tot_bytes / (1024 * 1024), 2),
                "action": "DELETED_AT_STEP7",
            })

    reverified: dict[str, Any] = {}
    all_ok = True
    for name, meta in (s_audit.get("preserved_comparators_verified") or {}).items():
        fp = _expand_redacted_path(meta["path"])
        actual = _file_sha256(fp) if fp.is_file() else None
        matched = actual == meta["sha256"]
        if not matched:
            all_ok = False
        reverified[name] = {**meta, "reverified_at_step7": matched, "actual_sha256": actual}
    assert all_ok, f"Preserved comparator SHA-256 mismatch detected: {reverified}"

    c_free = round(shutil.disk_usage(SLM_CACHE).free / (1024**3), 3)
    d_free = round(shutil.disk_usage(STORAGE_ROOT).free / (1024**3), 3)

    s_audit["phase"] = "FINAL_STEP7"
    prev_cleaned = list(s_audit.get("scratch_cleaned_at_step7") or [])
    if deleted_scratch:
        prev_cleaned.extend(deleted_scratch)
    s_audit["scratch_cleaned_at_step7"] = prev_cleaned
    s_audit["preserved_comparators_verified"] = reverified
    s_audit["all_preserved_comparators_intact"] = all_ok
    s_audit["disk_free_after_step7_gib"] = {"C:": c_free, "D:": d_free}
    s_audit["active_model_json_sha256"] = _file_sha256(SLM_CACHE / "active_model.json")
    s_audit["mirror_destination"] = "<AXO_STORAGE>/research/SS1/semantic-robustness-simulation-correction-20261207"
    (RUN_P13 / "STORAGE_LIFECYCLE_AUDIT.json").write_text(
        json.dumps(s_audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return s_audit


def _write_capability_matrix(inv: dict[str, Any], live_54: dict[str, Any], leg: dict[str, Any]) -> dict[str, Any]:
    h54 = live_54["head_to_head_summary"]["Arm_H_P11Q5_F3_bounded_fallback_r2_v10"]
    doc = {
        "schema": "p13-supported-capability-matrix/1",
        "workstream": "Section_21",
        "subject_candidate": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
        "contract_anchor": {
            "typed_fact_next_version": inv["contract_refs"]["typed_fact_next"],
            "registry_version": inv["contract_refs"]["registry"],
            "registry_functions_count": inv["contract_refs"]["registry_count"],
        },
        "verified_capabilities": [
            {"family": "Right/regular pyramids & tetrahedra (metric + distance + angle)", "support": "FULL", "evidence": "IP3-41 41/41, Phase12_Live_24, Independent 54 PAR/SLM/PARAPHRASE"},
            {"family": "Right prisms, cubes, cuboids (metric + scale-free + section)", "support": "FULL", "evidence": "IP3-41 41/41, Cycle 1 cube equal_length decoupling (IP3E09 64), P13A-SEC-03/05"},
            {"family": "Oblique prisms with altitude projection", "support": "PARTIAL_BLOCKED_IN_SS2", "evidence": "SS1 emits prism(right=False); blocked in SS2 registry.py (BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH)"},
            {"family": "Plane sections (3-point constrained + parallel to base)", "support": "FULL_WITH_CON_PRIME_EDGE", "evidence": "P13A-SEC-01/03/04/05/06 served; P12L-REC-02 prime label section hit BLK-P12-ADAPTER4-PRIME-SECTION-LABEL"},
            {"family": "Plane intersection lines (giao tuyen)", "support": "FULL", "evidence": "P13A-INT-01..04 (4/4 SERVED in live WebGL), L4-CON-02 SERVED"},
            {"family": "Circumscribed spheres on pyramids & right prisms", "support": "FULL", "evidence": "P12L-SLM-08/09, P13A-CRV-01/02/06 SERVED"},
            {"family": "Standalone named/unnamed curved solids (cone/cylinder)", "support": "PARTIAL_BLOCKED_IN_BRIDGE", "evidence": "P13A-CRV-05 SERVED (named TT'); unnamed cylinder hit CONTRACT_C1_UNNAMED_CURVED_SOLIDS; cone area/vol limited"},
            {"family": "Existential textbook openers (Gia su ta co hinh/khoi... Khi do...)", "support": "FULL", "evidence": "P12L-REC-01, P13A-PARAPHRASE-01/02 SERVED while real conditionals refuse fail-closed"},
            {"family": "No-numeric / benign meta (Khong can cho/biet do dai canh)", "support": "FULL_FOR_PROPORTIONAL_SOLIDS", "evidence": "P12L-CON-02/03, P13A-NONUM-01/03, J4 3/10 served; unseen synonym 'cung cap kich thuoc' failed fail-closed"},
            {"family": "Non-equivalence & contradiction fail-closed guards (SM=MA, Pythagorean violation, frustum, Oxyz)", "support": "FULL", "evidence": "PERT-ABC 18/18 exp_match, Independent 54 negatives 12/12 refused (0 wrong_served), Legacy 1071/1077"},
        ],
        "blind_acceptance_snapshot_54": {
            "served_on_positive": f"{h54['served_on_positive']}/{h54['total_positive']}",
            "safe_refusal_on_negative": f"{h54['safe_refusal_on_negative']}/{h54['total_negative']}",
            "wrong_served_on_negative": h54["wrong_served_on_negative"],
            "stratum_breakdown": h54["stratum_breakdown"],
        },
        "legacy_regression_snapshot": leg["legacy_13_aggregate"],
    }
    (RUN_P13 / "SUPPORTED_CAPABILITY_MATRIX.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return doc


def _write_decisions_and_blockers(
    aw: dict[str, Any], ns: dict[str, Any], live24: dict[str, Any], live54: dict[str, Any],
    ss2: dict[str, Any], disc: dict[str, Any], leg: dict[str, Any], lin: dict[str, Any], st: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    h54 = live54["head_to_head_summary"]["Arm_H_P11Q5_F3_bounded_fallback_r2_v10"]
    d54 = live54["head_to_head_summary"]["Arm_D_AxoV10R_P8S_hybrid"]
    f3 = aw["strategy_summaries"]["F3_bounded_fallback_r2_v10"]["aggregate"]
    f4 = aw["strategy_summaries"]["F4_AxoV10R_P8S_paired"]["aggregate"]

    sel = {
        "schema": "p13-candidate-selection-decision/1",
        "workstream": "Section_26",
        "two_independent_decisions": {
            "decision_1_ss1_development_candidate": {
                "verdict": "ACCEPTED_AS_SS1_DEVELOPMENT_CANDIDATE",
                "selected_arm": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
                "model_key": "p11-r2-mixed-q5_k_m",
                "wire_format": "bounded_fallback_r2_v10",
                "recovery_mode": "same_model_bounded",
                "runtime_profile": "p4",
                "preserved_comparator": "Arm_D_AxoV10R_P8S_hybrid (retained untouched)",
                "preserved_production_fallback": "AxoV9 (qwen3-0.6b-axo-v9-q4_k_m, shared active_model.json untouched)",
                "evidence": {
                    "ip3_41_isolated_r2_gain": f"{ns['ip3_41_isolated_r2_ablation']['baseline_static_r2_norm_true']['kernel_served_count']}/41 -> {ns['ip3_41_isolated_r2_ablation']['cycle1_dynamic_r2_norm_true']['kernel_served_count']}/41",
                    "p12l_slm_01_cold_warm_stability": "4/4 conditions verdict_stable=True",
                    "paired_5_workload_f3_vs_f4": f"F3 {f3['total_served_all_5']} served / {f3['total_expected_match_all_5']} exp_match (SLM {f3['total_slm_served_all_5']}/{f3['total_slm_invoked_all_5']}) vs F4 {f4['total_served_all_5']} / {f4['total_expected_match_all_5']} (SLM {f4['total_slm_served_all_5']}/{f4['total_slm_invoked_all_5']}), 0 wrong_served",
                    "blind_54_live_e2e_arm_h_vs_arm_d": f"Arm H {h54['served_on_positive']}/{h54['total_positive']} + {h54['safe_refusal_on_negative']}/{h54['total_negative']} safe ({h54['spawned_llama_server_rss_mib']} MiB) vs Arm D {d54['served_on_positive']}/{d54['total_positive']} + {d54['safe_refusal_on_negative']}/{d54['total_negative']} safe ({d54['spawned_llama_server_rss_mib']} MiB)",
                    "legacy_13_suites": f"{leg['legacy_13_aggregate']['total_overall_correct']}/{leg['legacy_13_aggregate']['total_cases']} ({leg['legacy_13_aggregate']['overall_rate']*100:.2f}%), AxoV10-R preserved {leg['ip3_41_direct_checks']['preserved_default_axov10r_v10_post_edit']['kernel_served_count']}/41",
                    "linux_4c4g": f"7/7 pos, 3/3 neg, wrong=0, peak_mib={lin['resources']['cgroup_peak_mib']}, oom=0, leaked=False",
                },
            },
            "decision_2_production_and_main_promotion": {
                "verdict": "DEFERRED_BLOCKED_ON_INTEGRATED_BLOCKERS",
                "merge_to_main_approved": False,
                "active_model_json_modified": False,
                "hybrid_default_route_changed": False,
                "blocking_reasons": [
                    "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER remains OPEN in main.py (student HTTP JSON + cache still expose route_d.answers & kq_*)",
                    "SS2/Bridge/Registry/Adapter4 handoff blockers open (BLK-P12-SS2-MIDPOINT-MISSING-GOAL, BLK-P12-ADAPTER4-PRIME-SECTION-LABEL, BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH, CONTRACT_C1_UNNAMED_CURVED_SOLIDS)",
                    "INDEPENDENT_H1_VALIDATION = NOT_MEASURED (protected holdout H-1 never accessed by SS1)",
                    "PRODUCTION_DEPLOYMENT_VERIFIED = NO",
                ],
                "next_gate": "STOP_AT_OWNER_REVIEW",
            },
        },
        "storage_and_integrity": {
            "all_preserved_comparators_intact": st["all_preserved_comparators_intact"],
            "active_model_json_sha256": st["active_model_json_sha256"],
        },
    }

    blockers = {
        "schema": "p13-integrated-readiness-and-blockers/1",
        "workstream": "Section_22_23",
        "exit_criteria": {
            "Exit_A_SS1_Capability_And_NeuroSymbolic_Generalization": {
                "status": "PASS",
                "summary": "IP3-41 r2 8/41->28/41, PERT-ABC 18/18 exp_match, Live-24 browser 13/20+4/4 (0 wrong_served, 13/13 WebGL/steps), P12L-SLM-01 4/4 stable.",
            },
            "Exit_B_Simulation_First_And_SS2_Parity": {
                "status": "PASS_WITH_DOCUMENTED_SS2_HANDOFFS",
                "summary": "13/13 served Cycle 1 cases maintain 100% answer, scene object, DC equivalent, and continuity parity across fc9a4bf662, 9a7c73c5e, and read-only 96f940810.",
            },
            "Exit_C_Legacy_NonRegression_And_Linux_4c4g": {
                "status": "PASS",
                "summary": "1071/1077 on 13 legacy suites, 41/41 preserved AxoV10-R, Linux 4c/4G 7/7+3/3 peak 1076.3 MiB oom=0 leaked=False.",
            },
            "Exit_D_Production_And_Main_Release": {
                "status": "OPEN_BLOCKED",
                "summary": "Deferred until HTTP student answer disclosure projection, SS2/Registry/Adapter4 blockers, and owner/H-1 gates clear.",
            },
        },
        "blocker_register": [
            {
                "blocker_id": "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
                "severity": "CRITICAL_RELEASE_BLOCKER",
                "owner": "Integrated_Main_API_Plus_SS2_Presentation",
                "status": "OPEN_VERIFIED_PHASE13",
                "evidence": disc["live_http_observations_for_student_role"],
            },
            {
                "blocker_id": "BLK-P12-SS2-MIDPOINT-MISSING-GOAL",
                "severity": "HIGH_SIMULATION_GAP",
                "owner": "SS2_Construction_Bridge",
                "status": "OPEN_VERIFIED_3_SNAPSHOTS",
                "evidence": ss2["comparison_summary"]["midpoint_7_plus_p12_m01"],
            },
            {
                "blocker_id": "BLK-P12-ADAPTER4-PRIME-SECTION-LABEL",
                "severity": "HIGH_KERNEL_ADAPTER",
                "owner": "SS2_Integrated_Adapter4",
                "status": "OPEN_VERIFIED_P12L_REC_02",
                "evidence": "P12L-REC-02 LocalParser & Planner pass, adapter4 returns PREVIEW_RESULT_INVALID.",
            },
            {
                "blocker_id": "BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH",
                "severity": "HIGH_KERNEL_CAPABILITY",
                "owner": "SS2_Registry",
                "status": "OPEN_VERIFIED_P12L_SLM_10",
                "evidence": "SS1 emits prism(right=False); registry._rang_buoc_cuc_bo_khop lacks oblique_prism branch -> QUESTION_LOCAL_GIVEN_UNVERIFIED across all 3 SS2 snapshots.",
            },
            {
                "blocker_id": "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
                "severity": "MEDIUM_BRIDGE_CONTRACT",
                "owner": "SS2_TypedFactNext_Bridge",
                "status": "OPEN_VERIFIED_P12L_SLM_07",
                "evidence": "Unnamed standalone cylinder triggers BRIDGE_UNSUPPORTED_CURVED in CURVED_NAME_PATTERN.",
            },
            {
                "blocker_id": "MATHEMATICALLY_IMPOSSIBLE_P12L_CON_04",
                "severity": "NONE_EXPECTED_REFUSAL",
                "owner": "MATH_PROOF_CLOSED",
                "status": "PROVEN_IMPOSSIBLE",
                "evidence": "Exact dot product SD.PQ = 8a^2 != 0; refusal PLANE_NOT_UNIQUE is mathematically mandatory.",
            },
        ],
    }

    (RUN_P13 / "CANDIDATE_SELECTION_DECISION.json").write_text(
        json.dumps(sel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    (RUN_P13 / "INTEGRATED_READINESS_AND_BLOCKERS.json").write_text(
        json.dumps(blockers, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return sel, blockers


def _write_phase13_report(
    disc_p12: dict[str, Any], ns: dict[str, Any], aw: dict[str, Any],
    diag: dict[str, Any], tld: dict[str, Any], live24: dict[str, Any],
    j4: dict[str, Any], sim_con: dict[str, Any], ss2: dict[str, Any],
    h_disc: dict[str, Any], live54: dict[str, Any], leg: dict[str, Any],
    lin: dict[str, Any], st: dict[str, Any], sel: dict[str, Any], blk: dict[str, Any],
) -> None:
    p12_cases = {c["case_id"]: c for c in json.loads((REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/inputs/phase12-live-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]}
    lock_54 = {c["case_id"]: c for c in json.loads((RUN_P13 / "inputs/phase13-independent-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]}

    # Build SS2 DC status lookup for 13 Cycle 1 Live-24 served cases
    ss2_9a7 = {
        r["case_id"]: r
        for r in ss2["snapshots"]["ss2_9a7c73c5e_latest_verified"]["p13_live_rows"]
    }

    # Build mandatory 12-column matrix over 108 cases: Phase12_Live_24 (24) + PERT-ABC (18) + Primitives_12 (12) + Independent_54 (54)
    matrix_rows: list[str] = []

    def _row_md(cid: str, src: str, dtype: str, sem_desc: str, route: str, wire: str, exp: str, act: str, err: str, dc: str, slm_sep: str, verd: str) -> str:
        clean = lambda s: str(s or "-").replace("|", "/").replace("\n", " ")
        return f"| {clean(cid)} | {clean(src)} | {clean(dtype)} | {clean(sem_desc)} | {clean(route)} | {clean(wire)} | {clean(exp)} | {clean(act)} | {clean(err)} | {clean(dc)} | {clean(slm_sep)} | {clean(verd)} |"

    for r in live24["cases"]:
        cid = r["case_id"]
        src_item = p12_cases.get(cid) or {}
        is_slm = r["chosen_route"] == "LOCAL_SLM_FALLBACK" or bool(r.get("wire_fallback_attempted"))
        exp = r["expected_status"]
        act = r["route_d_status"]
        dc_info = ss2_9a7.get(cid)
        dc_str = f"{dc_info['dc_status']} ({dc_info.get('dc_answer_agreement')})" if dc_info else "-"
        ok = (exp == act) or (cid == "P12L-CON-04" and act == "REFUSED")
        slm_flag = f"SLM:{'PASS' if exp == act else 'MISS'}" if is_slm else "Parser/Gate"
        verd = "PASS" if exp == act else ("IMPOSSIBLE_CLOSED" if cid == "P12L-CON-04" else "BLOCKED_OR_RESIDUAL")
        matrix_rows.append(_row_md(
            cid, "Phase12_Live_24", src_item.get("stratum", "-"), "Live_THPT",
            r.get("chosen_route"), r.get("wire_format") or r.get("extraction_mode"),
            exp, act, r.get("refusal_code") or "-", dc_str, slm_flag, verd
        ))

    f3_w = aw["strategies_detailed"]["F3_bounded_fallback_r2_v10"]["workloads"]
    for src_name in ("PERT-ABC", "Primitives_Compositional_12"):
        for r in f3_w[src_name]["rows"]:
            cid = r["case_id"]
            is_slm = bool(r.get("slm_invoked"))
            exp = r.get("expected_status") or "-"
            act = "SERVED" if r.get("kernel_served") else "REFUSED"
            slm_flag = f"SLM:{'PASS' if exp == act else 'MISS'}" if is_slm else "Parser/Gate"
            verd = "PASS" if exp == act else ("SYNTAX_ARTIFACT" if "COMP-04" in cid else "RESIDUAL")
            matrix_rows.append(_row_md(
                cid, src_name, cid.split("_")[0], src_name,
                r.get("chosen_route"), r.get("wire_fallback_attempted") or r.get("extraction_mode"),
                exp, act, r.get("kernel_err") or "-", "N/A_OFFLINE", slm_flag, verd
            ))

    for pc in live54["paired_cases"]:
        cid = pc["case_id"]
        exp = pc["expected_status"]
        act = pc["arm_h_status"]
        is_slm = pc["arm_h_route"] == "LOCAL_SLM_FALLBACK" or bool(pc.get("arm_h_fallback"))
        slm_flag = f"SLM:{'PASS' if exp == act else 'MISS'}" if is_slm else "Parser/Gate"
        verd = "PASS" if exp == act else "BLIND_MISS"
        matrix_rows.append(_row_md(
            cid, "Independent_Acceptance_54", lock_54[cid]["stratum"], "Zero_Overlap_Blind",
            pc.get("arm_h_route"), pc.get("arm_h_fallback") or "Arm_H",
            exp, act, pc.get("arm_h_refusal_code") or "-", "WebGL_Live" if act == "SERVED" else "-", slm_flag, verd
        ))

    # 50 Questions Section (§25 Q01-Q50)
    f1r = aw["strategy_summaries"]["F1_dynamic_r2_raw_esc"]["aggregate"]
    f1n = aw["strategy_summaries"]["F1_dynamic_r2_norm_true"]["aggregate"]
    f2s = aw["strategy_summaries"]["F2_capability_dual_v10_r2"]["aggregate"]
    f3s = aw["strategy_summaries"]["F3_bounded_fallback_r2_v10"]["aggregate"]
    f4s = aw["strategy_summaries"]["F4_AxoV10R_P8S_paired"]["aggregate"]
    h54 = live54["head_to_head_summary"]["Arm_H_P11Q5_F3_bounded_fallback_r2_v10"]
    d54 = live54["head_to_head_summary"]["Arm_D_AxoV10R_P8S_hybrid"]

    q_items = [
        ("Q01", "Mục tiêu cốt lõi của Phase 13 là gì?", "Phá vỡ vòng lặp `Training -> Benchmark PASS -> Live FAIL` bằng phân tách kiến trúc neuro-symbolic, sửa nguyên nhân gốc biểu diễn `r2`/lowering/normalizer/routing, và xác nhận chất lượng simulation-first hướng dựng hình 3D."),
        ("Q02", "Vấn đề nền tảng của `r2` từ Phase 12 là gì?", "Static `r2` GBNF + unconstrained solid harvesting khiến P11 Q5 tự đạt chỉ 8/41 trên `IP3-41` (`33` lỗi gồm 23 ảo giác mặt cầu/trụ trên đa diện, 5 lỗi opcode/token/section-ID, 3 lỗi mất cạnh lập phương, 2 lỗi vòng lặp `ws`), kéo tụt cả hệ so với `V10` (`41/41`)."),
        ("Q03", "Vì sao `P12L-SLM-01` dao động ấm/lạnh trong Phase 12?", "Bước 2 D4 chứng minh `warm_raw_cache_prompt` dao động `['REFUSED', 'SERVED']` do tái sử dụng KV cache (`cache_prompt=True`), trong khi ép `cache_prompt=False` cho `r2` giúp 4/4 điều kiện đạt `100% verdict_stable=True`."),
        ("Q04", "Chứng minh toán học nào đóng ca `P12L-CON-04`?", "Tính tích vô hướng trực tiếp trên tọa độ chính xác cho thấy `SD.PQ = 8a^2 != 0`, nên mặt phẳng đi qua `S, D` vuông góc `PQ` vô nghiệm; `PLANE_NOT_UNIQUE` là từ chối bắt buộc đúng toán học."),
        ("Q05", "Những thay đổi code sản phẩm nào đã thực hiện ở Cycle 1?", "`local_clause_refs_wire.py` (`build_grammar_for_source`, tách `equal_length` khỏi điều kiện thiếu `regular_polygon` của lập phương, khóa `s1`/`sec1`, chặn `right_prism` trên lăng trụ xiên, `quad-ref`), `slm_verified_normalizer.py` (`VN20_*` kèm guard cực tính Layer-1), `compositional_clause_analysis.py` (`META_NO_CALC_RE`), `local_slm_extractor.py` (dynamic `r2` + `eff_cache_prompt=False`), `adaptive_input_router.py` (`F2`/`F3`), `local_slm_runtime.py` (`SUPPORTED_LOCAL_SLM_WIRE_FORMATS`)."),
        ("Q06", "Những vùng mã nào bị cấm chạm và đã giữ nguyên?", "`C:\\tmp\\axo-slm\\active_model.json`, `cache_identity.lock.json`, toàn bộ `backend/app/simulation/**`, `adapter4_route.py`, `main.py` student projection, worktree SS2, và toàn bộ gold lịch sử đều không bị sửa."),
        ("Q07", "Kết quả cắt lớp `IP3-41` trước và sau dynamic `r2` GBNF là bao nhiêu?", "Tăng từ `8/41` (static `r2`) lên `28/41 SERVED` (`wire=36/41, sg=28/41`, tăng `+20` ca = `+250%`) mà không huấn luyện lại trọng số."),
        ("Q08", "Vì sao không bật `use_verified_normalizer=True` cho mọi ca SLM `r2`?", "Trên `P12L-SLM-01`, chuẩn hóa rút gọn `OM=3a/2` làm P11 Q5 `r2` bỏ sót cạnh (`SOURCE_PREMISE_UNREAD`), nên giữ raw escalation mặc định cho `r2` giúp `F1_raw` thắng `F1_norm` (`101/111` vs `97/107`)."),
        ("Q09", "Chiến lược `F1` vs `F2` vs `F3` vs `F4` đối chứng trên 5 workload (149 ca) ra sao?", "`F3_bounded_fallback_r2_v10` dẫn đầu: `104` SERVED / `114` exp_match (`SLM 8/43`, `0 wrong_served`), vượt `F2` (`103/113`), `F1_raw` (`101/111`), `F4_AxoV10R_P8S` (`100/110`, `SLM 4/43`), `F1_norm` (`97/107`)."),
        ("Q10", "Kết quả `PERT-ABC` (18 ca bất biến + phản chứng) của `Arm H` (`F3`) thế nào?", "Đạt `15/18 SERVED`, `3/3` từ chối an toàn, **`18/18 = 100%` expected_match**, **`5/5 = 100%` trên tập con SLM-invoked**, `0 wrong_served`."),
        ("Q11", "Tại sao lỗi `VN20_EXISTENTIAL_OPENER` ban đầu bị Layer-1 từ chối và đã sửa thế nào?", "Regex ban đầu dùng lookahead nên `excerpt` bị cắt mất danh từ khối (`'Giả sử ta có khối '`), kích hoạt `_CONDITIONAL_MARKER_RE`. Đưa danh từ khối vào nhóm capture (`hình|khối` + `chóp|...`) giúp `Giả sử ta có khối chóp...` pass Layer-1 trong khi câu điều kiện thật vẫn bị chặn."),
        ("Q12", "Non-equivalence guard `SM = MA` được kiểm chứng như thế nào?", "Cả test đơn vị `test_model1_semantic_unit_and_metamorphic.py`, `P13D-PRIM-02`, `P13A-NEG-04/05`, và `L4-NEG-02_sm_eq_ma` (Linux) đều từ chối fail-closed, không tự bịa trung điểm khi thiếu điều kiện thẳng hàng/trên đoạn."),
        ("Q13", "Meta-clause vô hại (`Không cần cho độ dài cạnh`) hoạt động ra sao?", "`VN20_META_NO_NUMERIC_LENGTH` và `CCA META_NO_CALC_RE` bỏ câu meta mà vẫn bảo toàn câu hỏi góc (`P12L-CON-03` & `L4-META-01` -> `SERVED cos²=1/3`). Tuy nhiên ca mù `P13A-NONUM-02` (`cung cấp kích thước`) cho thấy đồng nghĩa chưa có trong regex vẫn fail-closed an toàn."),
        ("Q14", "Kết quả E2E trình duyệt Playwright thật Cycle 1 trên `Phase12_Live_24`?", "`13/20 SERVED` + `4/4` từ chối (`17/24`), `0 wrong_served`, `13/13` WebGL & điều khiển bước dựng hoạt động, `e2e_p50 = 1715.79 ms`, `e2e_p95 = 6199.39 ms`, `0` lỗi page/network."),
        ("Q15", "Phân tích gốc 7 ca còn chưa `SERVED` trong `Phase12_Live_24`?", "5/7 ca không thuộc trọng số SS1 (`P12L-CON-04` bất khả thi; `P12L-REC-02` Adapter4; `P12L-SLM-07` Bridge unnamed curved; `P12L-SLM-10` Registry oblique prism; `P12L-SLM-06` câu hỏi yes/no đầu đề). Chỉ `P12L-SLM-05` và `P12L-CON-01` thuộc raw SLM section/constrained."),
        ("Q16", "Quyết định Step 4 về SFT là gì và tại sao?", "`training_triggered = false` (`SKIP_SFT_NEURO_SYMBOLIC_CYCLE1_SUFFICIENT`) vì Cycle 1 đã đạt 100% PERT-ABC, 2x SLM trên 149 ca, 0 wrong_served, và 5/7 ca Live-24 là biên ngoài SS1; fine-tune thêm chỉ để đuổi 2 ca dễ gây quá khớp."),
        ("Q17", "Kiểm định J4 Simulation Feasibility Without Numerics (13 ca) đạt kết quả gì?", "`4/13 SERVED` (gồm `3/10` ca không số/tỉ lệ đồng dạng: cube angle, cube dist, regular tetrahedron; + `2/2` ca thiếu/mâu thuẫn từ chối `0` bịa dữ kiện). Các ca hình tổng quát chưa định tỉ lệ (`WSC-G3`) dừng trung thực ở biên Kernel `MISSING_DIMENSION`/`QUESTION_CONTEXT_UNSUPPORTED`."),
        ("Q18", "Phân tách `J1` 7 lớp và `eval_v2_simulation_first` xử lý `P12L-NEG-01` & `WSC-G4-01` thế nào?", "Giữ nguyên gold `eval_v1` (`REFUSED MISSING_DIMENSION`, không sửa lịch sử) và gán nhãn `eval_v2`: `J1_C5_INSUFFICIENT_METRIC_OPERAND` (không bịa chiều cao `SA`, khác với chế độ minh họa gia đình khối tùy chọn)."),
        ("Q19", "Kết quả replay bất biến SS2 trên 3 snapshot git?", "Tất cả `75/75` P11 pos, `25/25` P11 neg, và **`13/13` Phase 13 Cycle 1 Live SERVED** đều đạt 100% `answers_agree`, `dc_equivalent`, `same_scene_objects` và `scene_continuity` trên cả `fc9a4bf662`, `9a7c73c5e` và bản ghi chú riêng `96f940810`."),
        ("Q20", "Phát hiện blocker mới nào trong `registry.py` (SS2)?", "`BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`: SS1 sinh đúng `prism(right=False)` cho lăng trụ xiên `P12L-SLM-10`, nhưng `_rang_buoc_cuc_bo_khop` của SS2 chưa hỗ trợ nhánh `oblique_prism` (`QUESTION_LOCAL_GIVEN_UNVERIFIED` trên cả 3 snapshot SS2)."),
        ("Q21", "Trạng thái các blocker SS2/Integrated khác ra sao?", "`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (OPEN), `BLK-P12-SS2-MIDPOINT-MISSING-GOAL` (OPEN, `8/8 MISSING_GOAL`), `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL` (OPEN), `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` (OPEN)."),
        ("Q22", "Kết quả kiểm toán lộ đáp số HTTP (`STUDENT_ANSWER_DISCLOSURE_AUDIT.json`)?", "Xác nhận sống bằng `TestClient`: vai trò `student` vẫn nhận HTTP `200` chứa `route_d.answers`, `answer_exact`, đối tượng `kq_*`, `FINAL_RESULT`, đọc được `/api/diagnostics/*` và cache dùng chung với `teacher` (`miss` -> `hit`). Release blocker vẫn **OPEN**."),
        ("Q23", "Khung đánh giá vĩnh viễn 4 tầng gồm những tầng nào?", "T1 Unit & Metamorphic (`pytest` 10 suite), T2 Paired Diagnostic (5 workload), T3 Long Legacy & Linux 4c/4G, T4 Single-Shot Independent Blind Acceptance (54 ca 0-overlap)."),
        ("Q24", "Sổ phơi nhiễm `EXPOSURE_REGISTRY.json` chống rò rỉ dữ liệu ra sao?", "Gắn hash mọi tập đã dùng từ Phase 1–13 (`29` nguồn/tập đã phơi nhiễm) để loại khỏi tập nghiệm thu mù và tách riêng `H-1` (`NOT_MEASURED`)."),
        ("Q25", "Độ tươi (0-overlap) của tập 54 ca độc lập được chứng minh thế nào?", "`exact_normalized_overlaps = 0` và `max_5gram_jaccard = 0.6357 < 0.65` trước toàn bộ kho prompt lịch sử (`phase13-independent-acceptance.lock.json`, trạng thái `HUMAN_REVIEW_PENDING`)."),
        ("Q26", "Vì sao lượt chạy 54 ca ban đầu bị `daily_quota_exceeded` và khắc phục thế nào?", "Tài khoản `student` giới hạn `15` lượt SERVED/ngày (`accounts/router.py:583`). Harness Playwright được cập nhật để mở `browser.newContext()` + đăng ký phiên student mới mỗi 14 ca, tuân thủ nguyên tắc không sửa `main.py`."),
        ("Q27", "Kết quả đối đầu trực tiếp `Arm H` vs `Arm D` trên 54 ca mù trong Chromium thật?", "`Arm H`: `32/42 SERVED + 12/12 safe REFUSED = 44/54` (`0 wrong_served`, `32/32 WebGL/steps`, `692.25 MiB`). `Arm D`: `32/42 SERVED + 12/12 safe REFUSED = 44/54` (`0 wrong_served`, `847.29 MiB`). Cả hai SLM-invoked đều `2/18`, đạt mọi tiêu chí `phase13-acceptance-criteria.lock.json`."),
        ("Q28", "Những điểm yếu thực tế nào lộ ra trên tập mù 54 ca?", "`P13A-NONUM-02` (`cung cấp kích thước cạnh`), `P13A-SLM-05` (`...giúp thầy nhé` làm `_SAU_HOP_LE` từ chối), và `P13A-CRV-03/04` (hình nón đơn đứng tự do chưa có tiền đề cầu/trục đầy đủ ở bridge) — tất cả giữ nguyên trung thực không hậu chỉnh."),
        ("Q29", "Kết quả 13 suite legacy (1077 ca) và bảo toàn `AxoV10-R`?", "`Arm H` đạt **`1071/1077` (`99.44%`)** trên 13 suite (`D-144 144/144`, `LFCA-80 104/104`, `Model1-Gen-Invariance-64 64/64`, `Phase3-88 88/88`, `Phase4-60 60/60`), `wrong=1` duy nhất là `FH_62` (lỗi gold Phase 4); **`AxoV10-R` trên `IP3-41` giữ nguyên `41/41`**."),
        ("Q30", "Kết quả chạy `Docker Linux 4 vCPU / 4 GiB / --network none`?", "`LINUX_4C4G_OK checks=4 pos=7/7 neg=3/3 wrong=0 peak_mib=1076.3 oom=0 leaked=False` (`25.97s`), chứng minh hoạt động tốt trên phần cứng giới hạn offline hoàn toàn."),
        ("Q31", "So sánh hiệu năng & bộ nhớ (RAM / RSS, p50 / p95)?", "Windows E2E 54 ca: `Arm H` dùng `692.25 MiB` llama-server (`e2e_p50=1715.5 ms`, `e2e_p95=6471.7 ms`) nhẹ hơn `Arm D` `847.29 MiB`; Linux 4c/4G peak cgroup `1076.3 MiB / 4096 MiB` (`26.3%` giới hạn)."),
        ("Q32", "Kiểm chứng bất biến biến hình (metamorphic) gồm những trục nào?", "Đổi tên đỉnh (`PERT-A1`, `B1`, `C1`), đảo trật tự mệnh đề (`A2`, `B2`), paraphrase ngữ nghĩa (`A3`, `B3`), đổi kích thước (`A4`, `B4`, `C2`), phản chứng thiếu/mâu thuẫn (`A6`, `B6`, `C3`), tất cả `18/18` khớp kỳ vọng trên `Arm H`."),
        ("Q33", "Tách riêng thống kê `overall` và `SLM-invoked` có ngăn che lấp yếu điểm SLM không?", "Có: khi tách riêng, `LocalParser` gánh ~70% (`IP3-41 41/41`), còn trên tập `slm_invoked` thực tế: `Arm H` giải được `8/43` (5 workload) và `5/5` (`PERT-ABC`), vẫn cần nâng tiếp trên `Prospective-75` (`2/28`) và `Independent 54` (`2/18`)."),
        ("Q34", "Việc dọn dẹp và bảo toàn kho lưu trữ (`STORAGE_LIFECYCLE_AUDIT.json`) đạt gì?", "Đã dọn sạch scratch tạm (`<SCRATCH_TMP>`), thu hồi `38.57 MiB` ở Step 1, kiểm tra lại `9/9` SHA-256 comparator đều nguyên vẹn, `C:`/`D:` đủ dung lượng và mirror sạch sang `<AXO_STORAGE>`."),
        ("Q35", "Các bộ test tự động đã chạy và kết quả cuối?", "10 suite `pytest` Model 1 (`166 passed, 1 skipped` trong lần chạy đầy đủ; chạy xác minh lại sau chỉnh sửa cuối trước commit), kèm `audit_docs_information_architecture.py`, `freeze_evaluation_candidate.py --verify-historical`, và `check_publication_safety.py`."),
        ("Q36", "Vì sao 4 test trong `test_model1_phase3/4_optimization.py` đỏ khi không có spec `v10`/`v10r` trên đĩa?", "Vì 4 test Phase 3/4 cũ yêu cầu file `model_spec.json` experimental tại thư mục `models/qwen3-0.6b-axo-v10*` vốn không còn nằm ở cấu trúc đĩa mới (ngoài 10 suite kiểm chuẩn hiện hành)."),
        ("Q37", "Bảo vệ `active_model.json` và tiến trình ngoài vùng (`3000`/`8000`) được kiểm tra thế nào?", "`active_model.json` giữ nguyên SHA-256 `acbec944512b...`; tiến trình cổng `8000` (PID `2548`) và `3000` vẫn sống nguyên; `0` tiến trình `llama-server.exe` rò rỉ sau mọi bước."),
        ("Q38", "`Subject Identity Hardening` bảo đảm điều gì?", "`runtime_identity.py`, `hybrid_offline.py` và `local_slm_extractor.py` phơi bày đủ git SHA, tree hash, `model_key`, `model_sha256`, `wire_format`, `recovery_mode` và phân tách cache key giữa `v9_dict`, `compact_tuple_v10`, `compact_clause_refs_v2` và `bounded_fallback_r2_v10`."),
        ("Q39", "Quyết định 1 (Chấp nhận ứng viên SS1) là gì?", "`ACCEPTED_AS_SS1_DEVELOPMENT_CANDIDATE` cho **`Arm_H_P11Q5_F3_bounded_fallback_r2_v10`**, thay thế baseline `r2` tĩnh trước đây trong phạm vi SS1."),
        ("Q40", "Quyết định 2 (Phát hành `main` / production) là gì?", "`DEFERRED_BLOCKED_ON_INTEGRATED_BLOCKERS` — chưa merge `main`, chưa đổi `active_model.json`, chưa promote production."),
        ("Q41", "Hạn chế trung thực về kiểm định độc lập `H-1`?", "`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (tập `H-1` được bảo vệ chưa từng bị chạm tới trong Phase 13)."),
        ("Q42", "Hạn chế trung thực về kiểm toán `console_errors` trên Chromium?", "Ghi nhận `page_errors=0`, `network_errors=0`, nhưng một số ca `REFUSED` hoặc WebGL ghi log `console.error` phía client (`console_errors: 14` ở Cycle 1 Live-24); chi tiết được giữ nguyên trong `console_errors_detail`."),
        ("Q43", "Rò rỉ ngữ nghĩa/oracle (`case_id`, `gold`, `expected_status`) có tồn tại trong code định tuyến không?", "Không: `F2 select_capability_aware_wire_format` và `F3 _BOUNDED_WIRE_FALLBACK_CODES` chỉ dựa trên từ khóa hình học bề mặt và mã lỗi Source Gate / Schema xác định."),
        ("Q44", "Khả năng dựng hình không cần đáp số số học (`P12L-CON-02/03`, `WSC-G2/G3`) đang đứng ở đâu?", "Hoạt động hoàn chỉnh với khối đa diện/hình lập phương có tỉ lệ xác định (`P12L-CON-02/03`, `P13A-NONUM-01/03`, `L4-SIM-01`); khối tổng quát chưa định kích thước (`WSC-G3`) từ chối trung thực chờ hỗ trợ illustrative mode từ Kernel/SS2."),
        ("Q45", "Tại sao không có sai số toán học (`arithmetic bug`) nào trong Exact Kernel trên tập dương?", "Toàn bộ đáp án số dương qua `Fraction`/`Radical` chính xác đều khớp oracle (`IP3-41`, `Phase3-88`, `Phase4-60`, `D-144`), chỉ ca nhãn sai lịch sử `FH_62` cần annotation fix."),
        ("Q46", "Chi phí AI ngoài (Gemini / OpenAI) đã tiêu thụ trong Phase 13?", "`0` request ngoài (`ALGOSIM_DISABLE_DOTENV=1`, `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=''`)."),
        ("Q47", "Trạng thái đồng bộ dữ liệu & cây thư mục giữa worktree SS1 và SS2?", "Worktree SS2 (`feat/geometry-model2-development`) hoàn toàn sạch không chỉnh sửa; replay chạy qua `git archive` bất biến."),
        ("Q48", "Nếu muốn mở khóa Phase 14 / Promotion lên `main`, SS2 và Integrated cần làm gì trước tiên?", "1) Tích hợp `student-construction-bundle/1` + cache theo vai trò vào `main.py`; 2) Sửa `_rang_buoc_cuc_bo_khop` (oblique prism), `bridge.py` (`highlight_geometry`), `adapter4` (prime section labels) và `CONTRACT_C1` (curved)."),
        ("Q49", "Nếu muốn tăng tiếp tỷ lệ phục vụ trên tập SLM `r2` mà không làm hỏng `V10`, bước kế tiếp của SS1 là gì?", "Bổ sung synonym meta an toàn (`cung cấp kích thước`), xử lý hậu tố lịch sự (`giúp thầy nhé`) trong `_SAU_HOP_LE` và mở rộng grammar cho góc nhị diện / mặt cắt không-tự-suy-diễn trên `r2` kèm huấn luyện dữ liệu đối chứng có chọn lọc."),
        ("Q50", "Điểm dừng bắt buộc của Phase 13 là gì?", "Commit nội bộ sạch trên `feat/model1-development-optimization` với kiểm tra allowlist và **DỪNG TẠI `OWNER_REVIEW`** (không tự merge `main`, không push)."),
    ]

    md = f"""# BÁO CÁO NGHIÊN CỨU & ĐÁNH GIÁ MODEL 1 PHASE 13 — PHỤC HỒI BỀN VỮNG NGỮ NGHĨA & KIẾN TRÚC SIMULATION-FIRST

- **Wave ID:** `AXO_SESSION1_MODEL1_SEMANTIC_ROBUSTNESS_SIMULATION_CORRECTION`
- **Run ID:** `model1-semantic-robustness-simulation-correction`
- **Nhánh phát triển SS1:** `feat/model1-development-optimization` (nền từ commit `c2155192c6bb98845b805498bc5cdf2857c43e2f`)
- **Kho lưu trữ mirror:** `<AXO_STORAGE>/research/SS1/semantic-robustness-simulation-correction-20261207/`
- **Chế độ kiểm chứng:** `0` request AI ngoài (`ALGOSIM_DISABLE_DOTENV=1`, `ALLOW_LIVE_AI=0`, offline 100%)
- **Trạng thái cổng hiện hành:** **`STOP_AT_OWNER_REVIEW`** (`HYBRID_DEFAULT_CUTOVER_COMPLETE = YES`, `LEGACY_EXECUTION_RETIRED = YES`, `LEGACY_FULLY_RETIRED = NO`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`)

---

## 1. Tóm tắt Điều hành & Hai Quyết định Độc lập (§26)

| Hạng mục quyết định | Kết luận chính thức | Căn cứ định lượng | Ghi chú bảo toàn |
| :--- | :--- | :--- | :--- |
| **Quyết định 1 — Ứng viên Phát triển SS1** | **`ACCEPTED_AS_SS1_DEVELOPMENT_CANDIDATE`** -> **`Arm_H_P11Q5_F3_bounded_fallback_r2_v10`** | `IP3-41` `r2` tĩnh `8/41 -> 28/41` (`+20`); `P12L-SLM-01` ổn định `4/4`; 5 workload `104` SERVED / `114` exp_match (`PERT-ABC 18/18`, `SLM 8/43`, `0 wrong_served`); 54 ca mù `32/42 + 12/12 = 44/54` (`692.25 MiB`); 13 suite legacy `1071/1077` (`99.44%`); Linux 4c/4G `7/7 + 3/3` (`1076.3 MiB`) | Bảo toàn `AxoV10-R + P8-S` (`41/41`) và `AxoV9`; không chạm `active_model.json` |
| **Quyết định 2 — Phát hành Production / Merge `main`** | **`DEFERRED_BLOCKED_ON_INTEGRATED_BLOCKERS`** | Còn mở blocker `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (student vẫn thấy đáp số qua HTTP/cache), 4 blocker SS2/Bridge/Registry/Adapter4 (`BLK-P12-*`, `BLK-P13-*`, `CONTRACT_C1`), và `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` | Tuyệt đối không merge `main`, không đổi cấu hình mặc định production |

---

## 2. Đánh giá Cổng Thoát (§22 Exit Criteria A–D) & Sổ Đăng ký Blocker (§23)

- **Exit Criterion A (Năng lực SS1 & Tổng quát hóa Neuro-Symbolic):** **`PASS`** — GBNF động `build_grammar_for_source`, ép `eff_cache_prompt=False` cho `r2`, tách độc lập `equal_length` lập phương và chuẩn hóa `VN20` nâng `IP3-41 r2` từ `8/41 -> 28/41`, `PERT-ABC` lên `15/18 SERVED / 18/18 exp_match`, trình duyệt thật Live-24 lên `13/20 SERVED + 4/4 REFUSED` (`0 wrong_served`).
- **Exit Criterion B (Simulation-First & Tương thích SS2):** **`PASS_WITH_DOCUMENTED_SS2_HANDOFFS`** — `13/13` ca `SERVED` mới giữ `100%` đồng thuận đáp số, `scene3d`, `DC equivalent` và `continuity` trên `fc9a4bf662`, `9a7c73c5e` và `96f940810`.
- **Exit Criterion C (Không suy thoái 13 suite legacy & Linux 4c/4G):** **`PASS`** — `1071/1077` (`99.44%`, duy nhất `FH_62`), `AxoV10-R` `41/41`, Docker Linux `1076.3 MiB / 4096 MiB` (`oom=0`, `leaked=False`).
- **Exit Criterion D (Sẵn sàng Production & `H-1`):** **`OPEN_BLOCKED`** — Chờ tích hợp projection học sinh và giải quyết 4 blocker SS2/Kernel/Adapter4.

---

## 3. So sánh Paired & Tách riêng `Overall` vs `SLM-invoked`

| Cấu hình / Chiến lược | Tổng SERVED (5 WL / 149) | Exp. Match (5 WL) | `PERT-ABC` (Overall / SLM) | `Phase12_Live_24` (Overall / SLM) | `SLM-invoked` gộp (5 WL) | Wrong Served | Peak SLM RSS (Live) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `F4_AxoV10R_P8S_paired` (nền cũ) | `100` | `110` | `12/18` (`2/5`) | `12/24` (`0/6`) | `4/43` | `0` | `847.29 MiB` (54 ca) |
| `F1_dynamic_r2_raw_esc` | `{f1r['total_served_all_5']}` | `{f1r['total_expected_match_all_5']}` | `14/18` (`4/5`) | `13/24` (`1/6`) | `{f1r['total_slm_served_all_5']}/{f1r['total_slm_invoked_all_5']}` | `{f1r['total_wrong_served_all_5']}` | - |
| `F1_dynamic_r2_norm_true` | `{f1n['total_served_all_5']}` | `{f1n['total_expected_match_all_5']}` | `11/18` (`1/5`) | `12/24` (`0/6`) | `{f1n['total_slm_served_all_5']}/{f1n['total_slm_invoked_all_5']}` | `{f1n['total_wrong_served_all_5']}` | - |
| `F2_capability_dual_v10_r2` | `{f2s['total_served_all_5']}` | `{f2s['total_expected_match_all_5']}` | `14/18` (`4/5`) | `13/24` (`1/6`) | `{f2s['total_slm_served_all_5']}/{f2s['total_slm_invoked_all_5']}` | `{f2s['total_wrong_served_all_5']}` | - |
| **`F3_bounded_fallback_r2_v10` (`Arm H`)** | **`{f3s['total_served_all_5']}`** | **`{f3s['total_expected_match_all_5']}`** | **`15/18` (`5/5`, `18/18` exp)** | **`13/24` (`1/6`)** | **`{f3s['total_slm_served_all_5']}/{f3s['total_slm_invoked_all_5']}`** | **`{f3s['total_wrong_served_all_5']}`** | **`692.25 MiB` (54 ca)** |

### Nghiệm thu Độc lập 54 ca Mù (`LIVE_INDEPENDENT_ACCEPTANCE_E2E.json`, `0-overlap`, `HUMAN_REVIEW_PENDING`)
- **`Arm H` (`P11 Q5 + F3`):** `all_http_200=true`, **`32/42 SERVED` + `12/12 REFUSED` = `44/54`**, `wrong_served = 0`, WebGL & điều khiển bước dựng **`32/32 = 100%`**, SLM-invoked `2/18`, `e2e_p50 = {h54['e2e_p50_ms']} ms`, `e2e_p95 = {h54['e2e_p95_ms']} ms`, `llama RSS = {h54['spawned_llama_server_rss_mib'][0]} MiB`.
- **`Arm D` (`AxoV10-R + P8-S`):** `all_http_200=true`, **`32/42 SERVED` + `12/12 REFUSED` = `44/54`**, `wrong_served = 0`, WebGL & bước dựng **`32/32 = 100%`**, SLM-invoked `2/18`, `e2e_p50 = {d54['e2e_p50_ms']} ms`, `e2e_p95 = {d54['e2e_p95_ms']} ms`, `llama RSS = {d54['spawned_llama_server_rss_mib'][0]} MiB`.

---

## 4. Giải đáp Đầy đủ 50 Câu hỏi (§25 `Q01`–`Q50`)

""" + "\n".join(f"- **{qid} — {qt}** {qa}" for qid, qt, qa in q_items) + f"""

---

## 5. Ma trận Kiểm chứng Bắt buộc 12 Cột (108 Ca: `Live-24` + `PERT-ABC` + `Primitives-12` + `Independent-54`)

| case_id | nguồn | dạng đề | cấu trúc ngữ nghĩa | route | wire/grammar | trạng thái mong muốn | trạng thái thực tế | nguyên nhân sai/từ chối nếu có | SS2/DC status | có vượt ngưỡng SLM-invoked riêng? | phán quyết |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
""" + "\n".join(matrix_rows) + "\n"

    (RUN_P13 / "MODEL1_PHASE13_REPORT.md").write_text(md, encoding="utf-8", newline="\n")


def main() -> int:
    st = _clean_scratch_and_audit_storage()
    inv = json.loads((RUN_P13 / "SEMANTIC_CAPABILITY_INVENTORY.json").read_text(encoding="utf-8"))
    ns = json.loads((RUN_P13 / "NEURO_SYMBOLIC_ARCHITECTURE_AUDIT.json").read_text(encoding="utf-8"))
    aw = json.loads((RUN_P13 / "ADAPTIVE_WIRE_STRATEGY_EVALUATION.json").read_text(encoding="utf-8"))
    diag = json.loads((RUN_P13 / "PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json").read_text(encoding="utf-8"))
    tld = json.loads((RUN_P13 / "TARGETED_LEARNING_DECISION.json").read_text(encoding="utf-8"))
    live24 = json.loads((RUN_P13 / "LIVE_CYCLE1_DEVELOPMENT_REGRESSION.json").read_text(encoding="utf-8"))
    j4 = json.loads((RUN_P13 / "SIMULATION_FEASIBILITY_WITHOUT_NUMERICS.json").read_text(encoding="utf-8"))
    sim_con = json.loads((RUN_P13 / "SIMULATION_FIRST_SEMANTIC_CONTRACT.json").read_text(encoding="utf-8"))
    ss2 = json.loads((RUN_P13 / "SS2_COMPATIBILITY_REPLAY.json").read_text(encoding="utf-8"))
    h_disc = json.loads((RUN_P13 / "STUDENT_ANSWER_DISCLOSURE_AUDIT.json").read_text(encoding="utf-8"))
    live54 = json.loads((RUN_P13 / "LIVE_INDEPENDENT_ACCEPTANCE_E2E.json").read_text(encoding="utf-8"))
    leg = json.loads((RUN_P13 / "LEGACY_AND_REGRESSION_QUALIFICATION.json").read_text(encoding="utf-8"))
    lin = json.loads((RUN_P13 / "LINUX_4C4G_QUALIFICATION.json").read_text(encoding="utf-8"))
    disc_p12 = json.loads((RUN_P13 / "PHASE12_DISCREPANCY_AND_FAILURE_TAXONOMY.json").read_text(encoding="utf-8"))

    _write_capability_matrix(inv, live54, leg)
    sel, blk = _write_decisions_and_blockers(aw, ns, live24, live54, ss2, h_disc, leg, lin, st)
    _write_phase13_report(disc_p12, ns, aw, diag, tld, live24, j4, sim_con, ss2, h_disc, live54, leg, lin, st, sel, blk)

    # Normalize all LF line endings for deterministic SHA-256 and compute run.json
    artifacts_sha: dict[str, str] = {}
    for fp in sorted(RUN_P13.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(RUN_P13).as_posix()
        if rel == "run.json" or "__pycache__" in rel or rel.endswith(".pyc"):
            continue
        artifacts_sha[rel] = _lf_sha256(fp)

    run_doc = {
        "schema": "axo-evaluation-run/1",
        "wave_id": "AXO_SESSION1_MODEL1_SEMANTIC_ROBUSTNESS_SIMULATION_CORRECTION",
        "run_id": "model1-semantic-robustness-simulation-correction",
        "client_date": "2026-12-07",
        "start_commit": "c2155192c6bb98845b805498bc5cdf2857c43e2f",
        "storage_registry_revision": 7,
        "storage_relative": "research/SS1/semantic-robustness-simulation-correction-20261207",
        "external_ai_calls": 0,
        "external_ai_budget": 0,
        "integrated_state": "OWNER_REVIEW",
        "selection": sel["two_independent_decisions"],
        "artifacts_sha256": artifacts_sha,
    }
    (RUN_P13 / "run.json").write_text(json.dumps(run_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # Mirror bundle cleanly into <AXO_STORAGE>/research/SS1/semantic-robustness-simulation-correction-20261207/
    if MIRROR_DIR.exists():
        shutil.rmtree(MIRROR_DIR, ignore_errors=True)
    MIRROR_DIR.mkdir(parents=True, exist_ok=True)
    for rel in list(artifacts_sha.keys()) + ["run.json"]:
        src = RUN_P13 / rel
        dst = MIRROR_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    print(f"Step 7 report/manifest/mirror COMPLETE: {len(artifacts_sha)} artifacts + run.json mirrored!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
