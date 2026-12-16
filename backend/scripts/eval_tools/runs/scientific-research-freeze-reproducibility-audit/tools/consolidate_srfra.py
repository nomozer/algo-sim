# -*- coding: utf-8 -*-
"""SRFRA Cycle 5 Consolidation: Publication Evidence Package, Claim Matrix, Integration Handoff, Master Report (42 Q&As), Freeze Decision, run.json & SHA256SUMS.txt."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import srfra_common as S  # noqa: E402


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _build_claim_matrix(
    audit: dict[str, Any],
    manifest: dict[str, Any],
    rel98: dict[str, Any],
    fail_doc: dict[str, Any],
    repro_doc: dict[str, Any],
    rt_doc: dict[str, Any],
    lit_doc: dict[str, Any],
) -> dict[str, Any]:
    rt_v = rt_doc["verdict_summary"]
    claims = [
        {
            "claim_id": "SRF-CLM-01",
            "category": "engineering_optimization",
            "statement": "O1 (ExactTargetKeyCache) and O2 (CompiledStrategyGoalContext) preserve bit-identical heuristic scores across 8,672 checks and exact Stage-A/B expansion & method parity on all 5 CPSEQ pools + Fresh-56 while cutting clean hard-59 wall time from 2529.96 ms (B5_Frozen_CSISV) to 2429.49 ms (1.0414x) and 3973.37 ms (B4_Reconciled) to 2429.49 ms (0.6114x ratio).",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": [
                "CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json",
                "SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json",
                "../construction-planning-scientific-consolidation-efficiency-qualification/STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json",
            ],
            "limits_and_non_claims": "Engineering caching/pre-indexing optimization, NOT an algorithmic discovery; does not establish contention-free Windows p95 tail non-inferiority.",
        },
        {
            "claim_id": "SRF-CLM-02",
            "category": "algorithmic_stage_b_window",
            "statement": "Stage-B stagnation progress window W128 leaves Stage-A fp invariant across all evaluated pools and reduces deep Stage-B continuation effort on development_185 (12W/159T/0L positional n=171, 28.7544 -> 22.4327, p=0.000488281; 12/155/0 dedup n=167) and Fresh38_planner (10W/18T/0L, 113.0714 -> 73.4286, p=0.00195312).",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json", "raw/srfra_recomputed_stats.json"],
            "limits_and_non_claims": "Yields 0/N/0 difference on smaller pools (Holdout150, Fresh64, CSISV_Fresh48, Fresh56); bounds post-first-plan stagnation rather than guaranteeing global optimality or completeness.",
        },
        {
            "claim_id": "SRF-CLM-03",
            "category": "algorithmic_strategy_aware_m0",
            "statement": "Target-resolved prerequisite planning with strategy-aware heuristic (B7_CPSEQ_M0) reduces Stage-A expansions relative to heuristic-disabled (B0) and Reconciled M0 (B4) on Holdout150 (15.0167 / 12.6583 -> 9.0833) and Fresh56 (6.60 -> 4.70) without solve loss.",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json", "raw/srfra_recomputed_stats.json"],
            "limits_and_non_claims": "p_Holm < 1e-6 holds ONLY on case-level Stage-A Wilcoxon in dev185 (C1,C3) and Holdout150 (C1-C4); Holdout150 13-cluster permutation p_Holm >= 0.03125 and Fresh56 min p_Holm = 0.00146485.",
        },
        {
            "claim_id": "SRF-CLM-04",
            "category": "learned_policy_model2",
            "statement": "Frozen Rel98 (98D linear pairwise ranking policy, architecture.hidden=0) is bit-identically reproducible from training commit 7df41876 using amocl_train_dev_v5_multiobjective.json (weights SHA-256 3417fb26..., max_diff=0.0, cosine=1.0) and reduces Stage-A expansions on Holdout150 (9.0833 -> 5.6417, 59W/61T/0L, p=1.96e-11) and Fresh56 (4.70 -> 3.78, 8W/42T/0L, p_Holm=0.0234375).",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": [
                "REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json",
                "raw/rel98_reproduced_scratch_receipt.json",
                "raw/srfra_recomputed_stats.json",
            ],
            "limits_and_non_claims": "ms_dev_stage_a belongs to pool_unified so dev185 is not independent held-out evidence; 18 rel_predicate_state weights equal 0.0; 3/20 long-horizon misranks on P75_05_dpp_rhomb.",
        },
        {
            "claim_id": "SRF-CLM-05",
            "category": "learned_policy_curved_domain",
            "statement": "Whether Rel98 improves end-to-end search expansions over M0 on genuine multi-action curved solids.",
            "status": "NOT_ESTABLISHED",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": [
                "CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json",
                "../construction-planning-scientific-consolidation-efficiency-qualification/MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json",
            ],
            "limits_and_non_claims": "Curved counterfactual pairwise accuracy is 6/6, but E2E Stage-A fp equals M0 on all 8 solved curved cases and both hit max_depth=8 on HOSTED_SPH_1/2.",
        },
        {
            "claim_id": "SRF-CLM-06",
            "category": "failure_attribution_depth_cap",
            "statement": "CPSEQ_HOSTED_SPH_1 and CPSEQ_HOSTED_SPH_2 failures stem strictly from operational depth cap max_depth=8 (< minimum 9 required sequential construction steps), solving cleanly in 10 expansions / 9 verified steps at max_depth=12 without adding operators.",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json"],
            "limits_and_non_claims": "B7b_CPSEQ_Rel98 retains max_depth=8 intentionally in the frozen research method; deep >=9-step hosted-sphere multi-goal problems exceed the frozen operational budget.",
        },
        {
            "claim_id": "SRF-CLM-07",
            "category": "deadline_semantics",
            "statement": "Planner wall-clock termination at planner.py:3325 implements cooperative top-of-loop polling (1 ms timeout triggers SEARCH_TIMEOUT at ~2.2-2.5 ms with clean post-timeout recovery) rather than hard preemptive interruption.",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json", "FINAL_RUNTIME_QUALIFICATION.json"],
            "limits_and_non_claims": "Sub-3 ms hard real-time SLA enforcement is NOT provided.",
        },
        {
            "claim_id": "SRF-CLM-08",
            "category": "method_equivalence",
            "statement": "canonical_method_signature_v2 with commutative slot normalization classifies the fresh 37-pair internal mathematical benchmark at 37/37 (100%) binary accuracy (0 false splits/merges) and 36/37 (97.30%) 4-class subtype accuracy.",
            "status": "PARTIALLY_SUPPORTED",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json", "SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json"],
            "limits_and_non_claims": "Internal mathematical post-fix regression benchmark (not external teacher-panel blind evaluation); 1 residual subtype mismatch on CP_EQ_05_comm_centroid_3pts.",
        },
        {
            "claim_id": "SRF-CLM-09",
            "category": "educational_projection_ss2",
            "statement": "Standalone SS2 student-construction-bundle/1 passes uncached strict L0-L4 verification and zero-answer-leakage validation across D1-D6 (147 cases, 251 plans), MG_dev18, WL13, curved solved (8 cases), and Fresh-56 (50 solved positives).",
            "status": "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json", "raw/srfra_representative_examples.json"],
            "limits_and_non_claims": "Applies ONLY to standalone SS2 presentation_adapter projection; end-to-end SS1+SS2 HTTP route remains guarded under HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER.",
        },
        {
            "claim_id": "SRF-CLM-10",
            "category": "runtime_qualification_windows",
            "statement": f"Windows 4x4 Williams balanced runtime qualification yielded point-estimate improvements (WL185 mp=3 round mean 6553.44 ms vs B5b 7328.94 ms, B7b/B5b mp3 p95 CI95={rt_v['mp3_p95_ci95_b7b_over_b5b']}, hard59 mp3 p95 CI95={rt_v['hard59_mp3_p95_ci95_b7b_over_b5b']}, K32GetProcessMemoryInfo peak WS=91.195 MiB) on a contended Windows host (CPU 6%-83%).",
            "status": "PARTIALLY_SUPPORTED",
            "source_subject": S.CPSEQ_EVAL_COMMIT,
            "evidence_files": ["FINAL_RUNTIME_QUALIFICATION.json", "preregistered/SRFRA_RUNTIME_PROTOCOL.json"],
            "limits_and_non_claims": "Formal Windows tail non-inferiority verdict is RUNTIME_NON_INFERIORITY_INCONCLUSIVE because quiet-host CPU<=15% was violated and hard59 p95 CI95 upper 1.2241 exceeded 1.10.",
        },
        {
            "claim_id": "SRF-CLM-11",
            "category": "literature_and_novelty",
            "statement": "Primary-source verification of 10 arXiv full-text HTML manuscripts + xu09c.html + OpenAlex W2282070325 + Nature DOI supports a bounded gap combining target-resolved AND/OR 3D prerequisite planning on exact Gram coordinates, linear LTR (Rel98), Stage-B equivalence folding, and answer-free student projection.",
            "status": "PARTIALLY_SUPPORTED",
            "source_subject": "literature-corpus-2009-2026",
            "evidence_files": ["PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md", "raw/srfra_literature_verification_receipt.json"],
            "limits_and_non_claims": "Linear LTR for forward planning (Xu et al. 2009; Garrett et al. 2016) and 2D educational aux tutoring (iGeoTutor 2015, AGPT 2017) are prior art; iGeoTutor full-text PDF reset TLS on direct download.",
        },
        {
            "claim_id": "SRF-CLM-12",
            "category": "unmeasured_production_and_external",
            "statement": "Linux 4-vCPU / 4-GiB runtime qualification, end-to-end SS1+SS2 HTTP latency & answer disclosure compliance, external human pedagogy study, external independent replication, sealed H-1 accuracy, and production deployment readiness.",
            "status": "NOT_MEASURED",
            "source_subject": "N/A",
            "evidence_files": ["FINAL_RUNTIME_QUALIFICATION.json", "SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md"],
            "limits_and_non_claims": "Docker Linux engine unavailable on host; H-1 sealed; classroom trials & SS1 integration live outside standalone SS2 freeze scope.",
        },
    ]
    return {
        "schema_version": "srfra-claim-and-limitation-matrix/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.RUN_ID,
        "frozen_method_id": manifest["selected_method"]["candidate_arm"],
        "frozen_product_source_commit": S.CPSEQ_EVAL_COMMIT,
        "allowed_claim_statuses": [
            "SUPPORTED_WITHIN_EVALUATED_SCOPE",
            "PARTIALLY_SUPPORTED",
            "NOT_ESTABLISHED",
            "NOT_MEASURED",
        ],
        "prohibited_overclaims": [
            "Never call finite empirical results 'proven'.",
            "Never claim global optimality or mathematical completeness of bounded M0 search.",
            "Never claim Rel98 outperforms M0 end-to-end on curved solids.",
            "Never generalize Fresh-56 or historical dev185/Holdout150/Fresh38/Fresh64 as untouched blind tests.",
            "Never assert Windows p95 tail non-inferiority on quiet contention-free host or Linux 4c/4g SLA compliance.",
            "Never equate standalone SS2 student-construction-bundle/1 with integrated SS1+SS2 HTTP compliance, H-1 validation, or classroom pedagogical efficacy.",
        ],
        "claims": claims,
    }


def _build_publication_package(
    audit: dict[str, Any],
    manifest: dict[str, Any],
    rel98: dict[str, Any],
    fail_doc: dict[str, Any],
    repro_doc: dict[str, Any],
    rt_doc: dict[str, Any],
    lit_doc: dict[str, Any],
    examples: list[dict[str, Any]],
    cpseq_comp: dict[str, Any],
    cpseq_m0eff: dict[str, Any],
    cpseq_mg: dict[str, Any],
    cpseq_mod2: dict[str, Any],
    cpseq_fresh: dict[str, Any],
    cpseq_eq: dict[str, Any],
) -> str:
    recomp = repro_doc["f4_statistical_recomputation_summary"]
    all_h150 = cpseq_comp["arm_summaries_all_input_scope"]["Holdout150"]
    all_d185 = cpseq_comp["arm_summaries_all_input_scope"]["development_185"]
    all_f38 = cpseq_comp["arm_summaries_all_input_scope"]["Fresh38_planner"]
    all_f64 = cpseq_comp["arm_summaries_all_input_scope"]["Fresh64"]
    f56_sum = cpseq_fresh["arm_summaries"]
    clean_hard59 = cpseq_m0eff["cprofile_hard59_comparison"]["clean_wall_ms"]
    mg_dev = cpseq_mg["c6_attribution_arms_dev_pool"]
    mg_wl = cpseq_mg["wl185_multigoal_triangulation"]
    edu = cpseq_eq["educational_quality_d1_d6"]
    w1_sum = rt_doc["williams_4x4_mp1"]["wl185_summary"]
    w3_sum = rt_doc["williams_4x4_mp3"]["wl185_summary"]
    h59_3 = rt_doc["williams_4x4_mp3"]["hard59_critical_summary"]
    wl24_d = rt_doc["wl24_phase_and_bundle_decomposition_mp3"]
    mem = rt_doc["windows_process_memory_and_tracemalloc_wl185"]
    sph1 = fail_doc["e1_to_e4_hosted_sphere_attribution"]["cases"][0]["ablation_runs"]
    sph2 = fail_doc["e1_to_e4_hosted_sphere_attribution"]["cases"][1]["ablation_runs"]
    a4 = audit["a4_method_equivalence_discrepancy"]
    d2_splits = rel98["d2_training_data_provenance"]["by_split_clean_separated_counts"]
    d6_rep = rel98["d6_bounded_original_training_reproduction"]
    d5_cand = rel98["d5_cpseq_conditional_training_negative_adoption"]

    lines: list[str] = [
        "# Frozen Publication Evidence Package (`SRFRA`)\n\n",
        f"- **Frozen Method:** `{manifest['selected_method']['candidate_arm']}` — **Learning-Guided Symbolic Construction Planning** (`M0 = {manifest['selected_method']['search_engine_id']}` + Exact Rational/Gram 3D Kernel + Frozen `Rel98` Linear Ranking Policy `architecture.hidden = 0`)\n",
        f"- **Evaluated Product Source Subject:** `{S.CPSEQ_EVAL_COMMIT}` (`backend/app` tree `{audit['a2_source_subject_integrity']['backend_app_tree_hashes']['cpseq_eval_28b0d933']}`, unchanged through `HEAD`)\n",
        f"- **Scope Boundary:** Covers SS2 (`Construction Planning & Educational Simulation Projection`) ONLY; excludes integrated NL-to-DSL (`Model 1`), integrated HTTP response validation, sealed `H-1`, and classroom trials.\n\n",
        "## I1. Exact Contribution Taxonomy (Algorithmic vs. Engineering vs. Infrastructure)\n",
        "1. **Algorithmic Contributions (Core Planning Method):**\n",
        "   - *Target-Resolved AND/OR Prerequisite Planning (`M0`):* Forward state-space construction over an exact rational/Gram coordinate kernel guided by lazy target-bound prerequisite subgoal graphs `G(S, Q)` (`prerequisites.py`) with strategy-aware multi-prerequisite scoring (`v14` formula documented in `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`) and shared-prerequisite multi-goal focus (`MG-1`, `MG-2`).\n",
        "   - *Stage-B Continuation Stagnation Window (`W128`):* Halts futile deep post-first-plan enumeration after 128 consecutive non-improving expansions without touching Stage-A first-plan optimality/effort.\n",
        "   - *Commutative-Folded Method Equivalence (`canonical_method_signature_v2`):* Multi-plan structural deduplication normalizing commutative operand tuples (`_COMMUTATIVE_SLOTS_V2`) across alternative theorem families.\n",
        "2. **Engineering Optimizations (Zero Mathematical Behavior Change):**\n",
        "   - *O1 `ExactTargetKeyCache`* and *O2 `CompiledStrategyGoalContext`* (`planner.py`, `prerequisites.py`) + copy-on-write `MappingProxyType` state dictionaries — bit-identical heuristic outputs (`0.0` diff across 8,672 checks) and exact expansion parity with `B5_Frozen_CSISV` while accelerating inner resolution loops.\n",
        "3. **Learned Guidance Contribution (`Rel98`):**\n",
        "   - *98D Linear Pairwise Ranking (`architecture.hidden = 0`, softmax-NLL local preference offsets with `beta=0.75`, capped `work_units=4096`):* Bit-identically reproducible linear ordering over M0 candidates (`Stage-A fp`: `-37.9%` mean expansions on `Holdout150`, `-19.6%` on `Fresh56`), deliberately preserving frozen weights rather than unvalidated conditional fine-tuning.\n",
        "4. **Educational Simulation Infrastructure (Product Mission Layer):**\n",
        "   - Uncached strict `L0–L4` cryptographic/mathematical proof-graph & Scene3D replay + fail-closed `student-construction-bundle/1` projection removing numerical/symbolic answers prior to downstream delivery.\n\n",
        "## I2. Core Research Questions (RQ1–RQ6)\n",
        "- **RQ1 (Algorithmic Prerequisite Guidance vs. Uninformed M0):** Does target-resolved strategy-aware prerequisite planning reduce Stage-A expansions without reducing verified solve coverage?\n",
        "- **RQ2 (Engineering vs. Algorithmic Attribution):** Do `O1/O2` preserve exact search/method parity with `B5_Frozen_CSISV` while reducing wall-clock compute?\n",
        "- **RQ3 (Linear Learned Guidance Attribution & Reproducibility):** Is `Rel98` (`hidden=0`) bit-identically reproducible, and what is its unconfounded Stage-A contribution on polyhedral vs. curved multi-action domains?\n",
        "- **RQ4 (Stage-B Stagnation Window `W128`):** Does `W128` reduce futile Stage-B expansions strictly on deep continuation problems while keeping Stage-A invariance?\n",
        "- **RQ5 (Method-Equivalence & Multi-Goal Auxiliary Quality):** Does commutative-folded `canonical_method_signature_v2` distinguish equivalent vs. distinct derivations without increasing spurious auxiliaries or student answer leaks?\n",
        "- **RQ6 (Operational Reliability & Runtime Tail Behaviour):** What layers explain residual failures (`HOSTED_SPH_1/2`, tight `1 ms` deadline), and what is the measured runtime/memory profile under a 4×4 Williams balanced design?\n\n",
        "## I3. Frozen Publication Tables (`Table 1`–`Table 10`)\n\n",
        "### Table 1 — Evaluation Corpora, Splits, Overlap Audit & Methodological Roles\n",
        "| Corpus / Split | Cases | Pos / Neg | Rel98 Pool Overlap | Methodological Role (SRFRA Audit) |\n",
        "|---|---:|---:|---:|---|\n",
        f"| `AMOCL pool_unified` (`agci_train` + `ms_dev_stage_a` + `3*agci_train_b`) | {rel98['d2_training_data_provenance']['pool_unified_unique_groups']} uniq grps ({rel98['d2_training_data_provenance']['pool_unified_weighted_pairs']} pairs) | — | Train source | Supervised training source of Frozen `Rel98` (`7df41876`) |\n",
        "| `development_185` (historical; 181 unique IDs) | 185 rows (181 uniq) | 171 solved (167 uniq) | Overlap (`ms_dev` in `pool_unified`) | Internal regression & `W128` testbed (**NOT independent for Rel98**) |\n",
        "| `Holdout150` | 150 | 120 solved + 30 neg (13 fam clusters) | **0 overlap** | Historical held-out comparative & `Rel98` attribution pool |\n",
        "| `Fresh64` | 58 | 52 solved + 6 neg | Not in AMOCL | Historical fresh structural slice |\n",
        "| `Fresh38_planner` | 31 | 28 solved + 3 neg | Not in AMOCL | Deep Stage-B continuation stress slice (`W128`) |\n",
        "| `CSISV_Fresh48` | 47 | 42 solved + 5 neg | Not in AMOCL | Historical CSISV confirmatory slice |\n",
        "| `Fresh56` (`CPSEQ`) | 56 | 50 pos + 6 neg (12 regimes) | **0 overlap** | Built clean in CPSEQ Cycle 4; **now historical confirmatory corpus** |\n",
        "| `Method Equivalence Gold` | 37 pairs | 20 Equiv / 17 Distinct | Post-fix internal ref | Internal mathematical post-fix regression benchmark (`37/37` bin, `36/37` sub) |\n",
        "| `Curved Multi-Action + Hosted Sphere` | 10 | 8 solved + 2 depth-8 failures | Disjoint from Rel98 | Stress probe (`cone`, `frustum`, `cylinder`, `hosted sphere`) |\n\n",
        "### Table 2 — Main Comparative Performance Across All 5 Evaluation Pools + `Fresh-56` (`Stage-A fp` & `Stage-B tot` Means)\n",
        "| Corpus (All-Input Scope) | Arm | Solved / Pos | Neg False-Served | `fp_mean` | `tot_mean` | Plans Total | Distinct `method_v2` |\n",
        "|---|---|---:|---:|---:|---:|---:|---:|\n",
    ]
    for arm_name, lbl in (
        ("B0_HeuristicDisabled_M0", "`B0_HeuristicDisabled_M0`"),
        ("B1_Shipped_Optimized_M0", "`B1_Shipped_Optimized_M0`"),
        ("B4_Reconciled_W128_M0", "`B4_Reconciled_W128_M0`"),
        ("B5b_Frozen_CSISV_Rel98", "`B5b_Frozen_CSISV_Rel98`"),
        ("B7_CPSEQ_M0", "`B7_CPSEQ_M0`"),
        ("B7b_CPSEQ_Rel98", "**`B7b_CPSEQ_Rel98` (Frozen)**"),
    ):
        r = all_h150[arm_name]
        lines.append(f"| `Holdout150` | {lbl} | {r['solved']}/120 | {r['false_served_on_negatives']} | {r['fp_mean']} | {r['tot_mean']} | {r['plans_total']} | {r['distinct_methods_v2_total']} |\n")
    for pname, pdict in (("`development_185`", all_d185), ("`Fresh64`", all_f64), ("`Fresh38_planner`", all_f38)):
        for arm_name, lbl in (("B7_CPSEQ_M0", "`B7_CPSEQ_M0`"), ("B7b_CPSEQ_Rel98", "**`B7b_CPSEQ_Rel98`**")):
            r = pdict[arm_name]
            lines.append(f"| {pname} | {lbl} | {r['solved']}/{r['evaluated_cases']} | {r['false_served_on_negatives']} | {r['fp_mean']} | {r['tot_mean']} | {r['plans_total']} | {r['distinct_methods_v2_total']} |\n")
    for arm_key, lbl in (("B0_HeuristicDisabled_M0", "`B0_HeuristicDisabled_M0`"), ("B1_Shipped_Optimized_M0", "`B1_Shipped_Optimized_M0`"), ("B2_Shipped_V5_Guided", "`B2_Shipped_V5_Guided`"), ("B4b_Reconciled_W128_Rel98", "`B4b_Reconciled_W128_Rel98`"), ("B7_CPSEQ_M0", "`B7_CPSEQ_M0`"), ("CPSEQ_SELECTED", "**`B7b_CPSEQ_Rel98` (Frozen)**")):
        r = f56_sum[arm_key]
        lines.append(f"| `Fresh56` | {lbl} | {r['pos_solved']}/50 | 0 ({r['neg_fail_closed_refused']}/6 neg) | {r['fp_mean']} | {r['tot_mean']} | {r['plans_total']} | {r['distinct_methods_v2_total']} |\n")

    lines.extend([
        "\n### Table 3 — Unconfounded Causal Contrasts (`C1`–`C8`, `Stage-A fp` & `W128 tot`, Recomputed `p_Holm` Matrix)\n",
        "| Contrast / Pool | Common N | W / T / L | Paired `p_Holm` (Wilcoxon) | Cluster Perm `p_Holm` | Paired `r_rb` | `Cliff d` (Unpaired) |\n",
        "|---|---:|---|---:|---:|---:|---:|\n",
    ])
    h150_holm = audit["a5_statistical_claims_correction"]["p_holm_audit"]["f3_pool_holm_matrix"]["Holdout150"]
    f56_holm = audit["a5_statistical_claims_correction"]["p_holm_audit"]["fresh56_confirmatory_holm_matrix"]
    lines.append(f"| `C1` (`B7_M0` vs `B0`) on `Holdout150` (`fp`) | 120 | — | {h150_holm['C1_CPSEQ_M0_vs_HeuristicDisabled']['wilcoxon_p_holm']:.3e} | {h150_holm['C1_CPSEQ_M0_vs_HeuristicDisabled']['cluster_perm_p_holm']:.5f} | {h150_holm['C1_CPSEQ_M0_vs_HeuristicDisabled']['paired_rank_biserial']} | {h150_holm['C1_CPSEQ_M0_vs_HeuristicDisabled']['cliffs_delta_unpaired']} |\n")
    lines.append(f"| `C2` (`B7_M0` vs `B4_M0`) on `Holdout150` (`fp`) | 120 | — | {h150_holm['C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0']['wilcoxon_p_holm']:.3e} | {h150_holm['C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0']['cluster_perm_p_holm']:.5f} | {h150_holm['C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0']['paired_rank_biserial']} | {h150_holm['C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0']['cliffs_delta_unpaired']} |\n")
    lines.append(f"| `C4` (`B7b_Rel98` vs `B7_M0`) on `Holdout150` (`fp`) | 120 | 59/61/0 (raw p={recomp['Holdout150']['rel98_vs_m0_fp_wilcoxon_p']:.3e}) | {h150_holm['C4_Rel98_on_CPSEQ']['wilcoxon_p_holm']:.3e} | {h150_holm['C4_Rel98_on_CPSEQ']['cluster_perm_p_holm']:.5f} | {h150_holm['C4_Rel98_on_CPSEQ']['paired_rank_biserial']} | {h150_holm['C4_Rel98_on_CPSEQ']['cliffs_delta_unpaired']} |\n")
    lines.append(f"| `C5` (`B7b` vs `B4b`) on `Holdout150` (`fp`) | 120 | — | {h150_holm['C5_CPSEQ_Rel98_vs_Reconciled_Rel98']['wilcoxon_p_holm']:.6f} | {h150_holm['C5_CPSEQ_Rel98_vs_Reconciled_Rel98']['cluster_perm_p_holm']:.1f} | {h150_holm['C5_CPSEQ_Rel98_vs_Reconciled_Rel98']['paired_rank_biserial']} | {h150_holm['C5_CPSEQ_Rel98_vs_Reconciled_Rel98']['cliffs_delta_unpaired']} |\n")
    lines.append(f"| `C8` (`B7b` vs `B5b_Frozen_CSISV`) on all 5 pools + `Fresh56` | 50–171 | 0/N/0 (exact parity) | 1.0 | 1.0 | — | 0.0 |\n")
    lines.append(f"| `Fresh56` `B7b` vs `B0` (`fp`) | 50 | 13/37/0 | {f56_holm['CPSEQ_SELECTED_vs_B0_HeuristicDisabled']['stage_a_wilcoxon_p_holm']:.6f} | {f56_holm['CPSEQ_SELECTED_vs_B0_HeuristicDisabled']['stage_a_cluster_perm_p_holm']:.6f} | — | — |\n")
    lines.append(f"| `Fresh56` `B7b` vs `B4b` (`fp`) | 50 | 3/47/0 | {f56_holm['CPSEQ_SELECTED_vs_B4b_Reconciled_Rel98']['stage_a_wilcoxon_p_holm']} | {f56_holm['CPSEQ_SELECTED_vs_B4b_Reconciled_Rel98']['stage_a_cluster_perm_p_holm']} | — | — |\n")
    lines.append(f"| `Fresh56` `B7b` vs `B7_M0` (`fp`) | 50 | 8/42/0 | {f56_holm['CPSEQ_SELECTED_vs_B7_CPSEQ_M0']['stage_a_wilcoxon_p_holm']:.7f} | {f56_holm['CPSEQ_SELECTED_vs_B7_CPSEQ_M0']['stage_a_cluster_perm_p_holm']:.7f} | — | — |\n")
    lines.append(f"| `W128` ON vs OFF (`tot`) on `development_185` | 171 (167 uniq) | 12/159/0 (12/155/0 dedup) | p={recomp['development_185']['w128_on_vs_off_tot_wilcoxon_p']:.9f} | — | -1.0 | — |\n")
    lines.append(f"| `W128` ON vs OFF (`tot`) on `Fresh38_planner` | 28 | 10/18/0 | p={recomp['Fresh38_planner']['w128_on_vs_off_tot_wilcoxon_p']:.8f} | — | -1.0 | — |\n")

    lines.extend([
        "\n### Table 4 — `O1/O2` Engineering Cost Reduction & `cProfile` Hard-59 Attribution (`B4`, `B5_Frozen_CSISV`, `B7_CPSEQ`)\n",
        f"- **Clean Wall Time (`hard59`):** `B4_Reconciled` = **{clean_hard59['reconciled_b4']} ms**, `B5_Frozen_CSISV` = **{clean_hard59['frozen_csisv_b5']} ms**, `B7_CPSEQ (O1+O2)` = **{clean_hard59['cpseq_o1_o2']} ms** (**{clean_hard59['speedup_vs_frozen_csisv']}x** vs B5, **{clean_hard59['ratio_vs_reconciled_b4']}** ratio vs B4).\n\n",
        "| Hot-Path Component (`cProfile hard59`) | `B4` cum ms (calls) | `B5_CSISV` cum ms (calls) | `B7_CPSEQ (O1+O2)` cum ms (calls) |\n",
        "|---|---:|---:|---:|\n",
    ])
    comps = cpseq_m0eff["cprofile_hard59_comparison"]["components"]
    for ck in ("compute_strategy_aware_heuristic_fast", "build_strategy_aware_prerequisite_plan", "_is_goal_satisfied_fast", "_resolve_line_obj_exact", "_resolve_plane_obj", "_resolve_object_by_ref", "Plane3.signed_eval"):
        cv = comps[ck]
        lines.append(f"| `{ck}` | {cv['b4_cum_ms']} ({cv['b4_calls']}) | {cv['b5_frozen_cum_ms']} ({cv['b5_frozen_calls']}) | {cv['cpseq_cum_ms']} ({cv['cpseq_calls']}) |\n")

    lines.extend([
        "\n### Table 5 — Multi-Goal Shared Prerequisite Intelligence (`MG_A`..`MG_E`)\n",
        "| Arm (`MG_dev18` / `wl13`) | `MG_dev18` Pos (`fp_mean` / `tot_mean`) | `wl13` Solved (`fp_mean` / `tot_mean`) | L0–L4 & Student Leak-Free |\n",
        "|---|---:|---:|---:|\n",
    ])
    for ak, wkey in (("MG_A_Base_NoShare_NoFocus", "MG_A_Base_NoShare_NoFocus"), ("MG_B_FocusOnly", "MG_B_FocusOnly"), ("MG_C_Reconciled_ShareFocus", "MG_C_Reconciled_ShareFocus"), ("MG_D_CPSEQ_M0_ShareFocus", "MG_D_CPSEQ_M0_ShareFocus"), ("MG_E_CPSEQ_Rel98_ShareFocus", "MG_E_CPSEQ_Rel98_ShareFocus")):
        dm = mg_dev[ak]
        wm = mg_wl[wkey]
        lines.append(f"| `{ak}` | {dm['positive_solved']}/14 ({dm['fp_exp_mean']} / {dm['tot_exp_mean']}) | {wm['solved']}/13 ({wm['fp_exp_mean']} / {wm['tot_exp_mean']}) | 14/14 & 13/13 (0 leak) |\n")

    lines.extend([
        "\n### Table 6 — Frozen `Rel98` Training Provenance, Feature Structure & Reproduction Verification\n",
        "| Metric / Property | Frozen Original (`7df41876`) | SRFRA Bounded Reproduction (`raw/rel98_reproduced_scratch_receipt.json`) |\n",
        "|---|---|---|\n",
        f"| Artifact & Weights SHA-256 | `efc30dde...` / `3417fb26...` | `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca` (`match={d6_rep['weights_sha256_exact_match']}`) |\n",
        f"| Architecture & Optimizer | `98D linear (hidden=0)`, Adam `lr=0.035, epochs=38, l2=1e-3, seed=20261224` | Bit-identical replay in `{d6_rep['reproduction_wall_ms']} ms` (`max_abs_diff={d6_rep['max_abs_weight_diff']}`, `cos={d6_rep['weight_cosine_similarity']}`) |\n",
        f"| Training Corpus (`pool_unified`) | `agci_train_a` ({d2_splits['agci_train_stage_a']['unique_problems']}) + `ms_dev_a` ({d2_splits['ms_dev_stage_a']['unique_problems']}) + `3*agci_train_b` ({d2_splits['agci_train_stage_b']['unique_problems']}) | Fresh56 Trajectory Match: **`{d6_rep['fresh56_pos_trajectory_match']}`**, 0 overlap w/ `Holdout150`/`Fresh56` |\n",
        f"| Long-Horizon & Conditional Check | `rel_predicate_state` 18/98 dims zero-weight; `rem>=2` acc `{rel98['d4_long_horizon_error_analysis']['min_remaining_ge_2_accuracy']}` | Conditional finetune ({d5_cand['training_meta']['training_pairs']} pairs): `val_cf=1.0`, `dev_slice=54/54` tied -> **`promoted={d5_cand['promoted']}`** |\n",
        "\n### Table 7 — Curved Multi-Action Suite & Hosted-Sphere Depth-Cap Attribution\n",
        "| Case / Subset | Frozen `B7b` (`max_depth=8`) | Ablated `max_depth=12, exp=600` | Exact Reference Match |\n",
        "|---|---|---|---|\n",
        "| 8 Solved Curved (`cone`, `frustum`, `cylinder`) | 8/8 solved; `fp` identical to `B7_M0`; 0 leak | — | Independent cone cuts `28`, `45` exact match |\n",
        f"| `CPSEQ_HOSTED_SPH_1` (3 goals combined) | `{sph1['ALL3_default_depth8']['status']}` (`250 exp`; indiv goals `3–12 exp`) | **`{sph1['ALL3_relaxed_depth12_e600']['status']}`** (`{sph1['ALL3_relaxed_depth12_e600']['expanded_states']} exp`, `{sph1['ALL3_relaxed_depth12_e600']['steps_plan1']} steps`) | `2a√41`, `100πa²`, `24a√34/17` |\n",
        f"| `CPSEQ_HOSTED_SPH_2` (3 goals combined) | `{sph2['ALL3_default_depth8']['status']}` (`250 exp`; indiv goals `3–12 exp`) | **`{sph2['ALL3_relaxed_depth12_e600']['status']}`** (`{sph2['ALL3_relaxed_depth12_e600']['expanded_states']} exp`, `{sph2['ALL3_relaxed_depth12_e600']['steps_plan1']} steps`) | `5a√2`, `34πa²`, `120a√769/769` |\n",
        "\n### Table 8 — Method-Equivalence (37 Pairs) & Auxiliary Quality Breakdown (`D1–D6`, 147 Cases)\n",
        f"- **37-Pair Equivalence (`{a4['evaluation_role_separation']['caveat']}`):** Pre-fix `{a4['evaluation_role_separation']['pre_fix_historical_eval']}` -> Post-fix regression **`37/37` binary (100%, 0 false splits/merges), `36/37` 4-class subtype (97.30%)** (`CP_EQ_05_comm_centroid_3pts` `TRIVIAL_REORDERING` vs `IDENTICAL_CORE_METHOD`).\n",
        f"- **Auxiliary Breakdown on 147 `D1–D6` Solved Cases (`251` plans, `B7b_CPSEQ_Rel98`):** `{edu['B7b_CPSEQ_Rel98']['uncached_l0_l4_passed_plans']}/251` L0–L4 passed, `{edu['B7b_CPSEQ_Rel98']['student_zero_leak_clean_cases']}/147` zero leak, `scalar_only_fake_aux_count = {edu['B7b_CPSEQ_Rel98']['scalar_only_fake_aux_count']}`, `continuity_issues = {edu['B7b_CPSEQ_Rel98']['continuity_issues_total']}`, `suppressed_redundant = {edu['B7b_CPSEQ_Rel98']['suppressed_redundant_aux_total']}` (`1_ESSENTIAL_MATH_PREREQUISITE=337`, `2_REQUIRED_CONSTRUCTION=19`, `3_REQUIRED_VISUAL=81`, `4_PEDAGOGICALLY_USEFUL=10`, `5_EQUIVALENT_DUPLICATE=67`).\n\n",
        "### Table 9 — Standalone Runtime (`4×4 Williams`), WL24 Phase-Profile, Windows Memory & Deadline Recovery\n",
        f"- **Host Environment:** `{rt_doc['environment']['os']}`, Python `{rt_doc['environment']['python']}`, Docker available=`{rt_doc['environment']['docker_daemon_available']}`. Background Windows CPU ranged `{min(rt_doc['williams_4x4_mp1']['cpu_load_samples_pct'])}%–{max(rt_doc['williams_4x4_mp1']['cpu_load_samples_pct'])}%` (`mp=1`) and `{min(rt_doc['williams_4x4_mp3']['cpu_load_samples_pct'])}%–{max(rt_doc['williams_4x4_mp3']['cpu_load_samples_pct'])}%` (`mp=3`) -> **`{rt_doc['verdict_summary']['windows_runtime_verdict']}`**, **`{rt_doc['verdict_summary']['linux_runtime_verdict']}`**.\n\n",
        "| Arm (`4×4 Williams` Single Confirmatory + WL24 `phase_profile`) | `mp=1` Round Mean (ms) | `mp=3` Round Mean (ms) | `hard59` `mp=3` p95 (ms) | `wl24` First Plan / Total Bundle Sum (ms) | `K32` Peak WS / Tracemalloc Peak |\n",
        "|---|---:|---:|---:|---:|---:|\n",
    ])
    for ak, lbl in (("B1_Shipped_V5", "`B1_Shipped_V5`"), ("B4b_Reconciled_W128_Rel98", "`B4b_Reconciled`"), ("B5b_Frozen_CSISV_Rel98", "`B5b_Frozen_CSISV`"), ("B7b_CPSEQ_Rel98", "**`B7b_CPSEQ_Rel98`**")):
        lines.append(
            f"| {lbl} | {w1_sum[ak]['wl185_round_wall_mean_ms']} | {w3_sum[ak]['wl185_round_wall_mean_ms']} (std {w3_sum[ak]['wl185_round_wall_std_ms']}) | "
            f"{h59_3[ak]['hard_case_p95_ms']} | {wl24_d[ak]['wl24_first_verified_plan_sum_ms']} / {wl24_d[ak]['wl24_complete_standalone_bundle_sum_ms']} (p95 {wl24_d[ak]['wl24_complete_bundle_case_p95_ms']}) | "
            f"{mem[ak]['peak_working_set_mib']} MiB / {mem[ak]['tracemalloc_peak_mib']} MiB |\n"
        )
    lines.append(
        f"- **WL24 Internal Solver Breakdown (`B7b_CPSEQ_Rel98`, Diagnostic `phase_profile`):** `candidate_gen={wl24_d['B7b_CPSEQ_Rel98']['wl24_cand_gen_sum_ms']} ms`, `exact_exec_verify={wl24_d['B7b_CPSEQ_Rel98']['wl24_exact_exec_and_verify_in_search_sum_ms']} ms`, `goal_compile_dedup={wl24_d['B7b_CPSEQ_Rel98']['wl24_goal_compile_and_dedup_sum_ms']} ms`, `policy_infer={wl24_d['B7b_CPSEQ_Rel98']['wl24_policy_inference_sum_ms']} ms`, `scene3d_compile={wl24_d['B7b_CPSEQ_Rel98']['wl24_presentation_and_scene3d_compile_sum_ms']} ms`, `uncached_L0_L4={wl24_d['B7b_CPSEQ_Rel98']['wl24_uncached_l0_l4_replay_sum_ms']} ms`, `student_proj={wl24_d['B7b_CPSEQ_Rel98']['wl24_student_projection_sum_ms']} ms`.\n"
    )
    lines.append(
        f"- **Deadline Recovery (`{rt_doc['deadline_cancellation_recovery']['probe_case_id']}`):** `1 ms` -> `{rt_doc['deadline_cancellation_recovery']['tight_1ms_status']}` in `{rt_doc['deadline_cancellation_recovery']['tight_1ms_elapsed_ms']} ms` (cooperative loop polling), recovered cleanly `{rt_doc['deadline_cancellation_recovery']['post_timeout_normal_status']}` (`{rt_doc['deadline_cancellation_recovery']['post_timeout_normal_ms']} ms`).\n\n"
    )

    lines.extend([
        "### Table 10 — Verified Primary-Source Literature Comparison (Bounded Novelty vs. Prior Art)\n",
        "| Reference | Primary Source Verified | Closest Mechanism | Boundary vs. Axo SS2 (`B7b_CPSEQ_Rel98`) |\n",
        "|---|---|---|---|\n",
        f"| Xu, Fern & Yoon (JMLR 2009) | `xu09c.html` (HTTP {lit_doc['ltr_prior_art_corrections']['xu_fern_yoon_jmlr2009_xu09c']['http_status']}) | Linear pairwise ranking for forward planning | Establishes linear LTR for beam/forward planning prior art; no 3D Gram geometry or student projection |\n",
        f"| Garrett et al. (IJCAI 2016) | `arXiv:1608.01302` (`{lit_doc['ltr_prior_art_corrections']['garrett_ijcai2016_arxiv_1608_01302']['verification_level']}`) | Ranking planning heuristics from features | Establishes LTR heuristic synthesis prior art |\n",
        "| iGeoTutor (Wang & Su, IJCAI 2015) / AGPT (2017) | OpenAlex `W2282070325` + `arXiv:1711.07154` | Educational 2D auxiliary tutoring (`n=78` study) | Establishes answer-free interactive tutoring prior art in 2D; lacks 3D Gram kernel + Stage-B multi-method equivalence |\n",
        "| AlphaGeometry / AG2 (2024–2025) / TongGeometry (`2412.10673`) | Crossref Nature DOI + `arXiv:2502.03544` | 2D Olympiad DDAR + neural LLM search | Not educational 3D K–12 multi-strategy bundle; cross-wall-clock comparison prohibited |\n",
        "| Geoint-R1 (`2508.03173`), Hilbert-Geo (`2605.16385`), Omni-Geo (`2610.04280`) | `FULL_TEXT_HTML_VERIFIED` | 3D solid auxiliary construction + `Lean 4`/CDL | Solver-centric (`RL`/`VLM`); does not isolate lightweight `98D` linear LTR + commutative Stage-B multi-plan projection |\n",
        "| SolidGeo (`2505.21177`), NeSyGeo (`2505.17121`), GeoGebra (`2201.07362`) | `FULL_TEXT_HTML_VERIFIED` | 3D spatial benchmark / multimodal / 2D DGS ATP | Complementary benchmarks / DGS environments |\n\n",
        "## I4. Ten Worked Real Construction Examples (Captured Live on `B7b_CPSEQ_Rel98`)\n",
        "| # | Case ID | Status (`exp fp/tot`, ms) | Plans / Methods | Verified Internal Result | `student-construction-bundle/1` Note |\n",
        "|---:|---|---|---:|---|---|\n",
    ])
    for idx_ex, ex in enumerate(examples, 1):
        ans_str = "; ".join(f"P{p['plan_index']}:{p['internal_verified_answers']}" for p in ex["plans"]) if ex["plans"] else "NO_PLAN (budget exhausted at depth 8)"
        steps_str = ", ".join(str(p["presentation_steps_count"]) for p in ex["plans"]) if ex["plans"] else "0"
        stu_note = f"No `answer`/`answers` key (`{ex['student_bundle_preview']['student_projection_version']}`; pres_steps={steps_str})" if ex.get("student_bundle_preview") else "Fail-closed (no leaked plan)"
        lines.append(
            f"| {idx_ex} | `{ex['case_id']}` | `{ex['status']}` (`{ex['first_plan_expanded_states']}/{ex['expanded_states']}`, {ex['wall_ms']} ms) | "
            f"{len(ex['plans'])} | `{ans_str}` | {stu_note} |\n"
        )

    lines.extend([
        "\n## I5. Standardized Bilingual Scientific Terminology Glossary (VI / EN)\n",
        "| Concept ID | Standardized English Term | Standardized Vietnamese Term |\n",
        "|---|---|---|\n",
        "| SS2 Subsystem | Learning-Guided Symbolic Construction Planning | Lập kế hoạch dựng hình ký hiệu có học hướng dẫn |\n",
        "| M0 Planner | Target-Resolved AND/OR Prerequisite Planner | Bộ lập kế hoạch điều kiện tiên quyết phân giải đích AND/OR |\n",
        "| Rel98 | 98-Feature Linear Ranking Policy (`hidden = 0`) | Chính sách xếp hạng tuyến tính 98 đặc trưng (`hidden = 0`) |\n",
        "| Stage A / Stage B | First Verified Plan Search / Multi-Strategy Continuation | Tìm phương án đúng đầu tiên / Mở rộng đa phương pháp |\n",
        "| W128 | Stage-B Stagnation Progress Window (`128` states) | Cửa sổ ngưỡng dừng đình trệ Giai đoạn B (`128` trạng thái) |\n",
        "| `O1/O2` | Exact Target-Key Cache & Compiled Goal Context | Bộ nhớ đệm khóa đích chính xác & ngữ cảnh mục tiêu biên dịch |\n",
        "| Exact Kernel | Exact Rational/Radical Chart-Metric Gram Kernel | Hạt nhân hình học chính xác hữu tỉ/căn thức theo mêtric Gram |\n",
        "| `L0–L4` | Strict Uncached Multi-Layer Proof & Scene Verification | Kiểm chứng độc lập không cache đa tầng L0–L4 |\n",
        "| Student Bundle | Answer-Free Interactive Construction Bundle (`student-construction-bundle/1`) | Gói hướng dẫn dựng hình không lộ đáp số cho học sinh |\n\n",
        "## I6. Complete Threats to Validity & Methodological Limitations\n",
        "1. **Dataset & Exposure Threats:** `ms_dev_stage_a` is inside `Rel98` training `pool_unified`, invalidating `development_185` as an out-of-sample `Rel98` test; `Holdout150`, `Fresh64`, `Fresh38`, and `Fresh56` have all been inspected during prior development cycles (`0` uninspected blind pools left in SS2 standalone).\n",
        "2. **Method Equivalence Adjudication Threat:** The 37-pair suite is an internal mathematical post-fix regression test without an external panel of mathematics educators.\n",
        "3. **Statistical Unit Threat:** Within `Holdout150`, `120` problems cluster into only `13` base structural templates (`cluster_perm p_Holm = 0.03125–1.0`); strong case-level significance does not imply large cluster-level sample size.\n",
        "4. **Model 2 Domain & Capacity Limits:** `Rel98` is strictly linear (`hidden = 0`) with 18 zero-weight `rel_predicate_state` features, `3/20` long-horizon misranks on `P75_05_dpp_rhomb`, and `NOT_ESTABLISHED` end-to-end gain on curved solids.\n",
        "5. **Operational Search & Deadline Bounds:** `max_depth=8` rejects valid >=9-step hosted-sphere combinations, and cooperative `planner.py:3325` polling gives ~1–3 ms timeout overshoot.\n",
        "6. **Runtime & Systems Limits:** Windows qualification is inconclusive due to 6%–83% background CPU contention and hard59 p95 CI95 upper 1.2241; Linux `4c/4g` is `NOT_MEASURED`; integrated HTTP student answer disclosure blocker and H-1 end-to-end validation remain outside standalone SS2.\n",
    ])
    return "".join(lines)


def _build_handoff(
    audit: dict[str, Any],
    manifest: dict[str, Any],
    rt_doc: dict[str, Any],
    reg_doc: dict[str, Any],
) -> str:
    prod_def = manifest["production_defaults_untouched"]
    contracts = manifest["contracts"]
    return "".join([
        "# SS2 Final Research Freeze & Coordinated Integration Handoff (`SRFRA`)\n\n",
        "## J1. Recoverable Baselines vs. Preferred Research Candidate\n",
        "| Role | Commit SHA | Tree State / Purpose | Integration Status |\n",
        "|---|---|---|---|\n",
        f"| Original Audited Integration Handoff | `{S.ORIG_INTEGRATION_COMMIT}` (`864cbe26`) | Preserves baseline `v5_shipped` / pre-CSISV integration reference (also ancestors `{S.SBRC_BASELINE_COMMIT[:8]}`, `{S.CIRC_BASELINE_COMMIT[:8]}`) | **Recoverable via Git** (NOT active default) |\n",
        f"| CPSEQ Exact Product Source Subject | `{S.CPSEQ_EVAL_COMMIT}` (`28b0d933`) | Last commit altering `backend/app/simulation/**` (`backend/app` tree `{reg_doc['git_source_equivalence']['backend_app_tree_eval']}`) | **Preferred SS2 Research Candidate `B7b_CPSEQ_Rel98`** |\n",
        f"| CPSEQ Final Documentation Commit | `{S.CPSEQ_FINAL_COMMIT}` (`4be8c6ce`) | Identical `backend/app` tree to `28b0d933` + CPSEQ evidence/tests | Ancestor of SRFRA freeze commit |\n\n",
        "## J2. Exact Effective Configuration & Crucial Plumbing Discovery\n",
        "```text\n",
        f"AXO_CONSTRUCTION_SEARCH_ENGINE = \"{S.CPSEQ_ENGINE}\"\n",
        f"AXO_MODEL2_POLICY_PROFILE      = \"{S.REL98_PROFILE}\"\n",
        f"Rel98 Artifact SHA-256         = \"{S.REL98_SHA256}\"\n",
        "Planner Defaults Preserved     = max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0\n",
        "```\n",
        "> [!IMPORTANT]\n",
        "> **Verified Config Plumbing Finding (`J2`):** Setting ONLY `AXO_MODEL2_POLICY_PROFILE=\"unified_rel98_consolidated\"` does **NOT** automatically match the research harness's deterministic work-unit cap! In `backend/app/simulation/construction/policy.py`, both `MODEL2_POLICY_PROFILES[\"unified_rel98_consolidated\"]` and `policy_guide_from_env()` leave `timeout_mode = \"wall_clock\"`, whereas all CPSEQ/SRFRA research evaluations explicitly override `timeout_mode = \"work_units\"` and `max_call_work_units = 4096`. Any future Coordinated System Integration wiring `B7b_CPSEQ_Rel98` must explicitly choose and test either `timeout_mode=\"work_units\"` (for cross-host determinism) or `timeout_mode=\"wall_clock\"` under target container telemetry.\n",
        f"- **Untouched Production Defaults Verified (`test_srfra_scientific_freeze_and_config.py`):** `DEFAULT_SEARCH_ENGINE = \"{prod_def['DEFAULT_SEARCH_ENGINE']}\"` · `DEFAULT_MODEL2_POLICY_PROFILE = \"{prod_def['DEFAULT_MODEL2_POLICY_PROFILE']}\"` · `CACHE_VERSION = {contracts['cache_version']}` · `operator_contract_hash_v2() = \"{contracts['operator_contract_hash_v2']}\"`. \n\n",
        "## J3. Unresolved Blockers Requiring Coordinated Integration / Owner Authorization\n",
        "1. **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (SS1/Backend/API Boundary):** Standalone SS2 `student-construction-bundle/1` prevents leakage at projection layer, but integrated FastAPI `POST /api/analyze` formatting and SS1/adapter integration require coordinated joint testing.\n",
        "2. **`LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`:** Docker daemon unavailable on Windows development host (`docker_daemon_available = False`); `4-vCPU / 4-GiB` Linux qualification remains mandatory before Candidate 167 promotion.\n",
        f"3. **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE` on Windows:** Host background CPU varied `{min(rt_doc['williams_4x4_mp3']['cpu_load_samples_pct'])}%–{max(rt_doc['williams_4x4_mp3']['cpu_load_samples_pct'])}%` and `hard59` `mp=3` `B7b/B5b` `p95 CI95 = {rt_doc['verdict_summary']['hard59_mp3_p95_ci95_b7b_over_b5b']}` exceeded `1.10`.\n",
        "4. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`:** Sealed integrated `H-1` corpus and `Model 1` (`backend/app/ai/**`) remain untouched by SS2.\n",
        "5. **`max_depth=8` Multi-Goal Operational Limit:** 3-goal hosted-sphere chains needing >=9 sequential construction steps hit resource caps unless budget/depth policy is explicitly revisited at system integration time.\n\n",
        "## J4. Governance & Authority Boundaries\n",
        "- `OWNER_INTEGRATION_APPROVAL_PENDING`: No promotion of `DEFAULT_SEARCH_ENGINE`, no Candidate 167 creation, no `CACHE_VERSION` bump, no merge to `main`, and no changes to `WT-MAIN` or `WT-03` were performed.\n\n",
        "## J5. Archive & Verification Recovery Commands\n",
        "```powershell\n",
        "# Verify in-repo deliverables, SHA-256 sums, path cleanliness, and recompute raw statistics:\n",
        "python backend/scripts/eval_tools/runs/scientific-research-freeze-reproducibility-audit/tools/reproduce_srfra.py --verify --recompute-stats --json\n",
        "# Recover exact evaluated product source code via Git:\n",
        f"git checkout {S.CPSEQ_EVAL_COMMIT} -- backend/app\n",
        "# Inspect freeze tests:\n",
        "pytest -c backend/pytest.ini -q backend/tests/geometry/test_srfra_scientific_freeze_and_config.py backend/tests/geometry/test_cpseq_acceptance_gates.py\n",
        "```\n",
    ])


def _build_master_report(
    audit: dict[str, Any],
    manifest: dict[str, Any],
    rel98: dict[str, Any],
    fail_doc: dict[str, Any],
    repro_doc: dict[str, Any],
    rt_doc: dict[str, Any],
    lit_doc: dict[str, Any],
    reg_doc: dict[str, Any],
    decision: dict[str, Any],
    cpseq_m0eff: dict[str, Any],
    cpseq_comp: dict[str, Any],
) -> str:
    recomp = repro_doc["f4_statistical_recomputation_summary"]
    w1_sum = rt_doc["williams_4x4_mp1"]["wl185_summary"]
    w3_sum = rt_doc["williams_4x4_mp3"]["wl185_summary"]
    wl24_d = rt_doc["wl24_phase_and_bundle_decomposition_mp3"]
    mem = rt_doc["windows_process_memory_and_tracemalloc_wl185"]
    rt_v = rt_doc["verdict_summary"]
    clean_h59 = cpseq_m0eff["cprofile_hard59_comparison"]["clean_wall_ms"]
    a3_d185 = audit["a3_w128_discrepancy_reconciliation"]["recomputed_by_pool"]["development_185"]
    a4 = audit["a4_method_equivalence_discrepancy"]
    d2_tr = rel98["d2_training_data_provenance"]
    d6_rep = rel98["d6_bounded_original_training_reproduction"]
    d4_lh = rel98["d4_long_horizon_error_analysis"]
    d5_c = rel98["d5_cpseq_conditional_training_negative_adoption"]
    sph1 = fail_doc["e1_to_e4_hosted_sphere_attribution"]["cases"][0]["ablation_runs"]
    sph2 = fail_doc["e1_to_e4_hosted_sphere_attribution"]["cases"][1]["ablation_runs"]
    e5 = fail_doc["e5_deadline_overshoot_and_reliability"]
    reg_eq = reg_doc["git_source_equivalence"]
    reg_pt = reg_doc["checks"]["pytest_targeted_freeze_and_docs"]["parsed_counts"]

    qas: list[tuple[int, str, str]] = [
        (1, "CPSEQ actual evaluated source là gì?", f"Exact product runtime subject được đo là commit **`{S.CPSEQ_EVAL_COMMIT}`** (`28b0d933`, tree `{reg_eq['backend_app_tree_eval']}`). Commit `{S.CPSEQ_FINAL_COMMIT}` (`4be8c6ce`) và SRFRA `HEAD` hiện tại giữ nguyên **0 thay đổi** trong `backend/app/` (`backend_app_tree_identical_all = {reg_eq['backend_app_tree_identical_all']}`). (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A2; `raw/srfra_regression_receipts.json`)"),
        (2, "W128 Development-185 có bao nhiêu wins, ties và losses?", f"Từ dữ liệu gốc `comparative_per_case_observations.json`: với `171` dòng solved trùng lặp vị trí lịch sử (positional) là **`12 wins / 159 ties / 0 losses`** (`tot_mean: 28.7544 -> 22.4327`, Wilcoxon `p = 0.000488281`, `r_rb = -1.0`); khi khử 4 `case_id` trùng lịch sử (`167` unique solved IDs) là **`12 wins / 155 ties / 0 losses`** (`29.3473 -> 22.8743`). Con số `7/164/0` trong văn xuôi CPSEQ Q2 đã được xác minh là lỗi ghi chép, còn toàn bộ raw & bảng Table 1 khớp `12/159/0`. (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A3)"),
        (3, "Trường hợp sai trong bộ 37 cặp method equivalence thuộc loại nào?", f"Trong bộ `37` cặp (post-fix `37/37 = 100%` binary, `36/37 = 97.30%` 4-class subtype), ca sai nhãn duy nhất là **`{a4['post_fix_subtype_mismatches'][0]['pair_id']}`**: vàng là `{a4['post_fix_subtype_mismatches'][0]['gold']}`, dự đoán hậu sửa là `{a4['post_fix_subtype_mismatches'][0]['post_fix_pred']}` (đều thuộc nhóm nhị phân `EQUIVALENT`, nên 0 false split và 0 false merge hậu sửa; lưu ý đây là post-fix regression nội bộ). (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A4)"),
        (4, "Những claims thống kê nào cần thu hẹp?", "Thu hẹp hai điểm: (i) Tuyên bố `p_Holm < 1e-6` CHỈ đúng cho Stage-A Wilcoxon cấp bài toán trên `development_185` (`C1, C3`) và `Holdout150` (`C1–C4`), KHÔNG đúng trên `Fresh38` (`min p_Holm = 3.24e-4`), `Fresh56` (`min p_Holm = 1.46e-3`; `vs B4b = 0.5`), `total_expanded`, hay permutation theo 13 cluster trên `Holdout150` (`min p_Holm = 0.03125`); (ii) `Fresh56` nay là corpus xác nhận lịch sử đã lộ diện (không gọi là blind test tương lai), tách biệt `Cliff's delta` (unpaired) với `r_rb` (paired) và báo cáo song song mẫu số toàn bộ input với `common_solved`. (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A5)"),
        (5, "Các bảng publication có tái lập được từ raw data không?", f"**Có — tái lập chính xác 100%** từ `comparative_per_case_observations.json` và `raw/srfra_comparative_per_case_minimal.json` qua `tools/reproduce_srfra.py --recompute-stats` (`exact_match_with_audited_tables = True`, khớp hoàn toàn mọi `W/T/L`, trung bình, trung vị, `p_value`, `r_rb`, `Cliff's d` trên cả 5 pool và parity 100% `B7b == B5b`). (`SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json` §F4; `raw/srfra_recomputed_stats.json`)"),
        (6, "Phương pháp target-resolved prerequisite planning được định nghĩa chính xác thế nào?", "Được hình thức hóa đầy đủ trong `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`: biểu diễn bài toán thành trạng thái hình học chính xác `S` trên khung mêtric Gram `G`, biên dịch tập mục tiêu `Q` bằng `CompiledStrategyGoalContext` (`O2`), rồi trên mỗi trạng thái xây dựng đồ thị điều kiện tiên quyết phụ thuộc đích AND/OR `G_req(S, Q)` (kèm cơ chế lazy closure `enable_lazy_pending_closure=True` và dùng chung nút tiên quyết đa mục tiêu `MG-1/MG-2`)."),
        (7, "M0 sử dụng actual search algorithm nào?", "**Informed Best-First Search** dùng `heapq` có ngưỡng chặn trùng lặp theo chữ ký chuẩn tắc trạng thái (strict visited signatures, không còn là blind UCS), kết hợp hàng đợi ưu tiên hai giai đoạn: **Stage A** tìm lời giải hợp lệ đầu tiên cực tiểu chi phí mở rộng, **Stage B** tiếp tục khám phá đa phương pháp (lọc trùng phương pháp qua `canonical_method_signature_v2`) tới `max_plans=3` hoặc cửa sổ dừng đình trệ `W128` (`planner.py`). (`FORMAL_CONSTRUCTION_PLANNING_METHOD.md` §3)"),
        (8, "Đóng góp riêng của Strategy-aware heuristic là gì?", f"Trên đối chứng `C2` (`B7_CPSEQ_M0` vs `B4_Reconciled_M0`) tại cùng `max_plans=3` và `W128`, strategy-aware heuristic giảm mean `fp` trên `Holdout150` từ `{cpseq_comp['arm_summaries_all_input_scope']['Holdout150']['B4_Reconciled_W128_M0']['fp_mean']}` xuống `{cpseq_comp['arm_summaries_all_input_scope']['Holdout150']['B7_CPSEQ_M0']['fp_mean']}` (`p_Holm = 5.40e-8` Wilcoxon, `r_rb = -1.0`), và trên `dev185` (`p_Holm = 1.32e-5`). (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json`; `FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` Table 2–3)"),
        (9, "O1/O2 cải thiện computational cost bao nhiêu?", f"Bảo toàn `0.0` sai khác điểm heuristic qua `8,672` kiểm tra và parity 100% số bước/phương án so với `B5_Frozen_CSISV`, đồng thời giảm clean wall-clock `hard59` từ **`{clean_h59['reconciled_b4']} ms` (`B4`)** và **`{clean_h59['frozen_csisv_b5']} ms` (`B5_CSISV`)** xuống **`{clean_h59['cpseq_o1_o2']} ms` (`B7_CPSEQ`)** (`{clean_h59['speedup_vs_frozen_csisv']}x` nhanh hơn `B5`, tỷ lệ `{clean_h59['ratio_vs_reconciled_b4']}` so với `B4`; giảm sâu cumulative time của `build_strategy_aware_prerequisite_plan` từ `1004.17 ms` -> `292.43 ms` và `_resolve_plane_obj` từ `609.64 ms` -> `106.19 ms`). (`FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` Table 4)"),
        (10, "M0 có mathematical guarantees và operational limitations nào?", "**Bảo đảm toán học:** tính đúng đắn hình học *soundness* và kiểm chứng bất biến `L0–L4` do mọi phép dựng thực thi trên hạt nhân `Fraction`/`Radical` Gram chính xác và không lộ đáp án ở `student-construction-bundle/1`. **Hạn chế vận hành:** tìm kiếm có chặn (`max_depth=8`, `max_expanded_states=250`, `max_candidate_operators=600`, `W128`) nên **không bảo đảm đầy đủ toàn cục (completeness) hay tối ưu toàn cục (global optimality)**. (`FORMAL_CONSTRUCTION_PLANNING_METHOD.md` §5)"),
        (11, "Rel98 thực sự được huấn luyện như thế nào?", f"Huấn luyện từ commit `{S.REL98_TRAIN_COMMIT}` bằng `_train_v5_model` (`run_amocl_cycle2_multiobjective_learning.py`): hồi quy logistic phân cặp tuyến tính có trọng số (`hidden = 0`, `L2 = {d2_tr and rel98['d1_original_training_provenance']['hyperparameters']['l2_regularization']}`, Adam `beta1=0.9, beta2=0.999, lr=0.035, epochs=38, seed=20261224`) sau chuẩn hóa z-score theo đặc trưng trên 98 chiều. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D1)"),
        (12, "Feature vector gồm những thành phần nào?", "`construction-policy-features/5` (`V5_RELATIONAL_FEATURE_NAMES`, **98 chiều**): loại đối tượng mục tiêu (`7`), siêu dữ liệu hành động/độ sâu/heuristic trạng thái (`14`), trạng thái vị từ quan hệ hiện tại `rel=...` (`18` chiều — mang trọng số `0.0` trong `Rel98`), đặc trưng khớp mục tiêu `g1_` (`6`), mật độ/liên kết đồ thị `g2_` (`11`), nguồn gốc/cũ mới `g3_` (`6`), chi phí/ngân sách `g4_` (`6`), tín hiệu hình học `v3_` (`8`), đặc trưng đồ thị tiên quyết `g6_prereq_` (`10`), và ngữ cảnh Stage-B `v5_` (`10`). (`FROZEN_SCIENTIFIC_METHOD_MANIFEST.json`)"),
        (13, "Supervision được tạo từ đâu?", "Tổng hợp trong `amocl_train_dev_v5_multiobjective.json` (`pool_unified = 306` nhóm gồm `agci_train_stage_a + ms_dev_stage_a + 3 * agci_train_stage_b`, `788` cặp có trọng số) từ các quỹ đạo dựng đã kiểm chứng (`VERIFIED_COST_DOMINANCE`, `VERIFIED_DIVERSITY_DOMINANCE`, `CENSORED_EFFORT_BOUND_DOMINANCE`) và nhãn phản chứng phản-thực từ bounded pure-M0 (`max_exp=250, depth=8`, chỉ là bounded search oracle chứ không phải global optimality oracle). (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D2–D3)"),
        (14, "Training/development/evaluation split có hợp lệ không?", "**Phân tách chặt với tập kiểm định ngoài, nhưng `dev185` bị lộ với train:** `amocl_train_dev_v5_multiobjective.json` có **0 bài toán trùng lặp** (`direct` và `ms_dev_` stripped) với `Holdout150`, `Fresh56`, và tập đa hành động mặt cong, nhưng **`ms_dev_stage_a` (`69` bài) nằm trong `pool_unified`**, nên `development_185` CHỈ là tập phát triển/hồi quy, tuyệt đối không dùng làm bằng chứng đánh giá tổng quát hóa độc lập cho `Rel98`. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D2)"),
        (15, "Có tái lập được original training pipeline không?", f"**Có — `TRAINING_PIPELINE_REPRODUCED`** trong một chạy sạch độc lập hết **`{d6_rep['reproduction_wall_ms']} ms`** trực tiếp từ script lịch sử & dữ liệu nguồn `amocl_train_dev_v5_multiobjective.json`. (`raw/rel98_reproduced_scratch_receipt.json`)"),
        (16, "Có tái lập được weights hoặc functional behavior không?", f"**Tái lập chính xác bit-per-bit (`WEIGHTS_BIT_IDENTICAL_REPRODUCED`):** `repro_weights_sha256 == orig_weights_sha256` (`{d6_rep['repro_weights_sha256'][:16]}...`), `max_abs_weight_diff = {d6_rep['max_abs_weight_diff']}`, `max_abs_mean_diff = {d6_rep['max_abs_mean_diff']}`, `weight_cosine_similarity = {d6_rep['weight_cosine_similarity']}`, và khớp quỹ đạo Stage-A/B trên **`{d6_rep['fresh56_pos_trajectory_match']}`** bài dương `Fresh56`. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D6)"),
        (17, "Long-horizon learned contribution đến mức nào?", f"**Có ích rõ trên bài đa diện sâu, chưa chứng minh trên mặt cong và giảm ở horizon xa:** giảm Stage-A `fp_mean` trên `Holdout150` (`9.0833 -> 5.6417`, `59W/61T/0L`, `p=1.96e-11`) và `Fresh56` (`4.70 -> 3.78`, `p_Holm=0.0234375`), đạt `{d4_lh['min_remaining_ge_2_accuracy']}` tại `min_remaining >= 2` và `{d4_lh['min_remaining_ge_3_accuracy']}` tại `>= 3` (cả 3 lỗi nằm tại `P75_05_dpp_rhomb` chọn `op.triangle_orthocenter` trước bước mặt phẳng/đường thẳng do 18 trọng số `rel=` bằng `0.0`). Trên mặt cong E2E không đổi `fp` (`8/8` hòa `M0`). (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D4)"),
        (18, "Tại sao giữ Frozen Rel98?", "Vì (i) tái lập bit-per-bit và nguồn gốc hoàn chỉnh; (ii) tạo mức giảm Stage-A `fp` ổn định không làm suy giảm tỷ lệ giải đúng trên khối đa diện; (iii) ứng viên conditional fine-tune thất bại tiêu chí kiểm định (Q19); và (iv) không phát sinh rủi ro phá vỡ hợp đồng hoặc sai lệch baseline. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D7)"),
        (19, "CPSEQ conditional candidate thất bại ở tiêu chí nào?", f"Dù vượt ngưỡng trigger `0.9` trên `long_horizon_ge2 = {d5_c['observed_accuracies']['long_horizon_ge2']}` và được fine-tune bằng `{d5_c['training_meta']['training_pairs']}` cặp, trên cả validation counterfactual (`43/43` = `1.0` vs `43/43` = `1.0`) lẫn lát cắt `60` bài dev (`{d5_c['e2e_dev_slice_check']['solved_cand']}/60`, `fp_sum = {d5_c['e2e_dev_slice_check']['fp_sum_cand']}` vs `{d5_c['e2e_dev_slice_check']['fp_sum_rel98']}`, `tot_sum = {d5_c['e2e_dev_slice_check']['tot_sum_cand']}` vs `{d5_c['e2e_dev_slice_check']['tot_sum_rel98']}`) đều **hòa tuyệt đối 0 cải thiện**, không đạt tiêu chí bắt buộc vượt trội rõ ràng (`promoted = False`). (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D5)"),
        (20, "Hai hosted-sphere failures thuộc layer nào?", f"**Layer ngân sách tìm kiếm / giới hạn độ sâu (`Search Budget / max_depth=8` trong `planner.py`)**, KHÔNG phải thiếu toán tử hay lỗi hạt nhân: cả 3 mục tiêu đơn lẻ của `CPSEQ_HOSTED_SPH_1` và `CPSEQ_HOSTED_SPH_2` giải trong `3–12` mở rộng; cặp `G0+G1` tốn `7` bước, `G0+G2` tốn `8` bước, còn tổ hợp cả 3 mục tiêu đòi hỏi tối thiểu **`9` bước dựng tuần tự** (`> max_depth=8`). Khi nới chỉ `max_depth=12` (bất biến mọi thứ khác), cả 2 bài giải hoàn hảo trong **`{sph1['ALL3_relaxed_depth12_e600']['expanded_states']}` mở rộng / `{sph1['ALL3_relaxed_depth12_e600']['steps_plan1']}` bước**, L0–L4 & student clean 100%. (`GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json` §E1–E4)"),
        (21, "Có cần mở rộng operator inventory không?", "**Không.** Tất cả toán tử cần cho mặt cầu ngoại tiếp tứ diện vuông, thiết diện mặt phẳng–mặt cầu và khoảng cách đã tồn tại và hoạt động chính xác khi không chạm trần `max_depth=8`. Giữ nguyên hợp đồng 33 toán tử & `operator_contract_hash_v2() = be5d09cbf387319c`."),
        (22, "Deadline hiện là cooperative hay hard?", f"**Cooperative polling timeout (tự kiểm tra đầu vòng lặp)** tại `planner.py:3325`, KHÔNG phải hard real-time preemption: đo thử probe `1.0 ms` trên `{e5['tight_1ms_probe_case']}` dừng ở `SEARCH_TIMEOUT` sau `{e5['tight_1ms_elapsed_ms']} ms` (~1–3 ms trễ cho 1 bước nguyên tử ban đầu), và phục hồi `GOAL_VERIFIED` bình thường ngay sau đó. (`GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json` §E5)"),
        (23, "Có genuine reliability defect cần sửa không?", "**Không có lỗi đúng đắn toán học hay rò rỉ bộ nhớ/ngoại lệ cần vá trong `backend/app/simulation/`.** Điểm yếu telemetry `phase_profile` trong harness đo kiểm `run_srfra_cycle4_runtime.py` (không phải code sản phẩm) đã được vá ở Cycle 4; mọi hành vi sản phẩm `max_depth=8` và cooperative deadline được khóa và ghi minh bạch làm giới hạn vận hành."),
        (24, "Những limitations nào cần giữ trong bài báo?", "6 giới hạn bắt buộc (đều có trong Table Limitations và Claim Matrix): (1) `ms_dev` overlap & exposure của 5 pool + Fresh-56; (2) internal post-fix regression trên 37-pair equivalence & thiếu cluster lớn (`13` cluster trên `Holdout150`); (3) tuyến tính `Rel98` (`hidden=0`, 18 trọng số `rel=`=0, mặt cong `NOT_ESTABLISHED`); (4) `max_depth=8` trên >=9 bước và cooperative deadline overshoot `1–3 ms`; (5) Windows `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` & Linux `NOT_MEASURED`; (6) chưa đo HTTP end-to-end SS1+SS2, `H-1`, hay lớp học thực tế."),
        (25, "Exact CPSEQ configuration đã được xác minh chưa?", "**Đã xác minh bằng test tự động (`test_srfra_scientific_freeze_and_config.py` — 4/4 PASS):** `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized-s2-cpseq-stage-b-progress`, `AXO_MODEL2_POLICY_PROFILE=unified_rel98_consolidated` (`SHA efc30dde...`), đồng thời phát hiện chi tiết plumbing quan trọng rằng `policy_guide_from_env()` mặc định `timeout_mode='wall_clock'`, cần truyền `timeout_mode='work_units', max_call_work_units=4096` để tái lập cấu hình nghiên cứu. Defaults sản phẩm giữ nguyên (`optimized`, `v5_shipped`, `CACHE_VERSION=166`). (`FROZEN_SCIENTIFIC_METHOD_MANIFEST.json`)"),
        (26, "Windows qualification có hợp lệ không?", f"**Chưa đạt chuẩn xác nhận kết luận chính thức (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`):** dù 4×4 Williams Latin Square đã cân bằng hoàn chỉnh thứ tự arm với trung bình vòng đo được `mp=1` (`B7b={w1_sum['B7b_CPSEQ_Rel98']['wl185_round_wall_mean_ms']} ms`, `B5b={w1_sum['B5b_Frozen_CSISV_Rel98']['wl185_round_wall_mean_ms']} ms`), `mp=3` (`B7b={w3_sum['B7b_CPSEQ_Rel98']['wl185_round_wall_mean_ms']} ms`, `B5b={w3_sum['B5b_Frozen_CSISV_Rel98']['wl185_round_wall_mean_ms']} ms`), `B7b/B5b mp=1 p95 CI95 = {rt_v['mp1_p95_ci95_b7b_over_b5b']}` và `mp=3 p95 CI95 = {rt_v['mp3_p95_ci95_b7b_over_b5b']}`, điều kiện máy yên tĩnh (`CPU <= 15%`) không đạt (`6%–83%` nhiễu nền OS) và `hard59 mp=3 B7b/B5b p95 CI95 = {rt_v['hard59_mp3_p95_ci95_b7b_over_b5b']}` vượt cận `1.10`. (`FINAL_RUNTIME_QUALIFICATION.json`)"),
        (27, "Linux 4c/4g có được đo không?", f"**Không — `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`.** Docker daemon trên máy kiểm thử không khả dụng (`dockerDesktopLinuxEngine` không tồn tại). Đây là blocker mở bắt buộc trước giai đoạn tích hợp Candidate 167. (`FINAL_RUNTIME_QUALIFICATION.json`)"),
        (28, "Planner và complete-bundle latency khác nhau thế nào?", f"Trên `WL24 (mp=3)` với `B7b_CPSEQ_Rel98`: tìm phương án đầu (`wl24_first_verified_plan_sum_ms`) chỉ hết **`{wl24_d['B7b_CPSEQ_Rel98']['wl24_first_verified_plan_sum_ms']} ms`** (`p95 = {wl24_d['B7b_CPSEQ_Rel98']['wl24_first_plan_p95_ms']} ms`), cộng Stage B (`{wl24_d['B7b_CPSEQ_Rel98']['wl24_stage_b_continuation_sum_ms']} ms`) thành tổng planner **`{round(wl24_d['B7b_CPSEQ_Rel98']['wl24_first_verified_plan_sum_ms'] + wl24_d['B7b_CPSEQ_Rel98']['wl24_stage_b_continuation_sum_ms'], 2)} ms`**; nhưng biên dịch Scene3D đa phương án (`{wl24_d['B7b_CPSEQ_Rel98']['wl24_presentation_and_scene3d_compile_sum_ms']} ms`), tái kiểm chứng `L0–L4` không cache (`{wl24_d['B7b_CPSEQ_Rel98']['wl24_uncached_l0_l4_replay_sum_ms']} ms`) và chiếu không lộ đáp án (`{wl24_d['B7b_CPSEQ_Rel98']['wl24_student_projection_sum_ms']} ms`) nâng tổng complete-bundle standalone lên **`{wl24_d['B7b_CPSEQ_Rel98']['wl24_complete_standalone_bundle_sum_ms']} ms`** (`p95 = {wl24_d['B7b_CPSEQ_Rel98']['wl24_complete_bundle_case_p95_ms']} ms`). (`FINAL_RUNTIME_QUALIFICATION.json`)"),
        (29, "Actual process memory là bao nhiêu?", f"Đo trực tiếp qua `kernel32.K32GetProcessMemoryInfo` + `tracemalloc` trên full `wl185` (`B7b_CPSEQ_Rel98`): Working Set sau chạy **`{mem['B7b_CPSEQ_Rel98']['working_set_after_mib']} MiB`** (trước chạy `{mem['B7b_CPSEQ_Rel98']['working_set_before_mib']} MiB`), Peak Working Set **`{mem['B7b_CPSEQ_Rel98']['peak_working_set_mib']} MiB`**, Pagefile `{mem['B7b_CPSEQ_Rel98']['pagefile_after_mib']} MiB`, Peak Python heap `tracemalloc` **`{mem['B7b_CPSEQ_Rel98']['tracemalloc_peak_mib']} MiB`**. (`FINAL_RUNTIME_QUALIFICATION.json`)"),
        (30, "Runtime claims nào đủ căn cứ công bố?", "Chỉ được công bố: (1) Clean `hard59` CPU speedup của `O1/O2` (`1.0414x` vs `B5`, `0.6114` ratio vs `B4`); (2) phân tách chi phí planner vs Scene3D/L0–L4/projection trên `WL24`; (3) bộ nhớ tiến trình Windows `~91.2 MiB peak WS` và `~11.9 MiB tracemalloc peak`; (4) cơ chế hủy cooperative `~2.2–2.5 ms`; đồng thời phải ghi rõ `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` và `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`."),
        (31, "Những primary sources nào đã được xác minh đầy đủ?", "Đã xác minh trực tiếp qua arXiv Atom + full-text HTML (`10` bài: `AG2 2502.03544`, `TongGeometry 2412.10673`, `Geoint-R1 2508.03173`, `SolidGeo 2505.21177`, `Hilbert-Geo 2605.16385`, `Omni-Geo 2610.04280`, `NeSyGeo 2505.17121`, `AGPT 1711.07154`, `GeoGebra Discovery 2201.07362`, `Garrett et al. 1608.01302`), JMLR mở (`xu09c.html` cho Xu, Fern & Yoon 2009 — sửa lỗi `xu09b.html` của CPSEQ), Crossref Nature DOI (`10.1038/s41586-023-06747-5`), và OpenAlex `W2282070325` cho `iGeoTutor` (IJCAI 2015, Paper #172; ghi nhận chưa parse local PDF vì `ijcai.org` reset TLS). (`PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md`)"),
        (32, "Nghiên cứu trước nào tương đồng nhất với phương pháp Axo?", "Tương đồng gần nhất phân làm 2 trục: (1) Về học xếp hạng tuyến tính trong lập kế hoạch heuristic là **Xu, Fern & Yoon (JMLR 2009, `xu09c.html`)** và **Garrett, Kaelbling & Lozano-Pérez (IJCAI 2016, `1608.01302`)**; (2) Về dựng phụ trợ 3D kèm kiểm chứng hình thức là **Geoint-R1 (2025)**, **Hilbert-Geo (2026)**, **Omni-Geo (2026)**; (3) Về giáo dục khám phá dựng phụ trợ không giải thay học sinh (trên 2D) là **iGeoTutor (2015)** & **AGPT (2017)**. (`PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md` §H3–H5)"),
        (33, "Khoảng trống nghiên cứu có còn đứng vững không?", "**Có trong phạm vi đã thu hẹp (`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE` & `SCIENTIFIC_NOVELTY_PARTIALLY_ESTABLISHED`):** Không được tuyên bố là người đầu tiên dùng linear LTR cho planning hay giáo dục dựng hình, nhưng giao điểm tích hợp *lập kế hoạch điều kiện tiên quyết AND/OR trên hạt nhân 3D Gram hữu tỉ/căn thức + Rel98 tuyến tính có kiểm soát + chuẩn hóa đa phương pháp giao hoán Stage B + gói dựng hình 3D hoàn chỉnh không lộ đáp án `student-construction-bundle/1`* là đóng góp tổ hợp có căn cứ."),
        (34, "Đóng góp khoa học chính xác của SS2 là gì?", "Tổ hợp chặt 4 lớp: (i) Phương pháp *Target-Resolved AND/OR Prerequisite Planning* `M0` + `W128`; (ii) Tăng tốc kỹ thuật `O1/O2` bảo toàn parity toán học tuyệt đối; (iii) Chính sách tuyến tính tái lập bit-per-bit `Rel98` (`hidden=0`) cho khối đa diện sâu; và (iv) Kiểm chứng không cache `L0–L4` + `canonical_method_signature_v2` + chiếu học sinh không lộ đáp án (`student-construction-bundle/1`). (`FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` §I1)"),
        (35, "Những kết quả nào đủ điều kiện đưa vào manuscript?", "Đủ điều kiện đầy đủ: (1) Định nghĩa hình thức toán học & độ phức tạp `M0 + Rel98`; (2) Đối chứng Stage-A/B trên 5 pool lịch sử + `Fresh56` kèm ma trận `p_Holm`, `r_rb`, `Cliff's d`, cluster permutation & giải trình phân tách vai trò dataset; (3) Hiệu năng & `cProfile` `O1/O2` trên `hard59`; (4) Truy xuất & tái lập bit-per-bit `Rel98`; (5) Phân tích thất bại có kiểm soát (`hosted-sphere max_depth=8 -> 12` & cooperative `1 ms` timeout) + 6/6 kiểm chứng toán độc lập + 10 ví dụ dựng hình thực + bộ tài liệu tham chiếu sơ cấp."),
        (36, "Những kết quả nào chưa đủ điều kiện công bố?", "KHÔNG đủ điều kiện khẳng định làm kết quả đạt/xác nhận trong manuscript (chỉ ghi ở Limitations/Pending): Windows `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`, `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`, tính tổng quát hóa E2E trên mặt cong (`NOT_ESTABLISHED`), đánh giá sư phạm/lớp học (`NOT_MEASURED`), kết quả HTTP đầu-cuối SS1+SS2, và bất kỳ đánh giá `H-1` độc lập nào."),
        (37, "Phạm vi bài báo nên giới hạn ở SS2 hay toàn hệ thống?", "**Giới hạn rõ ở SS2 (`Learning-Guided Symbolic Construction Planning` + Educational Simulation Verification/Projection) trên đầu vào cấu trúc đã xác minh**, đặt trong bối cảnh kiến trúc Neuro-Symbolic tổng thể của Axo (`Model 1` là biên ngoài SS1, nêu rõ các thành phần ngoài SS2 chưa đánh giá chung)."),
        (38, "Original integration baseline còn recoverable không?", f"**Còn recoverable nguyên vẹn qua Git:** `{S.ORIG_INTEGRATION_COMMIT}` (`864cbe26`, tổ tiên đã kiểm chứng của `HEAD`) cùng `DEFAULT_SEARCH_ENGINE='optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE='v5_shipped'`, `CACHE_VERSION=166` giữ nguyên chưa hề bị ghi đè. (`SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md` §J1)"),
        (39, "CPSEQ có đủ cơ sở làm preferred integration candidate không?", "**Có đủ cơ sở làm preferred *SS2 research integration candidate* (`B7b_CPSEQ_Rel98` trên `28b0d933`):** giữ `0` regressed solves, cải thiện mạnh Stage-A/B và `O1/O2`, vượt `100%` targeted regression (`55 passed`) và kế thừa trọn vẹn `14,058 passed / 0 failed` trên `backend/app` giống hệt từng byte, với điều kiện bắt buộc hoàn tất 3 bước kiểm định liên-tầng ở Q41 trước khi tạo Candidate 167 hay đổi defaults."),
        (40, "Có cần tiếp tục phát triển M0/Model 2 độc lập trước v1.0 không?", "**Không.** Chốt dừng phát triển thuật toán và huấn luyện Model 2 độc lập tại mốc SRFRA (`NO_ADDITIONAL_MODEL2_TRAINING_REQUIRED`). Mọi thay đổi tiếp theo chỉ diễn ra ở cửa sổ Coordinated Integration có Owner phê duyệt."),
        (41, "Những công việc nào còn phải chờ coordinated integration?", "(1) Nối & xác nhận `timeout_mode` (`work_units=4096` vs `wall_clock`) khi bật `unified_rel98_consolidated` trong môi trường serving; (2) Đóng blocker `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên luồng `POST /api/analyze` SS1+SS2; (3) Đo Linux `4-vCPU / 4-GiB` container qualification; (4) Đánh giá độc lập đầu-cuối trên `H-1` sau khi Owner cho phép."),
        (42, "Owner có thể bắt đầu viết bài báo từ bộ bằng chứng nào?", "Có thể bắt đầu viết ngay từ bộ khóa tại `tests/fixtures/geometry/runs/scientific-research-freeze-reproducibility-audit/`: (1) `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`; (2) `FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` (đủ 10 bảng, 10 ví dụ thực, glossary VI/EN & limitations); (3) `FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json`; (4) `PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md`; và kiểm tái lập 100% bằng `tools/reproduce_srfra.py --verify --recompute-stats --json`."),
    ]

    md: list[str] = [
        "# Final Master Report — Scientific Research Freeze & Reproducibility Audit (`SRFRA`)\n\n",
        f"- **Run ID:** `{S.RUN_ID}`\n",
        f"- **Stop State:** **`SESSION2_SCIENTIFIC_RESEARCH_FREEZE_AND_REPRODUCIBILITY_AUDIT_REVIEW`** · **Approval:** `OWNER_INTEGRATION_APPROVAL_PENDING`\n",
        f"- **Exact Frozen Evaluated Product Source Subject:** `{S.CPSEQ_EVAL_COMMIT}` (`backend/app` git tree `{reg_eq['backend_app_tree_eval']}` — bit-for-bit identical through `{S.CPSEQ_FINAL_COMMIT}` and SRFRA `HEAD`)\n",
        f"- **Frozen Method:** **`{manifest['selected_method']['candidate_arm']}`** (`{manifest['selected_method']['search_engine_id']}` + `unified_rel98_consolidated` `SHA efc30dde...`, `hidden = 0`)\n",
        f"- **Inherited Full Geometry Regression (on identical `backend/app`):** `14,058 passed, 6 skipped, 14 deselected, 13 xfailed, 2 warnings, 0 failed` (`CPSEQ`) · **SRFRA Targeted Checks:** Historical Freeze `PASS (11/11)`, Cache Lock `166 PASS`, Targeted Pytest **`{reg_pt['passed']} passed, {reg_pt['failed']} failed`**.\n\n",
        "## Executive Freeze Synthesis\n",
        "SRFRA đã kiểm toán và khóa phương pháp **`Learning-Guided Symbolic Construction Planning`** (`M0` Target-Resolved AND/OR Prerequisite Planning trên hạt nhân `Fraction`/`Radical` Gram chính xác + tối ưu kỹ thuật `O1/O2` + cửa sổ `W128` + `Rel98` tuyến tính 98 chiều `hidden=0`). Mọi sai lệch diễn giải của CPSEQ (`12/159/0` vs typo `7/164/0`, phạm vi `p_Holm < 1e-6`, URL `xu09c.html` & `iGeoTutor`, và `wl24 phase_profile`) đã được đính chính công khai mà không sửa bất kỳ byte bằng chứng lịch sử nào; toàn bộ trọng số `Rel98` (`3417fb26...`), `6/6` kiểm chứng toán độc lập bằng stdlib, `50/50` Fresh-56 và `37`-pair equivalence đã được tái lập trực tiếp; hai thất bại mặt cầu ngoại tiếp và deadline `1 ms` đã được định vị chính xác vào giới hạn vận hành (`max_depth=8` và cooperative loop polling).\n\n",
        "## §16 Final Acceptance Gates (`Gate A`–`Gate I`)\n",
        "| Gate | Verdict | Direct Evidence |\n",
        "|---|---|---|\n",
        "| Gate A — Baseline Integrity | **PASS** | `CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json`, `raw/srfra_regression_receipts.json` (`tree=38432de...`, `cache=166`) |\n",
        "| Gate B — Scientific Evidence Integrity | **PASS** | `CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` (`12/159/0` & dedup `12/155/0`, `36/37` / `37/37`, `p_Holm` bounded) |\n",
        "| Gate C — Formal Method | **PASS** | `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`, `FROZEN_SCIENTIFIC_METHOD_MANIFEST.json` |\n",
        "| Gate D — Model Reproducibility | **PASS** | `REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` (`cos=1.0, max_diff=0.0`, `50/50`) |\n",
        "| Gate E — Reliability | **PASS** | `GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json` (`depth=12 SOLVED`, `1 ms` recovery clean) |\n",
        "| Gate F — Scientific Reproducibility | **PASS** | `SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json`, `tools/reproduce_srfra.py` (`6/6` math, `5/5` stat pools) |\n",
        f"| Gate G — Runtime Qualification | **OPEN_LIMITATION** | `FINAL_RUNTIME_QUALIFICATION.json` (Windows `INCONCLUSIVE` CPU `{min(rt_doc['williams_4x4_mp3']['cpu_load_samples_pct'])}–{max(rt_doc['williams_4x4_mp3']['cpu_load_samples_pct'])}%`, Linux `NOT_MEASURED`, `91.195 MiB` peak WS) |\n",
        "| Gate H — Publication Integrity | **PASS** | `PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md`, `FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md`, `FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json` |\n",
        "| Gate I — Integration Handoff | **PASS** | `SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md`, `FINAL_RESEARCH_FREEZE_DECISION.json` (`OWNER_INTEGRATION_APPROVAL_PENDING`) |\n\n",
        "## §19 Final Acceptance Questions (`Q1`–`Q42`)\n\n",
    ]
    for num, qtext, ans in qas:
        md.append(f"### Q{num}. {qtext}\n{ans}\n\n")

    md.extend([
        "## §20 Final Verdicts & Explicitly NOT-Claimed Boundaries\n",
        "- **Issued Verdicts:** " + ", ".join(f"`{v}`" for v in decision["issued_verdicts"]) + ".\n",
        "- **Explicitly NOT Claimed:** " + ", ".join(f"`{v}`" for v in decision["explicitly_not_claimed_verdicts"]) + ".\n",
        "- **Final Stop Condition:** **`SESSION2_SCIENTIFIC_RESEARCH_FREEZE_AND_REPRODUCIBILITY_AUDIT_REVIEW`**.\n",
    ])
    return "".join(md)


def main() -> None:
    dirs = S.make_run_dirs()
    run_dir = dirs["run"]

    audit = _load_json(run_dir / "CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json")
    manifest = _load_json(run_dir / "FROZEN_SCIENTIFIC_METHOD_MANIFEST.json")
    rel98 = _load_json(run_dir / "REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json")
    fail_doc = _load_json(run_dir / "GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json")
    repro_doc = _load_json(run_dir / "SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json")
    rt_doc = _load_json(run_dir / "FINAL_RUNTIME_QUALIFICATION.json")
    lit_doc = _load_json(run_dir / "raw" / "srfra_literature_verification_receipt.json")
    examples_doc = _load_json(run_dir / "raw" / "srfra_representative_examples.json")
    reg_doc = _load_json(run_dir / "raw" / "srfra_regression_receipts.json")

    cpseq_comp = _load_json(S.CPSEQ_DIR / "CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json")
    cpseq_m0eff = _load_json(S.CPSEQ_DIR / "STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json")
    cpseq_mg = _load_json(S.CPSEQ_DIR / "MULTIGOAL_CONSTRUCTION_INTELLIGENCE_REPORT.json")
    cpseq_mod2 = _load_json(S.CPSEQ_DIR / "MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json")
    cpseq_fresh = _load_json(S.CPSEQ_DIR / "FRESH_STRUCTURAL_CONFIRMATORY_EVALUATION.json")
    cpseq_eq = _load_json(S.CPSEQ_DIR / "INDEPENDENT_METHOD_EQUIVALENCE_EVALUATION.json")

    now_utc = datetime.now(timezone.utc).isoformat()
    issued_verdicts = [
        "CPSEQ_SCIENTIFIC_EVIDENCE_RECONCILED",
        "SCIENTIFIC_METHOD_FROZEN",
        "FORMAL_METHOD_SPECIFICATION_VERIFIED",
        "FROZEN_REL98_PRESERVED",
        "REL98_TRAINING_PROVENANCE_RECOVERED",
        "TRAINING_PIPELINE_REPRODUCED",
        "SCIENTIFIC_RESULTS_REPRODUCED",
        "HOSTED_SPHERE_FAILURES_ATTRIBUTED",
        "COOPERATIVE_DEADLINE_LIMITATION_DOCUMENTED",
        "NO_ADDITIONAL_MODEL2_TRAINING_REQUIRED",
        "RUNTIME_NON_INFERIORITY_INCONCLUSIVE",
        "LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED",
        "RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE",
        "SCIENTIFIC_NOVELTY_PARTIALLY_ESTABLISHED",
        "PUBLICATION_EVIDENCE_FROZEN",
        "MANUSCRIPT_DRAFT_READY",
        "ORIGINAL_INTEGRATION_BASELINE_PRESERVED",
        "SS2_SCIENTIFIC_RESEARCH_BASELINE_READY",
        "SS2_FINAL_INTEGRATION_HANDOFF_READY",
        "OWNER_INTEGRATION_APPROVAL_PENDING",
    ]
    not_claimed = [
        "INTEGRATED_SYSTEM_QUALIFIED",
        "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED",
        "INDEPENDENT_H1_VALIDATED",
        "EXTERNAL_PEDAGOGICAL_EFFECTIVENESS_VERIFIED",
        "PRODUCTION_DEPLOYMENT_VERIFIED",
    ]

    decision = {
        "schema_version": "srfra-final-research-freeze-decision/1",
        "generated_at_utc": now_utc,
        "run_id": S.RUN_ID,
        "freeze_classification": "SCIENTIFIC_RESEARCH_METHOD_FREEZE_AND_INTEGRATION_HANDOFF",
        "evaluated_product_source_commit": S.CPSEQ_EVAL_COMMIT,
        "cpseq_final_commit": S.CPSEQ_FINAL_COMMIT,
        "srfra_base_commit": S.run_git(S.REPO_ROOT, "rev-parse", "HEAD"),
        "backend_app_tree_hash": reg_doc["git_source_equivalence"]["backend_app_tree_head"],
        "backend_app_identical_to_28b0d933": reg_doc["git_source_equivalence"]["backend_app_tree_identical_all"],
        "frozen_method": {
            "candidate_arm": manifest["selected_method"]["candidate_arm"],
            "subsystem_terminology": "Learning-Guided Symbolic Construction Planning",
            "search_engine": S.CPSEQ_ENGINE,
            "model2_profile": S.REL98_PROFILE,
            "rel98_artifact_sha256": S.REL98_SHA256,
            "rel98_weights_sha256": rel98["d1_original_training_provenance"]["weights_sha256"],
            "preserved_defaults": {
                **manifest["production_defaults_untouched"],
                "cache_version": manifest["contracts"]["cache_version"],
                "operator_contract_hash_v2": manifest["contracts"]["operator_contract_hash_v2"],
            },
        },
        "recoverable_original_integration_baseline": S.ORIG_INTEGRATION_COMMIT,
        "gates": {
            "Gate_A_Baseline_Integrity": "PASS",
            "Gate_B_Scientific_Evidence_Integrity": "PASS",
            "Gate_C_Formal_Method": "PASS",
            "Gate_D_Model_Reproducibility": "PASS",
            "Gate_E_Reliability": "PASS",
            "Gate_F_Scientific_Reproducibility": "PASS",
            "Gate_G_Runtime": "OPEN_LIMITATION_NON_INFERIORITY_INCONCLUSIVE_AND_LINUX_NOT_MEASURED",
            "Gate_H_Publication_Integrity": "PASS",
            "Gate_I_Integration_Handoff": "PASS",
        },
        "issued_verdicts": issued_verdicts,
        "explicitly_not_claimed_verdicts": not_claimed,
        "stop_state": "SESSION2_SCIENTIFIC_RESEARCH_FREEZE_AND_REPRODUCIBILITY_AUDIT_REVIEW",
        "approval_state": "OWNER_INTEGRATION_APPROVAL_PENDING",
    }

    claim_matrix = _build_claim_matrix(audit, manifest, rel98, fail_doc, repro_doc, rt_doc, lit_doc)
    pub_md = _build_publication_package(
        audit, manifest, rel98, fail_doc, repro_doc, rt_doc, lit_doc, examples_doc["examples"],
        cpseq_comp, cpseq_m0eff, cpseq_mg, cpseq_mod2, cpseq_fresh, cpseq_eq,
    )
    handoff_md = _build_handoff(audit, manifest, rt_doc, reg_doc)
    master_md = _build_master_report(
        audit, manifest, rel98, fail_doc, repro_doc, rt_doc, lit_doc, reg_doc, decision, cpseq_m0eff, cpseq_comp,
    )

    S.write_json_clean(run_dir / "FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json", claim_matrix)
    S.write_text_clean(run_dir / "FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md", pub_md)
    S.write_text_clean(run_dir / "SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md", handoff_md)
    S.write_text_clean(run_dir / "FINAL_MASTER_REPORT.md", master_md)
    S.write_json_clean(run_dir / "FINAL_RESEARCH_FREEZE_DECISION.json", decision)

    # First collect deliverables excluding run.json and SHA256SUMS.txt, write run.json, then hash everything into SHA256SUMS.txt
    deliverables = sorted(
        str(p.relative_to(run_dir)).replace("\\", "/")
        for p in run_dir.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.name not in ("run.json", "SHA256SUMS.txt")
    )
    deliverables = sorted(deliverables + ["run.json", "SHA256SUMS.txt"])
    run_meta = {
        "schema_version": "evaluation-run/1",
        "run_id": S.RUN_ID,
        "campaign": "Scientific Research Freeze & Reproducibility Audit (SRFRA)",
        "session": "Session 2 - Geometry & Model 2 Development",
        "branch": "feat/geometry-model2-development",
        "previous_campaign": "construction-planning-scientific-consolidation-efficiency-qualification",
        "evaluated_product_source_commit": S.CPSEQ_EVAL_COMMIT,
        "cpseq_final_commit": S.CPSEQ_FINAL_COMMIT,
        "finalized_at_utc": now_utc,
        "selected_candidate": manifest["selected_method"]["candidate_arm"],
        "stop_state": "SESSION2_SCIENTIFIC_RESEARCH_FREEZE_AND_REPRODUCIBILITY_AUDIT_REVIEW",
        "approval_state": "OWNER_INTEGRATION_APPROVAL_PENDING",
        "verdicts": {v: True for v in issued_verdicts} | {v: False for v in not_claimed},
        "deliverables": deliverables,
        "llm_calls": 0,
        "allow_live_ai": "0",
    }
    S.write_json_clean(run_dir / "run.json", run_meta)

    sha_lines: list[str] = []
    for rel in deliverables:
        if rel == "SHA256SUMS.txt":
            continue
        fp = run_dir / rel
        sha_lines.append(f"{_sha256_file(fp)}  {rel}\n")
    S.write_text_clean(run_dir / "SHA256SUMS.txt", "".join(sha_lines))
    print(f"SRFRA_CONSOLIDATION_DONE deliverables={len(deliverables)} sha_entries={len(sha_lines)}", flush=True)


if __name__ == "__main__":
    main()
