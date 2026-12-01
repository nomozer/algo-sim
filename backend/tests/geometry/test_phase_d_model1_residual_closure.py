# -*- coding: utf-8 -*-
"""Phase D unit tests — generalized Model 1 / Parser + Normalizer v4 residual closure and negative guards.

Verifies without Source Gate weakening or case/vertex hardcoding:
1. Renamed-vertex and rescaled paraphrases of the 3 D-144 residual failure families
   (`ln_064` projection onto named intersection, `ln_082` inline length+perpendicular + stated volume,
   `ln_094` plural `"các cạnh <SEG> = <VAL>"` benign redundant single segment) serve exact closed-form answers.
2. Strict negative controls (contradictory redundant length, contradictory stated volume,
   multi-segment `"các cạnh AB = ..., BC = ..."`, conditional `"Nếu ..."`, and negated clauses)
   remain unrewritten and fail closed cleanly.
"""
from __future__ import annotations

import math

import pytest

from app.ai import adaptive_input_router as AIR, hybrid_offline as HO, local_slm_runtime as LSR
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from scripts.build_local_first_acceptance_manifest import eval_answer_numeric


@pytest.fixture(autouse=True)
def _offline(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    yield
    LSR.shutdown_global_local_slm_runtimes()


def _run_local(text: str):
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    return AIR.route_text_input_local_slm(
        text,
        model_key="v9-active",
        strategy=None,
        closure_mode="v9",
        normalizer_version="v4",
        policy=pol,
        use_cache=False,
    )


@pytest.mark.parametrize(
    "prompt,expected_num,expected_rule",
    [
        # Paraphrases of ln_064 family (projection onto named diagonal intersection, renamed vertices & numbers)
        (
            "Cho hình chóp K.ABCD có đáy ABCD là hình chữ nhật với AB = 4a, AD = 6a. "
            "Hình chiếu vuông góc của K lên (ABCD) trùng với giao điểm I của hai đường chéo AC và BD và KI = 5a. "
            "Tính thể tích khối chóp K.ABCD.",
            40.0,
            "VN05_PROJ_INTERSECTION",
        ),
        (
            "Cho hình chóp T.EFGH có đáy EFGH là hình vuông cạnh 6a. "
            "Hình chiếu của T trên mặt phẳng (EFGH) là giao điểm J của EG và FH và TJ = 3a. "
            "Tính thể tích khối chóp T.EFGH.",
            36.0,
            "VN05_PROJ_INTERSECTION",
        ),
        # Paraphrases of ln_082 family (inline SEG = VAL perpendicular to plane + consistent solid_volume)
        (
            "Cho hình chóp K.ABCD có đáy ABCD là hình vuông cạnh 2a, KA = 2a√3 vuông góc với mặt phẳng (ABCD) "
            "và thể tích khối chóp bằng 8a³√3/3. Tính khoảng cách từ A đến (KBC).",
            math.sqrt(3.0),
            "VN05_INLINE_LEN_PERP_SPLIT",
        ),
        (
            "Cho hình chóp T.KLMN có đáy KLMN là hình vuông cạnh 6a, TK = 6a√3 vuông góc với (KLMN) "
            "và thể tích khối chóp bằng 72a³√3. Tính khoảng cách từ K đến (TLM).",
            3.0 * math.sqrt(3.0),
            "VN05_INLINE_LEN_PERP_SPLIT",
        ),
        # Paraphrases of ln_094 family (benign redundant single segment after plural "các cạnh")
        (
            "Cho hình chóp K.PQRS có đáy PQRS là hình vuông cạnh 6a, các cạnh PQ = 6a, "
            "KP vuông góc với (PQRS) và KP = 5a. Tính thể tích khối chóp K.PQRS.",
            60.0,
            "VN05_PLURAL_CAC_CANH_SINGLE_SEG",
        ),
        (
            "Cho hình chóp T.UVWX có đáy UVWX là hình vuông cạnh 3a, các cạnh WX = 3a, "
            "TU vuông góc với mặt phẳng (UVWX) và TU = 8a. Tính thể tích khối chóp T.UVWX.",
            24.0,
            "VN05_PLURAL_CAC_CANH_SINGLE_SEG",
        ),
    ],
)
def test_phase_d_generalized_paraphrases_serve_exact_with_zero_ai(
    prompt: str, expected_num: float, expected_rule: str
) -> None:
    norm = normalize_for_slm_grounding(prompt, normalizer_version="v4")
    assert norm.changed is True
    assert expected_rule in [s.rule_id for s in norm.steps]

    out = _run_local(prompt)
    assert out.status == "SERVED", (prompt, out.response.get("route_d", {}).get("refusal"))
    assert out.telemetry.total_provider_calls == 0
    obs = eval_answer_numeric(out.response["route_d"]["answers"]["q1"])
    assert math.isclose(obs, expected_num, rel_tol=1e-6), (obs, expected_num)


def test_phase_d_negative_controls_fail_closed_and_never_weaken_source_gate() -> None:
    # 1. Contradictory redundant edge (`hình vuông cạnh 4a` vs `các cạnh DE = 5a`) -> REFUSED
    contra_edge = (
        "Cho hình chóp H.DEFG có đáy DEFG là hình vuông cạnh 4a, các cạnh DE = 5a, "
        "HD vuông góc với (DEFG) và HD = 6a. Tính thể tích khối chóp H.DEFG."
    )
    res_ce = _run_local(contra_edge)
    assert res_ce.status == "REFUSED"
    assert res_ce.response["route_d"]["refusal"]["code"] in ("INCONSISTENT_FACTS", "CONTRADICTORY_DATA", "DEGENERATE_SOLID")

    # 2. Contradictory stated volume -> REFUSED
    contra_vol = (
        "Cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 4a, PE = 4a√3 vuông góc với mặt phẳng (EFGH) "
        "và thể tích khối chóp bằng 999a³. Tính khoảng cách từ E đến (PFG)."
    )
    res_cv = _run_local(contra_vol)
    assert res_cv.status == "REFUSED"
    assert res_cv.response["route_d"]["refusal"]["code"] in ("INCONSISTENT_FACTS", "CONTRADICTORY_DATA")

    # 3. Multi-segment list after "các cạnh" must NOT trigger VN05_PLURAL_CAC_CANH_SINGLE_SEG
    multi_seg = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, các cạnh AB = 3a, BC = 4a, "
        "SA vuông góc với (ABCD) và SA = 5a. Tính thể tích khối chóp S.ABCD."
    )
    n_multi = normalize_for_slm_grounding(multi_seg, normalizer_version="v4")
    assert "VN05_PLURAL_CAC_CANH_SINGLE_SEG" not in [s.rule_id for s in n_multi.steps]

    # 4. Conditional & negated sentences must never be rewritten by Phase D rules
    cond_txt = (
        "Cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 4a. "
        "Nếu PE = 4a√3 vuông góc với mặt phẳng (EFGH) thì khoảng cách từ E đến (PFG) bằng bao nhiêu?"
    )
    n_cond = normalize_for_slm_grounding(cond_txt, normalizer_version="v4")
    applied_cond = [s.rule_id for s in n_cond.steps if s.validation_result == "VALIDATED_MEANING_PRESERVING"]
    assert "VN05_INLINE_LEN_PERP_SPLIT" not in applied_cond
    assert "PE = 4a√3 vuông góc với mặt phẳng (EFGH)" in n_cond.canonical_text

    neg_proj = (
        "Cho hình chóp M.PQRS có đáy PQRS là hình chữ nhật với PQ = 6a, PS = 8a. "
        "Hình chiếu vuông góc của M lên (PQRS) không trùng với giao điểm O của hai đường chéo PR và QS và MO = 9a. "
        "Tính thể tích khối chóp M.PQRS."
    )
    n_neg = normalize_for_slm_grounding(neg_proj, normalizer_version="v4")
    applied_neg = [s.rule_id for s in n_neg.steps if s.validation_result == "VALIDATED_MEANING_PRESERVING"]
    assert "VN05_PROJ_INTERSECTION" not in applied_neg
    assert "không trùng với giao điểm O" in n_neg.canonical_text


def test_phase_d_regular_tetrahedron_modified_solid_volume_goal_served() -> None:
    prompt = "Cho tứ diện đều MNPQ cạnh 6a. Tính thể tích khối tứ diện đều MNPQ."
    res = _run_local(prompt)
    assert res.status == "SERVED", res.response.get("route_d", {}).get("refusal")
    assert res.telemetry.total_provider_calls == 0
    obs = eval_answer_numeric(res.response["route_d"]["answers"]["q1"])
    assert math.isclose(obs, 18.0 * math.sqrt(2.0), rel_tol=1e-6), obs

