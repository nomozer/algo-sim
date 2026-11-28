# -*- coding: utf-8 -*-
"""EXPOSED diagnostic (NOT a score): the 34 IP-3 positives Candidate 161 did not verify, re-run through the product's
deterministic local route (route_text_input_local_slm, v9 closure, normalizer v4) with Model 1 stubbed out, so the
result isolates what the Phase C grammar/normalizer changes recover WITHOUT Model 1. Also re-runs every IP-3 negative
and out-of-scope case the same way (no new wrong-served allowed). Scored with the independent scene_oracle.
Run production-runtime-default-cutover, Phase C. Writes results/phase_c_ip3_exposed_diagnostic.json.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
REPO = BACKEND.parent
PREV = REPO / "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction"
RUN = REPO / "docs/evaluation/geometry/runs/production-runtime-default-cutover"

from app.ai import local_slm_extractor as LSE  # noqa: E402
from app.ai.adaptive_input_router import route_text_input_local_slm  # noqa: E402

spec = importlib.util.spec_from_file_location("scene_oracle", REPO / "docs/evaluation/geometry/harness/live-acceptance/scene_oracle.py")
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)  # type: ignore[union-attr]


def _no_model1(*_a, **_k):
    raise RuntimeError("Model 1 stubbed out")


LSE.run_local_slm_extraction = _no_model1  # type: ignore[assignment]


def run(case: dict) -> dict:
    try:
        out = route_text_input_local_slm(case["original_input"], closure_mode=LSE.V9_CLOSURE_MODE, normalizer_version="v4",
                                         runtime=None, allow_download=False)
    except RuntimeError:
        return {"status": "MODEL1_REQUIRED", "served": False, "verified": False, "reason": "MODEL1_REQUIRED"}
    body = out.response or {}
    rd = body.get("route_d") or {}
    served = rd.get("status") == "SERVED"
    verified = False
    if served:
        sv = oracle.validate(case, body)
        num = sv.get("numeric")
        num_ok = True if not case.get("metric_oracle") else bool(num and num.get("status") == "CORRECT")
        verified = sv.get("scene_validation") == "MATHEMATICALLY_VALID" and num_ok
    return {"status": rd.get("status"), "served": served, "verified": verified, "answers": rd.get("answers"),
            "reason": (rd.get("refusal") or {}).get("code")}


def main() -> int:
    m = json.loads((PREV / "inputs/ip3_manifest.json").read_text(encoding="utf-8"))
    prev = {json.loads(l)["case_id"]: json.loads(l) for l in (PREV / "results/ip3_arm_c_rep1.json.rows.jsonl").open(encoding="utf-8")}
    unverified = [c for c in m["valid_cases"] if not prev[c["case_id"]]["verified"]]
    out_pos = {c["case_id"]: {"stratum": c.get("acceptance_stratum"), "prev_reason": prev[c["case_id"]]["reason_code"], **run(c)} for c in unverified}
    neg = {c["case_id"]: run(c) for c in m["negative_cases"]}
    oos = {c["case_id"]: run(c) for c in m.get("out_of_scope_cases", [])}
    rep = {
        "schema": "axo-phase-c-exposed-diagnostic/1",
        "evidence_class": "EXPOSED_DIAGNOSTIC_NOT_A_SCORE (IP-3 was exposed by the Phase 7 attribution; frozen IP-3 scores unchanged)",
        "route": "route_text_input_local_slm(v9-closure, normalizer v4), Model 1 stubbed out", "external_ai_calls": 0,
        "unverified_positives": len(unverified),
        "now_verified_without_model1": sorted(k for k, v in out_pos.items() if v["verified"]),
        "now_served_not_verified": sorted(k for k, v in out_pos.items() if v["served"] and not v["verified"]),
        "still_not_served_reason": dict(Counter(v["reason"] for v in out_pos.values() if not v["served"])),
        "negatives_served": sorted(k for k, v in neg.items() if v["served"]),
        "oos_served": sorted(k for k, v in oos.items() if v["served"]),
        "positives": out_pos, "negatives": neg, "out_of_scope": oos,
    }
    dest = RUN / "results/phase_c_ip3_exposed_diagnostic.json"
    dest.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("positives", "negatives", "out_of_scope")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
