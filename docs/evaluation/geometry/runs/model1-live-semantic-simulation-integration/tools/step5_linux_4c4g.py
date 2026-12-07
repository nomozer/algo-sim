"""Step 5.3 (Workstream I): Linux 4 vCPU / 4 GiB / --network none Docker Verification of Final Phase 12 Code."""
from __future__ import annotations

from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any

IMAGE = "sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6"
REPO = Path(__file__).resolve().parents[6]
RUN_P12 = Path(__file__).resolve().parents[1]
WORK_DIR = Path(r"C:\tmp\p12-scratch\linux_4c4g")
P11_SPEC = Path(r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\model_spec.json")
P11_GGUF = Path(r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\AxoP11R2Mixed-Q5_K_M.gguf")

_INNER_LINUX_SCRIPT = r'''
import json, math, os, re, shutil, subprocess, sys, time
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
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_p12.db"
os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/slm_cache"
os.environ["LOCAL_SLM_CTX_SIZE"] = "1536"
os.environ["LOCAL_SLM_THREADS"] = "4"
os.environ["LOCAL_SLM_PARALLEL_SLOTS"] = "1"
os.environ["LOCAL_SLM_DEADLINE_ADMISSION"] = "1"
os.environ["LOCAL_SLM_RECOVERY_MODE"] = "off"
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_clause_refs_v2"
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

    # 1. Direct Linux behavioral verification (slim prod Docker image intentionally omits pytest dev package)
    from fastapi.testclient import TestClient
    from app.ai import local_clause_refs_wire as w2
    from app.ai.hybrid_offline import hybrid_offline_policy, local_slm_ready_status, prepare_local_slm_v9_hybrid
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
    from app.main import app

    checks = []
    # Check 1: FastAPI health endpoint inside Linux container
    health_resp = TestClient(app).get("/api/health")
    assert health_resp.status_code == 200 and health_resp.json().get("ok") is True
    checks.append("fastapi_health_200")

    # Check 2: Generalized Step 3.3 parser fixes on Linux
    lp1 = parse_geometry_problem_locally(
        "Xét khối chóp tam giác O.DGH. đường cao OD vuông góc với (DGH), đáy DGH là tam giác vuông tại đỉnh D, OD = 12a, DG = 7a√2, DH = 9a. Xác định góc giữa đường thẳng OH và mặt phẳng (DGH)."
    )
    assert lp1.status == "LOCAL_PARSE_COMPLETE", lp1
    lp2 = parse_geometry_problem_locally(
        "Cho hình lăng trụ đứng EGH.E'G'H' có đáy EGH là tam giác vuông tại E, EG = 8, EH = 9, EE' = 11. Mặt cầu (C) ngoại tiếp lăng trụ EGH.E'G'H'. Tính bán kính mặt cầu (C)."
    )
    assert lp2.status == "LOCAL_PARSE_COMPLETE", lp2
    lp_bare = parse_geometry_problem_locally(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD), SA = 6a. Gọi K1 là trung điểm rồi dựng điểm K1."
    )
    assert lp_bare.reason_code == "AMBIGUOUS_FACT", lp_bare
    checks.append("step3_3_parser_generalizations")

    # Check 3: Normalizer v4 opener + postpositive + negative polarity safety
    n_pos = normalize_for_slm_grounding("Cho trước tứ diện ABCD đều cạnh a.", normalizer_version="v4")
    assert "tứ diện đều ABCD" in n_pos.canonical_text, n_pos.canonical_text
    n_neg = normalize_for_slm_grounding("Cho tứ diện ABCD không đều.", normalizer_version="v4")
    assert "không đều" in n_neg.canonical_text, n_neg.canonical_text
    checks.append("step3_3_normalizer_v4_polarity_safe")

    # Check 4: r2 wire sphere quote recovery on Linux
    wire_txt = (
        "Xét hình lăng trụ đứng MPR.M'P'R' có đáy MPR là tam giác vuông tại M, MP = 6, MR = 7 và MM' = 9. "
        "Gọi (T) là mặt cầu ngoại tiếp lăng trụ MPR.M'P'R'. Xác định bán kính mặt cầu (T)."
    )
    raw_r2 = json.dumps({
        "v": "r2",
        "s": [[0, "prism", "s1", "MPR.M'P'R'"], [0, "sphere", "s2", "(T)", "", "", "", "s1"]],
        "m": [[2, "s2", "radius", "q1", "s2"]],
    }, ensure_ascii=False)
    lowered_r2 = w2.lower(wire_txt, raw_r2)
    sph = [x for x in lowered_r2["solids"] if x["solid_type"] == "sphere"][0]
    assert "mặt cầu" in sph["quote"].lower() and "(T)" in sph["quote"]
    checks.append("step3_3_r2_sphere_quote_recovery")

    # 2. Live P11-Hybrid (AxoP11R2Mixed-Q5_K_M + r2) execution
    from app.ai import local_slm_runtime as lsr
    from app.ai.adaptive_input_router import route_text_input_local_slm
    from app.ai.local_slm_extractor import V9_CLOSURE_MODE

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

    # Verify HTTP hybrid wrapper isolation in Linux too
    k_v9 = prepare_local_slm_v9_hybrid("Cho hình chóp S.ABCD", model_key=model_key, wire_format="v9_dict").cache_key
    k_r2 = prepare_local_slm_v9_hybrid("Cho hình chóp S.ABCD", model_key=model_key, wire_format="compact_clause_refs_v2").cache_key
    assert k_v9 != k_r2

    probes = json.loads(Path("/tmp/io/probes.json").read_text(encoding="utf-8"))
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    rt = lsr.LocalSlmRuntime(cache_dir=CACHE, parallel_slots=1, threads=4)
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
                wire_format="compact_clause_refs_v2",
                recovery_mode="off",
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
        "schema": "p12-linux-4c4g-qualification/1",
        "linux_in_container_verification": {
            "mode": "direct_python_and_fastapi_testclient_on_slim_image",
            "note": "Slim production container image omits pytest package; full 7-suite pytest runs natively in Windows backend/.venv.",
            "passed_checks": checks,
            "all_passed": True,
        },
        "cache_key_v9_r2_disjoint": True,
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


def main() -> int:
    info = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if info.returncode != 0:
        raise RuntimeError(f"Docker daemon unreachable: {info.stderr.strip()}")
    img_id = subprocess.check_output(["docker", "image", "inspect", IMAGE, "--format", "{{.Id}}"], text=True).strip()
    if img_id != IMAGE:
        raise RuntimeError(f"Docker image mismatch: {img_id} != {IMAGE}")

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR, ignore_errors=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(P11_SPEC, WORK_DIR / "spec.json")
        # 12 probes: Phase 12 diagnostic fixes + live SLM served + construction + hard negatives
        probes = [
            {"case_id": "L4-PAR-01", "expected_status": "SERVED", "text": "Cho hình chóp M.NPQR có đáy NPQR là hình vuông cạnh 4a, MN vuông góc với (NPQR) và MN = 6a. Tính khoảng cách từ N đến mặt phẳng (MPR)."},
            {"case_id": "L4-FIX-R01", "expected_status": "SERVED", "text": "Xét khối chóp tam giác O.DGH. độ dài OD = 12a. độ dài DH = 9a. đường cao OD vuông góc với (DGH). đáy DGH là tam giác vuông tại đỉnh D. độ dài DG = 7a√2. Xác định góc giữa đường thẳng OH và mặt phẳng (DGH)."},
            {"case_id": "L4-FIX-R02", "expected_status": "SERVED", "text": "Xét hình lăng trụ đứng EGH.E'G'H' có đáy EGH là tam giác vuông tại E, EG = 8, EH = 9 và EE' = 11. Mặt cầu (C) ngoại tiếp lăng trụ EGH.E'G'H'. Tính bán kính mặt cầu (C)."},
            {"case_id": "L4-FIX-P01", "expected_status": "SERVED", "text": "Cho trước hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với (ABCD) và SA = 4a. Tính thể tích khối chóp S.ABCD."},
            {"case_id": "L4-FIX-M01", "expected_status": "SERVED", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD), SA = 6a. Gọi M là trung điểm của SC. Dựng điểm M."},
            {"case_id": "L4-SLM-01", "expected_status": "SERVED", "text": "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."},
            {"case_id": "L4-SLM-02", "expected_status": "SERVED", "text": "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé."},
            {"case_id": "L4-CON-02", "expected_status": "SERVED", "text": "Cho khối lăng trụ đứng DEG.D'E'G' có đáy DEG là tam giác vuông tại D, DE = 6a, DG = 8a và DD' = 10a. Gọi K là trung điểm của D'G'. Dựng giao tuyến của hai mặt phẳng (DEG) và (E'DK)."},
            {"case_id": "L4-SIM-01", "expected_status": "SERVED", "text": "Cho tứ diện ABCD đều. Xác định góc giữa hai đường thẳng AB và CD."},
            {"case_id": "L4-NEG-01", "expected_status": "REFUSED", "text": "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 5a, SM vuông góc với (MNPQ). Tính thể tích khối chóp S.MNPQ."},
            {"case_id": "L4-NEG-02", "expected_status": "REFUSED", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 5a. Gọi M là trung điểm rồi tính khoảng cách từ M đến (SBC)."},
            {"case_id": "L4-NEG-03", "expected_status": "REFUSED", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Dựng điểm Z."},
        ]
        (WORK_DIR / "probes.json").write_text(json.dumps(probes, ensure_ascii=False, indent=2), encoding="utf-8")
        (WORK_DIR / "inner.py").write_text(_INNER_LINUX_SCRIPT, encoding="utf-8", newline="\n")

        cname = "algosim_p12_linux_4c4g"
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
        cmd = [
            "docker", "run", "--rm", "--pull=never", "--name", cname,
            "--cpus=4", "--memory=4g", "--memory-swap=4g", "--network", "none",
            "-v", r"C:\tmp\axo-slm:/tmp/axo-slm:ro",
            "-v", f"{P11_GGUF}:/tmp/model.gguf:ro",
            "-v", f"{REPO / 'backend/app'}:/app/app:ro",
            "-v", f"{REPO / 'backend/config'}:/app/config:ro",
            "-v", f"{REPO / 'backend/tests'}:/app/tests:ro",
            "-v", f"{WORK_DIR}:/tmp/io",
            IMAGE, "python", "/tmp/io/inner.py",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
        if res.returncode != 0:
            raise RuntimeError(f"Docker verification failed (rc={res.returncode}):\n{res.stdout[-1500:]}\n{res.stderr[-1500:]}")
        out = json.loads((WORK_DIR / "result.json").read_text(encoding="utf-8"))
        out["docker_image"] = img_id
        out["docker_server"] = info.stdout.strip()
        out["container_constraints"] = {"cpus": 4, "memory": "4g", "memory_swap": "4g", "network": "none"}
        (RUN_P12 / "LINUX_4C4G_QUALIFICATION.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(res.stdout.strip())
    finally:
        if WORK_DIR.exists():
            shutil.rmtree(WORK_DIR, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
