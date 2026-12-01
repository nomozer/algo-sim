# Model 2 — trainability audit (Needle 3) and architecture decision

Merges deliverables `MODEL2_TRAINABILITY_AUDIT.md` and `MODEL2_ARCHITECTURE_DECISION.md`.

## 1. Needle 3 training feasibility

Sources: the official pages were read on 2026-11-26 (HF model card + file tree, `cactus-compute/cactus` README),
plus the locally installed package metadata in `%LOCALAPPDATA%/axo-slm/needle3-venv`.

| Question | Finding | Source |
|---|---|---|
| Trainable checkpoint published? | Yes: `checkpoints/needle3.safetensors` ("20-layer base"), separate from the 35.3 MB `needle3.cact` inference artifact | HF tree / model card |
| Training pipeline | `cactus-compute[train]` extra; README says "Fine-tune Needle or Whistle with `cactus-compute[train]`" and links a blog guide (not an API reference) | GitHub README |
| Framework | Local metadata of `cactus-compute==4.2.6`: `train` extra = `jax`, `jaxlib`, `flax>=0.10.2`, `optax`, `safetensors`, `sentencepiece`; GPU only through `jax[cuda12]` | `importlib.metadata` |
| Training code installed locally | No — the 4.2.6 install has no `train` module files | `distribution.files` |
| LoRA / adapters | NOT STATED | — |
| Trained weights → `.cact` | NOT DOCUMENTED (only a commit title mentions `needle build --layers`) | HF history |
| License | Apache-2.0 (weights + runtime) | HF metadata, README |

Local constraints: Windows 11, GTX 1650 4 GB. JAX CUDA wheels are not available for native Windows, so a
Needle fine-tune would be CPU-JAX (or require WSL), would need a separate ~240 MB checkpoint download and an
undocumented `.cact` export step before the existing worker could load it.

There is also an architectural mismatch. The measured warm cost is 311.6 ms per decision
(`MODEL2_FAIR_COMPARISON.json`). A search-time policy is called once per expanded state; mean first-plan search
is 2.5–3 expansions and full multi-plan search is 15–20 expansions per problem, so each plan would carry a
multi-second policy overhead. The prompt-based Needle interface also operates on finished presentation steps,
not on planner candidates.

**`NEEDLE3_TRAINING_FEASIBILITY = UNSUPPORTED_OR_NOT_VERIFIED`**. Upstream says a pipeline exists, but this
machine does not have it, and the export to the deployed format is undocumented. No Needle weights were modified.
Arm F (fine-tuned Needle 3) was not run.

## 2. Architecture decision

Model 2 is a **ranker over the planner's own candidate actions** that is used as a priority offset inside the
existing best-first search (`planner.py`). It does not generate actions or coordinates. Candidates come from
`_generate_candidates` (dynamic, state- and goal-dependent; no per-problem scripts). Every child is produced by
`execute_operator` (exact kernel) and every plan is replayed L0–L4 by `verify_full_proof_and_scene`.

Candidates compared, smallest first (preregistered grid, selection by dev listwise loss):

| Architecture | Params | Train top-1 useful | Dev top-1 useful | Dev listwise loss | Train time |
|---|---:|---:|---:|---:|---:|
| linear, lr 0.01 | 70 | 0.915 | 0.614 | 1.300 | 1.5 s |
| **linear, lr 0.003 (selected)** | **70** | 0.918 | **0.810** | **0.821** | 1.5 s |
| MLP 16 tanh, lr 0.01 | 1137 | 0.985 | 0.822 | 1.633 | 15.8 s |
| MLP 16 tanh, lr 0.003 | 1137 | 0.991 | 0.791 | 1.796 | 15.3 s |

The MLP overfits the four training families (train ≈ 0.99, higher dev loss). With ~330–480 rankable
training states, the linear model is the evidence-supported choice. GNN or Transformer models were not
tried, because the smallest model already reaches the decision boundary that the data supports.
A small SLM was also not tried: the action space is closed and enumerated, so free-text generation adds risk
without adding capability.

Properties against the targets in prompt §21:

| Target | Proposed | Measured |
|---|---|---|
| Parameters | < 1 M | 70 |
| Artifact | < 10 MB | ≈ 6.6 KB JSON |
| Warm inference per decision | < 10 ms | see `MODEL2_PERFORMANCE_AND_RESOURCE_REPORT.json` |
| GPU at deployment | none | none, pure-Python stdlib inference |
| Production dependencies | minimal | 0 new (stdlib `json`, `math`, `hashlib`) |
| Reproducible training | yes | bit-identical weights on retrain (`weights_sha256` match; V2 file sha match) |

Feature schema `construction-policy-features/1` (69 features) contains operator one-hot, operator category,
generating goal kind, origin/pending flags, counts of inputs that are goal operands / auxiliary / derived /
created by the last step, how often the operator was already used, depth, auxiliary count, pending count,
unmet goals, the planner's structural heuristic, log sibling count, and presence bits for 10 witness relations.
It contains no vertex names, coordinates, metric, answers, oracle values or case ids. Renaming invariance is
pinned by `test_features_are_label_invariant_under_vertex_renaming`.
