# Research Reproducibility Guide

> Exact verification procedures to reproduce **Candidate 168** (`research-candidate-168`), **Candidate 169**, **Candidate 170**, **Candidate 171**, **Candidate 172**, **Candidate 173**, **Candidate 174**, **Candidate 175**, **Candidate 176**, and **Candidate 177** without mutating frozen artifacts or research datasets.

## 1. Preserved Candidate Identities & Sync-Lock (`DANH TÍNH KHO MÃ`)

<!-- Sync-locked by backend/tests/test_current_state_identity.py -->
- **Product `CACHE_VERSION`:** `"185"` (`backend/app/main.py`, `frontend/vite.config.ts`; Final Product RC `28ef96dfa` on `chore/system-consolidation-release`, chain `80efc0ae9 → b5b5e843f → b6889e7d5 → af287e8cf → 29910e5f1 → 28ef96dfa`, controlled `VACL_MODE = "isolated_test"` active with immutable `v5_shipped`/`Rel98`, not yet frozen — the last frozen candidate, `177`, used `"180"`)
- **Registry Counts:** `len(_CHU_KY) = 12`, `len(_KIEU_DUNG) = 9`, `len(_KIEU_DO) = 7` (`app.simulation.semantic_program.ir_static_check`)

| Candidate | Role | Commit / Tag | `CACHE_VERSION` | `measured_system` Hash | `cache_identity.lock.json` Hash |
|---|---|---|---|---|---|
| **168** | Frozen research reference (pre-finalization) | Tag `research-candidate-168` → `0d12515989a7863344449bf13f0c8af72acb1098` (Freeze `52179f15dcb571603cd94bf22852f7ed64cd0d94`) | `"168"` (`187` files) | `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748` | `57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e` |
| **169** | Pre-finalization product & research baseline | Freeze `47330ae9b09139a05f4180a63d60e69e32eb55a9` (Product `d89b57b67619e64489ce996eeefddc2e59731318`) | `"169"` (`188` files) | `df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b` | `3637b39431fe80c531891a61b0ac14ea194d8262d4393fd005b82d8e1d389fbb` |
| **170** | System Finalization (`CACHE_VERSION = 170`) | Freeze `172a35e8a905d7a34a46a24585cc3c90c96e0459` (Product `3241b9628dc7228bf84fc304c2506258d1713406`) | `"170"` (`188` files) | `246ce4e26178091eea86fc440d47ee8a843310220a74a0dd056b395dfd0642c8` | `ebe9a3cc3a6d2b2a84596109e7ded9a92dd472706b4870f541d5e8ae733d8c34` |
| **171** | System Quality Closure (`CACHE_VERSION = 171`) | Freeze `d3d0ed6d83473585ab0c5733d0921332aaea0b60` (Product `26d3850ed1542c371dbf0eae00daaa701fdfecaf`) | `"171"` (`188` files) | `de166cea7c5ea70b6dcf172bbd51a6c9faea4d4a64a72a4633814d1249261da7` | `0e35e1c5e09e3cef816945509e0407acf0432f59b1b0000673860083ade9cc02` |
| **172** | Final Quality & Documentation Acceptance (`CACHE_VERSION = 172`) | Freeze `0146161916971395f4da4d39a453c5ef56c53fe6` (Product `0e7aa5ce31bed922da863111c5cfbf3239277316`, Candidate `fef087cabb716572c2dfb080b04b870e9fc7c32a`) | `"172"` (`188` files) | `f0adbffb40f4d58fbf0500f861d15aabbb5528fe6ec79e5a1a360ae79fbb56d2` | `e95ade7dbc97d8739a6afc3f7386edb34fe4cd8d107f2b8e9de2e155802b11a3` |
| **173** | Construction & Presentation Consolidation (`CACHE_VERSION = 173`) | Freeze `4418a28d057c5007160eb214f40c860efc33ea58` (Product `660bd94582628c5d5538009df2664caa397c0ebe`, Fixtures `617fd251282070d36b07fab331018fd248577c28`) | `"173"` (`188` files) | `62f92cace494b8b055c9dda3add72098c78c93279d8eee3fd4b4cdf6797cdfcd` | `74f117eed23d85975d88e6359719c9076e90381a9667055525335715fb452792` |
| **174** | Construction Quality & Release Closure (`CACHE_VERSION = 174`) | Freeze `8922d89a1760362813620fa3a73efe73adae5119` (Product `d3a067465e5d68f6b462c29dc15cd0b6c417f58d`) | `"174"` (`188` files) | `1cee5669728dbdec5517ac5e850ee3d024fd6751d66fd098e15218261c5df714` | `587680d17ea9827f4189d8a556a250df5e43c92488e242126500001e3375a2aa` |
| **175** | Construction Integrity & Release Closure (`CACHE_VERSION = 175`) | Freeze `6381ef782ae9d63e7f1f267488b7ab33a356973d` (Fixtures `ce7a6521f6b7b3018b8a01247c1d4208f0ba88d8`, Product `a6672a35c9ecc7d16e3bc0ee60c77a7cabc0d3f4`) | `"175"` (`188` files) | `87c0fca8712d8c4e697365dd57d078c75e551adb80013f3b42c5fefb3bc6f5d6` | `9d2c1143a47779d3f1edd904f414a76a04d1a3dd76d57dbf9c5e0ced5c5cedce` |
| **176** | Live Construction Integrity & Documentation Decoupling (`CACHE_VERSION = 176`) | Freeze `209ae2f35b6642e73cda249f181022110ecc474b` (Product `15933b8bc6c0a083305c678f1c8aefc8bbebfe2a`, frontend R1/V1/S1; first freeze `8f7ef244129b9c83058fcda4a3785de4061cd796` on Product `2b7790b58be93c2d4284941d3113163be1368931`, docs decoupling `482e64a06`) | `"176"` (`188` files) | `f77d2c6b082af7b05b764815a7f664383632949c4923a210443d3189ecc0dcd5` | `54dd0d413bb4829b5fd92cd004dd03c7f0970e67ddb6414372746937611632b0` |
| **177** | System Integrity & Repository Consolidation (`CACHE_VERSION = 180`) | Freeze `db8a9d8737e4f60122a416d314464ea1d9e37c9f` (Product `ab71b942d34cdbb05480a51e2ec4289eb94dd974`, frontend ⊥ selector, on backend product `37eb798a8c408575f768fa20ec3827ae26e60bca`; earlier 177 freezes `ddc2a35ff`, `5b20394ce`, `206c551d7`, `319f9bce6`, `cf85674b4`) | `"180"` (`188` files) | `f35e00d7ffb23e716d0f5ac71de4ac4f49a3a004c74e88cfa3bd26ea18705dce` | `4644c0f144de43315c448fdad40801f16b21d68bd7e9372de693053291f8b1ab` |

The frozen Candidate 177 cache lock is `4644c0f144de43315c448fdad40801f16b21d68bd7e9372de693053291f8b1ab` (`backend/cache_identity.lock.json` LF SHA-256 `5247984f222dbf986502310623869741487c585384a0bfb7e38526c155c24fd7`; `tree_hash = f35e00d7ffb23e716d0f5ac71de4ac4f49a3a004c74e88cfa3bd26ea18705dce`); its evidence (CHECKPOINT, gate logs, live every-step traces, contact sheets, orbit gate) lives under `<storage_root>/evidence/system-integrity-consolidation-c177/`. Candidate 176's lock was `54dd0d413bb4829b5fd92cd004dd03c7f0970e67ddb6414372746937611632b0` (LF SHA-256 `509c844865c65fdd8a377b5f91df47a7860b2a26ea2307d2272876a9f283a4b7`; `tree_hash = f77d2c6b082af7b05b764815a7f664383632949c4923a210443d3189ecc0dcd5`). Candidate 176 runtime evidence, gate logs, live every-step QA and contact sheets live under `<storage_root>/evidence/live-construction-integrity-c176/`; Candidate 175 evidence stays under `<storage_root>/evidence/construction-integrity-closure-c175/`.

**Re-verified on Final Product RC `28ef96dfa` (`2026-12-25`):** `freeze_evaluation_candidate.py --verify-historical` (`C177` `ab71b942d`, `188` files, `9/9` checks `true`, `mismatches=[]`), `run_historical_freeze_verification.py` (isolated `C166` + `C177` PASS on `b6889e7d5`, `0` diff in measured freeze files through `28ef96dfa`), `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), shipped `v5_shipped` (`bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`), frozen `Rel98` (`a5523217…` / `efc30dde…`), active Model 1 GGUF (`73f1484b…`), `lock_cache_identity.py --verify` (`CACHE_VERSION 185 · 6aa84adf43dc4531…`), and sealed `H-1` (`opened = 0`, `NOT_MEASURED`) all confirmed intact. RC & Docker Linux Gate E (`14/14 PASS`) evidence lives under `<storage_root>/evidence/release-finalization-v1/`.

Archived manifests live under [`semantic-benchmark/archive/`](semantic-benchmark/archive/).

Run the historical spot-check and classroom acceptance scripts from their measured revisions. Their archived inputs and report IDs describe those revisions. Current script names, run instructions and output locations are in the [testing guide](../development/testing.md).

## 2. Verification Commands (Read-Only)

```bash
# Run the freeze-bound tests at the frozen commits C166 and C177 (read from Git into a temporary folder, no worktree):
backend/.venv/Scripts/python.exe backend/scripts/run_historical_freeze_verification.py

# Check the sealed candidate record against Git history:
backend/.venv/Scripts/python.exe backend/scripts/freeze_evaluation_candidate.py --verify-historical --json

# Compare the working tree with the sealed candidate. This passes only at the freeze commit; on `main` or a later branch
# it reports the product changes made since then, which is not a failure of the frozen result.
backend/.venv/Scripts/python.exe backend/scripts/freeze_evaluation_candidate.py --verify --json

# Verify cache identity lock against live surface hashes & local active_model.json:
backend/.venv/Scripts/python.exe backend/scripts/lock_cache_identity.py --verify

# Verify preserved Candidate 168 tag:
git rev-parse "research-candidate-168^{}"
# Expected: 0d12515989a7863344449bf13f0c8af72acb1098
```

## 3. H-1 Independent Evaluation Integrity Boundary

- **Status:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`.
- **Rules:** Never open or tune against the `94` sealed VMMU samples, never re-label internal non-dev corpora as external `H-1`, and pre-register both Configuration A (Release Default: `AxoV9 Q4_K_M`, `b2`, `v9_dict`, `v5_shipped`) and Configuration B (Research Opt-In: `P11-r2 Q5_K_M`, `p4`, `capability_dual_v10_r2`, `Rel98` / `unified_rel98_consolidated`) via [`README.md`](README.md) before any future external H-1 run.
