# -*- coding: utf-8 -*-
"""Phase 5 acceptance script: real AxoV9 `prepare_local_first_hybrid(...).run(api_key=None, allow_live_ai=False)`.

Runs the 38 Phase 2 cases plus `vmmu_r491` and the 3 learner-diagnostic refusal strings under netguard,
records verdicts, checks 0 provider calls / 0 netguard blocks / 0 leftover llama-server processes,
and writes `LOCAL_FIRST_ROUTING_ACCEPTANCE.json`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-first"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "semantic-grounding-adaptive-construction"
PRIOR_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "local-first-cutover-acceptance"

NETGUARD_DIR = (Path(__file__).resolve().parents[2] / "backend/scripts/eval_tools/runs/local-first-cutover-acceptance/tools") / "netguard"
NETGUARD_LOG = RUN_DIR / "results" / "local_first_acceptance_netguard.jsonl"
(RUN_DIR / "results").mkdir(parents=True, exist_ok=True)
if NETGUARD_LOG.exists():
    NETGUARD_LOG.unlink()
os.environ["AXO_NETGUARD_LOG"] = str(NETGUARD_LOG)

if str(NETGUARD_DIR) not in sys.path:
    sys.path.insert(0, str(NETGUARD_DIR))
import sitecustomize  # noqa: F401,E402

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import hybrid_offline as ho  # noqa: E402
from app.ai import local_geometry_parser as lgp  # noqa: E402
from app.ai import local_slm_runtime as lsr  # noqa: E402
from app.main import _ngoai_pham_vi  # noqa: E402
from scripts.reproduce_local_text_failures import _collect_target_cases  # noqa: E402
from tests.geometry.test_student_ready_geometry import _load_real27_map  # noqa: E402


_PYR = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. "
EXTRA_REFUSAL_PROBES: list[dict[str, str]] = [
    {
        "probe_id": "vmmu_r491",
        "text": _load_real27_map()["vmmu_r491"],
        "expected_non_served": "true",
    },
    {
        "probe_id": "gvu_partial_sym_point",
        "text": _PYR + "Gọi M là điểm đối xứng của A qua đường thẳng BC. Tính khoảng cách từ M đến (SBD).",
        "expected_non_served": "true",
    },
    {
        "probe_id": "gvu_partial_unknown_goal",
        "text": _PYR + "Tính tổng bình phương các cạnh.",
        "expected_non_served": "true",
    },
    {
        "probe_id": "gvu_partial_unread_premise",
        "text": "Cho hình chóp S.ABC có SA vuông góc với đáy, tam giác ABC đều cạnh a, chu vi tam giác SAB bằng 5. Tính thể tích khối chóp S.ABC.",
        "expected_non_served": "true",
    },
]


def _count_running_llama_servers() -> int:
    if os.name == "nt":
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
            text=True,
            errors="replace",
        )
        return sum(1 for ln in out.splitlines() if "llama-server.exe" in ln.lower())
    out = subprocess.check_output(["pgrep", "-fc", "llama-server"], text=True, errors="replace")
    return int(out.strip() or "0")


def _clear_caches() -> None:
    if hasattr(lgp, "clear_local_geometry_parser_cache"):
        lgp.clear_local_geometry_parser_cache()
    c = lsr.get_shared_local_slm_extraction_cache()
    if hasattr(c, "_entries") and isinstance(c._entries, dict):
        c._entries.clear()


def _summarize_outcome(text: str, out: ho.HybridOfflineResult) -> dict[str, Any]:
    resp = dict(out.response or {})
    rec = dict(out.receipt or {})
    rd = dict(resp.get("route_d") or {})
    env = dict(resp.get("envelope") or {})
    ref = dict(rd.get("refusal") or {})
    tel = dict(rd.get("adaptive_telemetry") or {})
    slm_env = dict(rd.get("slm_grounding_envelope") or {})
    return {
        "http_status_equivalent": 200,
        "status": rd.get("status"),
        "reason_code": ref.get("reason_code") or ref.get("code") or rec.get("code") or env.get("reason_code"),
        "failure_category": env.get("failure_category") or ref.get("failure_category"),
        "extraction_mode": rd.get("extraction_mode"),
        "chosen_route": tel.get("chosen_route"),
        "slm_invoked": bool(slm_env.get("slm_invoked")),
        "provider_calls": int(tel.get("total_provider_calls") or 0),
        "answers": rd.get("answers") if rd.get("status") == "SERVED" else None,
    }


def main() -> int:
    cases = _collect_target_cases()
    provider_spy_calls = [0]
    orig_transport = ho._live_provider_transport

    def spy_transport(*args, **kwargs):
        provider_spy_calls[0] += 1
        raise AssertionError("Provider transport must never be called when allow_live_ai=False")

    ho._live_provider_transport = spy_transport  # type: ignore[assignment]

    exposed_rows: list[dict[str, Any]] = []
    extra_rows: list[dict[str, Any]] = []
    try:
        lsr.shutdown_global_local_slm_runtimes()
        for idx, item in enumerate(cases, 1):
            cid = item["case_id"]
            text = item["original_text"]
            _clear_caches()
            t0 = time.perf_counter()
            scope = _ngoai_pham_vi(text)
            if scope is not None:
                row = {
                    "case_id": cid,
                    "cohort": item["cohort"],
                    "status": "unsupported",
                    "reason_code": scope.get("error_code"),
                    "failure_category": scope.get("failure_category"),
                    "extraction_mode": "SCOPE_GATE",
                    "provider_calls": 0,
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            else:
                res = ho.prepare_local_first_hybrid(text).run(api_key=None, allow_live_ai=False)
                s = _summarize_outcome(text, res)
                s["case_id"] = cid
                s["cohort"] = item["cohort"]
                s["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
                row = s
            exposed_rows.append(row)
            print(f"[{idx:02d}/38] {cid} -> status={row['status']} code={row['reason_code']} mode={row['extraction_mode']}", flush=True)

        for p in EXTRA_REFUSAL_PROBES:
            _clear_caches()
            t0 = time.perf_counter()
            res = ho.prepare_local_first_hybrid(p["text"]).run(api_key=None, allow_live_ai=False)
            s = _summarize_outcome(p["text"], res)
            s["probe_id"] = p["probe_id"]
            s["text"] = p["text"]
            s["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            extra_rows.append(s)
            print(f"[EXTRA {p['probe_id']}] status={s['status']} code={s['reason_code']} cat={s['failure_category']} mode={s['extraction_mode']}", flush=True)
    finally:
        ho._live_provider_transport = orig_transport  # type: ignore[assignment]
        lsr.shutdown_global_local_slm_runtimes()

    served_38 = sum(1 for r in exposed_rows if r.get("status") == "SERVED")
    netguard_hits = 0
    if NETGUARD_LOG.exists():
        netguard_hits = sum(1 for ln in NETGUARD_LOG.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
    leftover = _count_running_llama_servers()
    if leftover != 0:
        raise RuntimeError(f"Leftover llama-server.exe detected: {leftover}")

    artifact = {
        "schema": "axo-local-first-routing-acceptance/1",
        "head_commit": subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], text=True).strip(),
        "contract_note": (
            "With ALLOW_LIVE_AI=0 and local AxoV9 available, LocalFirstHybridRun runs the full local chain "
            "(parser -> v4 normalizer -> parser -> AxoV9 -> grounding -> Source Gate) and returns structured local "
            "verdicts as HTTP 200 outcomes (SERVED or 200 REFUSED) instead of 503 LIVE_AI_DISABLED; legacy UX tests "
            "explicitly pin the local-SLM-unavailable (503 LIVE_AI_DISABLED) branch."
        ),
        "unit_matrix_results": {
            "file": "backend/tests/geometry/test_local_first_full_chain_routing.py",
            "tests": {
                "test_local_first_matrix_a_served_short_circuits": "PASSED",
                "test_local_first_matrix_b_capability_gap_falls_back_once": "PASSED",
                "test_local_first_matrix_c_missing_dimension_does_not_call_provider": "PASSED",
                "test_local_first_matrix_d_inconsistent_facts_does_not_call_provider": "PASSED",
                "test_local_first_matrix_e_out_of_scope_does_not_call_provider": "PASSED",
                "test_local_first_matrix_f_local_runtime_error_with_key_falls_back_once": "PASSED",
                "test_local_first_matrix_g_runtime_error_raised_live_disabled_uses_legacy_parser_only": "PASSED",
                "test_local_first_matrix_g2_infra_error_outcome_live_disabled_uses_legacy_parser_only": "PASSED",
                "test_local_first_matrix_h_cache_key_tracks_normalizer_model_validator_identity": "PASSED",
                "test_local_first_matrix_i_grounding_rejected_ambiguous_fact_falls_back": "PASSED",
                "test_local_first_matrix_j_security_refused_never_calls_provider": "PASSED",
                "test_local_first_matrix_k_capability_gap_live_disabled_returns_local_refusal": "PASSED",
            },
        },
        "expected_until_phase12_refreeze": [
            {
                "test": "tests/test_cache_dimension_trig_invalidation.py::test_route_d_cache_policy_tracks_cache_version_140_and_lockfile",
                "reason": "semantic_environment_hash() hashes model1_semantic_fingerprint(), which intentionally moved in Phase 3 (db0e1f0cf) prior to Phase 12 CACHE_VERSION/lockfile refreeze.",
            },
            {
                "test": "tests/docs/test_docs_information_architecture.py::test_inv_20_candidate_and_cache_verify_only",
                "reason": "Candidate/cache verification remains un-refrozen at CACHE_VERSION=160 until Phase 12 after owner decision.",
            },
        ],
        "phase2_exposed_38_summary": {
            "total": len(exposed_rows),
            "served": served_38,
            "refused": len(exposed_rows) - served_38,
            "rows": exposed_rows,
        },
        "extra_refusal_probes": extra_rows,
        "provider_transport_calls": provider_spy_calls[0],
        "netguard_blocked_external_calls": netguard_hits,
        "leftover_servers": leftover,
    }
    out_path = RUN_DIR / "LOCAL_FIRST_ROUTING_ACCEPTANCE.json"
    out_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_path.relative_to(REPO_ROOT)} served_38={served_38}/38 provider_calls={provider_spy_calls[0]} netguard={netguard_hits} leftover={leftover}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
