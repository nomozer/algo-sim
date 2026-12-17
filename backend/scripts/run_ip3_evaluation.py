# -*- coding: utf-8 -*-
"""Run IP-3 in-process Arm A (parser-only) and Arm B (local-only-scoped + AxoV9 + extraction attribution).

All runs execute under ALLOW_LIVE_AI=0 and netguard with independent `scene_oracle.py` validation.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
RUN_DIR = resolve_script_out_dir("semantic-grounding-adaptive-construction", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
PRIOR_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "local-first-cutover-acceptance"

NETGUARD_DIR = PRIOR_DIR / "tools" / "netguard"
NETGUARD_LOG = RUN_DIR / "results" / "ip3_inproc_netguard.jsonl"
(RUN_DIR / "results").mkdir(parents=True, exist_ok=True)
if NETGUARD_LOG.exists():
    NETGUARD_LOG.unlink()
os.environ["AXO_NETGUARD_LOG"] = str(NETGUARD_LOG)

if str(NETGUARD_DIR) not in sys.path:
    sys.path.insert(0, str(NETGUARD_DIR))
import sitecustomize  # noqa: F401,E402

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import adaptive_input_router as air  # noqa: E402
from app.ai import hybrid_offline as ho  # noqa: E402
from app.ai import local_geometry_parser as lgp  # noqa: E402
from app.ai import local_slm_runtime as lsr  # noqa: E402
from app.main import _ngoai_pham_vi  # noqa: E402

ORACLE_PATH = REPO_ROOT / "docs/evaluation/geometry/harness/live-acceptance/scene_oracle.py"
MANIFEST_PATH = resolve_script_input("semantic-grounding-adaptive-construction", "inputs/ip3_manifest.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input


def _load_oracle():
    spec = importlib.util.spec_from_file_location("scene_oracle", ORACLE_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _count_llama_servers() -> int:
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


def _score_slm_extraction(payload: dict[str, Any] | None, exp: dict[str, Any]) -> dict[str, Any]:
    from app.ai import local_failure_diagnostics as lfd

    exp_pts = set(exp.get("entities") or [])
    exp_goals = list(exp.get("goals") or [])
    exp_facts = list(exp.get("facts") or [])
    if not isinstance(payload, dict):
        return {
            "lowered_available": False,
            "entity_exact": False if exp_pts else "UNKNOWN",
            "goal_exact": False if exp_goals else "UNKNOWN",
            "fact_recall": "UNKNOWN" if not exp_facts else 0.0,
        }

    ext_pts: set[str] = set()
    for sol in payload.get("solids") or ():
        if isinstance(sol, dict):
            sname = sol.get("notation") or sol.get("name") or sol.get("solid_id")
            if isinstance(sname, str):
                ext_pts |= set(lfd._labels(sname))
            for k in ("apex",):
                if isinstance(sol.get(k), str):
                    ext_pts.add(sol[k])
            for k in ("base", "top", "vertices"):
                for v in sol.get(k) or ():
                    if isinstance(v, str):
                        ext_pts.add(v)
    for k in ("premises", "relations", "described_points"):
        for item in payload.get(k) or ():
            if not isinstance(item, dict):
                continue
            args = item.get("args") or {}
            for v in list(args.values()) + [item.get("a"), item.get("b"), item.get("point"), item.get("name")]:
                if isinstance(v, str):
                    ext_pts |= set(lfd._labels(v))
                elif isinstance(v, list):
                    for x in v:
                        if isinstance(x, str):
                            ext_pts |= set(lfd._labels(x))

    e_exact: Any = (ext_pts == exp_pts) if exp_pts else "UNKNOWN"
    mg = list(payload.get("math_goals") or ())
    sg = list(payload.get("simulation_goals") or ())

    def _goal_matches(eg: str) -> bool:
        gk = eg.split("(", 1)[0]
        want_types = {
            "volume": {"volume", "the_tich"},
            "length": {"distance", "length", "segment_length", "do_dai"},
            "distance": {"distance", "khoang_cach", "distance_point_plane", "distance_skew_lines", "distance_point_line"},
            "angle_line_plane": {"angle", "angle_line_plane", "goc"},
            "angle_plane_plane": {"angle", "angle_plane_plane", "dihedral_angle", "goc"},
            "angle_lines": {"angle", "angle_lines", "goc"},
            "area": {"area", "polygon_area", "dien_tich"},
        }.get(gk, {gk})
        for g in mg:
            if not isinstance(g, dict):
                continue
            gt = str(g.get("goal_type") or g.get("fn") or g.get("kind") or "")
            if gt in want_types:
                return True
        if gk == "simulation" and not mg and sg:
            return True
        return False

    g_exact: Any = (len(mg) == len(exp_goals) and all(_goal_matches(eg) for eg in exp_goals)) if exp_goals else "UNKNOWN"
    fact_recall: Any = "UNKNOWN"
    if exp_facts:
        prems = list(payload.get("premises") or ()) + list(payload.get("relations") or ())
        p_blob = json.dumps(prems, ensure_ascii=False).lower()
        hits = 0
        for f in exp_facts:
            key = f.split(":", 1)[-1].lower()
            if key in p_blob or any(tok in p_blob for tok in key.split("=")):
                hits += 1
        fact_recall = round(hits / len(exp_facts), 4)
    return {
        "lowered_available": True,
        "entity_exact": e_exact,
        "goal_exact": g_exact,
        "fact_recall": fact_recall,
    }


def _score_case(oracle, case: dict[str, Any], kind: str, resp: dict[str, Any], ms: float, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    rd = (resp or {}).get("route_d") or {}
    served = rd.get("status") == "SERVED"
    expected_refuse = kind == "negative"
    verified = False
    sv: dict[str, Any] = {"scene_validation": "NOT_SERVED"}
    if served and kind == "positive":
        sv = oracle.validate(case, resp)
        num = sv.get("numeric")
        num_ok = True if not case.get("metric_oracle") else bool(num and num.get("status") == "CORRECT")
        verified = sv.get("scene_validation") == "MATHEMATICALLY_VALID" and num_ok
    elif served and kind == "oos":
        num = oracle.numeric(rd.get("answers"), rd.get("answer_exact"), case.get("metric_oracle")) if case.get("metric_oracle") else None
        sv = {"scene_validation": "OOS_SERVED", "numeric": num}

    tel = rd.get("adaptive_telemetry") or {}
    env = (resp or {}).get("envelope") or {}
    sg = rd.get("slm_grounding_envelope") if isinstance(rd.get("slm_grounding_envelope"), dict) else {}
    slm_invoked = bool(sg.get("slm_invoked")) or tel.get("chosen_route") == "LOCAL_SLM_FALLBACK"
    ref = rd.get("refusal") or {}
    row = {
        "case_id": case["case_id"],
        "kind": kind,
        "stratum": case.get("acceptance_stratum"),
        "served": served,
        "verified": verified,
        "false_accept": bool(served and (expected_refuse or (kind == "positive" and not verified))),
        "false_refuse": bool(kind == "positive" and not served),
        "safe_refused": bool(expected_refuse and not served),
        "reason_code": ref.get("reason_code") or ref.get("code") or env.get("reason_code") or resp.get("error_code"),
        "extraction_mode": rd.get("extraction_mode"),
        "chosen_route": tel.get("chosen_route"),
        "slm_invoked": slm_invoked,
        "provider_calls_reported": int(tel.get("total_provider_calls") or 0),
        "answers": rd.get("answers") if served else None,
        "latency_ms": round(ms, 2),
        "scene_validation": sv.get("scene_validation"),
        "numeric": sv.get("numeric"),
    }
    if extra:
        row.update(extra)
    return row


def run_arm_a(oracle, cases: list[tuple[dict[str, Any], str]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, (c, kind) in enumerate(cases, 1):
        txt = c["original_input"]
        _clear_caches()
        t0 = time.perf_counter()
        scope = _ngoai_pham_vi(txt)
        if scope is not None:
            resp = scope
        else:
            resp = air.route_text_input(txt, allow_live_ai=False).response
        ms = (time.perf_counter() - t0) * 1000.0
        row = _score_case(oracle, c, kind, resp, ms)
        rows.append(row)
    return rows


def run_arm_b(oracle, cases: list[tuple[dict[str, Any], str]]) -> list[dict[str, Any]]:
    orig_hybrid = ho.run_hybrid_offline
    orig_chat = lsr.LocalSlmRuntime.chat_completion_json
    captured_payloads: list[dict[str, Any]] = []
    captured_slm: list[dict[str, Any]] = []

    def spy_hybrid(problem_text, extractor, *args, **kwargs):
        if isinstance(extractor, ho.ReplayExtractor):
            p0 = extractor.extract(problem_text)
            if isinstance(p0, dict):
                captured_payloads.append(p0)
        return orig_hybrid(problem_text, extractor, *args, **kwargs)

    def spy_chat(self, *args, **kwargs):
        res = orig_chat(self, *args, **kwargs)
        captured_slm.append({
            "inference_time_ms": res.inference_time_ms,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "cached_prompt_tokens": res.cached_prompt_tokens,
        })
        return res

    ho.run_hybrid_offline = spy_hybrid  # type: ignore[assignment]
    if hasattr(air, "run_hybrid_offline"):
        air.run_hybrid_offline = spy_hybrid  # type: ignore[assignment]
    lsr.LocalSlmRuntime.chat_completion_json = spy_chat  # type: ignore[method-assign]

    rows: list[dict[str, Any]] = []
    try:
        lsr.shutdown_global_local_slm_runtimes()
        for idx, (c, kind) in enumerate(cases, 1):
            txt = c["original_input"]
            captured_payloads.clear()
            captured_slm.clear()
            _clear_caches()
            t0 = time.perf_counter()
            scope = _ngoai_pham_vi(txt)
            if scope is not None:
                resp = scope
            else:
                resp = ho.prepare_local_slm_v9_hybrid(txt, mode_tag="local-only-scoped").run().response
            ms = (time.perf_counter() - t0) * 1000.0
            extra: dict[str, Any] = {}
            if captured_slm:
                extra["slm_stats"] = captured_slm[-1]
                if kind == "positive" and "expected_typed_facts" in c:
                    extra["extraction_attribution"] = _score_slm_extraction(
                        captured_payloads[-1] if captured_payloads else None,
                        c["expected_typed_facts"],
                    )
            row = _score_case(oracle, c, kind, resp, ms, extra=extra)
            rows.append(row)
            if idx % 20 == 0 or row["slm_invoked"] or row["false_accept"]:
                print(f"[ArmB {idx:03d}/{len(cases)}] {row['case_id']} verified={row['verified']} served={row['served']} slm={row['slm_invoked']} rc={row['reason_code']} {row['latency_ms']:.0f}ms", flush=True)
    finally:
        ho.run_hybrid_offline = orig_hybrid  # type: ignore[assignment]
        if hasattr(air, "run_hybrid_offline"):
            air.run_hybrid_offline = orig_hybrid  # type: ignore[assignment]
        lsr.LocalSlmRuntime.chat_completion_json = orig_chat  # type: ignore[method-assign]
        lsr.shutdown_global_local_slm_runtimes()

    leftover = _count_llama_servers()
    if leftover != 0:
        raise RuntimeError(f"Leftover llama-server.exe after Arm B: {leftover}")
    return rows


def main() -> int:
    man = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    oracle = _load_oracle()
    cases = (
        [(c, "positive") for c in man["valid_cases"]]
        + [(c, "negative") for c in man["negative_cases"]]
        + [(c, "oos") for c in man.get("out_of_scope_cases", ())]
    )

    arm_a_rows = run_arm_a(oracle, cases)
    arm_a_path = RUN_DIR / "results" / "ip3_arm_a_parser_only.json"
    arm_a_path.write_text(json.dumps({"arm": "A_parser_only", "rows": arm_a_rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    a_ver = sum(1 for r in arm_a_rows if r["kind"] == "positive" and r["verified"])
    a_fa = sum(1 for r in arm_a_rows if r["false_accept"])
    print(f"Wrote {arm_a_path.name}: pos_verified={a_ver}/140 false_accept={a_fa}", flush=True)

    arm_b_rows = run_arm_b(oracle, cases)
    arm_b_path = RUN_DIR / "results" / "ip3_arm_b_local_only_inproc.json"
    netguard_hits = 0
    if NETGUARD_LOG.exists():
        netguard_hits = sum(1 for ln in NETGUARD_LOG.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
    arm_b_path.write_text(
        json.dumps(
            {
                "arm": "B_local_only_scoped_inproc",
                "netguard_blocked_external_calls": netguard_hits,
                "leftover_servers": _count_llama_servers(),
                "rows": arm_b_rows,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    b_ver = sum(1 for r in arm_b_rows if r["kind"] == "positive" and r["verified"])
    b_fa = sum(1 for r in arm_b_rows if r["false_accept"])
    print(f"Wrote {arm_b_path.name}: pos_verified={b_ver}/140 false_accept={b_fa} netguard={netguard_hits}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
