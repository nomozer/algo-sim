# -*- coding: utf-8 -*-
"""Backend visual lifecycle: helper retirement & projection perpendicular witnesses (introduced in C176)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
from app.simulation.construction.educational_presentation import (
    normalize_official_sample_semantic_contract,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _load_sample(sid: str) -> dict[str, Any]:
    for fname in ("geometry-samples.json", "advanced-geometry-samples.json"):
        raw = json.loads((REPO_ROOT / "frontend" / "src" / "data" / fname).read_text(encoding="utf-8"))
        for s in raw.get("samples", raw):
            if s.get("id") == sid:
                return s
    raise KeyError(sid)


def _norm_scene_copy(sid: str) -> dict[str, Any]:
    s = _load_sample(sid)
    sc = json.loads(json.dumps(s["envelope"]["scene3d"]))
    # Force fresh normalization to test updated normalizer logic on raw/existing scenes
    sc.pop("semantic_presentation_contract", None)
    for o in sc.get("objects", []):
        if isinstance(o, dict):
            o.pop("visibility_lifecycle", None)
            o.pop("visual_role", None)
    return normalize_official_sample_semantic_contract(sc)


def test_sample_measurement_only_and_coincident_line3_helpers_superseded():
    """All measurement-only / edge-coincident line3 helpers in samples must not stay persistent_active."""
    sc = _norm_scene_copy("khoang-cach-diem-mat-phang-nghieng")
    by_id = {o["id"]: o for o in sc["objects"]}
    for lid in ("ah", "sb", "bc"):
        lo = by_id[lid]
        assert lo["visual_role"] == "superseded_math_helper", f"{lid}: {lo.get('visual_role')}"
        assert lo["visibility_lifecycle"]["hide_after_step"] == -1
        assert lo["visibility_lifecycle"]["active_windows"] == []

    # Base face plane day (ABC) coincides with base polygon and must not pop in as persistent/flash slab
    day = by_id["day"]
    assert day["visibility_lifecycle"]["hide_after_step"] == -1
    assert day["visibility_lifecycle"]["active_windows"] == []


def test_sample_projection_segment_gets_certified_perpendicular_witness():
    """Finite projection segment doan_AH (H = project_onto(A, sbc)) must carry verified perpendicular_witness."""
    from scripts.build_advanced_geometry_samples import (  # type: ignore[import-not-found]
        bai_3_khoang_cach_diem_mat_phang_nghieng,
    )
    from app.simulation.semantic_program.contract import SemanticProgramSpec
    from app.simulation.semantic_program.formation import hoan_thien_dung_hinh
    from app.simulation.semantic_program.interpreter import SemanticProgramInterpreter
    from app.simulation.semantic_program.scene3d import build_scene3d
    from app.simulation.semantic_program.simulation_state import build_simulation_state

    raw_spec, contract = bai_3_khoang_cach_diem_mat_phang_nghieng()
    spec = hoan_thien_dung_hinh(SemanticProgramSpec.model_validate(raw_spec), contract).spec
    ket = SemanticProgramInterpreter().execute(spec)
    assert ket.status == "completed"
    sim = build_simulation_state(spec, ket, contract, prefer_declared_plane_names=True, common_perpendicular_witness=True)
    sc = build_scene3d(sim)
    by_id = {o["id"]: o for o in sc["objects"]}
    doan_ah = by_id["doan_AH"]
    pw = doan_ah.get("perpendicular_witness")
    assert isinstance(pw, dict), "doan_AH must carry certified perpendicular_witness"
    assert pw["relation"] == "line_perpendicular_plane"
    assert pw["foot_id"] == "H"
    assert pw["status"] == "ENGINE_VERIFIED"
    assert pw["can_present_as_proven"] is True
    # H lies on edge SB (built before AH): the in-plane arm rides that edge. HC is built AFTER AH, so an arm H→C
    # would make the renderer draw the HC leg one step before its own construction step.
    assert pw["marker"]["u_to"] in ("B", "S")


def _witness_arm_violations(samples: list[dict[str, Any]]) -> list[str]:
    """Every marker `u_to` arm foot→P must rest on a finite segment/edge created no later than the witnessed segment
    (shared endpoints, or the foot strictly inside an edge with P as an endpoint). Order comes from the scene's own
    `events`, independent of the implementation's statement order."""
    from fractions import Fraction

    def xyz(o: dict[str, Any]) -> tuple[Fraction, ...] | None:
        v = o.get("xyz")
        return tuple(Fraction(str(c)) for c in v) if isinstance(v, list) and len(v) == 3 else None

    bad: list[str] = []
    for s in samples:
        sc = s["envelope"]["scene3d"]
        objs = {o["id"]: o for o in sc["objects"]}
        step = {e["object"]: int(e["step_index"]) for e in sc.get("events", []) if e.get("object")}
        edges: list[tuple[str, str, int]] = []
        for o in objs.values():
            t = step.get(o["id"], 0)
            if o["type"] == "segment3" and len(o.get("endpoint_ids") or ()) == 2:
                edges.append((*map(str, o["endpoint_ids"]), t))  # type: ignore[arg-type]
            elif o["type"] in ("polygon3", "section"):
                v = list(o.get("vertex_ids") or ())
                edges += [(str(v[i]), str(v[(i + 1) % len(v)]), t) for i in range(len(v))]
            elif o["type"] == "solid":
                v = list(o.get("vertex_ids") or ())
                for f in o.get("faces") or ():
                    edges += [(str(v[f[i]]), str(v[f[(i + 1) % len(f)]]), t) for i in range(len(f))]
        for o in objs.values():
            pw = o.get("perpendicular_witness") or {}
            foot, to = pw.get("foot_id"), (pw.get("marker") or {}).get("u_to")
            if o["type"] != "segment3" or not foot or not to:
                continue
            han = step.get(o["id"], 0)
            fp = xyz(objs.get(foot, {}))
            ok = False
            for a, b, t in edges:
                if t > han:
                    continue
                if {a, b} == {foot, to}:
                    ok = True
                elif to in (a, b) and foot not in (a, b) and fp:
                    pa, pb = xyz(objs.get(a, {})), xyz(objs.get(b, {}))
                    if pa and pb:
                        ab = [pb[i] - pa[i] for i in range(3)]
                        af = [fp[i] - pa[i] for i in range(3)]
                        cross = (af[1] * ab[2] - af[2] * ab[1], af[2] * ab[0] - af[0] * ab[2], af[0] * ab[1] - af[1] * ab[0])
                        tt = sum(af[i] * ab[i] for i in range(3))
                        ok = cross == (0, 0, 0) and 0 < tt < sum(c * c for c in ab)
                if ok:
                    break
            # No earlier support at all is allowed only when NO segment from the foot to `to` exists in the scene:
            # then the leg is the Owner-accepted witness stroke, not an early copy of a later construction.
            later = any({a, b} == {foot, to} and t > han for a, b, t in edges)
            if not ok and later:
                bad.append(f"{s['id']}:{o['id']} u_to={to} rests on a segment built after step {han}")
    return bad


def test_witness_marker_arms_never_rest_on_a_later_construction():
    samples: list[dict[str, Any]] = []
    for fname in ("geometry-samples.json", "advanced-geometry-samples.json"):
        raw = json.loads((REPO_ROOT / "frontend" / "src" / "data" / fname).read_text(encoding="utf-8"))
        samples += raw.get("samples", raw)
    assert _witness_arm_violations(samples) == []


@pytest.mark.parametrize(
    "prompt",
    [
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Tính khoảng cách từ A đến (SBD).",
        "Cho hình chóp đều S.ABCD có cạnh đáy bằng 4a và cạnh bên bằng 2a√6. Tính góc nhị diện [S, BC, A].",
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh a, AA' = 2a. Tính khoảng cách giữa AB và CC'.",
    ],
)
def test_live_dynamic_plans_retire_helper_lines_and_certify_projection_segments(
    prompt: str, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    res = prepare_local_slm_v9_hybrid(prompt).run().response
    env = res.get("envelope") or {}
    sim = env.get("simulation") or {}
    scenes = []
    sc0 = env.get("scene3d") or sim.get("scene3d")
    if isinstance(sc0, dict):
        scenes.append(("primary", sc0))
    for i, alt in enumerate(env.get("alternative_plans") or sim.get("alternative_plans") or []):
        if isinstance(alt, dict) and isinstance(alt.get("scene3d"), dict):
            scenes.append((f"alt{i+1}", alt["scene3d"]))
    assert scenes

    for label, sc in scenes:
        steps = (sc.get("formation") or {}).get("steps") or []
        if not steps:
            continue
        last_step = len(steps) - 1
        by_id = {o["id"]: o for o in sc.get("objects", []) if isinstance(o, dict) and o.get("id")}
        # No non-target auxiliary / edge_line_ref line3 should remain active through last_step unless skew studied line
        for oid, o in by_id.items():
            if o.get("type") != "line3":
                continue
            dg = set(o.get("display_group") or ())
            if "target" in dg:
                continue
            src_op = str((o.get("source") or {}).get("producing_operation_id") or "")
            if "skew" in src_op:
                continue
            lc = o.get("visibility_lifecycle") or {}
            wins = lc.get("active_windows") or []
            ha = lc.get("hide_after_step")
            if wins and int(wins[-1][1]) >= last_step and ha is None:
                # Allowed only if no finite segment/edge shares its endpoints AND it has an active final-step consumer
                deps = set(o.get("depends") or ())
                has_finite_seg = any(
                    so.get("type") == "segment3"
                    and set(so.get("endpoint_ids") or so.get("depends") or ()) == deps
                    and len(deps) == 2
                    for so in by_id.values()
                )
                assert not has_finite_seg, f"{label}: superseded line3 {oid} remained persistent_active through final step {last_step}: {lc}"

        # Every op.project_point_to_line / op.project_point_to_plane witness segment must have perpendicular_witness
        for oid, o in by_id.items():
            if o.get("type") != "segment3":
                continue
            eps = o.get("endpoint_ids") or o.get("depends") or []
            if len(eps) != 2:
                continue
            for ep in eps:
                pt = by_id.get(ep) or {}
                prod_pt = str(pt.get("producer") or "")
                if prod_pt in ("op.project_point_to_line", "op.project_point_to_plane") and pt.get("origin") == "derived":
                    assert isinstance(o.get("perpendicular_witness"), dict), (
                        f"{label}: projection witness segment {oid} (foot {ep}, producer {prod_pt}) missing perpendicular_witness"
                    )
