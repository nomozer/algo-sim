# -*- coding: utf-8 -*-
"""CPPFV Self-Verifier & Reproducibility Entrypoint."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-presentation-policy-final-validation"
WT01_DIR = Path(__file__).resolve().parents[6]
BACKEND_DIR = WT01_DIR / "backend"
for _p in (str(TOOLS_DIR), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as H  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)

BASE_COMMIT = "7ded6e49400a110c969a763781a678a557bc57a5"
REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
OPERATOR_CONTRACT_HASH_V2 = "be5d09cbf387319c"
HOST_PATH_RE = re.compile(r"(?:[CD]:[\\/]+(?:Users|Documents|Temp|tmp)|\\\\Users\\\\)", re.IGNORECASE)


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_all() -> dict:
    errors: list[str] = []
    pre_dir = RUN_DIR / "preregistered"
    tsi = json.loads((pre_dir / "tested_source_identity.json").read_text(encoding="utf-8"))
    holdout_path = pre_dir / "internal_holdout_set.json"
    holdout_sha = _sha256(holdout_path)
    if holdout_sha != tsi.get("internal_holdout_sha256"):
        errors.append("internal_holdout_sha_mismatch")

    for rel, expected_sha in (tsi.get("modified_file_sha256") or {}).items():
        fp = WT01_DIR / rel
        if not fp.is_file() or _sha256(fp) != expected_sha:
            errors.append(f"modified_file_drift:{rel}")

    changed_paths = {
        p.strip()
        for p in H.run_git(WT01_DIR, "diff", "--name-only", BASE_COMMIT, "--", "backend/app", "frontend/src").splitlines()
        if p.strip()
    }
    expected_paths = set((tsi.get("modified_file_sha256") or {}).keys())
    if not changed_paths.issubset(expected_paths):
        errors.append(f"unexpected_app_src_paths:{sorted(changed_paths - expected_paths)}")

    diff_txt = H.run_git(
        WT01_DIR,
        "diff",
        BASE_COMMIT,
        "--",
        "backend/app",
        "frontend/src",
        ":(exclude)frontend/src/simulations/domains/geometry/cppfv-lifecycle-and-language.test.ts",
    )
    diff_sha = hashlib.sha256(diff_txt.encode("utf-8")).hexdigest()
    if diff_sha != tsi.get("git_diff_app_src_sha256"):
        errors.append(f"git_diff_sha_mismatch:{diff_sha}")

    rel98_p = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = _sha256(rel98_p)
    weights_sha = str(json.loads(rel98_p.read_text(encoding="utf-8")).get("weights_sha256") or "")
    if rel98_sha != REL98_SHA256 or weights_sha != REL98_WEIGHTS_SHA256:
        errors.append("rel98_hash_mismatch")
    if P.operator_contract_hash_v2() != OPERATOR_CONTRACT_HASH_V2:
        errors.append("operator_contract_hash_v2_mismatch")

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
    shots = manifest.get("screenshots") or []
    vis_bytes = 0
    for entry in shots:
        sp = RUN_DIR / entry["file"]
        if not sp.is_file() or _sha256(sp) != entry["sha256"]:
            errors.append(f"screenshot_mismatch:{entry['file']}")
        else:
            vis_bytes += sp.stat().st_size
    if len(shots) > 24:
        errors.append(f"visual_count_exceeded:{len(shots)}")
    if vis_bytes >= 20 * 1024 * 1024:
        errors.append(f"visual_bytes_exceeded:{vis_bytes}")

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
        "internal_holdout_sha256": holdout_sha,
        "rel98_sha256": rel98_sha,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "visual_pngs": len(shots),
        "visual_mib": round(vis_bytes / (1024 * 1024), 3),
        "sha256sums_checked": sha_checked,
        "holdout_verdict": run_doc.get("holdout_verdict"),
        "stop_state": run_doc.get("stop_state"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify CPPFV reproducibility bundle")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    res = verify_all()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"CPPFV_REPRO_VERIFY ok={res['ok']} sha_checked={res['sha256sums_checked']} errors={res['errors']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
