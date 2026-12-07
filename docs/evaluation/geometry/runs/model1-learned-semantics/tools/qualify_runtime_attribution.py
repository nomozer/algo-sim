"""Counterbalanced offline HTTP replay of the exact Phase 7 Linux workload."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

import evaluate_model1_phase4_runtime as bench
import run_model1_phase4_comparative_eval as evaluation


IMAGE = "sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6"
SUBJECTS = {
    "P6-C": "cfd1b19bd41dce3f21cef7b534b0f5889118a2c4",
    "P7-S": "7b5e1d3131ebea9d508459bf8a1d7f8f9fb8c53c",
}
ORDER = ("P6-C", "P7-S", "P7-S", "P6-C")
WORKLOAD_SHA = "759a5ff9549589fdebe4a4845776c376caf097563516e49b4553ff0c3ca188a7"
INSTRUMENT = r"""
    from functools import wraps
    from app.ai import function_route, local_geometry_parser
    from app.simulation.construction import integration
    from app.simulation.geometry_functions import engine, registry

    stage = {}
    def timer(owner, attr, name):
        original = getattr(owner, attr, None)
        if original is None:
            return
        @wraps(original)
        def timed(*args, **kwargs):
            mark = time.perf_counter()
            try:
                answer = original(*args, **kwargs)
                if name == "inference":
                    stage["queue"] = stage.get("queue", 0) + answer.queue_wait_ms
                    stage["tokens_in"] = stage.get("tokens_in", 0) + (answer.prompt_tokens or 0)
                    stage["tokens_out"] = stage.get("tokens_out", 0) + (answer.completion_tokens or 0)
                    stage["inference"] = stage.get("inference", 0) + answer.inference_time_ms
                    stage["inference_calls"] = stage.get("inference_calls", 0) + 1
                    stage["model_start"] = stage.get("model_start", 0) + answer.server_load_time_ms
                return answer
            finally:
                if name != "inference":
                    stage[name] = stage.get(name, 0) + (time.perf_counter() - mark) * 1000
                    stage[name + "_calls"] = stage.get(name + "_calls", 0) + 1
        setattr(owner, attr, timed)

    timer(local_geometry_parser, "_parse_geometry_problem_locally_uncached", "parser_uncached")
    timer(local_geometry_parser._AstBuilder, "parse_described_triangle", "composition")
    timer(local_geometry_parser._AstBuilder, "_bind_triangle_operands", "binding")
    timer(LSR.LocalSlmRuntime, "chat_completion_json", "inference")
    timer(registry, "kiem_nguon", "source_gate")
    timer(engine, "kiem_nguon", "source_gate")
    timer(integration, "verified_construction_for_served_result", "dynamic_construction")
    timer(function_route, "build_scene3d", "scene_generation")
    request_stages = {"cold": None, "fast": [], "slm": []}
"""


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def archive(commit, destination):
    destination.mkdir()
    package = destination / "subject.tar"
    subprocess.run(["git", "archive", "--format=tar", "--output", str(package), commit,
                    "backend/app", "backend/config"], check=True)
    sha256 = hashlib.sha256(package.read_bytes()).hexdigest()
    subprocess.run(["tar", "-xf", str(package), "-C", str(destination)], check=True)
    package.unlink()
    return sha256


def instrument(content):
    replacements = {
        "    with TestClient(app) as client:": INSTRUMENT + "\n    with TestClient(app) as client:",
        "        cold_ms = round((time.perf_counter() - t0) * 1000.0, 2)": (
            "        cold_ms = round((time.perf_counter() - t0) * 1000.0, 2)\n"
            '        request_stages["cold"] = dict(stage)\n        stage.clear()'
        ),
        '            client.post("/api/analyze", json={"input": {"type": "text", "content": p}}, headers=hdrs)\n            parser_lats': (
            '            fast_response = client.post("/api/analyze", json={"input": {"type": "text", "content": p}}, headers=hdrs)\n'
            '            request_stages["fast"].append({"http": fast_response.status_code, **stage})\n'
            '            stage.clear()\n            parser_lats'
        ),
        "            per_prompt_served.append(served_here)": (
            '            request_stages["slm"].append({"http": r.status_code, "served": served_here, **stage})\n'
            "            stage.clear()\n            per_prompt_served.append(served_here)"
        ),
        '        "cgroup_memory_peak_mib": cgroup_peak_mib(),': (
            '        "cgroup_memory_peak_mib": cgroup_peak_mib(),\n'
            '        "cgroup_memory_events": dict(line.split() for line in pathlib.Path('
            '"/sys/fs/cgroup/memory.events").read_text().splitlines()),\n'
            '        "request_stages": request_stages,'
        ),
    }
    for original, replacement in replacements.items():
        if content.count(original) != 1:
            raise RuntimeError(f"Historical harness anchor changed: {original!r}")
        content = content.replace(original, replacement)
    return content


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--model-spec", type=Path, required=True)
    args = parser.parse_args()
    if args.scratch.exists():
        parser.error("Choose a fresh scratch destination.")
    args.scratch.mkdir()
    receipt_path = args.scratch / "attribution.json"
    cfg = evaluation._arm_configs_p4()["P4-R"]
    evaluation._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ["LOCAL_SLM_CACHE_DIR"] = str(args.models)
    os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = str(args.model_spec)
    os.environ.pop("LOCAL_SLM_SERVER_BIN", None)
    pinned_model = bench.LSR.resolve_local_slm_model_spec(cfg["model_key"])
    fast, slm, _ = bench._load_phase4_benchmark_prompts()
    workload_sha = hashlib.sha256(json.dumps(fast[:32] + slm[:24], ensure_ascii=False).encode()).hexdigest()
    if workload_sha != WORKLOAD_SHA:
        raise RuntimeError("Phase 7 workload digest mismatch")
    trees = {arm: git("rev-parse", f"{commit}:backend/app/simulation") for arm, commit in SUBJECTS.items()}
    if len(set(trees.values())) != 1:
        raise RuntimeError("Simulation dependency differs between comparator subjects")
    archives = {arm: archive(commit, args.scratch / arm) for arm, commit in SUBJECTS.items()}
    image_id = subprocess.check_output(["docker", "image", "inspect", bench.DEFAULT_DOCKER_IMAGE,
                                        "--format", "{{.Id}}"], text=True).strip()
    if image_id != IMAGE:
        raise RuntimeError("Historical image identity mismatch")
    receipt = {
        "subjects": SUBJECTS,
        "simulation_tree_git_object": trees["P6-C"],
        "source_archives_sha256": archives,
        "image": IMAGE,
        "model_sha256": pinned_model.sha256,
        "resources": {"cpu": 4, "memory_gib": 4, "network": "none", "memory_swap_gib": 4},
        "workload_sha256": workload_sha,
        "order": ORDER,
        "cache_policy": "Phase 7 HTTP defaults, fresh process and SQLite per round, clear SQLite and SLM extraction cache after cold request, explicit repeated cache workload last.",
        "stage_units": "milliseconds, inclusive and may overlap; token and call counts are separately named",
        "rounds": [],
    }
    real_provision = bench.LSR.ensure_local_slm_provisioned
    real_run = subprocess.run
    real_write = Path.write_text

    def offline_provision(*args, **kwargs):
        return real_provision(*args, **{**kwargs, "allow_download": False})

    def docker_run(cmd, *positional, **kwargs):
        if cmd[:3] == ["docker", "rm", "-f"]:
            return subprocess.CompletedProcess(cmd, 0)
        if cmd[:2] == ["docker", "run"]:
            cmd = [*cmd[:2], "--pull=never", "--memory-swap=4g",
                   "-v", f"{args.model_spec}:/model_spec.json:ro", *cmd[2:]]
            image_index = cmd.index(bench.DEFAULT_DOCKER_IMAGE)
            cfg_env = [
                "LOCAL_SLM_B1_CLOSURE=1", "LOCAL_SLM_CTX_SIZE=1536", "LOCAL_SLM_THREADS=4",
                "LOCAL_SLM_PARALLEL_SLOTS=1", "LOCAL_SLM_DEADLINE_ADMISSION=1",
                "LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC=/model_spec.json",
            ]
            cmd[image_index:image_index + 1] = [part for value in cfg_env for part in ("-e", value)] + [IMAGE]
            kwargs["timeout"] = 245
            try:
                return real_run(cmd, *positional, **kwargs)
            except subprocess.TimeoutExpired:
                name = cmd[cmd.index("--name") + 1]
                real_run(["docker", "stop", "--time", "1", name], capture_output=True, timeout=15)
                return subprocess.CompletedProcess(cmd, 124, "", "Preregistered attribution round timeout")
        return real_run(cmd, *positional, **kwargs)

    def instrument_file(path, content, *args, **kwargs):
        return real_write(path, instrument(content) if path.name == "bench.py" else content, *args, **kwargs)

    with (
        patch.object(bench.LSR, "ensure_local_slm_provisioned", offline_provision),
        patch.object(bench.subprocess, "run", docker_run),
        patch.object(bench.P3R, "_axoslm_home", lambda: args.models),
        patch.object(Path, "write_text", instrument_file),
    ):
        for index, arm in enumerate(ORDER, 1):
            label = f"p8-attr-{index}-{arm.lower()}"
            print(label, flush=True)
            with patch.object(bench, "REPO_ROOT", args.scratch / arm):
                row = bench._benchmark_linux_4c4g([label], {label: cfg}, fast, slm)["arms"][label]
            row.pop("oom_kill_count", None)
            if row["status"] != "OK":
                receipt["rounds"].append({"arm": arm, "status": row["status"]})
                receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
                raise RuntimeError(f"Round {index} failed: {row}")
            receipt["rounds"].append({"arm": arm, **row})
            receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            print(arm, row["model1_plus_dc_24_stats"], row["model1_plus_dc_served"], flush=True)


if __name__ == "__main__":
    main()
