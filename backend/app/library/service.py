"""Business service for Personal Library (`saved_simulations`) & History LRU retention."""

from __future__ import annotations

import hashlib
import json
import math
import os
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, func, inspect as sa_inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.persistence.classroom_models import LearningHistoryEntry, User
from app.persistence.db import _now
from app.persistence.library_models import SavedSimulation
from app.persistence.sharing_models import SharedSimulation
from app.sharing.service import read_public_share
from app.sharing.snapshot import SUPPORTED_SHARE_SCHEMA_VERSIONS

from .catalog import resolve_public_sample

SOURCE_KINDS: frozenset[str] = frozenset({"public_sample", "personal_history", "shared_link"})
DEFAULT_LIBRARY_MAX_ITEMS = 100
MAX_ILLUSTRATION_BATCH_IDS = 24
UNAVAILABLE_PLACEHOLDER_TITLE = "Mô phỏng không còn khả dụng"


class LibraryServiceError(Exception):
    """Domain error with explicit HTTP status & machine error code."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def get_library_max_items() -> int:
    raw = os.getenv("PERSONAL_LIBRARY_MAX_ITEMS", str(DEFAULT_LIBRARY_MAX_ITEMS)).strip()
    try:
        parsed = int(raw)
        return max(1, min(1000, parsed))
    except ValueError:
        return DEFAULT_LIBRARY_MAX_ITEMS


def has_saved_simulations_table(db: Session) -> bool:
    """Return True if `saved_simulations` table exists on the active bind (safe on PG & SQLite)."""
    bind = db.get_bind()
    return bool(sa_inspect(bind).has_table("saved_simulations"))


def ensure_library_table_ready(db: Session) -> None:
    if not has_saved_simulations_table(db):
        raise LibraryServiceError(
            503,
            "LIBRARY_UNAVAILABLE",
            "Thư viện cá nhân cần cập nhật cơ sở dữ liệu trước khi sử dụng.",
        )


def _iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _parse_numeric_coord(raw: Any) -> float | None:
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw) if math.isfinite(float(raw)) else None
    if isinstance(raw, str):
        txt = raw.strip()
        if not txt:
            return None
        if "/" in txt:
            parts = txt.split("/", 1)
            try:
                num = float(parts[0].strip())
                den = float(parts[1].strip())
                if math.isfinite(num) and math.isfinite(den) and abs(den) > 1e-12:
                    return num / den
            except ValueError:
                return None
        try:
            val = float(txt)
            return val if math.isfinite(val) else None
        except ValueError:
            return None
    return None


def _is_cube_by_points(vertex_pts: list[tuple[float, float, float]]) -> bool:
    if len(vertex_pts) != 8:
        return False
    dists_sq: list[float] = []
    for i in range(8):
        x1, y1, z1 = vertex_pts[i]
        for j in range(i + 1, 8):
            x2, y2, z2 = vertex_pts[j]
            d2 = (x1 - x2) ** 2 + (y1 - y2) ** 2 + (z1 - z2) ** 2
            dists_sq.append(d2)
    dists_sq.sort()
    edge = dists_sq[0]
    if not (edge > 1e-9):
        return False
    tol = max(1e-5, edge * 1e-4)
    return (
        all(abs(d - edge) <= tol for d in dists_sq[:12])
        and all(abs(d - 2.0 * edge) <= 2.0 * tol for d in dists_sq[12:24])
        and all(abs(d - 3.0 * edge) <= 3.0 * tol for d in dists_sq[24:28])
    )


def _normalize_family_token(raw: str | None) -> str | None:
    if not raw or not isinstance(raw, str):
        return None
    low = raw.strip().lower()
    if low in ("pyramid", "hình chóp", "tứ diện"):
        return "pyramid"
    if low in ("cube", "hình lập phương"):
        return "cube"
    if low in ("prism", "hình lăng trụ", "hình hộp"):
        return "prism"
    if low in ("sphere", "mặt cầu", "hình cầu", "khối cầu"):
        return "sphere"
    if low in ("cylinder", "hình trụ", "khối trụ"):
        return "cylinder"
    if low in ("cone", "hình nón", "khối nón"):
        return "cone"
    if low in ("neutral", "oxyz", "tọa độ oxyz", "không gian oxyz"):
        return "neutral"
    return None


def _infer_solid_family(scene_obj: Any, title: str = "") -> str | None:
    if isinstance(scene_obj, dict):
        raw_fam = scene_obj.get("solid_family")
        if isinstance(raw_fam, str) and raw_fam.strip():
            mapped = _normalize_family_token(raw_fam)
            return mapped or raw_fam.strip()[:32]
        objects = scene_obj.get("objects")
        if isinstance(objects, list):
            point_coords: dict[str, tuple[float, float, float]] = {}
            for obj in objects:
                if not isinstance(obj, dict):
                    continue
                if str(obj.get("type") or "").strip().lower() in ("point", "point3"):
                    pid = str(obj.get("id") or obj.get("label") or "").strip()
                    xyz = obj.get("xyz") or obj.get("coords")
                    if pid and isinstance(xyz, list) and len(xyz) == 3:
                        px = _parse_numeric_coord(xyz[0])
                        py = _parse_numeric_coord(xyz[1])
                        pz = _parse_numeric_coord(xyz[2])
                        if px is not None and py is not None and pz is not None:
                            point_coords[pid] = (px, py, pz)

            for obj in objects:
                if not isinstance(obj, dict):
                    continue
                kind = str(obj.get("type") or "").strip().lower()
                if kind == "ball":
                    return "sphere"
                if kind == "curved_solid":
                    ckind = str(
                        obj.get("curved_kind")
                        or obj.get("kind")
                        or obj.get("shape")
                        or obj.get("label")
                        or ""
                    ).lower()
                    if "cone" in ckind or "nón" in ckind or "non" in ckind:
                        return "cone"
                    if "sphere" in ckind or "cầu" in ckind or "cau" in ckind:
                        return "sphere"
                    return "cylinder"
                if kind == "solid":
                    shape_class = str(obj.get("shape_class") or "").strip().upper()
                    lbl = str(obj.get("label") or "").lower()
                    if shape_class == "CUBE" or "lập phương" in lbl or "cube" in lbl:
                        return "cube"
                    raw_verts = obj.get("vertex_ids")
                    if not isinstance(raw_verts, list):
                        raw_verts = obj.get("vertices")
                    v_count = len(raw_verts) if isinstance(raw_verts, list) else 0
                    if "abcd.a'b'c'd'" in lbl or v_count == 8:
                        if isinstance(raw_verts, list):
                            pts = [point_coords[str(v)] for v in raw_verts if str(v) in point_coords]
                            if len(pts) == 8:
                                return "cube" if _is_cube_by_points(pts) else "prism"
                        if "lập phương" in (title or "").lower():
                            return "cube"
                        return "prism"
                    if v_count == 6:
                        low_ctx = f"{lbl} {(title or '').lower()}"
                        if "chóp" in low_ctx or "pyramid" in low_ctx:
                            return "pyramid"
                        return "prism"
                    if v_count in (4, 5) or shape_class == "PYRAMID_LIKE":
                        return "pyramid"
                    if shape_class == "PRISM_LIKE":
                        return "prism"
    low = (title or "").lower()
    if "lập phương" in low or "cube" in low:
        return "cube"
    if "lăng trụ" in low or "hình hộp" in low:
        return "prism"
    if "hình chóp" in low or "tứ diện" in low or "chóp" in low:
        return "pyramid"
    if "mặt cầu" in low or "hình cầu" in low or "khối cầu" in low:
        return "sphere"
    if "hình trụ" in low or "khối trụ" in low:
        return "cylinder"
    if "hình nón" in low or "khối nón" in low:
        return "cone"
    return None


def _fallback_construction_step_count(scene_obj: Any) -> int:
    """Mirror pedagogical construction step timeline when an explicit stepCount is unavailable."""
    if not isinstance(scene_obj, dict):
        return 0
    events = scene_obj.get("events")
    if not isinstance(events, list) or len(events) == 0:
        return 0
    n = len(events)
    formation = scene_obj.get("formation")
    formation_steps = (
        formation.get("steps")
        if isinstance(formation, dict) and isinstance(formation.get("steps"), list)
        else []
    )
    event_by_idx: dict[int, dict[str, Any]] = {}
    for pos, ev in enumerate(events):
        if isinstance(ev, dict):
            raw_idx = ev.get("step_index")
            idx = raw_idx if isinstance(raw_idx, int) and not isinstance(raw_idx, bool) else pos
            event_by_idx[idx] = ev

    kinds: list[str] = []
    for k in range(n):
        kind: Any = None
        if k < len(formation_steps) and isinstance(formation_steps[k], dict):
            kind = formation_steps[k].get("semantic_kind")
        if not kind and k in event_by_idx:
            kind = event_by_idx[k].get("semantic_kind")
        if not isinstance(kind, str) or not kind.strip() or kind.strip() == "LEGACY_UNTYPED_EVENT":
            return n
        kinds.append(kind.strip())

    objects = scene_obj.get("objects")
    obj_list = [o for o in objects if isinstance(o, dict)] if isinstance(objects, list) else []
    solid_pts: set[str] = set()
    for o in obj_list:
        if str(o.get("type") or "").strip().lower() in ("solid", "curved_solid"):
            for dep in o.get("depends") or []:
                if isinstance(dep, str):
                    solid_pts.add(dep)
            for vid in o.get("vertex_ids") or []:
                if isinstance(vid, str):
                    solid_pts.add(vid)

    measurement_only: set[str] = set()
    for o in obj_list:
        oid = str(o.get("id") or "")
        roles = o.get("formation_roles") or []
        groups = o.get("display_group") or []
        deps = o.get("depends") or []
        if (
            o.get("type") == "plane3"
            and o.get("origin") == "derived"
            and roles == ["CONSTRUCT_AUXILIARY_GEOMETRY"]
            and "given" not in groups
            and "target" not in groups
            and len(deps) >= 3
            and all(isinstance(d, str) and d in solid_pts for d in deps)
        ):
            children = [x for x in obj_list if oid in (x.get("depends") or [])]
            if children and all(x.get("type") == "quantity" for x in children):
                measurement_only.add(oid)

    drawable = {
        str(o.get("id"))
        for o in obj_list
        if o.get("id")
        and o.get("render") not in ("readout", "non_visual")
        and str(o.get("id")) not in measurement_only
    }

    def _sig(k: int) -> tuple[Any, ...] | None:
        if k < len(formation_steps) and isinstance(formation_steps[k], dict):
            s = formation_steps[k]
            vis = tuple(sorted(str(vid) for vid in (s.get("visible_ids") or []) if str(vid) in drawable))
            prog = tuple(
                (
                    str(p.get("object_id") or ""),
                    len(p.get("visible_edge_ids") or []),
                    bool(p.get("closed")),
                    bool(p.get("fill_visible")),
                )
                for p in (s.get("geometry_progress") or [])
                if isinstance(p, dict)
            )
            return (vis, prog)
        return None

    count = 0
    prev_sig: tuple[Any, ...] | None = None
    for k in range(n):
        cur_sig = _sig(k)
        if k == 0:
            count += 1
        elif kinds[k] == "GEOMETRY_CONSTRUCTION":
            if cur_sig is None or prev_sig is None or cur_sig != prev_sig:
                count += 1
        prev_sig = cur_sig
    return max(1, count)


def _valid_positive_steps(raw: Any) -> int | None:
    if isinstance(raw, int) and not isinstance(raw, bool) and 1 <= raw <= 400:
        return raw
    return None


def _extract_solid_family_and_steps(
    scene_obj: Any, fallback_steps: int = 0, title: str = ""
) -> tuple[str | None, int]:
    steps = max(0, int(fallback_steps or 0))
    if steps == 0:
        steps = _fallback_construction_step_count(scene_obj)
    solid_family = _infer_solid_family(scene_obj, title)
    return solid_family, steps


def lock_user_for_library_mutation(db: Session, user_id: int) -> bool:
    """Serialize per-user History LRU / Personal Library mutations; return False if user no longer exists."""
    stmt = select(User.id).where(User.id == user_id)
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    return db.execute(stmt).first() is not None


def prune_unreferenced_history_lru(
    db: Session,
    user_id: int,
    max_history: int = 30,
    preserve_hidden_keys: set[str] | None = None,
) -> int:
    """Evict unreferenced `learning_history_entries` past `max_history` while preserving saved personal sources."""
    preserve = preserve_hidden_keys or set()
    saved_keys: set[str] = set()
    if has_saved_simulations_table(db):
        saved_keys = set(
            db.execute(
                select(SavedSimulation.source_ref).where(
                    SavedSimulation.user_id == user_id,
                    SavedSimulation.source_kind == "personal_history",
                )
            )
            .scalars()
            .all()
        )

    all_rows = (
        db.execute(
            select(LearningHistoryEntry)
            .where(LearningHistoryEntry.user_id == user_id)
            .order_by(
                LearningHistoryEntry.last_viewed_at.desc(),
                LearningHistoryEntry.id.desc(),
            )
        )
        .scalars()
        .all()
    )
    visible_rows = [r for r in all_rows if r.history_hidden_at is None]
    hidden_unreferenced = [
        r for r in all_rows
        if r.history_hidden_at is not None
        and r.history_key not in saved_keys
        and r.history_key not in preserve
    ]
    overflow_visible_unreferenced = [
        r for r in visible_rows[max_history:]
        if r.history_key not in saved_keys
    ]
    to_delete = hidden_unreferenced + overflow_visible_unreferenced
    for row in to_delete:
        db.delete(row)
    if to_delete:
        db.flush()
    return len(to_delete)


def scrub_saved_references_for_revoked_shares(db: Session, share_ids: list[str]) -> int:
    """Clear stored display metadata on `saved_simulations` when shared links are revoked (DP-1 defense-in-depth)."""
    clean_ids = [sid.strip() for sid in share_ids if isinstance(sid, str) and sid.strip()]
    if not clean_ids or not has_saved_simulations_table(db):
        return 0
    stmt = (
        select(SavedSimulation)
        .where(
            SavedSimulation.source_kind == "shared_link",
            SavedSimulation.source_ref.in_(clean_ids),
        )
        .order_by(SavedSimulation.id.asc())
    )
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    rows = db.execute(stmt).scalars().all()
    if not rows:
        return 0
    now = _now()
    for r in rows:
        r.title_snapshot = ""
        r.simulation_id = ""
        r.solid_family = None
        r.step_count = 0
        r.updated_at = now
    db.flush()
    return len(rows)


def delete_saved_references_for_personal_history(
    db: Session, user_id: int, history_keys: list[str] | None = None
) -> int:
    """Remove owner's `personal_history` references in `saved_simulations` (DP-2, zero orphans)."""
    if not has_saved_simulations_table(db):
        return 0
    stmt = delete(SavedSimulation).where(
        SavedSimulation.user_id == user_id,
        SavedSimulation.source_kind == "personal_history",
    )
    if history_keys is not None:
        clean_keys = [k.strip() for k in history_keys if k and k.strip()]
        if not clean_keys:
            return 0
        stmt = stmt.where(SavedSimulation.source_ref.in_(clean_keys))
    res = db.execute(stmt)
    return int(res.rowcount or 0)


def delete_saved_simulations_for_user(db: Session, user_id: int) -> int:
    """Explicit cleanup during user deletion (required on SQLite and safe alongside PG CASCADE)."""
    if not has_saved_simulations_table(db):
        return 0
    res = db.execute(delete(SavedSimulation).where(SavedSimulation.user_id == user_id))
    return int(res.rowcount or 0)


def _normalize_source(
    source_kind: str, source_ref: str
) -> tuple[str, str]:
    kind = (source_kind or "").strip()
    if kind not in SOURCE_KINDS:
        raise LibraryServiceError(400, "INVALID_SOURCE_KIND", "Loại nguồn mô phỏng không hợp lệ.")
    ref = (source_ref or "").strip()
    if not ref or len(ref) > 128:
        raise LibraryServiceError(400, "INVALID_SOURCE_REF", "Định danh mô phỏng không hợp lệ.")
    if kind == "public_sample":
        sample = resolve_public_sample(ref)
        if sample is None:
            raise LibraryServiceError(404, "PUBLIC_SAMPLE_NOT_FOUND", "Không tìm thấy bài mẫu công khai.")
        return kind, sample.slug
    return kind, ref


def _extract_valid_geometry_scene3d(
    payload_obj: Any, default_domain: str | None = "geometry"
) -> dict[str, Any] | None:
    """Return validated `scene3d` dict for geometry items without fabricating defaults."""
    dom = default_domain.strip().lower() if isinstance(default_domain, str) and default_domain.strip() else ""
    if dom and dom != "geometry":
        return None
    if not isinstance(payload_obj, dict):
        return None
    raw_dom = payload_obj.get("domain")
    if isinstance(raw_dom, str) and raw_dom.strip() and raw_dom.strip().lower() != "geometry":
        return None
    cand = None
    alt_plans = payload_obj.get("alternative_plans")
    if isinstance(alt_plans, list) and alt_plans:
        first_plan = alt_plans[0]
        if isinstance(first_plan, dict) and isinstance(first_plan.get("scene3d"), dict):
            cand = first_plan["scene3d"]
    if cand is None:
        cand = payload_obj.get("scene3d")
    if cand is None and isinstance(payload_obj.get("config"), dict):
        cand = payload_obj["config"].get("scene3d")
    if not isinstance(cand, dict):
        return None
    objs = cand.get("objects")
    evs = cand.get("events")
    free_objs = cand.get("free_objects")
    if (
        not isinstance(objs, list)
        or len(objs) == 0
        or not isinstance(evs, list)
        or len(evs) == 0
        or not isinstance(free_objs, list)
    ):
        return None
    return cand


def _personal_illustration_revision(hist: LearningHistoryEntry) -> str:
    raw = (hist.envelope_json or "").encode("utf-8")
    return f"hist:{hashlib.sha256(raw).hexdigest()[:16]}"


def _share_illustration_revision(share: SharedSimulation) -> str:
    base = (share.snapshot_sha256 or "").strip()
    if not base:
        base = hashlib.sha256((share.snapshot_json or "").encode("utf-8")).hexdigest()
    return f"share:{base[:16]}"


def _resolve_live_availability(
    row: SavedSimulation,
    *,
    hist_by_key: dict[str, LearningHistoryEntry],
    shares_by_id: dict[str, SharedSimulation],
) -> tuple[str, dict[str, Any]]:
    if row.source_kind == "public_sample":
        sample = resolve_public_sample(row.source_ref)
        if sample is None:
            return "source_deleted", _unavailable_item_dict(row, "source_deleted")
        return "available", {
            "id": row.id,
            "sourceKind": "public_sample",
            "sourceRef": sample.slug,
            "sampleId": sample.id,
            "title": sample.title,
            "simulationId": sample.sim_id,
            "solidFamily": sample.solid_family,
            "stepCount": sample.step_count,
            "availability": "available",
            "canOpen": True,
            "savedAt": _iso_utc(row.created_at),
            "updatedAt": _iso_utc(row.updated_at),
            "illustrationRevision": None,
            "sourceUpdatedAt": None,
        }

    if row.source_kind == "personal_history":
        hist = hist_by_key.get(row.source_ref)
        if hist is None:
            return "source_deleted", _unavailable_item_dict(row, "source_deleted")
        try:
            env = json.loads(hist.envelope_json)
        except Exception:
            env = {}
        hist_scene = _extract_valid_geometry_scene3d(env, hist.domain)
        solid_family, steps = _extract_solid_family_and_steps(
            hist_scene if hist_scene is not None else (env.get("scene3d") if isinstance(env, dict) else None),
            _valid_positive_steps(hist.step_count) or _valid_positive_steps(row.step_count) or 0,
            hist.title,
        )
        return "available", {
            "id": row.id,
            "sourceKind": "personal_history",
            "sourceRef": hist.history_key,
            "sampleId": hist.sample_id,
            "title": hist.title,
            "simulationId": hist.simulation_id,
            "solidFamily": solid_family or row.solid_family,
            "stepCount": steps,
            "availability": "available",
            "canOpen": True,
            "savedAt": _iso_utc(row.created_at),
            "updatedAt": _iso_utc(row.updated_at),
            "illustrationRevision": _personal_illustration_revision(hist) if hist_scene is not None else None,
            "sourceUpdatedAt": _iso_utc(hist.updated_at),
        }

    # shared_link
    share = shares_by_id.get(row.source_ref)
    if share is None:
        return "source_deleted", _unavailable_item_dict(row, "source_deleted")
    if share.access_state != "public_link" or share.revoked_at is not None:
        return "revoked", _unavailable_item_dict(row, "revoked")
    inferred_family = _normalize_family_token(row.solid_family)
    try:
        share_snap = json.loads(share.snapshot_json) if share.snapshot_json else {}
    except Exception:
        share_snap = {}
    share_dom = share_snap.get("domain") if isinstance(share_snap, dict) else "geometry"
    share_scene_valid = (
        _extract_valid_geometry_scene3d(share_snap, share_dom)
        if share.schema_version in SUPPORTED_SHARE_SCHEMA_VERSIONS
        else None
    )
    share_scene = share_scene_valid if share_scene_valid is not None else (
        share_snap.get("scene3d") if isinstance(share_snap, dict) else None
    )
    snap_family = _infer_solid_family(share_scene, share.title)
    if snap_family is not None:
        inferred_family = snap_family
    elif inferred_family is None:
        inferred_family = _infer_solid_family(None, share.title)
    snap_steps = _valid_positive_steps(share_snap.get("stepCount")) if isinstance(share_snap, dict) else None
    resolved_share_steps = snap_steps
    if resolved_share_steps is None and isinstance(share_scene, dict):
        raw_events = share_scene.get("events")
        if (
            isinstance(raw_events, list)
            and raw_events
            and all(
                isinstance(ev, dict)
                and isinstance(ev.get("semantic_kind"), str)
                and ev.get("semantic_kind").strip()
                and ev.get("semantic_kind").strip() != "LEGACY_UNTYPED_EVENT"
                for ev in raw_events
            )
        ):
            resolved_share_steps = _fallback_construction_step_count(share_scene)
    if resolved_share_steps is None:
        resolved_share_steps = _valid_positive_steps(row.step_count) or _fallback_construction_step_count(share_scene)
    return "available", {
        "id": row.id,
        "sourceKind": "shared_link",
        "sourceRef": share.share_id,
        "sampleId": None,
        "title": share.title,
        "simulationId": row.simulation_id or "generic.semantic_program",
        "solidFamily": inferred_family,
        "stepCount": resolved_share_steps,
        "availability": "available",
        "canOpen": True,
        "savedAt": _iso_utc(row.created_at),
        "updatedAt": _iso_utc(row.updated_at),
        "illustrationRevision": _share_illustration_revision(share) if share_scene_valid is not None else None,
        "sourceUpdatedAt": _iso_utc(share.created_at),
    }


def _unavailable_item_dict(row: SavedSimulation, availability: str) -> dict[str, Any]:
    """Return scrubbed placeholder metadata with zero private content/token leak (DP-1)."""
    return {
        "id": row.id,
        "sourceKind": row.source_kind,
        "sourceRef": None,
        "sampleId": None,
        "title": UNAVAILABLE_PLACEHOLDER_TITLE,
        "simulationId": "",
        "solidFamily": None,
        "stepCount": 0,
        "availability": availability,
        "canOpen": False,
        "savedAt": _iso_utc(row.created_at),
        "updatedAt": _iso_utc(row.updated_at),
        "illustrationRevision": None,
        "sourceUpdatedAt": None,
    }


def save_simulation(
    db: Session,
    *,
    user_id: int,
    source_kind: str,
    source_ref: str,
    step_count: int | None = None,
) -> tuple[dict[str, Any], bool]:
    ensure_library_table_ready(db)
    if not lock_user_for_library_mutation(db, user_id):
        raise LibraryServiceError(401, "SESSION_INVALID", "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")

    kind, canonical_ref = _normalize_source(source_kind, source_ref)
    explicit_steps = _valid_positive_steps(step_count)

    # Validate source exists and caller has access BEFORE idempotent/limit shortcut
    # (prevents saving a revoked share or another user's private history).
    title = ""
    simulation_id = "generic.semantic_program"
    solid_family: str | None = None
    resolved_step_count = 0
    hist_by_key: dict[str, LearningHistoryEntry] = {}
    shares_by_id: dict[str, SharedSimulation] = {}

    if kind == "public_sample":
        sample = resolve_public_sample(canonical_ref)
        assert sample is not None
        title = sample.title
        simulation_id = sample.sim_id
        solid_family = sample.solid_family
        resolved_step_count = sample.step_count
    elif kind == "personal_history":
        hist = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == user_id,
                LearningHistoryEntry.history_key == canonical_ref,
            )
        ).scalar_one_or_none()
        if hist is None:
            raise LibraryServiceError(
                404,
                "SOURCE_NOT_FOUND",
                "Không tìm thấy mô phỏng thuộc tài khoản của bạn để lưu.",
            )
        try:
            env = json.loads(hist.envelope_json)
        except Exception:
            env = {}
        solid_family, resolved_step_count = _extract_solid_family_and_steps(
            env.get("scene3d") if isinstance(env, dict) else None,
            explicit_steps or _valid_positive_steps(hist.step_count) or 0,
            hist.title,
        )
        if resolved_step_count > 0 and (_valid_positive_steps(hist.step_count) is None or (explicit_steps is not None and hist.step_count != resolved_step_count)):
            hist.step_count = resolved_step_count
        title = hist.title[:240]
        simulation_id = (hist.simulation_id or "generic.semantic_program")[:80]
        hist_by_key[hist.history_key] = hist
    else:
        share_stmt = select(SharedSimulation).where(SharedSimulation.share_id == canonical_ref)
        if db.get_bind().dialect.name != "sqlite":
            share_stmt = share_stmt.with_for_update(read=True)
        share = db.execute(share_stmt).scalar_one_or_none()
        if share is None:
            raise LibraryServiceError(404, "SHARE_NOT_FOUND", "Liên kết chia sẻ không tồn tại.")
        if share.access_state != "public_link" or share.revoked_at is not None:
            raise LibraryServiceError(
                410,
                "SHARE_REVOKED",
                "Liên kết chia sẻ này đã bị chủ sở hữu thu hồi.",
            )
        try:
            snap = json.loads(share.snapshot_json)
        except Exception:
            snap = {}
        snap_steps = _valid_positive_steps(snap.get("stepCount")) if isinstance(snap, dict) else None
        solid_family, resolved_step_count = _extract_solid_family_and_steps(
            snap.get("scene3d") if isinstance(snap, dict) else None,
            snap_steps or explicit_steps or 0,
            share.title,
        )
        title = share.title[:240]
        simulation_id = (
            str(snap.get("simulationId") or "generic.semantic_program")[:80]
            if isinstance(snap, dict)
            else "generic.semantic_program"
        )
        shares_by_id[share.share_id] = share

    existing = db.execute(
        select(SavedSimulation).where(
            SavedSimulation.user_id == user_id,
            SavedSimulation.source_kind == kind,
            SavedSimulation.source_ref == canonical_ref,
        )
    ).scalar_one_or_none()
    if existing is not None:
        if resolved_step_count > 0 and existing.step_count != resolved_step_count:
            existing.step_count = resolved_step_count
        _, payload = _resolve_live_availability(
            existing, hist_by_key=hist_by_key, shares_by_id=shares_by_id
        )
        return payload, False

    max_items = get_library_max_items()
    current_count = int(
        db.execute(
            select(func.count(SavedSimulation.id)).where(SavedSimulation.user_id == user_id)
        ).scalar_one()
    )
    if current_count >= max_items:
        raise LibraryServiceError(
            409,
            "LIBRARY_LIMIT_REACHED",
            f"Thư viện đã đạt giới hạn tối đa {max_items} mô phỏng đã lưu.",
        )

    now = _now()
    row = SavedSimulation(
        user_id=user_id,
        source_kind=kind,
        source_ref=canonical_ref,
        title_snapshot=title,
        simulation_id=simulation_id,
        solid_family=solid_family,
        step_count=resolved_step_count,
        created_at=now,
        updated_at=now,
    )
    try:
        with db.begin_nested():
            db.add(row)
            db.flush()
    except IntegrityError:
        concurrent_row = db.execute(
            select(SavedSimulation).where(
                SavedSimulation.user_id == user_id,
                SavedSimulation.source_kind == kind,
                SavedSimulation.source_ref == canonical_ref,
            )
        ).scalar_one()
        _, payload = _resolve_live_availability(
            concurrent_row, hist_by_key=hist_by_key, shares_by_id=shares_by_id
        )
        return payload, False

    _, payload = _resolve_live_availability(
        row, hist_by_key=hist_by_key, shares_by_id=shares_by_id
    )
    return payload, True


def list_saved_simulations(
    db: Session,
    *,
    user_id: int,
    limit: int = 100,
    offset: int = 0,
    query_text: str | None = None,
) -> dict[str, Any]:
    ensure_library_table_ready(db)
    rows = (
        db.execute(
            select(SavedSimulation)
            .where(SavedSimulation.user_id == user_id)
            .order_by(SavedSimulation.updated_at.desc(), SavedSimulation.id.desc())
        )
        .scalars()
        .all()
    )

    hist_refs = [r.source_ref for r in rows if r.source_kind == "personal_history"]
    share_refs = [r.source_ref for r in rows if r.source_kind == "shared_link"]

    hist_by_key: dict[str, LearningHistoryEntry] = {}
    if hist_refs:
        hist_rows = (
            db.execute(
                select(LearningHistoryEntry).where(
                    LearningHistoryEntry.user_id == user_id,
                    LearningHistoryEntry.history_key.in_(hist_refs),
                )
            )
            .scalars()
            .all()
        )
        hist_by_key = {h.history_key: h for h in hist_rows}

    shares_by_id: dict[str, SharedSimulation] = {}
    if share_refs:
        share_rows = (
            db.execute(
                select(SharedSimulation).where(SharedSimulation.share_id.in_(share_refs))
            )
            .scalars()
            .all()
        )
        shares_by_id = {s.share_id: s for s in share_rows}

    q = (query_text or "").strip().lower()
    resolved_items: list[dict[str, Any]] = []
    for r in rows:
        avail, dto = _resolve_live_availability(
            r, hist_by_key=hist_by_key, shares_by_id=shares_by_id
        )
        if q:
            # Never match scrubbed private items in search
            if avail != "available":
                continue
            if q not in (dto.get("title") or "").lower():
                continue
        resolved_items.append(dto)

    safe_limit = max(1, min(200, int(limit)))
    safe_offset = max(0, int(offset))
    sliced = resolved_items[safe_offset : safe_offset + safe_limit]

    return {
        "items": sliced,
        "total": len(resolved_items),
        "limit": safe_limit,
        "offset": safe_offset,
        "hasMore": safe_offset + len(sliced) < len(resolved_items),
        "maxItems": get_library_max_items(),
    }


def get_saved_status(
    db: Session,
    *,
    user_id: int,
    source_kind: str,
    source_ref: str,
) -> dict[str, Any]:
    ensure_library_table_ready(db)
    kind, canonical_ref = _normalize_source(source_kind, source_ref)
    row = db.execute(
        select(SavedSimulation).where(
            SavedSimulation.user_id == user_id,
            SavedSimulation.source_kind == kind,
            SavedSimulation.source_ref == canonical_ref,
        )
    ).scalar_one_or_none()
    if row is None:
        return {
            "saved": False,
            "savedId": None,
            "sourceKind": kind,
            "sourceRef": canonical_ref,
            "availability": None,
        }

    hist_by_key: dict[str, LearningHistoryEntry] = {}
    shares_by_id: dict[str, SharedSimulation] = {}
    if kind == "personal_history":
        h = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == user_id,
                LearningHistoryEntry.history_key == canonical_ref,
            )
        ).scalar_one_or_none()
        if h is not None:
            hist_by_key[h.history_key] = h
    elif kind == "shared_link":
        s = db.execute(
            select(SharedSimulation).where(SharedSimulation.share_id == canonical_ref)
        ).scalar_one_or_none()
        if s is not None:
            shares_by_id[s.share_id] = s

    avail, dto = _resolve_live_availability(
        row, hist_by_key=hist_by_key, shares_by_id=shares_by_id
    )
    return {
        "saved": True,
        "savedId": row.id,
        "sourceKind": kind,
        "sourceRef": dto["sourceRef"],
        "availability": avail,
    }


def open_saved_simulation(
    db: Session,
    *,
    user_id: int,
    saved_id: int,
    audience: str = "student",
) -> dict[str, Any]:
    ensure_library_table_ready(db)
    row = db.execute(
        select(SavedSimulation).where(
            SavedSimulation.id == saved_id,
            SavedSimulation.user_id == user_id,
        )
    ).scalar_one_or_none()
    if row is None:
        raise LibraryServiceError(404, "SAVED_NOT_FOUND", "Không tìm thấy mục đã lưu trong thư viện của bạn.")

    if row.source_kind == "public_sample":
        sample = resolve_public_sample(row.source_ref)
        if sample is None:
            raise LibraryServiceError(404, "SOURCE_DELETED", UNAVAILABLE_PLACEHOLDER_TITLE)
        return {
            "savedId": row.id,
            "sourceKind": "public_sample",
            "slug": sample.slug,
            "sampleId": sample.id,
            "title": sample.title,
            "readOnly": False,
        }

    if row.source_kind == "personal_history":
        hist = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == user_id,
                LearningHistoryEntry.history_key == row.source_ref,
            )
        ).scalar_one_or_none()
        if hist is None:
            raise LibraryServiceError(404, "SOURCE_DELETED", UNAVAILABLE_PLACEHOLDER_TITLE)
        try:
            envelope = json.loads(hist.envelope_json)
        except Exception:
            envelope = {}
        if isinstance(envelope, dict):
            from app.ai.response_projection import project_envelope_for_role

            envelope = project_envelope_for_role(envelope, audience=audience)  # type: ignore[arg-type]
        from app.accounts.history_refresh import (
            batch_protected_teacher_history_keys,
            current_history_versions,
            evaluate_history_refresh_eligibility,
        )

        cur_cv, cur_pv = current_history_versions()
        protected_keys = batch_protected_teacher_history_keys(db, user_id, [hist.history_key])
        refresh_meta = evaluate_history_refresh_eligibility(
            hist,
            current_cache_version=cur_cv,
            current_policy_version=cur_pv,
            teacher_protected_keys=protected_keys,
            envelope=envelope if isinstance(envelope, dict) else None,
        )
        return {
            "savedId": row.id,
            "sourceKind": "personal_history",
            "readOnly": False,
            "item": {
                "id": hist.history_key,
                "sampleId": refresh_meta.get("sampleId") if refresh_meta.get("sampleId") is not None else hist.sample_id,
                "title": hist.title,
                "simulationId": hist.simulation_id,
                "domain": hist.domain,
                "envelope": envelope,
                "originalInput": hist.original_input,
                "lastCursor": hist.last_cursor,
                "stepCount": hist.step_count,
                "visualMode": "2d" if hist.visual_mode == "2d" else "3d",
                "cacheVersion": refresh_meta.get("cacheVersion"),
                "policyVersion": refresh_meta.get("policyVersion"),
                "refreshEligible": bool(refresh_meta.get("refreshEligible", False)),
                "protectedReason": refresh_meta.get("protectedReason"),
            },
        }

    # shared_link: live re-check authorization + revocation
    status_kind, payload = read_public_share(db, share_id=row.source_ref)
    if status_kind == "revoked":
        # Strictly scrub only the caller's saved row on GET; bulk cross-user scrub belongs on revoke/delete writes.
        row.title_snapshot = ""
        row.simulation_id = ""
        row.solid_family = None
        row.step_count = 0
        row.updated_at = _now()
        db.flush()
        raise LibraryServiceError(
            410,
            "SHARE_REVOKED",
            "Liên kết chia sẻ này đã bị chủ sở hữu thu hồi.",
        )
    if status_kind != "active":
        raise LibraryServiceError(
            404 if status_kind == "not_found" else 422,
            payload.get("errorCode", "SOURCE_UNAVAILABLE"),
            payload.get("detail", UNAVAILABLE_PLACEHOLDER_TITLE),
        )
    return {
        "savedId": row.id,
        "sourceKind": "shared_link",
        "readOnly": True,
        **payload,
    }


def _delete_row_and_prune_history(db: Session, *, user_id: int, row: SavedSimulation) -> dict[str, Any]:
    was_personal = row.source_kind == "personal_history"
    deleted_id = row.id
    kind = row.source_kind
    ref = row.source_ref if was_personal or kind == "public_sample" else None
    db.delete(row)
    db.flush()
    reclaimed = 0
    if was_personal:
        reclaimed = prune_unreferenced_history_lru(db, user_id)
    return {
        "ok": True,
        "deletedId": deleted_id,
        "sourceKind": kind,
        "sourceRef": ref,
        "reclaimedHistoryCount": reclaimed,
    }


def delete_saved_simulation(db: Session, *, user_id: int, saved_id: int) -> dict[str, Any]:
    ensure_library_table_ready(db)
    if not lock_user_for_library_mutation(db, user_id):
        raise LibraryServiceError(401, "SESSION_INVALID", "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    row = db.execute(
        select(SavedSimulation).where(
            SavedSimulation.id == saved_id,
            SavedSimulation.user_id == user_id,
        )
    ).scalar_one_or_none()
    if row is None:
        raise LibraryServiceError(404, "SAVED_NOT_FOUND", "Không tìm thấy mục đã lưu trong thư viện của bạn.")
    return _delete_row_and_prune_history(db, user_id=user_id, row=row)


def get_saved_illustration_batch(
    db: Session,
    *,
    user_id: int,
    saved_ids: list[int],
    audience: str = "student",
) -> dict[str, Any]:
    """Return strictly owned, bounded batch Scene3D payloads for Illustration Mode cards.

    Preserves DP-2 (`history_hidden_at` sources remain renderable without reviving History),
    DP-3 (items beyond top-30 visible History remain renderable while stored),
    and `shared_link` snapshot isolation / revocation semantics (DP-1).
    """
    ensure_library_table_ready(db)
    unique_ids: list[int] = []
    seen: set[int] = set()
    for sid in saved_ids:
        if isinstance(sid, int) and not isinstance(sid, bool) and sid > 0 and sid not in seen:
            seen.add(sid)
            unique_ids.append(sid)
    if not unique_ids or len(unique_ids) > MAX_ILLUSTRATION_BATCH_IDS:
        raise LibraryServiceError(
            422,
            "INVALID_BATCH_REQUEST",
            f"Số lượng mục mỗi lượt tải phải nằm trong khoảng 1..{MAX_ILLUSTRATION_BATCH_IDS}.",
        )

    rows = (
        db.execute(
            select(SavedSimulation).where(
                SavedSimulation.user_id == user_id,
                SavedSimulation.id.in_(unique_ids),
            )
        )
        .scalars()
        .all()
    )
    by_id = {r.id: r for r in rows}

    hist_refs = [r.source_ref for r in rows if r.source_kind == "personal_history" and r.source_ref]
    share_refs = [r.source_ref for r in rows if r.source_kind == "shared_link" and r.source_ref]

    hist_by_key: dict[str, LearningHistoryEntry] = {}
    if hist_refs:
        hist_rows = (
            db.execute(
                select(LearningHistoryEntry).where(
                    LearningHistoryEntry.user_id == user_id,
                    LearningHistoryEntry.history_key.in_(hist_refs),
                )
            )
            .scalars()
            .all()
        )
        hist_by_key = {h.history_key: h for h in hist_rows}

    shares_by_id: dict[str, SharedSimulation] = {}
    if share_refs:
        share_rows = (
            db.execute(
                select(SharedSimulation).where(SharedSimulation.share_id.in_(share_refs))
            )
            .scalars()
            .all()
        )
        shares_by_id = {s.share_id: s for s in share_rows}

    batch_items: list[dict[str, Any]] = []
    for sid in unique_ids:
        row = by_id.get(sid)
        if row is None:
            continue
        avail, dto = _resolve_live_availability(
            row, hist_by_key=hist_by_key, shares_by_id=shares_by_id
        )
        if avail != "available":
            batch_items.append(
                {
                    "savedId": row.id,
                    "sourceKind": row.source_kind,
                    "availability": avail,
                    "canOpen": False,
                    "simulationId": "",
                    "solidFamily": None,
                    "illustrationRevision": None,
                    "sourceUpdatedAt": None,
                    "illustrationStatus": "unavailable",
                    "scene3d": None,
                }
            )
            continue

        if row.source_kind == "public_sample":
            batch_items.append(
                {
                    "savedId": row.id,
                    "sourceKind": "public_sample",
                    "availability": "available",
                    "canOpen": True,
                    "simulationId": dto["simulationId"],
                    "solidFamily": dto["solidFamily"],
                    "illustrationRevision": None,
                    "sourceUpdatedAt": None,
                    "illustrationStatus": "public_sample_static_svg",
                    "scene3d": None,
                }
            )
            continue

        scene3d_obj: dict[str, Any] | None = None
        if row.source_kind == "personal_history":
            hist = hist_by_key.get(row.source_ref)
            if hist is not None:
                try:
                    env = json.loads(hist.envelope_json)
                except Exception:
                    env = None
                scene3d_obj = _extract_valid_geometry_scene3d(env, hist.domain)
        else:
            share = shares_by_id.get(row.source_ref)
            if (
                share is not None
                and share.access_state == "public_link"
                and share.revoked_at is None
                and share.schema_version in SUPPORTED_SHARE_SCHEMA_VERSIONS
            ):
                try:
                    snap = json.loads(share.snapshot_json) if share.snapshot_json else None
                except Exception:
                    snap = None
                snap_dom = snap.get("domain") if isinstance(snap, dict) else "geometry"
                scene3d_obj = _extract_valid_geometry_scene3d(snap, snap_dom)

        if scene3d_obj is not None:
            if audience != "internal" and isinstance(scene3d_obj, dict):
                from app.ai.response_projection import project_scene3d_for_student

                scene3d_obj = project_scene3d_for_student(scene3d_obj)
            batch_items.append(
                {
                    "savedId": row.id,
                    "sourceKind": row.source_kind,
                    "availability": "available",
                    "canOpen": True,
                    "simulationId": dto["simulationId"],
                    "solidFamily": dto["solidFamily"],
                    "illustrationRevision": dto["illustrationRevision"],
                    "sourceUpdatedAt": dto["sourceUpdatedAt"],
                    "illustrationStatus": "ready",
                    "scene3d": scene3d_obj,
                }
            )
        else:
            batch_items.append(
                {
                    "savedId": row.id,
                    "sourceKind": row.source_kind,
                    "availability": "available",
                    "canOpen": True,
                    "simulationId": dto["simulationId"],
                    "solidFamily": dto["solidFamily"],
                    "illustrationRevision": None,
                    "sourceUpdatedAt": dto["sourceUpdatedAt"],
                    "illustrationStatus": "missing_scene",
                    "scene3d": None,
                }
            )

    return {
        "items": batch_items,
        "maxBatchSize": MAX_ILLUSTRATION_BATCH_IDS,
    }


def delete_saved_simulation_by_source(
    db: Session, *, user_id: int, source_kind: str, source_ref: str
) -> dict[str, Any]:
    ensure_library_table_ready(db)
    if not lock_user_for_library_mutation(db, user_id):
        raise LibraryServiceError(401, "SESSION_INVALID", "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    kind, canonical_ref = _normalize_source(source_kind, source_ref)
    row = db.execute(
        select(SavedSimulation).where(
            SavedSimulation.user_id == user_id,
            SavedSimulation.source_kind == kind,
            SavedSimulation.source_ref == canonical_ref,
        )
    ).scalar_one_or_none()
    if row is None:
        raise LibraryServiceError(404, "SAVED_NOT_FOUND", "Mục này chưa được lưu trong thư viện của bạn.")
    return _delete_row_and_prune_history(db, user_id=user_id, row=row)
