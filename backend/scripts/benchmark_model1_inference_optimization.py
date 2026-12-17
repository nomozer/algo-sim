# -*- coding: utf-8 -*-
"""Phase 4: Model 1 (Qwen3-0.6B-AxoV9) inference profiling & optimization benchmark.

Implements:
  - `--select-only`: deterministically freeze the >= 40 Model-1-required EXPOSED latency set
    using zero-inference sentinel probing (plus the parser-only non-scope-gated pool).
  - Baseline O0 + sequential O1->O5 single-factor ablations with 0-accuracy-loss gate.
  - 3 quiet repetitions comparing O0 vs final adopted configuration against locked gates:
      * parser warm p95 <= 500 ms
      * Model 1 warm p95 (e2e per item) <= 10 s (stretch <= 5 s)
      * cold boot <= 20 s
      * peak tree RAM <= 2 GiB (2048 MiB)
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
import copy
import hashlib
import json
import os
import statistics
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
NETGUARD_LOG = RUN_DIR / "results" / "model1_latency_netguard.jsonl"
(RUN_DIR / "results").mkdir(parents=True, exist_ok=True)
(RUN_DIR / "inputs").mkdir(parents=True, exist_ok=True)
if NETGUARD_LOG.exists():
    NETGUARD_LOG.unlink()
os.environ["AXO_NETGUARD_LOG"] = str(NETGUARD_LOG)

if str(NETGUARD_DIR) not in sys.path:
    sys.path.insert(0, str(NETGUARD_DIR))
import sitecustomize  # noqa: F401,E402  -- enforce loopback-only Python network boundary

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import adaptive_input_router as air  # noqa: E402
from app.ai import hybrid_offline as ho  # noqa: E402
from app.ai import local_geometry_parser as lgp  # noqa: E402
from app.ai import local_slm_extractor as lse  # noqa: E402
from app.ai import local_slm_runtime as lsr  # noqa: E402
from app.ai import slm_verified_normalizer as svn  # noqa: E402
from app.main import _ngoai_pham_vi  # noqa: E402

SELECTION_PATH = RUN_DIR / "inputs" / "model1_latency_exposed_selection.json"
REPORT_PATH = RUN_DIR / "MODEL1_INFERENCE_OPTIMIZATION.json"

PRIMARY_MANIFESTS: tuple[dict[str, Any], ...] = (
    {
        "rel_path": "docs/evaluation/geometry/runs/local-first-cutover-acceptance/inputs/prospective_manifest.json",
        "sections": ("valid_cases", "negative_cases"),
        "text_key": "original_input",
        "id_key": "case_id",
    },
    {
        "rel_path": "docs/evaluation/geometry/runs/local-first-cutover-acceptance/inputs/postfix_confirmation_manifest.json",
        "sections": ("valid_cases", "negative_cases"),
        "text_key": "original_input",
        "id_key": "case_id",
    },
)

FALLBACK_MANIFESTS: tuple[dict[str, Any], ...] = (
    {
        "rel_path": "docs/evaluation/geometry/runs/deterministic-geometry-language-closure-slm-finetuning/SLM_V7_HOLDOUT_MANIFEST.json",
        "sections": ("cases",),
        "text_key": "text",
        "id_key": "case_id",
    },
    {
        "rel_path": "docs/evaluation/geometry/runs/specialized-geometry-extraction-slm-optimization/SLM_NEW_HOLDOUT_MANIFEST.json",
        "sections": ("cases",),
        "text_key": "text",
        "id_key": "case_id",
    },
    {
        "rel_path": "docs/evaluation/geometry/runs/slm-local-geometry-understanding/independent_slm_holdout_manifest.json",
        "sections": ("items",),
        "text_key": "problem_text",
        "id_key": "case_id",
    },
    {
        "rel_path": "docs/evaluation/geometry/runs/independent-validation-local-ai-production-readiness/PERMISSIBLE_UNSEEN_CORPUS_MANIFEST.json",
        "sections": ("cases",),
        "text_key": "text",
        "id_key": "case_id",
    },
)

SELECTION_RULE_TEXT = (
    "Ordered pool: prospective_manifest(valid_cases+negative_cases) -> postfix_confirmation_manifest(valid_cases+negative_cases), "
    "adding FALLBACK_MANIFESTS whole in listed order only if <40 Model-1-required items qualify. "
    "Dedupe by exact text (preserving first occurrence). Exclude `_ngoai_pham_vi(text) is not None` "
    "(all remaining deduped items form `parser_only_pool`). Identify Model-1-required via zero-inference sentinel probe "
    "on `LocalSlmRuntime.chat_completion_json` inside `prepare_local_slm_v9_hybrid(text, mode_tag='local-only-scoped').run()` "
    "with extraction/parser caches cleared. If >80 qualify, take first 80 sorted ascending by `sha256(text)`."
)


class _SentinelProbeError(RuntimeError):
    """Sentinel raised inside chat_completion_json mock to detect Model 1 invocation at 0 inference cost."""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _git_head() -> str:
    return subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], text=True).strip()


def _count_running_llama_servers() -> int:
    if os.name == "nt":
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
            text=True,
            errors="replace",
        )
        return sum(1 for line in out.splitlines() if "llama-server.exe" in line.lower())
    out = subprocess.check_output(["pgrep", "-fc", "llama-server"], text=True, errors="replace")
    return int(out.strip() or "0")


def _clear_local_caches() -> None:
    if hasattr(lgp, "clear_local_geometry_parser_cache"):
        lgp.clear_local_geometry_parser_cache()
    cache_obj = lsr.get_shared_local_slm_extraction_cache()
    if hasattr(cache_obj, "_entries") and isinstance(cache_obj._entries, dict):
        cache_obj._entries.clear()


def _load_manifest_entries(spec: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]]]:
    path = REPO_ROOT / spec["rel_path"]
    raw_bytes = path.read_bytes()
    data = json.loads(raw_bytes.decode("utf-8"))
    items: list[dict[str, str]] = []
    for sec in spec["sections"]:
        for idx, row in enumerate(data.get(sec) or ()):
            if not isinstance(row, dict):
                continue
            txt = str(row.get(spec["text_key"]) or "")
            cid = str(row.get(spec["id_key"]) or f"{sec}_{idx}")
            items.append({
                "source": f"{spec['rel_path']}#{sec}",
                "case_id": cid,
                "text_sha256": _sha256_text(txt),
                "text": txt,
            })
    meta = {
        "path": spec["rel_path"],
        "sha256": _sha256_bytes(raw_bytes),
        "items_loaded": len(items),
    }
    return meta, items


def _probe_model1_required(items: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    """Return `(parser_only_pool, model1_required_items, scope_gated_count)` over deduped items."""
    parser_pool: list[dict[str, str]] = []
    m1_items: list[dict[str, str]] = []
    scope_gated = 0

    orig_chat = lsr.LocalSlmRuntime.chat_completion_json
    probe_hit = [False]

    def sentinel_chat(self, *args, **kwargs):
        probe_hit[0] = True
        raise _SentinelProbeError("MODEL1_SENTINEL_INVOKED")

    lsr.LocalSlmRuntime.chat_completion_json = sentinel_chat  # type: ignore[method-assign]
    try:
        for it in items:
            txt = it["text"]
            if _ngoai_pham_vi(txt) is not None:
                scope_gated += 1
                continue
            parser_pool.append(it)
            probe_hit[0] = False
            _clear_local_caches()
            caught_sentinel = False
            try:
                ho.prepare_local_slm_v9_hybrid(txt, mode_tag="local-only-scoped").run()
            except _SentinelProbeError:
                caught_sentinel = True
            except Exception as exc:
                if "MODEL1_SENTINEL_INVOKED" in repr(exc) or probe_hit[0]:
                    caught_sentinel = True
                else:
                    raise RuntimeError(f"Unexpected exception probing {it['source']}::{it['case_id']}: {exc}") from exc
            if probe_hit[0] or caught_sentinel:
                m1_items.append(it)
    finally:
        lsr.LocalSlmRuntime.chat_completion_json = orig_chat  # type: ignore[method-assign]

    return parser_pool, m1_items, scope_gated


def build_and_freeze_selection() -> dict[str, Any]:
    raw_pool: list[dict[str, str]] = []
    source_manifests: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    deduped_items: list[dict[str, str]] = []

    def _ingest_manifest(spec: dict[str, Any]) -> list[dict[str, str]]:
        meta, entries = _load_manifest_entries(spec)
        source_manifests.append(meta)
        raw_pool.extend(entries)
        newly_deduped: list[dict[str, str]] = []
        for it in entries:
            if it["text"] not in seen_texts:
                seen_texts.add(it["text"])
                deduped_items.append(it)
                newly_deduped.append(it)
        return newly_deduped

    for spec in PRIMARY_MANIFESTS:
        _ingest_manifest(spec)

    parser_pool, m1_items, scope_gated = _probe_model1_required(deduped_items)
    fallback_iter = iter(FALLBACK_MANIFESTS)
    while len(m1_items) < 40:
        try:
            next_spec = next(fallback_iter)
        except StopIteration:
            break
        added = _ingest_manifest(next_spec)
        p2, m2, sg2 = _probe_model1_required(added)
        parser_pool.extend(p2)
        m1_items.extend(m2)
        scope_gated += sg2

    if len(m1_items) < 40:
        raise RuntimeError(f"Only {len(m1_items)} Model-1-required items qualified (< 40 gate); cannot freeze selection.")

    if len(m1_items) > 80:
        selected = sorted(m1_items, key=lambda x: x["text_sha256"])[:80]
    else:
        selected = list(m1_items)

    selection_sha = _sha256_text(json.dumps(selected, ensure_ascii=False, sort_keys=True))
    payload = {
        "schema": "axo-model1-latency-exposed-selection/1",
        "head_commit": _git_head(),
        "rule_text": SELECTION_RULE_TEXT,
        "source_manifests": source_manifests,
        "counts": {
            "pool": len(raw_pool),
            "deduped": len(deduped_items),
            "scope_gated": scope_gated,
            "parser_only_pool": len(parser_pool),
            "model1_required": len(m1_items),
            "selected": len(selected),
        },
        "selection_sha256": selection_sha,
        "selected": selected,
        "parser_only_pool": parser_pool,
    }
    SELECTION_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload


def _percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 3)
    idx = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    val = sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac
    return round(val, 3)


def _stats_ms(values: list[float]) -> dict[str, Any]:
    clean = sorted(float(v) for v in values if v is not None)
    if not clean:
        return {"count": 0, "min_ms": None, "p50_ms": None, "p95_ms": None, "max_ms": None, "mean_ms": None}
    return {
        "count": len(clean),
        "min_ms": round(clean[0], 3),
        "p50_ms": round(statistics.median(clean), 3),
        "p95_ms": _percentile(clean, 95.0),
        "max_ms": round(clean[-1], 3),
        "mean_ms": round(sum(clean) / len(clean), 3),
    }


def _route_d_signature(route_d: dict[str, Any]) -> tuple[Any, Any, Any]:
    status = route_d.get("status")
    answers = route_d.get("answers")
    ref = route_d.get("refusal") or {}
    ref_code = ref.get("reason_code") or ref.get("code")
    ans_key = json.dumps(answers, ensure_ascii=False, sort_keys=True) if answers is not None else None
    return (status, ans_key, ref_code)


def _measure_parser_warm(parser_pool: list[dict[str, str]]) -> dict[str, Any]:
    # 1 warm-up pass across pool, then 1 timed pass (parser-only, cache cleared per call to measure true parse cost)
    for item in parser_pool:
        _clear_local_caches()
        nres = svn.normalize_for_slm_grounding(item["text"], normalizer_version="v4")
        lgp.parse_geometry_problem_locally(nres.canonical_text)

    latencies: list[float] = []
    for item in parser_pool:
        _clear_local_caches()
        t0 = time.perf_counter()
        nres = svn.normalize_for_slm_grounding(item["text"], normalizer_version="v4")
        lgp.parse_geometry_problem_locally(nres.canonical_text)
        latencies.append((time.perf_counter() - t0) * 1000.0)
    return _stats_ms(latencies)


def _run_config_pass(
    selected: list[dict[str, str]],
    *,
    label: str,
    threads: int = lsr.DEFAULT_LOCAL_SLM_THREADS,
    max_tokens: int = lse.DEFAULT_V9_SLM_MAX_TOKENS,
    cache_prompt: bool = True,
    strategy: str = "compact_clause",
    ctx_size: int = lsr.DEFAULT_LOCAL_SLM_CTX_SIZE,
    batch_size: int = lsr.DEFAULT_LOCAL_SLM_BATCH_SIZE,
    capture_o1_micro: bool = False,
) -> dict[str, Any]:
    """Run cold boot (item[0]) -> warm-up discard -> warm items (item[0..N-1]) cleanly."""
    lsr.shutdown_global_local_slm_runtimes()
    time.sleep(0.2)
    assert _count_running_llama_servers() == 0, "Expected 0 running llama-server.exe before cold boot"

    rt = lsr.get_shared_local_slm_runtime()
    rt.threads = int(threads)
    rt.ctx_size = int(ctx_size)
    rt.batch_size = int(batch_size)
    rt.ubatch_size = int(batch_size)

    orig_chat = lsr.LocalSlmRuntime.chat_completion_json
    orig_extract = lse.run_local_slm_extraction
    orig_compute_sha = lsr._compute_sha256
    orig_proc_mem = lsr.get_process_memory_info

    captured_calls: list[dict[str, Any]] = []
    extract_calls_per_item = [0]
    sha_times_ms: list[float] = []
    mem_times_ms: list[float] = []

    def spy_compute_sha(*a, **kw):
        t0 = time.perf_counter()
        res = orig_compute_sha(*a, **kw)
        sha_times_ms.append((time.perf_counter() - t0) * 1000.0)
        return res

    def spy_proc_mem(*a, **kw):
        t0 = time.perf_counter()
        res = orig_proc_mem(*a, **kw)
        mem_times_ms.append((time.perf_counter() - t0) * 1000.0)
        return res

    def spy_extract(*a, **kw):
        extract_calls_per_item[0] += 1
        kw["threads"] = int(threads)
        kw["max_tokens"] = int(max_tokens)
        kw["cache_prompt"] = bool(cache_prompt)
        if strategy != "compact_clause":
            kw["strategy"] = strategy
        return orig_extract(*a, **kw)

    def spy_chat(self, *a, **kw):
        kw["threads"] = int(threads)
        kw["max_tokens"] = int(max_tokens)
        kw["cache_prompt"] = bool(cache_prompt)
        res = orig_chat(self, *a, **kw)
        captured_calls.append({
            "inference_time_ms": res.inference_time_ms,
            "prompt_eval_ms": res.prompt_eval_ms,
            "token_gen_ms": res.token_gen_ms,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "cached_prompt_tokens": res.cached_prompt_tokens,
            "server_load_time_ms": res.server_load_time_ms,
            "server_peak_rss_mib": res.server_peak_rss_mib,
            "python_rss_mib": res.python_rss_mib,
            "json_decode_ms": res.json_decode_ms,
            "tokens_per_sec": res.tokens_per_sec,
            "parsed_json": res.parsed_json,
        })
        return res

    if capture_o1_micro:
        lsr._compute_sha256 = spy_compute_sha  # type: ignore[assignment]
        lsr.get_process_memory_info = spy_proc_mem  # type: ignore[assignment]
    lse.run_local_slm_extraction = spy_extract  # type: ignore[assignment]
    lsr.LocalSlmRuntime.chat_completion_json = spy_chat  # type: ignore[method-assign]

    cold_boot_record: dict[str, Any] = {}
    warm_records: list[dict[str, Any]] = []
    peak_tree_ram_mib = 0.0

    def _run_one(item: dict[str, str]) -> dict[str, Any]:
        captured_calls.clear()
        extract_calls_per_item[0] = 0
        _clear_local_caches()
        t0 = time.perf_counter()
        out = ho.prepare_local_slm_v9_hybrid(
            item["text"],
            mode_tag="local-only-scoped",
            strategy=strategy,
        ).run()
        e2e_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rd = dict((out.response or {}).get("route_d") or {})
        env = dict(rd.get("slm_grounding_envelope") or {})
        st = dict(env.get("stage_timings_ms") or {})
        sig = _route_d_signature(rd)

        tree_peaks = [
            float(c["python_rss_mib"] or 0.0) + float(c["server_peak_rss_mib"] or 0.0)
            for c in captured_calls
        ]
        max_tree = max(tree_peaks) if tree_peaks else 0.0

        inf_sum = round(sum(float(c["inference_time_ms"] or 0.0) for c in captured_calls), 2)
        pe_sum = round(sum(float(c["prompt_eval_ms"] or 0.0) for c in captured_calls), 2)
        tg_sum = round(sum(float(c["token_gen_ms"] or 0.0) for c in captured_calls), 2)
        pt_sum = sum(int(c["prompt_tokens"] or 0) for c in captured_calls)
        ct_sum = sum(int(c["completion_tokens"] or 0) for c in captured_calls)
        cpt_vals = [c["cached_prompt_tokens"] for c in captured_calls if c["cached_prompt_tokens"] is not None]
        dec_sum = round(sum(float(c["json_decode_ms"] or 0.0) for c in captured_calls), 3)
        srv_load = max((float(c["server_load_time_ms"] or 0.0) for c in captured_calls), default=0.0)

        return {
            "case_id": item["case_id"],
            "source": item["source"],
            "text_sha256": item["text_sha256"],
            "e2e_ms": e2e_ms,
            "slm_calls": len(captured_calls),
            "extract_calls": extract_calls_per_item[0],
            "grammar_retry_used": bool(env.get("grammar_retry_used")),
            "server_load_time_ms": srv_load,
            "inference_time_ms": inf_sum,
            "prompt_eval_ms": pe_sum,
            "token_gen_ms": tg_sum,
            "json_decode_ms": dec_sum,
            "prompt_tokens": pt_sum,
            "completion_tokens": ct_sum,
            "cached_prompt_tokens": cpt_vals[0] if len(cpt_vals) == 1 else cpt_vals,
            "tree_ram_mib": round(max_tree, 2),
            "stage_timings_ms": st,
            "route_d_status": sig[0],
            "route_d_answer_json": sig[1],
            "route_d_refusal_code": sig[2],
            "parsed_json": copy.deepcopy(captured_calls[-1]["parsed_json"]) if captured_calls else None,
        }

    try:
        # Cold boot = fresh runtime -> first completed request (matches selected[0])
        cold_t0 = time.perf_counter()
        cold_rec = _run_one(selected[0])
        cold_e2e = round((time.perf_counter() - cold_t0) * 1000.0, 2)
        cold_boot_total_ms = round(float(cold_rec["server_load_time_ms"]) + float(cold_rec["inference_time_ms"]), 2)
        cold_boot_record = {
            "case_id": cold_rec["case_id"],
            "server_load_time_ms": cold_rec["server_load_time_ms"],
            "first_inference_ms": cold_rec["inference_time_ms"],
            "cold_boot_sum_ms": cold_boot_total_ms,
            "cold_first_e2e_ms": cold_e2e,
            "cached_prompt_tokens": cold_rec["cached_prompt_tokens"],
            "tree_ram_mib": cold_rec["tree_ram_mib"],
        }
        peak_tree_ram_mib = max(peak_tree_ram_mib, float(cold_rec["tree_ram_mib"]))

        # All items in selected are measured warm (after the cold item[0] warmup above)
        for item in selected:
            rec = _run_one(item)
            warm_records.append(rec)
            peak_tree_ram_mib = max(peak_tree_ram_mib, float(rec["tree_ram_mib"]))
    finally:
        if capture_o1_micro:
            lsr._compute_sha256 = orig_compute_sha  # type: ignore[assignment]
            lsr.get_process_memory_info = orig_proc_mem  # type: ignore[assignment]
        lse.run_local_slm_extraction = orig_extract  # type: ignore[assignment]
        lsr.LocalSlmRuntime.chat_completion_json = orig_chat  # type: ignore[method-assign]
        lsr.shutdown_global_local_slm_runtimes()

    leftover = _count_running_llama_servers()
    if leftover != 0:
        raise RuntimeError(f"Leftover llama-server.exe detected after shutdown: {leftover}")

    def _flat_cached(val: Any) -> float | None:
        if isinstance(val, list):
            return float(val[0]) if val else None
        if val is None:
            return None
        return float(val)

    e2e_stats = _stats_ms([r["e2e_ms"] for r in warm_records])
    inf_stats = _stats_ms([r["inference_time_ms"] for r in warm_records])
    pe_stats = _stats_ms([r["prompt_eval_ms"] for r in warm_records])
    tg_stats = _stats_ms([r["token_gen_ms"] for r in warm_records])
    dec_stats = _stats_ms([r["json_decode_ms"] for r in warm_records])
    cpt_vals = [v for r in warm_records for v in [_flat_cached(r["cached_prompt_tokens"])] if v is not None]
    pt_vals = [float(r["prompt_tokens"]) for r in warm_records]
    ct_vals = [float(r["completion_tokens"]) for r in warm_records]

    out: dict[str, Any] = {
        "label": label,
        "config": {
            "threads": threads,
            "max_tokens": max_tokens,
            "cache_prompt": cache_prompt,
            "strategy": strategy,
            "ctx_size": ctx_size,
            "batch_size": batch_size,
        },
        "cold_boot": cold_boot_record,
        "warm_summary": {
            "count": len(warm_records),
            "e2e_ms": e2e_stats,
            "inference_ms": inf_stats,
            "prompt_eval_ms": pe_stats,
            "token_gen_ms": tg_stats,
            "json_decode_ms": dec_stats,
            "total_slm_calls": sum(r["slm_calls"] for r in warm_records),
            "total_extract_calls": sum(r["extract_calls"] for r in warm_records),
            "grammar_retries": sum(1 for r in warm_records if r["grammar_retry_used"]),
            "prompt_tokens_mean": round(sum(pt_vals) / len(pt_vals), 2) if pt_vals else None,
            "completion_tokens_mean": round(sum(ct_vals) / len(ct_vals), 2) if ct_vals else None,
            "completion_tokens_max": max(ct_vals) if ct_vals else None,
            "cached_prompt_tokens_mean": round(sum(cpt_vals) / len(cpt_vals), 2) if cpt_vals else None,
            "cached_prompt_tokens_min": min(cpt_vals) if cpt_vals else None,
            "cached_prompt_tokens_max": max(cpt_vals) if cpt_vals else None,
            "peak_tree_ram_mib": round(peak_tree_ram_mib, 2),
            "leftover_servers": leftover,
        },
        "records": warm_records,
    }
    if capture_o1_micro:
        out["o1_micro_timings"] = {
            "compute_sha256_stats_ms": _stats_ms(sha_times_ms),
            "get_process_memory_info_stats_ms": _stats_ms(mem_times_ms),
        }
    print(
        f"[{label}] cold={cold_boot_total_ms}ms (load={cold_rec['server_load_time_ms']}ms) "
        f"warm_e2e_p50={e2e_stats['p50_ms']}ms p95={e2e_stats['p95_ms']}ms "
        f"cached_mean={out['warm_summary']['cached_prompt_tokens_mean']} "
        f"peak_ram={out['warm_summary']['peak_tree_ram_mib']}MiB",
        flush=True,
    )
    return out


def _compare_to_baseline(base: dict[str, Any], cand: dict[str, Any]) -> dict[str, Any]:
    b_recs = base["records"]
    c_recs = cand["records"]
    assert len(b_recs) == len(c_recs)
    route_mismatches: list[dict[str, Any]] = []
    json_identical = 0
    for b, c in zip(b_recs, c_recs):
        b_sig = (b["route_d_status"], b["route_d_answer_json"], b["route_d_refusal_code"])
        c_sig = (c["route_d_status"], c["route_d_answer_json"], c["route_d_refusal_code"])
        if b_sig != c_sig:
            route_mismatches.append({
                "case_id": b["case_id"],
                "baseline_sig": b_sig,
                "candidate_sig": c_sig,
            })
        if b["parsed_json"] == c["parsed_json"]:
            json_identical += 1
    return {
        "route_d_identity_count": len(b_recs) - len(route_mismatches),
        "route_d_identity_rate": round((len(b_recs) - len(route_mismatches)) / len(b_recs), 4),
        "route_d_mismatches": route_mismatches,
        "parsed_json_identical_count": json_identical,
        "parsed_json_identity_rate": round(json_identical / len(b_recs), 4),
    }


def _strip_records(run_out: dict[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in run_out.items() if k != "records"}
    return out


def _netguard_blocked_count() -> int:
    if not NETGUARD_LOG.exists():
        return 0
    return sum(1 for ln in NETGUARD_LOG.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--select-only", action="store_true")
    ap.add_argument("--o0-o5", action="store_true")
    ap.add_argument("--final-reps", type=int, default=3)
    ap.add_argument("--final-threads", type=int, default=lsr.DEFAULT_LOCAL_SLM_THREADS)
    ap.add_argument("--final-max-tokens", type=int, default=lse.DEFAULT_V9_SLM_MAX_TOKENS)
    args = ap.parse_args()

    if args.select_only:
        sel = build_and_freeze_selection()
        print(
            f"FROZEN selection -> {SELECTION_PATH.relative_to(REPO_ROOT)} "
            f"counts={sel['counts']} sha256={sel['selection_sha256']}",
            flush=True,
        )
        return 0

    if not SELECTION_PATH.exists():
        raise RuntimeError(f"Selection file not found: {SELECTION_PATH}; run --select-only first.")

    sel = json.loads(SELECTION_PATH.read_text(encoding="utf-8"))
    selected: list[dict[str, str]] = sel["selected"]
    parser_pool: list[dict[str, str]] = sel["parser_only_pool"]
    sel_sha: str = sel["selection_sha256"]

    if args.o0_o5:
        o0 = _run_config_pass(selected, label="O0_baseline", capture_o1_micro=True)
        o2_mt160 = _run_config_pass(selected, label="O2_max_tokens_160", max_tokens=160)
        o3_per_clause = _run_config_pass(selected, label="O3_compact_clause_per_clause", strategy="compact_clause_per_clause")
        o4_threads4 = _run_config_pass(selected, label="O4_threads_4", threads=4)
        o5_cache_off = _run_config_pass(selected, label="O5_cache_prompt_off", cache_prompt=False)

        variants = [
            ("O0_baseline", o0),
            ("O2_max_tokens_160", o2_mt160),
            ("O3_compact_clause_per_clause", o3_per_clause),
            ("O4_threads_4", o4_threads4),
            ("O5_cache_prompt_off", o5_cache_off),
        ]
        summary = {
            "selection_sha256": sel_sha,
            "o1_micro_timings": o0.get("o1_micro_timings"),
            "variants": {
                k: {
                    **_strip_records(v),
                    "comparison_vs_o0": _compare_to_baseline(o0, v),
                }
                for k, v in variants
            },
            "netguard_blocked_external_calls": _netguard_blocked_count(),
            "leftover_servers": _count_running_llama_servers(),
        }
        tmp_path = RUN_DIR / "results" / "model1_o0_o5_ablations.json"
        tmp_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {tmp_path.relative_to(REPO_ROOT)}", flush=True)
        return 0

    # Final quiet repetitions (3 reps of O0 vs final config, + parser warm across 3 reps)
    o0_reps: list[dict[str, Any]] = []
    final_reps: list[dict[str, Any]] = []
    parser_reps: list[dict[str, Any]] = []

    same_as_o0 = (
        args.final_threads == lsr.DEFAULT_LOCAL_SLM_THREADS
        and args.final_max_tokens == lse.DEFAULT_V9_SLM_MAX_TOKENS
    )

    for rep in range(1, args.final_reps + 1):
        parser_reps.append(_measure_parser_warm(parser_pool))
        o0_r = _run_config_pass(selected, label=f"O0_rep{rep}", capture_o1_micro=(rep == 1))
        o0_reps.append(o0_r)
        if not same_as_o0:
            fin_r = _run_config_pass(
                selected,
                label=f"FINAL_rep{rep}",
                threads=args.final_threads,
                max_tokens=args.final_max_tokens,
            )
            final_reps.append(fin_r)
        else:
            final_reps.append(o0_r)

    ablation_file = RUN_DIR / "results" / "model1_o0_o5_ablations.json"
    ablations = json.loads(ablation_file.read_text(encoding="utf-8"))["variants"] if ablation_file.exists() else {}

    def _agg_reps(reps: list[dict[str, Any]]) -> dict[str, Any]:
        all_warm_e2e = [r["e2e_ms"] for rep in reps for r in rep["records"]]
        all_inf = [r["inference_time_ms"] for rep in reps for r in rep["records"]]
        cold_totals = [rep["cold_boot"]["cold_boot_sum_ms"] for rep in reps]
        cold_e2e = [rep["cold_boot"]["cold_first_e2e_ms"] for rep in reps]
        peaks = [rep["warm_summary"]["peak_tree_ram_mib"] for rep in reps]
        return {
            "repetitions": len(reps),
            "per_rep_warm_e2e": [rep["warm_summary"]["e2e_ms"] for rep in reps],
            "per_rep_cold_boot": [rep["cold_boot"] for rep in reps],
            "per_rep_peak_tree_ram_mib": peaks,
            "pooled_warm_e2e_ms": _stats_ms(all_warm_e2e),
            "pooled_inference_ms": _stats_ms(all_inf),
            "cold_boot_sum_stats_ms": _stats_ms(cold_totals),
            "cold_first_e2e_stats_ms": _stats_ms(cold_e2e),
            "peak_tree_ram_mib_max": round(max(peaks), 2),
        }

    parser_p95_max = max(p["p95_ms"] for p in parser_reps)
    fin_agg = _agg_reps(final_reps)
    o0_agg = _agg_reps(o0_reps)

    fin_warm_p95 = fin_agg["pooled_warm_e2e_ms"]["p95_ms"]
    fin_cold_max = fin_agg["cold_boot_sum_stats_ms"]["max_ms"]
    fin_ram_max = fin_agg["peak_tree_ram_mib_max"]

    ident_checks = [_compare_to_baseline(o0_reps[0], fr) for fr in final_reps]

    gates = {
        "parser_warm_p95_le_500ms": {
            "threshold_ms": 500.0,
            "measured_max_p95_ms": parser_p95_max,
            "per_rep": parser_reps,
            "verdict": "PASS" if parser_p95_max <= 500.0 else "FAIL",
        },
        "model1_warm_p95_le_10000ms": {
            "threshold_ms": 10000.0,
            "stretch_threshold_ms": 5000.0,
            "measured_pooled_p95_ms": fin_warm_p95,
            "measured_max_rep_p95_ms": max(r["p95_ms"] for r in fin_agg["per_rep_warm_e2e"]),
            "verdict": "PASS" if fin_warm_p95 <= 10000.0 else "FAIL",
            "stretch_verdict": "PASS" if fin_warm_p95 <= 5000.0 else "FAIL",
        },
        "cold_boot_le_20000ms": {
            "threshold_ms": 20000.0,
            "measured_max_ms": fin_cold_max,
            "verdict": "PASS" if fin_cold_max <= 20000.0 else "FAIL",
        },
        "peak_tree_ram_le_2048mib": {
            "threshold_mib": 2048.0,
            "measured_max_mib": fin_ram_max,
            "verdict": "PASS" if fin_ram_max <= 2048.0 else "FAIL",
        },
    }

    report = {
        "schema": "axo-model1-inference-optimization/1",
        "head_commit": _git_head(),
        "selection_sha256": sel_sha,
        "selection_counts": sel["counts"],
        "final_config": {
            "threads": args.final_threads,
            "max_tokens": args.final_max_tokens,
            "cache_prompt": True,
            "strategy": "compact_clause",
            "same_as_o0_defaults": same_as_o0,
        },
        "o1_o5_ablations": ablations,
        "identity_rates_final_vs_o0": ident_checks,
        "o0_3rep_summary": o0_agg,
        "final_3rep_summary": fin_agg,
        "gate_verdicts": gates,
        "overall_gates_passed": all(g["verdict"] == "PASS" for g in gates.values()),
        "netguard_blocked_external_calls": _netguard_blocked_count(),
        "leftover_servers": _count_running_llama_servers(),
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {REPORT_PATH.relative_to(REPO_ROOT)} overall={report['overall_gates_passed']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
