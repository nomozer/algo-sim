# -*- coding: utf-8 -*-
"""Model 2 trainable construction policy: features, artifact faults, guided search safety, experience, API mode."""
from __future__ import annotations

import copy
import json
import math
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.simulation.construction import policy as P
from app.simulation.construction.invariance import relabel_frame_and_goal
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.state import build_initial_frame

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import construction_policy_pipeline as PIPE  # noqa: E402

TEXT = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc (ABCD), SA = 4a."
SOLID = {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"], "quote": "Cho hình chóp S.ABCD"}
PREMS = [
    {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": ["A", "B", "C", "D"], "quotes": ["đáy ABCD là hình vuông"]},
    {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["cạnh 2a"]},
    {"id": "p3", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C", "D"], "quotes": ["SA vuông góc (ABCD)"]},
    {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "4a", "quotes": ["SA = 4a"]},
]
GOALS = [
    GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
    GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"),
    GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
    GoalSpec("angle_line_plane", {"line": ["S", "C"], "plane": ["A", "B", "C"]}, "a"),
]


def _frame():
    return build_initial_frame(case_id="pol", problem_text=TEXT, solid_spec=SOLID, chart_premises=PREMS, pending_constructions=[], length_unit="a")


def _artifact(weights_w: list[float] | None = None, **over):
    w = weights_w or [0.0] * P.FEATURE_DIM
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA,
        "feature_names": list(P.FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash(),
        "architecture": {"type": "linear", "hidden": 0},
        "normalization": {"mean": [0.0] * P.FEATURE_DIM, "std": [1.0] * P.FEATURE_DIM},
        "weights": {"w": w, "b": 0.0},
        "parameter_count": P.FEATURE_DIM + 1,
    }
    art = PIPE.finalize_artifact(art, model_id="test-policy", version="t", parent=None, dataset_sha="0" * 64, config={})
    art.update(over)
    return art


def _write(tmp_path: Path, art: dict, name: str = "m.json") -> Path:
    p = tmp_path / name
    p.write_text(json.dumps(art, sort_keys=True), encoding="utf-8")
    return p


class _Scored:
    """Policy stub returning a fixed function of the feature vector (records what it is given)."""

    model_id = "stub"

    def __init__(self, fn):
        self.fn = fn
        self.seen_types: set[type] = set()

    def score(self, feats):
        for f in feats:
            self.seen_types.add(type(f))
            self.seen_types.update(type(v) for v in f)
        return [self.fn(i, f) for i, f in enumerate(feats)]


# --- features -----------------------------------------------------------------------------------


def test_features_are_label_invariant_under_vertex_renaming():
    fr = _frame()
    mapping = {"S": "W", "A": "P", "B": "Q", "C": "R", "D": "U"}
    for goal in GOALS:
        fr2, g2 = relabel_frame_and_goal(fr, goal, mapping)
        logs = []
        for f, g in ((fr, goal), (fr2, g2)):
            log = P.ExperienceLog()
            res = DynamicConstructionPlanner(mode="v2").plan(frame=f, goal_specs=(g,), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9), experience=log)
            assert res.status == "GOAL_VERIFIED"
            logs.append(sorted(tuple(c["features"]) for ex in log.expansions for c in ex["candidates"]))
        assert logs[0] == logs[1], goal.goal_kind
    assert P.FEATURE_DIM == len(P.FEATURE_NAMES)
    assert not any(n in name for name in P.FEATURE_NAMES for n in ("answer", "oracle", "case_id", "label="))


# --- artifact faults (fail closed) ------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutate, code",
    [
        (lambda a: a["weights"]["w"].__setitem__(0, 9.0), "CHECKSUM_MISMATCH"),
        (lambda a: a.update(feature_schema="construction-policy-features/0"), "INCOMPATIBLE_FEATURE_SCHEMA"),
        (lambda a: a.update(operator_contract="deadbeefdeadbeef"), "INCOMPATIBLE_OPERATOR_CONTRACT"),
        (lambda a: a.update(schema_version="x/9"), "INCOMPATIBLE_ARTIFACT_SCHEMA"),
        (lambda a: a.pop("weights_sha256"), "CORRUPTED_WEIGHTS"),
    ],
)
def test_artifact_faults_are_rejected(tmp_path, mutate, code):
    art = _artifact()
    mutate(art)
    with pytest.raises(P.PolicyLoadError) as ei:
        P.load_policy_artifact(_write(tmp_path, art))
    assert ei.value.code == code


def test_artifact_missing_corrupt_nan_and_pin(tmp_path):
    with pytest.raises(P.PolicyLoadError) as e1:
        P.load_policy_artifact(tmp_path / "absent.json")
    assert e1.value.code == "MISSING_MODEL_ARTIFACT"
    bad = tmp_path / "bad.json"
    bad.write_bytes(b"\x00not json")
    with pytest.raises(P.PolicyLoadError) as e2:
        P.load_policy_artifact(bad)
    assert e2.value.code == "CORRUPTED_WEIGHTS"
    nan = _artifact()
    nan["weights"]["w"][3] = float("nan")
    nan["weights_sha256"] = P.weights_payload_sha256(nan)
    with pytest.raises(P.PolicyLoadError) as e3:
        P.load_policy_artifact(_write(tmp_path, nan, "nan.json"))
    assert e3.value.code == "CORRUPTED_WEIGHTS"
    good = _write(tmp_path, _artifact(), "good.json")
    with pytest.raises(P.PolicyLoadError) as e4:
        P.load_policy_artifact(good, expected_sha256="0" * 64)
    assert e4.value.code == "CHECKSUM_MISMATCH"
    pol = P.load_policy_artifact(good)
    frozen = copy.deepcopy(pol.artifact)
    assert pol.score([[0.5] * P.FEATURE_DIM]) == pol.score([[0.5] * P.FEATURE_DIM])
    assert pol.artifact == frozen  # weights are never updated at inference time
    with pytest.raises(P.PolicyLoadError) as e5:
        pol.score([[0.0] * (P.FEATURE_DIM - 1)])
    assert e5.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"


def test_env_loader_fails_closed(monkeypatch, tmp_path):
    monkeypatch.delenv("MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("MODEL2_POLICY_SHA256", raising=False)
    monkeypatch.delenv("MODEL2_POLICY_BETA", raising=False)
    default_guide, default_reason = P.policy_guide_from_env()
    assert default_reason is None and default_guide is not None and default_guide.policy.file_sha256 == P.DEFAULT_MODEL2_POLICY_SHA256
    monkeypatch.setenv("MODEL2_POLICY_PATH", "")
    assert P.policy_guide_from_env() == (None, "MODEL_ARTIFACT_NOT_CONFIGURED")
    p = _write(tmp_path, _artifact())
    monkeypatch.setenv("MODEL2_POLICY_PATH", str(p))
    monkeypatch.delenv("MODEL2_POLICY_SHA256", raising=False)
    assert P.policy_guide_from_env() == (None, "MODEL_ARTIFACT_NOT_CONFIGURED")
    monkeypatch.setenv("MODEL2_POLICY_SHA256", "f" * 64)
    assert P.policy_guide_from_env() == (None, "CHECKSUM_MISMATCH")
    import hashlib

    monkeypatch.setenv("MODEL2_POLICY_SHA256", hashlib.sha256(p.read_bytes()).hexdigest())
    monkeypatch.setenv("MODEL2_POLICY_BETA", "nan")
    assert P.policy_guide_from_env() == (None, "INVALID_POLICY_BETA")
    monkeypatch.setenv("MODEL2_POLICY_BETA", "0.5")
    guide, reason = P.policy_guide_from_env()
    assert reason is None and guide.beta == 0.5


def test_env_loader_reuses_the_verified_artifact_until_the_file_changes(monkeypatch, tmp_path):
    """O1 (run production-runtime-default-cutover): the hook builds a guide per request; an unchanged, already verified
    artifact is not re-read/re-hashed each time, but ANY change of the file (size/mtime) re-runs the full verification."""
    import hashlib
    import os

    p = _write(tmp_path, _artifact(), "reuse.json")
    monkeypatch.setenv("MODEL2_POLICY_PATH", str(p))
    monkeypatch.setenv("MODEL2_POLICY_SHA256", hashlib.sha256(p.read_bytes()).hexdigest())
    monkeypatch.delenv("MODEL2_POLICY_BETA", raising=False)
    loads = []
    real = P.load_policy_artifact
    monkeypatch.setattr(P, "load_policy_artifact", lambda *a, **k: loads.append(1) or real(*a, **k))
    g1, r1 = P.policy_guide_from_env()
    g2, r2 = P.policy_guide_from_env()
    assert r1 is None and r2 is None and len(loads) == 1
    assert g1 is not g2 and g1.policy is g2.policy  # per-request guide state, one immutable verified policy
    bad = _artifact()
    bad["weights"]["w"][0] = 9.0  # same JSON shape, tampered weights
    p.write_text(json.dumps(bad), encoding="utf-8")
    st = p.stat()
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))
    assert P.policy_guide_from_env() == (None, "CHECKSUM_MISMATCH") and len(loads) == 2


# --- guide runtime faults ---------------------------------------------------------------------------


def test_guide_runtime_faults_disable_guidance():
    feats = [[0.0] * P.FEATURE_DIM, [1.0] * P.FEATURE_DIM]
    g = P.PolicyGuide(policy=_Scored(lambda i, f: float("nan")))
    assert g.offsets(feats) is None and g.disabled_reason == "NON_FINITE_SCORES"
    assert g.offsets(feats) is None  # stays disabled for the rest of the search

    class _Short:
        model_id = "short"

        def score(self, feats):
            return [0.0]

    g2 = P.PolicyGuide(policy=_Short())
    assert g2.offsets(feats) is None and g2.disabled_reason == "UNKNOWN_ACTION_IDS"

    class _Boom:
        model_id = "boom"

        def score(self, feats):
            raise RuntimeError("model load failure")

    g3 = P.PolicyGuide(policy=_Boom())
    assert g3.offsets(feats) is None and g3.disabled_reason == "POLICY_RUNTIME_FAULT"

    class _Slow:
        model_id = "slow"

        def score(self, feats):
            time.sleep(0.03)
            return [0.0] * len(feats)

    g4 = P.PolicyGuide(policy=_Slow(), max_call_ms=5.0)
    assert g4.offsets(feats) is None and g4.disabled_reason == "POLICY_TIMEOUT"
    g5 = P.PolicyGuide(policy=_Scored(lambda i, f: 0.0))
    assert g5.offsets([]) is None and g5.disabled_reason is None
    off = g5.offsets(feats)
    assert off is not None and all(math.isfinite(x) for x in off)


# --- guided search safety ------------------------------------------------------------------------------


def _summary(res):
    bp = res.best_plan
    return (res.status, dict(bp.answers) if bp else None, bp.verification_report.passed if bp else None)


@pytest.mark.parametrize("goal", GOALS, ids=[g.goal_kind for g in GOALS])
def test_adversarial_and_faulty_policies_never_change_answers(goal):
    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_wall_clock_ms=1e9)
    base = _summary(dp.plan(frame=fr, goal_specs=(goal,), budget=budget))
    assert base[0] == "GOAL_VERIFIED" and base[2] is True
    spy = _Scored(lambda i, f: -100.0 * f[P.FEATURE_NAMES.index("inputs_goal_operand")] + 7.0 * i)  # actively anti-goal
    for pol, beta in ((spy, 50.0), (_Scored(lambda i, f: float("inf")), 1.0)):
        guide = P.PolicyGuide(policy=pol, beta=beta, max_call_ms=1e9)
        res = P.plan_with_policy_fallback(dp, policy_guide=guide, frame=fr, goal_specs=(goal,), budget=budget)
        assert _summary(res) == base
        assert res.telemetry["expanded_states"] <= budget.max_expanded_states
    # The policy only ever sees floats — no state object, so it cannot mutate geometry.
    assert spy.seen_types <= {list, float}


def test_fallback_restores_deterministic_search_after_budget_exhaustion():
    class _Res:
        def __init__(self, status):
            self.status, self.telemetry = status, {"expanded_states": 7}

    class _Planner:
        def __init__(self):
            self.calls = []

        def plan(self, *, policy_guide, **kw):
            self.calls.append(policy_guide is not None)
            return _Res("SEARCH_RESOURCE_LIMIT" if policy_guide is not None else "GOAL_VERIFIED")

    pl = _Planner()
    out = P.plan_with_policy_fallback(pl, policy_guide=P.PolicyGuide(policy=_Scored(lambda i, f: 0.0)))
    assert out.status == "GOAL_VERIFIED" and pl.calls == [True, False]
    assert out.telemetry["policy_fallback"]["guided_status"] == "SEARCH_RESOURCE_LIMIT"
    pl2 = _Planner()
    assert P.plan_with_policy_fallback(pl2, policy_guide=None).status == "GOAL_VERIFIED" and pl2.calls == [False]


def test_policy_changes_expansion_order_but_not_results():
    fr = _frame()
    goal = GOALS[0]
    dp = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, max_wall_clock_ms=1e9)
    seen = {}
    direct = P.FEATURE_NAMES.index("op=op.project_point_to_plane")
    for name, fn in (("m0", None), ("pro_direct", lambda i, f: 5.0 * f[direct]), ("anti_direct", lambda i, f: -5.0 * f[direct])):
        log = P.ExperienceLog()
        guide = P.PolicyGuide(policy=_Scored(fn), beta=3.0, max_call_ms=1e9) if fn else None
        res = dp.plan(frame=fr, goal_specs=(goal,), budget=budget, policy_guide=guide, experience=log)
        seen[name] = ([s["state_sig"] for s in log.solutions], _summary(res))
    assert len({tuple(v[0]) for v in seen.values()}) > 1  # the policy really reorders which verified plan is reached first
    assert len({json.dumps(v[1], sort_keys=True) for v in seen.values()}) == 1


# --- experience + dataset guards ------------------------------------------------------------------------


def test_experience_log_is_bounded_and_labels_are_verified():
    log = P.ExperienceLog(max_expansions=2)
    res = DynamicConstructionPlanner(mode="v2").plan(frame=_frame(), goal_specs=(GOALS[0],), budget=SearchBudget(max_plans=3, max_wall_clock_ms=1e9), experience=log)
    assert res.status == "GOAL_VERIFIED"
    assert len(log.expansions) == 2 and log.truncated
    assert log.solutions and all(s["kernel_verified"] and s["graph_sha256"] for s in log.solutions if s["answers"])
    full = P.ExperienceLog()
    DynamicConstructionPlanner(mode="v2").plan(frame=_frame(), goal_specs=(GOALS[0],), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9), experience=full)
    lab = PIPE.label_problem([{"expansions": full.expansions, "solutions": full.solutions, "status": "GOAL_VERIFIED"}])
    pref = [c for g in lab["groups"] for c in g["candidates"] if c["label"] == "PREFERRED_VERIFIED"]
    assert lab["verified_solutions"] >= 1 and pref and all(c["cost_to_go"] is not None for c in pref)


def test_dataset_poisoning_guard():
    ok_c = {"label": "PREFERRED_VERIFIED", "features": [0.0] * P.FEATURE_DIM}
    groups = [
        {"provenance": "deterministic_verified_search", "candidates": [ok_c]},
        {"provenance": "llm_guess", "candidates": [ok_c]},
        {"provenance": "verified_correction", "candidates": [{**ok_c, "label": "GOOD"}]},
        {"provenance": "verified_correction", "candidates": [{**ok_c, "features": [float("nan")] * P.FEATURE_DIM}]},
        {"provenance": "verified_correction", "candidates": [{**ok_c, "features": [0.0]}]},
    ]
    kept, dropped = PIPE.validate_groups(groups)
    assert len(kept) == 1
    assert dropped == {"UNVERIFIED_PROVENANCE": 1, "INVALID_TRAINING_LABEL": 1, "NON_FINITE_OR_WRONG_DIM_FEATURE": 2}


def test_training_updates_weights_and_is_deterministic():
    log = P.ExperienceLog()
    several_methods = GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "D"]}, "a")  # better and worse moves to tell apart
    for goal in (*GOALS, several_methods):
        DynamicConstructionPlanner(mode="v2").plan(frame=_frame(), goal_specs=(goal,), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9), experience=log)
    groups = [{"provenance": "deterministic_verified_search", **g} for g in PIPE.label_problem([{"expansions": log.expansions, "solutions": log.solutions, "status": "GOAL_VERIFIED"}])["groups"]]
    a0, _ = PIPE.train_model(groups, hidden=0, lr=0.01, epochs=0, l2=0.0, seed=1)
    a1, c1 = PIPE.train_model(groups, hidden=0, lr=0.01, epochs=5, l2=0.0, seed=1)
    a2, _ = PIPE.train_model(groups, hidden=0, lr=0.01, epochs=5, l2=0.0, seed=1)
    assert a1["weights"] != a0["weights"] and a1["weights"] == a2["weights"]
    assert c1[-1]["train_loss"] <= c1[0]["train_loss"]


# --- product route (experimental flag; default off) -----------------------------------------------------


def test_trained_policy_mode_on_plan_endpoint(monkeypatch, tmp_path):
    monkeypatch.setenv("CONSTRUCTION_ROUTES", "open")  # experimental routes are off (404) by default
    import hashlib

    from app.main import app

    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    payload = {
        "case_id": "api_policy",
        "problem_text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).",
        "raw_facts_payload": {
            "schema": "typed-facts/2",
            "facts": [
                {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
                {"id": "f1", "kind": "right_angle", "role": "premise", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông tại B"]},
                {"id": "f2", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
                {"id": "f3", "kind": "length", "role": "premise", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
                {"id": "f4", "kind": "perpendicular", "role": "premise", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc với (ABC)"]},
                {"id": "f5", "kind": "length", "role": "premise", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["SA = 2a"]},
                {"id": "q1", "kind": "question", "role": "question", "quantity": "distance", "points_a": ["A"], "points_b": ["S", "B", "C"], "quotes": ["Tính khoảng cách từ A đến (SBC)"]},
            ],
        },
        "max_plans": 2,
    }
    client = TestClient(app)
    p = _write(tmp_path, _artifact([0.3 * ((i % 5) - 2) for i in range(P.FEATURE_DIM)]))
    monkeypatch.setenv("MODEL2_POLICY_PATH", str(p))
    monkeypatch.setenv("MODEL2_ADVISOR_MODE", "off")  # a client cannot switch on a model when server is off
    off = client.post("/api/simulation/construction/plan", json={**payload, "advisor_mode": "trained_policy"}).json()
    assert "model2_policy" not in json.dumps(off) and off["status"] == "SERVED"
    monkeypatch.delenv("MODEL2_ADVISOR_MODE", raising=False)  # Step 21 default is trained_policy (server-enabled)
    for pin, loaded in ((hashlib.sha256(p.read_bytes()).hexdigest(), True), ("0" * 64, False)):
        monkeypatch.setenv("MODEL2_POLICY_SHA256", pin)
        r = client.post("/api/simulation/construction/plan", json={**payload, "advisor_mode": "trained_policy"})
        assert r.status_code == 200 and r.headers.get("cache-control") == "no-store"
        body = r.json()
        assert body["status"] == "SERVED" and body["answer"] == "2a√5/5"
        assert "model2_policy" in json.dumps(body) and (f'"loaded": {str(loaded).lower()}' in json.dumps(body))


def test_v3_opt_batched_features_scaled_inference_and_adaptive_warmup(tmp_path):
    from app.simulation.construction.planner import _collect_typed_views, _compute_heuristic, _generate_candidates
    from app.simulation.construction.state import PlannerSearchState

    fr = _frame()
    objs = {}
    rels = set(r if not r[2] else (r[0], tuple(sorted(r[1]))) for r in fr.given_relations)
    # Use ExperienceLog from search vs candidate_features_batch on real expanded states
    log = P.ExperienceLog()
    dp = DynamicConstructionPlanner(mode="v2")
    dp.plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_plans=1, max_wall_clock_ms=1e9), experience=log)
    assert log.expansions

    # Verify V3-opt fast scaled score matches exact mlp_forward within 1e-12 for both hidden=0 and hidden=16
    for hidden in (0, 16):
        groups = [{"provenance": "deterministic_verified_search", **g} for g in PIPE.label_problem([{"expansions": log.expansions, "solutions": log.solutions, "status": "GOAL_VERIFIED"}])["groups"]]
        art, _ = PIPE.train_model(groups, hidden=hidden, lr=0.01, epochs=3, l2=1e-4, seed=1)
        art = PIPE.finalize_artifact(art, model_id="test-opt", version=f"h{hidden}", parent=None, dataset_sha="0" * 64, config={})
        pol = P.load_policy_artifact(_write(tmp_path, art, f"h{hidden}.json"))
        feats = [c["features"] for ex in log.expansions for c in ex["candidates"]]
        fast = pol.score(feats)
        slow = [P.mlp_forward(art["architecture"], art["weights"], [(v - m) / s for v, m, s in zip(f, art["normalization"]["mean"], art["normalization"]["std"])]) for f in feats]
        max_diff = max(abs(a - b) for a, b in zip(fast, slow))
        assert max_diff < 1e-12, (hidden, max_diff)

    # Verify Adaptive M0-first warmup_m0_expansions incurs 0 policy calls when solved within k expansions,
    # and still switches cleanly when unsolved after k expansions.
    lin_art = _artifact([0.2 * ((i % 3) - 1) for i in range(P.FEATURE_DIM)])
    lin_pol = P.load_policy_artifact(_write(tmp_path, lin_art, "lin.json"))
    g_warm = P.PolicyGuide(policy=lin_pol, beta=0.5, warmup_m0_expansions=10)
    res_warm = dp.plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_plans=1, max_wall_clock_ms=1e9), policy_guide=g_warm)
    assert res_warm.status == "GOAL_VERIFIED"
    assert g_warm.calls == 0

    g_esc = P.PolicyGuide(policy=lin_pol, beta=0.5, warmup_m0_expansions=1)
    res_esc = dp.plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_plans=1, max_wall_clock_ms=1e9), policy_guide=g_esc)
    assert res_esc.status == "GOAL_VERIFIED"
    assert g_esc.telemetry()["warmup_m0_expansions"] == 1



def test_m0_rerun_with_shared_operator_memo_is_the_same_search_only_cheaper():
    """Controller V2 (run production-runtime-default-cutover): an exhausted guided search re-runs M0 with the guided
    phase's operator memo. Same frame => same metric => the memo is a pure cache: the re-run's status, answers, plans and
    expanded states must equal the unshared re-run, and it must actually reuse operator results."""
    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    anti = _Scored(lambda i, f: -100.0 * f[P.FEATURE_NAMES.index("inputs_goal_operand")] + 7.0 * i)
    compared = 0
    for goal in GOALS:
        m0 = dp.plan(frame=fr, goal_specs=(goal,), budget=SearchBudget(max_wall_clock_ms=1e9, reuse_operator_results=True))
        tight = SearchBudget(max_wall_clock_ms=1e9, reuse_operator_results=True,
                             max_expanded_states=max(1, m0.telemetry["expanded_states"] - 1))
        out = {}
        for share in (False, True):
            guide = P.PolicyGuide(policy=anti, beta=50.0, max_call_ms=1e9, share_operator_results=share)
            res = P.plan_with_policy_fallback(dp, policy_guide=guide, frame=fr, goal_specs=(goal,), budget=tight)
            out[share] = ("policy_fallback" in res.telemetry, _summary(res), len(res.plans),
                          res.telemetry["expanded_states"], res.telemetry.get("operator_cache"))
        if not out[False][0]:
            continue  # the guided phase did not exhaust: no re-run to compare on this goal
        compared += 1
        assert out[True][:4] == out[False][:4]
        assert out[True][4]["hits"] > out[False][4]["hits"]  # the re-run reused the guided phase's operator results
    assert compared >= 1
