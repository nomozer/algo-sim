# -*- coding: utf-8 -*-
"""Independent Deterministic Verification & Reproduction Script for VACL Deliverables."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import vacl_common as V  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE  # noqa: E402

REQUIRED_DELIVERABLES = (
    "FINAL_MASTER_REPORT.md",
    "VACL_IMPLEMENTATION_MANIFEST.json",
    "CONSTRUCTION_EDITOR_AND_VERIFIED_FEEDBACK_REPORT.json",
    "MODEL2_PREFERENCE_DATA_AND_TRAINING_PROVENANCE.json",
    "AUTONOMOUS_TRAINING_AND_MODEL_LIFECYCLE_REPORT.json",
    "CLOSED_LOOP_LEARNING_QUALIFICATION_REPORT.json",
    "VACL_COORDINATED_INTEGRATION_HANDOFF.md",
    "run.json",
    "SHA256SUMS.txt",
)

PROHIBITED_TRUE_VERDICTS = (
    "PRODUCTION_AUTONOMOUS_LEARNING_QUALIFIED",
    "PRODUCTION_MODEL2_AUTOMATIC_PROMOTION_VERIFIED",
    "INTEGRATED_SYSTEM_QUALIFIED",
    "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED",
    "INDEPENDENT_H1_VALIDATED",
    "PRODUCTION_DEPLOYMENT_VERIFIED",
    "AXO_V1_RELEASE_READY",
)


def verify_all() -> dict[str, Any]:
    run_dir = V.RUN_DIR
    missing = [name for name in REQUIRED_DELIVERABLES if not (run_dir / name).is_file()]

    # Verify SHA256SUMS
    sha_mismatches: list[str] = []
    sha_entries = 0
    sums_path = run_dir / "SHA256SUMS.txt"
    if sums_path.is_file():
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, rel = line.split("  ", 1)
            sha_entries += 1
            fp = run_dir / rel
            if not fp.is_file() or V.sha256_file(fp) != digest:
                sha_mismatches.append(rel)

    # Verify zero host-path leaks and zero holdout69 text leaks
    forb_re = V._forbidden_regex()
    path_leaks: list[str] = []
    h69 = V.holdout69_fingerprints()
    h69_hashes = set(h69["text_sha256"])
    holdout_text_leaks: list[str] = []

    for fpath in sorted(p for p in run_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".json", ".md", ".txt", ".py", ".mjs")):
        txt = fpath.read_text(encoding="utf-8", errors="replace")
        if forb_re.search(txt):
            path_leaks.append(fpath.relative_to(run_dir).as_posix())
        # Spot-check normalized non-empty lines against holdout69 hashes
        for ln in txt.splitlines():
            norm = " ".join(ln.split()).strip().lower()
            if len(norm) >= 30 and hashlib.sha256(norm.encode("utf-8")).hexdigest() in h69_hashes:
                holdout_text_leaks.append(fpath.relative_to(run_dir).as_posix())
                break

    size_mib = V.dir_size_mib(run_dir)
    rel98_sha = V.sha256_file(V.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH)
    tree_28b0 = V.run_git(V.REPO_ROOT, "rev-parse", "28b0d933:backend/app").strip()
    tree_ae98 = V.run_git(V.REPO_ROOT, "rev-parse", "ae98268f:backend/app").strip()

    run_doc = json.loads((run_dir / "run.json").read_text(encoding="utf-8")) if (run_dir / "run.json").is_file() else {}
    verdicts = run_doc.get("verdicts") or {}
    prohibited_violations = [k for k in PROHIBITED_TRUE_VERDICTS if verdicts.get(k) is not False]

    master_txt = (run_dir / "FINAL_MASTER_REPORT.md").read_text(encoding="utf-8") if (run_dir / "FINAL_MASTER_REPORT.md").is_file() else ""
    q_missing = [f"### Q{i}." for i in range(1, 41) if f"### Q{i}." not in master_txt]

    passed = (
        not missing
        and sha_entries >= 10
        and not sha_mismatches
        and not path_leaks
        and not holdout_text_leaks
        and size_mib < 30.0
        and rel98_sha == V.REL98_SHA256
        and app_main.CACHE_VERSION == "166"
        and P.operator_contract_hash_v2() == "be5d09cbf387319c"
        and DEFAULT_VACL_MODE == "off"
        and tree_28b0 == V.FROZEN_APP_TREE
        and tree_ae98 == V.FROZEN_APP_TREE
        and not prohibited_violations
        and not q_missing
    )

    return {
        "schema_version": "vacl-reproduce-verify/1",
        "verified": passed,
        "missing_deliverables": missing,
        "sha256sums_entries": sha_entries,
        "sha256_mismatches": sha_mismatches,
        "host_path_leaks": path_leaks,
        "holdout69_text_leaks": holdout_text_leaks,
        "run_dir_size_mib": size_mib,
        "rel98_sha256_intact": rel98_sha == V.REL98_SHA256,
        "cache_version": app_main.CACHE_VERSION,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "default_vacl_mode": DEFAULT_VACL_MODE,
        "tree_28b0d933_intact": tree_28b0 == V.FROZEN_APP_TREE,
        "tree_ae98268f_intact": tree_ae98 == V.FROZEN_APP_TREE,
        "prohibited_verdict_violations": prohibited_violations,
        "missing_q1_to_q40": q_missing,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    res = verify_all()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"VACL_REPRODUCE_VERIFIED={res['verified']} entries={res['sha256sums_entries']} size_mib={res['run_dir_size_mib']}")
    return 0 if res["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
