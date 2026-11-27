# Shared contract reconciliation — Session 2 delta into WT3 (`1a7d0d408`)

**Written for:** reviewers of the merge commit. The earlier "0 code conflicts" assessment was made against Session 1
alone; against WT3 (which had its own P1–P4 edits) it no longer held. Measured on the real heads:
`git merge-tree --write-tree bdade3b20 00fd025e8` ⇒ 3 code + 4 docs conflicts.

## 1. Textual conflicts

| file | WT3 (P4) | Session 2 | resolution |
|---|---|---|---|
| `backend/app/ai/adapter4_route.py` | hook runs when `raw` is a dict **or** a `typed-fact-next/2` model | hook runs when `raw is not None`, passes `authority=r` | WT3's stricter guard + Session 2's call (both already fixed the real-path bug) |
| `construction/bridge.py` | one-line schema detection | same logic, commented | Session 2 form; P4 `length_unit` handling kept unchanged |
| `construction/integration.py` | `answers_agree` (string, then `binh_phuong` squared value) | exact three-state comparator | comparator (owner decision of the Session 2 closure); `answers_agree` removed; its P4 test now asserts the same radical contract through the comparator |
| 4 canonical docs | Candidate 159 entries | Session 2 closure entries | both kept, Session 2 above (newer); one Session 2 summary line that duplicated an existing one dropped from `AI_CONTEXT_BUNDLE.md` |

`main.py` and `CODE_INDEX.md` merged without conflict. `hybrid_offline.py`, `adaptive_input_router.py` and
`step_edit_router.py` were not touched by the delta; the interaction point (`hybrid_offline` →
`run_typed_fact_next_v2_route(extraction.payload)`) hands the validated model, which the bridge accepts.

## 2. Semantic conflicts found after the textual merge

1. **Numeric problems never attached** (found by WT3's P4 test). P4 made the bridge write `length_unit = "1"` for a
   problem without a symbolic unit; Hybrid writes `unit = None, dim = 0` for the same pure number. The comparator saw
   a unit mismatch ⇒ `UNKNOWN` ⇒ fail closed. Fix (comparator `/2`): `None`, `""` and `"1"` are one unit; two unitless
   values compare by coefficient (the matched goal family fixes the quantity kind); with a symbolic unit, dimension and
   unit must still agree. New rows in `test_answer_equivalence.py` include negatives (unitless different value ⇒
   `NOT_EQUIVALENT`; unitless vs `a` ⇒ `UNKNOWN`). False-equivalence probes after the fix: 0/212.
2. **`analyze_text` paired the wrong payload.** P4 added a Model 1 fallback, so the planner may run on an SLM payload
   while `parsed.payload` is `None`; the Adapter /4 pairing still used `parsed.payload`. Now it uses the payload the
   planner used.

## 3. Cache and runtime identity

- `semantic_environment_fingerprint` (P1) binds `INTEGRATION_ADAPTER_VERSION` and the operator contract, both unchanged
  ⇒ `lock_cache_identity.py --verify`: lock matches, `CACHE_VERSION 159`, environment `5de9df79…` (the Candidate 159
  value).
- Default mode: `ROUTE_D_CACHE_POLICY = "159:route-d"` (suffix empty when the hook is off).
- Experimental mode: suffix `:dyn:a1cf5cc9d008` (comparator `/2`, Scene3D bridge `/2`), different from Candidate 159's,
  so rows written by a Candidate 159 experimental process (Scene3D `/1`, the dihedral-ray defect) are never served.
- Execution mode (inline / process) is not identity: outputs are identical (`CONSTRUCTION_IPC_EXACTNESS_REPORT.json`).
