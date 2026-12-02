# TypedFactNext Contract, Grounding & Local-First Closure Report

- **Run:** `local-first-cutover-completion`
- **Owner Scope:** Session 1 only (`backend/app/ai/typed_fact_next_extraction.py`, `backend/app/ai/local_curved_sphere_lowering.py`, `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/hybrid_offline.py`).
- **Session 2 Non-Overlap:** Zero edits to `local_geometry_parser.py`, `registry.py`, or `backend/app/simulation/construction/*.py`; zero edits to `GOAL_TARGET_ALTERNATIVES` or `MathGoalSpec._validate_goal_target` in `typed_fact_next.py` (pinned by `test_target_grammar_identity_recovery.py` and `test_cic_d1_locked_contract.py`).

## 1. Root-Cause Reconciliation (`21/21` Stage 2 Failures Closed Offline)

1. **`INVALID_MATH_GOAL` (`15/20` natural fallback cases: `tg_nf_01..10`, `tg_nf_12, 13, 16, 17, 19`)**
   - **Cause:** `GOAL_TARGET_ALTERNATIVES` requires `target={'solid': '<solid_id>'}` for whole-solid `radius`, `lateral_area`, and whole-solid sphere/total `area` (and also accepts `solid` for `volume`). Meanwhile, `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` only illustrated `target=['solid_id=s1']` (valid only for `volume`), omitted whole-solid `radius`/`lateral_area`/`area` target syntax, and lacked a curved-solid wire canonicalizer in `_repair_observed_wire_shapes`.
   - **Fix:**
     - Updated `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` (staying well within the `16,384`-byte prompt budget verified by `test_prompt_size_guard.py`) to require `target=['solid=<solid_id>']` for whole-solid `radius`, `lateral_area`, and sphere/total `area`, keeping `['section_id=sec1']` for sections and `['polygon=...']` for polygons.
     - Added `_repair_curved_solid_wire_shapes` (wire-only inside `_repair_observed_wire_shapes`, never bypassing `parse_typed_fact_next_v2` directly): rewrites `{'solid_id': sid}` -> `{'solid': sid}` ONLY when `sid` is a declared curved solid (`sphere`/`cone`/`cylinder`/`cone_frustum`) and `mg.quote` verbatim matches whole-solid wording without `"thiết diện"`. Negative twins (`n.sphere_lateral`, unqualified `Tính diện tích của hình trụ (T)`, `section_id`, `polygon`) are intentionally left unrewritten and fail closed.

2. **`BRIDGE_UNSUPPORTED_CURVED` (`4/20`: `tg_nf_14, 15, 18, 20`)**
   - **Cause:** `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` told Gemini to output `notation='()'` for curved solids without distinguishing named standalone solids (`(N)`, `(T)`, `(S)`) from unnamed hosted spheres. `typed_fact_next_bridge.py` + `registry.CURVED_NAME_PATTERN` require `(N)` / `(T)` / `(S)` / `S.O` / `O.O'` / `O` for standalone cones, cylinders, and spheres.
   - **Fix:** Updated prompt instruction to preserve named curved solid notations verbatim and added W2 notation recovery in `_repair_curved_solid_wire_shapes` ONLY when the solid declaration clause uniquely contains `(X)` right after `hình/khối nón`, `hình/khối trụ`, or `mặt/khối cầu`. Unnamed standalone curved solids without a name in source fail closed.

3. **`UNGROUNDED_VALUE` unit-stripping (`1/20`: `tg_nf_11`)**
   - **Cause:** Prompt set `length_unit='a'` while showing bare numeric examples (`'value=2'`), causing Gemini to strip `'a'` from `AB = 2a` -> `'2'`, which `Source Gate` (`kiem_nguon`) rightly refused as ungrounded.
   - **Fix:** Clarified in `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` that `'a'` must remain verbatim in every length argument (`'value=2a'`, `'value=a√3'`, `'radius=3a'`), and added W3 `_restore_symbolic_unit_a` under strict verbatim checks (restores `'v'` -> `'va'` ONLY when `length_unit=='a'`, the quote explicitly binds `<v>a`, and does NOT contain bare `= v`, leaving `wrong_value` failing closed as `UNGROUNDED_VALUE`).

4. **Local Capability Recovery (`20/20` `tg_nf_01..20` -> `0` Gemini calls in `local-first` / local parser)**
   - Added Session-1-owned `backend/app/ai/local_curved_sphere_lowering.py` integrated into `route_text_input` (`adaptive_input_router.py`), handling standalone curved solids (`cone`, `cylinder`, `sphere`) and hosted polyhedral spheres (`ngoại tiếp` / `nội tiếp`, delegated cleanly to `local_geometry_parser` via non-colliding polyhedral distance probes), validated strictly by `parse_typed_fact_next_v2`, `Source Gate`, `Bridge`, `Planner`, and `Exact Kernel`.
   - Complex curved phrasings (`thiết diện`, `đường sinh`, `đường kính`, `góc`, unnamed standalone solids, extra clauses) cleanly return `None` to escalate to Gemini in `local-first` without guessing. Missing-dimension cones/cylinders/spheres emit the declared partial solid so `Bridge`/`Source Gate` refuses deterministically as `MISSING_DIMENSION` (`insufficient_specification`, `0` AI calls).

5. **`tg_lp_ip3l04` (`1/1` direct live smoke refusal: `UNGROUNDED_VALUE`) & SLM Fallback Telemetry**
   - **Cause:** Comma-joined compound clause (`"...đáy UVWX là hình vuông cạnh 5, mặt bên KUV là tam giác đều và nằm trong mặt phẳng vuông góc với đáy (UVWX)"`) hit `UNGROUNDED_VALUE` on raw unsplit text, while local route succeeded (`125√3/6`) via `slm-verified-normalizer/4` (`VN05_SPLIT_MAT_BEN_CLAUSE`). Meanwhile `LiveHybridRun` & `AI_TYPED_FACT_FALLBACK` skipped `v4` clause normalization.
   - **Fix:** Applied verified `v4` clause normalization guarded by `any(s.rule_id.startswith("VN05_") for s in v4_norm.steps)` + `_verify_canonical_against_original_source` inside both `LiveHybridRun.run` and `route_text_input` Case 3, resolving `tg_lp_ip3l04` (`125√3/6`) without affecting any non-`VN05_` prompt or frozen `sim_only` transport fixture.
   - Preserved `prior_local_attempt` (`slm_invoked`, `slm_grounding_envelope`) inside `LocalFirstHybridRun.run` whenever local attempts fall through to `AI_TYPED_FACT_FALLBACK`.
