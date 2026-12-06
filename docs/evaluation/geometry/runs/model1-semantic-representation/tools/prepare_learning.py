"""Requalify Phase 8 evidence and prepare a grouped construction-learning split."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy

import sympy as sp

from app.ai import local_semantic_wire as wire
from app.simulation.geometry_functions import typed_fact_next as tfn
from build_slm_v10_curated_dataset import norm_exact_text, skeleton_key

RUN = Path(__file__).resolve().parents[1]
P8 = RUN.parent / "model1-learned-semantics"


def generate_historical_context():
    return runpy.run_path(str(P8 / "tools/generate_learning_data.py"))


def read_lines(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def capability(payload):
    d = payload.get("described_points", [])
    curved = any(s.get("solid_type") in ("cone", "cylinder", "sphere", "cone_frustum") for s in payload["solids"])
    construct = not payload.get("math_goals") and any(
        g["kind"] != "construct_object" for g in payload["simulation_goals"]
    )
    return {
        "curved": curved, "construction_only":construct, "anonymous_points":bool(d),
        "nested":any(any(tfn.is_described_ref(ref) for ref in tfn.DescribedPointSpec.model_validate(p).point_operands())
                     for p in d),
        "section":bool(payload.get("derived_sections")),
    }


def strict_label(payload):
    return tfn.parse_typed_fact_next_v2(payload).model_dump(mode="json", exclude_none=True, exclude_defaults=True)


def qualify(row, gen):
    payload = row["gold_typed_facts"]
    try:
        encoded = wire.encode(payload)
        serialized = json.dumps(encoded, ensure_ascii=False, separators=(",", ":"))
        lowered = wire.lower(payload["problem_text"], serialized)
    except ValueError as exc:
        return None, f"WIRE:{getattr(exc,'code',type(exc).__name__)}"
    if strict_label(payload) != strict_label(lowered):
        return None,"ROUNDTRIP_MISMATCH"
    if payload.get("unresolved"):
        result = gen["run_typed_fact_next_v2_route"](lowered)
        if result.status != "REFUSED" or result.code != "AMBIGUOUS_FACT" or result.scene3d:
            return None,"UNVERIFIED_REFUSAL"
        return {"case_id":row["case_id"],"host":row["host"],"group":row["structural_group"],
                "text":payload["problem_text"],"canonical":lowered,"encoded":encoded,"capability":capability(payload),
                "witnesses":[],"oracle":{},"exact_oracle_formulas":{},"verified":True,
                "expected_status":"REFUSED","refusal_code":result.code},None
    expected = {k:sp.sympify(v) for k,v in row["independent_exact_oracles"].items()}
    verification = gen["verify"](lowered, expected, row["witnesses"])
    if not gen["verified"](verification):
        return None,verification.get("source_gate_code") or verification.get("kernel_code") or "ORACLE_OR_WITNESS_MISMATCH"
    return {"case_id":row["case_id"],"host":row["host"],"group":row["structural_group"],
            "text":payload["problem_text"],"canonical":lowered,"encoded":encoded,"capability":capability(payload),
            "witnesses":row["witnesses"],"oracle":verification["answer_exact"],
            "exact_oracle_formulas":row["independent_exact_oracles"],
            "verified":True,"expected_status":"SERVED","original_disposition":row.get("disposition"),
            "legacy_compact_eligible":row.get("compact_training_eligible")
           },None


def fresh_cases(gen, *, corrected_axial_witness=False):
    """New goal compositions. Geometry and witness sources are reused, prompts are distinct."""
    for host in gen["HOSTS"]:
        for index in range(4):
            first, _, witnesses = gen["polyhedron"](host, "intersection_line", index)
            second, _, other = gen["polyhedron"](host, "midpoint_construction", index)
            extra = next(p for p in second["premises"] if p["kind"] == "midpoint")
            first["problem_text"] += f" {extra['quote']}. Dựng điểm M."
            first["premises"].append(extra)
            first["simulation_goals"].append({**second["simulation_goals"][-1], "goal_id":"sg3"})
            yield {"case_id":f"RUN9-{host}-construction-pair-{index+1}","host":host,
                   "structural_group":f"{host}/intersection_and_midpoint_construction",
                   "gold_typed_facts":first,"independent_exact_oracles":{},"witnesses":witnesses+other}

            first, answers, witnesses = gen["polyhedron"](host, "midpoint_triangle", index)
            second, more, _ = gen["polyhedron"](host, "volume", index)
            measure = {**second["math_goals"][0],"goal_id":"q2"}
            first["problem_text"] += f" {measure['quote']}."
            first["math_goals"].append(measure)
            yield {"case_id":f"RUN9-{host}-described-area-volume-{index+1}","host":host,
                   "structural_group":f"{host}/described_area_and_volume",
                   "gold_typed_facts":first,"independent_exact_oracles":{"q1":str(answers["q1"]),"q2":str(more["q1"])},
                   "witnesses":witnesses}
    for host, shape in (("cone","tam giác"),("cylinder","hình chữ nhật")):
        for index in range(4):
            payload, answer, _ = gen["curved"](host,"volume",index)
            kind = gen["CURVED"][host][0]
            quote = f"Mặt phẳng (P) đi qua trục của {kind} cắt {kind} theo một {shape}"
            payload["problem_text"] += " " + quote + "."
            payload["derived_sections"] = [{"section_id":"sec","plane_name":"P","target_solid_id":"s1",
                                             "plane_kind":"axial_section","quote":quote}]
            payload["simulation_goals"].append({"goal_id":"sg2","kind":"construct_plane_section",
                                               "target_section_id":"sec","quote":quote})
            display_plane = "(P)" if corrected_axial_witness else "P"
            witness = {"goal_kind":"axial_polygon","operands":{"plane":display_plane,"kind":host,"radius":5+index,"height":13+index}}
            yield {"case_id":f"RUN9-{host}-axial-and-volume-{index+1}","host":host,
                   "structural_group":f"{host}/axial_section_and_volume","gold_typed_facts":payload,
                   "independent_exact_oracles":{"q1":str(answer["q1"])},"witnesses":[witness]}
    for host in gen["HOSTS"]:
        baseline, _, _ = gen["polyhedron"](host, "volume", 1)
        stem = baseline["problem_text"].split(baseline["math_goals"][0]["quote"],1)[0]
        quote = "Dựng thiết diện của khối với mặt phẳng (T)"
        yield {"case_id":f"RUN9-{host}-undefined-plane","host":host,
               "structural_group":f"{host}/undefined_section_plane","independent_exact_oracles":{},"witnesses":[],
               "gold_typed_facts":{"schema_version":tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
                                   "problem_text":stem+quote+".","unresolved":[{"unresolved_id":"u1","kind":"missing_operand",
                                       "quote":quote,"subject_ref":"T","missing_roles":["target_line_or_plane"]}],
                                   "solids":[],"simulation_goals":[]}}


def messages(row):
    return {"sample_id":row["case_id"],"split_group_id":row["group"],
            "messages":wire.build_messages(row["text"])+[
                {"role":"assistant","content":json.dumps(row["encoded"],ensure_ascii=False,separators=(",",":"))}
            ]}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--p8",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--model-storage",required=True,type=Path)
    parser.add_argument("--curved-holdout",action="store_true",help="Separate exact-witness supplement for the locked internal set.")
    args = parser.parse_args()
    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    gen = generate_historical_context()
    if args.curved_holdout:
        fresh, exclusions = [], Counter()
        _, exact, skeleton = gen["exclusion_index"](args.model_storage)
        for record in fresh_cases(gen,corrected_axial_witness=True):
            if record["host"] not in ("cone","cylinder"):
                continue
            text = record["gold_typed_facts"]["problem_text"]
            if norm_exact_text(text) in exact or skeleton_key(text) in skeleton:
                exclusions["KNOWN_SOURCE_OVERLAP"] += 1
                continue
            row, error = qualify(record,gen)
            if row:
                fresh.append(row)
            else:
                exclusions[error] += 1
        args.output.mkdir()
        out = args.output/"holdout.jsonl"
        gen["json_rows"](out,fresh)
        gen["dump"](args.output/"manifest.json",{
            "scope":"CURVED_JOINT_TARGET_HOLDOUT_SUPPLEMENT","scorer_change":"Scene display notation is (P), while canonical plane name is P.",
            "count":len(fresh),"exclusions":dict(exclusions),"artifacts":{out.name:gen["digest"](out)}
        })
        print("Curved construction supplement",len(fresh),dict(exclusions))
        return
    source = args.p8/"verified-learning-data/learning_data_candidates.jsonl"
    records = read_lines(source)
    old_gen_manifest = json.loads((args.p8/"qualification/learning-data-manifest.json").read_text(encoding="utf-8"))
    assert gen["digest"](source)==old_gen_manifest["artifacts"][source.name]["sha256"]
    eligible, excluded, receipt_rows = defaultdict(list), Counter(), []
    fresh, fresh_exclusions = [], Counter()
    verified_p8 = [row for row in records if gen["verified"](row["verification"])]
    assert len(verified_p8)==old_gen_manifest["verified"]
    for record in verified_p8:
        row, error = qualify(record,gen)
        if row:
            overlaps = record.get("public_or_legacy_overlap") or record.get("cross_group_skeleton") or record.get("exact_duplicate")
            if overlaps or record["disposition"] == "quarantine":
                status = "PRIOR_QUARANTINE_OR_OVERLAP"
            elif not any(row["capability"].values()):
                status = "LEGACY_OR_REPLAY_ONLY"
            else:
                status = "REQUALIFIED_NOVEL_TARGET"
                eligible[row["group"]].append(row)
        else:
            status = error
        receipt_rows.append({"case_id":record["case_id"],"group":record["structural_group"],
                             "prior_disposition":record["disposition"],"representable_and_verified":bool(row),
                             "legacy_compact_eligible":record.get("compact_training_eligible"),"disposition":status})
        excluded[status]+=1
    _, public_exact, public_skeleton = gen["exclusion_index"](args.model_storage)
    recovery_exact = {norm_exact_text(r["gold_typed_facts"]["problem_text"]) for r in records}
    recovery_skeleton = {skeleton_key(r["gold_typed_facts"]["problem_text"]) for r in records}
    for record in fresh_cases(gen):
        text = record["gold_typed_facts"]["problem_text"]
        if norm_exact_text(text) in recovery_exact or skeleton_key(text) in recovery_skeleton or (
                norm_exact_text(text) in public_exact or skeleton_key(text) in public_skeleton):
            fresh_exclusions["KNOWN_SOURCE_OVERLAP"] += 1
            continue
        row, error=qualify(record,gen)
        if error:
            fresh_exclusions[error]+=1
        else:
            fresh.append(row)
    # Move complete structural groups, rather than individual paraphrases.
    validation_groups = {
        "tetrahedron/midpoint_triangle","square_pyramid/intersection_line","right_prism/midpoint_construction",
        "cylinder/volume+area","cone/volume","sphere/area",
    } & eligible.keys()
    train = [r for g,rows in eligible.items() if g not in validation_groups for r in rows]
    validation = [r for g,rows in eligible.items() if g in validation_groups for r in rows]
    holdout_exact = {norm_exact_text(row["text"]) for row in fresh}
    train_overlap = {norm_exact_text(row["text"]) for row in train+validation} & holdout_exact
    assert not train_overlap and {r["group"] for r in fresh}.isdisjoint(eligible)
    # Reuse a small vetted Phase 8 learned-label split for legacy replay.
    legacy_path = args.p8/"qualification/trial-data/train_v11.jsonl"
    legacy = [r for i,r in enumerate(read_lines(legacy_path)) if i%4==0]
    assert len(legacy)==8
    args.output.mkdir()
    out = args.output
    for name, rows in (("train",train),("validation",validation),("holdout",fresh)):
        gen["json_rows"](out/(name+".jsonl"),rows)
    gen["json_rows"](out/"train_v11.jsonl",[messages(r) for r in train]+legacy)
    gen["json_rows"](out/"val_v11.jsonl",[messages(r) for r in validation])
    gen["json_rows"](out/"reeligibility.jsonl",receipt_rows)
    summary = {
        "schema":"model1-representation-learning/1","source_sha256":gen["digest"](source),"verified_p8_read":len(verified_p8),
        "newly_representable":sum(r["representable_and_verified"] and not r["legacy_compact_eligible"] for r in receipt_rows),
        "reeligibility":dict(excluded),"fail_closed_fresh_exclusions":dict(fresh_exclusions),
        "train":len(train),"validation":len(validation),"holdout":len(fresh),"legacy_replay":len(legacy),
        "heldout_source_class":"New SS1-authored joint targets using known host families; not H-1.",
        "protected_ss2_overlap":"NOT_MEASURED","protected_data_opened":False,
        "groups":{k:sorted({r["group"] for r in rows}) for k,rows in (("train",train),("validation",validation),("holdout",fresh))},
        "capabilities":{k:dict(Counter(cap for row in rows for cap,value in row["capability"].items() if value))
                        for k,rows in (("train",train),("validation",validation),("holdout",fresh))},
        "artifacts":{f.name:gen["digest"](f) for f in sorted(out.glob("*.jsonl"))},
    }
    gen["dump"](out/"manifest.json",summary)
    print({k:summary[k] for k in ("verified_p8_read","newly_representable","train","validation","holdout","legacy_replay","capabilities")})


if __name__ == "__main__":
    main()
