# -*- coding: utf-8 -*-
"""IP3NM11-class determinacy (run production-runtime-default-cutover, Phase D).

A regular triangular prism with a base edge but NO height: an asked quantity that is the same for every height is served
WITH a verified `height-invariance-certificate/2` and a scene flagged `HEIGHT_INVARIANT_ILLUSTRATIVE` (`unique: False`,
the drawn height is illustrative only); a height-dependent quantity is refused `MISSING_DIMENSION`. Relabelled wording
(not the IP-3 text), parser route, offline.
"""
from __future__ import annotations

import pytest

from app.ai.adaptive_input_router import route_text_input
from app.simulation.geometry_functions.height_invariance import verify_height_invariance_certificate

BASE = "Cho hình lăng trụ tam giác đều KLM.K'L'M' có cạnh đáy bằng 4. "


def _route_d(question: str) -> dict:
    out = route_text_input(BASE + question)
    return (out.response or {}).get("route_d") or {}


@pytest.mark.parametrize("question, answer", [
    ("Tính khoảng cách từ K đến (L'MK).", "0"),        # K lies on the plane: 0 for every height
    ("Tính khoảng cách từ K đến LM.", "2√3"),          # in the base plane
    ("Tính khoảng cách từ K đến đường thẳng LL'.", "4"),  # lateral edge ⊥ base: base distance K–L
])
def test_height_invariant_goal_is_served_with_a_verified_certificate(question, answer):
    rd = _route_d(question)
    assert rd.get("status") == "SERVED" and rd.get("answers") == {"q1": answer}
    sc = rd["scene_configuration"]
    assert sc["kind"] == "HEIGHT_INVARIANT_ILLUSTRATIVE" and sc["unique"] is False and sc["free_parameter"] == "height"
    cert = sc["invariance_certificate"]
    assert cert["schema_version"] == "height-invariance-certificate/2" and cert["domain"] == "(0, +inf)"
    assert all(po["verified"] for po in cert["proof_obligations"].values())
    assert verify_height_invariance_certificate(cert)["verified"] is True


@pytest.mark.parametrize("question", [
    "Tính thể tích khối lăng trụ KLM.K'L'M'.",
    "Tính khoảng cách từ K' đến (KLM).",
    "Tính góc giữa K'L và (KLM).",
])
def test_height_dependent_goal_is_refused_not_drawn_at_an_arbitrary_height(question):
    rd = _route_d(question)
    assert rd.get("status") == "REFUSED" and rd.get("answers") in (None, {})
    assert (rd.get("refusal") or {}).get("code") == "MISSING_DIMENSION"
