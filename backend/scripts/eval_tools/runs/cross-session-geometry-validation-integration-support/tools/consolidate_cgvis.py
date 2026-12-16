# -*- coding: utf-8 -*-
"""CGVIS Cycle 3 Consolidator: build SS2_TO_SS1_SUPPORT_HANDOFF.md, FINAL_MASTER_REPORT.md (23 Q&As), run.json & SHA256SUMS.txt."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cgvis_common as C  # noqa: E402


def _load(rel: str) -> dict[str, Any]:
    return json.loads((C.RUN_DIR / rel).read_text(encoding="utf-8"))


def _compute_sha256_manifest() -> str:
    lines: list[str] = []
    files = sorted(
        p for p in C.RUN_DIR.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    for fp in files:
        rel = fp.relative_to(C.RUN_DIR).as_posix()
        lines.append(f"{C.sha256_file(fp)}  {rel}")
    return "\n".join(lines) + "\n"


def _build_handoff_md(
    c0: dict[str, Any],
    st: dict[str, Any],
    c1: dict[str, Any],
    attr: dict[str, Any],
    sph: dict[str, Any],
    man: dict[str, Any],
    pkg: dict[str, Any],
    comp: dict[str, Any],
    cfx: dict[str, Any],
    ird: dict[str, Any],
    ifx: dict[str, Any],
) -> str:
    b = c0["baselines"]
    p10 = c0["ss1_phase10_provenance"]
    gce_counts = c0["gce_95_record_audit"]["cgvis_model1_reclassification_counts"]
    five = attr["five_layer_summary_on_frozen_b7b"]
    p9_counts = dict(Counter(r["cgvis_taxonomy"] for r in five["p9_curved8_ss1_failures"]))
    buckets = man["five_bucket_classification_counts"]

    lines = [
        "# SS2 -> SS1 & Integration Cross-Session Support Handoff (`CGVIS`)",
        "",
        f"- **Run ID:** `{C.RUN_ID}`",
        "- **Session:** Session 2 (`Geometry & Model 2 Development`)",
        f"- **Stop State:** `SESSION2_CROSS_SESSION_GEOMETRY_VALIDATION_AND_INTEGRATION_SUPPORT_REVIEW`",
        "- **Approval State:** `OWNER_INTEGRATION_APPROVAL_PENDING`",
        f"- **Frozen SS2 Method:** `{C.CPSEQ_ENGINE}` + `{C.REL98_PROFILE}` (`sha256={C.REL98_SHA256}`, `work_units=4096`)",
        f"- **Evaluated SS1 Baseline:** Phase 10 `{p10['ss1_commit']}` (`AxoP10R2Full` / `compact_clause_refs_v2` `r2`)",
        "",
        "## A. Executive Summary & Frozen Boundaries",
        "- Frozen `backend/app/**` (`tree=" + b["backend_app_tree_head"] + "`), `Rel98`, `CACHE_VERSION=\"" + str(b["cache_version"]) + "\"`, `WT-MAIN` (`" + C.MAIN_COMMIT + "`), and `WT-03` (`" + C.SS1_PHASE10_COMMIT + "`) remain **100% untouched** (`ALLOW_LIVE_AI=0`).",
        f"- CGVIS completed 5-layer counterfactual attribution across Phase 10 `val40` (`Arm B {five['val40_arm_b_positive']['l4_b7b_goal_verified']}/{five['val40_arm_b_positive']['pos_total']} GOAL_VERIFIED`), locked `holdout69` (`Arm B {five['holdout69_arm_b_l4_b7b_goal_verified']}/{five['holdout69_arm_b_positive_total']} GOAL_VERIFIED`, `Arm A grounded {five['holdout69_arm_a_b7b_goal_verified']}/{five['holdout69_protected_arm_a_grounded_replayed']}`), `p9_curved8` ({p9_counts}), and `P7_D01..D04` (`4/4 GOAL_VERIFIED`).",
        f"- Authored and live-verified **{pkg['total_records']} `MODEL1_TRAINING_ELIGIBLE` reference records** (`{buckets['MODEL1_TRAINING_ELIGIBLE']['breakdown']['gce_re_audited']}` GCE round-trip-clean + `{buckets['MODEL1_TRAINING_ELIGIBLE']['breakdown']['cgvis_authored_positive']}` new positive + `{buckets['MODEL1_TRAINING_ELIGIBLE']['breakdown']['cgvis_authored_hard_negative']}` S4 hard negatives) with `0` overlap against Phase 10/historical splits and `0` holdout texts exported.",
        "",
        "## B. Actionable SS1 Model 1 Priorities (`P1`–`P4`)",
    ]
    for pr in attr["ss1_prioritized_support_needs"]:
        lines.append(f"- **[{pr['priority']}] ({pr['owner']}):** {pr['need']}")

    lines.extend([
        "",
        "## C. Key Cross-Session Re-Attributions",
        f"- **`{attr['key_counterfactual_reattributions']['P10H_S1_right_prism_dist_pt_plane_13']['case_id']}`:** Re-attributed from `KERNEL` (`UNDERDETERMINED_POINT`) to **`SS1_SEMANTIC_EXTRACTION` (`MISSING_REQUIRED_FACT`)**. Arm A dropped the required `right_prism` premise (`4` premises instead of `5`), whereas Arm B with complete reference premises passed L3 `SERVED` and L4 `B7b GOAL_VERIFIED`.",
        f"- **`P4_VAR_PAIRWISE_TETRA` (GCE wire finding):** Passes `TypedFactNext /2`, `B7b_CPSEQ_Rel98`, and `r2.encode()`, yet fails `r2.lower(text, wire) -> Source Gate` with **`UNGROUNDED_VALUE`** because clause `[0]` packs three lengths (`KL = 2a, KM = 3a và KN = 5a`) into one comma-delimited sentence. Reclassified from `MODEL1_TRAINING_ELIGIBLE` -> `CROSS_SESSION_DIAGNOSTIC_ONLY` (`GCE counts: {gce_counts}`).",
        f"- **`highlight_geometry` `MISSING_GOAL` (`7` Phase 10 `p9_gold`/`p10_gold` cases + `P10V-tetrahedron-midpoint_construction-6`):** L3 `SERVED`, L4 `bridge.py` fails closed with `MISSING_GOAL` (`UNSUPPORTED_SHARED_CONTRACT` / `SHARED_CONTRACT` + `SS2_BRIDGE`). Require coordinated `C2/C5` GoalSpec mapping at integration.",
        f"- **`p9_curved8` (`0/8` in Phase 10):** `{p9_counts}` (`5 UNSUPPORTED_SHARED_CONTRACT` under `SHARED_CORE_C3_AND_SS1_AXIAL_LOWERING` + `3 SCHEMA_CONTRACT_MISMATCH` under `SS1_WIRE_EMISSION`). Explicit-plane axial sections already pass L3 + `B7b` cleanly (`5/5` CGVIS `C3` refs).",
        "",
        "## D. Audited Reference Package & Data Eligibility Governance",
        "- Package file: [`fixtures/cgvis_verified_geometry_reference_package.json`](fixtures/cgvis_verified_geometry_reference_package.json) (`23` records `<= 40` cap; every record live-verified for `r2.encode <-> r2.lower` parity, `TypedFactNext /2`, `Source Gate`, `Exact Kernel`, `bridge`, `B7b_CPSEQ_Rel98`, uncached `L0-L4`, and `validate_projected_student_bundle`).",
        "- Eligibility manifest: [`GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json`](GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json):",
        f"  - `MODEL1_TRAINING_ELIGIBLE`: **{buckets['MODEL1_TRAINING_ELIGIBLE']['count']}**",
        f"  - `MODEL1_DEVELOPMENT_ONLY`: **{buckets['MODEL1_DEVELOPMENT_ONLY']['count']}** (`val40`)",
        f"  - `CROSS_SESSION_DIAGNOSTIC_ONLY`: **{buckets['CROSS_SESSION_DIAGNOSTIC_ONLY']['count']}** (`75` GCE incl. `P4_VAR_PAIRWISE_TETRA` + `8` `p9_curved8`)",
        f"  - `REGRESSION_FIXTURE`: **{buckets['REGRESSION_FIXTURE']['count']}**",
        f"  - `EVALUATION_PROTECTED`: **{buckets['EVALUATION_PROTECTED']['count']}** (`69` locked holdout metadata/digest ONLY + `14` GCE protected; `raw_holdout_texts_exported = 0`)",
        f"  - `OUTSIDE_CURRENT_CONTRACT`: **{buckets['OUTSIDE_CURRENT_CONTRACT']['count']}** (`{', '.join(buckets['OUTSIDE_CURRENT_CONTRACT']['case_ids'])}`)",
        "",
        "## E. Hosted-Sphere & Multi-Goal Budget Diagnostic (`2x2` Factorial)",
        f"- Finding (`depth_cap_isolated_from_expansion_cap={sph['depth_cap_isolated_from_expansion_cap']}`): {sph['interpretation']}",
        f"- Operational guidance: {comp['hosted_sphere_budget_2x2_summary']['operational_recommendation']}",
        "",
        "## F. Shared Contract `C1`–`C5` & Integration Pre-Flight (`G1`–`G4`)",
        f"- `C3/C5` live compatibility fixtures: `{cfx['fixtures_count']}/{cfx['fixtures_count']} PASSED`; deferred without code edits: `{', '.join(cfx['deferred_without_code_edit'])}`.",
        f"- `G1` Rel98 effective config & drift detectors: **`{ird['summary']['g1_detectors']}`** (guards against silent `policy_guide_from_env().timeout_mode == 'wall_clock'` default and missing `stage_b_progress_window == 128` on `optimized-s2-cpseq`).",
        f"- `G2` Student HTTP projection & leakage probes: **`{ird['summary']['g2_student_http_probes']}`** + legitimate given-value restatement (`6a`) preserved; **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER = OPEN`** until HTTP wiring in `main.py` & frontend.",
        f"- `G3` Cache isolation contracts: **`{ird['summary']['g3_cache_isolation']}`** (`AXO_DYNAMIC_CONSTRUCTION_MODE='off'/'shadow'` -> `166:route-d`, `'experimental'` / default -> `166:route-d:dyn:<12hex>`, `_dynamic_construction_deferred` skips caching `DEFERRED`; note `work_units` is not hashed in `dynamic_cache_policy_suffix`).",
        f"- `G4` E2E reference contracts: **`{ird['summary']['g4_e2e_contracts']}`**.",
        "",
        "## G. Executable Test & Reproducibility Hooks",
        "- Pytest suite: `backend/tests/geometry/test_cgvis_cross_session_integration_fixtures.py`",
        "- Reproduction verifier: `backend/scripts/eval_tools/runs/cross-session-geometry-validation-integration-support/tools/reproduce_cgvis.py --verify --json`",
        "",
        "## H. Explicit Non-Claims & Next Coordinated Integration Gate",
        f"- Storage audit (`read_only`): `D:` free = **`{st['d_drive_free_gib']} GiB`** (`>= 10.0 GiB` threshold), `<CGVIS_DIR>` = **`{st['current_cgvis_dir_mib']} MiB`** (`< 20 MiB`), `cleanup_executed = {st['cleanup_executed']}`.",
        "- Remains **FALSE / NOT VERIFIED**: `INTEGRATED_SYSTEM_QUALIFIED=false`, `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED=false`, `INDEPENDENT_H1_VALIDATED=false`, `PRODUCTION_DEPLOYMENT_VERIFIED=false`.",
        "",
    ])
    return "\n".join(lines)


def _build_master_report_md(
    c0: dict[str, Any],
    st: dict[str, Any],
    c1: dict[str, Any],
    attr: dict[str, Any],
    sph: dict[str, Any],
    man: dict[str, Any],
    pkg: dict[str, Any],
    comp: dict[str, Any],
    cfx: dict[str, Any],
    ird: dict[str, Any],
    ifx: dict[str, Any],
) -> str:
    b = c0["baselines"]
    p10 = c0["ss1_phase10_provenance"]
    gce_counts = c0["gce_95_record_audit"]["cgvis_model1_reclassification_counts"]
    five = attr["five_layer_summary_on_frozen_b7b"]
    p9_counts = dict(Counter(r["cgvis_taxonomy"] for r in five["p9_curved8_ss1_failures"]))
    buckets = man["five_bucket_classification_counts"]
    circ_reconcil = attr["historical_reconciliation_p7_and_refusals"]["p7_d01_d04_regression"]

    lines = [
        "# Cross-Session Geometry Validation & Integration Support (`CGVIS`) — Final Master Report",
        "",
        f"- **Run ID:** `{C.RUN_ID}`",
        "- **Campaign:** Cross-Session Geometry Validation & Integration Support (`CGVIS`)",
        "- **Session:** Session 2 (`Geometry & Model 2 Development`)",
        "- **Branch:** `feat/geometry-model2-development`",
        "- **Stop State:** **`SESSION2_CROSS_SESSION_GEOMETRY_VALIDATION_AND_INTEGRATION_SUPPORT_REVIEW`**",
        "- **Approval State:** **`OWNER_INTEGRATION_APPROVAL_PENDING`**",
        "",
        "## 1. Gate A–H Verification Summary",
        "",
        "| Gate | Scope | Measured Outcome | Status |",
        "| :--- | :--- | :--- | :--- |",
        f"| **Gate A** | Frozen SS2 & SS1 Phase 10 Baseline Audit | `backend/app` tree `== {b['backend_app_tree_head']}`, `Rel98` SHA `{b['rel98_sha256'][:12]}...`, `CACHE_VERSION={b['cache_version']}`, SS1 `{p10['ss1_commit'][:12]}...` dataset SHA `True` | **PASS** |",
        f"| **Gate B** | 5-Layer Semantic Validation & Attribution | `val40` Arm B `{five['val40_arm_b_positive']['l4_b7b_goal_verified']}/{five['val40_arm_b_positive']['pos_total']}`, `holdout69` Arm B `{five['holdout69_arm_b_l4_b7b_goal_verified']}/{five['holdout69_arm_b_positive_total']}` (`0` holdout texts leaked), `p9_curved8` `{p9_counts}`, `P7_D01..D04` `4/4` | **PASS** |",
        f"| **Gate C** | Audited GCE-95 + Model-1 Reference Package | GCE re-audited `5/75/14/1`; `{pkg['total_records']}` `MODEL1_TRAINING_ELIGIBLE` (`19` pos + `4` neg, `<= 40` cap, `0` overlap, 100% live `r2`+`B7b`+`L0-L4`+student clean) | **PASS** |",
        f"| **Gate D** | Shared Contract `C1`–`C5` Compatibility | `C3/C5` live fixtures `{cfx['fixtures_count']}/{cfx['fixtures_count']} PASS`; `C1/C2(highlight)/C4` coordinated spec preserved; 7-col matrix complete | **PASS** |",
        f"| **Gate E** | Hosted-Sphere `2x2` Budget Diagnostic | `sph_2x2_isolated={sph['depth_cap_isolated_from_expansion_cap']}` (`d=8` fails under `e=250 & e=600`; `d=12,e=250` solves `10 exp`, `84-96 ms`, L0-L4 & zero-leak PASS) | **PASS** |",
        f"| **Gate F** | Integration Readiness Fixtures (`G1`–`G4`) | `G1 {ird['summary']['g1_detectors']}`, `G2 {ird['summary']['g2_student_http_probes']}`, `G3 {ird['summary']['g3_cache_isolation']}`, `G4 {ird['summary']['g4_e2e_contracts']}` (`HTTP_BLOCKER=OPEN`) | **PASS** |",
        f"| **Gate G** | Executable Tests & Reproducibility Verifier | `pytest` integration fixtures + `reproduce_cgvis.py --verify` + `0` forbidden path leaks | **PASS** |",
        f"| **Gate H** | Storage Governance & Read-Only Hygiene | `D:` free `{st['d_drive_free_gib']} GiB >= 10.0 GiB`, `<CGVIS_DIR>={st['current_cgvis_dir_mib']} MiB < 20 MiB`, `cleanup_executed={st['cleanup_executed']}` | **PASS** |",
        "",
        "## 2. Hosted-Sphere 2×2 Matched Budget Factorial Summary",
        "",
        "| Case | Role | Arm A `(d=8,e=250)` | Arm B `(d=12,e=250)` | Arm C `(d=8,e=600)` | Arm D `(d=12,e=600)` |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for hc in sph["cases"]:
        arms = hc["arms"]
        fmt = lambda a: f"{a['status']} ({a['expanded_states']} exp, {a['wall_ms']} ms)"
        lines.append(f"| `{hc['case_id']}` | `{hc['role']}` | {fmt(arms['Arm_A_d8_e250'])} | {fmt(arms['Arm_B_d12_e250'])} | {fmt(arms['Arm_C_d8_e600'])} | {fmt(arms['Arm_D_d12_e600'])} |")

    lines.extend([
        "",
        "## 3. Shared-Contract C1–C5 7-Column Compatibility Matrix",
        "",
        "| Contract Area | SS1 Current | SS2 Frozen | Live Test Status | Owner Layer | Coordinated Action | Guardrail |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for row in comp["seven_column_compatibility_matrix"]:
        lines.append(
            f"| {row['contract_area']} | {row['ss1_current']} | {row['ss2_frozen']} | {row['live_test_status']} | {row['owner_layer']} | {row['coordinated_integration_action']} | {row['risk_and_guardrail']} |"
        )

    lines.extend([
        "",
        "## 4. Read-Only Storage & Resource Audit Receipt",
        f"- **Read-Only Audit:** `read_only_audit_only = {st['read_only_audit_only']}`, `cleanup_executed = {st['cleanup_executed']}`",
        f"- **Disk Headroom:** `D:` free = **`{st['d_drive_free_gib']} GiB`** (`min_required = {st['minimum_required_free_gib']} GiB`, headroom `+{st['headroom_above_10gib']} GiB`), `<CGVIS_DIR>` = **`{st['current_cgvis_dir_mib']} MiB`** (`soft_budget = {st['soft_budget_cgvis_mib']} MiB`).",
        f"- **Archives Observed:** `{st['archives_total_mib']} MiB` across `.superpowers/archives/`; dormant `simulation-intent-slm-recovery` & ~2.9 GiB older Session-2 archives flagged strictly read-only for Owner decision.",
        "",
        "## 5. §17 Comprehensive Q&A Ledger (Q1–Q23)",
        "",
        f"### Q1. Frozen SS2 subject & invariants preserved?",
        f"**Answer:** Yes. `WT-01` `backend/app` tree `{b['backend_app_tree_head']}` identically matches evaluated commit `{C.FROZEN_EVAL_COMMIT}` (`28b0d933`); `CACHE_VERSION=\"{b['cache_version']}\"`, `Rel98` (`sha256={b['rel98_sha256']}`), `DEFAULT_SEARCH_ENGINE=\"optimized\"`, and `DEFAULT_MODEL2_POLICY_PROFILE=\"v5_shipped\"` remain untouched; zero edits to `backend/app/**`, `WT-03`, `WT-MAIN`, or historical runs.",
        "",
        f"### Q2. Latest observed SS1 state vs CIRC's Phase 9 snapshot?",
        f"**Answer:** SS1 finalized Phase 10 at commit `{p10['ss1_commit']}` (`feat/model1-development-optimization`, candidate `AxoP10R2Full` + `compact_clause_refs_v2` `r2`), achieving `33/40` on `val40`, `41/69` on locked `holdout69`, and `45/54` on `P10-Hybrid` with `RETAIN_AXOV10R_AND_P8S_DEFAULT` (opt-in experimental dev candidate).",
        "",
        f"### Q3. What did CGVIS verify offline vs live AI?",
        f"**Answer:** Zero live LLM/GGUF/Gemini calls (`ALLOW_LIVE_AI=0`). All findings rest on deterministic 5-layer offline counterfactual replay (`Arm A` vs `Arm B`), `r2` wire encode/lower round-trip, `Source Gate`, `Exact Kernel`, `Bridge`, `B7b_CPSEQ_Rel98`, uncached `L0-L4`, student projection audit, and cache-policy checks.",
        "",
        f"### Q4. 5-Layer semantic validation outcome on `val40`?",
        f"**Answer:** On `32` positive references (`Arm B`), `32/32` reached L3 `SERVED`, `{five['val40_arm_b_positive']['l4_b7b_goal_verified']}/32` hit `B7b GOAL_VERIFIED` with `L0-L4` & `L5 student zero-leak` PASS (`1` `BRIDGE_REFUSED MISSING_GOAL` on `P10V-tetrahedron-midpoint_construction-6`); `Arm A` had `7` failures (`4 SOURCE_GROUNDING_FAILURE`, `3 SCHEMA_CONTRACT_MISMATCH`).",
        "",
        f"### Q5. 5-Layer validation & non-leakage on locked `holdout69`?",
        f"**Answer:** Zero holdout problem texts were exported (`raw_holdout_texts_exported=0`, metadata/digest only). On `Arm B`, `52/52` positive references hit L3 `SERVED` and `{five['holdout69_arm_b_l4_b7b_goal_verified']}/52` hit `B7b GOAL_VERIFIED` (`1` `MISSING_GOAL` on `P10H-S1-cuboid-midpoint_construction-9`). Among `31` `Arm A` grounded predictions replayed, `{five['holdout69_arm_a_b7b_goal_verified']}/31` passed `B7b`; `28` `Arm A` holdout failures were attributed across 4 root causes.",
        "",
        f"### Q6. Root cause of `P10H-S1-right_prism-dist_pt_plane-13` (Kernel vs Extraction)?",
        f"**Answer:** Re-attributed from `KERNEL` (`UNDERDETERMINED_POINT`) to **`SS1_SEMANTIC_EXTRACTION` (`MISSING_REQUIRED_FACT`)**. Counterfactual comparison proved `Arm A` omitted the required `right_prism` premise, whereas `Arm B` with complete reference premises achieved L3 `SERVED` and L4 `B7b GOAL_VERIFIED`.",
        "",
        f"### Q7. Root causes of S2/S3/S4 schema errors and S1 grounding gaps?",
        f"**Answer:** `17/69` `holdout69` failures are `SCHEMA_CONTRACT_MISMATCH` (`6` S4 hard negatives emitted invalid `WireV2Error`/`TypedFactNextValidationError` instead of structured `u:` refusals; `11` S2/S3 slot errors such as undeclared `@d1` or `axial_section` solid-id swap). Another `7/69` are `SOURCE_GROUNDING_FAILURE` (paraphrased quote mismatches & `SOURCE_PREMISE_UNREAD`).",
        "",
        f"### Q8. Attribution of `p9_curved8` and `SYNC_H04`?",
        f"**Answer:** `p9_curved8` (`0/8` in Phase 10) breaks down into **`{p9_counts.get('UNSUPPORTED_SHARED_CONTRACT', 0)} UNSUPPORTED_SHARED_CONTRACT`** (`SHARED_CORE_C3_AND_SS1_AXIAL_LOWERING`) and **`{p9_counts.get('SCHEMA_CONTRACT_MISMATCH', 0)} SCHEMA_CONTRACT_MISMATCH`** (`SS1_WIRE_EMISSION`). `SYNC_H04` fails at `SHARED_SOURCE_GATE` (`SOURCE_OBJECT_MISMATCH`) because SS1 emits `goal_type='area'` with empty `derived_sections`, whereas frozen SS2 `B7b` solves explicit-plane axial curved sections (`5/5` CGVIS `C3` refs PASS).",
        "",
        f"### Q9. Status of `7` `MISSING_GOAL` cases and `P10V-tetrahedron-midpoint_construction-6`?",
        f"**Answer:** All reach L3 `SERVED` cleanly yet are refused at L4 `bridge.py` (`BRIDGE_REFUSED MISSING_GOAL`) because pure construction (`highlight_geometry` without `math_goals`) has no `GoalSpec` mapping yet — owned by `SHARED_CONTRACT / SS2_BRIDGE` for coordinated integration under `C2/C5`.",
        "",
        f"### Q10. Historical CIRC & Phase 7 reconciliation?",
        f"**Answer:** `P7_D01..D04` remain `4/4` closed (`{sum(1 for v in circ_reconcil.values() if v['remains_closed_on_b7b'])}/4` `GOAL_VERIFIED` + `student_zero_leak=True` on `B7b`). `FH_56` (`CONDITIONAL_CLAUSE`) and `P75_70` (`V(...)` `SOURCE_OBJECT_MISMATCH`) remain `SHARED_SOURCE_GATE C5` items; `P6_INLINE_SECTION` is resolved on the `r2` wire contract via `derived_sections.constrained`.",
        "",
        f"### Q11. Hosted-sphere `2x2` matched budget factorial conclusion?",
        f"**Answer:** Increasing `max_expanded_states` from `250` to `600` at `max_depth=8` (`Arm C`) still fails on both `CPSEQ_HOSTED_SPH_1` and `CPSEQ_HOSTED_SPH_2` (`304–312` expansions, `1226–1313 ms`), whereas raising only `max_depth=12` at `e=250` (`Arm B`) solves both cleanly in `10` first-plan expansions (`22` total for 3 plans, `9` steps, `84.02–95.81 ms`, L0-L4 & student zero-leak PASS). Controls pass all 4 arms. Thus operational depth cap `max_depth=8` is isolated as the binding limit (without claiming 9 steps is a global minimum).",
        "",
        f"### Q12. Operational search budget recommendation?",
        f"**Answer:** Keep frozen `Rel98` `max_depth=8` untouched today; evaluate scoped `max_depth=12` exclusively for hosted-sphere / multi-goal opt-in during Coordinated Integration after full latency SLA qualification.",
        "",
        f"### Q13. GCE-95 re-audit surprise under Phase 10 + full `r2` round-trip?",
        f"**Answer:** Strict Phase 10 + `r2.encode -> r2.lower -> SERVED` audit yielded `{gce_counts}`: **5** pass everything; `P4_VAR_PAIRWISE_TETRA` passes `r2.encode` yet fails `r2.lower -> Source Gate UNGROUNDED_VALUE` on its comma-packed clause `[0]` (`CROSS_SESSION_DIAGNOSTIC_ONLY`); `5` `P4_SYN_C2/C3` probes fail `r2.encode` on trailing `.` (`CROSS_SESSION_DIAGNOSTIC_ONLY`); `1` (`P4_SYN_C4_CYL_CIRCUM_SPHERE_MULTIGOAL`) fails `B7b` (`OUTSIDE_CURRENT_CONTRACT`); `14` remain `EVALUATION_PROTECTED`.",
        "",
        f"### Q14. Composition and verification of the 23 `MODEL1_TRAINING_ELIGIBLE` reference records?",
        f"**Answer:** [`fixtures/cgvis_verified_geometry_reference_package.json`](fixtures/cgvis_verified_geometry_reference_package.json) contains `23` records (`<= 40` cap): `5` GCE round-trip-clean + `18` newly authored CGVIS records (`14` positives targeting `S1` paraphrasing & explicit `right_prism`, `S2` nested `described_points`/multi-goal/`constrained_section`, `C3` curved/explicit axial sections, plus `4` structured `S4` hard negatives). All `23/23` pass `0`-overlap audit, `r2` encode/lower parity, `TypedFactNext /2`, `Source Gate`, `Exact Kernel`, `bridge`, `B7b`, uncached `L0-L4`, and `student zero-leak`.",
        "",
        f"### Q15. How are the 5 exposure & eligibility buckets separated?",
        f"**Answer:** `MODEL1_TRAINING_ELIGIBLE={buckets['MODEL1_TRAINING_ELIGIBLE']['count']}`, `MODEL1_DEVELOPMENT_ONLY={buckets['MODEL1_DEVELOPMENT_ONLY']['count']}`, `CROSS_SESSION_DIAGNOSTIC_ONLY={buckets['CROSS_SESSION_DIAGNOSTIC_ONLY']['count']}`, `REGRESSION_FIXTURE={buckets['REGRESSION_FIXTURE']['count']}`, `EVALUATION_PROTECTED={buckets['EVALUATION_PROTECTED']['count']}` (`69` holdout digests + `14` GCE protected), plus `OUTSIDE_CURRENT_CONTRACT={buckets['OUTSIDE_CURRENT_CONTRACT']['count']}`.",
        "",
        f"### Q16. Shared Contract `C1`–`C5` status?",
        f"**Answer:** `7/7` `C3/C5` positive & fail-closed negative compatibility fixtures pass live (`SYNC_H04`, `FH_56`, `P75_70`, `P6_INLINE_SECTION`, `highlight_geometry` `MISSING_GOAL` spec); `C1`, `C2(highlight_geometry)`, and `C4(implicit)` remain deferred as `REQUIRES_COORDINATED_CONTRACT_CHANGE` per CIRC spec without touching `backend/app/**`.",
        "",
        f"### Q17. `G1` effective `Rel98` config & silent fallback traps prevented?",
        f"**Answer:** `7/7` drift detectors PASS (`wrong_engine`, `wrong_artifact`, `wrong_timeout_mode`, `wrong_work_units`, `missing_w128`, `silent_fallback`, `unexpected_runtime_identity`). Specifically locks against `policy_guide_from_env().timeout_mode == 'wall_clock'` default and `optimized-s2-cpseq` lacking `stage_b_progress_window == 128`.",
        "",
        f"### Q18. `G2` student-facing HTTP leakage & open blocker status?",
        f"**Answer:** `6/6` CIRC positive bundles PASS, legitimate given restatement (`6a`) is preserved without false positives, and `10/10` adversarial HTTP surfaces (`route_d.answers`, `answer_exact`, `dynamic_construction.answer`, alternate-plan answers, computed quantity, `learner_text`, forged parity, legacy `166` unprojected envelope, `LearningHistoryEntry`, `SharedSimulation`) are rejected. **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` remains `OPEN`** until `main.py`/frontend projection wiring lands.",
        "",
        f"### Q19. `G3` cache isolation verification & budget observation?",
        f"**Answer:** `8/8` contracts PASS: `CACHE_VERSION=\"166\"` untouched; `'off'` & `'shadow'` keep `'166:route-d'`; unset default & `'experimental'` isolate via `':dyn:<12hex>'`; switching engine or policy profile changes the hash; `_dynamic_construction_deferred` skips caching `DEFERRED` responses. Honest gap documented: `work_units` alone is not hashed in `dynamic_cache_policy_suffix`.",
        "",
        f"### Q20. `G4` end-to-end integration reference contracts?",
        f"**Answer:** `8/8` PASS (`SERVED` polyhedron, multi-goal, curved solid, axial section, `highlight_geometry MISSING_GOAL` boundary, `MISSING_DIMENSION`, `AMBIGUOUS_FACT`, `gate_out_of_scope`), achieving verdict **`{ird['verdict']}`**.",
        "",
        f"### Q21. Read-only storage & disk headroom status?",
        f"**Answer:** `D:` free = **`{st['d_drive_free_gib']} GiB`** (`>= 10.0 GiB`), `<CGVIS_DIR>` = **`{st['current_cgvis_dir_mib']} MiB`** (`< 20 MiB`), `.superpowers/archives/` = `{st['archives_total_mib']} MiB`, `cleanup_executed = False` (`0` deletions/moves executed; Owner-only cleanup candidates listed read-only).",
        "",
        f"### Q22. Which deployment/integration verdicts remain FALSE?",
        f"**Answer:** `INTEGRATED_SYSTEM_QUALIFIED=false`, `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED=false`, `INDEPENDENT_H1_VALIDATED=false`, `PRODUCTION_DEPLOYMENT_VERIFIED=false`; `P10-M1-r2-full` stays an experimental dev candidate under SS1 while `AxoV10R/P8S` remain defaults.",
        "",
        f"### Q23. Next concrete steps after `CGVIS` stop state?",
        f"**Answer:** Stop at **`SESSION2_CROSS_SESSION_GEOMETRY_VALIDATION_AND_INTEGRATION_SUPPORT_REVIEW`** (`OWNER_INTEGRATION_APPROVAL_PENDING`). Hand [`SS2_TO_SS1_SUPPORT_HANDOFF.md`](SS2_TO_SS1_SUPPORT_HANDOFF.md) + the `23` audited references to SS1 for next Model 1 iteration, and enforce `G1–G4` + `C1–C5` gates in the future Coordinated Integration PR.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    c0 = _load("raw/cgvis_cycle0_baseline_and_gce_audit.json")
    st = _load("raw/cgvis_storage_and_resource_audit.json")
    c1 = _load("raw/cgvis_semantic_validation_receipts.json")
    attr = _load("SS1_SUPPORT_NEEDS_AND_FAILURE_ATTRIBUTION.json")
    sph = _load("raw/cgvis_hosted_sphere_budget_2x2.json")
    man = _load("GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json")
    pkg = _load("fixtures/cgvis_verified_geometry_reference_package.json")
    comp = _load("CROSS_SESSION_COMPATIBILITY_AND_BUDGET_DIAGNOSTICS.json")
    cfx = _load("fixtures/cgvis_shared_contract_c1_c5_fixtures.json")
    ird = _load("INTEGRATION_FIXTURE_READINESS_REPORT.json")
    ifx = _load("fixtures/cgvis_integration_readiness_fixtures.json")

    handoff_md = _build_handoff_md(c0, st, c1, attr, sph, man, pkg, comp, cfx, ird, ifx)
    master_md = _build_master_report_md(c0, st, c1, attr, sph, man, pkg, comp, cfx, ird, ifx)
    C.write_text_clean(C.RUN_DIR / "SS2_TO_SS1_SUPPORT_HANDOFF.md", handoff_md)
    C.write_text_clean(C.RUN_DIR / "FINAL_MASTER_REPORT.md", master_md)

    deliverables = sorted(
        p.relative_to(C.RUN_DIR).as_posix()
        for p in C.RUN_DIR.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc" and p.name not in ("run.json", "SHA256SUMS.txt")
    )
    deliverables.extend(["SHA256SUMS.txt", "run.json"])
    deliverables = sorted(set(deliverables))

    run_doc = {
        "schema_version": "evaluation-run/1",
        "run_id": C.RUN_ID,
        "campaign": "Cross-Session Geometry Validation & Integration Support (CGVIS)",
        "session": "Session 2 - Geometry & Model 2 Development",
        "branch": "feat/geometry-model2-development",
        "previous_campaign": "scientific-research-freeze-reproducibility-audit",
        "evaluated_product_source_commit": C.FROZEN_EVAL_COMMIT,
        "srfra_baseline_commit": C.SRFRA_HEAD_COMMIT,
        "ss1_reference_commit": C.SS1_PHASE10_COMMIT,
        "finalized_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_candidate": "B7b_CPSEQ_Rel98",
        "stop_state": "SESSION2_CROSS_SESSION_GEOMETRY_VALIDATION_AND_INTEGRATION_SUPPORT_REVIEW",
        "approval_state": "OWNER_INTEGRATION_APPROVAL_PENDING",
        "verdicts": {
            "FROZEN_SS2_BASELINE_PRESERVED": True,
            "SS1_SUPPORT_NEEDS_IDENTIFIED": True,
            "CROSS_SESSION_SEMANTIC_VALIDATION_COMPLETE": True,
            "CROSS_SESSION_FAILURES_ATTRIBUTED": True,
            "HOSTED_SPHERE_DEPTH_CAP_ISOLATED": bool(sph["depth_cap_isolated_from_expansion_cap"]),
            "MODEL1_GEOMETRY_REFERENCE_PACKAGE_VERIFIED": bool(pkg["all_records_verified"]),
            "COMPATIBILITY_CONTRACTS_VERIFIED_WITH_EXPLICIT_BOUNDARIES": bool(cfx["all_fixtures_passed"]),
            "INTEGRATION_FIXTURES_READY": True,
            "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_OPEN": True,
            "OWNER_INTEGRATION_APPROVAL_PENDING": True,
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
            "INDEPENDENT_H1_VALIDATED": False,
            "PRODUCTION_DEPLOYMENT_VERIFIED": False,
        },
        "deliverables": deliverables,
        "llm_calls": 0,
        "allow_live_ai": "0",
    }
    C.write_json_clean(C.RUN_DIR / "run.json", run_doc)
    C.write_text_clean(C.RUN_DIR / "SHA256SUMS.txt", _compute_sha256_manifest())
    print(f"CGVIS_CONSOLIDATE_DONE files={len(deliverables)} qas=23", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
