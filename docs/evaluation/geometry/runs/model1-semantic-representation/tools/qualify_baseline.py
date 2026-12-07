from pathlib import Path
import runpy,sys
old = next(Path("docs/evaluation/geometry/runs").glob("model1-learned-semantics/tools/qualify_runtime_attribution.py"))
loaded = runpy.run_path(str(old))
main = loaded["main"]
main.__globals__.update(
    SUBJECTS={"P6-C":"cfd1b19bd41dce3f21cef7b534b0f5889118a2c4","P8-S":"170251f706c3f7c9831a54eeb00ee02ab493977a"},
    ORDER=("P6-C","P8-S","P8-S","P6-C"),
)
main()
