# -*- coding: utf-8 -*-
"""CIRC Cycle 4 helper — regenerate SS1 Phase 7 TypedFactNext payloads from raw text with SS1's OWN deterministic parser.

Runs ONLY inside a read-only `git archive` export of the SS1 semantic-candidate commit (no SS1 worktree access, no
LLM / SLM call): `app.ai.local_geometry_parser.parse_geometry_problem_locally(problem_text)` is a pure deterministic
parser. Raw texts are read with `git show` from the SS1 record commit. Output: a JSON list on stdout
(case_id, raw_text_sha256, payload, payload sha256 under two canonical encodings) — consumed by
`run_circ_ss1_compatibility.py`.

Usage: python extract_ss1_payloads.py --app-root <export>/backend --case-ids P7_D02,P7_D03,...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys

AP = argparse.ArgumentParser()
AP.add_argument("--app-root", required=True)
AP.add_argument("--rev", default="a4bacf65fdb796bd93fd3f159d543453e464d0e0")
AP.add_argument("--case-ids", required=True)
AP.add_argument("--extra-texts-json", default=None, help="optional JSON file {case_id: problem_text} for non-development probes")
ARGS = AP.parse_args()
sys.path.insert(0, ARGS.app_root)

import os  # noqa: E402

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402

REL = "docs/evaluation/geometry/runs/model1-compositional-semantics/inputs/development.json"
dev = json.loads(subprocess.run(["git", "show", f"{ARGS.rev}:{REL}"], capture_output=True, check=True).stdout.decode("utf-8"))
texts = {c["case_id"]: c["problem_text"] for c in dev}
if ARGS.extra_texts_json:
    with open(ARGS.extra_texts_json, encoding="utf-8") as fh:
        texts.update(json.load(fh))


def _sha(obj: object, compact: bool) -> str:
    s = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":") if compact else None)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


out = []
for cid in [c for c in ARGS.case_ids.split(",") if c]:
    pt = texts[cid]
    res = parse_geometry_problem_locally(pt, use_cache=False)
    payload = getattr(res, "payload", None)
    out.append({
        "case_id": cid,
        "problem_text": pt,
        "raw_text_sha256": hashlib.sha256(pt.encode("utf-8")).hexdigest(),
        "parser_status": getattr(res, "status", None),
        "parser_reason": getattr(res, "reason_code", None) or getattr(res, "reason", None),
        "payload": payload,
        "payload_sha256_compact": _sha(payload, True) if payload is not None else None,
        "payload_sha256_default": _sha(payload, False) if payload is not None else None,
    })
sys.stdout.write(json.dumps(out, ensure_ascii=False))
