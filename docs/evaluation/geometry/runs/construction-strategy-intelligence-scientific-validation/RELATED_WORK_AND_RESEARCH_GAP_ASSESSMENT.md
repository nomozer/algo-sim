# Related Work and Research Gap Assessment (CSISV)

> **Primary-Source Verification Notice:** Bibliographic metadata and abstracts below were retrieved and verified from public scholarly indices/arXiv/DOI records during this session (`2026-12-06`). Because full PDF line-by-line inspection of recent 2024–2026 systems (`AlphaGeometry2`, `TongGeometry`, `Geoint-R1`, `SolidGeo`, `Hilbert-Geo`, `Omni-Geo`) was not performed inside this offline repository run, this document explicitly retains **`RELATED_WORK_PRIMARY_SOURCE_VERIFICATION_PENDING`** for full-text method audits alongside **`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE`** for verified abstract-level architectural differences.

---

## 1. Verified Related Literature Inventory

| Work | Authors & Venue / Identifier | Domain & Verification | Core Method | Key Difference vs Axo SS2 |
|---|---|---|---|---|
| **AlphaGeometry** | Trinh, Wu, Le, He, Luong (*Nature* 625, 476–482, Jan 2024; DOI `10.1038/s41586-023-06747-5`) | 2D Euclidean olympiad ATP (synthetic proof) | Neuro-symbolic: LM proposes auxiliary points, DD+AR deduces symbolic facts | 2D theorem proving (no 3D construction simulation, no student projection, heavy LM inference vs CPU linear guidance) |
| **AlphaGeometry2** | Chervonyi, Trinh, Olšák et al. (`arXiv:2502.03544`, Feb 2025) | 2D IMO olympiad ATP (`84%` on 2000–2024) | Gemini LM + enhanced DDAR + multi-tree knowledge sharing | 2D olympiad ATP, large LLM search; does not generate 3D multi-strategy visual educational simulations |
| **TongGeometry** | Zhang, Song, Li, Liang, Ma, Wang, Zhu, Zhu (`arXiv:2412.10673` Dec 2024 / *Nat. Mach. Intell.* 8, 84–95, Jan 2026; DOI `10.1038/s42256-025-01164-x`) | 2D olympiad geometry proving & problem proposing | Guided tree search with neural value/policy guidance + symbolic engine | Focused on 2D olympiad theorem proposing/solving rather than 3D interactive school geometry construction |
| **iGeoTutor & AGPT** | Wang & Su (IJCAI 2015; `arXiv:1711.07154` Nov 2017) | 2D Euclidean high-school geometry tutoring | Human-readable theorem proving (`iGeoTutor`) and auxiliary-construction tutoring (`AGPT`) | Directly addresses pedagogical proof hints and auxiliary constructions, but limited to 2D Euclidean proofs rather than exact 3D space/curvilinear CAD-style scenes |
| **Geoint-R1** | Wei, Jia, Chen, He, Sun, He, Wu, Yu, Tan (`arXiv:2508.03173` Aug 2025; CVPR 2026) | Plane, spatial & **solid geometry** (`1,885` Geoint benchmark) | Multimodal LLM + dynamic auxiliary constructions + **Lean 4** formal verification + visualization | **Strongest close competitor** on verified solid-geometry auxiliary constructions + visualization; differs in relying on MLLM + Lean 4 theorem proving for solving problems vs Axo SS2's sub-ms CPU exact-coordinate construction planner + anti-answer student projection |
| **SolidGeo** | Wang et al. (`arXiv:2505.21177`, NeurIPS 2025) | 3D solid geometry MLLM benchmark (`3,100+` problems) | Benchmark measuring multimodal spatial reasoning bottlenecks (projections, unfolding, vectors) | Benchmark (no construction planner or interactive 3D simulator); confirms MLLMs struggle on 3D geometry |
| **Hilbert-Geo** | Xu, Cheng, Dong, Wang (`arXiv:2605.16385`, May 2026) | 3D **solid geometry** (`SolidFGeo2k`, `MathVerse-solid`) | Formal solid predicate library + Parse2Reason neural-symbolic solver handling 3D auxiliary lines & vectors | **Direct neuro-symbolic solid-geometry solver competitor**; focuses on solving competition/K-12 problems to final answers rather than diverse multi-strategy 3D construction sequences or answer-free student 3D scene projection |
| **Omni-Geo (Dense Neuro-Symbolic)** | Xu, Gao, Cheng, Kang, Wang (`arXiv:2610.04280`, Oct 2026, NeurIPS MATH-AI) | Plane, analytic/conics, and **solid geometry** | Dense neural-symbolic shared typed state with frontier LLMs (e.g., Claude Sonnet 4.6) proposing actions + nested controller | Uses heavy frontier LLM action proposals in solver loop; targets math problem solving rather than lightweight offline CPU educational construction simulation |
| **NeSyGeo** | `arXiv:2505.17121` (May 2025) | Multimodal geometry synthetic data | Symbolic-visual-text reverse search for reasoning data | Data-generation framework rather than student-facing 3D construction planner |
| **DGS + ATP Surveys** (GeoGebra Discovery / Cabri 3D) | Kovács, Recio & Vélez (Springer 2022, `10.1007/978-3-030-86909-0_2`); Quaresma (Springer 2022, `10.1007/978-3-030-86909-0_1`); Quaresma, Santos & Teles (*IJMEST* 2024, `10.1080/0020739X.2024.2377724`) | Educational DGS + algebraic ATP | Algebraic deduction (Gröbner bases/Wu/Giac) embedded in GeoGebra 2D; Cabri 3D & GeoGebra 3D visualization | Surveys document that algebraic ATP in DGS mainly covers 2D; 3D DGS relies mostly on direct manual construction & numeric checks without goal-directed symbolic construction planning |

---

## 2. Counterevidence Against Overstated Novelty Claims

1. **Combining AI + Geometry Reasoning in 3D is NOT Unique to Axo:** `Geoint-R1` (CVPR 2026 / `arXiv:2508.03173`), `Hilbert-Geo` (`arXiv:2605.16385`), and `Omni-Geo` (`arXiv:2610.04280`) explicitly address neuro-symbolic solid/3D geometry reasoning, auxiliary element construction, and formal verification.
2. **Hiding Final Answers is NOT an Algorithmic Contribution:** Suppressing computed numeric readouts via `project_student_facing_construction_bundle` is a product-mission & safety-engineering projection boundary, not an algorithmic breakthrough by itself.
3. **Engineering Optimizations (CoW, Caching, Test Counts) Are Not Research Novelty:** Replacing dict copies with `MappingProxyType` Copy-on-Write or adding unit tests are solid software engineering improvements, not standalone scientific algorithms.

---

## 3. Defensible Research Scope & Gap Assessment

Within the reviewed literature (`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE`, pending full-text inspection of 2025–2026 arXiv papers):

1. **3D DGS Construction Planning Gap:** Educational 3D DGS environments (Cabri 3D, GeoGebra 3D) lack automated goal-directed multi-step 3D construction planning with exact algebraic witness verification, while recent neuro-symbolic 3D solvers (`Hilbert-Geo`, `Omni-Geo`, `Geoint-R1`) target final-answer / formal-proof synthesis using heavy LLM/MLLM or interactive Lean 4 loops.
2. **Multi-Strategy Construction Diversity + Dependency-Preserving Visual Projection:** Few systems explicitly deduplicate commutative/symmetric construction variants into genuinely distinct 3D geometric method families (`canonical_method_signature_v2`, `classify_method_equivalence`) and separate exact internal mathematical witnesses (`ConstructionProofGraph`) from clutter-reduced student-facing 3D simulation graphs (`PresentationStepGraph` + `Scene3D`).
3. **Lightweight Deterministic Guidance on Exact 3D Symbolic State:** Using a fast, domain-invariant linear ranking score (`Rel98`, sub-ms CPU, zero online LLM calls in search, deterministic `work_units` termination) to guide goal-directed symbolic 3D construction search offers a practical complement to heavy MLLM-in-the-loop solvers—subject strictly to empirical evaluation of where linear guidance actually helps vs saturates (`RQ2`–`RQ3`).
