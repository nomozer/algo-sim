"""Network boundary for the zero-provider acceptance (evaluation tooling, never product code).

Put this folder first on PYTHONPATH of the backend under test: `site` imports it in the API process AND in every
spawned construction worker. Any name resolution or socket connect that is not loopback is REFUSED before a packet
leaves and appended to `$AXO_NETGUARD_LOG` (JSONL: pid, kind, target). An empty log after a run is the evidence
`EXTERNAL_PROVIDER_CALLS = 0` at the Python network boundary; the native llama-server is covered separately by the
TCP-connection sampler of `http_acceptance.py`.
"""
import ipaddress
import json
import os
import socket
import time

_LOG = os.environ.get("AXO_NETGUARD_LOG", "")
_LOCAL_NAMES = {"localhost", "127.0.0.1", "::1", ""}


def _record(kind, target):
    if _LOG:
        with open(_LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": time.time(), "pid": os.getpid(), "kind": kind, "target": str(target)}) + "\n")


def _loopback_host(host):
    if not isinstance(host, str):
        return host is None
    h = host.split("%", 1)[0].strip("[]").lower()
    if h in _LOCAL_NAMES:
        return True
    try:
        return ipaddress.ip_address(h).is_loopback or ipaddress.ip_address(h).is_unspecified
    except ValueError:
        return False


class NetguardBlocked(RuntimeError):
    """Not an OSError: clients must not treat it as a transient network error and retry."""


_orig_gai = socket.getaddrinfo
_orig_connect = socket.socket.connect
_orig_connect_ex = socket.socket.connect_ex


def getaddrinfo(host, *a, **k):
    if not _loopback_host(host if not isinstance(host, bytes) else host.decode()):
        _record("getaddrinfo", host)
        raise NetguardBlocked(f"netguard: name resolution of {host!r} blocked")
    return _orig_gai(host, *a, **k)


def _check(sock, address, kind):
    if sock.family in (socket.AF_INET, socket.AF_INET6):
        host = address[0] if isinstance(address, tuple) else address
        if not _loopback_host(host):
            _record(kind, address)
            raise NetguardBlocked(f"netguard: connect to {address!r} blocked")


def connect(self, address):
    _check(self, address, "connect")
    return _orig_connect(self, address)


def connect_ex(self, address):
    _check(self, address, "connect_ex")
    return _orig_connect_ex(self, address)


socket.getaddrinfo = getaddrinfo
socket.socket.connect = connect
socket.socket.connect_ex = connect_ex
