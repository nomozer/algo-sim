"""Standalone stdio JSON-lines worker for Cactus Needle 3 (Windows CPU offline runtime).

This module intentionally runs inside the isolated `needle3-venv` interpreter so
`backend/.venv` stays free of external ML runtime dependencies. All telemetry and
network fetches are disabled before importing `cactus`.
"""

from __future__ import annotations

import argparse
from collections import OrderedDict
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

# Hard offline / zero-telemetry / zero-live-AI environment lock before importing cactus.
os.environ["CACTUS_TELEMETRY"] = "0"
os.environ["DO_NOT_TRACK"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""


def _sanitize_value(val: Any) -> Any:
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if isinstance(val, dict):
        return {str(k): _sanitize_value(v) for k, v in val.items()}
    if isinstance(val, (list, tuple)):
        return [_sanitize_value(x) for x in val]
    return str(val)


def _write_reply(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def run_worker(*, weights_path: str, threads: int) -> int:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    weights = Path(weights_path)
    if not weights.is_file():
        _write_reply({"ok": False, "error_code": "NEEDLE3_WEIGHTS_MISSING", "error": f"Weights file not found: {weights}"})
        return 2

    try:
        import cactus  # type: ignore
    except Exception as exc:
        _write_reply({"ok": False, "error_code": "NEEDLE3_IMPORT_ERROR", "error": f"{type(exc).__name__}: {exc}"})
        return 3

    if hasattr(cactus, "set_threads") and threads > 0:
        try:
            cactus.set_threads(int(threads))
        except Exception:
            pass

    cache: OrderedDict[str, Any] = OrderedDict()
    max_cache = 8

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as exc:
            _write_reply({"ok": False, "error_code": "NEEDLE3_WORKER_BAD_REQUEST_JSON", "error": f"{type(exc).__name__}: {exc}"})
            continue

        if not isinstance(req, dict):
            _write_reply({"ok": False, "error_code": "NEEDLE3_WORKER_BAD_REQUEST", "error": "Request must be JSON object"})
            continue

        cmd = str(req.get("cmd") or "")
        if cmd == "ping":
            _write_reply({"ok": True, "pong": True, "weights": str(weights)})
            continue

        if cmd == "shutdown":
            cache.clear()
            _write_reply({"ok": True, "shutdown": True})
            return 0

        if cmd != "complete":
            _write_reply({"ok": False, "error_code": "NEEDLE3_WORKER_UNKNOWN_CMD", "error": f"Unknown cmd: {cmd!r}"})
            continue

        tools = req.get("tools")
        system_prompt = str(req.get("system") or "")
        prompt = str(req.get("prompt") or "")
        max_new_tokens = int(req.get("max_new_tokens") or 64)

        if not isinstance(tools, list) or not all(isinstance(t, dict) for t in tools):
            _write_reply({"ok": False, "error_code": "NEEDLE3_INVALID_TOOLS_SCHEMA", "error": "tools must be list[dict]"})
            continue

        schema_sig = hashlib.sha256(
            json.dumps({"tools": tools, "system": system_prompt}, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()

        init_ms = 0.0
        cache_hit = schema_sig in cache
        handle = cache.get(schema_sig)
        if handle is None:
            t_init0 = time.perf_counter()
            try:
                handle = cactus.Cactus(
                    tools=tools,
                    system=system_prompt,
                    weights=str(weights),
                    auto_date=False,
                    stateless=True,
                )
            except Exception as exc:
                _write_reply({"ok": False, "error_code": "NEEDLE3_INIT_ERROR", "error": f"{type(exc).__name__}: {exc}"})
                continue
            init_ms = round((time.perf_counter() - t_init0) * 1000.0, 3)
            cache[schema_sig] = handle
            if len(cache) > max_cache:
                cache.popitem(last=False)
        else:
            cache.move_to_end(schema_sig)

        t_inf0 = time.perf_counter()
        try:
            raw_res = handle.complete(prompt, max_new_tokens=max_new_tokens)
        except Exception as exc:
            _write_reply({"ok": False, "error_code": "NEEDLE3_INFER_ERROR", "error": f"{type(exc).__name__}: {exc}"})
            continue
        infer_ms = round((time.perf_counter() - t_inf0) * 1000.0, 3)

        _write_reply({
            "ok": True,
            "cache_hit": cache_hit,
            "init_ms": init_ms,
            "infer_ms": infer_ms,
            "result": _sanitize_value(raw_res if isinstance(raw_res, dict) else {"raw": raw_res}),
        })

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline Cactus Needle 3 stdio worker.")
    parser.add_argument("--weights", required=True, help="Path to needle3.cact weights.")
    parser.add_argument("--threads", type=int, default=6, help="CPU thread count.")
    args = parser.parse_args(argv)
    return run_worker(weights_path=args.weights, threads=args.threads)


if __name__ == "__main__":
    raise SystemExit(main())
