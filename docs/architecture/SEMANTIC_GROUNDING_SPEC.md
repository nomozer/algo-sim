# Semantic Grounding Specification — AXO Local-First Route (`/4` & `slm-verified-normalizer/4`)

> **Status:** Active design & runtime contract on WT3 (`feat/axo-coordinated-hybrid-integration`).  
> **Cache policy note:** `CACHE_VERSION` (`160`) is **not** bumped in this phase; cache/freeze lock re-anchoring is deferred to Phase 12 after the mandatory Phase 11 Owner Decision Checkpoint.

---

## 1. Normalizer Versioning (`slm-verified-normalizer/4`)

Implemented in [`backend/app/ai/slm_verified_normalizer.py`](../../backend/app/ai/slm_verified_normalizer.py):

- `SLM_VERIFIED_NORMALIZER_V4_VERSION = "slm-verified-normalizer/4"` is added alongside `V1` (`"slm-verified-normalizer/1"`), `V2` (`"slm-verified-normalizer/2"`), and `V3` (`"slm-verified-normalizer/3"`).
- Default normalizer selection inside the `/9` v9-closure local-first runtime is switched to `"v4"` in:
  - [`backend/app/ai/adaptive_input_router.py`](../../backend/app/ai/adaptive_input_router.py) (`route_text_input_local_slm`: recognizes `"v3"`/`"v4"`, defaults `eff_norm_arg = "v4"` when `is_v9_closure=True`)
  - [`backend/app/ai/local_slm_extractor.py`](../../backend/app/ai/local_slm_extractor.py) (`_compact_grounding_policy_version` and `run_local_slm_extraction`: defaults `eff_norm_ver = "v4"` when `is_v9_mode=True`)
  - [`backend/app/ai/hybrid_offline.py`](../../backend/app/ai/hybrid_offline.py) (`prepare_local_slm_v9_hybrid` and `LocalSlmV9HybridRun.run`: passes `normalizer_version='v4'` and hashes `SLM_VERIFIED_NORMALIZER_V4_VERSION`)
- **Backward invariance:** Explicit requests for `normalizer_version="v1"`, `"v2"`, or `"v3"` bypass every new Phase 3 rewrite (`use_v4=False`). Verified byte-identical on `2,301` geometry inputs (`4,602` comparisons across `v2` & `v3` against baseline commit `6d518e211`: `0` canonical text diffs, `0` rule-sequence diffs).

---

## 2. Single-Authority Grounding & Domain Rules (`A`–`E`)

### Rule A — Domain Profile Solid Modifiers & Dotted Cuboid ([`domain_profile.py`](../../backend/app/simulation/semantic_program/domain_profile.py))
- Extended `_NAMED_PYRAMID` (ONLY with explicit dotted vertex notation):
  - Pyramid modifiers between `chóp` and `<APEX>.<BASE>`: `(?:\s+(?:tam|tứ|ngũ|lục)\s+giác)?(?:\s+đều)?` (e.g., `"chóp tứ giác đều S.ABCD"`).
  - Dotted rectangular cuboid: `hộp\s+chữ\s+nhật\s+<PTS3-6>.<PTS3-6>` (e.g., `"hộp chữ nhật ABCD.A'B'C'D'"`).
- **Fail-closed:** Bare solid nouns without dotted notation (`"hộp chữ nhật"`, `"chóp tứ giác đều"`) and programming/decoy texts continue to return `out_of_scope` (`DOMAIN_NGOAI_PHAM_VI`).

### Rule B — Router Recoverable Conditional Fall-Through ([`adaptive_input_router.py`](../../backend/app/ai/adaptive_input_router.py))
- Added `_NORMALIZER_RECOVERABLE_GATE_CODES = frozenset({"CONDITIONAL_CLAUSE"})`.
- In `route_text_input_local_slm`, when `is_v9_closure` is active, `v3_norm.changed` is true, and the raw deterministic attempt (`det`) refuses with a code in `_NORMALIZER_RECOVERABLE_GATE_CODES`, execution falls through into the canonical `det_v3` re-check (which runs `_verify_canonical_against_original_source` + parser/Source Gate on `v3_norm.canonical_text`).
- `registry._DIEU_KIEN` is **not** widened. Conditional or negated wishes (`"Nếu muốn tính..."`, `"Muốn SA vuông góc..."`, `"Em không muốn tính..."`) remain `REFUSED`.

### Rule C1 — Span-Audited Surface Closure (`use_v4`-only rules in [`slm_verified_normalizer.py`](../../backend/app/ai/slm_verified_normalizer.py))
All new rules use `_apply_safe_sub(..., skip_if_cond_or_neg=True)` with Layer-1 entity and quantity conservation:
1. `VN02_COLLOQUIAL_HELP_OPENER`: strips leading `(Mọi người ơi[,]?\s*)?(giúp|giùm) (em|mình|tôi|tớ)( với)?\s*[,:]`.
2. `VN06_DROP_HELP_AFTER_VERB`: drops polite `(giúp|giùm|hộ) (mình|em|tôi|tớ)?` immediately after `Tính|Tìm|Xác định`.
3. `VN06_COLLOQUIAL_PARTICLE_TAIL` (`use_v4`): adds sentence/clause-final particle `nhỉ` before `[,.;?!]|$`.
4. `VN06_COLLOQUIAL_FINAL_VOI`: strips trailing `với` ONLY at the end of a request sentence (`Vẽ|Dựng|Mô phỏng|Tính|Tìm`), spanning dotted solid notations cleanly and preserving `với` after `góc|song song|trùng|cắt|bằng|vuông` (or mid-sentence prepositions such as `"vuông góc với (ABC)"`).
5. `VN06_CUBE_EDGE_BEFORE_NAME`: rewrites `(hình|khối) lập phương cạnh <VAL> tên <LBL4.LBL4>` → `... lập phương <LBL> có cạnh bằng <VAL>`.
6. `VN06_UNWRAP_PAREN_BASE`: rewrites `<SOLID> (đáy <BASE> là <shape...>) có/với ` → `<SOLID> có đáy <BASE> là <shape...>, ` strictly without nested parens and only when `<BASE>` matches the solid's base or top token.
7. `VN16_EMBEDDED_SIM_WITH_PREMISES` (`use_v4`): also admits `(cho|giúp|giùm) (mình|em|tôi|tớ)` after `Vẽ|Dựng|Mô phỏng`.
8. `VN17_QUESTION_FIRST_WITH_PREMISES` (`use_v4`): admits `đường chéo <SEG>` as a request-first object (canonicalized to `độ dài <SEG>`).
9. Post-split `VN10_COLLOQUIAL_BARE_VOL_GOAL` (`use_v4`): re-runs after `VN09_SPLIT_COORDINATED_GOALS` so trailing `, tính thể tích` rewritten to `. Tính thể tích` binds to the unique declared solid.

### Rule C2 — Entailed Redundant Clauses & Regular-Polygon Edge Binding ([`registry.py`](../../backend/app/simulation/geometry_functions/registry.py))
- Added `_C_ENTAIL` and `_khoi_keo_theo_entail` in both `_phan_tich_cau` / `_lien_ket_cau` and `_kiem_vung_tien_de`.
- **Truth Table (entailment accepted ONLY for matching declared solid, otherwise refused as opaque / unread):**

| Redundant Clause (`_C_ENTAIL`) | Required Bound Solid Evidence | Rejected Counterexamples |
|---|---|---|
| `các mặt bên (đều )?là hình chữ nhật` | `prism` with `right=True` | Pyramids, oblique prisms, `"các mặt bên là tam giác"` |
| `các cạnh bên (đều )?vuông góc với đáy/\(<BASE>\)` | `prism` with `right=True` (and plane equals `base` or `top`) | Pyramids, `"không vuông góc với đáy"`, mismatched plane |
| `các mặt (đều )?là hình vuông` | `prism(right=True)` with `len(base)==4`, `regular_polygon(base)`, AND cube cue `_LAP_PHUONG` in solid quote OR `lateral_edge == base_side` | Non-cube cuboids (`2 × 3 × 5`), rectangular bases |

- Extended `_lien_ket_khop` for `c.fn == "regular_polygon"` with `bd[0] == "seg"` ONLY when `frozenset(seg_pts) in _canh_cua(c.args.vertices)` (true boundary edges; diagonals like `AC = 2` on `ABCD` do **not** bind `regular_polygon.side`).

### Rule D — Opposite-Face Prism Center Proof ([`local_slm_extractor.py`](../../backend/app/ai/local_slm_extractor.py), [`registry.py`](../../backend/app/simulation/geometry_functions/registry.py))
- In `cent` validation (`local_slm_extractor.py`) and `_tam_da_giac_dung_nguon` (`registry.py`), when a face `poly` (e.g., `A'B'C'D'`) has no direct polygon prover, look up a declared prism (`prism` / `right_prism`) with matching vertex correspondence `zip(base, top)` whose **opposite** face has a verified prover (`regular_polygon`, `rectangle`, `rhombus`, `parallelogram`). Translate the prover's cyclic vertex order across `zip(base, top)` before taking the diagonal midpoint (or centroid for `len == 3`).
- Non-face 4-tuples (`AB'C'D`) and prisms without an opposite-face prover still raise `UNPROVED_POLYGON_CENTER`.

### Rule E — Undotted Tetrahedron Apex From Unique Perpendicular ([`local_geometry_parser.py`](../../backend/app/ai/local_geometry_parser.py))
- Added `_resolve_tetrahedron_apex_from_perpendicular(builder)` right before `_resolve_late_regular_polygon_dimension(builder)`.
- Applies **only** when `builder._undotted_tetrahedron` is true (`tứ diện ABCD` with no dot in source), the solid is a non-regular 4-vertex pyramid, and **exactly one** distinct vertex `apex` is identified by a `perpendicular_line_plane` premise `(line={X, Y}, plane=3 other vertices, |line ∩ plane| = 1, line ∪ plane = solid_pts)`.
- Updates `sol["notation"] = f"{apex}.{''.join(base_pts)}"`, `builder._primary_notation`, and `builder._base_vertices`. Dotted tetrahedra or conflicting perpendiculars remain unchanged (and fail closed if conflicting/underdetermined).

## 3. Phase C Surface Closure & Right-Prism Entailment (Run `production-runtime-default-cutover`)

1. **`_apply_v4_p13_surface_closure` (`use_v4`-only in [`slm_verified_normalizer.py`](../../backend/app/ai/slm_verified_normalizer.py)):**
   - `VN19_BARE_CUBOID_NOUN`: inserts missing `"hình "` before `"hộp chữ nhật <4pts>.<4pts>"` when not conditional/negated.
   - `VN19_COMPACT_DISTANCE`: expands `d(AB;CD)` / `d(P;(ABC))` / `d(P;AB)` into `"khoảng cách giữa ..."` / `"khoảng cách từ ... đến ..."` keeping exact operands.
   - `VN19_BASE_LABEL_SHAPE_COPULA`, `VN19_UNNAMED_BASE_IS_SHAPE`, `VN19_VOI_BASE_IS_SHAPE`: binds `"đáy <BASE> <shape>"`, `"đáy là <shape>"`, and `"<solid> (...) với <BASE> là <shape>"` strictly using the unique declared solid's own base label `<BASE>` (never an unrelated vertex tuple).
   - `VN19_EDGE_LENGTH_AND_PERP`: splits `"cạnh SA = <v> vuông góc với (ABC)"` into `"SA = <v> và SA vuông góc với (ABC)"`.
   - `VN19_BASE_EDGE_DIMENSIONS` & `VN19_RIGHT_PRISM_HEIGHT_EDGE`: canonicalizes `"với các kích thước của hai cạnh đáy lần lượt là e1 = v1, e2 = v2"` (only when `e1 != e2` are boundary edges of `<BASE>`) and `"còn đường cao AA' có độ dài v3"` (only on declared right prisms where `AA'` is a lateral edge connecting corresponding base/top vertices).
   - `VN05_NAM_TRONG_FACE_PERP` (`use_v4`): emits `"nằm trong mặt phẳng vuông góc với (<BASE>)"` instead of the `v2`/`v3` form `"và vuông góc với đáy <BASE>"` so the deterministic parser reads the face-plane perpendicular directly.
2. **Entailed right-prism clauses (`_declared_right_prism` & `_entailed_by_declared_right_prism` in [`local_geometry_parser.py`](../../backend/app/ai/local_geometry_parser.py)):**
   - When the single declared solid is a right prism/cuboid/cube/regular prism declaration, number-free entailed clauses matching `registry._C_ENTAIL` (`các cạnh bên vuông góc với đáy/(<BASE>)`, `các mặt bên là hình chữ nhật`, `các mặt là hình vuông`) are no longer rejected as `UNREAD_SUBCLAUSE` / `UNBACKED_PERPENDICULAR` by the parser; `registry._khoi_keo_theo_entail` in Source Gate remains the sole mathematical authority (re-checking solid type, named plane, and cube invariants fail-closed). This also closed the documented `P3M10` residual (`test_p3m10_cube_edge_plus_entailed_perp_residual` now passes without `xfail`).

---

## 4. Open Follow-Ups & Known Residuals

1. **`P4N13` deterministic parser gap:** Deterministic parser still cannot read `"chiều cao 4"` following `"cạnh đáy bằng 6"` without explicit `=`/copula (`UNPARSED_FACT_CANDIDATE`), so `"Mọi người ơi giúp em: chóp tứ giác đều S.ABCD cạnh đáy 6, chiều cao 4, tính thể tích"` escalates to Model 1 (`AxoV9`), which extracts and serves it cleanly (`V = 48`).
2. **Pre-existing apex-`V` parser quirk:** Solids named `V.<BASE>` hit `QUESTION_CONTEXT_UNSUPPORTED` in the local parser (`test_apex_label_v_is_a_known_refusal`, strict `xfail`) — fail-closed, never wrong-served.
3. **`construction/integration.py` version pin:** `backend/app/simulation/construction/integration.py:421,437` remains pinned on `normalizer_version="v3"` while `AXO_DYNAMIC_CONSTRUCTION_MODE` defaults to `"off"`; checked under Phase G Dynamic Construction validation.
4. **Deferred `CACHE_VERSION` bump:** Product cache/freeze locks remain at `CACHE_VERSION = 161` pending Owner Decision Checkpoint (bump to `162` required because `v4` normalizer/parser changes outputs on matching inputs).
