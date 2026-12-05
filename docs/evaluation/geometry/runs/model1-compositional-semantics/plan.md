# Compositional semantic implementation plan

**Goal** Expand verified raw-text targets in SS1 and qualify the result against the accepted P6-C model and pinned SS2 CICESQ checkpoint.

**Design** Bind ordered operand lists through the existing described-point parser, its reversible state and TypedFactNext/2. Keep the Source Gate, exact witnesses and SS2 plan comparator as independent authorities.

- [x] Pin SS1 baseline and inspect committed SS2 GCE and CICESQ reports, runtime defaults and contract boundaries.
- [x] Reproduce parser failures with distinct source texts. Bind complete triangular operands, preserve nested source spans and reject incomplete or ambiguous lists.
- [x] Compare raw text on P6-C and the candidate. Record Kernel service, answer equivalence and attachment separately from the pinned SS2 archive.
- [x] Author source-grounded development examples and holdout labels. Verify development records and record overlap limitations.
- [x] Test the existing llama.cpp slot control with matched prompts and explicit context budgets. Compare validity, throughput, queue delay, latency and memory.
- [x] Run targeted regressions, check historical identity and package the eight deliverables for an SS1-only commit.

The shared Registry, Exact Kernel, planner, UI, shared model pointer and historical evidence remain outside implementation scope. The Phase 7 brief authorizes immediate scoped SS1 implementation and reserves shared-core adoption for a coordinated window.

## Replay entry points

- Use `evaluate_model1_capability_sync.py` with `regression`, `isolated` and `prospective` for the exact SS1 candidate. Use the Phase 5 and Phase 6 frozen scorers for their historical inputs.
- Use `verify_ss1_ss2_cross_compatibility.py --optimized-only --ss2-commit <pin>`. Concatenate the 73 capability-sync compatibility probes, 18 construction-semantics compatibility probes and eight development inputs in manifest order. Use each archived SS1 app tree ahead of the common tool directory in `PYTHONPATH`.
- Use this run's `tools/evaluate_composition.py` with the existing lock and a private runtime per subject. Run `tools/probe_raw_composition.py` with the verified candidate development receipt to check learned output separately.
- Run `tools/measure_slots.py` and the Phase 6 `tools/measure_linux.py` with new output paths, the pinned GGUF and pre-provisioned runtimes. Docker uses the existing local image, no network, and read-only mounts for source and weights. [Run identities](run.json)
