# -*- coding: utf-8 -*-
"""SVAF Reproducibility, Frozen Baseline & Guardrail Verifier (`reproduce_svaf.py --verify --json`)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import svaf_common as S  # noqa: E402

TEXT_SUFFIXES = {".json", ".md", ".py", ".mjs", ".txt"}


def verify() -> dict[str, Any]:
    errors: list[str] = []

    # 1. Verify SHA256SUMS.txt 100% file coverage & exact hashes
    sums_p = S.RUN_DIR / "SHA256SUMS.txt"
    recorded: dict[str, str] = {}
    if not sums_p.is_file():
        errors.append("MISSING_SHA256SUMS")
    else:
        for line in sums_p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, rel = line.split("  ", 1)
            recorded[rel] = digest

    actual_files = {
        p.relative_to(S.RUN_DIR).as_posix(): p
        for p in S.RUN_DIR.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }
    if set(recorded) != set(actual_files):
        errors.append(
            f"SHA256SUMS_SET_MISMATCH: missing={sorted(set(actual_files) - set(recorded))} extra={sorted(set(recorded) - set(actual_files))}"
        )
    for rel, fp in actual_files.items():
        if rel in recorded and S.sha256_file(fp) != recorded[rel]:
            errors.append(f"SHA256_MISMATCH:{rel}")

    # 2. Verify zero forbidden host path leaks across all text deliverables
    forb = S._forbidden_regex()
    path_leaks: list[str] = []
    for rel, fp in actual_files.items():
        if fp.suffix.lower() not in TEXT_SUFFIXES:
            continue
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        if forb.search(txt):
            path_leaks.append(rel)
    if path_leaks:
        errors.append(f"HOST_PATH_LEAKS:{path_leaks}")

    # 3. Verify screenshot count <= 24, SVAF size < 20 MiB, D: free >= 10 GiB
    pngs = list((S.RUN_DIR / "screenshots").glob("*.png"))
    if len(pngs) > 24:
        errors.append(f"TOO_MANY_SCREENSHOTS:{len(pngs)}")
    svaf_mib = round(sum(fp.stat().st_size for fp in actual_files.values()) / (1024.0 * 1024.0), 3)
    d_free_gib = round(shutil.disk_usage(str(S.STORAGE_ROOT)).free / float(1024 ** 3), 3)
    if svaf_mib >= 20.0:
        errors.append(f"SVAF_DIR_OVER_20MIB:{svaf_mib}")
    if d_free_gib < 10.0:
        errors.append(f"D_FREE_BELOW_10GIB:{d_free_gib}")

    # 4. Verify frozen backend/app tree, CACHE_VERSION=166, Rel98 SHA-256
    app_tree = subprocess.check_output(
        ["git", "-C", str(S.REPO_ROOT), "rev-parse", "HEAD:backend/app"], text=True
    ).strip()
    if app_tree != S.FROZEN_APP_TREE:
        errors.append(f"BACKEND_APP_TREE_DRIFT:{app_tree}")
    lock = json.loads((S.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))
    if str(lock["cache_version"]) != "166":
        errors.append(f"CACHE_VERSION_DRIFT:{lock['cache_version']}")
    rel98_sha = S.sha256_file(S.BACKEND_DIR / str(S.P.MODEL2_POLICY_PROFILES[S.REL98_PROFILE]["default_path"]))
    if rel98_sha != S.REL98_SHA256:
        errors.append(f"REL98_SHA_DRIFT:{rel98_sha}")

    # 5. Verify all 32 Q&As present & §17 non-claims stay strictly False
    master_p = S.RUN_DIR / "FINAL_MASTER_REPORT.md"
    master_txt = master_p.read_text(encoding="utf-8") if master_p.is_file() else ""
    missing_q = [f"Q{i}" for i in range(1, 33) if f"### Q{i}." not in master_txt]
    if missing_q:
        errors.append(f"MISSING_QAS:{missing_q}")

    run_doc = json.loads((S.RUN_DIR / "run.json").read_text(encoding="utf-8")) if (S.RUN_DIR / "run.json").is_file() else {}
    verdicts = run_doc.get("verdicts") or {}
    prohibited_premature = (
        "VACL_IMPLEMENTED",
        "AUTONOMOUS_LEARNING_QUALIFIED",
        "MODEL2_AUTOMATIC_PROMOTION_VERIFIED",
        "INTEGRATED_SYSTEM_QUALIFIED",
        "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED",
        "INDEPENDENT_H1_VALIDATED",
        "PRODUCTION_DEPLOYMENT_VERIFIED",
    )
    for k in prohibited_premature:
        if verdicts.get(k) is not False:
            errors.append(f"PREMATURE_TRUE_VERDICT:{k}")

    # 6. Verify student-safe preview envelopes contain ZERO prohibited answer keys and ZERO holdout69 text leaks
    vb_p = S.RUN_DIR / "raw" / "svaf_visual_bundles_student_safe.json"
    vb_txt = vb_p.read_text(encoding="utf-8") if vb_p.is_file() else ""
    envs_blob = json.dumps((json.loads(vb_txt).get("preview_envelopes") or []) if vb_txt else [], ensure_ascii=False)
    for bad_key in ('"answers"', '"answer_exact"', '"unique_answer"', '"exact_answer"', '"final_answer"', '"goal_answers"'):
        if bad_key in envs_blob:
            errors.append(f"STUDENT_ANSWER_KEY_LEAK:{bad_key}")

    holdout_leaks = 0
    if (S.SS1_P10_STORAGE / "dataset/holdout_labels.jsonl").is_file():
        all_svaf_txt = "\n".join(
            fp.read_text(encoding="utf-8", errors="ignore")
            for fp in actual_files.values()
            if fp.suffix.lower() in TEXT_SUFFIXES
        )
        for ln in (S.SS1_P10_STORAGE / "dataset/holdout_labels.jsonl").read_text(encoding="utf-8").splitlines():
            pt = str(json.loads(ln)["canonical"]["problem_text"]).strip()
            if len(pt) >= 24 and pt in all_svaf_txt:
                holdout_leaks += 1
        if holdout_leaks:
            errors.append(f"HOLDOUT_TEXT_LEAKS:{holdout_leaks}")

    return {
        "schema_version": "svaf-reproducibility-check/1",
        "ok": len(errors) == 0,
        "errors": errors,
        "sha256_files_verified": len(recorded),
        "screenshots_count": len(pngs),
        "svaf_dir_mib": svaf_mib,
        "d_free_gib": d_free_gib,
        "backend_app_tree": app_tree,
        "rel98_sha256": rel98_sha,
        "cache_version": str(lock["cache_version"]),
        "qas_verified": 32 - len(missing_q),
        "holdout_leaks": holdout_leaks,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = verify()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"SVAF_REPRO_VERIFY ok={res['ok']} files={res['sha256_files_verified']} qas={res['qas_verified']}/32")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
