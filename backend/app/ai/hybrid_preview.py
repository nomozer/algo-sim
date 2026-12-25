"""Offline-only Route D boundary. Imported only by explicitly declared preview/diagnostic gates."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import json
import logging
import re
from typing import Any, Literal, NamedTuple
import unicodedata

from pydantic import BaseModel

from app.ai.fact_extraction import run_ai_fact_route, surface_fingerprint
from app.learner_messages import learner_reason
from app.simulation.geometry.exact import GeometryError
from app.simulation.geometry.metric import Metric, using
from app.simulation.semantic_program.pipeline_adapter import (
    compile_semantic_program_to_envelope, validate_semantic_envelope_config,
)

_log = logging.getLogger(__name__)

#: /2 (run `hybrid-preview-contract-hardening`): refusals carry `refusal_cause` and a classified `failure_category`.
ADAPTER_VERSION = "hybrid-preview-adapter/2"
ENVELOPE_VERSION = "hybrid-route-d-preview/1"


class HybridPreviewEnvelope(BaseModel):
    schema_version: Literal["hybrid-route-d-preview/1"] = ENVELOPE_VERSION
    envelope: dict[str, Any]
    route_d: dict[str, Any]


def preview_identity(contract: str = "flat") -> dict[str, str]:
    # Read owning modules at call time, so a new snapshot sees version changes.
    from app.simulation.geometry_functions import engine, planner, registry

    return {"registry_version": registry.REGISTRY_VERSION, "planner_version": planner.PLANNER_VERSION,
            "engine_version": engine.ENGINE_VERSION, "response_contract": contract,
            "extraction_surface": surface_fingerprint(contract), "adapter_version": ADAPTER_VERSION,
            "envelope_version": ENVELOPE_VERSION, "provider_mode": "OFFLINE_FIXTURE_ONLY"}


def preview_runtime_identity(policy) -> dict[str, Any]:
    surface = dict(policy.preview_surface) if policy.hybrid_preview_enabled else preview_identity(policy.response_contract)
    return {**surface, "enabled": policy.hybrid_preview_enabled, "fingerprint": policy.fingerprint(),
            "default_product_mode": "HYBRID", "product_enablement": "ACTIVE"}


class PreviewInvalid(ValueError):
    pass


class RefusalClass(NamedTuple):
    group: str
    failure_category: str
    refusal_cause: str
    message: str


#: Refusal groups (run `hybrid-preview-contract-hardening`): WHAT failed, in the vocabularies the product already emits and
#: the frontend already labels — `failure_category` of `error_codes.SEMANTIC_FAILURE_CATEGORY` / `pipeline` and
#: `refusal_cause` of `semantic_program/refusal_cause.py`. The group name is server-side only; `reason_code` stays exact.
#: `capability_gap` answers "can the machine execute this? — no"; it is never the verdict for a fault in the system's own
#: output, an unverified source or a missing certificate (`error_codes.py`).
_NHOM: tuple[tuple[str, str, frozenset[str], str], ...] = (
    ("CAPABILITY", "capability_gap", frozenset({
        "UNSUPPORTED_CAPABILITY", "UNSUPPORTED_BASE_SHAPE", "UNSUPPORTED_CENTROID", "UNSUPPORTED_MULTIPLE_BASES",
        "UNSUPPORTED_MULTIPLE_HEIGHTS", "UNSUPPORTED_PLANE", "UNSUPPORTED_REGULAR_POLYGON", "QUESTION_CONTEXT_UNSUPPORTED",
        "UNSUPPORTED_IRRATIONAL_LAYOUT", "UNSUPPORTED_VOLUME_RATIO", "IR_MEMORY_BUDGET_EXCEEDED",
        "BRIDGE_UNSUPPORTED_LENGTH_UNIT", "BRIDGE_CUT_EDGES_NOT_STATED", "BRIDGE_UNSUPPORTED_CURVED",
        "BRIDGE_UNSUPPORTED_DERIVED_SOLID", "BRIDGE_UNSUPPORTED_MEASUREMENT", "BRIDGE_UNSUPPORTED_PLANE_KIND",
        "BRIDGE_UNSUPPORTED_PREMISE", "BRIDGE_UNSUPPORTED_QUALIFIED_IDENTITY", "BRIDGE_UNSUPPORTED_RELATION",
        "BRIDGE_UNSUPPORTED_DESCRIBED_POINT",
        "PLAN_TOO_LARGE", "NO_SOLID", "NON_HOMOGENEOUS_LENGTHS", "CONDITIONAL_CLAUSE", "NEGATED_CLAUSE",
        "METRIC_REQUIRES_EUCLIDEAN_CHART",
        # curved slice (registry /23): what /4 cannot execute for a solid of revolution yet, or outside a·π·√b
        "BRIDGE_UNSUPPORTED_CURVED_COMPOSITE", "CURVED_RELATION_UNSUPPORTED", "CURVED_MEASURE_UNDEFINED",
        "EXACT_DOMAIN_EXCEEDED", "CURVED_SECTION_OUTSIDE_V1_CLOSURE", "CURVED_WORDING_UNSUPPORTED", "CURVED_MULTI_SECTION_UNSUPPORTED",
        # Route D's OUT_OF_SCOPE is the extraction escape `unsupported` ("this clause does not map to the function
        # library"), not the subject verdict of the scope gate: the preview runs no domain detection. `out_of_scope` would
        # tell the learner a geometry problem "belongs to another subject" (`learner_messages`: never).
        "OUT_OF_SCOPE"}),
     "Đề này cần một phép dựng hoặc một dạng câu hỏi mà hệ chưa hỗ trợ, nên hệ không dựng một hình gần đúng."),
    ("MISSING_DATA", "insufficient_specification", frozenset({
        "MISSING_DIMENSION", "UNDERDETERMINED_POINT", "PLANE_NOT_UNIQUE", "FOOT_NOT_DETERMINED", "AMBIGUOUS_FACT",
        "AMBIGUOUS_REFERENCE", "SECTION_NOT_CLOSED_ON_LATERAL_EDGES"}),
     "Dữ kiện hiện có chưa xác định được duy nhất hình cần dựng hoặc còn hiểu theo nhiều cách. AlgoSim không tự chọn số "
     "liệu hay cách hiểu thay em, nên không dựng hình."),
    ("INVALID_DATA", "geometry_generation_failed", frozenset({
        "INCONSISTENT_FACTS", "CURVED_PLANE_DOES_NOT_CUT", "CURVED_PLANE_TANGENT", "CURVED_SECTION_IS_A_BASE", "NON_POSITIVE_LENGTH", "INVALID_RATIO", "DEGENERATE_LINE", "PARALLEL_PLANES", "SKEW_NO_INTERSECTION",
        "SKEW_CLAIM_CONTRADICTED",
        "NON_COPLANAR_POINTS", "SECTION_EMPTY", "SECTION_PLANE_IS_FACE", "DERIVED_PLANE_IS_REFERENCE",
        "REGULAR_PYRAMID_NEEDS_REGULAR_BASE", "QUESTION_LOCAL_GIVEN_CONFLICT", "FOOT_NOT_IN_PLANE", "LINE_CONTAINED_IN_PLANE",
        "DEGENERATE_SOLID", "NON_POSITIVE_RESIDUAL_VOLUME", "OVERLAPPING_SUBTRACTED_SOLIDS", "RESIDUAL_CONTAINMENT_UNPROVED",
        "NO_CIRCUMSCRIBED_SPHERE", "NO_INSCRIBED_SPHERE",
        "PLANE_INTERSECTS_SPHERE_NOT_TANGENT", "PLANE_DOES_NOT_TOUCH_SPHERE",
        # polyhedral kernel (`GeometryError` codes Route D passes through unchanged)
        "DEGENERATE_POINTS", "COLLINEAR_POINTS", "PARALLEL_NO_INTERSECTION", "CONTAINED_INFINITE_INTERSECTION",
        "ZERO_VECTOR", "PLANE_EQUATION_DEGENERATE", "POLYGON_CHAIN_NOT_CONVEX", "MEASURE_UNDEFINED", "METRIC_NOT_EUCLIDEAN",
        "PLANE_DOES_NOT_CUT", "PLANE_TOUCHES_VERTEX", "PLANE_TOUCHES_EDGE", "SECTION_INTERSECTION_DEGENERATE",
        # stated cut edges of a derived plane (`DINH_CAT_CANH`) that the built figure contradicts
        "SECTION_VERTEX_OFF_EDGE", "LINE_PARALLEL_TO_PLANE", "DEGENERATE_DERIVED_SECTION", "SECTION_BOUNDARY_INCOMPLETE",
        "DEGENERATE_CONSTRUCTION", "LINES_NOT_SKEW"}),
     "Các dữ kiện dùng để dựng hình mâu thuẫn nhau hoặc làm hình suy biến, nên không có hình nào thoả tất cả. AlgoSim "
     "dừng lại thay vì dựng một hình sai."),
    ("SOURCE_UNVERIFIED", "verification_gap", frozenset({
        "QUOTE_NOT_IN_SOURCE", "UNKNOWN_LABEL", "PREDICATE_NOT_IN_QUOTE", "PLANE_NOT_IN_QUOTE", "ROLE_NOT_IN_QUOTE",
        "OBJECT_NOT_IN_QUOTE", "AMBIGUOUS_VALUE_QUOTE", "UNGROUNDED_VALUE", "SOURCE_OBJECT_MISMATCH",
        "SOURCE_PREMISE_UNREAD", "REQUEST_NOT_ANSWERED", "NOT_ASKED_IN_SOURCE", "QUESTION_LOCAL_GIVEN_UNVERIFIED",
        "GOAL_CLAUSE_NOT_PREMISE", "QUESTION_CLAUSE_NOT_PREMISE", "RESULT_BINDING_UNVERIFIED",
        "REPLAY_SOURCE_IDENTITY_MISMATCH"}),
     "Hệ chưa đối chiếu được đầy đủ dữ kiện với đề bài nên tạm dừng dựng hình."),
    ("RESULT_UNVERIFIED", "verification_gap", frozenset({
        "ENGINE_SELF_CHECK_FAILED", "ENGINE_IR_INVALID", "SCENE_BUILD_FAILED", "PREVIEW_RESULT_INVALID",
        "PREVIEW_METRIC_MISMATCH", "PREVIEW_DEPENDENCY_INVALID", "PREVIEW_ENVELOPE_INVALID", "PREVIEW_LENGTH_UNIT_INVALID",
        "PREVIEW_PROOF_TEXT_INVALID", "PREVIEW_VALIDATION_FAILED", "EXTRACTOR_INTERNAL_ERROR",
        "HYBRID_DEADLINE_EXCEEDED", "HYBRID_CANCELLED",
        # interpreter / kernel failures while building the figure: not an identity fault, not provably the data
        "ENGINE_EXECUTION_FAILED", "ROUTE_INTERNAL_ERROR", "MALFORMED_SOLID", "SECTION_CONSTRUCTION_INTERNAL_FAILURE", "POLYHEDRON_BOUNDARY_OPEN",
        "POLYHEDRON_NON_ORIENTABLE", "POLYHEDRON_DEGENERATE", "POLYHEDRON_FACE_NOT_PLANAR", "POLYHEDRON_FACE_NOT_SIMPLE"}),
     "Hệ đã thử dựng nhưng kết quả chưa qua được khâu kiểm chứng, nên không hiển thị hình chưa được kiểm."),
    ("INCONCLUSIVE", "verification_gap", frozenset({"PROOF_UNVERIFIABLE", "FIGURE_NOT_UNIQUE"}),
     "Hệ chưa có chứng chỉ để kết luận từ dữ kiện: kiểm tra trên một hình dựng chưa đủ để kết luận cho mọi hình thoả đề, "
     "nên hệ không đưa ra kết luận."),
    ("EXTRACTION_FAILED", "geometry_generation_failed", frozenset({
        "LIVE_AI_DISABLED", "PROVIDER_ERROR", "PROVIDER_BLOCKED", "PROVIDER_REFUSED", "PROVIDER_RESPONSE_INVALID",
        "RESPONSE_TRUNCATED", "MAX_TOKENS", "NO_CANDIDATE", "JSON_INVALID", "MALFORMED_RESPONSE_PART",
        "RESPONSE_CONTRACT_INVALID", "SCHEMA_INVALID", "FACT_INCOMPLETE", "MALFORMED_CURVED_SOLID", "DANGLING_DEPENDENCY", "DUPLICATE_CALL_ID",
        "DEPENDENCY_CYCLE", "UNKNOWN_DERIVED_REFERENCE", "DERIVED_REFERENCE_TYPE_MISMATCH", "AUXILIARY_LABEL_COLLISION",
        "AUXILIARY_RULE_MISMATCH", "AUXILIARY_ONLY_FUNCTION", "UNKNOWN_SOLID", "PRECONDITION_FAILED",
        "INTERNAL_FIELD_FROM_PROVIDER", "INVALID_TYPED_FACT_NEXT", "INVALID_PREMISE_ARGS", "INVALID_DESCRIBED_POINT",
        "INVALID_DERIVED_SECTION", "INVALID_RELATION_SPEC", "UNKNOWN_SOLID_ID", "UNKNOWN_VERTEX_REF",
        "BRIDGE_INCONSISTENT_SECTION", "SCHEMA_VERSION_MISMATCH", "ROUTE_LABEL_REQUIRED",
        "DUPLICATE_GOAL_ID", "DUPLICATE_SECTION_ID", "DUPLICATE_SOLID_ID", "EMPTY_SIMULATION_GOALS",
        "EMPTY_SOLIDS", "INVALID_MATH_GOAL", "INVALID_QUALIFIED_REF", "INVALID_SIMULATION_GOAL",
        "NO_RECORDED_EXTRACTION",
        "INVALID_SOLID_NOTATION", "INVALID_VERTEX_BINDING", "INVALID_VERTEX_CHAIN", "UNKNOWN_SECTION_ID"}),
     "Hệ chưa chuyển được đề này thành các dữ kiện dựng hình kiểm chứng được, nên không dựng hình."),
    ("INTEGRITY", "geometry_generation_failed", frozenset({
        "PREVIEW_IDENTITY_CHANGED", "PREVIEW_SURFACE_CHANGED", "PREVIEW_PROOF_STATUS_INVALID", "PREVIEW_DISABLED"}),
     "Kết quả dựng hình không còn khớp với phiên bản hoặc chứng nhận mà hệ đã kiểm, nên hệ không hiển thị hình."),
)
_FALLBACK = RefusalClass("FALLBACK", "geometry_generation_failed", "UNKNOWN",
                         "Hệ chưa dựng được hình đã kiểm chứng cho đề này, nên không hiển thị hình.")


_NEG_SEGMENT_LEN_RE = re.compile(
    r"(?<![A-Za-z0-9\\(.])([A-Z][0-9]?(?:'|′)?[A-Z][0-9]?(?:'|′)?)\s*=\s*[-−]\s*\d+(?:[.,]\d+)?(?=\s*(?:[.,;)\n]|$|(?:cm|dm|mm|m|a)\b|và\b|nhưng\b))",
)
_NEG_NAMED_MEASURE_RE = re.compile(
    r"\b(cạnh\s+đáy|cạnh\s+bên|cạnh|chiều\s+cao|bán\s+kính|đường\s+sinh|đường\s+kính)\s*(?:bằng|=)\s*[-−]\s*\d+(?:[.,]\d+)?(?=\s*(?:[.,;)\n]|$|(?:cm|dm|mm|m|a)\b|và\b|nhưng\b))",
    re.IGNORECASE,
)
_PRECEDING_DOT_PRODUCT_RE = re.compile(r"\b[A-Z][0-9]?(?:'|′)?[A-Z][0-9]?(?:'|′)?\s*\.$")
_PRECEDING_VECTOR_RE = re.compile(r"(?:vectơ|vector|\\vec|\\overrightarrow)\s*$", re.IGNORECASE)
_BINARY_OP_CHARS = frozenset("+-−*·×/^=")


def _de_ghi_do_dai_khong_duong_subjects(problem_text: str) -> list[str]:
    """Return subject labels when the server's own reader finds an explicit length ≤ 0 in the source premises
    (goal clause masked). Never fires on coordinates, vectors, length-difference/sum/dot-product equations,
    or positive measurements."""
    if not problem_text:
        return []
    from types import SimpleNamespace

    from app.simulation.semantic_program.refusal_cause import do_dai_de_ghi_khong_duong
    from app.simulation.semantic_program.shape_constraint import che_muc_tieu

    found = do_dai_de_ghi_khong_duong(SimpleNamespace(problem_text=problem_text))
    subjects: list[str] = list(found.get("reason_subjects") or []) if isinstance(found, dict) else []
    premises_only = che_muc_tieu(problem_text)
    for m in _NEG_SEGMENT_LEN_RE.finditer(premises_only):
        preceding = premises_only[:m.start()].rstrip()
        if preceding and (
            preceding[-1] in _BINARY_OP_CHARS
            or _PRECEDING_DOT_PRODUCT_RE.search(preceding)
            or _PRECEDING_VECTOR_RE.search(preceding)
        ):
            continue
        tok = m.group(1)
        if tok not in subjects:
            subjects.append(tok)
    for m in _NEG_NAMED_MEASURE_RE.finditer(premises_only):
        tok = re.sub(r"\s+", " ", m.group(1).strip().lower())
        if tok not in subjects:
            subjects.append(tok)
    return subjects


def _de_ghi_do_dai_khong_duong(problem_text: str) -> bool:
    """The SERVER's own reader finds a length ≤ 0 in the premises of the text. The extracted value alone proves nothing:
    `doc_so` refuses 0 before the source gate compares the value with its quote (review of this run)."""
    return bool(_de_ghi_do_dai_khong_duong_subjects(problem_text))


_MSG_DEDUCTION_CAPABILITY_GAP = (
    "Hệ đã đọc các giả thiết trong đề nhưng chưa có quy tắc suy diễn tất định cho tổ hợp quan hệ này, "
    "nên dừng lại thay vì dựng một hình gần đúng."
)
_MSG_SHAPE_INVARIANCE_UNCERTIFIED = (
    "Các giả thiết chưa cố định duy nhất hình dạng, và hệ chưa có chứng chỉ bất biến tổng quát cho đại lượng "
    "được hỏi nên tạm dừng thay vì kết luận từ hình mẫu."
)
_MSG_PROVED_UNDERDETERMINED_SOURCE = (
    "Các dữ kiện đã nêu trong đề chưa xác định duy nhất đại lượng hoặc hình cần dựng (tồn tại nhiều hình hợp lệ "
    "thỏa mọi giả thiết nhưng cho kết quả khác nhau). Em hãy kiểm tra và bổ sung số đo còn thiếu trong đề rồi gửi lại."
)

_SAFE_LABEL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9'′.]{0,16}$")


def _extract_missing_item_from_evidence(
    code: str,
    *,
    engine_reason: str | None = None,
    det_audit: dict | None = None,
) -> str | None:
    """Extract a concise, deterministic Vietnamese missing-item phrase strictly from verified engine/audit evidence.
    Never invents or infers a measurement value; returns None when evidence is non-specific."""
    raw = str(engine_reason or "").strip()
    if raw:
        # Strip leading internal call id prefix such as "c3: "
        cleaned = re.sub(r"^[a-z]\d+\s*:\s*", "", raw)
        m = re.search(r"chưa có dữ kiện cho chiều cao của\s+([A-Za-z][A-Za-z0-9'′]{0,8})", cleaned)
        if m and _SAFE_LABEL_RE.fullmatch(m.group(1)):
            return f"chiều cao của đỉnh {m.group(1)}"
        if "chưa có dữ kiện xác định chiều cao" in cleaned:
            return "chiều cao của khối hình"
        m = re.search(r"lăng trụ\s+([A-Za-z0-9'′.]{2,16})\s+chưa có chiều cao hay cạnh bên", cleaned)
        if m and _SAFE_LABEL_RE.fullmatch(m.group(1)):
            return f"chiều cao hoặc độ dài cạnh bên của lăng trụ {m.group(1)}"
        if "chưa có chiều cao hay cạnh bên" in cleaned:
            return "chiều cao hoặc độ dài cạnh bên của lăng trụ"
        if "thiếu bán kính" in cleaned:
            return "bán kính đáy của khối tròn xoay"
        if "thiếu chiều cao" in cleaned:
            return "chiều cao (hoặc đường sinh) của khối tròn xoay"
        if "đáy tam giác chưa xác định đủ ba cạnh" in cleaned:
            return "đủ số đo các cạnh (hoặc cạnh và góc) của mặt đáy tam giác"
        if "hình thang đáy thiếu tỉ số" in cleaned or "hình thang cân thiếu độ dài hai đáy" in cleaned:
            return "độ dài (hoặc tỉ số) hai đáy song song của hình thang"
        if "hình thang cân thiếu cạnh bên" in cleaned:
            return "cạnh bên, đường chéo hoặc góc ở đáy của hình thang cân"
        if "đáy hình thang vuông" in cleaned and "chưa biết" in cleaned:
            return "số đo các cạnh còn thiếu của mặt đáy hình thang vuông"
        m = re.search(r"chưa biết\s+([A-Z][A-Z0-9'′]{1,5})\s+và\s+([A-Z][A-Z0-9'′]{1,5})", cleaned)
        if m:
            return f"độ dài {m.group(1)} hoặc {m.group(2)}"

    det = det_audit if isinstance(det_audit, dict) else {}
    witness = str(det.get("witness_kind") or "")
    models = det.get("counterexample_models") if isinstance(det.get("counterexample_models"), list) else []
    trials = [str(item.get("trial") or "") for item in models if isinstance(item, dict)]

    if code == "PLANE_NOT_UNIQUE":
        return "điều kiện xác định duy nhất mặt phẳng (ví dụ 3 điểm không thẳng hàng hoặc điểm kèm quan hệ song song/vuông góc)"
    if code in ("UNDERDETERMINED_POINT", "FOOT_NOT_DETERMINED"):
        return "vị trí chân đường cao (hình chiếu của đỉnh lên đáy) hoặc quan hệ xác định điểm"
    if witness == "HOMOTHETY_SCALE_DEGREE_POSITIVE":
        return "ít nhất một kích thước độ dài làm chuẩn tỉ lệ (ví dụ cạnh đáy hoặc chiều cao)"
    if trials:
        if all("h2=" in t and "scale=" not in t and "shape" not in t and "tilt=" not in t for t in trials):
            return "chiều cao của khối hình (hoặc độ dài cạnh bên xác định chiều cao)"
        if any("tilt=" in t for t in trials):
            return "vị trí chân đường cao hoặc góc nghiêng của cạnh bên"
        if any("shape" in t for t in trials):
            return "số đo cạnh hoặc góc xác định hình dạng mặt đáy"
    if "Khối tròn xoay độc lập còn thiếu" in str(det.get("scope_note") or ""):
        return "bán kính đáy hoặc chiều cao/đường sinh của khối tròn xoay"
    if "Đề chỉ khai báo tên khối đa diện" in str(det.get("scope_note") or ""):
        return "hình dạng mặt đáy, số đo kích thước và vị trí đường cao của khối"
    return None


def describe_proved_underdetermined_message(
    code: str,
    *,
    engine_reason: str | None = None,
    det_audit: dict | None = None,
) -> str:
    """Build a learner-facing missing-data refusal that specifies deterministic missing evidence and distinguishes
    missing data for a numeric result vs missing data for building the 3D simulation."""
    missing_item = _extract_missing_item_from_evidence(code, engine_reason=engine_reason, det_audit=det_audit)
    det = det_audit if isinstance(det_audit, dict) else {}
    pos_goals = det.get("positive_degree_goal_ids")
    is_numeric_only_gap = (
        code == "MISSING_DIMENSION"
        and isinstance(pos_goals, list)
        and len(pos_goals) > 0
    )
    if is_numeric_only_gap:
        if missing_item:
            return (
                f"Đề bài còn thiếu dữ kiện để tính kết quả số chính xác: cần bổ sung {missing_item} "
                "(các giả thiết hiện có chưa cố định duy nhất đáp số). Hệ thống không tự thêm hay suy đoán "
                "số đo thay em — em hãy bổ sung dữ kiện này rồi gửi lại."
            )
        return (
            "Đề bài còn thiếu số đo để tính kết quả số chính xác (tồn tại nhiều hình hợp lệ thỏa mọi giả thiết "
            "nhưng cho đáp số khác nhau). Hệ thống không tự thêm số liệu thay em — em hãy bổ sung số đo còn thiếu rồi gửi lại."
        )
    if missing_item:
        return (
            f"Đề bài chưa đủ dữ kiện hình học để dựng mô hình 3D duy nhất: cần bổ sung {missing_item}. "
            "Hệ thống không tự đoán dữ kiện thay em — em hãy bổ sung điều kiện còn thiếu rồi gửi lại."
        )
    return _MSG_PROVED_UNDERDETERMINED_SOURCE


def classify_refusal(code: str, planner: dict | None = None, *, adapter: bool = False,
                     problem_text: str = "", details: dict | None = None,
                     local_complete: bool = False,
                     engine_reason: str | None = None) -> RefusalClass:
    """Group of a refusal from structured data only (never the `reason` prose). `adapter=True`: the preview's own check on
    a SERVED result raised it, so the code describes the system's output (a non-Euclidean chart there is a tampered scene,
    not contradictory givens). A `NEGATED_CLAUSE` that carries a negated observation was constructed and has no
    certificate (`function_route.run_fact_route`); without one the planner refused the clause as unsupported.
    `refusal_cause` is SOURCE only when the server reads the cause in `problem_text` itself or `local_complete` proves
    100% clause grounding with a machine-certified determinacy/contradiction witness."""
    if adapter and code == "METRIC_NOT_EUCLIDEAN":
        code = "PREVIEW_RESULT_INVALID"
    if code == "NEGATED_CLAUSE" and (planner or {}).get("negated_checks"):
        code = "PROOF_UNVERIFIABLE"
    det = (details or {}).get("determinacy_audit") if isinstance(details, dict) else None
    if not adapter and code in ("MISSING_DIMENSION", "UNDERDETERMINED_POINT", "FOOT_NOT_DETERMINED", "AMBIGUOUS_FACT") and isinstance(det, dict):
        if (
            det.get("status") == "UNPROVED_DUE_TO_CAPABILITY_GAP"
            and det.get("witness_kind") != "NO_VALID_VARIATION_CONSTRUCTED"
        ):
            msg = (
                _MSG_SHAPE_INVARIANCE_UNCERTIFIED
                if det.get("witness_kind") == "CONSTANT_ACROSS_SAMPLED_REALIZATIONS_UNPROVED_INVARIANCE"
                else _MSG_DEDUCTION_CAPABILITY_GAP
            )
            return RefusalClass("CAPABILITY", "capability_gap", "UNKNOWN", msg)
        if det.get("status") == "PROVED_UNDERDETERMINED" and local_complete:
            msg = describe_proved_underdetermined_message(code, engine_reason=engine_reason, det_audit=det)
            return RefusalClass("MISSING_DATA", "insufficient_specification", "SOURCE", msg)
    group = next(((name, category, message) for name, category, codes, message in _NHOM if code in codes), None)
    if group is None:
        return _FALLBACK
    name, category, message = group
    if code == "NON_POSITIVE_LENGTH" and _de_ghi_do_dai_khong_duong(problem_text):
        return RefusalClass(name, category, "SOURCE", learner_reason(
            {"status": "unsupported", "reason_code": code, "failure_category": category, "refusal_cause": "SOURCE"}))
    if local_complete and not adapter:
        if code == "PLANE_NOT_UNIQUE":
            msg = describe_proved_underdetermined_message(code, engine_reason=engine_reason, det_audit=det)
            return RefusalClass("MISSING_DATA", "insufficient_specification", "SOURCE", msg)
        if name == "INVALID_DATA":
            return RefusalClass(name, category, "SOURCE", message)
    return RefusalClass(name, category, "UNKNOWN", message)


def refine_refusal_response_for_learner(
    response: dict[str, Any],
    problem_text: str,
    receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """API-boundary presentation refinement for refused `/4` responses (zero impact on SERVED scenes or cache).

    - Upgrades raw `status="refused"` extraction/grounding refusals (e.g. non-positive length `SA = -2` rejected at
      grounding) into valid `status="unsupported"` learner envelopes with accurate `failure_category`/`refusal_cause`.
    - Enriches `SOURCE`-certified `insufficient_specification` refusals and `route-d-clarification/1` questions with
      deterministic missing-item evidence distinguishing missing data for numeric result vs building the 3D simulation.
    """
    if not isinstance(response, dict):
        return response
    rd = response.get("route_d")
    env = response.get("envelope")
    if not isinstance(rd, dict) or rd.get("status") != "REFUSED" or not isinstance(env, dict):
        return response

    out = deepcopy(response)
    out_rd = out["route_d"]
    out_env = out["envelope"]
    ref = out_rd.get("refusal") if isinstance(out_rd.get("refusal"), dict) else {}
    rec = receipt if isinstance(receipt, dict) else {}
    ref_code = str(ref.get("code") or ref.get("reason_code") or out_env.get("reason_code") or "").strip()
    det_audit = out_rd.get("determinacy_audit") or rec.get("determinacy_audit")
    engine_reason = rec.get("engine_refusal_reason") or ref.get("detail")

    # 1. Raw `status="refused"` envelope without learner wording, or grounding refusal caused by an explicit
    #    non-positive length in the source problem text (e.g. `SA = -2` rejected as `UNGROUNDED_VALUE`)
    non_pos_subjects = _de_ghi_do_dai_khong_duong_subjects(problem_text)
    explicit_non_pos_grounding = (
        ref_code in ("UNGROUNDED_VALUE", "EXTRACTION_FAILED", "INVALID_EXPRESSION")
        and bool(non_pos_subjects)
    )
    if out_env.get("status") == "refused" or not out_env.get("learner_reason") or explicit_non_pos_grounding:
        eff_code = "NON_POSITIVE_LENGTH" if non_pos_subjects else (ref_code or "EXTRACTION_FAILED")
        kind = classify_refusal(
            eff_code,
            out_rd.get("planner") if isinstance(out_rd.get("planner"), dict) else None,
            problem_text=problem_text,
            details={"determinacy_audit": det_audit} if isinstance(det_audit, dict) else None,
            local_complete=bool(eff_code == "NON_POSITIVE_LENGTH"),
            engine_reason=engine_reason if isinstance(engine_reason, str) else None,
        )
        msg = kind.message
        if eff_code == "NON_POSITIVE_LENGTH" and non_pos_subjects:
            msg = learner_reason(
                {
                    "status": "unsupported",
                    "reason_code": "NON_POSITIVE_LENGTH",
                    "failure_category": "geometry_generation_failed",
                    "refusal_cause": "SOURCE",
                    "reason_subjects": non_pos_subjects,
                }
            )
        out_env["status"] = "unsupported"
        out_env["reason_code"] = eff_code
        out_env["reason"] = msg
        out_env["learner_reason"] = msg
        out_env["failure_category"] = kind.failure_category
        out_env["refusal_cause"] = kind.refusal_cause
        if non_pos_subjects:
            out_env["reason_subjects"] = non_pos_subjects
        if isinstance(ref, dict):
            ref["code"] = eff_code
            ref["reason_code"] = eff_code
            out_rd["refusal"] = ref
        return out

    # 2. Certified missing-data refusal: supply specific deterministic missing item & numeric-vs-simulation wording
    if (
        out_env.get("failure_category") == "insufficient_specification"
        and out_env.get("refusal_cause") == "SOURCE"
        and ref_code in ("MISSING_DIMENSION", "UNDERDETERMINED_POINT", "FOOT_NOT_DETERMINED", "PLANE_NOT_UNIQUE", "FIGURE_NOT_UNIQUE")
    ):
        specific = describe_proved_underdetermined_message(
            ref_code,
            engine_reason=engine_reason if isinstance(engine_reason, str) else None,
            det_audit=det_audit if isinstance(det_audit, dict) else None,
        )
        out_env["reason"] = specific
        out_env["learner_reason"] = specific
        clar = out_rd.get("clarification")
        if isinstance(clar, dict) and clar.get("kind") != "unsupported":
            clar["question"] = specific
        if isinstance(ref, dict):
            if "clarification_question" in ref:
                ref["clarification_question"] = specific
            ref_clar = ref.get("clarification")
            if isinstance(ref_clar, dict) and ref_clar.get("kind") != "unsupported":
                ref_clar["question"] = specific
            out_rd["refusal"] = ref
    return out


def _refusal(code: str, policy, planner: dict | None = None, *, adapter: bool = False,
             problem_text: str = "") -> HybridPreviewEnvelope:
    kind = classify_refusal(code, planner, adapter=adapter, problem_text=problem_text)
    # Only verified observations survive a refusal: calls / trace / auxiliary carry model-supplied quotes that never
    # passed the source check (review of this run).
    kept = {k: deepcopy(v) for k, v in (planner or {}).items() if k in ("version", "goal_checks", "negated_checks")}
    return HybridPreviewEnvelope(envelope={"status": "unsupported", "reason_code": code, "reason": kind.message,
                                           "learner_reason": kind.message, "failure_category": kind.failure_category,
                                           "refusal_cause": kind.refusal_cause},
                                 route_d={"runtime_identity": preview_runtime_identity(policy), "planner": kept})


#: Backstop against narrative that presents a one-configuration observation as a proof; the primary guard is structural
#: (`proof_status` / `can_present_as_proven` in `adapt_result`). Matching runs on a DETECTION copy — NFKC (fullwidth
#: letters, compatibility dashes, Vietnamese letters composed), format characters (zero-width, soft hyphen) and the
#: combining marks NFKC could not compose (stray, e.g. U+034F) dropped, every dash folded to "-" — and never changes the
#: text that is served. Minus signs are math symbols (Sm) that NFKC keeps, so they are folded by name.
_GACH_TRU = frozenset("−➖˗⁃")   # MINUS SIGN, HEAVY MINUS SIGN, MODIFIER LETTER MINUS, HYPHEN BULLET
_CHUNG_MINH = r"chứng[\s\-_]*minh"
_LOI_CHUNG_MINH = re.compile(
    rf"(?:đã|được)\s*{_CHUNG_MINH}|{_CHUNG_MINH}\s*(?:thành\s*công|được|xong)|điều\s*phải\s*{_CHUNG_MINH}|đpcm")


def _ban_do(text: Any) -> str:
    """Detection copy of `text` (see `_LOI_CHUNG_MINH`)."""
    return "".join("-" if ch in _GACH_TRU or unicodedata.category(ch) == "Pd" else ch
                   for ch in unicodedata.normalize("NFKC", str(text))
                   if unicodedata.category(ch) not in ("Cf", "Mn")).casefold()


def _noi_chung_minh(text: Any) -> bool:
    return _LOI_CHUNG_MINH.search(_ban_do(text)) is not None


def _validate_scene(scene: dict) -> Metric:
    try:
        matrix = scene["chart_metric"]
        if len(matrix) != 3 or any(len(row) != 3 for row in matrix):
            raise ValueError("shape")
        metric = Metric(tuple(tuple(Fraction(v) for v in row) for row in matrix))
    except (KeyError, TypeError, ValueError, ArithmeticError, GeometryError):
        raise PreviewInvalid("METRIC_NOT_EUCLIDEAN") from None
    objects = {o["id"]: o for o in scene["objects"]}
    if not objects or len(objects) != len(scene["objects"]):
        raise PreviewInvalid("PREVIEW_DEPENDENCY_INVALID")
    born = {}
    steps = scene["formation"]["steps"]
    if not steps or not scene["events"]:
        raise PreviewInvalid("PREVIEW_DEPENDENCY_INVALID")
    for event in scene["events"]:
        index = event["step_index"]
        if type(index) is not int or not 0 <= index < len(steps):
            raise PreviewInvalid("PREVIEW_DEPENDENCY_INVALID")
        # Quantity/construction events may have no rendered object (existing Scene3D contract). A group event creates the
        # objects it lists (lateral edges of a derived solid): births are read as the timeline reads them (`objectsAt`).
        for obj in (event.get("object"), *(event.get("objects") or ())):
            if obj:
                born.setdefault(obj, index)
    for oid, obj in objects.items():
        for dep in obj.get("depends") or ():
            if dep not in objects or dep in born and (oid not in born or born[dep] >= born[oid]):
                raise PreviewInvalid("PREVIEW_DEPENDENCY_INVALID")
    return metric


def adapt_result(result, policy, problem_text: str = "") -> HybridPreviewEnvelope:
    """Retain the complete deterministic result in an explicit preview representation."""
    planner = deepcopy(result.planner or {})
    # The response reports the snapshot identity; it is only true if the code that ran still has that identity
    # (a Registry/Planner/Engine/extraction change mid-request, e.g. a hot reload, would otherwise be mislabelled).
    # A refusal before planning carries no planner version; one that did plan must name the snapshot's.
    snapshot = dict(policy.preview_surface)
    ran_planner = planner.get("version", snapshot.get("planner_version"))
    if preview_identity(policy.response_contract) != snapshot or ran_planner != snapshot.get("planner_version"):
        raise PreviewInvalid("PREVIEW_IDENTITY_CHANGED")
    for group in ("goal_checks", "negated_checks"):
        for observation in planner.get(group, {}).values():
            if observation.get("proof_status") != "UNVERIFIABLE" or observation.get("can_present_as_proven") is not False:
                raise PreviewInvalid("PREVIEW_PROOF_STATUS_INVALID")
    if result.status != "SERVED":
        return _refusal(result.code or "PREVIEW_RESULT_INVALID", policy, planner, problem_text=problem_text)
    if "version" not in planner:   # every served Route D result planned; one without a planner version is unattributable
        raise PreviewInvalid("PREVIEW_IDENTITY_CHANGED")
    if result.kernel_check is not True or result.spec is None or not result.scene3d:
        raise PreviewInvalid("PREVIEW_RESULT_INVALID")
    scene = deepcopy(result.scene3d)
    metric = _validate_scene(scene)
    if metric != result.chart_metric or metric.as_json() != result.metric:
        raise PreviewInvalid("PREVIEW_METRIC_MISMATCH")
    if result.ai.get("surface") != dict(policy.preview_surface).get("extraction_surface"):
        raise PreviewInvalid("PREVIEW_SURFACE_CHANGED")
    unit = scene.get("length_unit")
    if result.length_unit and (not unit or unit.get("symbol") != result.length_unit or unit.get("is_given") is not False):
        raise PreviewInvalid("PREVIEW_LENGTH_UNIT_INVALID")
    if not result.length_unit and unit:
        raise PreviewInvalid("PREVIEW_LENGTH_UNIT_INVALID")
    if any(answer.get("unit") != (result.length_unit if answer.get("dim") else None)
           for answer in result.answer_exact.values()):
        raise PreviewInvalid("PREVIEW_LENGTH_UNIT_INVALID")
    with using(metric):
        envelope = compile_semantic_program_to_envelope(result.spec)
    if validate_semantic_envelope_config(envelope["config"]) or envelope["config"]["execution_truncated"]:
        raise PreviewInvalid("PREVIEW_ENVELOPE_INVALID")
    envelope.update(domain="geometry", source="hybrid_route_d_preview", scene3d=scene)
    # No narrative generated from a one-configuration observation is a proof.
    envelope["description"] = "Quan sát mô hình dựng từ dữ kiện; các kiểm tra trên hình không phải chứng minh tổng quát."
    texts = [envelope["title"], envelope["description"]]
    texts += [frame.get("narration", "") for frame in envelope["config"]["frames"]]
    texts += [event.get(key, "") for event in scene["events"] for key in ("learner_text", "explanation")]
    texts += [step.get("learner_text", "") for step in scene["formation"]["steps"]]
    if any(_noi_chung_minh(t) for t in texts):
        raise PreviewInvalid("PREVIEW_PROOF_TEXT_INVALID")
    return HybridPreviewEnvelope(envelope=envelope, route_d={
        "runtime_identity": preview_runtime_identity(policy), "geometry_ir": result.spec.model_dump(mode="json"),
        "answers": deepcopy(result.answers), "answer_exact": deepcopy(result.answer_exact),
        "source_provenance": deepcopy(result.calls), "construction_trace": deepcopy(result.trace),
        "planner": {k: v for k, v in planner.items() if k != "search_telemetry"}, "length_unit": deepcopy(unit),
        "kernel_check": result.kernel_check,
    })


def run_preview(problem_text: str, fixtures: Any, policy) -> HybridPreviewEnvelope | None:
    """Finite JSON fixture data only: neither client data nor an API key can install a network transport."""
    if not policy.hybrid_preview_enabled:
        raise PreviewInvalid("PREVIEW_DISABLED")
    if type(fixtures) is not dict or problem_text not in fixtures or type(fixtures[problem_text]) is not dict:
        return None
    try:
        body = json.loads(json.dumps(fixtures[problem_text], allow_nan=False))
    except (TypeError, ValueError):
        return None
    try:
        result = run_ai_fact_route(problem_text, lambda payload: deepcopy(body), contract=policy.response_contract)
        return adapt_result(result, policy, problem_text)
    except PreviewInvalid as exc:
        return _refusal(str(exc), policy, adapter=True)
    except Exception as exc:  # noqa: BLE001
        # The boundary refuses malformed/tampered deterministic output, with no raw error/model text in HTTP; the
        # exception TYPE is logged server-side so an operator can tell an adapter bug from a tampered result.
        _log.warning("Route D preview validation failed: %s", type(exc).__name__)
        return _refusal("PREVIEW_VALIDATION_FAILED", policy, adapter=True)
