# Vietnamese Geometry Understanding Report — Session 2

- **Run:** `geometry-capability-expansion`
- **Scope:** Additive improvements across `backend/app/ai/local_geometry_parser.py`, `backend/app/simulation/geometry_functions/registry.py`, `backend/app/simulation/construction/bridge.py`, and `backend/app/simulation/construction/answer_equivalence.py`.
- **Safety guarantee:** Zero relaxation of Source Gate negation, clause-role, or anti-hallucination guards (`test_source_gate_clause_role.py`, `test_v12_compositional_source_gate.py`).

---

## 1. Parser & Source Gate Expansions (`ALLOW_LIVE_AI=0`)

1. **Trirectangular tetrahedra (`tứ diện vuông` / `khối tứ diện vuông`):**
   - `local_geometry_parser.py` (#1d) parses optional `vuông` modifier alongside tetrahedron vertex notation (`OABC`, `MNPQ`) and emits three pairwise `perpendicular_lines` facts grounded to the solid quote.
   - `registry.py` (`_tu_dien_vuong_tai_khop`, `_TU_DIEN_VUONG_TRUOC`) recognizes `tứ diện vuông OABC` phrasing safely without loosening non-right tetrahedra.
   - Tested canonically (`OA=a, OB=2a, OC=2a` → `a√6/3`) and under vertex renaming + $3\times$ coordinate scaling (`MNPQ`, `3a, 6a, 6a` → `a√6`).
2. **Described-point & composite goal bridging (`bridge.py`):**
   - Preserves `face_perpendicular_base`, `plane_plane_angle`, `line_line_angle`, `height`, `polygon_area`, `solid_volume`, `perpendicular_lines`, and `parallel` in `chart_premises` instead of dropping them.
   - Distinguishes base apex projections (`chart_premises`) from auxiliary point-to-line/plane projections (`kind == "projection"`, emitted as `PendingConstruction`).
   - Resolves `point_kind` and nested `goal_trees` (`orthocenter`, `circumcenter`, `midpoint`, `centroid`, `orthogonal_projection`, `orthogonal_projection_line`, `intersect_line_line`) using `_emit_described_term` aligned with Source-Gate-verified `kh.calls` labels.
3. **Bracketed dihedral angle goals (`góc nhị diện [P, XY, Q]`):**
   - `local_geometry_parser.py` (#7j) parses bracketed dihedral goal questions `[P, XY, Q]` cleanly before binary-split angle parsing, while leaving premises (`= 60°`) in rule #3e untouched.
   - `registry.py` (`_CUM_HOI["ask_angle_plane_plane"]`) verifies `{P, X, Y}` and `{Q, X, Y}` as unordered faces against `plane1` / `plane2`.
4. **Direct circumscribed sphere goals without prior `"Gọi (S)..."`:**
   - `local_geometry_parser.py` (`m_sph_rel`, `m_sph_ctr`, and `#7f` `_ensure_rel_sphere`) supports pyramids (`S.ABCD`), right/oblique triangular pyramids (`S.ABC`), `tứ diện vuông` (`OABC`), right prisms (`ABC.A'B'C'`), cubes, and boxes for `"bán kính mặt cầu ngoại tiếp..."`, `"diện tích mặt cầu ngoại tiếp..."`, and `"thể tích khối cầu ngoại tiếp..."` directly, emitting unnamed `"()"` anchored via `circumscribes` to the primary polyhedron.
   - `registry.py` (`_host_cum`) adds `vuông` so `"tứ diện vuông OABC"` binds identically in Source Gate (`_khoi_cong_neo_dung_nguon`).

---

## 2. Answer Equivalence & Fail-Closed Diagnostics

- `answer_equivalence.py` matches:
  - Hybrid `ask_length([A, H])` backed by `orthogonal_projection_line` against Planner `segment_length`/`point_distance`.
  - Simulation-only witness goals (`construct_section` ↔ `section`, `construct_intersection_line` ↔ `intersection_line`) strictly 1-to-1 when scalar `hyb` asks are empty.
  - `ask_distance_planes` ↔ `distance_planes`.
  - `ask_radius` / `ask_surface_area` / `ask_curved_volume` ↔ `circumscribed_sphere_{radius,surface_area,volume}` using host polyhedron mapping (`curved_solid.circumscribes`) and exact single-factor $\pi$ stripping before `geometry.expression` verification.
  - `section_area` by canonical 3+ vertex plane operand.
- **Honest limitation:** If an area question targets a relation-derived unnamed/internal plane (e.g., Hybrid `[M, X1, X2]` vs Dynamic `pl_sec_1`), `answer_equivalence` stays fail-closed `UNKNOWN` rather than relaxing label identity matching (observed during benchmark calibration and documented in `SESSION2_INTEGRATION_HANDOFF.md`). Also `bridge_v2` keeps `section_area` 1-to-1 with Hybrid's single `ask_section_area` call by not emitting an extra `construct_section` goal when `ask_section_area` is present.
