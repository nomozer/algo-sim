# -*- coding: utf-8 -*-
"""Regression tests for Phase F3 bridged text evaluation harness (evaluate_phase_f_model2_adoption.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import scripts.evaluate_phase_f_model2_adoption as EFA  # noqa: E402


def _write_minimal_manifests(tmp_path: Path) -> tuple[Path, Path]:
    d144_path = tmp_path / "d144.json"
    lfa_path = tmp_path / "lfa.json"
    d144_path.write_text(
        json.dumps(
            {
                "cases": [
                    {
                        "case_id": "d_case_norm",
                        "expected_status": "SERVED",
                        "dynamic_construction_applicable": True,
                        "stratum": "test",
                        "problem_text": "raw prompt d144",
                        "oracle_exact_answer": "a",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    lfa_path.write_text(
        json.dumps(
            {
                "strata": {
                    "natural_gemini_fallback": [
                        {
                            "case_id": "lfa_case_slm",
                            "stratum": "natural_fallback",
                            "problem_text": "raw prompt lfa",
                            "gold_contract_verified_answer": "2a",
                        }
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    return d144_path, lfa_path


def test_load_bridged_text_items_uses_normalizer_provenance_and_slm_fallback(monkeypatch, tmp_path: Path) -> None:
    d144_path, lfa_path = _write_minimal_manifests(tmp_path)
    monkeypatch.setattr(EFA, "D144_PATH", d144_path)
    monkeypatch.setattr(EFA, "LFA_PATH", lfa_path)

    bridge_calls: list[dict[str, object]] = []
    slm_calls: list[dict[str, object]] = []

    def fake_route(prompt: str, **kwargs):
        if prompt == "raw prompt d144":
            return SimpleNamespace(
                response={"route_d": {"normalizer_provenance": {"canonical_text": "canonical d144"}}},
                local_parse_result=SimpleNamespace(payload={"problem_text": "canonical d144", "facts": [{"k": 1}]}),
            )
        return SimpleNamespace(
            response={"route_d": {}},
            local_parse_result=SimpleNamespace(payload=None),
        )

    def fake_local_parser(text: str):
        return SimpleNamespace(status="LOCAL_PARSE_REFUSED", payload=None)

    def fake_norm(text: str, **kwargs):
        if text == "raw prompt lfa":
            return SimpleNamespace(canonical_text="normalized lfa", typo_detected=False, changed=True)
        return SimpleNamespace(canonical_text=text, typo_detected=False, changed=False)

    def fake_slm(text: str, **kwargs):
        slm_calls.append({"text": text, **kwargs})
        return SimpleNamespace(
            ok=True,
            canonical_payload={"problem_text": "slm problem lfa", "facts": [{"k": 2}]},
        )

    def fake_bridge(*, case_id: str, problem_text: str, raw_facts_payload: dict):
        bridge_calls.append({"case_id": case_id, "problem_text": problem_text, "raw_facts_payload": raw_facts_payload})
        return SimpleNamespace(
            accepted=True,
            frame={"frame": case_id},
            goal_specs=[{"goal": case_id}],
            source_gate_code="PASS",
        )

    monkeypatch.setattr(EFA.AIR, "route_text_input_local_slm", fake_route)
    monkeypatch.setattr(EFA, "parse_geometry_problem_locally", fake_local_parser)
    monkeypatch.setattr(EFA, "normalize_for_slm_grounding", fake_norm)
    monkeypatch.setattr(EFA, "run_local_slm_extraction", fake_slm)
    monkeypatch.setattr(EFA, "bridge_verified_facts_to_construction_input", fake_bridge)
    monkeypatch.setattr(EFA.LSR, "shutdown_global_local_slm_runtimes", lambda: None)

    items, skipped = EFA._load_bridged_text_items()
    assert skipped == []
    assert [it["case_id"] for it in items] == ["d_case_norm", "lfa_case_slm"]
    assert bridge_calls[0]["problem_text"] == "canonical d144"
    assert len(slm_calls) == 1
    assert slm_calls[0]["text"] == "normalized lfa"
    assert slm_calls[0]["allow_download"] is False
    assert bridge_calls[1]["problem_text"] == "slm problem lfa"


def test_load_bridged_text_items_falls_back_to_facts_problem_text_when_provenance_omits_text(
    monkeypatch, tmp_path: Path
) -> None:
    d144_path, lfa_path = _write_minimal_manifests(tmp_path)
    monkeypatch.setattr(EFA, "D144_PATH", d144_path)
    monkeypatch.setattr(
        EFA,
        "LFA_PATH",
        tmp_path / "lfa_empty.json",
    )
    (tmp_path / "lfa_empty.json").write_text(json.dumps({"strata": {"natural_gemini_fallback": []}}), encoding="utf-8")
    monkeypatch.setattr(EFA, "D144_PATH", d144_path)

    bridge_calls: list[dict[str, object]] = []
    monkeypatch.setattr(
        EFA.AIR,
        "route_text_input_local_slm",
        lambda prompt, **kw: SimpleNamespace(
            response={"route_d": {"normalizer_provenance": {"changed": True, "steps": []}}},
            local_parse_result=SimpleNamespace(payload={"problem_text": "facts canonical problem", "facts": [{"k": 1}]}),
        ),
    )
    monkeypatch.setattr(
        EFA,
        "bridge_verified_facts_to_construction_input",
        lambda *, case_id, problem_text, raw_facts_payload: (
            bridge_calls.append({"case_id": case_id, "problem_text": problem_text})
            or SimpleNamespace(accepted=True, frame={"frame": case_id}, goal_specs=[{"g": 1}], source_gate_code="PASS")
        ),
    )
    monkeypatch.setattr(EFA.LSR, "shutdown_global_local_slm_runtimes", lambda: None)

    items, skipped = EFA._load_bridged_text_items()
    assert skipped == []
    assert len(items) == 1
    assert bridge_calls[0]["problem_text"] == "facts canonical problem"


def test_bridged_only_out_dir_does_not_mutate_historical_run(monkeypatch, tmp_path: Path) -> None:
    sample_item = {
        "suite_tag": "D144_DC",
        "case_id": "d_case_1",
        "category": "test",
        "is_positive": True,
        "frame": {"frame": "f1"},
        "goal_specs": [{"g": 1}],
        "oracle_answers": {"q1": "a"},
        "min_expected_plans": 1,
    }
    monkeypatch.setattr(EFA, "_load_bridged_text_items", lambda: ([sample_item], []))
    monkeypatch.setattr(EFA, "_set_arm_env", lambda arm: "trained_policy" if arm != "Arm_A_M0" else "off")
    monkeypatch.setattr(
        EFA,
        "_eval_case",
        lambda it, arm, adv_mode, collect_first_plan=False: {
            "case_id": it["case_id"],
            "arm": arm,
            "is_positive": True,
            "status": "GOAL_VERIFIED",
            "elapsed_ms": 1.0,
        },
    )
    monkeypatch.setattr(
        EFA,
        "_aggregate_suite",
        lambda name, arm_map: ({"suite": name, "arms": list(arm_map.keys())}, {"suite": name}),
    )

    out_dir = tmp_path / "scratch_rerun"
    assert EFA.main(["--out-dir", str(out_dir), "--bridged-only"]) == 0
    written = out_dir / "BRIDGED_D144_DC_AND_LFA12_RERUN.json"
    assert written.is_file()
    payload = json.loads(written.read_text(encoding="utf-8"))
    assert payload["bridged_count"] == 1
    assert payload["bridge_skipped"] == []
