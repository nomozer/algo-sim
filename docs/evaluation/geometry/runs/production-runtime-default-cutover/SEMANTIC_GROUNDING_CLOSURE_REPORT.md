# Semantic Grounding Closure & Complete Fact Attribution Report — `production-runtime-default-cutover` (Phase C)

**Evidence Integrity Notice:** Frozen `IP-3` baseline scores under Candidate 161 (**`106/140` = `75.71%`**, `G3 >= 95%`: **`FAIL`**, `EXTERNAL_INDEPENDENCE = NOT_MEASURED`) remain **unchanged**. Because `IP-3` was exposed during Phase 7 root-cause attribution, all Phase C re-evaluations on `IP-3` are strictly classified as **`EXPOSED_DIAGNOSTIC` / `EXPOSED_ATTRIBUTION_AUDIT`**, never as a new blind score. New held-out text generalization requires an unseen external corpus per [`INDEPENDENT_CORPUS_PROTOCOL.md`](../semantic-grounding-adaptive-construction/INDEPENDENT_CORPUS_PROTOCOL.md).

---

## 1. Root-Cause Closure of the 34 Unserved IP-3 Positives (Without Overfitting or Weakening Verification)

All `34` unserved IP-3 positives from Candidate 161 grouped into **7 generalizable surface/grammar patterns** (G1–G7), every one verified **red-first** (`13 failed, 10 passed, 1 xfailed` on clean `0b8005371` in temporary detached worktree `D:\tmp\wt3-p13-red`) on **relabeled, non-IP-3 wordings** plus **9 negative controls** in [`backend/tests/geometry/test_source_gate_generalization_p13.py`](../../../../../backend/tests/geometry/test_source_gate_generalization_p13.py) (`23 passed, 1 xfailed` after fix; Phase C targeted suite [`test_semantic_grounding_safety.py`](../../../../../backend/tests/geometry/test_semantic_grounding_safety.py) + `test_source_gate_generalization_p13.py` + `test_grounded_vietnamese_understanding.py`: **`70 passed, 1 xfailed`**):

| Group | Unserved IP-3 Classes | Layer & Generalizable Root-Cause Fix | Controls Verified |
|---|---|---|---|
| **G1** | `IP3S06`–`IP3S10` (`đáy <BASE> hình vuông ... nhé!`) | `VN19_BASE_LABEL_SHAPE_COPULA` in [`slm_verified_normalizer.py`](../../../../../backend/app/ai/slm_verified_normalizer.py): inserts copula `là` ONLY when `<BASE>` matches the unique declared solid's own base label. | `G1-mismatch` (`ABCE != ABCD`) stays REFUSED. |
| **G2** | `IP3S16`–`IP3S20` (`Tính thể tích ... biết đáy là tam giác đều ...`) | `VN19_UNNAMED_BASE_IS_SHAPE` binds unnamed `đáy là <shape>` strictly to the unique declared solid's base label `<BASE>`. | Pre-existing apex-`V` parser quirk (`V.XYZ`) isolated as strict `xfail` (`test_apex_label_v_is_a_known_refusal`, fail-closed). |
| **G3** | `IP3L04`, `IP3L14`, `IP3L29` (`mặt bên ... là tam giác đều và nằm trong mặt phẳng vuông góc với đáy`) | `VN05_NAM_TRONG_FACE_PERP` under `use_v4` keeps parser-readable `nằm trong mặt phẳng vuông góc với (<BASE>)` instead of `v2`/`v3` form `và vuông góc với đáy <BASE>`. | `G3-negated` (`không nằm trong mặt phẳng...`) stays REFUSED. |
| **G4** | `IP3E09`–`IP3E12` & `P3M10` (`cạnh AB = 2, các cạnh bên vuông góc với đáy`) | `_declared_right_prism` & `_entailed_by_declared_right_prism` in [`local_geometry_parser.py`](../../../../../backend/app/ai/local_geometry_parser.py) stop marking number-free right-prism entailed clauses (`_ENTAILED_REDUNDANT_CLAUSE_RE`) as unread; authoritative Source Gate (`registry._khoi_keo_theo_entail`) still re-checks solid type, plane, and cube invariants fail-closed. **Closes strict-xfail `P3M10`**. | `G4-pyramid`, `G4-oblique`, `G4-wrong-plane` (`(ABB'A')`) stay REFUSED. |
| **G5** | `IP3S26`–`IP3S30` (`Cho hộp chữ nhật ... d(KL;MM')?`) | `VN19_BARE_CUBOID_NOUN` inserts `"hình "` before 8-vertex dotted cuboid + `VN19_COMPACT_DISTANCE` expands `d(·;·)` preserving exact operands. | `G5-conditional` (`Nếu AA'=3a thì ...`) stays REFUSED. |
| **G6** | `IP3L03`, `L08`, `L13`, `L18`, `L23`, `L28`, `L33` (`kích thước hai cạnh đáy lần lượt là ... còn đường cao ...`) | `VN19_BASE_EDGE_DIMENSIONS` (verifies distinct boundary edges of `<BASE>`) & `VN19_RIGHT_PRISM_HEIGHT_EDGE` (verifies lateral edge connecting base & top on right prism). | `G6-diagonal` (`AC`) and `G6-not-lateral` (`AC'`) stay REFUSED. |
| **G7** | `IP3S11`–`IP3S15` (`(minh họa như hình vẽ) với EFG là tam giác đều ... cạnh KE = 3 vuông góc ...`) | `VN19_VOI_BASE_IS_SHAPE` (only when `<BASE>` matches unique solid) + `VN19_EDGE_LENGTH_AND_PERP` (`cạnh SA=v vuông góc với (ABC)` -> `SA=v và SA vuông góc với (ABC)`). | `G7-not-base` (`ABD` != `ABC`) stays REFUSED. |

### Post-Fix Exposed IP-3 Deterministic Diagnostic ([`phase_c_ip3_exposed_diagnostic.json`](results/phase_c_ip3_exposed_diagnostic.json))
- Executed `route_text_input_local_slm(..., closure_mode="v9", normalizer_version="v4")` with `run_local_slm_extraction` stubbed to fail across all `34` unverified positives + all `44` negatives + all `4` OOS decoys:
  - **Previously unverified positives (`34`):** **`34/34` (`100%`)** now `SERVED`, **`MATHEMATICALLY_VALID`**, and exact-answer **`CORRECT`** deterministically without invoking Model 1 (`0` `now_served_not_verified`).
  - **Out-of-scope (`4`):** `0/4` served.
  - **Negatives (`44`):** Only `IP3NM11` served (`1/44`, corpus label error carrying verified `height-invariance-certificate/2` per Phase D); `0` adjudicated wrong-served.

---

## 2. Complete 41-Case Fact Attribution (Pure `AxoV9` vs Grounded Pipeline)

To separate the achievement of deterministic surface closure from the underlying capability of `Qwen3-0.6B-AxoV9`, [`backend/scripts/score_ip3_complete_fact_attribution.py`](../../../../../backend/scripts/score_ip3_complete_fact_attribution.py) generated complete source-verified gold `TypedFactNext /2` expectations in [`inputs/ip3_gold_typed_facts_41.json`](inputs/ip3_gold_typed_facts_41.json) directly from `original_input` for all `41` Arm-B SLM-invoked positives (closing all `21` previously `UNKNOWN` cases `IP3L03..34`, `IP3E09..15` and replacing the `10` lossy `pyr_etri` shorthand labels) and evaluated **PURE `AxoV9` + Grounding** (`normalizer_version="v3", allow_parser_reconcile=False, use_cache=False`, `0` external calls, `0` netguard triggers, `0` leaked `llama-server.exe`) alongside post-Phase-C full pipeline execution (`results/ip3_complete_fact_attribution.json`):

| Attribution Metric (`N = 41`) | Result (`Pure AxoV9 + Grounding @ v3`) | Notes |
|---|---|---|
| Previously `UNKNOWN` / lossy labels closed | **`21`** `UNKNOWN` + **`10`** `pyr_etri` | Total **`31`** repaired gold specs (`41/41` scored). |
| Grounding Validator Accepted (`pure_slm_ok`) | **`41/41`** (`100%`) | `0` validator crashes / schema failures. |
| Entity Precision / Recall | **`1.0000` / `1.0000`** (`41/41` exact) | `0` spurious or missing vertex labels. |
| Relation / Premise Precision / Recall | **`0.9929` / `0.9456`** | `8` cases missed 1 explicit relation (`IP3S11..15`, `IP3L04/14/29`). |
| Quantity Binding Accuracy | **`0.9398`** (`36/41` exact) | All `5` misses are height `KE=3` / `PU=5a` / ... in `IP3S11..15`. |
| Unit Binding Accuracy (`1` vs `a`) | **`41/41`** (`100%`) | Symbolic parameter `a` vs numeric `1` always exact. |
| Goal Identity Exactness | **`41/41`** (`100%`) | Volume & compact distance goals 100% matched. |
| Mean Explicit Fact Coverage | **`0.9350`** | — |
| Derived / Entailed Facts Valid | **`41/41`** | Lateral-edge prism perp & derived cube edge valid when emitted. |
| Unsupported Facts Generated | **`1`** total on **`1`** case (`IP3E12`) | `IP3E12`: emitted false `perpendicular_line_plane(EF, EFGH)` (caught fail-closed by Source Gate). |
| **Complete Payload Accuracy (Pure `AxoV9 @ v3`)** | **`32/41` (`78.05%`)** | Honest pure-model rate before deterministic `v4` / parser reconciliation. |
| **Post-Phase-C Full Local Pipeline (`v4`)** | **`41/41` (`100%`)** `SERVED` (`LOCAL_DETERMINISTIC_HYBRID`) | Deterministic `v4` + parser/Source Gate closes all `9` remaining SLM/gate gaps cleanly. |

### 5-Layer Failure Breakdown (Pre-Phase-C Pure `AxoV9`)
- **`SERVED_AT_C161`:** `7` (`IP3L09, IP3L19, IP3L24, IP3L34, IP3E13..15`).
- **`SOURCE_GATE_PRE_PHASE_C` (grammar/quote blockers only — pure model payload complete):** `25` (`IP3S06..10, IP3S16..20, IP3S26..30, IP3L03/08/13/18/23/28/33, IP3E09..11`).
- **`MODEL_EXTRACTION_INCOMPLETE_FACT`:** `8` (`IP3S11..15`: pure `AxoV9` drops the scalar height inside `"cạnh SA = h vuông góc với đáy"`; `IP3L04/14/29`: on `v3` rewrite `"và vuông góc với đáy X"`, `AxoV9` omitted `face_perpendicular_base`).
- **`MODEL_EXTRACTION_OR_LOWERING`:** `1` (`IP3E12`: unsupported `perpendicular_line_plane(EF, EFGH)`, caught fail-closed).
- **`INVALID_EVALUATION_LABELS`:** Replaced cleanly in the attribution audit (`IP3NM11` tracked in Phase D; `pyr_etri` shorthand & `facts=[]` replaced in `ip3_gold_typed_facts_41.json` without modifying frozen `ip3_manifest.json`).

**Training Decision:** Because `AxoV9` achieves `100%` entity/unit/goal fidelity (`32/41` complete payload even isolated from Phase C `v4` and parser reconciliation) and the remaining `9` pure-model failures are closed safely and deterministically by `v4` + Source Gate (failing closed on `IP3E12`), **no `AxoV9` SFT retraining is warranted or opened** in this run.
