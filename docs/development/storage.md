# Storage Governance & Link-Safe Operations

> Shared datasets, models, evaluation evidence, and runtime caches live outside Git under `<storage_root>` (`AXO_STORAGE_ROOT`), tracked in `<storage_root>/storage-manifest.json` and `governance/STORAGE_POLICY.md`.

## 1. Portable Runtime Path Resolution

- Product code **must not** hardcode developer home directories or fixed drive letters.
- Model 1 is found by `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()` from `LOCAL_SLM_CACHE_DIR` or `AXO_STORAGE_ROOT`; it never searches drives or profiles.
- Tests and scripts share one resolver, `backend/scripts/eval_tools/output_paths.py`. Script output goes to `<storage_root>/evidence/script-runs/<run>`, or to the system temp folder when no storage root exists, never into the checkout.

| Folder under `<storage_root>` | Holds | Needed on a server |
|---|---|---|
| `models/model1/` | `active_model.json`, `models/<key>/*.gguf`, `runtime/`, `archives/` (pinned llama.cpp builds) | Yes: the active GGUF, `active_model.json` and the runtime |
| `training/model1/`, `training/model2/` | base and merged weights, adapters, datasets, policy experience and labels | No |
| `research/`, `evidence/`, `archive/` | study inputs and results, acceptance evidence, closed material with manifests | No |
| `governance/`, `storage-manifest.json` | policy, handoff, asset registry | No |

The shipped Model 2 policy stays in the repository at `backend/app/simulation/construction/policy_artifacts/`; `training/model2/` never feeds the running product.

## 2. Protected Assets

- **Protected Assets:** `.venv`, `frontend/node_modules`, Model 1 GGUF weights, Model 2 policy artifacts, sealed datasets (`94` VMMU unopened), `WT-RESEARCH` / historical evidence packages.
- **Retired roots:** two earlier storage folders were merged into `<storage_root>`; `storage-manifest.json` (`path_migrations`) maps every old location to its new one for frozen research scripts. `backend/tests/test_repository_structure_guards.py` blocks the old names from returning to active code.
- **ACL-Protected Leftovers:** Legacy tool folders restricted by host ACLs must not be force-deleted with `takeown` or elevated ACL relaxation.

## 3. Mandatory 11-Step Link-Safe Directory & Worktree Cleanup

When retiring temporary directories, worktrees, or caches, execute the link-safe protocol from [`../../AGENTS.md`](../../AGENTS.md):

1. Check process ownership and open file handles before touching any directory.
2. Inspect `git worktree list --porcelain` and active agent sessions.
3. Walk directories **without recursing across symlinks/junctions** (`os.scandir` / `os.lstat`).
4. Resolve canonical link targets and classify every `protected_assets` path.
5. Verify checkpoints, provenance manifests, and restore checksums.
6. Verify target asset integrity before modifying links.
7. **Unlink junctions/symlinks first** (`[System.IO.Directory]::Delete($link, $false)` on Windows, or `os.unlink`/`os.rmdir` without recursion).
8. Only remove empty leftover directories with plain non-recursive calls once confirmed empty of protected targets.
9. Never run `rm -rf`, `Remove-Item -Recurse`, `shutil.rmtree`, or `git worktree remove` across an uninspected junction tree.
10. Re-verify canonical protected targets remain byte-intact after cleanup.
11. Update `<storage_root>/storage-manifest.json` and cleanup receipt.

For operational database backup/restore and Docker cache procedures, see [`../reference/configuration.md`](../reference/configuration.md).
