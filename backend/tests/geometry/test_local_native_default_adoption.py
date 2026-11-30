# -*- coding: utf-8 -*-
"""Regression and contract tests for `local-native-default-adoption` fixes (`0` external AI calls)."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pytest

from app import main as M
from app.ai import adaptive_input_router as AIR
from app.ai import hybrid_offline as HO
from app.ai import local_slm_runtime as LSR
from app.ai.slm_verified_normalizer import detect_ambiguous_typos, normalize_for_slm_grounding
from scripts.build_local_first_acceptance_manifest import eval_answer_numeric
from tests.route_client import route_client

ROOT = Path(__file__).resolve().parents[3]
MANIFEST_110 = (
    ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "local-first-cutover-completion"
    / "LOCAL_FIRST_ACCEPTANCE_MANIFEST.json"
)


@pytest.fixture(autouse=True)
def _cleanup_runtime():
    yield
    LSR.shutdown_global_local_slm_runtimes()


def test_lfa_nf_12_cases_all_solve_locally_and_match_oracles(monkeypatch: pytest.MonkeyPatch) -> None:
    """All 12 historical natural_gemini_fallback prompts solve locally under local-only-scoped without API calls."""
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    manifest = json.loads(MANIFEST_110.read_text(encoding="utf-8"))
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    for case in manifest["strata"]["natural_gemini_fallback"]:
        prompt = case.get("problem_text") or case["prompt"]
        out = AIR.route_text_input_local_slm(
            prompt,
            model_key="v9-active",
            strategy="v9_canonical_closure",
            closure_mode="v9_canonical_closure",
            normalizer_version="v4",
            policy=pol,
            use_cache=False,
        )
        assert out.status == "SERVED", (case["case_id"], out.response.get("route_d", {}).get("refusal"))
        assert out.telemetry.total_provider_calls == 0, case["case_id"]
        rd = out.response["route_d"]
        if case["case_id"] == "lfa_nf_12":
            assert rd.get("extraction_mode") == "LOCAL_PARSER_AFTER_V3_NORMALIZER"
        ans_text = str(rd["answers"]["q1"])
        oracle_val = eval_answer_numeric(case["gold_contract_verified_answer"])
        obs_val = eval_answer_numeric(ans_text)
        assert math.isclose(obs_val, oracle_val, rel_tol=1e-6), (case["case_id"], ans_text, oracle_val)


def test_lowering_v2_and_normalizer_v4_variants_and_fail_closed_controls() -> None:
    """Verify bare standalone curved headers, polite goal prefixes, bare hosted polyhedra, and strict negative guards."""
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    positives = [
        ("Hình nón (N) có bán kính đáy bằng 3a và chiều cao bằng 4a. Em hãy tính diện tích xung quanh của hình nón (N).", 15.0 * math.pi),
        ("Khối trụ (T) có bán kính đáy bằng 2a và chiều cao bằng 5a. Các em hãy tính thể tích khối trụ (T).", 20.0 * math.pi),
        ("Mặt cầu (S) có bán kính bằng 4a. Hãy tìm diện tích mặt cầu (S).", 64.0 * math.pi),
        ("Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại B với AB = 3a, BC = 4a và AA' = 12a. Tính bán kính mặt cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'.", 13.0 / 2.0),
    ]
    for prompt, expected_num in positives:
        out = AIR.route_text_input(prompt, allow_live_ai=False, policy=pol)
        assert out.status == "SERVED", (prompt, out.response.get("route_d", {}).get("refusal"))
        assert out.telemetry.total_provider_calls == 0
        # Every quote emitted on payload must stay an exact substring of the original prompt.
        payload = out.local_parse_result.payload
        for sec in ("solids", "premises", "relations", "simulation_goals", "math_goals"):
            for item in payload.get(sec) or ():
                assert str(item.get("quote") or "") in prompt, (sec, item)
        assert math.isclose(eval_answer_numeric(out.response["route_d"]["answers"]["q1"]), expected_num, rel_tol=1e-6)

    # Negative curved controls remain fail-closed
    negatives = [
        "Hình nón (N) có bán kính đáy bằng 3a, chiều cao bằng 4a, thiết diện qua trục là tam giác cân. Tính diện tích thiết diện.",
        "Cho hình nón cụt có bán kính hai đáy 2a và 4a, chiều cao 3a. Tính thể tích.",
        "Hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 4a. Tính diện tích của hình trụ (T).",
        "Mặt cầu (S). Tính thể tích khối cầu (S).",
    ]
    for neg in negatives:
        out = AIR.route_text_input(neg, allow_live_ai=False, policy=pol)
        assert out.status != "SERVED", neg
        assert out.telemetry.total_provider_calls == 0


def test_fast_typo_detector_matches_full_normalizer_and_fingerprints() -> None:
    """`detect_ambiguous_typos` agrees with `normalize_for_slm_grounding` and semantic fingerprint tracks lowering/2."""
    samples = [
        "Cho hình chóp S.ABCD có đáy là hình vuông cạnh a, SA vuông góc với (ABCD) và SA=2a. Tính thể tích.",
        "Cho hình chop S.ABC có đáy là tam giác đều cạnh a, SA vuông góc với (ABC). Tính thể tích.",
        "Cho lăng tru ABC.A'B'C' có đáy là tam giác đều cạnh a, AA'=a. Tính thể tích.",
        "Cho hình chóp S.ABC có trung điêm M của BC, SA vuông goc đáy. Tính thể tích.",
        "Cho hình chóp S.ABC có mặt phăng (SAB) vuông góc đáy. Tính thể tích.",
    ]
    for s in samples:
        fast = detect_ambiguous_typos(s, normalizer_version="v4")
        full = normalize_for_slm_grounding(s, normalizer_version="v4")
        assert bool(fast) == full.typo_detected, s
        assert tuple(fast) == full.ambiguity_flags, s

    fp = LSR.model1_semantic_fingerprint_components(force_recompute=True)
    assert "local_curved_sphere_lowering.py" in fp
    assert len(fp["local_curved_sphere_lowering.py"]) == 64


def test_cgroup_thread_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Thread resolver respects Linux cgroup CPU quota when env var and explicit arg are unset."""
    cgroup_v2 = tmp_path / "cpu.max"
    cgroup_v2.write_text("200000 100000\n", encoding="utf-8")
    monkeypatch.delenv("LOCAL_SLM_THREADS", raising=False)
    monkeypatch.setattr(LSR.os, "name", "posix")
    monkeypatch.setattr(LSR.os, "cpu_count", lambda: 16)
    orig_path = LSR.Path

    def _patched_path(p: str | os.PathLike[str]):
        if str(p) == "/sys/fs/cgroup/cpu.max":
            return cgroup_v2
        if str(p).startswith("/sys/fs/cgroup/"):
            return tmp_path / "__missing__"
        return orig_path(p)

    monkeypatch.setattr(LSR, "Path", _patched_path)
    assert LSR._detect_effective_cpu_limit() == 2
    assert LSR.resolve_default_threads(None) == 2
    # Explicit env override still takes precedence over cgroup auto-cap
    monkeypatch.setenv("LOCAL_SLM_THREADS", "4")
    assert LSR.resolve_default_threads(None) == 4


def test_invalid_local_slm_model_returns_503_no_store(monkeypatch: pytest.MonkeyPatch) -> None:
    """Invalid LOCAL_SLM_MODEL returns structured HTTP 503 with Cache-Control: no-store instead of 500."""
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("LOCAL_SLM_MODEL", "nonexistent-model-xyz")
    client = route_client(M.app)
    r = client.post(
        "/api/analyze",
        json={
            "input": {
                "type": "text",
                "content": "Cho hình chóp S.ABC có đáy là tam giác đều cạnh a, SA=a. Tính thể tích.",
            }
        },
    )
    assert r.status_code == 503
    assert r.headers.get("cache-control") == "no-store"
    body = r.json()
    assert body["reason_code"] == "INVALID_LOCAL_SLM_MODEL"
    assert body["failure_kind"] == "INFRASTRUCTURE_FAILURE"


def test_phase_f_v4_normalizer_closure_and_safety_guards() -> None:
    """Verify the 4 general `v4` Phase F rules solve target forms while never stripping real parenthetical planes or conditionals."""
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    solved_cases = [
        (
            "Cho hình chóp T.KLMN có đáy KLMN là hình chữ nhật với KL = 6a, KN = 9a, TK vuông góc với (KLMN) và TK = 9a. Gọi I thuộc cạnh TK sao cho TI/TK = 2/3. Mặt phẳng (α) qua I và song song với (KLMN). Tính diện tích thiết diện của hình chóp T.KLMN cắt bởi mặt phẳng (α).",
            24.0,
        ),
        (
            "Cho hình nón (N6) (hình vẽ minh họa mặt cắt đối xứng) có bán kính đáy bằng 4a và chiều cao bằng 3a. Tính diện tích toàn phần của hình nón (N6).",
            36.0 * math.pi,
        ),
        (
            "Cho khối tứ diện M.KLP với các góc KML, LMP, PMK đều là góc vuông, còn ba cạnh MK, ML, MP lần lượt dài 3a, 5a và 8a. Tính thể tích khối tứ diện M.KLP.",
            20.0,
        ),
        (
            "Cho hình chóp T.DEF có đáy DEF là tam giác vuông tại E, hai cạnh góc vuông DE, EF lần lượt bằng 3a và 4a, cạnh bên TD = 4a và vuông góc với mặt phẳng (DEF), còn TE = 5a. Tính thể tích khối chóp T.DEF.",
            8.0,
        ),
    ]
    for prompt, exp in solved_cases:
        out = AIR.route_text_input_local_slm(
            prompt,
            model_key="v9-active",
            strategy="v9_canonical_closure",
            closure_mode="v9_canonical_closure",
            normalizer_version="v4",
            policy=pol,
            use_cache=False,
        )
        assert out.status == "SERVED", (prompt, out.response.get("route_d", {}).get("refusal"))
        assert out.response["route_d"]["extraction_mode"] == "LOCAL_PARSER_AFTER_V3_NORMALIZER"
        assert math.isclose(eval_answer_numeric(out.response["route_d"]["answers"]["q1"]), exp, rel_tol=1e-6)

    # Safety guards: never strip parenthetical geometric facts/planes or conditional `, còn ... thì`
    r_paren = normalize_for_slm_grounding(
        "Cho hình chóp S.ABCD (đáy ABCD là hình vuông cạnh 4a) có SA vuông góc với (ABCD), SA = 4a.",
        normalizer_version="v4",
    )
    assert "(đáy ABCD là hình vuông cạnh 4a)" in r_paren.canonical_text
    assert "(ABCD)" in r_paren.canonical_text

    r_cond = normalize_for_slm_grounding(
        "Cho hình chóp S.ABC có đáy ABC đều cạnh 3a. Nếu AB = 3a, còn BC = 5a thì thể tích bằng mấy?",
        normalizer_version="v4",
    )
    assert "nếu ab" in r_cond.canonical_text.lower() and "còn bc = 5a" in r_cond.canonical_text.lower()

