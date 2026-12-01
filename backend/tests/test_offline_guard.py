# -*- coding: utf-8 -*-
"""Test cơ chế tự vệ của suite: không còn runtime Gemini + chặn outbound network."""

import importlib
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from app.ai import function_calling
from tests.offline_child.offline_socket_guard import OfflineNetworkBlocked

FAKE_KEY = "AIza" + "FAKE_TEST_ONLY_dotenv_reload_0123456789"
TEST_NET = ("203.0.113.10", 443)


def test_cloud_gemini_module_and_live_transport_are_absent():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("app.ai.gemini")
    assert not hasattr(function_calling, "live_transport")


def test_env_nap_lai_khoa_van_khong_mo_duoc_mang(tmp_path, monkeypatch):
    """Reloading a key via dotenv never enables cloud calls or outbound sockets."""
    from dotenv import load_dotenv

    monkeypatch.setenv("GEMINI_API_KEY", "")
    (tmp_path / ".env").write_text(f"GEMINI_API_KEY={FAKE_KEY}\n", encoding="utf-8")
    load_dotenv(tmp_path / ".env", override=True)
    assert os.environ["GEMINI_API_KEY"] == FAKE_KEY

    with pytest.raises(function_calling.LiveAIDisabled):
        function_calling.run_ai_function_route("Cho hình chóp.")
    for target in (TEST_NET, ("generativelanguage.googleapis.com", 443)):
        with socket.socket() as s, pytest.raises(OfflineNetworkBlocked):
            s.settimeout(0.5)
            s.connect(target)


def test_loopback_van_duoc_noi():
    """Postgres on 127.0.0.1, asyncio's socketpair and local servers keep working."""
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        with socket.create_connection(server.getsockname(), timeout=2):
            pass


_CHILD = r"""
import json, os, socket, sys
sys.path.insert(0, '.')
import app.persistence.db
key = os.environ.get('GEMINI_API_KEY') or ''
s = socket.socket(); s.settimeout(0.5)
try:
    s.connect(('203.0.113.10', 443)); net = 'CONNECTED'
except Exception as e:
    net = type(e).__name__
import httpx
try:
    httpx.post('https://example.invalid/', timeout=0.5); h = 'SENT'
except Exception as e:
    h = 'BLOCKED' if 'OFFLINE' in str(e) or 'blocked' in str(e) else type(e).__name__
print(json.dumps({'key_is_fake': key == os.environ.get('EXPECT_KEY', ''), 'key_present': bool(key), 'socket': net, 'httpx': h}))
"""


@pytest.mark.parametrize("build", ["inherited_without_key", "filtered_GEMINI_prefix", "explicit_fake_key"])
def test_tien_trinh_con_khong_lay_lai_duoc_khoa_that_va_khong_ra_mang(build):
    """A Python child imports `app` and cannot pick up keys from backend/.env or open outbound sockets."""
    base = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
    if build == "filtered_GEMINI_prefix":
        base = {k: v for k, v in base.items() if not k.startswith("GEMINI")}
    if build == "explicit_fake_key":
        base.update(GEMINI_API_KEY=FAKE_KEY, EXPECT_KEY=FAKE_KEY)
    r = subprocess.run([sys.executable, "-c", _CHILD], cwd=Path(__file__).resolve().parents[1], env=base,
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["key_is_fake"] is True, "child picked a key up from backend/.env"
    assert out["socket"] == "OfflineNetworkBlocked" and out["httpx"] == "BLOCKED", out
