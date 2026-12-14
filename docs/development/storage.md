# Storage Governance & Link-Safe Operations

> Shared datasets, models, evaluation evidence, and runtime caches live outside Git under `<storage_root>` (`AXO_STORAGE_ROOT`), tracked in `<storage_root>/storage-manifest.json` and `governance/STORAGE_POLICY.md`.

## 1. Portable Runtime Path Resolution

- Product code **must not** hardcode developer home directories or fixed drive letters.
- Local SLM model discovery uses `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`.
- Test harnesses use `AXO_STORAGE_ROOT` resolved cleanly via `backend/conftest.py` (never embedding personal usernames, enforced by `backend/tests/test_finalization_hygiene.py`).

## 2. Protected Assets & Junction Compatibility

- **Protected Assets:** `.venv`, `frontend/node_modules`, Model 1 GGUF weights, Model 2 policy artifacts, sealed datasets (`94` VMMU unopened), `WT-RESEARCH` / historical evidence packages.
- **Compatibility Junction (`axo-slm`):** Retained under `JUNCTION_RETAINED_FOR_VENV_AND_RESEARCH_COMPATIBILITY` while downstream `.venv` / research scripts reference it; do not remove without re-verifying all consumers.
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
