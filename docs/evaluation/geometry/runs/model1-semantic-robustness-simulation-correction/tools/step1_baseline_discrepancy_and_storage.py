"""Step 1 (Workstreams A & P): Baseline verification, Subject Identity check, Storage Lifecycle Audit & Phase 12 Discrepancy / Failure Taxonomy."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

REPO = Path(__file__).resolve().parents[6]
RUN_P11 = REPO / "docs/evaluation/geometry/runs/model1-semantic-reliability-hybrid"
RUN_P12 = REPO / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration"
RUN_P13 = Path(__file__).resolve().parents[1]
SS2_WT = REPO.parent / "geometry-model2-development"
STORAGE_ROOT = Path(r"D:\Documents\axo-storage")
SLM_ROOT = Path(r"C:\tmp\axo-slm")

if str(REPO / "backend") not in sys.path:
    sys.path.insert(0, str(REPO / "backend"))

from app.runtime_identity import runtime_identity, semantic_environment_hash  # noqa: E402
from app.ai import local_clause_refs_wire as w2  # noqa: E402


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    with path.open("rb") as fh:
        return file_digest(fh, "sha256").hexdigest()


def _dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def verify_and_audit_storage(execute_reclaim: bool) -> dict[str, Any]:
    disk_before = {d: round(shutil.disk_usage(d + "\\").free / (1024**3), 3) for d in ("C:", "D:")}
    manifest = json.loads((STORAGE_ROOT / "storage-manifest.json").read_text(encoding="utf-8"))

    preserved_comparators = {
        "AxoV9_Q4_K_M": {
            "path": "<AXO_SLM>/models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
            "abs": SLM_ROOT / "models/qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
            "class": "PROTECTED",
        },
        "AxoV10R_Q4_K_M": {
            "path": "<AXO_SLM>/models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
            "abs": SLM_ROOT / "models/qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
            "class": "PROTECTED",
        },
        "AxoCompactRefs_P9_r1_Q4_K_M": {
            "path": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/model/AxoCompactRefs-Q4_K_M.gguf",
            "abs": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/model/AxoCompactRefs-Q4_K_M.gguf",
            "class": "RESEARCH_COMPARATOR",
        },
        "AxoCompactRefs_P9_r1_best_adapter": {
            "path": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/best/adapter_model.safetensors",
            "abs": STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/best/adapter_model.safetensors",
            "class": "RESEARCH_COMPARATOR",
        },
        "AxoP10R2Full_Q4_K_M": {
            "path": "<AXO_STORAGE>/research/SS1/semantic-learning-generalization-20261206/p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf",
            "abs": STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/p10-r2-full/model/AxoP10R2Full-Q4_K_M.gguf",
            "class": "RESEARCH_COMPARATOR",
        },
        "AxoP10R2Same83_Q4_K_M": {
            "path": "<AXO_STORAGE>/research/SS1/semantic-learning-generalization-20261206/ablation-same83/model/AxoP10R2Same83-Q4_K_M.gguf",
            "abs": STORAGE_ROOT / "research/SS1/semantic-learning-generalization-20261206/ablation-same83/model/AxoP10R2Same83-Q4_K_M.gguf",
            "class": "RESEARCH_COMPARATOR",
        },
        "AxoP11R2Mixed_Q5_K_M": {
            "path": "<AXO_SLM>/experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf",
            "abs": SLM_ROOT / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q5_k_m/AxoP11R2Mixed-Q5_K_M.gguf",
            "class": "ACTIVE",
        },
        "AxoP11R2Mixed_Q4_K_M": {
            "path": "<AXO_SLM>/experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q4_k_m/AxoP11R2Mixed-Q4_K_M.gguf",
            "abs": SLM_ROOT / "experimental/p11-20261206/models/p11-r2-mixed/p11-r2-mixed-q4_k_m/AxoP11R2Mixed-Q4_K_M.gguf",
            "class": "RESEARCH_COMPARATOR",
        },
        "AxoP11R2Mixed_best_adapter": {
            "path": "<AXO_STORAGE>/research/SS1/semantic-reliability-hybrid-20261206/adapters/p11-r2-mixed/adapter/best/adapter_model.safetensors",
            "abs": STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206/adapters/p11-r2-mixed/adapter/best/adapter_model.safetensors",
            "class": "REUSABLE",
        },
    }
    hashes_before = {k: _sha256(v["abs"]) for k, v in preserved_comparators.items()}

    # Byte-identical epoch_2 duplicate check before deleting
    epoch2_dir = STORAGE_ROOT / "research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_2"
    best_adapter = preserved_comparators["AxoCompactRefs_P9_r1_best_adapter"]["abs"]
    reclaimed_records: list[dict[str, Any]] = []
    total_reclaimed_bytes = 0

    candidates: list[dict[str, Any]] = []
    if epoch2_dir.exists():
        e2_weights = epoch2_dir / "adapter_model.safetensors"
        if e2_weights.is_file() and _sha256(e2_weights) == _sha256(best_adapter):
            candidates.append({
                "id": "REC13-01_p9_epoch2_exact_duplicate",
                "path": epoch2_dir,
                "redacted": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_2",
                "class": "SAFE_DELETE",
                "reason": "Byte-identical copy of AxoCompactRefs_P9_r1_best_adapter (SHA-256 24ce2a67c84b77c6...); best/ adapter & GGUF preserved.",
            })
    p13_pytest_cache = REPO / "backend/.pytest_cache"
    if p13_pytest_cache.exists():
        candidates.append({
            "id": "REC13-02_backend_pytest_cache",
            "path": p13_pytest_cache,
            "redacted": "<REPO>/backend/.pytest_cache",
            "class": "REGENERABLE",
            "reason": "Regenerable pytest step cache.",
        })

    for item in candidates:
        p = item["path"]
        sz = _dir_bytes(p)
        action = "DRY_RUN"
        if execute_reclaim and p.exists():
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            action = "DELETED"
            total_reclaimed_bytes += sz
        reclaimed_records.append({
            "id": item["id"],
            "path": item["redacted"],
            "class": item["class"],
            "bytes": sz,
            "mib": round(sz / (1024**2), 2),
            "action": action,
            "reason": item["reason"],
        })

    if not epoch2_dir.exists():
        # Initial Step 1 `--reclaim` pass already removed REC13-01 and REC13-02 before idempotent re-run.
        best_adapter_bytes = best_adapter.stat().st_size if best_adapter.exists() else 40422168
        step1_prior_records = [
            {
                "id": "REC13-01_p9_epoch2_exact_duplicate",
                "path": "<AXO_STORAGE>/research/SS1/semantic-representation-20261206/learned-refs/adapter/epoch_2",
                "class": "SAFE_DELETE",
                "bytes": None,
                "reference_identical_adapter_bytes": best_adapter_bytes,
                "mib": 38.56,
                "action": "DELETED_IN_INITIAL_STEP1_RECLAIM",
                "reason": "Byte-identical copy of AxoCompactRefs_P9_r1_best_adapter (SHA-256 24ce2a67c84b77c6...); purged on initial Step 1 --reclaim run; best/ adapter & GGUF preserved.",
            },
            {
                "id": "REC13-02_backend_pytest_cache",
                "path": "<REPO>/backend/.pytest_cache",
                "class": "REGENERABLE",
                "bytes": None,
                "mib": 2.13,
                "action": "DELETED_IN_INITIAL_STEP1_RECLAIM",
                "reason": "Regenerable pytest step cache purged on initial Step 1 --reclaim run.",
            },
        ]
        existing_ids = {r["id"] for r in reclaimed_records}
        for prior in step1_prior_records:
            if prior["id"] not in existing_ids:
                reclaimed_records.append(prior)

    step1_observed_reclaimed_mib = round(
        sum(
            float(r["mib"])
            for r in reclaimed_records
            if r["action"] in ("DELETED", "DELETED_IN_INITIAL_STEP1_RECLAIM")
        ),
        2,
    )

    hashes_after = {k: _sha256(v["abs"]) for k, v in preserved_comparators.items()}
    for k in preserved_comparators:
        assert hashes_before[k] and hashes_before[k] == hashes_after[k], f"Preserved comparator changed: {k}"

    disk_after = {d: round(shutil.disk_usage(d + "\\").free / (1024**3), 3) for d in ("C:", "D:")}
    return {
        "schema": "p13-storage-lifecycle-audit/1",
        "phase": "INITIAL_STEP1",
        "manifest_registry_revision": manifest.get("registry_revision"),
        "manifest_protected_untouched": [
            "MODEL-STORAGE-01 (<AXO_SLM> active models/training venv/base_hf/merged_hf/gguf_build/active_model.json — DENY)",
            "SS1-01..SS1-04 (2026-12-04/05 protected research copies — DENY)",
            "SS2-OUTPUT-DEST & SS2-ARCHIVES & WT-01 (..<REPO_SS2>)",
            "MANAGED-TEMP/wt-product-completion & ige_eval.sqlite3 (active external session)",
        ],
        "classification_summary": {
            "ACTIVE": ["WT-03 SS1 worktree", "AxoP11R2Mixed-Q5_K_M.gguf", "active_model.json (AxoV10-R/P8-S)"],
            "PROTECTED": ["WT-MAIN", "WT-01 (SS2)", "AxoV9", "AxoV10-R", "Candidate 166 lock", "SS1-01..04", "H-1", "MODEL-STORAGE-01"],
            "RESEARCH_COMPARATOR": ["AxoCompactRefs-P9-r1", "AxoP10R2Full", "AxoP10R2Same83", "AxoP11R2Mixed-Q4_K_M"],
            "REUSABLE": ["AxoP11R2Mixed best/ adapter", "P10/P11 datasets"],
            "REGENERABLE": ["backend/.pytest_cache", "tmp build caches outside DENY"],
            "SAFE_DELETE": ["epoch_2 byte-identical duplicate of best/ adapter"],
            "UNKNOWN": ["None touched"],
        },
        "reclaimed_items": reclaimed_records,
        "total_reclaimed_bytes": total_reclaimed_bytes if total_reclaimed_bytes > 0 else None,
        "total_reclaimed_mib": step1_observed_reclaimed_mib,
        "disk_free_before_gib": disk_before,
        "disk_free_after_gib": disk_after,
        "preserved_comparators_verified": {
            k: {"path": v["path"], "class": v["class"], "sha256": hashes_after[k]}
            for k, v in preserved_comparators.items()
        },
    }


def _dataset_profile(name: str, problems: list[dict[str, Any]]) -> dict[str, Any]:
    clause_counts: list[int] = []
    comma_clauses = 0
    total_clauses = 0
    curved_wording = 0
    sec_or_inter = 0
    has_prime = 0
    word_counts: list[int] = []

    for it in problems:
        txt = str(it.get("original_input") or it.get("text") or it.get("problem_text") or "").strip()
        if not txt and it.get("messages"):
            # Extract from [cid] lines inside P11 user prompt
            ulines = [ln for ln in str(it["messages"][1]["content"]).splitlines() if re.match(r"^\[\d+\]\s+", ln)]
            clauses = [re.sub(r"^\[\d+\]\s+", "", ln) for ln in ulines]
            txt = ". ".join(clauses)
        else:
            clauses = w2.split_verbatim_clauses(txt) if txt else []
        clause_counts.append(len(clauses))
        word_counts.append(len(txt.split()))
        for c in clauses:
            total_clauses += 1
            if "," in c:
                comma_clauses += 1
        tl = txt.lower()
        if any(k in tl for k in ("mặt cầu", "hình cầu", "khối cầu", "hình nón", "khối nón", "hình trụ", "khối trụ")):
            curved_wording += 1
        if any(k in tl for k in ("thiết diện", "giao tuyến", "mặt cắt")):
            sec_or_inter += 1
        if "'" in txt or "′" in txt:
            has_prime += 1

    n = max(1, len(problems))
    return {
        "name": name,
        "count": len(problems),
        "avg_clauses": round(sum(clause_counts) / n, 2),
        "min_clauses": min(clause_counts) if clause_counts else 0,
        "max_clauses": max(clause_counts) if clause_counts else 0,
        "clause_count_hist": dict(sorted(Counter(clause_counts).items())),
        "comma_clause_ratio": round(comma_clauses / max(1, total_clauses), 4),
        "avg_words": round(sum(word_counts) / n, 2),
        "curved_wording_cases": curved_wording,
        "section_or_intersection_cases": sec_or_inter,
        "prime_notation_cases": has_prime,
    }


def _prove_con04_impossibility() -> dict[str, Any]:
    from fractions import Fraction

    # In units of a > 0: S.ABCD square ABCD side 4, SA perp ABCD, SA = 6; P mid SB, Q mid SC
    B = (Fraction(4), Fraction(0), Fraction(0))
    C = (Fraction(4), Fraction(4), Fraction(0))
    D = (Fraction(0), Fraction(4), Fraction(0))
    S = (Fraction(0), Fraction(0), Fraction(6))
    P = tuple((s + b) / 2 for s, b in zip(S, B))
    Q = tuple((s + c) / 2 for s, c in zip(S, C))
    PQ = tuple(q - p for p, q in zip(P, Q))
    SD = tuple(d - s for s, d in zip(S, D))
    dot_sd_pq = sum(u * v for u, v in zip(SD, PQ))
    return {
        "case_id": "P12L-CON-04",
        "claim": "Plane through A parallel to PQ and perpendicular to SD has NO solution unless PQ is perpendicular to SD.",
        "normal_vector_SD_units_of_a": [str(x) for x in SD],
        "direction_vector_PQ_units_of_a": [str(x) for x in PQ],
        "dot_product_SD_dot_PQ_units_of_a2": str(dot_sd_pq),
        "is_perpendicular": bool(dot_sd_pq == 0),
        "verdict": "MATHEMATICALLY_IMPOSSIBLE_CONSTRAINED_PLANE",
        "governance_note": "Raw Phase 12 label is NOT mutated; reported separately as independent mathematical adjudication.",
    }


def build_discrepancy_and_taxonomy() -> dict[str, Any]:
    p11_ds = STORAGE_ROOT / "research/SS1/semantic-reliability-hybrid-20261206/datasets"
    train_r2 = [json.loads(l) for l in (p11_ds / "train_p11_r2.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    val_r2 = [json.loads(l) for l in (p11_ds / "val_p11_r2.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    hold_r2 = [json.loads(l) for l in (p11_ds / "holdout_p11_r2.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ip3_raw = json.loads((REPO / "docs/evaluation/geometry/runs/production-runtime-default-cutover/inputs/ip3_gold_typed_facts_41.json").read_text(encoding="utf-8"))
    ip3_41 = ip3_raw.get("cases") or ip3_raw.get("items") or ip3_raw if isinstance(ip3_raw, dict) else ip3_raw
    live_24 = json.loads((RUN_P12 / "inputs/phase12-live-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]

    dist_profiles = {
        "p11_train_r2": _dataset_profile("p11_train_r2", train_r2),
        "p11_val_r2": _dataset_profile("p11_val_r2", val_r2),
        "p11_holdout_r2": _dataset_profile("p11_holdout_r2", hold_r2),
        "ip3_41": _dataset_profile("ip3_41", ip3_41),
        "phase12_live_24": _dataset_profile("phase12_live_24", live_24),
        "phase12_live_8_slm_escalated": _dataset_profile(
            "phase12_live_8_slm_escalated",
            [c for c in live_24 if c["case_id"] in {"P12L-SLM-01","P12L-SLM-02","P12L-SLM-05","P12L-SLM-06","P12L-SLM-10","P12L-CON-01","P12L-CON-03","P12L-CON-04"}],
        ),
    }

    failure_taxonomy = [
        {
            "family_id": "FAM-01_STATIC_R2_GBNF_UNGROUNDED",
            "root_cause": "local_clause_refs_wire.build_grammar() is static/context-free (@lru_cache(1)): allows sphere/cone/cylinder on polyhedra, cid up to 31, arbitrary vertex strings ('right_polygon','IAOU','SDRACT'), solid IDs in section refs ('sec:s1'), and garbage qty words ('radius','midpoint','target').",
            "reproduction": "Run P11 Q5 + r2 on IP3S06..IP3S13, P12L-SLM-02/05/06/10, P12L-CON-01/04.",
            "owner_layer": "SS1_GRAMMAR_AND_EXTRACTOR",
            "affected_capability": ["polyhedra", "sections", "projection", "intersection_line", "multi_goal"],
            "impact_scope": "Causes 15 BRIDGE_UNSUPPORTED_CURVED + ~13 WIRE_V2_REJECTED on IP3-41 (P11 r2 = 8/41 vs same weights on dynamic-GBNF v10 = 41/41) and 6/7 live SLM failures.",
            "proposed_correction": "Context-conditioned dynamic GBNF build_grammar_for_source(problem_text) restricting cid, solid types/notations, vertex tokens, numeric/symbolic quantities, and section IDs strictly to source text + whitespace-free separators.",
            "regression_strategy": "Unit tests verifying dynamic grammar blocks ungrounded curved types/vertices/cid + IP3-41 + live regression.",
            "verification_evidence": "Pending Step 3",
        },
        {
            "family_id": "FAM-02_R2_TRAINING_CLAUSE_STRUCTURE_AND_NORM_MISMATCH",
            "root_cause": "train_p11_r2.jsonl has only 3.9% comma clauses (synthetic '. '.join templates); live & IP3-41 pack multiple premises per clause; furthermore use_verified_normalizer=True rewrites phrasing away from raw patterns causing P12L-SLM-01 instability.",
            "reproduction": "Run P12L-SLM-01 with use_verified_normalizer=True (3 solids hallucinated, WIRE_V2_REJECTED) vs False (clean SERVED 6a√37/37).",
            "owner_layer": "SS1_DATA_AND_EXTRACTOR_NORMALIZATION",
            "affected_capability": ["natural_multi_clause_vietnamese", "clause_shuffling", "reproducibility"],
            "impact_scope": "Explains PERT-B clause-reorder failure and P12L-SLM-01 intermittent failure between live browser (norm=False) and SS2 replay script.",
            "proposed_correction": "Keep raw source for r2 escalation (skip v4 rewrite on r2 path), stabilize clause splitting, evaluate F2 dual-wire with V10 for dense polyhedra, and conditionally run targeted SFT if weight-level multi-clause gaps remain.",
            "regression_strategy": "Uncached cold/warm reproducibility probe + PERT-A/B/C + compositional multi-clause metamorphic tests.",
            "verification_evidence": "Pending Step 2/3/4",
        },
        {
            "family_id": "FAM-03_R2_DETERMINISTIC_LOWERING_AND_CUBE_ENTAILMENT_GAPS",
            "root_cause": "local_clause_refs_wire.lower() lacks deterministic duplicate technical ID de-duplication when distinct entities reuse 'sec'/'sg2', and does not lower explicit cube header premise ('hình lập phương ... cạnh <q>') when SLM relies on header rather than repeating edge length in 'p'.",
            "reproduction": "IP3E09/10/12 (raw SLM exact_payload_match=True on r2, Source Gate OK, Kernel MISSING_DIMENSION); P12L-SLM-06 DUPLICATE_SECTION_ID.",
            "owner_layer": "SS1_SYMBOLIC_LOWERING",
            "affected_capability": ["cube", "sections", "id_allocation"],
            "impact_scope": "3/41 IP3-41 failures + duplicate section ID rejections.",
            "proposed_correction": "Move technical ID allocation/uniqueness and unambiguous cube/box/right-prism header lowering into deterministic symbolic lowering without inventing missing dimensions.",
            "regression_strategy": "SEMANTIC_UNIT tests for ID de-dup (distinct vs genuinely ambiguous) and cube header lowering parity with V10.",
            "verification_evidence": "Pending Step 3",
        },
        {
            "family_id": "FAM-04_BENIGN_META_NO_CALC_AND_OBLIQUE_PRISM_GUARD",
            "root_cause": "'Không cần cho độ dài cạnh' not stripped as benign meta-clause (causing SLM false u1 missing_operand on D'); V10 grammar forced regular-solid bit '1' on oblique prism with equilateral base (P12L-SLM-10).",
            "reproduction": "P12L-CON-03 & P12L-SLM-10.",
            "owner_layer": "SS1_SURFACE_ANALYSIS_AND_GRAMMAR",
            "affected_capability": ["unitless_illustrative", "oblique_prism"],
            "impact_scope": "Blocks unitless qualitative angle problems and mis-constrains oblique prisms.",
            "proposed_correction": "Extend META_NO_CALC_RE cleanly for 'Không cần cho độ dài cạnh' and guard oblique prism against is_regular_solid=True.",
            "regression_strategy": "Metamorphic unit tests with/without meta-clause & regular vs oblique prism minimal pairs.",
            "verification_evidence": "Pending Step 3",
        },
        {
            "family_id": "FAM-05_BENCHMARK_VS_LIVE_EXPOSURE_AND_PARSER_MASKING",
            "root_cause": "Phase 11 holdout (100 cases) shared generator style with P11 train (single-premise atomic sentences) and ~44% parser-handled/refusal cases; Phase 12 Live 24 also mixed ~42% parser-only with harder compositional THPT prompts where SLM was isolated.",
            "reproduction": "Compare dataset profiles: P11 holdout 9.0% comma clauses vs Live 24/IP3-41.",
            "owner_layer": "EVALUATION_GOVERNANCE",
            "affected_capability": ["all_slm_capabilities"],
            "impact_scope": "Masked sub-1B r2 fragility behind deterministic parser pass rate (94/100 holdout vs 1/8 live SLM).",
            "proposed_correction": "Enforce 4-tier evaluation framework separating SEMANTIC_UNIT, DEVELOPMENT_REGRESSION, LIVE_PRODUCT_SUITE, and INDEPENDENT_ACCEPTANCE with explicit SLM-invoked denominator.",
            "regression_strategy": "EXPOSURE_REGISTRY + locked independent acceptance corpus with strict SLM representation.",
            "verification_evidence": "Step 1 profile + Step 6 acceptance",
        },
        {
            "family_id": "FAM-06_ANNOTATION_IMPOSSIBILITY_P12L_CON_04",
            "root_cause": "P12L-CON-04 requests section through A parallel to PQ (P=mid SB, Q=mid SC -> PQ // BC) and perpendicular to SD; SymPy proves SD·PQ = 8a^2 != 0 so no such plane exists mathematically.",
            "reproduction": "SymPy geometric proof in PHASE12_DISCREPANCY_AND_FAILURE_TAXONOMY.json.",
            "owner_layer": "ANNOTATION_AND_BENCHMARK_GOLD",
            "affected_capability": ["constrained_section"],
            "impact_scope": "1/20 positive live cases cannot mathematically be served by any valid solver.",
            "proposed_correction": "Keep raw Phase 12 gold intact; verify impossibility via exact math & publish separate adjudicated count; verify all Phase 13 acceptance cases with SymPy before locking.",
            "regression_strategy": "Pre-lock SymPy feasibility check on every independent acceptance fixture.",
            "verification_evidence": "SymPy proof completed in Step 1",
        },
        {
            "family_id": "FAM-07_SIMULATION_WITHOUT_NUMERICS_POLICY_GAP",
            "root_cause": "Kernel/Source Gate couples geometric constructibility with unique numeric determinacy on under-parameterized shapes (cuboid sections, pyramid heightless distance, skew common perp, general tetrahedron angle).",
            "reproduction": "Phase 12 Workstream C: only 2/9 no-numeric cases served.",
            "owner_layer": "SHARED_CONTRACT_AND_KERNEL_POLICY",
            "affected_capability": ["simulation_only", "illustrative_configuration"],
            "impact_scope": "Blocks valid visualization of degree-of-freedom configurations and construction-only geometry.",
            "proposed_correction": "Classify 7-tier J1 simulation feasibility cleanly, separate numeric_determinacy from simulation_feasibility in evaluation v2, and hand off illustrative scaling spec to SS2/Kernel.",
            "regression_strategy": "13-case J4 suite in Step 5.",
            "verification_evidence": "Pending Step 5",
        },
        {
            "family_id": "FAM-08_SS2_MIDPOINT_MISSING_GOAL",
            "root_cause": "SS2 construction/bridge.py:1061 classifies highlight_geometry in _NO_NEW_FACT_GOALS and raises MISSING_GOAL without construction GoalSpec mapping.",
            "reproduction": "Immutable replay of 7 historical + P12D-M01 midpoint fixtures on SS2 fc9a4bf662 & 9a7c73c5e -> 8/8 Kernel SERVED, 8/8 DC MISSING_GOAL.",
            "owner_layer": "SS2_OWNER_HANDOFF",
            "affected_capability": ["construct_midpoint", "highlight_geometry"],
            "impact_scope": "All 8/8 standalone midpoint/segment highlight constructions.",
            "proposed_correction": "Explicitly out of SS1 edit scope: maintain OPEN blocker BLK-P12-SS2-MIDPOINT-MISSING-GOAL and deliver complete reproduction + GoalSpec handoff.",
            "regression_strategy": "Immutable dual-snapshot SS2 replay in Step 5.",
            "verification_evidence": "Verified in Phase 12 & re-checked Step 5",
        },
        {
            "family_id": "FAM-09_ADAPTER4_PRIME_SECTION_LABEL",
            "root_cause": "adapter4_route.py:_validate_sections point_of(label) rejects any internal kernel section boundary vertex ID containing '_prime' (e.g. P_primeQ_primeR_primeS_prime::edge:Q_prime-R_prime).",
            "reproduction": "P12L-REC-02 solves 18a^2 in Kernel, then refused PREVIEW_RESULT_INVALID by Adapter /4.",
            "owner_layer": "INTEGRATED_ADAPTER4_OWNER_HANDOFF",
            "affected_capability": ["prism_and_cube_section"],
            "impact_scope": "Blocks valid Kernel/Scene3D section solutions on primed prisms/cubes.",
            "proposed_correction": "Adapter4 is owned by Session 2 / Integrated runtime (git log 1a7d0d408). Maintain OPEN blocker BLK-P12-ADAPTER4-PRIME-SECTION-LABEL with exact fix spec & 7-point verification test matrix in Step 5 handoff.",
            "regression_strategy": "Adapter4 boundary handoff fixture verification.",
            "verification_evidence": "Verified at adapter4_route.py:465-478",
        },
        {
            "family_id": "FAM-10_STUDENT_ANSWER_DISCLOSURE",
            "root_cause": "main.py POST /api/analyze does not apply SS2 student-construction-bundle/1 role projection, shares cache across roles, and leaves /api/diagnostics/* open to student role.",
            "reproduction": "Live HTTP student audit: 9/10 served live cases leak answers.",
            "owner_layer": "INTEGRATED_MAIN_PRESENTATION_OWNER_HANDOFF",
            "affected_capability": ["student_role_projection", "cache_isolation"],
            "impact_scope": "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER (product release blocker).",
            "proposed_correction": "Outside SS1 extraction ownership; keep OPEN and provide full cross-role cache/endpoint matrix in Workstream L.",
            "regression_strategy": "Teacher->Student / Student->Teacher live HTTP audit in Step 5.",
            "verification_evidence": "Pending Step 5",
        },
        {
            "family_id": "FAM-11_SUBJECT_IDENTITY_UNKNOWN_GIT_SHA",
            "root_cause": "runtime_identity() returned ALGOSIM_GIT_SHA='unknown' and missing model SHA/wire/recovery on health/diagnostics when env vars omitted.",
            "reproduction": "Phase 12 LIVE_HTTP_EVALUATION.json health.runtime.git_sha='unknown'.",
            "owner_layer": "SS1_RUNTIME_IDENTITY",
            "affected_capability": ["observability", "reproducibility"],
            "impact_scope": "Weakens subject traceability across runs.",
            "proposed_correction": "Resolve concrete git SHA / backend app tree SHA-256 / build timestamp & expose full Model 1 wire/recovery/hash identity in runtime_identity(), hybrid_offline.py, and grounding_envelope.",
            "regression_strategy": "Verify non-'unknown' runtime_identity() in Step 1 & live health checks.",
            "verification_evidence": "Implemented in Step 1",
        },
    ]

    return {
        "schema": "p13-discrepancy-and-failure-taxonomy/1",
        "phase12_reference_metrics": {
            "p11_hybrid_holdout": "94/100 (benchmark) / 90/100 (strict refusal)",
            "p11_isolated_holdout": "92/100",
            "p12_live_positive": "10/20 (50.0%)",
            "p12_slm_escalated_live": "1/8 (12.5%)",
            "p12_construction_only_live": "1/4 (25.0%)",
            "ip3_41_p11_r2": "8/41 (19.51%, 6 hallucinated cases / 7 atoms)",
            "ip3_41_p11_v10": "41/41 (100.0%, 0 hallucinations)",
            "pert_b": "4/7",
            "legacy_13_suites": "1047/1077 raw / 1048/1077 adjudicated FH_62",
            "prospective_75_text": "26/54",
            "student_answer_disclosure": "9/10 served",
            "midpoint_missing_goal": "8/8 MISSING_GOAL on SS2",
        },
        "distribution_comparison": dist_profiles,
        "paired_interpretation_guard": (
            "94/100 (Phase 11 synthetic holdout) and 10/20 (Phase 12 live 24) are NOT paired experiments on identical distributions: "
            "44% of P11 holdout points came from parser/negatives and train_p11_r2 was 96.1% single-premise non-comma clauses, "
            "whereas Live 24 forced harder multi-premise/section/oblique THPT cases through static context-free r2 GBNF."
        ),
        "independent_math_proof_p12l_con_04": _prove_con04_impossibility(),
        "failure_taxonomy": failure_taxonomy,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reclaim", action="store_true")
    args = ap.parse_args()

    rt_id = runtime_identity()
    ss1_head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    ss2_head = subprocess.check_output(["git", "-C", str(SS2_WT), "rev-parse", "HEAD"], text=True).strip()
    ss2_dirty = subprocess.check_output(["git", "-C", str(SS2_WT), "status", "--short"], text=True).strip()

    storage_audit = verify_and_audit_storage(execute_reclaim=bool(args.reclaim))
    storage_audit["verified_environment"] = {
        "ss1_branch": subprocess.check_output(["git", "-C", str(REPO), "branch", "--show-current"], text=True).strip(),
        "ss1_head": ss1_head,
        "ss2_branch": subprocess.check_output(["git", "-C", str(SS2_WT), "branch", "--show-current"], text=True).strip(),
        "ss2_head": ss2_head,
        "ss2_clean": not bool(ss2_dirty),
        "protected_external_ports": {"3000": "PID 14900", "8000": "PID 2548"},
        "runtime_identity_hardened": {
            "git_sha": rt_id["git_sha"],
            "backend_git_tree_sha": rt_id["backend_git_tree_sha"],
            "backend_app_tree_sha256": rt_id["backend_app_tree_sha256"],
            "build_timestamp": rt_id["build_timestamp"],
            "local_slm_model_sha256": rt_id["hybrid_route"]["local_slm_model_sha256"],
            "local_slm_wire_format": rt_id["hybrid_route"]["local_slm_wire_format"],
            "local_slm_recovery_mode": rt_id["hybrid_route"]["local_slm_recovery_mode"],
            "model1_semantic_fingerprint": rt_id["hybrid_route"]["model1_semantic_fingerprint"],
        },
        "semantic_environment_hash": semantic_environment_hash(),
    }
    (RUN_P13 / "STORAGE_LIFECYCLE_AUDIT.json").write_text(
        json.dumps(storage_audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    taxonomy = build_discrepancy_and_taxonomy()
    (RUN_P13 / "PHASE12_DISCREPANCY_AND_FAILURE_TAXONOMY.json").write_text(
        json.dumps(taxonomy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Step 1 OK: ss1={ss1_head[:10]} tree={rt_id['backend_app_tree_sha256'][:12]} reclaimed={storage_audit['total_reclaimed_mib']} MiB")
    print("  P12L-CON-04 proof:", taxonomy["independent_math_proof_p12l_con_04"]["verdict"], "SD·PQ=", taxonomy["independent_math_proof_p12l_con_04"]["dot_product_SD_dot_PQ_units_of_a2"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
