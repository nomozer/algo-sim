# -*- coding: utf-8 -*-
"""Step 6.3: Run Arm H across IP3-41, all 13 legacy suites (1077+ cases), Prospective-75_text, PERT-ABC,
and Linux 4 vCPU / 4 GiB / --network none Docker Qualification.
"""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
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
RUN_P13 = Path(__file__).resolve().parents[1]
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage"))
SCRATCH = STORAGE_ROOT / "temp" / "p13-scratch"
SCRATCH.mkdir(parents=True, exist_ok=True)
os.environ["ALGOSIM_CACHE_DB"] = str(SCRATCH / "step6_legacy_cache.db")
os.environ["DATABASE_URL"] = f"sqlite:///{(SCRATCH / 'step6_legacy.db').as_posix()}"

for p in (
    str(REPO / "backend"),
    str(REPO / "backend/scripts"),
    str(REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/tools"),
    str(RUN_P13 / "tools"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    get_shared_local_slm_extraction_cache,
    run_local_slm_extraction as _orig_run_slm,
)
import evaluate_model1_semantic_scoring as EMS  # noqa: E402
from evaluate_model1_semantic_scoring import evaluate_ip3_41_isolation  # noqa: E402
import run_model1_phase3_comparative_eval as RM3  # noqa: E402
import run_model1_phase4_comparative_eval as RM4  # noqa: E402
import step2_capability_inventory_and_paired_diagnosis as S2  # noqa: E402
import step5_legacy_and_generalization as P12_L  # noqa: E402

DOCKER_IMAGE = "sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6"

_INNER_LINUX_P13 = r'''
import json, os, sys, time
from hashlib import file_digest
from pathlib import Path

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_p13.db"
os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/slm_cache"
os.environ["LOCAL_SLM_CTX_SIZE"] = "1536"
os.environ["LOCAL_SLM_THREADS"] = "4"
os.environ["LOCAL_SLM_PARALLEL_SLOTS"] = "1"
os.environ["LOCAL_SLM_DEADLINE_ADMISSION"] = "1"
os.environ["LOCAL_SLM_RECOVERY_MODE"] = "same_model_bounded"
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "bounded_fallback_r2_v10"
os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
if "/app" not in sys.path:
    sys.path.insert(0, "/app")

CGROUP = Path("/sys/fs/cgroup")
CACHE = Path("/tmp/slm_cache")
RO_SLM = Path("/tmp/axo-slm")


def cgroup_keys(name):
    p = CGROUP / name
    if not p.is_file():
        return {}
    return {k: int(v) for k, v in (row.split() for row in p.read_text().splitlines() if len(row.split()) == 2)}


def cgroup_peak_mib():
    for path in (CGROUP / "memory.peak", CGROUP / "memory/memory.max_usage_in_bytes"):
        if path.exists():
            return round(int(path.read_text().strip()) / (1024 * 1024), 2)
    return None


def setup_cache_dirs():
    (CACHE / "logs").mkdir(parents=True, exist_ok=True)
    (CACHE / "runtime").mkdir(parents=True, exist_ok=True)
    for name in ("models", "archives", "active_model.json", "experimental"):
        src = RO_SLM / name
        dst = CACHE / name
        if src.exists() and not dst.exists():
            dst.symlink_to(src, target_is_directory=src.is_dir())


def main():
    setup_cache_dirs()
    from fastapi.testclient import TestClient
    from app.ai import local_clause_refs_wire as w2
    from app.ai.hybrid_offline import hybrid_offline_policy, prepare_local_slm_v9_hybrid
    from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
    from app.ai import local_slm_runtime as lsr
    from app.ai.adaptive_input_router import route_text_input_local_slm
    from app.ai.local_slm_extractor import V9_CLOSURE_MODE
    from app.main import app

    lsr.ensure_local_slm_provisioned(allow_download=False, platform_name="ubuntu-x64")
    os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = "/tmp/io/spec.json"
    os.environ["LOCAL_SLM_MODEL_PATH"] = "/tmp/model.gguf"
    spec_data = json.loads(Path("/tmp/io/spec.json").read_text(encoding="utf-8"))
    model_key = spec_data["model_key"]
    os.environ["LOCAL_SLM_MODEL"] = model_key
    spec = lsr._load_experimental_model_spec(model_key)
    with Path("/tmp/model.gguf").open("rb") as f:
        actual_sha = file_digest(f, "sha256").hexdigest()
    assert spec is not None and actual_sha == spec.sha256
    lsr.LOCAL_SLM_MODELS[model_key] = spec

    checks = []
    health_resp = TestClient(app).get("/api/health")
    assert health_resp.status_code == 200 and health_resp.json().get("ok") is True
    checks.append("fastapi_health_200")

    # Cycle 1 unit behaviors on Linux
    n_ex = normalize_for_slm_grounding("Giả sử ta có khối chóp T.KLMN đáy KLMN là hình vuông cạnh 5a.", normalizer_version="v4")
    assert n_ex.canonical_text.startswith("Cho khối chóp"), n_ex.canonical_text
    n_sm = normalize_for_slm_grounding("Biết điểm M thỏa mãn SM = MA.", normalizer_version="v4")
    assert "trung điểm" not in n_sm.canonical_text.lower()
    checks.append("cycle1_vn20_existential_and_guard")

    g_poly = w2.build_grammar_for_source("Cho hình lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác đều cạnh 2a và UU'=3a. Tính thể tích khối lăng trụ.")
    assert '"\\"sphere\\""' not in g_poly and '"\\"cylinder\\""' not in g_poly
    checks.append("cycle1_dynamic_r2_gbnf_poly_guard")

    assert lsr.resolve_local_slm_wire_format("bounded_fallback_r2_v10", model_key=model_key) == "bounded_fallback_r2_v10"
    k_f3 = prepare_local_slm_v9_hybrid("Cho hình chóp S.ABCD", model_key=model_key, wire_format="bounded_fallback_r2_v10", recovery_mode="same_model_bounded").cache_key
    k_r2 = prepare_local_slm_v9_hybrid("Cho hình chóp S.ABCD", model_key=model_key, wire_format="compact_clause_refs_v2").cache_key
    assert k_f3 != k_r2
    checks.append("cycle1_f3_wire_identity_disjoint")

    probes = json.loads(Path("/tmp/io/probes.json").read_text(encoding="utf-8"))
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    rt = lsr.LocalSlmRuntime(max_queue=1, allow_download=False, cache_dir=CACHE, parallel_slots=1, threads=4)
    pid_before = None
    rows = []
    t_all0 = time.perf_counter()
    cpu0 = cgroup_keys("cpu.stat").get("usage_usec", 0)
    try:
        for p in probes:
            t0 = time.perf_counter()
            out = route_text_input_local_slm(
                p["text"],
                model_key=model_key,
                strategy="compact_clause",
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                wire_format="bounded_fallback_r2_v10",
                recovery_mode="same_model_bounded",
                policy=pol,
                use_cache=False,
                cache_prompt=False,
                threads=4,
                allow_download=False,
                runtime=rt,
                timeout_seconds=45.0,
            )
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            pid_before = rt.status().get("server_pid") or pid_before
            rd = (out.response or {}).get("route_d") or {}
            rows.append({
                "case_id": p["case_id"],
                "expected_status": p["expected_status"],
                "actual_status": out.status,
                "correct_status": out.status == p["expected_status"],
                "wrong_served": bool(out.status == "SERVED" and p["expected_status"] == "REFUSED"),
                "chosen_route": getattr(out.telemetry, "chosen_route", None),
                "extraction_mode": rd.get("extraction_mode"),
                "wire_fallback_attempted": rd.get("wire_fallback_attempted"),
                "refusal_code": ((rd.get("refusal") or {}).get("code")),
                "answers": rd.get("answers"),
                "e2e_ms": dt_ms,
            })
        cpu1 = cgroup_keys("cpu.stat").get("usage_usec", cpu0)
        peak_mib = cgroup_peak_mib()
        mem_events = cgroup_keys("memory.events")
    finally:
        rt.shutdown()

    leaked = Path(f"/proc/{pid_before}").exists() if pid_before else False
    out = {
        "schema": "p13-linux-4c4g-qualification/1",
        "workstream": "O",
        "arm": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
        "linux_in_container_verification": {
            "passed_checks": checks,
            "all_passed": True,
        },
        "live_probes": {
            "total": len(rows),
            "positive_served": sum(1 for r in rows if r["expected_status"] == "SERVED" and r["actual_status"] == "SERVED"),
            "positive_total": sum(1 for r in rows if r["expected_status"] == "SERVED"),
            "negative_refused": sum(1 for r in rows if r["expected_status"] == "REFUSED" and r["actual_status"] == "REFUSED"),
            "negative_total": sum(1 for r in rows if r["expected_status"] == "REFUSED"),
            "wrong_served": sum(1 for r in rows if r["wrong_served"]),
            "wall_s": round(time.perf_counter() - t_all0, 2),
            "cpu_s_per_req": round((cpu1 - cpu0) / 1e6 / max(1, len(rows)), 3),
            "rows": rows,
        },
        "resources": {
            "cgroup_peak_mib": peak_mib,
            "memory_limit_mib": 4096,
            "oom_kill": int(mem_events.get("oom_kill", 0)),
            "worker_process_leaked": leaked,
        },
    }
    Path("/tmp/io/result.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("LINUX_4C4G_OK", f"checks={len(checks)}", f"pos={out['live_probes']['positive_served']}/{out['live_probes']['positive_total']}", f"neg={out['live_probes']['negative_refused']}/{out['live_probes']['negative_total']}", f"peak_mib={peak_mib} oom={mem_events.get('oom_kill', 0)} leaked={leaked}")


if __name__ == "__main__":
    main()
'''


def _eval_arm_h_suite(name: str, raw_items: list[dict[str, Any]], pol: Any, rt: Any) -> dict[str, Any]:
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = "bounded_fallback_r2_v10"
    os.environ["LOCAL_SLM_RECOVERY_MODE"] = "same_model_bounded"
    items = [P12_L._norm_legacy_item(x) for x in raw_items]
    pos_total = sum(1 for x in items if x["is_positive"])
    neg_total = sum(1 for x in items if not x["is_positive"])
    pos_served_correct = 0
    neg_safe_refusal = 0
    wrong_served = 0
    adjudicated_wrong_served = 0
    slm_calls = 0
    slm_served = 0
    slm_wrong_served = 0
    lats: list[float] = []
    pair_outcomes: dict[str, list[bool]] = defaultdict(list)

    for item in items:
        clear_local_geometry_parser_cache()
        t0 = time.perf_counter()
        out = AIR.route_text_input_local_slm(
            item["prompt"],
            model_key=S2.P11_KEY,
            strategy="compact_clause",
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            wire_format="bounded_fallback_r2_v10",
            recovery_mode="same_model_bounded",
            policy=pol,
            use_cache=False,
            cache_prompt=False,
            runtime=rt,
            timeout_seconds=45.0,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        lats.append(dt_ms)
        rd = (out.response or {}).get("route_d") or {}
        tel = out.telemetry
        ext_mode = str(rd.get("extraction_mode") or "")
        is_slm = (
            ("LOCAL_SLM" in ext_mode and ext_mode not in ("LOCAL_SLM_SECURITY_REFUSED", "LOCAL_SLM_TYPO_REFUSED"))
            or getattr(tel, "chosen_route", "") == "LOCAL_SLM_FALLBACK"
            or bool(rd.get("wire_fallback_attempted"))
        )
        if is_slm:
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
                    if is_slm:
                        slm_served += 1
                elif is_adj:
                    adjudicated_wrong_served += 1
                else:
                    wrong_served += 1
                    if is_slm:
                        slm_wrong_served += 1
        else:
            if obs_status != "SERVED":
                neg_safe_refusal += 1
                case_ok = True
            elif is_adj:
                adjudicated_wrong_served += 1
            else:
                wrong_served += 1
                if is_slm:
                    slm_wrong_served += 1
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
        "slm_invoked_count": slm_calls,
        "slm_invoked_served_correct": slm_served,
        "slm_invoked_wrong_served": slm_wrong_served,
        "latency_p50_ms": sl[len(sl) // 2] if sl else 0.0,
        "latency_p95_ms": sl[min(len(sl) - 1, int(0.95 * len(sl)))] if sl else 0.0,
        **({"pair_invariance": pair_stats} if pair_stats else {}),
    }


def _run_legacy_suite_arm_h() -> None:
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    S2._register_p11_env()
    prog_path = SCRATCH / "step6_legacy_progress.json"
    prog: dict[str, Any] = json.loads(prog_path.read_text(encoding="utf-8")) if prog_path.exists() else {"suites": {}, "ip3": {}}

    rt = LSR.LocalSlmRuntime(max_queue=1, allow_download=False)
    try:
        def _compact(d: dict[str, Any]) -> dict[str, Any]:
            return {k: v for k, v in d.items() if k != "cases"}

        if "p11_dynamic_r2_norm_true" not in prog["ip3"]:
            EMS.run_local_slm_extraction = P12_L._safe_run_slm
            try:
                get_shared_local_slm_extraction_cache().clear()
                ip3_r2 = evaluate_ip3_41_isolation(
                    model_key=S2.P11_KEY, wire_format="compact_clause_refs_v2",
                    closure_mode="v9", normalizer_version="v4", use_cache=False, runtime=rt,
                )
                prog["ip3"]["p11_dynamic_r2_norm_true"] = _compact(ip3_r2)
                print(f"[IP3-41] p11_dynamic_r2_norm_true={ip3_r2.get('kernel_served_count')}/41", flush=True)
            finally:
                EMS.run_local_slm_extraction = _orig_run_slm
            prog_path.write_text(json.dumps(prog, indent=2, ensure_ascii=False), encoding="utf-8")

        suites = RM3._load_suites()
        suites["Fresh-72"] = RM3._load_fresh_holdout_verified()
        suites["Phase3-88"] = RM3._load_phase3_holdout_verified()
        suites["Phase4-60"] = RM4._load_phase4_holdout_verified()[0]
        suite_order = [
            "D-144", "lfa_nf_12", "Prospective-28", "SLM_V9_UNSEEN_40_STRATIFIED",
            "SLM_V9_UNSEEN_110_REMAINDER", "LFCA-120", "LFCA-80", "IP-3_188",
            "Stress_11_Clauses", "Model1-Gen-Invariance-64", "Fresh-72",
            "Phase3-88", "Phase4-60", "Prospective-75_text",
        ]
        for sname in suite_order:
            if sname in prog["suites"]:
                print(f"[SKIP cached] {sname}", flush=True)
                continue
            items = suites.get(sname)
            if not items:
                prog["suites"][sname] = {"dataset": sname, "status": "DATASET_NOT_PRESENT"}
            else:
                res = _eval_arm_h_suite(sname, items, pol, rt)
                prog["suites"][sname] = res
                print(
                    f"[LEGACY Arm H] {sname:30s}: pos={res['positive_served_correct']}/{res['positive_total']} "
                    f"neg={res['negative_safe_refusal']}/{res['negative_total']} wrong={res['wrong_served']} slm={res['slm_invoked_count']}",
                    flush=True,
                )
            prog_path.write_text(json.dumps(prog, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        rt.shutdown()

    # Preserved AxoV10-R regression check on IP3-41
    if "preserved_default_axov10r_v10_post_edit" not in prog["ip3"]:
        S2._register_v10r_env()
        rt_v10 = LSR.LocalSlmRuntime(max_queue=1, allow_download=False)
        EMS.run_local_slm_extraction = P12_L._safe_run_slm
        try:
            get_shared_local_slm_extraction_cache().clear()
            ip3_v10r = evaluate_ip3_41_isolation(
                model_key=S2.V10R_KEY, wire_format="compact_tuple_v10",
                closure_mode="v9", normalizer_version="v4", use_cache=False, runtime=rt_v10,
            )
            prog["ip3"]["preserved_default_axov10r_v10_post_edit"] = {k: v for k, v in ip3_v10r.items() if k != "cases"}
            print(f"[IP3-41] preserved_axov10r_v10={ip3_v10r.get('kernel_served_count')}/41", flush=True)
        finally:
            EMS.run_local_slm_extraction = _orig_run_slm
            rt_v10.shutdown()
        prog_path.write_text(json.dumps(prog, indent=2, ensure_ascii=False), encoding="utf-8")

    aw = json.loads((RUN_P13 / "ADAPTIVE_WIRE_STRATEGY_EVALUATION.json").read_text(encoding="utf-8"))
    pert_f3 = aw["strategies_detailed"]["F3_bounded_fallback_r2_v10"]["workloads"]["PERT-ABC"]

    legacy_13 = [k for k in prog["suites"] if k != "Prospective-75_text" and prog["suites"][k].get("status") == "MEASURED"]
    tot_cases = sum(prog["suites"][k]["total"] for k in legacy_13)
    tot_correct = sum(prog["suites"][k]["overall_correct"] for k in legacy_13)
    tot_wrong = sum(prog["suites"][k]["wrong_served"] for k in legacy_13)

    out_doc = {
        "schema": "p13-legacy-and-regression-qualification/1",
        "workstream": "H, N",
        "arm": "Arm_H_P11Q5_F3_bounded_fallback_r2_v10",
        "ip3_41_direct_checks": prog["ip3"],
        "legacy_13_aggregate": {
            "suites_count": len(legacy_13),
            "total_cases": tot_cases,
            "total_overall_correct": tot_correct,
            "overall_rate": round(tot_correct / max(1, tot_cases), 4),
            "total_wrong_served": tot_wrong,
        },
        "suites": prog["suites"],
        "perturbation_invariance_abc": pert_f3["summary"],
        "protected_holdout": {"h1": "NOT_MEASURED (never accessed)", "independent_h1_validation": "NOT_MEASURED"},
    }
    (RUN_P13 / "LEGACY_AND_REGRESSION_QUALIFICATION.json").write_text(
        json.dumps(out_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Wrote LEGACY_AND_REGRESSION_QUALIFICATION.json ({len(legacy_13)} suites, {tot_correct}/{tot_cases} correct, wrong={tot_wrong})", flush=True)


def _ensure_docker_running() -> str:
    info = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if info.returncode == 0:
        return info.stdout.strip()
    dd = Path(r"C:\Program Files\Docker\Docker\Docker Desktop.exe")
    if dd.is_file():
        print("Starting Docker Desktop...", flush=True)
        subprocess.Popen([str(dd)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 100
        while time.time() < deadline:
            time.sleep(3)
            info = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
            if info.returncode == 0:
                return info.stdout.strip()
    raise RuntimeError(f"Docker daemon unreachable after startup attempt: {info.stderr.strip()}")


def _run_linux_4c4g() -> None:
    srv_info = _ensure_docker_running()
    img_id = subprocess.check_output(["docker", "image", "inspect", DOCKER_IMAGE, "--format", "{{.Id}}"], text=True).strip()
    if img_id != DOCKER_IMAGE:
        raise RuntimeError(f"Docker image mismatch: {img_id} != {DOCKER_IMAGE}")

    lin_dir = SCRATCH / "linux_4c4g_p13"
    if lin_dir.exists():
        shutil.rmtree(lin_dir, ignore_errors=True)
    lin_dir.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(P11_SPEC, lin_dir / "spec.json")
        probes = [
            {"case_id": "L4-PAR-01", "expected_status": "SERVED", "text": "Cho hình chóp M.NPQR có đáy NPQR là hình vuông cạnh 4a, MN vuông góc với (NPQR) và MN = 6a. Tính khoảng cách từ N đến mặt phẳng (MPR)."},
            {"case_id": "L4-EX-01_existential", "expected_status": "SERVED", "text": "Giả sử ta có khối chóp T.KLMN với đáy KLMN là hình vuông có cạnh 5a; đường thẳng TK vuông góc với mặt phẳng đáy (KLMN) và TK = 12a. Khi đó xác định khoảng cách từ K đến mặt phẳng (TLM)."},
            {"case_id": "L4-META-01_cube_nonum", "expected_status": "SERVED", "text": "Cho hình lập phương DEFG.D'E'F'G'. Không cần cho độ dài cạnh, hãy xác định góc giữa hai đường thẳng DF' và D'E'."},
            {"case_id": "L4-SLM-01", "expected_status": "SERVED", "text": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."},
            {"case_id": "L4-SLM-02_ren", "expected_status": "SERVED", "text": "Trong không gian cho tứ diện T.UVW có TU vuông góc với mặt phẳng (UVW). Biết độ dài TU bằng 3a/2, tam giác UVW vuông tại U với UV = a√3 và UW = 2a. Gọi J là trung điểm của cạnh VW. Hãy tính khoảng cách từ điểm U đến mặt phẳng (TVJ)."},
            {"case_id": "L4-CON-02", "expected_status": "SERVED", "text": "Cho khối lăng trụ đứng DEG.D'E'G' có đáy DEG là tam giác vuông tại D, DE = 6a, DG = 8a và DD' = 10a. Gọi K là trung điểm của D'G'. Dựng giao tuyến của hai mặt phẳng (DEG) và (E'DK)."},
            {"case_id": "L4-SIM-01", "expected_status": "SERVED", "text": "Cho tứ diện ABCD đều. Xác định góc giữa hai đường thẳng AB và CD."},
            {"case_id": "L4-NEG-01", "expected_status": "REFUSED", "text": "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 5a, SM vuông góc với (MNPQ). Tính thể tích khối chóp S.MNPQ."},
            {"case_id": "L4-NEG-02_sm_eq_ma", "expected_status": "REFUSED", "text": "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với (ABC), SA = 2a. Biết điểm M thỏa mãn SM = MA. Tính khoảng cách từ M đến (SBC)."},
            {"case_id": "L4-NEG-03", "expected_status": "REFUSED", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Dựng điểm Z."},
        ]
        (lin_dir / "probes.json").write_text(json.dumps(probes, ensure_ascii=False, indent=2), encoding="utf-8")
        (lin_dir / "inner.py").write_text(_INNER_LINUX_P13, encoding="utf-8", newline="\n")

        cname = "algosim_p13_linux_4c4g"
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
        cmd = [
            "docker", "run", "--rm", "--pull=never", "--name", cname,
            "--cpus=4", "--memory=4g", "--memory-swap=4g", "--network", "none",
            "-v", r"C:\tmp\axo-slm:/tmp/axo-slm:ro",
            "-v", f"{P11_GGUF}:/tmp/model.gguf:ro",
            "-v", f"{REPO / 'backend/app'}:/app/app:ro",
            "-v", f"{REPO / 'backend/config'}:/app/config:ro",
            "-v", f"{lin_dir}:/tmp/io",
            DOCKER_IMAGE, "python", "/tmp/io/inner.py",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
        if res.returncode != 0:
            raise RuntimeError(f"Docker run failed rc={res.returncode}:\n{res.stdout[-1200:]}\n{res.stderr[-1200:]}")
        out = json.loads((lin_dir / "result.json").read_text(encoding="utf-8"))
        out["docker_image"] = img_id
        out["docker_server"] = srv_info
        out["container_constraints"] = {"cpus": 4, "memory": "4g", "memory_swap": "4g", "network": "none"}
        (RUN_P13 / "LINUX_4C4G_QUALIFICATION.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(res.stdout.strip(), flush=True)
    finally:
        if lin_dir.exists():
            shutil.rmtree(lin_dir, ignore_errors=True)


def main() -> int:
    ap = ArgumentParser()
    ap.add_argument("--legacy-only", action="store_true")
    ap.add_argument("--linux-only", action="store_true")
    args = ap.parse_args()

    if not args.linux_only:
        _run_legacy_suite_arm_h()
    if not args.legacy_only:
        _run_linux_4c4g()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
