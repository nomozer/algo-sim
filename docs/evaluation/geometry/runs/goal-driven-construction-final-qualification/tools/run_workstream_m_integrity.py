# -*- coding: utf-8 -*-
"""Workstream M — Protected Asset SHA-256, Historical Candidate 166 Lock, Worktree & Link-Safe Storage Integrity."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
OUT_JSON = RUN_DIR / "workstream_m_integrity.json"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction import policy as P  # noqa: E402

EXPECTED_PROTECTED_SHA256 = {
    "active_model.json": (
        Path("active_model.json"),
        "acbec944512b6fcdc589f844876bb7f1802d472d1b43702c9e6af99232db211d",
    ),
    "AxoP11R2Mixed-Q5_K_M.gguf": (
        Path("experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf"),
        "c8fdc5b7c70d67228af939cfd9545ff439efcd7dc058b798d256e10b73bd4583",
    ),
    "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf": (
        Path("models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"),
        "3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844",
    ),
    "Qwen3-0.6B-AxoV9-Q4_K_M.gguf": (
        Path("models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf"),
        "73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35",
    ),
}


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


def _dir_size_mib(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = 0
    for p in path.rglob("*"):
        try:
            st = p.lstat()
            if stat.S_ISREG(st.st_mode):
                total += st.st_size
        except OSError:
            pass
    return round(total / (1024**2), 3)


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


def _is_reparse_or_link(p: Path) -> bool:
    st = p.lstat()
    attrs = getattr(st, "st_file_attributes", 0)
    return p.is_symlink() or bool(attrs & 0x0400)


def _link_safe_clean_dir(target: Path) -> dict[str, Any]:
    if not target.exists():
        return {"existed": False, "reclaimed_bytes": 0}
    if _is_reparse_or_link(target):
        raise RuntimeError(f"Refusing to traverse reparse point at {target.name}")
    reclaimed = 0
    stack = [target]
    dirs_ordered: list[Path] = []
    while stack:
        cur = stack.pop()
        dirs_ordered.append(cur)
        with os.scandir(cur) as it:
            for entry in it:
                ep = Path(entry.path)
                if _is_reparse_or_link(ep):
                    raise RuntimeError(f"Unexpected link inside scratch: {ep.name}")
                if entry.is_dir(follow_symlinks=False):
                    stack.append(ep)
                else:
                    reclaimed += entry.stat(follow_symlinks=False).st_size
                    ep.unlink()
    for d in reversed(dirs_ordered):
        d.rmdir()
    return {"existed": True, "reclaimed_bytes": reclaimed}


def _audit_worktrees() -> list[dict[str, Any]]:
    raw = subprocess.check_output(["git", "worktree", "list", "--porcelain"], cwd=str(WT_ROOT), text=True)
    blocks = [b.strip() for b in raw.strip().split("\n\n") if b.strip()]
    rows: list[dict[str, Any]] = []
    for b in blocks:
        wt_path_s = ""
        branch = "DETACHED"
        head = ""
        for ln in b.splitlines():
            if ln.startswith("worktree "):
                wt_path_s = ln.split(" ", 1)[1].strip()
            elif ln.startswith("HEAD "):
                head = ln.split(" ", 1)[1].strip()
            elif ln.startswith("branch "):
                branch = ln.split(" ", 1)[1].strip().replace("refs/heads/", "")
        wt_p = Path(wt_path_s)
        logical_id = wt_p.name
        if not wt_p.exists():
            rows.append({"logical_name": logical_id, "branch": branch, "head": head, "exists_on_disk": False})
            continue
        st_lines = subprocess.check_output(["git", "status", "--short"], cwd=str(wt_p), text=True).splitlines()
        rows.append(
            {
                "logical_name": logical_id,
                "branch": branch,
                "head": head,
                "exists_on_disk": True,
                "dirty_entries_count": len(st_lines),
                "is_current_integration_wt": wt_p.resolve() == WT_ROOT.resolve(),
            }
        )
    return rows


def main() -> int:
    slm_root_env = os.environ.get("LOCAL_SLM_CACHE_DIR") or "/tmp/axo-slm"
    slm_root = Path(slm_root_env)

    protected_assets: dict[str, Any] = {}
    all_assets_ok = True
    for name, (rel, exp_sha) in EXPECTED_PROTECTED_SHA256.items():
        fp = slm_root / rel
        if not fp.is_file():
            protected_assets[name] = {"present": False, "matched": False, "expected_sha256": exp_sha}
            all_assets_ok = False
        else:
            actual = _sha256_file(fp)
            matched = actual == exp_sha
            all_assets_ok = all_assets_ok and matched
            protected_assets[name] = {
                "present": True,
                "size_mib": round(fp.stat().st_size / (1024**2), 2),
                "expected_sha256": exp_sha,
                "actual_sha256": actual,
                "matched": matched,
            }

    rel98_path = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = _sha256_file(rel98_path)
    weights_sha = str(json.loads(rel98_path.read_text(encoding="utf-8")).get("weights_sha256") or "")
    lock_text = (BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8")
    lock_obj = json.loads(lock_text)
    lock_main = subprocess.check_output(["git", "show", "fe18bab40:backend/cache_identity.lock.json"], cwd=str(WT_ROOT), text=True)

    hist_verify = subprocess.run(
        [str(BACKEND_DIR / ".venv/Scripts/python.exe"), "backend/scripts/freeze_evaluation_candidate.py", "--verify-historical"],
        cwd=str(WT_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )

    contracts = {
        "operator_contract_hash_v1": P.operator_contract_hash(),
        "operator_contract_v1_matched": P.operator_contract_hash() == "a6dd514b48a50638",
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "operator_contract_v2_matched": P.operator_contract_hash_v2() == "be5d09cbf387319c",
        "rel98_sha256": rel98_sha,
        "rel98_matched": rel98_sha == "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580",
        "rel98_weights_sha256": weights_sha,
        "rel98_weights_matched": weights_sha == "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca",
        "historical_candidate_166_cache_version": str(lock_obj.get("cache_version")),
        "cache_identity_lock_matches_main_fe18bab40": lock_text.replace("\r\n", "\n") == lock_main.replace("\r\n", "\n"),
        "verify_historical_exit_code": int(hist_verify.returncode),
    }

    worktrees = _audit_worktrees()

    scratch_cleanup: dict[str, Any] = {}
    scratch_root_env = os.environ.get("AXO_CAMPAIGN_SCRATCH_ROOT")
    total_reclaimed = 0
    if scratch_root_env:
        sr = Path(scratch_root_env)
        for sub_name in ("e2e_integrated", "ws_k", "e2e_final_qual", "axo_e2e_final_qual"):
            res = _link_safe_clean_dir(sr / sub_name)
            scratch_cleanup[sub_name] = res
            total_reclaimed += int(res.get("reclaimed_bytes") or 0)

    du = shutil.disk_usage(WT_ROOT)
    storage_inventory = {
        "campaign_run_dir_mib": _dir_size_mib(RUN_DIR),
        "campaign_e2e_dir_mib": _dir_size_mib(RUN_DIR / "e2e"),
        "workspace_drive_free_gib": round(du.free / (1024**3), 2),
        "scratch_cleanup": scratch_cleanup,
        "reclaimed_mib": round(total_reclaimed / (1024**2), 3),
    }

    orphan_llama = len(_list_llama_pids())
    report = {
        "schema_version": "workstream-m-integrity/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "protected_assets": protected_assets,
        "all_protected_assets_matched": all_assets_ok,
        "contracts_and_lock": contracts,
        "worktrees": worktrees,
        "storage_inventory": storage_inventory,
        "orphan_llama": orphan_llama,
        "verdict": {
            "all_protected_assets_matched": all_assets_ok,
            "all_contracts_matched": bool(
                contracts["operator_contract_v1_matched"]
                and contracts["operator_contract_v2_matched"]
                and contracts["rel98_matched"]
                and contracts["rel98_weights_matched"]
                and contracts["cache_identity_lock_matches_main_fe18bab40"]
                and contracts["verify_historical_exit_code"] == 0
            ),
            "orphan_llama_zero": orphan_llama == 0,
        },
    }
    _assert_zero_paths(report, "workstream_m_integrity.json")
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["verdict"], ensure_ascii=False), flush=True)
    print(f"ORPHAN_LLAMA={orphan_llama}", flush=True)
    return 0 if all(report["verdict"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
