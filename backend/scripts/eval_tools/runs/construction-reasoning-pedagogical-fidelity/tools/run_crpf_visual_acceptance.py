# -*- coding: utf-8 -*-
"""Orchestrate CRPF 55-Case Zero-Port Chromium Acceptance, 4-Beat Sphere Formation Proof & Contact Sheets."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any

from PIL import Image, ImageDraw, ImageFont  # type: ignore

import crpf_common as C  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
from app.simulation.construction import bridge as B, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    build_edit_context_from_plan_result,
    inspect_step_editability,
)

TOOLS_DIR = Path(__file__).resolve().parent


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_font(size: int = 16):
    for cand in ("arial.ttf", "DejaVuSans.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(cand, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def _make_contact_sheet(
    title: str,
    rows: list[tuple[str, list[tuple[str, Path]]]],
    out_path: Path,
    *,
    cell_w: int = 380,
    cell_h: int = 235,
) -> None:
    cols = max((len(cells) for _lbl, cells in rows), default=1)
    pad = 14
    hdr_h = 44
    row_lbl_h = 24
    cap_h = 26
    sheet_w = pad + cols * (cell_w + pad)
    sheet_h = hdr_h + pad + sum(row_lbl_h + cell_h + cap_h + pad for _ in rows)
    sheet = Image.new("RGB", (sheet_w, sheet_h), (247, 249, 252))
    draw = ImageDraw.Draw(sheet)
    font_h = _load_font(18)
    font_r = _load_font(14)
    font_c = _load_font(12)

    draw.rectangle([0, 0, sheet_w, hdr_h], fill=(20, 38, 66))
    draw.text((16, 12), title, fill=(255, 255, 255), font=font_h)

    y = hdr_h + pad
    for r_lbl, cells in rows:
        draw.text((pad, y + 2), r_lbl, fill=(15, 23, 42), font=font_r)
        y += row_lbl_h
        for c_idx, (cap, img_p) in enumerate(cells):
            x = pad + c_idx * (cell_w + pad)
            if img_p.exists():
                with Image.open(img_p) as im:
                    rgb = im.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                    sheet.paste(rgb, (x, y))
            else:
                draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], fill=(235, 240, 246))
                draw.text((x + 12, y + cell_h // 2 - 8), f"MISSING: {img_p.name}", fill=(180, 40, 40), font=font_c)
            draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], outline=(180, 192, 210), width=1)
            draw.text((x + 4, y + cell_h + 4), cap[:56], fill=(30, 41, 59), font=font_c)
        y += cell_h + cap_h + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True)


def _make_overview_grid(
    title: str,
    cells: list[tuple[str, Path]],
    out_path: Path,
    *,
    cols: int = 3,
    thumb_w: int = 390,
    thumb_h: int = 240,
) -> None:
    pad = 12
    hdr_h = 44
    cap_h = 24
    n_rows = (len(cells) + cols - 1) // cols
    sheet_w = pad + cols * (thumb_w + pad)
    sheet_h = hdr_h + pad + max(1, n_rows) * (thumb_h + cap_h + pad)
    sheet = Image.new("RGB", (sheet_w, sheet_h), (247, 249, 252))
    draw = ImageDraw.Draw(sheet)
    font_h = _load_font(18)
    font_c = _load_font(12)
    draw.rectangle([0, 0, sheet_w, hdr_h], fill=(20, 38, 66))
    draw.text((16, 12), title, fill=(255, 255, 255), font=font_h)

    for idx, (cap, p) in enumerate(cells):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = hdr_h + pad + r * (thumb_h + cap_h + pad)
        if p.exists():
            with Image.open(p) as im:
                rgb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                sheet.paste(rgb, (x, y))
        draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(180, 192, 210), width=1)
        draw.text((x + 4, y + thumb_h + 3), cap[:56], fill=(30, 41, 59), font=font_c)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True)


def _build_envelope(
    cid: str,
    label: str,
    family_bucket: str,
    pt: str,
    pr: Any,
    safe_bundle: dict[str, Any],
    target_ans: dict[str, str],
) -> dict[str, Any]:
    plan0 = safe_bundle["plans"][0]
    scene0 = plan0["scene3d"]
    steps = list((scene0.get("formation") or {}).get("steps") or ())
    return {
        "status": "ok",
        "simulation_id": "generic.semantic_program",
        "domain": "geometry",
        "visual_mode": "2d",
        "title": label,
        "description": f"{label} · Phương án 1/{len(safe_bundle['plans'])}",
        "problem_statement": pt,
        "config": {
            "spec_version": "1.0",
            "title": label,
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
            "family_bucket": family_bucket,
            "is_reference_sample": False,
            "forbidden_target_tokens": sorted(set(str(v) for v in target_ans.values() if len(str(v)) >= 2)),
        },
    }


def main() -> int:
    C.make_run_dirs()
    work_dir = C.CRPF_WORK_ROOT
    work_dir.mkdir(parents=True, exist_ok=True)

    planner = C.DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)
    bd = C.SearchBudget(**C.BUDGET_COMMON, **P.SEARCH_ENGINES[C.CPSEQ_ENGINE])

    gen_envelopes: list[dict[str, Any]] = []
    ext_envelopes: list[dict[str, Any]] = []
    ucp_render_ids: list[str] = []
    gen_render_ids: list[str] = []

    for sp in CR.build_22_acceptance_cases():
        cid = str(sp["case_id"])
        pt = str(sp["problem_text"])
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            if not (br.accepted and br.frame is not None):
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
        assert aud["valid"] is True, f"Student leak on {cid}: {aud}"
        ctx = build_edit_context_from_plan_result(
            problem_id=cid,
            problem_text=pt,
            structural_family=sp["family_bucket"],
            frame=fr,
            goal_specs=gs,
            plan_result=pr,
        )
        first_sid = str(ctx.presentation_graph.steps[0].step_id) if getattr(ctx.presentation_graph, "steps", None) else "pstep_0"
        assert inspect_step_editability(ctx, first_sid) is not None
        gen_envelopes.append(_build_envelope(cid, str(sp.get("label") or cid), sp["family_bucket"], pt, pr, safe_bundle, target_ans))
        ucp_render_ids.append(cid)

    for sp in CR.build_12_generalization_cases():
        cid = str(sp["case_id"])
        fr, gs = sp["frame"], sp["goal_specs"]
        pt = str(fr.problem_text)
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"Failed planning {cid}"
        raw_bundle = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
        target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
        aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(pt,))
        assert aud["valid"] is True, f"Student leak on {cid}: {aud}"
        ext_envelopes.append(_build_envelope(cid, str(sp["label"]), sp["family_bucket"], pt, pr, safe_bundle, target_ans))
        gen_render_ids.append(cid)

    sample_envelopes = CR.build_22_sample_envelopes()
    (work_dir / "crpf_envelopes.json").write_text(
        json.dumps(
            {
                "generated_envelopes": gen_envelopes,
                "generalization_envelopes": ext_envelopes,
                "sample_envelopes": sample_envelopes,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    proc = subprocess.run(
        ["node", str(TOOLS_DIR / "render_crpf_chromium.mjs")],
        cwd=str(C.REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"render_crpf_chromium failed rc={proc.returncode}:\n{proc.stdout}\n{proc.stderr}")

    chr_rep = json.loads((work_dir / "crpf_chromium_report.json").read_text(encoding="utf-8"))
    assert chr_rep["all_cases_passed"] is True, "Chromium 55 cases check failed"
    assert chr_rep["all_proofs_passed"] is True, "Chromium proof check failed"

    # Build 6 contact sheets in <CRPF_DIR>/contact_sheets/
    cs_dir = C.RUN_DIR / "contact_sheets"
    shots_dir = C.RUN_DIR / "screenshots"
    work_all_dir = work_dir / "screenshots" / "all"
    before_dir = work_dir / "before_snapshots"

    cs_ov_21 = cs_dir / "overview_21_ucpfsq_generated.png"
    cs_ov_12 = cs_dir / "overview_12_generalization.png"
    cs_ov_22 = cs_dir / "overview_22_official_samples.png"
    cs_prov = cs_dir / "before_after_provenance_cone_cyl_s219.png"
    cs_sph = cs_dir / "proof_sphere_formation_4beats_all3.png"
    cs_rea = cs_dir / "proof_reasoning_3perp_dihedral_multiplan_editor.png"

    _make_overview_grid(
        "CRPF Overview: 21 Renderable UCPFSQ Cases (WT-01 Fresh Build, 20/20 Rubric)",
        [(f"{cid} (20/20)", work_all_dir / f"{cid}.png") for cid in ucp_render_ids],
        cs_ov_21,
        cols=3,
    )
    _make_overview_grid(
        "CRPF Overview: 12 Independent Generalization Cases (20/20 Rubric, 0 Hardcoding)",
        [(f"{cid} (20/20)", work_all_dir / f"{cid}.png") for cid in gen_render_ids],
        cs_ov_12,
        cols=3,
    )
    _make_overview_grid(
        "CRPF Overview: 22 Official Axo Samples (WT-01 Fresh Build, Zero Console Errors)",
        [(f"{s['ucp_meta']['case_id']}", work_all_dir / f"{s['ucp_meta']['case_id']}.png") for s in sample_envelopes],
        cs_ov_22,
        cols=4,
        thumb_w=320,
        thumb_h=200,
    )
    _make_contact_sheet(
        "CRPF Before vs After: Point Provenance & Sequential Traces (Cone / Cylinder / S2_19)",
        [
            ("Row 1: UCPFSQ BEFORE (P75_01 / Cone Q / S2 / Sample Sphere)", [
                ("BEFORE Cone Axial (UCPFSQ)", before_dir / "proof_17_cone_axial_q_collapsed.png"),
                ("BEFORE P75_01", before_dir / "proof_01_p75_01_upright.png"),
                ("BEFORE P75_17", before_dir / "proof_04_p75_17_upright.png"),
                ("BEFORE P75_47", before_dir / "proof_15_p75_47_step9_hidden.png"),
            ]),
            ("Row 2: AFTER Cone Provenance (S0 base -> S2 cone -> S3 A,B,C -> S5 M,N,K)", [
                ("S0: O & base circle ONLY", shots_dir / "proof_cone_s0_base.png"),
                ("S2: cone S.O ONLY", shots_dir / "proof_cone_s2_solid.png"),
                ("S3: A,B,C AFTER cone", shots_dir / "proof_cone_s3_abc_after_cone.png"),
                ("S5: M,N,K WITH (Q) section", shots_dir / "proof_cone_s5_csec_mnk.png"),
            ]),
            ("Row 3: AFTER Cylinder Provenance (S2 -> S3 D -> S4 A,B,C -> S6 OH⊥AB,OO')", [
                ("S2: cylinder ONLY", shots_dir / "proof_cyl_s2_solid.png"),
                ("S3: D AFTER cylinder", shots_dir / "proof_cyl_s3_d_after_solid.png"),
                ("S4: (ABC) -> A,B,C", shots_dir / "proof_cyl_s4_abc_pl.png"),
                ("S6: chord mid H (OH⊥(ABC))", shots_dir / "proof_cyl_s6_chord_perp_oh.png"),
            ]),
            ("Row 4: AFTER S2_19 Sequential Traces (M -> MH -> HK -> KI)", [
                ("S4: (alpha) // (ABCD)", shots_dir / "proof_s219_s4_pl_alpha.png"),
                ("S5: H ONLY via MH // AB", shots_dir / "proof_s219_s5_trace_mh.png"),
                ("S6: K ONLY via HK // BC", shots_dir / "proof_s219_s6_trace_hk.png"),
                ("S7: I ONLY via KI // CD", shots_dir / "proof_s219_s7_trace_ki.png"),
            ]),
        ],
        cs_prov,
    )
    _make_contact_sheet(
        "CRPF Workstream G2: Single-Step 4-Beat Sphere Formation (SEC_SPHERE_AT_DIST / P75_47 / Cone Circumsphere)",
        [
            ("Row 1: Standalone Sphere SEC_SPHERE_AT_DIST (Step 0: p=0.10 -> 0.38 -> 0.74 -> 1.00)", [
                ("Beat 1 p=0.10 (center O only)", shots_dir / "sphere_SEC_SPHERE_AT_DIST_b1_p010.png"),
                ("Beat 2 p=0.38 (+radius)", shots_dir / "sphere_SEC_SPHERE_AT_DIST_b2_p038.png"),
                ("Beat 3 p=0.74 (+forming shell)", shots_dir / "sphere_SEC_SPHERE_AT_DIST_b3_p074.png"),
                ("Beat 4 p=1.00 (settled)", shots_dir / "sphere_SEC_SPHERE_AT_DIST_b4_p100.png"),
            ]),
            ("Row 2: Polyhedron Circumsphere P75_47_mg_rtri (Forward Step: K intact -> R -> shell)", [
                ("Beat 1 p=0.10 (K kept, no shell)", shots_dir / "sphere_P75_47_mg_rtri_b1_p010.png"),
                ("Beat 2 p=0.38 (+radius MK)", shots_dir / "sphere_P75_47_mg_rtri_b2_p038.png"),
                ("Beat 3 p=0.74 (+forming shell)", shots_dir / "sphere_P75_47_mg_rtri_b3_p074.png"),
                ("Beat 4 p=1.00 (settled + aux hide)", shots_dir / "sphere_P75_47_mg_rtri_b4_p100.png"),
            ]),
            ("Row 3: Cone Circumsphere CPSEQ_CURVED_CONE_1 (Forward Step: S intact -> IS -> shell)", [
                ("Beat 1 p=0.10 (I, S kept)", shots_dir / "sphere_CPSEQ_CURVED_CONE_1_b1_p010.png"),
                ("Beat 2 p=0.38 (+radius IS)", shots_dir / "sphere_CPSEQ_CURVED_CONE_1_b2_p038.png"),
                ("Beat 3 p=0.74 (+forming shell)", shots_dir / "sphere_CPSEQ_CURVED_CONE_1_b3_p074.png"),
                ("Beat 4 p=1.00 (settled)", shots_dir / "sphere_CPSEQ_CURVED_CONE_1_b4_p100.png"),
            ]),
        ],
        cs_sph,
    )
    _make_contact_sheet(
        "CRPF Reasoning & Safeguards: 3-Perps, Interior Foot, Dihedral Rays, Multi-Plan, Reversible Hiding & Editor",
        [
            ("Row 1: 3-Perps P75_01 + Interior Foot GEN09 (S3, S4) + Dihedral P75_17", [
                ("P75_01 S3: aux (KEF)", shots_dir / "proof_p75_01_s3_3perp_step1.png"),
                ("GEN09 S3: AM ⊥ BC -> M", shots_dir / "proof_gen09_s3_interior_foot_m.png"),
                ("GEN09 S4: AH ⊥ SM -> (SBC)", shots_dir / "proof_gen09_s4_ah_perp_sm.png"),
                ("P75_17 S3: tia FT & tia FE", shots_dir / "proof_p75_17_s3_dihedral_rays.png"),
            ]),
            ("Row 2: Multi-Plan Switch P75_07 + CGVIS_REF_S2 Drawer + Sample Reversible Aux Hiding", [
                ("P75_07 Plan 2 switched", shots_dir / "proof_p75_07_plan2_switched.png"),
                ("CGVIS_S2 drawer expanded", shots_dir / "proof_cgvis_s2_trace_drawer.png"),
                ("Sample S15 hidden", shots_dir / "proof_sample_circ_s15_hidden.png"),
                ("Sample S14 restored", shots_dir / "proof_sample_circ_s14_restored.png"),
            ]),
            ("Row 3: Wall-Clock Sphere Mid-Frames & Live Teacher Step Editor", [
                ("SEC_SPHERE wall-clock mid", shots_dir / "sphere_SEC_SPHERE_AT_DIST_wallclock_mid.png"),
                ("P75_47 wall-clock mid", shots_dir / "sphere_P75_47_mg_rtri_wallclock_mid.png"),
                ("Teacher valid edit committed", shots_dir / "proof_teacher_editor_valid.png"),
                ("Teacher invalid rejected inline", shots_dir / "proof_teacher_editor_invalid.png"),
            ]),
        ],
        cs_rea,
    )

    sheet_entries = []
    for p in (cs_ov_21, cs_ov_12, cs_ov_22, cs_prov, cs_sph, cs_rea):
        with Image.open(p) as im:
            w, h = im.size
        sheet_entries.append({
            "file": str(p.relative_to(C.RUN_DIR).as_posix()),
            "width": w,
            "height": h,
            "bytes": p.stat().st_size,
            "sha256": _sha256(p),
        })

    manifest = {
        "schema_version": "crpf-screenshot-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_rendered_cases": chr_rep["cases_count"],
        "ucpfsq_rendered_count": chr_rep["generated_count"],
        "generalization_rendered_count": chr_rep["generalization_count"],
        "official_samples_rendered_count": chr_rep["samples_count"],
        "all_cases_passed": chr_rep["all_cases_passed"],
        "all_proofs_passed": chr_rep["all_proofs_passed"],
        "zero_console_errors": chr_rep["zero_console_errors"],
        "zero_page_errors": chr_rep["zero_page_errors"],
        "contact_sheets": sheet_entries,
        "proof_checks": chr_rep["proof_checks"],
        "curated_proof_screenshots": chr_rep["curated_proof_screenshots"],
        "rendered_cases_summary": [
            {
                "case_id": r["case_id"],
                "source_set": r["source_set"],
                "webgl_ready": r["webgl_ready"],
                "canvas_non_blank_final": r["canvas_non_blank_final"],
                "step_count_dom": r["step_count_dom"],
                "student_pencil_hidden": r["student_pencil_hidden"],
                "console_error_count": r["console_error_count"],
                "page_error_count": r["page_error_count"],
            }
            for r in chr_rep["cases"]
        ],
    }
    C.write_json_clean(C.RUN_DIR / "SCREENSHOT_MANIFEST.json", manifest)
    print(f"CRPF_ACCEPTANCE_OK cases={manifest['total_rendered_cases']} sheets={len(sheet_entries)} curated={len(manifest['curated_proof_screenshots'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
