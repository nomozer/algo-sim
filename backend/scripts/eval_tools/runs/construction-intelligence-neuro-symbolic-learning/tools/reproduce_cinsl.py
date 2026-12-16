# -*- coding: utf-8 -*-
"""CINSL Offline Self-Verifier, Checksum Audit & Reproducibility Entrypoint."""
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
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-neuro-symbolic-learning"
WT01_DIR = Path(__file__).resolve().parents[6]
BACKEND_DIR = WT01_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE  # noqa: E402

BASE_COMMIT = "eb3167909800c0487ab01aae735c22b35e22edf6"
REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
V5_SHA256 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
NEURAL_CANDIDATE_SHA256 = "a55232171bb815fd254f83283f3a210b55831e842609909cdbb6947e6a89311e"
OPERATOR_CONTRACT_HASH = "a6dd514b48a50638"
OPERATOR_CONTRACT_HASH_V2 = "be5d09cbf387319c"

# Construct patterns dynamically so this verifier does not self-match its own literals.
_WIN_DRV = "[" + "CD]" + ":[\\\\/]+"
_SEP2 = chr(92) * 2
HOST_PATH_RE = re.compile(
    "(?:" + _WIN_DRV + "|" + _SEP2 + "Users" + _SEP2 + "|/(?:" + "home|Users)/)",
    re.IGNORECASE,
)
_APPROVAL_TOKEN = "APPROVED_BY" + "_USER"
_TB_PAT = re.compile(r"Trace" + r"back \(most recent call last\):")


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_all() -> dict:
    errors: list[str] = []

    run_json_path = RUN_DIR / "run.json"
    if not run_json_path.is_file():
        errors.append("missing:run.json")
        run_manifest = {}
    else:
        run_manifest = json.loads(run_json_path.read_text(encoding="utf-8"))

    # 1. Required deliverables check
    deliverables = run_manifest.get("deliverables") or {}
    expected_rels: list[str] = []
    for section in ("reports", "artifacts", "manifests", "receipts", "visual", "tools"):
        expected_rels.extend(deliverables.get(section) or [])
    if deliverables.get("checksums"):
        expected_rels.append(str(deliverables["checksums"]))

    for rel in expected_rels:
        fp = RUN_DIR / rel
        if not fp.is_file() or fp.stat().st_size == 0:
            errors.append(f"missing_or_empty:{rel}")

    # 2. Report completeness (47 questions in FINAL_MASTER_REPORT.md, 16 items in FINAL_INTEGRATION_HANDOFF.md)
    report_path = RUN_DIR / "FINAL_MASTER_REPORT.md"
    if report_path.is_file():
        rep_txt = report_path.read_text(encoding="utf-8")
        missing_qs = [q for q in range(1, 48) if not re.search(rf"(?m)^(?:###\s+)?{q}\.\s", rep_txt)]
        if missing_qs:
            errors.append(f"report_missing_questions:{missing_qs}")
        if "SS2_CONSTRUCTION_INTELLIGENCE_AND_LEARNING_OWNER_REVIEW" not in rep_txt:
            errors.append("report_missing_stop_state")

    handoff_path = RUN_DIR / "FINAL_INTEGRATION_HANDOFF.md"
    if handoff_path.is_file():
        ho_txt = handoff_path.read_text(encoding="utf-8")
        missing_items = [i for i in range(1, 17) if not re.search(rf"(?m)^{i}\.\s\*\*", ho_txt)]
        if missing_items:
            errors.append(f"handoff_missing_items:{missing_items}")

    # 3. Runtime & artifact cryptographic invariants
    if str(app_main.CACHE_VERSION) != "166":
        errors.append(f"cache_version_drift:{app_main.CACHE_VERSION}")
    if P.DEFAULT_MODEL2_POLICY_PROFILE != "v5_shipped":
        errors.append(f"default_profile_drift:{P.DEFAULT_MODEL2_POLICY_PROFILE}")
    if P.DEFAULT_SEARCH_ENGINE != "optimized":
        errors.append(f"default_engine_drift:{P.DEFAULT_SEARCH_ENGINE}")
    if DEFAULT_VACL_MODE != "off":
        errors.append(f"default_vacl_mode_drift:{DEFAULT_VACL_MODE}")
    if "optimized-s2-cinsl-symbolic" not in P.SEARCH_ENGINES:
        errors.append("missing_opt_in_engine:optimized-s2-cinsl-symbolic")
    if "rel98_neural_candidate" not in P.MODEL2_POLICY_PROFILES:
        errors.append("missing_opt_in_profile:rel98_neural_candidate")
    if P.operator_contract_hash() != OPERATOR_CONTRACT_HASH:
        errors.append(f"op_hash_drift:{P.operator_contract_hash()}")
    if P.operator_contract_hash_v2() != OPERATOR_CONTRACT_HASH_V2:
        errors.append(f"op_hash_v2_drift:{P.operator_contract_hash_v2()}")

    art_dir = BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts"
    rel98_p = art_dir / "axo-construction-policy-unified-rel98-candidate.json"
    v5_p = art_dir / "axo-construction-policy-v5.json"
    neural_p = art_dir / "axo-construction-policy-rel98-neural-candidate.json"
    if not rel98_p.is_file() or _sha256(rel98_p) != REL98_SHA256:
        errors.append("rel98_sha256_mismatch")
    else:
        rel98_obj = json.loads(rel98_p.read_text(encoding="utf-8"))
        if P.weights_payload_sha256(rel98_obj) != REL98_WEIGHTS_SHA256:
            errors.append("rel98_weights_sha256_mismatch")
    if not v5_p.is_file() or _sha256(v5_p) != V5_SHA256:
        errors.append("v5_sha256_mismatch")
    if not neural_p.is_file() or _sha256(neural_p) != NEURAL_CANDIDATE_SHA256:
        errors.append("neural_candidate_sha256_mismatch")

    # 4. Path/secret/token hygiene across deliverables
    scanned_files = 0
    for fp in sorted(RUN_DIR.rglob("*")):
        if not fp.is_file() or "__pycache__" in fp.parts:
            continue
        if fp.suffix.lower() not in {".json", ".md", ".txt"}:
            continue
        scanned_files += 1
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        rel = str(fp.relative_to(RUN_DIR)).replace("\\", "/")
        if HOST_PATH_RE.search(txt):
            errors.append(f"host_path_leak:{rel}")
        if _APPROVAL_TOKEN in txt:
            errors.append(f"forbidden_approval_token:{rel}")
        if _TB_PAT.search(txt):
            errors.append(f"traceback_leak:{rel}")

    # 5. SHA256SUMS verification (when present)
    sums_path = RUN_DIR / "SHA256SUMS.txt"
    checksums_verified = 0
    if not sums_path.is_file():
        errors.append("missing:SHA256SUMS.txt")
    else:
        for raw_line in sums_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                errors.append(f"invalid_sha256_line:{line}")
                continue
            expected_hex, rel_path = parts[0], parts[1].strip()
            target = (WT01_DIR / rel_path) if rel_path.startswith("backend/") else (RUN_DIR / rel_path)
            if not target.is_file():
                errors.append(f"sha256_missing_file:{rel_path}")
            elif _sha256(target) != expected_hex:
                errors.append(f"sha256_mismatch:{rel_path}")
            else:
                checksums_verified += 1

    # 6. Link-safe cleanup verification: frontend/node_modules junction detached
    nm_junction = WT01_DIR / "frontend" / "node_modules"
    cleanup_receipt = RUN_DIR / "receipts" / "storage_cleanup_receipt.json"
    if not cleanup_receipt.is_file():
        errors.append("missing:receipts/storage_cleanup_receipt.json")
    if nm_junction.exists():
        errors.append("cleanup_pending:frontend/node_modules_still_present")

    return {
        "schema_version": "cinsl-reproduce-verification/1",
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "deliverables_checked": len(expected_rels),
        "hygiene_scanned_files": scanned_files,
        "checksums_verified": checksums_verified,
        "invariants": {
            "CACHE_VERSION": str(app_main.CACHE_VERSION),
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "DEFAULT_VACL_MODE": DEFAULT_VACL_MODE,
            "operator_contract_hash": P.operator_contract_hash(),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "rel98_sha256": REL98_SHA256,
            "neural_candidate_sha256": NEURAL_CANDIDATE_SHA256,
        },
    }


def write_sha256sums() -> int:
    files = [
        p
        for p in sorted(RUN_DIR.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.name != "SHA256SUMS.txt"
    ]
    lines = [
        f"{_sha256(p)}  {str(p.relative_to(RUN_DIR)).replace(chr(92), '/')}"
        for p in files
    ]
    neural_art = BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-rel98-neural-candidate.json"
    lines.append(
        f"{_sha256(neural_art)}  backend/app/simulation/construction/policy_artifacts/axo-construction-policy-rel98-neural-candidate.json"
    )
    (RUN_DIR / "SHA256SUMS.txt").write_text("\n".join(sorted(lines, key=lambda s: s.split(None, 1)[1])) + "\n", encoding="utf-8")
    return len(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--write-sha256", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.write_sha256:
        count = write_sha256sums()
        if not args.verify:
            print(json.dumps({"sha256_entries_written": count}, indent=2))
            return 0

    res = verify_all()
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"ok={res['ok']} errors={res['errors']}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
