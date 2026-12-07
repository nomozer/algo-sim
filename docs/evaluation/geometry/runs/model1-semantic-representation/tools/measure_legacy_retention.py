"""Check the trial's retained competence on the existing IP3-41 V10 wire."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path

from app.ai import local_slm_runtime as lsr
from evaluate_model1_semantic_scoring import evaluate_ip3_41_isolation
from run_model1_phase4_comparative_eval import _apply_arm_env_p4, _arm_configs_p4

from evaluate_learning import EXPERIMENTAL, file_sha


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--runtime",required=True,type=Path)
    a=p.parse_args()
    cfg=_arm_configs_p4()["P4-R"]
    _apply_arm_env_p4(cfg)
    os.environ.update(LOCAL_SLM_B1_CLOSURE="1",ALLOW_LIVE_AI="0",AXO_DYNAMIC_CONSTRUCTION_MODE="off")
    spec=lsr._load_experimental_model_spec(EXPERIMENTAL)
    if not spec or spec.model_key!=EXPERIMENTAL or file_sha(Path(os.environ["LOCAL_SLM_MODEL_PATH"]))!=spec.sha256:
        p.error("Phase 9 experimental model identity mismatch.")
    lsr.LOCAL_SLM_MODELS[EXPERIMENTAL]=spec
    with a.output.open("x",encoding="utf-8",newline="\n") as f:
        active=lsr.LocalSlmRuntime(cache_dir=a.runtime,parallel_slots=1,threads=4)
        try:
            report=evaluate_ip3_41_isolation(model_key=EXPERIMENTAL,runtime=active,wire_format="compact_tuple_v10")
            json.dump({"model":EXPERIMENTAL,"model_sha256":spec.sha256,"results":report},f,ensure_ascii=False,indent=2)
            f.write("\n")
        finally:
            active.shutdown()


if __name__=="__main__":
    main()
