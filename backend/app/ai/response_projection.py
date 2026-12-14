# -*- coding: utf-8 -*-
"""Server-side per-role response projection (`student-construction-bundle/1`).

Enforces zero disclosure of final numeric answers or worked solutions for unauthorized
audiences (`guest`, `student`, `pending_teacher`, `pending_activation`, `suspended`,
`share_viewer`, and unknown roles/statuses) across all HTTP surfaces:
- `POST /api/analyze` (MISS, HIT, coalesced, local-only, F4 simulation-first)
- `GET/POST/PATCH /api/history`
- `POST /api/library/saved/{saved_id}/open`
- `POST/GET /api/shares` & `GET /api/shares/{share_id}`

Active `teacher` (verified/active status) and active `admin` (without `must_change_password`)
receive the internal canonical payload untouched while `SimulationCache` always stores the
unprojected canonical payload so cache HITs never poison other roles.
"""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Literal

from app.accounts.policy import Role, can_view_internal_answers
from app.simulation.construction import presentation_adapter as PA

STUDENT_PROJECTION_VERSION = "student-construction-bundle/1"
ANSWER_DISCLOSURE_POLICY_STUDENT = "no_final_answer_or_worked_solution"

Audience = Literal["student", "internal"]

_EXTRA_STUDENT_STRIP_KEYS: frozenset[str] = frozenset(
    set(PA._PROHIBITED_STUDENT_ANSWER_KEYS)
    | {
        "solution_steps",
        "worked_solution",
        "final_answers",
        "formulas",
        "answer_text",
        "expected_answer",
        "ground_truth_answer",
        "certified_values",
        "certified_value",
    }
)
_MEASURE_VALUE_KEYS: frozenset[str] = frozenset(
    {
        "value",
        "exact",
        "display_value",
        "formula",
        "formulas",
        "result",
        "quantity_value",
        "answer",
        "answer_exact",
        "answers",
    }
)
_SECTION_NUMERIC_KEYS: frozenset[str] = frozenset(
    {"area", "area_exact", "perimeter", "perimeter_exact", "value", "exact", "answer", "answer_exact", "answers"}
)
_SAFE_NEXT_USE_SPLIT_RE = re.compile(r"[:=]")


def resolve_audience_for_role(
    role: str | Role | None,
    *,
    account_status: str | None = None,
    must_change_password: bool = False,
) -> Audience:
    """Resolve response projection audience fail-closed to `'student'`."""
    if must_change_password:
        return "student"
    if can_view_internal_answers(role, account_status=account_status):
        return "internal"
    return "student"


def resolve_audience_for_user(db: Any, user: Any) -> Audience:
    """Resolve projection audience for a loaded DB `User` ORM object (fail-closed)."""
    if user is None:
        return "student"
    if bool(getattr(user, "must_change_password", False)):
        return "student"
    account_status: str | None = None
    if db is not None and getattr(user, "id", None) is not None:
        from app.accounts.router import _get_user_meta_row

        meta_row = _get_user_meta_row(db, user.id)
        account_status = getattr(meta_row, "status", None) if meta_row is not None else "active"
    return resolve_audience_for_role(
        getattr(user, "role", None),
        account_status=account_status,
        must_change_password=bool(getattr(user, "must_change_password", False)),
    )


def resolve_audience_for_session(
    session_token: str | None,
    *,
    session_factory: Any = None,
) -> Audience:
    """Resolve projection audience directly from `algosim_session` cookie (fail-closed)."""
    if not session_token:
        return "student"
    try:
        from app.accounts import service as accounts_service
        if session_factory is None:
            from app.accounts import router as accounts_router
            session_factory = accounts_router.SessionLocal
    except Exception:
        return "student"

    db = session_factory()
    try:
        _, user, meta = accounts_service.load_session_identity(db, session_token)
        if user is None:
            return "student"
        return resolve_audience_for_role(
            user.role,
            account_status=meta.status if meta is not None else "active",
            must_change_password=user.must_change_password,
        )
    except Exception:
        return "student"
    finally:
        db.close()


def _strip_extra_student_keys_recursive(node: Any) -> Any:
    if isinstance(node, list):
        return [_strip_extra_student_keys_recursive(it) for it in node]
    if isinstance(node, dict):
        is_non_given_qty = node.get("type") == "quantity" and node.get("origin") != "given"
        out: dict[str, Any] = {}
        for k, v in node.items():
            if k in _EXTRA_STUDENT_STRIP_KEYS:
                continue
            if is_non_given_qty and k in ("value", "exact", "display_value"):
                continue
            out[k] = _strip_extra_student_keys_recursive(v)
        return out
    return node


_QUALITATIVE_DISALLOWED_PHRASE_RE = re.compile(
    r"(?:kết\s+quả|đáp\s+số|đáp\s+án|giá\s+trị\s+là)",
    re.IGNORECASE,
)
_QUALITATIVE_PREFIX_QUERY_RE = re.compile(r"^\s*tính\s+[^:]{1,40}:", re.IGNORECASE)
_QUALITATIVE_BANG_VALUE_RE = re.compile(r"\bbằng\s+(?:[\d√π(\-\+]|(?:a|r|h|x)\b)", re.IGNORECASE)
_QUALITATIVE_FORMULA_TOKEN_RE = re.compile(r"(?:[=√^*{}]|\bsqrt\b|\bfrac\b|\brad\b|\bpi\b|π|°|\d+\s*/\s*\d+|\d+[.,]\d+)", re.IGNORECASE)
_QUALITATIVE_STANDALONE_DIGIT_RE = re.compile(r"(?<![A-Za-zÀ-ỹ_])\d+(?!D\b)")


def _safe_measure_copy(display_label: str | None) -> str:
    label = str(display_label or "").strip()
    if label:
        return f"Quan sát {label} trên mô hình 3D."
    return "Quan sát đối tượng mục tiêu trên mô hình 3D."


def _safe_qualitative_measure_copy(
    raw_text: str | None,
    display_label: str | None,
    removed_texts: list[str] | tuple[str, ...],
) -> str:
    """Keep verified answer-free qualitative measure descriptions; fail closed on any answer token."""
    cand = " ".join(str(raw_text or "").strip().split())
    if len(cand) < 12:
        return _safe_measure_copy(display_label)
    if (
        _QUALITATIVE_DISALLOWED_PHRASE_RE.search(cand)
        or _QUALITATIVE_PREFIX_QUERY_RE.search(cand)
        or _QUALITATIVE_BANG_VALUE_RE.search(cand)
        or _QUALITATIVE_FORMULA_TOKEN_RE.search(cand)
        or _QUALITATIVE_STANDALONE_DIGIT_RE.search(cand)
    ):
        return _safe_measure_copy(display_label)
    cand_norm = cand.casefold()
    for rt in removed_texts:
        rt_norm = " ".join(str(rt or "").strip().split())
        if len(rt_norm) >= 2 and rt_norm.casefold() in cand_norm:
            return _safe_measure_copy(display_label)
    return cand


def _sanitize_student_scene3d_with_index(scene3d: dict[str, Any]) -> tuple[dict[str, Any], dict[int, str], list[str]]:
    sc = deepcopy(scene3d)
    stripped_ids: set[str] = set()
    removed_texts: list[str] = []
    sanitized_step_copy: dict[int, str] = {}

    objects = sc.get("objects")
    if isinstance(objects, list):
        for obj in objects:
            if not isinstance(obj, dict):
                continue
            origin = str(obj.get("origin") or "").strip().lower()
            is_measurement = (
                obj.get("type") == "quantity"
                or obj.get("display_role") == "measurement"
                or str(obj.get("producer") or "").startswith("measure.")
                or (isinstance(obj.get("annotation"), dict) and obj["annotation"].get("role") == "result")
            )
            if origin != "given" and is_measurement:
                oid = obj.get("id")
                if isinstance(oid, str) and oid:
                    stripped_ids.add(oid)
                for mk in _MEASURE_VALUE_KEYS:
                    val = obj.pop(mk, None)
                    if isinstance(val, str) and val.strip():
                        removed_texts.append(val.strip())
                mq = obj.get("measured_quantity")
                if isinstance(mq, dict):
                    for mk in _MEASURE_VALUE_KEYS:
                        mq.pop(mk, None)
                ann = obj.get("annotation")
                if isinstance(ann, dict):
                    for mk in _MEASURE_VALUE_KEYS:
                        ann.pop(mk, None)

    events = sc.get("events")
    if isinstance(events, list):
        for ev in events:
            if not isinstance(ev, dict):
                continue
            sem_kind = str(ev.get("semantic_kind") or "").strip()
            if sem_kind == "INIT":
                continue
            is_target_event = (
                ev.get("action") == "MEASURE"
                or sem_kind == "FINAL_RESULT"
                or (isinstance(ev.get("object"), str) and ev.get("object") in stripped_ids)
                or isinstance(ev.get("measured_quantity"), dict)
            )
            if not is_target_event:
                continue
            if sem_kind == "FINAL_RESULT":
                ev["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
            details = ev.get("details")
            if isinstance(details, dict):
                for mk in _MEASURE_VALUE_KEYS:
                    details.pop(mk, None)
            mq = ev.get("measured_quantity")
            if isinstance(mq, dict):
                for mk in _MEASURE_VALUE_KEYS:
                    mq.pop(mk, None)
            for mk in _MEASURE_VALUE_KEYS:
                ev.pop(mk, None)
            raw_ev_text = ev.get("learner_text") or ev.get("explanation")
            safe_txt = _safe_qualitative_measure_copy(raw_ev_text, ev.get("display_label"), removed_texts)
            for tk in ("learner_text", "explanation"):
                old_t = ev.get(tk)
                if isinstance(old_t, str) and old_t.strip() and old_t.strip() != safe_txt:
                    removed_texts.append(old_t.strip())
                if tk in ev:
                    ev[tk] = safe_txt
            s_idx = ev.get("step_index")
            if isinstance(s_idx, int) and not isinstance(s_idx, bool):
                sanitized_step_copy[s_idx] = safe_txt

    non_meas_by_id = {
        str(o.get("id")): o
        for o in (objects if isinstance(objects, list) else ())
        if isinstance(o, dict) and o.get("id") and str(o.get("id")) not in stripped_ids
    }
    formation = sc.get("formation")
    if isinstance(formation, dict) and isinstance(formation.get("steps"), list):
        for st in formation["steps"]:
            if not isinstance(st, dict):
                continue
            if isinstance(st.get("readout_ids"), list) and stripped_ids:
                st["readout_ids"] = [rid for rid in st["readout_ids"] if rid not in stripped_ids]
            sem_kind = str(st.get("semantic_kind") or "").strip()
            s_idx = st.get("step_index")
            focus_hit = any(fid in stripped_ids for fid in (st.get("focus_ids") or ()) if isinstance(fid, str))
            is_target_step = sem_kind != "INIT" and (
                (isinstance(s_idx, int) and s_idx in sanitized_step_copy)
                or sem_kind == "FINAL_RESULT"
                or focus_hit
            )
            if is_target_step:
                if sem_kind == "FINAL_RESULT":
                    st["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
                if isinstance(st.get("focus_ids"), list) and focus_hit:
                    clean_focus = [fid for fid in st["focus_ids"] if fid not in stripped_ids]
                    if not clean_focus:
                        vis_cands = [
                            str(vid) for vid in (st.get("visible_ids") or ())
                            if isinstance(vid, str) and vid in non_meas_by_id
                        ]
                        clean_focus = [
                            vid for vid in vis_cands
                            if non_meas_by_id[vid].get("type") in ("section", "solid", "curved_solid", "sphere3")
                            or "target" in (non_meas_by_id[vid].get("display_group") or ())
                            or "distance_witness" in (non_meas_by_id[vid].get("display_group") or ())
                        ][:4]
                    st["focus_ids"] = clean_focus
                safe_txt = _safe_qualitative_measure_copy(
                    st.get("learner_text"),
                    None,
                    removed_texts,
                )
                if not st.get("learner_text") or safe_txt.startswith("Quan sát đối tượng mục tiêu"):
                    cand_ev = sanitized_step_copy.get(s_idx)
                    if cand_ev:
                        safe_txt = cand_ev
                old_st = st.get("learner_text")
                if isinstance(old_st, str) and old_st.strip() and old_st.strip() != safe_txt:
                    removed_texts.append(old_st.strip())
                st["learner_text"] = safe_txt
                summary = st.get("step_summary")
                if isinstance(summary, dict):
                    res_val = summary.pop("result", None)
                    if isinstance(res_val, str) and res_val.strip():
                        removed_texts.append(res_val.strip())
                    if "what" in summary:
                        summary["what"] = safe_txt
            summary = st.get("step_summary")
            if isinstance(summary, dict) and isinstance(summary.get("next_use"), list):
                cleaned_nu: list[Any] = []
                for nu in summary["next_use"]:
                    if not isinstance(nu, str):
                        cleaned_nu.append(nu)
                        continue
                    nu_hit = any(rt and rt in nu for rt in removed_texts)
                    if not nu_hit and sanitized_step_copy:
                        nu_hit = any(
                            f"Bước {target_idx + 1}:" in nu and ("=" in nu or "bằng" in nu.lower())
                            for target_idx in sanitized_step_copy
                        )
                    cleaned_nu.append("Quan sát đối tượng mục tiêu ở bước kết luận trên hình 3D." if nu_hit else nu)
                summary["next_use"] = cleaned_nu

    sc = _strip_extra_student_keys_recursive(sc)
    return sc, sanitized_step_copy, removed_texts


def _ensure_student_semantic_contract(sc: dict[str, Any]) -> None:
    if (
        isinstance(sc.get("formation"), dict)
        and isinstance(sc["formation"].get("steps"), list)
        and sc["formation"]["steps"]
        and not isinstance(sc.get("semantic_presentation_contract"), dict)
    ):
        from app.simulation.construction.educational_presentation import normalize_official_sample_semantic_contract
        normalize_official_sample_semantic_contract(sc)


def project_scene3d_for_student(scene3d: dict[str, Any]) -> dict[str, Any]:
    """Return a deep-copied `scene3d` safe for student/guest/share display (zero final answers)."""
    if not isinstance(scene3d, dict):
        return scene3d
    sc, _, _ = _sanitize_student_scene3d_with_index(scene3d)
    _ensure_student_semantic_contract(sc)
    return sc


_NODE_VERIF_MEASURE_KEYS: frozenset[str] = frozenset(
    set(_MEASURE_VALUE_KEYS)
    | {
        "area",
        "area_exact",
        "volume",
        "volume_exact",
        "perimeter",
        "perimeter_exact",
        "distance",
        "length",
        "radius",
        "surface_area",
        "angle",
        "angle_deg",
    }
)


def _sanitize_plan_for_student(plan: dict[str, Any]) -> dict[str, Any]:
    pl = deepcopy(plan)
    for k in _MEASURE_VALUE_KEYS:
        pl.pop(k, None)
    if isinstance(pl.get("scene3d"), dict):
        pl["scene3d"] = project_scene3d_for_student(pl["scene3d"])
    psg = pl.get("presentation_step_graph")
    if isinstance(psg, dict) and isinstance(psg.get("steps"), list):
        for st in psg["steps"]:
            if not isinstance(st, dict):
                continue
            ee = st.get("explanation_evidence")
            if isinstance(ee, dict):
                if isinstance(ee.get("derived_constraints"), list):
                    ee["derived_constraints"] = [
                        dc for dc in ee["derived_constraints"]
                        if not (
                            isinstance(dc, str)
                            and dc.strip().startswith(("answer=", "area=", "volume=", "distance="))
                        )
                    ]
                nv = ee.get("node_verification")
                if isinstance(nv, dict):
                    for k in _NODE_VERIF_MEASURE_KEYS:
                        nv.pop(k, None)
    pl = _strip_extra_student_keys_recursive(pl)
    return pl


def _sanitize_config_frames_and_steps(
    cfg: Any,
    sanitized_step_copy: dict[int, str],
    removed_texts: list[str] | None = None,
) -> Any:
    if not isinstance(cfg, dict):
        return cfg
    out_cfg = deepcopy(cfg)
    removed = [rt for rt in (removed_texts or ()) if rt]
    for key in ("frames", "view_steps"):
        items = out_cfg.get(key)
        if not isinstance(items, list):
            continue
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            if "narration" not in item:
                continue
            matched_idx: int | None = None
            for idx_key in ("step_index", "view_index", "index", "step"):
                cand = item.get(idx_key)
                if isinstance(cand, int) and not isinstance(cand, bool) and cand in sanitized_step_copy:
                    matched_idx = cand
                    break
            if matched_idx is None:
                lo, hi = item.get("frame_lo"), item.get("frame_hi")
                if isinstance(lo, int) and isinstance(hi, int):
                    for k_idx in sanitized_step_copy:
                        if lo <= k_idx <= hi:
                            matched_idx = k_idx
                            break
            if matched_idx is None and idx in sanitized_step_copy:
                matched_idx = idx
            if matched_idx is not None:
                item["narration"] = sanitized_step_copy[matched_idx]
            elif isinstance(item.get("narration"), str) and any(rt in item["narration"] for rt in removed):
                item["narration"] = _safe_measure_copy(None)
    return out_cfg


def _project_alternative_plans_for_student(
    alts: Any,
    dc_bundle: dict[str, Any] | None = None,
) -> Any:
    if isinstance(dc_bundle, dict) and isinstance(dc_bundle.get("plans"), list):
        return [_sanitize_plan_for_student(p) if isinstance(p, dict) else p for p in dc_bundle["plans"]]
    if not isinstance(alts, list):
        return alts
    plan_dicts = [deepcopy(p) for p in alts if isinstance(p, dict)]
    projected_plans: list[dict[str, Any]] | None = None
    if plan_dicts and all(isinstance(p.get("scene3d"), dict) for p in plan_dicts):
        tmp_bundle = {
            "plans": plan_dicts,
            "plans_count": len(plan_dicts),
            "active_plan_index": 0,
            "multiplan_validation": {"valid": True, "answer_parity_verified": True},
        }
        projected_plans = PA.project_student_facing_construction_bundle(tmp_bundle).get("plans")
    source_list = projected_plans if isinstance(projected_plans, list) and len(projected_plans) == len(plan_dicts) else plan_dicts
    return [_sanitize_plan_for_student(p) for p in source_list]


def project_envelope_for_role(envelope: dict[str, Any], *, audience: Audience) -> dict[str, Any]:
    """Project an analyze/history/library `envelope` per role (`internal` returns untouched)."""
    if audience == "internal" or not isinstance(envelope, dict):
        return envelope
    out = deepcopy(envelope)

    sanitized_step_copy: dict[int, str] = {}
    removed_texts: list[str] = []
    if isinstance(out.get("scene3d"), dict):
        sc, sanitized_step_copy, removed_texts = _sanitize_student_scene3d_with_index(out["scene3d"])
        _ensure_student_semantic_contract(sc)
        out["scene3d"] = sc

    if isinstance(out.get("config"), dict) and (sanitized_step_copy or removed_texts):
        out["config"] = _sanitize_config_frames_and_steps(out["config"], sanitized_step_copy, removed_texts)

    projected_dc_bundle: dict[str, Any] | None = None
    dc = out.get("dynamic_construction")
    if isinstance(dc, dict):
        dc_out = deepcopy(dc)
        for mk in _MEASURE_VALUE_KEYS:
            dc_out.pop(mk, None)
        if isinstance(dc_out.get("bundle"), dict):
            projected_dc_bundle = PA.project_student_facing_construction_bundle(dc_out["bundle"])
            if isinstance(projected_dc_bundle.get("plans"), list):
                projected_dc_bundle["plans"] = [
                    _sanitize_plan_for_student(p) if isinstance(p, dict) else p
                    for p in projected_dc_bundle["plans"]
                ]
            dc_out["bundle"] = _strip_extra_student_keys_recursive(projected_dc_bundle)
        if (
            dc_out.get("status") != "DEFERRED"
            or "bundle" in dc_out
            or any(k in dc for k in _MEASURE_VALUE_KEYS)
        ):
            dc_out["audience"] = "student"
            dc_out["student_projection_version"] = STUDENT_PROJECTION_VERSION
        out["dynamic_construction"] = _strip_extra_student_keys_recursive(dc_out)

    if "alternative_plans" in out and out["alternative_plans"] is not None:
        out["alternative_plans"] = _project_alternative_plans_for_student(
            out["alternative_plans"], projected_dc_bundle
        )

    had_hybrid_preview = isinstance(out.get("hybrid_preview"), dict)
    out = _strip_extra_student_keys_recursive(out)
    if had_hybrid_preview and isinstance(out.get("hybrid_preview"), dict):
        out["hybrid_preview"]["answers"] = []
        out["hybrid_preview"]["audience"] = "student"
        out["hybrid_preview"]["student_projection_version"] = STUDENT_PROJECTION_VERSION
        out["hybrid_preview"]["answer_disclosure_policy"] = ANSWER_DISCLOSURE_POLICY_STUDENT
    out["audience"] = "student"
    out["student_projection_version"] = STUDENT_PROJECTION_VERSION
    out["answer_disclosure_policy"] = ANSWER_DISCLOSURE_POLICY_STUDENT
    return out


def _sanitize_construction_trace_for_student(trace: Any) -> Any:
    if not isinstance(trace, list):
        return trace
    out: list[Any] = []
    for entry in trace:
        if not isinstance(entry, dict):
            out.append(entry)
            continue
        item = deepcopy(entry)
        step_name = str(item.get("step") or "").strip().lower()
        rule_name = str(item.get("rule") or "").strip().lower()
        is_answer_step = step_name in {"certify_answer", "verify_answer", "measure", "final_answer"} or rule_name == "independent_closed_form"
        if is_answer_step or "value" in item:
            if item.get("provenance") != "GIVEN":
                for mk in _MEASURE_VALUE_KEYS:
                    item.pop(mk, None)
        postconds = item.get("postconditions")
        if isinstance(postconds, list):
            cleaned_post: list[Any] = []
            for p in postconds:
                if isinstance(p, str) and p.startswith("closed_form_matched("):
                    obj_lbl = str(item.get("object") or "goal").strip()
                    cleaned_post.append(f"closed_form_matched({obj_lbl})")
                else:
                    cleaned_post.append(p)
            item["postconditions"] = cleaned_post
        out.append(item)
    return out


def _sanitize_route_d_for_student(rd: dict[str, Any]) -> dict[str, Any]:
    rd_out = deepcopy(rd)
    if isinstance(rd_out.get("scene3d"), dict):
        rd_out["scene3d"] = project_scene3d_for_student(rd_out["scene3d"])
    if isinstance(rd_out.get("sections"), list):
        for sec in rd_out["sections"]:
            if isinstance(sec, dict):
                for sk in _SECTION_NUMERIC_KEYS:
                    sec.pop(sk, None)
    if "construction_trace" in rd_out:
        rd_out["construction_trace"] = _sanitize_construction_trace_for_student(rd_out["construction_trace"])
    if isinstance(rd_out.get("relation_certificates"), list):
        for rcert in rd_out["relation_certificates"]:
            if isinstance(rcert, dict) and isinstance(rcert.get("RESULT_CERTIFICATE"), dict):
                for ck in ("certified_values", "certified_value", *_MEASURE_VALUE_KEYS):
                    rcert["RESULT_CERTIFICATE"].pop(ck, None)
    rd_out = _strip_extra_student_keys_recursive(rd_out)
    rd_out["audience"] = "student"
    rd_out["student_projection_version"] = STUDENT_PROJECTION_VERSION
    rd_out["answer_disclosure_policy"] = ANSWER_DISCLOSURE_POLICY_STUDENT
    return rd_out


def project_api_response_for_role(response: dict[str, Any], *, audience: Audience) -> dict[str, Any]:
    """Project full HTTP API response (`/api/analyze`) per caller audience."""
    if audience == "internal" or not isinstance(response, dict):
        return response
    out = deepcopy(response)

    if isinstance(out.get("envelope"), dict):
        out["envelope"] = project_envelope_for_role(out["envelope"], audience="student")

    rd = out.get("route_d")
    if isinstance(rd, dict):
        out["route_d"] = _sanitize_route_d_for_student(rd)

    hp = out.get("hybrid_preview")
    if isinstance(hp, dict):
        hp_out = _strip_extra_student_keys_recursive(hp)
        if isinstance(hp_out.get("scene3d"), dict):
            hp_out["scene3d"] = project_scene3d_for_student(hp_out["scene3d"])
        hp_out["audience"] = "student"
        hp_out["student_projection_version"] = STUDENT_PROJECTION_VERSION
        out["hybrid_preview"] = hp_out

    had_hp = isinstance(out.get("hybrid_preview"), dict)
    out = _strip_extra_student_keys_recursive(out)
    if had_hp and isinstance(out.get("hybrid_preview"), dict):
        out["hybrid_preview"]["answers"] = []
        out["hybrid_preview"]["audience"] = "student"
        out["hybrid_preview"]["student_projection_version"] = STUDENT_PROJECTION_VERSION
        out["hybrid_preview"]["answer_disclosure_policy"] = ANSWER_DISCLOSURE_POLICY_STUDENT
    out["audience"] = "student"
    out["student_projection_version"] = STUDENT_PROJECTION_VERSION
    out["answer_disclosure_policy"] = ANSWER_DISCLOSURE_POLICY_STUDENT
    return out


def project_share_snapshot_for_student(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Always project public read-only share snapshots for `student` audience."""
    if not isinstance(snapshot, dict):
        return snapshot
    out = deepcopy(snapshot)
    if isinstance(out.get("scene3d"), dict):
        out["scene3d"] = project_scene3d_for_student(out["scene3d"])
    if isinstance(out.get("hybridView"), dict):
        hv = _strip_extra_student_keys_recursive(out["hybridView"])
        if isinstance(hv.get("scene3d"), dict):
            hv["scene3d"] = project_scene3d_for_student(hv["scene3d"])
        hv["answers"] = []
        hv["audience"] = "student"
        hv["student_projection_version"] = STUDENT_PROJECTION_VERSION
        out["hybridView"] = hv
    if isinstance(out.get("routeDSimulation"), dict):
        out["routeDSimulation"] = _sanitize_route_d_for_student(out["routeDSimulation"])
    if isinstance(out.get("alternativePlans"), list):
        out["alternativePlans"] = _project_alternative_plans_for_student(out["alternativePlans"])
    had_hv = isinstance(out.get("hybridView"), dict)
    out = _strip_extra_student_keys_recursive(out)
    if had_hv and isinstance(out.get("hybridView"), dict):
        out["hybridView"]["answers"] = []
        out["hybridView"]["audience"] = "student"
        out["hybridView"]["student_projection_version"] = STUDENT_PROJECTION_VERSION
    out["audience"] = "student"
    out["student_projection_version"] = STUDENT_PROJECTION_VERSION
    out["answer_disclosure_policy"] = ANSWER_DISCLOSURE_POLICY_STUDENT
    return out
