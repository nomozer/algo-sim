# -*- coding: utf-8 -*-
"""GCRPQ Self-Verifier & Reproducibility Entrypoint."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification"
WT01_DIR = Path(__file__).resolve().parents[6]
BACKEND_DIR = WT01_DIR / "backend"
for _p in (str(TOOLS_DIR), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gcrpq_common as G  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)

BASE_COMMIT = "96f940810841467df06950a2bed25a6c2897d6b6"
REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
HOST_PATH_RE = re.compile(r"(?:[CD]:[\\/]+(?:Users|Documents|Temp|tmp)|\\\\Users\\\\)", re.IGNORECASE)


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_all() -> dict:
    errors: list[str] = []
    rec_dir = RUN_DIR / "receipts"
    pre = json.loads((rec_dir / "cycle0_preflight_receipt.json").read_text(encoding="utf-8"))
    tsi = json.loads((rec_dir / "tested_source_identity.json").read_text(encoding="utf-8"))
    blind_path = RUN_DIR / "preregistered" / "independent_qualification_set.json"
    blind_sha = _sha256(blind_path)
    if blind_sha != pre["preregistered_blind_set"]["sha256"] or blind_sha != tsi["preregistered_blind_set_sha256"]:
        errors.append("blind_set_sha_mismatch")

    for rel, expected_sha in (tsi.get("modified_file_sha256") or {}).items():
        fp = WT01_DIR / rel
        if not fp.is_file() or _sha256(fp) != expected_sha:
            errors.append(f"modified_file_drift:{rel}")

    diff_txt = G.run_git(WT01_DIR, "diff", BASE_COMMIT, "--", "backend/app", "frontend/src")
    diff_sha = hashlib.sha256(diff_txt.encode("utf-8")).hexdigest()
    if diff_sha != tsi["git_diff_app_src_sha256"]:
        errors.append(f"git_diff_sha_mismatch:{diff_sha}")

    rel98_p = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = _sha256(rel98_p)
    weights_sha = str(json.loads(rel98_p.read_text(encoding="utf-8")).get("weights_sha256") or "")
    if rel98_sha != REL98_SHA256 or weights_sha != REL98_WEIGHTS_SHA256:
        errors.append("rel98_hash_mismatch")

    if str(app_main.CACHE_VERSION) != "166":
        errors.append("cache_version_mismatch")
    if P.DEFAULT_SEARCH_ENGINE != "optimized":
        errors.append("search_engine_mismatch")
    if P.DEFAULT_MODEL2_POLICY_PROFILE != "v5_shipped":
        errors.append("model2_profile_mismatch")
    if DEFAULT_VACL_MODE != "off" or resolve_vacl_mode(None) != "off":
        errors.append("vacl_mode_mismatch")
    if STUDENT_TRAINING_ALLOWED is not False or set(AUTHORIZED_TRAINING_ROLES) != {"admin", "teacher"}:
        errors.append("rbac_mismatch")

    manifest = json.loads((RUN_DIR / "SCREENSHOT_MANIFEST.json").read_text(encoding="utf-8"))
    for entry in [*(manifest.get("contact_sheets") or []), *(manifest.get("curated_proof_screenshots") or [])]:
        sp = RUN_DIR / entry["file"]
        if not sp.is_file() or _sha256(sp) != entry["sha256"]:
            errors.append(f"screenshot_mismatch:{entry['file']}")

    run_doc = json.loads((RUN_DIR / "run.json").read_text(encoding="utf-8"))
    for rel in run_doc.get("deliverables") or []:
        if not (RUN_DIR / rel).is_file():
            errors.append(f"missing_deliverable:{rel}")

    sha_path = RUN_DIR / "SHA256SUMS.txt"
    sha_checked = 0
    if not sha_path.is_file():
        errors.append("missing_sha256sums")
    else:
        for line in sha_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            digest, rel = line.split("  ", 1)
            tp = RUN_DIR / rel
            if not tp.is_file() or _sha256(tp) != digest:
                errors.append(f"sha256sums_mismatch:{rel}")
            sha_checked += 1

    leaks: list[str] = []
    for p in RUN_DIR.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".md", ".json", ".txt"}:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if HOST_PATH_RE.search(txt):
                leaks.append(str(p.relative_to(RUN_DIR).as_posix()))
    if leaks:
        errors.append(f"host_path_leaks:{leaks}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "base_commit": BASE_COMMIT,
        "git_diff_app_src_sha256": diff_sha,
        "blind_set_sha256": blind_sha,
        "rel98_sha256": rel98_sha,
        "sha256sums_checked": sha_checked,
        "blind_verdict": run_doc.get("verdicts", [])[12] if len(run_doc.get("verdicts", [])) > 12 else None,
        "stop_state": run_doc.get("stop_state"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify GCRPQ reproducibility bundle")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    res = verify_all()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"GCRPQ_REPRO_VERIFY ok={res['ok']} sha_checked={res['sha256sums_checked']} errors={res['errors']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
