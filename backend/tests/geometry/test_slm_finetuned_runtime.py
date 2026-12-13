"""Runtime provisioning, checksum fail-closed, and live CPU smoke tests for AXO /7 fine-tuned Q4_K_M SLM."""

from __future__ import annotations

from pathlib import Path
import shutil

import pytest

from app.ai.adaptive_input_router import route_text_input_local_slm
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache
from app.ai.local_slm_runtime import (
    DEFAULT_LOCAL_SLM_MODEL_KEY,
    FINETUNED_LOCAL_SLM_MODEL_KEY,
    LOCAL_SLM_MODELS,
    LocalSlmRuntime,
    LocalSlmRuntimeError,
    ensure_local_slm_provisioned,
    resolve_llama_cpp_runtime_spec,
    resolve_local_slm_model_spec,
)


def _runtime_and_model_cached() -> bool:
    try:
        ensure_local_slm_provisioned(model_key=FINETUNED_LOCAL_SLM_MODEL_KEY, allow_download=False)
        return True
    except LocalSlmRuntimeError:
        return False


def test_finetuned_model_spec_is_pinned_without_url_fallback():
    spec = resolve_local_slm_model_spec("finetuned")
    assert spec.model_key == FINETUNED_LOCAL_SLM_MODEL_KEY
    assert spec.size_bytes > 100_000_000
    assert spec.sha256 != "0" * 64 and len(spec.sha256) == 64
    assert resolve_local_slm_model_spec("v7").model_key == FINETUNED_LOCAL_SLM_MODEL_KEY
    # Ensure original /5 /6 model pin remains intact
    assert LOCAL_SLM_MODELS[DEFAULT_LOCAL_SLM_MODEL_KEY].sha256 == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"


def test_finetuned_missing_model_fails_closed_when_offline(tmp_path: Path):
    cache_dir = tmp_path / "axo-slm-empty"
    rt_spec = resolve_llama_cpp_runtime_spec()
    rt_dir = cache_dir / "runtime" / f"llama.cpp-{rt_spec.release_tag}-{rt_spec.platform_key}"
    rt_dir.mkdir(parents=True)
    # Create valid runtime manifest pointing at dummy server binary so we reach model check cleanly
    exe = rt_dir / rt_spec.server_binary_name
    exe.write_bytes(b"stub")
    import json
    (rt_dir / ".provision_manifest.json").write_text(
        json.dumps({
            "release_tag": rt_spec.release_tag,
            "size_bytes": rt_spec.size_bytes,
            "sha256": rt_spec.sha256,
            "server_rel_path": rt_spec.server_binary_name,
            "platform_key": rt_spec.platform_key,
        }),
        encoding="utf-8",
    )
    with pytest.raises(LocalSlmRuntimeError) as exc_info:
        ensure_local_slm_provisioned(model_key=FINETUNED_LOCAL_SLM_MODEL_KEY, cache_dir=cache_dir, allow_download=False)
    assert exc_info.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"


def test_finetuned_corrupted_gguf_checksum_fails_closed(tmp_path: Path):
    cache_dir = tmp_path / "axo-slm-corrupt"
    rt_spec = resolve_llama_cpp_runtime_spec()
    rt_dir = cache_dir / "runtime" / f"llama.cpp-{rt_spec.release_tag}-{rt_spec.platform_key}"
    rt_dir.mkdir(parents=True)
    exe = rt_dir / rt_spec.server_binary_name
    exe.write_bytes(b"stub")
    import json
    (rt_dir / ".provision_manifest.json").write_text(
        json.dumps({
            "release_tag": rt_spec.release_tag,
            "size_bytes": rt_spec.size_bytes,
            "sha256": rt_spec.sha256,
            "server_rel_path": rt_spec.server_binary_name,
            "platform_key": rt_spec.platform_key,
        }),
        encoding="utf-8",
    )
    spec = resolve_local_slm_model_spec(FINETUNED_LOCAL_SLM_MODEL_KEY)
    m_path = cache_dir / "models" / spec.model_key / spec.filename
    m_path.parent.mkdir(parents=True, exist_ok=True)
    m_path.write_bytes(b"corrupted-weights")
    with pytest.raises(LocalSlmRuntimeError) as exc_info:
        ensure_local_slm_provisioned(
            model_key=FINETUNED_LOCAL_SLM_MODEL_KEY,
            cache_dir=cache_dir,
            allow_download=False,
            force_rehash=True,
        )
    assert exc_info.value.reason_code == "MODEL_CHECKSUM_MISMATCH"


@pytest.mark.skipif(not _runtime_and_model_cached(), reason="Fine-tuned Q4_K_M GGUF not provisioned locally")
def test_finetuned_runtime_provision_and_live_cpu_served_smoke(tmp_path: Path):
    prov = ensure_local_slm_provisioned(
        model_key=FINETUNED_LOCAL_SLM_MODEL_KEY,
        allow_download=False,
        force_rehash=True,
    )
    assert prov.model_path.is_file()
    assert prov.downloaded_model is False

    rt = LocalSlmRuntime(threads=6, allow_download=False)
    try:
        clear_local_geometry_parser_cache()
        text = (
            "Xét khối chóp K.UVWX có UVWX là hình bình hành với UV=2a, UX=a và góc VUX=60°. "
            "Cạnh KU vuông góc với đáy (UVWX) và KU=a√3. Tính thể tích khối chóp K.UVWX."
        )
        res = route_text_input_local_slm(
            text,
            runtime=rt,
            model_key=FINETUNED_LOCAL_SLM_MODEL_KEY,
            use_verified_normalizer=True,
            closure_mode="v7",
            normalizer_version="v2",
            threads=6,
        )
        assert res.status == "SERVED"
        assert (res.response.get("route_d") or {}).get("answers", {}).get("q1") == "a³"
    finally:
        rt.shutdown()


def test_resolve_local_slm_cache_dir_portable_tiers(monkeypatch, tmp_path: Path):
    import app.ai.local_slm_runtime as rt
    from app.simulation.construction.model2_advisor import _default_needle3_cache_dir

    # Tier 1: explicit cache_dir wins over everything
    explicit = tmp_path / "explicit-cache"
    monkeypatch.setenv("LOCAL_SLM_CACHE_DIR", str(tmp_path / "env-cache"))
    assert rt.resolve_local_slm_cache_dir(explicit) == explicit.resolve()

    # Tier 2: LOCAL_SLM_CACHE_DIR env wins over portable drive and LOCALAPPDATA
    env_dir = tmp_path / "env-cache"
    assert rt.resolve_local_slm_cache_dir() == env_dir.resolve()
    assert _default_needle3_cache_dir() == env_dir.resolve()

    # Tier 3 (Windows only): <SystemDrive>\tmp\axo-slm when physical dir holds models/ or active_model.json
    monkeypatch.delenv("LOCAL_SLM_CACHE_DIR", raising=False)
    fake_drive = tmp_path / "sysdrive"
    portable_dir = fake_drive / "tmp" / "axo-slm"
    (portable_dir / "models").mkdir(parents=True)
    monkeypatch.setenv("SystemDrive", str(fake_drive))
    local_app = tmp_path / "local-app-data"
    monkeypatch.setenv("LOCALAPPDATA", str(local_app))
    if rt.os.name == "nt":
        assert rt.resolve_local_slm_cache_dir() == portable_dir.resolve()
        assert _default_needle3_cache_dir() == portable_dir.resolve()

    # Tier 4: falls back to LOCALAPPDATA/axo-slm when portable dir lacks models & active_model.json
    empty_drive = tmp_path / "empty-sysdrive"
    (empty_drive / "tmp" / "axo-slm").mkdir(parents=True)
    monkeypatch.setenv("SystemDrive", str(empty_drive))
    assert rt.resolve_local_slm_cache_dir() == (local_app / "axo-slm").resolve()

    # Tier 5: POSIX / missing LOCALAPPDATA falls back cleanly to ~/.cache/axo-slm
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(rt.os, "name", "posix")
    fake_home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", lambda: fake_home)
    assert rt.resolve_local_slm_cache_dir() == (fake_home / ".cache" / "axo-slm").resolve()
