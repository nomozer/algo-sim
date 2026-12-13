# -*- coding: utf-8 -*-
"""Workstream J — Clean Non-Destructive Docker Linux (4c/4G --network none) Qualification."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from typing import Any

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
OUT_JSON = RUN_DIR / "workstream_j_docker_linux_qualification.json"
SLM_CACHE_DIR = Path(os.environ.get("LOCAL_SLM_CACHE_DIR") or "/tmp/axo-slm")
P11_SPEC = SLM_CACHE_DIR / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/model_spec.json"
P11_GGUF = SLM_CACHE_DIR / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf"
LINUX_LLAMA_ARCHIVE = SLM_CACHE_DIR / "archives/llama-b12470-bin-ubuntu-x64.tar.gz"
DOCKER_EXE = Path(r"C:\Program Files\Docker\Docker\Docker Desktop.exe")
DOCKER_IMAGE = "sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

_INNER_LINUX_SCRIPT = r'''# -*- coding: utf-8 -*-
from __future__ import annotations

from hashlib import file_digest
import json
import os
from pathlib import Path
import secrets
import sys
import time

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_CONSTRUCTION_EXECUTION_MODE"] = "inline"
os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_final_qual.db"
os.environ["ALGOSIM_CACHE_DB"] = "/tmp/linux_final_qual_cache.db"
os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/slm_cache"
os.environ["LOCAL_SLM_CTX_SIZE"] = "1536"
os.environ["LOCAL_SLM_THREADS"] = "4"
os.environ["LOCAL_SLM_PARALLEL_SLOTS"] = "1"
os.environ["LOCAL_SLM_DEADLINE_ADMISSION"] = "1"
os.environ["LOCAL_SLM_RECOVERY_MODE"] = "same_model_bounded"
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "capability_dual_v10_r2"
os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p4"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
if "/app" not in sys.path:
    sys.path.insert(0, "/app")

CGROUP = Path("/sys/fs/cgroup")
CACHE = Path("/tmp/slm_cache")
RO_SLM = Path("/tmp/axo-slm")
PROHIBITED_KEYS = frozenset({
    "answer", "answer_exact", "answers", "exact_answer", "final_answer",
    "final_answers", "goal_answers", "unique_answer", "solution_steps", "worked_solution",
})


def _cgroup_keys(name: str) -> dict[str, int]:
    p = CGROUP / name
    if not p.is_file():
        return {}
    out: dict[str, int] = {}
    for row in p.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = row.split()
        if len(parts) == 2 and parts[1].isdigit():
            out[parts[0]] = int(parts[1])
    return out


def _cgroup_peak_mib() -> float | None:
    for path in (CGROUP / "memory.peak", CGROUP / "memory/memory.max_usage_in_bytes"):
        if path.exists():
            raw = path.read_text(encoding="utf-8", errors="replace").strip()
            if raw.isdigit():
                return round(int(raw) / (1024 * 1024), 2)
    return None


def _setup_cache_dirs() -> None:
    (CACHE / "logs").mkdir(parents=True, exist_ok=True)
    (CACHE / "runtime").mkdir(parents=True, exist_ok=True)
    for name in ("models", "archives", "active_model.json", "experimental"):
        src = RO_SLM / name
        dst = CACHE / name
        if src.exists() and not dst.exists():
            dst.symlink_to(src, target_is_directory=src.is_dir())


def _scan_prohibited(node, path="root", found=None):
    res = found if found is not None else []
    if isinstance(node, list):
        for i, v in enumerate(node):
            _scan_prohibited(v, f"{path}[{i}]", res)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k in PROHIBITED_KEYS and v not in (None, [], {}):
                res.append(f"{path}.{k}")
            else:
                _scan_prohibited(v, f"{path}.{k}", res)
    return res


def main() -> None:
    _setup_cache_dirs()
    from fastapi.testclient import TestClient
    from app.main import app, init_db, SessionLocal
    from app.accounts import router as accounts_router, service as acc_service
    from app.accounts.policy import Role
    from app.ai import local_slm_runtime as lsr
    from app.ai.adaptive_input_router import route_text_input_local_slm
    from app.ai.hybrid_offline import hybrid_offline_policy
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache, parse_geometry_problem_locally
    from app.ai.local_slm_extractor import V9_CLOSURE_MODE
    from app.simulation.construction import integration as IN
    from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
    from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d
    from app.simulation.construction.verifier import verify_full_proof_and_scene

    lsr.ensure_local_slm_provisioned(allow_download=False, platform_name="ubuntu-x64")
    os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = "/tmp/io/spec.json"
    os.environ["LOCAL_SLM_MODEL_PATH"] = "/tmp/model.gguf"
    spec_data = json.loads(Path("/tmp/io/spec.json").read_text(encoding="utf-8"))
    model_key = spec_data["model_key"]
    os.environ["LOCAL_SLM_MODEL"] = model_key
    spec = lsr._load_experimental_model_spec(model_key)
    with Path("/tmp/model.gguf").open("rb") as f:
        actual_sha = file_digest(f, "sha256").hexdigest()
    assert spec is not None and actual_sha == spec.sha256, (spec is not None, actual_sha)
    lsr.LOCAL_SLM_MODELS[model_key] = spec

    passed_checks: list[str] = []

    # 1. FastAPI health check
    init_db()
    client = TestClient(app)
    health_resp = client.get("/api/health")
    assert health_resp.status_code == 200 and health_resp.json().get("ok") is True, health_resp.text
    passed_checks.append("fastapi_health_200")

    # 2. Student zero-leakage projection on Linux
    with SessionLocal() as db:
        stu = acc_service.create_user(
            db,
            email=f"wsj-stu-{secrets.token_hex(4)}@algosim.test",
            display_name="WSJ Student",
            password="P!" + secrets.token_hex(8),
            role=Role.STUDENT,
        )
        db.flush()
        meta = accounts_router._ensure_user_meta_row(db, stu.id)
        meta.custom_daily_limit = 500
        tok = acc_service.new_session(db, user_id=stu.id).token
        db.commit()
    client.cookies.set(acc_service.SESSION_COOKIE, tok)
    prompt_num = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
    )
    an_resp = client.post("/api/analyze", json={"input": {"type": "text", "content": prompt_num}})
    assert an_resp.status_code == 200, an_resp.text
    an_body = an_resp.json()
    assert an_body.get("audience") == "student", an_body.get("audience")
    assert (an_body.get("route_d") or {}).get("answers") is None, (an_body.get("route_d") or {}).get("answers")
    proh = _scan_prohibited(an_body)
    body_txt = json.dumps(an_body, ensure_ascii=False)
    assert not proh, f"Prohibited keys in Linux student projection: {proh}"
    assert "2a√5/5" not in body_txt and "2√5/5" not in body_txt, "Oracle leaked in Linux student projection"
    passed_checks.append("student_zero_leak_projection_linux")

    # 3. Goal-driven witness-only check on Linux (compute_scalar_answer=False)
    clear_local_geometry_parser_cache()
    lp = parse_geometry_problem_locally(prompt_num)
    assert lp.status == "LOCAL_PARSE_COMPLETE" and lp.payload is not None, (lp.status, lp.reason_code)
    br = IN.bridge_verified_facts_to_construction_input(
        case_id="wsj_witness_only",
        problem_text=prompt_num,
        raw_facts_payload=lp.payload,
        allow_illustrative_construction=False,
    )
    assert br.accepted and br.frame is not None and br.goal_specs
    res_off = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=3),
        compute_scalar_answer=False,
    )
    assert res_off.status == "GOAL_VERIFIED" and res_off.best_plan is not None, (res_off.status, res_off.failure_code)
    assert all(
        (p.answer == "" or all(v.get("mode") == "witness_only" for v in (p.answers_exact or {}).values()))
        for p in res_off.plans
    ), "Non-witness answer found under compute_scalar_answer=False"
    sc_off = compile_proof_graph_to_scene3d(br.frame, res_off.best_plan.proof_graph, res_off.best_plan.presentation_graph)
    rep_off = verify_full_proof_and_scene(res_off.best_plan.proof_graph, br.frame.chart_metric, scene3d=sc_off, strict_node_replay=True)
    assert rep_off.passed, rep_off
    passed_checks.append("witness_only_goal_verification_linux")

    # 4. 10 live probes covering F1-F5/F9, P13A-PAR-08 (SLM), P12L-NEG-01 & P12L-NEG-02
    probes = json.loads(Path("/tmp/io/probes.json").read_text(encoding="utf-8"))
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    rt = lsr.LocalSlmRuntime(max_queue=1, allow_download=False, cache_dir=CACHE, parallel_slots=1, threads=4)
    llama_pid = None
    rows = []
    t_all0 = time.perf_counter()
    cpu0 = _cgroup_keys("cpu.stat").get("usage_usec", 0)
    try:
        for p in probes:
            clear_local_geometry_parser_cache()
            t0 = time.perf_counter()
            out = route_text_input_local_slm(
                p["text"],
                model_key=model_key,
                strategy="compact_clause",
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                use_verified_normalizer=True,
                wire_format="capability_dual_v10_r2",
                recovery_mode="same_model_bounded",
                policy=pol,
                use_cache=False,
                cache_prompt=True,
                threads=4,
                allow_download=False,
                runtime=rt,
                timeout_seconds=45.0,
            )
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            llama_pid = rt.status().get("server_pid") or llama_pid
            rd = (out.response or {}).get("route_d") or {}
            rows.append({
                "case_id": p["case_id"],
                "expected_status": p["expected_status"],
                "actual_status": str(out.status),
                "correct_status": str(out.status) == p["expected_status"],
                "wrong_served": bool(str(out.status) == "SERVED" and p["expected_status"] == "REFUSED"),
                "chosen_route": getattr(out.telemetry, "chosen_route", None),
                "extraction_mode": rd.get("extraction_mode"),
                "slm_inference_calls": int(rd.get("slm_inference_calls") or 0),
                "wire_fallback_attempted": rd.get("wire_fallback_attempted"),
                "refusal_code": ((rd.get("refusal") or {}).get("code")),
                "scene_configuration": ((rd.get("scene_configuration") or {}).get("kind")),
                "e2e_ms": dt_ms,
            })
        cpu1 = _cgroup_keys("cpu.stat").get("usage_usec", cpu0)
        peak_mib = _cgroup_peak_mib()
        mem_events = _cgroup_keys("memory.events")
        oom_count = int(mem_events.get("oom_kill", 0))
    finally:
        rt.shutdown()

    leaked = Path(f"/proc/{llama_pid}").exists() if llama_pid else False
    slm_ok = any(r["case_id"] == "P13A-PAR-08" and r["extraction_mode"] == "LOCAL_SLM_GROUNDED" and r["correct_status"] for r in rows)
    if slm_ok:
        passed_checks.append("p13a_par_08_slm_grounded_linux")
    result = {
        "linux_in_container_verification": {
            "passed_checks": passed_checks,
            "all_checks_passed": len(passed_checks) == 4 and slm_ok,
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
            "cgroup_memory_peak_mib": peak_mib,
            "memory_limit_mib": 4096,
            "oom_count": oom_count,
            "memory_events": mem_events,
            "worker_process_leaked": leaked,
        },
    }
    Path("/tmp/io/result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"LINUX_4C4G_OK checks={len(passed_checks)} pos={result['live_probes']['positive_served']}/{result['live_probes']['positive_total']} "
        f"neg={result['live_probes']['negative_refused']}/{result['live_probes']['negative_total']} wrong={result['live_probes']['wrong_served']} "
        f"peak_mib={peak_mib} oom={oom_count} leaked={leaked}",
        flush=True,
    )


if __name__ == "__main__":
    main()
'''


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sanitize(text: str) -> str:
    out = text or ""
    for tok in FORBIDDEN_PATH_TOKENS:
        out = out.replace(tok, "<REDACTED>")
    return out[:800]


def _run_cmd(args: list[str], *, timeout: int) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args=args, returncode=124, stdout="", stderr=f"{args[0]} timed out after {timeout}s")


def main() -> int:
    # 1. Non-destructive Docker daemon check + optional 120s startup poll
    d0 = _run_cmd(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], timeout=15)
    launch_attempted = False
    launch_error = ""
    if d0.returncode != 0 and DOCKER_EXE.is_file():
        launch_attempted = True
        try:
            subprocess.Popen([str(DOCKER_EXE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as exc:
            launch_error = str(exc)
        deadline = time.perf_counter() + 120.0
        while time.perf_counter() < deadline:
            d_poll = _run_cmd(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], timeout=20)
            if d_poll.returncode == 0:
                d0 = d_poll
                break
            d0 = d_poll
            time.sleep(5.0)

    docker_up = (d0.returncode == 0)
    archive_ok = LINUX_LLAMA_ARCHIVE.is_file()
    archive_sha = _sha256_file(LINUX_LLAMA_ARCHIVE) if archive_ok else None

    result: dict[str, Any] = {
        "schema_version": "workstream-j-docker-linux/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "docker_desktop_launch_attempted": launch_attempted,
        "docker_daemon_reachable": docker_up,
        "status": "BLOCKED_HOST_DOCKER_DAEMON",
        "exit_path": "EXIT_B_HONEST_HOST_DOCKER_BLOCKED",
        "constraint_target": {"cpus": 4, "memory": "4g", "memory_swap": "4g", "network": "none"},
        "observed_docker_info_exit_code": int(d0.returncode),
        "observed_docker_server": _sanitize(d0.stdout.strip()) if docker_up else "",
        "observed_error": "" if docker_up else _sanitize(launch_error or d0.stderr or d0.stdout),
        "offline_linux_llama_archive_present": archive_ok,
        "offline_linux_llama_archive_sha256": archive_sha,
        "docker_image_target": DOCKER_IMAGE,
        "docker_image_present": False,
        "cgroup_memory_peak_mib": None,
        "oom_count": None,
        "worker_process_leaked": None,
        "non_equivalency_notice": "Docker Linux daemon unavailable without destructive host/WSL reset; Exit B applied honestly. Windows host RSS is never equated with Linux cgroup memory.peak.",
    }

    if docker_up:
        inspect = _run_cmd(["docker", "image", "inspect", DOCKER_IMAGE, "--format", "{{.Id}}"], timeout=30)
        img_id = inspect.stdout.strip()
        image_ok = (inspect.returncode == 0 and img_id == DOCKER_IMAGE)
        result["docker_image_present"] = image_ok
        if not image_ok or not archive_ok or not P11_SPEC.is_file() or not P11_GGUF.is_file():
            result["status"] = "BLOCKED_OFFLINE_DOCKER_ASSETS"
            result["exit_path"] = "EXIT_B_HONEST_OFFLINE_ASSET_MISSING"
            result["observed_error"] = _sanitize(inspect.stderr or f"image_ok={image_ok} archive_ok={archive_ok} spec={P11_SPEC.is_file()} gguf={P11_GGUF.is_file()}")
            result["non_equivalency_notice"] = "Required offline Docker image or local SLM Linux assets missing; Exit B applied honestly."
        else:
            lin_dir = Path(tempfile.gettempdir()) / "axo_ws_j_linux"
            if lin_dir.exists():
                shutil.rmtree(lin_dir, ignore_errors=True)
            lin_dir.mkdir(parents=True, exist_ok=True)
            cname = "algosim_final_qual_linux_4c4g"
            try:
                shutil.copy2(P11_SPEC, lin_dir / "spec.json")
                probes = [
                    {"case_id": "L4-F1-MIDPOINT", "expected_status": "SERVED", "text": "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi M là trung điểm của SC. Dựng điểm M."},
                    {"case_id": "L4-F2-OBLIQUE-PRISM", "expected_status": "SERVED", "text": "Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. Hình chiếu vuông góc của đỉnh A' xuống mặt phẳng (ABC) trùng với trung điểm H của cạnh AB, biết A'H = 6a. Tính thể tích khối lăng trụ ABC.A'B'C'."},
                    {"case_id": "L4-F3-PRIMED-SECTION", "expected_status": "SERVED", "text": "Cho khối lập phương PQRS.P'Q'R'S' cạnh 4a. Gọi I là trung điểm cạnh PQ. Tính diện tích thiết diện của khối lập phương cắt bởi mặt phẳng qua P', Q', I."},
                    {"case_id": "L4-F4-SIMFIRST-CUBOID", "expected_status": "SERVED", "text": "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP)."},
                    {"case_id": "L4-F5-CURVED-SPHERE", "expected_status": "SERVED", "text": "Cho mặt cầu có bán kính R = 3a. Tính diện tích mặt cầu."},
                    {"case_id": "L4-F7-DIHEDRAL", "expected_status": "SERVED", "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Tính góc giữa hai mặt phẳng (SBC) và (ABCD)."},
                    {"case_id": "L4-F9-SIMILARITY-CUBE", "expected_status": "SERVED", "text": "Vẽ hình lập phương ABCD.A'B'C'D'."},
                    {"case_id": "P13A-PAR-08", "expected_status": "SERVED", "text": "Cho hình chóp M.ABC có đáy ABC là tam giác đều cạnh 6a, MA vuông góc với (ABC) và MA = 3a. Tính góc giữa đường thẳng MH với mặt phẳng (ABC), biết H là trung điểm cạnh BC."},
                    {"case_id": "P12L-NEG-01", "expected_status": "REFUSED", "text": "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 5a, SM vuông góc với (MNPQ). Tính thể tích khối chóp S.MNPQ."},
                    {"case_id": "P12L-NEG-02", "expected_status": "REFUSED", "text": "Cho tứ diện S.EFG có đáy EFG là tam giác vuông tại E, EF = 6a, EG = 8a, FG = 5a, SE vuông góc với (EFG) và SE = 7a. Tính thể tích tứ diện S.EFG."},
                ]
                (lin_dir / "probes.json").write_text(json.dumps(probes, ensure_ascii=False, indent=2), encoding="utf-8")
                (lin_dir / "inner.py").write_text(_INNER_LINUX_SCRIPT, encoding="utf-8", newline="\n")

                _run_cmd(["docker", "rm", "-f", cname], timeout=15)
                cmd = [
                    "docker", "run", "--rm", "--pull=never", "--name", cname,
                    "--cpus=4", "--memory=4g", "--memory-swap=4g", "--network", "none",
                    "-v", f"{SLM_CACHE_DIR}:/tmp/axo-slm:ro",
                    "-v", f"{P11_GGUF}:/tmp/model.gguf:ro",
                    "-v", f"{WT_ROOT / 'backend/app'}:/app/app:ro",
                    "-v", f"{WT_ROOT / 'backend/config'}:/app/config:ro",
                    "-v", f"{lin_dir}:/tmp/io",
                    DOCKER_IMAGE, "python", "/tmp/io/inner.py",
                ]
                run_res = _run_cmd(cmd, timeout=600)
                _run_cmd(["docker", "rm", "-f", cname], timeout=15)

                res_file = lin_dir / "result.json"
                if run_res.returncode != 0 or not res_file.is_file():
                    result["status"] = "FAILED_LINUX_CONTAINER_RUN"
                    result["exit_path"] = "EXIT_B_LINUX_CONTAINER_FAILED"
                    result["observed_error"] = _sanitize((run_res.stderr or "") + "\n" + (run_res.stdout or ""))
                    result["non_equivalency_notice"] = "Docker Linux 4c/4G container execution failed before producing verified cgroup metrics."
                else:
                    inner_out = json.loads(res_file.read_text(encoding="utf-8"))
                    res_blk = inner_out["resources"]
                    lp_blk = inner_out["live_probes"]
                    chk_blk = inner_out["linux_in_container_verification"]
                    peak_mib = res_blk.get("cgroup_memory_peak_mib")
                    oom_cnt = res_blk.get("oom_kill") if "oom_kill" in res_blk else res_blk.get("oom_count")
                    leaked = res_blk.get("worker_process_leaked")
                    all_ok = bool(
                        peak_mib is not None
                        and oom_cnt == 0
                        and leaked is False
                        and lp_blk.get("wrong_served") == 0
                        and lp_blk.get("positive_served") == lp_blk.get("positive_total")
                        and lp_blk.get("negative_refused") == lp_blk.get("negative_total")
                        and chk_blk.get("all_checks_passed") is True
                    )
                    result["status"] = "PASSED" if all_ok else "FAILED_LINUX_CRITERIA"
                    result["exit_path"] = "EXIT_A_LINUX_VERIFIED" if all_ok else "EXIT_B_LINUX_CRITERIA_FAILED"
                    result["cgroup_memory_peak_mib"] = peak_mib
                    result["oom_count"] = oom_cnt
                    result["worker_process_leaked"] = leaked
                    result["linux_in_container_verification"] = chk_blk
                    result["live_probes"] = lp_blk
                    result["resources"] = res_blk
                    result["container_stdout"] = _sanitize(run_res.stdout.strip())
                    result["non_equivalency_notice"] = (
                        "Linux cgroup memory.peak measured directly inside 4c/4G --network none container."
                        if all_ok
                        else "Container completed but failed one or more Linux qualification criteria."
                    )
            finally:
                if lin_dir.exists():
                    shutil.rmtree(lin_dir, ignore_errors=True)

    _assert_zero_paths(result, "workstream_j_docker_linux_qualification.json")
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": result["status"],
                "exit_path": result["exit_path"],
                "docker_image_present": result["docker_image_present"],
                "cgroup_memory_peak_mib": result["cgroup_memory_peak_mib"],
                "oom_count": result["oom_count"],
                "worker_process_leaked": result["worker_process_leaked"],
            },
            indent=2,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
