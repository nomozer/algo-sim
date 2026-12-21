# -*- coding: utf-8 -*-
"""Tests for three-tier scoring (Mathematical / Semantic Goal / Strict Contract) & H-1 corpus sealing verifier."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import freeze_evaluation_candidate as FZ
from scripts import score_independent_holdout_equivalence as S

REPO = Path(__file__).resolve().parents[3]
H1_HISTORICAL_RECEIPT = (
    REPO / "docs" / "evaluation" / "geometry" / "runs" / "hybrid-independent-h1" / "H1_CORPUS_INTEGRITY.json"
)


def _init_synthetic_h1_repo(tmp_path: Path, name: str, *, align_to_live_runtime: bool = True) -> Path:
    """Create an isolated temporary Git repo for offline H-1 corpus-sealing unit tests.

    Never mutates the real repository's frozen EVALUATION_CANDIDATE.json.
    When `align_to_live_runtime=True`, binds ONLY the synthetic temp-repo candidate copy to the
    current runtime `measured_system_hash()` so corpus-sealing/contamination/stratification guards
    can be exercised without mocking away `LiveRefused` in the locked scorer.
    """
    fake_repo = tmp_path / name
    cand_dir = fake_repo / "docs" / "evaluation" / "semantic-benchmark"
    cand_dir.mkdir(parents=True)
    cand_src = REPO / "docs" / "evaluation" / "semantic-benchmark" / "EVALUATION_CANDIDATE.json"
    cand_dst = cand_dir / "EVALUATION_CANDIDATE.json"
    if align_to_live_runtime:
        cand_doc = json.loads(cand_src.read_text(encoding="utf-8"))
        live_hash, live_count = FZ.measured_system_hash()
        cand_doc["measured_system"]["tree_hash"] = live_hash
        cand_doc["measured_system"]["so_file"] = live_count
        cand_dst.write_text(json.dumps(cand_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        cand_dst.write_bytes(cand_src.read_bytes())
    subprocess.run(["git", "init"], cwd=fake_repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=fake_repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=fake_repo, check=True)
    (fake_repo / "README.md").write_text("clean repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=fake_repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=fake_repo, check=True, capture_output=True)
    return fake_repo


def _make_section_row(
    case_id: str,
    problem_text: str,
    *,
    observed_goals: list[str],
    expected_goals: list[str],
    answer: str = "3√2/2",
    expected_answer: str = "3√2/2",
    cert_ok: bool = True,
) -> dict:
    raw = {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": "1",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "hình chóp S.ABCD"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2"}, "quote": "hình vuông cạnh 2", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2"}, "quote": "SA = 2", "solid_id": "s1"},
        ],
        "described_points": [],
        "derived_sections": [
            {
                "section_id": "sec1",
                "plane_name": "P",
                "target_solid_id": "s1",
                "plane_kind": "constrained",
                "constraints": [
                    {"kind": "contains_points", "operands": ["A", "B"]},
                    {"kind": "perpendicular_to_plane", "operands": ["S", "C", "D"]},
                ],
                "quote": "Mặt phẳng (P) đi qua A, B và vuông góc với (SCD)",
            }
        ],
        "relations": [],
        "simulation_goals": [{"goal_id": "g1", "kind": "construct_object", "target_solid_id": "s1", "quote": "hình chóp S.ABCD"}],
        "math_goals": [{"goal_id": "m1", "kind": "measurement", "goal_type": "area", "solid_id": "s1", "target": {"section_id": "sec1"}, "quote": "diện tích thiết diện"}],
        "unresolved": [],
    }
    return {
        "type": "row",
        "case_id": case_id,
        "technical_failure": False,
        "raw_extraction": raw,
        "expected": {
            "outcome": "SERVED",
            "is_ambiguous": False,
            "expected_facts_signature": "sig1",
            "expected_goals": expected_goals,
            "expected_operands": ["2", "S.ABCD"],
            "expected_answers": {"area": [expected_answer]},
        },
        "observed": {
            "status": "SERVED",
            "facts_signature": "sig1",
            "extracted_goals": observed_goals,
            "operands": ["2", "S.ABCD"],
            "quotes_verbatim_in_raw": True,
            "answers": {"area": [answer]},
            "certificate_verified": cert_ok,
        },
    }


def test_offline_guard_and_empty_not_measured_invariants(monkeypatch):
    rep = S.score_three_tier_rows([])
    assert rep["measurement_status"] == "NOT_MEASURED"
    for v in rep["tiers"].values():
        assert v == {"numerator": "UNKNOWN", "denominator": 0, "rate": "NOT_MEASURED"}

    monkeypatch.setenv("ALLOW_LIVE_AI", "1")
    with pytest.raises(RuntimeError, match="strictly offline"):
        S.score_three_tier_rows([])
    with pytest.raises(RuntimeError, match="strictly offline"):
        S.build_h1_corpus_integrity_receipt()


def test_explicit_section_determination_clause_boundary():
    assert S.has_explicit_section_determination_request(
        "Xác định thiết diện của hình chóp S.ABCD cắt bởi (P) và tính diện tích thiết diện đó."
    )
    assert S.has_explicit_section_determination_request(
        "Tìm thiết diện tạo bởi mặt phẳng (α) với hình lăng trụ và tính diện tích của nó."
    )
    assert not S.has_explicit_section_determination_request(
        "Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (P)."
    )
    assert not S.has_explicit_section_determination_request(
        "Không xác định thiết diện, chỉ tính thể tích khối chóp S.ABCD."
    )


def test_three_tier_scorer_separates_compound_section_area_from_unasked_or_dropped_goals():
    g_obj = '["sim", {"kind": "construct_object", "target_solid_id": "solid:S.ABCD"}]'
    g_sec = '["sim", {"kind": "construct_plane_section", "target_section_id": "section:P"}]'
    g_sec_scoped = '["sim", {"kind": "construct_plane_section", "target_section_id": "section:P", "target_solid_id": "solid:S.ABCD"}]'
    g_area = '["math", {"goal_type": "area", "kind": "measurement", "solid_id": "solid:S.ABCD", "target": {"section_id": "section:P"}}]'
    g_extra_vol = '["math", {"goal_type": "volume", "kind": "measurement", "solid_id": "solid:S.ABCD", "target": {"solid_id": "solid:S.ABCD"}}]'
    g_extra_dist = '["math", {"goal_type": "distance", "kind": "measurement", "solid_id": "solid:S.ABCD", "target": {"plane": ["A", "B", "C", "D"], "point": "S"}}]'

    rows = [
        # 1. P1 Case A: Compound "Xác định thiết diện ... và tính diện tích": requires construct_plane_section + area
        _make_section_row(
            "H-CMP-1",
            "Cho hình chóp S.ABCD có đáy hình vuông cạnh 2, SA vuông góc với (ABCD), SA = 2. Mặt phẳng (P) đi qua A, B và vuông góc với (SCD). Xác định thiết diện của hình chóp cắt bởi (P) và tính diện tích thiết diện đó.",
            expected_goals=[g_area, g_obj],
            observed_goals=[g_area, g_obj, g_sec_scoped],
        ),
        # 1b. P1 Case A missing construct_plane_section: even if legacy expected_goals omitted g_sec, P1 requires BOTH!
        _make_section_row(
            "H-CMP-MISSING-SEC",
            "Cho hình chóp S.ABCD có đáy hình vuông cạnh 2, SA vuông góc với (ABCD), SA = 2. Mặt phẳng (P) đi qua A, B và vuông góc với (SCD). Xác định thiết diện của hình chóp cắt bởi (P) và tính diện tích thiết diện đó.",
            expected_goals=[g_area, g_obj],
            observed_goals=[g_area, g_obj],
        ),
        # 2. P1 Case B: Single-clause "Tính diện tích thiết diện..." -> area ONLY (construct_plane_section rejected)
        _make_section_row(
            "H-AREA-ONLY",
            "Cho hình chóp S.ABCD có đáy hình vuông cạnh 2, SA vuông góc với (ABCD), SA = 2. Mặt phẳng (P) đi qua A, B và vuông góc với (SCD). Tính diện tích thiết diện của hình chóp cắt bởi (P).",
            expected_goals=[g_area, g_obj],
            observed_goals=[g_area, g_obj, g_sec],
        ),
        # 3a. P1 Case C (volume): Unasked extra volume goal -> wrong goal
        _make_section_row(
            "H-EXTRA-MATH",
            "Xác định thiết diện của hình chóp S.ABCD cắt bởi (P) và tính diện tích thiết diện đó.",
            expected_goals=[g_area, g_obj],
            observed_goals=[g_area, g_obj, g_sec, g_extra_vol],
        ),
        # 3b. P1 Case C (distance): Area-only prompt where Gemini adds distance -> wrong goal
        _make_section_row(
            "H-EXTRA-DIST",
            "Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (P).",
            expected_goals=[g_area, g_obj],
            observed_goals=[g_area, g_obj, g_extra_dist],
        ),
        # 4. Dropped expected goal: semantic=False, strict=False
        _make_section_row(
            "H-DROPPED",
            "Xác định thiết diện của hình chóp S.ABCD cắt bởi (P) và tính diện tích thiết diện đó.",
            expected_goals=[g_area, g_obj, g_sec],
            observed_goals=[g_obj, g_sec],
        ),
        # 5. Wrong mathematical answer: math=False, semantic_wrong_served=True, strict_wrong_served=True
        _make_section_row(
            "H-WRONG-MATH",
            "Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (P).",
            expected_goals=[g_area, g_obj],
            observed_goals=[g_area, g_obj],
            answer="999",
            expected_answer="3√2/2",
        ),
    ]

    scored = S.score_three_tier_rows(rows)
    by_id = {c["case_id"]: c for c in scored["per_case"]}

    assert by_id["H-CMP-1"]["mathematical_served_correct"] is True
    assert by_id["H-CMP-1"]["semantic_goal_correct"] is True
    assert by_id["H-CMP-1"]["semantic_served_correct"] is True
    assert by_id["H-CMP-1"]["strict_goal_correct"] is False
    assert by_id["H-CMP-1"]["strict_served_correct"] is False
    assert scored["strict_vs_semantic_divergences"] == ["H-CMP-1", "H-CMP-MISSING-SEC"]

    for bad_goal_id in ("H-CMP-MISSING-SEC", "H-AREA-ONLY", "H-EXTRA-MATH", "H-EXTRA-DIST", "H-DROPPED"):
        assert by_id[bad_goal_id]["semantic_goal_correct"] is False
        assert by_id[bad_goal_id]["semantic_wrong_served"] is True

    assert by_id["H-WRONG-MATH"]["mathematical_served_correct"] is False
    assert by_id["H-WRONG-MATH"]["mathematical_wrong_served"] is True
    assert by_id["H-WRONG-MATH"]["semantic_wrong_served"] is True
    assert by_id["H-WRONG-MATH"]["strict_wrong_served"] is True


def test_c26_recorded_rows_verify_read_only_across_all_three_tiers():
    """Verify the 70 recorded C26 live rows without modifying any historical K-1/S-2/R-1 gold file."""
    c26_full = REPO / "backend" / "tests" / "fixtures" / "parsing" / "live-extraction-retest" / "full"
    rows = S._load_jsonl_rows([c26_full / "k1-live.jsonl", c26_full / "s2-live.jsonl", c26_full / "r1-live.jsonl"])
    assert len(rows) == 70
    scored = S.score_three_tier_rows(rows)
    tiers = scored["tiers"]
    # Mathematical: 37/41 expected-SERVE served with exact oracle & certificate; 0/70 wrong-served
    assert tiers["mathematical_served_correct"] == {"numerator": 37, "denominator": 41, "rate": 0.902439}
    assert tiers["mathematical_wrong_served"] == {"numerator": 0, "denominator": 70, "rate": 0.0}
    # Semantic: all 7 compound section+area SERVED rows resolve cleanly; 0/70 semantic wrong-served
    assert tiers["semantic_served_correct"] == {"numerator": 37, "denominator": 41, "rate": 0.902439}
    assert tiers["semantic_wrong_served"] == {"numerator": 0, "denominator": 70, "rate": 0.0}
    # Strict: preserves the unchanged C26 strict count (30/41 strict served-correct, 7/70 strict wrong-served)
    assert tiers["strict_served_correct"] == {"numerator": 30, "denominator": 41, "rate": 0.731707}
    assert tiers["strict_wrong_served"] == {"numerator": 7, "denominator": 70, "rate": 0.1}
    assert scored["strict_vs_semantic_divergences"] == [
        "K-A01", "K-A02", "K-A03", "K-A04", "K-B01", "K-B02", "R1-B01", "R1-B02", "R1-C02",
    ]


def test_h1_corpus_integrity_receipt_honest_pre_corpus_and_sealing_guards(tmp_path):
    # 0. Real repository: historical candidate integrity is preserved AND live H-1 sealing MUST refuse on drifted code
    hist = FZ.verify_historical_candidate()
    assert hist["verdict"] == "PASS", hist
    assert hist["provenance_matches_head"] is True

    historical_receipt = json.loads(H1_HISTORICAL_RECEIPT.read_text(encoding="utf-8"))
    assert historical_receipt["status"] == "AWAITING_INDEPENDENT_CORPUS"
    assert historical_receipt["h1_authoring_independence"] == "NOT_ESTABLISHED"
    assert historical_receipt["h1_measurement"] == "NOT_MEASURED"
    assert historical_receipt["corpus_present"] is False
    assert historical_receipt["candidate_identity"]["measured_system_tree_hash"] == (
        "276fc548196e13eaa0ca7635428248dcaee7be79b79dff58c24a0478cddd4c63"
    )

    live_hash, _ = FZ.measured_system_hash()
    if live_hash != hist["expected_tree_hash"]:
        # Live product evolved outside frozen snapshot -> locked scorer MUST refuse live H-1 sealing (no silent fallback)
        with pytest.raises(S.P.LiveRefused, match="measured_system tree_hash drifted from frozen EVALUATION_CANDIDATE.json"):
            S.build_h1_corpus_integrity_receipt(tmp_path / "missing-h1.json", repo_root=REPO)
    else:
        pre_real = S.build_h1_corpus_integrity_receipt(tmp_path / "missing-h1.json", repo_root=REPO)
        assert pre_real["status"] == "AWAITING_INDEPENDENT_CORPUS"
        assert pre_real["h1_authoring_independence"] == "NOT_ESTABLISHED"
        assert pre_real["h1_measurement"] == "NOT_MEASURED"

    # 1. Build an isolated synthetic repo aligned with current runtime to verify pre-corpus receipt & sealing guards
    fake_repo = _init_synthetic_h1_repo(tmp_path, "repo", align_to_live_runtime=True)

    pre = S.build_h1_corpus_integrity_receipt(tmp_path / "missing-h1.json", repo_root=fake_repo)
    assert pre["status"] == "AWAITING_INDEPENDENT_CORPUS"
    assert pre["h1_authoring_independence"] == "NOT_ESTABLISHED"
    assert pre["h1_measurement"] == "NOT_MEASURED"
    assert pre["corpus_present"] is False
    assert pre["corpus_sha256"] is None and pre["oracle_sha256"] is None
    expected_cand = json.loads(
        (fake_repo / "docs" / "evaluation" / "semantic-benchmark" / "EVALUATION_CANDIDATE.json").read_text(
            encoding="utf-8"
        )
    )
    expected_commit = str(
        expected_cand.get("formal_freeze_commit_sha")
        or expected_cand.get("commit_ngan")
        or expected_cand.get("commit")
        or expected_cand.get("product_commit_sha")
        or ""
    )
    assert pre["candidate_identity"]["frozen_candidate_commit"] == expected_commit
    assert pre["candidate_identity"]["frozen_candidate_commit"] != "180db769"

    cases = []
    families = ("pyramid", "prism", "cuboid", "cube", "sphere", "cylinder", "cone")
    questions = ("section_measure", "distance", "angle", "volume", "area")
    for i in range(45):
        cases.append({
            "id": f"H1-S{i + 1:02d}",
            "problem_text": f"Cho tứ diện vuông OABC có OA = {i + 3}, OB = {i + 4}, OC = {i + 5} và câu dẫn bối cảnh riêng biệt thứ {'một ' * ((i % 4) + 1)}số {i + 100}. Tính thể tích khối tứ diện OABC.",
            "expect": "SERVE",
            "stratum": {"family": families[i % len(families)], "question": questions[i % len(questions)]},
            "oracle": {"volume": [f"{(i + 3) * (i + 4) * (i + 5)}/6"]},
            "oracle_derivation": f"V = 1/6 * OA * OB * OC = 1/6 * {i + 3} * {i + 4} * {i + 5}.",
            "semantic_annotations": {"explicit_goals": ["volume"]},
            "provenance": "Biên soạn mới độc lập ngày 2026-11-03, giải tay độc lập.",
        })
    for idx, rclass in enumerate(("OUT_OF_DOMAIN",) * 5 + ("CONTRADICTORY_DATA",) * 5 + ("MISSING_DATA",) * 5):
        cases.append({
            "id": f"H1-R{idx + 1:02d}",
            "problem_text": f"Bài kiểm tra từ chối độc lập số {idx + 101} thuộc nhóm {rclass}.",
            "expect": "REFUSE",
            "refusal_class": rclass,
            "provenance": "Biên soạn mới độc lập ngày 2026-11-03.",
        })

    cpath = fake_repo / "h1-corpus.json"
    # 2a. Bare "authoring_independence": "ESTABLISHED" WITHOUT independence_evidence / written_before_any_system_run
    #     must NOT be blindly trusted (§V.2)!
    cpath.write_text(
        json.dumps(
            {
                "schema": "hybrid-master-paired-heldout/2",
                "author": "Independent Geometry Teacher A",
                "authoring_independence": "ESTABLISHED",
                "cases": cases,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    unverified = S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)
    assert unverified["h1_authoring_independence"] == "NOT_ESTABLISHED"
    assert unverified["status"] == "CORPUS_NEEDS_REVIEW"
    assert unverified["sealing_checklist"]["6_evaluation_manifest_sealed"] is False

    # 2b. Full independent provenance + derivations + semantic annotations -> seals cleanly
    full_corpus = {
        "schema": "hybrid-master-paired-heldout/2",
        "author": "Independent Geometry Teacher A",
        "author_affiliation": "THPT Chuyên Độc Lập",
        "authoring_independence": "ESTABLISHED",
        "written_before_any_system_run": True,
        "independence_evidence": "Tự biên soạn mới 100% ngày 2026-11-03, giải độc lập bằng tay + SymPy, chưa chạy trên AlgoSim.",
        "cases": cases,
    }
    cpath.write_text(json.dumps(full_corpus, ensure_ascii=False), encoding="utf-8")
    sealed = S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)
    assert sealed["status"] == "CORPUS_SEALED_AWAITING_BUDGET"
    assert sealed["h1_authoring_independence"] == "ESTABLISHED"
    assert sealed["h1_measurement"] == "NOT_MEASURED"
    assert len(sealed["corpus_sha256"]) == 64 and len(sealed["oracle_sha256"]) == 64
    assert sealed["blocking_conditions"] == ["PAIRED_LIVE_CAMPAIGN_BUDGET_NOT_APPROVED_BY_OWNER"]

    # 3. Copying H1_AUTHORING_HANDOFF.md's illustrative example verbatim is rejected fail-closed;
    #    merely renaming vertices & numbers ("S.ABCD" -> "P.MNPQ", 4 -> 6, 3 -> 5) is caught as a template clone!
    handoff_dst = fake_repo / "docs" / "evaluation" / "geometry" / "runs" / "hybrid-independent-h1"
    handoff_dst.mkdir(parents=True, exist_ok=True)
    handoff_src = REPO / "docs" / "evaluation" / "geometry" / "runs" / "hybrid-independent-h1" / "H1_AUTHORING_HANDOFF.md"
    if handoff_src.is_file():
        handoff_bytes = handoff_src.read_bytes()
    else:
        handoff_bytes = subprocess.check_output(
            ["git", "-C", str(REPO), "show", "2e47e7c2be7e93b49b469e55034ca7752e672c7a:docs/evaluation/geometry/runs/hybrid-independent-h1/H1_AUTHORING_HANDOFF.md"]
        )
    (handoff_dst / "H1_AUTHORING_HANDOFF.md").write_bytes(handoff_bytes)

    copied_cases = [dict(c) for c in cases]
    copied_cases[0] = {
        **copied_cases[0],
        "problem_text": (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, cạnh bên SA vuông góc với mặt phẳng đáy và SA = 3. "
            "Gọi M là trung điểm của cạnh SB. Mặt phẳng (P) đi qua M và song song với mặt phẳng (ABCD). "
            "Xác định thiết diện của hình chóp S.ABCD cắt bởi (P) và tính diện tích thiết diện đó."
        ),
        "oracle": {"area": ["4"]},
        "semantic_annotations": {"explicit_goals": ["construct_plane_section", "area"]},
    }
    cpath.write_text(json.dumps({**full_corpus, "cases": copied_cases}, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(S.P.LiveRefused, match="exact overlap"):
        S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)

    renamed_cases = [dict(c) for c in cases]
    renamed_cases[0] = {
        **renamed_cases[0],
        "problem_text": (
            "Cho hình chóp P.MNPQ có đáy MNPQ là hình vuông cạnh 6, cạnh bên PM vuông góc với mặt phẳng đáy và PM = 5. "
            "Gọi N là trung điểm của cạnh PN. Mặt phẳng (Q) đi qua N và song song với mặt phẳng (MNPQ). "
            "Xác định thiết diện của hình chóp P.MNPQ cắt bởi (Q) và tính diện tích thiết diện đó."
        ),
        "oracle": {"area": ["9"]},
        "semantic_annotations": {"explicit_goals": ["construct_plane_section", "area"]},
    }
    cpath.write_text(json.dumps({**full_corpus, "cases": renamed_cases}, ensure_ascii=False), encoding="utf-8")
    cloned = S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)
    assert cloned["status"] == "CORPUS_NEEDS_REVIEW"
    assert cloned["sealing_checklist"]["6_evaluation_manifest_sealed"] is False
    assert "H1-S01" in cloned["contamination_scan"]["structural_template_clones"]


def test_c28_stratum_semantic_annotations_oracle_review_and_template_completeness(tmp_path):
    # 1. Self-contained handoff template inside hybrid-independent-h1/ must exist and declare all required C28 fields
    tpl_path = REPO / "docs" / "evaluation" / "geometry" / "runs" / "hybrid-independent-h1" / "h1-corpus-template.json"
    assert tpl_path.is_file(), "h1-corpus-template.json must exist in hybrid-independent-h1/"
    tpl = json.loads(tpl_path.read_text(encoding="utf-8"))
    assert tpl["schema"] == "hybrid-master-paired-heldout/2"
    for top_key in ("author", "author_affiliation", "authoring_independence", "written_before_any_system_run", "independence_evidence"):
        assert top_key in tpl
    serve_tpl, refuse_tpl = tpl["cases"][0], tpl["cases"][1]
    for k in ("id", "problem_text", "expect", "oracle", "oracle_derivation", "stratum", "semantic_annotations", "provenance"):
        assert k in serve_tpl
    for k in ("id", "problem_text", "expect", "refusal_class", "provenance"):
        assert k in refuse_tpl

    # 2. Verify C28 §IV checks 4 (7 families >=3 & 5 questions >=3), 6 (oracle review status), and 7 (P1 semantic annotations)
    fake_repo = _init_synthetic_h1_repo(tmp_path, "repo2", align_to_live_runtime=True)

    families = ("pyramid", "prism", "cuboid", "cube", "sphere", "cylinder", "cone")
    questions = ("section_measure", "distance", "angle", "volume", "area")
    valid_cases = []
    for i in range(45):
        valid_cases.append({
            "id": f"H1-S{i + 1:02d}",
            "problem_text": f"Cho khối đa diện thử nghiệm riêng biệt số {i + 200} với nhánh từ ngữ {'bổ trợ ' * ((i % 4) + 1)}và cạnh gốc {i + 5}. Tính thể tích khối đó.",
            "expect": "SERVE",
            "stratum": {"family": families[i % len(families)], "question": questions[i % len(questions)]},
            "oracle": {"volume": [f"{i + 5}"]},
            "oracle_derivation": f"Theo công thức thể tích chuẩn: V = {i + 5}.",
            "semantic_annotations": {"explicit_goals": ["volume"]},
            "provenance": "Biên soạn độc lập ngày 2026-11-03.",
        })
    for idx, rclass in enumerate(("OUT_OF_DOMAIN",) * 5 + ("CONTRADICTORY_DATA",) * 5 + ("MISSING_DATA",) * 5):
        valid_cases.append({
            "id": f"H1-R{idx + 1:02d}",
            "problem_text": f"Đề kiểm tra từ chối an toàn độc lập số {idx + 300} lớp {rclass}.",
            "expect": "REFUSE",
            "refusal_class": rclass,
            "provenance": "Biên soạn độc lập ngày 2026-11-03.",
        })

    base_doc = {
        "schema": "hybrid-master-paired-heldout/2",
        "author": "Giáo viên Toán Độc Lập B",
        "author_affiliation": "THPT Độc Lập",
        "authoring_independence": "ESTABLISHED",
        "written_before_any_system_run": True,
        "independence_evidence": "Biên soạn mới hoàn toàn ngày 2026-11-03, giải độc lập bằng tay và SymPy.",
    }
    cpath = fake_repo / "h1.json"

    # 2a. Missing `cone` family (< 3 cases) blocks stratification sealing
    skewed_cases = [dict(c, stratum={"family": "pyramid", "question": "volume"}) if c["expect"] == "SERVE" else dict(c)
                    for c in valid_cases]
    cpath.write_text(json.dumps({**base_doc, "cases": skewed_cases}, ensure_ascii=False), encoding="utf-8")
    skewed_res = S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)
    assert skewed_res["sealing_checklist"]["3_count_and_stratification_45_5_5_5_verified"] is False
    assert skewed_res["status"] == "CORPUS_NEEDS_REVIEW"
    assert "INSUFFICIENT_STRATUM_COVERAGE" in skewed_res["blocking_conditions"]

    # 2b. P1 semantic_annotations mismatch (area-only text claiming construct_plane_section) blocks sealing
    bad_sem_cases = [dict(c) for c in valid_cases]
    bad_sem_cases[0] = {
        **bad_sem_cases[0],
        "problem_text": "Cho khối chóp riêng biệt số 991 có cạnh đáy 4 và chiều cao 6. Tính diện tích thiết diện của khối chóp cắt bởi mặt phẳng (P).",
        "oracle": {"area": ["8"]},
        "semantic_annotations": {"explicit_goals": ["construct_plane_section", "area"]},
    }
    cpath.write_text(json.dumps({**base_doc, "cases": bad_sem_cases}, ensure_ascii=False), encoding="utf-8")
    bad_sem_res = S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)
    assert bad_sem_res["status"] == "CORPUS_NEEDS_REVIEW"
    assert "INVALID_SEMANTIC_ANNOTATIONS" in bad_sem_res["blocking_conditions"]

    # 2c. Valid corpus records oracle_verification with honest expert review status
    cpath.write_text(json.dumps({**base_doc, "cases": valid_cases}, ensure_ascii=False), encoding="utf-8")
    ok_res = S.build_h1_corpus_integrity_receipt(cpath, repo_root=fake_repo)
    assert ok_res["status"] == "CORPUS_SEALED_AWAITING_BUDGET"
    assert ok_res["stratum_coverage"]["valid"] is True
    assert ok_res["oracle_verification"]["exact_syntax_verified"] is True
    assert ok_res["oracle_verification"]["expert_mathematical_review_status"] == "PENDING_HUMAN_EXPERT_VERIFICATION"


def test_c28_paired_comparison_markdown_table():
    corpus = {
        "cases": [
            {"id": "H1-S01", "expect": "SERVE", "oracle": {"volume": ["12"]}},
            {"id": "H1-R01", "expect": "REFUSE", "refusal_class": "CONTRADICTORY_DATA"},
        ]
    }
    rows = [
        {"type": "row", "case_id": "H1-S01", "arm": "LLM_ONLY", "expect": "SERVE", "served": False,
         "served_correct": False, "wrong_served": False, "false_refusal": True, "refusal_class": "UNSPECIFIC",
         "served_quantities": {}, "technical_failure": False},
        {"type": "row", "case_id": "H1-S01", "arm": "HYBRID", "expect": "SERVE", "served": True,
         "served_correct": True, "wrong_served": False, "false_refusal": False, "refusal_class": None,
         "served_quantities": {"volume": ["12"]}, "technical_failure": False},
        {"type": "row", "case_id": "H1-R01", "arm": "LLM_ONLY", "expect": "REFUSE", "served": False,
         "served_correct": False, "wrong_served": False, "false_refusal": False, "refusal_reason_correct": False,
         "refusal_class": "UNSPECIFIC", "served_quantities": {}, "technical_failure": False},
        {"type": "row", "case_id": "H1-R01", "arm": "HYBRID", "expect": "REFUSE", "served": False,
         "served_correct": False, "wrong_served": False, "false_refusal": False, "refusal_reason_correct": True,
         "refusal_class": "CONTRADICTORY_DATA", "served_quantities": {}, "technical_failure": False},
    ]
    md = S.render_paired_comparison_table(corpus, rows)
    assert "| Case | H-1 Oracle | LLM_ONLY | HYBRID | Comparison |" in md
    assert "| `H1-S01` |" in md and "HYBRID_ONLY_CORRECT" in md
    assert "| `H1-R01` |" in md and "BOTH_REFUSED" in md


def test_h1_benchmark_closure_negative_and_historical_contract_guards(tmp_path):
    """Phase 2.5 negative tests: prove historical tamper, live drift refusal, and no silent fallback."""
    frozen_path = REPO / "docs" / "evaluation" / "semantic-benchmark" / "EVALUATION_CANDIDATE.json"
    frozen_doc = json.loads(frozen_path.read_text(encoding="utf-8"))

    # 1. Valid real historical receipt/candidate passes --verify-historical
    hist = FZ.verify_historical_candidate()
    assert hist["verdict"] == "PASS", hist
    assert hist["provenance_matches_head"] is True
    assert hist["actual_historical_tree_hash"] == frozen_doc["measured_system"]["tree_hash"]

    # 2. Tampered historical tree_hash MUST fail historical verification
    bad_hash_doc = json.loads(json.dumps(frozen_doc))
    bad_hash_doc["measured_system"]["tree_hash"] = "f" * 64
    bad_hash_path = tmp_path / "bad-hash.json"
    bad_hash_path.write_text(json.dumps(bad_hash_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    res_bad_hash = FZ.verify_historical_candidate(manifest_path=bad_hash_path, check_git_provenance=False)
    assert res_bad_hash["verdict"] == "FAIL"
    assert res_bad_hash["checks"]["measured_tree_hash"] is False

    # 3. Invalid/nonexistent historical commit MUST fail historical verification
    bad_commit_doc = json.loads(json.dumps(frozen_doc))
    bad_commit_doc["commit"] = "01234567" * 5
    bad_commit_doc["commit_ngan"] = "01234567"
    bad_commit_path = tmp_path / "bad-commit.json"
    bad_commit_path.write_text(json.dumps(bad_commit_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    res_bad_commit = FZ.verify_historical_candidate(manifest_path=bad_commit_path, check_git_provenance=False)
    assert res_bad_commit["verdict"] == "FAIL"
    assert res_bad_commit["checks"]["commit_exists"] is False

    # 4. Unconditional drifted-repo live H-1 sealing refusal (even on a tampered synthetic repo -> LiveRefused)
    drifted_repo = _init_synthetic_h1_repo(tmp_path, "drifted-repo", align_to_live_runtime=False)
    drifted_cand = drifted_repo / "docs" / "evaluation" / "semantic-benchmark" / "EVALUATION_CANDIDATE.json"
    drifted_doc = json.loads(drifted_cand.read_text(encoding="utf-8"))
    drifted_doc["measured_system"]["tree_hash"] = "a" * 64
    drifted_cand.write_text(json.dumps(drifted_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    with pytest.raises(S.P.LiveRefused, match="measured_system tree_hash drifted from frozen EVALUATION_CANDIDATE.json"):
        S.build_h1_corpus_integrity_receipt(tmp_path / "missing-h1.json", repo_root=drifted_repo)

    # 5. When live REPO differs from frozen candidate, BOTH strict --verify AND live H-1 sealing refuse (zero fallback)
    diff_vs_frozen = FZ.diff_measured_system_vs_commit(frozen_doc["commit"])
    if diff_vs_frozen["all_diff"]:
        strict_proc = subprocess.run(
            [sys.executable, str(REPO / "backend" / "scripts" / "freeze_evaluation_candidate.py"), "--verify"],
            cwd=REPO,
            capture_output=True,
            text=True,
        )
        assert strict_proc.returncode != 0
        with pytest.raises(S.P.LiveRefused, match="measured_system tree_hash drifted from frozen EVALUATION_CANDIDATE.json"):
            S.build_h1_corpus_integrity_receipt(tmp_path / "missing-h1.json", repo_root=REPO)


@pytest.mark.candidate_freeze
def test_live_core_evaluation_unchanged_from_frozen_h1_candidate():
    """Candidate-freeze equality check: live core Geometry/AI matches frozen H-1 candidate snapshot."""
    frozen_path = REPO / "docs" / "evaluation" / "semantic-benchmark" / "EVALUATION_CANDIDATE.json"
    frozen_doc = json.loads(frozen_path.read_text(encoding="utf-8"))
    diff_vs_frozen = FZ.diff_measured_system_vs_commit(frozen_doc["commit"])
    assert diff_vs_frozen["core_evaluation_changed"] == []


def test_six_layer_anti_contamination_catches_all_six_probe_types(tmp_path):
    """Verify all 6 anti-contamination layers (verbatim, normalized, number-stripped,
    isomorphic vertex renaming, scale-factor transform, and construction-relation graph)
    against synthetic probes derived from a repository problem."""
    fake_repo = tmp_path / "repo6"
    fake_repo.mkdir(parents=True)
    ref_problem = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD), SA = 3. "
        "Gọi M là trung điểm SB. Tính thể tích khối chóp S.ABCD."
    )
    (fake_repo / "corpus.json").write_text(
        json.dumps({"cases": [{"id": "DEV-01", "problem_text": ref_problem}]}, ensure_ascii=False),
        encoding="utf-8",
    )

    probes = [
        # 1. Exact verbatim match
        {"id": "P-L1", "problem_text": ref_problem},
        # 2. Normalized text match (different punctuation/spacing/casing)
        {
            "id": "P-L2",
            "problem_text": (
                "cho hình chóp S.ABCD  có đáy ABCD là hình vuông cạnh 4 ; SA vuông góc với [ABCD] , SA = 3 ! "
                "gọi M là trung điểm SB . tính thể tích khối chóp S.ABCD ."
            ),
        },
        # 3. Number-stripped template match (same vertices, non-proportional numbers 4,3 -> 7,5)
        {
            "id": "P-L3",
            "problem_text": (
                "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 7, SA vuông góc với (ABCD), SA = 5. "
                "Gọi M là trung điểm SB. Tính thể tích khối chóp S.ABCD."
            ),
        },
        # 4. Isomorphic vertex renaming (S.ABCD -> K.MNPQ, M -> H, same numbers 4, 3)
        {
            "id": "P-L4",
            "problem_text": (
                "Cho hình chóp K.MNPQ có đáy MNPQ là hình vuông cạnh 4, KM vuông góc với (MNPQ), KM = 3. "
                "Gọi H là trung điểm KN. Tính thể tích khối chóp K.MNPQ."
            ),
        },
        # 5. Scale factor transform (vertices renamed AND numbers scaled x3: 4,3 -> 12,9)
        {
            "id": "P-L5",
            "problem_text": (
                "Cho hình chóp K.MNPQ có đáy MNPQ là hình vuông cạnh 12, KM vuông góc với (MNPQ), KM = 9. "
                "Gọi H là trung điểm KN. Tính thể tích khối chóp K.MNPQ."
            ),
        },
        # 6. Construction-relation graph isomorphism (clause order permuted + vertices renamed + numbers changed)
        {
            "id": "P-L6",
            "problem_text": (
                "Cho hình chóp K.MNPQ có KM = 11, KM vuông góc với (MNPQ), đáy MNPQ là hình vuông cạnh 7. "
                "Gọi H là trung điểm KN. Tính thể tích khối chóp K.MNPQ."
            ),
        },
        # Clean genuinely distinct problem
        {
            "id": "P-CLEAN",
            "problem_text": (
                "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác cân tại A, AB = 5, BC = 6, "
                "cạnh bên AA' = 8. Tính khoảng cách từ trọng tâm G của tam giác ABC đến mặt phẳng (A'BC)."
            ),
        },
    ]

    hits = S.scan_six_layer_contamination(probes, fake_repo)
    assert "P-L1" in hits["exact_verbatim"]
    assert "P-L2" in hits["normalized_text"] and "P-L2" not in hits["exact_verbatim"]
    assert "P-L3" in hits["number_stripped_template"] and "P-L3" not in hits["normalized_text"]
    assert "P-L4" in hits["isomorphic_vertex_renaming"] and "P-L4" not in hits["number_stripped_template"]
    assert "P-L5" in hits["scale_factor_transform"] and "P-L5" not in hits["isomorphic_vertex_renaming"]
    assert "P-L6" in hits["construction_relation_graph"] and "P-L6" not in hits["scale_factor_transform"]
    for layer_hits in hits.values():
        assert "P-CLEAN" not in layer_hits
