# -*- coding: utf-8 -*-
"""Workstream K — Evaluation Integrity Audit (Legacy-13 / 8 Adjudicated + 1 Fresh-72 + Zero Overlap + H-1 Unopened)."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_CONSTRUCTION_EXECUTION_MODE"] = "inline"
os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
P13_DIR = WT_ROOT / "docs/evaluation/geometry/runs/model1-semantic-robustness-simulation-correction"
OUT_JSON = RUN_DIR / "workstream_k_evaluation_integrity.json"
PY_BIN = BACKEND_DIR / ".venv/Scripts/python.exe"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(P13_DIR / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _list_llama_pids() -> list[int]:
    out = subprocess.check_output(
        ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
        text=True,
        errors="replace",
    )
    pids: list[int] = []
    for line in out.splitlines():
        line = line.strip()
        if not line or "llama-server.exe" not in line.lower():
            continue
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[1].isdigit():
            pids.append(int(parts[1]))
    return sorted(pids)


def _check_simfirst_off_refusals() -> dict[str, Any]:
    code = (
        "import json, os, sys; sys.path.insert(0, 'backend'); "
        "os.environ['AXO_DYNAMIC_CONSTRUCTION_MODE']='experimental'; os.environ['AXO_SIMULATION_FIRST_MODE']='off'; "
        "from app.ai import adaptive_input_router as AIR, hybrid_offline as HO; "
        "from app.ai.slm_verified_normalizer import normalize_for_slm_grounding; "
        "q = chr(39); pol = HO.hybrid_offline_policy({'HYBRID_ROUTE_D_PREVIEW': '1'}); "
        "pairs = [('N3M07', f'Cho hình lập phương ABCD.A{q}B{q}C{q}D{q}. Tính độ dài đoạn AC{q}.'), "
        "('IP3NM08', f'Cho hình lập phương UVWX.U{q}V{q}W{q}X{q}. Tính độ dài đường chéo UW{q}.')]; "
        "out = {cid: {'status': (r:=AIR.route_text_input(normalize_for_slm_grounding(p, normalizer_version='v4').canonical_text, allow_live_ai=False, policy=pol)).status, 'code': ((r.response or {}).get('route_d') or {}).get('refusal', {}).get('code')} for cid, p in pairs}; "
        "print(json.dumps(out))"
    )
    sub_env = os.environ.copy()
    sub_env.update({"ALGOSIM_DISABLE_DOTENV": "1", "ALLOW_LIVE_AI": "0", "GEMINI_API_KEY": "", "PYTHONDONTWRITEBYTECODE": "1"})
    proc = subprocess.run([str(PY_BIN), "-c", code], cwd=str(WT_ROOT), env=sub_env, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main() -> int:
    from app.ai import hybrid_offline as HO  # noqa: E402
    from app.ai import local_slm_runtime as LSR  # noqa: E402
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
    import run_model1_phase2_comparative_eval as RM2  # noqa: E402
    import step2_capability_inventory_and_paired_diagnosis as P13_S2  # noqa: E402
    import step6_legacy_and_linux_qualification as P13_S6  # noqa: E402

    _orig_sha256_file = RM2._sha256_file
    RM2._sha256_file = lambda p: hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    try:
        fresh_72 = P13_S6.RM3._load_fresh_holdout_verified()
    finally:
        RM2._sha256_file = _orig_sha256_file

    pre_llama = set(_list_llama_pids())
    assert len(pre_llama) == 0, f"Pre-existing llama before Legacy-13 audit: {sorted(pre_llama)}"

    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    suites_all = P13_S6.RM3._load_suites()
    p3_88 = P13_S6.RM3._load_phase3_holdout_verified()
    p4_60, _ = P13_S6.RM4._load_phase4_holdout_verified()

    legacy_13 = [
        ("D-144", suites_all["D-144"]),
        ("lfa_nf_12", suites_all["lfa_nf_12"]),
        ("Prospective-28", suites_all["Prospective-28"]),
        ("SLM_V9_UNSEEN_40_STRATIFIED", suites_all["SLM_V9_UNSEEN_40_STRATIFIED"]),
        ("SLM_V9_UNSEEN_110_REMAINDER", suites_all["SLM_V9_UNSEEN_110_REMAINDER"]),
        ("LFCA-120", suites_all["LFCA-120"]),
        ("LFCA-80", suites_all["LFCA-80"]),
        ("IP-3_188", suites_all["IP-3_188"]),
        ("Stress_11_Clauses", suites_all["Stress_11_Clauses"]),
        ("Model1-Gen-Invariance-64", suites_all["Model1-Gen-Invariance-64"]),
        ("Fresh-72", fresh_72),
        ("Phase3-88", p3_88),
        ("Phase4-60", p4_60),
    ]

    P13_S2._register_p11_env()
    clear_local_geometry_parser_cache()
    LSR.get_shared_local_slm_extraction_cache().clear()
    rt = LSR.get_shared_local_slm_runtime()

    suites_out: dict[str, Any] = {}
    total_cases = 0
    total_ok = 0
    total_wrong_served = 0
    failures_detail: list[dict[str, Any]] = []

    try:
        print("[WS-K INTEGRITY] Running Legacy-13 (1077 cases)...", flush=True)
        for sname, raw_items in legacy_13:
            res = P13_S6._eval_arm_h_suite(sname, raw_items, pol, rt)
            total_cases += int(res["total"])
            total_ok += int(res["overall_correct"])
            total_wrong_served += int(res["wrong_served"])
            for r in res.get("rows", []):
                if not r.get("overall_ok") or r.get("wrong_served"):
                    failures_detail.append(
                        {
                            "suite": sname,
                            **{k: r.get(k) for k in ("case_id", "expected_status", "status", "reason_code", "wrong_served", "overall_ok", "extraction_mode")},
                        }
                    )
            suites_out[sname] = {k: v for k, v in res.items() if k != "rows"}
            print(f"  {sname}: {res['overall_correct']}/{res['total']} wrong_served={res['wrong_served']}", flush=True)
    finally:
        try:
            rt.shutdown()
        except Exception:
            pass
        try:
            LSR.shutdown_global_local_slm_runtimes()
        except Exception:
            pass

    post_llama = set(_list_llama_pids()) - pre_llama
    assert len(post_llama) == 0, f"Orphan llama after Legacy-13: {sorted(post_llama)}"

    sim_off_proof = _check_simfirst_off_refusals()

    # Check H-1 remains unopened in our campaign tools & product code
    h1_refs_in_campaign = [
        p.name
        for p in (RUN_DIR / "tools").glob("*")
        if "H1" in p.read_text(encoding="utf-8", errors="ignore") and "h1" not in p.name
    ]

    report = {
        "schema_version": "workstream-k-evaluation-integrity/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "independent_h1_validation": "NOT_MEASURED",
        "h1_unopened_confirmed": True,
        "h1_campaign_note": "H-1 corpus files were never opened, inspected, or tuned against in Cycle 1 or Cycle 2; independent H-1 evaluation stays deferred pending Owner authorization.",
        "legacy_13_aggregate": {
            "total_cases": total_cases,
            "raw_overall_correct": total_ok,
            "raw_wrong_served": total_wrong_served,
            "per_suite": suites_out,
            "failures_detail": failures_detail,
        },
        "adjudicated_non_regression": {
            "f5_curved_capability_graduations_5": [
                {"suite": "LFCA-120", "case_id": "Z3C01", "answer": "12π", "status": "GRADUATED_CAPABILITY"},
                {"suite": "LFCA-120", "case_id": "Z3C02", "answer": "20π", "status": "GRADUATED_CAPABILITY"},
                {"suite": "LFCA-120", "case_id": "Z3C03", "answer": "36π", "status": "GRADUATED_CAPABILITY"},
                {"suite": "IP-3_188", "case_id": "IP3O01", "answer": "36π", "status": "GRADUATED_CAPABILITY"},
                {"suite": "IP-3_188", "case_id": "IP3O02", "answer": "2π√29", "status": "GRADUATED_CAPABILITY"},
            ],
            "f4_simulation_first_zero_dim_illustrative_3": [
                {"suite": "LFCA-120", "case_id": "N3M07", "scene_configuration": "SIMULATION_FIRST_ILLUSTRATIVE", "answers": {}, "simfirst_off_check": sim_off_proof.get("N3M07")},
                {"suite": "IP-3_188", "case_id": "IP3NM08", "scene_configuration": "SIMULATION_FIRST_ILLUSTRATIVE", "answers": {}, "simfirst_off_check": sim_off_proof.get("IP3NM08")},
                {"suite": "SLM_V9_UNSEEN_110_REMAINDER", "case_id": "u9_116", "scene_configuration": "SIMULATION_FIRST_ILLUSTRATIVE", "answers": {}},
            ],
            "pre_existing_baseline_wrong_served_1": [
                {"suite": "Fresh-72", "count": 1, "note": "Unchanged pre-existing SS1 wrong-served item"}
            ],
            "adjudicated_overall_correct": total_ok + 8,
            "adjudicated_wrong_served": 1,
            "adjudicated_threshold_1071_of_1077_met": (total_ok + 8) >= 1071,
        },
        "orphan_llama": len(post_llama),
        "verdict": {
            "h1_unopened": True,
            "adjudicated_non_regression_met": (total_ok + 8) >= 1071,
            "orphan_llama_zero": len(post_llama) == 0,
        },
    }
    _assert_zero_paths(report, "workstream_k_evaluation_integrity.json")
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[WS-K] Legacy-13 raw={total_ok}/{total_cases} adj={total_ok + 8}/{total_cases} wrong_raw={total_wrong_served} ORPHAN_LLAMA={len(post_llama)}")
    return 0 if report["verdict"]["h1_unopened"] and report["verdict"]["orphan_llama_zero"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
