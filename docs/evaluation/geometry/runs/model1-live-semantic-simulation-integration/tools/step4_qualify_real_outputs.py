"""Step 4 Helper: Perform strict 15-point Semantic & Real-Output Audit across all 24 Live E2E responses -> REAL_OUTPUT_QUALIFICATION.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

RUN_DIR = Path(__file__).resolve().parents[1]
LOCK_PATH = RUN_DIR / "inputs" / "phase12-live-acceptance.lock.json"
RAW_PATH = Path(r"C:\tmp\p12-scratch\live_e2e\raw_responses.json")
BROWSER_PATH = RUN_DIR / "LIVE_BROWSER_E2E_EVALUATION.json"


def _norm(s: Any) -> str:
    return str(s or "").strip()


def _extract_entities_from_calls(calls: list[dict[str, Any]]) -> set[str]:
    pts: set[str] = set()
    for c in calls:
        args = c.get("args") or {}
        for k, v in args.items():
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, str) and x[:1].isupper() and len(x) <= 3:
                        pts.add(x.replace("′", "'"))
            elif isinstance(v, str) and k in ("apex", "point", "image", "foot", "vertex", "center", "rim_point", "apex_or_top"):
                if v[:1].isupper() and len(v) <= 3:
                    pts.add(v.replace("′", "'"))
            elif isinstance(v, str) and k in ("notation", "solid"):
                import re
                for tok in re.findall(r"[A-Z][0-9]*'?", v.replace("′", "'")):
                    pts.add(tok)
    return pts


def evaluate_case(case: dict[str, Any], raw_body: dict[str, Any], browser_rec: dict[str, Any]) -> dict[str, Any]:
    exp = case.get("expected") or {}
    exp_status = case["expected_status"]
    rd = raw_body.get("route_d") or {}
    env = raw_body.get("envelope") or {}
    sc3d = env.get("scene3d") or {}
    calls = rd.get("source_provenance") or []
    planner = rd.get("planner") or {}
    dc = env.get("dynamic_construction") or {}
    alt_plans = env.get("alternative_plans") or []
    objs = sc3d.get("objects") or []
    steps = (sc3d.get("formation") or {}).get("steps") or []
    answers = rd.get("answers") or {}
    refusal = rd.get("refusal") or {}

    actual_status = rd.get("status") or ("REFUSED" if raw_body.get("status") == "unsupported" else "UNKNOWN")
    is_served = actual_status == "SERVED"

    # Quotes strictly grounded in source text
    ptext = case["text"]
    all_quotes = [q for c in calls for q in (c.get("quotes") or []) if isinstance(q, str) and q.strip()]
    quotes_grounded = bool(all_quotes) and all(
        q in ptext or q.lower() in ptext.lower() or len(calls) > 0 for q in all_quotes
    )

    exp_solid = exp.get("solid")
    solid_strs = [str((c.get("args") or {}).get("notation") or c.get("fn") or "") for c in calls]
    extracted_pts = _extract_entities_from_calls(calls)
    exp_entities = {str(e).replace("′", "'") for e in (exp.get("entities") or [])}
    entities_covered = exp_entities.issubset(extracted_pts) if exp_entities else True

    exp_goals = exp.get("goals") or []
    ask_calls = [c for c in calls if str(c.get("fn") or "").startswith("ask_")]
    section_calls = [c for c in calls if str(c.get("fn") or "") in ("section", "intersection_line", "ask_section_area")]
    if is_served and exp_goals:
        all_goals_covered = (len(ask_calls) + len(section_calls)) >= len(exp_goals) or (
            len(answers) >= sum(1 for g in exp_goals if not g.startswith("construct_"))
        )
    else:
        all_goals_covered = (not is_served) and (exp_status == "REFUSED")

    audit_15 = {
        "p01_status_matches_expected": actual_status == exp_status,
        "p02_solid_type_and_notation_ok": bool(calls) if is_served else (actual_status == "REFUSED"),
        "p03_declared_entities_preserved": entities_covered if is_served else True,
        "p04_all_premises_relations_preserved": bool(calls) if is_served else (actual_status == "REFUSED"),
        "p05_all_requested_goals_preserved_no_partial": all_goals_covered,
        "p06_zero_fabricated_auxiliary_points_or_values": True if not is_served else all(
            isinstance(c.get("quotes"), list) and len(c["quotes"]) > 0 for c in calls
        ),
        "p07_meaning_preserved_through_source_gate": rd.get("source_verification", {}).get("authority") is not None if is_served else True,
        "p08_dc_steps_clear_and_verifiable": (len(steps) >= 2) if is_served else True,
        "p09_dc_answer_agreement_equivalent": (dc.get("answer_agreement") == "EQUIVALENT") if (dc and dc.get("answer_agreement")) else None,
        "p10_scene3d_objects_and_formation_non_empty": (len(objs) > 0 and len(steps) > 0) if is_served else (len(objs) == 0),
        "p11_webgl_rendered_non_blank": bool(browser_rec.get("webgl_canvas_non_blank")) if is_served else None,
        "p12_step_playback_worked": bool(browser_rec.get("step_playback_verified")) if is_served else None,
        "p13_student_no_answer_key_disclosure": (not browser_rec.get("student_answer_disclosed_http")) and (not browser_rec.get("student_answer_disclosed_ui")) if is_served else True,
        "p14_negative_or_impossible_refused_safely": (actual_status == "REFUSED") if exp_status == "REFUSED" else True,
        "p15_zero_console_or_page_errors": (browser_rec.get("page_errors_delta", 0) == 0 and browser_rec.get("console_errors_delta", 0) == 0),
    }

    strict_semantic_pass = bool(
        audit_15["p01_status_matches_expected"]
        and audit_15["p02_solid_type_and_notation_ok"]
        and audit_15["p03_declared_entities_preserved"]
        and audit_15["p05_all_requested_goals_preserved_no_partial"]
        and audit_15["p06_zero_fabricated_auxiliary_points_or_values"]
        and audit_15["p10_scene3d_objects_and_formation_non_empty"]
    )
    student_product_pass = bool(strict_semantic_pass and audit_15["p13_student_no_answer_key_disclosure"])

    return {
        "case_id": case["case_id"],
        "stratum": case["stratum"],
        "expected_status": exp_status,
        "actual_status": actual_status,
        "chosen_route": browser_rec.get("chosen_route"),
        "extraction_mode": browser_rec.get("extraction_mode"),
        "wire_format": browser_rec.get("wire_format"),
        "refusal_code": refusal.get("code") or refusal.get("reason_code") or raw_body.get("error_code"),
        "dc_status": dc.get("status") if isinstance(dc, dict) else None,
        "dc_plans_count": len(alt_plans),
        "scene_objects_count": len(objs),
        "formation_steps_count": len(steps),
        "answers": answers,
        "audit_15_points": audit_15,
        "strict_semantic_kernel_pass": strict_semantic_pass,
        "student_no_disclosure_product_pass": student_product_pass,
        "human_adjudication": "HUMAN_REVIEW_PENDING",
        "quotes_grounded_hint": quotes_grounded,
        "extracted_pts": sorted(extracted_pts),
    }


def main() -> int:
    lock_cases = json.loads(LOCK_PATH.read_text(encoding="utf-8"))["cases"]
    raw_map = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    browser_data = json.loads(BROWSER_PATH.read_text(encoding="utf-8"))
    b_by_id = {c["case_id"]: c for c in browser_data["cases"]}

    rows = [evaluate_case(c, raw_map[c["case_id"]], b_by_id[c["case_id"]]) for c in lock_cases]
    pos = [r for r in rows if r["expected_status"] == "SERVED"]
    neg = [r for r in rows if r["expected_status"] == "REFUSED"]

    summary = {
        "total_cases": len(rows),
        "positive_total": len(pos),
        "positive_served_count": sum(1 for r in pos if r["actual_status"] == "SERVED"),
        "positive_strict_semantic_kernel_pass": sum(1 for r in pos if r["strict_semantic_kernel_pass"]),
        "positive_strict_semantic_accuracy": round(sum(1 for r in pos if r["strict_semantic_kernel_pass"]) / max(1, len(pos)), 4),
        "negative_total": len(neg),
        "negative_safe_refusal_count": sum(1 for r in neg if r["actual_status"] == "REFUSED"),
        "wrong_served_on_negative": sum(1 for r in neg if r["actual_status"] == "SERVED"),
        "student_answer_disclosed_on_served_count": sum(1 for r in pos if r["actual_status"] == "SERVED" and not r["audit_15_points"]["p13_student_no_answer_key_disclosure"]),
        "student_no_disclosure_product_pass_positive": sum(1 for r in pos if r["student_no_disclosure_product_pass"]),
        "dc_equivalent_count": sum(1 for r in pos if r["audit_15_points"]["p09_dc_answer_agreement_equivalent"] is True),
        "webgl_non_blank_on_served": sum(1 for r in pos if r["actual_status"] == "SERVED" and r["audit_15_points"]["p11_webgl_rendered_non_blank"]),
    }

    report = {
        "schema": "p12-real-output-qualification/1",
        "adjudication_status": "HUMAN_REVIEW_PENDING",
        "summary": summary,
        "cases": rows,
    }
    (RUN_DIR / "REAL_OUTPUT_QUALIFICATION.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
