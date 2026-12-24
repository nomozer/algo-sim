"""Local CPU Small Language Model (SLM) runtime manager for Axo Hybrid /5.

Manages pinned, checksum-verified provisioning and lazy single-instance local
``llama-server.exe`` execution over loopback HTTP (``127.0.0.1``) with strict
concurrency bounds, timeout/crash recovery, and Win32 RSS measurement.
"""

from __future__ import annotations

import atexit
from collections import OrderedDict
from dataclasses import asdict, dataclass
import hashlib
import http.client
import json
import logging
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from typing import Any
import zipfile

import httpx

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

_log = logging.getLogger("algosim.model1")

LOCAL_SLM_RUNTIME_VERSION = "local-slm-runtime/3"
LOCAL_SLM_RUNTIME_V9_VERSION = "local-slm-runtime/4"
LOCAL_SLM_CACHE_NAMESPACE = "HYBRID_V7_LOCAL_SLM"
LOCAL_SLM_CACHE_V9_NAMESPACE = "HYBRID_V9_LOCAL_SLM"
DEFAULT_LOCAL_SLM_MODEL_KEY = "qwen3-0.6b-q4_k_m"
FINETUNED_LOCAL_SLM_MODEL_KEY = "qwen3-0.6b-axo-v7-q4_k_m"
V9_LOCAL_SLM_MODEL_KEY = "qwen3-0.6b-axo-v9-q4_k_m"
V10_EXPERIMENTAL_MODEL_KEY = "qwen3-0.6b-axo-v10-q4_k_m"
V10R_EXPERIMENTAL_MODEL_KEY = "qwen3-0.6b-axo-v10r-q4_k_m"
COMPARATOR_LOCAL_SLM_MODEL_KEY = "qwen2.5-0.5b-instruct-q4_k_m"
DEFAULT_LOCAL_SLM_CTX_SIZE = 2048
DEFAULT_LOCAL_SLM_MAX_TOKENS = 512
DEFAULT_LOCAL_SLM_THREADS = 6
DEFAULT_LOCAL_SLM_BATCH_SIZE = 512
DEFAULT_LOCAL_SLM_UBATCH_SIZE = 512
DEFAULT_LOCAL_SLM_PARALLEL_SLOTS = 1
DEFAULT_LOCAL_SLM_REQUEST_TIMEOUT_S = 45.0
DEFAULT_LOCAL_SLM_STARTUP_TIMEOUT_S = 45.0
DEFAULT_LOCAL_SLM_MAX_QUEUE = 4
DEFAULT_LOCAL_ROUTE_DEADLINE_S = 30.0

DEFAULT_LOCAL_SLM_RUNTIME_PROFILE = "b2"
SUPPORTED_LOCAL_SLM_RUNTIME_PROFILES = ("b0", "b2", "p2", "p3", "p4")
B2_LOCAL_SLM_CTX_SIZE = 1536
B2_LOCAL_SLM_THREADS = 6
P4_LOCAL_SLM_THREADS = 8
B2_LOCAL_SLM_MAX_QUEUE = 16
B2_LOCAL_ROUTE_DEADLINE_S = 45.0
P2_LOCAL_SLM_MAX_QUEUE_DEFAULT = 8
P2_LOCAL_SLM_MAX_QUEUE_CONSTRAINED = 4
P3_ADAPTIVE_CTX_LADDER = (1536, 2048, 3072)
P3_ADAPTIVE_N_PREDICT_LADDER = (192, 256, 384, 512)
SUPPORTED_LOCAL_SLM_WIRE_FORMATS = (
    "v9_dict",
    "compact_tuple_v10",
    "compact_clause_refs_v2",
    "capability_dual_v10_r2",
    "bounded_fallback_r2_v10",
)
DEFAULT_LOCAL_SLM_WIRE_FORMAT = "v9_dict"
SUPPORTED_LOCAL_SLM_RECOVERY_MODES = ("off", "same_model_bounded", "v9_fallback_experimental")
DEFAULT_LOCAL_SLM_RECOVERY_MODE = "off"
SS1_DEV_CONFIG_DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "ss1_development_runtime.json"

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL)
_SHA256_STAT_CACHE: dict[str, tuple[int, int, str]] = {}
_SHA256_CACHE_LOCK = threading.Lock()
_MODEL1_FP_CACHE: dict[str, str] | None = None
_MODEL1_FP_STAT_SIG: tuple[str, str, tuple[tuple[str, int, int], ...]] | None = None
_MODEL1_FP_LOCK = threading.Lock()
_MODEL1_SEMANTIC_MODULE_FILES: tuple[str, ...] = (
    "local_geometry_parser.py",
    "local_curved_sphere_lowering.py",
    "slm_verified_normalizer.py",
    "local_slm_extractor.py",
    "compositional_clause_analysis.py",
    "adaptive_input_router.py",
)


def resolve_ss1_dev_baseline_enabled(dev_baseline: bool | None = None) -> bool:
    """Return True when the isolated SS1 development configuration layer is explicitly active."""
    if dev_baseline is not None:
        return bool(dev_baseline)
    raw_flag = str(os.getenv("LOCAL_SLM_SS1_DEV_BASELINE") or "").strip().lower()
    if raw_flag in ("1", "true", "yes", "on"):
        return True
    if raw_flag in ("0", "false", "no", "off"):
        return False
    return bool(str(os.getenv("LOCAL_SLM_DEV_CONFIG") or "").strip())


def load_ss1_dev_runtime_config(
    config_path: str | Path | None = None,
    *,
    preset: str | None = None,
) -> dict[str, Any]:
    """Load the isolated SS1 development runtime preset without touching shared `active_model.json`."""
    raw_path = str(config_path or os.getenv("LOCAL_SLM_DEV_CONFIG") or "").strip()
    path = Path(raw_path).expanduser() if raw_path else SS1_DEV_CONFIG_DEFAULT_PATH
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    presets = data.get("presets")
    if isinstance(presets, dict) and presets:
        chosen_name = str(
            preset
            or os.getenv("LOCAL_SLM_DEV_PRESET")
            or data.get("active_preset")
            or next(iter(presets))
        ).strip()
        chosen = presets.get(chosen_name)
        if isinstance(chosen, dict):
            return {
                **chosen,
                "schema": str(data.get("schema") or "axo-ss1-isolated-dev-config/1"),
                "scope": str(data.get("scope") or "SS1_DEVELOPMENT_ONLY"),
                "preset_name": chosen_name,
                "config_file": path.name,
            }
    return data


def _active_ss1_dev_preset() -> dict[str, Any]:
    if not resolve_ss1_dev_baseline_enabled():
        return {}
    return load_ss1_dev_runtime_config()


def resolve_local_slm_recovery_mode(recovery_mode: str | None = None) -> str:
    """Resolve bounded adaptive recovery mode (`off`, `same_model_bounded`, `v9_fallback_experimental`)."""
    raw = str(
        recovery_mode
        if recovery_mode is not None
        else (os.getenv("LOCAL_SLM_RECOVERY_MODE") or _active_ss1_dev_preset().get("recovery_mode") or DEFAULT_LOCAL_SLM_RECOVERY_MODE)
    ).strip().lower()
    if raw in SUPPORTED_LOCAL_SLM_RECOVERY_MODES:
        return raw
    return DEFAULT_LOCAL_SLM_RECOVERY_MODE


def resolve_p2_closure_enabled(p2_closure: bool | None = None) -> bool:
    if p2_closure is not None:
        return bool(p2_closure)
    env_raw = os.getenv("LOCAL_SLM_P2_CLOSURE")
    if env_raw is not None:
        return str(env_raw).strip().lower() not in ("0", "false", "no", "off")
    dev_val = _active_ss1_dev_preset().get("p2_closure")
    if isinstance(dev_val, bool):
        return dev_val
    return True


def resolve_p3_expansion_enabled(p3_expansion: bool | None = None) -> bool:
    if p3_expansion is not None:
        return bool(p3_expansion)
    env_raw = os.getenv("LOCAL_SLM_P3_EXPANSION")
    if env_raw is not None:
        return str(env_raw).strip().lower() not in ("0", "false", "no", "off")
    dev_val = _active_ss1_dev_preset().get("p3_expansion")
    if isinstance(dev_val, bool):
        return dev_val
    return True


def resolve_adaptive_inference_budget(
    *,
    clause_count: int = 0,
    text_chars: int = 0,
    goal_count: int = 0,
    relation_hint_count: int = 0,
    base_ctx_size: int | None = None,
    base_max_tokens: int | None = None,
    profile: str | None = None,
) -> tuple[int, int]:
    """Compute complexity-aware `(ctx_size, max_tokens)` for local SLM extraction."""
    eff_prof = resolve_runtime_profile(profile)
    explicit_ctx = str(os.getenv("LOCAL_SLM_CTX_SIZE") or "").strip()
    ctx = int(base_ctx_size) if (base_ctx_size is not None and int(base_ctx_size) > 0) else resolve_default_ctx_size()
    tok = int(base_max_tokens) if (base_max_tokens is not None and int(base_max_tokens) > 0) else int(DEFAULT_LOCAL_SLM_MAX_TOKENS)
    if eff_prof in ("p3", "p4"):
        if not explicit_ctx:
            if eff_prof == "p4":
                if clause_count >= 13 or text_chars >= 920 or (clause_count >= 10 and goal_count >= 3):
                    ctx = max(ctx, 3072)
                elif clause_count >= 10 or text_chars >= 640 or (clause_count >= 8 and goal_count >= 3):
                    ctx = max(ctx, 2048)
                else:
                    ctx = max(ctx, 1536)
            else:
                if clause_count >= 12 or text_chars >= 780 or (clause_count >= 9 and goal_count >= 3):
                    ctx = max(ctx, 3072)
                elif clause_count >= 7 or text_chars >= 380 or goal_count >= 2:
                    ctx = max(ctx, 2048)
                else:
                    ctx = max(ctx, 1536)
        if clause_count >= 12 or goal_count >= 3 or text_chars >= 780 or relation_hint_count >= 8:
            adaptive_tok = 512
        elif clause_count >= 7 or goal_count >= 2 or text_chars >= 380 or relation_hint_count >= 5:
            adaptive_tok = 384
        elif clause_count <= 3 and goal_count <= 1 and text_chars <= 220 and relation_hint_count <= 3:
            adaptive_tok = 192
        else:
            adaptive_tok = 256
        if base_max_tokens is not None and int(base_max_tokens) > 0:
            tok = max(int(base_max_tokens), adaptive_tok) if clause_count >= 7 or goal_count >= 2 else int(base_max_tokens)
        else:
            tok = adaptive_tok
    elif resolve_p2_closure_enabled() and clause_count >= 7:
        if not explicit_ctx:
            ctx = max(ctx, 2048)
        tok = max(tok, 384)
    return int(ctx), int(tok)


def resolve_local_slm_wire_format(wire_format: str | None = None, *, model_key: str | None = None) -> str:
    """Resolve compact wire format (`v9_dict` default; auto `compact_tuple_v10` for experimental AxoV10)."""
    explicit = str(wire_format if wire_format is not None else (os.getenv("LOCAL_SLM_WIRE_FORMAT") or "")).strip().lower()
    if explicit in SUPPORTED_LOCAL_SLM_WIRE_FORMATS:
        return explicit
    if explicit in ("v10", "tuple", "v10_tuple", "compact_tuple"):
        return "compact_tuple_v10"
    if explicit in ("r2", "clause_refs_v2", "compact_clause_refs_v2"):
        return "compact_clause_refs_v2"
    if explicit in ("v9", "dict"):
        return "v9_dict"
    dev_preset = _active_ss1_dev_preset()
    req_model = str(
        model_key
        or os.getenv("LOCAL_SLM_MODEL")
        or dev_preset.get("model_key")
        or "v9-active"
    ).strip().lower()
    if not model_key and not os.getenv("LOCAL_SLM_MODEL") and dev_preset.get("wire_format"):
        fmt = str(dev_preset["wire_format"]).strip().lower()
        if fmt in SUPPORTED_LOCAL_SLM_WIRE_FORMATS:
            return fmt
    if req_model in {
        "v10",
        "axo-v10",
        "v10-exp",
        V10_EXPERIMENTAL_MODEL_KEY,
        "v10r",
        "axo-v10r",
        "v10r-exp",
        V10R_EXPERIMENTAL_MODEL_KEY,
    }:
        return "compact_tuple_v10"
    try:
        eff_key = resolve_local_slm_model_spec(req_model).model_key
    except LocalSlmRuntimeError:
        eff_key = req_model
    return "compact_tuple_v10" if eff_key in {V10_EXPERIMENTAL_MODEL_KEY, V10R_EXPERIMENTAL_MODEL_KEY} else DEFAULT_LOCAL_SLM_WIRE_FORMAT


def effective_model1_semantic_config(*, model_key: str | None = None, force_rehash: bool = False) -> dict[str, Any]:
    """Canonical path-free dict of all Model 1 runtime/env knobs and weights affecting extraction output."""
    dev_preset = _active_ss1_dev_preset()
    dev_active = bool(dev_preset)
    env_b1 = os.getenv("LOCAL_SLM_B1_CLOSURE")
    if env_b1 is not None:
        b1 = str(env_b1).strip().lower() not in ("0", "false", "no", "off")
    elif isinstance(dev_preset.get("b1_closure"), bool):
        b1 = bool(dev_preset["b1_closure"])
    else:
        b1 = True
    p2 = resolve_p2_closure_enabled()
    p3 = resolve_p3_expansion_enabled()
    prof = resolve_runtime_profile()
    ctx_ovr = str(os.getenv("LOCAL_SLM_CTX_SIZE") or "").strip()
    eff_ctx = resolve_default_ctx_size()
    gm = str(os.getenv("LOCAL_SLM_GRAMMAR_MODE") or "").strip().lower() or "gbnf"
    rec_mode = resolve_local_slm_recovery_mode()
    exp_id = str(os.getenv("LOCAL_SLM_EXPERIMENTAL_ID") or dev_preset.get("experimental_id") or "").strip()
    req_model = str(model_key or os.getenv("LOCAL_SLM_MODEL") or dev_preset.get("model_key") or "v9-active").strip()
    try:
        spec = resolve_local_slm_model_spec(req_model)
        eff_model_key = spec.model_key
        eff_model_sha = spec.sha256
    except LocalSlmRuntimeError:
        eff_model_key = req_model or "invalid"
        eff_model_sha = "unresolved"
    wire_fmt = resolve_local_slm_wire_format(model_key=eff_model_key)
    override_sha = ""
    override_path = str(os.getenv("LOCAL_SLM_MODEL_PATH") or "").strip()
    if override_path:
        try:
            op = Path(override_path).expanduser().resolve()
            if op.is_file():
                override_sha = _compute_sha256(op, force_rehash=force_rehash)
            else:
                override_sha = "missing"
        except OSError:
            override_sha = "unreadable"
    config_layer = "ss1_development_runtime_configuration" if dev_active else "repository_default_or_env"
    return {
        "config_layer": config_layer,
        "ss1_dev_baseline_active": dev_active,
        "ss1_dev_preset": str(dev_preset.get("preset_name") or "") if dev_active else "",
        "b1_closure": b1,
        "p2_closure": p2,
        "p3_expansion": p3,
        "runtime_profile": prof,
        "recovery_mode": rec_mode,
        "ctx_size_override": ctx_ovr,
        "effective_default_ctx_size": eff_ctx,
        "grammar_mode": gm,
        "wire_format": wire_fmt,
        "compact_wire_format": wire_fmt,
        "experimental_id": exp_id,
        "model_key": eff_model_key,
        "model_sha256": eff_model_sha,
        "model_override_sha256": override_sha,
    }


def _model1_fp_stat_signature(ai_dir: Path, env_config_hash: str) -> tuple[str, str, tuple[tuple[str, int, int], ...]]:
    entries: list[tuple[str, int, int]] = []
    for fname in _MODEL1_SEMANTIC_MODULE_FILES:
        fpath = ai_dir / fname
        try:
            st = fpath.stat()
            entries.append((fname, int(st.st_mtime_ns), int(st.st_size)))
        except OSError:
            entries.append((fname, -1, -1))
    return (str(ai_dir), env_config_hash, tuple(entries))


def model1_semantic_fingerprint_components(*, force_recompute: bool = False) -> dict[str, str]:
    """Checkout-path-independent, CRLF-normalized SHA-256 per semantic Model 1 module & active config."""
    global _MODEL1_FP_CACHE, _MODEL1_FP_STAT_SIG
    ai_dir = Path(__file__).resolve().parent
    eff_cfg = effective_model1_semantic_config(force_rehash=force_recompute)
    eff_cfg_sha = hashlib.sha256(json.dumps(eff_cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    stat_sig = _model1_fp_stat_signature(ai_dir, eff_cfg_sha)
    if not force_recompute:
        with _MODEL1_FP_LOCK:
            if _MODEL1_FP_CACHE is not None and _MODEL1_FP_STAT_SIG == stat_sig:
                return dict(_MODEL1_FP_CACHE)
    comps: dict[str, str] = {"__effective_semantic_config__": eff_cfg_sha}
    for fname in _MODEL1_SEMANTIC_MODULE_FILES:
        fpath = ai_dir / fname
        if fpath.is_file():
            raw = fpath.read_text(encoding="utf-8").replace("\r\n", "\n")
            comps[fname] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        else:
            comps[fname] = "missing"
    with _MODEL1_FP_LOCK:
        _MODEL1_FP_CACHE = dict(comps)
        _MODEL1_FP_STAT_SIG = stat_sig
    return comps


def compute_model1_semantic_fingerprint(*, force_recompute: bool = False) -> str:
    """Single 64-char SHA-256 digest of all Model 1 semantic modules."""
    comps = model1_semantic_fingerprint_components(force_recompute=force_recompute)
    return hashlib.sha256(json.dumps(comps, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class LlamaCppRuntimeSpec:
    release_tag: str
    asset_name: str
    url: str
    size_bytes: int
    sha256: str
    license: str
    server_binary_name: str = "llama-server.exe"
    platform_key: str = "win-cpu-x64"
    archive_format: str = "zip"


@dataclass(frozen=True)
class LocalSlmModelSpec:
    model_key: str
    role: str
    repo_id: str
    revision: str
    filename: str
    url: str
    size_bytes: int
    sha256: str
    license: str
    family: str
    param_count_b: float
    quantization: str
    supports_thinking: bool


LLAMA_CPP_RUNTIME_SPEC = LlamaCppRuntimeSpec(
    release_tag="b12470",
    asset_name="llama-b12470-bin-win-cpu-x64.zip",
    url="https://github.com/ggml-org/llama.cpp/releases/download/b12470/llama-b12470-bin-win-cpu-x64.zip",
    size_bytes=25272394,
    sha256="fc83371644b501647c253ca1e42277795eca7ed15851a218b20294275b45d67f",
    license="MIT",
    server_binary_name="llama-server.exe",
    platform_key="win-cpu-x64",
    archive_format="zip",
)

LLAMA_CPP_LINUX_X64_RUNTIME_SPEC = LlamaCppRuntimeSpec(
    release_tag="b12470",
    asset_name="llama-b12470-bin-ubuntu-x64.tar.gz",
    url="https://github.com/ggml-org/llama.cpp/releases/download/b12470/llama-b12470-bin-ubuntu-x64.tar.gz",
    size_bytes=23536192,
    sha256="84a3de67737ca598ebda239d475d21518e794db9dcf327f418b18487bd8b0261",
    license="MIT",
    server_binary_name="llama-server",
    platform_key="ubuntu-x64",
    archive_format="tar.gz",
)

LLAMA_CPP_RUNTIME_SPECS_BY_PLATFORM: dict[str, LlamaCppRuntimeSpec] = {
    "win-cpu-x64": LLAMA_CPP_RUNTIME_SPEC,
    "ubuntu-x64": LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
}


def resolve_llama_cpp_runtime_spec(platform_name: str | None = None) -> LlamaCppRuntimeSpec:
    """Resolve the pinned llama.cpp runtime spec for the host or requested platform."""
    plat = str(platform_name or sys.platform).strip().lower()
    if plat.startswith("win") or plat in ("nt", "win-cpu-x64"):
        return LLAMA_CPP_RUNTIME_SPEC
    if plat.startswith("linux") or plat in ("ubuntu-x64", "linux-x64", "posix"):
        return LLAMA_CPP_LINUX_X64_RUNTIME_SPEC
    raise LocalSlmRuntimeError(
        "MODEL_RUNTIME_UNAVAILABLE",
        f"Unsupported platform '{plat}' for pinned llama.cpp runtime (supported: win32, linux).",
    )

LOCAL_SLM_MODELS: dict[str, LocalSlmModelSpec] = {
    "qwen3-0.6b-q4_k_m": LocalSlmModelSpec(
        model_key="qwen3-0.6b-q4_k_m",
        role="primary",
        repo_id="unsloth/Qwen3-0.6B-GGUF",
        revision="50968a4468ef4233ed78cd7c3de230dd1d61a56b",
        filename="Qwen3-0.6B-Q4_K_M.gguf",
        url=(
            "https://huggingface.co/unsloth/Qwen3-0.6B-GGUF/resolve/"
            "50968a4468ef4233ed78cd7c3de230dd1d61a56b/Qwen3-0.6B-Q4_K_M.gguf"
        ),
        size_bytes=396705472,
        sha256="ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a",
        license="Apache-2.0",
        family="qwen3",
        param_count_b=0.6,
        quantization="Q4_K_M",
        supports_thinking=True,
    ),
    "qwen3-0.6b-axo-v7-q4_k_m": LocalSlmModelSpec(
        model_key="qwen3-0.6b-axo-v7-q4_k_m",
        role="finetuned",
        repo_id="local/Qwen3-0.6B-AxoV7-LoRA-Merged",
        revision="c1899de289a04d12100db370d81485cdf75e47ca+axo-v7-lora",
        filename="Qwen3-0.6B-AxoV7-Q4_K_M.gguf",
        url="",
        size_bytes=396704736,
        sha256="36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148",
        license="Apache-2.0",
        family="qwen3",
        param_count_b=0.6,
        quantization="Q4_K_M",
        supports_thinking=True,
    ),
    "qwen3-0.6b-axo-v9-q4_k_m": LocalSlmModelSpec(
        model_key="qwen3-0.6b-axo-v9-q4_k_m",
        role="finetuned",
        repo_id="local/Qwen3-0.6B-AxoV9-LoRA-Merged",
        revision="c1899de289a04d12100db370d81485cdf75e47ca+axo-v9-lora",
        filename="Qwen3-0.6B-AxoV9-Q4_K_M.gguf",
        url="",
        size_bytes=396704736,
        sha256="73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35",
        license="Apache-2.0",
        family="qwen3",
        param_count_b=0.6,
        quantization="Q4_K_M",
        supports_thinking=True,
    ),
    "qwen2.5-0.5b-instruct-q4_k_m": LocalSlmModelSpec(
        model_key="qwen2.5-0.5b-instruct-q4_k_m",
        role="comparator",
        repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        revision="9217f5db79a29953eb74d5343926648285ec7e67",
        filename="qwen2.5-0.5b-instruct-q4_k_m.gguf",
        url=(
            "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/"
            "9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf"
        ),
        size_bytes=491400032,
        sha256="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
        license="Apache-2.0",
        family="qwen2.5",
        param_count_b=0.5,
        quantization="Q4_K_M",
        supports_thinking=False,
    ),
}


class LocalSlmRuntimeError(RuntimeError):
    """Typed infrastructure error for local SLM provisioning or inference."""

    def __init__(
        self,
        reason_code: str,
        detail: str,
        *,
        status_code: int = 503,
        output_truncated: bool = False,
        finish_reason: str = "",
    ) -> None:
        super().__init__(detail)
        self.reason_code = str(reason_code)
        self.detail = str(detail)
        self.status_code = int(status_code)
        self.output_truncated = bool(output_truncated)
        self.finish_reason = str(finish_reason or "")


ACTIVE_MODEL_STATE_FILENAME = "active_model.json"


def _logged(error: LocalSlmRuntimeError) -> LocalSlmRuntimeError:
    """The HTTP answer carries only the reason code; the operator finds the file or setting to fix in the server log."""
    _log.warning("Model 1 is not available: %s", error.detail)
    return error


def read_active_local_slm_model_key(cache_dir: str | Path | None = None) -> str | None:
    """The model `active_model.json` selects, or None without that file. A file that is there must be right."""
    path = resolve_local_slm_cache_dir(cache_dir) / ACTIVE_MODEL_STATE_FILENAME
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        spec = LOCAL_SLM_MODELS[str(payload["model_key"]).strip().lower()]
        if payload["sha256"] != spec.sha256:
            raise ValueError(f"sha256 does not belong to {spec.model_key}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise _logged(LocalSlmRuntimeError(
            "INVALID_LOCAL_SLM_MODEL",
            f"{path} does not select a known model ({type(exc).__name__}: {exc}). "
            "Write it again with scripts/provision_local_slm.py --activate v9.",
        )) from exc
    return spec.model_key


def write_active_local_slm_model_key(
    model_key: str,
    *,
    reason: str = "",
    cache_dir: str | Path | None = None,
) -> Path:
    spec = resolve_local_slm_model_spec(model_key)
    root = resolve_local_slm_cache_dir(cache_dir)
    root.mkdir(parents=True, exist_ok=True)
    target = root / ACTIVE_MODEL_STATE_FILENAME
    tmp = root / f".{ACTIVE_MODEL_STATE_FILENAME}.{os.getpid()}.{threading.get_ident()}.tmp"
    payload = {
        "schema": "axo-local-slm-active-model/1",
        "model_key": spec.model_key,
        "sha256": spec.sha256,
        "reason": str(reason or "").strip(),
        "updated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return target


def _load_experimental_model_spec(model_key: str) -> LocalSlmModelSpec | None:
    """Load an optional on-disk experimental model spec without altering shipped LOCAL_SLM_MODELS."""
    env_spec = str(os.getenv("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC") or "").strip()
    candidates = [Path(env_spec).expanduser()] if env_spec else [
        resolve_local_slm_cache_dir() / "models" / model_key / "model_spec.json"
    ]
    for p in candidates:
        if not p.is_file():
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(d, dict):
                continue
            return LocalSlmModelSpec(
                model_key=str(d["model_key"]),
                role=str(d.get("role", "experimental")),
                repo_id=str(d.get("repo_id", "local/Qwen3-0.6B-AxoV10-LoRA-Merged")),
                revision=str(d.get("revision", "axo-v10-experimental")),
                filename=str(d["filename"]),
                url=str(d.get("url", "")),
                size_bytes=int(d["size_bytes"]),
                sha256=str(d["sha256"]).lower(),
                license=str(d.get("license", "Apache-2.0")),
                family=str(d.get("family", "qwen3")),
                param_count_b=float(d.get("param_count_b", 0.6)),
                quantization=str(d.get("quantization", "Q4_K_M")),
                supports_thinking=bool(d.get("supports_thinking", True)),
            )
        except Exception:
            continue
    return None


def _load_experimental_v10_spec() -> LocalSlmModelSpec | None:
    """Load an optional on-disk experimental AxoV10 model spec without altering shipped LOCAL_SLM_MODELS."""
    return _load_experimental_model_spec(V10_EXPERIMENTAL_MODEL_KEY)


def resolve_local_slm_model_spec(model_key: str | None = None) -> LocalSlmModelSpec:
    dev_preset = _active_ss1_dev_preset()
    raw = str(
        model_key
        if model_key is not None
        else (os.getenv("LOCAL_SLM_MODEL") or dev_preset.get("model_key") or "")
    ).strip().lower()
    if raw in {"", "default", "primary"}:
        raw = DEFAULT_LOCAL_SLM_MODEL_KEY
    elif raw in {"finetuned", "v7", "axo-v7"}:
        raw = FINETUNED_LOCAL_SLM_MODEL_KEY
    elif raw in {"v9", "axo-v9", "v9-default"}:
        raw = V9_LOCAL_SLM_MODEL_KEY
    elif raw in {"active", "v9-active"}:
        raw = read_active_local_slm_model_key() or V9_LOCAL_SLM_MODEL_KEY
    elif raw in {"v10", "axo-v10", "v10-exp", V10_EXPERIMENTAL_MODEL_KEY}:
        exp_spec = _load_experimental_model_spec(V10_EXPERIMENTAL_MODEL_KEY)
        if exp_spec is not None and exp_spec.model_key.lower() == V10_EXPERIMENTAL_MODEL_KEY:
            return exp_spec
        raw = V10_EXPERIMENTAL_MODEL_KEY
    elif raw in {"v10r", "axo-v10r", "v10r-exp", V10R_EXPERIMENTAL_MODEL_KEY}:
        exp_spec = _load_experimental_model_spec(V10R_EXPERIMENTAL_MODEL_KEY)
        if exp_spec is not None and exp_spec.model_key.lower() == V10R_EXPERIMENTAL_MODEL_KEY:
            return exp_spec
        raw = V10R_EXPERIMENTAL_MODEL_KEY
    elif raw == "comparator":
        raw = COMPARATOR_LOCAL_SLM_MODEL_KEY
    spec = LOCAL_SLM_MODELS.get(raw)
    if spec is None:
        exp_spec = _load_experimental_model_spec(raw)
        if exp_spec is not None and exp_spec.model_key.lower() == raw:
            return exp_spec
        raise LocalSlmRuntimeError(
            "INVALID_LOCAL_SLM_MODEL",
            f"Unsupported local SLM model '{model_key}'. Expected one of {sorted(LOCAL_SLM_MODELS)}.",
            status_code=503,
        )
    return spec


from app.runtime_paths import MODEL1_ROOT_HINT, resolve_local_slm_cache_dir  # noqa: F401

#: Server logs go to the system temp folder: the Model 1 folder may be a read-only mount.
SERVER_LOG_DIR_NAME = "axo-model1-logs"


def _env_pos_float(var_name: str, default: float) -> float:
    raw = str(os.getenv(var_name) or "").strip()
    if not raw:
        return default
    try:
        val = float(raw)
        if val > 0 and val == val and val < 1e9:
            return val
    except ValueError:
        pass
    return default


def _env_pos_int(var_name: str, default: int, *, min_val: int = 1, max_val: int = 4096) -> int:
    raw = str(os.getenv(var_name) or "").strip()
    if raw.isdigit():
        val = int(raw)
        if min_val <= val <= max_val:
            return val
    return default


def _detect_effective_cpu_limit() -> int:
    """Detect effective integer CPU budget, respecting Linux cgroup v2/v1 CPU quotas."""
    host_cpus = int(os.cpu_count() or DEFAULT_LOCAL_SLM_THREADS)
    if os.name == "nt":
        return max(1, host_cpus)
    # cgroup v2: /sys/fs/cgroup/cpu.max -> "<quota> <period>" or "max <period>"
    try:
        cpu_max = Path("/sys/fs/cgroup/cpu.max")
        if cpu_max.is_file():
            parts = cpu_max.read_text(encoding="utf-8").strip().split()
            if len(parts) == 2 and parts[0] != "max":
                quota, period = int(parts[0]), int(parts[1])
                if quota > 0 and period > 0:
                    cgroup_cpus = max(1, (quota + period - 1) // period)
                    return max(1, min(host_cpus, cgroup_cpus))
    except Exception:
        pass
    # cgroup v1: cpu.cfs_quota_us / cpu.cfs_period_us
    try:
        quota_p = Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us")
        period_p = Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
        if quota_p.is_file() and period_p.is_file():
            quota = int(quota_p.read_text(encoding="utf-8").strip())
            period = int(period_p.read_text(encoding="utf-8").strip())
            if quota > 0 and period > 0:
                cgroup_cpus = max(1, (quota + period - 1) // period)
                return max(1, min(host_cpus, cgroup_cpus))
    except Exception:
        pass
    return max(1, host_cpus)


def resolve_runtime_profile(profile: str | None = None) -> str:
    dev_prof = str(_active_ss1_dev_preset().get("runtime_profile") or "").strip()
    raw = str(
        profile
        if profile is not None
        else (os.getenv("LOCAL_SLM_RUNTIME_PROFILE") or dev_prof or DEFAULT_LOCAL_SLM_RUNTIME_PROFILE)
    ).strip().lower()
    if raw in SUPPORTED_LOCAL_SLM_RUNTIME_PROFILES:
        return raw
    return DEFAULT_LOCAL_SLM_RUNTIME_PROFILE


def resolve_default_ctx_size(ctx_size: int | None = None) -> int:
    if ctx_size is not None and ctx_size > 0:
        return int(ctx_size)
    dev_ctx = _active_ss1_dev_preset().get("ctx_size")
    default_ctx = int(dev_ctx) if isinstance(dev_ctx, int) and dev_ctx >= 512 else B2_LOCAL_SLM_CTX_SIZE
    base = default_ctx if resolve_runtime_profile() in ("b2", "p2", "p3", "p4") else DEFAULT_LOCAL_SLM_CTX_SIZE
    return _env_pos_int("LOCAL_SLM_CTX_SIZE", base, min_val=512, max_val=8192)


def resolve_default_threads(threads: int | None = None) -> int:
    if threads is not None and threads > 0:
        return int(threads)
    raw = str(os.getenv("LOCAL_SLM_THREADS") or "").strip()
    if raw.isdigit():
        val = int(raw)
        if 1 <= val <= 128:
            return val
    prof = resolve_runtime_profile()
    if prof == "p4":
        cap = P4_LOCAL_SLM_THREADS
    elif prof in ("b2", "p2", "p3"):
        cap = B2_LOCAL_SLM_THREADS
    else:
        cap = DEFAULT_LOCAL_SLM_THREADS
    return max(1, min(cap, _detect_effective_cpu_limit()))


def resolve_default_request_timeout_s(timeout_s: float | None = None) -> float:
    if timeout_s is not None and timeout_s > 0:
        return float(timeout_s)
    return _env_pos_float("LOCAL_SLM_REQUEST_TIMEOUT_S", DEFAULT_LOCAL_SLM_REQUEST_TIMEOUT_S)


def resolve_default_startup_timeout_s(timeout_s: float | None = None) -> float:
    if timeout_s is not None and timeout_s > 0:
        return float(timeout_s)
    return _env_pos_float("LOCAL_SLM_STARTUP_TIMEOUT_S", DEFAULT_LOCAL_SLM_STARTUP_TIMEOUT_S)


def resolve_default_max_queue(max_queue: int | None = None) -> int:
    if max_queue is not None and max_queue > 0:
        return int(max_queue)
    prof = resolve_runtime_profile()
    if prof in ("p2", "p3", "p4"):
        base = P2_LOCAL_SLM_MAX_QUEUE_CONSTRAINED if _detect_effective_cpu_limit() <= 4 else P2_LOCAL_SLM_MAX_QUEUE_DEFAULT
    elif prof == "b2":
        base = B2_LOCAL_SLM_MAX_QUEUE
    else:
        base = DEFAULT_LOCAL_SLM_MAX_QUEUE
    return _env_pos_int("LOCAL_SLM_MAX_QUEUE", base, min_val=1, max_val=64)


def resolve_default_batch_size(batch_size: int | None = None) -> int:
    if batch_size is not None and batch_size > 0:
        return int(batch_size)
    return _env_pos_int("LOCAL_SLM_BATCH_SIZE", DEFAULT_LOCAL_SLM_BATCH_SIZE, min_val=32, max_val=4096)


def resolve_default_ubatch_size(ubatch_size: int | None = None) -> int:
    if ubatch_size is not None and ubatch_size > 0:
        return int(ubatch_size)
    return _env_pos_int("LOCAL_SLM_UBATCH_SIZE", DEFAULT_LOCAL_SLM_UBATCH_SIZE, min_val=32, max_val=4096)


def resolve_default_parallel_slots(parallel_slots: int | None = None) -> int:
    if parallel_slots is not None and parallel_slots > 0:
        return int(parallel_slots)
    return _env_pos_int("LOCAL_SLM_PARALLEL_SLOTS", DEFAULT_LOCAL_SLM_PARALLEL_SLOTS, min_val=1, max_val=8)


def resolve_default_local_route_deadline_s(deadline_s: float | None = None) -> float:
    if deadline_s is not None and deadline_s > 0:
        return float(deadline_s)
    base = B2_LOCAL_ROUTE_DEADLINE_S if resolve_runtime_profile() in ("b2", "p2", "p3", "p4") else DEFAULT_LOCAL_ROUTE_DEADLINE_S
    return _env_pos_float("LOCAL_ROUTE_DEADLINE_S", base)


def _compute_sha256(path: Path, *, force_rehash: bool = False) -> str:
    stat = path.stat()
    key = str(path.resolve())
    if not force_rehash:
        with _SHA256_CACHE_LOCK:
            cached = _SHA256_STAT_CACHE.get(key)
            if cached and cached[0] == stat.st_size and cached[1] == stat.st_mtime_ns:
                return cached[2]
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(4 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    sha_hex = digest.hexdigest().lower()
    with _SHA256_CACHE_LOCK:
        _SHA256_STAT_CACHE[key] = (stat.st_size, stat.st_mtime_ns, sha_hex)
    return sha_hex


def _download_verified_file(
    *,
    url: str,
    dest_path: Path,
    expected_size: int,
    expected_sha256: str,
    timeout_s: float = 600.0,
) -> dict[str, Any]:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_name(f"{dest_path.name}.part.{os.getpid()}.{threading.get_ident()}")
    hasher = hashlib.sha256()
    total_bytes = 0
    started = time.perf_counter()
    try:
        with httpx.Client(follow_redirects=True, timeout=httpx.Timeout(timeout_s, connect=20.0)) as client:
            with client.stream("GET", url) as resp:
                if resp.status_code >= 400:
                    raise LocalSlmRuntimeError(
                        "MODEL_RUNTIME_UNAVAILABLE",
                        f"Download failed HTTP {resp.status_code} for {url}",
                    )
                with part_path.open("wb") as out_fh:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                        if not chunk:
                            continue
                        out_fh.write(chunk)
                        hasher.update(chunk)
                        total_bytes += len(chunk)
        actual_sha = hasher.hexdigest().lower()
        if total_bytes != expected_size:
            raise LocalSlmRuntimeError(
                "MODEL_CHECKSUM_MISMATCH",
                f"Downloaded size mismatch for {dest_path.name}: got {total_bytes}, expected {expected_size}.",
            )
        if actual_sha != expected_sha256.lower():
            raise LocalSlmRuntimeError(
                "MODEL_CHECKSUM_MISMATCH",
                f"Downloaded SHA-256 mismatch for {dest_path.name}: got {actual_sha}, expected {expected_sha256}.",
            )
        os.replace(part_path, dest_path)
    except Exception:
        try:
            if part_path.exists():
                part_path.unlink()
        except OSError:
            pass
        raise
    stat = dest_path.stat()
    with _SHA256_CACHE_LOCK:
        _SHA256_STAT_CACHE[str(dest_path.resolve())] = (stat.st_size, stat.st_mtime_ns, expected_sha256.lower())
    return {
        "downloaded": True,
        "elapsed_s": round(time.perf_counter() - started, 3),
        "size_bytes": total_bytes,
        "sha256": expected_sha256.lower(),
    }


def _find_server_executable(root_dir: Path, binary_name: str) -> Path | None:
    direct = root_dir / binary_name
    if direct.is_file():
        return direct
    for candidate in root_dir.rglob(binary_name):
        if candidate.is_file():
            return candidate
    return None


def _finalize_extracted_runtime(tmp_dir: Path, runtime_dir: Path, runtime_spec: LlamaCppRuntimeSpec, archive_name: str) -> Path:
    server_exe = _find_server_executable(tmp_dir, runtime_spec.server_binary_name)
    if server_exe is None:
        raise LocalSlmRuntimeError(
            "MODEL_RUNTIME_UNAVAILABLE",
            f"{runtime_spec.server_binary_name} not found inside {archive_name}.",
        )
    if os.name != "nt":
        try:
            mode = server_exe.stat().st_mode
            server_exe.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass
    manifest = {
        "release_tag": runtime_spec.release_tag,
        "platform_key": runtime_spec.platform_key,
        "asset_name": runtime_spec.asset_name,
        "size_bytes": runtime_spec.size_bytes,
        "sha256": runtime_spec.sha256,
        "license": runtime_spec.license,
        "server_rel_path": server_exe.relative_to(tmp_dir).as_posix(),
    }
    (tmp_dir / ".provision_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    runtime_dir.parent.mkdir(parents=True, exist_ok=True)
    # Multi-worker idempotent swap: if another worker already finished installing the verified dir, reuse it
    if runtime_dir.exists():
        existing_ok = _verify_runtime_dir(runtime_dir, runtime_spec)
        if existing_ok is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return existing_ok
        shutil.rmtree(runtime_dir, ignore_errors=True)
    try:
        os.replace(tmp_dir, runtime_dir)
    except OSError:
        existing_ok = _verify_runtime_dir(runtime_dir, runtime_spec)
        if existing_ok is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return existing_ok
        raise
    final_exe = _find_server_executable(runtime_dir, runtime_spec.server_binary_name)
    if final_exe is None:
        raise LocalSlmRuntimeError(
            "MODEL_RUNTIME_UNAVAILABLE",
            f"Server binary disappeared after extracting into {runtime_dir}.",
        )
    return final_exe


def _safe_extract_zip(zip_path: Path, runtime_dir: Path, runtime_spec: LlamaCppRuntimeSpec) -> Path:
    tmp_dir = runtime_dir.with_name(f"{runtime_dir.name}.extract.{os.getpid()}.{threading.get_ident()}")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_resolved = tmp_dir.resolve()
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.infolist():
                member_path = (tmp_dir / member.filename).resolve()
                if tmp_resolved not in member_path.parents and member_path != tmp_resolved:
                    raise LocalSlmRuntimeError(
                        "MODEL_RUNTIME_UNAVAILABLE",
                        f"Unsafe zip member path in {zip_path.name}: {member.filename}",
                    )
            zf.extractall(tmp_dir)
        return _finalize_extracted_runtime(tmp_dir, runtime_dir, runtime_spec, zip_path.name)
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise


def _safe_extract_tar_gz(tar_path: Path, runtime_dir: Path, runtime_spec: LlamaCppRuntimeSpec) -> Path:
    """Safely extract a Linux `.tar.gz` llama.cpp archive, rejecting path traversal and external symlinks."""
    tmp_dir = runtime_dir.with_name(f"{runtime_dir.name}.extract.{os.getpid()}.{threading.get_ident()}")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_resolved = tmp_dir.resolve()
    try:
        with tarfile.open(tar_path, "r:gz") as tf:
            members = tf.getmembers()
            for member in members:
                if member.name.startswith("/") or member.name.startswith("\\"):
                    raise LocalSlmRuntimeError(
                        "MODEL_RUNTIME_UNAVAILABLE",
                        f"Unsafe absolute tar member path in {tar_path.name}: {member.name}",
                    )
                member_path = (tmp_dir / member.name).resolve()
                if tmp_resolved not in member_path.parents and member_path != tmp_resolved:
                    raise LocalSlmRuntimeError(
                        "MODEL_RUNTIME_UNAVAILABLE",
                        f"Unsafe tar member path in {tar_path.name}: {member.name}",
                    )
                if member.issym() or member.islnk():
                    link_target = (member_path.parent / member.linkname).resolve()
                    if tmp_resolved not in link_target.parents and link_target != tmp_resolved:
                        raise LocalSlmRuntimeError(
                            "MODEL_RUNTIME_UNAVAILABLE",
                            f"Unsafe tar link target in {tar_path.name}: {member.name} -> {member.linkname}",
                        )
            for member in members:
                if member.isdir():
                    (tmp_dir / member.name).mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    dest = tmp_dir / member.name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    src_fh = tf.extractfile(member)
                    if src_fh is not None:
                        with src_fh, dest.open("wb") as out_fh:
                            shutil.copyfileobj(src_fh, out_fh)
                        if os.name != "nt" and member.mode:
                            try:
                                dest.chmod(member.mode & 0o777)
                            except OSError:
                                pass
                elif member.issym() and os.name != "nt":
                    dest = tmp_dir / member.name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists() or dest.is_symlink():
                        dest.unlink()
                    os.symlink(member.linkname, dest)
        return _finalize_extracted_runtime(tmp_dir, runtime_dir, runtime_spec, tar_path.name)
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise


def _safe_extract_runtime_archive(archive_path: Path, runtime_dir: Path, runtime_spec: LlamaCppRuntimeSpec) -> Path:
    if runtime_spec.archive_format == "tar.gz" or archive_path.name.endswith(".tar.gz"):
        return _safe_extract_tar_gz(archive_path, runtime_dir, runtime_spec)
    return _safe_extract_zip(archive_path, runtime_dir, runtime_spec)


def _verify_runtime_dir(runtime_dir: Path, runtime_spec: LlamaCppRuntimeSpec) -> Path | None:
    manifest_path = runtime_dir / ".provision_manifest.json"
    if not runtime_dir.is_dir() or not manifest_path.is_file():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if (
        manifest.get("release_tag") != runtime_spec.release_tag
        or manifest.get("sha256") != runtime_spec.sha256
        or manifest.get("size_bytes") != runtime_spec.size_bytes
    ):
        return None
    rel = str(manifest.get("server_rel_path") or runtime_spec.server_binary_name)
    server_exe = (runtime_dir / rel).resolve()
    # A Linux runtime unpacked on Windows has no execute permission: unpack it again from the verified archive
    if not server_exe.is_file() or (os.name != "nt" and not os.access(server_exe, os.X_OK)):
        return None
    return server_exe


@dataclass(frozen=True)
class ProvisionedLocalSlm:
    cache_dir: Path
    runtime_dir: Path
    server_executable: Path
    model_path: Path
    model_spec: LocalSlmModelSpec
    runtime_spec: LlamaCppRuntimeSpec
    downloaded_runtime: bool
    downloaded_model: bool

    def to_manifest_dict(self) -> dict[str, Any]:
        return {
            "runtime_version": LOCAL_SLM_RUNTIME_VERSION,
            "cache_dir": str(self.cache_dir),
            "runtime_dir": str(self.runtime_dir),
            "server_executable": str(self.server_executable),
            "model_path": str(self.model_path),
            "downloaded_runtime": self.downloaded_runtime,
            "downloaded_model": self.downloaded_model,
            "runtime_spec": asdict(self.runtime_spec),
            "model_spec": asdict(self.model_spec),
        }


def _verify_model_file(path: Path, model_spec: LocalSlmModelSpec, *, force_rehash: bool = False) -> None:
    if not path.is_file():
        raise LocalSlmRuntimeError(
            "MODEL_RUNTIME_UNAVAILABLE",
            f"Local SLM model {model_spec.model_key} is not provisioned at {path}.",
        )
    model_stat = path.stat()
    if model_stat.st_size != model_spec.size_bytes:
        raise LocalSlmRuntimeError(
            "MODEL_CHECKSUM_MISMATCH",
            f"Model file {path} size mismatch ({model_stat.st_size} != {model_spec.size_bytes}).",
        )
    actual_sha = _compute_sha256(path, force_rehash=force_rehash)
    if actual_sha != model_spec.sha256:
        raise LocalSlmRuntimeError(
            "MODEL_CHECKSUM_MISMATCH",
            f"Model file {path} SHA-256 mismatch ({actual_sha} != {model_spec.sha256}).",
        )


def _try_restore_model_from_backup(
    model_path: Path,
    model_spec: LocalSlmModelSpec,
    *,
    force_rehash: bool = False,
) -> bool:
    """Restore a pinned GGUF from LOCAL_SLM_MODEL_BACKUP_DIR with strict size+SHA-256 verification and atomic install."""
    raw_dirs = str(os.getenv("LOCAL_SLM_MODEL_BACKUP_DIR") or "").strip()
    if not raw_dirs:
        return False
    for raw_dir in raw_dirs.split(os.pathsep):
        d_str = raw_dir.strip()
        if not d_str:
            continue
        base_dir = Path(d_str).expanduser()
        candidates = (
            base_dir / model_spec.model_key / model_spec.filename,
            base_dir / model_spec.filename,
        )
        for cand in candidates:
            if not cand.is_file():
                continue
            try:
                _verify_model_file(cand, model_spec, force_rehash=force_rehash)
            except LocalSlmRuntimeError:
                continue
            model_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = model_path.with_name(f"{model_path.name}.{os.getpid()}.{threading.get_ident()}.bak.part")
            try:
                shutil.copy2(cand, tmp)
                _verify_model_file(tmp, model_spec, force_rehash=True)
                os.replace(tmp, model_path)
                return True
            finally:
                if tmp.exists():
                    try:
                        tmp.unlink()
                    except OSError:
                        pass
    return False


def _resolve_model_download_urls(model_spec: LocalSlmModelSpec) -> list[str]:
    urls: list[str] = []
    if model_spec.url:
        urls.append(model_spec.url)
    raw_mirrors = str(os.getenv("LOCAL_SLM_MODEL_MIRROR_URLS") or "").strip()
    if raw_mirrors:
        for part in re.split(r"[,;\s]+", raw_mirrors):
            u = part.strip()
            if u and u not in urls:
                if "{filename}" in u:
                    u = u.format(filename=model_spec.filename, model_key=model_spec.model_key)
                elif not u.endswith(".gguf"):
                    u = u.rstrip("/") + "/" + model_spec.filename
                urls.append(u)
    return urls


def ensure_local_slm_provisioned(
    *,
    model_key: str | None = None,
    cache_dir: str | Path | None = None,
    allow_download: bool = False,
    force_rehash: bool = False,
    platform_name: str | None = None,
) -> ProvisionedLocalSlm:
    """Verify or download the pinned llama.cpp runtime binary (Windows/Linux) and GGUF model."""
    model_spec = resolve_local_slm_model_spec(model_key)
    runtime_spec = resolve_llama_cpp_runtime_spec(platform_name)
    root_dir = resolve_local_slm_cache_dir(cache_dir)
    try:
        return _provision(model_spec, runtime_spec, root_dir, allow_download=allow_download, force_rehash=force_rehash)
    except LocalSlmRuntimeError as exc:
        _logged(exc)
        raise
    except OSError as exc:
        raise _logged(LocalSlmRuntimeError(
            "MODEL_RUNTIME_UNAVAILABLE",
            f"Cannot prepare Model 1 in {root_dir}: {exc}. A read-only folder must already hold the unpacked runtime.",
        )) from exc


def _provision(
    model_spec: LocalSlmModelSpec,
    runtime_spec: LlamaCppRuntimeSpec,
    root_dir: Path,
    *,
    allow_download: bool,
    force_rehash: bool,
) -> ProvisionedLocalSlm:

    override_server_bin = str(os.getenv("LOCAL_SLM_SERVER_BIN") or "").strip()
    downloaded_runtime = False
    if override_server_bin:
        server_exe = Path(override_server_bin).expanduser().resolve()
        if not server_exe.is_file():
            raise LocalSlmRuntimeError(
                "MODEL_RUNTIME_UNAVAILABLE",
                f"Configured LOCAL_SLM_SERVER_BIN does not exist: {server_exe}",
            )
        if os.name != "nt" and not os.access(server_exe, os.X_OK):
            raise LocalSlmRuntimeError(
                "MODEL_RUNTIME_UNAVAILABLE",
                f"Configured LOCAL_SLM_SERVER_BIN is not executable: {server_exe}",
            )
        runtime_dir = server_exe.parent
    else:
        runtime_dir = root_dir / "runtime" / f"llama.cpp-{runtime_spec.release_tag}-{runtime_spec.platform_key}"
        archive_path = root_dir / "archives" / runtime_spec.asset_name
        server_exe = _verify_runtime_dir(runtime_dir, runtime_spec)
        if server_exe is None:
            if archive_path.is_file():
                arch_stat = archive_path.stat()
                if arch_stat.st_size == runtime_spec.size_bytes and (
                    _compute_sha256(archive_path, force_rehash=force_rehash) == runtime_spec.sha256
                ):
                    server_exe = _safe_extract_runtime_archive(archive_path, runtime_dir, runtime_spec)
            if server_exe is None:
                if not allow_download:
                    raise LocalSlmRuntimeError(
                        "MODEL_RUNTIME_UNAVAILABLE",
                        f"Local SLM runtime {runtime_spec.release_tag} ({runtime_spec.platform_key}) is not provisioned in {runtime_dir}. {MODEL1_ROOT_HINT}",
                    )
                _download_verified_file(
                    url=runtime_spec.url,
                    dest_path=archive_path,
                    expected_size=runtime_spec.size_bytes,
                    expected_sha256=runtime_spec.sha256,
                )
                server_exe = _safe_extract_runtime_archive(archive_path, runtime_dir, runtime_spec)
                downloaded_runtime = True

    downloaded_model = False
    override_model_path = str(os.getenv("LOCAL_SLM_MODEL_PATH") or "").strip()
    if override_model_path:
        model_path = Path(override_model_path).expanduser().resolve()
        if not model_path.is_file():
            raise LocalSlmRuntimeError("MODEL_RUNTIME_UNAVAILABLE", f"LOCAL_SLM_MODEL_PATH names no file: {model_path}")
        _verify_model_file(model_path, model_spec, force_rehash=force_rehash)
    else:
        model_path = root_dir / "models" / model_spec.model_key / model_spec.filename
        if not model_path.is_file():
            env_spec_path = str(os.getenv("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC") or "").strip()
            if env_spec_path:
                sibling_gguf = Path(env_spec_path).expanduser().resolve().parent / model_spec.filename
                if sibling_gguf.is_file():
                    model_path = sibling_gguf
        if model_path.is_file():
            try:
                _verify_model_file(model_path, model_spec, force_rehash=force_rehash)
            except LocalSlmRuntimeError:
                if not allow_download:
                    raise
                model_path.unlink()

        if not model_path.is_file():
            restored = _try_restore_model_from_backup(model_path, model_spec, force_rehash=force_rehash)
            if not restored:
                dl_urls = _resolve_model_download_urls(model_spec)
                if not allow_download or not dl_urls:
                    raise LocalSlmRuntimeError(
                        "MODEL_RUNTIME_UNAVAILABLE",
                        f"Local SLM model {model_spec.model_key} is not provisioned at {model_path}. {MODEL1_ROOT_HINT}",
                    )
                last_exc: Exception | None = None
                for dl_url in dl_urls:
                    try:
                        _download_verified_file(
                            url=dl_url,
                            dest_path=model_path,
                            expected_size=model_spec.size_bytes,
                            expected_sha256=model_spec.sha256,
                        )
                        downloaded_model = True
                        last_exc = None
                        break
                    except LocalSlmRuntimeError as exc:
                        last_exc = exc
                if last_exc is not None:
                    raise last_exc

    return ProvisionedLocalSlm(
        cache_dir=root_dir,
        runtime_dir=runtime_dir,
        server_executable=server_exe,
        model_path=model_path,
        model_spec=model_spec,
        runtime_spec=runtime_spec,
        downloaded_runtime=downloaded_runtime,
        downloaded_model=downloaded_model,
    )


if os.name == "nt":
    class _PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]


    _KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _KERNEL32.GetCurrentProcess.argtypes = []
    _KERNEL32.GetCurrentProcess.restype = wintypes.HANDLE
    _KERNEL32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _KERNEL32.OpenProcess.restype = wintypes.HANDLE
    _KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
    _KERNEL32.CloseHandle.restype = wintypes.BOOL

    _PSAPI = ctypes.WinDLL("psapi", use_last_error=True)
    _PSAPI.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_PROCESS_MEMORY_COUNTERS_EX),
        wintypes.DWORD,
    ]
    _PSAPI.GetProcessMemoryInfo.restype = wintypes.BOOL
    _PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    _PROCESS_VM_READ = 0x0010


def _parse_proc_status_memory(status_text: str, pid: int) -> dict[str, float | int] | None:
    """Parse Linux `/proc/<pid>/status` memory fields (`VmRSS`, `VmHWM`, `RssAnon`/`VmData`) into standard metrics."""
    vals_kib: dict[str, int] = {}
    for line in status_text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        key = key.strip()
        if key in ("VmRSS", "VmHWM", "RssAnon", "VmData"):
            m = re.search(r"(\d+)\s*kB", rest, re.IGNORECASE)
            if m:
                vals_kib[key] = int(m.group(1))
    if "VmRSS" not in vals_kib:
        return None
    ws = vals_kib["VmRSS"] * 1024
    peak_ws = vals_kib.get("VmHWM", vals_kib["VmRSS"]) * 1024
    priv = vals_kib.get("RssAnon", vals_kib.get("VmData", vals_kib["VmRSS"])) * 1024
    return {
        "pid": int(pid),
        "working_set_bytes": ws,
        "peak_working_set_bytes": peak_ws,
        "private_bytes": priv,
        "working_set_mib": round(ws / (1024 * 1024), 2),
        "peak_working_set_mib": round(peak_ws / (1024 * 1024), 2),
        "private_mib": round(priv / (1024 * 1024), 2),
    }


def get_process_memory_info(pid: int | None = None) -> dict[str, float | int] | None:
    """Measure RSS (WorkingSetSize/VmRSS) and PrivateUsage on Windows (Win32) and Linux (`/proc/<pid>/status`)."""
    eff_pid = int(pid or os.getpid())
    if os.name != "nt":
        proc_status = Path(f"/proc/{eff_pid}/status")
        try:
            if proc_status.is_file():
                return _parse_proc_status_memory(proc_status.read_text(encoding="utf-8", errors="replace"), eff_pid)
        except OSError:
            return None
        return None
    handle = None
    close_handle = False
    try:
        if pid is None or pid == os.getpid():
            handle = _KERNEL32.GetCurrentProcess()
        else:
            handle = _KERNEL32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ, False, eff_pid)
            if not handle:
                return None
            close_handle = True
        counters = _PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = ctypes.sizeof(counters)
        ok = _PSAPI.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if not ok:
            return None
        ws = int(counters.WorkingSetSize)
        peak_ws = int(counters.PeakWorkingSetSize)
        priv = int(counters.PrivateUsage)
        return {
            "pid": eff_pid,
            "working_set_bytes": ws,
            "peak_working_set_bytes": peak_ws,
            "private_bytes": priv,
            "working_set_mib": round(ws / (1024 * 1024), 2),
            "peak_working_set_mib": round(peak_ws / (1024 * 1024), 2),
            "private_mib": round(priv / (1024 * 1024), 2),
        }
    except Exception:
        return None
    finally:
        if close_handle and handle:
            _KERNEL32.CloseHandle(handle)


def _pick_ephemeral_port() -> int:
    """Pick a bindable loopback port, skipping Windows excluded/Hyper-V dynamic ranges (WinError 10013)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return int(sock.getsockname()[1])
    except OSError:
        pass
    base = 31000 + (os.getpid() % 10000)
    for offset in range(16000):
        candidate = 31000 + ((base - 31000 + offset) % 17000)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", candidate))
                return int(candidate)
            except OSError:
                continue
    raise LocalSlmRuntimeError("MODEL_RUNTIME_UNAVAILABLE", "No bindable loopback port available on 127.0.0.1.")


def _strip_thinking_prefix(text: str) -> tuple[str, bool]:
    if "<think>" not in text:
        return text, False
    cleaned = _THINK_BLOCK_RE.sub("", text).strip()
    if "<think>" in cleaned and "</think>" not in cleaned:
        cleaned = ""
    return cleaned, True


@dataclass(frozen=True)
class LocalSlmInferenceResult:
    raw_content: str
    parsed_json: dict[str, Any]
    model_key: str
    model_sha256: str
    runtime_version: str
    server_load_time_ms: float
    inference_time_ms: float
    prompt_tokens: int | None
    completion_tokens: int | None
    thinking_stripped: bool
    server_restarted: bool
    python_rss_mib: float | None
    server_rss_mib: float | None
    combined_rss_mib: float | None
    server_peak_rss_mib: float | None
    threads: int
    ctx_size: int
    queue_wait_ms: float = 0.0
    prompt_eval_ms: float | None = None
    token_gen_ms: float | None = None
    tokens_per_sec: float | None = None
    cached_prompt_tokens: int | None = None
    json_decode_ms: float = 0.0
    cache_prompt_enabled: bool = True
    model_path: str | None = None
    model_size_bytes: int | None = None
    server_pid: int | None = None
    server_log_path: str | None = None
    finish_reason: str = ""


class LocalSlmRuntime:
    """Lazy single-instance local llama-server runtime manager."""

    def __init__(
        self,
        *,
        cache_dir: str | Path | None = None,
        allow_download: bool | None = None,
        ctx_size: int | None = None,
        max_tokens: int = DEFAULT_LOCAL_SLM_MAX_TOKENS,
        threads: int | None = None,
        request_timeout_s: float | None = None,
        startup_timeout_s: float | None = None,
        max_queue: int | None = None,
        batch_size: int | None = None,
        ubatch_size: int | None = None,
        parallel_slots: int | None = None,
    ) -> None:
        self.cache_dir = resolve_local_slm_cache_dir(cache_dir)
        if allow_download is None:
            allow_download = os.getenv("LOCAL_SLM_AUTO_DOWNLOAD") == "1"
        self.allow_download = bool(allow_download)
        self._explicit_ctx_size = int(ctx_size) if (ctx_size is not None and ctx_size > 0) else None
        self._explicit_threads = int(threads) if (threads is not None and threads > 0) else None
        self._explicit_max_queue = int(max_queue) if (max_queue is not None and max_queue > 0) else None
        self.ctx_size = resolve_default_ctx_size(ctx_size)
        self.max_tokens = int(max_tokens)
        self.threads = resolve_default_threads(threads)
        self.request_timeout_s = resolve_default_request_timeout_s(request_timeout_s)
        self.startup_timeout_s = resolve_default_startup_timeout_s(startup_timeout_s)
        self.max_queue = resolve_default_max_queue(max_queue)
        self.batch_size = resolve_default_batch_size(batch_size)
        self.ubatch_size = resolve_default_ubatch_size(ubatch_size)
        self.parallel_slots = resolve_default_parallel_slots(parallel_slots)

        self._queue_lock = threading.Lock()
        self._pending_count = 0
        self._infer_semaphore = threading.Semaphore(self.parallel_slots)
        self._proc_lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._http_conn: http.client.HTTPConnection | None = None
        self._http_port: int | None = None
        self._log_file: Any = None
        self._port: int | None = None
        self._active_model_key: str | None = None
        self._active_ctx_size: int | None = None
        self._active_threads: int | None = None
        self._active_runtime_profile: str | None = None
        self._provisioned: ProvisionedLocalSlm | None = None
        self._last_load_ms: float = 0.0
        self._last_log_path: Path | None = None
        self._crash_recovery_count: int = 0
        self._timeout_recovery_count: int = 0
        self._ema_infer_ms: float | None = None
        self._warmup_stats: dict[str, Any] = {
            "completed": False,
            "calls": 0,
            "load_time_ms": None,
            "inference_time_ms": None,
        }

    def _build_loaded_model_identity_locked(
        self,
        *,
        alive: bool,
        pid: int | None,
        force_rehash: bool = False,
    ) -> dict[str, Any] | None:
        prov = self._provisioned
        if prov is None:
            return None
        model_path = prov.model_path
        actual_size: int | None = None
        actual_sha: str | None = None
        if model_path.is_file():
            try:
                actual_size = int(model_path.stat().st_size)
                actual_sha = _compute_sha256(model_path, force_rehash=force_rehash)
            except OSError:
                actual_size = None
                actual_sha = None
        return {
            "model_key": prov.model_spec.model_key,
            "filename": prov.model_spec.filename,
            "model_path": str(model_path),
            "model_size_bytes": actual_size,
            "expected_size_bytes": prov.model_spec.size_bytes,
            "expected_sha256": prov.model_spec.sha256,
            "actual_disk_sha256": actual_sha,
            "sha256_matches_spec": bool(actual_sha == prov.model_spec.sha256),
            "runtime_release_tag": prov.runtime_spec.release_tag,
            "server_executable": str(prov.server_executable),
            "last_log_path": str(self._last_log_path) if self._last_log_path is not None else None,
            "server_alive": alive,
            "server_pid": pid,
        }

    def loaded_model_identity(self, *, force_rehash: bool = False) -> dict[str, Any] | None:
        """Return verified metadata for the last provisioned/loaded GGUF model (even after shutdown)."""
        with self._proc_lock:
            alive = self._proc is not None and self._proc.poll() is None
            pid = self._proc.pid if alive and self._proc is not None else None
            return self._build_loaded_model_identity_locked(alive=alive, pid=pid, force_rehash=force_rehash)

    def status(self) -> dict[str, Any]:
        with self._queue_lock:
            queue_depth = self._pending_count
        with self._proc_lock:
            alive = self._proc is not None and self._proc.poll() is None
            pid = self._proc.pid if alive and self._proc is not None else None
            server_mem = get_process_memory_info(pid) if pid else None
            py_mem = get_process_memory_info(None)
            loaded_identity = self._build_loaded_model_identity_locked(alive=alive, pid=pid, force_rehash=False)
            try:
                plat_key = resolve_llama_cpp_runtime_spec().platform_key
            except LocalSlmRuntimeError:
                plat_key = str(sys.platform)
            return {
                "runtime_version": LOCAL_SLM_RUNTIME_VERSION,
                "platform_key": plat_key,
                "cache_dir": str(self.cache_dir),
                "server_alive": alive,
                "server_pid": pid,
                "port": self._port if alive else None,
                "active_model_key": self._active_model_key if alive else None,
                "active_ctx_size": self._active_ctx_size if alive else None,
                "active_threads": self._active_threads if alive else None,
                "loaded_model_identity": loaded_identity,
                "batch_size": self.batch_size,
                "ubatch_size": self.ubatch_size,
                "parallel_slots": self.parallel_slots,
                "queue_depth": queue_depth,
                "max_queue": self.max_queue,
                "last_load_ms": self._last_load_ms,
                "crash_recovery_count": self._crash_recovery_count,
                "timeout_recovery_count": self._timeout_recovery_count,
                "ema_infer_ms": round(self._ema_infer_ms, 2) if self._ema_infer_ms is not None else None,
                "warmup": dict(self._warmup_stats),
                "model1_semantic_fingerprint": compute_model1_semantic_fingerprint(),
                "python_memory": py_mem,
                "server_memory": server_mem,
            }

    def health_check(self, timeout_s: float = 1.0) -> dict[str, Any]:
        """Probe live llama-server `/health` endpoint without spawning a process."""
        with self._proc_lock:
            alive = self._proc is not None and self._proc.poll() is None
            port = self._port if alive else None
            model_key = self._active_model_key if alive else None
        if not alive or port is None:
            return {"ready": False, "state": "idle", "port": None, "active_model_key": None}
        conn: http.client.HTTPConnection | None = None
        t0 = time.perf_counter()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=max(0.1, float(timeout_s)))
            conn.request("GET", "/health")
            resp = conn.getresponse()
            resp.read()
            ok = resp.status == 200
            return {
                "ready": ok,
                "state": "healthy" if ok else f"http_{resp.status}",
                "http_status": int(resp.status),
                "port": port,
                "active_model_key": model_key,
                "probe_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        except Exception as exc:
            return {
                "ready": False,
                "state": "unreachable",
                "error": str(exc),
                "port": port,
                "active_model_key": model_key,
                "probe_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _close_log_file_locked(self) -> None:
        if self._log_file is not None:
            try:
                self._log_file.close()
            except Exception:
                pass
            self._log_file = None

    def _close_http_conn(self) -> None:
        conn = self._http_conn
        self._http_conn = None
        self._http_port = None
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    def _stop_server_locked(self) -> None:
        self._close_http_conn()
        proc = self._proc
        self._proc = None
        self._port = None
        self._active_model_key = None
        self._active_ctx_size = None
        self._active_threads = None
        self._active_runtime_profile = None
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3.0)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=2.0)
            except Exception:
                pass
        self._close_log_file_locked()

    def shutdown(self) -> None:
        with self._proc_lock:
            self._stop_server_locked()

    def force_kill_server(self) -> int | None:
        """Kill active llama-server.exe immediately (for fault-recovery testing)."""
        with self._proc_lock:
            self._close_http_conn()
            proc = self._proc
            if proc is None:
                return None
            pid = proc.pid
            try:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=3.0)
            finally:
                self._proc = None
                self._port = None
                self._close_log_file_locked()
            return pid

    def _ensure_server_running_locked(
        self,
        *,
        model_key: str | None,
        ctx_size: int,
        threads: int,
        allow_download: bool,
    ) -> tuple[ProvisionedLocalSlm, int, float, bool]:
        spec = resolve_local_slm_model_spec(model_key)
        provisioned = ensure_local_slm_provisioned(
            model_key=spec.model_key,
            cache_dir=self.cache_dir,
            allow_download=allow_download,
        )
        restarted = False
        if self._proc is not None and self._proc.poll() is not None:
            self._crash_recovery_count += 1
            self._stop_server_locked()
            restarted = True

        eff_profile = resolve_runtime_profile()
        ctx_ok = (
            self._active_ctx_size is not None and self._active_ctx_size >= ctx_size
            if eff_profile in ("p2", "p3", "p4")
            else self._active_ctx_size == ctx_size
        )
        if (
            self._proc is not None
            and self._proc.poll() is None
            and self._port is not None
            and self._active_model_key == spec.model_key
            and ctx_ok
            and self._active_threads == threads
            and self._active_runtime_profile == eff_profile
        ):
            self._provisioned = provisioned
            return provisioned, self._port, 0.0, restarted

        if self._proc is not None:
            self._stop_server_locked()
            restarted = True

        port = _pick_ephemeral_port()
        try:
            log_dir = Path(tempfile.gettempdir()) / SERVER_LOG_DIR_NAME
            log_path = log_dir / f"llama-server-{spec.model_key}-{os.getpid()}.log"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_fh = log_path.open("wb")
        except OSError as exc:
            raise LocalSlmRuntimeError(
                "MODEL_RUNTIME_UNAVAILABLE",
                "Local model runtime log directory is not writable.",
            ) from exc
        self._last_log_path = log_path
        cmd = [
            str(provisioned.server_executable),
            "-m",
            str(provisioned.model_path),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "-c",
            str(ctx_size),
            "-t",
            str(threads),
            "-b",
            str(self.batch_size),
            "-ub",
            str(self.ubatch_size),
            "-np",
            str(self.parallel_slots),
            "--jinja",
            "--no-webui",
        ]
        if spec.supports_thinking:
            cmd.extend(["--reasoning", "off"])
        if eff_profile in ("b2", "p2", "p3", "p4"):
            cmd.extend(["--no-slots"])

        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        started = time.perf_counter()
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(provisioned.server_executable.parent),
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                creationflags=creationflags,
            )
        except Exception as exc:
            log_fh.close()
            raise LocalSlmRuntimeError(
                "MODEL_RUNTIME_UNAVAILABLE",
                f"Failed to spawn {provisioned.server_executable.name}: {exc}",
            ) from exc

        self._proc = proc
        self._log_file = log_fh
        self._port = port
        self._active_model_key = spec.model_key
        self._active_ctx_size = ctx_size
        self._active_threads = threads
        self._active_runtime_profile = eff_profile
        self._provisioned = provisioned

        deadline = started + self.startup_timeout_s
        last_err = ""
        while time.perf_counter() < deadline:
            if proc.poll() is not None:
                rc = proc.returncode
                self._stop_server_locked()
                tail = ""
                try:
                    tail = log_path.read_text(encoding="utf-8", errors="replace")[-600:]
                except Exception:
                    pass
                raise LocalSlmRuntimeError(
                    "LOCAL_SLM_PROCESS_CRASHED",
                    f"llama-server exited during startup (code {rc}): {tail.strip()}",
                )
            conn: http.client.HTTPConnection | None = None
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1.0)
                conn.request("GET", "/health")
                resp = conn.getresponse()
                resp.read()
                if resp.status == 200:
                    load_ms = round((time.perf_counter() - started) * 1000.0, 2)
                    self._last_load_ms = load_ms
                    return provisioned, port, load_ms, True
                last_err = f"HTTP {resp.status}"
            except Exception as exc:
                last_err = str(exc)
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
            time.sleep(0.1)

        self._stop_server_locked()
        raise LocalSlmRuntimeError(
            "LOCAL_SLM_TIMEOUT",
            f"llama-server failed health check within {self.startup_timeout_s}s ({last_err}).",
            status_code=504,
        )

    def warmup(
        self,
        *,
        model_key: str | None = None,
        ctx_size: int | None = None,
        threads: int | None = None,
        allow_download: bool | None = None,
        run_dummy_inference: bool = True,
    ) -> dict[str, Any]:
        """Pre-start llama-server and optionally run 1 minimal warmup completion without affecting EMA latency."""
        eff_ctx = int(
            ctx_size
            or (self._explicit_ctx_size if self._explicit_ctx_size is not None else resolve_default_ctx_size())
        )
        eff_threads = int(
            threads
            or (self._explicit_threads if self._explicit_threads is not None else resolve_default_threads())
        )
        eff_allow_dl = self.allow_download if allow_download is None else bool(allow_download)
        with self._proc_lock:
            _, _, load_ms, _ = self._ensure_server_running_locked(
                model_key=model_key,
                ctx_size=eff_ctx,
                threads=eff_threads,
                allow_download=eff_allow_dl,
            )
        infer_ms: float | None = None
        if run_dummy_inference:
            res = self.chat_completion_json(
                messages=[
                    {"role": "system", "content": "Reply with {} only."},
                    {"role": "user", "content": "{}"},
                ],
                grammar='root ::= "{}"\n',
                cache_prompt=False,
                model_key=model_key,
                ctx_size=eff_ctx,
                max_tokens=8,
                threads=eff_threads,
                temperature=0.0,
                seed=42,
                allow_download=eff_allow_dl,
                record_ema=False,
            )
            infer_ms = float(res.inference_time_ms)
        with self._queue_lock:
            calls = int(self._warmup_stats.get("calls") or 0) + 1
            self._warmup_stats = {
                "completed": True,
                "calls": calls,
                "load_time_ms": round(float(load_ms), 2),
                "inference_time_ms": round(infer_ms, 2) if infer_ms is not None else None,
            }
            return dict(self._warmup_stats)

    def chat_completion_json(
        self,
        *,
        messages: list[dict[str, str]],
        json_schema: dict[str, Any] | None = None,
        schema_name: str = "slm_response",
        grammar: str | None = None,
        cache_prompt: bool = True,
        model_key: str | None = None,
        ctx_size: int | None = None,
        max_tokens: int | None = None,
        threads: int | None = None,
        timeout_s: float | None = None,
        deadline_monotonic: float | None = None,
        temperature: float = 0.0,
        seed: int = 42,
        repeat_penalty: float | None = None,
        allow_download: bool | None = None,
        record_ema: bool = True,
    ) -> LocalSlmInferenceResult:
        eff_ctx = int(
            ctx_size
            or (self._explicit_ctx_size if self._explicit_ctx_size is not None else resolve_default_ctx_size())
        )
        eff_max_tokens = int(max_tokens or self.max_tokens)
        eff_threads = int(
            threads
            or (self._explicit_threads if self._explicit_threads is not None else resolve_default_threads())
        )
        eff_timeout = float(timeout_s or self.request_timeout_s)
        eff_max_queue = (
            self._explicit_max_queue if self._explicit_max_queue is not None else resolve_default_max_queue()
        )
        eff_allow_dl = self.allow_download if allow_download is None else bool(allow_download)

        if deadline_monotonic is not None:
            rem_initial = deadline_monotonic - time.perf_counter()
            if rem_initial <= 0.05:
                raise LocalSlmRuntimeError(
                    "LOCAL_SLM_TIMEOUT",
                    "Local SLM request deadline already exhausted before enqueue.",
                    status_code=504,
                )

        # Work that cannot end before its deadline is refused, not started: a timeout stops llama-server, and everybody
        # behind it then waits for the model to load again.
        deadline_admission = os.getenv("LOCAL_SLM_DEADLINE_ADMISSION", "1").strip() != "0"

        with self._queue_lock:
            had_queue = self._pending_count > 0
            if self._pending_count >= eff_max_queue:
                raise LocalSlmRuntimeError(
                    "LOCAL_SLM_BUSY",
                    f"Local SLM queue limit reached (max_queue={eff_max_queue}).",
                    status_code=503,
                )
            if (
                deadline_admission
                and deadline_monotonic is not None
                and self._pending_count > 0
                and self._ema_infer_ms is not None
            ):
                slots = max(1, self.parallel_slots)
                batches_ahead = (self._pending_count + slots - 1) // slots
                # Everything ahead of it, then its own answer.
                est_finish_s = (batches_ahead + 1) * (float(self._ema_infer_ms) / 1000.0)
                rem_now = deadline_monotonic - time.perf_counter()
                if rem_now <= est_finish_s:
                    raise LocalSlmRuntimeError(
                        "LOCAL_SLM_BUSY",
                        (
                            f"Local SLM queue saturated for remaining deadline "
                            f"(pending={self._pending_count}, ema_ms={self._ema_infer_ms:.0f}, rem_s={rem_now:.2f})."
                        ),
                        status_code=503,
                    )
            self._pending_count += 1

        wait_t0 = time.perf_counter()
        acquired = False
        try:
            acq_timeout = eff_timeout
            if deadline_monotonic is not None:
                rem_before_acq = deadline_monotonic - time.perf_counter()
                if rem_before_acq <= 0.05:
                    raise LocalSlmRuntimeError(
                        "LOCAL_SLM_TIMEOUT",
                        "Local SLM request deadline exhausted while waiting for inference slot.",
                        status_code=504,
                    )
                acq_timeout = min(eff_timeout, rem_before_acq)
            acquired = self._infer_semaphore.acquire(timeout=acq_timeout)
            if not acquired:
                raise LocalSlmRuntimeError(
                    "LOCAL_SLM_TIMEOUT",
                    f"Local SLM queue wait exceeded timeout ({acq_timeout:.2f}s).",
                    status_code=504,
                )
            queue_wait_ms = round((time.perf_counter() - wait_t0) * 1000.0, 3)
            eff_req_timeout = eff_timeout
            if deadline_monotonic is not None:
                rem_after_acq = deadline_monotonic - time.perf_counter()
                if rem_after_acq <= 0.05:
                    raise LocalSlmRuntimeError(
                        "LOCAL_SLM_TIMEOUT",
                        f"Local SLM request deadline exhausted after queue wait ({queue_wait_ms:.1f} ms).",
                        status_code=504,
                    )
                # Only after a real wait: an idle server always tries, so one slow answer cannot lock everybody out.
                ema_ms = self._ema_infer_ms
                if deadline_admission and had_queue and ema_ms is not None and rem_after_acq * 1000.0 <= ema_ms:
                    raise LocalSlmRuntimeError(
                        "LOCAL_SLM_BUSY",
                        f"Local SLM queue wait ({queue_wait_ms:.1f} ms) left too little time for one inference "
                        f"(ema_ms={ema_ms:.0f}, rem_s={rem_after_acq:.2f}).",
                        status_code=503,
                    )
                eff_req_timeout = min(eff_timeout, rem_after_acq)
            infer_res = self._run_single_inference(
                messages=messages,
                json_schema=json_schema,
                schema_name=schema_name,
                grammar=grammar,
                cache_prompt=bool(cache_prompt),
                model_key=model_key,
                ctx_size=eff_ctx,
                max_tokens=eff_max_tokens,
                threads=eff_threads,
                timeout_s=eff_req_timeout,
                temperature=temperature,
                seed=seed,
                repeat_penalty=repeat_penalty,
                allow_download=eff_allow_dl,
                queue_wait_ms=queue_wait_ms,
            )
            if record_ema:
                with self._queue_lock:
                    prev_ema = self._ema_infer_ms
                    self._ema_infer_ms = (
                        float(infer_res.inference_time_ms)
                        if prev_ema is None
                        else (0.75 * float(prev_ema) + 0.25 * float(infer_res.inference_time_ms))
                    )
            return infer_res
        finally:
            if acquired:
                self._infer_semaphore.release()
            with self._queue_lock:
                self._pending_count = max(0, self._pending_count - 1)

    def _post_completion_keepalive(self, port: int, raw_payload: bytes, timeout_s: float) -> tuple[int, bytes]:
        """POST to llama-server reusing a keep-alive loopback socket (single-slot) or fresh socket (multi-slot)."""
        if self.parallel_slots > 1:
            headers = {"Content-Type": "application/json", "Connection": "close"}
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout_s)
            try:
                conn.request("POST", "/v1/chat/completions", body=raw_payload, headers=headers)
                resp = conn.getresponse()
                return int(resp.status), resp.read()
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
        headers = {"Content-Type": "application/json", "Connection": "keep-alive"}
        for attempt in range(2):
            conn = self._http_conn if (self._http_conn is not None and self._http_port == port) else None
            reused = conn is not None
            if conn is None:
                self._close_http_conn()
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout_s)
                self._http_conn = conn
                self._http_port = port
            else:
                conn.timeout = timeout_s
                if conn.sock is not None:
                    conn.sock.settimeout(timeout_s)
            try:
                conn.request("POST", "/v1/chat/completions", body=raw_payload, headers=headers)
                resp = conn.getresponse()
                resp_status = int(resp.status)
                resp_bytes = resp.read()
                if resp.will_close:
                    self._close_http_conn()
                return resp_status, resp_bytes
            except (TimeoutError, socket.timeout):
                self._close_http_conn()
                raise
            except (http.client.HTTPException, OSError) as exc:
                self._close_http_conn()
                # If the server process actually exited, fail immediately. A REUSED socket the idle server already closed
                # (Windows: 10053 aborted / 10054 reset / broken pipe / remote disconnect) is stale, not a crash; the
                # transient 10013 also gets one retry. Live acceptance: idle > server keep-alive (~5 s) hit 10053 every time.
                proc_dead = self._proc is not None and self._proc.poll() is not None
                if attempt == 0 and not proc_dead and (reused or "10013" in str(exc)):
                    time.sleep(0.05)
                    continue
                raise

    def _run_single_inference(
        self,
        *,
        messages: list[dict[str, str]],
        json_schema: dict[str, Any] | None,
        schema_name: str,
        grammar: str | None,
        cache_prompt: bool,
        model_key: str | None,
        ctx_size: int,
        max_tokens: int,
        threads: int,
        timeout_s: float,
        temperature: float,
        seed: int,
        repeat_penalty: float | None = None,
        allow_download: bool = False,
        queue_wait_ms: float = 0.0,
    ) -> LocalSlmInferenceResult:
        with self._proc_lock:
            provisioned, port, load_ms, restarted = self._ensure_server_running_locked(
                model_key=model_key,
                ctx_size=ctx_size,
                threads=threads,
                allow_download=allow_download,
            )
            server_pid = self._proc.pid if self._proc is not None else None
            eff_ctx_active = int(self._active_ctx_size or ctx_size)

        payload: dict[str, Any] = {
            "model": provisioned.model_spec.model_key,
            "messages": messages,
            "temperature": float(temperature),
            "top_p": 1.0,
            "seed": int(seed),
            "max_tokens": int(max_tokens),
            "cache_prompt": bool(cache_prompt),
            "stream": False,
        }
        if resolve_runtime_profile() in ("b2", "p2", "p3", "p4") and float(temperature) <= 0.0:
            payload["samplers"] = ["top_k"]
            payload["top_k"] = 1
        if repeat_penalty is not None:
            payload["repeat_penalty"] = float(repeat_penalty)
        if provisioned.model_spec.supports_thinking:
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        if grammar is not None:
            payload["grammar"] = grammar
        elif json_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": schema_name,
                    "strict": True,
                    "schema": json_schema,
                },
            }
        else:
            payload["response_format"] = {"type": "json_object"}

        raw_payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        infer_start = time.perf_counter()
        try:
            resp_status, resp_bytes = self._post_completion_keepalive(port, raw_payload, timeout_s)
        except (TimeoutError, socket.timeout) as exc:
            with self._proc_lock:
                self._timeout_recovery_count += 1
                self._stop_server_locked()
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_TIMEOUT",
                f"Local SLM request timed out after {timeout_s:.1f}s: {exc}",
                status_code=504,
            ) from exc
        except (http.client.HTTPException, OSError) as exc:
            with self._proc_lock:
                if self._proc is not None and self._proc.poll() is not None:
                    self._crash_recovery_count += 1
                self._stop_server_locked()
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_PROCESS_CRASHED",
                f"Local SLM loopback HTTP communication failed: {exc}",
                status_code=503,
            ) from exc

        infer_ms = round((time.perf_counter() - infer_start) * 1000.0, 2)
        resp_text = resp_bytes.decode("utf-8", errors="replace")
        if resp_status >= 400:
            low_err = resp_text.lower()
            if resp_status == 400 and (
                "exceed_context_size" in low_err
                or "context size" in low_err
                or "n_ctx" in low_err
            ):
                raise LocalSlmRuntimeError(
                    "LOCAL_SLM_CONTEXT_OVERFLOW",
                    f"llama-server context size {eff_ctx_active} exceeded: {resp_text[:300]}",
                    status_code=422,
                )
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_RESPONSE_INVALID",
                f"llama-server returned HTTP {resp_status}: {resp_text[:300]}",
                status_code=502,
            )

        dec_t0 = time.perf_counter()
        finish_reason = ""
        try:
            body = json.loads(resp_text)
            choices = body.get("choices") or []
            choice0 = choices[0] or {}
            finish_reason = str(choice0.get("finish_reason") or "").strip()
            message = choice0.get("message") or {}
            raw_content = str(message.get("content") or "").strip()
        except Exception as exc:
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_RESPONSE_INVALID",
                f"Malformed JSON envelope from llama-server: {exc}",
                status_code=502,
            ) from exc

        cleaned, thinking_stripped = _strip_thinking_prefix(raw_content)
        is_trunc = finish_reason.lower() == "length"
        if not cleaned:
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_RESPONSE_INVALID",
                "Local SLM returned empty JSON content (or truncated thinking block).",
                status_code=502,
                output_truncated=is_trunc or ("<think>" in raw_content and "</think>" not in raw_content),
                finish_reason=finish_reason,
            )
        try:
            parsed_json = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_RESPONSE_INVALID",
                f"Local SLM content is not valid JSON: {exc}; content={cleaned[:200]}",
                status_code=502,
                output_truncated=is_trunc,
                finish_reason=finish_reason,
            ) from exc
        json_decode_ms = round((time.perf_counter() - dec_t0) * 1000.0, 3)
        if not isinstance(parsed_json, dict):
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_RESPONSE_INVALID",
                "Local SLM JSON root must be an object.",
                status_code=502,
            )

        usage = body.get("usage") or {}
        timings = body.get("timings") or {}
        py_mem = get_process_memory_info(None)
        srv_mem = get_process_memory_info(server_pid)
        py_rss = py_mem["working_set_mib"] if py_mem else None
        srv_rss = srv_mem["working_set_mib"] if srv_mem else None
        srv_peak = srv_mem["peak_working_set_mib"] if srv_mem else None
        combined = (
            round(float(py_rss) + float(srv_rss), 2)
            if py_rss is not None and srv_rss is not None
            else None
        )

        actual_model_size = int(provisioned.model_path.stat().st_size)
        actual_model_sha = _compute_sha256(provisioned.model_path, force_rehash=False)
        if actual_model_sha != provisioned.model_spec.sha256:
            raise LocalSlmRuntimeError(
                "MODEL_CHECKSUM_MISMATCH",
                f"Active model {provisioned.model_path} SHA-256 mismatch: {actual_model_sha} != {provisioned.model_spec.sha256}.",
                status_code=503,
            )

        return LocalSlmInferenceResult(
            raw_content=cleaned,
            parsed_json=parsed_json,
            model_key=provisioned.model_spec.model_key,
            model_sha256=actual_model_sha,
            runtime_version=LOCAL_SLM_RUNTIME_VERSION,
            server_load_time_ms=load_ms,
            inference_time_ms=infer_ms,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            thinking_stripped=thinking_stripped,
            server_restarted=restarted,
            python_rss_mib=py_rss,
            server_rss_mib=srv_rss,
            combined_rss_mib=combined,
            server_peak_rss_mib=srv_peak,
            threads=threads,
            ctx_size=eff_ctx_active,
            queue_wait_ms=queue_wait_ms,
            prompt_eval_ms=round(float(timings["prompt_ms"]), 3) if timings.get("prompt_ms") is not None else None,
            token_gen_ms=round(float(timings["predicted_ms"]), 3) if timings.get("predicted_ms") is not None else None,
            tokens_per_sec=round(float(timings["predicted_per_second"]), 2) if timings.get("predicted_per_second") is not None else None,
            cached_prompt_tokens=int(timings["cache_n"]) if timings.get("cache_n") is not None else None,
            json_decode_ms=json_decode_ms,
            cache_prompt_enabled=bool(cache_prompt),
            model_path=str(provisioned.model_path),
            model_size_bytes=actual_model_size,
            server_pid=server_pid,
            server_log_path=str(self._last_log_path) if self._last_log_path is not None else None,
            finish_reason=finish_reason,
        )


def build_local_slm_cache_identity(
    *,
    exact_input_text: str,
    model_key: str,
    model_sha256: str,
    runtime_version: str = LOCAL_SLM_RUNTIME_VERSION,
    strategy: str,
    schema_version: str,
    schema_sha256: str,
    grounding_policy_version: str,
    parser_version: str,
    capability_identity: dict[str, Any] | str,
    namespace: str = LOCAL_SLM_CACHE_NAMESPACE,
    model1_semantic_fingerprint: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Compute a deterministic cache identity binding all SLM/grounding fields and Model 1 semantic fingerprint."""
    input_sha256 = hashlib.sha256(exact_input_text.encode("utf-8")).hexdigest()
    eff_m1_fp = (
        str(model1_semantic_fingerprint)
        if model1_semantic_fingerprint is not None
        else compute_model1_semantic_fingerprint()
    )
    metadata: dict[str, Any] = {
        "namespace": str(namespace),
        "exact_input_sha256": input_sha256,
        "model_key": str(model_key),
        "model_sha256": str(model_sha256),
        "runtime_version": str(runtime_version),
        "strategy": str(strategy),
        "schema_version": str(schema_version),
        "schema_sha256": str(schema_sha256),
        "grounding_policy_version": str(grounding_policy_version),
        "parser_version": str(parser_version),
        "capability_identity": capability_identity,
        "model1_semantic_fingerprint": eff_m1_fp,
    }
    digest = hashlib.sha256(json.dumps(metadata, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return digest, metadata


class LocalSlmExtractionCache:
    """Thread-safe bounded LRU cache for verified local SLM extraction results."""

    def __init__(self, max_entries: int = 256) -> None:
        self.max_entries = max(1, int(max_entries))
        self._lock = threading.Lock()
        self._entries: OrderedDict[str, Any] = OrderedDict()

    def get(self, cache_key: str) -> Any | None:
        with self._lock:
            val = self._entries.get(cache_key)
            if val is not None:
                self._entries.move_to_end(cache_key)
            return val

    def put(self, cache_key: str, value: Any) -> None:
        with self._lock:
            self._entries[cache_key] = value
            self._entries.move_to_end(cache_key)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)


_GLOBAL_RUNTIMES_LOCK = threading.Lock()
_GLOBAL_RUNTIME: LocalSlmRuntime | None = None
_GLOBAL_EXTRACTION_CACHE = LocalSlmExtractionCache(max_entries=256)


def get_shared_local_slm_runtime() -> LocalSlmRuntime:
    global _GLOBAL_RUNTIME
    with _GLOBAL_RUNTIMES_LOCK:
        if _GLOBAL_RUNTIME is None:
            _GLOBAL_RUNTIME = LocalSlmRuntime()
        return _GLOBAL_RUNTIME


def get_shared_local_slm_extraction_cache() -> LocalSlmExtractionCache:
    return _GLOBAL_EXTRACTION_CACHE


def shutdown_global_local_slm_runtimes() -> None:
    global _GLOBAL_RUNTIME
    with _GLOBAL_RUNTIMES_LOCK:
        runtime = _GLOBAL_RUNTIME
        _GLOBAL_RUNTIME = None
    if runtime is not None:
        runtime.shutdown()


atexit.register(shutdown_global_local_slm_runtimes)


__all__ = [
    "ACTIVE_MODEL_STATE_FILENAME",
    "B2_LOCAL_ROUTE_DEADLINE_S",
    "B2_LOCAL_SLM_CTX_SIZE",
    "B2_LOCAL_SLM_MAX_QUEUE",
    "B2_LOCAL_SLM_THREADS",
    "COMPARATOR_LOCAL_SLM_MODEL_KEY",
    "DEFAULT_LOCAL_ROUTE_DEADLINE_S",
    "DEFAULT_LOCAL_SLM_BATCH_SIZE",
    "DEFAULT_LOCAL_SLM_CTX_SIZE",
    "DEFAULT_LOCAL_SLM_MAX_QUEUE",
    "DEFAULT_LOCAL_SLM_MAX_TOKENS",
    "DEFAULT_LOCAL_SLM_MODEL_KEY",
    "DEFAULT_LOCAL_SLM_PARALLEL_SLOTS",
    "DEFAULT_LOCAL_SLM_REQUEST_TIMEOUT_S",
    "DEFAULT_LOCAL_SLM_RUNTIME_PROFILE",
    "DEFAULT_LOCAL_SLM_STARTUP_TIMEOUT_S",
    "DEFAULT_LOCAL_SLM_THREADS",
    "DEFAULT_LOCAL_SLM_UBATCH_SIZE",
    "FINETUNED_LOCAL_SLM_MODEL_KEY",
    "LLAMA_CPP_LINUX_X64_RUNTIME_SPEC",
    "LLAMA_CPP_RUNTIME_SPEC",
    "LLAMA_CPP_RUNTIME_SPECS_BY_PLATFORM",
    "LOCAL_SLM_CACHE_NAMESPACE",
    "LOCAL_SLM_CACHE_V9_NAMESPACE",
    "LOCAL_SLM_MODELS",
    "LOCAL_SLM_RUNTIME_VERSION",
    "LOCAL_SLM_RUNTIME_V9_VERSION",
    "LlamaCppRuntimeSpec",
    "LocalSlmExtractionCache",
    "LocalSlmInferenceResult",
    "LocalSlmModelSpec",
    "LocalSlmRuntime",
    "LocalSlmRuntimeError",
    "P2_LOCAL_SLM_MAX_QUEUE_CONSTRAINED",
    "P2_LOCAL_SLM_MAX_QUEUE_DEFAULT",
    "P3_ADAPTIVE_CTX_LADDER",
    "P3_ADAPTIVE_N_PREDICT_LADDER",
    "ProvisionedLocalSlm",
    "SUPPORTED_LOCAL_SLM_RECOVERY_MODES",
    "SUPPORTED_LOCAL_SLM_RUNTIME_PROFILES",
    "SS1_DEV_CONFIG_DEFAULT_PATH",
    "V10R_EXPERIMENTAL_MODEL_KEY",
    "V10_EXPERIMENTAL_MODEL_KEY",
    "V9_LOCAL_SLM_MODEL_KEY",
    "build_local_slm_cache_identity",
    "compute_model1_semantic_fingerprint",
    "effective_model1_semantic_config",
    "ensure_local_slm_provisioned",
    "get_process_memory_info",
    "get_shared_local_slm_extraction_cache",
    "get_shared_local_slm_runtime",
    "load_ss1_dev_runtime_config",
    "model1_semantic_fingerprint_components",
    "read_active_local_slm_model_key",
    "resolve_adaptive_inference_budget",
    "resolve_default_batch_size",
    "resolve_default_ctx_size",
    "resolve_default_local_route_deadline_s",
    "resolve_default_max_queue",
    "resolve_default_parallel_slots",
    "resolve_default_request_timeout_s",
    "resolve_default_startup_timeout_s",
    "resolve_default_threads",
    "resolve_default_ubatch_size",
    "resolve_llama_cpp_runtime_spec",
    "resolve_local_slm_cache_dir",
    "resolve_local_slm_model_spec",
    "resolve_local_slm_recovery_mode",
    "resolve_p2_closure_enabled",
    "resolve_p3_expansion_enabled",
    "resolve_runtime_profile",
    "resolve_ss1_dev_baseline_enabled",
    "shutdown_global_local_slm_runtimes",
    "write_active_local_slm_model_key",
]
