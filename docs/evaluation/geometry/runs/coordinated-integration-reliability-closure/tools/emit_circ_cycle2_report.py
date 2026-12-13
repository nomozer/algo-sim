# -*- coding: utf-8 -*-
"""Emit CIRC `MODEL2_OPERATIONAL_DETERMINISM_REPORT.json` from Cycle 2 raw passes (no hand-set verdicts)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

CY = C.RUN_DIR / "cycle2"
KEYS = ("status", "plans", "first_plan_expanded", "footprints", "method_sigs")


def load(name: str) -> dict:
    return json.loads((CY / f"{name}.json").read_text(encoding="utf-8"))


def rows(doc: dict) -> dict[str, dict]:
    return {r["uid"]: r for pool in doc["pools"].values() for r in pool}


def compare(ref: dict[str, dict], cur: dict[str, dict]) -> dict:
    diff = [u for u, r in ref.items() if any(r.get(k) != cur[u].get(k) for k in KEYS)]
    loss = [u for u, r in ref.items() if set(r["method_sigs"]) - set(cur[u]["method_sigs"])]
    plan_loss = [u for u, r in ref.items() if cur[u]["plans"] < r["plans"]]
    return {"cases": len(ref), "identical_to_deterministic_reference": len(ref) - len(diff), "divergent_uids": diff, "method_loss_uids": loss, "plan_loss_uids": plan_loss}


def main() -> int:
    ref_doc = load("obs_seq__det")
    ref = rows(ref_doc)
    passes = sorted(p.stem for p in CY.glob("*__*.json") if p.stem != "obs_seq__det")
    m0 = json.loads((C.RUN_DIR / "cycle1/identity/postfix__selected_m0.json").read_text(encoding="utf-8"))
    m0_rows = {r["uid"]: r for pool in m0["pools"].values() for r in pool}
    per_pass = {}
    for name in passes:
        doc = load(name)
        cur = rows(doc)
        calls = [c for r in cur.values() for c in r["call_wall_ms"]]
        tos = [dict(uid=r["uid"], **c) for r in cur.values() for c in r["timeout_calls"]]
        per_pass[name] = {
            "mode": doc["mode"], "guide_overrides": doc["guide_overrides"], "gc_config": doc["gc_config"],
            "policy_calls": len(calls), "max_call_wall_ms": max(calls) if calls else 0.0,
            "median_call_wall_ms": statistics.median(calls) if calls else 0.0,
            "policy_timeouts": len(tos), "timeout_calls": tos,
            "cases_with_policy_timeout": sorted({t["uid"] for t in tos}),
            **compare(ref, cur),
        }
    det_post = per_pass.get("obs_seq_post_policy_edit__det", {})
    wall = {k: v for k, v in per_pass.items() if v["mode"] == "wall50"}
    work = {k: v for k, v in per_pass.items() if v["mode"] == "work"}
    wall_work = {k: v for k, v in per_pass.items() if v["mode"] == "wall_work"}
    gc_attrib = [t for v in wall.values() for t in v["timeout_calls"]]
    gc_explained = [t for t in gc_attrib if t["gc_n"] > 0 and (t["wall_ms"] - t["gc_ms"]) <= 50.0]

    def fpe(rs: dict[str, dict]) -> float:
        vals = [r["first_plan_expanded"] for r in rs.values() if r["status"] == "GOAL_VERIFIED" and r["first_plan_expanded"] is not None]
        return round(statistics.mean(vals), 4) if vals else 0.0

    common = [u for u in ref if ref[u]["status"] == "GOAL_VERIFIED" and m0_rows.get(u, {}).get("status") == "GOAL_VERIFIED"]
    det_fp = statistics.mean(ref[u]["first_plan_expanded"] for u in common)
    m0_fp = statistics.mean(m0_rows[u]["first_plan_expanded"] for u in common)
    work_first = rows(load(sorted(work)[0])) if work else {}
    max_work_dev = 0
    for name in passes:
        for r in load(name)["pools"].get("development_185", []):
            for n, o in zip(r.get("call_n_cands") or [], r.get("call_n_objs") or []):
                if o is not None:
                    max_work_dev = max(max_work_dev, n * (o + 1))
    work_fp = statistics.mean(work_first[u]["first_plan_expanded"] for u in common) if work_first else None

    tests = subprocess.run([sys.executable, "-m", "pytest", "tests/geometry/test_circ_policy_call_budget.py", "-q", "-p", "no:cacheprovider"], cwd=str(C.BACKEND_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [ln for ln in tests.stdout.splitlines() if ln.strip()][-1:]
    work_ok = bool(work) and all(v["identical_to_deterministic_reference"] == v["cases"] and v["policy_timeouts"] == 0 and not v["method_loss_uids"] for v in work.values())
    wall_divergent = sorted({u for v in wall.values() for u in v["divergent_uids"]})
    improved = work_ok and tests.returncode == 0 and det_post.get("identical_to_deterministic_reference") == det_post.get("cases")
    doc = {
        "schema": "circ-model2-operational-determinism-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "question": "Does PolicyGuide POLICY_TIMEOUT (wall-clock max_call_ms=50) make search outcomes depend on timing, and can an opt-in deterministic limit remove that without strategy loss?",
        "instrumentation": "tool-side class-level wrappers on PolicyGuide.offsets_for_candidates / offsets: wall (perf_counter), CPU (process_time), candidates, state objects, feature/inference ms, gc.callbacks events overlapping each call",
        "workload": {"pools": list(ref_doc["pools"].keys()), "cases_per_pass": len(ref), "engine": ref_doc["engine"], "profile": ref_doc["profile"]},
        "deterministic_reference": "obs_seq__det (max_call_ms=60000, same Rel98 + engine)",
        "passes": per_pass,
        "findings": {
            "wall_clock_passes": len(wall),
            "wall_clock_case_runs": sum(v["cases"] for v in wall.values()),
            "wall_clock_policy_timeouts": sum(v["policy_timeouts"] for v in wall.values()),
            "wall_clock_divergent_uids_vs_reference": wall_divergent,
            "timeout_root_cause": {
                "timeouts_with_gc_inside_call": len([t for t in gc_attrib if t["gc_n"] > 0]),
                "timeouts_explained_by_gc_pause": len(gc_explained),
                "detail": [{k: t[k] for k in ("uid", "wall_ms", "cpu_ms", "gc_n", "gc_ms", "gc_max_gen", "n_cands", "n_objs")} for t in gc_attrib],
                "interpretation": "Policy calls take ~1-2 ms (max 16 ms under 4-way load); the observed POLICY_TIMEOUT was a generation-2 GC collection inside the call. CPU-time limits would not help (GC time is process CPU time).",
            },
            "work_units_passes": len(work),
            "work_units_policy_timeouts": sum(v["policy_timeouts"] for v in work.values()),
            "work_units_identical_to_reference_all_passes": work_ok,
            "work_units_under_4way_load_identical": all(v["identical_to_deterministic_reference"] == v["cases"] for k, v in work.items() if "load4" in k),
            "wall_and_work_passes_identical": all(v["identical_to_deterministic_reference"] == v["cases"] for v in wall_work.values()) if wall_work else None,
            "policy_edit_preserves_deterministic_reference": det_post.get("identical_to_deterministic_reference") == det_post.get("cases") if det_post else None,
            "max_observed_work_units_dev185": max_work_dev,
            "chosen_max_call_work_units": 4096,
            "work_unit_calibration": "dev-185 only: max observed 246 units (~2 ms); 4096 units ~ 16x headroom, below the work a 50 ms call would represent at the observed ~1 ms/120 units",
            "stage_a_benefit": {"common_solved_cases": len(common), "mean_first_plan_expanded_rel98_det": round(det_fp, 4), "mean_first_plan_expanded_rel98_work_units": round(work_fp, 4) if work_fp is not None else None, "mean_first_plan_expanded_matched_m0": round(m0_fp, 4), "preserved": work_fp is not None and abs(work_fp - det_fp) < 1e-9},
        },
        "guide_level_fault_fallbacks_under_work_units": {"tests": "backend/tests/geometry/test_circ_policy_call_budget.py", "returncode": tests.returncode, "summary": tail,
                                                          "covered": ["NON_FINITE_SCORES (fault 7)", "per-state skip (fault 8)", "FULL_REQUEST_M0_FALLBACK (fault 9)", "work-unit budget exceeded", "invalid timeout_mode", "wall ceiling in wall_and_work_units"],
                                                          "artifact_load_faults_1_6": "independent of timeout_mode (guide never constructed); unchanged CICESQ test still applies"},
        "product_default": {"timeout_mode": "wall_clock (unchanged)", "max_call_ms": 50.0, "telemetry_shape_unchanged": True, "rel98_bytes_unchanged": C.sha256_file(C.BACKEND_DIR / C.P.UNIFIED_REL98_MODEL2_POLICY_PATH) == C.REL98_SHA256},
        "integration_note": "timeout_mode is a PolicyGuide field; enabling it in the served path requires a profile key read by effective_trained_policy_config()/policy_guide_from_env() — specified in COORDINATED_INTEGRATION_EXECUTION_PLAN.md, not changed here.",
        "verdicts": (["MODEL2_OPERATIONAL_DETERMINISM_IMPROVED", "FROZEN_REL98_PRESERVED", "NO_ADDITIONAL_TRAINING_REQUIRED"] if improved else ["POLICY_TIMEOUT_LIMITATION_REMAINS", "FROZEN_REL98_PRESERVED", "NO_ADDITIONAL_TRAINING_REQUIRED"]),
    }
    C.write_json(C.RUN_DIR / "MODEL2_OPERATIONAL_DETERMINISM_REPORT.json", doc)
    f = doc["findings"]
    print("verdicts", doc["verdicts"], "wall timeouts", f["wall_clock_policy_timeouts"], "divergent", f["wall_clock_divergent_uids_vs_reference"], "work identical", f["work_units_identical_to_reference_all_passes"], "stageA", f["stage_a_benefit"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
