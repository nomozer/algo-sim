# -*- coding: utf-8 -*-
"""SRFRA Cycle 4 Diagnostic Patch: Populate real telemetry['phase_profile'] decomposition for WL24 without rerunning confirmatory Williams 4x4."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import srfra_common as S  # noqa: E402
from run_srfra_cycle4_runtime import _wl24_phase_and_bundle_decomposition  # noqa: E402


def main() -> None:
    dirs = S.make_run_dirs()
    rt_path = dirs["run"] / "FINAL_RUNTIME_QUALIFICATION.json"
    doc = json.loads(rt_path.read_text(encoding="utf-8"))

    _, wl24 = S.load_cicesq_workloads()
    planner = S.DynamicConstructionPlanner(mode="v2")
    gf_v5 = S.guide_factory("v5_shipped")
    gf_rel98 = S.guide_factory(S.REL98_PROFILE)
    wu = S.WORK_UNITS_DEFAULT

    arms = [
        ("B1_Shipped_V5", "optimized", gf_v5, None),
        ("B4b_Reconciled_W128_Rel98", S.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5b_Frozen_CSISV_Rel98", S.STRATEGY_ENGINE, gf_rel98, wu),
        ("B7b_CPSEQ_Rel98", S.CPSEQ_ENGINE, gf_rel98, wu),
    ]

    wl24_decomp = _wl24_phase_and_bundle_decomposition(planner, wl24, arms, max_plans=3)
    diag = {
        "schema_version": "srfra-wl24-phase-profile-diagnostic/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.RUN_ID,
        "note": "Separate WL24 mp=3 diagnostic phase-profiling pass after fixing telemetry['phase_profile'] key mapping; confirmatory Williams 4x4 mp1/mp3, memory, deadline, and verdicts remain untouched from the single confirmatory run.",
        "wl24_phase_and_bundle_decomposition_mp3": wl24_decomp,
    }
    S.write_json_clean(dirs["raw"] / "srfra_wl24_phase_profile_diagnostic.json", diag)

    # Preserve confirmatory sections verbatim and replace only the WL24 diagnostic decomposition + note
    doc["wl24_phase_and_bundle_decomposition_mp3"] = wl24_decomp
    doc["wl24_diagnostic_profile_note"] = diag["note"]
    S.write_json_clean(rt_path, doc)

    b7 = wl24_decomp["B7b_CPSEQ_Rel98"]
    print(
        f"SRFRA_WL24_PATCH_DONE cand_gen={b7['wl24_cand_gen_sum_ms']}ms "
        f"pol={b7['wl24_policy_inference_sum_ms']}ms exact={b7['wl24_exact_exec_and_verify_in_search_sum_ms']}ms "
        f"graph_dedup={b7['wl24_goal_compile_and_dedup_sum_ms']}ms bundle={b7['wl24_complete_standalone_bundle_sum_ms']}ms",
        flush=True,
    )


if __name__ == "__main__":
    main()
