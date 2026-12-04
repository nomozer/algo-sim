"""Compare the two frozen SS1 app trees via the existing offline 4 vCPU / 4 GiB Docker probe."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

import evaluate_model1_phase4_runtime as benchmark
import run_model1_phase4_comparative_eval as evaluation


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file.")
    current_root = benchmark.REPO_ROOT
    image = subprocess.check_output(
        ["docker", "image", "inspect", benchmark.DEFAULT_DOCKER_IMAGE, "--format", "{{.Id}}"], text=True,
    ).strip()
    cfg = evaluation._arm_configs_p4()["P4-R"]
    evaluation._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ.pop("LOCAL_SLM_SERVER_BIN", None)
    fast, slm, _ = benchmark._load_phase4_benchmark_prompts()
    workload = fast[:32] + slm[:24]
    arms = {
        "p5c-ss1-construction": args.baseline_root.resolve(),
        "p6s-ss1-construction": current_root,
    }
    original_provision = benchmark.LSR.ensure_local_slm_provisioned
    original_run = subprocess.run
    original_write_text = Path.write_text

    def provision_offline(*args, **kwargs):
        return original_provision(*args, **{**kwargs, "allow_download": False})

    def run_local_image(cmd, *args, **kwargs):
        if cmd[:2] == ["docker", "run"]:
            cmd = [*cmd[:2], "--pull=never", *cmd[2:]]
            image_index = cmd.index(benchmark.DEFAULT_DOCKER_IMAGE)
            cmd[image_index:image_index + 1] = ["-e", "LOCAL_SLM_B1_CLOSURE=1", image]
        return original_run(cmd, *args, **kwargs)

    def record_cgroup_events(path, content, *args, **kwargs):
        if path.name == "bench.py":
            anchor = '"cgroup_memory_peak_mib": cgroup_peak_mib(),'
            assert content.count(anchor) == 1
            content = content.replace(
                anchor, anchor + """
        "cgroup_memory_events": dict(
            line.split() for line in pathlib.Path("/sys/fs/cgroup/memory.events").read_text().splitlines()
        ) if pathlib.Path("/sys/fs/cgroup/memory.events").exists() else None,"""
            )
        return original_write_text(path, content, *args, **kwargs)

    result = {}
    with (
        patch.object(benchmark.LSR, "ensure_local_slm_provisioned", provision_offline),
        patch.object(benchmark.subprocess, "run", run_local_image),
        patch.object(Path, "write_text", record_cgroup_events),
    ):
        for label, root in arms.items():
            print(label, flush=True)
            with patch.object(benchmark, "REPO_ROOT", root):
                row = benchmark._benchmark_linux_4c4g([label], {label: cfg}, fast, slm)["arms"][label]
            row.pop("oom_kill_count", None)
            row.pop("cross_request_leakage_count", None)  # legacy probe lacks a required source identity
            if row.get("status") != "OK":
                print(row)
                row = {"status": row["status"]}
            result[label] = row
    args.output.write_text(json.dumps({
        "image": image, "cpu_limit": 4, "memory_limit_gib": 4, "network": "none",
        "order": list(arms), "workload_sha256": hashlib.sha256(json.dumps(workload, ensure_ascii=False).encode()).hexdigest(),
        "arms": result,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
