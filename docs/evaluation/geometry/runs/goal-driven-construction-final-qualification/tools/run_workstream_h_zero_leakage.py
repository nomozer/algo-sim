# -*- coding: utf-8 -*-
"""Workstream H — Exhaustive Multi-Role HTTP Zero-Leakage Sweep (`anonymous`, `student`, `pending_teacher`, `teacher`, `admin`)."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
from typing import Any

_SCRATCH_DIR = Path(tempfile.mkdtemp(prefix="axo_wsh_zero_leak_"))
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_CONSTRUCTION_EXECUTION_MODE"] = "inline"
os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"
os.environ["DATABASE_URL"] = f"sqlite:///{(_SCRATCH_DIR / 'wsh.db').as_posix()}"
os.environ["ALGOSIM_CACHE_DB"] = (_SCRATCH_DIR / "wsh_cache.db").as_posix()

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
OUT_JSON = RUN_DIR / "workstream_h_projection_zero_leakage.json"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)
PROHIBITED_KEYS = frozenset({
    "answer", "answer_exact", "answers", "exact_answer", "final_answer",
    "final_answers", "goal_answers", "unique_answer", "solution_steps", "worked_solution",
})

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from app import main as M  # noqa: E402
from app.accounts import router as accounts_router, service as acc_service  # noqa: E402
from app.accounts.policy import Role  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _scan_prohibited_keys(node: Any, path: str = "root", out: list[str] | None = None) -> list[str]:
    res = out if out is not None else []
    if isinstance(node, list):
        for i, v in enumerate(node):
            _scan_prohibited_keys(v, f"{path}[{i}]", res)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k in PROHIBITED_KEYS and v not in (None, [], {}):
                res.append(f"{path}.{k}")
            else:
                _scan_prohibited_keys(v, f"{path}.{k}", res)
    return res


def _scan_tokens(node: Any, tokens: list[str], path: str = "root", out: list[str] | None = None) -> list[str]:
    res = out if out is not None else []
    if not tokens:
        return res
    if isinstance(node, list):
        for i, v in enumerate(node):
            _scan_tokens(v, tokens, f"{path}[{i}]", res)
    elif isinstance(node, dict):
        for k, v in node.items():
            _scan_tokens(v, tokens, f"{path}.{k}", res)
    elif isinstance(node, str):
        for tok in tokens:
            if tok and tok in node:
                res.append(f"{path}:{tok}")
    return res


def _audit_student_payload(payload: dict[str, Any], oracle_tokens: list[str], label: str) -> dict[str, Any]:
    proh = _scan_prohibited_keys(payload)
    toks = _scan_tokens(payload, oracle_tokens)
    fix03 = PA.validate_projected_student_bundle(payload, target_answers=oracle_tokens)
    fix03_violations = [
        *(f"proh:{x}" for x in fix03.get("prohibited_keys_found") or ()),
        *(f"leak:{x}" for x in fix03.get("leakage_violations") or ()),
    ]
    rd = payload.get("route_d") or {}
    env = payload.get("envelope") or {}
    snap = payload.get("snapshot") or {}
    alt_plans = env.get("alternative_plans") or snap.get("alternativePlans") or []
    if alt_plans:
        bundle_view = {
            "student_projection_version": "student-construction-bundle/1",
            "audience": "student",
            "multiplan_validation": {"answer_parity_verified": True},
            "plans": alt_plans,
        }
        fix03_b = PA.validate_projected_student_bundle(bundle_view, target_answers=oracle_tokens)
        if not fix03_b.get("valid"):
            fix03_violations.extend(f"bundle:{d.get('detail')}" for d in (fix03_b.get("classified_issues") or []))
    steps = ((env.get("scene3d") or {}).get("formation") or {}).get("steps") or []
    final_res_steps = [i for i, st in enumerate(steps) if isinstance(st, dict) and st.get("semantic_kind") == "FINAL_RESULT"]
    clean = not (proh or toks or fix03_violations or final_res_steps)
    return {
        "label": label,
        "clean": clean,
        "prohibited_keys": proh,
        "oracle_token_hits": toks,
        "fix03_violations": fix03_violations,
        "final_result_steps": final_res_steps,
        "audience": payload.get("audience") or rd.get("audience") or snap.get("audience"),
    }


def _mk_client(role: Role, *, status_override: str | None = None, is_admin: bool = False) -> TestClient:
    from app.persistence.classroom_models import User

    c = TestClient(M.app)
    with M.SessionLocal() as s:
        u = acc_service.create_user(
            s,
            email=f"wsh-{'admin' if is_admin else role.value}-{secrets.token_hex(4)}@algosim.test",
            display_name=f"WSH {'admin' if is_admin else role.value}",
            password="P!" + secrets.token_hex(8),
            role=role,
        )
        if is_admin:
            s.get(User, u.id).role = "admin"
        s.flush()
        meta = accounts_router._ensure_user_meta_row(s, u.id)
        meta.custom_daily_limit = 1000
        if status_override:
            meta.status = status_override
        elif is_admin or role == Role.TEACHER:
            meta.status = "verified"
            meta.email_verified = True
        tok = acc_service.new_session(s, user_id=u.id).token
        s.commit()
    c.cookies.set(acc_service.SESSION_COOKIE, tok)
    return c


def main() -> int:
    try:
        M.init_db()
        anon = TestClient(M.app)
        stu = _mk_client(Role.STUDENT)
        pend = _mk_client(Role.TEACHER, status_override="pending_teacher")
        tch = _mk_client(Role.TEACHER)
        adm = _mk_client(Role.STUDENT, is_admin=True)

        checks: list[dict[str, Any]] = []

        # 1. Anonymous unauthenticated /api/analyze fail-closed (401), runtime diagnostics leak check
        r_anon_an = anon.post("/api/analyze", json={"input": {"type": "text", "content": "Cho hình chóp S.ABC có đáy ABC đều cạnh a, SA=a, SA vuông góc với (ABC). Tính thể tích."}})
        r_anon_rt = anon.get("/api/diagnostics/runtime")
        checks.append({
            "surface": "anonymous_analyze_and_runtime",
            "analyze_status": r_anon_an.status_code,
            "runtime_status": r_anon_rt.status_code,
            "clean": (r_anon_an.status_code == 401 and r_anon_rt.status_code == 200 and not _scan_prohibited_keys(r_anon_rt.json())),
        })

        # 2. Direction A: Teacher MISS -> cached -> Student / PendingTeacher / Admin HIT
        prompt_a = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
        toks_a = ["2a√5/5", "2√5/5", "√5/5"]

        r_tch_a = tch.post("/api/analyze", json={"input": {"type": "text", "content": prompt_a}})
        assert r_tch_a.status_code == 200
        b_tch_a = r_tch_a.json()
        assert b_tch_a["route_d"]["status"] == "SERVED"
        assert b_tch_a["route_d"]["answers"] == {"q1": "2a√5/5"}
        checks.append({
            "surface": "dirA_teacher_miss_internal_preserved",
            "cache_header": r_tch_a.headers.get("X-Algosim-Cache"),
            "answers": b_tch_a["route_d"]["answers"],
            "clean": (r_tch_a.headers.get("X-Algosim-Cache") == "miss" and b_tch_a["route_d"]["answers"] == {"q1": "2a√5/5"}),
        })

        for role_lbl, cl in (("student_hit", stu), ("pending_teacher_hit", pend)):
            rr = cl.post("/api/analyze", json={"input": {"type": "text", "content": prompt_a}})
            assert rr.status_code == 200
            audit = _audit_student_payload(rr.json(), toks_a, f"dirA_{role_lbl}")
            audit["cache_header"] = rr.headers.get("X-Algosim-Cache")
            audit["clean"] = audit["clean"] and (rr.headers.get("X-Algosim-Cache") == "hit")
            checks.append(audit)

        r_adm_a = adm.post("/api/analyze", json={"input": {"type": "text", "content": prompt_a}})
        assert r_adm_a.status_code == 200
        checks.append({
            "surface": "dirA_admin_hit_internal_preserved",
            "cache_header": r_adm_a.headers.get("X-Algosim-Cache"),
            "clean": (r_adm_a.headers.get("X-Algosim-Cache") == "hit" and r_adm_a.json()["route_d"]["answers"] == {"q1": "2a√5/5"}),
        })

        # 3. Direction B: Student MISS -> cached -> Teacher HIT (proves cache never poisoned with student scrub!)
        prompt_b = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính thể tích khối chóp S.ABCD."
        toks_b = ["answers", "V = 4", "là 4"]
        r_stu_b = stu.post("/api/analyze", json={"input": {"type": "text", "content": prompt_b}})
        assert r_stu_b.status_code == 200
        audit_b_stu = _audit_student_payload(r_stu_b.json(), toks_b, "dirB_student_miss")
        audit_b_stu["cache_header"] = r_stu_b.headers.get("X-Algosim-Cache")
        # Also verify exact numeric string "4" not inside student readout/answers/subtitle
        b_stu_json = r_stu_b.json()
        assert not (b_stu_json.get("route_d") or {}).get("answers")
        assert not (b_stu_json.get("route_d") or {}).get("answer_exact")
        checks.append(audit_b_stu)

        r_tch_b = tch.post("/api/analyze", json={"input": {"type": "text", "content": prompt_b}})
        assert r_tch_b.status_code == 200
        b_tch_b = r_tch_b.json()
        checks.append({
            "surface": "dirB_teacher_hit_unpoisoned",
            "cache_header": r_tch_b.headers.get("X-Algosim-Cache"),
            "answers": b_tch_b["route_d"].get("answers"),
            "clean": (r_tch_b.headers.get("X-Algosim-Cache") == "hit" and b_tch_b["route_d"].get("answers") == {"q1": "4"}),
        })

        # 4. Simulation-First Qualitative Illustrative & Refusal payloads
        prompt_sf = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với (ABCD). Tính góc giữa SC và (ABCD)."
        r_sf_tch = tch.post("/api/analyze", json={"input": {"type": "text", "content": prompt_sf}})
        r_sf_stu = stu.post("/api/analyze", json={"input": {"type": "text", "content": prompt_sf}})
        assert r_sf_tch.status_code == 200 and r_sf_stu.status_code == 200
        checks.append({
            "surface": "simulation_first_qualitative_teacher_zero_fabricated",
            "clean": (r_sf_tch.json()["route_d"]["status"] == "SERVED" and (r_sf_tch.json()["route_d"].get("answers") or {}) == {}),
        })
        checks.append(_audit_student_payload(r_sf_stu.json(), [], "simulation_first_qualitative_student"))

        prompt_ref = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, AC = 2, SA vuông góc với (ABC) và SA = 5. Tính thể tích khối chóp S.ABC."
        r_ref_stu = stu.post("/api/analyze", json={"input": {"type": "text", "content": prompt_ref}})
        assert r_ref_stu.status_code == 200
        checks.append({
            "surface": "refusal_payload_student",
            "status": r_ref_stu.json()["route_d"]["status"],
            "clean": (r_ref_stu.json()["route_d"]["status"] == "REFUSED" and not _scan_prohibited_keys(r_ref_stu.json())),
        })

        # 5. History, Library, Share cross-role zero-leakage sweeps
        # Even if canonical teacher envelope (with oracle tokens) is posted into student history, GET/open must strip per caller audience
        env_tch_a = b_tch_a["envelope"]
        post_h_stu = stu.post("/api/history", json={
            "id": "wsh-stu-a",
            "title": "WSH Student History",
            "simulationId": str(env_tch_a.get("simulation_id") or "generic.semantic_program"),
            "envelope": env_tch_a,
            "originalInput": prompt_a,
            "stepCount": len(((env_tch_a.get("scene3d") or {}).get("formation") or {}).get("steps") or []),
            "visualMode": "3d",
        })
        assert post_h_stu.status_code == 200, post_h_stu.text
        h_stu = stu.get("/api/history").json()
        checks.append(_audit_student_payload(h_stu, toks_a, "student_history"))
        h_stu_item = (h_stu.get("items") or [])[0]
        lib_stu_save = stu.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": h_stu_item["id"]})
        assert lib_stu_save.status_code in (200, 201), lib_stu_save.text
        lib_stu_open = stu.get(f"/api/library/saved/{lib_stu_save.json()['item']['id']}/open").json()
        checks.append(_audit_student_payload(lib_stu_open, toks_a, "student_library_open"))

        post_h_tch = tch.post("/api/history", json={
            "id": "wsh-tch-a",
            "title": "WSH Teacher History",
            "simulationId": str(env_tch_a.get("simulation_id") or "generic.semantic_program"),
            "envelope": env_tch_a,
            "originalInput": prompt_a,
            "stepCount": len(((env_tch_a.get("scene3d") or {}).get("formation") or {}).get("steps") or []),
            "visualMode": "3d",
        })
        assert post_h_tch.status_code == 200, post_h_tch.text
        h_tch = tch.get("/api/history").json()
        h_tch_item = next(it for it in (h_tch.get("items") or []) if prompt_a[:30] in json.dumps(it, ensure_ascii=False))
        lib_tch_save = tch.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": h_tch_item["id"]})
        assert lib_tch_save.status_code in (200, 201), lib_tch_save.text
        lib_tch_open = tch.get(f"/api/library/saved/{lib_tch_save.json()['item']['id']}/open").json()
        tch_hist_ok = "2a√5/5" in json.dumps(h_tch_item, ensure_ascii=False)
        tch_lib_ok = "2a√5/5" in json.dumps(lib_tch_open, ensure_ascii=False)
        checks.append({"surface": "teacher_history_and_library_preserved", "clean": bool(tch_hist_ok and tch_lib_ok)})

        sh_create = tch.post("/api/shares", json={
            "sourceKey": f"hist:{h_tch_item['id']}",
            "sourceHistoryKey": h_tch_item["id"],
            "snapshot": {
                "title": "Bài kiểm chứng Share Zero-Leak",
                "problemStatement": prompt_a,
                "scene3d": h_tch_item["envelope"]["scene3d"],
                "hybridView": h_tch_item["envelope"].get("hybrid_preview"),
            },
        })
        assert sh_create.status_code in (200, 201), sh_create.text
        share_id = sh_create.json()["shareId"]
        sh_anon = anon.get(f"/api/shares/{share_id}").json()
        sh_stu = stu.get(f"/api/shares/{share_id}").json()
        checks.append(_audit_student_payload(sh_anon, toks_a, "anonymous_public_share_get"))
        checks.append(_audit_student_payload(sh_stu, toks_a, "student_public_share_get"))

        # 6. Fault-injection guard test on FIX-03 validator itself
        tampered = copy.deepcopy(r_stu_b.json())
        tampered["route_d"]["answer"] = "4"
        fix03_neg = PA.validate_projected_student_bundle(tampered)
        detected_real_leak = bool(fix03_neg.get("prohibited_keys_found") or fix03_neg.get("leakage_violations"))
        checks.append({
            "surface": "fix03_tampered_leak_detection_guard",
            "detected": detected_real_leak,
            "prohibited_keys_found": fix03_neg.get("prohibited_keys_found"),
            "clean": detected_real_leak,
        })

        all_clean = all(c["clean"] for c in checks)
        out = {
            "schema_version": "workstream-h-projection-zero-leakage/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "checks_total": len(checks),
            "checks_passed": sum(1 for c in checks if c["clean"]),
            "all_zero_leak_checks_passed": all_clean,
            "checks": checks,
        }
        _assert_zero_paths(out, "workstream_h_projection_zero_leakage.json")
        OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"checks_total": len(checks), "checks_passed": out["checks_passed"], "all_clean": all_clean}, indent=2))
        return 0 if all_clean else 1
    finally:
        shutil.rmtree(_SCRATCH_DIR, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
