# Determinacy & invariance certificate report — IP3NM11 class (Phase D)

Run `production-runtime-default-cutover`. Offline, `ALLOW_LIVE_AI=0`, code at `d262bee46` (no product change in this phase).

## Finding: the certificate already exists — the earlier "no certificate" note was an inspection error
`semantic-grounding-adaptive-construction/MODEL1_FAILURE_AND_IMPROVEMENT_REPORT.md` §3.3 and the Phase 12 final report
recorded IP3NM11 as `SERVED_WITHOUT_INVARIANCE_CERTIFICATE` because `determinacy_audit`, `certificate` and `proof_status`
were `None`. Those are not where the Hybrid route reports invariance: it is `route_d.scene_configuration`. Re-checked at
HEAD through the parser route (`route_text_input`) and through real HTTP (`POST /api/analyze`, TestClient,
`HYBRID_ROUTE_MODE=local-first`):

| field | IP3NM11 (`Cho hình lăng trụ tam giác đều EFG.E'F'G' có cạnh đáy bằng 3. Tính khoảng cách từ E đến (F'GE).`) |
|---|---|
| status / answer | `SERVED`, `q1 = 0` |
| `scene_configuration.kind` | `HEIGHT_INVARIANT_ILLUSTRATIVE` |
| `unique` | `false` (the figure is not fixed by the source) |
| `free_parameter` / `illustrative_h2` | `height` / `1` (drawing only) |
| certificate | `height-invariance-certificate/2`, `EXACT_SYMBOLIC_POLYNOMIAL_IDENTITY` over `t = h²`, domain `(0, +inf)` |
| proof obligations | all 8 `verified: true` (PO single free height … interpreter cross-check) |
| independent verifier | `verify_height_invariance_certificate(cert)["verified"] == True` |

So the four cases the owner asked to separate are separated by the existing contract:
1. determined by the source → `scene_configuration` without a free parameter (unique);
2. invariant under the free height → served, `HEIGHT_INVARIANT_ILLUSTRATIVE`, verified symbolic certificate (not sampling:
   the five witness samples only cross-check the polynomial identity, PO-7 is the exact identity);
3. dependent on the free height → refused `MISSING_DIMENSION`;
4. representative coordinates → `illustrative_h2`, `unique: false`, never reported as a source value.

## Controls (same prism, base edge 3, no height)
| goal | result |
|---|---|
| d(E, (F'GE)) | SERVED 0, certificate verified |
| d(E, FG) | SERVED 3√3/2, certificate verified |
| d(E, FF') | SERVED 3, certificate verified |
| volume | REFUSED `MISSING_DIMENSION` |
| d(E', (EFG)) | REFUSED `MISSING_DIMENSION` |
| ∠(E'F, (EFG)) | REFUSED `MISSING_DIMENSION` |

Regression test (relabelled wording, not the IP-3 text): `backend/tests/geometry/test_height_invariance_ip3nm11_class.py`
— 6 passed. It is a characterization test of existing behaviour (no defect to make red).

## Consequences
- `IP3NM11` is a corpus labelling error (`neg_missing_dimension`) and the served answer carries a verified invariance
  certificate; the frozen IP-3 scores stay unchanged (Phase 7 arms: raw 42/44, adjudicated 42/43; Candidate 161 and the
  Linux arms: 43/44 raw, IP3NM11 being the only served negative).
- Correction notice for the two historical statements: `corrections/IP3NM11_INVARIANCE_CERTIFICATE_CORRECTION.json`
  (historical reports not edited).
- `DETERMINACY_CERTIFICATE = PASS (existing height-invariance contract)`, `INVARIANCE_CERTIFICATE = PASS`,
  `REPRESENTATIVE_GEOMETRY_SAFETY = PASS` for this class; other free-parameter classes keep their existing
  `target-invariance-certificate/2` (angles in one pyramid) or fail closed — not extended in this run.
