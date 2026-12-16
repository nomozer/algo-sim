# -*- coding: utf-8 -*-
"""Cycle 0 / Phase A2: Environment, Ownership, Artifact Checksums & Archive Integrity Verification."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.local_slm_runtime import resolve_local_slm_cache_dir  # noqa: E402
from app.simulation.construction import operators as OP, policy as POL  # noqa: E402
from app.simulation.geometry_functions import registry as REG  # noqa: E402
import app.main as MAIN  # noqa: E402

MAIN_REPO = Path(r"D:\Documents\projects\algo-sim")
SS1_WT = MAIN_REPO / ".superpowers/worktrees/model1-development-optimization"
RUN_DIR = resolve_script_out_dir(f"adaptive-construction-policy-runtime-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
PREV_ARCHIVE = MAIN_REPO / ".superpowers/archives/session2-closed-loop-construction-policy-intelligence"
TMP_ROOT = Path(r"D:\tmp\axo-session2-adaptive-adoption")

ARTIFACTS = {
    "V5_default": (
        REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
        "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb",
    ),
    "V6_candidate": (
        REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json",
        "28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0",
    ),
    "MS_V1_candidate": (
        REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json",
        "e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294",
    ),
    "DomainAware_93d_tmp": (
        Path(r"D:\tmp\axo-session2-closed-loop/checkpoints/Arm6_DomainAware_SearchAware.json"),
        "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f",
    ),
    "DomainAware_93d_archive": (
        PREV_ARCHIVE / "data/checkpoints/Arm6_DomainAware_SearchAware.json",
        "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f",
    ),
    "AxoV9_GGUF": (
        resolve_local_slm_cache_dir() / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
        "73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35",
    ),
}


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, errors="replace").strip()


def _git_ok(repo: Path, *args: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def _sample_host() -> dict[str, Any]:
    ps = r"""
$cpus = @(1..4 | ForEach-Object { [int](Get-CimInstance Win32_Processor).LoadPercentage; Start-Sleep -Milliseconds 350 })
$os = Get-CimInstance Win32_OperatingSystem
$gpu = @(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM)
$procs = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|llama|node|pytest' } | Select-Object ProcessId, Name, @{N='Cmd';E={if($_.CommandLine){$_.CommandLine.Substring(0,[Math]::Min(140,$_.CommandLine.Length))}else{''}}})
@{
  cpu_samples = $cpus
  cpu_avg_pct = [math]::Round(($cpus | Measure-Object -Average).Average, 2)
  cpu_max_pct = ($cpus | Measure-Object -Maximum).Maximum
  free_ram_mb = [math]::Round($os.FreePhysicalMemory / 1024.0, 1)
  total_ram_mb = [math]::Round($os.TotalVisibleMemorySize / 1024.0, 1)
  gpu = $gpu
  concurrent_processes = $procs
} | ConvertTo-Json -Depth 4 -Compress
"""
    raw = subprocess.check_output(["pwsh", "-NoProfile", "-Command", ps], text=True)
    return json.loads(raw)


def _verify_archive(arch_dir: Path) -> dict[str, Any]:
    sums_path = arch_dir / "SHA256SUMS.txt"
    if not sums_path.exists():
        return {"exists": arch_dir.exists(), "verified": False, "error": "missing SHA256SUMS.txt"}
    total = 0
    matched = 0
    mismatches: list[str] = []
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected, rel = line.split("  ", 1)
        fp = arch_dir / rel
        total += 1
        if fp.exists() and _sha256_file(fp) == expected:
            matched += 1
        else:
            mismatches.append(rel)
    bundle_ok = False
    bundles = list(arch_dir.glob("*.bundle"))
    bundle_path = bundles[0] if bundles else (arch_dir / "source.bundle")
    if bundle_path.exists():
        bundle_ok = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "bundle", "verify", str(bundle_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0
    return {
        "path": str(arch_dir),
        "bundle_path": str(bundle_path) if bundle_path.exists() else None,
        "total_files": total,
        "matched_files": matched,
        "mismatches": mismatches,
        "bundle_verify_ok": bundle_ok,
        "verified": (total > 0 and total == matched and bundle_ok),
    }


def main() -> int:
    t0 = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    TMP_ROOT.mkdir(parents=True, exist_ok=True)

    ss2_head = _git(REPO_ROOT, "rev-parse", "HEAD")
    ss2_branch = _git(REPO_ROOT, "branch", "--show-current")
    ss2_status = [ln for ln in _git(REPO_ROOT, "status", "--short").splitlines() if ln.strip()]
    main_head = _git(MAIN_REPO, "rev-parse", "HEAD")
    main_status = [ln for ln in _git(MAIN_REPO, "status", "--short").splitlines() if ln.strip() and not ln.startswith("warning:")]
    ss1_head = _git(SS1_WT, "rev-parse", "HEAD")
    ss1_status = [ln for ln in _git(SS1_WT, "status", "--short").splitlines() if ln.strip()]
    wt_list = [ln for ln in _git(MAIN_REPO, "worktree", "list").splitlines() if ln.strip()]

    ancestry = {
        "prev_closed_loop_handoff_is_ancestor": _git_ok(REPO_ROOT, "merge-base", "--is-ancestor", "981aa629a342fa711f8beebe43c7922327edd3ba", ss2_head),
        "prev_closed_loop_code_is_ancestor": _git_ok(REPO_ROOT, "merge-base", "--is-ancestor", "beefe1330128e439ceca694cc98162893559a1fa", ss2_head),
        "prev_multistep_handoff_is_ancestor": _git_ok(REPO_ROOT, "merge-base", "--is-ancestor", "06bc48a7c79767918788e34971f69ed08cd2805c", ss2_head),
        "integrated_c166_main_is_ancestor": _git_ok(REPO_ROOT, "merge-base", "--is-ancestor", "2864d1fb58693e8dac55649ab5af25cd405be6ff", ss2_head),
        "frozen_c166_is_ancestor": _git_ok(REPO_ROOT, "merge-base", "--is-ancestor", "309657d2582f461ac9bc338ef44738702dd2bb8f", ss2_head),
    }

    artifacts_info: dict[str, Any] = {}
    for name, (p, expected_sha) in ARTIFACTS.items():
        if not p.exists():
            artifacts_info[name] = {"path": str(p), "exists": False, "sha256_match": False}
            continue
        actual_sha = _sha256_file(p)
        info: dict[str, Any] = {
            "path": str(p),
            "exists": True,
            "bytes": p.stat().st_size,
            "sha256": actual_sha,
            "expected_sha256": expected_sha,
            "sha256_match": (actual_sha == expected_sha),
        }
        if p.suffix == ".json":
            data = json.loads(p.read_text(encoding="utf-8"))
            info.update({
                "model_id": data.get("model_id"),
                "feature_schema": data.get("feature_schema"),
                "feature_dim": len(data.get("feature_names") or []),
                "operator_contract": data.get("operator_contract"),
                "hidden": (data.get("architecture") or {}).get("hidden"),
                "trained_ops_count": len(data.get("trained_ops") or []),
                "trained_goals_count": len(data.get("trained_goals") or []),
            })
        artifacts_info[name] = info

    host = _sample_host()
    archive_check = _verify_archive(PREV_ARCHIVE)
    agv_path = Path(r"D:\tmp\axo-session2-automated-geometry-validation\harness\quality_and_scene3d.py")

    receipt = {
        "schema_version": "baseline-and-ownership-receipt/2",
        "run_id": "adaptive-construction-policy-runtime-adoption",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "git_state": {
            "ss2_worktree": str(REPO_ROOT),
            "ss2_branch": ss2_branch,
            "ss2_head": ss2_head,
            "ss2_status_entries_during_step0": ss2_status,
            "ancestry_verified": ancestry,
            "main_worktree": str(MAIN_REPO),
            "main_head": main_head,
            "main_dirty_count": len(main_status),
            "ss1_worktree": str(SS1_WT),
            "ss1_head": ss1_head,
            "ss1_dirty_count": len(ss1_status),
            "ss1_recent_commits": _git(SS1_WT, "log", "-n", "3", "--oneline").splitlines(),
            "active_worktrees": wt_list,
        },
        "artifacts": artifacts_info,
        "portable_agv_harness": {
            "path": str(agv_path),
            "exists": agv_path.exists(),
            "sha256": _sha256_file(agv_path) if agv_path.exists() else None,
        },
        "source_verified_inventory": {
            "construction_operators_count": len(OP.OPERATOR_SPECS),
            "goal_enum_total_count": len(OP.SUPPORTED_GOAL_KINDS),
            "implemented_goal_kinds_count": len([g for g in OP.SUPPORTED_GOAL_KINDS if g != "unsupported_goal"]),
            "unsupported_guard_entries": [g for g in OP.SUPPORTED_GOAL_KINDS if g == "unsupported_goal"],
            "v1_operator_contract_hash": POL.operator_contract_hash(),
            "v2_operator_contract_hash": POL.operator_contract_hash_v2(),
            "registry_version": REG.REGISTRY_VERSION,
            "registry_entries_count": len(REG.REGISTRY),
            "cache_version": str(MAIN.CACHE_VERSION),
            "route_d_cache_policy": MAIN.ROUTE_D_CACHE_POLICY,
            "allow_live_ai": os.environ["ALLOW_LIVE_AI"],
        },
        "ownership_boundaries": {
            "ss2_owned": [
                "backend/app/simulation/construction/{planner.py,policy.py,presentation_adapter.py,objects.py,operators.py,state.py,verifier.py,graph.py}",
                "backend/scripts/*",
                "backend/tests/geometry/*",
                "docs/evaluation/geometry/runs/adaptive-construction-policy-runtime-adoption/*",
            ],
            "forbidden_untouched": [
                "MAIN (D:/Documents/projects/algo-sim)",
                "SS1 (.superpowers/worktrees/model1-development-optimization)",
                "backend/app/ai/**",
                "backend/app/simulation/geometry_functions/registry.py",
                "backend/app/simulation/construction/integration.py",
                "frontend/**",
                "backend/cache_identity.lock.json",
                "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json",
                "prior policy_artifacts json bytes",
                "prior runs & archives",
            ],
        },
        "host_environment": host,
        "prior_archive_integrity": archive_check,
    }
    out_path = RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json"
    out_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "wrote": str(out_path),
        "ss2_head": ss2_head,
        "main_head": main_head,
        "ss1_head": ss1_head,
        "artifacts_all_match": all(v.get("sha256_match") for v in artifacts_info.values()),
        "archive_verified": archive_check["verified"],
        "cpu_avg_pct": host["cpu_avg_pct"],
        "concurrent_procs": len(host["concurrent_processes"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
