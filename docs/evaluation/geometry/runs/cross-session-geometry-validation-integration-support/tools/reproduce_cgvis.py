# -*- coding: utf-8 -*-
"""CGVIS Reproducibility & Guardrail Verifier (`reproduce_cgvis.py --verify --json`)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cgvis_common as C  # noqa: E402


def verify() -> dict[str, Any]:
    errors: list[str] = []

    # 1. Verify SHA256SUMS.txt 100% coverage & match
    sums_p = C.RUN_DIR / "SHA256SUMS.txt"
    if not sums_p.is_file():
        errors.append("MISSING_SHA256SUMS")
        recorded: dict[str, str] = {}
    else:
        recorded = {}
        for line in sums_p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, rel = line.split("  ", 1)
            recorded[rel] = digest

    actual_files = {
        p.relative_to(C.RUN_DIR).as_posix(): p
        for p in C.RUN_DIR.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }
    if set(recorded) != set(actual_files):
        errors.append(f"SHA256SUMS_FILE_SET_MISMATCH: missing={sorted(set(actual_files)-set(recorded))} extra={sorted(set(recorded)-set(actual_files))}")
    for rel, fp in actual_files.items():
        if rel in recorded and C.sha256_file(fp) != recorded[rel]:
            errors.append(f"SHA256_MISMATCH:{rel}")

    # 2. Verify zero forbidden host path leaks
    forb = C._forbidden_regex()
    leak_files: list[str] = []
    for rel, fp in actual_files.items():
        if rel == "tools/cgvis_common.py":
            # cgvis_common.py defines the regex substrings programmatically with string joins
            pass
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        if forb.search(txt):
            leak_files.append(rel)
    if leak_files:
        errors.append(f"HOST_PATH_LEAKS:{leak_files}")

    # 3. Verify CGVIS size < 20 MiB and D: >= 10 GiB
    cg_mib = round(sum(fp.stat().st_size for fp in actual_files.values()) / (1024.0 * 1024.0), 3)
    d_free_gib = round(shutil.disk_usage(str(C.STORAGE_ROOT)).free / float(1024 ** 3), 3)
    if cg_mib >= 20.0:
        errors.append(f"CGVIS_DIR_OVER_20MIB:{cg_mib}")
    if d_free_gib < 10.0:
        errors.append(f"D_FREE_BELOW_10GIB:{d_free_gib}")

    # 4. Verify frozen backend/app tree, CACHE_VERSION=166, Rel98 SHA-256
    app_tree = subprocess.check_output(
        ["git", "-C", str(C.REPO_ROOT), "rev-parse", "HEAD:backend/app"], text=True
    ).strip()
    if app_tree != C.FROZEN_APP_TREE:
        errors.append(f"BACKEND_APP_TREE_DRIFT:{app_tree}")
    lock = json.loads((C.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))
    if str(lock["cache_version"]) != "166":
        errors.append(f"CACHE_VERSION_DRIFT:{lock['cache_version']}")
    rel98_sha = C.sha256_file(C.BACKEND_DIR / str(C.P.MODEL2_POLICY_PROFILES[C.REL98_PROFILE]["default_path"]))
    if rel98_sha != C.REL98_SHA256:
        errors.append(f"REL98_SHA_DRIFT:{rel98_sha}")

    # 5. Verify all 23 Q&As present & honest false integration flags in run.json
    master_p = C.RUN_DIR / "FINAL_MASTER_REPORT.md"
    master_txt = master_p.read_text(encoding="utf-8") if master_p.is_file() else ""
    missing_q = [f"Q{i}" for i in range(1, 24) if f"### Q{i}." not in master_txt]
    if missing_q:
        errors.append(f"MISSING_QAS:{missing_q}")

    run_doc = json.loads((C.RUN_DIR / "run.json").read_text(encoding="utf-8")) if (C.RUN_DIR / "run.json").is_file() else {}
    verdicts = run_doc.get("verdicts") or {}
    for must_false in ("INTEGRATED_SYSTEM_QUALIFIED", "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED", "INDEPENDENT_H1_VALIDATED", "PRODUCTION_DEPLOYMENT_VERIFIED"):
        if verdicts.get(must_false) is not False:
            errors.append(f"PREMATURE_TRUE_VERDICT:{must_false}")

    # 6. Verify 0 Phase 10 holdout texts leaked into any CGVIS deliverable
    ho_path = C.SS1_P10_STORAGE / "dataset" / "holdout.jsonl"
    if ho_path.is_file():
        ho_texts = [json.loads(ln)["text"] for ln in ho_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for rel, fp in actual_files.items():
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            for ht in ho_texts:
                if ht in txt:
                    errors.append(f"HOLDOUT_TEXT_LEAK:{rel}")
                    break

    return {
        "schema_version": "cgvis-reproducibility-check/1",
        "ok": len(errors) == 0,
        "errors": errors,
        "sha256_files_verified": len(actual_files),
        "cgvis_dir_mib": cg_mib,
        "d_free_gib": d_free_gib,
        "backend_app_tree": app_tree,
        "rel98_sha256": rel98_sha,
        "cache_version": str(lock["cache_version"]),
        "qas_verified": 23 - len(missing_q),
        "holdout_leaks": 0 if not any(e.startswith("HOLDOUT_TEXT_LEAK") for e in errors) else 1,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    out = verify()
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(f"CGVIS_REPRODUCE ok={out['ok']} files={out['sha256_files_verified']} errors={out['errors']}")
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
