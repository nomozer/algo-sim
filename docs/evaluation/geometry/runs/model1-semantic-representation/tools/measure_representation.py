"""Measure encoded size, GBNF size, token cost and bounded lowering."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from time import perf_counter
import tracemalloc

from tokenizers import Tokenizer

from app.ai import local_semantic_wire as wire, local_slm_extractor as v10
from prepare_learning import read_lines


def stats(values):
    data=sorted(values)
    return {"count":len(data),"p50":round(data[ceil(.50*len(data))-1],3),"p95":round(data[ceil(.95*len(data))-1],3),
            "minimum":round(data[0],3),"maximum":round(data[-1],3)} if data else {"count":0}


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--learning",type=Path,required=True)
    p.add_argument("--p8",type=Path,required=True)
    p.add_argument("--tokenizer",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    tokenizer=Tokenizer.from_file(str(args.tokenizer))
    tokens=lambda text:len(tokenizer.encode(text,add_special_tokens=False).ids)
    old_data=args.p8/"verified-learning-data"
    gold={r["case_id"]:r["gold_typed_facts"] for r in read_lines(old_data/"learning_data_candidates.jsonl")}
    pairs=[]
    for split in ("train","validation"):
        for old in read_lines(old_data/f"learning_data_{split}.jsonl"):
            payload=gold[old["sample_id"]]
            source=payload["problem_text"]
            legacy=old["messages"][-1]["content"]
            extended=json.dumps(wire.encode(payload),ensure_ascii=False,separators=(",",":"))
            previous_ctx=v10.build_compact_clause_context(source)
            old_grammar=v10.build_compact_grammar_for_context(previous_ctx,closure_mode=v10.V9_CLOSURE_MODE,
                                                               wire_format="compact_tuple_v10")
            pairs.append({
                "case_id":old["sample_id"],"v10_completion_tokens":tokens(legacy),"refs_completion_tokens":tokens(extended),
                "v10_message_content_tokens":sum(tokens(m["content"]) for m in old["messages"][:-1]),
                "refs_message_content_tokens":sum(tokens(m["content"]) for m in wire.build_messages(source)),
                "v10_grammar_bytes":len(old_grammar.encode("utf-8")),
            })
    all_rows=[r for split in ("train","validation") for r in read_lines(args.learning/f"{split}.jsonl")]
    durations=[]
    sizes=[]
    for row in all_rows:
        raw=json.dumps(row["encoded"],ensure_ascii=False,separators=(",",":"))
        sizes.append(len(raw.encode("utf-8")))
        for _ in range(3):
            start=perf_counter()
            wire.lower(row["text"],raw)
            durations.append((perf_counter()-start)*1000)
    largest=max(all_rows,key=lambda row:len(json.dumps(row["encoded"],ensure_ascii=False).encode("utf-8")))
    tracemalloc.start()
    wire.lower(largest["text"],json.dumps(largest["encoded"],ensure_ascii=False,separators=(",",":")))
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    doc={"corpus":"Phase 8 V10-representable pairs; Phase 9 train/validation for extended lowering",
         "tokenizer_sha256":sha256(args.tokenizer.read_bytes()).hexdigest(),"token_count_scope":"Content without chat template",
         "grammar_sha256":sha256(wire.build_grammar().encode()).hexdigest(),
         "refs_grammar_bytes":len(wire.build_grammar().encode()),
         "paired":{f:stats([r[f] for r in pairs]) for f in pairs[0] if f!="case_id"},
         "lowering_ms":stats(durations),"encoded_bytes":stats(sizes),"traced_peak_bytes_largest":peak,
         "limits":{"max_wire_bytes":wire.MAX_WIRE_BYTES,"max_rows":wire.MAX_ROWS,"max_container_items":wire.MAX_CONTAINER_ITEMS,
                   "max_value_depth":wire.MAX_VALUE_DEPTH,"max_described_depth":wire.facts.MAX_DESCRIBED_DEPTH},
         "pairs":pairs}
    with args.output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(doc,f,indent=2)
        f.write("\n")
    print({k:v for k,v in doc.items() if k not in ("pairs","limits")})


if __name__=="__main__":
    main()
