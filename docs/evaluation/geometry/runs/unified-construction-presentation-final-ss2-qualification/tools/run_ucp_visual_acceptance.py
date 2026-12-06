# -*- coding: utf-8 -*-
"""Cycle 5 Runner: Unified Presentation + 21 Generated + 1 Boundary + 22 Samples + Chromium Proofs + 5 Contact Sheets."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from PIL import Image, ImageDraw, ImageFont  # type: ignore

TOOLS_DIR = Path(__file__).resolve().parent
UCP_DIR = TOOLS_DIR.parent
WT01_DIR = Path(__file__).resolve().parents[6]
assert (WT01_DIR / "backend" / "app").is_dir(), f"Invalid WT01_DIR: {WT01_DIR}"
for _p in (str(WT01_DIR / "backend"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ucp_common as U  # noqa: E402
import ucp_rubric_and_cases as UR  # noqa: E402
from app.simulation.construction import bridge as B, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_contact_sheet(
    title: str,
    rows: list[tuple[str, list[tuple[str, Path]]]],
    out_path: Path,
    *,
    thumb_w: int = 380,
    thumb_h: int = 238,
) -> None:
    max_cols = max(len(r[1]) for r in rows)
    pad = 14
    hdr_h = 40
    row_lbl_h = 26
    cap_h = 24
    canvas_w = pad + max_cols * (thumb_w + pad)
    canvas_h = hdr_h + sum(row_lbl_h + thumb_h + cap_h + pad for _ in rows) + pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), (246, 248, 252))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    draw.rectangle([0, 0, canvas_w, hdr_h], fill=(22, 33, 56))
    draw.text((pad, 13), title, fill=(255, 255, 255), font=font)

    y = hdr_h + pad // 2
    for row_label, cells in rows:
        draw.text((pad, y + 5), row_label, fill=(30, 41, 59), font=font)
        y += row_lbl_h
        for col_idx, (cap, img_path) in enumerate(cells):
            x = pad + col_idx * (thumb_w + pad)
            with Image.open(img_path) as im:
                rgb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                sheet.paste(rgb, (x, y))
            draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(180, 192, 210), width=1)
            draw.text((x + 4, y + thumb_h + 4), cap[:56], fill=(51, 65, 85), font=font)
        y += thumb_h + cap_h + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True)


def _make_overview_grid(title: str, cells: list[tuple[str, Path]], out_path: Path, *, cols: int = 3, thumb_w: int = 380, thumb_h: int = 238) -> None:
    pad, cap_h, hdr_h = 12, 22, 38
    n_rows = (len(cells) + cols - 1) // cols
    canvas_w = pad + cols * (thumb_w + pad)
    canvas_h = hdr_h + pad + n_rows * (thumb_h + cap_h + pad)
    sheet = Image.new("RGB", (canvas_w, canvas_h), (248, 250, 252))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.rectangle([0, 0, canvas_w, hdr_h], fill=(15, 23, 42))
    draw.text((pad, 12), title, fill=(255, 255, 255), font=font)

    for idx, (cap, p) in enumerate(cells):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = hdr_h + pad + r * (thumb_h + cap_h + pad)
        with Image.open(p) as im:
            rgb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(rgb, (x, y))
        draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(180, 192, 210), width=1)
        draw.text((x + 4, y + thumb_h + 3), cap[:56], fill=(30, 41, 59), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True)


def main() -> int:
    U.make_run_dirs()
    work_dir = U.UCP_WORK_ROOT
    work_dir.mkdir(parents=True, exist_ok=True)

    specs = UR.build_22_acceptance_cases()
    planner = U.DynamicConstructionPlanner(mode="v2")
    gf = U.guide_factory(U.REL98_PROFILE)
    bd = U.SearchBudget(**U.BUDGET_COMMON, **P.SEARCH_ENGINES[U.CPSEQ_ENGINE])

    gen_rows: list[dict[str, Any]] = []
    gen_envelopes: list[dict[str, Any]] = []

    for sp in specs:
        cid = str(sp["case_id"])
        pt = str(sp["problem_text"])
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            if not (br.accepted and br.frame is not None):
                gen_rows.append({
                    "case_id": cid,
                    "title": str(sp.get("label") or cid),
                    "family_bucket": sp["family_bucket"],
                    "category": sp["category"],
                    "renderable": False,
                    "status": "BRIDGE_REFUSED",
                    "bridge_code": str(br.source_gate_code),
                    "note": "Honest MISSING_GOAL boundary preserved.",
                    "total_score": None,
                })
                continue
            fr, gs = br.frame, br.goal_specs
        else:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]

        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"Failed planning {cid}"

        raw_bundle = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
        target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
        aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(pt,))
        assert aud["valid"] is True, f"Student leak detected on {cid}: {aud}"
        assert raw_bundle["multiplan_validation"]["valid"] is True

        raw_scene0 = raw_bundle["plans"][0]["scene3d"]
        vr = verify_full_proof_and_scene(pr.best_plan.proof_graph, fr.chart_metric, scene3d=raw_scene0, strict_node_replay=True)
        assert vr.passed, f"L0-L4 strict verification failed on {cid}: {vr.levels}"
        cont_issues = validate_construction_continuity(raw_scene0)
        assert cont_issues == [], f"Continuity issues on {cid}: {cont_issues}"

        scene0 = safe_bundle["plans"][0]["scene3d"]
        ctx = build_edit_context_from_plan_result(
            problem_id=cid, problem_text=pt, structural_family=sp["family_bucket"], frame=fr, goal_specs=gs, plan_result=pr,
        )
        steps = (scene0.get("formation") or {}).get("steps") or []
        edit0 = inspect_step_editability(ctx, str(steps[0].get("step_id") or "step_0"))
        edit_last = inspect_step_editability(ctx, str(steps[-1].get("step_id") or ""))
        has_derived_geom = any(o.get("origin") == "derived" and o.get("type") != "quantity" for o in (scene0.get("objects") or ()))
        derived_eds = [inspect_step_editability(ctx, str(s.get("step_id") or "")) for s in steps[1:-1]]
        edit_ok = bool((not edit0.editable) and (not edit_last.editable) and (any(e.editable for e in derived_eds) if has_derived_geom else True))

        rub = UR.score_scene_ucp_quality(
            case_id=cid,
            problem_text=pt,
            frame=fr,
            scene3d=scene0,
            student_zero_leak=bool(aud["valid"]),
            multiplan_valid=bool(raw_bundle["multiplan_validation"]["valid"]),
            editability_ok=edit_ok,
        )
        assert rub["total_score"] == 20, f"Rubric score < 20 on {cid}: {rub}"
        assert not rub["boilerplate_hits"], f"Boilerplate leaked on {cid}: {rub['boilerplate_hits']}"
        assert rub["upright_pyramid_ok"] is True, f"Sideways pyramid on {cid}"

        rub["title"] = str(sp.get("label") or cid)
        rub["family_bucket"] = sp["family_bucket"]
        rub["category"] = sp["category"]
        rub["renderable"] = True
        rub["status"] = "GOAL_VERIFIED"
        rub["plan_count"] = len(safe_bundle["plans"])
        rub["l0_l4_strict_passed"] = True
        rub["cc_errors"] = len(cont_issues)
        rub["step_texts"] = [str(st.get("learner_text") or "") for st in steps]
        gen_rows.append(rub)

        gen_envelopes.append({
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "domain": "geometry",
            "visual_mode": "2d",
            "title": sp["label"],
            "description": "UCPFSQ Unified Construction Presentation",
            "problem_statement": pt,
            "config": {
                "spec_version": "1.0",
                "title": sp["label"],
                "frames": [
                    {
                        "step_index": i,
                        "narration": str(st.get("learner_text") or f"Bước {i + 1}"),
                        "objects": [],
                        "highlighted_object_ids": list(st.get("focus_ids") or st.get("created_ids") or ()),
                    }
                    for i, st in enumerate(steps)
                ],
                "view_steps": [
                    {"view_index": i, "frame_lo": i, "frame_hi": i, "narration": str(st.get("learner_text") or "")}
                    for i, st in enumerate(steps)
                ],
                "grouping_level": "step",
                "presentation_overflow": False,
                "execution_truncated": False,
            },
            "scene3d": scene0,
            "alternative_plans": safe_bundle["plans"],
            "ucp_meta": {
                "case_id": cid,
                "family_bucket": sp["family_bucket"],
                "is_reference_sample": False,
                "forbidden_target_tokens": sorted(set(str(v) for v in target_ans.values() if len(str(v)) >= 2)),
            },
        })

    sample_envelopes = UR.build_22_sample_envelopes()
    sample_audit_rows: list[dict[str, Any]] = []
    for senv in sample_envelopes:
        sid = str(senv["ucp_meta"]["case_id"])
        sc = senv["scene3d"]
        steps = list((sc.get("formation") or {}).get("steps") or ())
        events = list(sc.get("events") or ())
        prose = [
            *[str(st.get(k) or "") for st in steps for k in ("learner_text", "title", "pedagogical_subtitle", "justification_text")],
            *[str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")],
        ]
        boiler_hits = [p for p in prose if p and UR._BOILERPLATE_RE.search(p)]
        assert not boiler_hits, f"Sample {sid} boilerplate: {boiler_hits}"
        sample_audit_rows.append({
            "sample_id": sid,
            "source_file": senv["ucp_meta"]["source_file"],
            "step_count": len(steps),
            "boilerplate_hits": len(boiler_hits),
        })

    (work_dir / "ucp_envelopes.json").write_text(
        json.dumps({"generated_envelopes": gen_envelopes, "sample_envelopes": sample_envelopes}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    proc = subprocess.run(
        ["node", str(TOOLS_DIR / "render_ucp_chromium.mjs")],
        cwd=str(WT01_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"render_ucp_chromium failed rc={proc.returncode}:\n{proc.stdout}\n{proc.stderr}")

    chr_rep = json.loads((work_dir / "ucp_chromium_report.json").read_text(encoding="utf-8"))
    assert chr_rep["all_cases_passed"] is True, "Chromium 43 cases check failed"
    assert chr_rep["all_proofs_passed"] is True, "Chromium mandatory proof check failed"

    # Build 5 crisp contact sheets
    cs_dir = UCP_DIR / "contact_sheets"
    shots_dir = UCP_DIR / "screenshots"
    work_all_dir = work_dir / "screenshots" / "all"

    gen_cells = [
        (f"{r['case_id']} ({r['total_score']}/20)", work_all_dir / f"{r['case_id']}.png")
        for r in gen_rows if r.get("renderable")
    ]
    samp_cells = [
        (f"{s['sample_id']} ({s['step_count']}b)", work_all_dir / f"{s['sample_id']}.png")
        for s in sample_audit_rows
    ]

    cs1 = cs_dir / "overview_21_generated_cases.png"
    cs2 = cs_dir / "overview_22_official_samples.png"
    cs3 = cs_dir / "proof_upright_pyramids_and_camera.png"
    cs4 = cs_dir / "proof_sphere_and_reversible_hiding.png"
    cs5 = cs_dir / "proof_sections_cone_switcher_and_editor.png"

    _make_overview_grid("UCPFSQ Overview: All 21 Renderable Generated Cases (WT-01 Fresh Build, 20/20 Rubric)", gen_cells, cs1, cols=3)
    _make_overview_grid("UCPFSQ Overview: All 22 Official Axo Samples (WT-01 Fresh Build, Zero Yellow Goal Box)", samp_cells, cs2, cols=4, thumb_w=320, thumb_h=200)
    _make_contact_sheet(
        "UCPFSQ Proof Sheet 1: Upright Pyramids & Base Openness (No Sideways Tilt, Exact K.EFGH Label)",
        [
            ("Row 1: Rect Pyramid P75_01 + K.EFGH Title P75_31 + Line-Plane Angle P75_12", [
                ("P75_01 upright", shots_dir / "proof_01_p75_01_upright.png"),
                ("P75_31 K.EFGH (no S.ABCD)", shots_dir / "proof_02_p75_31_k_efgh.png"),
                ("P75_12 upright", shots_dir / "proof_03_p75_12_upright.png"),
            ]),
            ("Row 2: Dihedral P75_17 + Skew P75_07 + Multi-Strategy P75_02", [
                ("P75_17 dihedral (3 plans)", shots_dir / "proof_04_p75_17_upright.png"),
                ("P75_07 skew lines", shots_dir / "proof_05_p75_07_upright.png"),
                ("P75_02 multi-plan", shots_dir / "proof_06_p75_02_upright.png"),
            ]),
        ],
        cs3,
    )
    _make_contact_sheet(
        "UCPFSQ Proof Sheet 2: Sphere Single-Step Formation & Reversible Auxiliary Hiding",
        [
            ("Row 1: Standalone Sphere Single-Step (Mid -> Final) + OHM Triangle Witness", [
                ("SEC_SPHERE Step 0 mid", shots_dir / "proof_07_sphere_standalone_mid.png"),
                ("SEC_SPHERE Step 0 settled", shots_dir / "proof_08_sphere_standalone_final.png"),
                ("SEC_SPHERE Step 2 OHM", shots_dir / "proof_09_sec_sphere_ohm_witness.png"),
            ]),
            ("Row 2: Official Sample chop-mat-cau-ngoai-tiep (Buoc 14 shown -> Buoc 15 hidden -> Back Buoc 14)", [
                ("Sample B14 aux shown", shots_dir / "proof_10_sample_circ_step14_shown.png"),
                ("Sample B15 aux hidden", shots_dir / "proof_11_sample_circ_step15_hidden.png"),
                ("Sample Back B14 restored", shots_dir / "proof_12_sample_circ_step14_restored.png"),
            ]),
            ("Row 3: Generated Circumsphere P75_47_mg_rtri (idx=8 shown -> idx=9 mid/hidden -> Back idx=8)", [
                ("P75_47 idx=8 aux shown", shots_dir / "proof_13_p75_47_step8_shown.png"),
                ("P75_47 idx=9 mid-formation", shots_dir / "proof_14_p75_47_step9_mid.png"),
                ("P75_47 idx=9 hidden", shots_dir / "proof_15_p75_47_step9_hidden.png"),
                ("P75_47 Back idx=8 restored", shots_dir / "proof_16_p75_47_step8_restored.png"),
            ]),
        ],
        cs4,
        thumb_w=320,
        thumb_h=200,
    )
    _make_contact_sheet(
        "UCPFSQ Proof Sheet 3: Cone (Q) SAB, Constrained Section MH, Inline Switcher & Teacher Editor",
        [
            ("Row 1: Cone Axial Plane (Q) Collapsed/Expanded + Constrained Section D.JKLP MH & Closed JKMH", [
                ("Cone (Q) SAB collapsed", shots_dir / "proof_17_cone_axial_q_collapsed.png"),
                ("Cone (Q) drawer expanded", shots_dir / "proof_18_cone_axial_q_expanded.png"),
                ("S2 Step 7 trace MH (explained)", shots_dir / "proof_20_s2_step7_explained.png"),
                ("S2 Step 9 closed JKMH", shots_dir / "proof_21_s2_step9_closed_jkmh.png"),
            ]),
            ("Row 2: Compact Inline Switcher (Desktop Default/Hover/Plan2 + Mobile 390x844)", [
                ("Desktop default (Cach 1/3)", shots_dir / "proof_22_switcher_desktop_default.png"),
                ("Desktop hover (0 layout shift)", shots_dir / "proof_23_switcher_desktop_hover.png"),
                ("Desktop switched (Cach 2/3)", shots_dir / "proof_24_switcher_desktop_plan2.png"),
                ("Mobile 390x844 arrows visible", shots_dir / "proof_25_switcher_mobile.png"),
            ]),
            ("Row 3: Live Teacher Step Editor (chop-thiet-dien-ba-diem via Zero-Port WT-01 Worker)", [
                ("Teacher pencil ready", shots_dir / "proof_26_teacher_editor_ready.png"),
                ("Valid SM/SA=1/4 committed", shots_dir / "proof_27_teacher_editor_valid.png"),
                ("Invalid SM/SZ rejected intact", shots_dir / "proof_28_teacher_editor_invalid.png"),
            ]),
        ],
        cs5,
        thumb_w=320,
        thumb_h=200,
    )

    cs_specs = [
        ("overview_21_generated", "overview_21_generated_cases.png", cs1),
        ("overview_22_samples", "overview_22_official_samples.png", cs2),
        ("proof_upright_pyramids", "proof_upright_pyramids_and_camera.png", cs3),
        ("proof_sphere_hiding", "proof_sphere_and_reversible_hiding.png", cs4),
        ("proof_sections_switcher_editor", "proof_sections_cone_switcher_and_editor.png", cs5),
    ]
    cs_entries = [
        {
            "kind": k,
            "file": f"contact_sheets/{name}",
            "sha256": _sha256_file(p),
            "bytes": p.stat().st_size,
        }
        for k, name, p in cs_specs
    ]

    manifest = {
        "schema_version": "ucp-screenshot-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "served_dist_dir": "<WT01_FRONTEND_DIST>",
        "zero_ports_opened": True,
        "envelopes_rendered": chr_rep["cases_count"],
        "generated_cases_rendered": len(gen_envelopes),
        "official_samples_rendered": len(sample_envelopes),
        "curated_proof_screenshots_count": len(chr_rep["curated_proof_screenshots"]),
        "total_contact_sheets": len(cs_entries),
        "webgl_ready_count": chr_rep["webgl_ready_count"],
        "canvas_non_blank_count": chr_rep["canvas_non_blank_count"],
        "student_pencil_hidden_all": chr_rep["student_pencil_hidden_all"],
        "yellow_goal_summary_absent_all": chr_rep["yellow_goal_summary_absent_all"],
        "zero_console_errors": chr_rep["zero_console_errors"],
        "zero_page_errors": chr_rep["zero_page_errors"],
        "proof_checks": chr_rep["proof_checks"],
        "contact_sheets": cs_entries,
        "curated_proof_screenshots": chr_rep["curated_proof_screenshots"],
    }
    U.write_json_clean(UCP_DIR / "SCREENSHOT_MANIFEST.json", manifest)

    raw_acc = {
        "schema_version": "ucp-acceptance-raw/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "generated_cases": gen_rows,
        "official_samples": sample_audit_rows,
        "chromium_summary": {
            "cases_count": chr_rep["cases_count"],
            "generated_count": chr_rep["generated_count"],
            "samples_count": chr_rep["samples_count"],
            "webgl_ready_count": chr_rep["webgl_ready_count"],
            "canvas_non_blank_count": chr_rep["canvas_non_blank_count"],
            "student_pencil_hidden_all": chr_rep["student_pencil_hidden_all"],
            "yellow_goal_summary_absent_all": chr_rep["yellow_goal_summary_absent_all"],
            "zero_console_errors": chr_rep["zero_console_errors"],
            "zero_page_errors": chr_rep["zero_page_errors"],
            "all_cases_passed": chr_rep["all_cases_passed"],
            "all_proofs_passed": chr_rep["all_proofs_passed"],
            "proof_checks": chr_rep["proof_checks"],
            "per_case_chromium": chr_rep["cases"],
        },
    }
    U.write_json_clean(work_dir / "ucp_acceptance_raw.json", raw_acc)
    print(
        f"UCP_VISUAL_ACCEPTANCE_DONE gen=21/21(20/20)+1_boundary samples=22/22 webgl={chr_rep['webgl_ready_count']}/{chr_rep['cases_count']} curated={len(chr_rep['curated_proof_screenshots'])} cs={len(cs_entries)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
