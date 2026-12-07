"""Compare extraction prompts on the shipped AxoV10-R tuple grammar."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from app.ai import local_slm_extractor as extractor
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.geometry_functions.typed_fact_next import parse_typed_fact_next_v2
from evaluate_model1_semantic_scoring import check_raw_source_gate, extract_atoms_from_payload
from run_model1_phase4_comparative_eval import LSR, V9_CLOSURE_MODE, _apply_arm_env_p4, _arm_configs_p4

RUN = Path(__file__).resolve().parents[1]
P7 = RUN.parent / "model1-compositional-semantics"
WIRE = "compact_tuple_v10"
CANDIDATE_INSTRUCTIONS = """Giữ địa chỉ mệnh đề gốc. Chỉ tên điểm viết trong đề mới được dùng trong tuple.
Điểm phụ có tên: trung điểm [cid,"mid",đoạn,tên], trọng tâm [cid,"cent",tam_giác,tên],
hình chiếu [cid,"proj",điểm,mặt_phẳng,tên]. Nếu một điểm phụ phụ thuộc điểm đã nêu,
dùng đúng tên điểm đó và giữ đủ cả hai định nghĩa. Diện tích tam giác là [cid,"area","XYZ"],
trong đó XYZ ghép đủ ba tên đỉnh mà câu hỏi chỉ rõ. Mỗi câu hỏi sinh đúng mục tiêu tương ứng.
Không thay điểm mô tả chưa được đặt tên bằng một đỉnh khác. Nếu tuple không biểu diễn được
điểm chưa có tên hay mục tiêu dựng thiết diện, báo [cid,"unsup"] trong u.
Ví dụ:
[0] Cho hình chóp Q.JKL có QJ vuông góc với (JKL) và QJ=2a.
[1] Gọi N là trung điểm QK.
[2] H là hình chiếu vuông góc của N lên mặt phẳng (JKL).
[3] Tính diện tích tam giác JLH.
-> {"s":[0,"pyr","Q.JKL",0],"r":[[0,"perp_lp","QJ","JKL"],[0,"len","QJ","2a"],[1,"mid","QK","N"],[2,"proj","N","JKL","H"]],"g":[[3,"area","JLH"]],"u":[]}"""

PROBES = [
    ("named-square-pyramid", "square_pyramid",
     "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
     "Gọi M là trung điểm SC. Gọi N là trung điểm SD. Tính diện tích tam giác MNA.", "a²√13"),
    ("named-right-prism", "right_prism",
     "Cho lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a và AA' = 6a. "
     "Gọi M là trung điểm BB'. Gọi H là hình chiếu vuông góc của M lên mặt phẳng (ABC). "
     "Tính diện tích tam giác AHC.", "4a²√3"),
    ("named-cube", "cube",
     "Cho hình lập phương EFGH.E'F'G'H' cạnh 4a. Gọi M là trung điểm EE'. "
     "Gọi N là trung điểm FF'. Tính diện tích tam giác GMN.", "4a²√5"),
    ("named-tetrahedron", "tetrahedron",
     "Cho tứ diện ABCD có AB, AC và AD đôi một vuông góc, AB = 6a, AC = 4a và AD = 8a. "
     "Gọi M là trung điểm BC. Gọi N là trung điểm BD. Tính diện tích tam giác AMN.", "a²√61"),
    ("construct-section-cube", "cube",
     "Cho hình lập phương ABCD.A'B'C'D' cạnh 3a. Dựng thiết diện của hình lập phương với mặt phẳng (AB'C).", None),
    ("contradictory-pyramid", "square_pyramid",
     "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA không vuông góc với (ABCD). "
     "Tính thể tích hình chóp S.ABCD.", None),
    ("ambiguous-prism", "right_prism",
     "Cho lăng trụ đứng KLM.K'L'M' có đáy KLM là tam giác đều cạnh 5a. "
     "Tính độ dài đoạn nối trung điểm của một cạnh bên và K.", None),
]


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def candidate_messages(messages):
    prefix = messages[0]["content"].split("Ví dụ 1:", 1)[0]
    return [{**messages[0], "content": prefix + CANDIDATE_INSTRUCTIONS}, *messages[1:]]


class CapturedRuntime(LSR.LocalSlmRuntime):
    def chat_completion_json(self, **kwargs):
        if self.arm == "named_dependency_prompt":
            kwargs["messages"] = candidate_messages(kwargs["messages"])
        start = len(self.calls)
        self.calls.append({
            "messages_sha256": digest(json.dumps(kwargs["messages"], ensure_ascii=False)),
            "grammar_sha256": digest(kwargs.get("grammar") or ""),
            "ctx": kwargs.get("ctx_size"),
            "max_tokens": kwargs.get("max_tokens"),
        })
        result = super().chat_completion_json(**kwargs)
        self.calls[start].update(
            raw=result.raw_content,
            prompt_tokens=result.prompt_tokens, completion_tokens=result.completion_tokens,
            inference_ms=result.inference_time_ms, finish_reason=result.finish_reason,
        )
        return result


def verified_reference(text, answer):
    parsed = parse_geometry_problem_locally(text, use_cache=False)
    gold = parsed.payload
    if not gold:
        return None, {"status": parsed.status, "reason": parsed.reason_code}
    result = run_typed_fact_next_v2_route(gold)
    answers = (result.route_d or {}).get("answers", {})
    receipt = {"status": result.status, "reason": result.code, "answers": answers}
    if result.status != "SERVED" or answer is not None and answer not in answers.values():
        return None, receipt
    return gold, receipt


def semantic_summary(payload):
    if not payload:
        return {}
    return {
        "premise_kinds": [item["kind"] for item in payload.get("premises", ())],
        "described_kinds": [item["kind"] for item in payload.get("described_points", ())],
        "math_goals": [
            [goal.get("goal_type") or goal["kind"], goal.get("target")]
            for goal in payload.get("math_goals", ())
        ],
        "simulation_goal_kinds": [item["kind"] for item in payload.get("simulation_goals", ())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--receipt-dir", type=Path, required=True)
    parser.add_argument("--labels", type=Path, help="Optional verified development rows only.")
    args = parser.parse_args()
    args.receipt_dir.mkdir()
    cases = [
        (row["case_id"], "square_pyramid", row["problem_text"], row["expected_oracles"][0])
        for row in json.loads((P7 / "inputs" / "development.json").read_text(encoding="utf-8"))
        if row["expected_outcome"] == "SERVED"
    ]
    cases.extend(PROBES)
    additional = {}
    if args.labels:
        label_data = json.loads(args.labels.read_text(encoding="utf-8"))
        for row in label_data:
            if row["split"] != "development":
                parser.error("Ablation labels must belong to development.")
            gold = row["typed_fact_next"]
            check = run_typed_fact_next_v2_route(gold)
            if check.status != "SERVED":
                parser.error(f"Development label {row['case_id']} is not executable.")
            additional[row["case_id"]] = gold
            cases.append((row["case_id"], row["host_family"], row["problem_text"], None))
    arm = _arm_configs_p4()["P4-R"]
    _apply_arm_env_p4(arm)
    os.environ.update(LOCAL_SLM_B1_CLOSURE="1", ALLOW_LIVE_AI="0", LOCAL_SLM_SERVER_SLOTS="1")
    runtime = CapturedRuntime(cache_dir=args.runtime)
    rows = []
    source_gold = {}
    try:
        for index, (case_id, host, text, answer) in enumerate(cases):
            if case_id in additional:
                gold, gold_receipt = additional[case_id], {"status": "VERIFIED_PROVIDED_LABEL"}
            else:
                gold, gold_receipt = verified_reference(text, answer)
            source_gold[case_id] = gold
            arms = ["current_prompt", "named_dependency_prompt"]
            if index % 2:
                arms.reverse()
            for arm_name in arms:
                runtime.arm = arm_name
                runtime.calls = []
                result = extractor.run_local_slm_extraction(
                    text, runtime=runtime, model_key=arm["model_key"], allow_download=False,
                    use_cache=False, cache_prompt=False, allow_parser_reconcile=False,
                    wire_format=WIRE, strategy="compact_clause", closure_mode=V9_CLOSURE_MODE,
                    recovery_mode="off", normalizer_version="v4", threads=4,
                )
                payload = result.canonical_payload
                gate_ok, gate_code = (
                    check_raw_source_gate(result.norm_text, payload) if result.ok else (False, result.reason_code)
                )
                route = run_typed_fact_next_v2_route(payload) if gate_ok else None
                attempts = [{**{key: value for key, value in call.items() if key != "raw"},
                             "raw_sha256": digest(call["raw"]) if "raw" in call else None}
                            for call in runtime.calls]
                if payload:
                    parse_typed_fact_next_v2(payload)
                gold_atoms = set(extract_atoms_from_payload(gold)[0]) if gold else None
                pred_atoms = set(extract_atoms_from_payload(payload)[0]) if payload else set()
                row = {
                    "case_id": case_id, "host_family": host, "arm": arm_name,
                    "reference": gold_receipt, "reference_semantics": semantic_summary(gold),
                    "raw_attempts": attempts, "raw_json": any("raw" in call for call in runtime.calls),
                    "canonical_schema_valid": bool(payload),
                    "semantic_atom_match": (gold_atoms == pred_atoms) if gold_atoms is not None else None,
                    "matched_atoms": len(gold_atoms & pred_atoms) if gold_atoms is not None else None,
                    "semantic_atoms_expected": len(gold_atoms) if gold_atoms is not None else None,
                    "semantic_atoms_extracted": len(pred_atoms),
                    "semantics": semantic_summary(payload),
                    "source_gate": gate_ok, "reason": gate_code,
                    "kernel_status": route.status if route else "NOT_REACHED",
                    "kernel_reason": route.code if route else None,
                    "construction": "NOT_MEASURED",
                }
                rows.append(row)
                with (args.receipt_dir / "private_raw.jsonl").open("a", encoding="utf-8") as output:
                    output.write(json.dumps({"case_id": case_id, "arm": arm_name, "calls": runtime.calls,
                                             "lowered_payload": payload}, ensure_ascii=False) + "\n")
                print(case_id, arm_name, gate_ok, gate_code, row["matched_atoms"], flush=True)
    finally:
        runtime.shutdown()
    record = {
        "schema": "model1-learned-extraction-ablation/1",
        "scope": "EXPOSED_DEVELOPMENT_ONLY",
        "subject": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "model_key": arm["model_key"], "model_sha256": LSR.resolve_local_slm_model_spec(arm["model_key"]).sha256,
        "semantic_fingerprint": LSR.compute_model1_semantic_fingerprint(),
        "source_gold_sha256": digest(json.dumps(source_gold, ensure_ascii=False, sort_keys=True)),
        "inputs": {"slots": 1, "threads": 4, "policy": "p4", "one_shot": True, "wire": WIRE,
                   "reconciliation": False, "result_cache": False, "prompt_cache": False,
                   "external_ai_calls": 0, "run_order": "AB/BA by case"},
        "rows": rows,
    }
    (args.receipt_dir / "results.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                                                    encoding="utf-8")
    (args.receipt_dir / "reference.json").write_text(json.dumps(source_gold, ensure_ascii=False, indent=2) + "\n",
                                                      encoding="utf-8")


if __name__ == "__main__":
    main()
