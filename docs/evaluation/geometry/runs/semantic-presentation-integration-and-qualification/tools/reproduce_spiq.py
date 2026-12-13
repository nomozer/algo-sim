# -*- coding: utf-8 -*-
"""SPIQ Evidence Integrity & Artifact Reproduction Verifier (--write-sha256 / --verify --json)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

RUN_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = RUN_DIR.parents[4]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction.vacl import DEFAULT_VACL_MODE  # noqa: E402

REL98_REL = "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"
REL98_EXPECTED_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
REL98_EXPECTED_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"

REQUIRED_FILES = (
    "FINAL_MASTER_REPORT.md",
    "OWNER_VISUAL_REVIEW_GUIDE.md",
    "INTEGRATION_SYNC_MATRIX.json",
    "FEEDBACK_AND_TRAINING_ELIGIBILITY_REPORT.json",
    "regression_diagnostic_results.json",
    "SEMANTIC_PRESENTATION_QUALIFICATION.json",
    "SCREENSHOT_MANIFEST.json",
    "run.json",
    "fixtures/spiq_locked_24_specs.json",
    "fixtures/spiq_locked_qualification_protocol.json",
    "tools/run_spiq_diagnostics.py",
    "tools/run_spiq_locked_qualification.py",
    "tools/render_spiq_chromium.mjs",
    "tools/reproduce_spiq.py",
)

BACKEND_LOCKED_FILES = (
    "backend/app/ai/response_projection.py",
    "backend/app/simulation/construction/educational_presentation.py",
    "backend/app/simulation/construction/presentation_adapter.py",
    "backend/app/simulation/construction/vacl/edit_bridge.py",
    "backend/app/simulation/geometry_functions/step_editor.py",
)

HOST_PATH_PAT = re.compile(
    r"(?:" + r"[A-Za-z]:\\Us" + r"ers\\" + r"|/Us" + r"ers/|" + r"[A-Za-z]:\\Doc" + r"uments\\projects\\algo-sim|" + r"/ho" + r"me/[A-Za-z0-9_.-]+/)",
    re.IGNORECASE,
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _iter_run_files_for_checksum() -> list[Path]:
    out: list[Path] = []
    for p in sorted(RUN_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(RUN_DIR).as_posix()
        if rel == "SHA256SUMS.txt" or "/__pycache__/" in f"/{rel}":
            continue
        if rel.endswith(".pyc"):
            continue
        out.append(p)
    return out


def write_sha256sums() -> int:
    lines: list[str] = []
    for p in _iter_run_files_for_checksum():
        rel = p.relative_to(RUN_DIR).as_posix()
        lines.append(f"{_sha256_file(p)}  {rel}")
    (RUN_DIR / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"wrote_entries": len(lines)}, ensure_ascii=False))
    return 0


def verify_all() -> tuple[int, dict[str, Any]]:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (RUN_DIR / rel).is_file():
            errors.append(f"MISSING_REQUIRED_FILE:{rel}")

    proto_p = RUN_DIR / "fixtures" / "spiq_locked_qualification_protocol.json"
    qual_p = RUN_DIR / "SEMANTIC_PRESENTATION_QUALIFICATION.json"
    specs_p = RUN_DIR / "fixtures" / "spiq_locked_24_specs.json"
    diag_p = RUN_DIR / "regression_diagnostic_results.json"
    shot_p = RUN_DIR / "SCREENSHOT_MANIFEST.json"
    fb_p = RUN_DIR / "FEEDBACK_AND_TRAINING_ELIGIBILITY_REPORT.json"
    run_p = RUN_DIR / "run.json"
    sums_p = RUN_DIR / "SHA256SUMS.txt"

    proto = json.loads(proto_p.read_text(encoding="utf-8")) if proto_p.is_file() else {}
    qual = json.loads(qual_p.read_text(encoding="utf-8")) if qual_p.is_file() else {}
    diag = json.loads(diag_p.read_text(encoding="utf-8")) if diag_p.is_file() else {}
    shot = json.loads(shot_p.read_text(encoding="utf-8")) if shot_p.is_file() else {}
    fb = json.loads(fb_p.read_text(encoding="utf-8")) if fb_p.is_file() else {}
    run_meta = json.loads(run_p.read_text(encoding="utf-8")) if run_p.is_file() else {}

    if specs_p.is_file() and proto.get("specs_sha256") != _sha256_file(specs_p):
        errors.append("SPECS_SHA256_MISMATCH")

    # All 5 backend/app files must match locked qualification protocol byte-for-byte
    locked_id = proto.get("tested_source_identity") or {}
    for rel in BACKEND_LOCKED_FILES:
        fp = REPO_ROOT / rel
        if not fp.is_file() or _sha256_file(fp) != locked_id.get(rel):
            errors.append(f"BACKEND_SOURCE_DRIFT:{rel}")

    # Frontend untouched files must match locked protocol; scene3d-model.ts must match post-lock TS addendum
    addendum = (run_meta.get("post_lock_ts_interface_addendum") or {})
    ts_mod_rel = "frontend/src/simulations/domains/geometry/scene3d-model.ts"
    for rel, expected_sha in locked_id.items():
        if rel in BACKEND_LOCKED_FILES:
            continue
        fp = REPO_ROOT / rel
        cur_sha = _sha256_file(fp) if fp.is_file() else "MISSING"
        if rel == ts_mod_rel:
            exp_post = addendum.get("post_edit_sha256")
            if not exp_post or cur_sha != exp_post:
                errors.append(f"POST_LOCK_TS_ADDENDUM_MISMATCH:{rel}")
        elif cur_sha != expected_sha:
            errors.append(f"FRONTEND_SOURCE_DRIFT:{rel}")

    if qual.get("qualified") is not True or (qual.get("summary") or {}).get("passed") != 24 or (qual.get("summary") or {}).get("failed") != 0:
        errors.append("QUALIFICATION_24_NOT_PASSED")

    if diag.get("all_diagnostics_passed") is not True:
        errors.append("DIAGNOSTICS_NOT_PASSED")

    if shot.get("cr07_states_passed") != 11 or (shot.get("visual_budget") or {}).get("png_count") != 11:
        errors.append("CR07_SCREENSHOT_COUNT_MISMATCH")
    if (shot.get("visual_budget") or {}).get("total_bytes", 999999999) > 20 * 1024 * 1024:
        errors.append("CR07_VISUAL_BUDGET_EXCEEDED")
    for img in shot.get("images") or ():
        img_p = RUN_DIR / str(img.get("file") or "")
        if not img_p.is_file() or _sha256_file(img_p) != img.get("sha256"):
            errors.append(f"PNG_SHA256_MISMATCH:{img.get('file')}")

    rel98_fp = REPO_ROOT / REL98_REL
    if not rel98_fp.is_file() or _sha256_file(rel98_fp) != REL98_EXPECTED_SHA256:
        errors.append("REL98_FILE_MUTATED")
    if (fb.get("frozen_model2_state") or {}).get("weights_sha256") != REL98_EXPECTED_WEIGHTS_SHA256:
        errors.append("REL98_WEIGHTS_RECORD_MISMATCH")
    if DEFAULT_VACL_MODE != "off":
        errors.append(f"DEFAULT_VACL_MODE_NOT_OFF:{DEFAULT_VACL_MODE}")

    # Zero host-path leaks in text artifacts
    host_leak_hits: list[str] = []
    for p in _iter_run_files_for_checksum():
        if p.suffix.lower() in (".json", ".md", ".py", ".mjs", ".txt"):
            txt = p.read_text(encoding="utf-8", errors="replace")
            if HOST_PATH_PAT.search(txt):
                host_leak_hits.append(p.relative_to(RUN_DIR).as_posix())
    if host_leak_hits:
        errors.append(f"HOST_PATH_LEAKS:{','.join(host_leak_hits)}")

    # SHA256SUMS.txt verification
    sums_checked = 0
    if not sums_p.is_file():
        errors.append("MISSING_SHA256SUMS")
    else:
        recorded: dict[str, str] = {}
        for line in sums_p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            digest, rel = line.split("  ", 1)
            recorded[rel] = digest
        actual_rels = {p.relative_to(RUN_DIR).as_posix() for p in _iter_run_files_for_checksum()}
        if set(recorded.keys()) != actual_rels:
            errors.append(
                f"SHA256SUMS_FILE_SET_MISMATCH:missing={sorted(actual_rels - set(recorded.keys()))},extra={sorted(set(recorded.keys()) - actual_rels)}"
            )
        for rel, digest in recorded.items():
            fp = RUN_DIR / rel
            if not fp.is_file() or _sha256_file(fp) != digest:
                errors.append(f"SHA256SUM_MISMATCH:{rel}")
            sums_checked += 1

    payload = {
        "ok": len(errors) == 0,
        "schema_version": "spiq-reproduce-verification/1",
        "backend_locked_files_verified": len(BACKEND_LOCKED_FILES),
        "post_lock_ts_addendum_sha256": _sha256_file(REPO_ROOT / ts_mod_rel) if (REPO_ROOT / ts_mod_rel).is_file() else None,
        "rel98_sha256_verified": not any(e.startswith("REL98_") for e in errors),
        "default_vacl_mode": DEFAULT_VACL_MODE,
        "qualified_24_cases": f"{(qual.get('summary') or {}).get('passed', 0)}/{(qual.get('summary') or {}).get('total', 0)}",
        "cr07_states_passed": f"{shot.get('cr07_states_passed', 0)}/{shot.get('cr07_states_total', 0)}",
        "sha256sums_entries_verified": sums_checked,
        "errors": errors,
    }
    return (0 if len(errors) == 0 else 1), payload


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write-sha256", action="store_true")
    g.add_argument("--verify", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.write_sha256:
        return write_sha256sums()
    rc, rep = verify_all()
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
