# -*- coding: utf-8 -*-
"""GACLQ Offline Self-Verifier & Reproducibility Entrypoint."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "generalization-assurance-and-continual-learning-qualification"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
CPPFV_TOOLS = _RUNS_DIR / "construction-presentation-policy-final-validation" / "tools"
WT01_DIR = Path(__file__).resolve().parents[6]
BACKEND_DIR = WT01_DIR / "backend"
for _p in (str(TOOLS_DIR), str(CPPFV_TOOLS), str(BACKEND_DIR)):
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

BASE_COMMIT = "09720a2307698be5920e7f4e20ec5306bee3693e"
REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
OPERATOR_CONTRACT_HASH_V2 = "be5d09cbf387319c"
ALLOWED_GATE_STATUSES = frozenset(
    {"PASS", "FAIL", "PARTIAL", "NOT_RUN", "UNSUPPORTED", "NOT_ESTABLISHED"}
)

# Construct dynamically so this verifier script never self-matches its own scan pattern.
_WIN_DRV = "[" + "CD]" + ":[\\\\/]+"
_SEP2 = chr(92) * 2
HOST_PATH_RE = re.compile(
    "(?:" + _WIN_DRV + "|" + _SEP2 + "Users" + _SEP2 + "|/(?:" + "home|Users)/)",
    re.IGNORECASE,
)


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_all() -> dict:
    errors: list[str] = []
    pre_dir = RUN_DIR / "preregistered"
    tsi_path = pre_dir / "tested_source_identity.json"
    tsi = json.loads(tsi_path.read_text(encoding="utf-8"))
    tsi_sha = _sha256(tsi_path)

    qual_path = pre_dir / "gaclq_locked_evaluation_set.json"
    qual_sha = _sha256(qual_path)
    if qual_sha != tsi.get("gaclq_locked_evaluation_set_sha256"):
        errors.append("gaclq_locked_evaluation_set_sha_mismatch")

    proto_path = pre_dir / "gaclq_evaluation_protocol.json"
    proto_sha = _sha256(proto_path)
    if proto_sha != tsi.get("gaclq_evaluation_protocol_sha256"):
        errors.append("gaclq_evaluation_protocol_sha_mismatch")

    for rel, expected_sha in (tsi.get("modified_file_sha256") or {}).items():
        fp = WT01_DIR / rel
        if rel == "frontend/dist/index.html" and not fp.is_file():
            # Gitignored build artifact may be absent in a fresh unbuilt worktree clone.
            continue
        if not fp.is_file() or _sha256(fp) != expected_sha:
            errors.append(f"modified_file_drift:{rel}")

    changed_app_src = {
        p.strip().replace("\\", "/")
        for p in H.run_git(
            WT01_DIR,
            "diff",
            "--name-only",
            BASE_COMMIT,
            "--",
            "backend/app",
            "frontend/src",
            ":(exclude)*test*",
        ).splitlines()
        if p.strip()
    }
    untracked_app_src = {
        p.strip().replace("\\", "/")
        for p in H.run_git(
            WT01_DIR,
            "ls-files",
            "--others",
            "--exclude-standard",
            "--",
            "backend/app",
            "frontend/src",
            ":(exclude)*test*",
        ).splitlines()
        if p.strip()
    }
    expected_paths = set((tsi.get("modified_file_sha256") or {}).keys())
    all_app_src = changed_app_src | untracked_app_src
    if not all_app_src.issubset(expected_paths):
        errors.append(f"unexpected_app_src_paths:{sorted(all_app_src - expected_paths)}")

    diff_txt = H.run_git(
        WT01_DIR,
        "diff",
        BASE_COMMIT,
        "--",
        "backend/app",
        "frontend/src",
        ":(exclude)*test*",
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

    run_doc = json.loads((RUN_DIR / "run.json").read_text(encoding="utf-8"))
    if run_doc.get("tested_source_identity_sha256") != tsi_sha:
        errors.append("run_json_tsi_sha_mismatch")
    if run_doc.get("tested_source_diff_sha256") != diff_sha:
        errors.append("run_json_diff_sha_mismatch")
    if run_doc.get("gaclq_locked_evaluation_set_sha256") != qual_sha:
        errors.append("run_json_locked_set_sha_mismatch")

    gates = run_doc.get("gates") or {}
    if len(gates) != 15:
        errors.append(f"gate_count_mismatch:{len(gates)}")
    bad_gate_vals = {k: v for k, v in gates.items() if v not in ALLOWED_GATE_STATUSES}
    if bad_gate_vals:
        errors.append(f"invalid_gate_statuses:{bad_gate_vals}")

    verdicts = run_doc.get("independent_verdicts") or {}
    if len(verdicts) != 6:
        errors.append(f"independent_verdicts_count_mismatch:{len(verdicts)}")

    gqq_path = RUN_DIR / "GENERALIZATION_AND_QUALITY_QUALIFICATION.json"
    clq_path = RUN_DIR / "CONTINUAL_LEARNING_QUALIFICATION.json"
    manifest_path = RUN_DIR / "SCREENSHOT_MANIFEST.json"
    if not gqq_path.is_file() or _sha256(gqq_path) != run_doc.get("generalization_and_quality_qualification_sha256"):
        errors.append("gqq_sha_mismatch")
    else:
        gqq = json.loads(gqq_path.read_text(encoding="utf-8"))
        st_c = (gqq.get("pools") or {}).get("gaclq_locked_stage_c_18") or {}
        if (
            st_c.get("positive_passed") != 15
            or st_c.get("negative_fail_closed_passed") != 2
            or st_c.get("unsupported_boundary_passed") != 1
            or st_c.get("verdict") != "INTERNAL_QUALIFICATION_PASSED"
        ):
            errors.append("stage_c_qualification_summary_mismatch")

    if not clq_path.is_file() or _sha256(clq_path) != run_doc.get("continual_learning_qualification_sha256"):
        errors.append("clq_sha_mismatch")
    if not manifest_path.is_file() or _sha256(manifest_path) != run_doc.get("screenshot_manifest_sha256"):
        errors.append("screenshot_manifest_sha_mismatch")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shots = manifest.get("items") or manifest.get("screenshots") or []
    vis_bytes = 0
    for entry in shots:
        sp = RUN_DIR / entry["file"]
        if not sp.is_file() or _sha256(sp) != entry["sha256"]:
            errors.append(f"screenshot_mismatch:{entry['file']}")
        else:
            vis_bytes += sp.stat().st_size
    if len(shots) > 20:
        errors.append(f"visual_count_exceeded:{len(shots)}")
    if vis_bytes >= 20 * 1024 * 1024:
        errors.append(f"visual_bytes_exceeded:{vis_bytes}")

    for rel in run_doc.get("deliverables") or []:
        if not (RUN_DIR / rel).is_file():
            errors.append(f"missing_deliverable:{rel}")

    pycache_dirs = [
        str(p.relative_to(RUN_DIR).as_posix())
        for p in RUN_DIR.rglob("__pycache__")
        if p.is_dir()
    ]
    if pycache_dirs:
        errors.append(f"pycache_bloat_present:{pycache_dirs}")

    sha_path = RUN_DIR / "SHA256SUMS.txt"
    sha_checked = 0
    listed_rels: list[str] = []
    if not sha_path.is_file():
        errors.append("missing_sha256sums")
    else:
        for line in sha_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            digest, rel = line.split("  ", 1)
            listed_rels.append(rel)
            tp = RUN_DIR / rel
            if not tp.is_file() or _sha256(tp) != digest:
                errors.append(f"sha256sums_mismatch:{rel}")
            sha_checked += 1
        actual_rels = sorted(
            p.relative_to(RUN_DIR).as_posix()
            for p in RUN_DIR.rglob("*")
            if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts
        )
        if listed_rels != sorted(listed_rels):
            errors.append("sha256sums_not_sorted")
        if set(listed_rels) != set(actual_rels):
            errors.append(
                f"sha256sums_coverage_mismatch:missing={sorted(set(actual_rels) - set(listed_rels))},extra={sorted(set(listed_rels) - set(actual_rels))}"
            )

    leaks: list[str] = []
    for p in RUN_DIR.rglob("*"):
        if (
            p.is_file()
            and "__pycache__" not in p.parts
            and p.suffix.lower() in {".md", ".json", ".txt", ".py", ".mjs"}
        ):
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if HOST_PATH_RE.search(txt):
                leaks.append(str(p.relative_to(RUN_DIR).as_posix()))
    if leaks:
        errors.append(f"host_path_leaks:{sorted(leaks)}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "base_commit": BASE_COMMIT,
        "tested_source_identity_sha256": tsi_sha,
        "git_diff_app_src_sha256": diff_sha,
        "gaclq_locked_evaluation_set_sha256": qual_sha,
        "gaclq_evaluation_protocol_sha256": proto_sha,
        "rel98_sha256": rel98_sha,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "visual_pngs": len(shots),
        "visual_mib": round(vis_bytes / (1024 * 1024), 3),
        "sha256sums_checked": sha_checked,
        "closure_verdict": run_doc.get("closure_verdict"),
        "qualification_verdict": run_doc.get("qualification_verdict"),
        "independent_verdicts": verdicts,
        "stop_state": run_doc.get("stop_state"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify GACLQ reproducibility bundle")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    res = verify_all()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"GACLQ_REPRO_VERIFY ok={res['ok']} sha_checked={res['sha256sums_checked']} errors={res['errors']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
