# -*- coding: utf-8 -*-
"""VACL Cycle 3 / Workstream I6: Verify SVAF Visual Label Fixes (S_ax->S, Op->O', csec_1->Thiet dien, pl_P->(P))."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import vacl_common as V  # noqa: E402
from run_svaf_cycle1_visual_acceptance import _build_19_representative_cases, _run_one_case  # noqa: E402

TARGET_CASES: dict[str, dict[str, Any]] = {
    "SEC_SPHERE_AT_DIST": {
        "required_labels": ["(P)"],
        "forbidden_regex": r"\bpl_P\b|\\alpha|\(α\)",
        "fix_description": "pl_P -> (P) without (alpha) fallback",
    },
    "CGVIS_REF_C3_CONE_AXIAL_AND_VOL": {
        "required_labels": ["S"],
        "forbidden_regex": r"\bS_ax\b|\bcsec_1\b",
        "fix_description": "S_ax -> S and zero internal leak",
    },
    "CPSEQ_CURVED_CYL_1": {
        "required_labels": ["O'", "Thiết diện"],
        "forbidden_regex": r"\bOp\b|\bcsec_1\b",
        "fix_description": "Op -> O' and csec_1 -> Thiết diện",
    },
}


def _collect_student_visible_strings(scene3d: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for o in scene3d.get("objects") or ():
        for k in ("label", "display_name", "name", "title", "caption", "description", "learner_text"):
            val = o.get(k)
            if isinstance(val, str) and val:
                out.append(val)
        # Note: machine `id` MUST remain internal while human labels show textbook notation
    for st in (scene3d.get("formation") or {}).get("steps") or ():
        for k in ("title", "narration", "learner_text", "description"):
            val = st.get(k)
            if isinstance(val, str) and val:
                out.append(val)
    return out


def main() -> int:
    dirs = V.make_run_dirs()
    V.VACL_WORK_ROOT.mkdir(parents=True, exist_ok=True)
    planner = V.DynamicConstructionPlanner(mode="v2")
    gf = V.guide_factory(V.REL98_PROFILE)

    cases = [sp for sp in _build_19_representative_cases() if sp["case_id"] in TARGET_CASES]
    assert len(cases) == len(TARGET_CASES), f"Expected {list(TARGET_CASES)}, got {[c['case_id'] for c in cases]}"

    envelopes: list[dict[str, Any]] = []
    case_reports: list[dict[str, Any]] = []
    all_ok = True

    for spec in cases:
        cid = spec["case_id"]
        spec_copy = dict(spec)
        spec_copy["capture_screenshot"] = True
        summary, env = _run_one_case(spec_copy, planner, gf)
        assert env is not None and env.get("scene3d") is not None, f"Failed compiling visual case {cid}"
        scene3d = env["scene3d"]
        visible = _collect_student_visible_strings(scene3d)
        blob = "\n".join(visible)

        rule = TARGET_CASES[cid]
        forb_hits = re.findall(rule["forbidden_regex"], blob)
        missing_req = [req for req in rule["required_labels"] if req not in blob]
        obj_labels = sorted({str(o.get("label") or "") for o in (scene3d.get("objects") or ()) if o.get("label")})
        obj_ids = sorted({str(o.get("id") or "") for o in (scene3d.get("objects") or ()) if o.get("id")})

        b7d8 = summary["b7b_d8"]
        ok = (
            b7d8["status"] == "GOAL_VERIFIED"
            and b7d8["l0_l4_all_passed"]
            and b7d8["student_proj_valid"]
            and b7d8["student_zero_leak"]
            and len(forb_hits) == 0
            and len(missing_req) == 0
        )
        all_ok = all_ok and ok
        envelopes.append(env)
        case_reports.append({
            "case_id": cid,
            "fix_description": rule["fix_description"],
            "status": b7d8["status"],
            "l0_l4_all_passed": b7d8["l0_l4_all_passed"],
            "student_proj_valid": b7d8["student_proj_valid"],
            "student_zero_leak": b7d8["student_zero_leak"],
            "required_labels_present": len(missing_req) == 0,
            "missing_required_labels": missing_req,
            "forbidden_token_leaks_in_labels_or_steps": forb_hits,
            "object_labels_sample": obj_labels[:25],
            "machine_ids_preserved_count": len(obj_ids),
            "passed": ok,
        })

    env_path = V.VACL_WORK_ROOT / "visual_envelopes.json"
    env_path.write_text(json.dumps({"preview_envelopes": envelopes}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    py_receipt = {
        "schema_version": "vacl-visual-python-check/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cases_verified": len(case_reports),
        "all_python_label_checks_passed": all_ok,
        "cases": case_reports,
    }
    (V.VACL_WORK_ROOT / "visual_python_receipt.json").write_text(
        json.dumps(py_receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"VACL_VISUAL_PY_OK={all_ok} cases={len(case_reports)}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
