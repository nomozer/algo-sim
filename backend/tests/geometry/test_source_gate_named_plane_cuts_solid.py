# -*- coding: utf-8 -*-
"""Source Gate: a named plane defined through a point parallel to a face, still the subject, cutting the solid.

"Mặt phẳng (α) qua M và song song với (UVWX) cắt khối chóp theo một thiết diện. Tính diện tích thiết diện đó." was refused
`SOURCE_OBJECT_MISMATCH` (FRESH_C176_DEV_09): the definition's tail "cắt khối chóp theo một thiết diện" was neither a
declared edge cut nor an area question, so `_het_dinh_nghia` rejected it and the section word was never bound. The tail
is now read when the phrase names the call's solid (`_cum_goi_khoi`). Relabelled wordings, never the corpus text alone;
controls stay refused. Deterministic route, Model 1 stubbed out. Offline.
"""
from __future__ import annotations

import pytest

from app.ai import local_slm_extractor as LSE
from app.ai.adaptive_input_router import route_text_input_local_slm


@pytest.fixture(autouse=True)
def _no_model1(monkeypatch):
    def _stub(*_a, **_k):
        raise RuntimeError("Model 1 is not available in this test")

    monkeypatch.setattr(LSE, "run_local_slm_extraction", _stub)


def _rd(text: str) -> dict:
    try:
        out = route_text_input_local_slm(text, closure_mode=LSE.V9_CLOSURE_MODE, normalizer_version="v4", runtime=None,
                                         allow_download=False)
    except RuntimeError:
        return {"status": "MODEL1_REQUIRED"}
    return (out.response or {}).get("route_d") or {}


_BASE = ("Cho hình chóp {S}.{B} có đáy {B} là hình vuông cạnh {c}, cạnh bên {S}{A} vuông góc với ({B}) và {S}{A} = {h}. "
         "Gọi {M} là trung điểm cạnh {S}{A}. Mặt phẳng ({p}) qua {M} và song song với ({B}) {cut}. Tính diện tích thiết diện đó.")


def _text(cut: str = "cắt khối chóp theo một thiết diện", **kw: str) -> str:
    v = {"S": "S", "B": "ABCD", "A": "A", "c": "2a", "h": "4a", "M": "N", "p": "β", **kw}
    return _BASE.format(cut=cut, **v)


@pytest.mark.parametrize("text, answer", [
    (_text(S="P", B="UVWX", A="U", c="4a", h="6a", M="M", p="α"), "4a²"),
    (_text(), "a²"),
    (_text(cut="cắt hình chóp theo thiết diện"), "a²"),
    (_text(cut="cắt khối chóp S.ABCD theo một thiết diện"), "a²"),
])
def test_named_plane_cutting_the_solid_is_served(text, answer):
    rd = _rd(text)
    assert rd.get("status") == "SERVED", (rd.get("status"), (rd.get("refusal") or {}).get("code"))
    assert rd.get("answers") == {"q1": answer}


@pytest.mark.parametrize("name, text", [
    ("other-solid-kind", _text(cut="cắt khối lăng trụ theo một thiết diện")),
    ("other-solid-symbol", _text(cut="cắt khối chóp T.ABCD theo một thiết diện")),
    ("negated-parallel", _text().replace("song song với", "không song song với")),
])
def test_controls_stay_refused(name, text):
    assert _rd(text).get("status") != "SERVED", name
