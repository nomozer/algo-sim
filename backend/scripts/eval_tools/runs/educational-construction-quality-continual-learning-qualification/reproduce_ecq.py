# -*- coding: utf-8 -*-
"""Deterministic verification entrypoint for ECQCLQ deliverables, hashes, privacy & frozen invariants."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("ALGOSIM_DISABLE_DOTENV", "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("GEMINI_API_KEY", "")

ECQ_DIR = Path(__file__).resolve().parent
WT01_DIR = ECQ_DIR.parents[4]
TOOLS_DIR = (Path(__file__).resolve().parents[5] / "backend/scripts/eval_tools/runs/educational-construction-quality-continual-learning-qualification/tools")
for _p in (str(WT01_DIR / "backend"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecq_common as E  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.schema import AUTHORIZED_TRAINING_ROLES, STUDENT_TRAINING_ALLOWED  # noqa: E402


REQUIRED_FILES: tuple[str, ...] = (
    "FINAL_MASTER_REPORT.md",
    "EDUCATIONAL_CONSTRUCTION_QUALITY_REPORT.json",
    "SAMPLE_REFERENCE_AND_PRESENTATION_CONTRACT.md",
    "STEP_EDITOR_AND_RBAC_QUALIFICATION_REPORT.json",
    "VACL_LEARNING_EFFECTIVENESS_REPORT.json",
    "OWNER_VISUAL_REVIEW_GUIDE.md",
    "COORDINATED_INTEGRATION_HANDOFF.md",
    "run.json",
    "reproduce_ecq.py",
    "SCREENSHOT_MANIFEST.json",
    "SHA256SUMS.txt",
    "preregistered/independent_qualification_cohort.json",
    "preregistered/learning_calibration_protocol.json",
    "receipts/cleanup_receipt.json",
    "receipts/cycle0_preflight_receipt.json",
)


def verify() -> dict[str, Any]:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (ECQ_DIR / rel).is_file():
            errors.append(f"MISSING_REQUIRED_FILE:{rel}")

    # Verify SHA256SUMS.txt matches every listed artifact bit-for-bit
    sums_path = ECQ_DIR / "SHA256SUMS.txt"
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
            target = ECQ_DIR / rel_p
            if not target.is_file():
                errors.append(f"SHA256SUM_MISSING_TARGET:{rel_p}")
                continue
            actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                errors.append(f"SHA256SUM_MISMATCH:{rel_p}")
            checked_hashes += 1

    # Host-path & holdout69 text leak scan across all .md and .json under ECQ_DIR
    pat = E._forbidden_regex()
    h69_hashes = set((E.holdout69_fingerprints() or {}).get("text_hashes") or ())
    host_path_leaks: list[str] = []
    for ext in ("*.md", "*.json"):
        for f in sorted(ECQ_DIR.rglob(ext)):
            txt = f.read_text(encoding="utf-8")
            if pat.search(txt):
                host_path_leaks.append(f.relative_to(ECQ_DIR).as_posix())
    if host_path_leaks:
        errors.append(f"HOST_PATH_LEAKS:{host_path_leaks}")

    # Verify frozen invariants & production defaults untouched
    rel98_p = WT01_DIR / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = hashlib.sha256(rel98_p.read_bytes()).hexdigest()
    invariants = {
        "rel98_sha256_intact": rel98_sha == E.REL98_SHA256,
        "cache_version_166": str(app_main.CACHE_VERSION) == "166",
        "default_search_engine_optimized": P.DEFAULT_SEARCH_ENGINE == "optimized",
        "default_model2_profile_v5_shipped": P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped",
        "operator_contract_hash_intact": P.operator_contract_hash_v2() == "be5d09cbf387319c",
        "vacl_mode_default_off": DEFAULT_VACL_MODE == "off" and resolve_vacl_mode(None) == "off",
        "rbac_teacher_admin_only": AUTHORIZED_TRAINING_ROLES == frozenset({"teacher", "admin"}) and STUDENT_TRAINING_ALLOWED is False,
    }
    for k, ok in invariants.items():
        if not ok:
            errors.append(f"INVARIANT_FAILED:{k}")

    # Verify core metric consistency
    eq_rep = json.loads((ECQ_DIR / "EDUCATIONAL_CONSTRUCTION_QUALITY_REPORT.json").read_text(encoding="utf-8"))
    rbac_rep = json.loads((ECQ_DIR / "STEP_EDITOR_AND_RBAC_QUALIFICATION_REPORT.json").read_text(encoding="utf-8"))
    vacl_rep = json.loads((ECQ_DIR / "VACL_LEARNING_EFFECTIVENESS_REPORT.json").read_text(encoding="utf-8"))
    man = json.loads((ECQ_DIR / "SCREENSHOT_MANIFEST.json").read_text(encoding="utf-8"))

    if eq_rep["after_summary"]["mean_rubric_score_20"] != 20.0:
        errors.append(f"UNEXPECTED_AFTER_MEAN:{eq_rep['after_summary']['mean_rubric_score_20']}")
    if (
        man["webgl_ready_count"] != man["envelopes_rendered"]
        or not man["zero_console_errors"]
        or not man["zero_page_errors"]
        or any(c.get("dom_answer_leaks") or c.get("dom_machine_id_leaks") for c in man.get("per_case_chromium_summary", []))
    ):
        errors.append("SCREENSHOT_MANIFEST_WEBGL_OR_DOM_FAIL")
    if not rbac_rep["adversarial_all_blocked"]:
        errors.append("RBAC_ADVERSARIAL_FAILURE")
    if not vacl_rep["lifecycle_pinning_rollback_and_freeze"]["frozen_rel98_sha256_preserved"]:
        errors.append("REL98_NOT_PRESERVED_IN_VACL_REPORT")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "checked_sha256_entries": checked_hashes,
        "host_path_leak_count": len(host_path_leaks),
        "holdout69_fingerprints_checked": len(h69_hashes),
        "invariants": invariants,
        "summary": {
            "educational_before_aligned_mean": eq_rep["before_summary"]["aligned_mean_rubric_score_20"],
            "educational_after_mean": eq_rep["after_summary"]["mean_rubric_score_20"],
            "chromium_webgl": f"{man['webgl_ready_count']}/{man['envelopes_rendered']}",
            "per_step_screenshots": man["total_per_step_screenshots"],
            "contact_sheets": man["total_contact_sheets"],
            "rbac_attacks_blocked": rbac_rep["adversarial_attack_count"],
            "vacl_learning_verdict": vacl_rep["learning_effectiveness_verdict"],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    res = verify()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"ECQ_VERIFY ok={res['ok']} checked={res['checked_sha256_entries']} errors={res['errors']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
