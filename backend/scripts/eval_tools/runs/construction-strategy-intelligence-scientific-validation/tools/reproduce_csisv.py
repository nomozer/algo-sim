# -*- coding: utf-8 -*-
"""Deterministic offline verification entrypoint for CSISV (0 LLM calls)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-strategy-intelligence-scientific-validation"


def main() -> int:
    sums_p = RUN_DIR / "SHA256SUMS.txt"
    lines = [ln.strip() for ln in sums_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    bad = []
    for ln in lines:
        expected, rel = ln.split("  ", 1)
        fp = RUN_DIR / rel
        if not fp.is_file() or hashlib.sha256(fp.read_bytes()).hexdigest() != expected:
            bad.append(rel)
    assert not bad, f"Checksum mismatch: {bad}"
    dec = json.loads((RUN_DIR / "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json").read_text(encoding="utf-8"))
    print(json.dumps({"sha256_files_verified": len(lines), "verdicts": dec["qualification_verdicts"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
