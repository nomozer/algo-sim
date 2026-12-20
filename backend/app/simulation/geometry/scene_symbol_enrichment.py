# -*- coding: utf-8 -*-
"""Exact-kernel derivation of `base_right_angles`, `equal_segment_marks`, and
`certified_given_dimensions` for prebuilt `Scene3D` payloads.

Kept under `app.simulation.geometry` (never inside `semantic_program/scene3d.py`)
so `scene3d.py` preserves its zero-geometry-import architectural boundary.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any

from .exact import Vec3


def enrich_scene3d_symbols_and_givens(
    scene: dict[str, Any],
    *,
    base_cycle: tuple[str, ...] | list[str] | None = None,
    given_dimensions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Derive Exact-Kernel verified `base_right_angles`, `equal_segment_marks`, and
    `certified_given_dimensions` for a `semantic_program` `Scene3D` payload.

    Uses the exact same mathematical rules and schema as Live (`presentation_adapter.py`
    `_compute_base_right_angles_and_equal_marks` and `scene3d-model.ts`
    `certifiedHybridGivenDimensions`), keeping construction steps, object geometry,
    and visibility timelines completely untouched.
    """
    objects = scene.get("objects") or []
    events = scene.get("events") or []
    steps = (scene.get("formation") or {}).get("steps") or []
    by_id = {str(o.get("id")): o for o in objects if o.get("id")}

    def _parse_vec(raw: Any) -> Vec3 | None:
        if not isinstance(raw, (list, tuple)) or len(raw) != 3:
            return None
        try:
            return Vec3(Fraction(str(raw[0])), Fraction(str(raw[1])), Fraction(str(raw[2])))
        except Exception:
            return None

    def _rat_list(v: Vec3) -> list[str]:
        return [str(v.x), str(v.y), str(v.z)]

    point_vecs: dict[str, Vec3] = {}
    for oid, o in by_id.items():
        if o.get("type") == "point3":
            v = _parse_vec(o.get("xyz"))
            if v is not None:
                point_vecs[oid] = v

    first_step_of: dict[str, int] = {}
    for st in steps:
        si = int(st.get("step_index") or 0)
        for oid in st.get("visible_ids") or ():
            if oid not in first_step_of:
                first_step_of[str(oid)] = si
    for ev in events:
        si = int(ev.get("step_index") or 0)
        for oid in [ev.get("object"), *(ev.get("objects") or ())]:
            if oid and str(oid) not in first_step_of:
                first_step_of[str(oid)] = si

    # 1. Base right-angle marks (exact dot product == 0 on base cycle; cap 4-corner rectangles at 2 corners avoiding altitude feet)
    alt_foot_ids: set[str] = set()
    for o in objects:
        pw = o.get("perpendicular_witness")
        if isinstance(pw, dict):
            fid = pw.get("foot_id")
            if isinstance(fid, str) and fid:
                alt_foot_ids.add(fid)
            foot_v = _parse_vec(pw.get("foot"))
            if foot_v is not None:
                for pid, pv in point_vecs.items():
                    if pv == foot_v:
                        alt_foot_ids.add(pid)

    cycle_ids: list[str] = [str(x) for x in (base_cycle or ()) if str(x) in point_vecs]
    if len(cycle_ids) < 3:
        for o in objects:
            if o.get("type") == "polygon3" and (
                o.get("surface_role") == "BASE_REGION" or "CONSTRUCT_BASE" in (o.get("formation_roles") or ())
            ):
                vids = [str(x) for x in (o.get("vertex_ids") or ()) if str(x) in point_vecs]
                if len(vids) >= 3:
                    cycle_ids = vids
                    break

    base_right_angles: list[dict[str, Any]] = []
    if len(cycle_ids) >= 3:
        n = len(cycle_ids)
        base_step = max((first_step_of.get(vid, 0) for vid in cycle_ids), default=0)
        cands: list[dict[str, Any]] = []
        for idx in range(n):
            prev_id = cycle_ids[(idx - 1) % n]
            cur_id = cycle_ids[idx]
            next_id = cycle_ids[(idx + 1) % n]
            u_vec = point_vecs[prev_id] - point_vecs[cur_id]
            v_vec = point_vecs[next_id] - point_vecs[cur_id]
            if u_vec.is_zero() or v_vec.is_zero():
                continue
            if u_vec.dot(v_vec) == 0:
                cands.append({
                    "vertex_id": cur_id,
                    "arm1_id": prev_id,
                    "arm2_id": next_id,
                    "at": _rat_list(point_vecs[cur_id]),
                    "u": _rat_list(u_vec),
                    "v": _rat_list(v_vec),
                    "step_index": int(base_step),
                })
        selected = cands
        if n == 4 and len(cands) == 4:
            non_alt = [i for i, c in enumerate(cands) if c["vertex_id"] not in alt_foot_ids]
            if len(non_alt) >= 2:
                selected = [cands[non_alt[0]], cands[non_alt[1]]]
            else:
                pref = non_alt[0] if non_alt else 0
                selected = [cands[pref], cands[(pref + 1) % 4]]
        base_right_angles = selected

    # 2. Equal-segment marks for exact midpoints (`producer` midpoint and exact `2*M == A + B`) on drawn solid edges / segments
    drawn_pairs: set[frozenset[str]] = set()
    for o in objects:
        if o.get("type") == "segment3":
            eps = o.get("endpoint_ids") or o.get("depends") or ()
            p_eps = [str(x) for x in eps if str(x) in point_vecs]
            if len(p_eps) == 2:
                drawn_pairs.add(frozenset(p_eps))
        elif o.get("type") == "solid" and o.get("vertex_ids") and o.get("faces"):
            svids = [str(x) for x in o["vertex_ids"]]
            for fc in o["faces"]:
                for k in range(len(fc)):
                    ia, ib = fc[k], fc[(k + 1) % len(fc)]
                    if 0 <= ia < len(svids) and 0 <= ib < len(svids):
                        drawn_pairs.add(frozenset((svids[ia], svids[ib])))
        elif o.get("type") == "polygon3" and o.get("vertex_ids"):
            pvids = [str(x) for x in o["vertex_ids"]]
            for k in range(len(pvids)):
                drawn_pairs.add(frozenset((pvids[k], pvids[(k + 1) % len(pvids)])))

    mid_records: list[tuple[int, str, str, str]] = []
    seen_mid_keys: set[tuple[str, frozenset[str]]] = set()
    for o in objects:
        if o.get("type") != "point3":
            continue
        prod = o.get("producer")
        mid_id = str(o.get("id") or "")
        if mid_id not in point_vecs:
            continue
        cand_pair: tuple[str, str] | None = None
        if prod in ("midpoint", "construct_point.midpoint"):
            deps = [str(d) for d in (o.get("depends") or ()) if str(d) in point_vecs]
            if len(deps) == 2:
                cand_pair = (deps[0], deps[1])
        elif prod in ("project_onto", "construct_point.project_onto"):
            for d_ref in (o.get("depends") or ()):
                host = by_id.get(str(d_ref))
                if host and host.get("type") in ("line3", "segment3"):
                    h_pts = [str(x) for x in (host.get("endpoint_ids") or host.get("depends") or ()) if str(x) in point_vecs]
                    if len(h_pts) == 2:
                        cand_pair = (h_pts[0], h_pts[1])
                        break
        if cand_pair is None:
            continue
        a_id, b_id = cand_pair
        if frozenset((a_id, b_id)) not in drawn_pairs and not (
            frozenset((a_id, mid_id)) in drawn_pairs and frozenset((mid_id, b_id)) in drawn_pairs
        ):
            continue
        va, vm, vb = point_vecs[a_id], point_vecs[mid_id], point_vecs[b_id]
        if va == vb or not (vm + vm == va + vb):
            continue
        mkey = (mid_id, frozenset((a_id, b_id)))
        if mkey not in seen_mid_keys:
            seen_mid_keys.add(mkey)
            mid_records.append((first_step_of.get(mid_id, 0), mid_id, a_id, b_id))

    mid_records.sort(key=lambda item: (item[0], item[1]))
    equal_segment_marks: list[dict[str, Any]] = []
    half_len_sq_to_tick: dict[Fraction, int] = {}
    for sidx, mid_id, a_id, b_id in mid_records:
        va, vm, vb = point_vecs[a_id], point_vecs[mid_id], point_vecs[b_id]
        half_diff = vm - va
        half_len_sq = half_diff.dot(half_diff)
        if half_len_sq not in half_len_sq_to_tick:
            half_len_sq_to_tick[half_len_sq] = (len(half_len_sq_to_tick) % 3) + 1
        tick_count = half_len_sq_to_tick[half_len_sq]
        equal_segment_marks.append({
            "midpoint_id": mid_id,
            "endpoint_a_id": a_id,
            "endpoint_b_id": b_id,
            "point_a": _rat_list(va),
            "midpoint": _rat_list(vm),
            "point_b": _rat_list(vb),
            "tick_count": tick_count,
            "step_index": int(sidx),
        })

    # 3. Certified given dimensions (fail-closed exact-kernel verification before attachment)
    certified_givens: list[dict[str, Any]] = []
    for idx, gd in enumerate(given_dimensions or ()):
        kind = str(gd.get("kind") or "length")
        subject_ids = [str(x) for x in (gd.get("subjectIds") or ())]
        if not subject_ids or not all(sid in by_id for sid in subject_ids):
            raise ValueError(f"Certified given dimension references missing scene object(s): {gd}")
        expected_sq = gd.get("verify_dist_sq")
        if expected_sq is not None:
            exp_frac = Fraction(expected_sq)
            if len(subject_ids) == 2 and subject_ids[0] in point_vecs and subject_ids[1] in point_vecs:
                diff = point_vecs[subject_ids[1]] - point_vecs[subject_ids[0]]
                actual_sq = diff.dot(diff)
                if actual_sq != exp_frac:
                    raise ValueError(
                        f"Certified given dimension mismatch for {gd.get('notation')}: "
                        f"expected dist_sq={exp_frac}, actual={actual_sq}"
                    )
            elif len(subject_ids) == 1:
                so = by_id[subject_ids[0]]
                r_raw = so.get("radius_sq")
                if kind == "length" and gd.get("notation") == "R" and r_raw is not None:
                    if Fraction(str(r_raw)) != exp_frac:
                        raise ValueError(
                            f"Certified radius mismatch for {gd.get('notation')}: "
                            f"expected {exp_frac}, actual {r_raw}"
                        )
        entry: dict[str, Any] = {
            "id": str(gd.get("id") or f"sample_given:{idx}:{'-'.join(subject_ids)}"),
            "subjectIds": subject_ids,
            "kind": kind,
            "anchor": str(gd.get("anchor") or ("segment" if len(subject_ids) == 2 and kind == "length" else "solid")),
            "notation": str(gd["notation"]),
            "label": str(gd["label"]),
            "valueDisplay": str(gd["valueDisplay"]),
        }
        certified_givens.append(entry)

    if base_right_angles:
        scene["base_right_angles"] = base_right_angles
    if equal_segment_marks:
        scene["equal_segment_marks"] = equal_segment_marks
    if certified_givens:
        scene["certified_given_dimensions"] = certified_givens
    return scene
