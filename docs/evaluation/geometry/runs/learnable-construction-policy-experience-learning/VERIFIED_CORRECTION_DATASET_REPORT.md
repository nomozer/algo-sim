# Verified Correction Dataset Report (Round 2 -> Round 3)

**Frozen Subject Commit:** `b1ccecd70110267b97b54c3dd386a2977572286b`  
**Mining Scope Strictly Enforced:** `train_a + val_a` ONLY (`0` states from `final_test_protocol_a`, `final_test_protocol_b`, or `138` Vietnamese cases touched).  
**Correction File:** `D:\tmp\axo-session2-model2-experience-learning\corrections\verified_corrections.jsonl` (`sha256=346b55df11ffd129c012543b3568b0adba3c1bf29e02794429d85f1ac6794685`)

---

## 1. Correction Yield & Root Cause Attribution

- **Total Verified Correction Decision States Mined:** `79` (`train_a`: `52`, `val_a`: `27`)
- **Attribution Taxonomy:** `{'POLICY_INVALID_RANKED_FIRST': 22, 'POLICY_DEAD_END_RANKED_FIRST': 11, 'POLICY_SUBOPTIMAL_RANKED_FIRST': 46}`
- **Parser / Exact Kernel / Unsupported Contamination:** `0` (`100%` restricted to states where a verified alternative exists in the same geometric state under `SEARCH_ENGINES["optimized-s2"]`).

---

## 2. Controlled Retraining Impact vs Data-Matched Control

- **Round 1 Linear `val_a` Top-1 / Shortest / Loss:** `0.8851` / `0.8851` / `0.83979`
- **Round 3 Linear + Corrections `val_a` Top-1 / Shortest / Loss:** `0.834` / `0.834` / `1.81815`
- **Round 3 Linear + Data-Matched Control `val_a` Top-1 / Loss:** `0.8681` / `1.44326`
- **Untouched Protocol A Final Test (`m0` -> `linear_r1` -> `linear_r3_corr`):** Top-1 `0.5285` -> `0.8745` -> `0.8403` | Invalid-Ranked-First `28` -> `25`
- **Untouched Protocol B Unseen Families (`m0` -> `linear_r1` -> `linear_r3_corr`):** Top-1 `0.7787` -> `0.9836` -> `0.9836`
