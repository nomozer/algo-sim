# -*- coding: utf-8 -*-
"""Offline Model 2 construction-policy pipeline (stdlib only, `ALLOW_LIVE_AI=0`, 0 external calls).

    generate   synthetic problems from structural solid families -> problems/{train,dev,test}.json (frozen, sha256)
    collect    run the planner with an ExperienceLog (arm m0 | a policy artifact) -> experience/<split>__<arm>.jsonl
    dataset    label experiences by verified bounded search (ancestors of kernel-verified solutions) -> datasets/<name>.json
    train      fit a linear / 1-hidden-layer tanh ranker with listwise softmax loss (pure Python Adam)
    evaluate   policy-guided search vs M0 on a split (first-plan expansions, tight-budget success, answer invariance)
    corrections  V1 failure attribution on a split + verified corrective groups

Data (problems, experience, datasets, models) lives under --out (default %LOCALAPPDATA%/axo-slm/model2-policy);
only manifests / reports are written into the run directory.  Re-running any step is deterministic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402

DEFAULT_OUT = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "axo-slm" / "model2-policy"
PROBLEM_SCHEMA = "construction-policy-problem/1"
DATASET_SCHEMA = "construction-policy-dataset/1"
LABEL_BUDGET = SearchBudget(max_depth=8, max_expanded_states=120, max_graph_nodes=96, max_candidate_operators=900, max_wall_clock_ms=1e9, max_memory_mb=512.0, max_plans=6)

# ---------------------------------------------------------------------------------------------
# 1. Structural solid families (labels + dimensions randomised; structure fixed per family)
# ---------------------------------------------------------------------------------------------

FAMILIES = {
    # name: (kind, base shape, lateral)
    "F1_cuboid": ("prism", "rectangle", "right"),
    "F2_square_prism": ("prism", "square", "right"),
    "F3_regular_tri_prism": ("prism", "equilateral_triangle", "regular"),
    "F4_square_pyramid_perp_edge": ("pyramid", "square", "perp"),
    "F5_rect_pyramid_perp_edge": ("pyramid", "rectangle", "perp"),
    "F6_right_tri_pyramid_perp_edge": ("pyramid", "right_triangle", "perp"),
    "F7_equilateral_pyramid_perp_edge": ("pyramid", "equilateral_triangle", "perp"),
    "F8_regular_square_pyramid": ("pyramid", "square", "regular"),
    "F9_regular_tri_pyramid": ("pyramid", "equilateral_triangle", "regular"),
}
# Split by structural family (not by state): quadrilateral bases train, mixed dev, triangle-based test.
SPLITS = {
    "train": ("F1_cuboid", "F2_square_prism", "F4_square_pyramid_perp_edge", "F5_rect_pyramid_perp_edge"),
    "dev": ("F6_right_tri_pyramid_perp_edge", "F8_regular_square_pyramid"),
    "test": ("F3_regular_tri_prism", "F7_equilateral_pyramid_perp_edge", "F9_regular_tri_pyramid"),
}
BASE_POOL = list("ABCDFJLPQRUXYZ")
APEX_POOL = ["S", "V", "W"]


def _len(v: int) -> str:
    return "a" if v == 1 else f"{v}a"


def build_solid(family: str, rng: random.Random) -> dict[str, Any]:
    kind, shape, lateral = FAMILIES[family]
    n = 3 if "triangle" in shape else 4
    base = rng.sample(BASE_POOL, n)
    roles: dict[str, str] = {b: f"base{i}" for i, b in enumerate(base)}
    prems: list[dict[str, Any]] = []
    quotes: list[str] = []

    def q(s: str) -> str:
        quotes.append(s)
        return s

    s1, s2, h = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 5)
    if shape == "rectangle" and s1 == s2:
        s2 = s1 + 1
    if kind == "prism":
        top = [b + "'" for b in base]
        roles.update({t: f"top{i}" for i, t in enumerate(top)})
        name = f"{''.join(base)}.{''.join(top)}"
        head = {"rectangle": "hình hộp chữ nhật", "square": "lăng trụ đứng", "equilateral_triangle": "lăng trụ tam giác đều"}[shape]
        solid = {"solid_name": name, "solid_type": "prism", "right": True, "base_vertices": base, "top_vertices": top, "quote": q(f"Cho {head} {name}")}
        if shape == "equilateral_triangle":
            solid["regular"] = True
        elif shape == "square":
            prems.append({"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": shape, "points": base, "quotes": [q(f"đáy {''.join(base)} là hình vuông")]})
        else:
            prems.append({"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": shape, "points": base, "quotes": [solid["quote"]]})
        prems.append({"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": _len(s1), "quotes": [q(f"{base[0]}{base[1]} = {_len(s1)}")]})
        if shape == "rectangle":
            prems.append({"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[3]], "value": _len(s2), "quotes": [q(f"{base[0]}{base[3]} = {_len(s2)}")]})
        prems.append({"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], top[0]], "value": _len(h), "quotes": [q(f"{base[0]}{top[0]} = {_len(h)}")]})
        volume_goal = {"base": base, "top_vertices": top}
    else:
        apex = rng.choice(APEX_POOL)
        roles[apex] = "apex"
        name = f"{apex}.{''.join(base)}"
        if lateral == "regular":
            head = "chóp tứ giác đều" if n == 4 else "hình chóp tam giác đều"
            solid = {"solid_name": name, "solid_type": "pyramid", "regular": True, "apex": apex, "base_vertices": base, "quote": q(f"Cho {head} {name}")}
            side = rng.randint(1, 4)
            lat = side * rng.choice([1, 2]) if n == 3 else side * rng.choice([1, 2])
            prems.append({"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": _len(side), "quotes": [q(f"cạnh đáy {_len(side)}")]})
            prems.append({"id": "p_l", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, base[0]], "value": _len(lat), "quotes": [q(f"cạnh bên {_len(lat)}")]})
        else:
            solid = {"solid_name": name, "solid_type": "pyramid", "apex": apex, "base_vertices": base, "quote": q(f"Cho hình chóp {name}")}
            if shape == "right_triangle":
                prems.append({"id": "p_ra", "role": "premise", "kind": "right_angle", "at": base[1], "points": [base[0], base[2]], "quotes": [q(f"đáy {''.join(base)} vuông tại {base[1]}")]})
                prems.append({"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": _len(s1), "quotes": [q(f"{base[0]}{base[1]} = {_len(s1)}")]})
                prems.append({"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": [base[1], base[2]], "value": _len(s2), "quotes": [q(f"{base[1]}{base[2]} = {_len(s2)}")]})
            else:
                label = {"square": "hình vuông", "rectangle": "hình chữ nhật", "equilateral_triangle": "tam giác đều"}[shape]
                prems.append({"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": shape, "points": base, "quotes": [q(f"đáy {''.join(base)} là {label}")]})
                prems.append({"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": _len(s1), "quotes": [q(f"{base[0]}{base[1]} = {_len(s1)}")]})
                if shape == "rectangle":
                    prems.append({"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[3]], "value": _len(s2), "quotes": [q(f"{base[0]}{base[3]} = {_len(s2)}")]})
            prems.append({"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [apex, base[0]], "points_b": list(base), "quotes": [q(f"{apex}{base[0]} vuông góc ({''.join(base)})")]})
            prems.append({"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, base[0]], "value": _len(h), "quotes": [q(f"{apex}{base[0]} = {_len(h)}")]})
        volume_goal = {"apex": apex, "base": base}
    return {"family": family, "solid_spec": solid, "chart_premises": prems, "problem_text": ", ".join(quotes) + ".", "roles": roles, "volume_goal": volume_goal}


def _frame(solid: dict[str, Any], cid: str, pending: list[PendingConstruction] | None = None) -> Any:
    return build_initial_frame(case_id=cid, problem_text=solid["problem_text"], solid_spec=solid["solid_spec"], chart_premises=solid["chart_premises"], pending_constructions=pending or [], length_unit="a")


def _sample_goals(solid: dict[str, Any], frame: Any, rng: random.Random, k: int) -> list[dict[str, Any]]:
    """Structurally valid goal specs (non-degenerate checks are exact, affine; NO answer is computed here)."""
    pts = {lbl: frame.points[lbl] for lbl in solid["roles"] if lbl in frame.points}
    V = sorted(pts)
    out: list[dict[str, Any]] = []

    def plane3() -> list[str] | None:
        for _ in range(20):
            tri = rng.sample(V, 3)
            if not (pts[tri[1]] - pts[tri[0]]).cross(pts[tri[2]] - pts[tri[0]]).is_zero():
                return tri
        return None

    def on_plane(p: str, tri: list[str]) -> bool:
        return E.Plane3.through(*(pts[x] for x in tri)).signed_eval(pts[p]) == 0

    def collinear(a: str, b: str, c: str) -> bool:
        return (pts[b] - pts[a]).cross(pts[c] - pts[a]).is_zero()

    gens = ["segment_length", "distance_point_plane", "distance_point_line", "distance_skew_lines", "angle_line_plane", "angle_lines", "angle_plane_plane", "polygon_area", "section_area", "solid_volume", "midpoint_distance_plane", "distance_line_plane"]
    tries = 0
    while len(out) < k and tries < 400:
        tries += 1
        g = rng.choice(gens)
        a, b, c, d = rng.sample(V, 4)
        if g == "segment_length":
            spec = {"goal_kind": g, "operands": {"a": a, "b": b}}
        elif g == "distance_point_plane":
            tri = plane3()
            if not tri or a in tri or on_plane(a, tri):
                continue
            spec = {"goal_kind": g, "operands": {"point": a, "plane": tri}}
        elif g == "distance_point_line":
            if collinear(a, b, c):
                continue
            spec = {"goal_kind": g, "operands": {"point": a, "line": [b, c]}}
        elif g in ("distance_skew_lines", "angle_lines"):
            d1, d2 = pts[b] - pts[a], pts[d] - pts[c]
            if d1.cross(d2).is_zero():
                continue
            skew = (pts[c] - pts[a]).dot(d1.cross(d2)) != 0
            if g == "distance_skew_lines" and not skew:
                continue
            spec = {"goal_kind": g, "operands": {"line1": [a, b], "line2": [c, d]}}
        elif g in ("angle_line_plane", "distance_line_plane"):
            tri = plane3()
            if not tri:
                continue
            pl = E.Plane3.through(*(pts[x] for x in tri))
            dirv = pts[b] - pts[a]
            par = pl.normal.dot(dirv) == 0
            in_pl = par and pl.signed_eval(pts[a]) == 0
            if g == "angle_line_plane" and (par or (pl.signed_eval(pts[a]) == 0 and pl.signed_eval(pts[b]) == 0)):
                continue
            if g == "distance_line_plane" and (not par or in_pl):
                continue
            spec = {"goal_kind": g, "operands": {"line": [a, b], "plane": tri}}
        elif g == "angle_plane_plane":
            t1, t2 = plane3(), plane3()
            if not t1 or not t2:
                continue
            n1 = E.Plane3.through(*(pts[x] for x in t1)).normal
            n2 = E.Plane3.through(*(pts[x] for x in t2)).normal
            if n1.cross(n2).is_zero():
                continue
            spec = {"goal_kind": g, "operands": {"plane1": t1, "plane2": t2}}
        elif g == "polygon_area":
            if collinear(a, b, c):
                continue
            spec = {"goal_kind": g, "operands": {"points": [a, b, c]}}
        elif g == "section_area":
            tri = plane3()
            if not tri:
                continue
            spec = {"goal_kind": g, "operands": {"plane": tri}}
        elif g == "solid_volume":
            spec = {"goal_kind": g, "operands": dict(solid["volume_goal"])}
        else:  # midpoint_distance_plane: pending derived point + point-plane distance
            tri = plane3()
            if not tri:
                continue
            mid = (pts[a] + pts[b]).scale("1/2")
            if E.Plane3.through(*(pts[x] for x in tri)).signed_eval(mid) == 0:
                continue
            spec = {"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": tri}, "pending": [{"req_id": "p_m", "operator_id": "op.midpoint_segment", "output_label": "M", "input_refs": {"a": a, "b": b}}]}
        out.append(spec)
    return out


def _role_fingerprint(solid: dict[str, Any], goal: dict[str, Any]) -> str:
    roles = solid["roles"]

    def r(x: Any) -> Any:
        if isinstance(x, list):
            return sorted(roles.get(v, "derived")[:4] for v in x)
        return roles.get(x, "derived")[:4]

    ops = {k: r(v) for k, v in sorted(goal["operands"].items())}
    return f"{solid['family']}|{goal['goal_kind']}|{json.dumps(ops, sort_keys=True)}|pend={len(goal.get('pending') or [])}"


def cmd_generate(args: argparse.Namespace) -> None:
    out = Path(args.out) / "problems"
    out.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {"schema_version": PROBLEM_SCHEMA, "seed": args.seed, "splits": {}}
    seen_fp: dict[str, str] = {}
    for split, fams in SPLITS.items():
        rng = random.Random(f"{args.seed}:{split}")
        problems: list[dict[str, Any]] = []
        for fam in fams:
            made, guard = 0, 0
            per_fp: Counter[str] = Counter()
            while made < args.per_family and guard < args.per_family * 20:
                guard += 1
                solid = build_solid(fam, rng)
                fr = _frame(solid, "probe")
                if fr.error_code:
                    continue
                for gi, goal in enumerate(_sample_goals(solid, fr, rng, 3)):
                    multi = split == "test" and rng.random() < 0.15
                    goals = [goal]
                    if multi:
                        extra = _sample_goals(solid, fr, rng, 1)
                        if extra and not extra[0].get("pending") and not goal.get("pending"):
                            goals.append(extra[0])
                    fp = " + ".join(_role_fingerprint(solid, g) for g in goals)
                    if per_fp[fp] >= 2:  # at most 2 label/dimension variants per structural fingerprint
                        continue
                    per_fp[fp] += 1
                    pid = f"{split}_{fam}_{made:03d}"
                    problems.append({"problem_id": pid, "split": split, "family": fam, "structural_fingerprint": fp, **{k: solid[k] for k in ("solid_spec", "chart_premises", "problem_text", "roles")}, "goal_specs": [{"goal_kind": g["goal_kind"], "operands": g["operands"], "length_unit": "a"} for g in goals], "pending": [p for g in goals for p in (g.get("pending") or [])]})
                    seen_fp.setdefault(fp, split)
                    made += 1
                    if made >= args.per_family:
                        break
        blob = json.dumps({"schema_version": PROBLEM_SCHEMA, "split": split, "problems": problems}, ensure_ascii=False, sort_keys=True, indent=1)
        (out / f"{split}.json").write_text(blob, encoding="utf-8")
        manifest["splits"][split] = {"families": list(fams), "problems": len(problems), "structural_fingerprints": len({p["structural_fingerprint"] for p in problems}), "sha256": hashlib.sha256(blob.encode("utf-8")).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(json.dumps(manifest, indent=1))


def load_problems(out: Path, split: str) -> list[dict[str, Any]]:
    return json.loads((out / "problems" / f"{split}.json").read_text(encoding="utf-8"))["problems"]


def problem_to_planner_input(p: dict[str, Any]) -> tuple[Any, tuple[GoalSpec, ...]]:
    pend = [PendingConstruction(req_id=x["req_id"], operator_id=x["operator_id"], output_label=x["output_label"], input_refs=dict(x["input_refs"]), params=dict(x.get("params") or {})) for x in p.get("pending") or []]
    fr = build_initial_frame(case_id=p["problem_id"], problem_text=p["problem_text"], solid_spec=p["solid_spec"], chart_premises=p["chart_premises"], pending_constructions=pend, length_unit="a")
    goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in p["goal_specs"])
    return fr, goals


# ---------------------------------------------------------------------------------------------
# 2. Experience collection
# ---------------------------------------------------------------------------------------------


def _load_guide(arm: str, beta: float) -> Any:
    if arm == "m0":
        return None
    return P.PolicyGuide(policy=P.load_policy_artifact(arm), beta=beta, max_call_ms=1e9)


def _collect_one(job: tuple[dict[str, Any], str, float]) -> dict[str, Any]:
    p, arm, beta = job
    fr, goals = problem_to_planner_input(p)
    log = P.ExperienceLog(max_expansions=400)
    guide = _load_guide(arm, beta)
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=goals, budget=LABEL_BUDGET, policy_guide=guide, experience=log)
    return {"schema_version": P.EXPERIENCE_SCHEMA, "problem_id": p["problem_id"], "family": p["family"], "split": p["split"], "structural_fingerprint": p["structural_fingerprint"], "arm": arm if arm == "m0" else Path(arm).stem, "status": res.status, "failure_code": res.failure_code, "expanded_states": res.telemetry["expanded_states"], "expansions": log.expansions, "solutions": log.solutions, "truncated": log.truncated}


def cmd_collect(args: argparse.Namespace) -> None:
    out = Path(args.out)
    probs = load_problems(out, args.split)
    dst = out / "experience"
    dst.mkdir(parents=True, exist_ok=True)
    tag = "m0" if args.arm == "m0" else Path(args.arm).stem
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as ex, (dst / f"{args.split}__{tag}.jsonl").open("w", encoding="utf-8") as fh:
        for rec in ex.map(_collect_one, [(p, args.arm, args.beta) for p in probs], chunksize=2):
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    print(f"collected {len(probs)} problems in {time.perf_counter() - t0:.1f}s -> {dst / f'{args.split}__{tag}.jsonl'}")


# ---------------------------------------------------------------------------------------------
# 3. Labelling (verified bounded search) + dataset build + quality / leakage audit
# ---------------------------------------------------------------------------------------------


def label_problem(recs: list[dict[str, Any]]) -> dict[str, Any]:
    """Union the search trees of every arm run on one problem; a state is USEFUL iff it is an ancestor of a
    kernel-verified solution in that union. cost_to_go is bounded-search distance, NOT a proven optimum."""
    parent: dict[str, str] = {}
    depth: dict[str, int] = {}
    groups: dict[str, dict[str, Any]] = {}
    sol_sigs: dict[str, int] = {}
    for rec in recs:
        for ex in rec["expansions"]:
            depth.setdefault(ex["state_sig"], ex["depth"])
            groups.setdefault(ex["state_sig"], ex)
            for c in ex["candidates"]:
                if c["outcome"] == "CHILD":
                    parent.setdefault(c["child_sig"], ex["state_sig"])
        for s in rec["solutions"]:
            if s["kernel_verified"]:
                sol_sigs[s["state_sig"]] = min(s["depth"], sol_sigs.get(s["state_sig"], 99))
    ctg: dict[str, int] = {}
    for s, d in sol_sigs.items():
        cur, steps, guard = s, 0, 0
        while cur is not None and guard < 64:
            ctg[cur] = min(ctg.get(cur, 99), steps)
            cur, steps, guard = parent.get(cur), steps + 1, guard + 1
    labelled = []
    for sig, ex in groups.items():
        cands = []
        for c in ex["candidates"]:
            if c["outcome"] == "NOT_EVALUATED":
                continue
            child = c.get("child_sig")
            if c["outcome"] == "INVALID":
                lab = "REJECTED_INVALID"
            elif child in ctg:
                lab = "PREFERRED_VERIFIED"
            else:
                lab = "VALID_LOWER_VALUE"
            cands.append({"action_id": c["action_id"], "operator_id": c["operator_id"], "features": c["features"], "label": lab, "invalid_code": c.get("code"), "cost_to_go": ctg.get(child) if child else None})
        labelled.append({"state_sig": sig, "depth": ex["depth"], "state_on_verified_path": sig in ctg, "candidates": cands})
    return {"verified_solutions": len(sol_sigs), "groups": labelled}


def taxonomy_for(recs: list[dict[str, Any]], lab: dict[str, Any]) -> str:
    if lab["verified_solutions"]:
        return "ELIGIBLE"
    st = recs[0]["status"]
    return {"MISSING_PRECONDITION": "D_MISSING_INPUT", "UNSUPPORTED_OPERATOR": "D_REGISTRY_OR_KERNEL_UNSUPPORTED", "CONTRADICTORY_CONSTRAINTS": "D_SOURCE_OR_CONTRADICTION", "DEGENERATE_CONSTRUCTION": "D_DEGENERATE_INPUT", "SEARCH_TIMEOUT": "D_RUNTIME_TIMEOUT", "SEARCH_RESOURCE_LIMIT": "D_BUDGET_EXHAUSTED_UNPROVEN", "NO_PLAN_FOUND_WITHIN_BUDGET": "D_BUDGET_EXHAUSTED_UNPROVEN"}.get(st, "D_" + st)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_dataset(out: Path, name: str, sources: list[str], extra_groups: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    by_prob: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for src in sources:
        for rec in _read_jsonl(out / "experience" / f"{src}.jsonl"):
            by_prob[rec["problem_id"]].append(rec)
    groups: list[dict[str, Any]] = []
    tax: Counter[str] = Counter()
    meta: dict[str, Any] = {"problems": 0, "families": set(), "fingerprints": set(), "trajectories": 0}
    for pid, recs in sorted(by_prob.items()):
        lab = label_problem(recs)
        t = taxonomy_for(recs, lab)
        tax[t] += 1
        meta["problems"] += 1
        meta["families"].add(recs[0]["family"])
        meta["fingerprints"].add(recs[0]["structural_fingerprint"])
        meta["trajectories"] += lab["verified_solutions"]
        if t != "ELIGIBLE":
            continue
        for g in lab["groups"]:
            groups.append({"problem_id": pid, "family": recs[0]["family"], "structural_fingerprint": recs[0]["structural_fingerprint"], "provenance": "deterministic_verified_search", **g})
    groups += extra_groups or []
    blob = json.dumps({"schema_version": DATASET_SCHEMA, "name": name, "feature_schema": P.POLICY_FEATURE_SCHEMA, "feature_names": list(P.FEATURE_NAMES), "operator_contract": P.operator_contract_hash(), "groups": groups}, sort_keys=True)
    dpath = out / "datasets" / f"{name}.json"
    dpath.parent.mkdir(parents=True, exist_ok=True)
    dpath.write_text(blob, encoding="utf-8")
    labels = Counter(c["label"] for g in groups for c in g["candidates"])
    rank_groups = [g for g in groups if _rankable(g)]
    stats = {
        "name": name,
        "sources": sources,
        "sha256": hashlib.sha256(blob.encode("utf-8")).hexdigest(),
        "independent_problems": meta["problems"],
        "structural_fingerprints": len(meta["fingerprints"]),
        "problem_families": sorted(meta["families"]),
        "verified_solution_states": meta["trajectories"],
        "states": len(groups),
        "rankable_states": len(rank_groups),
        "candidate_actions": sum(labels.values()),
        "label_counts": dict(labels),
        "invalid_codes": dict(Counter(c["invalid_code"] for g in groups for c in g["candidates"] if c["invalid_code"])),
        "operator_distribution": dict(Counter(c["operator_id"] for g in groups for c in g["candidates"])),
        "taxonomy_problem_counts": dict(tax),
        "goal_kind_distribution": dict(Counter(fp.split("|")[1] for fp in meta["fingerprints"])),
    }
    return stats


def _rankable(g: dict[str, Any]) -> bool:
    labs = {c["label"] for c in g["candidates"]}
    return "PREFERRED_VERIFIED" in labs and len(labs) > 1


def load_dataset(out: Path, name: str) -> dict[str, Any]:
    ds = json.loads((out / "datasets" / f"{name}.json").read_text(encoding="utf-8"))
    if ds["feature_names"] != list(P.FEATURE_NAMES) or ds["operator_contract"] != P.operator_contract_hash():
        raise SystemExit("dataset incompatible with current feature schema / operator contract")
    return ds


def validate_groups(groups: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], Counter[str]]:
    """Dataset poisoning guard: drop groups with non-finite features, wrong dims, unknown labels or unverified provenance."""
    ok, drop = [], Counter()
    for g in groups:
        if g.get("provenance") not in ("deterministic_verified_search", "verified_correction"):
            drop["UNVERIFIED_PROVENANCE"] += 1
            continue
        bad = False
        for c in g["candidates"]:
            if c["label"] not in ("PREFERRED_VERIFIED", "VALID_LOWER_VALUE", "REJECTED_INVALID"):
                drop["INVALID_TRAINING_LABEL"] += 1
                bad = True
                break
            if len(c["features"]) != P.FEATURE_DIM or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in c["features"]):
                drop["NON_FINITE_OR_WRONG_DIM_FEATURE"] += 1
                bad = True
                break
        if not bad:
            ok.append(g)
    return ok, drop


def cmd_dataset(args: argparse.Namespace) -> None:
    out = Path(args.out)
    stats = build_dataset(out, args.name, args.sources)
    print(json.dumps(stats, indent=1, ensure_ascii=False))


def cmd_audit(args: argparse.Namespace) -> None:
    """Leakage audit across named datasets: exact / structural / decision-context / shared-trajectory overlap."""
    out = Path(args.out)
    dss = {n: load_dataset(out, n) for n in args.names}
    probs = {s: load_problems(out, s) for s in SPLITS}
    report: dict[str, Any] = {"datasets": args.names, "pairs": {}}

    def ctx_hash(g: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(sorted(json.dumps([round(v, 6) for v in c["features"]]) for c in g["candidates"])).encode()).hexdigest()

    exact_text = {s: {p["problem_text"] + json.dumps(p["goal_specs"], sort_keys=True) for p in ps} for s, ps in probs.items()}
    fps = {s: {p["structural_fingerprint"] for p in ps} for s, ps in probs.items()}
    fams = {s: {p["family"] for p in ps} for s, ps in probs.items()}
    for a in SPLITS:
        for b in SPLITS:
            if a >= b:
                continue
            report["pairs"][f"{a}~{b}"] = {
                "exact_problem_duplicates": len(exact_text[a] & exact_text[b]),
                "structural_fingerprint_overlap": len(fps[a] & fps[b]),
                "family_overlap": sorted(fams[a] & fams[b]),
            }
    names = list(dss)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ha = {ctx_hash(g) for g in dss[a]["groups"] if _rankable(g)}
            hb = [ctx_hash(g) for g in dss[b]["groups"] if _rankable(g)]
            sa = {g["state_sig"] for g in dss[a]["groups"]}
            pa = {g["problem_id"] for g in dss[a]["groups"]}
            report["pairs"][f"{a}~{b}"] = {
                "identical_decision_context_rate": round(sum(1 for h in hb if h in ha) / max(1, len(hb)), 4),
                "shared_state_signatures": sum(1 for g in dss[b]["groups"] if g["state_sig"] in sa),
                "shared_problem_ids": len(pa & {g["problem_id"] for g in dss[b]["groups"]}),
            }
    report["near_duplicate_family_notes"] = [
        "F2_square_prism is a special case of F1_cuboid (both train).",
        "F4/F5 differ only by square vs rectangle base (both train).",
        "F8 (dev) and F4 (train) share a square base but differ in apex placement (regular vs perpendicular edge).",
        "Test families are triangle-based; dev F6 is the only triangle family seen before test (by V2 via corrections only).",
    ]
    report["oracle_leakage"] = "features are computed from planner state + candidate action only; no answer, oracle value, case id or label name enters FEATURE_NAMES"
    print(json.dumps(report, indent=1))
    if args.write:
        Path(args.write).write_text(json.dumps(report, indent=1), encoding="utf-8")


# ---------------------------------------------------------------------------------------------
# 4. Training (pure Python; listwise softmax over sibling candidates; Adam)
# ---------------------------------------------------------------------------------------------


def _norm_stats(groups: list[dict[str, Any]]) -> tuple[list[float], list[float]]:
    rows = [c["features"] for g in groups for c in g["candidates"]]
    mean = [statistics.fmean(col) for col in zip(*rows)]
    std = [max(1e-3, statistics.pstdev(col)) for col in zip(*rows)]
    return mean, std


def _init(arch: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    d, h = P.FEATURE_DIM, arch["hidden"]
    if h == 0:
        return {"w": [0.0] * d, "b": 0.0}
    s = 1.0 / math.sqrt(d)
    return {"W1": [[rng.uniform(-s, s) for _ in range(d)] for _ in range(h)], "b1": [0.0] * h, "w2": [rng.uniform(-0.5, 0.5) for _ in range(h)], "b2": 0.0}


def _flat(w: dict[str, Any]) -> list[float]:
    out: list[float] = []
    for k in sorted(w):
        v = w[k]
        if isinstance(v, list):
            for r in v:
                out.extend(r if isinstance(r, list) else [r])
        else:
            out.append(v)
    return out


def _unflat(template: dict[str, Any], flat: list[float]) -> dict[str, Any]:
    it = iter(flat)
    out: dict[str, Any] = {}
    for k in sorted(template):
        v = template[k]
        if isinstance(v, list):
            out[k] = [[next(it) for _ in r] for r in v] if v and isinstance(v[0], list) else [next(it) for _ in v]
        else:
            out[k] = next(it)
    return out


def _group_grad(arch: dict[str, Any], w: dict[str, Any], xs: list[list[float]], ys: list[float]) -> tuple[float, dict[str, Any]]:
    """Listwise softmax cross-entropy with target distribution ys (sums to 1); returns loss + gradient."""
    h_n = arch["hidden"]
    if h_n == 0:
        s = [w["b"] + sum(a * b for a, b in zip(w["w"], x)) for x in xs]
    else:
        hs = [[math.tanh(b + sum(a * xi for a, xi in zip(row, x))) for row, b in zip(w["W1"], w["b1"])] for x in xs]
        s = [w["b2"] + sum(a * hj for a, hj in zip(w["w2"], h)) for h in hs]
    mx = max(s)
    ex = [math.exp(v - mx) for v in s]
    z = sum(ex)
    p = [e / z for e in ex]
    loss = -sum(y * math.log(max(pi, 1e-12)) for y, pi in zip(ys, p))
    ds = [pi - y for pi, y in zip(p, ys)]
    if h_n == 0:
        gw = [sum(d * x[i] for d, x in zip(ds, xs)) for i in range(P.FEATURE_DIM)]
        return loss, {"w": gw, "b": sum(ds)}
    g = {"W1": [[0.0] * P.FEATURE_DIM for _ in range(h_n)], "b1": [0.0] * h_n, "w2": [0.0] * h_n, "b2": sum(ds)}
    for d, h, x in zip(ds, hs, xs):
        if d == 0:
            continue
        for j in range(h_n):
            g["w2"][j] += d * h[j]
            dh = d * w["w2"][j] * (1 - h[j] * h[j])
            g["b1"][j] += dh
            row = g["W1"][j]
            for i, xi in enumerate(x):
                if xi:
                    row[i] += dh * xi
    return loss, g


def _target(g: dict[str, Any], ctg_temp: float) -> list[float]:
    """ctg_temp=0: uniform over PREFERRED_VERIFIED (V1 objective). >0: weight exp(-temp*(ctg-min ctg)) —
    prefers the shortest verified continuation found by the bounded search (not a proven optimum)."""
    cs = g["candidates"]
    pref = [c.get("cost_to_go") if c["label"] == "PREFERRED_VERIFIED" else None for c in cs]
    if ctg_temp <= 0 or not any(p is not None for p in pref):
        return [1.0 if p is not None else 0.0 for p in pref]
    mn = min(p for p in pref if p is not None)
    return [math.exp(-ctg_temp * (p - mn)) if p is not None else 0.0 for p in pref]


def _prep(groups: list[dict[str, Any]], mean: list[float], std: list[float], ctg_temp: float = 0.0) -> list[tuple[list[list[float]], list[float]]]:
    out = []
    for g in groups:
        if not _rankable(g):
            continue
        xs = [[(v - m) / s for v, m, s in zip(c["features"], mean, std)] for c in g["candidates"]]
        pref = _target(g, ctg_temp)
        tot = sum(pref)
        out.append((xs, [v / tot for v in pref]))
    return out


def train_model(groups: list[dict[str, Any]], *, hidden: int, lr: float, epochs: int, l2: float, seed: int, ctg_temp: float = 0.0) -> tuple[dict[str, Any], list[dict[str, float]]]:
    rng = random.Random(seed)
    arch = {"type": "linear" if hidden == 0 else "mlp_tanh", "hidden": hidden}
    mean, std = _norm_stats(groups)
    data = _prep(groups, mean, std, ctg_temp)
    w = _init(arch, rng)
    theta = _flat(w)
    m1, m2 = [0.0] * len(theta), [0.0] * len(theta)
    step, curve = 0, []
    for ep in range(epochs):
        rng.shuffle(data)
        tot = 0.0
        for xs, ys in data:
            loss, g = _group_grad(arch, _unflat(w, theta), xs, ys)
            tot += loss
            gf = _flat(g)
            step += 1
            for i, gi in enumerate(gf):
                gi += l2 * theta[i]
                m1[i] = 0.9 * m1[i] + 0.1 * gi
                m2[i] = 0.999 * m2[i] + 0.001 * gi * gi
                theta[i] -= lr * (m1[i] / (1 - 0.9 ** step)) / (math.sqrt(m2[i] / (1 - 0.999 ** step)) + 1e-8)
        curve.append({"epoch": ep + 1, "train_loss": round(tot / max(1, len(data)), 6)})
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA,
        "feature_names": list(P.FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash(),
        "architecture": arch,
        "normalization": {"mean": mean, "std": std},
        "weights": _unflat(w, theta),
    }
    art["parameter_count"] = len(theta)
    return art, curve


def rank_metrics(art: dict[str, Any] | None, groups: list[dict[str, Any]]) -> dict[str, Any]:
    """Isolated policy metrics on labelled states (art=None ⇒ M0 generation order, the deterministic baseline)."""
    pol = P.ConstructionPolicy(artifact=art, file_sha256="") if art is not None else None
    n = top1 = top2 = inv_top = inv_groups = short = 0
    loss = 0.0
    for g in groups:
        if not _rankable(g):
            continue
        cs = g["candidates"]
        scores = pol.score([c["features"] for c in cs]) if pol else [-i for i in range(len(cs))]
        order = sorted(range(len(cs)), key=lambda i: -scores[i])
        n += 1
        top1 += cs[order[0]]["label"] == "PREFERRED_VERIFIED"
        mn = min(c["cost_to_go"] for c in cs if c["label"] == "PREFERRED_VERIFIED")
        short += cs[order[0]]["label"] == "PREFERRED_VERIFIED" and cs[order[0]]["cost_to_go"] == mn
        top2 += any(cs[i]["label"] == "PREFERRED_VERIFIED" for i in order[:2])
        if any(c["label"] == "REJECTED_INVALID" for c in cs):
            inv_groups += 1
            inv_top += cs[order[0]]["label"] == "REJECTED_INVALID"
        mx = max(scores)
        z = sum(math.exp(s - mx) for s in scores)
        pref = [i for i, c in enumerate(cs) if c["label"] == "PREFERRED_VERIFIED"]
        loss += -sum(math.log(max(math.exp(scores[i] - mx) / z, 1e-12)) for i in pref) / len(pref)
    return {"rankable_states": n, "top1_useful": top1, "top1_useful_rate": round(top1 / max(1, n), 4), "top1_shortest_verified": short, "top1_shortest_verified_rate": round(short / max(1, n), 4), "top2_useful_recall": round(top2 / max(1, n), 4), "states_with_invalid_candidates": inv_groups, "invalid_ranked_first": inv_top, "listwise_loss": round(loss / max(1, n), 5)}


def finalize_artifact(art: dict[str, Any], *, model_id: str, version: str, parent: str | None, dataset_sha: str, config: dict[str, Any]) -> dict[str, Any]:
    art = {**art, "model_id": model_id, "model_version": version, "parent_model": parent, "training_dataset_sha256": dataset_sha, "training_config": config}
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    return art


def cmd_train(args: argparse.Namespace) -> None:
    out = Path(args.out)
    ds = load_dataset(out, args.dataset)
    groups, dropped = validate_groups(ds["groups"])
    val = load_dataset(out, args.val)["groups"] if args.val else []
    ds_sha = hashlib.sha256((out / "datasets" / f"{args.dataset}.json").read_bytes()).hexdigest()
    results = []
    best = None
    for hidden in args.hidden:
        for lr in args.lr:
            t0 = time.perf_counter()
            art, curve = train_model(groups, hidden=hidden, lr=lr, epochs=args.epochs, l2=args.l2, seed=args.seed, ctg_temp=args.ctg_temp)
            secs = round(time.perf_counter() - t0, 2)
            init_art, _ = train_model(groups, hidden=hidden, lr=lr, epochs=0, l2=args.l2, seed=args.seed)
            row = {"hidden": hidden, "lr": lr, "parameter_count": art["parameter_count"], "train_seconds": secs, "curve": curve, "train_metrics": rank_metrics(art, groups), "val_metrics": rank_metrics(art, val) if val else None, "untrained_val_metrics": rank_metrics(init_art, val) if val else None}
            results.append(row)
            key = row["val_metrics"]["listwise_loss"] if val else curve[-1]["train_loss"]
            if best is None or key < best[0]:
                best = (key, art, row)
            print(f"hidden={hidden} lr={lr} params={art['parameter_count']} {secs}s train={row['train_metrics']['top1_useful_rate']} val={row['val_metrics'] and row['val_metrics']['top1_useful_rate']} val_loss={row['val_metrics'] and row['val_metrics']['listwise_loss']}")
    _, art, row = best
    cfg = {"hidden": row["hidden"], "lr": row["lr"], "epochs": args.epochs, "l2": args.l2, "seed": args.seed, "ctg_temp": args.ctg_temp, "loss": "listwise_softmax_cross_entropy(target=uniform over PREFERRED_VERIFIED)" if args.ctg_temp <= 0 else f"listwise_softmax_cross_entropy(target∝exp(-{args.ctg_temp}·(cost_to_go-min)) over PREFERRED_VERIFIED)", "optimizer": "Adam(0.9,0.999,1e-8)", "selection": "min validation listwise loss" if val else "min train loss"}
    final = finalize_artifact(art, model_id="axo-construction-policy", version=args.version, parent=args.parent, dataset_sha=ds_sha, config=cfg)
    mdir = out / "models"
    mdir.mkdir(parents=True, exist_ok=True)
    mpath = mdir / f"{args.version}.json"
    if mpath.exists() and not args.overwrite:
        raise SystemExit(f"{mpath} exists; refusing to overwrite a registered version")
    blob = json.dumps(final, sort_keys=True).encode("utf-8")
    mpath.write_bytes(blob)
    report = {"model_path": str(mpath), "file_sha256": hashlib.sha256(blob).hexdigest(), "file_bytes": len(blob), "weights_sha256": final["weights_sha256"], "parameter_count": final["parameter_count"], "dataset": args.dataset, "dataset_sha256": ds_sha, "validation_dataset": args.val, "dropped_groups": dict(dropped), "grid": results, "selected": cfg}
    (mdir / f"{args.version}.training_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("model_path", "file_sha256", "file_bytes", "parameter_count", "selected")}, indent=1))


# ---------------------------------------------------------------------------------------------
# 5. Guided-search evaluation
# ---------------------------------------------------------------------------------------------

TIGHT_BUDGETS = (2, 3, 4, 6, 8, 12)


def _eval_one(job: tuple[dict[str, Any], str, float]) -> dict[str, Any]:
    p, arm, beta = job
    fr, goals = problem_to_planner_input(p)
    dp = DynamicConstructionPlanner(mode="v2")
    row: dict[str, Any] = {"problem_id": p["problem_id"], "family": p["family"], "fingerprint": p["structural_fingerprint"], "goal_kinds": [g.goal_kind for g in goals]}
    guide = _load_guide(arm, beta)
    first = dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1, max_expanded_states=120, max_wall_clock_ms=1e9), policy_guide=guide)
    row.update({"status": first.status, "first_plan_expansions": first.telemetry["expanded_states"] if first.status == "GOAL_VERIFIED" else None, "answers": dict(first.best_plan.answers) if first.best_plan else None, "plan_steps": len(first.best_plan.presentation_graph.steps) if first.best_plan else None, "aux": first.best_plan.to_summary_dict()["auxiliary_count"] if first.best_plan else None, "l0_l4": first.best_plan.verification_report.passed if first.best_plan else None, "fallback": (first.telemetry.get("policy_guidance") or {}).get("fallback_reason")})
    row["tight"] = {}
    for b in TIGHT_BUDGETS:
        g2 = _load_guide(arm, beta)
        r = dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1, max_expanded_states=b, max_wall_clock_ms=1e9), policy_guide=g2)
        row["tight"][str(b)] = r.status == "GOAL_VERIFIED"
    g3 = _load_guide(arm, beta)
    t0 = time.perf_counter()
    full = P.plan_with_policy_fallback(dp, policy_guide=g3, frame=fr, goal_specs=goals, budget=SearchBudget(max_wall_clock_ms=1e9))
    fb = full.telemetry.get("policy_fallback")
    row.update({"full_status": full.status, "full_status_raw_policy": fb["guided_status"] if fb else full.status, "full_fallback_used": bool(fb), "full_ms": round((time.perf_counter() - t0) * 1000, 2), "full_expansions": full.telemetry["expanded_states"] + (fb["guided_expanded_states"] if fb else 0), "full_plans": len(full.plans), "full_answers": dict(full.best_plan.answers) if full.best_plan else None, "policy_ms_total": (full.telemetry.get("policy_guidance") or (fb or {}).get("guide") or {}).get("policy_ms_total")})
    return row


def run_eval(out: Path, split: str, arm: str, beta: float, workers: int) -> list[dict[str, Any]]:
    probs = load_problems(out, split)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_eval_one, [(p, arm, beta) for p in probs], chunksize=2))


def summarize(rows: list[dict[str, Any]], base: list[dict[str, Any]] | None) -> dict[str, Any]:
    solved = [r for r in rows if r["status"] == "GOAL_VERIFIED"]
    s: dict[str, Any] = {
        "problems": len(rows),
        "first_plan_solved": len(solved),
        "first_plan_expansions_total": sum(r["first_plan_expansions"] for r in solved),
        "first_plan_expansions_mean": round(statistics.fmean(r["first_plan_expansions"] for r in solved), 3) if solved else None,
        "tight_budget_solved": {b: sum(1 for r in rows if r["tight"][str(b)]) for b in map(str, TIGHT_BUDGETS)},
        "full_budget_solved": sum(1 for r in rows if r["full_status"] == "GOAL_VERIFIED"),
        "full_budget_solved_raw_policy_no_fallback": sum(1 for r in rows if r.get("full_status_raw_policy", r["full_status"]) == "GOAL_VERIFIED"),
        "full_budget_deterministic_fallbacks": sum(1 for r in rows if r.get("full_fallback_used")),
        "full_ms_p50": _pct([r["full_ms"] for r in rows], 50),
        "full_ms_p95": _pct([r["full_ms"] for r in rows], 95),
        "full_plans_total": sum(r["full_plans"] for r in rows),
        "full_expansions_total": sum(r["full_expansions"] for r in rows),
        "plan_steps_mean": round(statistics.fmean(r["plan_steps"] for r in solved), 3) if solved else None,
        "aux_mean": round(statistics.fmean(r["aux"] for r in solved), 3) if solved else None,
        "l0_l4_all": all(r["l0_l4"] for r in solved),
        "fallback_count": sum(1 for r in rows if r["fallback"]),
    }
    if base is not None:
        bmap = {r["problem_id"]: r for r in base}
        diffs, wins, ties, losses, wrong, lost, lost_full, lost_raw = [], 0, 0, 0, 0, 0, 0, 0
        for r in rows:
            b = bmap[r["problem_id"]]
            if r["status"] == "GOAL_VERIFIED" and b["status"] == "GOAL_VERIFIED":
                d = r["first_plan_expansions"] - b["first_plan_expansions"]
                diffs.append(d)
                wins += d < 0
                ties += d == 0
                losses += d > 0
            if b["status"] == "GOAL_VERIFIED" and r["status"] != "GOAL_VERIFIED":
                lost += 1
            if b["full_status"] == "GOAL_VERIFIED" and r["full_status"] != "GOAL_VERIFIED":
                lost_full += 1
            if b["full_status"] == "GOAL_VERIFIED" and r.get("full_status_raw_policy", r["full_status"]) != "GOAL_VERIFIED":
                lost_raw += 1
            for k in ("answers", "full_answers"):
                if r[k] and b[k] and r[k] != b[k]:
                    from evaluate_independent_construction_v2 import same_value_v2  # noqa: E402

                    if not all(same_value_v2(str(r[k][q]), str(b[k].get(q))) for q in r[k]):
                        wrong += 1
        s["paired_vs_baseline"] = {"paired_problems": len(diffs), "wins_fewer_expansions": wins, "ties": ties, "losses_more_expansions": losses, "mean_expansion_delta": round(statistics.fmean(diffs), 3) if diffs else None, "bootstrap95_mean_delta": _bootstrap(diffs), "baseline_solved_but_arm_failed": lost, "baseline_full_solved_but_arm_full_failed": lost_full, "baseline_full_solved_but_raw_policy_failed": lost_raw, "answer_mismatch_vs_baseline": wrong}
    return s


def _pct(vals: list[float], p: float) -> float:
    s = sorted(vals)
    return round(s[min(len(s) - 1, max(0, int(round(p / 100 * (len(s) - 1)))))], 2) if s else 0.0


def _bootstrap(xs: list[float], n: int = 2000) -> list[float] | None:
    if not xs:
        return None
    rng = random.Random(7)
    ms = sorted(statistics.fmean(rng.choices(xs, k=len(xs))) for _ in range(n))
    return [round(ms[int(0.025 * n)], 3), round(ms[int(0.975 * n)], 3)]


def cmd_evaluate(args: argparse.Namespace) -> None:
    out = Path(args.out)
    edir = out / "eval"
    edir.mkdir(parents=True, exist_ok=True)
    tag = "m0" if args.arm == "m0" else f"{Path(args.arm).stem}_b{args.beta}"
    rows = run_eval(out, args.split, args.arm, args.beta, args.workers)
    (edir / f"{args.split}__{tag}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    base_path = edir / f"{args.split}__m0.json"
    base = json.loads(base_path.read_text(encoding="utf-8")) if base_path.exists() and args.arm != "m0" else None
    print(json.dumps(summarize(rows, base), indent=1))


# ---------------------------------------------------------------------------------------------
# 6. V1 failure attribution + verified corrections
# ---------------------------------------------------------------------------------------------


def cmd_corrections(args: argparse.Namespace) -> None:
    """Replay the dev split under the policy, attribute failures, and emit verified corrective groups.

    Labels come from the union of the M0 and policy search trees (both kernel-verified); a decision is a
    correction target iff the policy's top-ranked action is not PREFERRED_VERIFIED while a verified
    alternative exists in the same state."""
    out = Path(args.out)
    pol = P.load_policy_artifact(args.model)
    by_prob: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for src in args.sources:
        for rec in _read_jsonl(out / "experience" / f"{src}.jsonl"):
            by_prob[rec["problem_id"]].append(rec)
    eval_rows = {r["problem_id"]: r for r in json.loads((out / "eval" / f"{args.split}__{args.eval_tag}.json").read_text(encoding="utf-8"))}
    base_rows = {r["problem_id"]: r for r in json.loads((out / "eval" / f"{args.split}__m0.json").read_text(encoding="utf-8"))}
    taxonomy: Counter[str] = Counter()
    corr_groups: list[dict[str, Any]] = []
    no_corr = 0
    per_problem = []
    for pid, recs in sorted(by_prob.items()):
        lab = label_problem(recs)
        t = taxonomy_for(recs, lab)
        er, br = eval_rows.get(pid), base_rows.get(pid)
        prob_fail = []
        if er and br:
            if br["status"] == "GOAL_VERIFIED" and er["status"] != "GOAL_VERIFIED":
                prob_fail.append("GOAL_NOT_REACHED_UNDER_POLICY")
            elif er["first_plan_expansions"] and br["first_plan_expansions"] and er["first_plan_expansions"] > br["first_plan_expansions"]:
                prob_fail.append("EXCESSIVE_SEARCH_EXPANSION")
            if any(br["tight"][b] and not er["tight"][b] for b in er["tight"]):
                prob_fail.append("TIGHT_BUDGET_REGRESSION")
            if er.get("fallback"):
                prob_fail.append("POLICY_FALLBACK:" + er["fallback"])
            if er["aux"] is not None and br["aux"] is not None and er["aux"] > br["aux"]:
                prob_fail.append("UNNECESSARY_AUXILIARY_CONSTRUCTION")
        if t != "ELIGIBLE":
            taxonomy[t] += 1
            per_problem.append({"problem_id": pid, "class": t, "attributable_to_model2": False, "signals": prob_fail})
            continue
        n_mis = 0
        for g in lab["groups"]:
            cs = g["candidates"]
            if len(cs) < 2 or not any(c["label"] == "PREFERRED_VERIFIED" for c in cs):
                continue
            sc = pol.score([c["features"] for c in cs])
            top = max(range(len(cs)), key=lambda i: sc[i])
            lab_top = cs[top]["label"]
            best_ctg = min(c["cost_to_go"] for c in cs if c["label"] == "PREFERRED_VERIFIED")
            if lab_top == "PREFERRED_VERIFIED" and cs[top]["cost_to_go"] <= best_ctg:
                continue
            n_mis += 1
            taxonomy["A_INVALID_ACTION_RANKED_FIRST" if lab_top == "REJECTED_INVALID" else "B_VALID_BUT_UNHELPFUL_RANKED_FIRST" if lab_top == "VALID_LOWER_VALUE" else "B_VERIFIED_DETOUR_RANKED_FIRST"] += 1
            fixed = [
                {**c, "label": "VALID_LOWER_VALUE", "relabel_reason": "LONGER_VERIFIED_CONTINUATION"} if c["label"] == "PREFERRED_VERIFIED" and c["cost_to_go"] > best_ctg else c
                for c in cs
            ]
            corr_groups.append({"problem_id": pid, "family": recs[0]["family"], "structural_fingerprint": recs[0]["structural_fingerprint"], "provenance": "verified_correction", "correction_of": pol.model_id, "rejected_policy_action": cs[top]["action_id"], "verified_alternatives": [c["action_id"] for c in fixed if c["label"] == "PREFERRED_VERIFIED"], "verifier_receipt": "kernel-verified solution state reachable from every PREFERRED_VERIFIED child (label_problem union tree); shortest bounded-search continuation kept as preferred", **{**g, "candidates": fixed}})
        if n_mis == 0 and prob_fail:
            no_corr += 1
        per_problem.append({"problem_id": pid, "class": "ELIGIBLE", "misranked_states": n_mis, "signals": prob_fail, "attributable_to_model2": bool(n_mis)})
    dst = out / "datasets" / f"{args.name}.json"
    blob = json.dumps({"schema_version": DATASET_SCHEMA, "name": args.name, "feature_schema": P.POLICY_FEATURE_SCHEMA, "feature_names": list(P.FEATURE_NAMES), "operator_contract": P.operator_contract_hash(), "groups": corr_groups}, sort_keys=True)
    dst.write_text(blob, encoding="utf-8")
    rep = {"model": pol.model_id, "split": args.split, "sources": args.sources, "correction_dataset": args.name, "correction_dataset_sha256": hashlib.sha256(blob.encode()).hexdigest(), "verified_corrective_states": len(corr_groups), "problems_with_failure_signal_but_NO_VERIFIED_CORRECTION": no_corr, "taxonomy": dict(taxonomy), "signal_counts": dict(Counter(s.split(":")[0] for r in per_problem for s in r["signals"])), "per_problem": per_problem}
    (out / "eval" / f"{args.split}__failure_analysis__{Path(args.model).stem}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "per_problem"}, indent=1))


def cmd_merge(args: argparse.Namespace) -> None:
    out = Path(args.out)
    groups = []
    for n in args.parts:
        groups += load_dataset(out, n)["groups"]
    blob = json.dumps({"schema_version": DATASET_SCHEMA, "name": args.name, "parts": args.parts, "feature_schema": P.POLICY_FEATURE_SCHEMA, "feature_names": list(P.FEATURE_NAMES), "operator_contract": P.operator_contract_hash(), "groups": groups}, sort_keys=True)
    (out / "datasets" / f"{args.name}.json").write_text(blob, encoding="utf-8")
    print(json.dumps({"name": args.name, "parts": args.parts, "groups": len(groups), "rankable": sum(1 for g in groups if _rankable(g)), "sha256": hashlib.sha256(blob.encode()).hexdigest()}, indent=1))


def cmd_isolated(args: argparse.Namespace) -> None:
    """Isolated policy capability (no search, no fallback) on labelled states; M0 = planner generation order."""
    out = Path(args.out)
    rep: dict[str, Any] = {}
    for ds in args.datasets:
        groups = load_dataset(out, ds)["groups"]
        rep[ds] = {"M0_generation_order": rank_metrics(None, groups)}
        for m in args.models:
            rep[ds][Path(m).stem] = rank_metrics(P.load_policy_artifact(m).artifact, groups)
    print(json.dumps(rep, indent=1))
    if args.write:
        Path(args.write).write_text(json.dumps(rep, indent=1), encoding="utf-8")


def cmd_adversarial(args: argparse.Namespace) -> None:
    """Task E fixture: negate a trained policy's weights ⇒ a model that systematically prefers wrong actions."""
    src = P.load_policy_artifact(args.model).artifact
    art = {k: copy for k, copy in src.items() if k not in ("weights_sha256", "model_id", "model_version", "parent_model", "training_dataset_sha256", "training_config")}
    w = dict(src["weights"])
    if "w" in w:
        w["w"], w["b"] = [-x for x in w["w"]], -w["b"]
    else:
        w["w2"], w["b2"] = [-x for x in w["w2"]], -w["b2"]
    art["weights"] = w
    final = finalize_artifact(art, model_id="axo-construction-policy-ADVERSARIAL", version=f"{src['model_version']}_negated", parent=src["model_version"], dataset_sha=src["training_dataset_sha256"], config={"fixture": "negated weights for recovery testing; never a product candidate"})
    Path(args.write).write_text(json.dumps(final, sort_keys=True), encoding="utf-8")
    print(args.write)


def cmd_report(args: argparse.Namespace) -> None:
    """Write run-directory evidence JSON from measured artifacts under --out (no hand-copied numbers)."""
    out, run = Path(args.out), Path(args.run_dir)
    ev = out / "eval"

    def j(p: Path) -> Any:
        return json.loads(p.read_text(encoding="utf-8"))

    def sha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def w(name: str, obj: Any) -> None:
        txt = json.dumps(obj, indent=1, ensure_ascii=False)
        for raw in (str(out.resolve()), str(out)):  # never publish the local user path
            txt = txt.replace(json.dumps(raw)[1:-1], "%LOCALAPPDATA%/axo-slm/model2-policy")
        (run / name).write_text(txt + "\n", encoding="utf-8")

    common = {"measurement_class": "INTERNAL_PROSPECTIVE", "external_ai_calls": 0, "allow_live_ai": "0", "generator": "backend/scripts/construction_policy_pipeline.py", "data_root": "%LOCALAPPDATA%/axo-slm/model2-policy (outside git)"}
    stats = {n: build_dataset_stats(out, n) for n in ("train_v1", "dev_v1", "test_labels")}
    w("VERIFIED_TRAINING_DATASET_MANIFEST.json", {**common, "schema_version": "verified-training-dataset-manifest/1", "problems_manifest": j(out / "problems" / "MANIFEST.json"), "label_budget": LABEL_BUDGET.to_dict(), "label_rule": "PREFERRED_VERIFIED iff child is an ancestor of an L0–L4 kernel-verified solution state in the (union) bounded search tree; cost_to_go = bounded-search distance, not a proven optimum", "datasets": stats, "merged": {n: {"sha256": sha(out / "datasets" / f"{n}.json")} for n in ("train_v2", "train_v2_datactl")}})
    w("DATASET_LEAKAGE_AND_QUALITY_AUDIT.json", {**common, **j(ev / "leakage_audit.json"), "shared_state_signature_note": "PlannerSearchState.canonical_state_signature hashes affine chart coordinates only; the engine charts every tetrahedron/prism in the same affine frame and puts the shape in the Gram metric, so different families can share signatures without sharing a problem. Features are metric-blind as well.", "quality": {n: {k: s[k] for k in ("independent_problems", "structural_fingerprints", "states", "rankable_states", "candidate_actions", "label_counts", "taxonomy_problem_counts")} for n, s in stats.items()}})
    reg = []
    for v in ("v1", "v2", "v2_ctg", "v2_datactl", "v2_negated"):
        mp = out / "models" / f"{v}.json"
        art = j(mp)
        tr = out / "models" / f"{v}.training_report.json"
        reg.append({"model_id": art["model_id"], "model_version": art["model_version"], "parent_model": art.get("parent_model"), "architecture": art["architecture"], "architecture_hash": hashlib.sha256(json.dumps(art["architecture"], sort_keys=True).encode()).hexdigest()[:16], "parameter_count": art.get("parameter_count"), "weights_sha256": art["weights_sha256"], "file_sha256": sha(mp), "file_bytes": mp.stat().st_size, "path": f"models/{v}.json", "training_dataset_sha256": art["training_dataset_sha256"], "feature_schema": art["feature_schema"], "operator_contract": art["operator_contract"], "training_config": art["training_config"], "training_report": j(tr) if tr.exists() else None})
    for name, ver in (("MODEL2_V1_TRAINING_REPORT.json", "v1"), ("MODEL2_V2_TRAINING_REPORT.json", "v2")):
        r = next(x for x in reg if x["model_version"] == ver)
        extra = {"ablations": [x for x in reg if x["model_version"] in ("v2_ctg", "v2_datactl")]} if ver == "v2" else {}
        w(name, {**common, **{k: r[k] for k in r if k != "training_report"}, "training_report": r["training_report"], "isolated_metrics": {ds: {m: v[m] for m in ("M0_generation_order", ver) if m in v} for ds, v in j(ev / "isolated.json").items()}, **extra})
    fa = j(ev / "dev__failure_analysis__v1.json")
    w("MODEL2_V1_FAILURE_ANALYSIS.json", {**common, **fa})
    cpath = out / "datasets" / "corrections_v1.json"
    cg = j(cpath)["groups"]
    w("VERIFIED_CORRECTION_DATASET_MANIFEST.json", {**common, "name": "corrections_v1", "sha256": sha(cpath), "source_split": "dev", "corrected_model": fa["model"], "verified_corrective_states": len(cg), "problems": len({g["problem_id"] for g in cg}), "families": sorted({g["family"] for g in cg}), "correction_classes": fa["taxonomy"], "no_verified_correction_problems": fa["problems_with_failure_signal_but_NO_VERIFIED_CORRECTION"], "relabelled_longer_continuations": sum(1 for g in cg for c in g["candidates"] if c.get("relabel_reason")), "provenance": "verified_correction (labels from union of M0 + V1 bounded search trees; every PREFERRED child reaches a kernel-verified solution)", "frozen_test_used": False})
    arms = ("m0", "v1", "v2", "v2_ctg", "v2_datactl", "v2_negated")
    summ = {s: {a: j(ev / f"summary_{s}_{a}.json") for a in arms if (ev / f"summary_{s}_{a}.json").exists()} for s in ("dev", "test")}
    exposed = {a: {k: v["summary"] for k, v in j(ev / f"exposed_{a}.json")["suites"].items()} for a in ("m0", "v1", "v2") if (ev / f"exposed_{a}.json").exists()}
    w("ERROR_DRIVEN_LEARNING_COMPARISON.json", {**common, "question": "Does training on verified corrections of V1's own dev failures improve unseen-family search over V1 and M0?", "dev_in_sample_for_v2": True, "test_split": "frozen prospective, triangle-based families never trained on", "guided_search": {s: {a: summ[s][a] for a in ("m0", "v1", "v2", "v2_datactl") if a in summ[s]} for s in summ}, "isolated": j(ev / "isolated.json"), "catastrophic_forgetting_check": {"exposed_suites": exposed, "train_family_note": "exposed /1, /2, prospective_s2 pass counts are the regression set"}})
    w("DYNAMIC_MULTISTEP_PLANNING_BENCHMARK.json", {**common, "tasks": {"A_next_action_isolated": "isolated.json top1/top2 on labelled states", "C_invalid_action": "invalid_ranked_first (isolated) + kernel rejection (search)", "D_multistep_completion": "first_plan_solved / full_budget_solved", "E_recovery_from_wrong_actions": "arm v2_negated (negated V2 weights) with deterministic fallback", "F_unseen_families": "test split", "G_auxiliary_efficiency": "aux_mean / plan_steps_mean", "H_search_budget": "first_plan_expansions + tight_budget_solved", "I_fallback": "full_budget_deterministic_fallbacks + raw_policy counts"}, "arms_not_run_in_search": {"M5_feature_ranker": "NOT_APPLICABLE — interface ranks finished plans / presentation steps (model2_advisor.PedagogicalFeatureRankerAdvisor); no search-time candidate interface", "Needle3_cactus": "NOT_RUN_IN_SEARCH — same presentation-step interface; measured 311.6 ms warm per decision (MODEL2_FAIR_COMPARISON.json) × mean 2.5–3 decisions/plan + 1 per expansion would dominate latency", "Needle3_finetuned": "NOT_RUN — NEEDLE3_TRAINING_FEASIBILITY = UNSUPPORTED_OR_NOT_VERIFIED"}, "guided_search": summ, "exposed_suites": exposed, "beta": 0.5})
    w("MODEL2_VERSION_REGISTRY.json", {"schema_version": "model2-version-registry/1", "promotion_status": {"v1": "SUPERSEDED_BY_V2", "v2": args.v2_status, "v2_ctg": "ABLATION_NOT_A_CANDIDATE", "v2_datactl": "ABLATION_NOT_A_CANDIDATE", "v2_negated": "TEST_FIXTURE_NEVER_A_CANDIDATE"}, "rollback": "unset AXO_MODEL2_POLICY_PATH / set AXO_MODEL2_ADVISOR_MODE=off (deterministic planner); V1 artifact retained, never overwritten", "reproduction": ["construction_policy_pipeline.py generate --seed 20261126 --per-family 40", "collect --split train|dev|test", "dataset --name train_v1 --sources train__m0 (dev_v1, test_labels likewise)", "train --dataset train_v1 --val dev_v1 --version v1", "evaluate --split dev --arm models/v1.json --beta 0.5 ; collect --split dev --arm models/v1.json --beta 0.5", "corrections --split dev --model models/v1.json --eval-tag v1_b0.5 --sources dev__m0 dev__v1 --name corrections_v1", "merge --name train_v2 --parts train_v1 corrections_v1", "train --dataset train_v2 --version v2 --parent v1 --hidden 0 --lr 0.003"], "models": reg})
    print("wrote reports to", run)


def _peak_rss_mb() -> float | None:
    if os.name != "nt":
        import resource

        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        return None
    return round(c.PeakWorkingSetSize / 2**20, 1)


def cmd_perf(args: argparse.Namespace) -> None:
    """Single-process latency/resource measurement (run on an otherwise idle machine)."""
    import app.simulation.construction.planner as PL

    out = Path(args.out)
    probs = load_problems(out, args.split)
    inputs = [problem_to_planner_input(p) for p in probs]
    dp = DynamicConstructionPlanner(mode="v2")
    t0 = time.perf_counter()
    pol = P.load_policy_artifact(args.model)
    load_ms = round((time.perf_counter() - t0) * 1000, 3)
    rss0 = _peak_rss_mb()
    rep: dict[str, Any] = {"split": args.split, "problems": len(inputs), "model": pol.model_id, "artifact_load_ms": load_ms, "peak_rss_mb_before_runs": rss0, "runs": {}}
    for label, budget in (("product_default_budget", SearchBudget()), ("first_plan", SearchBudget(max_plans=1, max_expanded_states=120, max_wall_clock_ms=1e9))):
        for arm in ("m0", "policy"):
            lat, calls, pms, exp, fb = [], 0, 0.0, 0, 0
            for fr, goals in inputs:
                guide = P.PolicyGuide(policy=pol, beta=args.beta) if arm == "policy" else None
                t = time.perf_counter()
                r = P.plan_with_policy_fallback(dp, policy_guide=guide, frame=fr, goal_specs=goals, budget=budget)
                lat.append((time.perf_counter() - t) * 1000)
                exp += r.telemetry["expanded_states"]
                fb += "policy_fallback" in r.telemetry
                if guide is not None:
                    calls += guide.calls
                    pms += guide.total_ms
            rep["runs"][f"{label}__{arm}"] = {"p50_ms": _pct(lat, 50), "p95_ms": _pct(lat, 95), "max_ms": round(max(lat), 2), "total_s": round(sum(lat) / 1000, 3), "expanded_states_final_search": exp, "fallbacks": fb, "policy_calls": calls, "policy_inference_ms_total": round(pms, 3), "policy_inference_ms_per_decision": round(pms / calls, 4) if calls else None}
    # planner's own tracemalloc memory guard (pre-existing): cost on the same M0 runs
    real = PL.tracemalloc

    class _NoTrace:
        @staticmethod
        def start() -> None: ...
        @staticmethod
        def stop() -> None: ...
        @staticmethod
        def get_traced_memory() -> tuple[int, int]:
            return (0, 0)

    PL.tracemalloc = _NoTrace  # type: ignore[assignment]
    try:
        lat = []
        for fr, goals in inputs:
            t = time.perf_counter()
            dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1, max_expanded_states=120, max_wall_clock_ms=1e9))
            lat.append((time.perf_counter() - t) * 1000)
    finally:
        PL.tracemalloc = real
    rep["runs"]["first_plan__m0__tracemalloc_disabled_diagnostic"] = {"p50_ms": _pct(lat, 50), "p95_ms": _pct(lat, 95), "total_s": round(sum(lat) / 1000, 3)}
    rep["peak_rss_mb_after_runs"] = _peak_rss_mb()
    print(json.dumps(rep, indent=1))
    if args.write:
        Path(args.write).write_text(json.dumps(rep, indent=1), encoding="utf-8")


def build_dataset_stats(out: Path, name: str) -> dict[str, Any]:
    ds = load_dataset(out, name)
    groups = ds["groups"]
    labels = Counter(c["label"] for g in groups for c in g["candidates"])
    return {"sha256": hashlib.sha256((out / "datasets" / f"{name}.json").read_bytes()).hexdigest(), "independent_problems": len({g["problem_id"] for g in groups}), "structural_fingerprints": len({g["structural_fingerprint"] for g in groups}), "families": sorted({g["family"] for g in groups}), "states": len(groups), "rankable_states": sum(1 for g in groups if _rankable(g)), "candidate_actions": sum(labels.values()), "label_counts": dict(labels), "invalid_codes": dict(Counter(c["invalid_code"] for g in groups for c in g["candidates"] if c.get("invalid_code"))), "operator_distribution": dict(Counter(c["operator_id"] for g in groups for c in g["candidates"])), "goal_kind_distribution": dict(Counter(g["structural_fingerprint"].split("|")[1] for g in groups)), "taxonomy_problem_counts": dict(Counter(taxonomy_for([r], label_problem([r])) for r in _read_jsonl(out / "experience" / f"{_SRC[name]}.jsonl")))}


_SRC = {"train_v1": "train__m0", "dev_v1": "dev__m0", "test_labels": "test__m0"}


class _GuidedPlanner:
    """Duck-typed planner for `evaluate_session2_construction._eval_suite`: fresh guide per plan + M0 fallback."""

    def __init__(self, mode: str, arm: str, beta: float) -> None:
        self.inner = DynamicConstructionPlanner(mode=mode)
        self.arm, self.beta = arm, beta

    def plan(self, **kw: Any) -> Any:
        return P.plan_with_policy_fallback(self.inner, policy_guide=_load_guide(self.arm, self.beta), **kw)


def cmd_exposed(args: argparse.Namespace) -> None:
    """Exposed regression suites (/1 x2 modes, /2, prospective_s2) — same scorer as the Session 2 baseline."""
    import evaluate_session2_construction as S2  # noqa: E402

    v1_rows = [{"case_id": c["case_id"], "category": c.get("category") or c.get("family") or c.get("group"), "problem_text": c["problem_text"], "full_problem_text": c["full_problem_text"], "solid_spec": c["solid_spec"], "chart_premises": c["chart_premises"], "pending": S2._convert_pending(c["pending"]), "goal_specs": (S2._convert_goal(c["goal_spec"]),), "expected_status": c["expected_status"], "oracle_answers": {"q1": c["independent_oracle"]} if c["independent_oracle"] is not None else None, "min_expected_plans": int(c.get("min_expected_plans") or 1)} for c in S2.E1.build_benchmark_cases()]
    v2_rows = [{"case_id": c["case_id"], "category": c["family"], "problem_text": c["problem_text"], "full_problem_text": c["full_problem_text"], "solid_spec": c["solid_spec"], "chart_premises": c["chart_premises"], "pending": S2._convert_pending(c["pending"]), "goal_specs": (S2._convert_goal(c["goal_spec"]),), "expected_status": c["expected_status"], "oracle_answers": {"q1": c["independent_oracle"]} if c["independent_oracle"] is not None else None, "min_expected_plans": c["min_expected_plans"]} for c in S2.E2.build_independent_holdout_cases()]
    s2_rows = S2.build_prospective_s2_cases()
    report: dict[str, Any] = {"arm": args.arm, "beta": args.beta, "budget": SearchBudget().to_dict(), "suites": {}}
    for name, rows, mode in (("exposed_v1_benchmark_mode_v1", v1_rows, "v1"), ("exposed_v1_benchmark_mode_v2", v1_rows, "v2"), ("exposed_v2_holdout", v2_rows, "v2"), ("prospective_s2_benchmark", s2_rows, "v2")):
        dp = DynamicConstructionPlanner(mode=mode) if args.arm == "m0" else _GuidedPlanner(mode, args.arm, args.beta)
        summary, results = S2._eval_suite(name, rows, dp, SearchBudget())
        report["suites"][name] = {"summary": summary, "failed_cases": [r["case_id"] for r in results if not r["passed"]], "answers": {r["case_id"]: r["actual_answers"] for r in results}}
        print(name, summary["passed"], "/", summary["total"], "p50", summary["latency_p50_ms"], "p95", summary["latency_p95_ms"])
    if args.write:
        Path(args.write).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--seed", type=int, default=20261126)
    g.add_argument("--per-family", type=int, default=40)
    c = sub.add_parser("collect")
    c.add_argument("--split", required=True)
    c.add_argument("--arm", default="m0")
    c.add_argument("--beta", type=float, default=1.0)
    c.add_argument("--workers", type=int, default=6)
    d = sub.add_parser("dataset")
    d.add_argument("--name", required=True)
    d.add_argument("--sources", nargs="+", required=True)
    a = sub.add_parser("audit")
    a.add_argument("--names", nargs="+", required=True)
    a.add_argument("--write")
    t = sub.add_parser("train")
    t.add_argument("--dataset", required=True)
    t.add_argument("--val")
    t.add_argument("--version", required=True)
    t.add_argument("--parent")
    t.add_argument("--hidden", type=int, nargs="+", default=[0, 16])
    t.add_argument("--lr", type=float, nargs="+", default=[0.01, 0.003])
    t.add_argument("--epochs", type=int, default=30)
    t.add_argument("--l2", type=float, default=1e-4)
    t.add_argument("--seed", type=int, default=1)
    t.add_argument("--ctg-temp", type=float, default=0.0)
    t.add_argument("--overwrite", action="store_true")
    e = sub.add_parser("evaluate")
    e.add_argument("--split", required=True)
    e.add_argument("--arm", default="m0")
    e.add_argument("--beta", type=float, default=1.0)
    e.add_argument("--workers", type=int, default=6)
    k = sub.add_parser("corrections")
    k.add_argument("--split", required=True)
    k.add_argument("--model", required=True)
    k.add_argument("--eval-tag", required=True)
    k.add_argument("--sources", nargs="+", required=True)
    k.add_argument("--name", required=True)
    m = sub.add_parser("merge")
    m.add_argument("--name", required=True)
    m.add_argument("--parts", nargs="+", required=True)
    x = sub.add_parser("exposed")
    x.add_argument("--arm", default="m0")
    x.add_argument("--beta", type=float, default=0.5)
    x.add_argument("--write")
    i = sub.add_parser("isolated")
    i.add_argument("--datasets", nargs="+", required=True)
    i.add_argument("--models", nargs="+", required=True)
    i.add_argument("--write")
    v = sub.add_parser("adversarial")
    v.add_argument("--model", required=True)
    v.add_argument("--write", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("--run-dir", required=True)
    rp.add_argument("--v2-status", required=True)
    pf = sub.add_parser("perf")
    pf.add_argument("--split", default="test")
    pf.add_argument("--model", required=True)
    pf.add_argument("--beta", type=float, default=0.5)
    pf.add_argument("--write")
    args = ap.parse_args()
    {"perf": cmd_perf, "report": cmd_report, "isolated": cmd_isolated, "adversarial": cmd_adversarial, "exposed": cmd_exposed, "generate": cmd_generate, "collect": cmd_collect, "dataset": cmd_dataset, "audit": cmd_audit, "train": cmd_train, "evaluate": cmd_evaluate, "corrections": cmd_corrections, "merge": cmd_merge}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
