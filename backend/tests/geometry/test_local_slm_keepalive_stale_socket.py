"""A keep-alive socket that llama-server closed while idle is a stale connection, not a crashed server.

Live acceptance (run axo-hybrid-local-only-3d-simulation-live-acceptance-cutover) reproduced it on Windows: after an idle
gap longer than the server keep-alive (~5 s) the reused socket fails with WinError 10053; the runtime reported
LOCAL_SLM_PROCESS_CRASHED (HTTP 503) and stopped a healthy server, so every other request after a pause failed.
"""

import http.client
from types import SimpleNamespace

import pytest

from app.ai import local_slm_runtime as rt


class _Resp:
    status = 200
    will_close = False

    def read(self):
        return b'{"ok": true}'


class _Conn:
    """Fresh loopback connection that answers normally."""

    made = 0

    def __init__(self, *_a, **_k):
        type(self).made += 1
        self.sock = None
        self.timeout = None

    def request(self, *_a, **_k):
        pass

    def getresponse(self):
        return _Resp()

    def close(self):
        pass


class _StaleConn(_Conn):
    def __init__(self, exc):
        super().__init__()
        self.exc = exc

    def request(self, *_a, **_k):
        raise self.exc


class _AliveProc:
    def poll(self):
        return None


@pytest.mark.parametrize("exc", [
    ConnectionAbortedError(10053, "An established connection was aborted by the software in your host machine"),
    ConnectionResetError(10054, "An existing connection was forcibly closed by the remote host"),
    BrokenPipeError(32, "Broken pipe"),
    http.client.RemoteDisconnected("Remote end closed connection without response"),
])
def test_stale_keepalive_socket_reconnects_instead_of_reporting_a_crash(monkeypatch, exc):
    r = rt.LocalSlmRuntime()
    r._proc = _AliveProc()
    r._http_conn, r._http_port = _StaleConn(exc), 4242
    _Conn.made = 0
    monkeypatch.setattr(rt.http.client, "HTTPConnection", _Conn)
    status, body = r._post_completion_keepalive(4242, b"{}", 5.0)
    assert (status, body) == (200, b'{"ok": true}')
    assert _Conn.made == 1          # exactly one fresh reconnect


def test_a_fresh_connection_failure_is_still_raised(monkeypatch):
    """No reused socket ⇒ nothing stale to blame: the error propagates (the caller then reports the crash)."""

    class _Refused(_Conn):
        def request(self, *_a, **_k):
            raise ConnectionRefusedError(10061, "refused")

    r = rt.LocalSlmRuntime()
    r._proc = _AliveProc()
    monkeypatch.setattr(rt.http.client, "HTTPConnection", _Refused)
    with pytest.raises(ConnectionRefusedError):
        r._post_completion_keepalive(4242, b"{}", 5.0)


def test_the_model_folder_is_never_written_to_by_a_running_server(monkeypatch, tmp_path):
    """A deployment mounts the model read-only, so the server log has to live outside the Model 1 folder."""
    model_root, temp = tmp_path / "model1", tmp_path / "tmp"
    model_root.mkdir()
    temp.mkdir()
    monkeypatch.setattr(rt.tempfile, "gettempdir", lambda: str(temp))
    monkeypatch.setattr(rt, "ensure_local_slm_provisioned", lambda **_kwargs: SimpleNamespace(
        server_executable=model_root / "llama-server", model_path=model_root / "model.gguf"))
    monkeypatch.setattr(rt, "_pick_ephemeral_port", lambda: 4242)

    def refuse_to_spawn(*_args, **_kwargs):
        raise OSError("spawn is not part of this test")

    monkeypatch.setattr(rt.subprocess, "Popen", refuse_to_spawn)
    runtime = rt.LocalSlmRuntime(cache_dir=model_root, allow_download=False)
    with pytest.raises(rt.LocalSlmRuntimeError, match="Failed to spawn"):
        runtime._ensure_server_running_locked(model_key="v9", ctx_size=2048, threads=2, allow_download=False)
    assert list(model_root.iterdir()) == []
    assert runtime._last_log_path.is_relative_to(temp)


def test_unwritable_runtime_logs_are_classified_before_spawning(monkeypatch, tmp_path):
    (tmp_path / rt.SERVER_LOG_DIR_NAME).write_text("not a directory", encoding="utf-8")
    monkeypatch.setattr(rt.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(rt, "ensure_local_slm_provisioned", lambda **_kwargs: object())
    monkeypatch.setattr(rt, "_pick_ephemeral_port", lambda: 4242)
    runtime = rt.LocalSlmRuntime(cache_dir=tmp_path, allow_download=False)
    with pytest.raises(rt.LocalSlmRuntimeError) as exc:
        runtime._ensure_server_running_locked(model_key="v9", ctx_size=2048, threads=2, allow_download=False)
    assert exc.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"
    assert runtime._proc is None
