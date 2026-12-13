# -*- coding: utf-8 -*-
"""Deterministic verification entrypoint for CRPF deliverables, SHA-256 sums, privacy & frozen invariants."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("ALGOSIM_DISABLE_DOTENV", "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("GEMINI_API_KEY", "")

CRPF_DIR = Path(__file__).resolve().parent.parent
TOOLS_DIR = Path(__file__).resolve().parent
WT01_DIR = Path(__file__).resolve().parents[6]
assert (WT01_DIR / "backend" / "app").is_dir(), f"Invalid WT01_DIR: {WT01_DIR}"
for _p in (str(WT01_DIR / "backend"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import crpf_common as C  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)

REQUIRED_FILES: tuple[str, ...] = (
    "FINAL_MASTER_REPORT.md",
    "POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json",
    "PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json",
    "OWNER_VISUAL_REVIEW_GUIDE.md",
    "COORDINATED_INTEGRATION_HANDOFF.md",
    "run.json",
    "SCREENSHOT_MANIFEST.json",
    "SHA256SUMS.txt",
    "receipts/cycle0_preflight_receipt.json",
    "receipts/source_change_manifest.json",
    "receipts/test_receipts.json",
    "receipts/cleanup_receipt.json",
)


def verify() -> dict[str, Any]:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (CRPF_DIR / rel).is_file():
            errors.append(f"MISSING_REQUIRED_FILE:{rel}")

    sums_path = CRPF_DIR / "SHA256SUMS.txt"
    checked_hashes = 0
    if sums_path.is_file():
        for ln in sums_path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            parts = ln.split(None, 1)
            if len(parts) != 2:
                errors.append(f"MALFORMED_SHA256SUM_LINE:{ln}")
                continue
            expected_sha, rel_p = parts[0], parts[1].lstrip("* ")
            target = CRPF_DIR / rel_p
            if not target.is_file():
                errors.append(f"SHA256SUM_MISSING_TARGET:{rel_p}")
                continue
            actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                errors.append(f"SHA256SUM_MISMATCH:{rel_p}")
            checked_hashes += 1

    pat = C._forbidden_regex()
    host_path_leaks: list[str] = []
    for ext in ("*.md", "*.json", "*.txt"):
        for f in sorted(CRPF_DIR.rglob(ext)):
            txt = f.read_text(encoding="utf-8")
            if pat.search(txt):
                host_path_leaks.append(f.relative_to(CRPF_DIR).as_posix())
    if host_path_leaks:
        errors.append(f"HOST_PATH_LEAKS:{host_path_leaks}")

    rel98_p = WT01_DIR / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = hashlib.sha256(rel98_p.read_bytes()).hexdigest()
    anc_proc = subprocess.run(
        ["git", "merge-base", "--is-ancestor", C.CPSEQ_EVAL_COMMIT, "HEAD"],
        cwd=WT01_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    nm_path = WT01_DIR / "frontend" / "node_modules"

    invariants = {
        "rel98_sha256_intact": rel98_sha == C.REL98_SHA256,
        "cache_version_166": str(app_main.CACHE_VERSION) == "166",
        "default_search_engine_optimized": P.DEFAULT_SEARCH_ENGINE == "optimized",
        "default_model2_profile_v5_shipped": P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped",
        "operator_contract_hash_intact": P.operator_contract_hash_v2() == "be5d09cbf387319c",
        "vacl_mode_default_off": DEFAULT_VACL_MODE == "off" and resolve_vacl_mode(None) == "off",
        "rbac_teacher_admin_only": AUTHORIZED_TRAINING_ROLES == frozenset({"teacher", "admin"}) and STUDENT_TRAINING_ALLOWED is False,
        "cpseq_ancestor_intact": anc_proc.returncode == 0,
        "temp_node_modules_junction_removed": (not nm_path.exists()) and (not nm_path.is_symlink()),
    }
    for k, ok in invariants.items():
        if not ok:
            errors.append(f"INVARIANT_FAILED:{k}")

    prov_rep = json.loads((CRPF_DIR / "POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json").read_text(encoding="utf-8"))
    ped_rep = json.loads((CRPF_DIR / "PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json").read_text(encoding="utf-8"))
    scr_man = json.loads((CRPF_DIR / "SCREENSHOT_MANIFEST.json").read_text(encoding="utf-8"))
    run_doc = json.loads((CRPF_DIR / "run.json").read_text(encoding="utf-8"))

    if not prov_rep.get("all_provenance_valid"):
        errors.append("PROVENANCE_AUDIT_NOT_ALL_VALID")
    if not ped_rep.get("all_generated_20_of_20"):
        errors.append("GENERATED_RUBRIC_NOT_ALL_20")
    if scr_man.get("total_rendered_cases") != 55 or not scr_man.get("all_cases_passed") or not scr_man.get("all_proofs_passed"):
        errors.append("CHROMIUM_ACCEPTANCE_INCOMPLETE")
    if run_doc.get("stop_state") != "SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW":
        errors.append("UNEXPECTED_STOP_STATE")

    return {
        "all_ok": len(errors) == 0,
        "errors": errors,
        "checked_sha256_entries": checked_hashes,
        "host_path_leak_count": len(host_path_leaks),
        "invariants": invariants,
        "summary": {
            "rendered_cases": scr_man.get("total_rendered_cases"),
            "all_generated_20_of_20": ped_rep.get("all_generated_20_of_20"),
            "vacl_verdict": run_doc.get("vacl_verdict"),
            "stop_state": run_doc.get("stop_state"),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    _args = parser.parse_args()
    res = verify()
    if _args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"CRPF_VERIFY all_ok={res['all_ok']} checked={res['checked_sha256_entries']} errors={res['errors']}")
    return 0 if res["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
