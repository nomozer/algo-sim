# -*- coding: utf-8 -*-
"""Portable offline SBRC reproduction runner (ALLOW_LIVE_AI=0, no Gemini/LLM).

Default (fast, ~minutes):
  1. Lock identity: locked file hashes (with Amendment-2 supersession), Rel98 sha, effective Stage-B engine config, corpus manifest sha.
  2. Cache identity (166) + historical Candidate-166 freeze (11/11).
  3. SBRC Stage-B controller tests, negative gate tests, docs IA.
  4. P75_46 / P75_47 Stage-B reproduction (deterministic guide timing): frozen RC exhausts the global budget after Plan 1, the candidate
     stops by CONTINUATION_PROGRESS_LIMIT with identical Stage A and identical plans; P75_70 keeps 3 verified plans.
  5. Gate recomputation from committed evidence equals FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json (gates + verdicts).
The fresh qualification is single-shot and binding; it is not re-run here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402


def _env() -> dict[str, str]:
    env = dict(os.environ)
    for k in ("AXO_DYNAMIC_CONSTRUCTION_MODE", "PYTHONDONTWRITEBYTECODE"):
        env.pop(k, None)
    env.update({"ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "GEMINI_API_KEY": ""})
    return env


def check_lock() -> dict:
    lock = json.loads((C.RUN_DIR / "manifests/SBRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    am = json.loads((C.RUN_DIR / "preregistered/SBRC_PROTOCOL_AMENDMENT_2.json").read_text(encoding="utf-8"))
    sup = am.get("superseded_locked_files_sha256") or {}
    for rel, sha in lock["locked_files_sha256"].items():
        exp = sup[rel]["amended_sha256"] if rel in sup else sha
        raw = (C.REPO_ROOT / rel).read_bytes()
        if rel.endswith("axo-construction-policy-unified-rel98-candidate.json"):
            ok = hashlib.sha256(raw).hexdigest() == exp
        else:
            lf = raw.replace(b"\r\n", b"\n")
            ok = exp in {hashlib.sha256(b).hexdigest() for b in (raw, lf, lf.replace(b"\n", b"\r\n"))}
        assert ok, f"locked file drift: {rel}"
    sc = lock["selected_candidate"]
    assert C.P.SEARCH_ENGINES[sc["search_engine"]] == sc["effective_engine_config"], "effective Stage-B engine config drift"
    assert C.sha256_file(C.BACKEND_DIR / C.P.UNIFIED_REL98_MODEL2_POLICY_PATH) == sc["model2_artifact_sha256"], "Rel98 sha drift"
    man = json.loads((C.RUN_DIR / "manifests/FRESH_CONTINUATION_CORPUS_MANIFEST.json").read_text(encoding="utf-8"))
    c_raw = (C.RUN_DIR / man["corpus_rel_path"]).read_bytes()
    c_lf = c_raw.replace(b"\r\n", b"\n")
    assert man["corpus_sha256"] in {hashlib.sha256(b).hexdigest() for b in (c_raw, c_lf, c_lf.replace(b"\n", b"\r\n"))}, "corpus sha drift"
    return lock


def check_stage_b(lock: dict) -> dict:
    wl185, _ = C.load_cicesq_workloads()
    by = {it["case_id"]: it for it in wl185}
    rel = C.guide_factory("unified_rel98_consolidated")
    pl = C.DynamicConstructionPlanner(mode="v2")
    out = {}
    for cid in ("P75_46_mg_cuboid", "P75_47_mg_rtri", "P75_70_m0_regtri_vol"):
        r_rc, _ = C.run_case(pl, by[cid], engine="optimized-s2-deep-prereq-certified", guide_fac=rel, max_plans=3, guide_overrides={"max_call_ms": 60000.0})
        r_c, _ = C.run_case(pl, by[cid], engine=lock["selected_candidate"]["search_engine"], guide_fac=rel, max_plans=3, guide_overrides={"max_call_ms": 60000.0})
        a, b = C.stage_summary(r_rc), C.stage_summary(r_c)
        out[cid] = {"rc": {k: a[k] for k in ("plans", "first_plan_expanded", "post_first_plan_expanded", "stop_reason")},
                    "candidate": {k: b[k] for k in ("plans", "first_plan_expanded", "post_first_plan_expanded", "stop_reason")}}
        assert a["first_plan_expanded"] == b["first_plan_expanded"] and b["plans"] >= a["plans"], f"{cid}: Stage A / plan preservation failed {out[cid]}"
    for cid in ("P75_46_mg_cuboid", "P75_47_mg_rtri"):
        assert out[cid]["rc"]["stop_reason"].startswith("GLOBAL_") and out[cid]["candidate"]["stop_reason"] == "CONTINUATION_PROGRESS_LIMIT", out[cid]
        assert out[cid]["candidate"]["post_first_plan_expanded"] < out[cid]["rc"]["post_first_plan_expanded"], out[cid]
    assert out["P75_70_m0_regtri_vol"]["candidate"]["plans"] == 3, out["P75_70_m0_regtri_vol"]
    return out


def check_gates() -> None:
    committed = json.loads((C.RUN_DIR / "FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
    import sbrc_acceptance_gates as AG
    gi = committed["gate_inputs"]
    R = C.RUN_DIR
    J = lambda p: json.loads((R / p).read_text(encoding="utf-8"))  # noqa: E731
    live = AG.evaluate_sbrc_gates(lock=J("manifests/SBRC_CANDIDATE_LOCK.json"), provenance=gi["provenance"], fresh=J("FRESH_CONTINUATION_QUALIFICATION.json"),
                                  preservation=J("CONSTRUCTION_STRATEGY_PRESERVATION_REPORT.json"), stage_b=gi["stage_b"],
                                  educational=J("EDUCATIONAL_SIMULATION_AND_OUTPUT_POLICY_REGRESSION.json"), model2=gi["model2"],
                                  runtime=J("MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json"), regression=gi["regression"],
                                  reconciliation={"reconciled": True}, root_cause=J("STAGE_B_ROOT_CAUSE_DIAGNOSIS.json"), integration=gi["integration"])
    assert live["verdicts"] == committed["verdicts"] and {k: v["status"] for k, v in live["gates"].items()} == {k: v["status"] for k, v in committed["gates"].items()}, "gate recomputation drift"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-freeze", action="store_true")
    a = ap.parse_args()
    env = _env()
    lock = check_lock()
    print("[1] lock identity OK", flush=True)
    if not a.skip_freeze:
        subprocess.run([sys.executable, "scripts/lock_cache_identity.py", "--verify"], cwd=str(C.BACKEND_DIR), env=env, check=True)
        subprocess.run([sys.executable, "scripts/run_historical_freeze_verification.py"], cwd=str(C.BACKEND_DIR), env=env, check=True)
        print("[2] cache identity + historical freeze OK", flush=True)
    subprocess.run([sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", "tests/geometry/test_sbrc_stage_b_controller.py",
                    "tests/geometry/test_sbrc_acceptance_gates_negative.py", "tests/geometry/test_docs_information_architecture.py"], cwd=str(C.BACKEND_DIR), env=env, check=True)
    print("[3] SBRC tests OK", flush=True)
    sb = check_stage_b(lock)
    print(f"[4] Stage-B reproduction OK {json.dumps(sb)}", flush=True)
    check_gates()
    print("[5] gate recomputation equals committed decision", flush=True)
    print("SBRC REPRODUCTION OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
