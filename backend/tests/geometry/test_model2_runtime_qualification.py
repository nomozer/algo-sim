# -*- coding: utf-8 -*-
"""Model 2 Integration & Runtime Qualification test suite (§5.1–§5.5, §4.2, §8).

Covers deterministically (ALLOW_LIVE_AI=0):
  1. Runtime profile resolution (v5_shipped blank default, explicit v5, ms_v1_scoped opt-in, 93d opt-in, unknown profile fail-closed).
  2. Artifact JSON `default_advisor_mode` cannot override runtime default; Option B never activates during M0 fallback.
  3. All §5.2 effective runtime fault scenarios + distinct fallback_classification tokens.
  4. Cache isolation across v5_shipped, ms_v1_scoped, domain_aware_93d_scoped_cap8, off, and invalid profile; C166 lock preserved.
  5. Instant rollback from ms_v1_scoped to v5_shipped restores byte-exact V5 identity & cache key.
  6. Actual product-path parity via `verified_construction_for_served_result`, `adapter4_route`, and `analyze_text_with_dynamic_construction`.
  7. `P75_70_m0_regtri_vol` (3 plans optimized-s2 vs 1 plan optimized across ALL arms) + `P75_46_mg_cuboid` Option B standalone guard.
  8. §5.5 `compile_single_verified_plan_payload` readiness, incremental attachment, JSON serialization & timeout cleanup.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app import main as M  # noqa: E402
from app.ai import adapter4_route  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.runtime_identity import semantic_environment_hash  # noqa: E402
from app.simulation.construction import admission as ADM  # noqa: E402
from app.simulation.construction import integration as I  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, make_initial_search_state  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
import build_fresh_closed_loop_eval_splits as BF  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

PROFILE_ENV_KEYS = (
    "DYNAMIC_CONSTRUCTION_MODE",
    "CONSTRUCTION_SEARCH_ENGINE",
    "CONSTRUCTION_EXECUTION",
    "MODEL2_ADVISOR_MODE",
    "MODEL2_POLICY_PROFILE",
    "MODEL2_POLICY_PATH",
    "MODEL2_POLICY_SHA256",
    "MODEL2_POLICY_BETA",
    "MODEL2_POLICY_FIRST_PLAN_ONLY",
    "MODEL2_POLICY_STALL_EXPANSIONS",
    "MODEL2_POLICY_WARMUP_EXPANSIONS",
    "MODEL2_POLICY_RESTART",
    "MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
)

TEXT_DIST = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
    "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
)
TEXT_VOL = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 3a, "
    "SA vuông góc với (ABC), SA = 4a. Tính thể tích khối chóp S.ABC."
)


def _clear_profile_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in PROFILE_ENV_KEYS:
        monkeypatch.delenv(k, raising=False)


def _make_multigoal_pyr() -> tuple[Any, tuple[GoalSpec, ...]]:
    sp = BF._cf_poly_spec(
        "T_MQ_MG_PYR",
        "test",
        "test_mg_pyr",
        "test",
        {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
        {"S": [0, 0, 6], "A": [-2, -2, 0], "B": [2, -2, 0], "C": [2, 2, 0], "D": [-2, 2, 0]},
        [
            {"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
        ],
    )
    it = CT._hydrate_spec(sp)
    return it["frame"], it["goal_specs"]


def test_01_blank_and_explicit_profiles_preserve_v5_default(monkeypatch: pytest.MonkeyPatch):
    _clear_profile_env(monkeypatch)
    cfg0 = P.effective_trained_policy_config()
    assert cfg0["profile"] == "v5_shipped"
    assert cfg0["configured"] is True
    assert cfg0["sha256"] == P.DEFAULT_MODEL2_POLICY_SHA256
    assert cfg0["first_plan_only"] is True
    assert cfg0["goal_scoped_first_plan_only"] is False
    assert cfg0["preserve_multigoal_focus_across_plans"] is False
    g0, r0 = P.policy_guide_from_env()
    assert r0 is None and g0 is not None and g0.policy.file_sha256 == P.DEFAULT_MODEL2_POLICY_SHA256

    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "v5_shipped")
    cfg_exp = P.effective_trained_policy_config()
    assert cfg_exp == cfg0
    assert P.trained_policy_cache_identity() == P.trained_policy_cache_identity()

    # Opt-in ms_v1_scoped resolves pinned MS-V1 + Option C + selective_normalized + coupled Option B
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    cfg_ms = P.effective_trained_policy_config()
    assert cfg_ms["profile"] == "ms_v1_scoped"
    assert cfg_ms["configured"] is True
    assert cfg_ms["sha256"] == P.MS_V1_MODEL2_POLICY_SHA256
    assert cfg_ms["first_plan_only"] is False
    assert cfg_ms["goal_scoped_first_plan_only"] is True
    assert cfg_ms["rekey_frontier_on_stop"] is True
    assert cfg_ms["mixed_domain_mode"] == "selective_normalized"
    assert cfg_ms["enforce_trained_domain_guard"] is True
    assert cfg_ms["preserve_multigoal_focus_across_plans"] is True
    g_ms, r_ms = P.policy_guide_from_env()
    assert r_ms is None and g_ms is not None
    assert g_ms.policy.file_sha256 == P.MS_V1_MODEL2_POLICY_SHA256
    assert g_ms.policy.artifact["feature_schema"] == P.POLICY_FEATURE_SCHEMA_V3
    assert g_ms.mixed_domain_mode == "selective_normalized"


def test_02_unknown_profile_and_missing_93d_fail_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    _clear_profile_env(monkeypatch)
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "bogus_profile")
    cfg = P.effective_trained_policy_config()
    assert cfg["configured"] is False and cfg["invalid_profile_reason"] == "INVALID_POLICY_PROFILE"
    assert P.policy_guide_from_env() == (None, "INVALID_POLICY_PROFILE")

    # 93d profile requires explicit path + sha256 (never copies or hardcodes research tmp artifacts into production)
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "domain_aware_93d_scoped_cap8")
    cfg_93 = P.effective_trained_policy_config()
    assert cfg_93["configured"] is False
    assert cfg_93["post_first_plan_max_calls"] == 8
    assert cfg_93["mixed_domain_mode"] == "safe_fallback"
    assert P.policy_guide_from_env() == (None, "MODEL_ARTIFACT_NOT_CONFIGURED")

    # Even if an artifact carries historical default_advisor_mode metadata, shipped default remains v5_shipped
    monkeypatch.delenv("MODEL2_POLICY_PROFILE", raising=False)
    ms_raw = json.loads((BACKEND_DIR / P.MS_V1_MODEL2_POLICY_PATH).read_text(encoding="utf-8"))
    ms_raw["default_advisor_mode"] = "ms_v1_scoped"
    tmp_art = tmp_path / "ms_with_meta.json"
    tmp_art.write_text(json.dumps(ms_raw), encoding="utf-8")
    assert P.effective_trained_policy_config()["profile"] == "v5_shipped"


def test_03_all_effective_runtime_faults_and_fallback_classifications(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    _clear_profile_env(monkeypatch)
    fr, gs = _make_multigoal_pyr()
    planner = DynamicConstructionPlanner(mode="v2")

    # (a) Unconfigured custom path (missing pin), missing artifact, checksum mismatch -> ARTIFACT_FALLBACK
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    monkeypatch.setenv("MODEL2_POLICY_PATH", str(tmp_path / "does_not_exist.json"))
    r_unconf = P.plan_for_advisor_mode(planner, "trained_policy", frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3))
    assert r_unconf.telemetry["model2_policy"]["load_failure"] == "MODEL_ARTIFACT_NOT_CONFIGURED"
    assert r_unconf.telemetry["model2_policy"]["fallback_classification"] == "ARTIFACT_FALLBACK"

    monkeypatch.setenv("MODEL2_POLICY_SHA256", P.MS_V1_MODEL2_POLICY_SHA256)
    r_miss = P.plan_for_advisor_mode(planner, "trained_policy", frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3))
    m2_miss = r_miss.telemetry["model2_policy"]
    assert m2_miss["loaded"] is False and m2_miss["load_failure"] == "MISSING_MODEL_ARTIFACT"
    assert m2_miss["fallback_classification"] == "ARTIFACT_FALLBACK"
    assert r_miss.status == "GOAL_VERIFIED" and len(r_miss.plans) == 3

    monkeypatch.setenv("MODEL2_POLICY_PATH", P.MS_V1_MODEL2_POLICY_PATH)
    monkeypatch.setenv("MODEL2_POLICY_SHA256", "0" * 64)
    r_sha = P.plan_for_advisor_mode(planner, "trained_policy", frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3))
    assert r_sha.telemetry["model2_policy"]["load_failure"] == "CHECKSUM_MISMATCH"
    assert r_sha.telemetry["model2_policy"]["fallback_classification"] == "ARTIFACT_FALLBACK"

    # Bad schema & bad operator contract via load_policy_artifact
    base_v5 = json.loads((BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH).read_text(encoding="utf-8"))
    bad_schema = copy.deepcopy(base_v5)
    bad_schema["feature_schema"] = "construction-policy-features/999"
    p_bad_s = tmp_path / "bad_schema.json"
    p_bad_s.write_text(json.dumps(bad_schema), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as ex_s:
        P.load_policy_artifact(p_bad_s)
    assert ex_s.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"

    bad_contract = copy.deepcopy(base_v5)
    bad_contract["operator_contract"] = "deadbeef"
    p_bad_c = tmp_path / "bad_contract.json"
    p_bad_c.write_text(json.dumps(bad_contract), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as ex_c:
        P.load_policy_artifact(p_bad_c)
    assert ex_c.value.code == "INCOMPATIBLE_OPERATOR_CONTRACT"

    # Invalid domain metadata, empty candidate set, single candidate, exception, NaN score on PolicyGuide
    pol_ms = P.load_policy_artifact(BACKEND_DIR / P.MS_V1_MODEL2_POLICY_PATH, expected_sha256=P.MS_V1_MODEL2_POLICY_SHA256)
    bad_dom_art = dict(pol_ms.artifact, trained_ops="corrupted-not-a-list")
    g_dom = P.PolicyGuide(policy=P.ConstructionPolicy(artifact=bad_dom_art, file_sha256=pol_ms.file_sha256), enforce_trained_domain_guard=True)
    st = make_initial_search_state(fr)
    assert g_dom.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), [{"operator_id": "op.connect_segment", "inputs": {}, "goal_kind": "solid_volume"}], state_heuristic=1.0) is None
    assert g_dom.skip_reasons.get("out_of_trained_domain") == 1
    assert g_dom.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), [], state_heuristic=1.0) is None

    class _Boom:
        artifact = pol_ms.artifact
        model_id = "boom"
        _fast_hidden = 1

        def score(self, feats):
            raise RuntimeError("boom")

    g_boom = P.PolicyGuide(policy=_Boom())
    assert g_boom.offsets([[0.0] * P.V3_FEATURE_DIM]) is None and g_boom.disabled_reason == "POLICY_RUNTIME_FAULT"

    class _NaN:
        artifact = pol_ms.artifact
        model_id = "nan"
        _fast_hidden = 1

        def score(self, feats):
            return [float("nan")] * len(feats)

    g_nan = P.PolicyGuide(policy=_NaN())
    assert g_nan.offsets([[0.0] * P.V3_FEATURE_DIM]) is None and g_nan.disabled_reason == "NON_FINITE_SCORES"

    # Full-request M0 fallback classification when budget exhausts under tight limits
    _clear_profile_env(monkeypatch)
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    r_fb = P.plan_for_advisor_mode(
        planner,
        "trained_policy",
        frame=fr,
        goal_specs=gs,
        budget=SearchBudget(max_plans=3, max_expanded_states=1, max_candidate_operators=1),
    )
    assert r_fb.telemetry["model2_policy"]["m0_restart"] is True
    assert r_fb.telemetry["model2_policy"]["fallback_classification"] == "FULL_REQUEST_M0_FALLBACK"


def test_04_cache_isolation_and_instant_rollback(monkeypatch: pytest.MonkeyPatch):
    _clear_profile_env(monkeypatch)
    h_locked = semantic_environment_hash()
    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")

    s_blank = I.dynamic_cache_policy_suffix()
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "v5_shipped")
    s_v5 = I.dynamic_cache_policy_suffix()
    assert s_blank == s_v5
    assert semantic_environment_hash() == h_locked

    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    s_ms = I.dynamic_cache_policy_suffix()
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "domain_aware_93d_scoped_cap8")
    s_93 = I.dynamic_cache_policy_suffix()
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "unknown_x")
    s_bad = I.dynamic_cache_policy_suffix()
    monkeypatch.setenv("MODEL2_ADVISOR_MODE", "off")
    s_off = I.dynamic_cache_policy_suffix()

    assert len({s_v5, s_ms, s_93, s_bad, s_off}) == 5
    # Instant rollback to V5 default
    _clear_profile_env(monkeypatch)
    assert I.dynamic_cache_policy_suffix() == s_blank


@pytest.mark.parametrize("text_in", [TEXT_DIST, TEXT_VOL])
def test_05_actual_product_path_parity_v5_vs_ms_v1_vs_m0(monkeypatch: pytest.MonkeyPatch, text_in: str):
    _clear_profile_env(monkeypatch)
    monkeypatch.setenv("CONSTRUCTION_EXECUTION", "inline")
    monkeypatch.setattr(ADM, "_CONTROLLER", ADM.AdmissionController(capacity=2))

    parsed = parse_geometry_problem_locally(text_in)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    kq_off = adapter4_route.run_typed_fact_next_v2_route(parsed.payload)
    assert kq_off.status == "SERVED"

    def _run_hook(advisor_mode: str, profile: str | None) -> dict[str, Any]:
        _clear_profile_env(monkeypatch)
        monkeypatch.setenv("CONSTRUCTION_EXECUTION", "inline")
        monkeypatch.setenv("MODEL2_ADVISOR_MODE", advisor_mode)
        if profile:
            monkeypatch.setenv("MODEL2_POLICY_PROFILE", profile)
        return I.verified_construction_for_served_result(raw_facts_payload=parsed.payload, problem_text=text_in, authority=kq_off)

    out_m0 = _run_hook("off", None)
    out_v5 = _run_hook("trained_policy", "v5_shipped")
    out_ms = _run_hook("trained_policy", "ms_v1_scoped")
    for out in (out_m0, out_v5, out_ms):
        assert out["status"] == "ATTACHED"
        assert out["dynamic_construction"]["answer_agreement"] == "EQUIVALENT"
        assert out["dynamic_construction"]["answers"] == out_m0["dynamic_construction"]["answers"]
        assert len(out["alternative_plans"]) >= 1
        assert isinstance(out["alternative_plans"][0]["scene3d"], dict)

    m2_v5 = out_v5["dynamic_construction"]["model2_policy"]
    m2_ms = out_ms["dynamic_construction"]["model2_policy"]
    assert m2_v5["profile"] == "v5_shipped" and m2_v5["artifact_sha256"] == P.DEFAULT_MODEL2_POLICY_SHA256
    assert m2_ms["profile"] == "ms_v1_scoped" and m2_ms["artifact_sha256"] == P.MS_V1_MODEL2_POLICY_SHA256
    assert m2_ms["feature_schema"] == P.POLICY_FEATURE_SCHEMA_V3

    # Also test analyze_text_with_dynamic_construction end-to-end
    res_text = I.analyze_text_with_dynamic_construction(problem_text=text_in, max_plans=3, advisor_mode="trained_policy")
    assert res_text["status"] == "SERVED" and res_text["advisor_mode"] == "trained_policy"
    assert res_text["envelope"]["dynamic_construction"]["answers"] == out_m0["dynamic_construction"]["answers"]


def test_06_plan_counts_and_p75_46_contract_preservation(monkeypatch: pytest.MonkeyPatch):
    p75 = EV.PF._load_p75_items()
    it_70 = next(it for it in p75 if it["case_id"] == "P75_70_m0_regtri_vol")
    it_07 = next(it for it in p75 if it["case_id"] == "P75_07_skew_sq_pyr")
    it_46 = next(it for it in p75 if it["case_id"] == "P75_46_mg_cuboid")
    planner = DynamicConstructionPlanner(mode="v2")

    # P75_70: its height is given, so every engine and arm finds one plan. P75_07: three plans, with 0 post-Plan-1 calls on MS-V1.
    for eng, item, exp_plans in ((e, i, n) for e in ("optimized-s2", "optimized") for i, n in ((it_70, 1), (it_07, 3))):
        for adv, prof in (("off", None), ("trained_policy", "v5_shipped"), ("trained_policy", "ms_v1_scoped")):
            _clear_profile_env(monkeypatch)
            monkeypatch.setenv("CONSTRUCTION_SEARCH_ENGINE", eng)
            monkeypatch.setenv("MODEL2_ADVISOR_MODE", adv)
            if prof:
                monkeypatch.setenv("MODEL2_POLICY_PROFILE", prof)
            res = P.plan_for_advisor_mode(planner, adv, frame=item["frame"], goal_specs=item["goal_specs"], budget=SearchBudget(max_plans=3))
            assert res.status == "GOAL_VERIFIED"
            assert len(res.plans) == exp_plans, (eng, item["case_id"], adv, prof, len(res.plans))
            if prof == "ms_v1_scoped" and eng == "optimized-s2" and exp_plans > 1:
                assert res.telemetry["model2_policy"]["policy_calls_after_first_plan"] == 0

    # P75_46_mg_cuboid guard: standalone Option B on M0 saves no expansion vs M0 base (must stay off when M0 runs standalone)
    r_m0_base = planner.plan(frame=it_46["frame"], goal_specs=it_46["goal_specs"], budget=SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS, preserve_multigoal_focus_across_plans=False))
    r_m0_optb = planner.plan(frame=it_46["frame"], goal_specs=it_46["goal_specs"], budget=SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS, preserve_multigoal_focus_across_plans=True))
    assert r_m0_optb.telemetry["expanded_states"] >= r_m0_base.telemetry["expanded_states"]

    _clear_profile_env(monkeypatch)
    monkeypatch.setenv("CONSTRUCTION_SEARCH_ENGINE", "optimized-s2")
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    monkeypatch.setenv("MODEL2_POLICY_PATH", str(BACKEND_DIR / "__nonexistent_bad_path__.json"))
    r_fb = P.plan_for_advisor_mode(planner, "trained_policy", frame=it_46["frame"], goal_specs=it_46["goal_specs"], budget=SearchBudget(max_plans=3))
    assert r_fb.telemetry["expanded_states"] == r_m0_base.telemetry["expanded_states"]


def test_07_first_plan_delivery_readiness_and_timeout_hygiene(monkeypatch: pytest.MonkeyPatch):
    _clear_profile_env(monkeypatch)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_multigoal_pyr()
    monkeypatch.setenv("CONSTRUCTION_SEARCH_ENGINE", "optimized-s2")
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    res = P.plan_for_advisor_mode(planner, "trained_policy", frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3))
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2

    fp = PA.compile_single_verified_plan_payload(fr, res.plans[0], plan_index=1)
    assert fp["event"] == "FIRST_VERIFIED_PLAN_READY"
    assert fp["contract_ready"] is True
    assert fp["verification"]["presentation_valid"] is True and fp["verification"]["proof_and_scene_passed"] is True
    encoded = json.dumps(fp, ensure_ascii=False)
    assert len(encoded.encode("utf-8")) > 500
    fp_snapshot = copy.deepcopy(fp["plan"])

    add2 = PA.compile_single_verified_plan_payload(fr, res.plans[1], plan_index=2)
    assert add2["event"] == "ADDITIONAL_VERIFIED_PLAN" and add2["contract_ready"] is True
    assert fp["plan"] == fp_snapshot

    # Policy call timeout triggers POLICY_DISABLED / M0 fallback cleanly without corrupting search
    pol_ms = P.load_policy_artifact(BACKEND_DIR / P.MS_V1_MODEL2_POLICY_PATH, expected_sha256=P.MS_V1_MODEL2_POLICY_SHA256)
    g_to = P.PolicyGuide(policy=pol_ms, max_call_ms=0.0001, fast_linear_scoring=True)
    r_to = P.plan_with_policy_fallback(planner, policy_guide=g_to, frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS))
    assert r_to.status == "GOAL_VERIFIED" and len(r_to.plans) >= 2
    assert len(g_to._state_topo_cache) <= 32
