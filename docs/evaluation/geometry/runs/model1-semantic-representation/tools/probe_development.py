"""Verify exposed composition labels and reproduce Phase 8 geometry boundary controls."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path

from app.ai import local_semantic_wire as wire
from app.ai.adaptive_input_router import route_text_input
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.ai.adapter4_route import run_typed_fact_next_v2_route

from prepare_learning import P8, generate_historical_context, qualify

FORMULAS = ("sqrt(13)","sqrt(22)","2*sqrt(13)","20/3","2*sqrt(13)")


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def shifted(t, edits):
    control=t
    for before,after in edits:
        assert before in control
        control=control.replace(before,after,1)
    routed=route_text_input(control,allow_live_ai=False)
    native=routed.local_parse_result.payload
    if routed.status!="SERVED" or not native:
        return {"control":routed.status,"control_code":routed.receipt.get("code")}
    payload=deepcopy(native)
    payload["problem_text"]=t
    for key in ("solids","premises","derived_sections","simulation_goals","math_goals"):
        for row in payload.get(key,[]):
            quote=row["quote"]
            for before,after in reversed(edits):
                if after and after in quote and quote not in t:
                    quote=quote.replace(after,before,1)
            assert quote in t
            row["quote"]=quote
    result=run_typed_fact_next_v2_route(payload)
    return {"control":routed.status,"control_code":routed.receipt.get("code"),
            "same_geometry_on_original":result.status,"original_code":result.code,
            "control_source_sha256":sha256(control.encode()).hexdigest(),
            "control_answers":routed.response["route_d"].get("answers")}


def offset_sphere(text):
    stem,plane,goal=text[:-1].split(". ")
    payload={"schema_version":"typed-fact-next/2","problem_text":text,"length_unit":"a",
        "solids":[{"solid_id":"s1","solid_type":"sphere","notation":"(Q)","center":"O","radius":"13a","quote":stem}],
        "derived_sections":[{"section_id":"x","target_solid_id":"s1","plane_name":"P","plane_kind":"at_distance_from_center",
                             "distance_from_center":"5a","quote":plane}],
        "simulation_goals":[{"kind":"construct_object","goal_id":"g1","target_solid_id":"s1","quote":stem},
                            {"kind":"construct_plane_section","goal_id":"g2","target_section_id":"x","quote":plane}],
        "math_goals":[{"kind":"measurement","goal_id":"q1","goal_type":"area","target":{"section_id":"x"},"quote":goal}]}
    result=run_typed_fact_next_v2_route(payload)
    return {"same_geometry_on_original":result.status,"original_code":result.code}


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--include-unserved",action="store_true",help="Keep an explicitly non-qualified D05 label for raw-extraction diagnostics.")
    a=p.parse_args()
    os.environ.update(LOCAL_SLM_P3_EXPANSION="1",LOCAL_SLM_B1_CLOSURE="1",ALLOW_LIVE_AI="0",
                      AXO_DYNAMIC_CONSTRUCTION_MODE="off",AXO_CONSTRUCTION_EXECUTION="inline")
    gen=generate_historical_context()
    a.output.mkdir()
    cases=read(P8.parent/"model1-compositional-semantics/inputs/development.json")[:5]
    found=[]
    excluded={}
    first=None
    for case,formula in zip(cases,FORMULAS,strict=True):
        source=case["problem_text"]
        payload=parse_geometry_problem_locally(source,use_cache=False).payload
        if first is None:
            first=deepcopy(payload)
        if payload is None and case["case_id"]=="P7_D05":
            payload=deepcopy(first)
            payload["problem_text"]=source
            point=next(x for x in payload["described_points"] if x.get("segment")==["S","C"])
            payload["described_points"]=[point]
            goal=payload["math_goals"][0]
            goal["target"]={"polygon":["A","@"+point["described_id"],"B"]}
            goal["quote"]=source.split(". ",1)[1][:-1]
        row,error=qualify({"case_id":case["case_id"],"host":"square_pyramid","structural_group":case["family"],
                           "gold_typed_facts":payload,"independent_exact_oracles":{"q1":formula},"witnesses":[]},gen)
        if row:
            found.append(row)
        else:
            excluded[case["case_id"]]=error
            if a.include_unserved and case["case_id"]=="P7_D05":
                found.append({
                    "case_id":case["case_id"],"group":case["family"],"text":source,"host":"square_pyramid",
                    "capability":{"anonymous_points":True},"canonical":payload,"encoded":wire.encode(payload),
                    "expected_status":"SERVED","refusal_code":error,"witnesses":[],
                    "exact_oracle_formulas":{"q1":formula},"oracle":{"q1":{"coef":"2√13","dim":2,"unit":"a"}},
                    "verified":False,"source_gate_label_status":"UNQUALIFIED_D05",
                })
    labels=a.output/"composition.jsonl"
    gen["json_rows"](labels,found)
    gen["dump"](a.output/"manifest.json",{"scope":"EXPOSED_PHASE7_DEVELOPMENT","count":len(found),"excluded":excluded,
                                        "artifacts":{labels.name:gen["digest"](labels)}})

    old=read(P8/"inputs/internal-holdout.json")["cases"]
    probes={
        "LEARN_E04":[("bán kính đáy 4a","bán kính đáy bằng 4a"),("chiều cao 9a","chiều cao bằng 9a")],
        "LEARN_E11":[("tứ diện bởi mặt phẳng","tứ diện cắt bởi mặt phẳng")],
        "LEARN_E13":[("chứa trục của hình nón và cắt","qua trục của hình nón cắt"),(" Dựng thiết diện.","")],
        "LEARN_E14":[(" Dựng thiết diện qua trục.","")],
        "LEARN_E40":[("đường kính bằng 18a","bán kính bằng 9a")],
    }
    results={}
    for case in old:
        cid=case["case_id"]
        if cid in probes:
            results[cid]=shifted(case["problem_text"],probes[cid])
        elif cid=="LEARN_E06":
            results[cid]=offset_sphere(case["problem_text"])
    gen["dump"](a.output/"geometry-boundaries.json",results)
    print(len(found),excluded,results)


if __name__=="__main__":
    main()
