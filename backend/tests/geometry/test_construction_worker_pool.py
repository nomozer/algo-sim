# -*- coding: utf-8 -*-
"""Construction worker pool (run construction-worker-isolation): exactness across the process boundary, admission and
deadline lifecycle, faults, secrets, lazy start and shutdown. Real spawned processes, no mocks of the pool."""
from __future__ import annotations

import asyncio
import os
import pickle
import sys
import time
from concurrent.futures.process import BrokenProcessPool

import pytest

from app.ai import adapter4_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.construction import admission, worker_pool
from app.simulation.construction import integration as I
from app.simulation.geometry_functions.typed_fact_next import TypedFactNextPayloadV2

NUMERIC = ("Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA vuông góc với mặt phẳng (ABC) và "
           "SA = 5. Tính khoảng cách từ A đến mặt phẳng (SBC).")
SYMBOLIC = ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD), SA = 4a. "
            "Tính khoảng cách giữa SA và BD.")


# --- run INSIDE the worker (imported there by reference) ------------------------------------------------------------
def _sleep(s: float) -> str:
    time.sleep(s)
    return "slept"


def _crash(*_a) -> None:
    os._exit(3)


def _env() -> dict:
    return {"in_worker": worker_pool.IN_WORKER, "nested": admission.in_admitted_search(),
            "keys": sorted(k for k in os.environ if k in ("GEMINI_API_KEY", "DATABASE_URL", "AXO_PROBE", "ALLOW_LIVE_AI")),
            "probe": os.environ.get("AXO_PROBE"), "allow_live_ai": os.environ.get("ALLOW_LIVE_AI")}


def _modules_after_hook(payload: dict) -> list[str]:
    I._hook_work(payload, payload["problem_text"], "mods", 3)
    return sorted(m for m in sys.modules if m in ("app.main", "app.persistence.db", "app.accounts.router", "app.ai.local_slm_runtime", "llama_cpp", "cactus"))


def _bad_output(*_a) -> dict:
    return {"status": "VERIFIED", "goals": "not-a-list"}


# --------------------------------------------------------------------------------------------------------------------
def _payload(text: str) -> dict:
    lp = parse_geometry_problem_locally(text)
    assert lp.status == "LOCAL_PARSE_COMPLETE" and isinstance(lp.payload, dict)
    return lp.payload


def _no_ms(x):
    if isinstance(x, dict):
        return {k: _no_ms(v) for k, v in x.items() if not k.endswith("_ms")}
    if isinstance(x, list):
        return [_no_ms(v) for v in x]
    return x


@pytest.fixture(scope="module")
def wp():
    p = worker_pool.WorkerPool(2)
    p.warm()
    yield p
    p.shutdown()


@pytest.fixture
def ctl(monkeypatch, wp):
    """A fresh 2-slot controller whose process jobs go to `wp`."""
    c = admission.AdmissionController(2)
    monkeypatch.setattr(admission, "_CONTROLLER", c)
    monkeypatch.setattr(worker_pool, "_POOL", wp)
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "process")
    return c


def _wait_idle(c: admission.AdmissionController, timeout: float = 10.0) -> None:
    t0 = time.time()
    while c.snapshot()["active"] and time.time() - t0 < timeout:
        time.sleep(0.02)


# ------------------------------------------------------------------------------------------------------- exactness
@pytest.mark.parametrize("text", [NUMERIC, SYMBOLIC], ids=["numeric", "symbolic"])
def test_worker_output_is_identical_to_inline_for_dict_and_model_payloads(wp, text):
    p = _payload(text)
    model = TypedFactNextPayloadV2.model_validate(p)
    assert pickle.loads(pickle.dumps(model)) == model  # the product path hands this model to the hook
    inline = I._hook_work(p, p["problem_text"], "x", 3)
    assert inline["status"] == "VERIFIED", inline
    for raw in (p, model):
        out = wp.submit(I._hook_work, raw, p["problem_text"], "x", 3).result(timeout=60)
        assert repr(_no_ms(out)) == repr(_no_ms(inline))  # repr keeps types (Fraction vs float), order and values


def test_analyze_hook_attaches_the_same_plans_in_both_modes(ctl, monkeypatch):
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    model = TypedFactNextPayloadV2.model_validate(_payload(NUMERIC))
    seen = {}
    for execution in ("inline", "process"):
        monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", execution)
        dc = adapter4_route.run_typed_fact_next_v2_route(model).details["dynamic_construction"]
        assert dc["status"] == "ATTACHED" and dc["dynamic_construction"]["answer_agreement"] == "EQUIVALENT", dc
        seen[execution] = _no_ms(dc)
    assert seen["inline"] == seen["process"]
    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0


# ----------------------------------------------------------------------------------------------- admission/deadline
def test_full_capacity_refuses_before_any_job_is_submitted(ctl):
    held = [ctl.try_acquire(), ctl.try_acquire()]
    with pytest.raises(admission.CapacityExhausted):
        ctl.execute(_sleep, 5.0)
    assert ctl.snapshot()["rejected"] == 1
    [s.release() for s in held]
    assert ctl.snapshot()["active"] == 0


def test_deadline_returns_but_the_slot_stays_taken_until_the_worker_ends(ctl, monkeypatch):
    monkeypatch.setenv("AXO_CONSTRUCTION_DEADLINE_MS", "200")
    t0 = time.perf_counter()
    with pytest.raises(admission.DeadlineExceeded):
        ctl.execute(_sleep, 1.0)
    assert time.perf_counter() - t0 < 0.9
    assert ctl.snapshot()["active"] == 1  # the job still runs: its capacity is not handed out again
    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0


def test_a_cancelled_request_does_not_release_a_running_job_slot(ctl):
    async def go():
        task = asyncio.ensure_future(ctl.execute_async(_sleep, 0.8))
        await asyncio.sleep(0.2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert ctl.snapshot()["active"] == 1

    asyncio.run(go())
    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0


def test_the_hook_maps_overload_deadline_crash_and_bad_output_to_transient_skips(ctl, monkeypatch):
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    p = _payload(NUMERIC)
    call = lambda: I.verified_construction_for_served_result(raw_facts_payload=p, problem_text=p["problem_text"], authority=None)  # noqa: E731
    held = [ctl.try_acquire(), ctl.try_acquire()]
    assert call() == {"status": "SKIPPED", "reason_code": "CONSTRUCTION_CAPACITY_EXHAUSTED", "transient": True}
    [s.release() for s in held]

    monkeypatch.setattr(I, "_hook_work", _bad_output)  # pickled by reference ⇒ the worker runs `_bad_output`
    r = call()
    assert r["reason_code"] == "CONSTRUCTION_WORKER_INVALID_OUTPUT" and r["transient"] is True

    monkeypatch.setattr(I, "_hook_work", _crash)
    r = call()
    assert r["reason_code"] == "CONSTRUCTION_WORKER_FAILURE" and r["transient"] is True

    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0


def test_hook_deadline_is_a_transient_skip_in_process_mode(ctl, monkeypatch):
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("AXO_CONSTRUCTION_DEADLINE_MS", "200")
    monkeypatch.setattr(I, "_hook_work", _sleep_hook)
    p = _payload(NUMERIC)
    r = I.verified_construction_for_served_result(raw_facts_payload=p, problem_text=p["problem_text"], authority=None)
    assert r == {"status": "SKIPPED", "reason_code": "SEARCH_TIMEOUT", "transient": True}
    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0


def _sleep_hook(*_a) -> dict:
    time.sleep(1.0)
    return {"status": "SKIPPED", "reason_code": "X"}


# --------------------------------------------------------------------------------------------------------- faults
def test_a_crashed_worker_is_replaced_and_its_slot_released(ctl, wp):
    restarts = wp.restarts
    with pytest.raises(BrokenProcessPool):
        ctl.execute(_crash)
    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0
    assert ctl.execute(_sleep, 0.0) == "slept"  # a fresh executor serves the next job
    assert wp.restarts == restarts + 1


def test_workers_hold_no_secret_mirror_the_construction_env_and_count_as_admitted(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIza-test-not-a-key")
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h/db")
    p = worker_pool.WorkerPool(1)
    try:
        monkeypatch.setenv("AXO_PROBE", "first")
        assert p.submit(_env).result(timeout=60)["probe"] == "first"
        monkeypatch.setenv("AXO_PROBE", "second")  # changed after the worker started: the job carries it
        e = p.submit(_env).result(timeout=60)
        assert e == {"in_worker": True, "nested": True, "keys": ["ALLOW_LIVE_AI", "AXO_PROBE"], "probe": "second", "allow_live_ai": "0"}
        monkeypatch.delenv("AXO_PROBE")
        assert p.submit(_env).result(timeout=60)["probe"] is None
    finally:
        p.shutdown()


def test_a_worker_imports_neither_the_app_nor_a_model_runtime(wp):
    assert wp.submit(_modules_after_hook, _payload(SYMBOLIC)).result(timeout=60) == []


# ------------------------------------------------------------------------------------------------------ lifecycle
def test_off_never_starts_a_worker(monkeypatch):
    fresh = worker_pool.WorkerPool(2)
    monkeypatch.setattr(worker_pool, "_POOL", fresh)
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "off")
    p = _payload(NUMERIC)
    r = I.verified_construction_for_served_result(raw_facts_payload=p, problem_text=p["problem_text"], authority=None)
    assert r["reason_code"] == "DYNAMIC_CONSTRUCTION_OFF"
    assert worker_pool.warm_if_enabled() is False
    assert not fresh.started()


def test_shutdown_reaps_every_worker():
    p = worker_pool.WorkerPool(2)
    p.warm()
    procs = list(p._ex._processes.values())
    assert len(procs) == 2 and len(p.pids()) == 2
    p.shutdown()
    assert all(not pr.is_alive() for pr in procs) and not p.started()
    p.shutdown()  # idempotent


def test_unknown_execution_mode_falls_back_to_the_default(monkeypatch):
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "threads")
    assert worker_pool.execution_mode() == worker_pool.DEFAULT_EXECUTION
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", " INLINE ")
    assert worker_pool.execution_mode() == "inline"


# ----------------------------------------------------------------------------------------------------------- routes
def _route_crash(*_a):
    os._exit(4)


def test_routes_return_the_same_body_from_a_worker_and_map_a_dead_worker_to_503(ctl, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.simulation.construction import router as R

    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")
    c = TestClient(app)
    url = "/api/simulation/construction/analyze-text"
    bodies = {}
    for execution in ("inline", "process"):
        monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", execution)
        r = c.post(url, json={"problem_text": SYMBOLIC})
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
        bodies[execution] = _no_ms(r.json())
    assert bodies["inline"] == bodies["process"]

    monkeypatch.setattr(R, "_route_work", _route_crash)  # by reference ⇒ the worker exits mid-job
    r = c.post(url, json={"problem_text": SYMBOLIC})
    assert r.status_code == 503 and r.json()["reason_code"] == "CONSTRUCTION_WORKER_FAILURE"
    monkeypatch.setenv("AXO_CONSTRUCTION_DEADLINE_MS", "100")
    monkeypatch.setattr(R, "_route_work", _sleep_route)
    r = c.post(url, json={"problem_text": SYMBOLIC})
    assert r.status_code == 504 and r.json()["reason_code"] == "SEARCH_TIMEOUT" and r.headers["cache-control"] == "no-store"
    _wait_idle(ctl)
    assert ctl.snapshot()["active"] == 0


def _sleep_route(*_a):
    time.sleep(0.6)
    return b"{}", 200


_ORPHAN_PARENT = r'''
import os, sys, time
sys.path.insert(0, sys.argv[1])
from app.simulation.construction.worker_pool import WorkerPool, _ping
if __name__ == "__main__":
    p = WorkerPool(2)
    p.warm()
    print(",".join(str(x) for x in p.pids()), flush=True)
    time.sleep(0.5)
    os._exit(9)  # the API process dies without shutting its pool down
'''


def test_workers_exit_when_their_parent_dies_without_shutdown(tmp_path):
    import subprocess

    from app.simulation.construction import worker_pool as W

    script = tmp_path / "parent.py"
    script.write_text(_ORPHAN_PARENT, encoding="utf-8")
    backend = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = subprocess.run([sys.executable, str(script), backend], capture_output=True, text=True, timeout=120)
    pids = [int(x) for x in out.stdout.strip().split(",") if x]
    assert len(pids) == 2, out.stderr[-2000:]
    deadline = time.time() + 15
    while time.time() < deadline and any(_alive(p) for p in pids):
        time.sleep(0.2)
    assert not any(_alive(p) for p in pids), "orphaned construction workers"
    assert W._exit_with_parent  # the guard under test


def _alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        code = wintypes.DWORD()
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259
    finally:
        k32.CloseHandle(h)
