"""Generate SS1-only synthetic semantic experiences. No model calls or benchmark labels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import sympy as sp

os.environ.update(ALGOSIM_DISABLE_DOTENV="1", ALLOW_LIVE_AI="0", GEMINI_API_KEY="",
                  AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[4]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/scripts")]

from app.ai.adapter4_route import build_adapter4_response, run_typed_fact_next_v2_route
from app.ai.local_slm_extractor import (
    V9_CLOSURE_MODE, _build_compact_tuple_v10_messages, build_compact_clause_context,
    dict_v9_to_compact_tuple_v10, expand_compact_tuple_v10_to_v9_dict,
    validate_and_lower_compact_clause,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2
from build_slm_v10_curated_dataset import (
    HOLDOUT_MANIFEST_PATHS, _extract_texts_from_json_obj, norm_exact_text, skeleton_key,
)
from build_slm_v11_curated_dataset import _typed_facts_to_v9_dict_p3
from evaluate_model1_capability_sync import construction_goal_verified
from evaluate_model1_semantic_scoring import check_raw_source_gate
from verified_corrective_lifecycle import (
    build_model1_phase3_experience, canonical_sha256, validate_model1_phase3_experience,
)

sys.path.insert(0, str(RUN.parent / "model1-construction-semantics/tools"))
from evaluate_construction_holdout import _midpoint, _verify

HOSTS = {
    "square_pyramid": "hình chóp",
    "tetrahedron": "tứ diện",
    "right_prism": "hình lăng trụ đứng",
    "oblique_prism": "hình lăng trụ xiên",
    "cube": "hình lập phương",
    "cuboid": "hình hộp chữ nhật",
}
CURVED = {"cylinder": ("hình trụ", "khối trụ"), "cone": ("hình nón", "khối nón"),
          "sphere": ("mặt cầu", "khối cầu")}
FORMS = ("canonical", "reordered", "symbolic", "paraphrase")
POINT_NAMES = ("CFJU", "BERT", "KPXZ", "DHVW")
RUN_ID = "model1-learned-semantics"


def dump(path, item):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(item, ensure_ascii=False, indent=2) + "\n")


def json_rows(path, rows):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def goal(goal_type, quote, target, goal_id="q1", solid="s1"):
    return dict(goal_id=goal_id, kind="measurement", goal_type=goal_type, quote=quote,
                solid_id=solid, target=target)


def point_goal(planes, quote):
    return dict(goal_id="sg2", kind="construct_intersection_line", target_planes=planes, quote=quote)


def polyhedron(host, pattern, index):
    form = FORMS[index]
    symbolic = form == "symbolic"
    quantity = lambda n: f"{n}a" if symbolic else str(n)
    base = list(POINT_NAMES[index][:3] if host in {"tetrahedron", "right_prism", "oblique_prism"}
                else POINT_NAMES[index])
    u, v, w = base[:3]
    z = base[-1]
    top = [p + "'" for p in base]
    apex = "S" if host == "square_pyramid" else top[0]
    x, y, h = 7+index, 9+2*index, 11+index
    poly = host in {"square_pyramid", "tetrahedron"}
    if host == "tetrahedron":
        apex = "S"
    if host in {"cube", "square_pyramid"}:
        y = x
    if host == "cube":
        h = x
    rect = len(base) == 4
    notation = apex + "." + "".join(base) if poly else "".join(base) + "." + "".join(top)
    header = f"{'Xét' if form == 'paraphrase' else 'Cho'} {HOSTS[host]} {notation}"
    sid = "s1"
    premises = []
    clauses = []

    def premise(kind, quote, printed=True, **args):
        premises.append(dict(kind=kind, args=args, solid_id=sid, quote=quote))
        if printed:
            clauses.append(quote)

    def length(a, b, n):
        premise("segment_length", f"Biết {a}{b} = {quantity(n)}", segment=[a,b], value=quantity(n))

    if not poly and host != "oblique_prism":
        premise("right_prism", header, False, base=base, top=top)
    if host == "cube":
        premise("regular_polygon", header, False, vertices=base)
        premise("equal_length", header, False, segment_a=[u,apex], segment_b=[u,v])
        length(u, v, x)
    elif host == "square_pyramid":
        premise("regular_polygon", f"Đáy {''.join(base)} là hình vuông cạnh {quantity(x)}",
                vertices=base, side=quantity(x))
    elif rect:
        premise("rectangle", header, False, vertices=base)
        length(u, v, x)
        length(u, z, y)
    else:
        premise("right_angle", f"Đáy {''.join(base)} là tam giác vuông tại {u}", vertex=u, rays=[v,w])
        length(u, v, x)
        length(u, w, y)
    if poly or host == "oblique_prism":
        foot = v if host == "oblique_prism" else u
        premise("perpendicular_line_plane", f"{apex}{foot} vuông góc với ({''.join(base)})",
                line=[apex,foot], plane=base)
        length(apex, foot, h)
    elif host != "cube":
        length(u, apex, h)
    if form == "reordered":
        clauses.reverse()

    coordinates = {u: sp.Matrix((0,0,0)), v: sp.Matrix((x,0,0))}
    if rect:
        coordinates.update({w: sp.Matrix((x,y,0)), z: sp.Matrix((0,y,0))})
    else:
        coordinates[w] = sp.Matrix((0,y,0))
    if poly:
        coordinates[apex] = sp.Matrix((0,0,h))
    else:
        shift = sp.Matrix(((x if host == "oblique_prism" else 0),0,h))
        coordinates.update({i: coordinates[j] + shift for i,j in zip(top,base,strict=True)})
    volume = sp.Rational(x*y*h, (1 if rect else 2) * (3 if poly else 1))
    solids = [dict(solid_id=sid, solid_type="pyramid" if poly else "prism", notation=notation, quote=header)]
    simulation = [dict(goal_id="sg1", kind="construct_object", target_solid_id=sid, quote=header)]
    described = []
    math = []
    witnesses = []
    answers = {}
    target_name = {"square_pyramid":"khối chóp", "tetrahedron":"tứ diện", "right_prism":"khối lăng trụ",
                   "oblique_prism":"khối lăng trụ", "cube":"khối lập phương", "cuboid":"khối hộp chữ nhật"}[host]
    vol_quote = f"Tính thể tích {target_name} {notation}"
    if pattern in {"volume", "area_volume"}:
        clauses.append(vol_quote)
        math.append(goal("volume", vol_quote, {"solid_id":sid}))
        answers["q1"] = volume
    if pattern in {"side_face_area", "area_volume"}:
        face = [apex, v, z] if poly else [u, v, top[1], apex]
        noun = "tam giác" if poly else "tứ giác"
        quote = f"Tính diện tích {noun} {''.join(face)}"
        clauses.append(quote)
        gid = f"q{len(math)+1}"
        math.append(goal("area", quote, {"polygon":face}, gid))
        a, b, c = (coordinates[p] for p in face[:3])
        answers[gid] = (b-a).cross(c-a).norm()/(2 if poly else 1)
    if pattern in {"midpoint_distance", "midpoint_triangle", "nested_midpoint_triangle", "midpoint_construction"}:
        edge = [apex,v]
        edge_text = "".join(edge)
        mid = (coordinates[apex] + coordinates[v])/2
        if pattern in {"midpoint_distance", "midpoint_construction"}:
            premise("midpoint", f"Gọi M là trung điểm của {edge_text}", point="M", segment=edge)
        if pattern == "midpoint_construction":
            quote = "Dựng điểm M"
            clauses.append(quote)
            simulation.append(dict(goal_id="sg2", kind="highlight_geometry", target_refs=["M"], quote=quote))
            witnesses.append(dict(goal_kind="midpoint", operands=dict(point="M", segment=edge)))
        elif pattern == "midpoint_distance":
            quote = f"Tính khoảng cách từ M đến đường thẳng {u}{w}"
            clauses.append(quote)
            math.append(goal("distance", quote, {"point":"M", "line":[u,w]}))
            direction = coordinates[w] - coordinates[u]
            answers["q1"] = (mid - coordinates[u]).cross(direction).norm() / direction.norm()
        else:
            desc = f"trung điểm của {edge_text}"
            described.append(dict(described_id="m1", kind="midpoint", segment=edge, quote=desc))
            ref = "@m1"
            if pattern == "nested_midpoint_triangle":
                desc = f"trung điểm của đoạn nối {z} với {desc}"
                described.append(dict(described_id="m2", kind="midpoint", segment=[z,ref], quote=desc))
                mid = (coordinates[z] + mid)/2
                ref = "@m2"
            quote = f"Tính diện tích tam giác tạo bởi {desc}, {u} và {w}"
            clauses.append(quote)
            math.append(goal("area", quote, {"polygon":[ref,u,w]}))
            answers["q1"] = (coordinates[u]-mid).cross(coordinates[w]-mid).norm()/2
            witnesses.append(dict(goal_kind="nested_midpoint_triangle" if ref == "@m2" else "described_triangle",
                                  operands=dict(other_vertices=[u,w], segment=edge, outer_endpoint=z)))
    if pattern == "intersection_line":
        planes = [[u,v,w], [apex,u,v]]
        quote = f"Dựng giao tuyến của hai mặt phẳng ({u}{v}{w}) và ({apex}{u}{v})"
        clauses.append(quote)
        simulation.append(point_goal(planes, quote))
        witnesses.append(dict(goal_kind="construct_intersection_line",
                              operands=dict(plane1=planes[0], plane2=planes[1])))
    text = ". ".join([header, *clauses]) + "."
    return dict(schema_version="typed-fact-next/2", problem_text=text, length_unit="a" if symbolic else None,
                solids=solids, premises=premises, described_points=described,
                simulation_goals=simulation, math_goals=math), answers, witnesses


def curved(host, pattern, index):
    form = FORMS[index]
    symbolic = form == "symbolic"
    quantity = lambda n: f"{n}a" if symbolic else str(n)
    r, h = 5+index, 13+index
    name = f"({POINT_NAMES[index][-1]})"
    surface, solid_name = CURVED[host]
    dimensions = f"bán kính{' đáy' if host != 'sphere' else ''} bằng {quantity(r)}"
    if host != "sphere":
        height = f"chiều cao bằng {quantity(h)}"
        dimensions = f"{height} và {dimensions}" if form == "reordered" else f"{dimensions} và {height}"
    verb = "Xét" if form == "paraphrase" else "Cho"
    header = f"{verb} {surface} {name} có {dimensions}"
    sid = "s1"
    solid = dict(solid_id=sid, solid_type=host, notation=name, radius=quantity(r), quote=header)
    if host != "sphere":
        solid["height"] = quantity(h)
    simulation = [dict(goal_id="sg1", kind="construct_object", target_solid_id=sid, quote=header)]
    answers, math, sections, witnesses = {}, [], [], []
    for kind in pattern.split("+"):
        gid = f"q{len(math)+1}"
        if kind == "volume":
            quote = f"Tính thể tích của {solid_name} {name}"
            answer = {"sphere":sp.Rational(4,3)*r**3, "cylinder":r*r*h, "cone":sp.Rational(1,3)*r*r*h}[host]
        elif kind == "area":
            quote = f"Tính diện tích{' toàn phần' if host != 'sphere' else ''} của {surface} {name}"
            answer = {"sphere":4*r*r, "cylinder":2*r*(r+h), "cone":r*(r+sp.sqrt(r*r+h*h))}[host]
        else:
            quote = f"Tính diện tích xung quanh của {surface} {name}"
            answer = 2*r*h if host == "cylinder" else r*sp.sqrt(r*r+h*h)
        math.append(goal(kind, quote, {"solid_id":sid} if kind == "volume" else {"solid":sid}, gid))
        answers[gid] = sp.pi*answer
    text = ". ".join([header, *[g["quote"] for g in math]]) + "."
    return dict(schema_version="typed-fact-next/2", problem_text=text, length_unit="a" if symbolic else None,
                solids=[solid], premises=[], derived_sections=sections, simulation_goals=simulation,
                math_goals=math), answers, witnesses


def equivalent_number(receipt, oracle):
    if not isinstance(receipt, dict):
        return False
    coef = re.fullmatch(r"(-?)(\d*)(π?)(?:√(\d+))?(?:/(\d+))?", str(receipt.get("coef", "")))
    if not coef or not any(coef.groups()[1:4]):
        return False
    sign, numerator, pi, radicand, denominator = coef.groups()
    value = sp.Rational(sign+(numerator or "1"), denominator or "1")*sp.sqrt(int(radicand or "1"))
    value *= sp.pi if pi else 1
    return sp.simplify(value-oracle) == 0


def verify_witness(witness, response, objects):
    kind, operands = witness["goal_kind"], witness["operands"]
    if kind == "construct_intersection_line":
        return construction_goal_verified(witness, response)
    labels = {(obj.get("notation") or key).replace("′", "'"):key for key,obj in objects.items()}
    if kind in {"midpoint", "described_triangle", "nested_midpoint_triangle"}:
        if any(label not in labels for label in operands["segment"]):
            return False
        edge = [labels[label] for label in operands["segment"]]
        if kind == "midpoint":
            return _midpoint(objects.get(labels.get(operands["point"]),{}), edge, objects)
        other = {labels.get(label) for label in operands["other_vertices"]}
        for polygon in objects.values():
            ids = set(polygon.get("vertex_ids", []))
            if polygon.get("type") != "polygon3" or len(ids) != 3 or not other <= ids:
                continue
            point = objects[next(iter(ids-other))]
            if kind == "described_triangle" and _midpoint(point, edge, objects):
                return True
            endpoint = labels.get(operands["outer_endpoint"])
            deps = set(point.get("depends", []))
            if kind == "nested_midpoint_triangle" and len(deps) == 2 and endpoint in deps:
                mid_id = next(iter(deps-{endpoint}))
                if _midpoint(objects.get(mid_id,{}), edge, objects) and _midpoint(point, [mid_id,endpoint], objects):
                    return True
        return False
    return _verify(witness, response, objects)


def verify(payload, answers, witnesses):
    source = payload["problem_text"]
    route = run_typed_fact_next_v2_route(payload)
    sg_ok, sg_reason = check_raw_source_gate(source, payload)
    evidence = dict(source_gate_pass=sg_ok, source_gate_code=sg_reason,
                    kernel_status=route.status, kernel_code=route.code, answer_exact=route.answer_exact)
    if route.status != "SERVED":
        return evidence
    response = build_adapter4_response(route, source)
    scene = (response.get("envelope") or {}).get("scene3d") or {}
    objects = {obj["id"]:obj for obj in scene.get("objects", [])}
    witness_checks = [verify_witness(w, response, objects) for w in witnesses]
    evidence.update(
        exact_match=(route.answer_exact.keys() == answers.keys() and all(
            equivalent_number(route.answer_exact[gid], value) for gid, value in answers.items())),
        witness_checks=witness_checks,
        scene_present=bool(objects),
    )
    return evidence


def verified(evidence):
    return bool(evidence["source_gate_pass"] and evidence["kernel_status"] == "SERVED"
                and evidence.get("exact_match") and evidence.get("scene_present")
                and all(evidence.get("witness_checks", [])))


def structural_facts(payload):
    """Conservative compact comparison. Source spans are checked by the real Source Gate."""
    facts = bridge_v2(payload)["facts"]
    return sorted(canonical_sha256({k:v for k,v in row.items() if k not in {"id", "quotes"}}) for row in facts)


def compact(payload, answers, witnesses):
    source = payload["problem_text"]
    canonical = normalize_for_slm_grounding(source, normalizer_version="v4").canonical_text
    ctx = build_compact_clause_context(canonical)
    ir, reason = _typed_facts_to_v9_dict_p3(payload, ctx)
    if ir is None:
        return None, reason
    try:
        encoded = dict_v9_to_compact_tuple_v10(ir)
        expanded = expand_compact_tuple_v10_to_v9_dict(encoded)
        if dict_v9_to_compact_tuple_v10(expanded) != encoded:
            return None, "TUPLE_NOT_IDEMPOTENT"
        lowered, diagnostics = validate_and_lower_compact_clause(
            ctx=ctx, raw_slm_json=expanded, closure_mode=V9_CLOSURE_MODE, allow_parser_reconcile=False,
        )
        if lowered is None:
            return None, f"LOWERING:{(diagnostics or {}).get('reason_code', 'UNKNOWN')}"
        if structural_facts(lowered) != structural_facts(payload):
            return None, "LOWERING_CHANGED_BRIDGED_SEMANTICS"
    except ValueError as exc:
        return None, f"COMPACT:{type(exc).__name__}"
    evidence = verify(lowered, answers, witnesses)
    if not verified(evidence):
        return None, f"LOWERING_FAILED_VERIFICATION:{evidence.get('kernel_code') or 'ORACLE_MISMATCH'}"
    return (canonical, ctx, expanded, encoded, evidence), None


def candidate_patterns():
    simple_training = ("volume", "side_face_area", "midpoint_distance")
    for host in HOSTS:
        train = tuple(p for p in simple_training if (host,p) not in {
            ("cube","volume"), ("right_prism","side_face_area"), ("oblique_prism","midpoint_distance"),
        })
        for split, patterns in (
            ("train", train), ("validation", ("area_volume",)),
            ("development", ("midpoint_triangle", "nested_midpoint_triangle")),
            ("reserve", ("midpoint_construction", "intersection_line")),
        ):
            for pattern in patterns:
                yield host, pattern, split, polyhedron
    for host in CURVED:
        for split, patterns in (
            ("train", ("volume", "area")), ("validation", ("volume+area",)),
            ("reserve", () if host == "sphere" else ("lateral_area",)),
        ):
            for pattern in patterns:
                yield host, pattern, split, curved


def exclusion_index(storage):
    public_paths = [ROOT / p for p in HOLDOUT_MANIFEST_PATHS
                    if not re.search("holdout/(?:cases|pool)|independent|confirmatory", p, re.I)]
    for name, file in (
        ("geometry-knowledge-expansion-adaptive-learning-optimization","model1_phase3_capability_holdout.json"),
        ("capability-sync", "internal-holdout.json"), ("construction-semantics", "internal-holdout.json"),
        ("compositional-semantics", "internal-holdout.json"),
    ):
        public_paths.append(RUN.parent / f"model1-{name}" / "inputs" / file)
    sources, exact, skeleton = {}, {}, {}
    add = lambda d,key,value: d.setdefault(key,set()).add(value)
    for path in dict.fromkeys(public_paths):
        if not path.is_file():
            continue
        source_id = path.relative_to(ROOT).as_posix()
        pairs = _extract_texts_from_json_obj(json.loads(path.read_text(encoding="utf-8")))
        sources[source_id] = dict(kind="public_ss1_exclusion_only", records=len(pairs), sha256=digest(path))
        for _, source in pairs:
            add(exact, norm_exact_text(source), source_id)
            add(skeleton, skeleton_key(source), source_id)
    for version in (9,10,11):
        for split in ("train", "val"):
            rel = f"training/datasets_v{version}/{split}_v{version}.jsonl"
            path = storage / rel
            if not path.is_file():
                sources[rel] = dict(kind="legacy_exclusion_only", records=None, status="MISSING")
                continue
            count = 0
            with path.open(encoding="utf-8") as lines:
                for line in lines:
                    row = json.loads(line)
                    if src := row.get("source_text") or row.get("canonical_text"):
                        count += 1
                        add(exact, norm_exact_text(src), rel)
                        add(skeleton, skeleton_key(src), rel)
            sources[rel] = dict(kind="legacy_exclusion_only", records=count, sha256=digest(path))
    return sources, exact, skeleton


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--storage-manifest", required=True, type=Path)
    parser.add_argument("--probe", action="store_true", help="Print one representative result per structural group")
    args = parser.parse_args()
    storage_manifest = json.loads(args.storage_manifest.read_text(encoding="utf-8"))
    model = next(a for a in storage_manifest["storage_locations"] if a["asset_id"] == "MODEL-STORAGE-01")
    storage = Path(model["active_path"])
    output_root = Path(storage_manifest["storage_root"]).resolve()
    if not args.output.resolve().is_relative_to(output_root / "research/SS1/learned-semantics-20261205"):
        parser.error("Use a new SS1 research output directory from the storage manifest")
    if not storage.is_dir():
        parser.error("Active model storage path is unavailable")
    if args.output.exists() or args.manifest.exists():
        parser.error("Dataset output and manifest must be new")

    sources, exact, skeleton = exclusion_index(storage) if not args.probe else ({}, {}, {})
    groups, rows, messages, seen_text, seen_skeleton = {}, [], defaultdict(list), set(), {}
    for host, pattern, split, generate in candidate_patterns():
        group = f"{host}/{pattern}"
        groups[group] = split
        cases = []
        for index, form in enumerate(FORMS[:1] if args.probe else FORMS):
            payload, answers, witnesses = generate(host, pattern, index)
            text = payload["problem_text"]
            exact_key, skeleton_key_ = norm_exact_text(text), skeleton_key(text)
            duplicate = exact_key in seen_text
            other_group = seen_skeleton.setdefault(skeleton_key_, group)
            seen_text.add(exact_key)
            case = dict(case_id=f"P8L-{host}-{pattern}-{index+1}", host=host, structural_group=group,
                        split_intent=split, wording=form, gold_typed_facts=payload,
                        independent_exact_oracles={k:str(v) for k,v in answers.items()}, witnesses=witnesses)
            evidence = verify(payload, answers, witnesses)
            case["verification"] = evidence
            case["public_or_legacy_overlap"] = sorted(exact.get(exact_key,set()) | skeleton.get(skeleton_key_,set()))
            case["overlap_kind"] = ("exact" if exact_key in exact else "skeleton" if skeleton_key_ in skeleton else None)
            case["cross_group_skeleton"] = other_group if other_group != group else None
            case["exact_duplicate"] = duplicate
            case["compact_training_eligible"] = False
            case["disposition"] = "quarantine"
            if verified(evidence):
                case["disposition"] = split if split in {"development", "reserve"} else "development"
                if split in {"train","validation"}:
                    compatible, case["compact_reason"] = compact(payload, answers, witnesses)
                    if compatible:
                        canonical, ctx, expanded, encoded, proof = compatible
                        record = build_model1_phase3_experience(
                            raw_input=text, normalized_input=canonical, clause_map=[asdict(c) for c in ctx.clauses],
                            gold_compact_ir=expanded, gold_typed_facts=payload,
                            provenance_tag="SYNTHETIC_VERIFIED_AUGMENTATION",
                            failure_stage_recovered="NONE_SYNTHETIC", correction_class="relation_composition_gap",
                            capability_tags=[host, pattern], source_run_id=RUN_ID,
                            source_gate_verdict=dict(passed=proof["source_gate_pass"], authority="registry.kiem_nguon"),
                            kernel_verdict=dict(status=proof["kernel_status"], code=proof["kernel_code"]),
                            oracle_result=dict(verified=proof["exact_match"], exact=case["independent_exact_oracles"]),
                            experience_id=case["case_id"], split_group_id=group, verify_live_offline=False,
                        )
                        validate_model1_phase3_experience(record)
                        if record["dataset_eligibility"]:
                            case["experience"] = record
                            case["compact_training_eligible"] = True
                            case["disposition"] = split
                            prompt = _build_compact_tuple_v10_messages(ctx, include_sim_carrier=False)
                            prompt.append(dict(role="assistant", content=json.dumps(encoded, ensure_ascii=False,
                                                                                    separators=(",", ":"))))
                            case["training_row"] = dict(sample_id=case["case_id"], split=split, split_group_id=group,
                                                        wire_format="compact_tuple_v10", messages=prompt)
            cases.append(case)
        group_blocked = any(c["public_or_legacy_overlap"] or c["cross_group_skeleton"]
                            or c["exact_duplicate"] for c in cases)
        for case in cases:
            if group_blocked:
                case["disposition"] = "quarantine"
                case["compact_training_eligible"] = False
                case.pop("experience", None)
            if row := case.pop("training_row", None):
                if case["compact_training_eligible"]:
                    messages[split].append(row)
            rows.append(case)
            if args.probe:
                print(group, case["disposition"], case.get("compact_reason"), case["verification"])
    if args.probe:
        return
    args.output.mkdir(parents=False)
    json_rows(args.output / "learning_data_candidates.jsonl", rows)
    for split in ("train", "validation"):
        json_rows(args.output / f"learning_data_{split}.jsonl", messages[split])
    receipts = {p.name:dict(sha256=digest(p), size=p.stat().st_size) for p in sorted(args.output.iterdir())}
    summary = dict(
        schema_version="model1-phase8-learning-data/1",
        source_subject=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        generator_sha256=digest(Path(__file__)),
        generator="tools/generate_learning_data.py",
        storage_manifest_revision=storage_manifest["registry_revision"],
        artifact_relative_to_storage_root=args.output.resolve().relative_to(output_root).as_posix(),
        artifacts=receipts, splits=groups,
        candidates=len(rows), verified=sum(verified(row["verification"]) for row in rows),
        dispositions=dict(Counter(row["disposition"] for row in rows)),
        hosts=dict(Counter(row["host"] for row in rows if verified(row["verification"]))),
        verification_codes=dict(Counter(row["verification"]["kernel_code"] for row in rows
                                        if row["verification"]["kernel_code"])),
        compact_rejections=dict(Counter(row["compact_reason"] for row in rows if row.get("compact_reason"))),
        eligible_groups={s:sorted({c["split_group_id"] for c in messages[s]}) for s in ("train","validation")},
        synthetic_augmentation=len(rows), observed_model_failures_in_this_dataset=0,
        protected_corpora_opened=False, protected_structural_overlap="NOT_MEASURED",
        public_and_legacy_exclusion_sources=sources,
    )
    assert set(summary["eligible_groups"]["train"]).isdisjoint(summary["eligible_groups"]["validation"])
    assert not any(row["compact_training_eligible"] and row["disposition"] not in {"train","validation"} for row in rows)
    dump(args.manifest, summary)


if __name__ == "__main__":
    main()
