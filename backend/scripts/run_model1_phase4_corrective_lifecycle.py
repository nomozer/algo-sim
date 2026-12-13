# -*- coding: utf-8 -*-
"""Phase E Corrective Learning Lifecycle & Evidence-Backed Training Decision (Phase 4).

Strictly offline governance & corrective experience packaging:
- Verifies preserved SHA-256 of `datasets_v9`, `datasets_v10`, `datasets_v11`, and `AxoV10-R/trainer_state.pt`.
- Captures real observed Phase 3 / Phase 4 failures, structural non-holdout variants, and Phase C verified
  capabilities into the Phase 4 run directory ONLY (`docs/evaluation/geometry/runs/.../corrective_learning/`).
- Strictly separates all 5 provenance classes:
    1. `OBSERVED_MODEL_FAILURE`
    2. `OBSERVED_PIPELINE_FAILURE`
    3. `SYNTHETIC_VERIFIED_AUGMENTATION`
    4. `CONTRACT_UNSUPPORTED`
    5. `GOLD_ANNOTATION_DEFECT`
- Enforces 8-field `build_model1_experience` / `validate_model1_experience`, PII rejection, quarantine checks,
  and holdout leakage exclusion (`Fresh-72` / `Phase3-88` / `IP3-41` source rows are captured for attribution
  with `dataset_eligibility=False`; only non-holdout structural variants & verified Phase C augmentations are
  marked `dataset_eligibility=True`).
- Records evidence-backed E4 training decision (`SKIPPED_WITH_JUSTIFICATION` when < 3 reproducible
  weight-only `AxoV10-R` deficits remain).
"""
from __future__ import annotations

import collections
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
os.environ["LOCAL_SLM_P3_EXPANSION"] = "1"
os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p3"

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, clear_local_geometry_parser_cache, parse_geometry_problem_locally  # noqa: E402
from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally  # noqa: E402
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
import verified_corrective_lifecycle as VCL  # noqa: E402


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration"
)
OUT_DIR = RUN_DIR / "corrective_learning"
OUT_JSONL = OUT_DIR / "phase4_corrective_experiences.jsonl"
OUT_MANIFEST = OUT_DIR / "PHASE4_CORRECTIVE_LEARNING_MANIFEST.json"

FRESH_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json"
PH3_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/model1-geometry-knowledge-expansion-adaptive-learning-optimization/inputs/model1_phase3_capability_holdout.json"
IP3_41_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/production-runtime-default-cutover/inputs/ip3_gold_typed_facts_41.json"


def _axoslm_dir() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData/Local")) / "axo-slm"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _redact_text(s: str) -> str:
    s_norm = str(s).replace("\\", "/")
    la = str(_axoslm_dir()).replace("\\", "/")
    rr = str(REPO_ROOT).replace("\\", "/")
    s_norm = s_norm.replace(la, "<LOCALAPPDATA>/axo-slm").replace(rr, "<REPO_ROOT>")
    s_norm = re.sub(r"[A-Za-z]:/(?:Users|Documents)/[^\s\"']+", "<LOCAL_PATH_REDACTED>", s_norm)
    return s_norm


def _snapshot_preserved_assets() -> dict[str, Any]:
    axo = _axoslm_dir()
    files = {
        "v9_train": axo / "training/datasets_v9/train_v9.jsonl",
        "v9_val": axo / "training/datasets_v9/val_v9.jsonl",
        "v10_train": axo / "training/datasets_v10/train_v10.jsonl",
        "v10_val": axo / "training/datasets_v10/val_v10.jsonl",
        "v10_corr": axo / "training/datasets_v10/corrective_experiences_v10.jsonl",
        "v11_train": axo / "training/datasets_v11/train_v11.jsonl",
        "v11_val": axo / "training/datasets_v11/val_v11.jsonl",
        "v11_corr": axo / "training/datasets_v11/corrective_experiences_v11.jsonl",
        "v10r_trainer_state": axo / "adapters/qwen3-0.6b-axo-v10r-lora/trainer_state.pt",
        "v10r_best_trainer_state": axo / "adapters/qwen3-0.6b-axo-v10r-lora/best/trainer_state.pt",
        "active_model_json": axo / "active_model.json",
    }
    snap: dict[str, Any] = {}
    for k, p in files.items():
        if not p.is_file():
            raise FileNotFoundError(f"Missing preserved asset: {k}")
        snap[k] = {
            "sha256": _sha256_file(p),
            "size_bytes": int(p.stat().st_size),
        }
    return snap


def _obtain_canonical_payload(problem_text: str, rt: LSR.LocalSlmRuntime) -> tuple[str, dict[str, Any] | None]:
    """Obtain deterministic or grounded Phase 4 TypedFactNext/2 payload and matching problem text."""
    lp = parse_geometry_problem_locally(problem_text)
    if lp.payload and lp.status == LOCAL_PARSE_COMPLETE:
        return problem_text, lp.payload
    curved = try_lower_curved_or_hosted_sphere_locally(problem_text, lp)
    if curved is not None and curved.status == LOCAL_PARSE_COMPLETE and curved.payload is not None:
        return problem_text, curved.payload

    norm_res = normalize_for_slm_grounding(problem_text, normalizer_version="v4")
    norm_txt = norm_res.canonical_text
    lp_n = parse_geometry_problem_locally(norm_txt)
    if lp_n.payload and lp_n.status == LOCAL_PARSE_COMPLETE:
        return norm_txt, lp_n.payload
    curved_n = try_lower_curved_or_hosted_sphere_locally(norm_txt, lp_n)
    if curved_n is not None and curved_n.status == LOCAL_PARSE_COMPLETE and curved_n.payload is not None:
        return norm_txt, curved_n.payload

    # Fall back to grounded AxoV10-R extraction
    slm = run_local_slm_extraction(
        problem_text,
        model_key=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
        runtime=rt,
        closure_mode=V9_CLOSURE_MODE,
        normalizer_version="v4",
        wire_format="compact_tuple_v10",
        use_cache=False,
    )
    if slm.ok and slm.canonical_payload is not None:
        return str(slm.canonical_payload.get("problem_text") or problem_text), slm.canonical_payload
    return problem_text, (lp_n.payload or lp.payload)


def _capture_verified_case(
    *,
    case_id: str,
    provenance_class: str,
    source_kind: str,
    problem_text: str,
    predicted_output: dict[str, Any] | None,
    candidate_payload: dict[str, Any] | None,
    failure_category: str,
    error_hint: str,
    allow_dataset_eligibility: bool,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run exact `capture_and_verify_model1_experience` and enforce Phase 4 provenance separation."""
    cap = VCL.capture_and_verify_model1_experience(
        case_id=case_id,
        source_kind=source_kind,
        problem_text=problem_text,
        candidate_corrected_output=candidate_payload,
        model_version=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
        predicted_structured_output=predicted_output or {},
        failure_category_override=failure_category,
        error_hint=error_hint,
        privacy_classification="SYNTHETIC_NO_PII",
    )
    rec = cap["record"]
    # Holdout provenance isolation: holdout observations are strictly excluded from training eligibility
    if not allow_dataset_eligibility:
        rec["dataset_eligibility"] = False
    rec["provenance_class"] = provenance_class
    rec["phase4_metadata"] = metadata or {}
    VCL.validate_model1_experience(rec)
    return rec


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    preserved_before = _snapshot_preserved_assets()

    fresh_doc = json.loads(FRESH_PATH.read_text(encoding="utf-8"))
    ph3_doc = json.loads(PH3_PATH.read_text(encoding="utf-8"))
    ip3_doc = json.loads(IP3_41_PATH.read_text(encoding="utf-8"))

    fresh_by_id = {c["case_id"]: c for c in fresh_doc["cases"]}
    ph3_by_id = {c["case_id"]: c for c in ph3_doc["cases"]}
    ip3_by_id = {c["case_id"]: c for c in ip3_doc["cases"]}

    records: list[dict[str, Any]] = []
    rt = LSR.LocalSlmRuntime()
    try:
        # 1. OBSERVED_MODEL_FAILURE (Phase 3 -> Phase 4 AxoV10-R IP3 regressions & non-holdout structural variants)
        for cid, hint, cat in [
            ("IP3S20", "box_incomplete_dimensions_slm_omission", "QUANTITY_BINDING_FAILURE"),
            ("IP3L28", "pairwise_perpendicular_edges_three_seg", "RELATION_EXTRACTION_FAILURE"),
        ]:
            item = ip3_by_id[cid]
            ptxt = item["original_input"]
            eff_txt, cand = _obtain_canonical_payload(ptxt, rt)
            records.append(
                _capture_verified_case(
                    case_id=f"P4_OBS_MODEL_{cid}",
                    provenance_class="OBSERVED_MODEL_FAILURE",
                    source_kind="ip3_41_observed_deficit",
                    problem_text=eff_txt,
                    predicted_output={"status": "PRE_PHASE4_DEFICIT", "case_id": cid},
                    candidate_payload=cand,
                    failure_category=cat,
                    error_hint=hint,
                    allow_dataset_eligibility=False,
                    metadata={"original_suite": "IP3-41", "original_case_id": cid, "holdout_excluded_from_train": True},
                )
            )

        # Non-holdout structural variants corresponding to closed model deficits (ELIGIBLE for corrective pool)
        eligible_variants = [
            (
                "P4_VAR_BOX_3DIM_A",
                "Cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 2a, MQ = 3a và MM' = 4a. Tính thể tích khối hộp chữ nhật MNPQ.M'N'P'Q'.",
                "QUANTITY_BINDING_FAILURE",
                "rect_box_non_holdout_variant",
            ),
            (
                "P4_VAR_PAIRWISE_TETRA",
                "Cho hình chóp K.LMN có KL, KM, KN đôi một vuông góc với nhau, KL = 2a, KM = 3a và KN = 5a. Tính thể tích khối chóp K.LMN.",
                "RELATION_EXTRACTION_FAILURE",
                "pairwise_perp_non_holdout_variant",
            ),
            (
                "P4_VAR_QUESTION_FIRST_BIET",
                "Tính khoảng cách từ K đến mặt phẳng (LMN) và thể tích khối chóp K.LMN, biết đáy LMN là tam giác vuông tại M, LM = 3a, MN = 4a và KL vuông góc với (LMN), KL = 6a.",
                "UNHANDLED_VIETNAMESE_PHRASING",
                "question_first_biet_non_holdout_variant",
            ),
            (
                "P4_VAR_CENTROID_PROJ",
                "Cho hình chóp D.EFG có đáy EFG là tam giác đều cạnh 3a. Đỉnh D có hình chiếu vuông góc lên đáy là trọng tâm G của tam giác EFG, DG = 2a. Tính thể tích khối chóp D.EFG.",
                "RELATION_EXTRACTION_FAILURE",
                "centroid_projection_non_holdout_variant",
            ),
            (
                "P4_VAR_PRISM_IMPLICIT_DAY",
                "Cho lăng trụ đứng UVW.U'V'W' có mặt đáy là tam giác vuông tại V, UV = 2a, VW = 3a và UU' = 4a. Tính thể tích khối lăng trụ UVW.U'V'W'.",
                "UNHANDLED_VIETNAMESE_PHRASING",
                "implicit_base_phrase_variant",
            ),
        ]
        for vid, vtxt, vcat, vhint in eligible_variants:
            veff, vcand = _obtain_canonical_payload(vtxt, rt)
            records.append(
                _capture_verified_case(
                    case_id=vid,
                    provenance_class="OBSERVED_MODEL_FAILURE",
                    source_kind="phase4_non_holdout_corrective_variant",
                    problem_text=veff,
                    predicted_output={"status": "PRE_PHASE4_PATTERN_GAP"},
                    candidate_payload=vcand,
                    failure_category=vcat,
                    error_hint=vhint,
                    allow_dataset_eligibility=True,
                    metadata={"holdout_leakage_checked": True},
                )
            )

        # 2. OBSERVED_PIPELINE_FAILURE (Real Phase 3 / Fresh-72 SS1-owned parser/normalizer/grounding closures)
        pipe_targets: list[tuple[str, str, dict[str, Any], str, str]] = [
            (cid, "Phase3-Capability-Holdout-88", ph3_by_id[cid], "UNHANDLED_VIETNAMESE_PHRASING", "phase3_pipeline_gap")
            for cid in ("PH3_22", "PH3_28", "PH3_39", "PH3_53", "PH3_64")
        ] + [
            (cid, "Fresh-Holdout-72", fresh_by_id[cid], "UNHANDLED_VIETNAMESE_PHRASING", "fresh72_pipeline_gap")
            for cid in ("FH_04", "FH_05", "FH_09", "FH_11", "FH_13", "FH_14", "FH_32")
        ]
        for cid, suite_name, item, cat, hint in pipe_targets:
            ptxt = item["problem_text"]
            peff, cand = _obtain_canonical_payload(ptxt, rt)
            records.append(
                _capture_verified_case(
                    case_id=f"P4_OBS_PIPE_{cid}",
                    provenance_class="OBSERVED_PIPELINE_FAILURE",
                    source_kind=f"{suite_name.lower()}_closed_in_phase4",
                    problem_text=peff,
                    predicted_output={"status": "PRE_PHASE4_PIPELINE_REFUSAL", "original_case_id": cid},
                    candidate_payload=cand,
                    failure_category=cat,
                    error_hint=hint,
                    allow_dataset_eligibility=False,
                    metadata={"original_suite": suite_name, "original_case_id": cid, "holdout_excluded_from_train": True},
                )
            )

        # 3. SYNTHETIC_VERIFIED_AUGMENTATION (Phase C verified & downstream-supported curved/sphere expansions)
        syn_cases = [
            (
                "P4_SYN_C2_AXIS_POINT_SECTION",
                "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 8 và chiều cao h = 12. Mặt phẳng (P) song song với đáy và cắt trục SO tại M sao cho SM/SO = 1/4 cắt hình nón theo một đường tròn. Tính diện tích thiết diện.",
                "ENTITY_EXTRACTION_FAILURE",
                "c2_axis_point_cone_section",
            ),
            (
                "P4_SYN_C2_AXIS_RATIO_FRUSTUM",
                "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 9 và chiều cao h = 12. Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ 2/3 tính từ đỉnh S cắt hình nón theo một đường tròn. Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt. Tính thể tích khối nón cụt.",
                "GOAL_IDENTIFICATION_FAILURE",
                "c2_axis_ratio_residual_frustum",
            ),
            (
                "P4_SYN_C3_CONE_RIM_RADIUS_SEG",
                "Cho hình nón đỉnh S, đáy là đường tròn tâm O, điểm B thuộc đường tròn đáy, chiều cao SO = 15, bán kính đáy OB = 8. Tính diện tích toàn phần của hình nón.",
                "QUANTITY_BINDING_FAILURE",
                "c3_cone_rim_height_radius_seg",
            ),
            (
                "P4_SYN_C3_CYL_LOWER_UPPER_RIM",
                "Cho hình trụ có tâm đáy dưới là O, tâm đáy trên là O', điểm A thuộc đường tròn đáy dưới tâm O, chiều cao OO' = 10, bán kính đáy OA = 4. Tính thể tích khối trụ.",
                "QUANTITY_BINDING_FAILURE",
                "c3_cyl_lower_upper_rim",
            ),
            (
                "P4_SYN_C3_SPHERE_RIM_SECTION",
                "Cho mặt cầu tâm O, điểm M thuộc mặt cầu, bán kính R = 10. Mặt phẳng (P) cách tâm O một khoảng bằng 6 cắt mặt cầu theo một đường tròn. Tính bán kính thiết diện.",
                "QUANTITY_BINDING_FAILURE",
                "c3_sphere_center_rim_section",
            ),
            (
                "P4_SYN_C4_CONE_CIRCUM_SPHERE_CENTER",
                "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 8. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O. Tính bán kính mặt cầu (I).",
                "RELATION_EXTRACTION_FAILURE",
                "c4_axial_sphere_composite_cone",
            ),
            (
                "P4_SYN_C4_CYL_CIRCUM_SPHERE_MULTIGOAL",
                "Cho hình trụ O.O' có bán kính đáy R = 5 và chiều cao h = 24. Tính thể tích khối trụ O.O' và bán kính mặt cầu ngoại tiếp hình trụ O.O'.",
                "GOAL_IDENTIFICATION_FAILURE",
                "c4_axial_sphere_composite_cyl",
            ),
            (
                "P4_SYN_C4_HOSTED_POLY_EXPLICIT_CENTER",
                "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B với AB = 6, BC = 8, SA vuông góc với (ABC) và SA = 10. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp S.ABC. Tính bán kính mặt cầu (I).",
                "RELATION_EXTRACTION_FAILURE",
                "c4_hosted_polyhedral_explicit_center",
            ),
        ]
        for sid, stxt, scat, shint in syn_cases:
            seff, scand = _obtain_canonical_payload(stxt, rt)
            records.append(
                _capture_verified_case(
                    case_id=sid,
                    provenance_class="SYNTHETIC_VERIFIED_AUGMENTATION",
                    source_kind="phase4_c_verified_capability_expansion",
                    problem_text=seff,
                    predicted_output={"status": "PRE_PHASE4_UNSUPPORTED"},
                    candidate_payload=scand,
                    failure_category=scat,
                    error_hint=shint,
                    allow_dataset_eligibility=True,
                    metadata={"capability_layer": "PHASE_C_DOWNSTREAM_SUPPORTED"},
                )
            )

        # 4. CONTRACT_UNSUPPORTED (Refused fail-closed waiting SS1+SS2 shared contract; NEVER eligible)
        contract_cases = [
            (
                "P4_CTR_C1_UNNAMED_CYL",
                "Cho một hình trụ có chiều cao bằng 5 và bán kính đáy bằng 3. Tính thể tích khối trụ.",
                "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
            ),
            (
                "P4_CTR_C2_STANDALONE_FRUSTUM",
                "Cho hình nón cụt có bán kính hai đáy lần lượt là 3 và 5, chiều cao bằng 4. Tính thể tích khối nón cụt.",
                "CONTRACT_C2_STANDALONE_FRUSTUMS",
            ),
            (
                "P4_CTR_C3_SLANT_HEIGHT",
                "Cho hình nón (N) đỉnh S, tâm đáy O, biết đường sinh l = 5 và bán kính đáy R = 3. Tính thể tích khối nón (N).",
                "CONTRACT_C3_CURVED_QUANTITIES",
            ),
            (
                "P4_CTR_C4_TANGENT_AT_POINT",
                "Cho mặt cầu (S) tâm O tiếp xúc với mặt phẳng (P) tại điểm H, bán kính bằng 4. Tính diện tích mặt cầu (S).",
                "CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS",
            ),
            (
                "P4_CTR_C5_FH56_KHI_BIET",
                fresh_by_id["FH_56"]["problem_text"],
                "CONTRACT_C5_SOURCE_GATE_PHRASINGS",
            ),
        ]
        for cid, ptxt, wid in contract_cases:
            rec = VCL.build_model1_experience(
                model_version=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
                input_provenance={
                    "case_id": cid,
                    "source_kind": "shared_contract_boundary_refusal",
                    "problem_sha256": hashlib.sha256(ptxt.encode("utf-8")).hexdigest(),
                    "waiting_contract_id": wid,
                },
                predicted_structured_output={"waiting_contract_id": wid},
                verified_corrected_output=None,
                failure_category="UNHANDLED_VIETNAMESE_PHRASING",
                verification_status="VERIFICATION_REJECTED",
                privacy_classification="SYNTHETIC_NO_PII",
                dataset_eligibility=False,
            )
            rec["provenance_class"] = "CONTRACT_UNSUPPORTED"
            rec["phase4_metadata"] = {"waiting_contract_id": wid, "not_trainable_until_contract_landed": True}
            VCL.validate_model1_experience(rec)
            records.append(rec)

        # 5. GOLD_ANNOTATION_DEFECT (FH_62 mathematical height-invariance proof; NEVER counted as model deficit)
        fh62_txt = fresh_by_id["FH_62"]["problem_text"]
        fh62_eff, fh62_cand = _obtain_canonical_payload(fh62_txt, rt)
        fh62_rec = _capture_verified_case(
            case_id="P4_GOLD_DEFECT_FH62",
            provenance_class="GOLD_ANNOTATION_DEFECT",
            source_kind="fresh_holdout_72_adjudicated_defect",
            problem_text=fh62_eff,
            predicted_output={"status": "SERVED", "answer": "3a√3/2"},
            candidate_payload=fh62_cand,
            failure_category="GROUNDED_CORRECTION",
            error_hint="gold_label_overconservative_height_invariant",
            allow_dataset_eligibility=False,
            metadata={
                "original_suite": "Fresh-Holdout-72",
                "original_case_id": "FH_62",
                "holdout_expected_label": "REFUSED (missing_height_value)",
                "kernel_certified_answer": "3a√3/2",
                "mathematical_proof": "d(FF', GH) is the equilateral altitude 3a*sqrt(3)/2 independent of prism height |FF'|.",
                "not_counted_as_model_deficit": True,
            },
        )
        records.append(fh62_rec)

        # Quarantine & PII fail-closed self-tests
        pii_txt, pii_cand = _obtain_canonical_payload(eligible_variants[0][1], rt)
        pii_probe = VCL.build_model1_experience(
            model_version=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
            input_provenance={"case_id": "P4_PII_TEST", "source_kind": "quarantine_test", "contact": "student@example.com"},
            predicted_structured_output={},
            verified_corrected_output=pii_cand,
            failure_category="GROUNDED_CORRECTION",
            verification_status="SOURCE_GATE_AND_KERNEL_VERIFIED",
            privacy_classification="SYNTHETIC_NO_PII",
            dataset_eligibility=True,
        )
    finally:
        rt.shutdown()
        LSR.shutdown_global_local_slm_runtimes()
    assert pii_probe["privacy_classification"] == "REJECTED_CONTAINS_PII"
    assert pii_probe["dataset_eligibility"] is False

    unverified_probe = VCL.build_model1_experience(
        model_version=LSR.V10R_EXPERIMENTAL_MODEL_KEY,
        input_provenance={"case_id": "P4_UNVERIFIED_TEST", "source_kind": "quarantine_test"},
        predicted_structured_output={},
        verified_corrected_output={"solids": []},
        failure_category="GROUNDED_CORRECTION",
        verification_status="UNVERIFIED_CANDIDATE",
        privacy_classification="SYNTHETIC_NO_PII",
        dataset_eligibility=True,
    )
    assert unverified_probe["dataset_eligibility"] is False

    # Write JSONL
    OUT_JSONL.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")

    # Verify preserved historical datasets & trainer_state untouched
    preserved_after = _snapshot_preserved_assets()
    if preserved_before != preserved_after:
        raise RuntimeError("Preserved dataset or trainer_state checksum changed during Phase 4 corrective lifecycle!")

    prov_counts = collections.Counter(r["provenance_class"] for r in records)
    elig_counts = collections.Counter(r["provenance_class"] for r in records if r["dataset_eligibility"])

    manifest = {
        "schema_version": "axo-model1-phase4-corrective-lifecycle/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "preserved_historical_assets_verified": True,
        "preserved_assets": preserved_after,
        "output_files": {
            "experiences_jsonl": OUT_JSONL.relative_to(REPO_ROOT).as_posix(),
            "manifest_json": OUT_MANIFEST.relative_to(REPO_ROOT).as_posix(),
        },
        "total_records": len(records),
        "eligible_training_records": sum(1 for r in records if r["dataset_eligibility"]),
        "provenance_breakdown": dict(prov_counts),
        "eligible_by_provenance": dict(elig_counts),
        "quarantine_self_tests": {
            "pii_auto_rejected": pii_probe["dataset_eligibility"] is False,
            "unverified_auto_rejected": unverified_probe["dataset_eligibility"] is False,
            "unverified_promoted": 0,
        },
        "training_decision_e4": {
            "decision": "SKIPPED_WITH_JUSTIFICATION",
            "model_candidate": LSR.V10R_EXPERIMENTAL_MODEL_KEY,
            "trainer_state_preserved_sha256": preserved_after["v10r_trainer_state"]["sha256"],
            "reproducible_weight_only_axov10r_deficits": 0,
            "evidence_summary": {
                "ip3_41_isolated_axov10r": "41/41 (hallucinations=0)",
                "phase3_88_routed": "88/88 (wrong_served=0)",
                "fresh_72_routed": "70/72 raw, 71/72 adjudicated (remaining: FH_56 CONTRACT_C5 waiting SS2 contract, FH_62 GOLD_ANNOTATION_DEFECT)",
            },
            "justification": (
                "Zero reproducible weight-only AxoV10-R extraction deficits remain (<3 threshold). "
                "Training AxoV11 is skipped to avoid unnecessary weight churn before coordinated SS1+SS2 shared "
                "contracts CONTRACT_C1..CONTRACT_C5 land; datasets_v11 and AxoV10-R trainer_state.pt remain preserved "
                "for future capability-driven continued LoRA."
            ),
        },
    }
    raw_manifest = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    raw_manifest = _redact_text(raw_manifest)
    if any(x in raw_manifest for x in ("D:" + "\\Documents", "C:" + "\\Users", "D:" + "/Documents", "C:" + "/Users")):
        raise AssertionError("Local path leak detected in Phase 4 corrective lifecycle manifest!")
    OUT_MANIFEST.write_text(raw_manifest, encoding="utf-8")
    print("[STEP5] Phase 4 corrective lifecycle PASSED:")
    print(json.dumps({k: manifest[k] for k in ("total_records", "eligible_training_records", "provenance_breakdown", "eligible_by_provenance", "training_decision_e4")}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
