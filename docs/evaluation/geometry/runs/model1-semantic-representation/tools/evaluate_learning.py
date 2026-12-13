"""Compare isolated wire outputs with exact labels and construction witnesses."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
from time import perf_counter

import sympy as sp

from app.ai import local_semantic_wire as wire, local_slm_extractor as lse, local_slm_runtime as lsr
from app.ai.hybrid_offline import HYBRID_INFRASTRUCTURE_CODES
from app.simulation.geometry_functions.typed_fact_next import parse_typed_fact_next_v2
from evaluate_model1_semantic_scoring import extract_atoms_from_payload
from run_model1_phase4_comparative_eval import _apply_arm_env_p4, _arm_configs_p4

from prepare_learning import generate_historical_context, read_lines

RUN = Path(__file__).resolve().parents[1]
V10 = "qwen3-0.6b-axo-v10r-q4_k_m"
EXPERIMENTAL = "qwen3-0.6b-axo-compact-refs-q4_k_m"


def file_sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def norm_sections(payload):
    spec = parse_typed_fact_next_v2(payload).model_dump(mode="json",exclude_defaults=True,exclude_none=True)
    aliases = {}
    identifiers = {
        "solids":"solid_id", "described_points":"described_id", "derived_sections":"section_id",
        "simulation_goals":"goal_id", "math_goals":"goal_id", "relations":"relation_id", "unresolved":"unresolved_id",
    }
    for key, ident in identifiers.items():
        if key not in ("solids","described_points","derived_sections"):
            continue
        aliases[key] = {item[ident]:str(i+1) for i,item in enumerate(spec.get(key,[]))}

    def normalize(value, field=""):
        if isinstance(value,list):
            return [normalize(x,field) for x in value]
        if isinstance(value,dict):
            return {k:normalize(v,k) for k,v in value.items() if k!="quote"}
        if isinstance(value,str):
            value = value.replace("′","'")
            if value.startswith("@"):
                return "@" + aliases["described_points"].get(value[1:],value[1:])
            scope, delim, name = value.partition("::")
            if delim:
                return aliases["solids"].get(scope,scope) + delim + name
            if field.endswith("solid_id") or field in {"solid","solid_a","solid_b","circumscribes","inscribed_in"}:
                return aliases["solids"].get(value,value)
            if field.endswith("section_id"):
                return aliases["derived_sections"].get(value,value)
        return value

    output = {}
    for key in (*identifiers,"premises"):
        rows = [normalize(v) for v in spec.get(key,[])]
        if ident := identifiers.get(key):
            for row in rows:
                row.pop(ident)
        output[key] = sorted(json.dumps(row,ensure_ascii=False,sort_keys=True) for row in rows)
    output["length_unit"]=spec.get("length_unit")
    return output


def structured_oracle(expected, formulas, actual, equivalent):
    """Check unit and exponent before comparing independent symbolic coefficients."""
    remaining = list(actual.values())
    if len(formulas) != len(remaining) or len(expected)!=len(remaining):
        return False
    for q, formula in formulas.items():
        expected_units = expected[q]["dim"], expected[q].get("unit")
        index = next((i for i, a in enumerate(remaining)
                      if (a["dim"],a.get("unit"))==expected_units and equivalent(a, sp.sympify(formula))),None)
        if index is None:
            return False
        remaining.pop(index)
    return not remaining


def scorer_selfcheck(gen):
    expected={"q1":{"coef":"6√7/2","dim":2,"unit":"a"}}
    formula={"q1":"3*sqrt(7)"}
    ok={"q2":{"coef":"3√7","dim":2,"unit":"a"}}
    assert structured_oracle(expected,formula,ok,gen["equivalent_number"])
    for change in ({"dim":3},{"unit":None},{"coef":"4√7"}):
        assert not structured_oracle(expected,formula,{"q2":{**ok["q2"],**change}},gen["equivalent_number"])
    gold, answer, witnesses = gen["polyhedron"]("right_prism", "midpoint_construction",0)
    result = gen["verify"](gold, answer, witnesses)
    assert result["exact_match"] and result["witness_checks"] == [True] and result["answer_exact"] == {}
    assert structured_oracle({},{},{},gen["equivalent_number"])
    encoded = json.loads(json.dumps(wire.encode(gold)).replace('"s1"','"different"'))
    other = wire.lower(gold["problem_text"].replace("'","′"),json.dumps(encoded).replace("'","′"))
    assert norm_sections(gold)==norm_sections(other)


class RecordingRuntime(lsr.LocalSlmRuntime):
    last = None

    def chat_completion_json(self, **kwargs):
        self.last = None
        self.last = super().chat_completion_json(**kwargs)
        return self.last


def evaluate_row(row, active, model, mode, gen):
    source = row["text"]
    active.last = None
    start = perf_counter()
    payload = None
    reason = None
    try:
        if mode=="refs":
            if lse.detect_prompt_injection(source):
                raise wire.WireError("Input is not a plain geometry request.")
            result = active.chat_completion_json(messages=wire.build_messages(source),grammar=wire.build_grammar(),
                model_key=model,ctx_size=1536,max_tokens=400,threads=4,cache_prompt=False,allow_download=False,timeout_s=30)
            if result.finish_reason=="length":
                raise wire.WireError("Truncated geometry output.")
            payload = wire.lower(source,result.raw_content)
        else:
            result = lse.run_local_slm_extraction(source,runtime=active,model_key=model,allow_download=False,
                use_cache=False,cache_prompt=False,allow_parser_reconcile=False,wire_format="compact_tuple_v10",
                strategy="compact_clause",closure_mode=lse.V9_CLOSURE_MODE,recovery_mode="off",
                normalizer_version="v4",threads=4)
            payload, reason = result.canonical_payload,result.reason_code
    except lsr.LocalSlmRuntimeError as exc:
        reason = exc.reason_code
    except ValueError as exc:
        reason = getattr(exc,"code", "WIRE_VALIDATION_REFUSED")
    after_lower = perf_counter()
    trace = active.last
    src_ok, source_reason = gen["check_raw_source_gate"](source,payload)
    live = gen["run_typed_fact_next_v2_route"](payload) if payload else None
    status = live.status if live else "NOT_REACHED"
    reason = reason or (live.code if live else source_reason)
    sem = norm_sections(payload) if payload else {}
    gold = norm_sections(row["canonical"])
    correct_fields = [key for key in gold if key in sem and sem[key] == gold[key]]
    expected = row["expected_status"]
    answer = False
    witnesses = False
    if live and status=="SERVED":
        answer = structured_oracle(row["oracle"],row["exact_oracle_formulas"],live.answer_exact,gen["equivalent_number"])
        response = gen["build_adapter4_response"](live,source)
        scene = (response.get("envelope") or {}).get("scene3d") or {}
        objects = {o["id"]:o for o in scene.get("objects",[])}
        try:
            witnesses = bool(objects) and all(gen["verify_witness"](w,response,objects) for w in row["witnesses"])
        except (KeyError,ValueError,TypeError,ZeroDivisionError):
            witnesses = False
    correct = (src_ok and answer and witnesses and expected=="SERVED") or (
        expected=="REFUSED" and status=="REFUSED" and reason==row["refusal_code"] and not live.scene3d
    )
    reference_atoms = set(extract_atoms_from_payload(row["canonical"])[0])
    predicted_atoms = set(extract_atoms_from_payload(payload)[0]) if payload else set()
    return {
        "case_id":row["case_id"],"group":row["group"],"capability":row["capability"],"expected_status":expected,
        "schema_valid":bool(payload),"raw_json":bool(trace and isinstance(trace.parsed_json,dict)),
        "reason":reason,"source_gate":src_ok,"status":status,"oracle":answer,"witnesses":witnesses,
        "correct_route":correct,"wrong_served":status=="SERVED" and not correct,"equivalent_semantics":sem==gold,
        "correct_sections":correct_fields, "predicted_atoms":len(predicted_atoms),"matched_atoms":len(predicted_atoms & reference_atoms),
        "expected_atoms":len(reference_atoms),"prompt_tokens":trace.prompt_tokens if trace else None,
        "completion_tokens":trace.completion_tokens if trace else None,"finish_reason":trace.finish_reason if trace else None,
        "prefill_ms":trace.prompt_eval_ms if trace else None,"decode_ms":trace.token_gen_ms if trace else None,
        "native_ms":trace.inference_time_ms if trace else None,"queue_ms":trace.queue_wait_ms if trace else None,
        "rss_mib":trace.server_rss_mib if trace else None,"ctx":trace.ctx_size if trace else None,
        "extraction_ms":round((after_lower-start)*1000,3),"total_ms":round((perf_counter()-start)*1000,3),
        "raw_sha256":sha256(trace.raw_content.encode("utf-8")).hexdigest() if trace else None,
        # Only verified semantic payloads are retained in the governed study
        # receipt. Native raw responses stay out of corpus and Git.
        "grounded_payload":payload if src_ok else None,
    }


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--labels",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--mode",choices=("refs","v10"),required=True)
    p.add_argument("--model",default=V10)
    p.add_argument("--limit",type=int)
    args=p.parse_args()
    gen=generate_historical_context()
    scorer_selfcheck(gen)
    cfg=_arm_configs_p4()["P4-R"]
    _apply_arm_env_p4(cfg)
    os.environ.update(LOCAL_SLM_B1_CLOSURE="1", ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off")
    if args.model!=V10:
        spec=lsr._load_experimental_model_spec(args.model)
        weights=Path(os.environ["LOCAL_SLM_MODEL_PATH"])
        if not spec or spec.model_key!=args.model or spec.role!="experimental" or file_sha(weights)!=spec.sha256:
            raise ValueError("Experimental GGUF does not match its spec.")
        lsr.LOCAL_SLM_MODELS[args.model]=spec
    spec=lsr.resolve_local_slm_model_spec(args.model)
    active=RecordingRuntime(cache_dir=args.runtime,parallel_slots=1,threads=4)
    rows=read_lines(args.labels)
    rows=rows[:args.limit] if args.limit else rows
    manifest=args.labels.with_name("manifest.json")
    label_sha=file_sha(args.labels)
    if manifest.is_file():
        expected=json.loads(manifest.read_text(encoding="utf-8"))["artifacts"][args.labels.name]
        if expected!=label_sha:
            raise ValueError("Evaluation label digest mismatch")
    if args.labels.name == "holdout.jsonl":
        lock = json.loads((RUN/"inputs/internal-holdout.lock.json").read_text(encoding="utf-8"))
        sources = {
            "scorer_sha256":Path(__file__),
            "wire_sha256":Path(wire.__file__),
        }
        if (label_sha not in lock["holdout_sha256"].values()
                or any(sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=lock[name] for name,f in sources.items())
                or args.limit is not None):
            raise ValueError("Holdout protocol, wire or scorer differs from the lock.")
    measured=[]
    with args.output.open("x",encoding="utf-8",newline="\n") as output:
        try:
            for row in rows:
                matched=evaluate_row(row,active,args.model,args.mode,gen)
                measured.append(matched)
                print(matched["case_id"],matched["status"],matched["source_gate"],matched["correct_route"],matched["reason"],flush=True)
        finally:
            active.shutdown()
        json.dump({"schema":"model1-representation-isolation/1","model":args.model,"model_sha256":spec.sha256,
                   "mode":args.mode,"label_sha256":label_sha,"grammar_sha256":sha256(wire.build_grammar().encode()).hexdigest()
                   if args.mode=="refs" else None,"scorer_check":"PASS","reconciliation":False,"recovery":False,
                   "prompt_cache":False,"result_cache":False,"rows":measured,
                   "infrastructure_count":sum(r["reason"] in HYBRID_INFRASTRUCTURE_CODES for r in measured)},output,ensure_ascii=False,indent=2)
        output.write("\n")


if __name__=="__main__":
    main()
