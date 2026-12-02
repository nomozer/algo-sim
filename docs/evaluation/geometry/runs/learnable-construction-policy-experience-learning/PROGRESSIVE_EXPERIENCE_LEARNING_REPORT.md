# Progressive Experience Learning Report (Rounds 0–4)

**Frozen Subject Commit:** `b1ccecd70110267b97b54c3dd386a2977572286b`  
**Model 2 Conclusion:** `LINEAR_POLICY_PROMISING`  
**Production Advisor Status:** `off` (`MODEL2_PRODUCTION_ADOPTION = CANDIDATE_FOR_POST_INTEGRATION_ADOPTION_TRIAL`)

---

## 1. Round-by-Round Progression (No Test Leakage)

- **Round 0 (M0 Baseline on `val_a`):** Top-1 `0.6851`, Shortest-Verified Top-1 `0.6851`, MRR `0.8254`, Invalid-First `21/69`. Prior checkpoint `linear_86_1.json` compatibility with `b1ccecd70`: `False`.
- **Round 1 (Grid over Objectives & Architectures on `train_a`, selected on `val_a`):**
  - `linear_listwise` (87 params): `val_a` Top-1 mean `0.8142` (sd `0.0256`), MRR `0.9004`, best val loss `1.91076`, mean train `1.649s`
  - `linear_pairwise` (87 params): `val_a` Top-1 mean `0.8752` (sd `0.0072`), MRR `0.9315`, best val loss `0.83979`, mean train `1.776s`
  - `linear_cost_sensitive` (87 params): `val_a` Top-1 mean `0.7886` (sd `0.04`), MRR `0.8879`, best val loss `1.69908`, mean train `2.265s`
  - `mlp32_cost_sensitive` (2817 params): `val_a` Top-1 mean `0.8752` (sd `0.0132`), MRR `0.9304`, best val loss `0.60183`, mean train `44.301s`
- **Candidate C (Plan Ranking LtR — `SYNTHETIC_PREFERENCE_LABEL` only):** Held-out distinguishable multi-plan synthetic criterion match `m0_rank1=0.3485` vs `ltr=0.9848` (`n=66`). Kept strictly distinct from search control and human pedagogy.
- **Round 2 & 3 (Verified Corrections vs Control):** Mined `79` verified correction states from `train_a + val_a` (`{'POLICY_INVALID_RANKED_FIRST': 22, 'POLICY_DEAD_END_RANKED_FIRST': 11, 'POLICY_SUBOPTIMAL_RANKED_FIRST': 46}`); retrained Linear & Tiny MLP across 3 seeds.
- **Protocol C (Leave-One-Goal-Family-Out):**
  - Held out `angle_plane_plane` (`n=144`): M0 Top-1 `0.7986` -> Linear `0.8542` (MRR `0.8885` -> `0.9236`)
  - Held out `circumscribed_sphere_radius` (`n=8`): M0 Top-1 `0.25` -> Linear `0.25` (MRR `0.5833` -> `0.5833`)
  - Held out `distance_skew_lines` (`n=411`): M0 Top-1 `0.5742` -> Linear `0.5766` (MRR `0.7584` -> `0.7823`)
  - Held out `section_area` (`n=20`): M0 Top-1 `0.4` -> Linear `0.55` (MRR `0.7` -> `0.7667`)
- **Round 4 (Untouched Held-Out `final_test_protocol_a` & Unseen Families `final_test_protocol_b`):**
  - Protocol A Top-1: M0 `0.5285` -> Linear R1 `0.8745` -> Linear R3-corr `0.8403` -> MLP R3-corr `0.8441`
  - Protocol B (Unseen Families) Top-1: M0 `0.7787` -> Linear R1 `0.9836` -> Linear R3-corr `0.9836` -> MLP R3-corr `0.9426`
  - Closed-Loop Matched 3-Round Interleaved Result (`arm5_s2_linear_r3_L2` vs `optimized-s2 M0`): Held-out latency `-3.45%`, Held-out expansions `13.86%`; Vietnamese 114-case latency `-5.40%`, expansions `-3.73%`; Zero wrong-served (`0`), `11/11` K3 safety guards passed.
