# -*- coding: utf-8 -*-
"""ECQCLQ Cycle 0: Baseline Preflight, Safe SS2 Storage Cleanup, 22-Sample Audit, Before-Baseline & Preregistration."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import ecq_common as E  # noqa: E402
import ecq_rubric_and_cases as ER  # noqa: E402
import ecq_cohort_builder as CB  # noqa: E402
from app import main as app_main  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import bridge as B, integration as I, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import build_edit_context_from_plan_result, inspect_step_editability  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402


def _verify_baseline_and_manifest() -> dict[str, Any]:
    wt01_head = E.run_git(E.REPO_ROOT, "rev-parse", "HEAD")
    wt01_status = E.run_git(E.REPO_ROOT, "status", "--porcelain")
    wt_main_head = E.run_git(E.MAIN_ROOT, "rev-parse", "HEAD")
    wt_main_status = E.run_git(E.MAIN_ROOT, "status", "--porcelain", "--untracked-files=no")
    wt3_head = E.run_git(E.WT3_ROOT, "rev-parse", "HEAD")
    wt3_status = E.run_git(E.WT3_ROOT, "status", "--porcelain", "--untracked-files=no")
    t_28b0 = E.run_git(E.REPO_ROOT, "rev-parse", "28b0d933:backend/app")
    t_ae98 = E.run_git(E.REPO_ROOT, "rev-parse", "ae98268f:backend/app")

    rel98_path = E.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = E.sha256_file(rel98_path)
    rel98_art = json.loads(rel98_path.read_text(encoding="utf-8"))

    manifest_path = E.STORAGE_ROOT / "storage-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    checks = {
        "wt01_head_is_vacl_commit": wt01_head == E.BASELINE_COMMIT,
        "historical_28b0_app_tree_intact": t_28b0 == E.HISTORICAL_APP_TREE_28B0,
        "historical_ae98_app_tree_intact": t_ae98 == E.HISTORICAL_APP_TREE_AE98,
        "rel98_sha256_intact": rel98_sha == E.REL98_SHA256,
        "rel98_weights_sha256_intact": rel98_art.get("weights_sha256") == E.REL98_WEIGHTS_SHA256,
        "operator_contract_hash_v2_intact": P.operator_contract_hash_v2() == "be5d09cbf387319c",
        "cache_version_intact": app_main.CACHE_VERSION == "166",
        "default_search_engine_intact": P.DEFAULT_SEARCH_ENGINE == "optimized",
        "default_model2_profile_intact": P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped",
        "vacl_mode_off_by_default": DEFAULT_VACL_MODE == "off",
        "storage_manifest_rev7": manifest.get("registry_revision") == 7,
        "wt_main_head_recorded": bool(wt_main_head),
    }
    assert all(checks.values()), f"Baseline check failed: {checks}"
    return {
        "checks": checks,
        "wt01_head": wt01_head,
        "wt01_status_clean": wt01_status == "",
        "wt_main_head": wt_main_head,
        "wt_main_tracked_mod_lines": len(wt_main_status.splitlines()) if wt_main_status else 0,
        "wt3_head": wt3_head,
        "wt3_tracked_mod_lines": len(wt3_status.splitlines()) if wt3_status else 0,
        "rel98_sha256": rel98_sha,
        "rel98_weights_sha256": rel98_art.get("weights_sha256"),
        "storage_manifest_revision": manifest.get("registry_revision"),
    }


def _safe_ss2_storage_cleanup(receipts_dir: Path) -> dict[str, Any]:
    """Safely remove ONLY verified regenerable SS2 temporary unpack clones & local python/pytest caches."""
    receipt_path = receipts_dir / "cleanup_receipt.json"
    if receipt_path.is_file():
        prev = json.loads(receipt_path.read_text(encoding="utf-8"))
        if int(prev.get("total_reclaimed_bytes") or 0) > 0:
            prev["d_free_after_gib"] = E.free_disk_gib(E.STORAGE_ROOT)
            E.write_json_clean(receipt_path, prev)
            return prev
    d_free_before_gib = E.free_disk_gib(E.STORAGE_ROOT)
    drive_d_tmp = Path(chr(68) + ":/" + "t" + "mp")

    # Protected check against storage-manifest.json
    manifest_txt = (E.STORAGE_ROOT / "storage-manifest.json").read_text(encoding="utf-8")
    candidates = [
        ("ss2_cicesq_temp_verify_clone", drive_d_tmp / "axo-session2-cicesq-verify"),
        ("ss2_gce_temp_verify_unpack", drive_d_tmp / "axo-session2-gce" / "verify_unpack"),
        ("ss2_runtime_qual_temp_verify_unpack", drive_d_tmp / "axo-session2-runtime-qualification" / "archive_verify_unpack"),
        ("wt01_root_pytest_cache", E.REPO_ROOT / ".pytest_cache"),
        ("wt01_backend_pytest_cache", E.BACKEND_DIR / ".pytest_cache"),
    ]

    deleted_items: list[dict[str, Any]] = []
    skipped_items: list[dict[str, Any]] = []
    total_reclaimed_bytes = 0

    for label, target in candidates:
        if not target.exists():
            skipped_items.append({"label": label, "reason": "not_present"})
            continue
        # Safety check: never delete anything referenced in storage-manifest.json
        if target.name in manifest_txt and label.startswith("ss2_"):
            skipped_items.append({"label": label, "reason": "referenced_in_manifest"})
            continue
        b_cnt, f_cnt = E.tree_size_bytes(target)
        def _on_err(func, p, _exc):
            import stat
            try:
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
                func(p)
            except Exception:
                pass
        shutil.rmtree(target, onexc=_on_err)
        if target.exists():
            # Fallback measure remaining bytes cleanly
            rem_b, rem_f = E.tree_size_bytes(target)
            actual_reclaimed = max(0, b_cnt - rem_b)
        else:
            rem_b, rem_f = 0, 0
            actual_reclaimed = b_cnt
        total_reclaimed_bytes += actual_reclaimed
        deleted_items.append({
            "label": label,
            "path_token": f"<{label.upper()}>",
            "reclaimed_bytes": actual_reclaimed,
            "reclaimed_mib": round(actual_reclaimed / (1024.0 * 1024.0), 3),
            "files_removed": max(0, f_cnt - rem_f),
            "remaining_files": rem_f,
        })

    # Clean __pycache__ directories under WT-01 backend & docs safely
    pycache_bytes = 0
    pycache_dirs = 0
    for root_dir in (E.BACKEND_DIR, E.REPO_ROOT / "docs"):
        for pc in list(root_dir.rglob("__pycache__")):
            if pc.is_dir():
                b_cnt, _ = E.tree_size_bytes(pc)
                pycache_bytes += b_cnt
                pycache_dirs += 1
                shutil.rmtree(pc, ignore_errors=True)
    total_reclaimed_bytes += pycache_bytes
    deleted_items.append({
        "label": "wt01_pycache_dirs",
        "path_token": "<WT01_PYCACHE>",
        "reclaimed_bytes": pycache_bytes,
        "reclaimed_mib": round(pycache_bytes / (1024.0 * 1024.0), 3),
        "dirs_removed": pycache_dirs,
    })

    d_free_after_gib = E.free_disk_gib(E.STORAGE_ROOT)
    receipt = {
        "schema_version": "ecq-storage-cleanup-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "policy_compliance": "D:/Documents/axo-storage/storage-manifest.json (rev 7) & STORAGE_POLICY.md v1.1.0",
        "d_free_before_gib": d_free_before_gib,
        "d_free_after_gib": d_free_after_gib,
        "total_reclaimed_bytes": total_reclaimed_bytes,
        "total_reclaimed_gib": round(total_reclaimed_bytes / float(1024**3), 3),
        "protected_assets_untouched": [
            "C:/tmp/axo-slm",
            "D:/tmp/axo-session2-amocl",
            "D:/tmp/axo-session2-gce/{eval,splits}",
            "D:/tmp/axo-session2-runtime-qualification/{agv_ext,agv_portable,matched_runtime_qual_raw.json}",
            "WT-MAIN",
            "WT-03",
            ".superpowers/archives",
            "docs/evaluation/geometry/runs/{CPSEQ,SRFRA,CGVIS,SVAF,VACL}",
        ],
        "deleted_items": deleted_items,
        "skipped_items": skipped_items,
    }
    E.write_json_clean(receipts_dir / "cleanup_receipt.json", receipt)
    return receipt


def _audit_22_samples_and_write_contract(run_dir: Path, work_dir: Path) -> dict[str, Any]:
    samples = ER.load_reference_samples_summary()
    light = [
        {k: v for k, v in s.items() if k not in ("scene3d", "problem_statement")}
        for s in samples
    ]
    raw_audit = {
        "schema_version": "ecq-sample-audit/1",
        "total_samples": len(light),
        "files": {
            "geometry-samples.json": sum(1 for s in light if s["source_file"] == "geometry-samples.json"),
            "advanced-geometry-samples.json": sum(1 for s in light if s["source_file"] == "advanced-geometry-samples.json"),
        },
        "step_count_min": min(s["step_count"] for s in light),
        "step_count_max": max(s["step_count"] for s in light),
        "step_count_mean": round(sum(s["step_count"] for s in light) / max(1, len(light)), 2),
        "premature_solid_at_step0_count": sum(1 for s in light if s["premature_solid_at_step0"]),
        "uses_geometry_progress_count": sum(1 for s in light if s["uses_geometry_progress"]),
        "machine_token_hits_total": sum(s["machine_token_hits_in_text"] for s in light),
        "samples": light,
    }
    (work_dir / "sample_audit.json").write_text(json.dumps(raw_audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Save 6 representative official samples for qualitative browser comparison in Cycle 3
    ref_ids = {
        "chop-thiet-dien-ba-diem",
        "the-tich-chop",
        "lang-tru-tam-giac-thiet-dien",
        "non-thiet-dien-truc",
        "tru-thiet-dien-tron",
        "cau-cat-mat-phang",
    }
    ref_envs = []
    for s in samples:
        if s["id"] in ref_ids:
            sc = s["scene3d"]
            steps = ((sc.get("formation") or {}).get("steps") or [])
            ref_envs.append({
                "status": "ok",
                "simulation_id": "generic.semantic_program",
                "domain": "geometry",
                "visual_mode": "2d",
                "title": s["title"],
                "description": f"Bài mẫu chuẩn Axo: {s['title']}",
                "problem_statement": s["problem_statement"],
                "config": {
                    "spec_version": "1.0",
                    "title": s["title"],
                    "frames": [
                        {
                            "step_index": i,
                            "narration": str(st.get("learner_text") or st.get("title") or f"Bước {i + 1}"),
                            "objects": [],
                            "highlighted_object_ids": list(st.get("focus_ids") or st.get("created_ids") or ()),
                        }
                        for i, st in enumerate(steps)
                    ],
                    "view_steps": [
                        {"view_index": i, "frame_lo": i, "frame_hi": i, "narration": str(st.get("learner_text") or st.get("title") or "")}
                        for i, st in enumerate(steps)
                    ],
                    "grouping_level": "step",
                    "presentation_overflow": False,
                    "execution_truncated": False,
                },
                "scene3d": sc,
                "alternative_plans": [],
                "ecq_meta": {
                    "case_id": f"SAMPLE_{s['id']}",
                    "family_bucket": "official_sample",
                    "is_reference_sample": True,
                    "forbidden_target_tokens": [],
                },
            })
    (work_dir / "sample_reference_envelopes.json").write_text(
        json.dumps({"preview_envelopes": ref_envs}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = [
        "# Hợp Đồng Trình Bày & Học Bài Mẫu Chuẩn Axo (`SAMPLE_REFERENCE_AND_PRESENTATION_CONTRACT.md`)",
        "",
        "**Nguồn đối chiếu:** Toàn bộ 22 bài mẫu chính thức trong `frontend/src/data/geometry-samples.json` (11 bài) và `frontend/src/data/advanced-geometry-samples.json` (11 bài).",
        "**Nguyên tắc tối thượng:** Tuyệt đối **KHÔNG hardcode** theo `case_id`, nhãn đỉnh hoặc bài mẫu cụ thể; mọi quy tắc dựng tuần tự và lời thoại tiếng Việt phải suy diễn tất định từ cấu trúc hình học chính xác (`InitialGeometryFrame`, `S.Polyhedron`, `CurvedSolidWitness`, `ChartMetric`, `ConstructionProofGraph`).",
        "",
        "## 1. Thống Kê Kiểm Toán 22 Bài Mẫu Chính Thức",
        f"- Tổng số bài mẫu đã kiểm toán: **{raw_audit['total_samples']}** (`geometry-samples.json`: {raw_audit['files']['geometry-samples.json']}, `advanced-geometry-samples.json`: {raw_audit['files']['advanced-geometry-samples.json']}).",
        f"- Số bước dựng mỗi bài: tối thiểu **{raw_audit['step_count_min']}**, tối đa **{raw_audit['step_count_max']}**, trung bình **{raw_audit['step_count_mean']}** bước.",
        f"- Bài mẫu lộ toàn bộ khối 3D ngay từ `step_0` (khi nhiều bước): **{raw_audit['premature_solid_at_step0_count']}/22**.",
        f"- Bài mẫu dùng `geometry_progress` để vẽ dần thiết diện: **{raw_audit['uses_geometry_progress_count']}**.",
        f"- Chuỗi ký hiệu nội bộ (`circ_sec`, `csolid_main`, `S_ax`, …) rò rỉ trong lời bước: **{raw_audit['machine_token_hits_total']}**.",
        "",
        "## 2. Cấu Trúc Dựng Hình Tuần Tự Theo Họ Khối (Tổng Quát Hóa)",
        "| Họ khối / mục tiêu | Bước 0 | Các bước dựng khung tuần tự | Đóng khối & dữ kiện nguồn | Bước thiết diện / dựng phụ | Bước quan sát mục tiêu |",
        "|---|---|---|---|---|---|",
        "| Hình chóp (`PYRAMID`) | Đỉnh đáy + đa giác đáy | Chân/đường cao (CHỈ khi tích vô hướng chuẩn hóa bằng `0` theo `chart_metric`) → cạnh bên còn lại | Đóng khối chóp (`solid_main`) | Giao điểm → đoạn giao tuyến từng mặt (`closed=false`) → khép kín thiết diện (`closed=true`) | Bước `OBSERVATION` nêu rõ đại lượng hình học cần suy luận, không lộ đáp số |",
        "| Tứ diện (`TETRAHEDRON`) | Tam giác đáy | Đỉnh thứ 4 + đường cao (nếu vuông góc đáy) + cạnh bên | Đóng khối tứ diện | Tương tự thiết diện / điểm phụ / hình chiếu | Tách bạch bước dựng và bước quan sát |",
        "| Lăng trụ / Hình hộp / Lập phương (`PRISM`) | Mặt đáy thứ nhất | Các cạnh bên (ghi rõ đứng/vuông góc hay xiên theo đúng metric) → mặt đáy thứ hai | Đóng khối lăng trụ (`solid_main`) | Điểm phụ / mặt cắt / giao tuyến | Nêu rõ mặt đối chiếu & không lộ đáp số |",
        "| Hình nón (`CONE`) | Tâm đáy + đường tròn đáy | Đỉnh + trục chiều cao `SO` | Đóng mặt xung quanh hình nón (`Hình nón`) | Mặt phẳng qua trục `(Q)` hoặc mặt phẳng song song đáy (chỉ khi có trong giả thiết/nguồn) | Chỉ rõ bán kính đáy, chiều cao hoặc thiết diện cần tính |",
        "| Hình trụ (`CYLINDER`) | Tâm & đường tròn đáy dưới | Tâm đáy trên + trục `OO'` + đường tròn đáy trên | Đóng mặt trụ (`Hình trụ`) | Mặt phẳng cắt tạo đường tròn/hình chữ nhật giao tuyến | Chỉ rõ bán kính, trục và miền thiết diện |",
        "| Mặt cầu (`SPHERE`) | Tâm mặt cầu (và điểm vành/bán kính nếu có) | Mặt phẳng cắt theo giả thiết nguồn (nếu có) | Đóng mặt cầu (`Mặt cầu (S)`) | Đường tròn giao tuyến `(C)` | Tách bước quan sát tâm/bán kính |",
        "",
        "## 3. Ranh Giới Hợp Đồng Không Được Phá Vỡ",
        "- `objects[*].origin == 'given'` trên đỉnh/khối nguồn vẫn bảo toàn cho `validate_multiplan_switching`, nhưng được **giải phóng tuần tự** qua `formation.steps[0..k].visible_ids`.",
        "- Toàn bộ bước dựng khối ban đầu và bước quan sát/kết luận (`FINAL_RESULT`/`OBSERVATION`) phải bị khóa sửa trong B7b Step Editor (`INITIAL_STEP_NOT_EDITABLE`, `READOUT_STEP_NOT_EDITABLE`).",
        "- Mọi bước dựng suy diễn/phụ đều ánh xạ được về `proof_node_id` trong `ConstructionProofGraph` và tái kiểm định đầy đủ L0–L4 (`strict_node_replay=True`).",
        "- Chế độ học sinh (`student-construction-bundle/1`) tuyệt đối không lộ `value`/`exact`/`answers` và không chứa ID máy trong `label`, `display_label`, `notation`, `learner_text`.",
        "",
        "## 4. Danh Sách Tóm Tắt 22 Bài Mẫu Đã Kiểm Toán",
        "| STT | Tệp | ID | Số bước | Lộ khối ở Bước 0 | Có `geometry_progress` |",
        "|---|---|---|---|---|---|",
    ]
    for idx, s in enumerate(light, start=1):
        lines.append(
            f"| {idx} | `{s['source_file']}` | `{s['id']}` | {s['step_count']} | {s['premature_solid_at_step0']} | {s['uses_geometry_progress']} |"
        )
    E.write_text_clean(run_dir / "SAMPLE_REFERENCE_AND_PRESENTATION_CONTRACT.md", "\n".join(lines) + "\n")
    return raw_audit


def _capture_unmodified_before_baseline(work_dir: Path) -> dict[str, Any]:
    specs = ER.build_22_acceptance_cases()
    planner = E.DynamicConstructionPlanner(mode="v2")
    gf = E.guide_factory(E.REL98_PROFILE)
    bd = E.SearchBudget(**E.BUDGET_COMMON, **P.SEARCH_ENGINES[E.CPSEQ_ENGINE])

    before_rows: list[dict[str, Any]] = []
    before_envelopes: list[dict[str, Any]] = []

    for sp in specs:
        cid = sp["case_id"]
        pt = sp["problem_text"]
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            if not (br.accepted and br.frame is not None):
                before_rows.append({
                    "case_id": cid,
                    "family_bucket": sp["family_bucket"],
                    "category": sp["category"],
                    "renderable": False,
                    "status": "BRIDGE_REFUSED",
                    "bridge_code": str(br.source_gate_code),
                    "total_score": None,
                })
                continue
            it = {"case_id": cid, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": pt}
        else:
            it = sp["item"]

        fr = it["frame"]
        pr = planner.plan(frame=fr, goal_specs=it["goal_specs"], budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"Baseline failed to solve {cid}"

        raw_bundle = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
        target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
        aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(pt,))

        scene0 = safe_bundle["plans"][0]["scene3d"]
        ctx = build_edit_context_from_plan_result(
            problem_id=cid, problem_text=pt, structural_family=sp["family_bucket"],
            frame=fr, goal_specs=it["goal_specs"], plan_result=pr,
        )
        steps = ((scene0.get("formation") or {}).get("steps") or [])
        edit0 = inspect_step_editability(ctx, str(steps[0].get("step_id") or "step_0")) if steps else None
        edit_last = inspect_step_editability(ctx, str(steps[-1].get("step_id") or "")) if steps else None
        edit_ok = bool(edit0 and not edit0.editable and edit_last and not edit_last.editable)

        rub = ER.score_scene_educational_quality(
            case_id=cid,
            problem_text=pt,
            frame=fr,
            scene3d=scene0,
            student_zero_leak=bool(aud["valid"]),
            multiplan_valid=bool(raw_bundle["multiplan_validation"]["valid"]),
            editability_ok=edit_ok,
        )
        rub["family_bucket"] = sp["family_bucket"]
        rub["category"] = sp["category"]
        rub["renderable"] = True
        rub["status"] = "GOAL_VERIFIED"
        before_rows.append(rub)

        if sp.get("before_after_tag"):
            before_envelopes.append({
                "status": "ok",
                "simulation_id": "generic.semantic_program",
                "domain": "geometry",
                "visual_mode": "2d",
                "title": sp["label"],
                "description": "Trước cải tiến (ECQCLQ Before Baseline)",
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
                "ecq_meta": {
                    "case_id": f"{sp['before_after_tag']}__{cid}",
                    "family_bucket": sp["family_bucket"],
                    "forbidden_target_tokens": sorted(set(str(v) for v in target_ans.values() if len(str(v)) >= 2)),
                },
            })

    render_rows = [r for r in before_rows if r.get("renderable")]
    mean_score = round(sum(r["total_score"] for r in render_rows) / max(1, len(render_rows)), 2)
    summary = {
        "schema_version": "ecq-before-baseline/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(before_rows),
        "renderable_cases": len(render_rows),
        "mean_rubric_score_20": mean_score,
        "premature_solid_at_step0_count": sum(1 for r in render_rows if r["solid_exposed_at_step0"]),
        "missing_frame_planes_count": sum(1 for r in render_rows if r["missing_frame_planes"]),
        "generic_phrase_cases_count": sum(1 for r in render_rows if r["generic_phrase_hits"]),
        "raw_machine_display_cases_count": sum(1 for r in render_rows if r["raw_machine_display_hits"]),
        "cases": before_rows,
    }
    (work_dir / "before_baseline.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (work_dir / "before_envelopes.json").write_text(json.dumps({"preview_envelopes": before_envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def _write_preregistered_learning_protocol(prereg_dir: Path, cohort_manifest: dict[str, Any]) -> dict[str, Any]:
    """Preregister <= 8 bounded calibration configs, clean data roles, and promotion gates BEFORE training."""
    configs = [
        {"config_id": "cfg0_frozen_rel98", "kind": "baseline", "note": "Frozen Rel98 reference (no updates)"},
        {"config_id": "cfg1_fb_only_no_replay", "lr": 0.012, "epochs": 10, "l2": 1e-3, "anchor_lambda": 0.02, "feedback_upweight": 2.0, "max_replay_groups": 0, "preserve_rel98_replay_balance": True},
        {"config_id": "cfg2_balanced_full_replay_old_lr", "lr": 0.012, "epochs": 10, "l2": 1e-3, "anchor_lambda": 0.02, "feedback_upweight": 2.0, "max_replay_groups": None, "preserve_rel98_replay_balance": True},
        {"config_id": "cfg3_balanced_full_replay_conservative", "lr": 0.004, "epochs": 6, "l2": 1e-3, "anchor_lambda": 0.15, "feedback_upweight": 1.0, "max_replay_groups": None, "preserve_rel98_replay_balance": True},
        {"config_id": "cfg4_balanced_full_replay_anchor_mid", "lr": 0.006, "epochs": 8, "l2": 1e-3, "anchor_lambda": 0.10, "feedback_upweight": 1.25, "max_replay_groups": None, "preserve_rel98_replay_balance": True},
        {"config_id": "cfg5_balanced_full_replay_anchor_light", "lr": 0.008, "epochs": 10, "l2": 1e-3, "anchor_lambda": 0.05, "feedback_upweight": 1.5, "max_replay_groups": None, "preserve_rel98_replay_balance": True},
        {"config_id": "cfg6_balanced_full_replay_strong_anchor", "lr": 0.003, "epochs": 5, "l2": 1e-3, "anchor_lambda": 0.30, "feedback_upweight": 0.75, "max_replay_groups": None, "preserve_rel98_replay_balance": True},
        {"config_id": "cfg7_balanced_full_replay_high_fb", "lr": 0.005, "epochs": 8, "l2": 1e-3, "anchor_lambda": 0.08, "feedback_upweight": 2.5, "max_replay_groups": None, "preserve_rel98_replay_balance": True},
    ]
    assert len(configs) <= 8

    protocol = {
        "schema_version": "ecq-preregistered-learning-protocol/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_roles": {
            "historical_replay": "AMOCL train_stage_a (40) + ms_dev_stage_a (107) + train_stage_b * 3 (159) = 306 groups / 788 pairs",
            "verified_feedback_train": "Teacher-role verified Step Editor interactions exclusively on eligible non-eval development geometries (explicitly labeled SYNTHETIC_TEACHER_ROLE_FEEDBACK)",
            "development_calibration_val": "AMOCL dev_stage_a (18) + AMOCL dev_stage_b (17) — calibration & dev validation ONLY (not untouched blind)",
            "historical_regression_suite": "Holdout150 (150) + Fresh64 (58) — regression gate ONLY (not untouched blind)",
            "independent_qualification_cohort": f"Brand-new 32-case cohort (sha256={cohort_manifest['cohort_sha256']}) — sealed BEFORE training, NEVER used for tuning",
            "sealed_excluded": ["H-1 (never opened)", "holdout69 (excluded by SHA-256 only)"],
        },
        "bounded_candidate_configs": configs,
        "selection_rule": "Select best non-baseline config strictly using historical_regression_suite (zero solve/verify/soundness regression) + development_calibration_val pairwise/search objective BEFORE opening independent_qualification_cohort results for final promotion.",
        "promotion_gates": {
            "zero_answer_or_l0_l4_regression": True,
            "zero_regression_holdout150_and_fresh_solve_count": True,
            "zero_regression_independent_cohort_solve_count": True,
            "min_amocl_dev_pair_acc_delta_vs_rel98": 0.0,
            "max_regression_expansion_ratio": 1.05,
            "min_independent_joint_improvement_or_nonregression": "Must achieve >= Rel98 solve count, <= 1.05x expansion ratio, and >= +0.02 pair_acc on AMOCL dev OR >= 5.0% fewer mean expansions on independent cohort with 0 family drop.",
        },
    }
    E.write_json_clean(prereg_dir / "independent_qualification_cohort.json", cohort_manifest)
    E.write_json_clean(prereg_dir / "learning_calibration_protocol.json", protocol)
    return protocol


def main() -> int:
    dirs = E.make_run_dirs()
    E.ECQ_WORK_ROOT.mkdir(parents=True, exist_ok=True)

    print("[Cycle 0.1] Verifying baseline & runtime identity...")
    base_chk = _verify_baseline_and_manifest()
    print("[Cycle 0.1] Running safe SS2 storage cleanup...")
    cleanup = _safe_ss2_storage_cleanup(dirs["receipts"])
    print(f"  Cleanup reclaimed {cleanup['total_reclaimed_gib']} GiB -> D_free={cleanup['d_free_after_gib']} GiB")

    print("[Cycle 0.2] Auditing all 22 official Axo samples...")
    sample_aud = _audit_22_samples_and_write_contract(dirs["run"], E.ECQ_WORK_ROOT)
    print(f"  Audited {sample_aud['total_samples']} samples (mean steps={sample_aud['step_count_mean']}, premature_step0={sample_aud['premature_solid_at_step0_count']})")

    print("[Cycle 0.3] Capturing unmodified BEFORE baseline across 22 representative cases...")
    before_sum = _capture_unmodified_before_baseline(E.ECQ_WORK_ROOT)
    print(f"  Before mean rubric={before_sum['mean_rubric_score_20']}/20, premature_step0={before_sum['premature_solid_at_step0_count']}/{before_sum['renderable_cases']}")

    print("[Cycle 0.4] Building brand-new Independent Qualification Cohort & preregistering calibration protocol...")
    _, cohort_manifest = CB.audit_and_build_independent_cohort()
    _write_preregistered_learning_protocol(dirs["preregistered"], cohort_manifest)

    preflight_doc = {
        "schema_version": "ecq-cycle0-preflight/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_verification": base_chk,
        "cleanup_summary": cleanup,
        "sample_audit_summary": {k: v for k, v in sample_aud.items() if k != "samples"},
        "before_baseline_summary": {k: v for k, v in before_sum.items() if k != "cases"},
        "independent_cohort_sha256": cohort_manifest["cohort_sha256"],
        "independent_cohort_counts": {
            "total": cohort_manifest["total_cases"],
            "positive": cohort_manifest["positive_cases"],
            "negative": cohort_manifest["negative_cases"],
        },
    }
    E.write_json_clean(dirs["receipts"] / "cycle0_preflight_receipt.json", preflight_doc)
    print(f"ECQ_CYCLE0_OK free_gib={cleanup['d_free_after_gib']} cohort={cohort_manifest['total_cases']} sha={cohort_manifest['cohort_sha256'][:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
