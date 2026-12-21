"""Strict validation, sanitization, and provenance resolution for shared simulation snapshots.

Contract: `simulation-share-snapshot/1`.
Zero geometry generation or AI calls occur here; only pre-validated simulation outputs are
verified, scrubbed of PII/internal metadata, and serialized deterministically.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.persistence.classroom_models import LearningHistoryEntry
from app.persistence.step_edit_models import StepEditSessionRecord
from app.simulation.semantic_program.scene3d import RENDER_HINT

SHARE_SNAPSHOT_SCHEMA_VERSION = "simulation-share-snapshot/1"
SUPPORTED_SHARE_SCHEMA_VERSIONS: frozenset[str] = frozenset(
    {SHARE_SNAPSHOT_SCHEMA_VERSION}
)

MAX_SHARE_SNAPSHOT_BYTES = 1_500_000
MAX_JSON_DEPTH = 18
MAX_JSON_NODES = 50_000
MAX_SCENE_OBJECTS = 600
MAX_SCENE_EVENTS = 400
MAX_OBJECT_ID_LEN = 128
MAX_TITLE_LEN = 240
MAX_STATEMENT_LEN = 20_000
MAX_STEP_OVERRIDES = 80
MAX_OVERRIDE_TEXT_LEN = 600
_ALLOWED_SCENE3D_TYPES: frozenset[str] = frozenset(RENDER_HINT.keys()) | frozenset(
    {
        "point",
        "segment",
        "line",
        "ray",
        "plane",
        "polygon",
        "circle",
        "ellipse",
        "ball",
        "sphere",
        "cone",
        "cylinder",
        "arc",
        "angle",
    }
)

_SOURCE_KEY_RE = re.compile(r"^[A-Za-z0-9:_-]{1,128}$")
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9:._-]{1,120}$")

# Sensitive/internal keys that must NEVER survive into a public snapshot.
_STRIPPED_PRIVATE_KEYS: frozenset[str] = frozenset(
    {
        "analysis",
        "debug",
        "debug_info",
        "debugInfo",
        "trace",
        "traces",
        "adaptive_telemetry",
        "adaptiveTelemetry",
        "wire_diagnostics",
        "wireDiagnostics",
        "local_diagnostics",
        "localDiagnostics",
        "raw_prompt",
        "rawPrompt",
        "system_prompt",
        "systemPrompt",
        "internal_metadata",
        "internalMetadata",
        "owner_email",
        "ownerEmail",
        "email",
        "user_id",
        "userId",
        "owner_id",
        "ownerId",
        "owner_user_id",
        "ownerUserId",
        "session",
        "session_token",
        "sessionToken",
        "token",
        "password",
        "password_hash",
        "api_key",
        "apiKey",
        "authorization",
        "__proto__",
        "constructor",
        "prototype",
    }
)
_STRIPPED_PRIVATE_KEYS_LOWER: frozenset[str] = frozenset(k.lower() for k in _STRIPPED_PRIVATE_KEYS)


class SnapshotValidationError(ValueError):
    """Raised when a snapshot payload violates schema, structural, or size safety."""

    def __init__(self, code: str, message: str, status_code: int = 422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def normalize_source_key(raw: str | None, *, fallback_history_key: str | None = None, fallback_sample_id: str | None = None) -> str:
    candidate = (raw or "").strip()
    if not candidate:
        if fallback_history_key and fallback_history_key.strip():
            candidate = f"history:{fallback_history_key.strip()}"
        elif fallback_sample_id and fallback_sample_id.strip():
            candidate = f"sample:{fallback_sample_id.strip()}"
    if not candidate or not _SOURCE_KEY_RE.fullmatch(candidate):
        raise SnapshotValidationError(
            "INVALID_SOURCE_KEY",
            "Định danh nguồn mô phỏng không hợp lệ.",
            status_code=422,
        )
    return candidate


def _scrub_and_validate_json_value(
    value: Any, *, depth: int = 0, _budget: list[int] | None = None
) -> Any:
    budget = _budget if _budget is not None else [MAX_JSON_NODES]
    budget[0] -= 1
    if budget[0] < 0:
        raise SnapshotValidationError(
            "SNAPSHOT_NODE_LIMIT_EXCEEDED",
            "Dữ liệu mô phỏng vượt quá số lượng phần tử cho phép.",
            status_code=422,
        )
    if depth > MAX_JSON_DEPTH:
        raise SnapshotValidationError(
            "SNAPSHOT_DEPTH_EXCEEDED",
            "Dữ liệu mô phỏng vượt quá độ sâu cho phép.",
            status_code=422,
        )
    if value is None or isinstance(value, (bool, str)):
        if isinstance(value, str):
            # Remove ASCII NUL / non-printable control characters except tab/newline
            return "".join(ch for ch in value if ch in "\n\r\t" or ord(ch) >= 32)
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SnapshotValidationError(
                "NON_FINITE_NUMBER",
                "Dữ liệu tọa độ chứa giá trị số không hợp lệ.",
                status_code=422,
            )
        return value
    if isinstance(value, list):
        return [_scrub_and_validate_json_value(item, depth=depth + 1, _budget=budget) for item in value]
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str):
                continue
            if k in _STRIPPED_PRIVATE_KEYS or k.lower() in _STRIPPED_PRIVATE_KEYS_LOWER:
                continue
            cleaned[k] = _scrub_and_validate_json_value(v, depth=depth + 1, _budget=budget)
        return cleaned
    raise SnapshotValidationError(
        "UNSUPPORTED_VALUE_TYPE",
        "Dữ liệu mô phỏng chứa kiểu dữ liệu không được hỗ trợ.",
        status_code=422,
    )


def _validate_scene3d(scene_raw: Any) -> dict[str, Any]:
    if not isinstance(scene_raw, dict):
        raise SnapshotValidationError(
            "INVALID_SCENE3D",
            "Snapshot thiếu dữ liệu hình học 3D hợp lệ.",
            status_code=422,
        )
    objects = scene_raw.get("objects")
    if not isinstance(objects, list) or len(objects) == 0:
        raise SnapshotValidationError(
            "EMPTY_SCENE3D",
            "Không thể chia sẻ mô phỏng trống hoặc chưa dựng hình 3D.",
            status_code=422,
        )
    if len(objects) > MAX_SCENE_OBJECTS:
        raise SnapshotValidationError(
            "SCENE_TOO_LARGE",
            "Số lượng đối tượng hình học vượt quá giới hạn chia sẻ.",
            status_code=422,
        )
    for idx, obj in enumerate(objects):
        if not isinstance(obj, dict):
            raise SnapshotValidationError(
                "INVALID_SCENE_OBJECT",
                f"Đối tượng hình học #{idx} không hợp lệ.",
                status_code=422,
            )
        obj_id = obj.get("id")
        obj_type = obj.get("type")
        if (
            not isinstance(obj_id, str)
            or not obj_id.strip()
            or len(obj_id.strip()) > MAX_OBJECT_ID_LEN
            or not isinstance(obj_type, str)
            or obj_type.strip() not in _ALLOWED_SCENE3D_TYPES
        ):
            raise SnapshotValidationError(
                "INVALID_SCENE_OBJECT",
                f"Đối tượng hình học #{idx} thiếu định danh hoặc có kiểu không hợp lệ.",
                status_code=422,
            )
    events = scene_raw.get("events")
    if not isinstance(events, list):
        raise SnapshotValidationError(
            "INVALID_SCENE_EVENTS",
            "Dữ liệu trình tự dựng hình (events) không hợp lệ.",
            status_code=422,
        )
    if len(events) > MAX_SCENE_EVENTS:
        raise SnapshotValidationError(
            "SCENE_EVENTS_TOO_LARGE",
            "Số lượng bước dựng hình vượt quá giới hạn chia sẻ.",
            status_code=422,
        )
    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            raise SnapshotValidationError(
                "INVALID_SCENE_EVENTS",
                f"Bước dựng hình #{idx} không hợp lệ.",
                status_code=422,
            )
    cleaned_scene = _scrub_and_validate_json_value(scene_raw)
    for cleaned_obj in cleaned_scene.get("objects") or []:
        if isinstance(cleaned_obj, dict):
            if isinstance(cleaned_obj.get("id"), str):
                cleaned_obj["id"] = cleaned_obj["id"].strip()
            if isinstance(cleaned_obj.get("type"), str):
                cleaned_obj["type"] = cleaned_obj["type"].strip()
    if "free_objects" not in cleaned_scene or not isinstance(cleaned_scene["free_objects"], list):
        cleaned_scene["free_objects"] = []
    return cleaned_scene


def _sanitize_step_overrides(raw: Any) -> dict[str, str]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise SnapshotValidationError(
            "INVALID_STEP_OVERRIDES",
            "Danh sách nhãn bước tùy chỉnh không hợp lệ.",
            status_code=422,
        )
    out: dict[str, str] = {}
    for k, v in list(raw.items())[:MAX_STEP_OVERRIDES]:
        if isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip():
            clean_k = k.strip()[:120]
            clean_v = "".join(ch for ch in v.strip() if ch == " " or ord(ch) >= 32)[:MAX_OVERRIDE_TEXT_LEN]
            if clean_v:
                out[clean_k] = clean_v
    return out


def _sanitize_presentation(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        return None
    out: dict[str, Any] = {}
    step_idx = raw.get("stepIndex")
    if isinstance(step_idx, int) and not isinstance(step_idx, bool) and 0 <= step_idx <= MAX_SCENE_EVENTS:
        out["stepIndex"] = step_idx
    cam = raw.get("cameraPose")
    if isinstance(cam, dict):
        pos = cam.get("position")
        tgt = cam.get("target")
        if (
            isinstance(pos, list)
            and len(pos) == 3
            and isinstance(tgt, list)
            and len(tgt) == 3
            and all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(float(n)) and abs(float(n)) <= 1e4 for n in (*pos, *tgt))
        ):
            out["cameraPose"] = {
                "position": [0.0 if (v := round(float(n), 3)) == 0.0 else v for n in pos],
                "target": [0.0 if (v := round(float(n), 3)) == 0.0 else v for n in tgt],
            }
    return out or None


def build_and_validate_snapshot_for_user(
    db: Session,
    *,
    user_id: int,
    can_edit_steps: bool,
    source_history_key: str | None,
    source_sample_id: str | None,
    edit_session_id: str | None,
    client_snapshot: dict[str, Any] | None,
) -> tuple[str, dict[str, Any], str, str]:
    """Resolve authoritative server data (when available) + validate snapshot contract.

    Returns `(title, canonical_snapshot_dict, snapshot_json, snapshot_sha256)`.
    """
    hist_row: LearningHistoryEntry | None = None
    if source_history_key and source_history_key.strip():
        hist_row = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == user_id,
                LearningHistoryEntry.history_key == source_history_key.strip(),
            )
        ).scalar_one_or_none()

    base_env: dict[str, Any] = {}
    if hist_row is not None:
        try:
            loaded_env = json.loads(hist_row.envelope_json)
            if isinstance(loaded_env, dict):
                base_env = loaded_env
        except (ValueError, TypeError):
            base_env = {}

    # Server-verified Model 2 committed step edits (only if owned by caller & role-authorized)
    edit_row: StepEditSessionRecord | None = None
    if edit_session_id and edit_session_id.strip():
        clean_edit_sid = edit_session_id.strip()[:128]
        if can_edit_steps:
            matching_rows = (
                db.execute(
                    select(StepEditSessionRecord).where(
                        StepEditSessionRecord.session_id == clean_edit_sid,
                    )
                )
                .scalars()
                .all()
            )
            owned_scope = f"user:{user_id}"
            for candidate in matching_rows:
                if candidate.owner_scope == owned_scope:
                    edit_row = candidate
                    break
            if edit_row is None and matching_rows:
                raise SnapshotValidationError(
                    "OWNER_SPOOFING_REJECTED",
                    "Không được phép gắn phiên chỉnh sửa của tài khoản khác vào liên kết chia sẻ.",
                    status_code=403,
                )

    client_data = client_snapshot if isinstance(client_snapshot, dict) else {}
    req_schema = client_data.get("schemaVersion")
    if req_schema is not None and req_schema not in SUPPORTED_SHARE_SCHEMA_VERSIONS:
        raise SnapshotValidationError(
            "UNSUPPORTED_SNAPSHOT_SCHEMA",
            "Phiên bản cấu trúc mô phỏng chia sẻ không được hỗ trợ.",
            status_code=422,
        )

    # Scene3D provenance precedence: verified server edit -> verified server history -> validated client scene
    scene_raw: Any = None
    if edit_row is not None and edit_row.committed_scene_json:
        try:
            parsed_edit_scene = json.loads(edit_row.committed_scene_json)
            if isinstance(parsed_edit_scene, dict) and parsed_edit_scene.get("objects"):
                scene_raw = parsed_edit_scene
        except (ValueError, TypeError):
            scene_raw = None
    if scene_raw is None:
        from app.ai.response_projection import project_scene3d_for_student

        alt_plans = base_env.get("alternative_plans")
        client_scene = client_data.get("scene3d")
        if isinstance(alt_plans, list) and isinstance(client_scene, dict) and client_scene.get("objects"):
            safe_client_scene = _scrub_and_validate_json_value(client_scene)
            try:
                client_canonical = json.dumps(
                    safe_client_scene, ensure_ascii=False, separators=(",", ":"), sort_keys=True
                )
            except (TypeError, ValueError):
                client_canonical = ""
            if client_canonical:
                for plan in alt_plans:
                    if isinstance(plan, dict) and isinstance(plan.get("scene3d"), dict):
                        candidates_raw = [plan["scene3d"]]
                        try:
                            candidates_raw.append(
                                _scrub_and_validate_json_value(project_scene3d_for_student(plan["scene3d"]))
                            )
                        except Exception:
                            pass
                        matched_plan = False
                        for cand_sc in candidates_raw:
                            try:
                                plan_canonical = json.dumps(
                                    cand_sc, ensure_ascii=False, separators=(",", ":"), sort_keys=True
                                )
                            except (TypeError, ValueError):
                                continue
                            if plan_canonical == client_canonical:
                                scene_raw = plan["scene3d"]
                                matched_plan = True
                                break
                        if matched_plan:
                            break
        if scene_raw is None and isinstance(alt_plans, list):
            for plan in alt_plans:
                if isinstance(plan, dict) and isinstance(plan.get("scene3d"), dict) and plan["scene3d"].get("objects"):
                    scene_raw = plan["scene3d"]
                    break
        if scene_raw is None:
            scene_raw = base_env.get("scene3d")
    if scene_raw is None:
        scene_raw = client_data.get("scene3d")
    scene3d = _validate_scene3d(scene_raw)

    # Step overrides provenance
    overrides_raw: Any = {}
    if edit_row is not None and edit_row.step_overrides_json:
        try:
            parsed_ov = json.loads(edit_row.step_overrides_json)
            if isinstance(parsed_ov, dict):
                overrides_raw = parsed_ov
        except (ValueError, TypeError):
            overrides_raw = {}
    elif can_edit_steps and "stepOverrides" in client_data:
        overrides_raw = client_data.get("stepOverrides")
    step_overrides = _sanitize_step_overrides(overrides_raw)

    # Title & Problem Statement provenance
    raw_title = (
        (hist_row.title if hist_row is not None else None)
        or (base_env.get("title") if isinstance(base_env.get("title"), str) else None)
        or (client_data.get("title") if isinstance(client_data.get("title"), str) else None)
        or "Mô phỏng hình học 3D"
    )
    title = "".join(ch for ch in str(raw_title).strip() if ch == " " or ord(ch) >= 32)[:MAX_TITLE_LEN] or "Mô phỏng hình học 3D"

    raw_statement = (
        (hist_row.original_input if hist_row is not None and hist_row.original_input else None)
        or (base_env.get("problem_statement") if isinstance(base_env.get("problem_statement"), str) else None)
        or (client_data.get("problemStatement") if isinstance(client_data.get("problemStatement"), str) else None)
        or ""
    )
    problem_statement = "".join(
        ch for ch in str(raw_statement).strip() if ch in "\n\r\t" or ord(ch) >= 32
    )[:MAX_STATEMENT_LEN]

    raw_sim_id = (
        (hist_row.simulation_id if hist_row is not None else None)
        or (base_env.get("simulation_id") if isinstance(base_env.get("simulation_id"), str) else None)
        or (client_data.get("simulationId") if isinstance(client_data.get("simulationId"), str) else None)
        or "geometry-3d"
    )
    simulation_id = raw_sim_id.strip()[:80] if _SAFE_ID_RE.fullmatch(raw_sim_id.strip()) else "geometry-3d"

    raw_domain = (
        (hist_row.domain if hist_row is not None else None)
        or (base_env.get("domain") if isinstance(base_env.get("domain"), str) else None)
        or "geometry"
    )
    domain = raw_domain.strip()[:40] if _SAFE_ID_RE.fullmatch(raw_domain.strip()) else "geometry"

    hybrid_raw = base_env.get("__hybrid_view")
    if hybrid_raw is None:
        hybrid_raw = base_env.get("hybridView")
    if hybrid_raw is None:
        hybrid_raw = client_data.get("hybridView")
    hybrid_view = _scrub_and_validate_json_value(hybrid_raw) if isinstance(hybrid_raw, dict) else None

    route_d_raw = base_env.get("route_d_simulation")
    if route_d_raw is None:
        route_d_raw = client_data.get("routeDSimulation")
    route_d_sim = _scrub_and_validate_json_value(route_d_raw) if isinstance(route_d_raw, dict) else None

    presentation = _sanitize_presentation(client_data.get("presentation"))

    resolved_step_count: int | None = None
    raw_client_steps = client_data.get("stepCount")
    if (
        isinstance(raw_client_steps, int)
        and not isinstance(raw_client_steps, bool)
        and 1 <= raw_client_steps <= MAX_SCENE_EVENTS
    ):
        resolved_step_count = raw_client_steps
    elif (
        hist_row is not None
        and isinstance(hist_row.step_count, int)
        and not isinstance(hist_row.step_count, bool)
        and 1 <= hist_row.step_count <= MAX_SCENE_EVENTS
    ):
        resolved_step_count = hist_row.step_count

    canonical: dict[str, Any] = {
        "schemaVersion": SHARE_SNAPSHOT_SCHEMA_VERSION,
        "title": title,
        "problemStatement": problem_statement,
        "simulationId": simulation_id,
        "domain": domain,
        "scene3d": scene3d,
    }
    if resolved_step_count is not None:
        canonical["stepCount"] = resolved_step_count
    if hybrid_view:
        canonical["hybridView"] = hybrid_view
    if route_d_sim:
        canonical["routeDSimulation"] = route_d_sim
    raw_alt_plans = base_env.get("alternative_plans")
    if not isinstance(raw_alt_plans, list):
        raw_alt_plans = client_data.get("alternativePlans")
    if isinstance(raw_alt_plans, list) and raw_alt_plans:
        cleaned_alts: list[dict[str, Any]] = []
        for plan in raw_alt_plans[:6]:
            if isinstance(plan, dict) and isinstance(plan.get("scene3d"), dict) and plan["scene3d"].get("objects"):
                try:
                    cleaned_alts.append(_scrub_and_validate_json_value(plan))
                except SnapshotValidationError:
                    continue
        if cleaned_alts:
            canonical["alternativePlans"] = cleaned_alts
    if step_overrides:
        canonical["stepOverrides"] = step_overrides
    if presentation:
        canonical["presentation"] = presentation
    if source_sample_id and source_sample_id.strip():
        from app.library.catalog import resolve_public_sample

        clean_sample_ref = source_sample_id.strip()[:80]
        sample_meta = resolve_public_sample(clean_sample_ref)
        if sample_meta is None:
            raise SnapshotValidationError(
                "INVALID_SOURCE_SAMPLE",
                "Định danh bài mẫu tham chiếu không thuộc danh mục công khai.",
                status_code=422,
            )
        canonical["sourceSampleId"] = sample_meta.id

    from app.ai.response_projection import project_share_snapshot_for_student

    canonical = project_share_snapshot_for_student(canonical)

    snapshot_json = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    byte_len = len(snapshot_json.encode("utf-8"))
    if byte_len > MAX_SHARE_SNAPSHOT_BYTES:
        raise SnapshotValidationError(
            "SNAPSHOT_TOO_LARGE",
            "Kích thước snapshot mô phỏng vượt quá giới hạn cho phép.",
            status_code=413,
        )
    digest = hashlib.sha256(snapshot_json.encode("utf-8")).hexdigest()
    return title, canonical, snapshot_json, digest
