"""Run local-first-cutover-acceptance (Tier E browser): a line through a primed vertex has the machine id `ln_A_A'`; the
learner-name substitution used `\\b…\\b`, which cannot close after a prime, so construction step texts showed
"… hai đường chéo nhau ln_A_A' và BD" on screen. Every learner-visible text of attached plans must carry names only."""
from __future__ import annotations

import pytest

from app.ai.adaptive_input_router import route_text_input
from app.simulation.construction.graph import MACHINE_ID_RE

_LEARNER_FIELDS = ("role", "learner_text", "explanation", "label", "display_label", "notation")


def _learner_texts(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in _LEARNER_FIELDS and isinstance(v, str):
                yield f"{path}.{k}", v
            else:
                yield from _learner_texts(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _learner_texts(v, f"{path}[{i}]")


@pytest.mark.parametrize("text", [
    "Cho hình lập phương ABCD.A'B'C'D' cạnh 4. Tính khoảng cách giữa hai đường thẳng AA' và BD.",
    "Cho hình lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình chữ nhật, AB = 2, AD = 3, AA' = 6. Tính khoảng cách giữa hai đường thẳng AB và CC'.",
])
def test_attached_plans_show_no_machine_id_through_a_primed_vertex(monkeypatch, text):
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")
    resp = route_text_input(text, allow_live_ai=False).response
    assert resp["route_d"]["status"] == "SERVED"
    plans = resp["envelope"].get("alternative_plans") or []
    assert plans, "the skew-distance problem attaches verified plans"
    leaks = [(p, t) for p, t in _learner_texts(plans) if MACHINE_ID_RE.search(t)]
    assert not leaks, leaks[:3]
