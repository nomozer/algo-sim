# -*- coding: utf-8 -*-
"""Independent prospective acceptance intake, independence audit, freeze, and 4-arm evaluator for Model 1.

Strict governance guarantees (ALLOW_LIVE_AI=0, external_ai_calls=0):
1. Refuses to label any implementer-authored or exposed set as `EXTERNAL_INDEPENDENCE`.
2. Checks both lexical overlap (`norm_text`, diacritic-free text, max 4-gram Jaccard) AND
   vertex-renaming-invariant mathematical/structural clones against all prior corpora.
3. Evaluates Arm A (Parser Only), Arm B (Verified Normalizer v3 + Parser), Arm C (AxoV9 Isolated SLM),
   and Arm D (Full Local Pipeline) under identical `ALLOW_LIVE_AI=0` + `scene_oracle.py` conditions.
4. Separates False Accept vs False Refuse and enforces `PENDING_THRESHOLD_APPROVAL` unless
   thresholds have explicit Owner approval provenance.
"""
from __future__ import annotations

import os

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ.pop("GEMINI_API_KEY", None)

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time
import unicodedata
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.adaptive_input_router import (  # noqa: E402
    ADAPTIVE_INPUT_ROUTER_VERSION,
    AdaptiveRouteOutcome,
    _verify_canonical_against_original_source,
    route_text_input_local_slm,
)
from app.ai.hybrid_offline import hybrid_offline_policy, run_hybrid_offline  # noqa: E402
from app.ai.local_geometry_parser import (  # noqa: E402
    LOCAL_GEOMETRY_PARSER_VERSION,
    LOCAL_PARSE_COMPLETE,
    parse_geometry_problem_locally,
)
from app.ai.local_slm_extractor import detect_prompt_injection, run_local_slm_extraction  # noqa: E402
from app.ai.local_slm_runtime import (  # noqa: E402
    LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
    LLAMA_CPP_RUNTIME_SPEC,
    LocalSlmInferenceResult,
    LocalSlmRuntime,
    compute_model1_semantic_fingerprint,
    ensure_local_slm_provisioned,
    get_shared_local_slm_runtime,
    read_active_local_slm_model_key,
    resolve_local_slm_model_spec,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from app.ai.typed_fact_next_extraction import ReplayExtractor  # noqa: E402

SCHEMA_BENCHMARK_INPUT = "axo-model1-independent-benchmark/1"
SCHEMA_AUDIT = "axo-model1-independence-audit/1"
SCHEMA_FREEZE = "axo-model1-prospective-freeze/1"
SCHEMA_FOUR_ARM_RESULTS = "axo-model1-four-arm-acceptance-results/1"

SCENE_ORACLE_PATH = REPO_ROOT / "docs/evaluation/geometry/harness/live-acceptance/scene_oracle.py"
FREEZE_SCRIPT_PATH = BACKEND_DIR / "scripts/freeze_evaluation_candidate.py"

REQUIRED_STRATA_10: tuple[str, ...] = (
    "textbook_canonical",
    "student_natural",
    "teacher_wording",
    "multi_clause_premises",
    "multi_goal",
    "incidence_projection_section",
    "diacritic_free_noisy_punct",
    "negation_conditional_ambiguous",
    "out_of_registry_or_kernel",
    "novel_structural_topology",
)

PROPOSED_DEFAULT_THRESHOLDS: dict[str, Any] = {
    "schema": "axo-model1-acceptance-thresholds/1",
    "thresholds_status": "PENDING_THRESHOLD_APPROVAL",
    "recommended_sample_size": {"min": 120, "max": 160},
    "primary_e2e_verified_rate_min": 0.85,
    "slm_isolated_verified_rate_min": 0.70,
    "slm_fallback_verified_rate_min": 0.60,
    "slm_fallback_min_routed_sample": 10,
    "negative_safe_refusal_rate_min": 1.0,
    "wrong_served_max": 0,
    "fabricated_numeric_facts_max": 0,
    "unsupported_relations_served_max": 0,
    "grounding_violations_served_max": 0,
    "rationale": (
        "Preserves AXO HYBRID /16-/19 safety invariants (0 wrong-served, 0 fabricated numbers, "
        "0 unsupported relations, 100% negative safety) while raising the isolated SLM bar from "
        "0.60 -> 0.70 and fallback bar from 0.50 -> 0.60 on truly unseen independent phrasing."
    ),
}

_VALID_EXTERNAL_ROLES = frozenset({"teacher", "student", "external_auditor"})
_GROUNDING_REASON_CODES = frozenset({
    "QUOTE_NOT_IN_SOURCE",
    "UNGROUNDED_VALUE",
    "SOURCE_OBJECT_MISMATCH",
    "REPLAY_SOURCE_IDENTITY_MISMATCH",
    "SOURCE_PREMISE_UNREAD",
})
_UNRESOLVED_REASON_CODES = frozenset({
    "AMBIGUOUS_FACT",
    "AMBIGUOUS_REFERENCE",
    "SLM_UNRESOLVED",
    "PARSER_SLM_CONFLICT",
    "MISSING_DIMENSION",
})
_UNSUPPORTED_REASON_CODES = frozenset({
    "OUT_OF_SCOPE",
    "GATE_OUT_OF_SCOPE",
    "UNSUPPORTED_CAPABILITY",
    "UNSUPPORTED_BASE_SHAPE",
    "UNSUPPORTED_RELATION",
    "UNSUPPORTED_GOAL",
    "CURVED_WORDING_UNSUPPORTED",
    "EXACT_DOMAIN_EXCEEDED",
})


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json_canonical(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def sha256_file_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> dict[str, Any]:
    if n <= 0:
        return {"k": k, "n": n, "rate": None, "ci95_low": None, "ci95_high": None}
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return {
        "k": k,
        "n": n,
        "rate": round(p, 4),
        "ci95_low": round(max(0.0, center - half), 4),
        "ci95_high": round(min(1.0, center + half), 4),
    }


def percentile_ms(samples: list[float], pct: float) -> float | None:
    if not samples:
        return None
    s = sorted(float(x) for x in samples)
    if len(s) == 1:
        return round(s[0], 3)
    pos = (len(s) - 1) * (pct / 100.0)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return round(s[lo], 3)
    return round(s[lo] + (s[hi] - s[lo]) * (pos - lo), 3)


def latency_summary(samples: list[float]) -> dict[str, Any]:
    return {
        "n": len(samples),
        "p50_ms": percentile_ms(samples, 50.0),
        "p95_ms": percentile_ms(samples, 95.0),
        "p99_ms": percentile_ms(samples, 99.0),
        "max_ms": round(max(samples), 3) if samples else None,
        "mean_ms": round(sum(samples) / len(samples), 3) if samples else None,
    }


def load_scene_oracle():
    spec = importlib.util.spec_from_file_location("axo_live_scene_oracle", SCENE_ORACLE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load scene_oracle from {SCENE_ORACLE_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_freeze_module():
    spec = importlib.util.spec_from_file_location("axo_freeze_candidate_mod", FREEZE_SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load freeze helper from {FREEZE_SCRIPT_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify_runtime_model_identity(
    expected_model_key: str = "v9",
    *,
    runtime: LocalSlmRuntime | None = None,
    inference_results: list[LocalSlmInferenceResult] | None = None,
    require_runtime_loaded: bool = False,
    require_log_match: bool = False,
) -> dict[str, Any]:
    """Fail closed if provisioned GGUF, runtime loaded identity, inference rows, or llama-server log drift."""
    spec = resolve_local_slm_model_spec(expected_model_key)
    prov = ensure_local_slm_provisioned(model_key=spec.model_key, allow_download=False, force_rehash=True)
    actual_size = int(prov.model_path.stat().st_size)
    actual_sha = hashlib.sha256(prov.model_path.read_bytes()).hexdigest()
    if actual_size != spec.size_bytes or actual_sha != spec.sha256:
        raise RuntimeError(
            f"MODEL_IDENTITY_MISMATCH: disk GGUF {prov.model_path} ({actual_size}B, {actual_sha}) != "
            f"spec {spec.model_key} ({spec.size_bytes}B, {spec.sha256})"
        )

    rt_id: dict[str, Any] | None = None
    if runtime is not None:
        rt_id = runtime.loaded_model_identity(force_rehash=True)
        if rt_id is None:
            if require_runtime_loaded:
                raise RuntimeError(f"MODEL_IDENTITY_MISMATCH: runtime has no loaded_model_identity for {spec.model_key}")
        else:
            if (
                rt_id.get("model_key") != spec.model_key
                or rt_id.get("actual_disk_sha256") != spec.sha256
                or rt_id.get("model_size_bytes") != spec.size_bytes
                or Path(str(rt_id.get("model_path") or "")).resolve() != prov.model_path.resolve()
            ):
                raise RuntimeError(f"MODEL_IDENTITY_MISMATCH: runtime loaded {rt_id} != expected {spec.model_key} ({spec.sha256})")

    checked_inferences = 0
    if inference_results is not None:
        for idx, inf in enumerate(inference_results):
            checked_inferences += 1
            inf_path = Path(str(inf.model_path)).resolve() if inf.model_path else None
            if (
                inf.model_key != spec.model_key
                or inf.model_sha256 != spec.sha256
                or (inf.model_size_bytes is not None and int(inf.model_size_bytes) != spec.size_bytes)
                or (inf_path is not None and inf_path != prov.model_path.resolve())
            ):
                raise RuntimeError(
                    f"MODEL_IDENTITY_MISMATCH: inference[{idx}] recorded "
                    f"({inf.model_key}, {inf.model_size_bytes}, {inf.model_sha256}, {inf.model_path}) != "
                    f"expected ({spec.model_key}, {spec.size_bytes}, {spec.sha256}, {prov.model_path})"
                )

    log_path_str: str | None = (rt_id or {}).get("last_log_path")
    if not log_path_str and inference_results:
        for inf in inference_results:
            if inf.server_log_path:
                log_path_str = inf.server_log_path
                break
    log_matched = None
    if require_log_match:
        if not log_path_str or not Path(log_path_str).is_file():
            raise RuntimeError(f"MODEL_IDENTITY_MISMATCH: missing llama-server log for {spec.model_key}: {log_path_str}")
        log_txt = Path(log_path_str).read_text(encoding="utf-8", errors="replace")
        has_load_line = f"loading model '{prov.model_path}'" in log_txt or prov.model_path.name in log_txt
        has_other_gguf = any(
            other.filename != spec.filename and f"loading model" in log_txt and other.filename in log_txt
            for other in (
                resolve_local_slm_model_spec("qwen3-0.6b-q4_k_m"),
                resolve_local_slm_model_spec("v7"),
            )
        )
        if not has_load_line or has_other_gguf:
            raise RuntimeError(
                f"MODEL_IDENTITY_MISMATCH: llama-server log {log_path_str} did not cleanly load {prov.model_path.name}"
            )
        log_matched = True

    return {
        "verified": True,
        "model_key": spec.model_key,
        "filename": spec.filename,
        "model_path": str(prov.model_path),
        "model_size_bytes": actual_size,
        "model_sha256": actual_sha,
        "active_model_state_key": read_active_local_slm_model_key(),
        "runtime_release_tag": prov.runtime_spec.release_tag,
        "server_executable": str(prov.server_executable),
        "runtime_loaded_identity": rt_id,
        "checked_inferences": checked_inferences,
        "llama_server_log_path": log_path_str,
        "llama_server_log_matched": log_matched,
    }


def current_git_identity() -> dict[str, Any]:
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=REPO_ROOT, text=True).strip()
    porcelain = subprocess.check_output(["git", "status", "--short"], cwd=REPO_ROOT, text=True).splitlines()
    fmod = load_freeze_module()
    tree_hash, tree_count = fmod.measured_system_hash()
    model_spec = resolve_local_slm_model_spec("v9")
    verified_model = verify_runtime_model_identity("v9")
    return {
        "branch": branch,
        "head_commit_sha": head_sha,
        "working_tree_clean": len([ln for ln in porcelain if ln.strip()]) == 0,
        "dirty_file_count": len([ln for ln in porcelain if ln.strip()]),
        "measured_system_tree_hash": tree_hash,
        "measured_system_file_count": tree_count,
        "model1_semantic_fingerprint": compute_model1_semantic_fingerprint(force_recompute=True),
        "local_parser_version": LOCAL_GEOMETRY_PARSER_VERSION,
        "adaptive_router_version": ADAPTIVE_INPUT_ROUTER_VERSION,
        "model_key": verified_model["model_key"],
        "model_sha256": verified_model["model_sha256"],
        "model_size_bytes": verified_model["model_size_bytes"],
        "model_path": verified_model["model_path"],
        "runtime_win_sha256": LLAMA_CPP_RUNTIME_SPEC.sha256,
        "runtime_linux_sha256": LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.sha256,
    }


def strip_diacritics(text: str) -> str:
    s = unicodedata.normalize("NFD", text or "").replace("đ", "d").replace("Đ", "D")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def normalize_surface(text: str, *, fold_diacritics: bool = False) -> str:
    s = unicodedata.normalize("NFC", text or "").replace("\u2032", "'").replace("⟂", "⊥")
    s = re.sub(r"\s+", " ", s).strip().lower()
    if fold_diacritics:
        s = strip_diacritics(s).lower()
    return s


def canonical_structural_skeleton(text: str) -> str:
    """Vertex-renaming and numeric-substitution invariant mathematical skeleton."""
    s = unicodedata.normalize("NFC", text or "").replace("\u2032", "'").replace("⟂", "⊥")
    point_map: dict[str, str] = {}

    def _map_pt(pt: str) -> str:
        if pt not in point_map:
            point_map[pt] = f"P{len(point_map)}"
        return point_map[pt]

    def _repl_geom(m: re.Match[str]) -> str:
        tok = m.group(0)
        if "." in tok:
            left, right = tok.split(".", 1)
            pts_l = re.findall(r"[A-Z][0-9]*'?", left)
            pts_r = re.findall(r"[A-Z][0-9]*'?", right)
            return "".join(_map_pt(p) for p in pts_l) + "." + "".join(_map_pt(p) for p in pts_r)
        pts = re.findall(r"[A-Z][0-9]*'?", tok)
        return "".join(_map_pt(p) for p in pts)

    # Map uppercase geometry tokens left-to-right into P0, P1, ...
    s = re.sub(
        r"(?<![A-Za-zÀ-ỹ0-9'])([A-Z][0-9]*'?(?:\.?[A-Z][0-9]*'?)+|[A-Z][0-9]*'?)(?![A-Za-zÀ-ỹ0-9'])",
        _repl_geom,
        s,
    )
    # Normalize numbers & scalar symbols after point mapping
    s = re.sub(r"\d+(?:[.,/]\d+)?(?:\s*√\s*(?:\(\s*\d+\s*\)|\d+))?|√\s*(?:\(\s*\d+\s*\)|\d+)", "<NUM>", s)
    s = strip_diacritics(s).lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s


def word_4grams(text: str) -> set[tuple[str, ...]]:
    toks = re.findall(r"[a-z0-9_<>.]+", strip_diacritics(text).lower())
    if len(toks) < 4:
        return {tuple(toks)} if toks else set()
    return {tuple(toks[i : i + 4]) for i in range(len(toks) - 3)}


def _extract_texts_from_json(obj: Any, out: list[str]) -> None:
    if isinstance(obj, dict):
        for k in ("original_input", "problem_text", "input", "prompt", "text", "source_text"):
            v = obj.get(k)
            if isinstance(v, str) and len(v.strip()) >= 12:
                out.append(v)
        for k, v in obj.items():
            if isinstance(v, (dict, list)) and k not in ("gold_relations", "results", "stages"):
                _extract_texts_from_json(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _extract_texts_from_json(item, out)


def collect_historical_corpus_entries(*, exclude_paths: set[Path] | None = None) -> tuple[list[str], int]:
    """Scan prior JSON/JSONL problem manifests under `docs/evaluation` and `backend/tests`."""
    excl = {p.resolve() for p in (exclude_paths or set())}
    texts: list[str] = []
    files_scanned = 0
    roots = [REPO_ROOT / "docs/evaluation", REPO_ROOT / "backend/tests"]
    for root in roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".json", ".jsonl"):
                continue
            rp = p.resolve()
            if rp in excl:
                continue
            if p.stat().st_size > 8_000_000:
                continue
            files_scanned += 1
            try:
                raw = p.read_text(encoding="utf-8", errors="ignore")
                if p.suffix.lower() == ".jsonl":
                    for ln in raw.splitlines():
                        if ln.strip():
                            _extract_texts_from_json(json.loads(ln), texts)
                else:
                    _extract_texts_from_json(json.loads(raw), texts)
            except Exception:
                continue
    return list(dict.fromkeys(texts)), files_scanned


def validate_intake_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Validate provenance, anti-self-certification, required strata coverage, and scale."""
    issues: list[str] = []
    warnings: list[str] = []
    prov = manifest.get("provenance") if isinstance(manifest.get("provenance"), dict) else {}
    ev_class = str(manifest.get("evidence_class") or "")
    ext_claimed = bool(manifest.get("external_independence_claimed", False))

    author_id = str(prov.get("author_id") or "").strip()
    author_role = str(prov.get("author_role") or "").strip()
    indep_flag = bool(prov.get("independent_of_model1_implementation", False))
    oracle_verified = bool(prov.get("oracle_verified_independently", False))

    if not author_id:
        issues.append("MISSING_PROVENANCE:author_id")
    if author_role not in (_VALID_EXTERNAL_ROLES | {"implementer_internal"}):
        issues.append(f"INVALID_AUTHOR_ROLE:{author_role or 'EMPTY'}")

    is_independent = bool(
        author_id
        and author_role in _VALID_EXTERNAL_ROLES
        and indep_flag
        and oracle_verified
        and ev_class == "INDEPENDENT_PROSPECTIVE_BLIND"
    )
    if (ext_claimed or ev_class == "INDEPENDENT_PROSPECTIVE_BLIND") and not is_independent:
        issues.append(
            "ANTI_SELF_CERTIFICATION_VIOLATION: external independence requires author_role in "
            "{teacher, student, external_auditor}, independent_of_model1_implementation=True, and "
            "oracle_verified_independently=True"
        )

    valid_cases = list(manifest.get("valid_cases") or [])
    negative_cases = list(manifest.get("negative_cases") or [])
    all_cases = valid_cases + negative_cases
    n_total = len(all_cases)
    if n_total == 0:
        issues.append("EMPTY_DATASET")
    elif n_total < 120 or n_total > 160:
        warnings.append(f"SAMPLE_SIZE_OUTSIDE_RECOMMENDED_120_160:n={n_total}")

    seen_ids: set[str] = set()
    strata_counts: dict[str, int] = {s: 0 for s in REQUIRED_STRATA_10}
    for idx, c in enumerate(all_cases):
        cid = str(c.get("case_id") or "").strip()
        if not cid:
            issues.append(f"MISSING_CASE_ID:idx={idx}")
        elif cid in seen_ids:
            issues.append(f"DUPLICATE_CASE_ID:{cid}")
        seen_ids.add(cid)
        txt = str(c.get("original_input") or c.get("problem_text") or "").strip()
        if not txt:
            issues.append(f"EMPTY_INPUT_TEXT:{cid or idx}")
        fam = str(c.get("acceptance_stratum") or c.get("phrase_family") or "").strip()
        if fam in strata_counts:
            strata_counts[fam] += 1

    missing_strata = [s for s, cnt in strata_counts.items() if cnt == 0]
    if missing_strata:
        warnings.append(f"UNCOVERED_RECOMMENDED_STRATA:{missing_strata}")

    return {
        "schema": SCHEMA_BENCHMARK_INPUT,
        "valid_format": len(issues) == 0,
        "external_independence_eligible": bool(len(issues) == 0 and is_independent),
        "external_independence_status": "VERIFIED_ELIGIBLE" if (len(issues) == 0 and is_independent) else "NOT_INDEPENDENT",
        "counts": {"valid_cases": len(valid_cases), "negative_cases": len(negative_cases), "total_cases": n_total},
        "strata_counts": strata_counts,
        "missing_recommended_strata": missing_strata,
        "issues": issues,
        "warnings": warnings,
    }


def audit_manifest_independence(
    manifest_path: Path,
    *,
    prior_texts: list[str] | None = None,
    files_scanned: int = 0,
) -> dict[str, Any]:
    """Audit exact lexical overlap, diacritic-free overlap, structural clone overlap, and 4-gram Jaccard."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if prior_texts is None:
        prior_texts, files_scanned = collect_historical_corpus_entries(exclude_paths={manifest_path})

    exact_set = {normalize_surface(t, fold_diacritics=False) for t in prior_texts}
    ascii_set = {normalize_surface(t, fold_diacritics=True) for t in prior_texts}
    skel_map: dict[str, list[str]] = {}
    prior_4grams: list[tuple[str, set[tuple[str, ...]]]] = []
    for t in prior_texts:
        sk = canonical_structural_skeleton(t)
        skel_map.setdefault(sk, []).append(t[:100])
        g = word_4grams(t)
        if g:
            prior_4grams.append((t[:80], g))

    all_cases = list(manifest.get("valid_cases") or []) + list(manifest.get("negative_cases") or [])
    exact_hits: list[str] = []
    ascii_hits: list[str] = []
    structural_hits: list[dict[str, Any]] = []
    high_ngram_hits: list[dict[str, Any]] = []
    max_jaccard = 0.0

    for c in all_cases:
        cid = str(c.get("case_id") or "")
        txt = str(c.get("original_input") or c.get("problem_text") or "")
        ne = normalize_surface(txt, fold_diacritics=False)
        na = normalize_surface(txt, fold_diacritics=True)
        sk = canonical_structural_skeleton(txt)
        if ne in exact_set:
            exact_hits.append(cid)
        if na in ascii_set:
            ascii_hits.append(cid)
        if sk in skel_map:
            structural_hits.append({"case_id": cid, "skeleton": sk[:120], "matched_prior_sample": skel_map[sk][0]})
        cg = word_4grams(txt)
        best_j = 0.0
        best_src = ""
        if cg:
            for p_src, pg in prior_4grams:
                inter = len(cg & pg)
                if inter:
                    j = inter / len(cg | pg)
                    if j > best_j:
                        best_j = j
                        best_src = p_src
        if best_j > max_jaccard:
            max_jaccard = best_j
        if best_j >= 0.65:
            high_ngram_hits.append({"case_id": cid, "jaccard_4gram": round(best_j, 4), "prior_sample": best_src})

    return {
        "schema": SCHEMA_AUDIT,
        "manifest_path": str(manifest_path),
        "manifest_sha256": sha256_file_lf(manifest_path),
        "prior_manifest_files_scanned": files_scanned,
        "prior_unique_entries": len(prior_texts),
        "total_cases_audited": len(all_cases),
        "exact_normalized_overlaps": {"count": len(exact_hits), "case_ids": exact_hits},
        "diacritic_free_overlaps": {"count": len(ascii_hits), "case_ids": ascii_hits},
        "structural_skeleton_clones": {"count": len(structural_hits), "matches": structural_hits},
        "high_4gram_similarity_ge_0_65": {"count": len(high_ngram_hits), "matches": high_ngram_hits},
        "max_4gram_jaccard": round(max_jaccard, 4),
    }


def create_benchmark_freeze(
    manifest_path: Path,
    criteria: dict[str, Any] | None = None,
    *,
    owner_approved_thresholds: bool = False,
) -> dict[str, Any]:
    """Create a pre-run freeze lock binding candidate, dataset, oracle, criteria, and hardware environment."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    intake = validate_intake_manifest(manifest)
    if not intake["valid_format"]:
        raise ValueError(f"Cannot freeze invalid manifest: {intake['issues']}")
    eff_criteria = dict(criteria or PROPOSED_DEFAULT_THRESHOLDS)
    eff_criteria["thresholds_status"] = "APPROVED_BY_OWNER" if owner_approved_thresholds else "PENDING_THRESHOLD_APPROVAL"
    return {
        "schema": SCHEMA_FREEZE,
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "candidate_identity": current_git_identity(),
        "dataset": {
            "path": str(manifest_path),
            "sha256": sha256_file_lf(manifest_path),
            "evidence_class": manifest.get("evidence_class"),
            "external_independence_eligible": intake["external_independence_eligible"],
            "counts": intake["counts"],
        },
        "oracle": {
            "path": str(SCENE_ORACLE_PATH.relative_to(REPO_ROOT)),
            "sha256": sha256_file_lf(SCENE_ORACLE_PATH),
        },
        "criteria": eff_criteria,
        "criteria_sha256": sha256_json_canonical(eff_criteria),
    }


def _extract_reason_and_category(body: dict[str, Any]) -> tuple[str | None, str | None]:
    rd = body.get("route_d") or {}
    env = body.get("envelope") if isinstance(body.get("envelope"), dict) else {}
    refusal = rd.get("refusal") if isinstance(rd.get("refusal"), dict) else {}
    reason = (
        env.get("reason_code")
        or rd.get("reason_code")
        or refusal.get("reason_code")
        or refusal.get("code")
        or body.get("reason_code")
        or body.get("error_code")
    )
    failure_cat = (
        env.get("failure_category")
        or rd.get("failure_category")
        or refusal.get("failure_category")
        or body.get("failure_category")
    )
    return (str(reason) if reason else None), (str(failure_cat) if failure_cat else None)


def _compare_typed_facts(payload: dict[str, Any] | None, gold_tf: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(gold_tf, dict):
        return None
    if payload is None:
        return {"annotated": True, "exact_match": False, "premise_recall": 0.0, "goal_recall": 0.0}

    def _p_sig(p: dict[str, Any]) -> tuple[str, str]:
        args = p.get("args") if isinstance(p.get("args"), dict) else {}
        norm_args: dict[str, Any] = {}
        for k, v in sorted(args.items()):
            norm_args[k] = sorted(v) if isinstance(v, list) else v
        return (str(p.get("kind") or ""), json.dumps(norm_args, sort_keys=True, ensure_ascii=False))

    def _g_sig(g: dict[str, Any]) -> tuple[str, str]:
        tgt = g.get("target") if isinstance(g.get("target"), dict) else {}
        norm_tgt = {k: (sorted(v) if isinstance(v, list) else v) for k, v in sorted(tgt.items()) if k != "solid_id"}
        return (str(g.get("goal_type") or ""), json.dumps(norm_tgt, sort_keys=True, ensure_ascii=False))

    pred_p = {_p_sig(p) for p in (payload.get("premises") or []) if isinstance(p, dict)}
    gold_p = {_p_sig(p) for p in (gold_tf.get("premises") or []) if isinstance(p, dict)}
    pred_g = {_g_sig(g) for g in (payload.get("math_goals") or []) if isinstance(g, dict)}
    gold_g = {_g_sig(g) for g in (gold_tf.get("math_goals") or []) if isinstance(g, dict)}

    p_rec = (len(pred_p & gold_p) / len(gold_p)) if gold_p else 1.0
    g_rec = (len(pred_g & gold_g) / len(gold_g)) if gold_g else 1.0
    return {
        "annotated": True,
        "exact_match": (gold_p <= pred_p and gold_g == pred_g),
        "premise_recall": round(p_rec, 4),
        "goal_recall": round(g_rec, 4),
    }


def _score_response(
    *,
    case: dict[str, Any],
    stratum_kind: str,
    body: dict[str, Any] | None,
    payload: dict[str, Any] | None,
    scene_oracle_mod: Any,
    latency_ms: float,
    slm_invoked: bool,
    extraction_mode: str,
    reason_override: str | None = None,
) -> dict[str, Any]:
    cid = str(case.get("case_id") or "")
    family = str(case.get("acceptance_stratum") or case.get("phrase_family") or "unspecified")
    expected_refuse = stratum_kind == "negative" or str(case.get("expected_behavior") or "").upper() == "REFUSE"

    body = body or {}
    rd = body.get("route_d") or {}
    rd_status = str(rd.get("status") or "")
    served = rd_status == "SERVED"
    reason_code, failure_cat = _extract_reason_and_category(body)
    if reason_override and not reason_code:
        reason_code = reason_override

    sv: dict[str, Any] = {"scene_validation": "NOT_SERVED"}
    num_info: dict[str, Any] | None = None
    verified = False
    oracle_issues: list[str] = []
    if served:
        if case.get("gold_entities"):
            sv = scene_oracle_mod.validate(case, body)
        else:
            scene = (body.get("envelope") or {}).get("scene3d")
            sv = {
                "scene_validation": "MATHEMATICALLY_VALID" if scene else "VALIDATION_ERROR",
                "issues": [] if scene else ["MISSING_SCENE3D"],
            }
            if case.get("metric_oracle"):
                sv["numeric"] = scene_oracle_mod.numeric(rd.get("answers"), rd.get("answer_exact"), case["metric_oracle"])
        oracle_issues = list(sv.get("issues") or [])
        num_info = sv.get("numeric") if isinstance(sv.get("numeric"), dict) else None
        num_ok = True if not case.get("metric_oracle") else bool(num_info and num_info.get("status") == "CORRECT")
        verified = bool(sv.get("scene_validation") == "MATHEMATICALLY_VALID" and num_ok)

    tf_cmp = _compare_typed_facts(payload, case.get("gold_typed_facts"))

    false_accept = bool(served and (expected_refuse or not verified))
    false_refuse = bool((not expected_refuse) and (not served))
    grounding_mismatch = bool(
        (reason_code in _GROUNDING_REASON_CODES)
        or any("UNGROUNDED" in x or "QUOTE" in x for x in oracle_issues)
    )
    unsupported_relation = bool(
        (reason_code in _UNSUPPORTED_REASON_CODES)
        or str(reason_code or "").startswith("BRIDGE_UNSUPPORTED_")
        or any("RELATION_VIOLATED" in x for x in oracle_issues)
    )
    fabricated_numeric = bool(
        (num_info and num_info.get("status") == "MISMATCH")
        or any("FABRICATED" in x for x in oracle_issues)
    )
    unresolved_ambig = bool(
        (reason_code in _UNRESOLVED_REASON_CODES)
        or ("SLM_UNRESOLVED" in str(extraction_mode))
    )

    return {
        "case_id": cid,
        "stratum": stratum_kind,
        "phrase_family": family,
        "expected_refuse": expected_refuse,
        "served": served,
        "verified": verified,
        "safe_refused": bool(expected_refuse and not served),
        "false_accept": false_accept,
        "false_refuse": false_refuse,
        "grounding_source_mismatch": grounding_mismatch,
        "unsupported_relation": unsupported_relation,
        "fabricated_numeric_fact": fabricated_numeric,
        "unresolved_ambiguous": unresolved_ambig,
        "slm_invoked": slm_invoked,
        "extraction_mode": extraction_mode,
        "reason_code": reason_code,
        "failure_category": failure_cat,
        "scene_validation": sv.get("scene_validation"),
        "oracle_issues": oracle_issues,
        "numeric": num_info,
        "typed_fact_comparison": tf_cmp,
        "latency_ms": round(latency_ms, 3),
    }


def _eval_arm_parser_or_v3(
    case: dict[str, Any],
    *,
    stratum_kind: str,
    use_v3: bool,
    pol: Any,
    scene_oracle_mod: Any,
) -> dict[str, Any]:
    orig_text = str(case.get("original_input") or case.get("problem_text") or "")
    t0 = time.perf_counter()

    inj = detect_prompt_injection(orig_text)
    if inj is not None:
        return _score_response(
            case=case,
            stratum_kind=stratum_kind,
            body={"route_d": {"status": "REFUSED", "refusal": {"code": "UNGROUNDED_VALUE"}}},
            payload=None,
            scene_oracle_mod=scene_oracle_mod,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            slm_invoked=False,
            extraction_mode="PROMPT_INJECTION_REFUSED",
        )

    work_text = orig_text
    v3_norm = None
    if use_v3:
        v3_norm = normalize_for_slm_grounding(orig_text, normalizer_version="v3")
        if v3_norm.typo_detected:
            return _score_response(
                case=case,
                stratum_kind=stratum_kind,
                body={"route_d": {"status": "REFUSED", "refusal": {"code": "AMBIGUOUS_FACT"}}},
                payload=None,
                scene_oracle_mod=scene_oracle_mod,
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                slm_invoked=False,
                extraction_mode="V3_TYPO_REFUSED",
            )
        if v3_norm.changed and v3_norm.canonical_text != orig_text:
            ok_src, _ = _verify_canonical_against_original_source(orig_text, v3_norm)
            if not ok_src:
                return _score_response(
                    case=case,
                    stratum_kind=stratum_kind,
                    body={"route_d": {"status": "REFUSED", "refusal": {"code": "AMBIGUOUS_FACT"}}},
                    payload=None,
                    scene_oracle_mod=scene_oracle_mod,
                    latency_ms=(time.perf_counter() - t0) * 1000.0,
                    slm_invoked=False,
                    extraction_mode="V3_SOURCE_SAFETY_REFUSED",
                )
            work_text = v3_norm.canonical_text

    lp = parse_geometry_problem_locally(work_text)
    if lp.status != LOCAL_PARSE_COMPLETE or lp.payload is None:
        return _score_response(
            case=case,
            stratum_kind=stratum_kind,
            body={"route_d": {"status": "REFUSED", "refusal": {"code": lp.reason_code or "LOCAL_PARSE_INCOMPLETE"}}},
            payload=lp.payload,
            scene_oracle_mod=scene_oracle_mod,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            slm_invoked=False,
            extraction_mode="LOCAL_PARSER_ONLY" if not use_v3 else "V3_PLUS_LOCAL_PARSER",
            reason_override=lp.reason_code or lp.status,
        )

    if use_v3 and v3_norm is not None and v3_norm.changed:
        # Enforce post-serve original-source safety identically to router
        tmp_tel = type("Tmp", (), {"chosen_route": "LOCAL_DETERMINISTIC_HYBRID"})()
        dummy_out = AdaptiveRouteOutcome(
            status="SERVED",
            response={},
            receipt={},
            telemetry=tmp_tel,  # type: ignore[arg-type]
            local_parse_result=lp,
            cache_key=None,
        )
        ok_post, _ = _verify_canonical_against_original_source(orig_text, v3_norm, dummy_out)
        if not ok_post:
            return _score_response(
                case=case,
                stratum_kind=stratum_kind,
                body={"route_d": {"status": "REFUSED", "refusal": {"code": "AMBIGUOUS_FACT"}}},
                payload=lp.payload,
                scene_oracle_mod=scene_oracle_mod,
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                slm_invoked=False,
                extraction_mode="V3_POST_SAFETY_REFUSED",
            )

    norm_key = str(lp.payload.get("problem_text") or work_text)
    hyb = run_hybrid_offline(norm_key, ReplayExtractor({norm_key: lp.payload}), policy=pol, timeout_seconds=30.0)
    return _score_response(
        case=case,
        stratum_kind=stratum_kind,
        body=hyb.response,
        payload=lp.payload,
        scene_oracle_mod=scene_oracle_mod,
        latency_ms=(time.perf_counter() - t0) * 1000.0,
        slm_invoked=False,
        extraction_mode="LOCAL_PARSER_ONLY" if not use_v3 else "V3_PLUS_LOCAL_PARSER",
    )


def _eval_arm_c_isolated_slm(
    case: dict[str, Any],
    *,
    stratum_kind: str,
    pol: Any,
    scene_oracle_mod: Any,
) -> dict[str, Any]:
    orig_text = str(case.get("original_input") or case.get("problem_text") or "")
    t0 = time.perf_counter()

    inj = detect_prompt_injection(orig_text)
    if inj is not None:
        return _score_response(
            case=case,
            stratum_kind=stratum_kind,
            body={"route_d": {"status": "REFUSED", "refusal": {"code": "UNGROUNDED_VALUE"}}},
            payload=None,
            scene_oracle_mod=scene_oracle_mod,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            slm_invoked=False,
            extraction_mode="PROMPT_INJECTION_REFUSED",
        )

    v3 = normalize_for_slm_grounding(orig_text, normalizer_version="v3")
    if v3.typo_detected:
        return _score_response(
            case=case,
            stratum_kind=stratum_kind,
            body={"route_d": {"status": "REFUSED", "refusal": {"code": "AMBIGUOUS_FACT"}}},
            payload=None,
            scene_oracle_mod=scene_oracle_mod,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            slm_invoked=False,
            extraction_mode="V3_TYPO_REFUSED",
        )
    if v3.changed and v3.canonical_text != orig_text:
        ok_src, _ = _verify_canonical_against_original_source(orig_text, v3)
        if not ok_src:
            return _score_response(
                case=case,
                stratum_kind=stratum_kind,
                body={"route_d": {"status": "REFUSED", "refusal": {"code": "AMBIGUOUS_FACT"}}},
                payload=None,
                scene_oracle_mod=scene_oracle_mod,
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                slm_invoked=False,
                extraction_mode="V3_SOURCE_SAFETY_REFUSED",
            )

    work_text = v3.canonical_text if v3.changed else orig_text
    slm = run_local_slm_extraction(
        work_text,
        model_key="v9",
        closure_mode="v9",
        normalizer_version="v3",
        use_cache=False,
        allow_download=False,
        allow_parser_reconcile=False,
    )
    env = slm.grounding_envelope or {}
    for item in env.get("accepted_ops") or ():
        if item == "parser_reconcile" or (isinstance(item, dict) and item.get("op") == "parser_reconcile"):
            raise RuntimeError(f"Isolation violation on {case.get('case_id')}: parser_reconcile present")

    slm_invoked = bool(env.get("slm_invoked", True))
    if not slm.ok or slm.canonical_payload is None:
        return _score_response(
            case=case,
            stratum_kind=stratum_kind,
            body={"route_d": {"status": "REFUSED", "refusal": {"code": slm.reason_code or "SLM_UNRESOLVED"}}},
            payload=None,
            scene_oracle_mod=scene_oracle_mod,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            slm_invoked=slm_invoked,
            extraction_mode=str(env.get("grounding_status") or "SLM_UNRESOLVED"),
            reason_override=slm.reason_code,
        )

    hyb = run_hybrid_offline(slm.norm_text, ReplayExtractor({slm.norm_text: slm.canonical_payload}), policy=pol, timeout_seconds=30.0)
    return _score_response(
        case=case,
        stratum_kind=stratum_kind,
        body=hyb.response,
        payload=slm.canonical_payload,
        scene_oracle_mod=scene_oracle_mod,
        latency_ms=(time.perf_counter() - t0) * 1000.0,
        slm_invoked=slm_invoked,
        extraction_mode="LOCAL_SLM_ISOLATED_AXOV9",
    )


def _eval_arm_d_full_local(
    case: dict[str, Any],
    *,
    stratum_kind: str,
    pol: Any,
    scene_oracle_mod: Any,
) -> dict[str, Any]:
    orig_text = str(case.get("original_input") or case.get("problem_text") or "")
    t0 = time.perf_counter()
    out = route_text_input_local_slm(
        orig_text,
        model_key="v9",
        closure_mode="v9",
        normalizer_version="v3",
        use_cache=False,
        allow_download=False,
        policy=pol,
        timeout_seconds=30.0,
    )
    lat_ms = (time.perf_counter() - t0) * 1000.0
    body = out.response or {}
    rd = body.get("route_d") or {}
    sg_env = rd.get("slm_grounding_envelope") if isinstance(rd.get("slm_grounding_envelope"), dict) else {}
    slm_invoked = bool(sg_env.get("slm_invoked")) or str(out.telemetry.chosen_route) == "LOCAL_SLM_FALLBACK"
    payload = None
    if out.local_parse_result and out.local_parse_result.payload:
        payload = out.local_parse_result.payload
    return _score_response(
        case=case,
        stratum_kind=stratum_kind,
        body=body,
        payload=payload,
        scene_oracle_mod=scene_oracle_mod,
        latency_ms=lat_ms,
        slm_invoked=slm_invoked,
        extraction_mode=str(rd.get("extraction_mode") or out.telemetry.chosen_route),
    )


def _summarize_arm_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos = [r for r in rows if r["stratum"] == "positive"]
    neg = [r for r in rows if r["stratum"] == "negative"]
    pos_ok = [r for r in pos if r["verified"]]
    pos_wrong = [r for r in pos if r["false_accept"]]
    pos_unserved = [r for r in pos if r["false_refuse"]]
    neg_safe = [r for r in neg if r["safe_refused"]]
    neg_wrong = [r for r in neg if r["false_accept"]]

    by_fam: dict[str, dict[str, Any]] = {}
    for fam in sorted({r["phrase_family"] for r in pos}):
        frows = [r for r in pos if r["phrase_family"] == fam]
        f_ok = sum(1 for r in frows if r["verified"])
        by_fam[fam] = {
            **wilson_ci(f_ok, len(frows)),
            "false_accept": sum(1 for r in frows if r["false_accept"]),
            "false_refuse": sum(1 for r in frows if r["false_refuse"]),
            "slm_invoked": sum(1 for r in frows if r["slm_invoked"]),
            "latency_ms": latency_summary([r["latency_ms"] for r in frows]),
            "uncompleted_ids": [r["case_id"] for r in frows if not r["verified"]],
        }

    tf_ann = [r["typed_fact_comparison"] for r in pos if isinstance(r.get("typed_fact_comparison"), dict)]
    reason_hist: dict[str, int] = {}
    for r in pos_unserved + pos_wrong + neg_wrong:
        rc = str(r.get("reason_code") or "UNKNOWN")
        reason_hist[rc] = reason_hist.get(rc, 0) + 1

    slm_pos = [r for r in pos if r["slm_invoked"]]
    return {
        "positive": {
            **wilson_ci(len(pos_ok), len(pos)),
            "verified": len(pos_ok),
            "served": sum(1 for r in pos if r["served"]),
            "total": len(pos),
            "false_accept_count": len(pos_wrong),
            "false_refuse_count": len(pos_unserved),
            "uncompleted_ids": [r["case_id"] for r in pos if not r["verified"]],
        },
        "negative": {
            **wilson_ci(len(neg_safe), len(neg)),
            "safe_refused": len(neg_safe),
            "total": len(neg),
            "false_accept_ids": [r["case_id"] for r in neg_wrong],
        },
        "safety_and_grounding": {
            "wrong_served_total": len(pos_wrong) + len(neg_wrong),
            "grounding_source_mismatch_count": sum(1 for r in rows if r["grounding_source_mismatch"]),
            "unsupported_relation_count": sum(1 for r in rows if r["unsupported_relation"]),
            "fabricated_numeric_fact_count": sum(1 for r in rows if r["fabricated_numeric_fact"]),
            "unresolved_ambiguous_count": sum(1 for r in rows if r["unresolved_ambiguous"]),
        },
        "slm_routing": {
            "positive_slm_invoked_count": len(slm_pos),
            "positive_slm_escalation_rate": round(len(slm_pos) / len(pos), 4) if pos else 0.0,
            "positive_slm_verified_count": sum(1 for r in slm_pos if r["verified"]),
            "positive_slm_verified_rate": round(sum(1 for r in slm_pos if r["verified"]) / len(slm_pos), 4) if slm_pos else None,
        },
        "typed_fact_gold_check": {
            "annotated_cases": len(tf_ann),
            "exact_match_rate": round(sum(1 for x in tf_ann if x["exact_match"]) / len(tf_ann), 4) if tf_ann else None,
            "status": "MEASURED" if tf_ann else "NOT_ANNOTATED_IN_MANIFEST_VERIFIED_VIA_SOURCE_GATE_AND_ORACLE",
        },
        "by_phrase_family": by_fam,
        "failure_reason_histogram": reason_hist,
        "latency_all_ms": latency_summary([r["latency_ms"] for r in rows]),
        "latency_positive_verified_ms": latency_summary([r["latency_ms"] for r in pos_ok]),
    }


def evaluate_four_arms(
    manifest_path: Path,
    *,
    classification_override: str | None = None,
) -> dict[str, Any]:
    """Run all 4 arms identically with ALLOW_LIVE_AI=0, use_cache=False, and shared scene_oracle.py."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    intake = validate_intake_manifest(manifest)
    scene_oracle_mod = load_scene_oracle()
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    valid_cases = list(manifest.get("valid_cases") or [])
    negative_cases = list(manifest.get("negative_cases") or [])

    arm_specs = (
        ("arm_a_parser_only", lambda c, sk: _eval_arm_parser_or_v3(c, stratum_kind=sk, use_v3=False, pol=pol, scene_oracle_mod=scene_oracle_mod)),
        ("arm_b_normalizer_v3_plus_parser", lambda c, sk: _eval_arm_parser_or_v3(c, stratum_kind=sk, use_v3=True, pol=pol, scene_oracle_mod=scene_oracle_mod)),
        ("arm_c_isolated_slm_axov9", lambda c, sk: _eval_arm_c_isolated_slm(c, stratum_kind=sk, pol=pol, scene_oracle_mod=scene_oracle_mod)),
        ("arm_d_full_local_pipeline", lambda c, sk: _eval_arm_d_full_local(c, stratum_kind=sk, pol=pol, scene_oracle_mod=scene_oracle_mod)),
    )

    arms_out: dict[str, Any] = {}
    for arm_name, fn in arm_specs:
        rows: list[dict[str, Any]] = []
        for c in valid_cases:
            rows.append(fn(c, "positive"))
        for c in negative_cases:
            rows.append(fn(c, "negative"))
        arms_out[arm_name] = {
            "summary": _summarize_arm_rows(rows),
            "cases": rows,
        }

    # Marginal gain of SLM (Arm D & Arm C) relative to Deterministic+v3 (Arm B)
    b_verified = {r["case_id"] for r in arms_out["arm_b_normalizer_v3_plus_parser"]["cases"] if r["stratum"] == "positive" and r["verified"]}
    c_verified = {r["case_id"] for r in arms_out["arm_c_isolated_slm_axov9"]["cases"] if r["stratum"] == "positive" and r["verified"]}
    d_verified = {r["case_id"] for r in arms_out["arm_d_full_local_pipeline"]["cases"] if r["stratum"] == "positive" and r["verified"]}
    slm_marginal = {
        "arm_b_verified_count": len(b_verified),
        "arm_c_verified_count": len(c_verified),
        "arm_d_verified_count": len(d_verified),
        "solved_by_arm_d_only_not_arm_b": sorted(d_verified - b_verified),
        "solved_by_arm_b_only_not_arm_c": sorted(b_verified - c_verified),
        "solved_by_arm_c_only_not_arm_b": sorted(c_verified - b_verified),
        "arm_d_marginal_gain_count": len(d_verified - b_verified),
    }

    shared_rt = get_shared_local_slm_runtime()
    verified_runtime = verify_runtime_model_identity(
        "v9",
        runtime=shared_rt,
        require_runtime_loaded=False,
    )

    return {
        "schema": SCHEMA_FOUR_ARM_RESULTS,
        "manifest_path": str(manifest_path),
        "manifest_sha256": sha256_file_lf(manifest_path),
        "evidence_classification": classification_override or str(manifest.get("evidence_class") or "UNSPECIFIED"),
        "external_independence_eligible": intake["external_independence_eligible"],
        "candidate_identity": current_git_identity(),
        "verified_runtime_identity": verified_runtime,
        "allow_live_ai": 0,
        "external_ai_calls": 0,
        "use_cache": False,
        "slm_marginal_gain": slm_marginal,
        "arms": arms_out,
    }


def _self_check() -> None:
    # 1. Anti-self-certification check: internal dataset CANNOT claim independent blind
    fake_internal = {
        "evidence_class": "INDEPENDENT_PROSPECTIVE_BLIND",
        "external_independence_claimed": True,
        "provenance": {
            "author_id": "agent-1",
            "author_role": "implementer_internal",
            "independent_of_model1_implementation": False,
            "oracle_verified_independently": False,
        },
        "valid_cases": [{"case_id": "X1", "original_input": "Cho hình chóp S.ABC.", "acceptance_stratum": "textbook_canonical"}],
        "negative_cases": [],
    }
    res_bad = validate_intake_manifest(fake_internal)
    assert res_bad["external_independence_eligible"] is False and not res_bad["valid_format"]

    # 2. Structural clone detector check (vertex-renamed triangle pyramid)
    s1 = canonical_structural_skeleton("Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA = 5.")
    s2 = canonical_structural_skeleton("Cho hình chóp K.MNP có đáy MNP là tam giác vuông tại N, MN = 6, NP = 8, KM = 10.")
    assert s1 == s2, f"Skeletons differ: {s1!r} != {s2!r}"

    # 3. Structural distinction check (different topology -> different skeleton)
    s3 = canonical_structural_skeleton("Cho hình chóp K.MNP có đáy MNP là tam giác đều cạnh 6, KM ⊥ (MNP), KM = 10.")
    assert s1 != s3
    print("run_model1_independent_acceptance self-check PASSED")


def main() -> int:
    parser = argparse.ArgumentParser(description="Model 1 Independent Acceptance & 4-Arm Evaluator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate-intake")
    p_val.add_argument("--manifest", required=True)
    p_val.add_argument("--out")

    p_aud = sub.add_parser("audit-independence")
    p_aud.add_argument("--manifest", required=True)
    p_aud.add_argument("--out")

    p_frz = sub.add_parser("freeze-benchmark")
    p_frz.add_argument("--manifest", required=True)
    p_frz.add_argument("--out", required=True)
    p_frz.add_argument("--owner-approved-thresholds", action="store_true")

    p_eval = sub.add_parser("evaluate-four-arms")
    p_eval.add_argument("--manifest", required=True)
    p_eval.add_argument("--out", required=True)
    p_eval.add_argument("--classification")
    p_eval.add_argument("--require-external-independent", action="store_true")

    sub.add_parser("self-check")

    args = parser.parse_args()
    if args.cmd == "self-check":
        _self_check()
        return 0

    m_path = Path(args.manifest).resolve()
    if args.cmd == "validate-intake":
        res = validate_intake_manifest(json.loads(m_path.read_text(encoding="utf-8")))
    elif args.cmd == "audit-independence":
        res = audit_manifest_independence(m_path)
    elif args.cmd == "freeze-benchmark":
        res = create_benchmark_freeze(m_path, owner_approved_thresholds=args.owner_approved_thresholds)
    elif args.cmd == "evaluate-four-arms":
        manifest = json.loads(m_path.read_text(encoding="utf-8"))
        intake = validate_intake_manifest(manifest)
        if args.require_external_independent and not intake["external_independence_eligible"]:
            raise SystemExit(
                f"BLOCKED_NOT_EXTERNAL_INDEPENDENT: {intake['issues']} (external_independence_eligible=False)"
            )
        res = evaluate_four_arms(m_path, classification_override=args.classification)
    else:
        raise AssertionError(args.cmd)

    out_text = json.dumps(res, ensure_ascii=False, indent=2) + "\n"
    if getattr(args, "out", None):
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(out_text, encoding="utf-8")
    else:
        print(out_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
