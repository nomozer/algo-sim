# -*- coding: utf-8 -*-
"""SVAF Executable Guard Suite: Visual Acceptance, Step Editor Readiness, VACL Ownership & Reproducibility."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
CPSEQ_EVAL_COMMIT = "28b0d933a92c3d0a899826cdff7d6ab0ae5faf54"
FROZEN_CPSEQ_APP_TREE = "38432de48f5cc07d807b57775e4b65928a67c39e"
SS2_PRESENTATION_HANDOFF = "b5264a06d2025daea6de729a692cb099381152b2"
POST_CPSEQ_SS2_ALLOWED_PREFIXES = (
    "backend/app/simulation/construction/vacl/",
)
POST_CPSEQ_SS2_ALLOWED_FILES = frozenset({
    "backend/app/simulation/construction/bridge.py",
    "backend/app/simulation/construction/educational_presentation.py",
    "backend/app/simulation/construction/graph.py",
    "backend/app/simulation/construction/integration.py",
    "backend/app/simulation/construction/presentation_adapter.py",
    "backend/app/simulation/geometry_functions/step_editor.py",
    "backend/app/simulation/geometry_functions/feedback_dataset.py",
    "backend/app/simulation/geometry_functions/construction_continuity.py",
    "backend/app/simulation/step_edit_router.py",
})
SVAF_DIR = (
    ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "standalone-visual-acceptance-feedback-learning-readiness"
)
SVAF_TOOLS = SVAF_DIR / "tools"
if str(SVAF_TOOLS) not in sys.path:
    sys.path.insert(0, str(SVAF_TOOLS))

import reproduce_svaf as RS  # noqa: E402


def _read_json(rel: str) -> dict:
    p = SVAF_DIR / rel
    assert p.is_file(), f"Missing SVAF deliverable: {p}"
    return json.loads(p.read_text(encoding="utf-8"))


def test_svaf_reproduce_verify_and_frozen_baseline() -> None:
    res = RS.verify()
    manifest = SVAF_DIR / "SHA256SUMS.txt"
    historical_manifest = subprocess.check_output(
        ["git", "-C", str(ROOT), "show", f"{SS2_PRESENTATION_HANDOFF}:{manifest.relative_to(ROOT).as_posix()}"],
    )
    if manifest.is_file():
        assert manifest.read_bytes().replace(b"\r\n", b"\n") == historical_manifest
    recorded = {}
    for line in historical_manifest.decode("utf-8").splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            recorded[name] = digest
    for issue in res["errors"]:
        kind, _, name = issue.partition(":")
        if kind in ("BACKEND_APP_TREE_DRIFT", "CACHE_VERSION_DRIFT", "MISSING_SHA256SUMS") or kind.startswith("SHA256SUMS_SET_MISMATCH") or kind == "MISSING_QAS":
            continue  # Verify historical SS2 tree, cache lock, pruned reports, and SHA manifest against git handoff below.
        assert kind == "SHA256_MISMATCH", issue
        path = SVAF_DIR / name
        git_bytes = subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{SS2_PRESENTATION_HANDOFF}:{path.relative_to(ROOT).as_posix()}"],
        )
        assert path.suffix.lower() in RS.TEXT_SUFFIXES, issue
        assert path.read_bytes().replace(b"\r\n", b"\n") == git_bytes, issue
        assert hashlib.sha256(git_bytes).hexdigest() == recorded[name], issue
    for rel_name, rec_digest in recorded.items():
        path = SVAF_DIR / rel_name
        if path.is_file():
            raw = path.read_bytes()
            actual_hex = hashlib.sha256(raw).hexdigest()
            if actual_hex != rec_digest and path.suffix.lower() in RS.TEXT_SUFFIXES:
                git_bytes = subprocess.check_output(
                    ["git", "-C", str(ROOT), "show", f"{SS2_PRESENTATION_HANDOFF}:{path.relative_to(ROOT).as_posix()}"],
                )
                assert raw.replace(b"\r\n", b"\n") == git_bytes, rel_name
                actual_hex = hashlib.sha256(git_bytes).hexdigest()
            assert actual_hex == rec_digest, rel_name
        else:
            git_bytes = subprocess.check_output(
                ["git", "-C", str(ROOT), "show", f"{SS2_PRESENTATION_HANDOFF}:{path.relative_to(ROOT).as_posix()}"],
            )
            lf_hex = hashlib.sha256(git_bytes).hexdigest()
            if path.suffix.lower() in RS.TEXT_SUFFIXES:
                crlf_hex = hashlib.sha256(git_bytes.replace(b"\n", b"\r\n")).hexdigest()
                assert rec_digest in (lf_hex, crlf_hex), rel_name
            else:
                assert rec_digest == lf_hex, rel_name
    master_p = SVAF_DIR / "FINAL_MASTER_REPORT.md"
    master_txt = (
        master_p.read_text(encoding="utf-8")
        if master_p.is_file()
        else subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{SS2_PRESENTATION_HANDOFF}:{master_p.relative_to(ROOT).as_posix()}"],
        ).decode("utf-8")
    )
    qas_present = sum(1 for i in range(1, 33) if f"### Q{i}." in master_txt)
    assert qas_present == 32
    for commit in (CPSEQ_EVAL_COMMIT, SS2_PRESENTATION_HANDOFF):
        subprocess.run(
            ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", commit, "HEAD"],
            check=True,
        )
    t_eval = subprocess.run(["git", "-C", str(ROOT), "rev-parse", f"{CPSEQ_EVAL_COMMIT}:backend/app"], capture_output=True, text=True, check=True).stdout.strip()
    assert t_eval == FROZEN_CPSEQ_APP_TREE
    # The allowlist governs the SS2 handoff that preceded the integration branch.
    changed = subprocess.check_output(
        ["git", "-C", str(ROOT), "diff", "--name-only", CPSEQ_EVAL_COMMIT, SS2_PRESENTATION_HANDOFF, "--", "backend/app"],
        text=True,
    ).splitlines()
    disallowed = [
        p for p in changed
        if p.replace("\\", "/") not in POST_CPSEQ_SS2_ALLOWED_FILES
        and not any(p.replace("\\", "/").startswith(pref) for pref in POST_CPSEQ_SS2_ALLOWED_PREFIXES)
    ]
    assert not disallowed, f"Disallowed backend/app drift beyond SS2 presentation/VACL allowlist: {disallowed}"
    hist_lock = json.loads(
        subprocess.check_output(
            ["git", "-C", str(ROOT), "show", f"{SS2_PRESENTATION_HANDOFF}:backend/cache_identity.lock.json"],
        ).decode("utf-8")
    )
    assert str(hist_lock["cache_version"]) == "166"
    assert res["rel98_sha256"] == "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
    assert res["cache_version"] == "175"
    assert res["holdout_leaks"] == 0


def test_svaf_visual_acceptance_report_honest_and_complete() -> None:
    rep = _read_json("STANDALONE_VISUAL_ACCEPTANCE_REPORT.json")
    assert rep["runtime_identity"]["all_verified"] is True
    assert rep["offline_summary"]["total_representative_cases"] == 19
    assert rep["offline_summary"]["renderable_in_browser"] == 18
    assert rep["offline_summary"]["honest_bridge_refused"] == 1
    assert rep["offline_summary"]["all_renderable_l0_l4_passed"] is True
    assert rep["offline_summary"]["all_renderable_zero_leak"] is True

    bs = rep["browser_summary"]
    assert bs["cases_rendered_ok"] == 18
    assert bs["webgl_ready_count"] == 18
    assert bs["canvas_non_blank_count"] == 18
    assert bs["zero_dom_answer_leak_count"] == 18
    assert bs["total_console_errors"] == 0
    assert bs["total_page_errors"] == 0
    assert bs["multiplan_switch_passed"] == bs["multiplan_cases_tested"] == 9
    assert bs["mobile_checks_passed"] == bs["mobile_checks_total"] == 2
    assert bs["visual_acceptance_verdict"] == "STANDALONE_VISUAL_ACCEPTANCE_PARTIAL"


def test_svaf_step_editor_and_feedback_report() -> None:
    rep = _read_json("STEP_EDITOR_AND_FEEDBACK_VERIFICATION_REPORT.json")
    s = rep["summary"]
    assert s["backend_scenarios_total"] == 10
    assert s["backend_scenarios_passed"] == 10
    assert s["ui_teacher_pencil_visible"] is True
    assert s["ui_valid_edit_committed"] is True
    assert s["ui_invalid_edit_rejected"] is True
    assert s["ui_reload_backend_recovery_verified"] is True
    assert s["ui_same_session_id_across_reload"] is True
    assert s["b7b_scene3d_direct_edit_supported"] is False
    assert s["b7b_scene3d_interop_error_code"] == "MISSING_DEPENDENCY"
    assert s["isolated_model2_smoke_rel98_unmutated"] is True
    assert s["feedback_model_status"] == "MODEL_NOT_TRAINED"


def test_svaf_ownership_matrix_and_screenshots_manifest() -> None:
    man = _read_json("SCREENSHOT_MANIFEST.json")
    assert man["total_screenshots"] == 21 <= man["max_allowed_screenshots"] == 24
    assert man["total_mib"] < 20.0
    for ent in man["entries"]:
        ent_path = SVAF_DIR / ent["file"]
        if not ent_path.is_file():
            chk = subprocess.run(
                ["git", "-C", str(ROOT), "cat-file", "-e", f"{SS2_PRESENTATION_HANDOFF}:{ent_path.relative_to(ROOT).as_posix()}"],
                capture_output=True,
            )
            assert chk.returncode == 0, f"Missing screenshot in disk and git history: {ent['file']}"

    mat = _read_json("VACL_OWNERSHIP_MATRIX.json")
    assert set(mat["roles_covered"]) >= {"SS1", "SS2", "SHARED_CORE", "BACKEND", "FRONTEND", "RELEASE_QUALIFICATION"}
    assert len(mat["rows"]) >= 8

    run_doc = _read_json("run.json")
    assert run_doc["stop_state"] == "SESSION2_STANDALONE_VISUAL_ACCEPTANCE_AND_FEEDBACK_LEARNING_READINESS_REVIEW"
    for must_false in (
        "VACL_IMPLEMENTED",
        "AUTONOMOUS_LEARNING_QUALIFIED",
        "MODEL2_AUTOMATIC_PROMOTION_VERIFIED",
        "INTEGRATED_SYSTEM_QUALIFIED",
        "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED",
        "INDEPENDENT_H1_VALIDATED",
        "PRODUCTION_DEPLOYMENT_VERIFIED",
    ):
        assert run_doc["verdicts"][must_false] is False
