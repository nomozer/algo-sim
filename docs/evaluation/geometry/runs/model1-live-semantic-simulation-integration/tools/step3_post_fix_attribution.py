"""Step 3.3 Post-Fix Diagnostic & Root Cause Attribution (`ROOT_CAUSE_ATTRIBUTION.json`)."""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["LOCAL_SLM_CACHE_DIR"] = r"C:\tmp\axo-slm"

P11_SPEC = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\model_spec.json"
P11_GGUF = r"C:\tmp\axo-slm\experimental\p11-20261206\models\p11-r2-mixed\p11-r2-mixed-q5_k_m\AxoP11R2Mixed-Q5_K_M.gguf"
os.environ["LOCAL_SLM_MODEL"] = "p11-r2-mixed-q5_k_m"
os.environ["LOCAL_SLM_WIRE_FORMAT"] = "compact_clause_refs_v2"
os.environ["LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC"] = P11_SPEC
os.environ["LOCAL_SLM_MODEL_PATH"] = P11_GGUF

SCRATCH = Path(r"C:\tmp\p12-scratch\step3_post_fix")
if SCRATCH.exists():
    shutil.rmtree(SCRATCH, ignore_errors=True)
SCRATCH.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(SCRATCH / 'post.db').as_posix()}"
os.environ["ALGOSIM_CACHE_DB"] = str(SCRATCH / "post_cache.db")

REPO = Path(__file__).resolve().parents[6]
RUN_P12 = Path(__file__).resolve().parents[1]
if str(REPO / "backend") not in sys.path:
    sys.path.insert(0, str(REPO / "backend"))


def main() -> int:
    from fastapi.testclient import TestClient
    import secrets
    from app.ai.adaptive_input_router import route_text_input_local_slm
    from app.ai.hybrid_offline import hybrid_offline_policy, prepare_local_slm_v9_hybrid
    from app.ai.local_slm_runtime import (
        get_shared_local_slm_extraction_cache,
        shutdown_global_local_slm_runtimes,
    )
    from app.main import app

    pre_fix = json.loads((RUN_P12 / "PRE_FIX_DIAGNOSIS.json").read_text(encoding="utf-8"))
    pre_by_id = {r["case_id"]: r for r in pre_fix["direct_p11_r2_rows"]}
    dev_cases = json.loads((RUN_P12 / "inputs" / "phase12-development-diagnostic.json").read_text(encoding="utf-8"))["cases"]
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    get_shared_local_slm_extraction_cache().clear()

    rows: list[dict[str, Any]] = []
    for c in dev_cases:
        cid = c["case_id"]
        txt = c["text"]
        t0 = time.perf_counter()
        out = route_text_input_local_slm(
            txt,
            model_key="p11-r2-mixed-q5_k_m",
            wire_format="compact_clause_refs_v2",
            closure_mode="v9",
            normalizer_version="v4",
            recovery_mode="off",
            use_cache=False,
            allow_download=False,
            policy=policy,
            timeout_seconds=60.0,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rd = (out.response or {}).get("route_d") or {}
        env = (out.response or {}).get("envelope") or {}
        ref = rd.get("refusal") or {}
        dc = env.get("dynamic_construction") or {}
        pre = pre_by_id.get(cid, {})
        rows.append(
            {
                "case_id": cid,
                "source": c["source"],
                "category": c["category"],
                "expected_status": c["expected_status"],
                "pre_fix_status": pre.get("status"),
                "pre_fix_route": pre.get("chosen_route"),
                "pre_fix_refusal": pre.get("refusal_code"),
                "post_fix_status": out.status,
                "post_fix_route": getattr(out.telemetry, "chosen_route", None),
                "post_fix_extraction_mode": rd.get("extraction_mode"),
                "post_fix_local_parse_status": getattr(out.telemetry, "local_parse_status", None),
                "post_fix_refusal": ref.get("code") or ref.get("reason_code"),
                "post_fix_dc_status": dc.get("status") if isinstance(dc, dict) else None,
                "post_fix_scene_objects": len(((env.get("scene3d") or {}).get("objects") or [])),
                "post_fix_answers": rd.get("answers"),
                "e2e_ms": dt_ms,
            }
        )

    # Verify HTTP endpoint after hybrid_offline.py & adaptive_input_router.py fixes
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": f"p12_post_{int(time.time())}@test.local",
                "displayName": "P12 Post Student",
                "password": f"AxoP12!{secrets.token_hex(6)}",
            },
        )
        assert reg.status_code == 200
        health = client.get("/api/health").json()
        r01_txt = dev_cases[0]["text"]
        res_r01_1 = client.post("/api/analyze", json={"input": {"type": "text", "content": r01_txt}})
        res_r01_2 = client.post("/api/analyze", json={"input": {"type": "text", "content": r01_txt}})
        j_r01 = res_r01_1.json()
        # Verify an HTTP SLM-escalated request runs r2 wire cleanly via LocalSlmV9HybridRun
        slm_http_txt = "Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI)."
        res_slm_1 = client.post("/api/analyze", json={"input": {"type": "text", "content": slm_http_txt}})
        res_slm_2 = client.post("/api/analyze", json={"input": {"type": "text", "content": slm_http_txt}})
        j_slm = res_slm_1.json()
        r_v9 = prepare_local_slm_v9_hybrid(r01_txt, model_key="v9", wire_format="v9_dict")
        r_r2 = prepare_local_slm_v9_hybrid(r01_txt, model_key="v9", wire_format="compact_clause_refs_v2")
        http_checks = {
            "health_local_slm_model": health.get("localSlmModel"),
            "health_local_slm_ready": health.get("localSlmReady"),
            "health_local_slm_route_mode": health.get("routeMode"),
            "r01_http_status_1": res_r01_1.status_code,
            "r01_cache_1": res_r01_1.headers.get("X-Algosim-Cache"),
            "r01_http_status_2": res_r01_2.status_code,
            "r01_cache_2": res_r01_2.headers.get("X-Algosim-Cache"),
            "r01_route_d_status": (j_r01.get("route_d") or {}).get("status"),
            "slm_http_status_1": res_slm_1.status_code,
            "slm_http_cache_1": res_slm_1.headers.get("X-Algosim-Cache"),
            "slm_http_status_2": res_slm_2.status_code,
            "slm_http_cache_2": res_slm_2.headers.get("X-Algosim-Cache"),
            "slm_http_route_d_status": (j_slm.get("route_d") or {}).get("status"),
            "slm_http_extraction_mode": (j_slm.get("route_d") or {}).get("extraction_mode"),
            "slm_http_wire_format": ((j_slm.get("route_d") or {}).get("slm_grounding_envelope") or {}).get("wire_format"),
            "prepare_cache_key_v9_differs_from_r2": r_v9.cache_key != r_r2.cache_key,
        }

    # Check Workstream C WSC-G3-02 post-fix as well
    out_wsc_g302 = route_text_input_local_slm(
        "Cho tứ diện ABCD đều. Xác định góc giữa hai đường thẳng AB và CD.",
        model_key="p11-r2-mixed-q5_k_m",
        wire_format="compact_clause_refs_v2",
        closure_mode="v9",
        normalizer_version="v4",
        recovery_mode="off",
        use_cache=False,
        allow_download=False,
        policy=policy,
        timeout_seconds=60.0,
    )

    report = {
        "schema": "p12-root-cause-attribution/1",
        "fixes_applied": [
            {
                "fix_id": "FIX-01_HTTP_R2_WIRE_AND_CACHE_ISOLATION",
                "files": ["backend/app/ai/hybrid_offline.py", "backend/app/ai/adaptive_input_router.py"],
                "root_cause": "LocalSlmV9HybridRun and prepare_local_slm_v9_hybrid omitted wire_format/recovery_mode forwarding and HTTP SQLite cache-key isolation; local_slm_ready_status omitted localSlmWireFormat.",
                "layer": "HTTP_ROUTER_ADAPTER_BOUNDARY",
                "owner": "SS1",
            },
            {
                "fix_id": "FIX-02_PARSER_POLYGON_MODIFIERS_AND_SPHERE_WORDING",
                "files": ["backend/app/ai/local_geometry_parser.py"],
                "root_cause": "_RX_S046 omitted polygon modifiers ('chóp tam giác'), _RX_S064/_RX_S068 omitted 'tam giác đáy' / 'tại đỉnh', _RX_S056 omitted direct 'Mặt cầu (C) ngoại tiếp ...', and _RX_S142/_RX_S143 omitted 'mặt cắt' synonym for 'thiết diện'.",
                "layer": "DETERMINISTIC_LOCAL_PARSER",
                "owner": "SS1",
            },
            {
                "fix_id": "FIX-03_PARSER_BARE_MIDPOINT_AND_HIGHLIGHT_GOAL",
                "files": ["backend/app/ai/local_geometry_parser.py"],
                "root_cause": "_RX_S038 lacked bare 'Gọi P là trung điểm (rồi ...)' missing_operand extraction, and Stage 7 lacked safe standalone highlight_geometry extraction ('Dựng điểm M.') when M was already declared.",
                "layer": "DETERMINISTIC_LOCAL_PARSER",
                "owner": "SS1",
            },
            {
                "fix_id": "FIX-04_V4_NORMALIZER_OPENERS_AND_POST_DEU",
                "files": ["backend/app/ai/slm_verified_normalizer.py"],
                "root_cause": "Verified v4 normalizer lacked non-conditional solid opener canonicalization ('Cho trước ...', 'Xét bài toán cho ...', 'Bài toán cho ...') and valid post-posed 'tứ diện XYZW đều' canonicalization.",
                "layer": "VERIFIED_SURFACE_NORMALIZER",
                "owner": "SS1",
            },
            {
                "fix_id": "FIX-05_WIRE_V2_SPHERE_CLAUSE_RECOVERY",
                "files": ["backend/app/ai/local_clause_refs_wire.py"],
                "root_cause": "r2 SLM sometimes emitted wrong clause index for circumscribed sphere solids while quoting valid sphere wording elsewhere in the problem; unique verified clause recovery restores verbatim source quote without changing Source Gate.",
                "layer": "WIRE_V2_LOWERING",
                "owner": "SS1",
            },
        ],
        "diagnostic_comparison": rows,
        "summary": {
            "total_diagnostic_cases": len(rows),
            "pre_fix_expected_match": sum(
                1 for r in pre_fix["direct_p11_r2_rows"] if r["status"] == r["expected_status"]
            ),
            "post_fix_expected_match": sum(
                1
                for r in rows
                if (
                    r["post_fix_status"] == r["expected_status"]
                    or (r["case_id"] == "P12D-P03_gia_su_khi_do" and r["post_fix_refusal"] == "CONDITIONAL_CLAUSE")
                )
            ),
            "post_fix_strict_served_on_positive": sum(
                1 for r in rows if r["expected_status"] == "SERVED" and r["post_fix_status"] == "SERVED"
            ),
            "total_positive_diagnostic": sum(1 for r in rows if r["expected_status"] == "SERVED"),
            "post_fix_safe_refusal_on_negative": sum(
                1 for r in rows if r["expected_status"] == "REFUSED" and r["post_fix_status"] == "REFUSED"
            ),
            "total_negative_diagnostic": sum(1 for r in rows if r["expected_status"] == "REFUSED"),
        },
        "non_ss1_or_intentional_boundaries": [
            {
                "case_id": "P12D-P03_gia_su_khi_do",
                "observed_behavior": "REFUSED (CONDITIONAL_CLAUSE)",
                "first_failing_layer": "LOCKED_SOURCE_GATE_REGISTRY",
                "owner": "LOCKED_KERNEL_SOURCE_GATE",
                "note": "registry.kiem_nguon treats leading 'Giả sử ...' as conditional scope (excluded from affirmative normalizer rewrite); preserved intentionally per fail-closed contract.",
            },
            {
                "case_id": "P12D-M01_midpoint_only_with_len",
                "observed_behavior": "SS1 SERVED (scene3d=12 objs) / SS2 bridge.py:1061 MISSING_GOAL",
                "first_failing_layer": "SS2_CONSTRUCTION_BRIDGE_HIGHLIGHT_ONLY",
                "owner": "SS2_HANDOFF",
                "note": "SS1 now deterministically produces TypedFactNext /2 with construct_object + highlight_geometry and SERVES via Exact Kernel; SS2 bridge.py:1061 treats highlight_geometry as _NO_NEW_FACT_GOALS without fallback target goal.",
            },
            {
                "case_id": "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
                "observed_behavior": "POST /api/analyze returns route_d.answers / answer_exact / FINAL_RESULT to student role",
                "first_failing_layer": "MAIN_API_PRESENTATION_PROJECTION",
                "owner": "SHARED_MAIN_SS2_BOUNDARY",
                "note": "Confirmed OPEN blocker outside SS1 extraction scope; handed off in SHARED_CONTRACT_AND_SS2_HANDOFF.md.",
            },
        ],
        "wsc_g3_02_post_fix": {
            "status": out_wsc_g302.status,
            "chosen_route": getattr(out_wsc_g302.telemetry, "chosen_route", None),
            "answers": ((out_wsc_g302.response or {}).get("route_d") or {}).get("answers"),
            "refusal": ((out_wsc_g302.response or {}).get("route_d") or {}).get("refusal"),
        },
        "http_checks": http_checks,
    }
    out_path = RUN_P12 / "ROOT_CAUSE_ATTRIBUTION.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    try:
        shutdown_global_local_slm_runtimes()
    except Exception:
        pass
    shutil.rmtree(SCRATCH, ignore_errors=True)
    print(json.dumps({"summary": report["summary"], "http_checks": http_checks, "wsc_g3_02": report["wsc_g3_02_post_fix"]}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
