"""Runtime provisioning, checksum fail-closed, and live CPU smoke tests for AXO /7 fine-tuned Q4_K_M SLM."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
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
    V9_LOCAL_SLM_MODEL_KEY,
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
    exe.chmod(0o755)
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
    exe.chmod(0o755)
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


def test_model1_root_comes_from_configuration_only(monkeypatch, tmp_path: Path):
    """Explicit argument > LOCAL_SLM_CACHE_DIR > AXO_STORAGE_ROOT/models/model1 > neutral per-user folder."""
    import app.ai.local_slm_runtime as rt
    from app.simulation.construction.model2_advisor import _default_needle3_cache_dir

    explicit, env_dir, storage = (tmp_path / n for n in ("explicit", "env", "storage"))
    monkeypatch.setenv("LOCAL_SLM_CACHE_DIR", str(env_dir))
    monkeypatch.setenv("AXO_STORAGE_ROOT", str(storage))
    assert rt.resolve_local_slm_cache_dir(explicit) == explicit.resolve()
    assert rt.resolve_local_slm_cache_dir() == env_dir.resolve() == _default_needle3_cache_dir()

    monkeypatch.delenv("LOCAL_SLM_CACHE_DIR")
    assert rt.resolve_local_slm_cache_dir() == (storage / "models" / "model1").resolve() == _default_needle3_cache_dir()

    monkeypatch.delenv("AXO_STORAGE_ROOT")
    home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", lambda: home)
    assert rt.resolve_local_slm_cache_dir() == (home / ".cache" / "axo" / "model1").resolve()


def test_retired_model_folders_are_never_picked_up(monkeypatch, tmp_path: Path):
    """A leftover `<SystemDrive>\\tmp\\axo-slm` or `%LOCALAPPDATA%\\axo-slm` must not come back as a second root."""
    import app.ai.local_slm_runtime as rt

    for var in ("LOCAL_SLM_CACHE_DIR", "AXO_STORAGE_ROOT"):
        monkeypatch.delenv(var, raising=False)
    drive, local = tmp_path / "drive", tmp_path / "local"
    (drive / "tmp" / "axo-slm" / "models").mkdir(parents=True)
    (local / "axo-slm" / "models").mkdir(parents=True)
    monkeypatch.setenv("SystemDrive", str(drive))
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    assert "axo-slm" not in rt.resolve_local_slm_cache_dir().parts


def test_unprovisioned_model_root_names_the_settings_to_fix(monkeypatch, tmp_path: Path):
    """Missing storage fails closed, and the message tells the operator which variables to set."""
    monkeypatch.delenv("LOCAL_SLM_CACHE_DIR", raising=False)
    monkeypatch.setenv("AXO_STORAGE_ROOT", str(tmp_path / "not-there"))
    with pytest.raises(LocalSlmRuntimeError) as exc_info:
        ensure_local_slm_provisioned(model_key=V9_LOCAL_SLM_MODEL_KEY, allow_download=False)
    assert exc_info.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"
    assert "AXO_STORAGE_ROOT" in str(exc_info.value) and "LOCAL_SLM_CACHE_DIR" in str(exc_info.value)
    assert not (tmp_path / "not-there").exists(), "a wrong setting must not create a new root"


@pytest.mark.parametrize("state", [
    "{ not json",
    json.dumps({"model_key": "some-other-model", "sha256": "0" * 64}),
    json.dumps({"model_key": V9_LOCAL_SLM_MODEL_KEY, "sha256": "0" * 64}),
])
def test_a_wrong_active_model_file_stops_model1_instead_of_picking_another(monkeypatch, tmp_path: Path, state: str):
    monkeypatch.setenv("LOCAL_SLM_CACHE_DIR", str(tmp_path))
    assert resolve_local_slm_model_spec("active").model_key == V9_LOCAL_SLM_MODEL_KEY  # no file: the pinned default
    (tmp_path / "active_model.json").write_text(state, encoding="utf-8")
    with pytest.raises(LocalSlmRuntimeError, match="active_model.json") as exc_info:
        resolve_local_slm_model_spec("active")
    assert exc_info.value.reason_code == "INVALID_LOCAL_SLM_MODEL"


def test_the_status_command_reports_a_wrong_active_model_file(tmp_path: Path, capsys):
    from scripts.provision_local_slm import main

    (tmp_path / "active_model.json").write_text("{broken", encoding="utf-8")
    assert main(["--status", "--cache-dir", str(tmp_path)]) == 2
    assert "active_model.json" in capsys.readouterr().out


def test_a_missing_model_file_setting_is_named_and_logged_for_the_operator(monkeypatch, tmp_path: Path, caplog):
    server = tmp_path / "llama-server"
    server.write_bytes(b"stub")
    server.chmod(0o755)
    monkeypatch.setenv("LOCAL_SLM_SERVER_BIN", str(server))
    monkeypatch.setenv("LOCAL_SLM_MODEL_PATH", str(tmp_path / "gone.gguf"))
    with pytest.raises(LocalSlmRuntimeError, match="LOCAL_SLM_MODEL_PATH") as exc_info:
        ensure_local_slm_provisioned(model_key=V9_LOCAL_SLM_MODEL_KEY, allow_download=False)
    assert exc_info.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"
    assert "LOCAL_SLM_MODEL_PATH" in caplog.text and "gone.gguf" in caplog.text


def test_a_runtime_that_cannot_be_unpacked_is_reported_as_unavailable(monkeypatch, tmp_path: Path):
    """For example a read-only Model 1 folder that holds the archive but not the unpacked runtime."""
    import app.ai.local_slm_runtime as rt

    spec = replace(resolve_llama_cpp_runtime_spec(), size_bytes=4, sha256=hashlib.sha256(b"stub").hexdigest())
    monkeypatch.setattr(rt, "resolve_llama_cpp_runtime_spec", lambda _platform=None: spec)
    (tmp_path / "archives").mkdir()
    (tmp_path / "archives" / spec.asset_name).write_bytes(b"stub")
    (tmp_path / "runtime").write_text("cannot hold folders", encoding="utf-8")
    with pytest.raises(LocalSlmRuntimeError) as exc_info:
        ensure_local_slm_provisioned(model_key=V9_LOCAL_SLM_MODEL_KEY, cache_dir=tmp_path, allow_download=False)
    assert exc_info.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"
    assert str(tmp_path) in exc_info.value.detail


def test_the_runtime_manifest_is_readable_on_every_platform(tmp_path: Path):
    import app.ai.local_slm_runtime as rt

    spec = rt.LLAMA_CPP_RUNTIME_SPECS_BY_PLATFORM["ubuntu-x64"]
    unpacked, target = tmp_path / "unpacked", tmp_path / "runtime"
    (unpacked / "llama-b1").mkdir(parents=True)
    (unpacked / "llama-b1" / spec.server_binary_name).write_bytes(b"stub")
    rt._finalize_extracted_runtime(unpacked, target, spec, spec.asset_name)
    manifest = json.loads((target / ".provision_manifest.json").read_text(encoding="utf-8"))
    assert manifest["server_rel_path"] == f"llama-b1/{spec.server_binary_name}"
