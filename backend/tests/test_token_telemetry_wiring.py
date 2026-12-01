# -*- coding: utf-8 -*-
"""Telemetry accounting and zero `call_gemini` call-site verification."""
from __future__ import annotations

import ast
from pathlib import Path

from app.ai.telemetry import record_usage, reset_usage, stage_scope, usage_report

APP = Path(__file__).resolve().parents[1] / "app"


def test_record_usage_tracks_stage_scope():
    reset_usage()
    try:
        with stage_scope("local_eval"):
            record_usage(
                "local_eval",
                {
                    "promptTokenCount": 999,
                    "candidatesTokenCount": 111,
                    "totalTokenCount": 1110,
                },
            )
        rep = usage_report()
        assert rep["local_eval"]["prompt_tokens"] == 999
        assert rep["local_eval"]["total_tokens"] == 1110
        assert rep["local_eval"]["calls"] == 1
    finally:
        reset_usage()


def test_khong_con_call_site_call_gemini_trong_app():
    call_sites: list[str] = []
    for path in sorted(APP.rglob("*.py")):
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        hits = [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and (n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", None))
            == "call_gemini"
        ]
        if hits:
            call_sites.append(f"{path.relative_to(APP)} ({len(hits)})")
    assert call_sites == [], f"Cloud `call_gemini` vẫn còn lời gọi trong app/: {call_sites}"
