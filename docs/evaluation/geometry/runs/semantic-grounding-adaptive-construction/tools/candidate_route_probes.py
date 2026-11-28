# -*- coding: utf-8 -*-
"""Phase 12 companion probes (evaluation tooling): image/scan, usage ledger and admin readiness under the source default
(`HYBRID_ROUTE_MODE=live`) and under the candidate configuration, each in its own process with a throwaway SQLite DB,
`ALLOW_LIVE_AI=0`, no Gemini key and the run's netguard first on PYTHONPATH.

usage: python candidate_route_probes.py --env-file CANDIDATE_CONFIGURATION.env --out OUT.json
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parents[5] / "backend"
PARSER_SERVED = "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
PARSER_SERVED_2 = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
MISSING_DIM = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD."


def child() -> int:
    """Runs inside the configured process."""
    from fastapi.testclient import TestClient
    from PIL import Image

    from app import main as M

    out: dict = {"route_mode": os.environ.get("HYBRID_ROUTE_MODE"), "route_d_cache_policy": M.ROUTE_D_CACHE_POLICY}
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), "white").save(buf, format="PNG")
    png = base64.b64encode(buf.getvalue()).decode()

    def post(c, path, payload):
        r = c.post(path, json=payload)
        try:
            b = r.json()
        except ValueError:
            b = {}
        rd = b.get("route_d") or {}
        return {"status": r.status_code, "route_d_status": rd.get("status"),
                "reason_code": (rd.get("refusal") or {}).get("code") or b.get("reason_code") or b.get("error_code"),
                "failure_category": b.get("failure_category"),
                "dynamic_attached": bool((b.get("envelope") or {}).get("alternative_plans"))}

    with TestClient(M.app, raise_server_exceptions=False) as guest:  # no cookie: a fresh guest (trial limit applies)
        out["image_extract_guest"] = post(guest, "/api/image/extract", {"content": png, "mime_type": "image/png"})
    with TestClient(M.app, raise_server_exceptions=False) as guest:
        out["ledger_guest"] = [
            post(guest, "/api/analyze", {"input": {"type": "text", "content": MISSING_DIM}}),      # no session yet ⇒ 401 + cookie
            post(guest, "/api/analyze", {"input": {"type": "text", "content": MISSING_DIM}}),      # refused ⇒ refunded
            post(guest, "/api/analyze", {"input": {"type": "text", "content": PARSER_SERVED}}),    # served ⇒ charged
            post(guest, "/api/analyze", {"input": {"type": "text", "content": PARSER_SERVED_2}}),  # trial exhausted
        ]
    with TestClient(M.app, raise_server_exceptions=False) as student:
        reg = student.post("/api/auth/register", json={"email": "probe.student@student.local", "displayName": "Probe Student",
                                                        "password": "".join(["Mat", "Khau", "!2026x"])})
        out["student_register"] = reg.status_code
        out["image_extract_student"] = post(student, "/api/image/extract", {"content": png, "mime_type": "image/png"})
        out["student_analyze_served"] = post(student, "/api/analyze", {"input": {"type": "text", "content": PARSER_SERVED_2}})
    with TestClient(M.app, raise_server_exceptions=False) as admin:
        r = admin.post("/api/auth/login", json={"identifier": "admin", "password": os.environ["ADMIN_PASSWORD"]})
        out["admin_login"] = r.status_code
        out["admin_overview"] = admin.get("/api/admin/overview").status_code
        out["admin_image_extract"] = post(admin, "/api/image/extract", {"content": png, "mime_type": "image/png"})
    print("PROBE_JSON=" + json.dumps(out, ensure_ascii=False))
    return 0


def run_config(label: str, env_over: dict[str, str]) -> dict:
    work = Path(tempfile.mkdtemp(prefix=f"p12-probe-{label}-", dir=os.environ.get("LFCA_WORKDIR") or None))
    netlog = work / "netguard.jsonl"
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GEMINI", "HYBRID_", "AXO_", "LOCAL_SLM", "ALLOW_LIVE"))}
    env.update({
        "PYTHONPATH": os.pathsep.join([str(HERE / "netguard"), str(BACKEND)]), "PYTHONIOENCODING": "utf-8",
        "DATABASE_URL": f"sqlite:///{(work / 'probe.db').as_posix()}", "GEMINI_API_KEY": "", "ALLOW_LIVE_AI": "0",
        "AXO_NETGUARD_LOG": str(netlog), "ADMIN_USERNAME": "admin", "ADMIN_EMAIL": "probe-admin@example.invalid",
        "ADMIN_PASSWORD": "Probe-" + hashlib.sha256(label.encode()).hexdigest()[:16],
    })
    env.update(env_over)
    r = subprocess.run([sys.executable, "scripts/manage_admin.py", "--database-url", env["DATABASE_URL"], "--apply",
                        "--create-if-missing", "--no-dotenv", "--json"], cwd=BACKEND, env=env, capture_output=True,
                       text=True, encoding="utf-8", timeout=120)
    check = subprocess.run([sys.executable, "scripts/manage_admin.py", "--database-url", env["DATABASE_URL"], "--check",
                            "--no-dotenv", "--json"], cwd=BACKEND, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child"], cwd=BACKEND, env=env,
                       capture_output=True, text=True, encoding="utf-8", timeout=900)
    line = next((x for x in p.stdout.splitlines() if x.startswith("PROBE_JSON=")), None)
    res = json.loads(line[len("PROBE_JSON="):]) if line else {"error": p.stderr[-1500:]}
    res["admin_bootstrap_exit"] = r.returncode
    res["admin_check_exit"] = check.returncode
    res["netguard_blocked_attempts"] = len(netlog.read_text(encoding="utf-8").splitlines()) if netlog.exists() else 0
    return res


def main() -> int:
    if "--child" in sys.argv:
        return child()
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cand: dict[str, str] = {}
    for line in Path(a.env_file).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            k, v = line.split("=", 1); cand[k.strip()] = v.strip()
    out = {"schema": "axo-phase12-candidate-route-probes/1", "external_ai_calls_allowed": 0,
           "source_default_live": run_config("live", {"HYBRID_ROUTE_MODE": "live"}),
           "candidate": run_config("candidate", cand)}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
