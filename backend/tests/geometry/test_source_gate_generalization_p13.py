# -*- coding: utf-8 -*-
"""Source Gate / local grammar generalization (run production-runtime-default-cutover, Phase C).

Root-cause groups of the IP-3 unserved positives, tested on RELABELLED wordings (never the IP-3 texts) with negative
controls. Each positive must be served by the deterministic local route of the product (`route_text_input_local_slm`,
v9 closure, normalizer v4) WITHOUT Model 1; each control must not be served. Model 1 is replaced by a stub that records
calls and fails, so no llama-server starts. Offline.
"""
from __future__ import annotations

import pytest

from app.ai import local_slm_extractor as LSE
from app.ai.adaptive_input_router import route_text_input_local_slm

SLM_CALLS: list[str] = []


@pytest.fixture(autouse=True)
def _no_model1(monkeypatch):
    def _stub(text, *a, **k):
        SLM_CALLS.append(text)
        raise RuntimeError("Model 1 is not available in this test")

    monkeypatch.setattr(LSE, "run_local_slm_extraction", _stub)
    SLM_CALLS.clear()


def _rd(text: str) -> dict:
    try:
        out = route_text_input_local_slm(text, closure_mode=LSE.V9_CLOSURE_MODE, normalizer_version="v4", runtime=None,
                                         allow_download=False)
    except RuntimeError:
        return {"status": "MODEL1_REQUIRED"}
    return (out.response or {}).get("route_d") or {}


POSITIVES = [
    # G1 "đáy <BASE> <shape>" without the copula "là" (IP3S06–S10 class)
    ("G1", "Cho hình chóp S.ABCD đáy ABCD hình vuông cạnh 2a, SA ⊥ (ABCD), SA = 3a. Tính thể tích khối chóp nhé!", "4a³"),
    ("G1", "Cho hình chóp P.QRTU đáy QRTU hình chữ nhật, QR = 2, QU = 3, PQ ⊥ (QRTU), PQ = 4. Tính thể tích khối chóp P.QRTU.", "8"),
    # G2 goal-first with an unnamed base "biết đáy là …" (IP3S16–S20 class)
    ("G2", "Tính thể tích khối chóp S.ABC biết đáy là tam giác đều cạnh 2a, SA = 3a và SA vuông góc với đáy.", "a³√3"),
    ("G2", "Tính thể tích khối chóp W.XYZ biết đáy là tam giác đều cạnh 4, WX = 6 và WX vuông góc với đáy.", "8√3"),
    # G3 lateral face equilateral in a plane perpendicular to the base (IP3L04/L14/L29 class)
    ("G3", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, mặt bên SAB là tam giác đều và nằm trong mặt phẳng vuông góc với đáy (ABCD). Tính thể tích khối chóp S.ABCD.", "32√3/3"),
    ("G3", "Cho hình chóp T.EFGH có đáy EFGH là hình vuông cạnh 2a, mặt bên TEF là tam giác đều và nằm trong mặt phẳng vuông góc với đáy (EFGH). Tính thể tích khối chóp T.EFGH.", "4a³√3/3"),
    # G4 entailed lateral-edge clause on a right prism (IP3E09–E12 / P3M10 class)
    ("G4", "Cho hình lập phương ABCD.A'B'C'D' có AB = 3, các cạnh bên vuông góc với mặt đáy (ABCD). Tính thể tích khối lập phương ABCD.A'B'C'D'.", "27"),
    ("G4", "Cho hình hộp chữ nhật PQRS.P'Q'R'S' có PQ = 2, PS = 3, PP' = 4, các cạnh bên vuông góc với đáy. Tính thể tích khối hộp chữ nhật PQRS.P'Q'R'S'.", "24"),
    # G5 bare "hộp chữ nhật" + compact distance notation d(·;·) (IP3S26–S30 class)
    ("G5", "Cho hộp chữ nhật ABCD.A'B'C'D', AB=2a, AD=4a, AA'=3a. Tính d(AB;CC')?", "4a"),
    ("G5", "Cho hộp chữ nhật EFGH.E'F'G'H', EF=3, EH=5, EE'=2. Tính d(EF;GG')?", "5"),
    # G6 named base-edge dimensions "lần lượt là … còn đường cao … có độ dài …" on a box (IP3L03/L08/… class)
    ("G6", "Cho khối hộp chữ nhật ABCD.A'B'C'D' với các kích thước của hai cạnh đáy lần lượt là AB = 2a, AD = 3a còn đường cao AA' có độ dài 4a. Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'.", "24a³"),
    ("G6", "Cho khối hộp chữ nhật PQRS.P'Q'R'S' với các kích thước của hai cạnh đáy lần lượt là PQ = 3, PS = 2 còn đường cao PP' có độ dài 5. Tính thể tích khối hộp chữ nhật PQRS.P'Q'R'S'.", "30"),
    # G7 figure note + "với <base> là …" + "cạnh SA = x vuông góc với đáy (…)" (IP3S11–S15 class)
    ("G7", "Cho hình chóp S.ABC (minh họa như hình vẽ) với ABC là tam giác đều cạnh AB = 2, cạnh SA = 3 vuông góc với đáy (ABC). Dựng hình và tính thể tích khối chóp S.ABC.", "√3"),
    ("G7", "Cho hình chóp T.DEF (minh họa như hình vẽ) với DEF là tam giác đều cạnh DE = 4, cạnh TD = 6 vuông góc với đáy (DEF). Dựng hình và tính thể tích khối chóp T.DEF.", "8√3"),
]


@pytest.mark.parametrize("group, text, answer", POSITIVES, ids=[f"{g}-{i}" for i, (g, _, _) in enumerate(POSITIVES)])
def test_generalized_wording_is_served_exactly(group, text, answer):
    rd = _rd(text)
    assert rd.get("status") == "SERVED", (group, rd.get("status"), (rd.get("refusal") or {}).get("code"))
    assert rd.get("answers") == {"q1": answer}
    assert not SLM_CALLS, "served by the deterministic route, Model 1 never needed"


CONTROLS = [
    # base label does not belong to the solid: the copula may not be invented
    ("G1-mismatch", "Cho hình chóp S.ABCD đáy ABCE hình vuông cạnh 2a, SA ⊥ (ABCD), SA = 3a. Tính thể tích khối chóp S.ABCD."),
    # negated lateral-face relation
    ("G3-negated", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, mặt bên SAB là tam giác đều và không nằm trong mặt phẳng vuông góc với đáy (ABCD). Tính thể tích khối chóp S.ABCD."),
    # the lateral-edge clause is NOT redundant on a pyramid
    ("G4-pyramid", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA = 3, các cạnh bên vuông góc với đáy. Tính thể tích khối chóp S.ABCD."),
    # on an oblique prism the clause carries information the parser must not drop
    ("G4-oblique", "Cho hình lăng trụ ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2, AA' = 3, các cạnh bên vuông góc với đáy. Tính thể tích khối lăng trụ ABC.A'B'C'."),
    # plane is a lateral face, not the base
    ("G4-wrong-plane", "Cho hình lập phương ABCD.A'B'C'D' có AB = 3, các cạnh bên vuông góc với (ABB'A'). Tính thể tích khối lập phương ABCD.A'B'C'D'."),
    # conditional compact goal
    ("G5-conditional", "Cho hộp chữ nhật ABCD.A'B'C'D', AB=2a, AD=4a. Nếu AA'=3a thì tính d(AB;CC')?"),
    # a diagonal is not a base edge: the dimensions may not be read as edges
    ("G6-diagonal", "Cho khối hộp chữ nhật ABCD.A'B'C'D' với các kích thước của hai cạnh đáy lần lượt là AB = 2a, AC = 3a còn đường cao AA' có độ dài 4a. Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."),
    # a space diagonal is not the height
    ("G6-not-lateral", "Cho khối hộp chữ nhật ABCD.A'B'C'D' với các kích thước của hai cạnh đáy lần lượt là AB = 2a, AD = 3a còn đường cao AC' có độ dài 4a. Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."),
    # "với ABD là …" is not the base of S.ABC
    ("G7-not-base", "Cho hình chóp S.ABC (minh họa như hình vẽ) với ABD là tam giác đều cạnh AB = 2, cạnh SA = 3 vuông góc với đáy (ABC). Dựng hình và tính thể tích khối chóp S.ABC."),
]


@pytest.mark.parametrize("name, text", CONTROLS, ids=[n for n, _ in CONTROLS])
def test_controls_stay_refused(name, text):
    rd = _rd(text)
    assert rd.get("status") != "SERVED", (name, rd.get("answers"))


@pytest.mark.xfail(strict=True, reason="pre-existing, separate from the G2 fix: apex label 'V' makes the gate refuse "
                                       "QUESTION_CONTEXT_UNSUPPORTED even with a named base (fail-closed, never wrong)")
def test_apex_label_v_is_a_known_refusal():
    rd = _rd("Cho khối chóp V.XYZ có đáy XYZ là tam giác đều cạnh 4, VX = 6 và VX vuông góc với (XYZ). Tính thể tích khối chóp V.XYZ.")
    assert rd.get("status") == "SERVED"
