# SS2 → Coordinated Integration Handoff (`COORDINATED_INTEGRATION_HANDOFF.md`)

- **Campaign:** `Construction Reasoning & Pedagogical Fidelity` (`CRPF`)
- **Worktree / Branch:** `WT-01` / `feat/geometry-model2-development`
- **Stop State:** `SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW`
- **Approval State:** `OWNER_VISUAL_REVIEW_PENDING` · `OWNER_INTEGRATION_APPROVAL_PENDING`
- **Scope Boundary:** `UI_REDESIGN_DEFERRED_TO_INTEGRATION` · `CANDIDATE_167_CREATED = NO`

## 1. Hợp Đồng Kỹ Thuật Bàn Giao Cho Tầng Tích Hợp

- **Provenance & Visibility Contract:** Mọi đối tượng `point3` trong `Scene3D` đều mang trường `point_provenance` (`category`, `is_free_representative`, `source_relation`, `supporting_objects`, `first_valid_step_index`, `witness`), được kiểm bởi `validate_point_provenance_and_visibility(scene3d)` và khóa đồng bộ với `visible_ids` từng bước.
- **Zero Answer Leakage:** `project_student_facing_construction_bundle` + `validate_projected_student_bundle` bảo đảm `0` lộ đáp số (`CPSEQ_CURVED_CYL_1` đã loại bỏ `3a` khỏi bước dựng mặt cắt song song trục).
- **Single-Step Sphere Formation Timeline:** `scene3d-view.tsx` hỗ trợ 4 nhịp hình thành mặt cầu ngay trong một bước trên cả bước 0 độc lập và bước tiến (`buoc > prev.buoc`) mà không phá vỡ khả năng ẩn/hiện hình phụ đảo ngược (`chop-mat-cau-ngoai-tiep`, `P75_47_mg_rtri`).
- **Frozen Research Policy & RBAC Preserved:** `Rel98` nguyên vẹn (`efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`), `CACHE_VERSION = '166'`, `DEFAULT_SEARCH_ENGINE = 'optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE = 'v5_shipped'`, `AXO_VACL_MODE = 'off'`, `AUTHORIZED_TRAINING_ROLES = ['admin', 'teacher']`, `STUDENT_TRAINING_ALLOWED = False`.

## 2. Giới Hạn Trung Thực Khi Bàn Giao

- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`: chưa mở lại chiến dịch huấn luyện Model 2; chưa tạo Candidate 167.
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO`.
- Frontend full-folder legacy audit còn `3` fail sẵn từ `HEAD` trước CRPF ngoài phạm vi CRPF (`axo-pedagogical-presentation-policy.test.tsx`, `scene3d.test.tsx:220`, `semantic-dumb-frontend.test.ts:108`); bộ 5 file UI/UX & geometry hardening (77 tests) đạt 100%.
