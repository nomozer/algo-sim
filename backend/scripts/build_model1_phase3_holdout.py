# -*- coding: utf-8 -*-
"""Build, oracle-verify, leakage-audit, and SHA-256 lock the Model 1 Phase 3 Capability Holdout (N=88).

Protocol:
- Uses ONLY TypedFactNext /2 oracle verification (`adapter4_route.run_typed_fact_next_v2_route`)
  with `AXO_DYNAMIC_CONSTRUCTION_MODE=off` to validate authored `gold_typed_facts` and
  verify refusal boundaries. NEVER calls Model 1 (`route_text_input` / `run_local_slm_extraction`).
- Checks 0-leakage against ALL prior benchmarks & training sets (exact normalized + skeleton 2-gram Jaccard >= 0.85).
- Writes `inputs/model1_phase3_capability_holdout.json` and `inputs/model1_phase3_capability_holdout.lock.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import adapter4_route as A4  # noqa: E402


RUN_DIR = resolve_script_out_dir(f"model1-geometry-knowledge-expansion-adaptive-learning-optimization", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
INPUTS_DIR = RUN_DIR / "inputs"
HOLDOUT_PATH = INPUTS_DIR / "model1_phase3_capability_holdout.json"
LOCK_PATH = INPUTS_DIR / "model1_phase3_capability_holdout.lock.json"


def _solid(
    sid: str,
    stype: str,
    notation: str,
    quote: str,
    *,
    center: str | None = None,
    apex_or_top: str | None = None,
    radius: str | None = None,
    height: str | None = None,
    circumscribes: str | None = None,
    inscribed_in: str | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "solid_id": sid,
        "solid_type": stype,
        "notation": notation,
        "quote": quote,
    }
    if center is not None:
        out["center"] = center
    if apex_or_top is not None:
        out["apex_or_top"] = apex_or_top
    if radius is not None:
        out["radius"] = radius
    if height is not None:
        out["height"] = height
    if circumscribes is not None:
        out["circumscribes"] = circumscribes
    if inscribed_in is not None:
        out["inscribed_in"] = inscribed_in
    return out


def _v2(
    *,
    problem_text: str,
    solids: list[dict[str, Any]],
    premises: list[dict[str, Any]] | None = None,
    described_points: list[dict[str, Any]] | None = None,
    relations: list[dict[str, Any]] | None = None,
    derived_sections: list[dict[str, Any]] | None = None,
    simulation_goals: list[dict[str, Any]] | None = None,
    math_goals: list[dict[str, Any]] | None = None,
    length_unit: str = "a",
) -> dict[str, Any]:
    if simulation_goals is None and solids:
        simulation_goals = [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": solids[0]["solid_id"], "quote": solids[0]["quote"]}]
    return {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": solids,
        "premises": list(premises or []),
        "described_points": list(described_points or []),
        "relations": list(relations or []),
        "derived_sections": list(derived_sections or []),
        "simulation_goals": list(simulation_goals or []),
        "math_goals": list(math_goals or []),
    }


def _norm_text(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "").lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def _skeleton_tokens(s: str) -> set[str]:
    s = unicodedata.normalize("NFC", s or "").strip()
    s = re.sub(r"\b[A-Z][0-9]*'?(?:\.[A-Z][0-9]*'?|[A-Z0-9']+)\b", "<ENT>", s)
    s = re.sub(r"\([A-Zαβγ0-9']+\)", "(<ENT>)", s)
    s = re.sub(r"\b\d+(?:[.,/]\d+)?(?:a[²³]?|√\d+)*\b", "<NUM>", s, flags=re.IGNORECASE)
    s = re.sub(r"[^\w<>]+", " ", s.lower())
    toks = [t for t in s.split() if t]
    return {f"{a}_{b}" for a, b in zip(toks, toks[1:])} if len(toks) >= 2 else set(toks)


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def _collect_prior_texts() -> dict[str, list[str]]:
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    sources: dict[str, list[str]] = {}

    def _add_json_texts(name: str, path: Path, extractor) -> None:
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            texts = [t for t in extractor(data) if isinstance(t, str) and t.strip()]
            sources[name] = texts
        except Exception:
            pass

    _add_json_texts("D-144", REPO_ROOT / "tests/fixtures/geometry/integration/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json",
                    lambda d: [c.get("problem_text", "") for c in d.get("cases", [])])
    _add_json_texts("LFA", REPO_ROOT / "tests/fixtures/geometry/integration/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json",
                    lambda d: [c.get("problem_text") or c.get("prompt", "") for st in (d.get("strata") or {}).values() if isinstance(st, list) for c in st if isinstance(c, dict)])
    _add_json_texts("Prospective-28", REPO_ROOT / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_24_MODEL1_CASES.json",
                    lambda d: [c.get("problem_text", "") for c in d.get("cases", [])])
    _add_json_texts("Prospective-75", REPO_ROOT / "tests/fixtures/geometry/integration/local-native-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json",
                    lambda d: [c.get("full_problem_text", "") for c in d.get("cases", [])])
    _add_json_texts("UNSEEN-150", REPO_ROOT / "docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/SLM_V9_UNSEEN_MANIFEST.json",
                    lambda d: [c.get("source_text", "") for c in d.get("cases", [])])
    for name, rel in [
        ("LFCA-120", "docs/evaluation/geometry/runs/local-first-cutover-acceptance/inputs/prospective_manifest.json"),
        ("LFCA-80", "docs/evaluation/geometry/runs/local-first-cutover-acceptance/inputs/postfix_confirmation_manifest.json"),
        ("IP3-188", "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/inputs/ip3_manifest.json"),
    ]:
        _add_json_texts(name, REPO_ROOT / rel,
                        lambda d: [c.get("original_input", "") for k in ("valid_cases", "negative_cases", "out_of_scope_cases") for c in (d.get(k) or [])])
    _add_json_texts("M1GI-64", REPO_ROOT / "docs/evaluation/geometry/runs/model1-intelligence-learning-runtime-optimization/inputs/model1_gen_invariance_holdout.json",
                    lambda d: [c.get("problem_text", "") for c in d.get("cases", [])])
    _add_json_texts("Fresh-72", REPO_ROOT / "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json",
                    lambda d: [c.get("problem_text", "") for c in d.get("cases", [])])
    _add_json_texts("CapMatrix-51", RUN_DIR / "GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json",
                    lambda d: [c.get("problem_text", "") for c in d.get("capabilities", [])])

    train_root = local_app / "axo-slm/training"
    for ds_name in ("datasets", "datasets_v9", "datasets_v10"):
        ds_dir = train_root / ds_name
        if not ds_dir.exists():
            continue
        texts: list[str] = []
        for jl in sorted(ds_dir.rglob("*.jsonl")):
            for line in jl.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                for k in ("problem_text", "input", "raw_text", "prompt", "source_text"):
                    val = row.get(k)
                    if isinstance(val, str) and val.strip():
                        texts.append(val)
                msgs = row.get("messages")
                if isinstance(msgs, list):
                    for m in msgs:
                        if isinstance(m, dict) and m.get("role") == "user":
                            c = m.get("content")
                            if isinstance(c, str) and c.strip():
                                texts.append(c)
        if texts:
            sources[f"train:{ds_name}"] = texts
    return sources


def _build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def add_pos(
        cid: str,
        axis: str,
        cap: str,
        text: str,
        gold: dict[str, Any],
        *,
        variant: str = "standard",
        pair_id: str | None = None,
    ) -> None:
        cases.append({
            "case_id": cid,
            "axis": axis,
            "capability_family": cap,
            "pair_id": pair_id,
            "variant": variant,
            "expected_outcome": "SERVED",
            "problem_text": text,
            "gold_typed_facts": gold,
        })

    def add_neg(
        cid: str,
        axis: str,
        cap: str,
        text: str,
        expected_reason: str,
        *,
        gold: dict[str, Any] | None = None,
        variant: str = "negative",
    ) -> None:
        cases.append({
            "case_id": cid,
            "axis": axis,
            "capability_family": cap,
            "pair_id": None,
            "variant": variant,
            "expected_outcome": "REFUSED",
            "expected_refusal_category": expected_reason,
            "problem_text": text,
            "gold_typed_facts": gold,
        })

    # =========================================================================
    # Stratum 1: Curved Solids & Curved Sections (14 positives)
    # =========================================================================
    t1 = "Cho hình trụ (H) có tâm của hai đáy là M và N, bán kính đáy bằng 4a và chiều cao bằng 5a. Tính thể tích khối trụ (H) và diện tích xung quanh hình trụ (H)."
    add_pos("PH3_01", "curved_solids_and_sections", "cylinder_named_vol_lat", t1, _v2(
        problem_text=t1,
        solids=[_solid("H", "cylinder", "(H)", "Cho hình trụ (H) có tâm của hai đáy là M và N, bán kính đáy bằng 4a và chiều cao bằng 5a.", center="M", apex_or_top="N", radius="4a", height="5a")],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "H"}, "solid_id": "H", "quote": "Tính thể tích khối trụ (H)"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "(H)"}, "solid_id": "H", "quote": "diện tích xung quanh hình trụ (H)."},
        ],
    ))

    t2 = "Cho hình trụ (C) có tâm của hai đáy là I và J, bán kính đáy bằng 2 và chiều cao bằng 7. Hãy tính diện tích xung quanh hình trụ (C)."
    add_pos("PH3_02", "curved_solids_and_sections", "cylinder_named_lateral_area", t2, _v2(
        problem_text=t2, length_unit="1",
        solids=[_solid("C", "cylinder", "(C)", "Cho hình trụ (C) có tâm của hai đáy là I và J, bán kính đáy bằng 2 và chiều cao bằng 7.", center="I", apex_or_top="J", radius="2", height="7")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "(C)"}, "solid_id": "C", "quote": "Hãy tính diện tích xung quanh hình trụ (C)."}],
    ))

    t3 = "Cho hình trụ (T) có tâm của hai đáy là P và Q, bán kính đáy bằng 5 và chiều cao bằng 8. Mặt phẳng (α) qua trục cắt hình trụ theo một hình chữ nhật. Tính diện tích thiết diện đó."
    add_pos("PH3_03", "curved_solids_and_sections", "cylinder_axial_section", t3, _v2(
        problem_text=t3, length_unit="1",
        solids=[_solid("T", "cylinder", "(T)", "Cho hình trụ (T) có tâm của hai đáy là P và Q, bán kính đáy bằng 5 và chiều cao bằng 8.", center="P", apex_or_top="Q", radius="5", height="8")],
        derived_sections=[{"section_id": "sec1", "plane_name": "α", "target_solid_id": "T", "plane_kind": "axial_section", "section_shape": "polygon", "quote": "Mặt phẳng (α) qua trục cắt hình trụ theo một hình chữ nhật."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "T", "quote": "Cho hình trụ (T) có tâm của hai đáy là P và Q, bán kính đáy bằng 5 và chiều cao bằng 8."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (α) qua trục cắt hình trụ theo một hình chữ nhật."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "T", "quote": "Tính diện tích thiết diện đó."}],
    ))

    t4 = "Cho hình trụ (T) có tâm của hai đáy là U và V, bán kính đáy bằng 4 và chiều cao bằng 6. Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 2 cắt hình trụ theo một đường tròn. Tính diện tích thiết diện đó."
    add_pos("PH3_04", "curved_solids_and_sections", "cylinder_parallel_dist_section", t4, _v2(
        problem_text=t4, length_unit="1",
        solids=[_solid("T", "cylinder", "(T)", "Cho hình trụ (T) có tâm của hai đáy là U và V, bán kính đáy bằng 4 và chiều cao bằng 6.", center="U", apex_or_top="V", radius="4", height="6")],
        derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "T", "plane_kind": "parallel_to_base_at_distance", "distance_from_base": "2", "section_shape": "circle", "quote": "Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 2 cắt hình trụ theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "T", "quote": "Cho hình trụ (T) có tâm của hai đáy là U và V, bán kính đáy bằng 4 và chiều cao bằng 6."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 2 cắt hình trụ theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "T", "quote": "Tính diện tích thiết diện đó."}],
    ))

    t5 = "Cho hình nón (K) đỉnh E tâm đáy F, bán kính đáy bằng 6 và chiều cao EF = 8. Tính diện tích xung quanh hình nón (K) và thể tích khối nón (K)."
    add_pos("PH3_05", "curved_solids_and_sections", "cone_named_lat_vol", t5, _v2(
        problem_text=t5, length_unit="1",
        solids=[_solid("K", "cone", "(K)", "Cho hình nón (K) đỉnh E tâm đáy F, bán kính đáy bằng 6 và chiều cao EF = 8.", center="F", apex_or_top="E", radius="6", height="8")],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "(K)"}, "solid_id": "K", "quote": "Tính diện tích xung quanh hình nón (K)"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "K"}, "solid_id": "K", "quote": "thể tích khối nón (K)."},
        ],
    ))

    t6 = "Cho hình nón (N) đỉnh M tâm đáy I, bán kính đáy bằng 3a và chiều cao MI = 4a. Mặt phẳng (Q) qua trục cắt hình nón theo một tam giác cân. Tính diện tích thiết diện đó."
    add_pos("PH3_06", "curved_solids_and_sections", "cone_axial_section", t6, _v2(
        problem_text=t6,
        solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh M tâm đáy I, bán kính đáy bằng 3a và chiều cao MI = 4a.", center="I", apex_or_top="M", radius="3a", height="4a")],
        derived_sections=[{"section_id": "sec1", "plane_name": "Q", "target_solid_id": "N", "plane_kind": "axial_section", "section_shape": "polygon", "quote": "Mặt phẳng (Q) qua trục cắt hình nón theo một tam giác cân."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh M tâm đáy I, bán kính đáy bằng 3a và chiều cao MI = 4a."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (Q) qua trục cắt hình nón theo một tam giác cân."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "N", "quote": "Tính diện tích thiết diện đó."}],
    ))

    t7 = "Cho hình nón (N) đỉnh G, tâm đáy H, bán kính đáy bằng 9 và chiều cao GH = 6. Mặt phẳng (R) đi qua trung điểm của đường cao GH và song song với đáy cắt hình nón theo một đường tròn. Tính diện tích thiết diện đó."
    add_pos("PH3_07", "curved_solids_and_sections", "cone_parallel_ratio_section", t7, _v2(
        problem_text=t7, length_unit="1",
        solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh G, tâm đáy H, bán kính đáy bằng 9 và chiều cao GH = 6.", center="H", apex_or_top="G", radius="9", height="6")],
        derived_sections=[{"section_id": "sec1", "plane_name": "R", "target_solid_id": "N", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "1/2", "section_shape": "circle", "quote": "Mặt phẳng (R) đi qua trung điểm của đường cao GH và song song với đáy cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh G, tâm đáy H, bán kính đáy bằng 9 và chiều cao GH = 6."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (R) đi qua trung điểm của đường cao GH và song song với đáy cắt hình nón theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "N", "quote": "Tính diện tích thiết diện đó."}],
    ))

    t8 = "Cho hình nón (N) đỉnh P, tâm đáy Q, bán kính đáy bằng 6 và chiều cao PQ = 8. Mặt phẳng (α) đi qua trung điểm của đường cao PQ và song song với đáy cắt hình nón theo một đường tròn. Mặt phẳng (α) chia hình nón thành một khối nón nhỏ đỉnh P và một khối nón cụt. Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."
    add_pos("PH3_08", "curved_solids_and_sections", "cone_volume_ratio", t8, _v2(
        problem_text=t8, length_unit="1",
        solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh P, tâm đáy Q, bán kính đáy bằng 6 và chiều cao PQ = 8.", center="Q", apex_or_top="P", radius="6", height="8")],
        derived_sections=[{"section_id": "sec1", "plane_name": "α", "target_solid_id": "N", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "1/2", "section_shape": "circle", "quote": "Mặt phẳng (α) đi qua trung điểm của đường cao PQ và song song với đáy cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh P, tâm đáy Q, bán kính đáy bằng 6 và chiều cao PQ = 8."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (α) đi qua trung điểm của đường cao PQ và song song với đáy cắt hình nón theo một đường tròn."},
            {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "N", "target_section_id": "sec1", "apex_ref": "P", "quote": "Mặt phẳng (α) chia hình nón thành một khối nón nhỏ đỉnh P và một khối nón cụt."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "volume_ratio", "numerator_solid_id": "kn", "denominator_solid_id": "N", "quote": "Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."}],
    ))

    t9 = "Cho hình nón (N) đỉnh T, tâm đáy U, bán kính đáy bằng 9 và chiều cao TU = 6. Mặt phẳng (β) đi qua trung điểm của đường cao TU và song song với đáy cắt hình nón theo một đường tròn. Mặt phẳng (β) chia hình nón thành một khối nón nhỏ đỉnh T và một khối nón cụt. Tính thể tích phần còn lại."
    add_pos("PH3_09", "curved_solids_and_sections", "cone_residual_volume", t9, _v2(
        problem_text=t9, length_unit="1",
        solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh T, tâm đáy U, bán kính đáy bằng 9 và chiều cao TU = 6.", center="U", apex_or_top="T", radius="9", height="6")],
        derived_sections=[{"section_id": "sec1", "plane_name": "β", "target_solid_id": "N", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "1/2", "section_shape": "circle", "quote": "Mặt phẳng (β) đi qua trung điểm của đường cao TU và song song với đáy cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh T, tâm đáy U, bán kính đáy bằng 9 và chiều cao TU = 6."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (β) đi qua trung điểm của đường cao TU và song song với đáy cắt hình nón theo một đường tròn."},
            {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "N", "target_section_id": "sec1", "apex_ref": "T", "quote": "Mặt phẳng (β) chia hình nón thành một khối nón nhỏ đỉnh T và một khối nón cụt."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "N", "cut_solid_id": "kn", "quote": "Tính thể tích phần còn lại."}],
    ))

    t10 = "Cho hình nón (N) đỉnh D tâm đáy E, bán kính đáy bằng 8 và chiều cao DE = 12. Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 3 cắt hình nón theo một đường tròn. Tính bán kính đường tròn thiết diện đó."
    add_pos("PH3_10", "curved_solids_and_sections", "cone_parallel_dist_radius", t10, _v2(
        problem_text=t10, length_unit="1",
        solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh D tâm đáy E, bán kính đáy bằng 8 và chiều cao DE = 12.", center="E", apex_or_top="D", radius="8", height="12")],
        derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "N", "plane_kind": "parallel_to_base_at_distance", "distance_from_base": "3", "section_shape": "circle", "quote": "Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 3 cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh D tâm đáy E, bán kính đáy bằng 8 và chiều cao DE = 12."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 3 cắt hình nón theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "sec1"}, "solid_id": "N", "quote": "Tính bán kính đường tròn thiết diện đó."}],
    ))

    t11 = "Cho mặt cầu (S) tâm I bán kính R = 6. Tính diện tích mặt cầu (S) và thể tích khối cầu (S)."
    add_pos("PH3_11", "curved_solids_and_sections", "sphere_named_area_vol", t11, _v2(
        problem_text=t11, length_unit="1",
        solids=[_solid("SPH", "sphere", "(S)", "Cho mặt cầu (S) tâm I bán kính R = 6.", center="I", radius="6")],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "(S)"}, "solid_id": "SPH", "quote": "Tính diện tích mặt cầu (S)"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "SPH"}, "solid_id": "SPH", "quote": "thể tích khối cầu (S)."},
        ],
    ))

    t12 = "Cho mặt cầu (S) tâm K bán kính R = 10. Mặt phẳng (Q) cách tâm K một khoảng bằng 6 cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện đó."
    add_pos("PH3_12", "curved_solids_and_sections", "sphere_sec_dist_area", t12, _v2(
        problem_text=t12, length_unit="1",
        solids=[_solid("SPH", "sphere", "(S)", "Cho mặt cầu (S) tâm K bán kính R = 10.", center="K", radius="10")],
        derived_sections=[{"section_id": "sec1", "plane_name": "Q", "target_solid_id": "SPH", "plane_kind": "at_distance_from_center", "distance_from_center": "6", "section_shape": "circle", "quote": "Mặt phẳng (Q) cách tâm K một khoảng bằng 6 cắt mặt cầu theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "SPH", "quote": "Cho mặt cầu (S) tâm K bán kính R = 10."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (Q) cách tâm K một khoảng bằng 6 cắt mặt cầu theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "SPH", "quote": "Tính diện tích thiết diện đó."}],
    ))

    t13 = "Cho mặt cầu (S) tâm M bán kính R = 3a. Mặt phẳng (P) qua tâm M cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện đó."
    add_pos("PH3_13", "curved_solids_and_sections", "sphere_through_center_area", t13, _v2(
        problem_text=t13,
        solids=[_solid("SPH", "sphere", "(S)", "Cho mặt cầu (S) tâm M bán kính R = 3a.", center="M", radius="3a")],
        derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "SPH", "plane_kind": "through_center", "section_shape": "circle", "quote": "Mặt phẳng (P) qua tâm M cắt mặt cầu theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "SPH", "quote": "Cho mặt cầu (S) tâm M bán kính R = 3a."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (P) qua tâm M cắt mặt cầu theo một đường tròn."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "SPH", "quote": "Tính diện tích thiết diện đó."}],
    ))

    t14 = "Cho mặt cầu (S) tâm O bán kính R = 5a. Mặt phẳng (R) cách tâm O một khoảng bằng 4a cắt mặt cầu theo một đường tròn. Tính bán kính đường tròn thiết diện đó."
    add_pos("PH3_14", "curved_solids_and_sections", "sphere_sec_dist_radius", t14, _v2(
        problem_text=t14,
        solids=[_solid("SPH", "sphere", "(S)", "Cho mặt cầu (S) tâm O bán kính R = 5a.", center="O", radius="5a")],
        derived_sections=[{"section_id": "sec1", "plane_name": "R", "target_solid_id": "SPH", "plane_kind": "at_distance_from_center", "distance_from_center": "4a", "section_shape": "circle", "quote": "Mặt phẳng (R) cách tâm O một khoảng bằng 4a cắt mặt cầu theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "SPH", "quote": "Cho mặt cầu (S) tâm O bán kính R = 5a."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (R) cách tâm O một khoảng bằng 4a cắt mặt cầu theo một đường tròn."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "sec1"}, "solid_id": "SPH", "quote": "Tính bán kính đường tròn thiết diện đó."}],
    ))

    # =========================================================================
    # Stratum 2: Hosted Spheres & Composite Solids (8 positives)
    # =========================================================================
    t15 = "Cho hình chóp K.UVX có đáy UVX là tam giác vuông tại V, UV = 3, VX = 4, KU vuông góc với mặt phẳng (UVX) và KU = 12. Tính bán kính mặt cầu ngoại tiếp hình chóp K.UVX."
    add_pos("PH3_15", "hosted_spheres_and_composite", "circum_sphere_pyramid", t15, _v2(
        problem_text=t15, length_unit="1",
        solids=[
            _solid("P", "pyramid", "K.UVX", "Cho hình chóp K.UVX"),
            _solid("SPH", "sphere", "()", "Tính bán kính mặt cầu ngoại tiếp hình chóp K.UVX.", circumscribes="P"),
        ],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "V", "rays": ["U", "X"]}, "quote": "đáy UVX là tam giác vuông tại V", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "3"}, "quote": "UV = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["V", "X"], "value": "4"}, "quote": "VX = 4", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "U"], "plane": ["U", "V", "X"]}, "quote": "KU vuông góc với mặt phẳng (UVX)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "U"], "value": "12"}, "quote": "KU = 12", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính bán kính mặt cầu ngoại tiếp hình chóp K.UVX."}],
    ))

    t16 = "Cho hình hộp chữ nhật DEFG.D'E'F'G' có DE = 2, DG = 3 và DD' = 6. Tính diện tích mặt cầu ngoại tiếp hình hộp chữ nhật DEFG.D'E'F'G'."
    add_pos("PH3_16", "hosted_spheres_and_composite", "circum_sphere_rect_box", t16, _v2(
        problem_text=t16, length_unit="1",
        solids=[
            _solid("P", "prism", "DEFG.D'E'F'G'", "Cho hình hộp chữ nhật DEFG.D'E'F'G'"),
            _solid("SPH", "sphere", "()", "Tính diện tích mặt cầu ngoại tiếp hình hộp chữ nhật DEFG.D'E'F'G'.", circumscribes="P"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["D", "E", "F", "G"], "top": ["D'", "E'", "F'", "G'"]}, "quote": "hình hộp chữ nhật DEFG.D'E'F'G'", "solid_id": "P"},
            {"kind": "rectangle", "args": {"vertices": ["D", "E", "F", "G"]}, "quote": "hình hộp chữ nhật DEFG.D'E'F'G'", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "2"}, "quote": "DE = 2", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "G"], "value": "3"}, "quote": "DG = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "D'"], "value": "6"}, "quote": "DD' = 6", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính diện tích mặt cầu ngoại tiếp hình hộp chữ nhật DEFG.D'E'F'G'."}],
    ))

    t17 = "Cho hình lập phương PQRS.P'Q'R'S' có cạnh bằng 2a. Tính thể tích khối cầu ngoại tiếp hình lập phương PQRS.P'Q'R'S'."
    add_pos("PH3_17", "hosted_spheres_and_composite", "circum_sphere_cube", t17, _v2(
        problem_text=t17,
        solids=[
            _solid("P", "prism", "PQRS.P'Q'R'S'", "Cho hình lập phương PQRS.P'Q'R'S'"),
            _solid("SPH", "sphere", "()", "Tính thể tích khối cầu ngoại tiếp hình lập phương PQRS.P'Q'R'S'.", circumscribes="P"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["P", "Q", "R", "S"], "top": ["P'", "Q'", "R'", "S'"]}, "quote": "hình lập phương PQRS.P'Q'R'S'", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R", "S"], "side": "2a"}, "quote": "hình lập phương PQRS.P'Q'R'S' có cạnh bằng 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "P'"], "value": "2a"}, "quote": "hình lập phương PQRS.P'Q'R'S' có cạnh bằng 2a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "SPH"}, "solid_id": "SPH", "quote": "Tính thể tích khối cầu ngoại tiếp hình lập phương PQRS.P'Q'R'S'."}],
    ))

    t18 = "Cho hình chóp tam giác đều M.NPQ có cạnh đáy bằng 3a và cạnh bên bằng 2a√3. Tính bán kính mặt cầu ngoại tiếp hình chóp M.NPQ."
    add_pos("PH3_18", "hosted_spheres_and_composite", "circum_sphere_reg_tri_pyr", t18, _v2(
        problem_text=t18,
        solids=[
            _solid("P", "pyramid", "M.NPQ", "Cho hình chóp tam giác đều M.NPQ"),
            _solid("SPH", "sphere", "()", "Tính bán kính mặt cầu ngoại tiếp hình chóp M.NPQ.", circumscribes="P"),
        ],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "M", "base": ["N", "P", "Q"]}, "quote": "hình chóp tam giác đều M.NPQ", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["N", "P", "Q"], "side": "3a"}, "quote": "hình chóp tam giác đều M.NPQ có cạnh đáy bằng 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "2a√3"}, "quote": "cạnh bên bằng 2a√3", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính bán kính mặt cầu ngoại tiếp hình chóp M.NPQ."}],
    ))

    t19 = "Cho hình chóp tứ giác đều T.UVWX có cạnh đáy UV = 2a. Chiều cao hình chóp bằng 3a. Tính diện tích mặt cầu ngoại tiếp hình chóp T.UVWX."
    add_pos("PH3_19", "hosted_spheres_and_composite", "circum_sphere_reg_quad_pyr", t19, _v2(
        problem_text=t19,
        solids=[
            _solid("P", "pyramid", "T.UVWX", "Cho hình chóp tứ giác đều T.UVWX"),
            _solid("SPH", "sphere", "()", "Tính diện tích mặt cầu ngoại tiếp hình chóp T.UVWX.", circumscribes="P"),
        ],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "T", "base": ["U", "V", "W", "X"]}, "quote": "hình chóp tứ giác đều T.UVWX", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "W", "X"]}, "quote": "hình chóp tứ giác đều T.UVWX", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "2a"}, "quote": "cạnh đáy UV = 2a", "solid_id": "P"},
            {"kind": "height", "args": {"solid": "P", "value": "3a"}, "quote": "Chiều cao hình chóp bằng 3a.", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính diện tích mặt cầu ngoại tiếp hình chóp T.UVWX."}],
    ))

    t20 = "Cho hình lập phương GHKL.G'H'K'L' cạnh bằng 6. Tính bán kính mặt cầu nội tiếp hình lập phương GHKL.G'H'K'L'."
    add_pos("PH3_20", "hosted_spheres_and_composite", "inscribed_sphere_cube", t20, _v2(
        problem_text=t20, length_unit="1",
        solids=[
            _solid("P", "prism", "GHKL.G'H'K'L'", "Cho hình lập phương GHKL.G'H'K'L'"),
            _solid("SPH", "sphere", "()", "Tính bán kính mặt cầu nội tiếp hình lập phương GHKL.G'H'K'L'.", inscribed_in="P"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["G", "H", "K", "L"], "top": ["G'", "H'", "K'", "L'"]}, "quote": "hình lập phương GHKL.G'H'K'L'", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["G", "H", "K", "L"], "side": "6"}, "quote": "hình lập phương GHKL.G'H'K'L' cạnh bằng 6", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["G", "G'"], "value": "6"}, "quote": "hình lập phương GHKL.G'H'K'L' cạnh bằng 6", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính bán kính mặt cầu nội tiếp hình lập phương GHKL.G'H'K'L'."}],
    ))

    t21 = "Cho hình chóp tứ giác đều K.DEFG cạnh đáy DE = 6. Chiều cao hình chóp bằng 4. Tính bán kính mặt cầu nội tiếp hình chóp K.DEFG."
    add_pos("PH3_21", "hosted_spheres_and_composite", "inscribed_sphere_reg_pyr", t21, _v2(
        problem_text=t21, length_unit="1",
        solids=[
            _solid("P", "pyramid", "K.DEFG", "Cho hình chóp tứ giác đều K.DEFG"),
            _solid("SPH", "sphere", "()", "Tính bán kính mặt cầu nội tiếp hình chóp K.DEFG.", inscribed_in="P"),
        ],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "K", "base": ["D", "E", "F", "G"]}, "quote": "hình chóp tứ giác đều K.DEFG", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F", "G"]}, "quote": "hình chóp tứ giác đều K.DEFG", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "6"}, "quote": "cạnh đáy DE = 6", "solid_id": "P"},
            {"kind": "height", "args": {"solid": "P", "value": "4"}, "quote": "Chiều cao hình chóp bằng 4.", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính bán kính mặt cầu nội tiếp hình chóp K.DEFG."}],
    ))

    t22 = "Cho hình lăng trụ đứng EFG.E'F'G' có đáy EFG là tam giác vuông tại E, EF = 6, EG = 8 và EE' = 10. Tính thể tích khối lăng trụ EFG.E'F'G' và bán kính mặt cầu ngoại tiếp hình lăng trụ EFG.E'F'G'."
    add_pos("PH3_22", "hosted_spheres_and_composite", "circum_sphere_right_prism_multi", t22, _v2(
        problem_text=t22, length_unit="1",
        solids=[
            _solid("P", "prism", "EFG.E'F'G'", "Cho hình lăng trụ đứng EFG.E'F'G'"),
            _solid("SPH", "sphere", "()", "bán kính mặt cầu ngoại tiếp hình lăng trụ EFG.E'F'G'.", circumscribes="P"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["E", "F", "G"], "top": ["E'", "F'", "G'"]}, "quote": "hình lăng trụ đứng EFG.E'F'G'", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "E", "rays": ["F", "G"]}, "quote": "đáy EFG là tam giác vuông tại E", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "6"}, "quote": "EF = 6", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "G"], "value": "8"}, "quote": "EG = 8", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "E'"], "value": "10"}, "quote": "EE' = 10", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ EFG.E'F'G'"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "bán kính mặt cầu ngoại tiếp hình lăng trụ EFG.E'F'G'."},
        ],
    ))

    # =========================================================================
    # Stratum 3: Expanded Base Shapes & Polyhedral Solids (10 positives)
    # =========================================================================
    t23 = "Cho hình chóp K.PQRS có đáy PQRS là hình thang vuông tại P và S với PQ = 4a, SR = 2a và PS = 2a. Cạnh bên KP vuông góc với đáy (PQRS) và KP = 3a. Tính thể tích khối chóp K.PQRS."
    add_pos("PH3_23", "expanded_bases_and_polyhedra", "right_trapezoid_pyramid", t23, _v2(
        problem_text=t23,
        solids=[_solid("P", "pyramid", "K.PQRS", "Cho hình chóp K.PQRS")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "P", "rays": ["S", "Q"]}, "quote": "đáy PQRS là hình thang vuông tại P và S", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "S", "rays": ["P", "R"]}, "quote": "đáy PQRS là hình thang vuông tại P và S", "solid_id": "P"},
            {"kind": "trapezoid", "args": {"vertices": ["P", "Q", "R", "S"], "base_a": ["P", "Q"], "base_b": ["S", "R"]}, "quote": "đáy PQRS là hình thang vuông tại P và S với PQ = 4a, SR = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "4a"}, "quote": "PQ = 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["S", "R"], "value": "2a"}, "quote": "SR = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "S"], "value": "2a"}, "quote": "PS = 2a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "P"], "plane": ["P", "Q", "R", "S"]}, "quote": "Cạnh bên KP vuông góc với đáy (PQRS)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "P"], "value": "3a"}, "quote": "KP = 3a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp K.PQRS."}],
    ))

    t24 = "Cho hình lăng trụ đứng UVWX.U'V'W'X' có đáy UVWX là hình thang vuông tại U và X với UV = 6, XW = 3, UX = 4. Biết chiều cao UU' = 5. Tính khoảng cách từ điểm U đến mặt phẳng (VWW'V')."
    add_pos("PH3_24", "expanded_bases_and_polyhedra", "right_trapezoid_right_prism", t24, _v2(
        problem_text=t24, length_unit="1",
        solids=[_solid("P", "prism", "UVWX.U'V'W'X'", "Cho hình lăng trụ đứng UVWX.U'V'W'X'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["U", "V", "W", "X"], "top": ["U'", "V'", "W'", "X'"]}, "quote": "hình lăng trụ đứng UVWX.U'V'W'X'", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "U", "rays": ["X", "V"]}, "quote": "đáy UVWX là hình thang vuông tại U và X", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "X", "rays": ["U", "W"]}, "quote": "đáy UVWX là hình thang vuông tại U và X", "solid_id": "P"},
            {"kind": "trapezoid", "args": {"vertices": ["U", "V", "W", "X"], "base_a": ["U", "V"], "base_b": ["X", "W"]}, "quote": "đáy UVWX là hình thang vuông tại U và X với UV = 6, XW = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "6"}, "quote": "UV = 6", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["X", "W"], "value": "3"}, "quote": "XW = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "X"], "value": "4"}, "quote": "UX = 4", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "U'"], "value": "5"}, "quote": "UU' = 5", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "U", "plane": ["V", "W", "W'", "V'"]}, "solid_id": "P", "quote": "Tính khoảng cách từ điểm U đến mặt phẳng (VWW'V')."}],
    ))

    t25 = "Cho hình chóp G.KLMN có đáy KLMN là hình thoi cạnh 2a, ∠KLM = 60°. Biết GK vuông góc với mặt phẳng (KLMN) và GK = 3a. Tính khoảng cách từ L đến mặt phẳng (GMN)."
    add_pos("PH3_25", "expanded_bases_and_polyhedra", "rhombus_pyramid", t25, _v2(
        problem_text=t25,
        solids=[_solid("P", "pyramid", "G.KLMN", "Cho hình chóp G.KLMN")],
        premises=[
            {"kind": "rhombus", "args": {"vertices": ["K", "L", "M", "N"], "side": "2a"}, "quote": "đáy KLMN là hình thoi cạnh 2a", "solid_id": "P"},
            {"kind": "vertex_angle", "args": {"vertex": "L", "rays": ["K", "M"], "value": "60", "unit": "deg"}, "quote": "∠KLM = 60°", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["G", "K"], "plane": ["K", "L", "M", "N"]}, "quote": "GK vuông góc với mặt phẳng (KLMN)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["G", "K"], "value": "3a"}, "quote": "GK = 3a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "L", "plane": ["G", "M", "N"]}, "solid_id": "P", "quote": "Tính khoảng cách từ L đến mặt phẳng (GMN)."}],
    ))

    t26 = "Cho hình lăng trụ đứng BDFG.B'D'F'G' có đáy BDFG là hình thoi cạnh 3a, ∠DBG = 120°, BB' = 4a. Tính thể tích khối lăng trụ BDFG.B'D'F'G' và góc giữa B'D với mặt phẳng (BDFG)."
    add_pos("PH3_26", "expanded_bases_and_polyhedra", "rhombus_right_prism", t26, _v2(
        problem_text=t26,
        solids=[_solid("P", "prism", "BDFG.B'D'F'G'", "Cho hình lăng trụ đứng BDFG.B'D'F'G'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["B", "D", "F", "G"], "top": ["B'", "D'", "F'", "G'"]}, "quote": "hình lăng trụ đứng BDFG.B'D'F'G'", "solid_id": "P"},
            {"kind": "rhombus", "args": {"vertices": ["B", "D", "F", "G"], "side": "3a"}, "quote": "đáy BDFG là hình thoi cạnh 3a", "solid_id": "P"},
            {"kind": "vertex_angle", "args": {"vertex": "B", "rays": ["D", "G"], "value": "120", "unit": "deg"}, "quote": "∠DBG = 120°", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["B", "B'"], "value": "4a"}, "quote": "BB' = 4a", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ BDFG.B'D'F'G'"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "angle", "target": {"line": ["B'", "D"], "plane": ["B", "D", "F", "G"]}, "solid_id": "P", "quote": "góc giữa B'D với mặt phẳng (BDFG)."},
        ],
    ))

    t27 = "Cho hình chóp T.DEFG có đáy DEFG là hình bình hành với DE = 4, DG = 6 và góc ∠EDG = 60°. Cạnh bên TD vuông góc với mặt phẳng (DEFG) và TD = 5. Tính thể tích khối chóp T.DEFG và khoảng cách từ F đến mặt phẳng (TEG)."
    add_pos("PH3_27", "expanded_bases_and_polyhedra", "parallelogram_pyramid", t27, _v2(
        problem_text=t27, length_unit="1",
        solids=[_solid("P", "pyramid", "T.DEFG", "Cho hình chóp T.DEFG")],
        premises=[
            {"kind": "parallelogram", "args": {"vertices": ["D", "E", "F", "G"]}, "quote": "đáy DEFG là hình bình hành", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "4"}, "quote": "DE = 4", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "G"], "value": "6"}, "quote": "DG = 6", "solid_id": "P"},
            {"kind": "vertex_angle", "args": {"vertex": "D", "rays": ["E", "G"], "value": "60", "unit": "deg"}, "quote": "góc ∠EDG = 60°", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["T", "D"], "plane": ["D", "E", "F", "G"]}, "quote": "TD vuông góc với mặt phẳng (DEFG)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["T", "D"], "value": "5"}, "quote": "TD = 5", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp T.DEFG"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "F", "plane": ["T", "E", "G"]}, "solid_id": "P", "quote": "khoảng cách từ F đến mặt phẳng (TEG)."},
        ],
    ))

    t28 = "Cho hình chóp H.MNPQ có đáy MNPQ là hình thang cân với hai đáy MN và PQ, MN = 4a, PQ = 2a, MQ = 2a và góc ∠NMQ = 60°. Biết HM vuông góc với mặt phẳng (MNPQ) và HM = 3a. Tính thể tích khối chóp H.MNPQ."
    add_pos("PH3_28", "expanded_bases_and_polyhedra", "isosceles_trapezoid_pyramid", t28, _v2(
        problem_text=t28,
        solids=[_solid("P", "pyramid", "H.MNPQ", "Cho hình chóp H.MNPQ")],
        premises=[
            {"kind": "isosceles_trapezoid", "args": {"vertices": ["M", "N", "P", "Q"], "base_a": ["M", "N"], "base_b": ["P", "Q"]}, "quote": "đáy MNPQ là hình thang cân với hai đáy MN và PQ", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "4a"}, "quote": "MN = 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "2a"}, "quote": "PQ = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "Q"], "value": "2a"}, "quote": "MQ = 2a", "solid_id": "P"},
            {"kind": "vertex_angle", "args": {"vertex": "M", "rays": ["N", "Q"], "value": "60", "unit": "deg"}, "quote": "góc ∠NMQ = 60°", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["H", "M"], "plane": ["M", "N", "P", "Q"]}, "quote": "HM vuông góc với mặt phẳng (MNPQ)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["H", "M"], "value": "3a"}, "quote": "HM = 3a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp H.MNPQ."}],
    ))

    t29 = "Cho hình lăng trụ KLM.K'L'M' có đáy KLM là tam giác đều cạnh 4a. Hình chiếu vuông góc của đỉnh K' lên mặt phẳng (KLM) là trung điểm I của KL, biết KK' = 2a√3. Tính thể tích khối lăng trụ KLM.K'L'M'."
    add_pos("PH3_29", "expanded_bases_and_polyhedra", "oblique_prism_midpoint_proj", t29, _v2(
        problem_text=t29,
        solids=[_solid("P", "prism", "KLM.K'L'M'", "Cho hình lăng trụ KLM.K'L'M'")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M"], "side": "4a"}, "quote": "đáy KLM là tam giác đều cạnh 4a", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "I", "segment": ["K", "L"]}, "quote": "trung điểm I của KL", "solid_id": "P"},
            {"kind": "orthogonal_projection", "args": {"point": "K'", "image": "I", "plane": ["K", "L", "M"]}, "quote": "Hình chiếu vuông góc của đỉnh K' lên mặt phẳng (KLM) là trung điểm I của KL", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "K'"], "value": "2a√3"}, "quote": "KK' = 2a√3", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ KLM.K'L'M'."}],
    ))

    t30 = "Cho hình lăng trụ UVW.U'V'W' có đáy UVW là tam giác đều cạnh 3a. Gọi G là trọng tâm tam giác UVW. Hình chiếu vuông góc của đỉnh U' lên mặt phẳng (UVW) là điểm G. Biết UU' = 2a. Tính thể tích khối lăng trụ UVW.U'V'W'."
    add_pos("PH3_30", "expanded_bases_and_polyhedra", "oblique_prism_centroid_proj", t30, _v2(
        problem_text=t30,
        solids=[_solid("P", "prism", "UVW.U'V'W'", "Cho hình lăng trụ UVW.U'V'W'")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "W"], "side": "3a"}, "quote": "đáy UVW là tam giác đều cạnh 3a", "solid_id": "P"},
            {"kind": "centroid", "args": {"point": "G", "polygon": ["U", "V", "W"]}, "quote": "Gọi G là trọng tâm tam giác UVW.", "solid_id": "P"},
            {"kind": "orthogonal_projection", "args": {"point": "U'", "image": "G", "plane": ["U", "V", "W"]}, "quote": "Hình chiếu vuông góc của đỉnh U' lên mặt phẳng (UVW) là điểm G.", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "U'"], "value": "2a"}, "quote": "UU' = 2a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ UVW.U'V'W'."}],
    ))

    t31 = "Cho hình chóp E.FGHK có đáy FGHK là hình chữ nhật với FG = 2a và FK = 3a. Mặt bên EFG là tam giác vuông cân tại E và nằm trong mặt phẳng vuông góc với đáy (FGHK). Tính thể tích khối chóp E.FGHK."
    add_pos("PH3_31", "expanded_bases_and_polyhedra", "lateral_face_perp_isosceles_right", t31, _v2(
        problem_text=t31,
        solids=[_solid("P", "pyramid", "E.FGHK", "Cho hình chóp E.FGHK")],
        premises=[
            {"kind": "rectangle", "args": {"vertices": ["F", "G", "H", "K"]}, "quote": "đáy FGHK là hình chữ nhật", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["F", "G"], "value": "2a"}, "quote": "FG = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["F", "K"], "value": "3a"}, "quote": "FK = 3a", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "E", "rays": ["F", "G"]}, "quote": "Mặt bên EFG là tam giác vuông cân tại E", "solid_id": "P"},
            {"kind": "equal_segments", "args": {"segment_a": ["E", "F"], "segment_b": ["E", "G"]}, "quote": "Mặt bên EFG là tam giác vuông cân tại E", "solid_id": "P"},
            {"kind": "face_perpendicular_base", "args": {"face": ["E", "F", "G"], "base": ["F", "G", "H", "K"]}, "quote": "Mặt bên EFG là tam giác vuông cân tại E và nằm trong mặt phẳng vuông góc với đáy (FGHK).", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp E.FGHK."}],
    ))

    t32 = "Cho tứ diện PQRT có ba đoạn PQ, PR, PT vuông góc từng đôi với nhau, trong đó PQ = 6, PR = 4 và PT = 12. Tính khoảng cách từ P đến mặt phẳng (QRT)."
    add_pos("PH3_32", "expanded_bases_and_polyhedra", "trirectangular_tetrahedron", t32, _v2(
        problem_text=t32, length_unit="1",
        solids=[_solid("P", "pyramid", "P.QRT", "Cho tứ diện PQRT")],
        premises=[
            {"kind": "perpendicular_lines", "args": {"line1": ["P", "Q"], "line2": ["P", "R"]}, "quote": "ba đoạn PQ, PR, PT vuông góc từng đôi với nhau", "solid_id": "P"},
            {"kind": "perpendicular_lines", "args": {"line1": ["P", "Q"], "line2": ["P", "T"]}, "quote": "ba đoạn PQ, PR, PT vuông góc từng đôi với nhau", "solid_id": "P"},
            {"kind": "perpendicular_lines", "args": {"line1": ["P", "R"], "line2": ["P", "T"]}, "quote": "ba đoạn PQ, PR, PT vuông góc từng đôi với nhau", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "6"}, "quote": "PQ = 6", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "R"], "value": "4"}, "quote": "PR = 4", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "T"], "value": "12"}, "quote": "PT = 12", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "P", "plane": ["Q", "R", "T"]}, "solid_id": "P", "quote": "Tính khoảng cách từ P đến mặt phẳng (QRT)."}],
    ))

    # =========================================================================
    # Stratum 4: Expanded Relations & Polyhedral Sections (12 positives)
    # =========================================================================
    t33 = "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 2a, KE vuông góc với mặt phẳng (EFGH) và KE = 3a. Gọi I là điểm đối xứng của E qua F. Tính khoảng cách từ I đến mặt phẳng (KGH)."
    add_pos("PH3_33", "expanded_relations_and_sections", "point_reflection_distance", t33, _v2(
        problem_text=t33,
        solids=[_solid("P", "pyramid", "K.EFGH", "Cho hình chóp K.EFGH")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G", "H"], "side": "2a"}, "quote": "đáy EFGH là hình vuông cạnh 2a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G", "H"]}, "quote": "KE vuông góc với mặt phẳng (EFGH)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "E"], "value": "3a"}, "quote": "KE = 3a", "solid_id": "P"},
            {"kind": "point_reflection", "args": {"point": "E", "center": "F", "image": "I"}, "quote": "Gọi I là điểm đối xứng của E qua F.", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "I", "plane": ["K", "G", "H"]}, "solid_id": "P", "quote": "Tính khoảng cách từ I đến mặt phẳng (KGH)."}],
    ))

    t34 = "Cho hình chóp M.NPQ có đáy NPQ là tam giác đều cạnh 4a, MN vuông góc với (NPQ) và MN = 2a√3. Gọi H là hình chiếu vuông góc của N lên đường thẳng MP. Tính độ dài đoạn thẳng NH."
    add_pos("PH3_34", "expanded_relations_and_sections", "ortho_proj_on_line", t34, _v2(
        problem_text=t34,
        solids=[_solid("P", "pyramid", "M.NPQ", "Cho hình chóp M.NPQ")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["N", "P", "Q"], "side": "4a"}, "quote": "đáy NPQ là tam giác đều cạnh 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["M", "N"], "plane": ["N", "P", "Q"]}, "quote": "MN vuông góc với (NPQ)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "2a√3"}, "quote": "MN = 2a√3", "solid_id": "P"},
            {"kind": "orthogonal_projection_line", "args": {"point": "N", "image": "H", "line": ["M", "P"]}, "quote": "Gọi H là hình chiếu vuông góc của N lên đường thẳng MP.", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["N", "H"]}, "solid_id": "P", "quote": "Tính độ dài đoạn thẳng NH."}],
    ))

    t35 = "Cho tứ diện PUVX có đáy UVX là tam giác đều cạnh 6 và PU vuông góc với mặt phẳng (UVX), PU = 3. Tính khoảng cách từ trực tâm tam giác UVX đến mặt phẳng (PVX)."
    add_pos("PH3_35", "expanded_relations_and_sections", "orthocenter_desc", t35, _v2(
        problem_text=t35, length_unit="1",
        solids=[_solid("P", "pyramid", "P.UVX", "Cho tứ diện PUVX")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "X"], "side": "6"}, "quote": "đáy UVX là tam giác đều cạnh 6", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["P", "U"], "plane": ["U", "V", "X"]}, "quote": "PU vuông góc với mặt phẳng (UVX)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "U"], "value": "3"}, "quote": "PU = 3", "solid_id": "P"},
        ],
        described_points=[{"described_id": "h", "kind": "orthocenter", "polygon": ["U", "V", "X"], "quote": "trực tâm tam giác UVX"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "@h", "plane": ["P", "V", "X"]}, "solid_id": "P", "quote": "Tính khoảng cách từ trực tâm tam giác UVX đến mặt phẳng (PVX)."}],
    ))

    t36 = "Cho hình chóp T.KLMN có đáy KLMN là hình vuông cạnh 6, TK vuông góc với (KLMN) và TK = 6. Gọi E là trung điểm của TK. Mặt phẳng (α) qua E và song song với (KLMN). Tính diện tích thiết diện của hình chóp T.KLMN cắt bởi (α)."
    add_pos("PH3_36", "expanded_relations_and_sections", "poly_section_par_plane", t36, _v2(
        problem_text=t36, length_unit="1",
        solids=[_solid("P", "pyramid", "T.KLMN", "Cho hình chóp T.KLMN")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M", "N"], "side": "6"}, "quote": "đáy KLMN là hình vuông cạnh 6", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["T", "K"], "plane": ["K", "L", "M", "N"]}, "quote": "TK vuông góc với (KLMN)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["T", "K"], "value": "6"}, "quote": "TK = 6", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "E", "segment": ["T", "K"]}, "quote": "Gọi E là trung điểm của TK.", "solid_id": "P"},
        ],
        derived_sections=[{"section_id": "sec1", "plane_name": "α", "target_solid_id": "P", "plane_kind": "through_point_parallel_plane", "through_point": "E", "parallel_plane": ["K", "L", "M"], "section_shape": "polygon", "quote": "Mặt phẳng (α) qua E và song song với (KLMN)."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp T.KLMN"},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Tính diện tích thiết diện của hình chóp T.KLMN cắt bởi (α)."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "P", "quote": "Tính diện tích thiết diện của hình chóp T.KLMN cắt bởi (α)."}],
    ))

    t37 = "Cho hình chóp B.PQR có đáy PQR là tam giác đều cạnh 4a, BP vuông góc với (PQR) và BP = 4a. Gọi I là trung điểm của BP. Mặt phẳng (β) qua I và vuông góc với BP. Tính diện tích thiết diện của hình chóp B.PQR cắt bởi (β)."
    add_pos("PH3_37", "expanded_relations_and_sections", "poly_section_perp_line", t37, _v2(
        problem_text=t37,
        solids=[_solid("P", "pyramid", "B.PQR", "Cho hình chóp B.PQR")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R"], "side": "4a"}, "quote": "đáy PQR là tam giác đều cạnh 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["B", "P"], "plane": ["P", "Q", "R"]}, "quote": "BP vuông góc với (PQR)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["B", "P"], "value": "4a"}, "quote": "BP = 4a", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "I", "segment": ["B", "P"]}, "quote": "Gọi I là trung điểm của BP.", "solid_id": "P"},
        ],
        derived_sections=[{"section_id": "sec1", "plane_name": "β", "target_solid_id": "P", "plane_kind": "through_point_perpendicular_line", "through_point": "I", "perpendicular_line": ["B", "P"], "section_shape": "polygon", "quote": "Mặt phẳng (β) qua I và vuông góc với BP."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp B.PQR"},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Tính diện tích thiết diện của hình chóp B.PQR cắt bởi (β)."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "P", "quote": "Tính diện tích thiết diện của hình chóp B.PQR cắt bởi (β)."}],
    ))

    t38 = "Cho hình chóp K.EFGH có đáy EFGH là hình thang vuông tại E và H với đáy lớn EF = 2a, đáy nhỏ HG = a và EH = a. Cạnh bên KE vuông góc với (EFGH) và KE = 2a. Tìm giao tuyến của hai mặt phẳng (KEF) và (KGH)."
    add_pos("PH3_38", "expanded_relations_and_sections", "intersection_line_trapezoid", t38, _v2(
        problem_text=t38,
        solids=[_solid("P", "pyramid", "K.EFGH", "Cho hình chóp K.EFGH")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "E", "rays": ["H", "F"]}, "quote": "đáy EFGH là hình thang vuông tại E và H", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "H", "rays": ["E", "G"]}, "quote": "đáy EFGH là hình thang vuông tại E và H", "solid_id": "P"},
            {"kind": "trapezoid", "args": {"vertices": ["E", "F", "G", "H"], "base_a": ["E", "F"], "base_b": ["H", "G"]}, "quote": "đáy EFGH là hình thang vuông tại E và H với đáy lớn EF = 2a, đáy nhỏ HG = a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "2a"}, "quote": "EF = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["H", "G"], "value": "a"}, "quote": "HG = a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "H"], "value": "a"}, "quote": "EH = a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G", "H"]}, "quote": "KE vuông góc với (EFGH)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "E"], "value": "2a"}, "quote": "KE = 2a", "solid_id": "P"},
        ],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp K.EFGH"},
            {"goal_id": "sg2", "kind": "construct_intersection_line", "target_planes": [["K", "E", "F"], ["K", "G", "H"]], "target_solid_id": "P", "quote": "Tìm giao tuyến của hai mặt phẳng (KEF) và (KGH)."},
        ],
        math_goals=[],
    ))

    t39 = "Cho hình chóp M.NPQR có đáy NPQR là hình bình hành với NP = 3a, NR = 4a và góc ∠PNR = 60°. Biết MN vuông góc với (NPQR) và MN = 2a√3. Tìm giao tuyến của hai mặt phẳng (MNP) và (MQR)."
    add_pos("PH3_39", "expanded_relations_and_sections", "intersection_line_parallelogram", t39, _v2(
        problem_text=t39,
        solids=[_solid("P", "pyramid", "M.NPQR", "Cho hình chóp M.NPQR")],
        premises=[
            {"kind": "parallelogram", "args": {"vertices": ["N", "P", "Q", "R"]}, "quote": "đáy NPQR là hình bình hành", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["N", "P"], "value": "3a"}, "quote": "NP = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["N", "R"], "value": "4a"}, "quote": "NR = 4a", "solid_id": "P"},
            {"kind": "vertex_angle", "args": {"vertex": "N", "rays": ["P", "R"], "value": "60", "unit": "deg"}, "quote": "góc ∠PNR = 60°", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["M", "N"], "plane": ["N", "P", "Q", "R"]}, "quote": "MN vuông góc với (NPQR)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "2a√3"}, "quote": "MN = 2a√3", "solid_id": "P"},
        ],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp M.NPQR"},
            {"goal_id": "sg2", "kind": "construct_intersection_line", "target_planes": [["M", "N", "P"], ["M", "Q", "R"]], "target_solid_id": "P", "quote": "Tìm giao tuyến của hai mặt phẳng (MNP) và (MQR)."},
        ],
        math_goals=[],
    ))

    t40 = "Cho hình chóp T.DEF có đáy DEF là tam giác đều cạnh 4a, TD vuông góc với mặt phẳng (DEF) và góc nhị diện [T, EF, D] bằng 30°. Tính thể tích khối chóp T.DEF và khoảng cách từ D đến mặt phẳng (TEF)."
    add_pos("PH3_40", "expanded_relations_and_sections", "dihedral_angle_given", t40, _v2(
        problem_text=t40,
        solids=[_solid("P", "pyramid", "T.DEF", "Cho hình chóp T.DEF")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F"], "side": "4a"}, "quote": "đáy DEF là tam giác đều cạnh 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["T", "D"], "plane": ["D", "E", "F"]}, "quote": "TD vuông góc với mặt phẳng (DEF)", "solid_id": "P"},
            {"kind": "dihedral_angle", "args": {"point_a": "T", "edge": ["E", "F"], "point_b": "D", "value": "30", "unit": "deg"}, "quote": "góc nhị diện [T, EF, D] bằng 30°", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp T.DEF"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "D", "plane": ["T", "E", "F"]}, "solid_id": "P", "quote": "khoảng cách từ D đến mặt phẳng (TEF)."},
        ],
    ))

    t41 = "Cho hình chóp tứ giác đều K.UVWX có cạnh đáy bằng 2a và chiều cao bằng a√3. Tìm côsin của góc giữa hai mặt phẳng (KVW) và (UVWX)."
    add_pos("PH3_41", "expanded_relations_and_sections", "cos_dihedral_goal", t41, _v2(
        problem_text=t41,
        solids=[_solid("P", "pyramid", "K.UVWX", "Cho hình chóp tứ giác đều K.UVWX")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "K", "base": ["U", "V", "W", "X"]}, "quote": "hình chóp tứ giác đều K.UVWX", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "W", "X"], "side": "2a"}, "quote": "hình chóp tứ giác đều K.UVWX có cạnh đáy bằng 2a", "solid_id": "P"},
            {"kind": "height", "args": {"solid": "P", "value": "a√3"}, "quote": "chiều cao bằng a√3", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"plane1": ["K", "V", "W"], "plane2": ["U", "V", "W", "X"]}, "solid_id": "P", "quote": "Tìm côsin của góc giữa hai mặt phẳng (KVW) và (UVWX)."}],
    ))

    t42 = "Cho hình lăng trụ đứng PQR.P'Q'R' có đáy PQR là tam giác vuông cân tại P với PQ = 3a và thể tích khối lăng trụ PQR.P'Q'R' bằng 18a³. Tính độ dài cạnh bên PP'."
    add_pos("PH3_42", "expanded_relations_and_sections", "solid_volume_given", t42, _v2(
        problem_text=t42,
        solids=[_solid("P", "prism", "PQR.P'Q'R'", "Cho hình lăng trụ đứng PQR.P'Q'R'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["P", "Q", "R"], "top": ["P'", "Q'", "R'"]}, "quote": "hình lăng trụ đứng PQR.P'Q'R'", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "P", "rays": ["Q", "R"]}, "quote": "đáy PQR là tam giác vuông cân tại P", "solid_id": "P"},
            {"kind": "equal_segments", "args": {"segment_a": ["P", "Q"], "segment_b": ["P", "R"]}, "quote": "đáy PQR là tam giác vuông cân tại P", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "3a"}, "quote": "PQ = 3a", "solid_id": "P"},
            {"kind": "solid_volume", "args": {"solid": "P", "value": "18a³"}, "quote": "thể tích khối lăng trụ PQR.P'Q'R' bằng 18a³", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["P", "P'"]}, "solid_id": "P", "quote": "Tính độ dài cạnh bên PP'."}],
    ))

    t43 = "Cho hình chóp K.UVWX có đáy UVWX là hình vuông với diện tích đáy bằng 16a², KU vuông góc với đáy (UVWX) và góc giữa đường thẳng KW với mặt phẳng (UVWX) bằng 45°. Tính thể tích khối chóp K.UVWX."
    add_pos("PH3_43", "expanded_relations_and_sections", "face_area_given", t43, _v2(
        problem_text=t43,
        solids=[_solid("P", "pyramid", "K.UVWX", "Cho hình chóp K.UVWX")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "W", "X"]}, "quote": "đáy UVWX là hình vuông", "solid_id": "P"},
            {"kind": "face_area", "args": {"polygon": ["U", "V", "W", "X"], "value": "16a²"}, "quote": "diện tích đáy bằng 16a²", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "U"], "plane": ["U", "V", "W", "X"]}, "quote": "KU vuông góc với đáy (UVWX)", "solid_id": "P"},
            {"kind": "line_plane_angle", "args": {"line": ["K", "W"], "plane": ["U", "V", "W", "X"], "value": "45", "unit": "deg"}, "quote": "góc giữa đường thẳng KW với mặt phẳng (UVWX) bằng 45°", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp K.UVWX."}],
    ))

    t44 = "Cho hình chóp G.KLMN có đáy KLMN là hình vuông cạnh 3a, GK vuông góc với mặt phẳng (KLMN) và GK / KL = 2/3. Tính thể tích khối chóp G.KLMN."
    add_pos("PH3_44", "expanded_relations_and_sections", "segment_ratio_given", t44, _v2(
        problem_text=t44,
        solids=[_solid("P", "pyramid", "G.KLMN", "Cho hình chóp G.KLMN")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M", "N"], "side": "3a"}, "quote": "đáy KLMN là hình vuông cạnh 3a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["G", "K"], "plane": ["K", "L", "M", "N"]}, "quote": "GK vuông góc với mặt phẳng (KLMN)", "solid_id": "P"},
            {"kind": "segment_ratio", "args": {"segment_a": ["G", "K"], "segment_b": ["K", "L"], "ratio": "2/3"}, "quote": "GK / KL = 2/3", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp G.KLMN."}],
    ))

    # =========================================================================
    # Stratum 5: Expanded Goals & Deep Generalization (20 positives)
    # =========================================================================
    t45 = "Cho hình lăng trụ đứng EFG.E'F'G' có đáy EFG là tam giác đều cạnh 4a và chiều cao EE' = 3a. Tính khoảng cách giữa đường thẳng F'G' và mặt phẳng (E'FG)."
    add_pos("PH3_45", "expanded_goals_and_deep_generalization", "dist_line_plane_prism", t45, _v2(
        problem_text=t45,
        solids=[_solid("P", "prism", "EFG.E'F'G'", "Cho hình lăng trụ đứng EFG.E'F'G'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["E", "F", "G"], "top": ["E'", "F'", "G'"]}, "quote": "hình lăng trụ đứng EFG.E'F'G'", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G"], "side": "4a"}, "quote": "đáy EFG là tam giác đều cạnh 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "E'"], "value": "3a"}, "quote": "EE' = 3a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line": ["F'", "G'"], "plane": ["E'", "F", "G"]}, "solid_id": "P", "quote": "Tính khoảng cách giữa đường thẳng F'G' và mặt phẳng (E'FG)."}],
    ))

    t46 = "Cho hình hộp chữ nhật HJKL.H'J'K'L' có HJ = 3, HL = 4 và HH' = 5. Tính khoảng cách giữa đường thẳng H'J' và mặt phẳng (HJK)."
    add_pos("PH3_46", "expanded_goals_and_deep_generalization", "dist_line_plane_box", t46, _v2(
        problem_text=t46, length_unit="1",
        solids=[_solid("P", "prism", "HJKL.H'J'K'L'", "Cho hình hộp chữ nhật HJKL.H'J'K'L'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["H", "J", "K", "L"], "top": ["H'", "J'", "K'", "L'"]}, "quote": "hình hộp chữ nhật HJKL.H'J'K'L'", "solid_id": "P"},
            {"kind": "rectangle", "args": {"vertices": ["H", "J", "K", "L"]}, "quote": "hình hộp chữ nhật HJKL.H'J'K'L'", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["H", "J"], "value": "3"}, "quote": "HJ = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["H", "L"], "value": "4"}, "quote": "HL = 4", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["H", "H'"], "value": "5"}, "quote": "HH' = 5", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line": ["H'", "J'"], "plane": ["H", "J", "K"]}, "solid_id": "P", "quote": "Tính khoảng cách giữa đường thẳng H'J' và mặt phẳng (HJK)."}],
    ))

    t47 = "Cho hình lập phương KLMN.K'L'M'N' có cạnh bằng 3a. Tính khoảng cách giữa hai mặt phẳng (K'LN) và (ML'N')."
    add_pos("PH3_47", "expanded_goals_and_deep_generalization", "dist_planes_cube", t47, _v2(
        problem_text=t47,
        solids=[_solid("P", "prism", "KLMN.K'L'M'N'", "Cho hình lập phương KLMN.K'L'M'N'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["K", "L", "M", "N"], "top": ["K'", "L'", "M'", "N'"]}, "quote": "hình lập phương KLMN.K'L'M'N'", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M", "N"], "side": "3a"}, "quote": "hình lập phương KLMN.K'L'M'N' có cạnh bằng 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "K'"], "value": "3a"}, "quote": "hình lập phương KLMN.K'L'M'N' có cạnh bằng 3a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"plane1": ["K'", "L", "N"], "plane2": ["M", "L'", "N'"]}, "solid_id": "P", "quote": "Tính khoảng cách giữa hai mặt phẳng (K'LN) và (ML'N')."}],
    ))

    t48 = "Cho hình lăng trụ đứng DEF.D'E'F' có đáy DEF là tam giác vuông tại D với DE = 3a, DF = 4a và chiều cao DD' = 6a. Tính khoảng cách giữa hai mặt phẳng (DEF) và (D'E'F')."
    add_pos("PH3_48", "expanded_goals_and_deep_generalization", "dist_planes_prism", t48, _v2(
        problem_text=t48,
        solids=[_solid("P", "prism", "DEF.D'E'F'", "Cho hình lăng trụ đứng DEF.D'E'F'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["D", "E", "F"], "top": ["D'", "E'", "F'"]}, "quote": "hình lăng trụ đứng DEF.D'E'F'", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "D", "rays": ["E", "F"]}, "quote": "đáy DEF là tam giác vuông tại D", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "3a"}, "quote": "DE = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "F"], "value": "4a"}, "quote": "DF = 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "D'"], "value": "6a"}, "quote": "DD' = 6a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"plane1": ["D", "E", "F"], "plane2": ["D'", "E'", "F'"]}, "solid_id": "P", "quote": "Tính khoảng cách giữa hai mặt phẳng (DEF) và (D'E'F')."}],
    ))

    t49 = "Cho hình chóp T.UVWX có đáy UVWX là hình chữ nhật với UV = 5a và VW = 12a. Cạnh bên TU vuông góc với (UVWX) và TU = 12a. Tính tỉ số TV / VW."
    add_pos("PH3_49", "expanded_goals_and_deep_generalization", "length_ratio_goal", t49, _v2(
        problem_text=t49,
        solids=[_solid("P", "pyramid", "T.UVWX", "Cho hình chóp T.UVWX")],
        premises=[
            {"kind": "rectangle", "args": {"vertices": ["U", "V", "W", "X"]}, "quote": "đáy UVWX là hình chữ nhật", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "5a"}, "quote": "UV = 5a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["V", "W"], "value": "12a"}, "quote": "VW = 12a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["T", "U"], "plane": ["U", "V", "W", "X"]}, "quote": "TU vuông góc với (UVWX)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["T", "U"], "value": "12a"}, "quote": "TU = 12a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "length_ratio", "numerator_segment": ["T", "V"], "denominator_segment": ["V", "W"], "solid_id": "P", "quote": "Tính tỉ số TV / VW."}],
    ))

    t50 = "Cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 2, MQ = 3 và MM' = 6. Gọi E là trung điểm của M'N'. Tìm côsin của góc giữa hai đường thẳng ME và NP'."
    add_pos("PH3_50", "expanded_goals_and_deep_generalization", "cos_lines_goal", t50, _v2(
        problem_text=t50, length_unit="1",
        solids=[_solid("P", "prism", "MNPQ.M'N'P'Q'", "Cho hình hộp chữ nhật MNPQ.M'N'P'Q'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["M", "N", "P", "Q"], "top": ["M'", "N'", "P'", "Q'"]}, "quote": "hình hộp chữ nhật MNPQ.M'N'P'Q'", "solid_id": "P"},
            {"kind": "rectangle", "args": {"vertices": ["M", "N", "P", "Q"]}, "quote": "hình hộp chữ nhật MNPQ.M'N'P'Q'", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "2"}, "quote": "MN = 2", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "Q"], "value": "3"}, "quote": "MQ = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "M'"], "value": "6"}, "quote": "MM' = 6", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "E", "segment": ["M'", "N'"]}, "quote": "Gọi E là trung điểm của M'N'.", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"line1": ["M", "E"], "line2": ["N", "P'"]}, "solid_id": "P", "quote": "Tìm côsin của góc giữa hai đường thẳng ME và NP'."}],
    ))

    t51 = "Cho hình chóp K.PQRS có đáy PQRS là hình chữ nhật với PQ = 3a và PS = 4a. Biết KP vuông góc với mặt phẳng (PQRS) và KP = 5a. Tính thể tích khối chóp K.PQRS, khoảng cách từ P đến mặt phẳng (KQR), và độ dài đoạn thẳng KR."
    add_pos("PH3_51", "expanded_goals_and_deep_generalization", "multi_goal_3_comma_va", t51, _v2(
        problem_text=t51,
        solids=[_solid("P", "pyramid", "K.PQRS", "Cho hình chóp K.PQRS")],
        premises=[
            {"kind": "rectangle", "args": {"vertices": ["P", "Q", "R", "S"]}, "quote": "đáy PQRS là hình chữ nhật", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "3a"}, "quote": "PQ = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "S"], "value": "4a"}, "quote": "PS = 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "P"], "plane": ["P", "Q", "R", "S"]}, "quote": "KP vuông góc với mặt phẳng (PQRS)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "P"], "value": "5a"}, "quote": "KP = 5a", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp K.PQRS"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "P", "plane": ["K", "Q", "R"]}, "solid_id": "P", "quote": "khoảng cách từ P đến mặt phẳng (KQR)"},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["K", "R"]}, "solid_id": "P", "quote": "độ dài đoạn thẳng KR."},
        ],
    ))

    t52 = "Cho hình hộp chữ nhật EFGK.E'F'G'K' có đáy EFGK là hình chữ nhật với EF = 2a, EK = 3a và cạnh bên EE' = 6a. Tính độ dài đoạn thẳng EG' và thể tích khối hộp chữ nhật EFGK.E'F'G'K'. Tính khoảng cách từ E đến mặt phẳng (E'FG). Tìm côsin của góc giữa đường thẳng EG' với mặt phẳng (EFGK)."
    add_pos("PH3_52", "expanded_goals_and_deep_generalization", "multi_goal_4_box", t52, _v2(
        problem_text=t52,
        solids=[_solid("P", "prism", "EFGK.E'F'G'K'", "Cho hình hộp chữ nhật EFGK.E'F'G'K'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["E", "F", "G", "K"], "top": ["E'", "F'", "G'", "K'"]}, "quote": "hình hộp chữ nhật EFGK.E'F'G'K'", "solid_id": "P"},
            {"kind": "rectangle", "args": {"vertices": ["E", "F", "G", "K"]}, "quote": "đáy EFGK là hình chữ nhật", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "2a"}, "quote": "EF = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "K"], "value": "3a"}, "quote": "EK = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "E'"], "value": "6a"}, "quote": "EE' = 6a", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["E", "G'"]}, "solid_id": "P", "quote": "Tính độ dài đoạn thẳng EG'"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "thể tích khối hộp chữ nhật EFGK.E'F'G'K'."},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "distance", "target": {"point": "E", "plane": ["E'", "F", "G"]}, "solid_id": "P", "quote": "Tính khoảng cách từ E đến mặt phẳng (E'FG)."},
            {"goal_id": "q4", "kind": "measurement", "goal_type": "angle", "target": {"line": ["E", "G'"], "plane": ["E", "F", "G", "K"]}, "solid_id": "P", "quote": "Tìm côsin của góc giữa đường thẳng EG' với mặt phẳng (EFGK)."},
        ],
    ))

    t53 = "Tính khoảng cách từ N đến mặt phẳng (MPQ) và thể tích khối chóp M.NPQ biết M.NPQ là hình chóp có đáy NPQ là tam giác vuông tại N với NP = 3a, NQ = 4a, cạnh bên MN vuông góc với đáy (NPQ) và MN = 5a."
    t53_canon = "Cho hình chóp M.NPQ có đáy NPQ là tam giác vuông tại N với NP = 3a, NQ = 4a, cạnh bên MN vuông góc với đáy (NPQ) và MN = 5a. Tính khoảng cách từ N đến mặt phẳng (MPQ) và thể tích khối chóp M.NPQ."
    add_pos("PH3_53", "expanded_goals_and_deep_generalization", "question_first_multi_goal", t53, _v2(
        problem_text=t53_canon,
        solids=[_solid("P", "pyramid", "M.NPQ", "Cho hình chóp M.NPQ")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "N", "rays": ["P", "Q"]}, "quote": "đáy NPQ là tam giác vuông tại N", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["N", "P"], "value": "3a"}, "quote": "NP = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["N", "Q"], "value": "4a"}, "quote": "NQ = 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["M", "N"], "plane": ["N", "P", "Q"]}, "quote": "cạnh bên MN vuông góc với đáy (NPQ)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "5a"}, "quote": "MN = 5a", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "N", "plane": ["M", "P", "Q"]}, "solid_id": "P", "quote": "Tính khoảng cách từ N đến mặt phẳng (MPQ)"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "thể tích khối chóp M.NPQ."},
        ],
    ))

    t54 = (
        "Cho hình chóp P.DEFG có đáy DEFG là hình vuông cạnh 4a. "
        "Gọi O là giao điểm của DF và EG. "
        "Hình chiếu vuông góc của P lên mặt phẳng (DEFG) là O. "
        "Chiều cao PO = 2a√3. "
        "Gọi M là trung điểm của cạnh DE. "
        "Gọi N là trung điểm của cạnh EF. "
        "Gọi K là trung điểm của cạnh PF. "
        "Gọi H là trọng tâm tam giác PFG. "
        "Tính thể tích khối chóp P.DEFG và khoảng cách từ điểm O đến mặt phẳng (PFG)."
    )
    add_pos("PH3_54", "expanded_goals_and_deep_generalization", "long_10_clause_pyramid", t54, _v2(
        problem_text=t54,
        solids=[_solid("P", "pyramid", "P.DEFG", "Cho hình chóp P.DEFG")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F", "G"], "side": "4a"}, "quote": "đáy DEFG là hình vuông cạnh 4a", "solid_id": "P"},
            {"kind": "intersect_line_line", "args": {"point": "O", "line1": ["D", "F"], "line2": ["E", "G"]}, "quote": "Gọi O là giao điểm của DF và EG.", "solid_id": "P"},
            {"kind": "orthogonal_projection", "args": {"point": "P", "image": "O", "plane": ["D", "E", "F", "G"]}, "quote": "Hình chiếu vuông góc của P lên mặt phẳng (DEFG) là O.", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "O"], "value": "2a√3"}, "quote": "PO = 2a√3", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["D", "E"]}, "quote": "Gọi M là trung điểm của cạnh DE.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "N", "segment": ["E", "F"]}, "quote": "Gọi N là trung điểm của cạnh EF.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "K", "segment": ["P", "F"]}, "quote": "Gọi K là trung điểm của cạnh PF.", "solid_id": "P"},
            {"kind": "centroid", "args": {"point": "H", "polygon": ["P", "F", "G"]}, "quote": "Gọi H là trọng tâm tam giác PFG.", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp P.DEFG"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "O", "plane": ["P", "F", "G"]}, "solid_id": "P", "quote": "khoảng cách từ điểm O đến mặt phẳng (PFG)."},
        ],
    ))

    t55 = (
        "Cho hình lăng trụ đứng KLM.K'L'M' có đáy KLM là tam giác vuông tại K. "
        "Biết KL = 3. Biết KM = 4. Chiều cao KK' = 6. "
        "Gọi I là trung điểm của cạnh LM. "
        "Gọi N là trung điểm của cạnh KL. "
        "Gọi P là trung điểm của cạnh KK'. "
        "Gọi Q là hình chiếu vuông góc của K lên đường thẳng LM. "
        "Gọi E là trung điểm của đoạn L'M'. "
        "Tính độ dài đoạn thẳng IQ và khoảng cách từ K đến mặt phẳng (LMM'L')."
    )
    add_pos("PH3_55", "expanded_goals_and_deep_generalization", "long_11_clause_prism", t55, _v2(
        problem_text=t55, length_unit="1",
        solids=[_solid("P", "prism", "KLM.K'L'M'", "Cho hình lăng trụ đứng KLM.K'L'M'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["K", "L", "M"], "top": ["K'", "L'", "M'"]}, "quote": "hình lăng trụ đứng KLM.K'L'M'", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "K", "rays": ["L", "M"]}, "quote": "đáy KLM là tam giác vuông tại K", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "L"], "value": "3"}, "quote": "KL = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "M"], "value": "4"}, "quote": "KM = 4", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "K'"], "value": "6"}, "quote": "KK' = 6", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "I", "segment": ["L", "M"]}, "quote": "Gọi I là trung điểm của cạnh LM.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "N", "segment": ["K", "L"]}, "quote": "Gọi N là trung điểm của cạnh KL.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "P", "segment": ["K", "K'"]}, "quote": "Gọi P là trung điểm của cạnh KK'.", "solid_id": "P"},
            {"kind": "orthogonal_projection_line", "args": {"point": "K", "image": "Q", "line": ["L", "M"]}, "quote": "Gọi Q là hình chiếu vuông góc của K lên đường thẳng LM.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "E", "segment": ["L'", "M'"]}, "quote": "Gọi E là trung điểm của đoạn L'M'.", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["I", "Q"]}, "solid_id": "P", "quote": "Tính độ dài đoạn thẳng IQ"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "K", "plane": ["L", "M", "M'", "L'"]}, "solid_id": "P", "quote": "khoảng cách từ K đến mặt phẳng (LMM'L')."},
        ],
    ))

    t56 = (
        "Cho hình chóp tứ giác đều B.PQRS có cạnh đáy PQ = 4a. "
        "Chiều cao hình chóp bằng 2a√3. "
        "Gọi O là giao điểm của PR và QS. "
        "Gọi I là trung điểm của PQ. "
        "Gọi J là trung điểm của QR. "
        "Gọi K là trung điểm của RS. "
        "Gọi M là trung điểm của SP. "
        "Gọi E là điểm đối xứng của O qua I. "
        "Gọi N là trung điểm của BR. "
        "Tính độ dài đoạn thẳng BE và góc giữa đường thẳng BI với mặt phẳng (PQRS)."
    )
    add_pos("PH3_56", "expanded_goals_and_deep_generalization", "long_12_clause_reg_pyr", t56, _v2(
        problem_text=t56,
        solids=[_solid("P", "pyramid", "B.PQRS", "Cho hình chóp tứ giác đều B.PQRS")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "B", "base": ["P", "Q", "R", "S"]}, "quote": "hình chóp tứ giác đều B.PQRS", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R", "S"]}, "quote": "hình chóp tứ giác đều B.PQRS", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "4a"}, "quote": "cạnh đáy PQ = 4a", "solid_id": "P"},
            {"kind": "height", "args": {"solid": "P", "value": "2a√3"}, "quote": "Chiều cao hình chóp bằng 2a√3.", "solid_id": "P"},
            {"kind": "intersect_line_line", "args": {"point": "O", "line1": ["P", "R"], "line2": ["Q", "S"]}, "quote": "Gọi O là giao điểm của PR và QS.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "I", "segment": ["P", "Q"]}, "quote": "Gọi I là trung điểm của PQ.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "J", "segment": ["Q", "R"]}, "quote": "Gọi J là trung điểm của QR.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "K", "segment": ["R", "S"]}, "quote": "Gọi K là trung điểm của RS.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["S", "P"]}, "quote": "Gọi M là trung điểm của SP.", "solid_id": "P"},
            {"kind": "point_reflection", "args": {"point": "O", "center": "I", "image": "E"}, "quote": "Gọi E là điểm đối xứng của O qua I.", "solid_id": "P"},
            {"kind": "midpoint", "args": {"point": "N", "segment": ["B", "R"]}, "quote": "Gọi N là trung điểm của BR.", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["B", "E"]}, "solid_id": "P", "quote": "Tính độ dài đoạn thẳng BE"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "angle", "target": {"line": ["B", "I"], "plane": ["P", "Q", "R", "S"]}, "solid_id": "P", "quote": "góc giữa đường thẳng BI với mặt phẳng (PQRS)."},
        ],
    ))

    t57 = "Cho hình chóp K.MNP có MN = NP = PM = 4a, cạnh bên KM vuông góc với mặt phẳng (MNP) và KM = 2a√3. Tính góc giữa mặt phẳng (KNP) và mặt phẳng (MNP)."
    add_pos("PH3_57", "expanded_goals_and_deep_generalization", "chained_equality_edges", t57, _v2(
        problem_text=t57,
        solids=[_solid("P", "pyramid", "K.MNP", "Cho hình chóp K.MNP")],
        premises=[
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "4a"}, "quote": "MN = NP = PM = 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["N", "P"], "value": "4a"}, "quote": "MN = NP = PM = 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "M"], "value": "4a"}, "quote": "MN = NP = PM = 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "M"], "plane": ["M", "N", "P"]}, "quote": "cạnh bên KM vuông góc với mặt phẳng (MNP)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "M"], "value": "2a√3"}, "quote": "KM = 2a√3", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"plane1": ["K", "N", "P"], "plane2": ["M", "N", "P"]}, "solid_id": "P", "quote": "Tính góc giữa mặt phẳng (KNP) và mặt phẳng (MNP)."}],
    ))

    t58 = "Cho hình lăng trụ đều UVW.U'V'W' có đáy UVW là tam giác đều cạnh 4a, chiều cao UU' = 2a√3. Tính khoảng cách từ điểm U đến mặt phẳng (U'VW)."
    add_pos("PH3_58", "expanded_goals_and_deep_generalization", "comma_height_regular_prism", t58, _v2(
        problem_text=t58,
        solids=[_solid("P", "prism", "UVW.U'V'W'", "Cho hình lăng trụ đều UVW.U'V'W'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["U", "V", "W"], "top": ["U'", "V'", "W'"]}, "quote": "hình lăng trụ đều UVW.U'V'W'", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "W"], "side": "4a"}, "quote": "đáy UVW là tam giác đều cạnh 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "U'"], "value": "2a√3"}, "quote": "UU' = 2a√3", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "U", "plane": ["U'", "V", "W"]}, "solid_id": "P", "quote": "Tính khoảng cách từ điểm U đến mặt phẳng (U'VW)."}],
    ))

    t59 = "Cho hình hộp chữ nhật DEFG.D'E'F'G' có đáy DEFG là hình chữ nhật với DE = 3a và DG = 4a. Biết DD' = 5a và EE' = 5a. Tính thể tích khối hộp chữ nhật DEFG.D'E'F'G'."
    add_pos("PH3_59", "expanded_goals_and_deep_generalization", "redundant_consistent_box", t59, _v2(
        problem_text=t59,
        solids=[_solid("P", "prism", "DEFG.D'E'F'G'", "Cho hình hộp chữ nhật DEFG.D'E'F'G'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["D", "E", "F", "G"], "top": ["D'", "E'", "F'", "G'"]}, "quote": "hình hộp chữ nhật DEFG.D'E'F'G'", "solid_id": "P"},
            {"kind": "rectangle", "args": {"vertices": ["D", "E", "F", "G"]}, "quote": "đáy DEFG là hình chữ nhật", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "3a"}, "quote": "DE = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "G"], "value": "4a"}, "quote": "DG = 4a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "D'"], "value": "5a"}, "quote": "DD' = 5a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "E'"], "value": "5a"}, "quote": "EE' = 5a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối hộp chữ nhật DEFG.D'E'F'G'."}],
    ))

    t60 = "Cho khối chóp K.PQR có đáy PQR là tam giác vuông tại Q với PQ = 3√2 và QR = 3√2. Biết cạnh bên KP vuông góc với mặt phẳng (PQR) và KP = 3√6. Xác định góc hợp bởi đường thẳng KR và mặt phẳng (PQR)."
    add_pos("PH3_60", "expanded_goals_and_deep_generalization", "unit1_radical_pyramid", t60, _v2(
        problem_text=t60, length_unit="1",
        solids=[_solid("P", "pyramid", "K.PQR", "Cho khối chóp K.PQR")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "Q", "rays": ["P", "R"]}, "quote": "đáy PQR là tam giác vuông tại Q", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "3√2"}, "quote": "PQ = 3√2", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["Q", "R"], "value": "3√2"}, "quote": "QR = 3√2", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "P"], "plane": ["P", "Q", "R"]}, "quote": "cạnh bên KP vuông góc với mặt phẳng (PQR)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "P"], "value": "3√6"}, "quote": "KP = 3√6", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"line": ["K", "R"], "plane": ["P", "Q", "R"]}, "solid_id": "P", "quote": "Xác định góc hợp bởi đường thẳng KR và mặt phẳng (PQR)."}],
    ))

    t61 = "Cho hình lăng trụ đều UVW.U'V'W' có đáy UVW là tam giác đều cạnh 2a và góc giữa đường thẳng U'V với mặt phẳng (UVW) bằng 60°. Tính thể tích khối lăng trụ UVW.U'V'W'."
    add_pos("PH3_61", "expanded_goals_and_deep_generalization", "regular_prism_angle_volume", t61, _v2(
        problem_text=t61,
        solids=[_solid("P", "prism", "UVW.U'V'W'", "Cho hình lăng trụ đều UVW.U'V'W'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["U", "V", "W"], "top": ["U'", "V'", "W'"]}, "quote": "hình lăng trụ đều UVW.U'V'W'", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["U", "V", "W"], "side": "2a"}, "quote": "đáy UVW là tam giác đều cạnh 2a", "solid_id": "P"},
            {"kind": "line_plane_angle", "args": {"line": ["U'", "V"], "plane": ["U", "V", "W"], "value": "60", "unit": "deg"}, "quote": "góc giữa đường thẳng U'V với mặt phẳng (UVW) bằng 60°", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ UVW.U'V'W'."}],
    ))

    t62 = "Cho tứ diện PQRS có đáy QRS là tam giác vuông tại R với QR = 3a, RS = 4a, cạnh bên PQ vuông góc với mặt phẳng (QRS) và PQ = 5a. Tính khoảng cách giữa hai đường thẳng chéo nhau PR và QS."
    add_pos("PH3_62", "expanded_goals_and_deep_generalization", "skew_lines_tetrahedron", t62, _v2(
        problem_text=t62,
        solids=[_solid("P", "pyramid", "P.QRS", "Cho tứ diện PQRS")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "R", "rays": ["Q", "S"]}, "quote": "đáy QRS là tam giác vuông tại R", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["Q", "R"], "value": "3a"}, "quote": "QR = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["R", "S"], "value": "4a"}, "quote": "RS = 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["P", "Q"], "plane": ["Q", "R", "S"]}, "quote": "cạnh bên PQ vuông góc với mặt phẳng (QRS)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "5a"}, "quote": "PQ = 5a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line1": ["P", "R"], "line2": ["Q", "S"]}, "solid_id": "P", "quote": "Tính khoảng cách giữa hai đường thẳng chéo nhau PR và QS."}],
    ))

    t63 = "Cho hình chóp E.FGHK có đáy FGHK là hình vuông cạnh 3a, cạnh bên EF vuông góc với (FGHK) và EF = 3a. Lấy điểm I nằm trên đoạn FG sao cho FI = 1/3 FG. Tính khoảng cách từ điểm I đến mặt phẳng (EGK)."
    add_pos("PH3_63", "expanded_goals_and_deep_generalization", "fractional_segment_point_dist", t63, _v2(
        problem_text=t63,
        solids=[_solid("P", "pyramid", "E.FGHK", "Cho hình chóp E.FGHK")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["F", "G", "H", "K"], "side": "3a"}, "quote": "đáy FGHK là hình vuông cạnh 3a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["E", "F"], "plane": ["F", "G", "H", "K"]}, "quote": "cạnh bên EF vuông góc với (FGHK)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "3a"}, "quote": "EF = 3a", "solid_id": "P"},
            {"kind": "divide_segment", "args": {"point": "I", "segment": ["F", "G"], "ratio": "1/3"}, "quote": "Lấy điểm I nằm trên đoạn FG sao cho FI = 1/3 FG.", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "I", "plane": ["E", "G", "K"]}, "solid_id": "P", "quote": "Tính khoảng cách từ điểm I đến mặt phẳng (EGK)."}],
    ))

    t64 = "Cho hình chóp tam giác đều K.MNP có cạnh đáy MN = 2a√3 và góc giữa cạnh bên KM với mặt phẳng (MNP) bằng 60°. Tính thể tích khối chóp K.MNP và bán kính mặt cầu ngoại tiếp hình chóp K.MNP."
    add_pos("PH3_64", "expanded_goals_and_deep_generalization", "reg_tri_pyr_angle_circum", t64, _v2(
        problem_text=t64,
        solids=[
            _solid("P", "pyramid", "K.MNP", "Cho hình chóp tam giác đều K.MNP"),
            _solid("SPH", "sphere", "()", "bán kính mặt cầu ngoại tiếp hình chóp K.MNP.", circumscribes="P"),
        ],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "K", "base": ["M", "N", "P"]}, "quote": "hình chóp tam giác đều K.MNP", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["M", "N", "P"]}, "quote": "hình chóp tam giác đều K.MNP", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "2a√3"}, "quote": "cạnh đáy MN = 2a√3", "solid_id": "P"},
            {"kind": "line_plane_angle", "args": {"line": ["K", "M"], "plane": ["M", "N", "P"], "value": "60", "unit": "deg"}, "quote": "góc giữa cạnh bên KM với mặt phẳng (MNP) bằng 60°", "solid_id": "P"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp K.MNP"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "bán kính mặt cầu ngoại tiếp hình chóp K.MNP."},
        ],
    ))

    # =========================================================================
    # Stratum 6: Missing-Height & Mathematical Refusal Negatives (12 negatives)
    # =========================================================================
    n65 = "Cho hình chóp T.UVW có đáy UVW là tam giác vuông tại V, UV = 3a, VW = 4a và cạnh bên TU vuông góc với mặt phẳng (UVW). Tính thể tích khối chóp T.UVW."
    add_neg("PH3_65", "missing_height_and_math_negatives", "missing_height_pyramid", n65, "MISSING_DATA", gold=_v2(
        problem_text=n65,
        solids=[_solid("P", "pyramid", "T.UVW", "Cho hình chóp T.UVW")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "V", "rays": ["U", "W"]}, "quote": "đáy UVW là tam giác vuông tại V", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "3a"}, "quote": "UV = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["V", "W"], "value": "4a"}, "quote": "VW = 4a", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["T", "U"], "plane": ["U", "V", "W"]}, "quote": "TU vuông góc với mặt phẳng (UVW)", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp T.UVW."}],
    ))

    n66 = "Cho hình lăng trụ đứng EFGH.E'F'G'H' có đáy EFGH là hình thoi cạnh 4a, ∠FEH = 60°. Tính thể tích khối lăng trụ EFGH.E'F'G'H'."
    add_neg("PH3_66", "missing_height_and_math_negatives", "missing_height_right_prism", n66, "MISSING_DATA", gold=_v2(
        problem_text=n66,
        solids=[_solid("P", "prism", "EFGH.E'F'G'H'", "Cho hình lăng trụ đứng EFGH.E'F'G'H'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["E", "F", "G", "H"], "top": ["E'", "F'", "G'", "H'"]}, "quote": "hình lăng trụ đứng EFGH.E'F'G'H'", "solid_id": "P"},
            {"kind": "rhombus", "args": {"vertices": ["E", "F", "G", "H"], "side": "4a"}, "quote": "đáy EFGH là hình thoi cạnh 4a", "solid_id": "P"},
            {"kind": "vertex_angle", "args": {"vertex": "E", "rays": ["F", "H"], "value": "60", "unit": "deg"}, "quote": "∠FEH = 60°", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ EFGH.E'F'G'H'."}],
    ))

    n67 = "Cho hình chóp tứ giác đều K.PQRS có cạnh đáy PQ = 5a. Tính khoảng cách từ P đến mặt phẳng (KQR)."
    add_neg("PH3_67", "missing_height_and_math_negatives", "missing_height_regular_pyramid", n67, "MISSING_DATA", gold=_v2(
        problem_text=n67,
        solids=[_solid("P", "pyramid", "K.PQRS", "Cho hình chóp tứ giác đều K.PQRS")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "K", "base": ["P", "Q", "R", "S"]}, "quote": "hình chóp tứ giác đều K.PQRS", "solid_id": "P"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R", "S"]}, "quote": "hình chóp tứ giác đều K.PQRS", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "5a"}, "quote": "cạnh đáy PQ = 5a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "P", "plane": ["K", "Q", "R"]}, "solid_id": "P", "quote": "Tính khoảng cách từ P đến mặt phẳng (KQR)."}],
    ))

    n68 = "Cho hình hộp chữ nhật DEFG.D'E'F'G' có đáy DEFG là hình chữ nhật với DE = 3a và DG = 4a. Tính thể tích khối hộp chữ nhật DEFG.D'E'F'G'."
    add_neg("PH3_68", "missing_height_and_math_negatives", "missing_height_rect_box", n68, "MISSING_DATA", gold=_v2(
        problem_text=n68,
        solids=[_solid("P", "prism", "DEFG.D'E'F'G'", "Cho hình hộp chữ nhật DEFG.D'E'F'G'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["D", "E", "F", "G"], "top": ["D'", "E'", "F'", "G'"]}, "quote": "hình hộp chữ nhật DEFG.D'E'F'G'", "solid_id": "P"},
            {"kind": "rectangle", "args": {"vertices": ["D", "E", "F", "G"]}, "quote": "đáy DEFG là hình chữ nhật", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "3a"}, "quote": "DE = 3a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["D", "G"], "value": "4a"}, "quote": "DG = 4a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối hộp chữ nhật DEFG.D'E'F'G'."}],
    ))

    n69 = "Cho hình trụ (T) có tâm hai đáy là O và O', bán kính đáy bằng 4a. Tính thể tích khối trụ (T)."
    add_neg("PH3_69", "missing_height_and_math_negatives", "missing_height_cylinder", n69, "MISSING_DATA", gold=_v2(
        problem_text=n69,
        solids=[_solid("T", "cylinder", "(T)", "Cho hình trụ (T) có tâm hai đáy là O và O', bán kính đáy bằng 4a.", center="O", apex_or_top="O'", radius="4a")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "T"}, "solid_id": "T", "quote": "Tính thể tích khối trụ (T)."}],
    ))

    n70 = "Cho hình nón (N) đỉnh S tâm đáy O có bán kính đáy bằng 5. Tính diện tích xung quanh hình nón (N)."
    add_neg("PH3_70", "missing_height_and_math_negatives", "missing_height_cone", n70, "MISSING_DATA", gold=_v2(
        problem_text=n70, length_unit="1",
        solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh S tâm đáy O có bán kính đáy bằng 5.", center="O", apex_or_top="S", radius="5")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "(N)"}, "solid_id": "N", "quote": "Tính diện tích xung quanh hình nón (N)."}],
    ))

    n71 = "Cho hình chóp K.PQR có đáy PQR với PQ = 2, QR = 3, PR = 7, KP vuông góc với mặt phẳng (PQR) và KP = 4. Tính thể tích khối chóp K.PQR."
    add_neg("PH3_71", "missing_height_and_math_negatives", "contradictory_triangle_inequality", n71, "INVALID_DATA", gold=_v2(
        problem_text=n71, length_unit="1",
        solids=[_solid("P", "pyramid", "K.PQR", "Cho hình chóp K.PQR")],
        premises=[
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "2"}, "quote": "PQ = 2", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["Q", "R"], "value": "3"}, "quote": "QR = 3", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["P", "R"], "value": "7"}, "quote": "PR = 7", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "P"], "plane": ["P", "Q", "R"]}, "quote": "KP vuông góc với mặt phẳng (PQR)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "P"], "value": "4"}, "quote": "KP = 4", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối chóp K.PQR."}],
    ))

    n72 = "Cho mặt cầu (S) tâm O bán kính R = 3. Mặt phẳng (P) cách tâm O một khoảng bằng 5 cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện đó."
    add_neg("PH3_72", "missing_height_and_math_negatives", "plane_does_not_cut_sphere", n72, "INVALID_DATA", gold=_v2(
        problem_text=n72, length_unit="1",
        solids=[_solid("SPH", "sphere", "(S)", "Cho mặt cầu (S) tâm O bán kính R = 3.", center="O", radius="3")],
        derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "SPH", "plane_kind": "at_distance_from_center", "distance_from_center": "5", "section_shape": "circle", "quote": "Mặt phẳng (P) cách tâm O một khoảng bằng 5 cắt mặt cầu theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "SPH", "quote": "Cho mặt cầu (S) tâm O bán kính R = 3."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (P) cách tâm O một khoảng bằng 5 cắt mặt cầu theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "SPH", "quote": "Tính diện tích thiết diện đó."}],
    ))

    n73 = "Cho hình lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác vuông tại U và đồng thời vuông tại V, UV = 2a và UU' = 3a. Tính thể tích khối lăng trụ UVW.U'V'W'."
    add_neg("PH3_73", "missing_height_and_math_negatives", "contradictory_two_right_angles", n73, "INVALID_DATA", gold=_v2(
        problem_text=n73,
        solids=[_solid("P", "prism", "UVW.U'V'W'", "Cho hình lăng trụ đứng UVW.U'V'W'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["U", "V", "W"], "top": ["U'", "V'", "W'"]}, "quote": "hình lăng trụ đứng UVW.U'V'W'", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "U", "rays": ["V", "W"]}, "quote": "vuông tại U", "solid_id": "P"},
            {"kind": "right_angle", "args": {"vertex": "V", "rays": ["U", "W"]}, "quote": "vuông tại V", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "2a"}, "quote": "UV = 2a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["U", "U'"], "value": "3a"}, "quote": "UU' = 3a", "solid_id": "P"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ UVW.U'V'W'."}],
    ))

    n74 = "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 2a và KE vuông góc với mặt phẳng (EFGH). Chứng minh rằng đường thẳng FG vuông góc với mặt phẳng (KEF)."
    add_neg("PH3_74", "missing_height_and_math_negatives", "proof_goal_refusal", n74, "OUT_OF_SCOPE")

    n75 = "Cho hình chóp P.UVWX có đáy UVWX là hình vuông cạnh 2a, PU vuông góc với (UVWX) và PU = 3a. Lấy một điểm M bất kỳ trên đoạn UV. Tính khoảng cách từ điểm M đến mặt phẳng (PWX)."
    add_neg("PH3_75", "missing_height_and_math_negatives", "ambiguous_arbitrary_point", n75, "MISSING_DATA")

    n76 = "Cho hình chóp K.UVX có đáy UVX là tam giác đều cạnh 3a và đỉnh K có hình chiếu vuông góc xuống mặt đáy trùng với một điểm nằm trên đoạn UV, chiều cao bằng 2a. Tính góc giữa KV và mặt phẳng (UVX)."
    add_neg("PH3_76", "missing_height_and_math_negatives", "underdetermined_foot_point", n76, "MISSING_DATA")

    # =========================================================================
    # Stratum 7: Contract Boundaries & Out-of-Scope Negatives (12 negatives)
    # =========================================================================
    n77 = "Cho một hình trụ tròn xoay có bán kính đáy bằng 4 và chiều cao bằng 7. Tính thể tích của khối trụ đó."
    add_neg("PH3_77", "contract_boundary_and_out_of_scope", "unnamed_cylinder_boundary", n77, "OUT_OF_SCOPE", gold=_v2(
        problem_text=n77, length_unit="1",
        solids=[_solid("T", "cylinder", "()", "Cho một hình trụ tròn xoay có bán kính đáy bằng 4 và chiều cao bằng 7.", radius="4", height="7")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "T"}, "solid_id": "T", "quote": "Tính thể tích của khối trụ đó."}],
    ))

    n78 = "Cho một hình nón có bán kính đáy bằng 5 và chiều cao bằng 12. Tính diện tích xung quanh của hình nón đó."
    add_neg("PH3_78", "contract_boundary_and_out_of_scope", "unnamed_cone_boundary", n78, "OUT_OF_SCOPE", gold=_v2(
        problem_text=n78, length_unit="1",
        solids=[_solid("N", "cone", "()", "Cho một hình nón có bán kính đáy bằng 5 và chiều cao bằng 12.", radius="5", height="12")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "()"}, "solid_id": "N", "quote": "Tính diện tích xung quanh của hình nón đó."}],
    ))

    n79 = "Cho một khối cầu có bán kính R = 6. Tính thể tích của khối cầu đó."
    add_neg("PH3_79", "contract_boundary_and_out_of_scope", "unnamed_sphere_boundary", n79, "OUT_OF_SCOPE", gold=_v2(
        problem_text=n79, length_unit="1",
        solids=[_solid("SPH", "sphere", "()", "Cho một khối cầu có bán kính R = 6.", radius="6")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "SPH"}, "solid_id": "SPH", "quote": "Tính thể tích của khối cầu đó."}],
    ))

    n80 = "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại F, EF = a, FG = a√3, KE vuông góc với (EFG) và KE = 2a. Gọi (I) là mặt cầu tâm K tiếp xúc với mặt phẳng (EFG) tại điểm E. Tính bán kính mặt cầu (I)."
    add_neg("PH3_80", "contract_boundary_and_out_of_scope", "curved_composite_tangent_boundary", n80, "CAPABILITY", gold=_v2(
        problem_text=n80,
        solids=[
            _solid("P", "pyramid", "K.EFG", "Cho hình chóp K.EFG"),
            _solid("I", "sphere", "(I)", "Gọi (I) là mặt cầu tâm K tiếp xúc với mặt phẳng (EFG) tại điểm E.", center="K"),
        ],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "F", "rays": ["E", "G"]}, "quote": "đáy EFG là tam giác vuông tại F", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "a"}, "quote": "EF = a", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["F", "G"], "value": "a√3"}, "quote": "FG = a√3", "solid_id": "P"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G"]}, "quote": "KE vuông góc với (EFG)", "solid_id": "P"},
            {"kind": "segment_length", "args": {"segment": ["K", "E"], "value": "2a"}, "quote": "KE = 2a", "solid_id": "P"},
        ],
        relations=[{"relation_id": "r1", "kind": "tangent_to", "solid_a": "I", "solid_b": "P", "entity_b": ["E", "F", "G"], "contact_ref": "E", "quote": "Gọi (I) là mặt cầu tâm K tiếp xúc với mặt phẳng (EFG) tại điểm E."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp K.EFG"},
            {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "I", "quote": "Gọi (I) là mặt cầu tâm K tiếp xúc với mặt phẳng (EFG) tại điểm E."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(I)"}, "solid_id": "I", "quote": "Tính bán kính mặt cầu (I)."}],
    ))

    n81 = "Cho hình trụ (T) có tâm hai đáy là O và O', bán kính đáy bằng 4 và chiều cao bằng 8. Một mặt phẳng (P) tạo với đáy một góc 30° cắt mặt xung quanh hình trụ theo một đường elip. Tính diện tích thiết diện elip đó."
    add_neg("PH3_81", "contract_boundary_and_out_of_scope", "oblique_ellipse_boundary", n81, "OUT_OF_SCOPE")

    n82 = "Cho hình nón cụt có hai bán kính đáy bằng 3 và 6, chiều cao bằng 4. Tính diện tích xung quanh của hình nón cụt đó."
    add_neg("PH3_82", "contract_boundary_and_out_of_scope", "standalone_cone_frustum_boundary", n82, "OUT_OF_SCOPE", gold=_v2(
        problem_text=n82, length_unit="1",
        solids=[_solid("CF", "cone_frustum", "()", "Cho hình nón cụt có hai bán kính đáy bằng 3 và 6, chiều cao bằng 4.", height="4")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "()"}, "solid_id": "CF", "quote": "Tính diện tích xung quanh của hình nón cụt đó."}],
    ))

    n83 = "Cho hình chóp cụt đều PQRS.P'Q'R'S' có cạnh đáy lớn PQ = 6, cạnh đáy nhỏ P'Q' = 2 và chiều cao bằng 3. Tính thể tích khối chóp cụt đó."
    add_neg("PH3_83", "contract_boundary_and_out_of_scope", "pyramid_frustum_waiting_ss2", n83, "OUT_OF_SCOPE")

    n84 = "Hãy tính thể tích khối lập phương DEFG.D'E'F'G' khi biết tổng độ dài mọi cạnh của nó bằng 24."
    add_neg("PH3_84", "contract_boundary_and_out_of_scope", "conditional_khi_biet_boundary", n84, "CONDITIONAL_CLAUSE")

    n85 = "Cho hình nón (N) có đỉnh S, tâm đáy O, góc ở đỉnh bằng 60° và độ dài đường sinh bằng 8. Tính thể tích khối nón (N)."
    add_neg("PH3_85", "contract_boundary_and_out_of_scope", "curved_apex_angle_waiting_ss2", n85, "OUT_OF_SCOPE")

    n86 = "Trong mặt phẳng tọa độ Oxy, cho đường tròn có phương trình (x - 1)² + (y + 2)² = 16. Tìm tọa độ tâm và bán kính đường tròn."
    add_neg("PH3_86", "contract_boundary_and_out_of_scope", "planar_2d_coordinate_oos", n86, "OUT_OF_SCOPE")

    n87 = "Tính tích phân xác định của hàm số f(x) = x² + 2x trên đoạn từ 0 đến 3."
    add_neg("PH3_87", "contract_boundary_and_out_of_scope", "calculus_oos", n87, "OUT_OF_SCOPE")

    n88 = "Trong không gian tọa độ Oxyz, viết phương trình mặt phẳng đi qua điểm M(1; 2; 3) và vuông góc với trục Oz."
    add_neg("PH3_88", "contract_boundary_and_out_of_scope", "analytic_oxyz_oos", n88, "OUT_OF_SCOPE")

    return cases


def main() -> int:
    INPUTS_DIR.mkdir(parents=True, exist_ok=True)
    cases = _build_cases()

    oracle_failures: list[str] = []
    pos_count = 0
    neg_count = 0
    missing_height_count = 0

    for c in cases:
        cid = c["case_id"]
        exp = c["expected_outcome"]
        gold = c.get("gold_typed_facts")
        if exp == "SERVED":
            pos_count += 1
            if not isinstance(gold, dict):
                oracle_failures.append(f"{cid}: missing gold_typed_facts")
                continue
            res = A4.run_typed_fact_next_v2_route(gold)
            rd = res.route_d or {}
            ref = rd.get("refusal") or {}
            if res.status != "SERVED":
                oracle_failures.append(f"{cid}: expected SERVED, got {res.status} ({ref.get('code')}: {ref.get('detail') or ref.get('message') or ref.get('reason')})")
                continue
            c["oracle_answers"] = dict(rd.get("answers") or {})
            print(f"[ORACLE OK] {cid:7s} ({c['capability_family']:30s}) -> answers={c['oracle_answers']}")
        else:
            neg_count += 1
            if "missing_height" in c["capability_family"]:
                missing_height_count += 1
            if isinstance(gold, dict):
                res = A4.run_typed_fact_next_v2_route(gold)
                rd = res.route_d or {}
                ref = rd.get("refusal") or {}
                if res.status != "REFUSED":
                    oracle_failures.append(f"{cid}: expected REFUSED on negative gold, got {res.status}")
                    continue
                c["oracle_refusal_code"] = ref.get("code")
                print(f"[NEG ORACLE OK] {cid:7s} ({c['capability_family']:32s}) -> REFUSED/{c['oracle_refusal_code']}")
            else:
                print(f"[NEG BOUNDARY] {cid:7s} ({c['capability_family']:32s}) -> {c['expected_refusal_category']}")

    if oracle_failures:
        print("ORACLE FAILURES:", file=sys.stderr)
        for err in oracle_failures:
            print(" ", err, file=sys.stderr)
        return 2

    prior_sources = _collect_prior_texts()
    prior_norm_map: dict[str, list[str]] = {}
    prior_skel_list: list[tuple[str, str, set[str]]] = []
    total_prior_texts = 0
    for src_name, texts in prior_sources.items():
        total_prior_texts += len(texts)
        for t in texts:
            nt = _norm_text(t)
            prior_norm_map.setdefault(nt, []).append(src_name)
            prior_skel_list.append((src_name, t[:90], _skeleton_tokens(t)))

    intra_dups: list[tuple[str, str]] = []
    exact_overlaps: list[dict[str, Any]] = []
    skel_overlaps: list[dict[str, Any]] = []
    seen_intra: dict[str, str] = {}

    for c in cases:
        cid = c["case_id"]
        nt = _norm_text(c["problem_text"])
        if nt in seen_intra:
            intra_dups.append((seen_intra[nt], cid))
        seen_intra[nt] = cid
        if nt in prior_norm_map:
            exact_overlaps.append({"case_id": cid, "sources": prior_norm_map[nt]})
        sk = _skeleton_tokens(c["problem_text"])
        for src_name, preview, psk in prior_skel_list:
            jac = _jaccard(sk, psk)
            if jac >= 0.85:
                skel_overlaps.append({"case_id": cid, "source": src_name, "jaccard": round(jac, 4), "prior_preview": preview})

    print(f"LEAKAGE AUDIT: prior_texts={total_prior_texts}, intra_dups={len(intra_dups)}, exact={len(exact_overlaps)}, skel>=0.85={len(skel_overlaps)}")
    if skel_overlaps:
        print("SKELETON OVERLAPS FOUND:", json.dumps(skel_overlaps[:10], indent=2, ensure_ascii=False), file=sys.stderr)
    if exact_overlaps:
        print("EXACT OVERLAPS FOUND:", json.dumps(exact_overlaps[:10], indent=2, ensure_ascii=False), file=sys.stderr)
    if intra_dups or exact_overlaps or skel_overlaps:
        return 3

    axis_counts: dict[str, int] = {}
    for c in cases:
        axis_counts[c["axis"]] = axis_counts.get(c["axis"], 0) + 1

    holdout_doc = {
        "schema": "axo-model1-phase3-capability-holdout/1",
        "evidence_class": "INTERNAL_LOCKED_PHASE3_CAPABILITY_HOLDOUT (oracle-verified & locked BEFORE any Model 1 evaluation; never used for tuning or training; distinct from external independent H-1)",
        "total_cases": len(cases),
        "positive_cases": pos_count,
        "negative_or_oos_cases": neg_count,
        "missing_height_negative_cases": missing_height_count,
        "axis_counts": axis_counts,
        "leakage_audit_vs_all_prior": {
            "prior_sources_checked": sorted(prior_sources.keys()),
            "prior_texts_checked": total_prior_texts,
            "intra_holdout_duplicates": intra_dups,
            "exact_normalized_overlaps": exact_overlaps,
            "skeleton_2gram_jaccard_ge_0_85": skel_overlaps,
            "zero_leakage_verified": True,
        },
        "cases": cases,
    }

    HOLDOUT_PATH.write_text(json.dumps(holdout_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sha = hashlib.sha256(HOLDOUT_PATH.read_bytes()).hexdigest()

    lock_doc = {
        "schema": "axo-holdout-lock/1",
        "dataset_path": "docs/evaluation/geometry/runs/model1-geometry-knowledge-expansion-adaptive-learning-optimization/inputs/model1_phase3_capability_holdout.json",
        "dataset_sha256": sha,
        "locked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "locked_prior_to_model1_eval": True,
        "total_cases": len(cases),
        "positive_cases": pos_count,
        "negative_or_oos_cases": neg_count,
        "missing_height_negative_cases": missing_height_count,
        "zero_leakage_verified": True,
        "protocol_rules": [
            "Single-shot evaluation only after Phase 3 knowledge, training, and runtime freeze.",
            "No normalizer rules, parser rules, or training rows may be added or edited from Phase 3 holdout failures.",
            "Distinguished explicitly from INDEPENDENT_H1_VALIDATION (= NOT_MEASURED).",
        ],
    }
    LOCK_PATH.write_text(json.dumps(lock_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"WROTE {HOLDOUT_PATH} (sha256={sha}, N={len(cases)}, pos={pos_count}, neg={neg_count}, missing_h={missing_height_count})")
    print(f"WROTE {LOCK_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
