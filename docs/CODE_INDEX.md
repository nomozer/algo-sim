# CODE_INDEX.md — Chỉ mục module + BỘ NHỚ KIẾN TRÚC

## Final Integration & Construction Quality Qualification — Candidate 168 (2026-12-13)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Đóng băng chính thức Candidate `168` (`CACHE_VERSION = "168"`, `187` file `61b39143959eb8f8...`, khóa `57ad012388ff078c...`, tích hợp `backend/app/branding.py` & `backend/app/ingestion/admission.py` từ Product Security), cứng hóa CLI freeze (`--freeze`/`--dry-run`/`--verify`/`--verify-historical`), lưu trữ `C167` & kiểm định invalidation C168 | `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`, `backend/cache_identity.lock.json`, `backend/app/main.py`, `backend/scripts/freeze_evaluation_candidate.py`, `backend/scripts/lock_cache_identity.py`, `backend/tests/test_cache_candidate_168_invalidation.py`, `backend/tests/semantic_program/test_evaluation_candidate.py`, `backend/tests/test_cache_identity.py` |
| Phân rã đường tròn lớn mặt cầu nội mặt phẳng (`compute_sphere_great_circle_normal`, thu hồi `sph_main__great_circle`/`circ_great_circle_sph_*` tại bước đóng cầu), đồng nhất `"Thể tích khối cầu"`, nhãn phương án hai đường chéo nhau & thay `.dot` renderer / đồng bộ catalog `h12snrp1` | `backend/app/simulation/construction/educational_presentation.py`, `backend/app/simulation/construction/presentation_adapter.py`, `backend/app/ai/function_route.py`, `backend/app/simulation/semantic_program/display_names.py`, `backend/app/library/catalog.py`, `frontend/src/data/advanced-geometry-samples.json`, `frontend/src/data/sample-catalog-meta.ts`, `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts`, `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · kiểm: `backend/tests/geometry/test_session2_quality_closure.py`, `backend/tests/geometry/test_curved_foundation.py`, `frontend/src/simulations/domains/geometry/axo-sphere-and-cross-family-pedagogical-gate.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-exploration.test.ts` |
| Hồ sơ kiểm chuẩn Candidate `168` (`REPORT.md` 21 câu §23, `run.json`, `qualification_receipts.json`, `candidate_168_manifest.json`, checklist `H-1` & Production) | `docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/REPORT.md`, `docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/run.json`, `docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/qualification_receipts.json`, `docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/candidate_168_manifest.json`, `docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/H1_READINESS_CHECKLIST.md`, `docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/PRODUCTION_READINESS_CHECKLIST.md` |

## Product Security Completion & Integration Handoff (2026-12-12)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| 403 hạn chế tài khoản không xoá danh tính cục bộ (xác minh lại qua `/api/auth/me`), không đồng bộ lịch sử/thư viện khi `mustChangePassword`, đồng bộ lại khi đổi mật khẩu bắt buộc xong (`syncServerHistoryForUser`, `fetchSavedLibrary`) | `frontend/src/state/store.ts`, `frontend/src/state/library.ts` · kiểm: `frontend/src/state/__tests__/product-security-reliability-hardening.test.tsx` (`SEC-5`) |
| Harness IND-6 chuyển tiếp tham số cổng tác nhân Step Editor (`allow_during_maintenance`) | `backend/tests/geometry/test_step_editor_independent_acceptance.py` |
| Hồ sơ bàn giao tích hợp Product Security → Integrated (bản hợp nhất thử `b49cfc8b9`, giải quyết xung đột, tác động cấu hình/cache) | `docs/evaluation/geometry/runs/product-security-completion-handoff/REPORT.md` |

## Final Acceptance Readiness & Security Handoff (2026-12-09)

| Vai trò | Nguồn |
|---|---|
| Khoá lỗ hổng `must_change_password` trên replay cache `D2` (`resolve_analysis_replay_access`), chặn rò rỉ đáp số và chuẩn hoá mô tả định tính học sinh (`_safe_qualitative_measure_copy`, `focus_ids`), giữ nhãn `"Được dựng"`/`"Được suy ra"` nhân chứng khoảng cách (`9f9c95593`) | `backend/app/accounts/router.py`, `backend/app/main.py`, `backend/app/ai/response_projection.py`, `backend/app/simulation/construction/educational_presentation.py`, `backend/app/simulation/construction/graph.py`, `backend/app/simulation/construction/presentation_adapter.py` |
| Chuẩn hoá tiêu đề đọc được ở workspace & chia sẻ `/s/<id>`, tách `store.ts` khỏi import miền hình học trực tiếp qua `history.ts` (`9f9c95593`, `5a1797f31`) | `frontend/src/components/SimulationWorkspace.tsx`, `frontend/src/components/SharedSimulationView.tsx`, `frontend/src/state/history.ts`, `frontend/src/state/store.ts`, `frontend/src/simulations/domains/geometry/scene3d-validate.ts`, `frontend/src/state/history.test.ts` |
| Hồ sơ dự kiến `C168` (`5a1797f31`, giữ nguyên `C167` `EVALUATION_CANDIDATE.json`), yêu cầu bàn giao Product Security & checklist `H-1`/Production (`Exit B`) | `docs/evaluation/geometry/runs/final-acceptance-readiness-security-handoff/REPORT.md`, `PRODUCT_SECURITY_HANDOFF_REQUEST.md`, `H1_READINESS_CHECKLIST.md`, `PRODUCTION_READINESS_CHECKLIST.md`, `candidate_168_provisional_manifest.json` |

## Candidate 167 Release Gate Closure (2026-12-09)

| Vai trò | Nguồn |
|---|---|
| Đóng băng Candidate `167` (`CACHE_VERSION = "167"`, `185` file `9521f544490d8454…`, khóa `backend/cache_identity.lock.json` `e6a9e363…`), lưu trữ `C166` (`prior-EVALUATION_CANDIDATE-166.json`), làm mới metadata C21, 41 fixture xem trước v167 & kiểm định invalidation C167 (`test_cache_candidate_167_invalidation.py`) | `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`, `backend/cache_identity.lock.json`, `backend/app/main.py`, `backend/tests/test_cache_candidate_167_invalidation.py`, `docs/evaluation/geometry/runs/release-gate-closure-candidate-167/REPORT.md` |
| Chuẩn hoá trình bày `construction-scene3d-bridge/4` (gỡ chữ số góc tĩnh khỏi phụ đề đáy, rút gọn lời chứng minh), khử trùng phương án đồng cấu (`deduplicate_isomorphic=True`, `_canonical_student_method_witness_key`) & đóng nhân chứng góc `DCP` (`angle_witness_meta`) | `backend/app/simulation/construction/__init__.py`, `backend/app/simulation/construction/educational_presentation.py`, `backend/app/simulation/construction/graph.py`, `backend/app/simulation/construction/integration.py`, `backend/app/simulation/construction/presentation_adapter.py`, `backend/app/simulation/construction/router.py` |
| Tối ưu `D2` SQL cache-hit qua `UsageReservation.audience`, phân loại fail-closed `LINES_NOT_SKEW`, băm `presentation_surface` & `role_projection_surface` trong `semantic_environment_fingerprint`, sửa vòng đời chia sẻ/lịch sử & gia cố `full-gate.mjs` | `backend/app/accounts/router.py`, `backend/app/main.py`, `backend/app/ai/hybrid_preview.py`, `backend/app/runtime_identity.py`, `frontend/src/simulations/domains/geometry/scene3d-model.ts`, `frontend/src/state/history.ts`, `frontend/scripts/full-gate.mjs` |

## Final Integration & Release Qualification (2026-12-08)

| Vai trò | Nguồn |
|---|---|
| Chiếu quyền của người gọi tại thời điểm phát response (gồm kiểm lại trạng thái `suspended`, `pending_activation`, `must_change_password`, `maintenanceMode`, phiên hết hạn khi replay qua `resolve_analysis_replay_access` & `load_session_identity`). Cache theo lượt gửi giữ kết quả chuẩn và giữ các header lặp khi replay. | `backend/app/main.py`, `backend/app/idempotency.py`, `backend/app/ai/response_projection.py`, `backend/app/accounts/router.py`, `backend/app/accounts/service.py` |
| H6 đối chiếu bộ ba kích thước fixture hộp chữ nhật với metric và các cạnh/vai trò đã xác định (`bound_edges`) trước khi gọi cùng bộ quét đáp số (`_build_answer_leak_scanner`). | `backend/app/simulation/construction/vacl/evaluator.py`, `backend/app/simulation/construction/presentation_adapter.py` |
| Chuẩn hóa Scene3D tải cùng payload mẫu theo nhu cầu. | `frontend/src/data/sample-loader.ts` |
| Chốt phép kiểm SVAF và CPSEQ về đúng commit xuất bản/bàn giao SS2. Kiểm checksum văn bản qua blob đã chốt khi Windows chuyển CRLF (`d9dd37900`). | `backend/tests/geometry/test_svaf_visual_and_vacl_audit.py`, `backend/tests/geometry/test_cpseq_acceptance_gates.py` |

## SS2 Construction Intelligence & Neuro-Symbolic Learning (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Cổng cắt Stage-B direct-witness (`SearchBudget.enable_direct_witness_stage_b_cut`) & cấu hình tìm kiếm opt-in `SEARCH_ENGINES["optimized-s2-cinsl-symbolic"]` (giữ `DEFAULT_SEARCH_ENGINE="optimized"`) | `backend/app/simulation/construction/planner.py`, `backend/app/simulation/construction/policy.py` |
| Mở rộng runtime thuần `stdlib` `mlp_forward(residual=True)` (`weights.w_skip`), kiểm định `validate_policy_artifact`, artifact opt-in `ResMLP16-Rel98` (`rel98_neural_candidate`, `a5523217...`, giữ `v5_shipped` mặc định) | `backend/app/simulation/construction/policy.py`, `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-rel98-neural-candidate.json` |
| Tiền lập chỉ mục phụ thuộc bắc cầu `created_ids[*].depends`/`readout_ids[*].depends` chống ẩn sớm hình phụ (`P75_38`/`P75_39`) & lọc `not o.get("witness_only")` trong kiểm đếm đa mục tiêu (`P6_AXIAL_1`) | `backend/app/simulation/construction/presentation_adapter.py`, `backend/app/simulation/construction/educational_presentation.py` |
| Đồng bộ Gate A GDCFQ/SPIQ (`response_projection.py` + `student-construction-bundle/1`), dọn `RESULT_CERTIFICATE.certified_values` cho Student, bộ kiểm SPIQ Backend/Frontend & hồ sơ nghiệm thu CINSL (`reproduce_cinsl.py`) | `backend/app/ai/response_projection.py`, `backend/tests/geometry/test_spiq_semantic_presentation_qualification.py`, `frontend/src/simulations/domains/geometry/spiq-unified-visibility.test.ts`, `docs/evaluation/geometry/runs/construction-intelligence-neuro-symbolic-learning/` |

## SS2 Generalization Assurance & Continual Learning Qualification (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Định thức Gram hữu tỷ chính xác `N_AB >= 0` trong `_fact_to_goal` chặn ép sai góc nhị diện nửa mặt phẳng tù `[pa, XY, pb]` (`120° -> 60°`) về `angle_plane_plane`, giữ fail-closed `UNSUPPORTED_OPERATOR` cho `dihedral_angle` ngoài `ALL_GOAL_KINDS` | `backend/app/simulation/construction/bridge.py`, `backend/tests/test_gaclq_dihedral_boundary.py` |
| Khử phương án trùng lặp ngụy trang `DISGUISED_DUPLICATE_PLAN` (`28/28` đa phương án phân biệt) & thu hồi `retired_after_helper_consumed` (`FIX-01`), chuẩn hóa `"của đoạn thẳng XY"` (`FIX-02`), mở rộng quét xuất xứ đáp số trên mọi bề mặt & biểu thức giao hoán (`FIX-03`), phân tầng mức độ nghiêm trọng `CRITICAL`/`MAJOR`/`MINOR` trên validator `19+7` | `backend/app/simulation/construction/{presentation_adapter.py,graph.py,educational_presentation.py}`, `backend/tests/test_gaclq_generalized_quality_gate.py` |
| Vá `GACLQ-VACL-BUG-01`: hydrate đủ `6` schema đại lượng chính xác (`coef`, `cos_sq`, `line_key`, `area`, `xyz`, symbolic) + tính lại xuôi dòng `angle_*`/`construct_intersection_line`/`construct_section` & loại sửa đổi thuần ngôn từ (`PHRASING_ONLY_EQUIVALENT` -> `PRESENTATION`, `0/119` rò rỉ cặp `98D`) | `backend/app/simulation/geometry_functions/step_editor.py`, `backend/app/simulation/construction/vacl/edit_bridge.py`, `backend/tests/test_gaclq_vacl_and_feedback_qualification.py` |
| Bộ kiểm định spec tiền khóa không gọi planner (`gaclq_spec_validator.py`), runner khóa Stage B / chạy 1-shot Stage C (`run_gaclq_stage_bc.py`), bộ nghiệm thu zero-port Chromium `100` envelope (`render_gaclq_chromium.mjs`, `compose_gaclq_visuals.py`), trình tự kiểm tái lập offline (`reproduce_gaclq.py`) & hồ sơ GACLQ | `backend/tests/test_gaclq_spec_validator.py`, `docs/evaluation/geometry/runs/generalization-assurance-and-continual-learning-qualification/` |

## SS2 Semantic Presentation Contract & Closure (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Hợp đồng `semantic-presentation-contract/1`, bảo toàn ký hiệu nguồn (`_CONTEXT_PLANE_SYM_RE`, `_GREEK_PLANE_ID_MAP`), hoàn thiện dấu chấm `_finalize_step_sentence` (đóng `cs_rect` không sửa `planner.py`), phân tách tâm vs biên đường tròn (`classify_circle_section_points`), nhân chứng góc tù kề bù (`build_plane_angle_witness`), validator `19+7` bất biến & bộ quét xuất xứ mệnh đề (`_build_answer_leak_scanner`, bảo toàn `retired_ids`, lọc `solid_main`) | `backend/app/simulation/construction/{educational_presentation.py,graph.py,presentation_adapter.py}` |
| Bỏ fallback filler ở `buildDynamicPresentationPlan`, thực thi `visibility_lifecycle.hide_after_step`/`retired_ids`, loại `solid`/`curved_solid`/`quantity` khỏi highlight cục bộ, ẩn/hiện nguyên tử `.geo3d-nhan-mp` theo `stepVisualRoles`, tách cảnh báo cô lập tiếng Việt `PREMISE_MUTATING_EXPLORATORY` | `frontend/src/simulations/domains/geometry/{scene3d-auxiliary.ts,scene3d-semantic-policy.ts,scene3d-view.tsx}`, `frontend/src/state/construction-step-edits.ts` |
| Bộ kiểm thử hợp đồng ngữ nghĩa, biến thể hình thái, `10+` lớp đột biến, kiểm thử visibility/UI Step Editor & hồ sơ nghiệm thu SPCSC (`85` Chromium WebGL, `16`-ca locked qualification, `reproduce_spcsc.py`) | `backend/tests/test_spcsc_semantic_contract.py`, `frontend/src/simulations/domains/geometry/spcsc-contract-and-visibility.test.ts`, `frontend/src/state/construction-step-edits.test.ts`, `docs/evaluation/geometry/runs/semantic-presentation-contract-and-ss2-closure/` |
## Configuration, Brand & Domain Portability, Website Readiness & Accessibility Closure (2026-12-09)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Chính sách tên miền công khai & HTML placeholder trung tính dùng chung có kiểm tra fail-closed ở production (`isLocalOrLoopbackHostname`, `isKnownPreviewHostname`, `parsePublicSiteOrigin`, `extractDisplayDomain`, `renderPublicIndexHtml`, `__PUBLIC_SITE_ORIGIN__`, `publicSeoAssetsPlugin`, `%PUBLIC_SITE_URL%`, `%BRAND_*%`, CORS/CSP/DB `resolve_database_url`) | `frontend/src/utils/public-origin-policy.mjs`, `frontend/src/utils/public-origin-policy.d.mts`, `frontend/src/utils/site-config.ts`, `frontend/.env.example`, `frontend/.env.production`, `frontend/vite.config.ts`, `frontend/src/state/sharing.ts`, `frontend/index.html`, `backend/.env.example`, `backend/app/accounts/mailer.py`, `backend/app/accounts/router.py`, `backend/app/main.py`, `backend/app/persistence/db.py`, `docs/OPERATIONS.md` · kiểm: `frontend/src/components/__tests__/frontend-readiness-closure.test.tsx`, `backend/tests/test_deployment_security.py` |
| Cấu hình thương hiệu tập trung cho frontend, email, learner refusal, admin & xuất tài liệu (`brand.json`, `BRAND_PROFILE`/`BRAND_NAME`/`brandExportFilename`/`__BRAND_CONFIG__`, `backend/app/branding.py`), trình sinh & khóa đồng bộ ảnh Open Graph động theo thương hiệu & tên miền (`scripts/generate-og-image.mjs`, `og-image.lock.json`, `npm run og:generate` / `og:check`, `verifyOgImageSync`, `og-image.png`) | `frontend/src/brand.json`, `frontend/src/branding.ts`, `frontend/scripts/generate-og-image.mjs`, `frontend/scripts/generate-og-image.d.mts`, `frontend/scripts/og-image.lock.json`, `frontend/public/og-image.png`, `backend/app/branding.py`, `backend/app/accounts/{email_templates.py,service.py,router.py}`, `backend/app/learner_messages.py`, `backend/scripts/email_smoke_test.py` · kiểm: `frontend/src/branding.test.tsx`, `frontend/src/components/__tests__/frontend-readiness-closure.test.tsx`, `backend/tests/test_deployment_security.py` |
| Độ phân giải & áp dụng metadata SEO theo route (`resolveDocumentSeoMetadata`, `applyDocumentSeoMetadata`, canonical động theo origin cấu hình, `noindex, nofollow` cho route riêng tư/nháp/history/`internal_fixture`/`not_found`, Open Graph & Twitter meta, ảnh `og-image.png`), header bảo mật & CSP/HSTS/`X-Robots-Tag` | `frontend/src/utils/seo-metadata.ts`, `frontend/index.html`, `frontend/vercel.json`, `frontend/public/og-image.png` (`robots.txt` & `sitemap.xml` phát sinh tại build từ `frontend/vite.config.ts`) · kiểm: `frontend/src/vercel-config.test.ts`, `frontend/src/components/__tests__/frontend-readiness-closure.test.tsx` |
| Hook bẫy tiêu điểm & khôi phục tiêu điểm hộp thoại/ngăn kéo dùng chung (`useDialogFocusTrap`, `getFocusableElements`), loại bỏ `<main>` / `role="banner"` lồng nhau + liên kết bỏ qua nội dung (`.axo-skip-link`), tương phản chữ đạt AA (`--accent-orange-deep`/`--accent-green-deep`), điều hướng bàn phím & nhãn A11Y | `frontend/src/utils/use-dialog-focus-trap.ts`, `frontend/src/{App.tsx,components/AuthGateModal.tsx,components/AccountSettingsModal.tsx,components/HistoryView.tsx,components/LeftSidebar.tsx,components/LibraryView.tsx,components/ProblemInput.tsx,components/PhotoCameraView.tsx,components/SimulationWorkspace.tsx,components/WorkspaceTabBar.tsx,components/AdminWorkspaceView.tsx,components/landing/LandingHeader.tsx,components/landing/LandingSamples.tsx,components/HomeView.tsx,components/LandingView.tsx,simulations/domains/geometry/scene3d-view.tsx,styles/shell-base.css,styles/global.css}` · kiểm: `frontend/src/components/__tests__/frontend-readiness-closure.test.tsx`, `frontend/src/styles/tokens.test.ts` |

## Interactive Geometry Exploration (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Bộ phân tích năng lực thao tác trực tiếp theo DAG tổng quát kèm `WeakMap` cache (`analyzeSceneExplorationCapabilities`, `summarizeSceneCapabilities`: `slide_on_segment`, `slide_along_altitude`, `translate_plane_normal`, `slide_along_axis`, `drag_on_plane`, `scale_solid_dimension`, `selection_only`), toán học hữu tỉ chính xác `Frac`/`FracVec3` (`MAX_EXACT_BIG`, `fEq`), khóa cố định tâm/trung điểm & hạ cấp `unsupported_downstream_constraint` fail-closed, `updateSubEntitiesIncremental` nhận `baseRawScene` + bit chứng chỉ `pw` chống hồi sinh nhãn/chứng chỉ cũ, `canonicalizeExplorationOverrides` + `explorationTopologySignature` nhận diện chuyển cấu trúc thiết diện, `evaluateExplorationScene` & stack Undo/Redo/Khôi phục 1-drag = 1-transaction (trần `50` mục) (`createExplorationHistory`, `commitExplorationTransaction`, `undoExploration`, `redoExploration`, `restoreExplorationOriginal`) | `frontend/src/simulations/domains/geometry/scene3d-exploration.ts` · kiểm: `frontend/src/simulations/domains/geometry/scene3d-exploration.test.ts`, `frontend/src/simulations/domains/geometry/scene3d-exploration-invariants.test.ts` |
| Chọn thông minh đa phương thức (`computeAdaptivePickRadiiPx`, `rankSmartPickCandidates`, hợp nhất hit hộp nhãn màn hình, khóa chạm lặp nhanh giữ vững mục tiêu, `resolveRepeatTapCycle`), toán học kéo 1D/2D chống góc trượt camera (`computeConstrainedScreenDelta1D`, `computeDragPlaneIntersection`) & hình học gợi ý SVG né che khuất (`HINT_AUTO_HIDE_MS`, `computeContextualHintGeometry`) | `frontend/src/simulations/domains/geometry/pick-target.ts` · kiểm: `frontend/src/simulations/domains/geometry/scene3d-smart-picking.test.ts`, `frontend/src/simulations/domains/geometry/pick-target.test.ts` |
| Trình chiếu WebGL nâng cấp & kế thừa cache chính sách (`inheritTopologyPreservingPolicyCaches` giữ `_pedPlanCache`/`_pedPlanNoSplitCache`, loại bỏ kế thừa `_semanticContractCache`, và miễn kiểm mâu thuẫn giao tuyến chỉ cho giao điểm ẩn `exploratory_variant`): `patchSceneObjectInPlace` cập nhật hình học/màu tại chỗ 0-rebuild (`occluderGeomEpoch`, bounding volume mặt phẳng, sync đa giác & cache hiển thị `plane3` bẩn) + `overlayDepsRef` skip; `semanticIdOf` cố định `:proxy` và hậu tố xếp chồng; `applySelectionStylingInPlace` tách rebuild cấu trúc; thao tác trực tiếp capture-phase phục hồi `OrbitControls` qua 7 sự kiện; gợi ý SVG `.geo3d-interaction-hint` tự ẩn 2.5s & neo `__geo3d_editable_anchors` | `frontend/src/simulations/domains/geometry/scene3d-view.tsx`, `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · kiểm: `frontend/src/simulations/domains/geometry/scene3d.test.tsx` |
| Không gian làm việc tách rạch ròi `renderedScene` khám phá khỏi `sceneKhung` bất biến gốc với `baseTopoSig` quyết định incremental hay rebuild cấu trúc & truyền `sceneKhung` cho `updateSubEntitiesIncremental` (giữ nguyên Chia sẻ/Lịch sử/Thư viện và Các bước dựng gốc), gỡ bỏ hoàn toàn thẻ thông tin đối tượng bên phải (0px dịch chuyển bố cục), hợp nhất khôi phục một chạm `#btn-reset-pos` (bỏ `#geo-exploration-bar` thừa), phím tắt `Ctrl/Cmd+Z`/`Y`/`Shift+Z` có khóa input/modal, trạng thái gọn `#dock-exploration-steps-status` (`Các bước theo đề bài gốc`) & kiểu Notion Light Mode | `frontend/src/components/SimulationWorkspace.tsx`, `frontend/src/styles/global.css` · kiểm: `frontend/src/components/scene3d-interaction-lifecycle.test.tsx` |

## Product Functional Completion & Frontend Optimization (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Hardening bảo mật & độ ổn định baseline sản phẩm (bounded ingestion `admission.py`, SMTP TLS/daily cap/rate-limit/RBAC/`adminNote`/session rotation/maintenance/`SnapshotValidationError`/DOCX+OMML bounds/OCR env hygiene, client owner token `client-state-owner.ts`, build-time dev diagnostics gate `dev-diagnostics.ts`, auth refresh fail-closed & deep-link settlement) | `backend/app/ingestion/admission.py`, `backend/tests/test_product_security_hardening.py`, `frontend/src/utils/dev-diagnostics.ts`, `frontend/src/state/client-state-owner.ts`, `frontend/src/state/__tests__/product-security-reliability-hardening.test.tsx` |
| Bộ kiểm tra biên nhận nhẹ & trình dựng context `hopLeScene3D`/`hopLeChartMetric`/`toNumber`/`geometryStepCountLite`/`kiemChartMetricCholesky`/`normalizeCylinderEnvelopeTitle`/`attachProblemContextToScene` tách khỏi `scene3d-model.ts`/`scene3d-chart.ts`/`scene3d-metadata.ts` (giữ `index-*.js` ở `498,343 B`) và điều phối khôi phục phiên sau đăng nhập/đăng ký `executePostAuthRestorationAndPendingSave` / `applyIntendedDestination` / `restoreSavedDraftIfEmpty` tách khỏi `landing-geometry-data.ts` nhằm giảm kích thước entry bundle và tránh kéo `ProblemInput`/`geometry-samples` lên các route vỏ | `frontend/src/simulations/domains/geometry/scene3d-validate.ts`, `frontend/src/state/post-auth-restoration.ts` · kiểm: `frontend/src/components/__tests__/bundle-isolation.test.ts`, `frontend/src/components/auth-account-recovery.test.tsx`, `frontend/src/state/product-completion-reliability.test.ts` |
| Hoàn thiện gửi mail Resend (`EMAIL_MAX_PER_DAY`, `_reserve_volume_slot`/`_release_volume_slot`, `is_definite_non_delivery`, `emailDiagnostics`), bảo mật OTP/mật khẩu (`MAX_PASSWORD_LENGTH`, anti-enumeration), Admin DB `SELECT 1` probe + `_resolve_alembic_script_head` + `dbPoolSupported` + nullable `None` + `localOcrAvailable`, `guestTrialLimit`/`allowNewRegistrations`/`maintenanceMode`, `AdminUpdateUserBody` (`422` validation + `bonusQuotaToday`), sửa hồ sơ inline, mở `/history`, flush nháp `beforeunload`/`visibilitychange`, xóa cache `/api/health` lỗi & `resetHealthCache`, tái sử dụng raycaster + `cancelHoverRaf` & preload `/s/:shareId` | `backend/app/accounts/{mailer.py,email_templates.py,passwords.py,router.py,service.py}`, `backend/app/main.py`, `backend/scripts/email_smoke_test.py`, `frontend/src/{App.tsx,components/AdminWorkspaceView.tsx,components/AxoScrollbar.tsx,components/LandingView.tsx,components/LeftSidebar.tsx,components/LibraryView.tsx,components/ProblemInput.tsx,components/SessionCard.tsx,components/SimulationWorkspace.tsx,components/WorkspaceTabBar.tsx,components/icons.tsx,components/landing/LandingHowItWorks.tsx,components/landing/useLandingReveal.ts,components/landing/landing-geometry-data.ts,data/sample-catalog-meta.ts,data/sample-loader.ts,llm/client.ts,main.tsx,simulations/domains/geometry/scene3d-metadata.ts,simulations/domains/geometry/scene3d-model.ts,simulations/domains/geometry/scene3d-view.tsx,simulations/domains/semantic/index.ts,state/auth.ts,state/construction-step-edits.ts,state/history.ts,state/sharing.ts,state/store.ts,styles/global.css}` · kiểm: `backend/tests/{test_product_completion_auth_resend.py,test_product_completion_admin.py,test_product_completion_postgres.py}` · `frontend/src/state/product-completion-reliability.test.ts` |

## Adaptive Illustration Display (`svg-illustration/2@2.1`, 2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Kiểu dữ liệu, bảng màu chuẩn `Informative Mathematical Illustration`, revision trình bày `ILLUSTRATION_PRESENTATION_REVISION = "2.1"` & metric chẩn đoán tách biệt `mathematicalFidelity`, `visualQuality` và `semanticReadability` cho pipeline `svg-illustration/2` | `frontend/src/simulations/domains/geometry/illustration/illustration-types.ts` |
| Chuẩn hóa bước dựng hình cuối (`resolveFinalIllustrationState`), dấu vân tay cấu trúc FNV-1a streaming zero-allocation (`computeIllustrationFingerprint`: đánh dấu lô qua `markOwnedBatchScene3D` để `freezeImmutableScene3D` đóng băng bất biến sâu trễ ngay khi băm và chỉ memoize `WeakMap` trên bản bất biến, luôn tính tươi với bản mutable để chống stale in-place; `getMemoizedIllustrationFingerprint`, `getIllustrationSceneRefId`) độc lập `3d-capture/4`/`CACHE_VERSION`, phân ranh giới `public` vs `private:${userId}` (`resolveIllustrationScope`) | `frontend/src/simulations/domains/geometry/illustration/illustration-identity.ts` |
| Phép toán trực giao 3D→2D thuần không import `three` (`projectOrtho`, `buildOrthoBasis`, Cholesky `chart_metric`, nhận diện `CurvedVolume`, kiểm tra Oxyz thuần) | `frontend/src/simulations/domains/geometry/illustration/illustration-math.ts` |
| Bộ chọn góc nhìn trực giao thích ứng tổng quát giới hạn `<= 36` ứng viên kèm `extractSemanticTargets`, kiểm tra co rút đoạn mục tiêu (`minSegForeshorten`), định hướng mặt nón/trụ ngửa, độ mở Oxyz 3 trục, `minFocusOpen` & `minBaseOpen` | `frontend/src/simulations/domains/geometry/illustration/illustration-viewpoint.ts` |
| Bộ phân loại che khuất trực giao chính xác trên `Scene3D` cho khối lồi/lõm, nhiều khối, mặt cầu nội/ngoại tiếp, nón/trụ & vòng tròn/elip (`buildOrthoTriangles`, `classifySegmentSpansOrtho`, `computeCurvedSilhouetteGenerators`, `sampleAndClassifyLoop`) | `frontend/src/simulations/domains/geometry/illustration/illustration-occlusion.ts` |
| Bộ đặt nhãn hợp nhất không phụ thuộc ID đề, khoảng đệm `MIN_LABEL_CLEARANCE_PX = 2.0`, tránh góc bookmark, điểm, cạnh, cung góc (`angleArcPoints`), trục Oxyz, và định dạng nhãn có kiểm chứng từ nguồn (`formatGroundedPlaneLabel`, `formatGroundedPointLabel` kèm `H_A` subscript & lọc `_perp`) | `frontend/src/simulations/domains/geometry/illustration/illustration-labels.ts` |
| Engine dựng minh họa vector 2D trực giao thuần `renderIllustrationMode` (0 WebGL, 4 tầng phân cấp thị giác, viền nón/trụ theo đáy tròn 3D thực, lọc cung góc/chứng nhận đúng đích, hoist 3D occlusion 1 lượt + Pass-2 thuần 2D tại `180×110`, escape XML/XSS `escapeXml`, không sửa `Scene3D`) | `frontend/src/simulations/domains/geometry/illustration/illustration-renderer.ts` |
| Cache LRU giới hạn 64 mục tách `public` vs `private:${userId}`, khóa theo `svg-illustration/2@2.1`, `revisionKey` & `fingerprint`, cung cấp `peekIllustrationCached`/`peekIllustrationCachedByKey`/`peekIllustrationCachedIfMemoized`/`buildIllustrationLookupKey`, theo dõi `approxBytes`, hỗ trợ gỡ theo prefix `evictIllustrationCacheBySourcePrefix` và xóa nguyên tử qua `registerPrivateThumbnailCacheClearHandler` khi đăng xuất / đổi tài khoản | `frontend/src/simulations/domains/geometry/illustration/illustration-cache.ts` |
| Bộ điều phối render theo ngân sách khung hình `rAF` thuần không `three` (`enqueueIllustrationRender`, `enqueueWarmIllustrationReveal`, `tryClaimSyncWarmMountSlot`, `cancelIllustrationRender`, `clearPrivateIllustrationScheduler`: giới hạn 1 job JIT khung đầu / 2 job lạnh khi không trùng khung reveal, `MAX_SYNC_WARM_MOUNTS_PER_FRAME = 4`, `MAX_WARM_REVEALS_PER_FRAME = 4`, ngân sách `4.0 ms` mỗi khung hình) | `frontend/src/simulations/domains/geometry/illustration/illustration-scheduler.ts` |
| Client tải `Scene3D` theo lô giới hạn `<= 24` ID / lượt qua `POST /api/library/saved/illustrations` (`useLibraryIllustrationStore`, đồng thời `<= 2` toàn cục qua hàng đợi chung, tuần tự hóa giải mã JSON & commit từng lát `MAX_BATCH_COMMIT_SLICE = 8` qua `requestAnimationFrame` để tránh nghẽn khung hình, token đơn điệu chống stale race, dọn ngay khi bỏ lưu/thu hồi qua hook tách chunk `illustration-lifecycle-hooks.ts` để giữ `svg-illustration/2` ngoài entry bundle) | `frontend/src/simulations/domains/geometry/illustration/library-illustration-client.ts`, `frontend/src/simulations/domains/geometry/illustration/illustration-lifecycle-hooks.ts` |
| Thành phần trình bày thuần `IllustrationSurface` (`React.memo`, chế độ `deferColdRender` không băm đồng bộ khi mount/chuyển tab, ưu tiên `peekIllustrationCachedIfMemoized` kết hợp `tryClaimSyncWarmMountSlot` & hàng đợi `rAF`, render SVG trực tiếp + `<tspan>` subscript, fallback `GeometryFamilyIcon` an toàn khi thiếu/lỗi `Scene3D`) & tích hợp phân bổ khung hình thẻ `SAVED_CARDS_MOUNT_SLICE = 12` trên tab `Đã lưu` (chính thức thay thế & retire `3d-capture/4`) | `frontend/src/simulations/domains/geometry/illustration/IllustrationSurface.tsx`, `frontend/src/components/LibraryView.tsx` · kiểm: `frontend/src/simulations/domains/geometry/illustration/illustration-mode.test.tsx`, `frontend/src/components/__tests__/library-view-illustration-integration.test.tsx` |
| Bộ phân giải nguồn `Scene3D` fail-closed cho thẻ `Đã lưu` theo quyền tài khoản, dữ liệu batch `available_library_batch` và khớp chính xác tuyệt đối `hasExactRevisionMatch` (loại bỏ dung sai wall-clock, chặn DP-1/DP-2/cross-account/stale cache) | `frontend/src/simulations/domains/geometry/illustration/saved-illustration-resolver.ts` · kiểm: `frontend/src/simulations/domains/geometry/illustration/library-saved-illustration.test.tsx` |

## Integrated Product Completion, Auth/Resend, Mobile/Camera & Sharing Release (2026-12-05)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Hoàn thiện Auth lifecycle (`must_change_password` 403 `PASSWORD_CHANGE_REQUIRED`, xoay session CWE-384, refresh sau verify/reset), bảo vệ Resend outbox cục bộ + `_send_email_with_token_rollback` thu hồi token/cooldown khi provider lỗi, `effective_guest_trial_limit`, `_ALLOWED_TEACHER_VERIFY_MODES` & bool-as-int 422, `_delete_user_records` dọn orphan, `/api/diagnostics/semantic` chỉ Admin `401/403 no-store` | `backend/app/accounts/{policy.py,router.py}`, `backend/app/main.py`, `backend/app/simulation/step_edit_router.py` · kiểm: `backend/tests/{test_account_lifecycle_regression.py,test_auth_otp_security.py,test_guest_trial.py,test_route_trace_json_safe.py,test_v28_admin_account.py}` |
| Hỗ trợ lưu lại DP-2 (`hidden=true` history upsert & top-30 LRU `preserve_hidden_keys`) và API Chia sẻ an toàn (`sqlite_owner_share_lock`, `snapshot_sha256` dedup/revision fork, làm tròn `cameraPose`, `alternative_plans` xác minh, `_require_share_user`) | `backend/app/library/service.py`, `backend/app/sharing/{router.py,service.py,snapshot.py}` · kiểm: `backend/tests/{test_personal_library.py,test_simulation_sharing.py,test_simulation_sharing_postgres.py}` |
| Hoàn thiện Mobile Composer bottom-dock + `VisualViewport` keyboard tracking, Camera compact floating sheet (`44×44` icon-only tools, full-bleed cover, torch gating), tách menu `+` Mobile/iPad (`Chụp ảnh`/`Chọn ảnh`/`Chọn tệp`), chặn mở webcam nhầm Desktop & khôi phục bố cục Landing `100svh - 72/68px` | `frontend/src/components/{HomeView.tsx,ProblemInput.tsx,PhotoCameraView.tsx,PhotoProblemDialog.tsx,ScreenCaptureDialog.tsx,photo-problem-flow.ts}`, `frontend/src/components/landing/{LandingFooter.tsx,LandingHeader.tsx,LandingHeroV14.tsx,landing-geometry-data.ts,landing.css}`, `frontend/src/llm/{client.ts,input.ts}` · kiểm: `frontend/src/components/__tests__/{mobile-experience-refinement.test.tsx,v92-composer-upload.test.tsx,v942-claude-menu-capture.test.tsx}`, `frontend/src/components/{photo-problem-panel.test.tsx,slice2-composer.test.tsx}` |
| Hoàn thiện Admin CSV neutralization (`sanitizeCsvFormulaCell`), `AccountSettingsModal` (`bonusQuotaToday`), Workspace (`moreMenuOpen` resize/focus, `editVersion`, `step-edit-auth-error`), cô lập state đổi tài khoản (`draftAttachments`, `stepEdits`), DP-2 `pendingSavedTabRehydrate` hòa giải sạch trên nền 2 tab Library (`b3a5c0c63`) | `frontend/src/{App.tsx,components/AccountSettingsModal.tsx,components/AdminWorkspaceView.tsx,components/AuthPageView.tsx,components/LeftSidebar.tsx,components/LibraryView.tsx,components/ShareSimulationDialog.tsx,components/SharedSimulationView.tsx,components/SimulationWorkspace.tsx,components/TopNav.tsx,components/icons.tsx,state/auth-navigation-context.ts,state/construction-step-edits.ts,state/history.ts,state/library.ts,state/sharing.ts,state/store.ts,styles/global.css}` · kiểm: `frontend/src/components/__tests__/simulation-sharing.test.tsx`, `frontend/src/components/{admin-functional-refinement.test.tsx,auth-account-recovery.test.tsx,navigation-account-and-history.test.tsx}`, `frontend/src/state/__tests__/personal-library.test.tsx`, `frontend/src/styles/{tokens.test.ts,transition-semantics.test.ts}` |

## Curated Sample Illustrations, 2-Tab Library & Simplified Share (2026-12-05)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Ánh xạ 11 bài mẫu công khai tới bộ hình minh họa tĩnh `.svg` chuẩn `Informative Mathematical Illustration` (`/assets/library/samples/<slug>.svg`, gồm 8 thiết kế toán học trực giao `#01, #02-v5, #03-v4, #05, #06, #08, #09, #11` và 3 SVG xuất nguyên vẹn từ `templates.tsx` `#04, #07, #10`) | `frontend/src/simulations/domains/geometry/thumbnail/sample-thumbnail-assets.ts`, `frontend/public/assets/library/samples/*.svg` · kiểm: `frontend/src/simulations/domains/geometry/thumbnail/sample-thumbnail-assets.test.ts` |
| Thư viện 2 tab (`Bài mẫu` & `Đã lưu`, ép `?tab=shared` → `samples`), `SampleCardThumbnail` dùng `.svg` tĩnh kèm fallback `<CatalogSamplePreview>`, hộp thoại Chia sẻ tinh giản 1 nút `Sao chép liên kết` tạo-khi-nhấn (`0` WebGL, `IconShare2` không hộp bao, dịch chuyển `0px`, mobile floating sheet, không Revoke UI, mã hóa lỗi an toàn) & thông điệp `/s/:shareId` không khả dụng thống nhất | `frontend/src/components/LibraryView.tsx`, `frontend/src/components/ShareSimulationDialog.tsx`, `frontend/src/components/SharedSimulationView.tsx`, `frontend/src/components/icons.tsx`, `frontend/src/state/sharing.ts`, `frontend/src/state/store.ts`, `frontend/src/styles/global.css` · kiểm: `frontend/src/components/__tests__/simulation-sharing.test.tsx`, `frontend/src/state/__tests__/personal-library.test.tsx`, `frontend/src/components/geometry2d/geometry2d-illustration-system.test.tsx` |

## Personal Library, Unified Management Menus & Workspace Finalization (2026-12-02)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Mô hình `SavedSimulation`, allowlist 11 bài mẫu công khai đồng bộ 1:1 với catalog, migration bổ sung `f2c9a4e8b1d3` & `a4d7e2b9c5f1` (`history_hidden_at` cho DP-2 không xóa dây chuyền sang thư viện/chia sẻ), API `/api/library/saved*` (phân biệt 7 họ khối hình học `cube`/`prism`/`pyramid`/`sphere`/`cylinder`/`cone`/`neutral` gồm snapshot liên kết chia sẻ, chống IDOR/spoofing, giới hạn cấu hình `PERSONAL_LIBRARY_MAX_ITEMS`, thu hồi chia sẻ che dữ liệu riêng tư DP-1, thu hồi bản ghi ẩn khi hết tham chiếu & xóa tài khoản sạch orphan, `0` `/api/analyze`, `X-Robots-Tag: noindex, nofollow`), bảo vệ bài cá nhân đã lưu khỏi History LRU 30 mục + `.limit(30)` + khóa PG `.with_for_update()` đồng bộ thứ tự lock & kiểm user tồn tại chống race (`401 SESSION_INVALID`) | `backend/app/persistence/library_models.py`, `backend/app/persistence/classroom_models.py`, `backend/alembic/versions/f2c9a4e8b1d3_add_saved_simulations_table.py`, `backend/alembic/versions/a4d7e2b9c5f1_add_history_hidden_at_to_learning_history.py`, `backend/app/library/__init__.py`, `backend/app/library/catalog.py`, `backend/app/library/service.py`, `backend/app/library/router.py`, `backend/app/accounts/router.py`, `backend/app/sharing/service.py`, `backend/app/sharing/router.py`, `backend/app/persistence/db.py`, `backend/alembic/env.py`, `backend/app/main.py` · kiểm: `backend/tests/test_personal_library.py`, `backend/tests/test_personal_library_concurrency_pg.py` |
| Điều hướng đăng nhập trực tiếp (`/login`, `/register`) không vòng lặp với Open Redirect sanitization & phục hồi ngữ cảnh đơn nhiệm vụ `pendingAuthSave` (`auth-navigation-context.ts`, `learner-recovery-snapshot.ts` kèm `sheetSnap`), cô lập lỗi cục bộ `sidebar` / `library` / `study-dock` & màn hình lỗi toàn cục Notion Light Mode `AxoGlobalErrorState` (`shell-base.css`), sửa rò rỉ listener `OrbitControls` `controlsRoot` & `AxoScrollbar`, nút Bookmark góc phải trên thẻ `Đã lưu` & bộ icon 7 họ khối hình học (`cube`, `prism`), thanh mobile gọn `Công cụ [3D]` không chấm màu, State Personal Library (`usePersonalLibraryStore`, `librarySourceKey`, `isSavedSimulationInStore`), menu quản lý thống nhất Workspace & Sidebar không đường phân cách, phím tắt theo phạm vi menu (`P/R/S/I`, `Esc`, `Arrows`, `Tab`, chặn IME/input/modifier/repeat) | `frontend/src/state/auth-navigation-context.ts`, `frontend/src/state/library.ts`, `frontend/src/state/learner-recovery-snapshot.ts`, `frontend/src/state/store.ts`, `frontend/src/components/management-menu-utils.tsx`, `frontend/src/components/geometry2d/family-icons.tsx`, `frontend/src/components/SimulationWorkspace.tsx`, `frontend/src/components/LeftSidebar.tsx`, `frontend/src/components/LibraryView.tsx`, `frontend/src/components/ShareSimulationDialog.tsx`, `frontend/src/components/ErrorBoundary.tsx`, `frontend/src/components/AxoScrollbar.tsx`, `frontend/src/components/landing/landing-geometry-data.ts`, `frontend/src/App.tsx`, `frontend/src/simulations/domains/geometry/scene3d-view.tsx`, `frontend/src/styles/shell-base.css`, `frontend/src/styles/global.css` · kiểm: `frontend/src/components/__tests__/management-menu-shortcuts.test.tsx`, `frontend/src/state/__tests__/personal-library.test.tsx`, `frontend/src/components/__tests__/landing-auth-navigation.test.tsx`, `frontend/src/components/axo-runtime-recovery.test.tsx` |
| Tích hợp phát hành & hoàn thiện nghiệp vụ (`RELEASE_INTEGRATION_AND_FUNCTIONAL_COMPLETION_REPORT.md`): xoay token session chống CWE-384 (`attach_user`, `register`, `login`), rate-limit `change-password`, thu hồi session/token khi forced `reset-password`, chặn `verify-email` với `suspended`/`pending_activation`, `401 SESSION_INVALID` khi tạo share với session mất user, khóa đọc `with_for_update(read=True)` trên public share, CORS `Idempotency-Key`/`X-Axo-Client-Session`, gỡ dev-override che `.env` trong `docker-compose.yml` + tài liệu `ALGOSIM_OTP_SECRET`, chống hồi sinh lịch sử DP-2 (`skipHistoryRecord` khi mở từ `Đã lưu`), giữ `cameraPose` khi mở link chia sẻ, xử lý `404` idempotent khi bỏ lưu & deferred email verification | `backend/app/accounts/service.py`, `backend/app/accounts/router.py`, `backend/app/sharing/service.py`, `backend/app/main.py`, `backend/.env.example`, `docker-compose.yml`, `frontend/src/components/AuthPageView.tsx`, `frontend/src/components/SharedSimulationView.tsx`, `frontend/src/components/AxoErrorExperience.tsx`, `frontend/src/state/auth.ts`, `frontend/src/state/history.ts`, `docs/evaluation/geometry/runs/simulation-sharing-export/RELEASE_INTEGRATION_AND_FUNCTIONAL_COMPLETION_REPORT.md` · kiểm: `backend/tests/test_auth_api.py`, `backend/tests/test_auth_account_recovery.py`, `backend/tests/test_deployment_security.py`, `backend/tests/test_simulation_sharing.py`, `backend/tests/test_postgres_axo_history_migration.py` |
## SS1 Final Stabilization & Integration Handoff (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Ổn định hóa SS1 & bàn giao tích hợp (`slm_verified_normalizer.py` `VN02`/`VN06`/`VN20`/`VN21`; `compositional_clause_analysis.py` `META_NO_CALC_RE`; `local_geometry_parser.py` `_RX_S142`/`_RX_S167`; `local_clause_refs_wire.py` chặn trùng `solid_id`/`section_id`, siết `m-area`, siết `qty_tokens` giảm hallucination `13->7`; `adaptive_input_router.py` bỏ retry `MISSING_DIMENSION` & thêm telemetry `slm_inference_calls`/`wire_fallback_*`; cô lập host cache 4 test Phase 3/4; `EXIT_B` + `EXIT_C` `STOP_AT_OWNER_REVIEW`) | `backend/app/ai/{slm_verified_normalizer,compositional_clause_analysis,local_geometry_parser,local_clause_refs_wire,adaptive_input_router}.py`, `backend/tests/geometry/{test_model1_semantic_unit_and_metamorphic,test_model1_phase3_optimization,test_model1_phase4_optimization}.py`, `docs/evaluation/geometry/runs/model1-final-stabilization-handoff/{REPORT.md,CANDIDATE_SELECTION_DECISION.json,INTEGRATED_READINESS_AND_BLOCKERS.json,ACCEPTANCE_RECONCILIATION_AND_ERRATA.json,STABILIZATION_VERIFICATION_AND_GRAMMAR_AUDIT.json,LIVE_CYCLE2_STABILIZATION_24_E2E.json,LIVE_CYCLE2_POSTPUB_54_H2H_E2E.json,SUPPORTED_CAPABILITY_MATRIX.json,EXPOSURE_REGISTRY.json,SHARED_CONTRACT_AND_INTEGRATION_HANDOFF.md,STORAGE_LIFECYCLE_AUDIT.json,run.json}` |

## Model 1 Phase 12 — Live Semantic Validation & Simulation Integration (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Phase 13 phục hồi bền vững ngữ nghĩa & tách neuro-symbolic (`local_clause_refs_wire.py` GBNF động `build_grammar_for_source`, tách `equal_length` lập phương, khóa đơn khối `s1`/`sec1`, chặn `right_prism` xiên, `quad-ref`; `local_slm_extractor.py` GBNF động `r2` & ép `eff_cache_prompt=False`; `slm_verified_normalizer.py` & `compositional_clause_analysis.py` `VN20` opener tồn tại/cực tính & meta không số; `adaptive_input_router.py` & `local_slm_runtime.py` chọn chiến lược `F2`/`F3` `bounded_fallback_r2_v10`; `runtime_identity.py` & `hybrid_offline.py` bảo toàn danh tính chủ thể; mặc định `AxoV9`/`AxoV10-R` bảo toàn `41/41 IP3-41`) | `backend/app/ai/local_clause_refs_wire.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/ai/slm_verified_normalizer.py`, `backend/app/ai/compositional_clause_analysis.py`, `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/local_slm_runtime.py`, `backend/app/runtime_identity.py`, `backend/app/ai/hybrid_offline.py` · kiểm: `backend/tests/geometry/test_model1_semantic_unit_and_metamorphic.py` cùng 9 suite `geometry`/`hybrid`/`cache` (`166 passed, 1 skipped`) |
| Sửa nguyên nhân gốc SS1 (`hybrid_offline.py` nối `wire_format`/`recovery_mode`, cô lập cache SQLite `r2` vs `v9`/`v10` giữ nguyên danh tính `v9_dict`, `localSlmWireFormat`; `adaptive_input_router.py` đồng bộ `eff_wire_fmt`; `local_geometry_parser.py` tổng quát chóp/tam giác đáy/mặt cầu ngoại tiếp/mặt cắt, chặn trung điểm thiếu cạnh `AMBIGUOUS_FACT`, rule `7b-2` `highlight_geometry`; `slm_verified_normalizer.py` opener `Cho trước` & post-đều bảo toàn cực tính; `local_clause_refs_wire.py` khôi phục quote mệnh đề mặt cầu `r2`) — mặc định `AxoV10-R + P8-S` bảo toàn (`41/41 IP3-41` hậu sửa) | `backend/app/ai/hybrid_offline.py`, `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/local_geometry_parser.py`, `backend/app/ai/slm_verified_normalizer.py`, `backend/app/ai/local_clause_refs_wire.py` · kiểm: `backend/tests/geometry/test_local_clause_refs_hybrid.py` cùng 6 suite `geometry`/`hybrid`/`cache` liên quan (`175 passed, 0 failed`) |
| Bằng chứng & công cụ SS1 Phase 12 (`BLOCKED_PENDING_ROOT_CAUSE_CORRECTION` · `OWNER_REVIEW`: `14/14` chẩn đoán, `10/20` live dương / `4/4` âm `0 wrong_served`, `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`, `P12L-REC-02 PREVIEW_RESULT_INVALID`, `8/41 IP3-41 r2`, `1047/1077` raw / `1048/1077` hậu `FH_62` trên `13` suite dài, `15/18` perturbation, SS2 dual-snapshot `fc9a4bf662` & `9a7c73c5e` với `8/8 midpoint MISSING_GOAL`, Linux `4C/4G` `872.58 MiB` / `0 OOM`, dọn thu hồi `1.536 GiB`) | `docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/{MODEL1_PHASE12_REPORT.md,CANDIDATE_SELECTION_DECISION.json,INTEGRATED_READINESS_AND_BLOCKERS.json,SHARED_CONTRACT_AND_SS2_HANDOFF.md,BASELINE_AND_PHASE11_AUDIT.json,STORAGE_LIFECYCLE_AUDIT.json,SIMULATION_FIRST_SEMANTIC_CONTRACT.json,QUALIFY_WITHOUT_NUMERIC_ANSWERS.json,STUDENT_ANSWER_DISCLOSURE_AUDIT.json,PRE_FIX_DIAGNOSIS.json,ROOT_CAUSE_ATTRIBUTION.json,LIVE_BROWSER_E2E_EVALUATION.json,LIVE_HTTP_EVALUATION.json,REAL_OUTPUT_QUALIFICATION.json,RUNTIME_AND_LIVE_PERFORMANCE.json,SS2_COMPATIBILITY_REPLAY.json,LEGACY_AND_GENERALIZATION_QUALIFICATION.json,LINUX_4C4G_QUALIFICATION.json,run.json}` |

## Model 1 Phase 11 — Semantic Reliability, Hybrid Qualification & Q5_K_M Candidate (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Khắc phục 3 lỗi biên Hybrid/Extractor/Runtime (`adaptive_input_router.py` giữ `det_v3` `v4` parser & leo thang nguồn thô `cleaned_input` cho `r2`; `local_slm_extractor.py` tắt `n_predict` retry ladder trên GBNF `r2`; `local_slm_runtime.py` khóa khớp `model_key` cho cấu hình thử nghiệm `v10`/`v10r` tránh chiếm quyền `AxoV10-R`) & siết GBNF `compact_clause_refs_v2` (`local_clause_refs_wire.py`, `336/336` gold pass, `9/9` malformed chặn) | `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/ai/local_slm_runtime.py`, `backend/app/ai/local_clause_refs_wire.py` · kiểm: `71 passed, 0 failed` (`backend/tests/geometry/{test_local_clause_refs_wire.py,test_local_clause_refs_hybrid.py,test_slm_compact_extraction.py,test_local_slm_understanding.py}`, `backend/tests/test_hybrid_route_d_cache_and_rollback.py`) |
| Bằng chứng & công cụ SS1 Phase 11 (`OPTION_A` `OWNER_REVIEW`: `AxoP11R2Mixed-Q5_K_M` + `P11-Hybrid` đạt **`94/100`** holdout khóa `100` ca, `92/100` cô lập, `66/69` chẩn đoán P10, `0 wrong_served`, `41/41 IP3-41`, `75/75` + `70/70` SS2 `fc9a4bf662` parity với `0` `MISSING_GOAL` mới, Linux 4c/4g `897.89 MiB` / `0 OOM`; bảo toàn mặc định `AxoV10-R + P8-S`) | `docs/evaluation/geometry/runs/model1-semantic-reliability-hybrid/{MODEL1_PHASE11_REPORT.md,CANDIDATE_SELECTION_DECISION.json,INTEGRATED_READINESS_AND_BLOCKERS.json,HYBRID_ROUTING_DIAGNOSIS_AND_EVALUATION.json,SEMANTIC_FAILURE_ATTRIBUTION.json,QUANTIZATION_DIAGNOSIS.json,ISOLATED_AND_HYBRID_EVALUATION.json,LEGACY_REGRESSION_EVALUATION.json,LINUX_4C4G_QUALIFICATION.json,SS2_COMPATIBILITY_REPLAY.json,SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md,PHASE10_EVIDENCE_AUDIT.json,DATASET_AUDIT_AND_NONOVERLAP.json,TRAINING_CURRICULUM_AND_LEARNING_CURVES.json,run.json}` |

## Model 1 Phase 10 — `compact_clause_refs_v2` (`r2`), Curriculum Learning & Generalization (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Wire & ngữ pháp GBNF opt-in `compact_clause_refs_v2` (`r2`, giảm `2.48x–3.11x` completion tokens so với `r1`, hạ tất định ra `typed-fact-next/2`, hỗ trợ `derived_sections.constrained` C17 và `target_solid_id` giao tuyến, giữ nguyên `AxoV10-R` + `compact_tuple_v10` mặc định) | `backend/app/ai/local_clause_refs_wire.py` · kiểm: `backend/tests/geometry/test_local_clause_refs_wire.py` (`41 passed` cùng `backend/tests/geometry/test_local_semantic_wire.py`) |
| Bộ công cụ & bằng chứng thực nghiệm SS1 Phase 10 (chẩn đoán Phase 9, Same-83 Causal Ablation, curriculum `half/full`, holdout khóa `69` ca, so sánh `P8-S` vs `P10-Hybrid`, kế thừa `IP3-41` `41/41`, replay SS2 bất biến `fc9a4bf662`, Docker Linux `4 vCPU / 4 GiB` offline, lựa chọn ứng viên `OWNER_REVIEW`) | `docs/evaluation/geometry/runs/model1-semantic-learning-generalization/MODEL1_PHASE10_REPORT.md`, `docs/evaluation/geometry/runs/model1-semantic-learning-generalization/CANDIDATE_SELECTION_DECISION.json`, `docs/evaluation/geometry/runs/model1-semantic-learning-generalization/LINUX_4C4G_QUALIFICATION.json`, `docs/evaluation/geometry/runs/model1-semantic-learning-generalization/SS2_COMPATIBILITY_REPLAY.json`, `docs/evaluation/geometry/runs/model1-semantic-learning-generalization/SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md`, `docs/evaluation/geometry/runs/model1-semantic-learning-generalization/run.json` |
## SS2 Semantic Presentation Integration & Qualification (`SPIQ`, 2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Chính sách 5 tầng L1–L5 (`_first_step_of = min(vlc_fs, step_fs)`, `L1_plane_section_binding_sound`), tách `tgt_st` & nhân chứng góc all-given (`tgt_st is None and ang_wit is not None`), thu hồi sớm `carrier_retire_at_step` & cô lập `active_windows` đa mục tiêu (`hide_after_step`/`reappear_steps`/`reappear_ids`), lọc Student projection (`response_projection.py`), khóa RBAC/premise VACL (`edit_bridge.py`), cùng tái tính `7` bộ sinh đoạn nhân chứng (`_reevaluate_object`) cho Teacher Step Editor | `backend/app/ai/response_projection.py`, `backend/app/simulation/construction/{educational_presentation.py,presentation_adapter.py,vacl/edit_bridge.py}`, `backend/app/simulation/geometry_functions/step_editor.py` |
| Chuẩn hóa `active-windows/2` trên 22 bài mẫu (`sample-loader.ts`), hợp đồng hiển thị/góc Student không cần `q.value`, cô lập Step Editor trên UI (`construction-step-edits.ts`), cùng bổ sung tùy chọn TypeScript `FormationStep.formation_roles?: string[]` & `FormationStep.reappear_ids?: string[]` | `frontend/src/data/sample-loader.ts`, `frontend/src/state/construction-step-edits.ts`, `frontend/src/simulations/domains/geometry/{scene3d-model.ts,scene3d-auxiliary.ts,scene3d-semantic-policy.ts,scene3d-view.tsx,spiq-unified-visibility.test.ts}` |
| Bộ kiểm thử trình bày ngữ nghĩa SPIQ/GACLQ (`test_spiq_semantic_presentation_qualification.py`, `test_gaclq_*.py`), chẩn đoán `176` cảnh, bộ khóa 1-shot `24` ca, nghiệm thu Chromium `11` trạng thái `CR-07` và công cụ kiểm chứng chữ ký | `backend/tests/geometry/test_spiq_semantic_presentation_qualification.py`, `backend/tests/{test_gaclq_generalized_quality_gate.py,test_gaclq_dihedral_boundary.py,test_gaclq_spec_validator.py,test_gaclq_vacl_and_feedback_qualification.py}`, `docs/evaluation/geometry/runs/semantic-presentation-integration-and-qualification/` |

## SS2 Construction Presentation Policy & Final Validation (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Ngôn ngữ 3 cấp không lặp (`are_texts_paraphrase_or_duplicate`, `normalize_three_tier_step_copy`, chuẩn Cấp 1 bài mẫu, tách Cấp 3 nhị diện/3 đường vuông góc), DAG multi-goal `MEASURE_GOAL` folding, vòng đời `superseded_math_helper`/`cutting_plane`/`solid_face_plane`/circumsphere + `reappear_steps`/`active_goal_groups`, validator 19 bất biến + validator bài mẫu chính thức | `backend/app/simulation/construction/{educational_presentation.py,graph.py,presentation_adapter.py}` |
| Tiêu thụ `reappear_steps`, `lifecycle_reason`, `active_goal_groups`, cô lập mục tiêu chéo giữ `"given"`/`"free"`, lọc `superseded_math_helper` & paraphrase/filler Cấp 2–3 đồng bộ UI | `frontend/src/simulations/domains/geometry/{scene3d-model.ts,scene3d-auxiliary.ts,scene3d-semantic-policy.ts}` |
| Bộ kiểm thử trình bày 3 cấp, vòng đời phụ trợ, multi-goal DAG, validator 19 bất biến, đồng bộ test CRPF/GCRPQ & hồ sơ CPPFV (`86` Chromium, `20` ca `INTERNAL_HOLDOUT`) | `backend/tests/{test_cppfv_presentation_policy.py,test_crpf_point_provenance_and_pedagogy.py,test_gcrpq_generalized_reliability.py}`, `frontend/src/simulations/domains/geometry/cppfv-lifecycle-and-language.test.ts`, `docs/evaluation/geometry/runs/construction-presentation-policy-final-validation/` |

## SS2 Generalized Construction Reliability & Pedagogical Qualification (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Chuẩn hóa đơn vị word-boundary (`_infer_source_length_unit`, `resolve_effective_display_length_unit`), tỉa điểm tính toán dư (`classify_point_necessity`), nhân chứng trung trực ngoại tiếp nón & tia góc nhị diện, kiểm tra thiết diện/mặt song song hữu tỷ, validator 11 bất biến lúc biên dịch (`validate_student_presentation_output`) + metadata `coincides_with_solid_face`, `visual_role`, `visibility_lifecycle`, `retired_ids` | `backend/app/simulation/construction/{bridge.py,educational_presentation.py,graph.py,presentation_adapter.py}` |
| Phân loại 5 lớp sửa bước giáo viên (`EDIT_SEMANTIC_CLASSES`, `PREMISE_MUTATING_EXPLORATORY`, `INELIGIBLE_PREMISE_MUTATED`), chặn `promote_to_training=True` & export, kiểm tra đủ `pending_premise_map`, fallback replay `"INELIGIBLE"` | `backend/app/simulation/geometry_functions/feedback_dataset.py`, `backend/app/simulation/step_edit_router.py`, `backend/app/simulation/construction/vacl/edit_bridge.py` |
| Tiêu thụ metadata hữu tỷ `coincides_with_solid_face`/`visibility_lifecycle`/`retired_ids` thay heuristic float `facePlanes`/`isSolidFacePlane`, bỏ `"Kết luận mục tiêu"` & check `producer ===`, dọn `.distanceToSquared(` & assertion cũ | `frontend/src/simulations/domains/geometry/{scene3d-model.ts,scene3d-semantic-policy.ts,scene3d-auxiliary.ts,scene3d-view.tsx,axo-pedagogical-presentation-policy.test.tsx}` |
| Bộ kiểm thử H1–H5 (gồm `14/14` mutation + DB gate), đồng bộ test CRPF/ECQ/VACL/SVAF/SRFRA & hồ sơ kiểm chứng GCRPQ (`69` ca Chromium, `16` ca blind khóa trước) | `backend/tests/test_gcrpq_generalized_reliability.py`, `backend/tests/test_crpf_point_provenance_and_pedagogy.py`, `backend/tests/geometry/{test_ecq_educational_construction_and_vacl.py,test_srfra_scientific_freeze_and_config.py,test_svaf_visual_and_vacl_audit.py,test_vacl_closed_loop_implementation.py}`, `docs/evaluation/geometry/runs/generalized-construction-reliability-pedagogical-qualification/` |

## SS2 Construction Reasoning & Pedagogical Fidelity (2026-12-07)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Xuất xứ điểm (`point_provenance`, `is_free_representative`), bỏ rò rỉ `'3a'` ở mặt cắt song song trục, tra tọa độ hợp nhất `proof_graph` + `frame.points` (`_coord_key`), 3 đường vuông góc Case A+B (`detect_perp_face_altitude_witness`), phân rã vết song song `S2_19`, pha `"skew_check"` + văn phong sư phạm sạch cụm máy | `backend/app/simulation/construction/educational_presentation.py`, `backend/app/simulation/construction/graph.py`, `backend/app/simulation/construction/presentation_adapter.py` |
| Timeline hình thành mặt cầu 4 nhịp (`Workstream G2`, `prevPresentIds`, Step-0 trigger, transient `sphere_radius_guide` giữ `yieldColinear: true`) & test G2 | `frontend/src/simulations/domains/geometry/scene3d-view.tsx`, `frontend/src/simulations/domains/geometry/axo-ui-ux-and-pedagogical-presentation-audit.test.tsx` |
| Bộ kiểm thử xuất xứ điểm, 21 UCPFSQ + 12 tổng quát hóa & đối soát hợp đồng `formation.steps` | `backend/tests/test_crpf_point_provenance_and_pedagogy.py`, `backend/tests/geometry/test_session2_learnable_policy_and_closure.py`, `docs/evaluation/geometry/runs/construction-reasoning-pedagogical-fidelity/` |

## SS2 Unified Construction Presentation & Final SS2 Qualification (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Khớp đỉnh đáy chóp đứng thẳng, gộp `CLOSE_SECTION` + `kq_goal`, nhân chứng `OHM`, giao tuyến song song `MH`, bước đơn mặt cầu + `(Q)` hình nón, xóa continuity boilerplate | `backend/app/simulation/construction/educational_presentation.py`, `backend/app/simulation/construction/graph.py`, `backend/app/simulation/construction/presentation_adapter.py`, `backend/app/simulation/geometry_functions/construction_continuity.py` |
| Tách 3 cờ `diagnostic_storage_eligible` / `negative_validation_eligible` / `preference_training_eligible`, chặn sửa `readout_ids`, tùy chọn `optimizer_mode="proximal_anchored"` trong `trainer.py` | `backend/app/simulation/construction/vacl/{schema.py,edit_bridge.py,curator.py,preference_bridge.py,trainer.py}` |
| Xóa `#dock-goal-summary`, bộ chuyển cách gọn inline `‹ Cách 1/N ›`, nhận `pedagogical_subtitle`, `Xem giải thích` chọn lọc, hoạt ảnh đơn bước mọi `ball`, ẩn/khôi phục thuận nghịch bằng `toVec3`, góc nhìn mở đáy `sin(20°)` | `frontend/src/components/{ConstructionPlanSwitcher.tsx,SimulationWorkspace.tsx}`, `frontend/src/simulations/domains/geometry/{scene3d-model.ts,scene3d-semantic-policy.ts,scene3d-view.tsx,scene3d-auxiliary.ts,scene3d-camera.ts,Scene3DExplorer.tsx}`, `frontend/src/styles/global.css` |
| Bộ kiểm thử đối soát CPSEQ, RBAC/presentation, headless Chromium 43 ca + 28 ảnh proof + 5 contact sheet + VACL diagnosis & báo cáo UCPFSQ | `backend/tests/geometry/{test_ecq_educational_construction_and_vacl.py,test_vacl_closed_loop_implementation.py,test_srfra_scientific_freeze_and_config.py,test_svaf_visual_and_vacl_audit.py}`, `docs/evaluation/geometry/runs/unified-construction-presentation-final-ss2-qualification/` |

## SS2 Educational Construction Quality & Continual Learning Qualification (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Phân rã khởi tạo khối tuần tự theo `chart_metric` (chóp, tứ diện, lăng trụ, hộp, lập phương, nón, trụ, cầu), khôi phục mặt phẳng nguồn `(Q)`/`(P)`, tổng hợp mô tả bước `OBSERVATION` sát hình học & chuyển progressive thiết diện đa diện + `learner_display_names` không lộ ID máy | `backend/app/simulation/construction/educational_presentation.py`, `backend/app/simulation/construction/graph.py`, `backend/app/simulation/construction/presentation_adapter.py` |
| Cứng hóa RBAC `AUTHORIZED_TRAINING_ROLES = {"teacher", "admin"}` (`STUDENT_TRAINING_ALLOWED = False`, `TrustedActorContext` ký HMAC, khóa mọi bước khởi tạo/quan sát Step Editor, phòng thủ sâu `Curator` & `PreferenceBridge`), tách chữ ký theo mục tiêu (`goal_aware_state_signature`) & khôi phục cân bằng replay `Rel98` (`preserve_rel98_replay_balance=True`) | `backend/app/simulation/construction/vacl/{schema.py,edit_bridge.py,curator.py,preference_bridge.py,trainer.py,orchestrator.py}` |
| Bộ kiểm thử hồi quy chất lượng dựng hình & RBAC/VACL, đồng bộ `test_vacl_closed_loop_implementation.py` & `test_session2_quality_closure.py`, báo cáo Chromium 27 ca / 242 ảnh / 6 bảng so sánh và hiệu chỉnh VACL 8 cấu hình | `backend/tests/geometry/{test_ecq_educational_construction_and_vacl.py,test_vacl_closed_loop_implementation.py,test_session2_quality_closure.py}`, `docs/evaluation/geometry/runs/educational-construction-quality-continual-learning-qualification/` |

## SS2 Verified Autonomous Continual Learning Core (2026-12-06)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Gói lõi VACL cô lập (`AXO_VACL_MODE="off"` mặc định): schema & ký HMAC (`schema.py`), cầu nối sửa bước B7b tự kiểm chứng (`edit_bridge.py`), cầu nối cặp ưu tiên `98D` `construction-policy-features/5` (`preference_bridge.py`), SQLite curator chống trùng/xung đột/PII/holdout (`curator.py`), trainer continual tương thích `Rel98` (`trainer.py`), registry cô lập + ghim phiên + cache identity + `9` trigger rollback (`registry.py`), cổng đánh giá champion–challenger (`evaluator.py`), scheduler/worker bền phục hồi crash (`orchestrator.py`) | `backend/app/simulation/construction/vacl/{__init__.py,schema.py,edit_bridge.py,preference_bridge.py,curator.py,trainer.py,registry.py,evaluator.py,orchestrator.py}` |
| Vá liên thông SS2 (bảo vệ `step_0`, alias nhãn, tính lại `op.*`/`goal.*`, khử lộ nhãn `S_ax`/`Op`/`csec_1`/`pl_P`, export `build_effective_vacl_cache_identity`) & bộ kiểm thử VACL A–E + tài liệu nghiệm thu `verified-autonomous-continual-learning-implementation` | `backend/app/simulation/construction/graph.py`, `backend/app/simulation/geometry_functions/step_editor.py`, `backend/app/simulation/construction/integration.py`, `backend/tests/geometry/test_vacl_closed_loop_implementation.py`, `docs/evaluation/geometry/runs/verified-autonomous-continual-learning-implementation/` |

## Candidate 166 Freeze, Release Security Closure & Cleanup (2026-12-02)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Đóng băng Candidate `166` (`161` files `fa81ee0b…`, `CACHE_VERSION = "166"`, `e47b13a2da5acda4…`) + bảo toàn Candidate `165` (`153` files `584548dc0`, `--verify-historical` PASS) | `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`, `backend/cache_identity.lock.json`, `backend/app/main.py`, `backend/tests/test_cache_candidate_166_invalidation.py`, `docs/evaluation/geometry/runs/candidate-166-freeze-final-release-gate/archive/prior-EVALUATION_CANDIDATE-165.json` |
| Đóng cửa bảo mật **`57/57 APPROVED_BY_USER` (`PUBLICATION_READY = PASS`, `0 PENDING`, `4/4` quét live `--head`/`main..HEAD`/`origin/main..HEAD` = `PASS 0`)**, tách backup `5.705 GiB` + khóa `training/.venv` (`49`) & `needle3-venv` (`19`) | `docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json`, `docs/evaluation/geometry/runs/candidate-166-freeze-final-release-gate/{FINAL_PUBLICATION_SAFETY_REPORT.json,OWNER_RELEASE_DECISION_LEDGER.json,MINIMAL_MODEL_ARCHIVE_MANIFEST.json,MODEL_ARCHIVE_SIZE_BREAKDOWN.json,MODEL_RESTORE_RUNBOOK.md}` |
| Dọn dẹp có kiểm soát Phase E (`8` Docker image pre-C166 + `15` scratch temp), biên bản chuẩn bị chuyển đổi worktree, báo cáo sẵn sàng `main` & bàn giao phát triển dài hạn SS1 (**Model 1 Development & Optimization**, `AxoV9`) / SS2 (**Geometry & Model 2 Development**, `Adaptive V5`, `10` geometry backlog) | `docs/evaluation/geometry/runs/candidate-166-freeze-final-release-gate/{CLEANUP_RECEIPT.json,WORKTREE_TRANSITION_RECEIPT.json,MAIN_INTEGRATION_REPORT.md,DEVELOPMENT_BASELINE_HANDOFF.md,SESSION2_BASELINE_HANDOFF.md,FINAL_MASTER_REPORT.md,OWNER_CHECKPOINT_RESOLUTION.md,run.json}` |

## Candidate 165 Local-Native Finalization & Selective Model 2 V5 Default (2026-12-01)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Thúc đẩy mặc định `Arm_C_Runtime_Adaptive_V5` (`trained_policy`, `axo-construction-policy-v5.json` `bd190eae…`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1` + M0 fallback tức thì), băm `trained_policy_identity` + `search_engine` trong `semantic_environment_fingerprint()`, `CACHE_VERSION = "165"` & `cache_identity.lock.json` (`165:route-d:dyn:1ed4c7570bd4b95c`) | `backend/app/simulation/construction/model2_advisor.py`, `backend/app/simulation/construction/policy.py`, `backend/app/runtime_identity.py`, `backend/app/main.py`, `backend/cache_identity.lock.json`, `backend/tests/test_cache_candidate_165_invalidation.py`, `docs/architecture/MODEL2_ADAPTIVE_POLICY_SPEC.md` |
| Gỡ bỏ hoàn toàn Gemini runtime (`gemini.py` đã xoá, `skill_loader.py` + `api_budget.py` độc lập provider, `LocalImageOcrBoundary` & `LocalOnlyCloudVisionDisabledError` fail-closed cho ảnh không OCR, từ chối `503 INVALID_HYBRID_ROUTE_MODE` mọi mode đám mây) | `backend/app/ai/{skill_loader.py,api_budget.py,function_calling.py,hybrid_offline.py,route_policy.py}`, `backend/app/ingestion/{image_extraction.py,unified_input.py}`, `backend/tests/{test_gemini_runtime_removal.py,geometry/test_local_only_routing.py}` |
| Production Docker (`libgomp1`, không Gemini SDK) + image Model 1 offline (`llama.cpp b12470`) + cấu hình mặc định compose/env & kiểm tra trình duyệt offline `19/19` luồng zero-CDN (`OFFLINE_BROWSER_ACCEPTANCE.json`) | `backend/Dockerfile`, `backend/Dockerfile.model1`, `docker-compose.yml`, `backend/.env.example`, `frontend/index.html`, `frontend/scripts/verify-offline-browser-acceptance.mjs` (`Verify 19-flow offline Playwright E2E, zero external CDN/AI, PDF/DOCX/503 & Model 2 V5 telemetry`) |
| Suite đánh giá / nghiệm thu Phase D–M, tái huấn luyện corrective cô lập, kiểm toán bảo mật xuất bản 39 mục & gói bàn giao Candidate 165 | `backend/scripts/{run_phase_d_model1_ablation.py,evaluate_phase_f_model2_adoption.py,evaluate_phase_g_goal_sensitivity_and_scene3d.py,verified_corrective_lifecycle.py,evaluate_phase_i_runtime_and_concurrency.py,evaluate_phase_k_artifact_readiness.py,generate_phase_l_scientific_traces.py,audit_phase_m_publication_safety.py}`, `docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/` |

## Simulation Sharing, Document Export & Workspace Interaction (2026-12-01)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Mô hình & migration bảng `shared_simulations` (CSPRNG `share_id`, SHA-256 snapshot `simulation-share-snapshot/1`, `access_state` private/public_link/revoked, xóa cascade theo user) | `backend/app/persistence/sharing_models.py`, `backend/alembic/versions/e1b4c9d7a2f8_add_shared_simulations_table.py`, `backend/alembic/env.py`, `backend/app/persistence/db.py` |
| API chia sẻ chỉ xem `/api/shares` (tạo idempotent, kiểm trạng thái không tự mở công khai, thu hồi chỉ chủ sở hữu, chặn giả danh/IDOR/XSS/oversize/rate-limit, `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, nối gỡ khi xóa lịch sử/user) | `backend/app/sharing/__init__.py`, `backend/app/sharing/snapshot.py`, `backend/app/sharing/service.py`, `backend/app/sharing/router.py`, `backend/app/main.py`, `backend/app/accounts/router.py` · kiểm: `backend/tests/test_simulation_sharing.py`, `backend/tests/test_postgres_integration.py` |
| Giao diện chia sẻ (`ShareSimulationDialog`: bài Thư viện công khai trực tiếp, Khách → AuthGate, Chủ sở hữu riêng tư/bật/sao chép + fallback thủ công/thu hồi 2 bước) & trình xem đọc-chỉ `/s/:shareId` (`SharedSimulationView` + `<meta name="robots" content="noindex, nofollow">` + `sharing.ts`, không gọi `/api/analyze`) | `frontend/src/components/ShareSimulationDialog.tsx`, `frontend/src/components/SharedSimulationView.tsx`, `frontend/src/state/sharing.ts`, `frontend/src/components/AxoErrorExperience.tsx`, `frontend/src/state/store.ts`, `frontend/src/App.tsx` · kiểm: `frontend/src/components/__tests__/simulation-sharing.test.tsx` |
| Cụm 3 nút hành động đơn sắc góc trên-phải sân khấu 3D (`More`, `Share`, `Construction Info`), quick-preview chuột desktop có pointer bridge, đóng/mở bảng phải toàn phần, khôi phục điều hướng TabBar `Quay lại`/`Tiến tới` & lưu `sessionStorage` | `frontend/src/components/SimulationWorkspace.tsx`, `frontend/src/components/WorkspaceTabBar.tsx`, `frontend/src/components/icons.tsx`, `frontend/src/state/store.ts`, `frontend/src/styles/global.css` · kiểm: `frontend/src/components/__tests__/simulation-action-controls.test.tsx`, `frontend/src/state/__tests__/workspace-navigation-contract.test.tsx` |
| Chụp ảnh WebGL + nhãn DOM đồng bộ (không giữ `preserveDrawingBuffer`), xuất PNG & xuất tài liệu PDF A4 nhiều trang lazy-load (`pdf-lib`, `@pdf-lib/fontkit`, chuẩn hóa toán Unicode `⊥ ∥ ∠ √ ² ³ °` + font `DejaVuSans` tiếng Việt) | `frontend/src/simulations/domains/geometry/scene3d-view.tsx`, `frontend/src/utils/simulation-export.ts`, `frontend/src/utils/simulation-document-export.ts`, `frontend/public/fonts/DejaVuSans.ttf`, `frontend/public/fonts/DejaVuSans-Bold.ttf`, `frontend/public/fonts/DEJAVU-LICENSE.txt` · kiểm: `frontend/src/utils/__tests__/simulation-export.test.ts` |

## Phase D.2 — Targeted Runtime Optimization & Performance Reliability (2026-11-30)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Bộ gộp thực thi đơn luồng có giới hạn (`SingleFlightGroup`, tối đa 512 khóa theo `(event_loop, cache_key, policy)`, cô lập `deepcopy` từng caller, huỷ/timeout an toàn, chỉ bọc tính toán dùng chung sau cổng auth/quota) chống cache stampede trên `POST /api/analyze` | `backend/app/observability/single_flight.py` · nối vào `backend/app/main.py` · kiểm: `backend/tests/test_d2_single_flight.py` |
| Giảm truy vấn SQL cache-hit (`reserve_analysis_usage` 1 lượt `LEFT OUTER JOIN`, throttle `auth_sessions.last_seen_at` 60 giây giữ thu hồi/tạm khoá tức thì, `bump_metrics` upsert nguyên tử, dời bộ đếm hit sang tác vụ nền telemetry), memoize S04 `typed_fact_next_surface_fingerprint` / `hybrid_offline_policy` | `backend/app/accounts/router.py`, `backend/app/accounts/service.py`, `backend/app/persistence/db.py`, `backend/app/ai/typed_fact_next_extraction.py`, `backend/app/ai/hybrid_offline.py` · kiểm: `backend/tests/test_d2_db_session_and_cache_opt.py` |
| Biên dịch sẵn 191 mẫu regex tĩnh tại module load trong `local_geometry_parser.py` (gỡ compile động theo tên khối, thêm trig guard) và gom guard dùng chung + memoize `_bo_cum` an toàn monkeypatch trong Source Gate `registry.py` | `backend/app/ai/local_geometry_parser.py`, `backend/app/simulation/geometry_functions/registry.py` · kiểm: `backend/tests/test_d2_local_parser_perf.py` |
| Prefetch chunk mô phỏng 3D bất đồng bộ, luỹ đẳng, không chặn (`loadSimulationWorkspaceModule`, `loadSimulationControlsModule`, `prefetchSimulationWorkspaceChunks`) chỉ kích hoạt khi người dùng bấm gửi đề hợp lệ, dùng chung promise với `LazySimulationWorkspace` / `LazySimulationControls`, giữ 0 Three.js eager trên Landing/Auth/Admin | `frontend/src/utils/simulation-prefetch.ts` · nối vào `frontend/src/App.tsx`, `frontend/src/components/ProblemInput.tsx` · kiểm: `frontend/src/utils/simulation-prefetch.test.ts` |

## Candidate 164 Coordinated Geometry Integration & Model 2 V5 Pin (2026-12-01)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Phase D đóng soundness mặt cầu ngoại tiếp Gram đẳng hướng (`CurvedSolid._radius_sq_cache`, `require_euclidean` theo `kc.co_truc`, `engine.py` ngoại tiếp + từ chối mặt phẳng trùng `DEV-26`) | `backend/app/simulation/geometry/curved.py`, `backend/app/simulation/semantic_program/geometry_exec.py`, `backend/app/simulation/geometry_functions/engine.py`, `backend/tests/geometry/test_integrated_soundness_closure.py` |
| Artifact Model 2 V5 corrective `86`-dim (`v5_corr1_mlp16_s3`, `bd190eae…`) ghim opt-in + giữ `v3_s1.json` fail-closed + công cụ kiểm kê/backup-restore | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json`, `backend/scripts/manage_model_artifacts.py`, `backend/tests/geometry/test_dynamic_analyze_hook.py`, `backend/tests/geometry/test_model_artifact_management.py` |
| `CACHE_VERSION = "164"` + `cache_identity.lock.json` (`164:route-d:dyn:e1e87a63ca1b`) + Candidate 164 freeze & tài liệu đánh giá tích hợp | `backend/app/main.py`, `backend/cache_identity.lock.json`, `backend/tests/test_cache_candidate_164_invalidation.py`, `docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy/` |

## Candidate 162 Default Cutover, Cache Isolation & Stage 2 Verification (2026-11-30)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Mặc định nguồn dựng hình động `experimental` (Optimized M0, `process` worker, rollback `off`) + `CACHE_VERSION = "162"` & `_effective_route_d_cache_policy()` tách riêng `off`/`experimental`/`trained_policy` + giữ `HYBRID_ROUTE_MODE="live"` & `AXO_MODEL2_ADVISOR_MODE="off"` | `backend/app/simulation/construction/integration.py`, `backend/app/main.py`, `backend/cache_identity.lock.json` |
| Sửa khớp xoá cache `:route-d:dyn:*` trong ops tool | `backend/scripts/cache_clear.py` |
| Targeted Live Manifest/Runner + Linux P4 + Security Re-audit + Browser E2E + Candidate 162 deliverables | `backend/scripts/{build_targeted_live_acceptance_manifest.py,run_targeted_live_product_acceptance.py,audit_publication_security_reaudit.py}`, `backend/tests/{test_cache_candidate_162_invalidation.py,geometry/test_hybrid4_mathematical_reliability.py}`, `docs/evaluation/geometry/runs/production-runtime-default-cutover/` |

## Geometry Capability Expansion & Dynamic Construction Session 2 (2026-11-29)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Toán tử dựng hình động mở rộng (`op.triangle_circumcenter`, `op.triangle_orthocenter`, `op.plane_through_point_parallel_two_lines`, `op.project_line_to_plane`, `op.line_perp_plane_through_point`, `op.circumscribed_sphere_polyhedron`), `SphereWitness` (`sphere3`), mục tiêu `construct_section`/`construct_intersection_line`/`distance_planes`/`circumscribed_sphere_*`, cầu nối `bridge.py` (`point_kind`/`goal_trees`/`projection`), trình lập kế hoạch ngược `planner.py`, kiểm chứng L0–L4 `verifier.py` & biên dịch `Scene3D` `curved_solid` `ball` `presentation_adapter.py` | `backend/app/simulation/construction/{objects.py,operators.py,policy.py,bridge.py,planner.py,verifier.py,presentation_adapter.py,answer_equivalence.py}` |
| Hiểu đề tiếng Việt & Source Gate (`tứ diện vuông`, góc nhị diện `[P, XY, Q]`, trực tiếp `bán kính / diện tích / thể tích mặt cầu ngoại tiếp` không cần `Gọi (S)...`, `_host_cum` `vuông`) | `backend/app/ai/local_geometry_parser.py`, `backend/app/simulation/geometry_functions/registry.py` |
| Bộ kiểm thử hồi quy Slice 1–4, tương thích Model 2 (`v3_s1`), Scene3D động & đo lường nghiệm thu offline | `backend/tests/geometry/{test_slice1_polyhedral_and_triangle_centers.py,test_slice2_section_and_intersection_dynamic.py,test_slice3_projection_parallel_planes_dihedral.py,test_slice4_circumscribed_sphere_dynamic.py,test_session2_model2_compatibility.py}`, `frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx`, `docs/evaluation/geometry/runs/geometry-capability-expansion/` |

## Semantic Grounding, Normalizer `v4` & Local-First Recovery (2026-11-28)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Normalizer `slm-verified-normalizer/4` (`v2`/`v3` giữ nguyên bất biến; `use_v4` opener, particle `nhỉ`/`với`, `VN06_CUBE_EDGE_BEFORE_NAME`, `VN06_UNWRAP_PAREN_BASE`, `VN17` `đường chéo`, post-split bare volume) & mặc định v9-closure ở router/hybrid/SLM (`_NORMALIZER_RECOVERABLE_GATE_CODES`) | `backend/app/ai/slm_verified_normalizer.py`, `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/hybrid_offline.py` |
| Miền hình học (`_NAMED_PYRAMID` nhận định ngữ `chóp tứ giác đều` + `hộp chữ nhật <PTS>.<PTS>`), suy luận đỉnh tứ diện không dấu từ pháp tuyến duy nhất (`_resolve_tetrahedron_apex_from_perpendicular`), ánh xạ mặt đối lăng trụ cho `cent`, `_C_ENTAIL` / `_khoi_keo_theo_entail` & cạnh `regular_polygon` | `backend/app/simulation/semantic_program/domain_profile.py`, `backend/app/ai/local_geometry_parser.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/simulation/geometry_functions/registry.py` |
| Bộ kiểm chứng dương/âm/đột biến/đồng biến grounding & đặc tả kiến trúc | `backend/tests/geometry/test_semantic_grounding_safety.py`, `docs/architecture/SEMANTIC_GROUNDING_SPEC.md`, `backend/scripts/reproduce_local_text_failures.py` |
| Đóng băng tập latency Model 1 (`80` ca `EXPOSED` + `367` ca parser-only) & đo profiling O0–O5 / 3 lần lặp yên tĩnh | `backend/scripts/benchmark_model1_inference_optimization.py` · kết quả: `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/{inputs/model1_latency_exposed_selection.json,results/model1_o0_o5_ablations.json,MODEL1_INFERENCE_OPTIMIZATION.json}` |
| Định tuyến `local-first` thực sự (`LocalFirstHybridRun.run` chạy đầy đủ parser → normalizer v4 → parser → AxoV9 → grounding → Source Gate trước fallback Gemini; 3 lớp `LOCAL_UNAVAILABLE`/`TERMINAL`/`FALLBACK_ELIGIBLE`; cache identity đầy đủ trong `prepare_local_first_hybrid`) | `backend/app/ai/hybrid_offline.py` · kiểm: `backend/tests/geometry/test_local_first_full_chain_routing.py`, `backend/scripts/verify_local_first_routing_acceptance.py` · báo cáo: `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/LOCAL_FIRST_ROUTING_ACCEPTANCE.json` |
| Bộ sinh tập tiền đăng ký `IP-3` (`140+44+4`, audit chống trùng 0%) & bộ chạy/phân tích `Arms A–F` + McNemar/Wilson/attribution + giao thức độc lập | `backend/scripts/build_ip3_corpus.py`, `backend/scripts/run_ip3_evaluation.py`, `backend/scripts/analyze_ip3_results.py` · tài liệu: `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/{SCIENTIFIC_EXPERIMENT_PREREGISTRATION.md,INDEPENDENT_CORPUS_PROTOCOL.md,MODEL1_FAILURE_AND_IMPROVEMENT_REPORT.md,results/ip3_analysis.json}` |

## Tài khoản, xác minh email & khôi phục mật khẩu (2026-11-28)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Token dùng một lần & mã OTP 6 chữ số (SHA-256 cho link token; CSPRNG 6 chữ số + HMAC-SHA256 khóa máy chủ cho OTP `password_reset_otp` / `email_verification_otp`; `password_reset_grant` ngắn hạn; giới hạn 5 lần/mã & 10 lần/cửa sổ 15 phút lưu bền; tiêu thụ nguyên tử bằng `UPDATE`) và trạng thái xác minh email | `backend/app/accounts/tokens.py` · bảng `auth_tokens`, `email_verifications` trong `backend/app/persistence/classroom_models.py` · migration `backend/alembic/versions/b6d2f0a8c4e1_auth_tokens_and_email_verifications.py` |
| Thư giao dịch: Resend REST qua `httpx` (một lần thử, timeout, `Idempotency-Key`), SMTP cũ, `readiness()` không lộ bí mật, giới hạn khối lượng theo người nhận, mẫu HTML/text kèm hộp mã OTP 6 chữ số, móc kênh giả cho kiểm thử | `backend/app/accounts/mailer.py`, `backend/app/accounts/email_templates.py` · kiểm cấu hình/gửi thử: `backend/scripts/email_smoke_test.py` |
| Endpoint: `POST /api/auth/forgot-password` (trung tính, Admin bị loại), `POST /api/auth/verify-recovery-code` (đổi OTP 6 số lấy reset grant ngắn hạn & thu hồi link dự phòng cùng phiên), `POST /api/auth/reset-password`, `POST /api/auth/verify-email` (nhận link `token` hoặc OTP `code`), `POST /api/auth/verify-email/resend`, `POST /api/auth/activate`, thông báo đổi mật khẩu, thu hồi phiên | `backend/app/accounts/router.py` |
| Admin duy nhất: đăng nhập bằng `ADMIN_USERNAME` hoặc email (cùng tài khoản), chẩn đoán CHỈ ĐỌC `--check` (`ADMIN_NOT_CREATED`, `ADMIN_PASSWORD_NOT_SYNCHRONIZED`, `ADMIN_CONFIGURATION_MISMATCH`, `MULTIPLE_ADMINS`, `SCHEMA_MISSING`) | `backend/app/accounts/service.py`, `backend/scripts/manage_admin.py` |
| Giao diện: component nhập mã OTP phân tách 6 ô dùng chung (`VerificationCodeInput`, nạp style `auth-otp.css` qua `load-app-styles.ts` không sửa `global.css`), luồng Quên mật khẩu tối giản không thanh tiến trình (Email → OTP 6 số + gửi lại gọn → Mật khẩu mới → Đăng nhập), Xác minh email OTP/link (`/verify-email`), Kích hoạt tài khoản qua link (`/activate`), gỡ token khỏi URL + `no-referrer` | `frontend/src/components/VerificationCodeInput.tsx`, `frontend/src/styles/auth-otp.css`, `frontend/src/styles/load-app-styles.ts`, `frontend/src/components/AuthPageView.tsx`, `frontend/src/components/AccountSettingsModal.tsx`, `frontend/src/state/auth.ts` |
| Kiểm thử | `backend/tests/test_auth_account_recovery.py`, `backend/tests/test_auth_otp_security.py`, `backend/tests/test_v28_admin_account.py`, `backend/tests/test_postgres_integration.py`, `frontend/src/components/VerificationCodeInput.test.tsx`, `frontend/src/components/auth-account-recovery.test.tsx`, `frontend/src/components/admin-functional-refinement.test.tsx` · cách ly thư trong pytest: fixture `isolate_transactional_email` ở `backend/conftest.py` |

## Coordinated Integration, Shared Contracts P1–P4 & Candidate 159 (2026-11-27)

- **P1 (`runtime_identity` + `hybrid_offline`):** `backend/app/runtime_identity.py` & `backend/app/ai/hybrid_offline.py` (`compute_model1_semantic_fingerprint(force_recompute=True)` & `dynamic_construction_surface` gắn vào khóa cache/môi trường `159`, `5de9df79…`).
- **P2 (Sanitized Wire Diagnostics):** `backend/app/ai/typed_fact_next_extraction.py` (`summarize_wire_payload_shape`, lược đồ `typed-fact-next-wire-diagnostic/1` khi `AXO_CAPTURE_WIRE_DIAGNOSTICS=1`, ẩn bí mật `<REDACTED>`).
- **P3 (Cube-From-Diagonal Kernel/Planner):** `backend/app/simulation/geometry_functions/{planner.py,engine.py}` (`CUBE_SPACE_DIAGONAL_TO_EDGE`, `CUBE_FACE_DIAGONAL_TO_EDGE`), kiểm chứng bởi `backend/tests/geometry/test_cube_from_diagonal.py`.
- **P4 (`/api/analyze` Dynamic Hook & Unit Parity):** `backend/app/ai/adapter4_route.py`, `backend/app/simulation/construction/{bridge.py,integration.py,verifier.py}` (hỗ trợ `TypedFactNextPayloadV2`, đơn vị `'1'` nhất quán, `answers_agree` căn thức), kiểm chứng bởi `backend/tests/geometry/test_coordinated_integration_contracts.py` & hồ sơ tại `docs/evaluation/geometry/runs/axo-coordinated-integration-candidate159/`.

## Dynamic Construction Planner V2, Verified Graph & Model 2 (AXO SESSION 2, 2026-11-22)

- **Gói runtime dựng hình động tự chủ trong sản phẩm (không import `experimental`):** `backend/app/simulation/construction/` (`14` file Python: `objects.py` khoá danh tính hình học chuẩn tắc; `graph.py` schema `verified-construction-graph/1` & `presentation-step-graph/1`; `verifier.py` kiểm định đại số độc lập `L0`–`L4`; `operators.py` `23` toán tử chính xác + `OPERATOR_SPECS` + `verify_operator_contract_compliance()` ánh xạ `/33` & thể tích chóp/lăng trụ; `state.py` trạng thái tìm kiếm + `label_aliases` + Union-Find `_check_explicit_edge_contradictions` + đóng đa mục tiêu; `planner.py` `dynamic-construction-planner/2` xử lý trùng nhãn/tiền điều kiện trước-sau BFS & đa mục tiêu; `bridge.py` bắt buộc đi qua `Source Gate` `registry.kiem_nguon`; `presentation_adapter.py` biên dịch `Scene3D` + kiểm đa phương án; `invariance.py` bất biến `GL(3, Q)`/tịnh tiến/tỉ lệ/đổi tên; `needle3_worker.py` worker stdio JSON-lines tách tiến trình chạy Cactus Needle 3 ngoại tuyến với Telemetry=0, HF offline, schema dict trơ & kiểm tra SHA-256 trọng số; `model2_advisor.py` cổng bảo mật 5 lớp `AXO_MODEL2_ADVISOR_MODE` mặc định `"off"` + baseline M0 + M5 + `Needle3Model2Advisor` (`mode="needle3"`) + local `llama-server.exe`; `integration.py` công tắc `AXO_DYNAMIC_CONSTRUCTION_MODE` mặc định `"off"` + `analyze_text_with_dynamic_construction`; `router.py` `3` endpoint `no-store` `/plan`, `/step/select`, `/analyze-text` gắn tại `backend/app/simulation/step_edit_router.py`) · kiểm: `backend/tests/geometry/test_dynamic_construction_runtime.py`, `backend/tests/geometry/test_construction_registry_and_hn11.py`, `backend/tests/geometry/test_needle3_model2_advisor.py`.
- **Giao diện chọn đa phương án dựng đã kiểm chứng & kiểm tính liên tục Scene3D:** `frontend/src/simulations/domains/geometry/construction-plan-bundle.ts` (lọc và kiểm bất biến đỉnh/khối ban đầu & đáp số khi chuyển phương án), `frontend/src/components/ConstructionPlanSwitcher.tsx` (bộ chuyển phương án gọn kèm điều hướng bàn phím `ArrowLeft`/`ArrowRight`/`Home`/`End` khi có `>= 2` phương án), tích hợp cộng thêm tại `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` và `frontend/src/components/SimulationWorkspace.tsx` (kèm đồng bộ reset bước dựng `pendingPlanStepResetRef` khi đổi phương án) · kiểm: `frontend/src/simulations/domains/geometry/dynamic-construction-scene3d.test.tsx`, `frontend/scripts/verify-session2-dynamic-construction-e2e.mjs` (E2E Chromium Playwright `8` luồng người dùng thật & hồi quy tương tác Scene3D).
- **Script kiểm toán & đo lường độc lập Session 2 (Planner /2 tất định + Kiểm toán `/33` & `HN11` + Benchmark Model 2 công bằng + Nghiệm thu cuối):** `backend/scripts/evaluate_session2_construction.py`, `backend/scripts/audit_session2_planner_and_registry.py`, `backend/scripts/benchmark_model2_advisors.py`, `backend/scripts/benchmark_model2_fair_comparison.py`, `backend/scripts/run_session2_acceptance.py` · báo cáo: `docs/evaluation/geometry/runs/dynamic-construction-planner-model2/`.
- **Model 2 huấn luyện được — chính sách dựng hình trong tìm kiếm (2026-11-26):** `backend/app/simulation/construction/policy.py` sở hữu: đặc trưng bất biến nhãn `construction-policy-features/1` (`candidate_features`, `FEATURE_NAMES`, `operator_contract_hash`), artifact `construction-policy-artifact/1` (`load_policy_artifact` kiểm schema/hợp đồng toán tử/SHA-256/hữu hạn; `ConstructionPolicy.score` suy luận thuần stdlib, trọng số bất biến), `PolicyGuide` (độ lệch ưu tiên `beta·(−log softmax)` cho con trong `planner.py`, lỗi/NaN/timeout ⇒ thứ tự M0), `plan_with_policy_fallback` (cạn ngân sách ⇒ chạy lại M0), `plan_for_advisor_mode` (chế độ `AXO_MODEL2_ADVISOR_MODE="trained_policy"` + `AXO_MODEL2_POLICY_PATH`/`AXO_MODEL2_POLICY_SHA256`, mặc định vẫn `"off"`), `ExperienceLog` (ghi quyết định có giới hạn, chỉ pipeline offline gắn). `planner.py` nhận thêm `policy_guide=`/`experience=` (không đổi gì khi `None`). Pipeline offline `backend/scripts/construction_policy_pipeline.py` (sinh bài theo họ cấu trúc, thu kinh nghiệm, gán nhãn bằng tìm kiếm có kiểm chứng, correction từ lỗi V1, huấn luyện linear/MLP thuần Python, đánh giá có cặp, audit rò rỉ, perf, report) · kiểm: `backend/tests/geometry/test_construction_policy.py` · báo cáo: `docs/evaluation/geometry/runs/trainable-construction-policy/`.
- **Ứng viên engine tìm kiếm + bộ điều khiển Model 2 (2026-11-26, opt-in):** `SearchBudget` trong `backend/app/simulation/construction/planner.py` thêm `resource_guard="structural"` (bộ đếm frontier/đối tượng/bit toạ độ theo từng lần tìm, không trạng thái toàn tiến trình; mặc định vẫn `"tracemalloc"`), `reuse_operator_results` (memo `execute_operator` trong một lần tìm), `skip_duplicate_plan_verification` (không replay lời giải trùng dấu vết, vốn không bao giờ được phục vụ); `plan(deadline=)` đồng hồ cấp request; `_plan_footprint`, `_max_fraction_bits`. `policy.py`: `PolicyGuide.first_plan_only`/`stall_expansions`/`switch_reason` (re-key frontier về M0), `plan_with_policy_fallback(share_deadline=)`, `OPTIMIZED_SEARCH_FLAGS` + env `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized` và `AXO_MODEL2_POLICY_{FIRST_PLAN_ONLY,STALL_EXPANSIONS,RESTART}`. Benchmark offline `backend/scripts/construction_search_benchmark.py` (equivalence, arms, timing, rss, stress, exposed, profile, report) · kiểm: `backend/tests/geometry/test_construction_search_engine.py` · báo cáo: `docs/evaluation/geometry/runs/search-engine-optimization-model2-v3/`.
- **Engine sản phẩm của tuyến dựng hình + móc `/api/analyze` (2026-11-27, quyết định Owner):** `policy.py` sở hữu `SEARCH_ENGINES` / `DEFAULT_SEARCH_ENGINE = "optimized"` (= R1 `resource_guard="structural"` + O2 `reuse_operator_results`; O1 chỉ opt-in qua `optimized-o1` vì không tương đương quỹ đạo; rollback `legacy-r1`, `legacy` = R0 mù khi đồng thời); `_apply_search_engine_env` đặt lại mọi cờ engine trước khi áp. `planner.py`: R1 chặn cả trạng thái ban đầu + metric Gram (đầu vào client) trước toán tử đầu tiên. `integration.py`: `answers_agree` (Hybrid là nguồn đáp số; lệch ⇒ không trộn), `verified_construction_for_served_result` (móc gọi từ `backend/app/ai/adapter4_route.py::run_typed_fact_next_v2_route`; chỉ chạy khi `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`, trên đúng typed facts đã phục vụ, gắn `envelope.alternative_plans` khi mọi plan cùng đáp số), `dynamic_cache_policy_suffix` (hậu tố `main.ROUTE_D_CACHE_POLICY`; `""` khi off). Đo offline `backend/scripts/construction_production_hardening.py` (census O1, ablation, concurrency, memory, deadline, prospective) · kiểm: `test_construction_search_engine.py`, `backend/tests/geometry/test_dynamic_analyze_hook.py`, `backend/tests/geometry/test_construction_import_side_effects.py` · báo cáo: `docs/evaluation/geometry/runs/optimized-engine-production-hardening/`.
- **Cách ly tìm kiếm dựng hình trong worker process (2026-11-27, run `construction-worker-isolation`, quyết định Owner):** `backend/app/simulation/construction/worker_pool.py` sở hữu pool tiến trình spawn bền (`construction-worker-pool/1`): `execution_mode` (`AXO_CONSTRUCTION_EXECUTION` = `process` mặc định | `inline` rollback), `WorkerPool` (cỡ = sức chứa admission, tạo lười, `submit` mang theo biến `AXO_*`/`HYBRID_*` của API cho từng job, thay executor hỏng sau `BrokenProcessPool`, `warm`, `pids`, `shutdown`), `IN_WORKER`, `warm_if_enabled`/`shutdown` (gọi từ `lifespan` của `backend/app/main.py`); initializer xoá secret, theo dõi tiến trình cha (`_exit_with_parent`: API chết ⇒ worker thoát) và nạp trước module job qua `integration.preload_worker_modules` (chỉ `integration.py` được import `app.ai`). `admission.py` thêm `execute`/`execute_async` (một slot, slot trả bởi callback hoàn tất của job), `DeadlineExceeded`, `configured_deadline_s` (`AXO_CONSTRUCTION_DEADLINE_MS`). `integration.py`: `_hook_work` (phần CPU chạy trong worker) + `_work_result_ok` + `_agreement` (comparator vẫn ở API). `router.py`: `_route_work` (impl route chạy trong worker), `_infra_error` (504 `SEARCH_TIMEOUT`, 503 `CONSTRUCTION_WORKER_FAILURE`). Đo: `backend/scripts/construction_worker_benchmark.py` (`load` nhiều arm × N × lặp, bộ nhớ cả cây tiến trình; `ipc` đối chiếu inline/worker; `lifecycle` khởi động ấm, giết worker, tắt êm). Test: `backend/tests/geometry/test_construction_worker_pool.py`.
- **Đóng runtime Session 2 — admission, cổng route, so khớp đáp số chính xác (2026-11-27, quyết định Owner):** `backend/app/simulation/construction/admission.py` là RANH GIỚI admission DUY NHẤT (`construction-admission/1`): `AdmissionController` (semaphore theo TIẾN TRÌNH, không hàng đợi, `try_acquire` không chặn, `Slot.release` idempotent), `run` (trong luồng worker), `run_in_threadpool` (từ chối trong event loop TRƯỚC khi dùng token threadpool; nhả slot khi hàm thật sự kết thúc, kể cả request bị huỷ), `in_admitted_search` (chặn lần tìm lồng/đôi), `controller()` (sức chứa `AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES`, mặc định `DEFAULT_CAPACITY`). `answer_equivalence.py` (`exact-answer-equivalence/1`): `compare_answers` ba trạng thái EQUIVALENT/NOT_EQUIVALENT/UNKNOWN theo ĐỊNH DANH mục tiêu (`ASK_TO_FAMILY`, chân chiếu `orthogonal_projection_line` cho khoảng cách điểm–đường), giá trị chính xác qua `geometry.expression` (không `eval`, không float), góc qua cos² chỉ trên miền [0°,90°] (`ANGLE_0_90_FAMILIES`). `integration.plans_agree_with_authority`, `TRANSIENT_SKIP_CODES`; hook `verified_construction_for_served_result(authority=KetQuaTuyen)` lấy slot, so khớp chính xác, trả `transient`. `router.py`: `AXO_CONSTRUCTION_ROUTES` off(404)/authenticated/open, `MAX_BODY_BYTES`, `MAX_JSON_DEPTH`, `MAX_FACTS`, 503 `CONSTRUCTION_CAPACITY_EXHAUSTED`. `model2_advisor.effective_advisor_mode` (client chỉ hạ, không nâng advisor). `planner.RankedPlan.answers_exact`. `bridge` nhận cả model `TypedFactNextPayloadV2`. `main._dynamic_construction_deferred` (không cache khi bỏ plan vì lý do tạm thời). `presentation_adapter._scene_object_from_construction_obj`: đường/đoạn dẫn xuất có ≥ 2 mặt phẳng trong `depends` chỉ giữ mặt phẳng CHỨA nó (hợp đồng `scene3d-semantic-policy.isIntersectionLineOrSegment`); `SCENE3D_BRIDGE_VERSION = construction-scene3d-bridge/2`; `integration.dynamic_cache_policy_suffix` băm cả Scene3D bridge + lược đồ presentation + bridge đầu vào. Đo: `construction_production_hardening.py` (`admission-bench`, `comparator-acceptance`, `tier-c-corpus`) + chế độ `E2E_TIER_C_CORPUS` của `frontend/scripts/verify-session2-dynamic-construction-e2e.mjs` · kiểm: `backend/tests/geometry/test_construction_admission.py`, `backend/tests/geometry/test_answer_equivalence.py`, `backend/tests/geometry/test_construction_route_security.py`, `test_dynamic_analyze_hook.py` · báo cáo: `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/`.

## Model 1 semantic representation

| Module | Responsibility |
|---|---|
| `backend/app/ai/local_semantic_wire.py` | Opt-in `compact_refs_v1` entity rows, native GBNF and bounded lowering to TypedFactNext /2. Reuses canonical graph/type checks and preserves exact quotes for Source Gate. |
| `backend/tests/geometry/test_local_semantic_wire.py` | Round-trip construction and described-point fixtures, fail-closed wire checks, valid prime notation and dependency bounds. |
| [Phase 9 run](evaluation/geometry/runs/model1-semantic-representation/MODEL1_PHASE9_REPORT.md) | Isolated learned evaluation, P8-S runtime qualification, re-eligibility, SS2 replay and ownership handoff. |

## Model 1 construction semantics

- `backend/app/ai/local_geometry_parser.py` bảo toàn toán hạng điểm mô tả trong mục tiêu diện tích và làm rõ mặt phẳng cắt còn thiếu. `backend/app/ai/local_curved_sphere_lowering.py` hạ khai báo thiết diện qua trục mà không cần mục tiêu đo.
- `backend/tests/geometry/test_construction_oriented_local_understanding.py` bao phủ raw text, đoạn nguồn, mục tiêu chỉ dựng và ca phủ định. `backend/scripts/verify_ss1_ss2_cross_compatibility.py` ghi mã từ chối trực tiếp của hook, GoalSpec, hash đối tượng scene và mã continuity trên snapshot SS2 chỉ đọc. [Báo cáo Phase 6](evaluation/geometry/runs/model1-construction-semantics/MODEL1_PHASE6_REPORT.md)
- `local_geometry_parser.py::parse_described_triangle` và `_bind_triangle_operands` phân giải ba đỉnh có tên hoặc mô tả lồng nhau, hoàn tác cách tách không hợp lệ và giữ ID điểm phụ cùng nguồn. Các quy tắc thiết diện tái dùng tên loại khối trong mục tiêu. [Báo cáo Phase 7](evaluation/geometry/runs/model1-compositional-semantics/MODEL1_PHASE7_REPORT.md)

## Model 1 capability sync (2026-12-04)

- `backend/app/ai/local_curved_sphere_lowering.py` hạ hai phép đo có cùng tham chiếu mặt cầu. `local_geometry_parser.py` kiểm tra chân đường cao nêu bằng giao hai đường chéo đáy của hình chóp tứ giác đều.
- `backend/scripts/evaluate_model1_capability_sync.py` tái dùng các phép đo hồi quy Model 1 và kiểm tra chứng cứ giao tuyến, thiết diện trong Prospective-75.
- `backend/scripts/verify_ss1_ss2_cross_compatibility.py` nhận raw text và replay Typed Facts thực tế qua Git archive của SS2 đã ghim.
- `backend/tests/geometry/test_hosted_sphere_compound_measurements.py` giữ hồi quy cho mặt cầu, định danh và chứng cứ dựng hình. [Báo cáo Phase 5](evaluation/geometry/runs/model1-capability-sync/MODEL1_PHASE5_REPORT.md)

## Model 1 evidence integrity, regression recovery & acceptance readiness (2026-11-27)

- **P0 runtime & harness model identity verification (Session 1 owned):**
  - `backend/app/ai/local_slm_runtime.py` (`LocalSlmRuntime.loaded_model_identity`, `status()["loaded_model_identity"]`, `model_path`/`model_size_bytes`/`server_pid`/`server_log_path` on `LocalSlmInferenceResult`, stat-signature cache on `model1_semantic_fingerprint_components`)
  - `backend/app/ai/local_slm_extractor.py` (propagates `model_path`/`model_size_bytes`/`server_pid`/`server_log_path` in per-clause aggregation)
  - `backend/scripts/run_model1_independent_acceptance.py` (`verify_runtime_model_identity` failing closed with `MODEL_IDENTITY_MISMATCH`)
  - `backend/tests/geometry/test_model1_acceptance_readiness.py` (`test_p0_runtime_loaded_model_identity_and_mismatch_fail_closed`)
- **P1 targeted Frontend Vitest timeout fixes (zero Session 2 / production UI changes):**
  - `frontend/src/components/axo-runtime-recovery.test.tsx`, `frontend/src/simulations/domains/geometry/axo-continuous-construction-invariants.test.tsx`, `frontend/src/simulations/domains/geometry/axo-cross-family-scene3d-acceptance.test.tsx`, `frontend/src/simulations/domains/geometry/step-continuity-and-scene-invariants.test.tsx`
- **Campaign deliverables (`10` files):** `docs/evaluation/geometry/runs/model1-evidence-integrity-regression-recovery/` (`FINAL_TECHNICAL_REPORT.md`, `MODEL_IDENTITY_FORENSIC_AUDIT.json`, `BENCHMARK_REVALIDATION.json`, `FULL_T3_ROOT_CAUSE_REPORT.md`, `FULL_REGRESSION_RECEIPTS.json`, `LOW_END_RUNTIME_VALIDATION.json`, `INDEPENDENT_ACCEPTANCE_READINESS.json`, `SHARED_CONTRACT_COORDINATION.md`, `CANDIDATE_FINAL_READINESS.json`, `run.json`)

## Model 1 independent acceptance & integration readiness (2026-11-22)

- **BUG-A1 & BUG-A2 grounding fixes (Session 1 owned):**
  - `backend/app/ai/slm_verified_normalizer.py` (`_build_norm0_to_raw_map` NFC-cluster + `difflib.SequenceMatcher` mapping, sub-slice `_update_pos_map` exact span composition for `char_orig_map`)
  - `backend/app/ai/local_slm_extractor.py` (`_NON_EDGE_SOLID_METRIC_RE`, unedged regular tetrahedron & cube non-edge metric guard preventing `side` fabrication)
- **Independent acceptance harness, readiness tests & deliverables:**
  - `backend/scripts/run_model1_independent_acceptance.py` (`validate-intake`, `audit-independence`, `freeze-benchmark`, `evaluate-four-arms`, `self-check`)
  - `backend/tests/geometry/test_model1_acceptance_readiness.py` (`BUG-A1`, `BUG-A2`, 10-dim counterfactuals, P0 intake/clone/freeze, P2 reliability, P3 shared-contract readiness)
  - `docs/evaluation/geometry/runs/model1-independent-acceptance/` (`INDEPENDENT_BENCHMARK_MANIFEST.json`, `FOUR_ARM_ACCEPTANCE_RESULTS.json`, `GROUNDING_SAFETY_AUDIT.json`, `PERFORMANCE_AND_LOW_END_REPORT.json`, `SHARED_CONTRACT_INTEGRATION_PLAN.md`, `FULL_REGRESSION_RECEIPTS.json`, `CANDIDATE_READINESS.json`, `FINAL_ACCEPTANCE_REPORT.md`, `run.json`)

## Model 1 text capability, semantic grounding & performance engineering (AXO SESSION 1, 2026-11-22)

- **Vietnamese NLU recovery, composable span alignment & lowering soundness (Session 1 owned):**
  - `backend/app/ai/compositional_clause_analysis.py` (extended unambiguous ASCII geometry phrases, guarded `"xác định và tính góc"` non-splitting)
  - `backend/app/ai/slm_verified_normalizer.py` (`VN09` capitalized split-goal fix, `char_orig_map` + `original_span_for_canonical`, `VN00_DIACRITIC_FREE_PROJECTION`, ASCII `_declared_solids`, colloquial openers/tails, unique-solid anaphora, `"đáy chữ nhật"`, 3-vertex `"đáy ABC vuông tại B"`, `"đáy (ABC)"`, `"vuông góc đôi một"`, `"Cho biết SEG ="`, non-conditional `"thì ... bằng bao nhiêu?"`, modal question-first, embedded simulation `VN16`)
  - `backend/app/ai/local_geometry_parser.py` (`split_into_Sentences` orphan-`"Tính"` fix, rule 3a `"vuông góc đôi một"`)
  - `backend/app/ai/local_slm_extractor.py` (`extended_split=True` dense comma predicate split, `v9` math-goal GBNF `root_unres` empty-fact separation, cube-diagonal soundness guard, regular pyramid `đường cao`->`height`, right-prism `cạnh bên` anchor `AA'`, 2-point distance `seg PQ`, cache-before-parse short-circuit, composable span alignment & `norm_text == canonical_payload["problem_text"]`, deadline propagation)
- **Linux runtime pin, checksum backup provisioning, deadlines & semantic cache fingerprint:**
  - `backend/app/ai/local_slm_runtime.py` (`LLAMA_CPP_LINUX_X64_RUNTIME_SPEC` `b12470` `ubuntu-x64` SHA-256 `84a3de67…`, `_safe_extract_tar_gz`, `_parse_proc_status_memory`, `LOCAL_SLM_SERVER_BIN`/`LOCAL_SLM_MODEL_PATH`/`LOCAL_SLM_MODEL_BACKUP_DIR`/`LOCAL_SLM_MODEL_MIRROR_URLS`, PID+TID atomic temp files & logs, `log_path` bugfix, `health_check()`, deadline-aware semaphore `504 LOCAL_SLM_TIMEOUT`, `compute_model1_semantic_fingerprint()`)
  - `backend/app/ai/adaptive_input_router.py` & `backend/app/ai/hybrid_offline.py` (`LOCAL_ROUTE_DEADLINE_S` end-to-end deadline, `model1_semantic_fingerprint` in all local cache identities & readiness diagnostics)
- **Session 1 test suite & run deliverables:** `backend/tests/geometry/test_model1_session1_recovery.py`, `docs/evaluation/geometry/runs/model1-text-capability-performance/` (`FINAL_MASTER_REPORT.md`, `MODEL1_FAILURE_ROOT_CAUSE_REPORT.md`, `VIETNAMESE_NLU_RECOVERY_REPORT.json`, `GROUNDING_AND_SOURCE_ALIGNMENT_AUDIT.json`, `PARSER_SLM_ROUTING_ABLATION.json`, `MODEL1_PERFORMANCE_PROFILE.json`, `RUNTIME_RELIABILITY_REPORT.md`, `NEW_CANDIDATE_IDENTITY.json`, `REGRESSION_AND_ACCEPTANCE_REPORT.json`, `SHARED_CONTRACT_CHANGE_PROPOSAL.md`, `inputs/generalization_internal_manifest.json`, `run.json`).

## Frontend Performance Optimization, Route Lazy Loading & Bundle Isolation (2026-11-27)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Tách siêu dữ liệu thuần (hằng/toán tử Q³, ngữ cảnh bài toán, chuẩn hóa tiêu đề, đồng bộ `scene3d-semantic-policy.ts`) khỏi `three` để shell & catalog không kéo WebGL vào bundle khởi đầu | `frontend/src/simulations/domains/geometry/scene3d-metadata.ts` |
| Siêu dữ liệu nhẹ cho 22 bài mẫu (slug, phân loại, đề bài, step count, cache runtime, khôi phục cache) & nạp bất đồng bộ theo nhu cầu từng nhóm JSON (`advanced-geometry-samples.json` / `geometry-samples.json`) kèm prefetch có điều kiện (`saveData`/`2g`) | `frontend/src/data/sample-catalog-meta.ts`, `frontend/src/data/sample-loader.ts` |
| Dựng thumbnail SVG 2D tĩnh cho card Thư viện từ cache không kéo `THREE` hay payload đầy đủ | `frontend/src/components/geometry2d/catalog-preview.ts`, `frontend/src/components/CatalogSamplePreview.tsx` |
| Tách các thành phần xác thực, tài khoản và trang quản trị nặng khỏi shell để nạp lazy theo route | `frontend/src/components/auth-shared.tsx`, `frontend/src/components/AuthGateModal.tsx`, `frontend/src/components/AuthPageView.tsx`, `frontend/src/components/AccountSettingsModal.tsx`, `frontend/src/components/AdminWorkspaceView.tsx` |
| Tiện ích `lazyWithRetry` (thử lại 1 lần + `.preload()` + `shouldPrefetchOnIntent`), CSS tối thiểu shell/Landing (`shell-base.css`) và loader CSS ứng dụng lazy (`load-app-styles.ts`) cho route-level splitting trong `App.tsx` | `frontend/src/utils/lazy-with-retry.ts`, `frontend/src/styles/shell-base.css`, `frontend/src/styles/load-app-styles.ts` · kiểm: `frontend/src/components/__tests__/route-lazy-loading.test.tsx`, `frontend/src/components/__tests__/bundle-isolation.test.ts` |

## Vercel Deployment Hardening & Hero/Footer Redesign (2026-11-27)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Cấu hình Vercel SPA rewrite, cache (`must-revalidate` HTML, `immutable` riêng hashed 8 ký tự `/assets/*-[A-Za-z0-9_-]{8}.{js,mjs,css}`) & security headers (`camera=(self)`) | `frontend/vercel.json` · kiểm: `frontend/src/vercel-config.test.ts` |
| Bổ sung alias `/forgot-password` giữ nguyên `/forgot` làm canonical route và đồng bộ `canonicalizeLandingLocation` khi hydrate URL alias/preview | `frontend/src/components/AxoErrorExperience.tsx`, `frontend/src/App.tsx` · kiểm: `frontend/src/vercel-config.test.ts` |
| Thiết kế lại Hero không khung với trình diễn hình học tự động 3 scene SVG trực giao chính xác (thập nhị diện đều, thiết diện elip trên khối trụ, hai mặt phẳng giao tuyến Δ & góc nhị diện), bỏ supporting facts & tab/PNG cũ + Closing CTA mở trực giao + 3-zone Footer bar + bỏ `loading="lazy"` ở bước dựng `Cách hoạt động`, xoá asset cũ | `frontend/src/components/landing/LandingHeroV14.tsx`, `frontend/src/components/landing/LandingHowItWorks.tsx`, `frontend/src/components/landing/LandingFooter.tsx`, `frontend/src/components/landing/landing.css` · kiểm: `frontend/src/components/__tests__/landing-*.test.tsx` |
| Minh hoạ hình học 3D trực giao SVG tĩnh dùng chung cho Landing Footer flanks và nền nhận diện nhóm trang Authentication (không phụ thuộc WebGL/Three.js, ẩn có điều kiện theo responsive) | `frontend/src/components/GeometricIllustrations.tsx` · kiểm: `frontend/src/components/__tests__/landing-footer-layout.test.tsx`, `frontend/src/components/auth-account-recovery.test.tsx` |
| Tài liệu vận hành triển khai Vercel | `docs/architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md` |

## Authoritative measurement, Holdout-7 prospective acceptance & pre-merge closure (AXO HYBRID /19, 2026-11-21)

- **Windows clean-checkout LF pin (no product or frozen-harness modification):** `.gitattributes` (pins `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/V12_ACCEPTANCE_MANIFEST.json` `text eol=lf` so detached checkouts preserve the byte-locked `/12` manifest while keeping CRLF fixtures intact; checked by `backend/tests/geometry/test_shared_live_harness.py`).
- **Prospective Holdout-7 suite (`58+22`, frozen Candidate 158 binding & Class-B checks):** `docs/evaluation/geometry/runs/model1-final-text-acceptance/holdout-7/` (`build_holdout.py`, `check_relations.py`, `check_exposure.py`, `ACCEPTANCE_CRITERIA.json`, `ACCEPTANCE_MANIFEST.json`, `ACCEPTANCE_FREEZE.json`, `CANDIDATE_FREEZE.json`, `PROVENANCE.json`, `EXPOSURE_CHECK.json`).
- **Campaign /19 authoritative receipts, prospective acceptance & closure artifacts:** `docs/evaluation/geometry/runs/model1-final-text-acceptance/` (`FINAL_MASTER_REPORT.md`, `run.json`, `AUTHORITATIVE_FULL_T3_RECEIPT.json`, `PROSPECTIVE_TEXT_ACCEPTANCE.json`, `SLM_CAPABILITY_AUDIT.json`, `GEMINI_LIVE_COMPATIBILITY_AUDIT.json`, `PUBLICATION_SAFETY_STATUS.json`, `MERGE_READINESS_AND_ROLLBACK_AUDIT.md`, `INDEPENDENT_EVIDENCE_STATUS.md`, `HANDOFF_STATE.md`).

## Semantic grounding integrity & SLM recovery (AXO HYBRID /16, 2026-11-21)

- **Layer 2 Source Gate & rewrite safety hardening:** `backend/app/simulation/geometry_functions/registry.py` (`_KHONG_KHANG_DINH` removes `|đừng|chớ`, `_HOI_QUAN_HE` `?`-scopes `liệu`, `_kiem_mat_chung` emits `AMBIGUOUS_REFERENCE` for `ambiguous_base` before `SOURCE_OBJECT_MISMATCH`, `_kiem_vung_tien_de` owns `"trong không gian,"` lead strip) — audited in `docs/evaluation/geometry/runs/semantic-grounding-slm-recovery/SEMANTIC_REWRITE_SAFETY_AUDIT.json` (`94` rules: `5 SAFE_EQUIVALENT`, `89 GUARDED_EQUIVALENT`; `0` `app.ai` imports in `engine.py`/`registry.py`).
- **Candidate 157 cache isolation & identity lock:** `backend/app/main.py` (`CACHE_VERSION = "157"`), `backend/cache_identity.lock.json`, `backend/tests/geometry/test_model1_residual_phrasings.py` (`test_cache_157_policy_isolates_cache_156_rows`), `docs/evaluation/geometry/runs/semantic-grounding-slm-recovery/refreeze-157/pending_template_refresh.json`.
- **Text acceptance & independent SLM evaluation harnesses:** `backend/scripts/evaluate_live_text_acceptance.py` (separates `END_TO_END_SYSTEM_SCORE`, `CANDIDATE_FALLBACK_SCORE`, `INDEPENDENT_SLM_SCORE`, `LEGACY_BASELINE_STRATUM_SCORE`), `backend/scripts/evaluate_slm_independent_capability.py` (isolated AxoV9 audit with `allow_parser_reconcile=false`), and `docs/evaluation/geometry/runs/semantic-grounding-slm-recovery/holdout-6/build_holdout.py` (`_cross_check_prose()` generator witness checks + zero-overlap dedup vs `29,423` prior strings).
- **Campaign /16 deliverables & disclosed receipts:** `docs/evaluation/geometry/runs/semantic-grounding-slm-recovery/` (`FINAL_MASTER_REPORT.md`, `run.json`, `VERDICT_RECONCILIATION_V15.json`, `SLM_ROOT_CAUSE_ABLATION.json`, `LANGUAGE_GAP_RECOVERY.json`, `FULL_T3_RECEIPT.json`, `LIVE_TEXT_ACCEPTANCE_RESULTS.json`, `SLM_CAPABILITY_AUDIT.json`, `ACCEPTANCE_FREEZE.json`, `holdout-4/`, `holdout-5/`, `holdout-6/`).

## Grounded geometry language recovery (AXO HYBRID /15, 2026-11-21)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Luật thành phần `VN12`–`VN17` (`_apply_v15_composition`, gọi đầu `_apply_v3_pre_closure`): viết lại span-audited về dạng parser + Source Gate đã kiểm chứng — `VN12` vuông góc từng đôi từ một đỉnh / ba góc vuông tại một đỉnh, `VN13` một đoạn hai vị ngữ & đường cao có tên & chân đường cao, `VN14` giá trị lần lượt (lệch số lượng ⇒ giữ nguyên), `VN15` chiều cao lăng trụ, `VN16` yêu cầu vẽ trần khi chỉ một khối, `VN17` câu hỏi đứng trước dữ kiện; guard điều kiện / phủ định / câu có-không | `backend/app/ai/slm_verified_normalizer.py` · kiểm: `backend/tests/geometry/test_slm_v9_language_closure_and_security.py`, `backend/tests/geometry/test_model1_residual_phrasings.py` |
| Source Gate `_KHONG_KHANG_DINH` đọc `không (đôi một / từng đôi / cùng / hoàn toàn / hẳn) <quan hệ>` là phủ định (CACHE 154 từng phục vụ "không đôi một vuông góc" thành ba góc vuông qua bản hạ AxoV9) — `CACHE_VERSION` 154 → 155 | `backend/app/simulation/geometry_functions/registry.py`, `backend/app/main.py` · kiểm: `backend/tests/geometry/test_model1_residual_phrasings.py` |

## Local Model 1 recovery takeover (AXO HYBRID /14, 2026-11-21)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Tính toàn vẹn phân tuyến parser → SLM (`/17`, `CACHE_VERSION` 157 → 158): luật mục tiêu độ dài không bắt phép gán `Độ dài XY = v` (là tiền đề), luật 3a đọc `… vuông góc (với nhau) từng đôi (một)` như `đôi một vuông góc`; không giữ luật tất định ngoài parser để bảo toàn một tầng đo SLM | `backend/app/ai/local_geometry_parser.py` · kiểm: `backend/tests/geometry/test_parser_routing_integrity.py` |
| `⟂` (U+27C2) → `⊥` một-đổi-một trong thẩm quyền chuẩn hoá duy nhất `normalize_problem_text` (cấp cho parser, SLM và `payload.problem_text` mà Source Gate đọc) | `backend/app/ai/local_geometry_parser.py` · kiểm: `backend/tests/geometry/test_model1_residual_phrasings.py` |
| Văn phạm câu đóng của Source Gate: `_C_DAU` nhận `trong đó`; `_C_KHOI_HOI` (câu mở bằng yêu cầu thể tích / diện tích toàn phần / xung quanh của chính khối, chỉ ở đầu câu, `_phan_tich_cau`); `_SAU_HOP_LE` nhận cụm định vị khối (`trong`/`của` [`hình`/`khối`] khối [nhãn]); `_SAU_SAU_NHAN` + `_NHAN_CUOI` (`có` mở dữ kiện ngay sau nhãn, trừ so sánh/giá trị và câu có/không) — `CACHE_VERSION` 153 → 154 | `backend/app/simulation/geometry_functions/registry.py`, `backend/app/main.py` · kiểm: `backend/tests/geometry/test_model1_residual_phrasings.py`, `backend/tests/geometry/test_source_gate_clause_role.py` |

## Local Model 1 finalization & test consolidation (AXO HYBRID /13, 2026-11-21)

| Hạng mục / Vai trò | Đường dẫn |
|---|---|
| Đóng phần dư Model 1 `/12` (`§6.D`: tứ diện ba vuông đôi một, chân đường cao cạnh xiên, `"nối đỉnh với tâm đáy"`, hình thoi cạnh + đường chéo, tốt nghiệp kiểm định `a4` `area_polygon`) & siết T3 `_VAT_MO_PHONG` / luật GBNF `cent` (`CACHE_VERSION` 151 → 152) | `backend/app/ai/local_geometry_parser.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/simulation/geometry_functions/registry.py`, `backend/app/simulation/geometry_functions/engine.py`, `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py`, `backend/app/main.py` · kiểm: `backend/tests/geometry/test_model1_residual_phrasings.py`, `backend/tests/geometry/test_cic_d1_locked_contract.py`, `backend/tests/geometry/test_target_grammar_identity_recovery.py` |
| Chính sách đồng dạng đơn vị (`§17` `UNIT_SIMILARITY_REPRESENTATIVE`), provenance tường minh tâm đáy `O` (`§19`, không `LAYOUT_DERIVED`), làm rõ thiếu dữ kiện (`§6.G` `route-d-clarification/1`) & tập fixture preview `v152` | `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/adapter4_route.py`, `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` · kiểm: `backend/tests/geometry/test_v13_similarity_and_provenance.py`, `frontend/src/components/clarification-refusal.test.ts`, `backend/tests/test_hybrid_preview_fixtures.py` |
| Sửa lỗi `Idempotency-Key` frontend tái sử dụng `reusableFailedId` sau từ chối HTTP `200` (`needs_attention` có `unsupported !== null`) & cách ly venv cho nested worktree trong T3 | `frontend/src/components/ProblemInput.tsx`, `frontend/scripts/full-gate.mjs` · kiểm: `frontend/src/components/attempt-identity.test.tsx`, `frontend/src/simulations/domains/geometry/backend-dynamic-scene3d-contract.test.tsx` |
| Kiểm chứng thay thế Model 1 theo từng phương thức (`§6.H`: text + DOCX + PDF 0 Gemini vs raster 503 offline) & báo cáo `/13` | `backend/tests/test_model1_replacement_audit.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/AXO_HYBRID_V13_FINAL_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/TEST_INFRASTRUCTURE_CONSOLIDATION.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/MODEL1_REPLACEMENT_AUDIT.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/MODEL1_RESIDUAL_FAILURE_AUDIT.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/run.json` |
| Kiểm tiền đề cache chung cho mọi test vô hiệu hoá (`assert_cache_policy_at_least(<bản giới thiệu>)`), thay 27 chỗ ghim giá trị `CACHE_VERSION` hiện hành; khoá thật vẫn là lock | `backend/tests/cache_policy.py` · khoá: `backend/tests/test_cache_identity.py` |
| Gắn lại danh tính runtime cho ba template C21 đang PENDING (không bao giờ ghi phê duyệt; biên nhận ghi vào `--run-dir`), thay 24 bản sao `tools/refresh_pending_templates.py` theo run | `backend/scripts/refresh_pending_templates.py` · kiểm: `backend/tests/geometry/test_s2_student_language_pilot_runner.py` |
| Thiết diện: `ordered_vertex_*` / `polygon` / `vertex_sources` cùng một hoán vị, chu trình đọc theo tên mặt phẳng cắt | `backend/app/simulation/semantic_program/simulation_state.py` · kiểm: `backend/tests/geometry/test_backend_geometry_handoff_resolution.py` |
| Harness nghiệm thu live dùng chung `axo-live-acceptance-harness/1` (trình duyệt, UI scenarios, oracle cảnh độc lập, gộp số, bench, proxy chặn egress, sampler): KHÔNG có đầu ra mặc định, từ chối ghi đè; thay bản sao `tools/` theo run (bản /12 ghi thẳng vào thư mục run đóng băng) | `docs/evaluation/geometry/harness/live-acceptance/` (`docs/evaluation/geometry/harness/live-acceptance/harness_paths.mjs` = hợp đồng đối số) · kiểm tương đương trên bằng chứng /12: `backend/tests/geometry/test_shared_live_harness.py` |
| `zero_measure_audit` sinh từ sự kiện MEASURE giá trị 0 (không còn dán tay) | `backend/scripts/build_advanced_geometry_samples.py` · đọc bởi `frontend/src/simulations/domains/geometry/backend-geometry-contracts.test.ts` |

## Compositional geometry language & grounded live acceptance (AXO HYBRID /12, 2026-11-20)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`4f4162d87` / `f3c185a08bf0f227…`, `124` files, `0` diff `A4` locked files) |
|---|---|
| Bộ phân tích mệnh đề phức hợp (`compositional-clause-analyzer/1`) & offset nguyên văn | `backend/app/ai/compositional_clause_analysis.py` · kiểm: `backend/tests/geometry/test_v12_compositional_clause_analysis.py` |
| Cổng miền hình học không dấu (`domain_profile.py` với word-boundary & decoy veto) | `backend/app/simulation/semantic_program/domain_profile.py` · kiểm: `backend/tests/geometry/test_v12_diacritic_free_domain_gate.py` |
| Source Gate phức hợp (`geometry-functions/33`, `0` import `app.ai`): lọc cụm không cần tính, tách meta cuối đề, cụm không dấu | `backend/app/simulation/geometry_functions/registry.py` · kiểm: `backend/tests/geometry/test_v12_compositional_source_gate.py` |
| Parser mệnh đề lồng (`local-geometry-parser/3`) & SLM grounded extractor (`local-slm-extractor/6`, `slm-grounding-validator/6`) | `backend/app/ai/local_geometry_parser.py`, `backend/app/ai/local_slm_extractor.py` · kiểm: `backend/tests/geometry/test_v12_nested_parser_and_slm.py` |
| Sửa căn khung camera & kẹp nhãn ban đầu Scene3D (`V11-VIS-1`: `tinhVungAnToanKhungNhin`, `tinhViTriNhanDiem`) | `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · kiểm: `frontend/src/simulations/domains/geometry/scene3d-v12-camera-framing.test.ts` |
| Handoff `§17` đồng dạng & `§19` provenance điểm `O` (giữ `0` diff `planner.py`/`engine.py`) | `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/SIMULATION_GOAL_SEMANTICS_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/DERIVED_OBJECT_PROVENANCE_HANDOFF.md`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/handoff/derived_point_o_provenance.patch` · kiểm: `backend/tests/geometry/test_v12_similarity_semantics_handoff.py`, `backend/tests/geometry/test_v12_point_o_provenance_handoff.py` |
| `CACHE_VERSION` 147 (`146:route-d` MISS) & bộ công cụ `/12` (manifest, freeze, oracle `Fraction`/Gram, Playwright acceptance & UI scenarios, perf, aggregation, template refresh) | `backend/tests/geometry/test_cache_v12_compositional_invalidation.py`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/build_v12_manifest.py`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/freeze_v12_acceptance.py`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/scene_oracle.py`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/live_browser_acceptance_v12.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/v12_ui_scenarios.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/v12_perf_bench.py`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/aggregate_v12.py`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/tools/refresh_pending_templates.py` |
| Báo cáo tổng kết, bằng chứng & lộ trình tồn đọng `AXO HYBRID /12` | `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/AXO_HYBRID_V12_FINAL_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/ABLATION_AND_GENERALIZATION_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/RESIDUAL_GAPS_AND_HANDOFF_ROADMAP.md`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/THESIS_EVIDENCE_SUMMARY.md`, `docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/run.json` |

## Local AI replacement, Vietnamese NLU generalization & offline cutover (AXO HYBRID /9, 2026-11-19)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`f285fcec1` / `a7a6bc4157d0…`, `123` files, `0` diff `frontend/`, `registry.py`/`planner.py`/`engine.py`, `construction_planner/`) |
|---|---|
| Ý định chỉ-mô-phỏng của bộ đọc cục bộ (`/11`): văn phạm yêu cầu dùng chung `_SIM_VERB`/`_SIM_SOLID`/`_SIM_FIGURE`/`_SIM_OBJECT` → `_SIM_REQUEST_RE` + `_SUBCLAUSE_SHOW_RE` (luật 7b); `_sim_request_target` chọn khối theo nhãn đúng tập đỉnh / loại khối duy nhất / khối chính, không đoán khi nhập nhằng; kiểm phủ dùng toàn bộ `simulation_goals` | `backend/app/ai/local_geometry_parser.py` · kiểm: `backend/tests/geometry/test_local_parser_simulation_intent.py` |
| Source Gate — yêu cầu mô phỏng (`/11`, owner duyệt hẹp): `_VAT_MO_PHONG` nhận danh từ khối/hình có nhãn, `_MO_YEU_CAU_MO_PHONG` (không/chưa/chỉ cần), `_DUOI_MO_PHONG` (đuôi không nội dung), `_ky_hieu_khoi` + `_loai_cum_dung` buộc danh từ khớp loại và ký hiệu khối đã kiểm | `backend/app/simulation/geometry_functions/registry.py` · kiểm: `backend/tests/geometry/test_source_gate_simulation_request_nouns.py` |
| SLM chỉ-mô-phỏng `local-slm-extractor/5` / `slm-grounding-validator/5`: `is_simulation_only_source`, `simulation_request_span` (trích dẫn `construct_object` = câu yêu cầu), GBNF `g:[]`, `SIM_ONLY_UNRESOLVED_WITHOUT_FACTS` (`u` chỉ khi `r:[]`), cue góc vuông `vuông (tại\|ở) <đỉnh>` | `backend/app/ai/local_slm_extractor.py` · kiểm: `backend/tests/geometry/test_slm_simulation_only_contract.py` |
| UX từ chối có câu hỏi làm rõ (`describeHomeRefusal`: `clarification.question` thắng nhãn danh mục) + không thử lại lỗi runtime cục bộ đã phân loại (`NON_RETRYABLE_REASONS`) | `frontend/src/components/ProblemInput.tsx`, `frontend/src/llm/client.ts` · kiểm: `frontend/src/components/clarification-refusal.test.ts`, `frontend/src/llm/local-runtime-retry.test.ts` |
| Scene3D (`/11`): cú kéo bắt đầu trên lớp phủ/chip ≥ 4 px được chuyển sang canvas (V17); `nhanChuaToiCho` giữ vòng vẽ theo yêu cầu thức tới khi nhãn trượt xong (U08) | `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · kiểm: `frontend/src/simulations/domains/geometry/simulation-visual-consistency-session1.test.tsx` (4d); trình duyệt: `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/v11_ui_scenarios.mjs` |
| `CACHE_VERSION` 146: hàng `145:route-d` của đề chỉ-mô-phỏng phải MISS | `backend/tests/test_cache_simulation_intent_invalidation.py` |
| Công cụ `/11`: dựng/đóng băng holdout mù + tầng SLM_REQUIRED, kiểm toán SLM20 5 nhánh, ablation văn phạm, dò con trỏ V17, kịch bản UI I01–I08, treo llama-server (I06), tổng hợp, hậu kiểm tầng SLM | `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/build_v11_manifest.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/freeze_v11_acceptance.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/slm20_audit.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/slm_grammar_ablation.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/write_slm20_artifacts.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/v17_pointer_probe.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/v11_ui_scenarios.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/suspend_process.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/aggregate_v11.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/write_v11_derived.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/v11_slm_stratum_audit.py` (chép từ /10: `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/live_browser_acceptance.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/scene_oracle.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/aggregate_results.py`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/ui_runtime_scenarios.mjs`) · kiểm: `python docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/tools/scene_oracle.py --selfcheck` |
| Báo cáo tổng kết & quyết định `AXO HYBRID /11` | `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/FINAL_MASTER_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/V11_RELEASE_READINESS_DECISION.md`, `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/OWNER_HANDOFF.md` · kiểm: `docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/run.json` |
| Nghiệm thu live `/10` trên trình duyệt thật: harness Playwright (nhãn DOM, mốc vẽ WebGL đầu tiên, xoay/zoom/bước, 0 lượt phân tích khi tương tác), kịch bản UI U01–U16, oracle hình học độc lập (Fraction + Gram, v2), dựng manifest đóng băng, tổng hợp/phái sinh kết quả | `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/live_browser_acceptance.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/ui_runtime_scenarios.mjs`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/scene_oracle.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/build_acceptance_manifest.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/aggregate_results.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/derive_reports.py` · kiểm: `python docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/scene_oracle.py --selfcheck` |
| Bằng chứng mạng và runtime `/10`: proxy egress ghi-và-chặn, lấy mẫu bảng TCP tiến trình (`netstat`), lấy mẫu bộ nhớ toàn stack, kịch bản lỗi runtime (giết llama-server, bão hoà hàng đợi, probe thiếu/hỏng model, rollback), thăm dò `/api/analyze`, làm mới template chờ owner | `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/egress_blackhole_proxy.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/tcp_egress_sampler.ps1`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/stack_memory_sampler.ps1`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/runtime_fault_scenarios.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/probe_analyze.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/refresh_pending_templates.py` · kiểm: cửa sổ chứng: `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/evidence/egress_proxy_selfcheck.jsonl`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/evidence/tcp_sampler_v2_witness.jsonl` |
| `backend/app/ai/local_slm_runtime.py` (`LocalSlmRuntime._post_completion_keepalive`) | lỗi trên socket keep-alive **được dùng lại** khi llama-server còn sống (10053/10054/broken pipe/remote disconnect) ⇒ kết nối lại một lần, không báo `LOCAL_SLM_PROCESS_CRASHED` và không dừng server · kiểm: `backend/tests/geometry/test_local_slm_keepalive_stale_socket.py` |
| Báo cáo tổng kết & quyết định cutover `AXO HYBRID /10` | `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/FINAL_MASTER_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/PRODUCTION_CUTOVER_DECISION.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/OWNER_HANDOFF.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/LIVE_ACCEPTANCE_GATE_SUMMARY.md` · kiểm: `docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/run.json` |
| Chuẩn hóa `slm-verified-normalizer/3` (`VN06`–`VN11`), trích xuất & GBNF `local-slm-extractor/4` (`v9`, 4 goals, `cent`, `REQUEST_NOT_ANSWERED`), runtime CPU `local-slm-runtime/4` (`HYBRID_V9_LOCAL_SLM`, `-b 512 -ub 512`, `AxoV9-Q4_K_M`, `active_model.json`) | `backend/app/ai/slm_verified_normalizer.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/ai/local_slm_runtime.py` |
| Định tuyến fast-path `v3`/`v9` + single-flight coalescing (`_V9_INFLIGHT_EVENTS`) + sửa explicit-runtime cache, local-only product routes (`offline-lab`, `local-only-scoped`, gated `local-only-general`, `local-shadow`), keyless `/api/health`, `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`, 10 UX states | `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/hybrid_offline.py`, `backend/app/ingestion/unified_input.py`, `backend/app/main.py` |
| Kiểm toán Gemini 9 bề mặt, phân lập `C60` 4 nhánh Gold, đo Post-P2/P3, sinh tập train/val tách rời (`474`/`126`), chấm & huấn luyện LoRA + xuất `Q4_K_M`, CLI provisioning `--activate v9`/`--rollback v7` | `backend/scripts/audit_gemini_dependencies_v9.py`, `backend/scripts/audit_c60_root_cause_and_gold_intervention_v9.py`, `backend/scripts/evaluate_p2_and_p3_residual_v9.py`, `backend/scripts/build_slm_v9_training_dataset.py`, `backend/scripts/score_slm_v9_predictions.py`, `backend/scripts/train_and_export_slm_v9.py`, `backend/scripts/provision_local_slm.py` |
| Benchmark runtime/ablation P4, xác minh cô lập mạng P8, đánh giá single-shot `SLM_V9_UNSEEN_150` (`0` overlap qua `1,165` ca), chạy hồi quy `/9` + `16/16` security + `14` pytests, tool finalize manifest & C21 refresh | `backend/scripts/benchmark_slm_v9_runtime_and_ablation.py`, `backend/scripts/verify_offline_network_isolation_v9.py`, `backend/scripts/build_and_evaluate_slm_v9_unseen.py`, `backend/scripts/run_slm_v9_regressions.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/tools/finalize_v9_run_manifest.py`, `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/tools/refresh_pending_templates.py` |
| Bộ test đóng ngôn ngữ & bảo mật `v3`/`v9` và kiểm thử route local-only + cô lập mạng + 10 trạng thái UX | `backend/tests/geometry/test_slm_v9_language_closure_and_security.py`, `backend/tests/geometry/test_local_only_product_and_network_isolation.py` |
| 3 bản vá bàn giao sở hữu (`git apply --check` PASS) | `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/handoff/default_cutover_local_only_scoped.patch`, `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/handoff/frontend_local_ai_status_and_keyless_ux.patch`, `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/handoff/source_gate_optional_grammar.patch` |
| Báo cáo tổng kết & quyết định cutover chiến dịch `AXO HYBRID /9` | `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/FINAL_MASTER_REPORT.md`, `docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/LOCAL_ONLY_CUTOVER_DECISION.md` |

## Proof integrity, independent evaluation & controlled integration (AXO CONSTRUCTION /2, 2026-11-19)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`03200886a` trên nền product đóng băng `6310113f2` / `113a6a7cf6bb…`, `123` files, freeze `/2`: `26c9b505…`) |
|---|---|
| Bộ kiểm chứng chính xác L0–L4 chặt chẽ (`construction-exact-verifier/2`), giữ witness `A07`, tách `point_distance`/`segment_length` (`D02`), bảo toàn khối `Scene3D`, và lời văn thân thiện (`_friendly_learner_text`) | `backend/experimental/construction_planner/__init__.py`, `backend/experimental/construction_planner/construction_graph.py`, `backend/experimental/construction_planner/construction_operators.py`, `backend/experimental/construction_planner/construction_state.py`, `backend/experimental/construction_planner/construction_verifier.py`, `backend/experimental/construction_planner/construction_search.py`, `backend/experimental/construction_planner/scene3d_bridge.py` |
| 9 bất biến hình học (`SO(3,Q)`, `GL(3,Q)` hiệp biến $G' = A^{-T} G A^{-1}$), kiểm định 6 bất biến trình bày & chuyển đa phương án, cầu nối Source-Gate (`verified-input-bridge/1`), adapter feature-flag `AXO_DYNAMIC_CONSTRUCTION_MODE` & bộ chọn tất định Model 2 | `backend/experimental/construction_planner/geometry_invariance.py`, `backend/experimental/construction_planner/presentation_validator.py`, `backend/experimental/construction_planner/verified_input_bridge.py`, `backend/experimental/construction_planner/integration_adapter.py`, `backend/experimental/construction_planner/model2_interface.py` |
| Script đối soát 40 ca / 4 nhánh công bằng / tái phân loại `N0`–`N5`, kiểm toán 12 đột biến + Oracle Isolation + 9 bất biến, và single-shot Holdout `N=60` + Stress Benchmark | `backend/scripts/reconcile_and_compare_construction_v2.py`, `backend/scripts/audit_proof_integrity_and_invariance_v2.py`, `backend/scripts/evaluate_independent_construction_v2.py` |
| Bộ kiểm thử 18 hạng mục `/2` (`34` passed gộp `/1`, `0` failed; `15,070` full backend) | `backend/tests/geometry/test_axo_construction_v2_integrity_and_integration.py` |
| 2 bản vá bàn giao sở hữu (`git apply --check` PASS, `0` edit `backend/app/**` & `frontend/`) | `docs/evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/handoff/backend_adapter4_dynamic_construction_flag.patch`, `docs/evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/handoff/frontend_scene3d_multiplan_switcher.patch` |
| Báo cáo tổng kết chiến dịch `AXO CONSTRUCTION /2` (`Level 2 — BACKEND_INTEGRATION_READY`) | `docs/evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/FINAL_MASTER_REPORT.md` |

## Verified construction graph & dynamic planner feasibility (AXO CONSTRUCTION /1, 2026-11-19)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`418dd89f8` trên nền product đóng băng `6310113f2` / `113a6a7cf6bb…`, `123` files) |
|---|---|
| Nguyên mẫu gói dựng hình động cô lập (`RESEARCH_PROTOTYPE_NON_PRODUCTION`, `verified-construction-graph/1` + `presentation-step-graph/1`) | `backend/experimental/construction_planner/__init__.py`, `backend/experimental/construction_planner/construction_objects.py`, `backend/experimental/construction_planner/construction_graph.py`, `backend/experimental/construction_planner/construction_serializer.py` |
| Bộ kiểm chứng chính xác độc lập `L0`–`L4` + Gram SPD Sylvester & thư viện `23` toán tử nguyên tử (`construction-operator/1`) | `backend/experimental/construction_planner/construction_verifier.py`, `backend/experimental/construction_planner/construction_operators.py` |
| Trạng thái tiền đề thuần túy (`build_initial_frame`), tìm kiếm Best-First giới hạn ngân sách (`dynamic-construction-planner/1`), cầu nối `Scene3D` & giao diện chỉ đọc Model 2 | `backend/experimental/construction_planner/construction_state.py`, `backend/experimental/construction_planner/construction_search.py`, `backend/experimental/construction_planner/scene3d_bridge.py`, `backend/experimental/construction_planner/model2_interface.py` |
| Script kiểm toán kiến trúc `Planner /26` / `Registry /33` & bộ đánh giá `40` ca Gold Typed Facts + Novelty Audit + Hiệu năng | `backend/scripts/audit_existing_construction_architecture.py`, `backend/scripts/evaluate_axo_construction_v1.py` |
| Bộ kiểm thử 17 hạng mục §19 (`16 passed in 3.14s`) | `backend/tests/geometry/test_verified_construction_graph_and_planner.py` |
| Báo cáo tổng kết chiến dịch `AXO CONSTRUCTION /1` (`FEASIBLE_IN_ISOLATED_PROTOTYPE_NEEDS_INTEGRATION_WAVE`) | `docs/evaluation/geometry/runs/axo-construction-verified-graph-dynamic-planner-feasibility/FINAL_MASTER_REPORT.md` |

## Independent validation & local AI production readiness (AXO HYBRID /8, 2026-11-19)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`6ca84e536` trên nền product `6310113f2` / `113a6a7cf6bb…`, `123` files) |
|---|---|
| Evaluator toán chính xác `axo-math-evaluator/2` ($\mathbb{Q}(\sqrt{k})\cdot a^{d_a}\cdot \pi^{d_\pi}$, `cos`/`cos²`/`cos(2x)`, `goal_kind`) & tái đối soát `/5–/7` | `backend/scripts/slm_math_evaluator_v2.py`, `backend/scripts/reconcile_slm_v8_historical_evaluations.py` |
| Kiểm toán căn nguyên 13 trường (`v7h_p8_01..05`, `p5_09`, `slm_h23`) & ma trận năng lực `26` hạng mục | `backend/scripts/audit_slm_v8_failures_and_capabilities.py` |
| Đánh giá single-shot trên kho unseen permissible `77` ca (`C60_BLIND_NLU` + `EXTERNAL17`) & chẩn đoán offline `{K-1, R-1, S-2}` | `backend/scripts/evaluate_slm_v8_unseen_corpora.py` |
| Benchmark Win32 hệ thống (`n=100` warm uncached 3-tier, `c=1,2,4,6`, simulated `threads=2`) | `backend/scripts/benchmark_slm_v8_system_resources.py` |
| Bộ mô phỏng định tuyến có phạm vi `scoped-local-routing-sim/1` & bộ hồi quy `/8` + `16/16` security checks | `backend/scripts/simulate_scoped_local_routing.py`, `backend/scripts/run_slm_v8_regressions.py` |
| Bộ test đơn vị `/8` (`56` evaluator v2 + `8` Source Gate boundaries + `4` scoped routing policy = `68` test mới) | `backend/tests/geometry/test_slm_math_evaluator_v2.py`, `backend/tests/geometry/test_source_gate_handoff_boundaries.py`, `backend/tests/geometry/test_scoped_local_routing_policy.py` |
| Bộ tạo manifest LF-SHA256 `axo-evaluation-run/2` & báo cáo toàn chiến dịch `/8` (`EXPERIMENTAL_LOCAL`) | `docs/evaluation/geometry/runs/independent-validation-local-ai-production-readiness/tools/finalize_v8_run_manifest.py`, `docs/evaluation/geometry/runs/independent-validation-local-ai-production-readiness/FINAL_MASTER_REPORT.md` |

## Deterministic geometry language closure & targeted SLM fine-tuning (2026-11-18)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`6310113f2` / `113a6a7cf6bb…`, `123` files) |
|---|---|
| Chuẩn hóa bảo toàn span `slm-verified-normalizer/2` (`VN01`–`VN06` kèm chứng tích 10 trường & bảo vệ điều kiện/phủ định/chính tả) | `backend/app/ai/slm_verified_normalizer.py` |
| Runtime CPU `/3` (`local-slm-runtime/3`, cache `HYBRID_V7_LOCAL_SLM`, pin `qwen3-0.6b-axo-v7-q4_k_m` `36e784d1…` + giữ bản gốc `ac2d9771…`) | `backend/app/ai/local_slm_runtime.py` |
| Trích xuất & hạ tầng GBNF `local-slm-extractor/3` (`slm-grounding-validator/3`, `_cand_has_contiguous`, lọc tiền tố hội thoại phân biệt hoa/thường) | `backend/app/ai/local_slm_extractor.py` |
| Định tuyến thích nghi `/7` (`closure_mode="v7"`, `normalizer_version="v2"`, `RuleRescue`, chọn `FINETUNED_LOCAL_SLM_MODEL_KEY`) | `backend/app/ai/adaptive_input_router.py` |
| Bộ sinh tập huấn luyện / kiểm định tách rời (`train=342`, `val=92`, kiểm chứng Exact Kernel & Decimal-60) | `backend/scripts/build_slm_training_dataset.py` |
| Huấn luyện LoRA FP32 completion-only trên GPU (`GTX 1650`, `score_slm_val_predictions.py`) & xuất GGUF F16/`Q4_K_M` + CLI cài đặt | `backend/scripts/train_local_slm_lora.py`, `backend/scripts/score_slm_val_predictions.py`, `backend/scripts/export_and_verify_slm_gguf.py`, `backend/scripts/evaluate_slm_quantization_val.py`, `backend/scripts/provision_local_slm.py` |
| Sinh tập mù mới `112` ca (`80+/32-`, `0` chồng lặp), đánh giá ablation/blind-holdout/hiệu năng CPU & hồi quy + 14 fault checks | `backend/scripts/build_slm_v7_blind_holdout.py`, `backend/scripts/evaluate_slm_v7_campaign.py`, `backend/scripts/run_slm_v7_regressions.py` |
| Kiểm thử đơn vị đóng ngôn ngữ `/7` & kiểm thử runtime/checksum/smoke cho mô hình fine-tuned (`23/23` SLM tests PASS) | `backend/tests/geometry/test_slm_language_closure.py`, `backend/tests/geometry/test_slm_finetuned_runtime.py` |
| Báo cáo tổng hợp `/7` (`READY_AS_LOCAL_PRIMARY_WITH_CONSTRAINTS`), quyết định thay thế & handoff Source Gate | `docs/evaluation/geometry/runs/deterministic-geometry-language-closure-slm-finetuning/FINAL_MASTER_REPORT.md`, `SLM_REPLACEMENT_DECISION.md`, `SOURCE_GATE_OWNER_HANDOFF.md` |

## Specialized geometry extraction & SLM bottleneck optimization (2026-11-18)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`0acc07ae2` / `32a3014c9917…`, `123` files) |
|---|---|
| Chuẩn hóa bảo toàn span `slm-verified-normalizer/1` (khóa lỗi chính tả `TYPO_REQUIRES_CONFIRMATION`, điều kiện `nếu/khi/giả sử`, phủ định) | `backend/app/ai/slm_verified_normalizer.py` |
| Runtime CPU `/2` (`local-slm-runtime/2`: `cache_prompt` KV prefix, keep-alive IPC + `WinError 10013` retry, 9-field `LocalSlmExtractionCache`, đo micro-stage timing) | `backend/app/ai/local_slm_runtime.py` |
| Trích xuất mệnh đề nén `local-slm-extractor/2` (`slm-compact-clause/1`, chỉ mục `E`/`Q` tất định, GBNF giới hạn theo từng câu, lowering vào `TypedFactNext /2`) | `backend/app/ai/local_slm_extractor.py` |
| Định tuyến thích nghi `/6` (`_should_escalate_to_compact_slm`, chiến lược mặc định `"compact_clause"`, cache cô lập `HYBRID_V6_LOCAL_SLM`) | `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/hybrid_offline.py` |
| Script cô lập nguyên nhân gốc & can thiệp Gold (`Test A/B/C_raw/C_canon`) trên 39 ca | `backend/scripts/diagnose_slm_v5_bottlenecks.py` |
| Bộ benchmark latency (`cold/4T/6T/8T/decomp/cache`), ablation (`§8.E4` slot metrics) & 24 grounding probes | `backend/scripts/benchmark_slm_v6_campaign.py` |
| Bộ sinh kiểm chứng holdout độc lập 48 ca (`32+ / 16-`, 60-digit coord proofs, `0` skeleton overlap) & chấm single-shot | `backend/scripts/build_slm_v6_holdout.py` |
| Bộ hồi quy 11 suite nền + 14 kiểm thử lỗi & adversarial cho `/6` | `backend/scripts/run_slm_v6_regressions.py` |
| Kiểm thử đơn vị, GBNF, 9-field cache & live CPU compact extraction | `backend/tests/geometry/test_slm_compact_extraction.py` |
| Báo cáo tổng hợp & quyết định `PARTIAL_GAIN_KEEP_HYBRID_EXPERIMENTAL` + khuyến nghị Case C/B | `docs/evaluation/geometry/runs/specialized-geometry-extraction-slm-optimization/FINAL_MASTER_REPORT.md` |

## Specialized local sub-1B SLM for Vietnamese geometry understanding (2026-11-17)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`96791162f` / product `a182b5460`) |
|---|---|
| Runtime CPU cục bộ `local-slm-runtime/1` (`llama.cpp b12470`, tải GGUF ngoài Git, `--reasoning off`, `127.0.0.1` stdlib IPC, fallback cổng `[31000..47999]`, hàng đợi có chặn, đo RSS 64-bit, tự khởi động lại sau crash/timeout) | `backend/app/ai/local_slm_runtime.py` |
| Trích xuất ngữ nghĩa `local-slm-extractor/1` (`direct_wire` vs `minimal_ops`), cổng nguồn tất định `slm-grounding-validator/1` (chặn prompt injection, khớp mệnh đề nguyên văn, kiểm cân xứng điểm/cạnh/biểu thức ký hiệu & đối chiếu Local Parser) | `backend/app/ai/local_slm_extractor.py` |
| Định tuyến đầu vào thích nghi (`LOCAL_SLM_FALLBACK`, `is_local_parse_semantically_complete`, `route_text_input_local_slm`: chạy Local Parser trước, 0 gọi SLM khi đã hoàn chỉnh) | `backend/app/ai/adaptive_input_router.py` |
| Vận hành Hybrid /5 opt-in offline (`LocalSlmHybridRun`, `prepare_local_slm_hybrid`, `HYBRID_V5_LOCAL_SLM` khóa cache cô lập, mã lỗi hạ tầng `502`/`503`/`504`) | `backend/app/ai/hybrid_offline.py` |
| Tuyến API `POST /api/analyze` (`HYBRID_ROUTE_MODE=local-slm` opt-in; giữ nguyên mặc định `"live"` & `CACHE_VERSION = "145"`) | `backend/app/main.py` |
| CLI cài đặt & smoke-test `llama.cpp b12470` + `Qwen3-0.6B-Q4_K_M` / `Qwen2.5-0.5B-Instruct-Q4_K_M` kèm kiểm tra SHA-256 | `backend/scripts/provision_local_slm.py` |
| Bộ đo lường offline & benchmark hiệu chuẩn, so sánh baseline, Holdout-40, tải/RSS và hồi phục lỗi | `backend/scripts/evaluate_slm_campaign.py` |
| Suite kiểm thử đơn vị, grounding validator, fail-closed `503` thiếu model & API route + khôi phục crash/timeout CPU thật | `backend/tests/geometry/test_local_slm_understanding.py` |
| Báo cáo nghiệm thu & quyết định thực nghiệm `PARTIAL_GAIN_KEEP_HYBRID_EXPERIMENTAL` | `docs/evaluation/geometry/runs/slm-local-geometry-understanding/FINAL_MASTER_REPORT.md` |

## Student-ready geometry simulation & input reliability (2026-11-17)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`4c463d154`) |
|---|---|
| Tách cache `local-ocr-worker/5` (`_RAW_PAGE_CACHE_MAX=32` / `_REREAD_CROP_CACHE_MAX=512`) & `local-ocr.py` | `backend/app/ingestion/local_ocr_worker.py` |
| Đối soát `layout-aware-ocr-reconcile/4` (giữ phân số xếp chồng cạnh đáp án & miễn marker tiểu mục `[b-e].`) | `backend/app/ingestion/ocr_reconcile.py` |
| Tuyến `local-ocr-route/3` (`ocr-confirmation-provenance/1`, `source_crop_png_base64`) | `backend/app/ingestion/local_ocr_route.py` |
| Thông điệp sư phạm sạch token máy cho học sinh (`0` rò rỉ) | `backend/app/learner_messages.py` |
| Phân tích đề cục bộ `local-geometry-parser/2` (`@id` premises, tham chiếu chéo câu) | `backend/app/ai/local_geometry_parser.py` |
| `TypedFactNext /2` & `bridge_v2` (`point_reflection` giữ nguyên khóa bề mặt Gemini `33197a45…`) | `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` |
| `Registry /33`, `Planner /26`, `Exact Kernel /24` (`height_invariance.py`, `point_reflection`, cắt tỉa tiền điều kiện) | `backend/app/simulation/geometry_functions/engine.py` |
| Chính sách `CACHE_VERSION = "145"` (`145:route-d`) & khóa định danh môi trường ngữ nghĩa | `backend/cache_identity.lock.json` |
| Bộ test hợp đồng student-ready & mở rộng năng lực hình học `v145` | `backend/tests/test_student_ready_contracts.py` |
| Kiểm thử hình học student-ready (`REAL27` promotions, `NC`, `RM72`) | `backend/tests/geometry/test_student_ready_geometry.py` |
| Đóng gói E2E & đo lường toàn chiến dịch `student-ready-geometry-simulation-input-reliability` | `docs/evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/tools/evaluate_student_ready_campaign.py` |
| Kiểm thử trình duyệt 4 kích thước màn hình (`AUTOMATED_BROWSER_NOT_HUMAN_STUDY`) | `docs/evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/tools/student_ready_browser_e2e.mjs` |
| Bàn giao `4` patch frontend `FE-2/3/4/6` (kiểm `git apply --check` sạch, chưa áp vào `frontend/`) | `docs/evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/handoff/README.md` |

## Real-world geometry input & verified simulation (2026-11-17)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`003104fd5`) |
|---|---|
| Worker đọc lại `local-ocr-worker/4` (`_strip_edge_bleed` + `pad_x` đối xứng, `has_equals_bars`, timing) | `backend/app/ingestion/local_ocr_worker.py` |
| Quản lý cache OCR tách biệt `_RAW_OCR_CACHE (32)` / `_REREAD_CACHE (512)` & `local-ocr-worker/4` | `backend/app/ingestion/local_ocr.py` |
| Đối chiếu `layout-aware-ocr-reconcile/3` (`primary_agrees` chặn overvote crop, `_restore_prose` dấu tiếng Việt, `600º`/`º→°`, dải chọn) | `backend/app/ingestion/ocr_reconcile.py` |
| Tuyến OCR `local-ocr-route/2` (decode crop một lần & xuất breakdown timing) | `backend/app/ingestion/local_ocr_route.py` |
| Provenance chuẩn bị ảnh `ocr-confirmation-provenance/1` (local OCR & VLM) | `backend/app/ingestion/unified_input.py` |
| Chuẩn hóa `(?<=\d)º -> °` giữ độ dài tại parser cục bộ | `backend/app/ai/local_geometry_parser.py` |
| Hợp đồng `InputSourceProvenance` / `verified-input-provenance/1` & `CACHE_VERSION = "144"` (`144:route-d`) | `backend/app/main.py` |
| `Source Gate` `_cac_moc_cau`, `_CAU_NGAT` (`.Tính`), `_MO_DAU_MUC_DE` (`43. Cho...`), `º -> °` | `backend/app/simulation/geometry_functions/registry.py` |
| Khóa định danh môi trường ngữ nghĩa (`CACHE_VERSION = "144"`) | `backend/cache_identity.lock.json` |
| Suite kiểm thử thực tế ảnh/xác nhận/provenance/Source Gate/`144` | `backend/tests/geometry/test_real_world_input_verified_simulation.py` |
| Bộ đo đầu cuối toàn chiến dịch (`§4.1`, `§6.2` Gold probe, `§6.3`, `§9.3`, `§10`) | `docs/evaluation/geometry/runs/real-world-geometry-input-verified-simulation/tools/evaluate_real_world_campaign.py` |

## Unified geometry understanding, OCR & autonomous planning (2026-11-16)

| Hạng mục / Vai trò | Đường dẫn chuẩn (`dbf610303`) |
|---|---|
| `Local Geometry Parser /2` đệ quy, tách câu & trắc nghiệm đảo | `backend/app/ai/local_geometry_parser.py` |
| Định tuyến đầu vào thích nghi & Mode A output policy | `backend/app/ai/adaptive_input_router.py` |
| `TypedFactNext /2` (`PlaneConstraintSpec(contains_points)` cho `@id`) | `backend/app/simulation/geometry_functions/typed_fact_next.py` |
| Cầu nối `bridge_v2` phân giải điểm mô tả trong `contains_points` & `plane_name` | `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` |
| `Planner /26` (`MAT_RANG_BUOC` với `point_chains` đệ quy) | `backend/app/simulation/geometry_functions/planner.py` |
| `Source Gate` (`_td_mat_truoc_khoi`, `constraint_point_chains`, `_THAM_KHAO_HINH`) | `backend/app/simulation/geometry_functions/registry.py` |
| `Exact Kernel /24` (`_bien_dich_mat_cat` cho `MAT_RANG_BUOC` 3 điểm `@id`) | `backend/app/simulation/geometry_functions/engine.py` |
| Tách cache OCR `_RAW_OCR_CACHE (32)` & `_REREAD_CACHE (64)` | `backend/app/ingestion/local_ocr.py` |
| Worker đọc lại sạch CC biên & phân tích hình học nét chữ `glyph_topology` | `backend/app/ingestion/local_ocr_worker.py` |
| Đối chiếu OCR hai họ `layout-aware-ocr-reconcile/2` & `CROSS_FAMILY_BASE_PLUS_GLYPH_TOPOLOGY` | `backend/app/ingestion/ocr_reconcile.py` |
| Tuyến OCR & tổng hợp `ocr_decision` ba trạng thái | `backend/app/ingestion/local_ocr_route.py` |
| Gộp đầu vào đa phương thức & ngưỡng quyết định OCR | `backend/app/ingestion/unified_input.py` |
| Phiên bản cache `CACHE_VERSION = "143"` (`143:route-d`) & khóa môi trường | `backend/app/main.py` |
| Lock identity môi trường ngữ nghĩa (`CACHE_VERSION = "143"`) | `backend/cache_identity.lock.json` |
| Suite kiểm thử hồi quy Stream A / B / C | `backend/tests/geometry/test_unified_understanding_ocr_planning.py` |
| Script đánh giá hợp nhất chiến dịch (Stream A/B/C, `0` live AI) | `docs/evaluation/geometry/runs/unified-geometry-understanding-ocr-autonomous-planning/tools/evaluate_unified_campaign.py` |
| Script làm mới siêu dữ liệu mẫu chờ C21 (`PENDING_OWNER_DECISION`) | `docs/evaluation/geometry/runs/unified-geometry-understanding-ocr-autonomous-planning/tools/refresh_pending_templates.py` |

## Autonomous composition & planner search efficiency (2026-11-16)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` (`AnswerDistanceLines`, `ask_distance_lines.planning`, `intersect_line_line.planning`, `_kiem_result_binding::chain_quotes`, `_kiem_dinh_cat::reuse_through_point`, `distance(point, line)` foot quotes) | Autonomous `distance_lines` planning contract, flexible `"intersect_line_line"` wording without mandatory `"hai"`, cross-rule union of validated quotes (`MAT_VUONG_DUONG`, `MAT_RANG_BUOC`, `DINH_CAT_CANH`), `built_so_far` reuse acceptance in `_check_got`, and `reuse_through_point` acceptance for `orthogonal_projection_line`/`intersect_*` | `backend/tests/geometry/test_planner_autonomous_composition.py`, `backend/tests/geometry/test_compositional_planner_expansion.py` |
| `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` (`_cau_hoi_mo_ta` `distance_lines` mode) | Goal tree lowering for two-line `distance` questions (`{"line1", "line2"}`) preserving derived/described endpoint trees | `backend/tests/geometry/test_planner_autonomous_composition.py` |
| `backend/app/simulation/geometry_functions/engine.py` (`kiem_mat_cat` `ask_distance_lines`, `_kc2_khoang_cach_hai_duong`, `_kc2_duong_hai_duong`, `kc2_dich["distance_lines"]`, `_KIEM_DICH`) | Exact rational/Gram skew & parallel two-line distance evaluation and `operand_trees` endpoint verification | `backend/tests/geometry/test_planner_autonomous_composition.py` |
| `backend/app/simulation/geometry_functions/planner.py` (`_EffectResolver._pending`, `_collect_pending`, `_emit` coalescing, `is_desc` memo keying, precondition-first candidate pruning, `_tren_duong`, `_tren_mat`, `distance_lines` goal dispatch) | Within-goal sibling reuse & duplicate coalescing (`T1`/`E1` `10 -> 8` aux calls, eliminating duplicate `H4`), cross-rule intermediate reuse (`T3`, `T4`, `T5`, `DCC`), and precondition-first pruning before `candidates += 1` (`MG9` `54 -> 33 <= 48`, leaving `IR_MEMORY_BUDGET_EXCEEDED` fail-closed at `34 > 32`) | `backend/tests/geometry/test_planner_autonomous_composition.py`, `backend/tests/geometry/test_production_dynamic_composition.py`, `backend/tests/geometry/test_hybrid_goal_decomposition.py` |
| `backend/app/main.py` (`CACHE_VERSION` `142`, `ROUTE_D_CACHE_POLICY` `"142:route-d"`) · `backend/cache_identity.lock.json` | Invalidates stale `141:route-d` envelopes (`T1`/`E1` 10->8 aux call delta & `distance_lines` semantics) and locks `semantic_environment_hash` | `backend/tests/geometry/test_planner_autonomous_composition.py`, `backend/tests/test_cache_identity.py`, `backend/tests/test_cache_semantic_guard_invalidation.py` |
| `docs/evaluation/geometry/runs/planner-autonomous-composition-and-search-efficiency/tools/evaluate_autonomous_composition.py` · `tools/refresh_pending_templates.py` | Offline autonomous composition & search efficiency evaluator (`reasoning_matrix` 72 + `MG9` 7-question diagnostics, `r1` 19, 21 novel positive + 11 negative cases, Gold vs `local-geometry-parser/2` isolation, 18-field telemetry, `0` live AI calls) and pending C21 template hash binder | `backend/tests/geometry/test_s2_student_language_pilot_runner.py`, `backend/tests/geometry/test_planner_autonomous_composition.py` |

## Compositional geometry planner capability expansion (2026-11-16)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` (`ask_distance_line_plane.planning` internal `provider_offered=False` & `goal=None`, `_GuardedPattern`, `_pt_expr_alts`, `_line_core_alts`, `_xac_thuc_nut`, `_cum_mo_ta_long(..., rename_inner=False)`, topological forward `_check_got`, 7-mode `_kiem_result_binding::chain`, `_kiem_don_vi_hoi(..., ask_id=)`, `_CAT_BOI_TEN`, `ask_section_area` solid lookahead, `_mat_ten_diem` 3-point list) | Recursive DAG descriptor/line Source Gate verification (`centroid`/`midpoint`/depth-2 `@id`/`POINT_DEFINITIONS`/`arg_items`/derived lines), Mode A `output-policy/1` binding on composite `effect-chain` goals via `ask_id` fallback, guarded nested-descriptor cold-parse regexes (`< 500 ms`), named 3-point sections (`(Q) đi qua M, N, P` with dotted solids), non-empty solid lookahead after trailing `"của|và|cắt"` in `ask_section_area`, and `@orthocenter` / depth-2 `@id` `through_point` section verification without changing `function_declarations()`, `fe_fp("v3")`, or `GOAL_VERIFIER_TARGET` legacy keys | `backend/tests/geometry/test_compositional_planner_expansion.py`, `backend/tests/geometry/test_hybrid_reasoning_generalization.py`, `backend/tests/geometry/test_local_geometry_parser.py`, `backend/tests/geometry/test_route_d_composite_relations.py` |
| `backend/scripts/export_hybrid_product_integration_corpus.py` (`SIXTEEN_CLASSES`) | Staging replay 16-class verifier promoting nested D1/D2 `R1-F01` (`√6/2`) and `R1-F02` (`√2`) to `09_described_points` (`SERVED`) and verifying genuine unsupported reflection `R1-F03` (`capability_gap`) in `16_unsupported_goals` without altering frozen staging corpus JSONs | `backend/tests/test_hybrid_product_integration.py` |
| `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` (`_mo_ta_phang`, `_cau_hoi_mo_ta`, `_mat_fact`, `_bridge`) | Topological DAG resolution up to depth 2 over any `descriptor_contracts` & `POINT_DEFINITIONS` (`arg_items`, derived line endpoints), generalized `goal_trees` bridge for derived-line and multi-`@id` goals (`PL5`, `PA3`, `MG5`, `D2`, `C3-dist`, dual-`@id` `angle_lines`, triple-`@id` triangle `area`), `point_tree` preservation on `section_id` `area` facts, and automatic math-goal `area` quote attachment for 3-point sections (`SE3`) without mutating `typed_fact_next.py` | `backend/tests/geometry/test_compositional_planner_expansion.py`, `backend/tests/geometry/test_route_d4_described_points.py`, `backend/tests/geometry/test_hybrid_reasoning_generalization.py` |
| `backend/app/simulation/geometry_functions/planner.py` (`TypedFact.goal_trees` `SkipJsonSchema`, `doc_du_kien`, `_cay_tu_dict`, `_cau_hoi`, `_phan_giai_diem_mat_phu`, `_dinh_cat_canh`, `_EffectResolver`, `_chuoi_trees`) | Recursive tree planning over Registry contracts (`goal_trees` + nested `POINT_DEFINITIONS`/`arg_items`/derived lines, intermediate reuse across multi-`@id` & section goals, `midpoint`/`divide_segment` cut reuse) with zero hardcoded function/descriptor literals and unchanged `TypedFact.model_json_schema()` SHA-256 | `backend/tests/geometry/test_compositional_planner_expansion.py`, `backend/tests/geometry/test_production_dynamic_composition.py` |
| `backend/app/simulation/geometry_functions/engine.py` (`_kiem_nut_mo_ta`, `kiem_mo_ta`, `_kc2_khoang_cach_duong_mat`, `kc2_dich`, `formation_budget`, `muc_tieu`) | Recursive Gram-metric verification for nested/derived-line `operand_trees`, exact `distance_line_plane` verifier with legacy `AnswerDistance` isolation, and formation budget/target accounting over multi-described trees (`CACHE_VERSION` stays `141`) | `backend/tests/geometry/test_compositional_planner_expansion.py`, `backend/tests/test_cache_identity.py` |
| `docs/evaluation/geometry/runs/compositional-planner-capability-expansion/tools/evaluate_compositional_planner.py` · `tools/refresh_pending_templates.py` | Offline compositional generalization benchmark (`reasoning_matrix` 72, `r1-described-point-probe`, Gold vs `local-geometry-parser/2` NL isolation, metamorphic/ablation/negative checks, Scene3D continuity, `0` live Gemini calls) and pending C21 template hash binder | `backend/tests/geometry/test_s2_student_language_pilot_runner.py` |

## Simulation-first MVP stabilization (2026-11-16)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` (`hop_dong_to_po_da_khai`) | undotted primed prism notation (`ABCDA'B'C'D'`, 3–6 base vertices matching `registry._tach_lang_tru_lien`) emits identical `solid_topology` (`day_*`, `canh_ben_*`) and `perpendicular_witness`es as dotted notation (`ABCD.A'B'C'D'`) without changing `ENGINE_VERSION` | `backend/tests/geometry/test_undotted_prism_scene3d_topology.py` |
| `backend/app/main.py` (`CACHE_VERSION` 141) · `backend/cache_identity.lock.json` | `141:route-d` cache policy (`140:route-d` rows MISS) + locked `runtime_identity` semantic hash | `backend/tests/geometry/test_undotted_prism_scene3d_topology.py` + `backend/tests/test_cache_identity.py` |

## Dimension-aware mathematical facts & verified geometry construction (2026-11-15)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry/expression.py` (`Dimension`, `FactRole`, `SymbolEnvironment`, `parse_quantity_expr`, `SLOT_DIMENSIONS`, `GOAL_DEGREES`) | exact dimension-aware mathematical quantity algebra (`SCALAR`, `LENGTH`, `AREA`, `VOLUME`, `ANGLE`) over `Fraction` / `Radical` with symbolic parameter & metric-unit consistency (`SOURCE_STATED` vs `DERIVED_BY_THEOREM`), rejecting dimension mismatches without variable-name guessing | `backend/tests/simulation/test_dimension_expression_safety.py` |
| `backend/app/simulation/geometry_functions/determinacy_audit.py` (`audit_determinacy`, `audit_determinacy_from_typed_facts`) · `backend/app/ai/local_failure_diagnostics.py` · `backend/app/ai/hybrid_preview.py` · `backend/app/ai/adaptive_input_router.py` · `backend/app/learner_messages.py` | two-model exact counterexample determinacy audit separating `MATHEMATICALLY_UNDERDETERMINED` (with proved distinct exact configurations) from `CAPABILITY_UNSUPPORTED`, `CONTRADICTORY_OR_ILL_TYPED`, `SOURCE_VERIFICATION_FAILED`, `LANGUAGE_OR_OCR_INCOMPLETE`, and `INFRASTRUCTURE_UNAVAILABLE` | `backend/tests/geometry/test_failure_taxonomy_and_api_contract.py` |
| `backend/app/simulation/geometry_functions/trig_construction_certificates.py` (`TRIG_CONSTRUCTION_CERTIFICATE_VERSION`, `CLOSED_TRIG_IDENTITIES`, `verify_trig_construction_certificate`) · `backend/app/ai/adapter4_route.py` | `trig-construction-certificate/1` machine-checkable proof obligations for right-triangle leg/hypotenuse derivations, special-angle trigonometric ratios, rhombus 60°/120° half-diagonals, and height-from-angle constructions bound at `adapter4_route.py` | `backend/tests/geometry/test_trig_verified_construction.py` |
| `backend/app/ai/local_geometry_parser.py` (`local-geometry-parser/2`) · `backend/app/ingestion/ocr_reconcile.py` · `backend/app/simulation/geometry_functions/typed_fact_next.py` · `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` | dimension-checked Vietnamese quantity/exponent/radical/ratio/angle parsing, OCR superscript & unit preservation/flagging, and typed quantity lowering to `TypedFactNextPayloadV2` without rewriting area/volume premises into length quotes | `backend/tests/simulation/test_dimension_expression_safety.py` + `backend/tests/geometry/test_trig_verified_construction.py` |
| `backend/app/simulation/geometry_functions/registry.py` · `backend/app/simulation/geometry_functions/planner.py` · `backend/app/simulation/geometry_functions/engine.py` | Source Gate dimension & metric-unit verification (`_kiem_chieu_va_dong_bac`), exact area/volume/ratio/trigonometric/Pythagorean planner derivations, and exact kernel execution emitting verified `trig_construction_certificates` | `backend/tests/simulation/test_dimension_expression_safety.py` + `backend/tests/geometry/test_trig_verified_construction.py` |
| `frontend/src/components/ProblemInput.tsx` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/llm/client.ts` (`LocalUnderstandingSummary`) | taxonomy-aligned Vietnamese learner error/refusal messaging across HTTP `503` local-understanding summaries and source-verified invalid/capability/underdetermined notices without leaking machine codes | `frontend/src/components/failure-taxonomy-ui-contract.test.tsx` |
| `backend/app/main.py` (`CACHE_VERSION` 140, `_hybrid_infra_error`) · `backend/app/ai/hybrid_offline.py` · `backend/app/runtime_identity.py` | `140:route-d` cache policy (`139:route-d` rows MISS), parser-versioned local-first cache keys, and `semantic_environment_fingerprint` covering expression, determinacy, parser, and trig certificate surfaces | `backend/tests/test_cache_dimension_trig_invalidation.py` |

## Grounded Vietnamese geometry understanding (2026-11-15)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` (`_unread_values`, `_PREMISE_VALUE_RE`, `_FIG_REF_ANY_RE`) | completeness: a value in the premise part of a sentence that no quote of an item of that sentence covers marks the clause `UNREAD_VALUE@…` (never COMPLETE); exam headers / figure references excluded | `backend/tests/geometry/test_grounded_vietnamese_understanding.py` |
| `local_geometry_parser.py` (cuboid `clause_solid_not_span`, undotted prism `nd`, lateral-edge angle `cb`, apex-less isosceles rule, `_right_angle_vertex`, unnamed base area) | entity / goal grounding: "hình hộp chữ nhật X có đáy là hình vuông" quotes the notation; "ABCDA'B'C'D'" splits only as base + base-primed; "góc giữa cạnh bên và mặt đáy" → a lateral edge only in a regular pyramid (else `ambiguous`); "tam giác XYZ cân" → the legs at a right angle a premise proves; "diện tích (mặt) đáy bằng V" → `face_area` on the base | same |
| `backend/app/simulation/geometry_functions/registry.py` (`_lien_ket_cau` clause order, `_C_MAT` figure ref, `_C_DIENTICH` unnamed base, `_tach_lang_tru_lien`, `_canh_ben_cua_khoi`, `_kiem_canh_ben_dai_dien`, `_can_co_goc_vuong`, `_kiem_dien_tich_da_giac_dung_nguon` unnamed base) | Source Gate: an unlabelled "đáy … cạnh a" binds when no subject change PRECEDES it; the same object rules for the new readings (regular pyramid for "cạnh bên", proven right angle for apex-less "cân", unique solid for "diện tích đáy") | same |
| `backend/app/ai/local_failure_diagnostics.py` (`learner_summary`, `_LEARNER_OF_ROOT`, `_CAPABILITY_ROOTS`) | `UNREAD_VALUE` notes → `INCOMPLETE_FACT_EXTRACTION`; every diagnosis carries `learner_summary` {Vietnamese sentence per root cause, the learner's own unread words (≤3, ≤120 chars), `rewrite_may_help` false for capability gaps} — diagnostics only, no decision | same |
| `backend/app/main.py` (`_hybrid_infra_error(code, local)`) | a local-first partial parse with the AI fallback blocked stays 503 `LIVE_AI_DISABLED` / `INFRASTRUCTURE_FAILURE`, but `error` says WHICH part was not read and `local_understanding` carries the machine-side root cause; the kill switch with no local parse keeps its plain message | same |
| `frontend/src/llm/client.ts` (`learnerDetail`) · `components/photo-problem-flow.ts` (`analyzeErrorMessage`) · `components/ProblemInput.tsx` (`describeComposerError`) | a 503 with `local_understanding` shows the server's sentence ("Hệ thống chưa hiểu hết đề bài") instead of the fixed "AI tạm tắt" copy; no code is displayed | `frontend/src/components/photo-problem-flow.test.ts` |
| `frontend/src/llm/client.ts` (`ServerHealth` local-only fields, `isAiAvailable`) · `components/ProblemInput.tsx` (`describeComposerError`, `serverStatus`) | keyless local-only UX: `/api/health` `aiAvailable` / `localOnlyMode` + `localSlmReady` decide availability instead of `hasKey`; a ready local model never shows the cloud-key notice, and a local-only 503 shows the server's learner sentence (model missing / busy) under "Bộ đọc đề trên máy chưa sẵn sàng" | `frontend/src/components/local-ai-keyless-ux.test.tsx` |
| `backend/app/main.py` (`CACHE_VERSION` 139, superseded by 140) | rows `138:route-d` MISS | `backend/tests/test_cache_grounded_understanding_invalidation.py` |

## Scene3D causal / pedagogical integrity (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/function_route.py` (`_tinh_lai_phu_tro_du_thua`) | Route D decides `is_unused_auxiliary` / `unused_auxiliary_ids` only after the engine's targets are known; every object a source-gated call constructs (trace entry citing a call of `r.calls`) is a sink — a source-stated point or an asked intersection line is never "unused" | `backend/tests/geometry/test_scene3d_causal_pedagogical_integrity.py` |
| `backend/app/simulation/semantic_program/simulation_state.py` (`_unwrap_visible_sources`) | a non-visual carrier with no dependency (a given radius R, a given vector) is source data: kept in `computational_depends`, never in `visible_prerequisites` | same |
| `backend/app/simulation/semantic_program/quantity_annotations.py` (`_vuong_khong_neo`, `gan_dung_goc`) | a 90° angle `_goc_vuong` cannot mark (two planes; skew lines) gets an `angle-construction/1` (plane_plane rays ⊥ the common line / skew parallel helper), kernel-checked like any other angle | same |
| `backend/app/simulation/semantic_program/simulation_state.py` (`_vet_giao_tuyen_thiet_dien`) · `scene3d.py` (`_ly_do_vet`) | the textbook TRACE METHOD for a section edge with no parallel reason: breadth-first coplanar intersections over ℚ (affine, no metric) from the named points of the cutting plane; `steps[k].trace_derivation` only when both endpoints are derived on the trace of their face; the «Vì sao» (`COPLANAR_TRACE_INTERSECTION`) names auxiliary points on extended edges once per section ("gọi I là giao điểm của NP và AB") and carries them in `auxiliary_points` (no scene object added) | same + `backend/tests/geometry/test_section_edge_justification.py` (independent re-check) |
| `backend/app/ai/adapter4_route.py` (`_RIGHT_ANGLE_DRAWING`) | a proven 90° goal (no witness) may be drawn only by its kind of right angle | same (fault injection) |
| `backend/app/main.py` (`CACHE_VERSION` 138, superseded by 139) | rows `137:route-d` MISS | `backend/tests/test_cache_causal_pedagogical_invalidation.py` |

## Proof soundness, generalized angle invariance (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/target_invariance.py` (`prove_angle_goal`, `verify_target_invariance_certificate(cert, calls, goal)`, `RULES`, `DERIVATION_RULES`, `GOAL_RULES`, `GOAL_FUNCTIONS`, `ANGLE_DOMAIN`, `MAX_DERIVED`) | `target-invariance-certificate/2` over one pyramid's vertices: structured angle witness `{vertex, ray_1, ray_2, domain}` (the /1 vertex-first triple read as ∠BSA); goals PLANE_ANGLE, PERP_PLANES, LINE_PLANE_ANGLE, LINE_PERP_PLANE_ANGLE, LINE_ANGLE, LINES_PERPENDICULAR (skew lines only when proven ⊥); TRIANGLE_SHAPE_FIXED at the witness vertex (regular, right at the vertex, or right elsewhere with a stated leg ratio); budget ⇒ `PROOF_SEARCH_BUDGET_EXCEEDED`. The verifier is independent (never calls the search), requires the asked goal and checks witness + cos² | `backend/tests/geometry/test_proof_soundness_angles.py` |
| `backend/app/simulation/geometry_functions/engine.py` (`_thu_bat_bien_muc_tieu` TI-1…TI-6) | all three `ask_angle_*` goals; TI-6 binds the proven cos² to the kernel's exact answer on the representative | same |
| `backend/app/ai/adapter4_route.py` (`_invariance_proof_bound`) | a `TARGET_INVARIANT_ILLUSTRATIVE` envelope must carry a verified `/2` certificate per goal whose cos² is the served answer and whose witness is the drawn angle (vertex id + arm ids); the envelope's `scene_configuration` must equal the engine's | same (consistent forgeries + fault injection) |
| `backend/app/main.py` (`CACHE_VERSION` 137, superseded by 138) | rows `136:route-d` MISS (served /1 certificates) | `backend/tests/test_cache_proof_soundness_invalidation.py` |

## Target invariance, regular tetrahedron, GEO-BE-001 (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/target_invariance.py` | superseded by `/2` (section above); `prove_plane_angle` / bare-triple `equals_angle` removed | `backend/tests/geometry/test_target_invariance_regular_solids.py` (ported to `/2`) |
| `backend/app/simulation/geometry_functions/engine.py` (`_thu_bat_bien_muc_tieu`, `_Dung._shape_units`; `_thu_chuan_hoa_ty_le` single-anchor guard, `certification_level`) | A figure with a SHAPE freedom is served only when every goal is a plane angle with a proven + independently verified certificate; representative from illustrative lengths (`do_dai` only), witnesses at other shapes/scales; `scene_configuration.kind = TARGET_INVARIANT_ILLUSTRATIVE`. The similarity normalisation refuses ≥ 2 height anchors (sign branches unexplored) and declares `ENGINE_DOMAIN_CERTIFIED` | same + `test_certified_scale_normalization.py` |
| `backend/app/ai/local_geometry_parser.py` (rule 1d) · `backend/app/simulation/geometry_functions/registry.py` (`_TU_DIEN_DEU`, `_canh_tu_dien_deu`) | "tứ diện đều XYZW" without side: one definitional `equal_length` (lateral = base edge) quoting the defining phrase; the gate reads it only from that phrase (like `_vuong_can_hai_canh`) | `test_target_invariance_regular_solids.py` |
| `backend/app/simulation/semantic_program/display_names.py` | GEO-BE-001 integrated (hunk of `5a229507b`) | `backend/tests/semantic_program/test_display_names_incidence_cycle.py` (generated sample library, from main) · `backend/tests/semantic_program/test_display_names_incidence_cycle_built_scenes.py` (frozen name tables + local route) |
| `backend/app/main.py` (`CACHE_VERSION` 136, superseded by 137) | rows `135:route-d` MISS | `backend/tests/test_cache_target_invariance_invalidation.py` |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` | accepts `TARGET_INVARIANT_ILLUSTRATIVE`; learner note "hình minh họa, không duy nhất" | `frontend/src/components/illustrative-scene-label.test.tsx` |

## Certified similarity scale, cache safety, decimals (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` (`_thu_chuan_hoa_ty_le`, `SCALE_FREE_ASKS`, `SCALE_UNIT_ID`, `_Dung._scale_unit` / `_scale_segment`) | `similarity-scale-certificate/1`: after `MISSING_DIMENSION`, served only if PO-1 no stated length/area/volume, PO-2 only angle/ratio goals, PO-3 one internal unit (first base edge of the first solid, through `do_dai` only) leaves one configuration, PO-4 units 2 and 5 give the same exact answers; reported as `scene_configuration.kind = SIMILARITY_SCALE_ILLUSTRATIVE` (`source_length_supplied: false`), never a call or premise | `backend/tests/geometry/test_certified_scale_normalization.py` |
| `backend/app/main.py` (`CACHE_VERSION` 135) | Route D rows written before the tightened semantic guards MISS (the key is computed before the parser) | `backend/tests/test_cache_semantic_guard_invalidation.py` |
| `backend/app/ai/local_geometry_parser.py` (`_VAL`) | A decimal coefficient ("3,5", "2.5", "1,5a") is one number, as in `NUMBER_PATTERN` and the gate's `_SO` | `backend/tests/geometry/test_decimal_comma_values.py` |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` (`LOAI_CAU_HINH_MINH_HOA`, `cauCauHinhMinhHoa`) | Accepts `SIMILARITY_SCALE_ILLUSTRATIVE`; learner note: the drawn lengths are a scale convention, not source data | `frontend/src/components/illustrative-scene-label.test.tsx` |

## Compositional clauses and simulation-oriented goals (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` (`_subclause_spans`, `_unread_subclauses`, 7k guard 7) | A sentence is MAPPED only when every comma- or clause-opening-"và"-joined part with geometric content overlaps a quote of an item that sentence produced; otherwise `UNREAD_SUBCLAUSE@<offset>` and the sentence is partial (label lists, decimals and brackets are never cut) | `backend/tests/geometry/test_compositional_semantics_goals.py` |
| `backend/app/ai/local_geometry_parser.py` (`_clause_order`, 6c `p2b`) | A question using a plane name only a LATER clause defines is parsed after that definition; the bare "(P) đi qua …" opening a "biết" clause or a sentence defines the plane | same |
| `backend/app/simulation/geometry_functions/registry.py` (`_C_MPDN`, `_ham_truoc_goc`, `ham_luong_giac_hoi`, section `solid_contexts`) | Gate closed grammar: a number-free named-plane definition clause (a subject change, binds no role); "cos / sin / tan / cot (của) góc …" read as a request about the ANGLE object, the function reported by `ham_luong_giac_hoi`; a plane defined in the solid's own sentence is read by the premise-region reader | same |
| `backend/app/ai/adapter4_route.py` (`_angle_construction_bound`) | A served `angle-construction/1` is bound to the verified points: named vertex / arm ends carry those points' coordinates; the perpendicular marker joins two distinct drawn points of the angle (a moved projection foot is `RESULT_BINDING_UNVERIFIED`) | `backend/tests/geometry/test_compositional_semantics_goals.py` |
| `backend/app/ai/adapter4_route.py` (`_source_goal_completion`, `SOURCE_GOAL_COMPLETION_VERSION`) | `route_d.source_goal_completion` (`source-goal-completion/1`), present only when an angle is served for a trigonometric-value question: `GOAL_VISUALIZATION_READY`, `NUMERIC_SOURCE_GOAL` `NOT_ANSWERED`, `source_goal_fully_satisfied: false`, tan/cot `value_defined`; bound to the verified result in `build_adapter4_response` | same |
| `backend/app/ai/local_failure_diagnostics.py` (`_clause_root`) | Roots `FREE_POINT_UNDERDETERMINED`, `UNSUPPORTED_POINT_CONSTRUCTION` (reflection), `DESCRIBED_POINT_IN_PREMISE_UNSUPPORTED` (R-1), `SCALE_NORMALIZATION_UNSUPPORTED` (an angle of a figure fixed only up to similarity) | same |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` (`HybridSourceGoalCompletion`, `kiemSourceGoalCompletion`, `cauMucTieuSoChuaTraLoi`) · `frontend/src/components/SimulationWorkspace.tsx` (`#stage-numeric-goal-note`) | The record kept on the view (a record claiming the goal answered or a number shown rejects the view); the learner note "Axo không tính hộ giá trị …" with no number | `frontend/src/components/numeric-goal-not-answered.test.tsx` |
| `docs/evaluation/geometry/runs/compositional-semantics-simulation-goals/tools/` | Agent-written compositional corpus, before/after comparison, browser E2E of the goal flows | run report and receipts |

## Local failure diagnostics and safe multi-problem images (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_failure_diagnostics.py` (`diagnose`, `diagnose_clauses`, `clause_types`) · `backend/app/ai/adaptive_input_router.py` (`route_d.local_diagnostics`) | On local-first REFUSALS only: root cause separate from the terminal reason, first-loss / detecting / deciding layer, per-clause type, status, offsets and downstream dependency; "understood but unsupported" (cos/tan of an angle, proofs) vs "not understood". Codes grouped by `hybrid_preview.classify_refusal`; never cached | `backend/tests/geometry/test_semantic_failure_diagnostics.py` |
| `backend/app/ai/local_geometry_parser.py` (angle goal `pl2d`/`pl4d`, 6c `m_rel`, 7c-0b `pl_q`, 7e `tinh`) | "(mặt phẳng / mặt) đáy" as an angle operand; a named point defined inside a plane clause; "Thiết diện … cắt bởi (P) là hình gì?"; the exam stem "Diện tích thiết diện … bằng" (never a given) | same |
| `backend/app/ingestion/local_ocr_route.py` (`option_groups`, `problem_bands`, `estimate_problem_signals`) · `backend/app/ingestion/unified_input.py` (`_band_*`, `_crop_to_band`, step 2 / 2b) | Multiple-choice option groups from OCR word boxes (one option A per problem); rectangle bands per problem, columns cut where no OCR line crosses; a single kept region with ≥ 2 groups → `needs_selection` with band candidates (`<region>~band-k`) or a tighter-photo request; the ≤ 1 header guard requires ≤ 1 option group too; a layout block belongs to the band holding most of it | `backend/tests/test_multi_problem_segmentation.py` |
| `docs/evaluation/geometry/runs/semantic-failure-safe-image-segmentation/tools/` | Development corpus, semantic/segmentation/performance evaluations, text vs payload negatives, image-selection browser E2E | run report and receipts |

## Constraint-defined planes on the local route (2026-11-13)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` (rule 7c-0b) | The section asked on a plane the source DEFINED earlier under a name ("Xác định / Dựng / Tìm / Vẽ thiết diện … (cắt\|tạo) bởi \| với (mặt phẳng) (P)"); only a name already bound to a defined plane is read | `backend/tests/geometry/test_plane_constraint_sections.py` |
| `backend/app/ai/local_geometry_parser.py` (rule 6c, `pday`) | "song song với (mặt phẳng / mặt) đáy" = the declared base of the primary solid | same |
| `backend/app/ai/local_geometry_parser.py` (rule 6d-0) · `backend/app/simulation/geometry_functions/registry.py` (`_MAT_TEN_DIEM_RE`, `_mat_ten_diem`, `_CAT_BOI_TEN`, `_CUM_DUNG_THIET_DIEN_TEN`) | A named plane through a line and a point, or through two lines with exactly one common label, is the three-point plane of those labels; the Source Gate reads that definition in the call's own quotes and the section request on its name (closed grammar; four labels or "song song" lines never read) | same (hand-computed vertices, gate grammar, refusals) |
| `backend/app/simulation/geometry_functions/engine.py` (`kiem_mat_cat`) | Coincident planes in an intersection-line question refuse with `CONTAINED_INFINITE_INTERSECTION`; distinct parallel planes keep `PARALLEL_PLANES` | same (`test_coincident_planes_are_not_called_parallel`) |
| `docs/evaluation/geometry/runs/independent-geometry-plane-constraints/tools/` | Preregistration, development probes, independent plane checks and mutations, region / diagram evaluation, browser E2E, acceptance, locked holdout evaluation | run report and receipts |

## Verified section, intersection and dihedral on the local route (2026-11-13)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/semantic_program/quantity_annotations.py` (`GOC_MIEN`, `_khong_tu`, `_goc_dung`) | Every angle construction draws the asked non-oriented angle in [0°, 90°]: when the rays open an obtuse angle the second ray is replaced by its opposite (same line / same plane), and the construction is certified by the SIGNED cosine (≥ 0) together with cos²; `angle_domain` declares the domain | `backend/tests/geometry/test_angle_construction_domain.py` (60°/120° pair, plane order, renaming, parallel/coincident planes) |
| `backend/app/simulation/semantic_program/quantity_annotations.py` (`gan_duong_cao`, `_dung_duong_cao`, `ALTITUDE_CONSTRUCTION_SCHEMA`) | `altitude-construction/1` on a pyramid volume whose altitude the scene does not draw: foot = exact orthogonal projection of the apex on the base plane; when the foot lies on a base edge line and that lateral face is ⟂ the base (checked exactly), the face, edge and whether the foot is inside the edge segment are recorded | `backend/tests/geometry/test_section_intersection_local.py` (altitude cases) |
| `backend/app/simulation/geometry_functions/typed_fact_next.py` (`SimulationGoalSpecV2`, `KIND_ALLOWED_FIELDS_V2["simulation_goal_v2"]`) · `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` | `/2`-only additive goal `construct_intersection_line` (two planes of three labels each, `target_planes`); the bridge maps it to the planner's existing `intersection_line` question. The `/1` snapshot and the provider framing are unchanged | same test file (intersection cases) |
| `backend/app/ai/local_geometry_parser.py` (rules 7c-0, 7c-1) | "Xác định / Dựng / Tìm / Vẽ thiết diện … (cắt\|tạo) bởi (mặt phẳng) (MAB)" → `constrained` section with `contains_points`; "Tìm / Xác định / Dựng giao tuyến (của) (hai mặt phẳng) (SAB) và (SCD)", "Gọi d là giao tuyến của …" → `construct_intersection_line`. A section plane stated inside a question sentence is left unparsed (goal-as-premise guard) | same test file (independent section oracle, counterexamples) |
| `frontend/src/simulations/domains/geometry/scene3d-angle-construction.ts` (`altitudeConstructionsAt`, non-obtuse check) · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/simulations/domains/geometry/scene3d-chart.ts` · `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`AltitudeConstruction`) | Renderer refuses angle rays that open an obtuse angle or a construction without `angle_domain`; draws a re-checked altitude (dashed leg, right-angle mark, base-edge extension) from the volume's conclusion step | `frontend/src/simulations/domains/geometry/scene3d-angle-construction.test.ts` |
| `docs/evaluation/geometry/runs/verified-section-intersection-dihedral-local/tools/` | Fixture regeneration, dihedral audit, section/intersection/altitude verification and mutation checks, browser E2E, acceptance, regression wrapper | run report and receipts |

## Semantic-to-Scene3D verified simulation (2026-11-13)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/semantic_program/quantity_annotations.py` (`gan_dung_goc`, `_dung_goc`, `_goc_duong_mat`, `_goc_hai_duong`, `_goc_hai_mat`, `ANGLE_CONSTRUCTION_SCHEMA`) | `angle-construction/1` on every served angle measure ≠ 90°: line–plane (line ∩ plane, orthogonal projection foot of a point of the line, angle between line and projection), intersecting lines (vertex at the intersection), skew lines (a named segment through a point of the first line parallel to the second, else that point + direction), plane–plane (two rays ⟂ the common line at one point). Composed only from existing kernel constructions; emitted only when the drawn angle's cos² equals the measured value exactly in the frame metric. Right-angle witnesses are no longer relabelled as segment lengths (`_bam_doan_da_dung` is distance-only) | `backend/tests/geometry/test_angle_construction.py` (independent Gram recomputation, renaming/scaling metamorphic, fail-closed), `backend/tests/test_cache_angle_construction_invalidation.py` |
| `backend/app/simulation/semantic_program/scene3d.py` (`_TRUONG["quantity"]`) | Carries `angle_construction` into the envelope | same |
| `backend/app/ai/local_geometry_parser.py` (rules 5f-bis, 5f-ter, lateral equilateral face, `_resolve_late_regular_polygon_dimension`) | Local grammar for existing typed facts: projection image named in place by a descriptor ("… trùng với trọng tâm G của tam giác ABC", "… là trung điểm H của cạnh AB" → centroid/midpoint + orthogonal_projection); lateral face ⟂ base ("nằm trong mặt phẳng vuông góc với mặt phẳng đáy", "(SAB) ⊥ (ABCD)") and an equilateral lateral face; a regular base polygon whose side/diagonal is a later length of its own vertices. Unnamed descriptors, non-base planes, negations and foreign faces stay unparsed | `backend/tests/geometry/test_scene_semantic_rules.py` |
| `frontend/src/simulations/domains/geometry/scene3d-angle-construction.ts` (`angleConstructionShape`, `angleConstructionsAt`, `angleArcPoints`, `SAI_SO_DUNG_GOC`) | Pure, no three: re-checks the backend construction fail-closed in world coordinates (perpendicular foot, parallel helper, rays ⟂ common line), shows it from the quantity's conclusion step once its named points are present, and interpolates the presentation arc between the two arms. No value, no new point | `frontend/src/simulations/domains/geometry/scene3d-angle-construction.test.ts` (real envelopes in `scene3d-angle-construction-fixtures.json`), purity guard in `scene3d.test.tsx` |
| `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (`vatDungGoc`, `__geo3d_angle_construction_ids`) · `frontend/src/simulations/domains/geometry/scene3d-chart.ts` · `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`AngleConstruction`) | Draws the construction (dashed arms unless already drawn, arc, perpendicular leg, right-angle marks) in the witness layer, non-pickable, no label; T·p maps every construction coordinate | same |

## Local semantic coverage, Source Gate and reliability (2026-11-13)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` (`_solid_dimension_items`, `_DIM_FIRST_RE`, `_DIM_NEXT_RE`, `_BARE_SEGMENT_EQUALITY_RE`, clause `notes`) | Regular pyramid / right or regular prism dimension lists (`cạnh đáy …, cạnh bên …` either order, optional `độ dài`), each later item quoted on its own; bare `SA = AB (= …)` equalities as `equal_length` (degenerate/repeated/scaled rejected); volume goals `thể tích (V) (của)` and bare `lăng trụ`; `vuông (cân) ở X`; every 7k guard records why a clause stayed unparsed in the coverage report | `backend/tests/geometry/test_local_semantic_coverage.py` |
| `backend/app/simulation/geometry_functions/registry.py` (`_HOI_CUOI_DE`, `_DUOI_BANG`) | Source Gate: `… theo a bằng` ends a question; a value closes at `biết` or a capitalised new clause. Neither admits an unread premise or an unasked quantity | same test file (`test_theo_a_tail_*`, `test_value_boundary_*`) |
| `backend/app/ingestion/unified_input.py` (`_process_normalized_visual_page`) | Region detection, header count and local OCR run through `run_in_threadpool`, so a slow OCR no longer blocks the event loop while a request session holds the SQLite write lock | `backend/tests/test_input_prepare_concurrency.py::test_prepare_keeps_the_event_loop_free_while_local_ocr_runs` |
| `frontend/src/components/photo-problem-flow.ts` (`extendSpanTarget`, actions `extend-span` / `restore-span`) · `frontend/src/components/PhotoProblemPanel.tsx` · `frontend/src/components/ProblemInput.tsx` | Join a flagged OCR span with the next word (1–3 spaces, no prose, no sentence end; flagged spans inside are absorbed) and split it back; both clear every confirmation | `frontend/src/components/photo-span-review.test.tsx` |
| `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`COS2_DO_DAC_BIET`, `soDoGocDacBiet`) · `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` | A requested angle served as a special cos² (1, 3/4, 1/2, 1/4, 0) is labelled in degrees with the exact cos² kept; one table shared by both modules. Not visible in the shipped workspace, which hides final answers | `frontend/src/components/hybrid-preview-contract.test.tsx` |
| `docs/evaluation/geometry/runs/local-semantic-source-gate-reliability/tools/` | Layered 17-case trace, text/image before-after, SQLite concurrency ladder, OCR hold audit, pre-registered fresh external sample, parser latency A/B, real-browser span check, regression wrapper, receipt writer. Reuses earlier harnesses; no second parser, OCR or solver | Run report, `run.json`, regression receipts |

## Controlled-vision real-image validation (2026-11-12)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ingestion/ocr_reconcile.py` (`_trim_neighbour_bleed`, `_slot_text`) | Reread readings of a disputed slot drop one whitespace-separated leading/trailing word equal to the adjacent slot's primary reading (padded crop caught the neighbour glyph); glued tokens are never trimmed | `backend/tests/test_image_first_local_ocr.py` (`test_reread_crop_bleeding_*`, `test_reread_reading_without_whitespace_is_not_trimmed`) |
| `docs/evaluation/geometry/runs/controlled-vision-real-image-validation/tools/` | Run-scoped corpus acquisition/freeze, agent transcriptions, publication-finding classification, verified-text solver diagnostic, OCR/API/browser evaluation, performance ladder and Vision authorisation status. Reuses the previous run's harness and runner; no second OCR, Vision or solver implementation. | Run report, `run.json`, canonical regression receipts |

## Real-image OCR comparative acceptance (2026-11-11)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ingestion/local_ocr.py` | EOF-aware JSON-lines worker transport, object-response validation, process reaping/pipe closure, interpreter exit cleanup | `backend/tests/test_local_ocr_worker_lifecycle.py` |
| `backend/app/ai/adaptive_input_router.py` | Worded-dimension descriptor/value comparison using the existing lexer; ignores exam headers and coefficient whitespace, retains side/height binding | `backend/tests/test_image_first_local_ocr.py` |
| `backend/app/main.py` | `input_prepare` waits for the synchronous session gate in the existing thread pool so SQLite transaction cleanup can run on the event loop | `backend/tests/test_input_prepare_concurrency.py` |
| `frontend/src/components/photo-problem-flow.ts` · `frontend/src/components/PhotoProblemPanel.tsx` | Python Unicode-codepoint spans applied correctly in JS; further edits clear confirmation; plain reviewed label | `frontend/src/components/photo-span-review.test.tsx` · `frontend/src/components/ui-hygiene.test.ts` |
| `docs/evaluation/geometry/runs/real-image-ocr-vision-comparative-acceptance/tools/` | Run-scoped acquisition, metric reconciliation, OCR/API/browser evaluation, complete process-tree RSS, cold/warm/stage measurements and authorization preflight. No second product OCR/solver implementation. | Run report, `run.json`, `review.md`, canonical regression receipts |

## Image-First OCR & Verified Image-to-3D (run `image-first-ocr-verified-geometry`, 2026-11-10)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ingestion/local_ocr_worker.py` · `backend/app/ingestion/local_ocr.py` | On-demand sidecar OCR worker subprocess (`+0.0 MB` backend RSS delta when unused, JSON-lines stdin/stdout protocol, 32-entry SHA-256 LRU cache): runs `tesseract 5.5.3 vie` (with automatic 2× Otsu binarization retry when primary pass returns `0` lines) + `RapidOCR PP-OCRv6 det_small/rec_small` (`op="ocr"`) and targeted crop re-reading (`op="reread"`) via `rapidocr_latin_rec` (`en_PP-OCRv5_mobile_rec`) and `tesseract_eng_line` (`PSM 7` at thresholds `None, 170, 135`) | `backend/tests/test_image_first_local_ocr.py`, `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/ocr_resource_performance.json` |
| `backend/app/ingestion/ocr_lexicon.py` · `backend/app/ingestion/ocr_reconcile.py` · `backend/app/ingestion/local_ocr_route.py` | Layout-aware dual-OCR reconciler (`layout-aware-ocr-reconcile/1`, `local-ocr-route/1`, `used_ground_truth = False`): grammar-derived Vietnamese lexicon (`533` unigrams, `2,662` bigrams), horizontal math fragment merge (`S.` + `ABCD` -> `S.ABCD`, `60` + `°` -> `60°`, `A` + `'` -> `A'`), vertical fraction stack detection (`FRACTION_STRUCTURE_SUSPECTED`), choice-band grouping, `figure_bboxes` token separation + 6-state diagram dependency classification, cross-family math agreement (`min_agreeing_families = 2`), `prime_drop_conflict` + `prime_probe_slots`, and Base64 JPEG span crop generator (`review_items`) | `backend/tests/test_image_first_local_ocr.py`, `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/dual_ocr_reconciliation_receipt.json`, `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/printed_ocr_before_after.json` |
| `backend/app/ingestion/region_detector.py` · `backend/app/ingestion/unified_input.py` · `backend/app/ai/local_geometry_parser.py` | `prepared_figure_bboxes()` projection into cropped coordinate space, `split_text_into_multi_problem_candidates` (`Câu <n>:` / `Bài <n>:` header cross-check), local-OCR-first short-circuit in `prepare_unified_input` (`status="ready"` when `extraction_verified=True`; `status="needs_confirmation"` with span-level `review_items` when `not low_quality`; Vision fallback only when `low_quality=True`), exam difficulty tag `(VD)/(VDC)/(TH)/(NB)` and `ΔABC` normalization, unmeasured cube base regularity, and `và` midpoint list separator | `backend/tests/test_image_first_local_ocr.py`, `backend/tests/geometry/test_local_geometry_parser.py`, `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/region_aware_ocr_receipt.json` |
| `frontend/src/components/PhotoProblemPanel.tsx` · `frontend/src/components/photo-problem-flow.ts` · `frontend/src/components/ProblemInput.tsx` · `frontend/src/llm/client.ts` · `frontend/src/styles/global.css` | Span-level student confirmation UI (`#photo-span-review`): renders cropped source image previews (`.photo-span-crop`), 1-click alternative chips (`.photo-span-alt`), inline span input (`.photo-span-input`) splicing edits into `draftText` by `(span_start, span_end)` while shifting subsequent span offsets (`edit-span`, `confirm-span`), 1-click `.photo-span-ok` confirmation, and hard `assistBlocker` keeping `#btn-confirm-extracted-build` disabled until all blocking spans are reviewed | `frontend/src/components/photo-span-review.test.tsx`, `frontend/src/components/photo-problem-panel.test.tsx`, `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/frontend_browser_e2e.json` |
| `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/tools/evaluate_image_first_ocr.py` · `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/tools/generate_all_receipts.py` · `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/tools/new_external_catalog.py` · `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/tools/e2e_browser_image_first.mjs` | Real-image OCR & student-confirmation evaluator on `External16` (`17` instances) and `New External` (`12` unseen MIT `anvo25/vmmu` images), 20-receipt generator (`ALLOW_LIVE_AI=0`), and 6-scenario headless Chromium E2E acceptance runner | `docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/ALGOSIM_IMAGE_FIRST_OCR_VERIFIED_GEOMETRY_REPORT.md` |

## Formal Correctness Hardening, Hybrid Gap Closure & Real-World Acceptance (run `formal-correctness-real-world-acceptance`, 2026-11-10)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/height_invariance.py` · `backend/app/simulation/geometry_functions/engine.py` | Formal symbolic height-invariance certification (`height-invariance-certificate/2`, `CERTIFICATION_MODE = "EXACT_SYMBOLIC_POLYNOMIAL_IDENTITY"`): exact univariate polynomial algebra over $\mathbb{Q}[t]$ ($t = h^2 > 0$), 8 machine-checked proof obligations (`PO_SINGLE_FREE_HEIGHT_ORTHOGONAL_CHART`, `PO_AFFINE_COORDINATES_T_INDEPENDENT`, `PO_SECTION_TOPOLOGY_INVARIANT`, `PO_VALID_DOMAIN_ALL_POSITIVE_T`, `PO_POLYNOMIAL_DEGREE_BOUNDED`, `PO_DENOMINATOR_POSITIVE_ON_DOMAIN`, `PO_EXACT_POLYNOMIAL_IDENTITY`, `PO_INTERPRETER_CROSS_CHECK`), affine construction DAG inspection (`midpoint`, `divide_segment`, `centroid`, `line_intersection`, `line_plane_intersection`, `plane_parallel_two_lines`, `plane_section`), and standalone zero-engine `verify_height_invariance_certificate(cert)` | `backend/tests/geometry/test_height_invariance_formal_certification.py`, `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/height_invariance_formal_proof_audit.json`, `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/height_invariance_certificate_verification.json` |
| `backend/app/simulation/geometry_functions/output_policy.py` · `backend/app/simulation/geometry_functions/registry.py` · `backend/app/ai/adapter4_route.py` | Source-grounded semantic & output policy layer (`output-policy/1`): `Exact Answer -> Requested Unit -> Requested Formatting -> Rounded Display` (`apply_output_policy_to_goal`, `verify_rounded_decimal_against_exact_radical` using 100% `math.isqrt` integer arithmetic with zero `float`, `exact_cos2_to_degrees` via Niven's Theorem for `{0°, 30°, 45°, 60°, 90°}` with fail-closed `EXACT_DOMAIN_EXCEEDED` on non-special angles), plus Source Gate grounding for circumflex single-letter vertex angles (`Â = 60°`), regular-prism `chiều cao bằng a`, noun-phrase/MC-stem goals, and `face_area` (`polygon_area`) premises | `backend/tests/geometry/test_semantic_and_output_policy_closure.py`, `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/source_gate_semantic_closure.json`, `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/output_policy_exact_rounding.json` |
| `backend/app/simulation/geometry_functions/typed_fact_next.py` · `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` · `backend/app/simulation/geometry_functions/planner.py` · `backend/app/simulation/geometry_functions/registry.py` · `backend/app/simulation/geometry_functions/engine.py` · `backend/app/ai/local_geometry_parser.py` | Reusable geometry gap closure (`Gate C`, `0` per-problem handlers, preserving frozen Gemini declaration SHA `5ceb0f99…` and `TypedFact` schema SHA `aa9d93ee…`): `plane_parallel_two_lines`, `ask_length_ratio`, `ask_area_ratio`, `trapezoid_base_ratio`, `polygon_area` (`face_area`), and inverse lateral-diagonal-to-vertical-face angle base altitude deduction (`ext04 -> "1/2"`, `ext05 -> "6/5"`, `ext06 -> {"q1": "a³√15/4", "q2": "a√15/5"}`, `ext07 -> "4,7"` [exact `15√93/31`], `ext11 -> "30°"` [exact `cos²=3/4`], `ext12 -> "2√3"`; `External17` solved `6/17 -> 12/17`, `12/12` in-scope polyhedral) | `backend/tests/geometry/test_reusable_ratio_and_inverse_angle_geometry.py`, `backend/tests/geometry/test_verified_image_to_3d_pipeline.py`, `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/external17_before_after.json` |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` · `frontend/src/simulations/domains/geometry/scene3d-model.ts` · `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` | Preserves and renders `exact_symbolic` (`ex.output_policy?.exact_answer`) alongside rounded/degree `symbolic` answers in `HybridAnswerView`, `MucPhanTichToan` (`exactValueDisplay`), and `[data-analysis-exact]` in «Phân tích toán học» | `frontend/src/components/adapter4-consumer.test.tsx`, `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/scene3d_browser_acceptance.json` |
| `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/tools/evaluate_formal_correctness_acceptance.py` · `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/tools/e2e_browser_acceptance.mjs` | Master offline 20-receipt generator (`ALLOW_LIVE_AI=0`, `0` live Gemini calls) and Playwright headless Chrome E2E (`22/22` at `100%` and `110%` zoom + image upload/edit re-solve) | `docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/ALGOSIM_FORMAL_CORRECTNESS_REAL_WORLD_ACCEPTANCE_REPORT.md` |

## Real-World End-to-End Reliability & Hybrid Gap Closure (run `real-world-end-to-end-reliability`, 2026-11-10)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` · `backend/app/ai/adapter4_route.py` | Height-invariance certification (`_thu_chieu_cao_bat_bien`, `_HOI_BAT_BIEN_CHIEU_CAO`, `_MAU_H2_BAT_BIEN`): after `MISSING_DIMENSION` on an unstated pyramid/prism height, whitelisted vertex-only metric goals are re-solved at 5 exact h² samples; identical answers ⇒ served with `route_d.scene_configuration {unique:false, kind:HEIGHT_INVARIANT_ILLUSTRATIVE, invariance_certificate}`, otherwise refusal stands | `backend/tests/geometry/test_real_world_end_to_end_reliability.py`, `backend/tests/geometry/test_verified_image_to_3d_pipeline.py`, `backend/tests/test_hybrid_preview_contract.py` |
| `backend/app/ai/local_geometry_parser.py` | Stage 5b-3 part-to-part ratio point (`E thuộc cạnh SC sao cho SE = 3EC` → `point_divides_segment` k/(k+1)) with guarded Stage 7k `=` span | `backend/tests/geometry/test_real_world_end_to_end_reliability.py` |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/components/photo-problem-flow.ts` · `frontend/src/components/ProblemInput.tsx` | `HybridSceneConfiguration` validation + `cauCauHinhMinhHoa` learner note (`#stage-illustrative-note`); `analyzeErrorMessage` for analyze-stage failures (no photo copy on text 503) | `frontend/src/components/illustrative-scene-label.test.tsx`, `frontend/src/components/analyze-error-message.test.ts` |
| `docs/evaluation/geometry/runs/real-world-end-to-end-reliability/tools/evaluate_real_world_reliability.py` · `docs/evaluation/geometry/runs/real-world-end-to-end-reliability/tools/e2e_browser_acceptance.mjs` | Offline 17-receipt generator (External17 diagnostics, root causes with canonical replays, oracle, before/after 4/17 → 6/17) and real headless-Chrome E2E against the production build proxied to a local backend | `docs/evaluation/geometry/runs/real-world-end-to-end-reliability/ALGOSIM_REAL_WORLD_END_TO_END_RELIABILITY_REPORT.md` |

## Unified Geometry Capability Expansion & Verified Image-to-3D (run `unified-angle-geometry-verified-image-to-3d`, 2026-11-10)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/typed_fact_next.py` · `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` · `backend/app/simulation/geometry_functions/planner.py` · `backend/app/simulation/geometry_functions/registry.py` · `backend/app/simulation/geometry_functions/engine.py` | Composable Exact Angle-Premise & Dihedral Geometry (`Gate B`: `line_plane_angle` forward/inverse height & projection deduction + equal-angle circumcenter foot, unoriented `plane_plane_angle` `[0°, 90°]`, oriented half-plane `dihedral_angle` `[P, edge, Q]` in `(0°, 180°)` verifying exact `cos²` and sign of `<r_P, r_Q>`, `line_line_angle`, `vertex_angle`, and fail-closed `UNDERDETERMINED_POINT` / `AMBIGUOUS_FACT` / `INCONSISTENT_FACTS` / `EXACT_DOMAIN_EXCEEDED`) + Reusable Base Geometry `CURRICULUM-FAMILY-1` & `CURRICULUM-FAMILY-2` (`Gate C`: planner-only `parallelogram`, `rhombus`, `trapezoid`, `isosceles_trapezoid` with `provider_offered=False` preserving frozen schema SHA `aa9d93eeac…`, named triangle altitude grounding in `_gia_tri_la_phep_bang`, SAS Law of Cosines in rational Gram `ℚ`, and strict `MISSING_DIMENSION` on bare `hình thoi` without `60°` assumption) | `backend/tests/geometry/test_angle_premise_and_dihedral_geometry.py`, `backend/tests/geometry/test_reusable_base_geometry_families.py`, `docs/evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/schema-census-extension.json` |
| `backend/app/ai/local_geometry_parser.py` · `backend/app/ai/adaptive_input_router.py` | Vietnamese grammar rules for angle premises, oriented `[P, edge, Q]` vs bare ambiguous dihedral angles, right/isosceles/parallel-base trapezoids, isosceles triangles & triangle altitudes, rhombuses (with unnamed-angle `AMBIGUOUS_FACT` guard), parallelograms, and SAS triangles; plus `Gate D` (`Verified Image-to-Geometry Pipeline`) hardening in `verify_ocr_input_fidelity`, `reconcile_dual_ocr_texts`, `route_image_or_prepare_outcome`, and `evaluate_local_ocr_gate` (`has_diagram`/`has_figure` & `is_handwritten` propagation blocking dual-OCR bypass on mixed-diagram/handwritten inputs, `(0°, 180°)` degree bounds catching `600°`, VMMU diagram phrases `như hình bên`/`tham khảo hình bên`/`ghi trên hình`, and shared OCR symbol corruption guards `aV7`, `S,ABCD`, `ABC-ABC`, `S.A8CD`, `48C`, `2/2/2/2`, stacked fraction bars) | `backend/tests/geometry/test_verified_image_to_3d_pipeline.py`, `backend/tests/geometry/test_correctness_ocr_performance.py`, `backend/tests/geometry/test_hybrid_ask_operand_binding.py` |
| `docs/evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/tools/evaluate_unified_geometry_image_to_3d.py` | Offline evaluation & 16-receipt generator (`ALLOW_LIVE_AI=0`, `0` live Gemini calls) verifying baseline preservation, angle/dihedral capabilities, `CURRICULUM-FAMILY-1` & `CURRICULUM-FAMILY-2`, planner composition (`0` problem-specific handlers), pure-stdlib `Fraction` independent oracle, 12-point `Scene3D` parity, 38-image external pipeline (`ORACLE_TEXT_DOWNSTREAM_REPLAY` promoted `2/17 -> 4/17`), 8-layer contamination readiness (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`), and host/single-thread/Chrome `Scene3D` performance (`NO_RUST_NEEDED`) | `docs/evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/ALGOSIM_UNIFIED_GEOMETRY_IMAGE_TO_3D_REPORT.md` |

## Real-World Geometry Data Acquisition, Handwritten OCR & Evidence Reconciliation (run `real-world-printed-handwriting-acquisition`, 2026-11-10)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ingestion/region_detector.py` | External exam photo boundary & multi-problem candidate hardening: `_page_trim_cuts_dark_ink` (rejecting aggressive dark-border trims that cut top/bottom prose lines on gray paper), `_sandwich_prose_merge` (merging prose blocks above and below embedded figures/horizontal rules, closing `Bug R1` `1/38 -> 0/38` premise truncations), and `_filter_multi_problem_candidates` (preventing figure labels, header badges, and bottom MC answer bands from triggering false multi-problem splits, closing `Bug R2` `5/15 -> 0/15` while preserving `hd_q_7509702.jpg` `candidates = 2`) | `backend/tests/geometry/test_real_world_printed_handwriting.py`, `docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/region_detection_external_receipt.json` |
| `backend/app/ai/local_geometry_parser.py` · `backend/app/simulation/geometry_functions/registry.py` · `backend/app/ai/adaptive_input_router.py` | External Vietnamese exam phrasing & Source Gate grounding: comma-clause solid introductions (`, có đáy`), semicolon premise separators (`;`), `tất cả các cạnh bằng`, `cạnh bên bằng` on right/regular prisms, anaphoric `Thể tích (của) khối ... đã cho bằng` goals, `Cho`-introduced root `chóp đều` / `lăng trụ đều` base regularity in `_co_doi_tuong_hinh` (preserving `Xét` derived-solid refusals in `test_composite_geometry.py`), and newline MC option stripping after `)` stems in `_TRAILING_MC_OPTIONS_RE` | `backend/tests/geometry/test_real_world_printed_handwriting.py`, `backend/tests/geometry/test_composite_geometry.py`, `docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/image_to_geometry_end_to_end_receipt.json` |
| `docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/tools/corpus_catalog.py` · `docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/tools/ocr_scoring_helpers.py` · `docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/tools/evaluate_real_world_printed_handwriting.py` | Provenance catalog (`38` external printed/handwritten/diagram images across `5` audited sources), CER/WER/math-token scorer + 64-bit Windows RSS helper, and offline evaluation runner (`ALLOW_LIVE_AI=0`) generating all 13 JSON receipts (`external_image_source_inventory.json` through `performance_impact_receipt.json` and `run.json`) | `backend/tests/geometry/test_real_world_printed_handwriting.py`, `docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/ALGOSIM_REAL_WORLD_PRINTED_HANDWRITING_REPORT.md` |

## Independent H-1, Real-World Vision & Low-End Acceptance (run `independent-h1-real-world-acceptance`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` | Curriculum Vietnamese phrasing generalizations: `1e` optional `có` in `Cho hình lập phương ABCD.A'B'C'D' cạnh 2`, `3a` optional `với nhau` in `OA, OB, OC đôi một vuông góc với nhau`, `5g` (`intersect_line_plane`: `Gọi I là giao điểm của AC' và mặt phẳng (A'BD)`) and `5h` (`intersect_line_line`: `Gọi O là giao điểm của AC và BD`) named point premises (solving `s05_dau_tieng_viet` `{"q1": "5√2/3"}` with `0` AI calls), and `7f`/`7h` compound diagonal + volume goals (`Tính độ dài đường chéo AC' và thể tích khối hộp`) | `backend/tests/geometry/test_independent_h1_real_world_acceptance.py`, `docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/h1_geometry_evaluation_receipt.json`, `docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/ocr_fidelity_real_world_receipt.json` |
| `backend/app/ai/adaptive_input_router.py` | `route_text_input` `Case D` missing-data refusal routing (`insufficient_specification` / `MISSING_DIMENSION` with `previous_vision_calls == 0` -> `chosen_route = "LOCAL_AMBIGUOUS_CLARIFICATION"`), zero-ground-truth `reconcile_dual_ocr_texts(primary_vi_ocr_text, secondary_math_ocr_text, *, is_degraded_image=False)` (`used_ground_truth = False`, strict line/header alignment, 100% cross-engine math-token agreement, prism top-face prime repair only on clean images when secondary OCR has exact `ABCD.A'B'C'D'`), and 13-class math symbol error guards in `verify_ocr_input_fidelity` and `compare_ocr_and_vision_facts` | `backend/tests/geometry/test_independent_h1_real_world_acceptance.py`, `docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/ocr_fidelity_real_world_receipt.json`, `docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/adaptive_routing_acceptance_receipt.json` |
| `backend/scripts/score_independent_holdout_equivalence.py` · `docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/tools/run_independent_acceptance_evaluation.py` | 8-layer H-1 anti-contamination scanner (`scan_eight_layer_contamination`, adding Layer 7 `intermediate_construction_sequence` and Layer 8 `solution_or_expected_answer_leakage`) + 13-field case metadata validator (`validate_h1_case_13_fields`) and offline acceptance evaluation runner (`ALLOW_LIVE_AI=0`) generating all 9 receipts and `run.json` | `backend/tests/geometry/test_independent_h1_real_world_acceptance.py`, `docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/ALGOSIM_INDEPENDENT_ACCEPTANCE_REPORT.md` |

## Correctness Hardening, Local OCR & Low-End Performance Optimization (run `correctness-ocr-performance-optimization`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` | Strict `_VAL` numeric token lookahead (preventing decimal comma `3,5a` and OCR-corrupted radical `2V3` truncation), `7f` volume solid-notation check (closing `s02_phay_can_phan_so` `ABC.A'E'C`), Stage `7k` intra-sentence sub-clause coverage guard (`12/12` mutation probes `P01`–`P12` fail-closed), and bounded deep-copy LRU cache (`_PARSER_CACHE`, `MAX_PARSER_CACHE_SIZE = 256`, `clear_local_geometry_parser_cache`, `get_local_geometry_parser_cache_stats`, `353.3x` warm parse speedup `13.286 -> 0.038 ms`) | `backend/tests/geometry/test_correctness_ocr_performance.py`, `docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/local_parser_integrity_receipt.json`, `docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/low_end_performance_receipt.json` |
| `backend/app/ai/adaptive_input_router.py` | `extract_structured_math_tokens` (12 math symbol categories), 6-criteria `verify_ocr_input_fidelity` (`vertex_and_solid_consistency`, `dimension_and_number_fidelity`, `geometric_relation_syntax`, `goal_sentence_completeness`, `source_span_coverage`, `diagram_dependency_and_cross_engine`), `compare_ocr_and_vision_facts` (`NUMERIC_ASSIGNMENT_CONFLICT`, `PRIME_OR_PLANE_LABEL_CONFLICT`, `SOLID_NOTATION_CONFLICT`), and `ChosenRoute` cases `LOCAL_OCR_VERIFIED_ZERO_AI` (`Case A`), `VISION_THEN_LOCAL_DETERMINISTIC` (`Case B`), `VISION_THEN_AI_FALLBACK` (`Case C`), `LOCAL_AMBIGUOUS_CLARIFICATION` (`Case D`), and `VISION_NEEDS_CONFIRMATION` | `backend/tests/geometry/test_correctness_ocr_performance.py`, `docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/adaptive_vision_fallback_receipt.json` |
| `docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/tools/run_correctness_ocr_performance_audit.py` | Offline audit runner (`ALLOW_LIVE_AI=0`) generating all 7 Gate A–D receipts (`mathematical_oracle_audit_receipt.json`, `local_parser_integrity_receipt.json`, `image_region_detection_receipt.json`, `local_ocr_pretrained_comparison_receipt.json`, `adaptive_vision_fallback_receipt.json`, `low_end_performance_receipt.json`, `rust_feasibility_receipt.json`) and `run.json` | `docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/ALGOSIM_CORRECTNESS_OCR_PERFORMANCE_REPORT.md` |

## Local-First Geometry Understanding & Verified AI Fallback (run `local-first-geometry-understanding`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ai/local_geometry_parser.py` | 8-stage deterministic Vietnamese 3D geometry parser (`local-geometry-parser/1`): `normalize_problem_text`, `tokenize_geometry_text`, `split_into_clauses`, compositional grammar parser into `TypedFactNextPayloadV2` (`typed-fact-next/2`), `SourceCoverageReport` clause-span coverage check (`LOCAL_PARSE_PARTIAL` on any unparsed geometry clause), and `bridge_v2` + `registry.kiem_nguon` + `planner.lap_ke_hoach` verification (`139/139 = 100.0%` supported positive solved with `0` AI calls across `196` cases, `0` `WRONG_SERVED`, `0` `FALSE_REFUSAL`) | `backend/tests/geometry/test_local_geometry_parser.py`, `docs/evaluation/geometry/runs/local-first-geometry-understanding/local_parser_benchmark_receipt.json` |
| `backend/app/ai/adaptive_input_router.py` · `backend/app/ai/hybrid_offline.py` · `backend/app/main.py` · `backend/app/ingestion/unified_input.py` | Adaptive Input Router (`adaptive-input-router/1`, `LOCAL_OCR_PRODUCTION_STATUS = "LOCAL_OCR_DIAGNOSTIC_ONLY"`): `route_text_input` (`T1` zero-AI local path with verified fallback), `route_image_or_prepare_outcome` (`I1` single Vision call + local parser eliminating the 2nd `TypedFactNext` call; `0` AI calls on `user_edited_text`), `evaluate_local_ocr_gate` (`I2` cross-engine math token + local parser gate), `HYBRID_ROUTE_MODE = "local-first"` / `HYBRID_LOCAL_FIRST = 1` in `POST /api/analyze`, and `provenance["local_geometry_parse"]` in `POST /api/input/prepare` | `backend/tests/geometry/test_adaptive_input_router.py`, `docs/evaluation/geometry/runs/local-first-geometry-understanding/comparative_routes_t0_t1_i0_i1_i2_receipt.json` |
| `backend/app/simulation/geometry_functions/engine.py` | `MULTI_SOLUTION_POLICY = "EXHAUSTIVE_HALF_SPACE_SIGN_ENUMERATION"` (`MAX_INDEPENDENT_SIGN_BRANCHES = 16`): registers trilateration apices (`_dinh_tu_ba_canh_ben`) in `off_base_anchors` even without an explicit `altitude` fact, respects `flipped_apices`, and enumerates all $2^{m-1}-1$ non-empty relative sign combinations (`_non_empty_anchor_flips`) across independent off-base apices | `backend/tests/geometry/test_hybrid_reasoning_generalization.py`, `docs/evaluation/geometry/runs/local-first-geometry-understanding/phase0_reconciliation_verification_receipt.json` |
| `docs/evaluation/geometry/runs/local-first-geometry-understanding/tools/evaluate_local_first_understanding.py` | Offline evaluation runner (`ALLOW_LIVE_AI=0`) generating `phase0_reconciliation_verification_receipt.json`, `local_parser_benchmark_receipt.json`, and `comparative_routes_t0_t1_i0_i1_i2_receipt.json` | `docs/evaluation/geometry/runs/local-first-geometry-understanding/ALGOSIM_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_REPORT.md` |

## Release Stabilization, Evidence Integrity & Independent Validation Readiness (run `release-stabilization-validation-readiness`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` | Multi-anchor off-base height sign combination enumeration (`_Dung.off_base_anchors`, `MAX_SECONDARY_HEIGHT_ANCHORS = 4`, `_non_empty_anchor_flips` in `dung_tu_loi_goi`): fixes `off_base_anchors[0]` at `+z` modulo global reflection $R_z$ and checks all $2^{m-1}-1$ relative sign combinations for secondary anchors (`AMBIGUOUS_FACT` fail-closed when mirror-sensitive goals diverge; unique consistent combination served when disambiguated by inter-apex distances) | `backend/tests/geometry/test_hybrid_reasoning_generalization.py`, `docs/evaluation/geometry/runs/release-stabilization-validation-readiness/correctness_hardening_receipt.json` |
| `backend/app/ingestion/region_detector.py` · `backend/app/ingestion/unified_input.py` | `_has_faint_ink_outside_bbox` guard in `crop_holds_all_content` (detecting faint secondary lines outside `chosen.bbox` even when `area_ratio >= 0.35`) and `fallback_disagreement` guard in `unified_input.py` (preserving readable crop text when full-image retry is rejected and forcing `status = "needs_confirmation"` when crop and full-image equality assignments conflict) | `backend/tests/test_image_crop_retry_dedup.py`, `docs/evaluation/geometry/runs/release-stabilization-validation-readiness/correctness_hardening_receipt.json` |
| `backend/scripts/score_independent_holdout_equivalence.py` · `docs/evaluation/geometry/runs/release-stabilization-validation-readiness/tools/reconcile_and_verify_readiness.py` | 6-layer H-1 anti-contamination scanner (`scan_six_layer_contamination`: `exact_verbatim`, `normalized_text`, `number_stripped_template`, `isomorphic_vertex_renaming`, `scale_factor_transform`, `construction_relation_graph`) and release-stabilization reconciliation, H-1 readiness, real-world vision template/validator, and architecture gap audit | `backend/tests/geometry/test_independent_holdout_equivalence.py`, `docs/evaluation/geometry/runs/release-stabilization-validation-readiness/ALGOSIM_RELEASE_STABILIZATION_REPORT.md` |

## Independent Geometry & Real-World Vision Evaluation (run `independent-geometry-and-vision-evaluation`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ingestion/region_detector.py` · `backend/app/ingestion/unified_input.py` | Section VIII aggressive-crop safety guard: `RegionDetectionResult.crop_holds_all_content` requires `area_ratio >= 0.25`; `unified_input.py` forces `need_full_retry = True` when Vision reports non-empty `missing_regions` on `crop_area_ratio < 0.35` (`4/9 -> 0/9` missed blocks on Section VIII sweep while preserving `23 -> 22` single-image and `3 -> 2` multi-image Vision calls) | `backend/tests/test_image_crop_retry_dedup.py`, `docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/workstream_a_vision_receipt.json` |
| `backend/app/simulation/geometry_functions/engine.py` | Section VIII multi-apex trilateration & mirror-solution equivalence (`+z` vs `-z`): `_Dung._dinh_tu_ba_canh_ben` iterates over all pyramids sharing `self.root.base`, records `self.mirror_apices`, and `dung_tu_loi_goi` (`_flip_apices`) verifies mirror invariance when another off-base height exists (`AMBIGUOUS_FACT` fail-closed when mirror-sensitive goals diverge; selects `-z` when disambiguated by a positive distance to the second apex) | `backend/tests/geometry/test_hybrid_reasoning_generalization.py`, `docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/workstream_b_geometry_receipt.json` |
| `docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/tools/evaluate_vision_workstream_a.py` · `docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/tools/evaluate_geometry_workstream_b.py` | Workstream A (provenance census, 15 synthetic stress classes `wsa_01`–`wsa_15`, 5 local OCR setups, Section VIII crop sensitivity `viii_01`–`viii_09`) and Workstream B (46-case non-independent held-out benchmark `HB01`–`HB46`, anti-leakage audit vs 72-case dev matrix, `G2/G3/G4/G6/G7` root-cause trace, `OCR_C1`–`OCR_C5` cross-pipeline study, mirror-invariance audit) | `workstream_a_vision_receipt.json`, `workstream_b_geometry_receipt.json`, `INDEPENDENT_GEOMETRY_AND_VISION_EVALUATION_REPORT.md` |

## Parallel integration (run `parallel-ingestion-reasoning`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `docs/evaluation/geometry/runs/parallel-ingestion-reasoning/tools/reconcile_receipts.py` | Compares every cell of the §4.2 table of `LOCAL_FIRST_IMAGE_INGESTION_REPORT.md` with `before_metrics.json`/`after_metrics.json` (the receipts are the source of truth) and writes the mismatch list | receipt `results/receipt_reconciliation.json` in the run directory |

## Adaptive Local OCR & Vision Fallback (run `adaptive-local-ocr-fallback`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/ingestion/region_detector.py` · `backend/app/ingestion/unified_input.py` | `RegionDetectionResult.crop_holds_all_content` (crop contains every layout block, incl. noise, and no desk trim) gates the crop → full-image Vision retry: `missing_regions` / `MISSING_PROBLEM_TEXT` on a complete crop no longer spends a second call; `IMAGE_NOT_READABLE` keeps its one retry. No local OCR engine ships in product code. | `backend/tests/test_image_crop_retry_dedup.py`, `backend/tests/test_unified_input_20_cases.py` (C19 desk-photo retry) |
| `docs/evaluation/geometry/runs/adaptive-local-ocr-fallback/tools/benchmark_local_ocr.py` · `docs/evaluation/geometry/runs/adaptive-local-ocr-fallback/tools/measure_vision_calls.py` | Offline OCR benchmark (Tesseract `vie` best/fast via tesserocr, RapidOCR PP-OCRv6/v5 in a scratch venv; parent in backend venv scores vs `ground_truth_text` and evaluates the candidate local-only gate) and mock-provider Vision call counts before/after on the same image set | receipts `ocr_benchmark.json`, `vision_calls_before_after.json` in the run directory |

## Hybrid Reasoning & Generalization (run `hybrid-reasoning-generalization`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` | `_Dung._tam_giac`: a triangle-base side by Pythagoras over a right angle stated outside the base, or as two `perpendicular_lines` segments sharing an endpoint (VX ⊥ VY ⇒ XY² = VX² + VY²; stated XY that disagrees ⇒ `INCONSISTENT_FACTS`). `_Dung._dinh_tu_ba_canh_ben`: LAST layout rule — the root pyramid apex from its lengths to three non-collinear placed base points (exact trilateration in the Gram chart; h² ≤ 0 ⇒ `INCONSISTENT_FACTS`) | `backend/tests/geometry/test_hybrid_reasoning_generalization.py` |
| `backend/app/simulation/geometry_functions/registry.py` | `_kiem_result_binding`: a planner-written fresh call's goal quotes also come from the `distance(point,line)` certificate naming it as `construct` (one goal-only foot reused by another goal's `effect-chain`) | `backend/tests/geometry/test_hybrid_reasoning_generalization.py` |
| `docs/evaluation/geometry/runs/hybrid-reasoning-generalization/tools/reasoning_matrix.py` | Development matrix (72 gold TypedFactNext /2 cases through `run_hybrid_offline`, oracle values from `custodian/geometry_oracle.py`), outcome classification, planner/kernel/route timing; `--label`, `--render`, `BENCHMARK_BACKEND_ROOT` for A/B on an exported base `backend/app` | `backend/tests/geometry/test_hybrid_reasoning_generalization.py` (imports its cases) |

## Hybrid Stabilization & Local-First Intelligent Image Ingestion (run `algosim-local-first-image-ingestion`, 2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` · `backend/tests/geometry/test_goal_driven_planner_generalization.py` | Removes the zero-length guard from `_Dung._kc2_do_dai`: the length verifier is a point-to-point distance, so coincident endpoints serve `"0"`; goals that need a line through them (angles, ⊥ plane, midpoint/division) still refuse `DEGENERATE_LINE`/`DEGENERATE_POINTS`. `test_family_e9_projection_coinciding_with_source_point_degenerate_segment_refused` locks both halves; `test_section_ix_test5_metamorphic_renaming_and_scaling` checks `S.ABCD → T.MNPQ` and scale `k = 3`. (Corrected 2026-11-09: the run report described the opposite — `runs/parallel-ingestion-reasoning/receipt-correction.md`.) | `backend/tests/geometry/test_goal_driven_planner_generalization.py` |
| `backend/app/ingestion/region_detector.py` · `backend/app/ingestion/unified_input.py` · `backend/app/ingestion/document_reader.py` · `frontend/src/components/ProblemInput.tsx` | Local-first intelligent image ingestion & provider load reduction: adds `has_shadow`/`enhanced_shadow` (`ImageQualityReport`), `(80x60)` HSV local background shadow detection + C-level `ImageChops` illumination normalization (`assess_and_enhance_image`), `p1`/`p99` low-light dynamic range check, shadowed neutral paper preservation in `detect_page_boundary` (`class_05_shadowed` recall `0.4233 -> 1.0000`), single-pass `_segment_layout_blocks` + lazy `_get_page_work_norm()` + `predecoded`/`prenormalized_image` reuse (`median_preprocess_ms` `-38.4%`, `median_prepare_ms` `-34.9%`, `median_e2e_ms` `-34.6%`), user-edited standalone problem preservation in `merge_supplemental_text`, and automatic `#home-problem-input` sync + zero-VLM re-submit on user edits in `ProblemInput.tsx` (`extractedBatchRef`, `attachmentBatchSignature`) | `backend/tests/test_local_first_image_ingestion_e2e.py`, `frontend/src/components/photo-problem-panel.test.tsx` |
| `docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/tools/measure_image_ingestion.py` · `docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/before_metrics.json` · `docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/after_metrics.json` · `docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/LOCAL_FIRST_IMAGE_INGESTION_REPORT.md` | Quantitative before/after evaluation across all `11` image classes (`10/11 -> 11/11` PASS) and `8` Gemini load scenarios (`7/8 -> 8/8` PASS, `0` live Gemini calls) | `backend/tests/test_local_first_image_ingestion_e2e.py` |

## Goal-Driven Planner & Generalization Verification (run `hybrid-goal-driven-planner`, 2026-11-08)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` · `backend/app/simulation/geometry_functions/planner.py` · `backend/app/simulation/geometry_functions/engine.py` | Removes the overly restrictive `set(out[0][2]) <= set(ref_pts)` filter from `parse_descriptor_inputs` so mathematically valid projections of in-plane points ($P \in Q \implies \operatorname{proj}_Q(P) = P$) are served; adds `free=("Z",)` and `requires=(("off_plane", "Z", "Q"),)` to `orthogonal_projection.planning_extra[0]` (`Normal(Q)` contract); extracts structural coplanarity closure `_diem_tren_mat` for `_EffectResolver._tren_mat` and `_phap_tuyen`; extends `_phap_tuyen`, `_mat_rang_buoc_dung_nguon`, and `_Dung._kiem_mat_rang_buoc` so `Normal(Q)` reuses `perpendicular_line_plane`/`altitude` premises on structurally equivalent planes and existing `projection` premises (`reused_projection=True`) at `cost = 0`; enforces `DEGENERATE_POINTS` refusal on 0-length measured segments in `_Dung._kc2_do_dai`; and exposes `candidate_count`, `pruned_nodes`, `rejection_reasons`, `selected_plan`, and `plan_cost` in `search_telemetry` | `backend/tests/geometry/test_goal_driven_planner_generalization.py` |
| `docs/evaluation/geometry/runs/hybrid-goal-driven-planner/tools/measure_goal_driven_planning.py` · `docs/evaluation/geometry/runs/hybrid-goal-driven-planner/results/goal_driven_planning_metrics.json` · `docs/evaluation/geometry/runs/hybrid-goal-driven-planner/GOAL_DRIVEN_COMPOSITION_REPORT.md` | Before/after performance and search-complexity benchmark across Phase 0.1 and Families A–E (`10` benchmark cases, `18` test functions in `test_goal_driven_planner_generalization.py`, planner CPU `p50 = 1.185 ms`, kernel CPU `p50 = 30.732 ms`, warm route `p50 = 33.848 ms`, `0` live Gemini calls) | `backend/tests/geometry/test_goal_driven_planner_generalization.py` |

## Production Dynamic Function Composition (run `hybrid-production-composition`, 2026-11-08)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` · `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` · `backend/app/simulation/geometry_functions/planner.py` · `backend/app/simulation/geometry_functions/engine.py` | Enables bounded depth-2 dynamic function composition (`search_generated_steps != []`, `classification == "DISCOVERED_FUNCTION_COMPOSITION"`) on the production `Hybrid /4` route: adds `requires=(("off_plane", "P", "Q"),)` to `orthogonal_projection.planning` and recursive `effect-chain` phrase/call verification (`_cum_mo_ta_cay`, `cert["operand"]["nested"]`) in `registry.py`; bridges depth-2 projection-over-descriptor `DescribedPointSpec` chains (`point_tree`) with `"của"` quote grounding in `typed_fact_next_bridge.py` while keeping depth `>= 3`, non-projection outer descriptors, dual described points, and property-defined inner points (`orthocenter`, `circumcenter`) fail-closed (`BRIDGE_UNSUPPORTED_DESCRIBED_POINT`); extends `_cay_mo_ta`, `_EffectResolver._tren_duong`/`_tren_mat`, multi-goal intermediate reuse (`reused_intermediates`), composed-descriptor `'search_generated'` provenance in `_emit`, and nested `_chuoi` certificates in `planner.py`; and verifies nested `effect-chain` steps in `_Dung.kiem_chuoi` (`engine.py`) | `backend/tests/geometry/test_production_dynamic_composition.py` |
| `docs/evaluation/geometry/runs/hybrid-production-composition/tools/measure_production_composition.py` · `docs/evaluation/geometry/runs/hybrid-production-composition/results/production_composition_metrics.json` · `docs/evaluation/geometry/runs/hybrid-production-composition/PRODUCTION_DYNAMIC_COMPOSITION_REPORT.md` | Offline production composition and ablation benchmark across Families A–D and Section VII ablation (`11/11` cases, planner CPU `p50 = 1.782 ms`, warm route `p50 = 40.794 ms`, `0` live Gemini calls) | `backend/tests/geometry/test_production_dynamic_composition.py` |

## Hybrid Backend Capability Discovery & Composition Development (run `hybrid-backend-capabilities`, 2026-11-08)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/simulation/geometry_functions/planner.py` | Extends `_EffectResolver._tren_duong` with structural 3-point collinearity (`_bo_ba_thang_hang` where `p` is the constructed interior point on segment `ends`) and `_dong_phang_he_qua` with structural solid face/base coplanarity (`_mat_coplanar_khoi`) + collinearity propagation into 4-point coplanarity, enabling bounded dynamic composition (`_tim_he_qua_muc_tieu` / `_chon_ung_vien_he_qua`) of `line_intersection`, `orthogonal_projection_line`, `triangle_area`, and `triangle_orthocenter` over midpoints, ratio points, and projections while keeping degenerate collinear triangle goals fail-closed at the Engine (`COLLINEAR_POINTS`) | `backend/tests/geometry/test_hybrid_capability_composition.py` |
| `backend/app/ai/typed_fact_next_extraction.py` | Extends `_repair_unresolved_clarifications` (`_parse_typed_fact_next_v2_payload`) to normalize live Gemini `unresolved` wire-shape variants (`point -> subject_ref`, `kind: "missing_role" -> "missing_operand"`, verbatim `subject_ref` quote fallback, and pruning of unnested empty-role/empty-relation companion items while preserving nested/shared-subject `kind: "unsupported"` items for fail-closed `OUT_OF_SCOPE` precedence) without modifying any `TypedFactNext` schema or prompt surface | `backend/tests/geometry/test_hybrid_capability_composition.py`, `backend/tests/geometry/test_final_backend_product_completion.py` |
| `docs/evaluation/geometry/runs/hybrid-backend-capabilities/tools/measure_capability_composition.py` · `docs/evaluation/geometry/runs/hybrid-backend-capabilities/results/capability_telemetry_metrics.json` · `docs/evaluation/geometry/runs/hybrid-backend-capabilities/HYBRID_BACKEND_CAPABILITY_BASELINE.md` | Offline capability baseline, discriminating composition telemetry (`SOURCE_EXPLICIT_SEQUENCE`, `REGISTERED_DECOMPOSITION`, `DISCOVERED_FUNCTION_COMPOSITION`), Gap 1A–1D before/after search telemetry, C26 70-case live-replay recovery (`S-2` strict `CORRECT_CLARIFICATION` `0/6 -> 3/6`, `S-2` strict E2E `26/36 -> 29/36`), and CPU/memory/latency profiling (`0` live Gemini calls) | `backend/tests/geometry/test_hybrid_capability_composition.py` |
## Attachment PDF preview

`frontend/src/components/PdfPreview.tsx` renders the first PDF page locally with PDF.js, reports the parsed page count, provides download and cancels the document task when the preview closes. The input and submission pipeline remains in `ProblemInput.tsx` and `llm/input.ts`.

`frontend/scripts/attachment-resize.node-test.mjs` exercises attachment draft preservation and proportional scroll control across a desktop-to-mobile viewport resize against a running local Axo server.

## Editable Construction Steps & Local Hybrid Partial Rebuild (2026-11-18)

| Path | Owns | Locked by |
|---|---|---|
| `backend/app/persistence/step_edit_models.py` · `backend/alembic/env.py` · `backend/alembic/versions/9c4d8e2b7a10_add_step_edit_tables.py` · `backend/app/simulation/geometry/curved.py` · `backend/app/simulation/geometry_functions/step_editor.py` · `backend/app/ai/step_edit_route.py` · `backend/app/simulation/geometry_functions/feedback_dataset.py` · `backend/app/simulation/step_edit_router.py` · `backend/scripts/prepare_step_feedback_dataset.py` | Zero-LLM deterministic Vietnamese construction-step parser (incl. unnamed bisector planes, `(?-i:...)` point labels, inline midpoints, comma & sub-segment ratios), object/step dependency DAG with cycle & missing-reference detection, IoC `SceneProjectionHooks` separating `step_editor.py` from `scene3d`, Exact Kernel curved-boundary separation (`circumscribed_sphere`/`ERR_KHONG_NGOAI_TIEP` in `curved.py`), topological partial/`force_full_rebuild` `Scene3D` rebuild in Exact Kernel (`Fraction`, `Radical`, Gram `Metric`, derived `vector_from_points`/`plane_parallel_to_plane`/`line_perpendicular_to_plane`/`circumscribed_sphere.center`/`measure.total_area`/`assign*`) with real geometric equivalence (`before_after_diff` + cyclic section check), global downstream orthogonality/altitude/plane-incidence invariants, continuity/equivalence/uniqueness/common-perpendicular/section-boundary role validation, `_prime` -> `′` notation hygiene, `READOUT_STEP_NOT_EDITABLE` explicit target guard, anonymized helper symbol isolation, fail-closed `UNSUPPORTED_DOWNSTREAM_RECOMPUTE` & `_assert_verified_step_edit_result` HTTP 422 rollback, per-session bounded `RLock` concurrency serialization + single-worker `UNSUPPORTED_MULTI_WORKER_TOPOLOGY` runtime guard + PostgreSQL row locking (`FOR UPDATE`), `409 STALE_REVISION_CONFLICT` (`expected_committed_version`) / `CONCURRENT_STEP_EDIT_CONFLICT` / `EDIT_CANCELLED` / `EDIT_SUPERSEDED` + `POST /api/simulation/steps/cancel` (head-verified rollback + `only_if_uncommitted`) + `client_request_id` idempotent replay & post-commit `client_seq` tracking, `503 PERSISTENCE_UNAVAILABLE`, empty-session `committed_version` guard, mutated-downstream `step_overrides` invalidation, Alembic migration `9c4d8e2b7a10` (`step_edit_sessions`, `step_edit_revisions`, `step_edit_feedback`), owner isolation, verified feedback curation (`_is_verified_validation_and_execution`, `MODEL_NOT_TRAINED` reported explicitly until offline training), and grouped JSONL dataset exporter | `backend/tests/geometry/test_editable_construction_steps.py`, `backend/tests/geometry/test_step_editor_v22_reliability.py`, `backend/tests/geometry/test_step_editor_root_cause_stabilization.py`, `backend/tests/geometry/test_step_editor_independent_acceptance.py`, `backend/tests/geometry/test_step_editor_final_premerge.py`, `backend/tests/geometry/test_step_editor_integration_closure.py` |
| `frontend/src/state/construction-step-edits.ts` · `frontend/src/components/ConstructionStepEditor.tsx` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/simulations/domains/geometry/scene3d-model.ts` · `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/styles/global.css` | Hover-revealed pencil edit trigger (`0px` default layout shift), inline `<textarea>` step editor (`Hủy` / `Chạy` only, form-level `Escape` / Arrow / Space isolation & `stepIndex`-scoped draft preservation, live `Cancel` aborts in-flight request via `cancelInFlightStepEdit` + `POST /api/simulation/steps/cancel` + unmount cleanup), unified `resolveStepDisplayMeta` syncing `#dock-steps-ul`, `#pa-short-title`, and `#pa-pips-mount`, rebuild-aware active-step scroll sync (`tong`/`scene`), `markVerifiedStepEditedScene` + Hybrid answer rebinding across mutated `Scene3D`, fail-closed `isVerifiedStepEditCommitResponse` & normalized `version_number` / `committed_version` / `revision_version_number` clock guard + optional `expectedCommittedVersion`, cross-reload monotonic `allocateMonotonicSubmitSeq` & `editMutationEpochRef` stale-response guard, `AbortController` + `client_seq` supersede/timeout (`only_if_uncommitted` cancel + bounded `/state` post-commit recovery + retry `client_request_id` reuse), `inline_step_parent` step coalescing, reload recovery (`localStorage` + `/api/simulation/sessions/{id}/state`), and same-problem `Scene3D` camera/display & `ErrorBoundary` `viewerMountGen` WebGL context-loss remount recovery across partial rebuilds | `frontend/src/components/construction-step-editor.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Single-Instance Workspace Navigation & Projected Tab Bar (2026-11-14)

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/state/workspace-tab-identity.ts` · `frontend/src/components/WorkspaceTabBar.tsx` | Canonical single-instance resource identities (`LIBRARY_RESOURCE_KEY = "library"`, `problem:<canonicalId>`, `draft:new`), deduplicated tab matching (`findMatchingOpenSimulationTab`, `buildProjectedWorkspaceTabs`), and the shared `.ws-tab-bar` header (`WorkspaceTabBar`) used across `SimulationWorkspace` and `LibraryView` | `frontend/src/state/workspace-single-instance-navigation.test.tsx`, `frontend/src/components/phase-b-views.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Axo Reusable 2D Geometry Illustration System & Library Visual Refinement (2026-11-09)

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/components/geometry2d/primitives.tsx` · `frontend/src/components/geometry2d/family-icons.tsx` · `frontend/src/components/geometry2d/templates.tsx` · `frontend/src/components/geometry2d/resolver.ts` · `frontend/src/components/geometry2d/index.ts` · `frontend/src/components/SamplePreview.tsx` · `frontend/src/components/LibraryView.tsx` · `frontend/src/components/SessionCard.tsx` · `GEOMETRY_VISUAL_SPEC.md` | Two-tier Reusable 2D Geometry Illustration System (`Axo Geometry 2D System`): Tier A `24×24` Geometry Family Icons (`pyramid`, `sphere`, `cylinder`, `cone`, `neutral`, `GeometryFamilyIcon`, `normalizeGeometryFamily`, `renderFamilyThumbnailContent`), Tier B 14 composable 2D Problem Illustration Templates (`pyramid.section`, `pyramid.diagonal-section`, `pyramid.perpendicular`, `pyramid.altitude-distance`, `pyramid.volume-height`, `pyramid.circumscribed-sphere`, `sphere.plane-section`, `sphere.basic-radius`, `cylinder.perpendicular-section`, `cylinder.oblique-axis`, `cylinder.right-basic`, `cone.axial-section`, `cone.slant-generator`, `cone.inscribed-cylinder`) built from shared composable 2D shape & relation components (`Pyramid2D`, `Sphere2D`, `Cylinder2D`, `Cone2D`, `Plane2D`, `Section2D`, `Segment2D`, `PerpendicularMarker2D`, `Geo2D*`, `GEO2D_TOKENS`), structured `IllustrationSpec` (`deriveIllustrationSpecFromScene3D`, `resolveTemplateFromIllustrationSpec`), 4-level `Scene3D` resolver (`resolveGeometryIllustration`: `verified` → `generic` → `family-icon` → `fallback-neutral` with `data-thumb-fallback="true"`, zero unverified `<text>` labels in generic/fallback modes), compact Library search & filter toolbar (`#library-filter-meta-row`, `#btn-library-filter-clear`), and content-fitted Composer `+` popover (`.plus-popover-menu`) | `frontend/src/components/geometry2d/geometry2d-illustration-system.test.tsx`, `frontend/src/components/phase-b-views.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Axo Camera-First & Photo Fan Stack + Multi-Image Unified Input (2026-11-08)

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/components/PhotoFanStack.tsx` · `frontend/src/components/PhotoCameraView.tsx` · `frontend/src/components/PhotoProblemDialog.tsx` · `frontend/src/components/icons.tsx` · `frontend/src/styles/global.css` | Implements the approved Camera-First & Photo Fan Stack UX (`camera-photo-fan-stack-v1`): continuous full-resolution multi-photo capture (`videoWidth × videoHeight` `fullUrl` + separate `320px` `thumbUrl`), default `Toàn khung` (`contain`) + `Tràn màn` (`cover`) viewfinder toggle (`#btn-photo-fit-mode`), centered circular shutter (`#btn-photo-capture`), fixed `Xong` button (`#btn-photo-done` with zero photo-count labels), `PhotoFanStack` (`0` photos hidden, `1` photo single card `#btn-photo-fan-single`, `2..5` stacked fan cards `#photo-fan-stack` with 140ms hover bridge and keyboard focus/Escape, `> 5` photos showing `+N` overflow badge on card #5 while retaining all session photos), full-resolution `PhotoViewer` (`#photo-viewer-panel`, `100%–300%` zoom, pan, Prev/Next across all `N` photos, in-place Retake `#btn-viewer-retake`, Delete `#btn-viewer-delete` + 5s Undo `#btn-photo-undo-delete`), Mobile Photo Tray (`#photo-mobile-tray`), and inline close confirmation (`#photo-close-confirm-bar`) when unattached photos exist | `frontend/src/components/photo-fan-stack.test.tsx`, `frontend/src/components/photo-problem-panel.test.tsx`, `frontend/src/code-index-sync.test.ts` |
| `frontend/src/components/ProblemInput.tsx` · `frontend/src/llm/client.ts` | Batch-appends captured camera photos in order to Composer `attachments` (`onCapturedBatch`) without overwriting existing attachments or `problemText` and with `0` AI calls until `Dựng hình →`; sends ordered `attachments` (`attachment_id`, `order_index`, `source_type`, `content`, `mime_type`, `filename`) + `request_id` to `POST /api/input/prepare` and ignores stale out-of-order responses | `frontend/src/components/photo-fan-stack.test.tsx`, `frontend/src/components/photo-problem-panel.test.tsx` |
| `backend/app/main.py` · `backend/app/ingestion/unified_input.py` | Extends `POST /api/input/prepare` with ordered multi-attachment support (`attachments`, `MAX_PREPARE_ATTACHMENTS = 10`, `MAX_TOTAL_ATTACHMENT_BYTES = 25 MB`, per-file `<= 10 MB`, MIME/magic-byte validation), backward-compatible single-file payload support, `request_id` echo, `source_attachment_ids` provenance on candidates and outcome, overlap deduplication (`merge_overlapping_problem_segments`), diagram-only attachment pairing, independent multi-problem `needs_selection` + `selected_candidate_id` resolution, and fail-closed `needs_confirmation`/`rejected` on incomplete or low-confidence inputs | `backend/tests/test_multi_image_prepare.py`, `backend/tests/test_unified_input_20_cases.py` |

## Axo branding in the browser (run `axo-postmerge-consolidation`, 2026-11-07)

- `frontend/src/branding.ts`: the learner-facing product name — `BRAND_NAME` ("Axo"), `pageTitle(page)` ("<page> | Axo"; home = `HOME_TITLE` "Axo — Mô phỏng tương tác", the same text as `index.html`'s `<title>`), `displayBrand(text)` (server refusal copy and old envelopes may still say "AlgoSim"). Used by `frontend/src/App.tsx` (tab title per view from `TEN_TRANG`; the 3D workspace is "Mô phỏng hình học 3D"), `frontend/src/components/SimulationWorkspace.tsx::UnsupportedNotice` and `frontend/src/components/ProblemInput.tsx`. Technical names (`algosim.*` storage keys, cookie `algosim_session`, backend title, reports) are contracts, not branding. `frontend/public/favicon.svg` is the settled Axo mark (blob `0ff1b07e`, same two paths and transform as `frontend/src/components/icons.tsx::AxoMarkGeometry`), linked from `frontend/index.html`; it had been dropped by the integration merge `75d88a31` ("main's favicon removal is kept"). Lock: `frontend/src/branding.test.tsx`. Browser check on a production build (real Chrome, offline, fresh context per page at 1440×900 and 390×844: tab title, icon link and the bytes it serves, header logo, no visible "AlgoSim", no failed request or console error, reload, in-app navigation retitles the tab): `frontend/scripts/axo-branding-browser-check.mjs --dist <dir> --out <fresh dir> [--expect-axo]` (without `--expect-axo` it only records — used for the "before" build). Scope document: `docs/architecture/AXO_RESEARCH_SCOPE.md`.

## Axo × Hybrid `/4` integration — attempt identity & provenance (integration branch, 2026-11-06)

- **Attempt identity.** `newAttemptId()` (`frontend/src/state/history.ts`, `a` + 128-bit hex via `getRandomValues`) is created ONCE per send in `runComposerSubmit` (`frontend/src/components/ProblemInput.tsx`; a photo's reviewed text goes through the same submit) and passed as `loadEnvelope(env, sampleId, input, recordId)`. `historyStore.record(env, input, recordId)` keys the record by `recordId` when given (network retries live inside one `analyzeViaServer` call ⇒ one attempt; a second send ⇒ a second attempt); `reopenFromHistory` passes the record's own id so reload/Back/Forward keep it. Content keys (`submissionIdOf`, `historyIdOf`) remain only for openings without an attempt (samples, assignments, legacy records). Lock: `frontend/src/components/attempt-identity.test.tsx` (real submit path, frozen Hybrid `/4` response).
- **Statement provenance.** `main`'s client-side stamp `envelope.problem_statement` (928fb880) is kept and unified with Axo's per-opening `ActiveSimulation.problemStatement`: an explicit sample opening ignores any stamp on the incoming envelope (statement from the catalog `problemText`), but since run `axo-final-mathematical-reliability` its SAVED history record is stamped with that `problemText` so a later reopen shows the sample's own wording; an opening without a statement never borrows a catalog statement from equal `simulation_id + config` (pre-change sample records without a stamp reopen as "missing statement"); an already-stamped envelope (assignment, stamped sample record) opens as a learner statement; `sanitizeEnvelope` keeps `problem_statement`. Nothing is added to the backend envelope or its cache.
- **Adapter `/4` provenance carried to Scene3D.** `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` is `main`'s contract validator plus Axo's `kiemSourceProvenance` / `kiemRelationCertificates`, so `route_d.source_provenance` and `relation_certificates` (sent by `backend/app/ai/adapter4_route.py`, dropped by `main`'s frontend) reach `HybridPreviewView` for `scene3d-model.ts` / `scene3d-semantic-policy.ts`; only `verified: true` or quoted entries pass.
- **Plane through three named points on Hybrid /4 (capability completion, 2026-11-06).** `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py`: a `/2` derived section with `plane_kind="constrained"` whose ONLY constraint is `contains_points` of three labels (`_la_mat_qua_ba_diem`) is bridged to the planner's existing three-point section fact (`{"kind": "section", "points": [...]}` → registry `section(solid, plane)`), the same fact `/1` already used; the Source Gate grounds "cắt bởi (MNP)" (`registry.mat_cat_dung_nguon`), the engine proves distinct/non-collinear points (`COLLINEAR_POINTS`) and derives every vertex of the bounded section; repeated labels refuse `DEGENERATE_POINTS`/`INVALID_DERIVED_SECTION`, stated cuts or a declared boundary on such a plane refuse `UNSUPPORTED_CAPABILITY` (never dropped); the declared plane name checked against the scene is `(MNP)` (`_ten_mat_khai`); an area goal on that section carries the section's quote. Extraction prompt rule 4 (`backend/app/ai/typed_fact_next_extraction.py`) tells the model how to encode "(MNP)"; cache identity re-locked without a `CACHE_VERSION` bump (only previously refused inputs change). Locks: `backend/tests/geometry/test_hybrid4_case_c_exterior_intersection.py`, `backend/tests/geometry/test_hybrid4_three_point_plane_sections.py` (independent exact oracle).
- **Educational viewer readiness (2026-11-06, run `axo-final-educational-viewer-readiness`).** `frontend/src/simulations/domains/geometry/scene3d-view.tsx`: `applyHoverFeedback(root, hoveredId, edgeIds)` applies hover as a DRAW-TIME material change (colour/opacity on the hovered object and its canonical edges, selected objects untouched) and returns an undo that the render loop calls right after `renderer.render`; `hoveredObject` is no longer a dependency of the scene-build effect (a separate effect only updates `hoverFeedbackRef` and schedules a render), so hover in/out never rebuilds geometry (measured before: 110 GPU objects created + deleted on pointer-enter; after: 0); `__geo3d_geometry_build_count` counts scene builds for tests. A restored camera pose is now applied AFTER the scene fit, so it keeps the fit-derived zoom limits and clipping (before: a reload left OrbitControls at 0..∞, minimum distance 3.01 → 0.12). Lock: `frontend/src/simulations/domains/geometry/scene3d-hover.test.ts`. `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` (`buildPedagogicalStepNarration`): a polygon section's narration names every engine-certified cut through an unnamed vertex ("giao điểm của CD với mặt phẳng cắt") and lists the certified face traces ("Trên mặt (SCD), nối … với …") from the engine's `vertex_sources` / `steps` — no re-intersection in the presenter, no invented label; lock `frontend/src/simulations/domains/geometry/scene3d-section-narration.test.ts` (real /4 section fixtures exported by the run's `tools/export_sections.py`).
- **Camera / orbit reliability (2026-11-06).** `frontend/scripts/scene3d-orbit-gate.mjs` is `scene3d-orbit-gate/4`: the frame counter ticks once per DISPLAY frame through the gate's own rAF heartbeat (v3 counted the page's rAF calls, which a demand-driven renderer stops when the camera rests, so the 30-frame settle window froze on the damping tail ⇒ `KHONG_ON_DINH` on every Axo build); allocations are judged as (deletes in either pass) + (creates in a repeat pass) + canvases, because three.js uploads a buffer lazily at an object's first draw (create-only, once) while a rebuild deletes and a leak re-creates every pass; raw per-pass counts in `capPhatThô`; thresholds unchanged; evidence windows: injected per-frame geometry rebuild ⇒ `TU_KHOP_KHUNG`, injected never-settling damping ⇒ `KHONG_ON_DINH`. `frontend/src/simulations/domains/geometry/scene3d-view.tsx`: pointerdown no longer clears `hoveredObject` (a dependency of the scene-build effect) — a separate `dangKeoCanvas` state hides the tooltip while dragging, so starting a drag over an object no longer rebuilds the whole scene (measured 262 GPU objects created + deleted per drag on the pyramid, now 0); hover-in still rebuilds (open, measured). `frontend/scripts/axo-camera-views-browser-check.mjs`: offline camera check for seven scene families (catalog routes + real Hybrid /4 fixtures through the composer): orbit target fixed through orbit 90°/180°, near-top view, zoom limits, step change and dock toggle leave the camera unchanged, reset returns to the default pose, one canvas, no duplicate visual owner; captures per view. Usage: `node scripts/axo-camera-views-browser-check.mjs --dist <dir> --fixtures <dir> --out <fresh dir>`. `frontend/scripts/axo-scene-consistency-browser-check.mjs` gains the "drag start over an object does not rebuild" check. `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts`: a projection step names its foot only when the foot has a short symbol (`isCompactPointSym`); lock `frontend/src/simulations/domains/geometry/unnamed-point-step-title.test.ts` (real /4 tangent-plane fixture).
- **Backend certificate authority + near-zoom observability (2026-11-06, run `axo-end-to-end-authority-scene3d-usability`).** `frontend/src/simulations/domains/geometry/scene3d-model.ts` `classifySceneEntityProvenance`: a quantity bound to a Hybrid /4 answer (`AttachedHybridSceneMetadata.answers`, internal `hybridAnswerBinding`) is `DERIVED_VERIFIED` when the coefficient matches the exact scene value and `INVALID` (goal status `unverified_or_contradictory`) when it does not; the metric heuristic `isDerivedQuantityMetricallyUnderdetermined` now only judges unbound quantities (catalog, legacy) — it had downgraded certified sphere/cylinder/in-/circumscribed-sphere answers. `hybrid-preview-adapter.ts` `kiemSectionsCore` resolves section vertex and closure-boundary labels through `diem()` (source name `A'` ↔ entity ID `A_prime`); comparing labels with IDs had refused every primed-label section as `HYBRID_RESPONSE_INVALID`. `scene3d-camera.ts` `khoangTuaTheoHuong` (support distance of the main solids along the view: polyhedron vertices, ball `c·u + r`, cylinder/cone end disks), `khoangGanToiThieu` + `HE_SO_KHOANG_GAN_MAT` (near limit ≥ 2 × support, floor = old rule, cap 0.8 × fitted distance); `TamXoayOnDinh.khoiChinh` keeps the chosen solids. `scene3d-view.tsx`: `datKhungNhin(..., { tam })` and `capNhatGioiHanGan` (on every controls `change`) apply it per view direction; snapshot `support_along_view`; wheel events over labels/annotations are forwarded to the canvas (`chuyenWheelVeCanvas`) — a label at the orbit centre had blocked zoom. `frontend/scripts/axo-camera-views-browser-check.mjs`: observability assertions (zoom reaches `min_distance`; distance ≥ min(2 × support, 0.8 × default)) from near-top, an oblique view and after reload; wheel over the canvas centre (`wheelOnCanvas`). Locks: `scene3d-camera-near-limit.test.ts`, `scene3d-goal-authority.test.tsx` (21 regenerated served cases, prism extraction variants, server-history DTO), `backend/tests/test_learning_history_api.py::test_history_keeps_hybrid_answer_evidence_and_attempt_identity_verbatim`.
- **Mathematical authority through history (2026-11-06, run `axo-final-mathematical-reliability`).** `frontend/src/state/history.ts` `sanitizeEnvelope` now keeps `envelope.hybrid_preview` (`KHOA_HYBRID_VIEW`) when `kiemHybridView` accepts it against the saved scene — dropping it changed goal classification after reopen. `HybridAnswerView.coefficient` (`hybrid-preview-adapter.ts`) retains the exact coefficient checked at transport; `kiemHybridView` rejects a saved answer whose coefficient differs from the scene quantity. `scene3d-semantic-policy.ts` `buildGoalCompletionSummary` and the workspace goal pill/quantity card no longer claim "chưa đủ dữ kiện" from a frontend `UNDERDETERMINED` classification (missing certificate ≠ insufficient givens; backend refusal categories own that claim). `frontend/vite.config.ts` caps Vitest at 2 workers. Locks: `frontend/src/simulations/domains/geometry/scene3d-goal-authority.test.tsx` (12-case exact-oracle corpus through decode → history → reload), `frontend/src/components/problem-statement-source.test.tsx`, `backend/tests/geometry/test_hybrid4_mathematical_reliability.py` (corpus + exterior/parallel/skew/degenerate/relation edge cases with hand oracles). `frontend/scripts/axo-scene-consistency-browser-check.mjs --mathematical-corpus <corpus.json>` drives each corpus response through composer → attempt → history → reload in Chrome and exits.
- **Server idempotency of `POST /api/analyze` (pre-merge hardening, 2026-11-06).** `backend/app/idempotency.py` (`run_once`, `HEADER = "Idempotency-Key"`, `TTL_S`, `WAIT_S`, `MAX_ENTRIES`) owns the at-most-once rule per `(hashed session cookie, attempt key, payload sha256)`: in progress ⇒ a same-key request waits for the original (409 `IDEMPOTENCY_REQUEST_IN_PROGRESS` + `Retry-After` after `WAIT_S`); completed 2xx ⇒ byte-for-byte replay with `Idempotent-Replayed: true`, before the guest-trial gate (no second charge); non-2xx / exception / cancellation ⇒ forgotten, a retry runs again; same key + different payload ⇒ 409 `IDEMPOTENCY_KEY_REUSED`; malformed key ⇒ 400 `IDEMPOTENCY_KEY_INVALID`; no key ⇒ unchanged. In-process only (single uvicorn process); not a multi-worker guarantee. `backend/app/main.py::analyze` wraps `_analyze_counted` (usage ledger) → `_analyze_once`; `frontend/src/llm/client.ts::analyzeViaServer(input, signal, retryPolicy, attemptId)` sends the attempt ID from `newAttemptId()` (`frontend/src/components/ProblemInput.tsx`), shared by its bounded retries. Locks: `backend/tests/test_analyze_idempotency.py`, `frontend/src/components/attempt-identity.test.tsx`. The operational telemetry middleware (`backend/app/main.py::_analyze_operational_telemetry_middleware`) does not record a replay, writes its OBSERVATIONAL row in a Starlette background task after the response is sent (a failed write is logged on `algosim.telemetry`, never silent), and keeps the inner response's raw header list; it no longer counts `used_today`.
- **Usage ledger — guest trial and daily quota (2026-11-06, run `axo-final-reliability-premerge-gate`).** `backend/app/persistence/classroom_models.py::AnalysisUsageLedger` (table `analysis_usage_ledger`, unique `(scope, attempt_key)`, states `reserved` → `charged` | `released`; migration `backend/alembic/versions/e437149641fa_analysis_usage_ledger.py`). `backend/app/accounts/router.py`: `reserve_analysis_usage(session, attempt_key)` — suspension/maintenance gate, then in ONE transaction the attempt's ledger row and an atomic conditional `UPDATE … +1 WHERE below limit` of `auth_sessions.guest_trials_used` (limit `policy.GUEST_TRIAL_LIMIT`) or `user_account_meta.used_today` (day rollover and bonus in the same statement), BEFORE any provider work; a retry of an attempt already `reserved`/`charged` is not counted again (also after a restart); `finalize_analysis_usage(reservation, served)` charges or releases + refunds atomically (failure logged on `algosim.usage`, the attempt stays counted); `UsageReservation`; `check_analyze_quota_and_maintenance(..., enforce_quota=)` keeps the read-only quota check for image extraction. `backend/app/main.py::_analyze_counted` wraps every execution (ledger failure ⇒ 503 `USAGE_LEDGER_UNAVAILABLE`, `INFRASTRUCTURE_FAILURE`, nothing runs); `_consume_guest_trial` removed. Locks: `backend/tests/test_analysis_usage_ledger.py` (two guest tabs, quota overrun, lost updates, two accounts, restart retry, 502 retry, refused, ledger/telemetry write failure, reservation before the provider, storage-level uniqueness). Test fixture `backend/tests/conftest_classroom.py::api` no longer uses `StaticPool` (one shared sqlite3 connection across request threads caused the T3 telemetry flake).
- **Session required before provider work (2026-11-07, run `axo-premerge-closure`).** A request to `/api/analyze` or `/api/image/extract` without a valid server session (missing, expired or forged cookie) runs nothing: `reserve_analysis_usage` / `backend/app/main.py::_cong_luot_thu` open a guest session server-side (`backend/app/accounts/router.py::issue_guest_session`, cookie via `set_session_cookie`, the one cookie writer) and answer 401 `SESSION_REQUIRED` (`reason_code: "session_required"`). `frontend/src/llm/client.ts::postJson` sends that same request (same attempt ID) exactly once more; lock `frontend/src/llm/session-required.test.ts`. `frontend/scripts/axo-session-required-browser-check.mjs`: offline Chrome check against a stub that answers like the backend (401 + httponly `Set-Cookie` without a cookie, a recorded /4 response with it): two requests, same Idempotency-Key, the retry carries the issued cookie, the scene renders; a page whose cookie never arrives gets one retry and no scene. Usage: `node scripts/axo-session-required-browser-check.mjs --dist <dir> --out <fresh dir>`. Backend locks in `backend/tests/test_analysis_usage_ledger.py`. Route tests that are not about quota sign in through `backend/tests/route_client.py` (`sign_in`, `route_client`: a real server session with a large `custom_daily_limit`).
- **Local history: one localStorage key per record (2026-11-06).** `frontend/src/state/history.ts` stores each `HistoryItem` under `HISTORY_ITEM_KEY_PREFIX + id` (`algosim.history.v1:<id>`); the old single-array key `algosim.history.v1` is migrated on read and removed. Reason, measured in real Chrome: two same-origin tabs see each other's localStorage late, so a read-modify-write of one shared array lost the other tab's record. `StorageLike` now includes `key(i)`/`length`; `memoryStorage()` is the in-memory Web Storage (SSR, Safari private mode, tests). `touch` reads/writes only its own key. Locks: `frontend/src/state/history.test.ts` (stale per-tab views, legacy migration), `frontend/scripts/axo-two-tab-browser-check.mjs` — offline two-tab Chrome E2E on a production build (real composer, frozen `/4` fixtures, `Idempotency-Key` log, convergence-then-check invariants: no lost record, own statement/scene per tab, no mutated scene, one key per attempt, retry 502→200 keeps the key). Usage: `node scripts/axo-two-tab-browser-check.mjs --dist <dir> --out <fresh dir>`.
- `frontend/scripts/axo-cold-open-phases.mjs`: cold-open phase breakdown of `/simulation/<sample>` for two production builds in alternating order (cache disabled, warm-up) — HTML response, script fetch end, DOMContentLoaded, first WebGL context, first draw call, first rendered Scene3D objects — plus one CDP CPU profile per build summarised by script URL. Usage: `node scripts/axo-cold-open-phases.mjs --dist-a <dir> --dist-b <dir> --out <fresh dir>`. Evidence: `docs/evaluation/geometry/runs/axo-hybrid4-final-premerge-hardening/perf/`.
- `frontend/src/state/store.ts` `setAnalysisError`: `main`'s rule (a failed new analysis clears the previous simulation/assignment/selection) combined with Axo's `clientFailure` and route stack.

## Final Hybrid Architecture Cutover — Hybrid `/4` production default & legacy retirement (2026-11-04)

- `backend/app/ai/route_policy.py`: `RoutePolicy` (`default_route_mode = "HYBRID"`, `HYBRID_PREVIEW_TOKEN_MIN_LENGTH = 32`, `response_contract = "flat"`) and `route_policy_snapshot` replacing the retired `pipeline.py` route policy.
- `backend/app/main.py`: `POST /api/analyze` routes production traffic exclusively through Hybrid `/4` (`HYBRID_ROUTE_MODE` defaults to `"live"`, `"staging-replay"` retained for dev/test, `"off"` or unknown modes fail closed with `503 INVALID_HYBRID_ROUTE_MODE`, `CACHE_VERSION = "132"`, `ROUTE_D_CACHE_POLICY = "132:route-d"`, zero fallback to `LLM_ONLY`).
- `backend/app/runtime_identity.py` & `backend/scripts/runtime_doctor.py`: Hybrid-only semantic environment identity (`typed_fact_next_surface`, `hybrid_route_surface`) and runtime health check (`transcribe.md` kept for `/api/image/extract`).
- `backend/tests/geometry/scene3d_test_helper.py`, `backend/tests/geometry/route_cases_programs.json`, and `backend/tests/geometry/test_hybrid_cutover_verification.py`: shared `Scene3D` test helper, deterministic IR programs for `replay_negative_boundaries.py`, and full 11-scenario `/api/analyze` + call-graph + cache-isolation cutover verification suite.
- Retired (`HISTORICAL_REMOVED`): `LLM_ONLY` orchestrator (`app/ai/pipeline.py`), Adapter `/3` (`app/ai/adapter3_simulation.py`), Compiler C (`app/simulation/geometry_compiler/*`), and the 10 legacy synthesis/analyze `.md` prompts in `app/ai/skills/`.

## Final Backend Product Completion — continuous 3D construction & Route D learner surface (local branch, 2026-11-03)

- `backend/app/simulation/geometry_functions/construction_continuity.py`: `enrich_construction_continuity` populates backward-compatible cumulative step state (`step_id`, `coordinate_frame_id = "canonical_chart_v1"`, `depends_on`, `preconditions`, `created_ids`, `reused_ids`, `highlighted_ids`, `retired_ids`, `verification_refs`) and the structured 5-question pedagogical `step_summary` (`what`, `inputs`, `validity`, `result`, `next_use`) on `scene3d.formation.steps`; `validate_construction_continuity` enforces all 7 cumulative geometric continuity invariants fail-closed (`DEPENDENCY_BEFORE_CREATION`, `OBJECT_IDENTITY_MUTATION`, `GEOMETRIC_STEP_CONTRADICTION`, `MISSING_OBJECT_PROVENANCE`, `UNEXPLAINED_OBJECT_DISAPPEARANCE`, `MEASUREMENT_USES_UNDETERMINED_OBJECT`, `SECTION_OR_INTERSECTION_MISMATCH`) with zero LLM calls.
- `backend/app/ai/function_route.py`: `_chuan_hoa_be_mat_khoi_cong` cleans Route D curved-solid labels/references and `compose_quantity` formulas/readouts (`total_area`, `residual`, `volume_ratio`); `_vai_mat_cat` and `prefer_declared_plane_names` cover `MAT_RANG_BUOC` constrained cutting planes; `run_function_route` runs `enrich_construction_continuity` + fail-closed `validate_construction_continuity` (`SCENE_BUILD_FAILED` on any violation).
- `backend/app/ai/typed_fact_next_extraction.py` (`_repair_simulation_goal_target_refs`), `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` (`bridge_v2` nested unsupported-operand precedence), and `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/33`: `"điểm chính giữa"` parity for `midpoint`, `"đường thẳng (đi) qua"` parity for `ask_angle_line_plane` / `ask_angle_lines`; provider schemas unchanged).
- Locked by `backend/tests/geometry/test_final_backend_product_completion.py`.

## Axo data identity and test reliability — local, 2026-11-05

- **Three identities in `frontend/src/state/history.ts`.** `historyIdOf(env)` = compiled-geometry identity (`simulation_id + config`, unchanged; sample recognition and the key for openings without a statement). `sceneDigestOf(env)` = Scene3D identity (cyrb53 of `scene3d`). `submissionIdOf(env, statement)` = attempt identity `s…` (compiled key + `normalizeStatement` text + scene digest). `historyStore.record` keys a submission by `submissionIdOf`, reuses a legacy `h…` record only when it is the same program, same statement and same scene, and never overwrites a submission record from an opening without a statement. No schema bump, no rewrite of stored IDs; server `history_key` is an opaque ≤ 80-char string, so `s…` keys need no backend change.
- **Presentation context.** `loadEnvelope` (`frontend/src/state/store.ts`) resolves `activeSampleId` from the compiled identity only for openings without a statement; `reopenFromHistory` never reopens a record that has `originalInput` as a sample. A submission therefore keeps its own URL (`/simulation/<s-id>`), UI snapshot key (`history:<id>`) and statement on reload. `SimulationWorkspace` resolves the dock statement as `learner` (`active.problemStatement`) → `catalog` (sample statement from `GEOMETRY_SAMPLES`, not the stored envelope) → `missing` ("Bản ghi này không lưu đề gốc." with any envelope `description` shown only after the label "Mô tả mô hình do hệ thống tạo:"), exposed as `data-statement-source` on `#dock-prob-statement`. Locks: `frontend/src/components/submission-identity.test.tsx`, `frontend/src/components/record-scene-identity.test.tsx`.
- `frontend/src/simulations/domains/geometry/scene3d-view.tsx`: the sphere runtime flag `_auxiliaryShown` is set on a render copy, never on the envelope's Scene3D object (the in-place write changed the scene digest after render, so reopening a submission created a duplicate record). `sceneDigestOf` ignores `_`-prefixed keys for records persisted by older builds. Locks: browser E2E "viewer never mutates the opened Scene3D", `submission-identity.test.tsx`.
- `frontend/vite.config.ts` `test.maxWorkers = floor(availableParallelism() / 2)`: the full-suite 5 s timeouts were CPU oversubscription (default = logical cores − 1 forks); heavy geometry gates go from 2.5–6.5 s to 1.4–2.0 s with no wall-time increase.
- `frontend/src/simulations/domains/geometry/fixture-point-identity.test.tsx`: every audit/catalog scene has unique point symbols and positions; family07 ("Khối chóp và khối thành phần") relations proved under its Gram metric (D midpoint of SA, distinct apex D1, D1A ⊥ (ABC), D1A = 2, SA = 6); owns `DENSE_MULTI_SOLID_STATEMENT`, the corrected statement the harness shows for that synthetic fixture (the frozen problem_text uses D for two points); no volume answer in the rendered flow.

## Axo construction flow without answer presentation, record/scene identity — local, 2026-11-05

- **No answer presentation in the construction flow (product decision 2026-11-05).** `frontend/src/simulations/domains/geometry/scene3d-student-presentation-policy.ts` (`evaluateStudentPresentationPolicy(scene, goalCompletion)`) has no `finalConclusions` and no `completed`/`requestedIds` parameters; `AxoWorkspaceV62` in `frontend/src/components/SimulationWorkspace.tsx` has no "Xem kết quả" button, no "KẾT LUẬN" panel and no open/close state; their CSS (`.dock-goal-reveal/-list/-item/-main/-label/-val/-witness`) is gone. Kept on purpose: `buildPedagogicalConstructionPlan(...).goalCompletion` (verified result binding, provenance, diagnostic status/detail for missing or contradictory data), `tapKetQuaCuoi` (masks target quantities on the canvas), `coherentFormula`, kernel certificates. Lock: `frontend/src/simulations/domains/geometry/scene3d-no-answer-surface.test.tsx` (every sample at first/middle/final step, source tokens, policy keys, given data still shown, no closing calculation step for construction-only problems, product code never imports the legacy `Scene3DExplorer`, which still has its own math-analysis panel and is only mounted by tests).
- **Statement belongs to the opening, not to a shared record.** `ActiveSimulation.problemStatement` (`frontend/src/state/store.ts`) is set by `loadEnvelope` from the `originalInput` of that load (typed text on analysis, stored text on `reopenFromHistory`, none for library/route opens). `SimulationWorkspace` shows `problemStatement`, then `envelope.description`, then the title — never the composer `problemText` or a history record's text, because a record (key `simulation_id + config`) can be shared with a catalog sample. `historyStore.record` replaces `originalInput` together with the envelope on re-submission. Locks: `frontend/src/components/problem-statement-source.test.tsx`, `frontend/src/components/record-scene-identity.test.tsx`.
- **No title-based scene recovery.** `recoverCatalogScene3D(env)` (`frontend/src/data/offline-catalog.ts`) recovers a missing `scene3d` only by `simulation_id + config`; `resolveGeometrySampleId` no longer matches titles. A legacy record that matches nothing opens the existing "chưa có dữ liệu không gian 3D hợp lệ" notice. Lock: `frontend/src/components/record-scene-identity.test.tsx`.
- `frontend/scripts/axo-scene-consistency-browser-check.mjs`: offline production-build E2E — per-route statement/title/rendered-object consistency and absence of any answer surface for every catalog sample, given data per step, same-title problems through history A→B→A, title-only legacy record, F5, rapid switching, switching during playback, Back/Forward, 6 widths and REAL Chrome 110% page zoom (`default_zoom_level` preference in a temporary profile, no DPR emulation). Evidence: `docs/evaluation/geometry/runs/axo-scene-identity-cleanup/`.
- `frontend/scripts/measure-axo-performance.mjs`: answer checks assert absence; responsive checks clear the selection restored by per-problem recovery before reading chips (a selected retired auxiliary such as X keeps its chip only while selected, which made the 360 px case depend on the earlier X-selection check). Synthetic sphere boundary fixtures carry their own title, statement and config identity, marked `synthetic: true`.
- `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts`: tangent-plane (d = R) auxiliaries carry `display_group` `sphere_plane_tangent`; the radius step is narrated as "Nối bán kính IH tới tiếp điểm H" instead of the secant wording that claimed an intersection circle. The two-step foot → radius structure (§6) is unchanged. Lock: `scene3d-sphere-tangent-narration.test.ts`.

## Axo performance and final conclusions — local, 2026-11-04

- `frontend/src/simulations/domains/geometry/scene3d-view.tsx`: coalesces reentrant OrbitControls change events with the pending RAF and keeps raw wheel updates from latching controlsInteracting after the controls end event; `scene3d-frame-scheduling.test.ts` exercises the actual production closures.
- `frontend/src/simulations/domains/geometry/scene3d-edge-visibility.ts`: semantic rim keys reuse thick-line GPU buffers across recreated step owners; bounded reuse and disposal covered by `scene3d-rim-reuse.test.ts`.
- ⛔ đã gỡ 2026-11-05: final-step goal conclusions (`finalConclusions`, `#dock-goal-conclusion`, `scene3d-final-conclusions.test.tsx`) — see the 2026-11-05 section above.
- `frontend/src/simulations/domains/geometry/axo-cross-family-scene3d-acceptance.test.tsx`: synthetic polygon fixtures use the backend Scene3D `polygon` render contract; guards require actual visible geometry and a completed hexagonal section through the complete presentation pipeline.
- `frontend/scripts/measure-axo-performance.mjs` and `docs/evaluation/geometry/runs/axo-performance-completeness/check-mathematics.py`: offline production Chrome measurement, hardware/software modes, 15-second orbit, per-frame CPU/render counts, React commits, WebGL allocations, step latency, navigation, heap, traces, cross-family screenshots, and independent Python `Fraction` mathematical oracle. Uses existing catalog and cross-family fixtures; no product demos added. Evidence: `docs/evaluation/geometry/runs/axo-performance-completeness/report.md`.

## Axo Root-Cause Stabilization & Cross-Family Scene3D Acceptance — local, 2026-11-04

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-model.ts` · `frontend/src/simulations/domains/geometry/scene3d-subentities.ts` · `frontend/src/simulations/domains/geometry/scene3d-chart.ts` · `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` · `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` | WeakMap lineage propagation (`registerDerivedSceneParent`, `derivedSceneParentOf`) and full-object-signature WeakMap memoization of `withSubEntities`, `veKhongGian`, `verifySceneMathematicalConsistency`, and `pedagogicalStepList` (`derivedSceneParentOf` 5-hop walk); connected auxiliary focus closure in `auxiliaryHiddenAt` keeping dependent auxiliary segments (`IX`) visible whenever auxiliary point `X` (`cau__ref_pt`) is selected; certified line–plane perpendicularity (`certifiedVerticalDirs` from `line_perp_plane` witnesses in `inspectPolygonMetricCertification` + `deriveExactPolygonMathBasis`) certifying `(SAC)` as a right triangle in `mat-cheo-sac`; exact cylinder/cone/sphere point role priority (`ballAsCenter`, `ballAsRimGiven`, `coneAsApex`, `axialCenterHost` before `heightAsFoot`/`heightAsApex`); secant/tangent/disjoint `sphere_plane_aux` presentation (`Tâm H` vs `Điểm M` vs `Tiếp điểm T` vs `Hình chiếu H`); `normalizeCylinderEnvelopeTitle` normalizing certified tilted right cylinders across catalog/history/workspace; parentheses-safe `stripStudentSpoilerSuffix`; `"Dựng mặt cầu"` surface terminology; and `plane3` Gram-parallel normal-to-line description (`"Đi qua M · vuông góc với OO′"`) | `frontend/src/simulations/domains/geometry/axo-cross-family-scene3d-acceptance.test.tsx`, `frontend/src/code-index-sync.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/styles/global.css` · `frontend/vite.config.ts` | Lease-guarded warm WebGL2 renderer pooling (`acquireSceneWebGLRenderer` / `releaseSceneWebGLRenderer` with `_sharedWebGLRendererInUse` + `clear()`), coalesced end-of-commit `scheduleCommitRender()`, demand-driven RAF `vong`, and 3-chunk production code splitting (`vendor-three`, `geometry-samples`); elimination of synthetic `perp_plane_ray:*` dashed stubs and ungrounded 1-leg `perp_marker` hooks when no in-plane segment/witness-leg exists at the foot; settled initial static sphere mount (`durationMs: 0`) with `isPlaying`-driven `SPHERE_FORMATION_DURATION_MS` replay and immediate Pause settlement (`1/1`-step Play timer preserved); camera invariance across panel open/close/resize (`xuLyDoiCoKhung`, `moPanel`) and post-damping/unmount `baoCaoCameraPose()` flush; synthetic coordinate-boilerplate suppression in `.context-object-card`; and toggleable `#btn-card-hide`, `#btn-card-isolate`, `#dock-visibility-restore-bar` (`#btn-restore-hidden-objects`), plus ref-fresh bounded 30-entry interaction `Undo` (`#btn-undo-interaction`, `Ctrl+Z`/`Cmd+Z`) | `frontend/src/simulations/domains/geometry/axo-cross-family-scene3d-acceptance.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-zup-lifecycle.test.tsx`, `frontend/src/styles/class-coverage.test.ts` |
| `frontend/src/data/offline-catalog.ts` · `frontend/src/components/AxoErrorExperience.tsx` · `frontend/src/App.tsx` · `frontend/src/components/LibraryView.tsx` · `frontend/src/components/SessionCard.tsx` · `frontend/src/state/history.ts` · `frontend/src/state/learner-recovery-snapshot.ts` | Canonical lowercase hyphenated English URL slugs (`CANONICAL_SAMPLE_SLUGS`, `canonicalSlugForSampleId`, `resolveSampleByRouteToken`, `resolveGeometrySampleId`, `data-canonical-slug`) unified across Library, History, and `pushState`/`popstate` with 100% backward-compatible in-place `history.replaceState` normalization for legacy Vietnamese `/simulation/<sampleId>` aliases; raw-JSON `historyStore.list()` memoization; and bounded multi-problem `entries` map (`<= 12` problems, `<= 12 KB`) in `axo:learner-recovery:v1` preserving per-problem step/selection/camera/visibility across `Back`/`Forward` | `frontend/src/simulations/domains/geometry/axo-cross-family-scene3d-acceptance.test.tsx`, `frontend/src/components/axo-runtime-recovery.test.tsx` |

## Axo System-Wide UI/UX Hardening & Final Pedagogical Presentation Audit — local, 2026-11-04

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-student-presentation-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/styles/global.css` | Standardized geometric object presentation contract (`resolveStudentObjectPresentation`: concise canonical `title`, bounded categorical `role` `<= 26` chars, non-duplicating `description`, distinct `evidence`, unbroken compact math tokens `.math-nowrap`, accessible `aria-label` + `title` on entity chips, and explicit `.context-card-close` SVG sizing without `overflow: hidden` masking); viewport/obstacle-clamped canvas tooltip positioning (`computeClampedCanvasTooltipPosition` + post-commit `offsetWidth`/`offsetHeight` measurement); observable Step-1 sphere formation (`SPHERE_FORMATION_DURATION_MS = 1350`) with `replayNonce` replay support; 4-tier auxiliary presentation lifecycle (`StepPresentationTier`: `ACTIVE_PRIMARY`, `ACTIVE_EVIDENCE`, `ORIENTATION_CONTEXT`, `COMPLETED_AUXILIARY`, retiring completed base diagonals `EG/FH` and secant `X/IX` without deleting from `Scene3D`); and $C^1$-continuous `computeProjectedCircleOverlapFactor` (`[0, 1]` smoothstep + temporal smoothing, zero camera-rotation jump discontinuity) | `frontend/src/simulations/domains/geometry/axo-ui-ux-and-pedagogical-presentation-audit.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Axo Final Pedagogical Geometry Hardening & Acceptance Gate — local, 2026-11-04

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | Coalesced Step-1 sphere determination (`I -> IX/IA -> mặt cầu` with real non-authoritative sphere reference point `${id}__ref_pt` `X`, `sphere_foundation_ref`, intra-step formation `sphereFormationRef` / `capNhatVongThamChieuVaHinhThanhMatCau`, and given `A` reuse without extra step split); unified single-orientation `REFERENCE_GREAT_CIRCLE` policy (`normal = [0, 0, 1]`, never spawning a second orthogonal reference circle: 3D geometric coincidence transitions role via `roleTransitionedToObjectId`, 3D near-coincidence hides reference circle, and 2D screen-projected ellipse near-coincidence attenuates/hides via `computeProjectedCircleOverlapFactor` without mutating 3D geometry); canonical `(Tâm; Bán kính)` circle designation (`formatCanonicalCircleDesignation`, zero spoiler leak on `tru-thiet-dien-tron`) & `polygon3` section vertex naming; Step-3 `futureArmAlongRawU` `0°` ray alignment + `companionRayMeta` dynamic bracket-clearance scaling in `datCoGocVuong`; subordinated preservation of certified foundation `⊥` symbols; interior quad-diagonal synthesis (`O__diag_1`, `O__diag_2`) for given/derived height feet; and persistent attenuated auxiliary construction lines (`DISAPPEARING_AUXILIARY_CONSTRUCTION_LINE` guard) | `frontend/src/simulations/domains/geometry/axo-final-pedagogical-geometry-acceptance-gate.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Axo Sphere Pedagogical Visualization & Cross-Family Pre-Integration Audit — local, 2026-11-04

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-model.ts` · `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` · `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` · `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | Generalized `REFERENCE_GREAT_CIRCLE` semantic policy (`resolveSphereReferenceGreatCirclePolicy`, `SphereReferenceGreatCirclePolicy`, `shouldShowSphereReferenceEquator`) in `REFERENCE_GEOMETRY` (`authoritative: false`, labeled `"Đường tròn lớn tham chiếu"`, never `"xích đạo"` without a certified axis): deterministic scene-fixed great circle through `I` with radius `R`, orthogonal reference-plane fallback when a cutting plane/section is near-coincident (`|cos θ| >= 0.94` and `d < 0.35 R`), monotonic visual attenuation (`standalone 0.24/0.14 > cutting plane 0.16/0.095 > intersection circle 0.13/0.075`, `strokeScale 0.27 > 0.23 > 0.20`), removal of floating ungrounded `sphere_pythagoras_*` rays, segment-bound `d(I, (P))` annotation gating (never floating unattached on `I` before `IH` is constructed), and stepwise sphere–plane `ConstructionPlan` + DAG expansion (`(S) -> (P) -> (H, IH) -> (M, IM, HM if M ∈ Q^3) -> (C)`, `4` steps when `M ∉ Q^3` or `d = 0`, unique tangent `H` when `d = R`, fail-closed when `d > R`) | `frontend/src/simulations/domains/geometry/axo-sphere-and-cross-family-pedagogical-gate.test.tsx`, `frontend/src/code-index-sync.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-presentation.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/styles/global.css` | Compact foot-anchored `perp_plane_ray` stubs (`stubTarget <= 0.72` & `<= 0.65 R`, zero backward overhang, step-invariant length), structural `isFoundationPerpRelevantToPrimary` retirement of non-incident foundation `⊥` symbols with `perpWitnessOpacityScale` attenuation (`0.55` on `SUPPORT` planes), explicit 5-state auxiliary plane lifecycle (`classifyAuxiliaryPlanePedagogicalState`: `unborn`, `active_primary`, `used_for_intersection`, `context_only`, `retired_hidden`), and mobile readability hardening (optical `lechOngKinhDoc` `cam.setViewOffset`, symmetric `vungAnToanTuTuyChon`, bounded-solid `1.28 * banKinhKhoi` `line3` camera-fit clamping, `.stage-3d` `58%` / `.study-dock` `42%` mobile split, and step-aware `uuTienNhan` + `locNhanChongNhau`) | `frontend/src/simulations/domains/geometry/axo-sphere-and-cross-family-pedagogical-gate.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Axo Final Pedagogical Visual Audit, Root-Cause Hardening & Regression Gate — local, 2026-11-04

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | Closed-form orthonormal in-plane witness selector `computeOptimalInPlaneWitnessBasis` + `resolveSceneLocalViewRay` + `clampInPlaneRayToPolygon` (maximizing 3D right-angle openness under scene camera ray, sign-invariant under `n -> -n`, non-degenerate when `n || rHat`, clamped inside interior polygon feet, zero backward `0.28` overhang stub on `perp_plane_ray`, and step-invariant cylinder section radius `R` across cutting-plane & section steps); exact rational inclined sphere-plane rim selector (`selectOptimalExactCircleRimDirection`); canonical `ia <= ib` solid-edge & non-collinear `endpoints`-based `segment3` parallel (`∥`) certification with scale-proportional direction-class chevrons (`>` / `>>` / `>>>`), `showParallelWitnessSymbol` step gate, and `capNhatDauSongSong` edge-on hiding; explicit semantic lifecycle fields (`PlaneSectionVisibilityDecision.lifecycleStage`, `showPlaneLabel`, `StepVisualRoleEntry.planeLifecycleStage`, `showObjectLabel`, 1-to-1 `nhanChungDoanHopLe` `showPerpWitnessSymbol` + `witness_leg:` retirement); centered cutting-plane top collar (`hasCutResult`) & `.geo3d-nhan-mp` right-angle clearance; and non-repeating, derivation-specific `buildPedagogicalStepNarration` (`filterDistinctEvidence`) | `frontend/src/simulations/domains/geometry/axo-final-pedagogical-regression-gate.test.tsx`, `frontend/src/code-index-sync.test.ts` |

## Axo System-Wide Pedagogical Presentation Hardening & Regression Audit — local, 2026-11-03

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-student-presentation-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | Shared per-step presentation lifecycle on `StepVisualRoleEntry` (`semanticLayer`, `semanticRole`, `birthStep`, `prerequisites`, `relationToActiveTarget`, `visualPriority`, `keepCondition`, `attenuateCondition`, `hideCondition`, `restorableOnBackwardScrub`, `showPerpWitnessSymbol`, `perpWitnessOpacityScale`); retires un-anchored foundation altitude/axis `perp_marker` + `perp_plane_ray` (`retiredByStepPolicy` in `capNhatGocVuong`) on post-foundation steps while preserving tilted-right vs genuine-oblique cylinder orthogonality (`tru-truc-xien`) and real-edge-anchored `⊥` witnesses; opens plane-perpendicular 90° witness face-on via `[3, -8, 0]`; suppresses redundant `.geo3d-nhan-mp` pill on consolidated low-opacity polyhedral helper planes; and exports 4-dimensional `verifyVisualContinuity` (`geometric`, `semantic`, `visual`, `pedagogical`) | `frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-hardening.test.tsx`, `frontend/src/code-index-sync.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/styles/global.css` | 3-part `PedagogicalNarrationPolicy` (`buildPedagogicalStepNarration`, `canonicalizeSceneFaceTokensInText`, `PedagogicalStepNarration`: `actionTitle`, `conciseRationale`, `detailedEvidence`) synthesizing exact-verified $\mathbb{Q}^3$ polyhedral section rationale, canonicalizing non-standard face tokens (`(ABS)` → `(SAB)`, `(EFS)` → `(SEF)`), consolidating repeated parallel-intersection justifications, and rendering collapsible `[data-step-evidence-toggle]` (`"Xem giải thích"` / `"Thu gọn"`, `.step-evidence-toggle`, `.step-evidence-drawer`, `.step-evidence-item`) in `#dock-steps-ul` without CSS `line-clamp` or character truncation | `frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-hardening.test.tsx`, `frontend/src/styles/class-coverage.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` | `canvasSpatialAnnotationKey` spatial segment deduplication (`segment|u\0v` with distance priority bonus), curved-solid fallback badge retirement once host solid is materialized without a named radius/axis segment, `activeCompletedPolyhedralSectionEdgeKeys` retiring non-section host-polyhedron `GIVEN` edge badges on completed polyhedral `RESULT_SECTION` steps while preserving section-boundary `GIVEN` edges, and `unattached_scalar` readiness in `givenQuantitiesSummary` keeping `#dock-given-params` pills enabled & clickable | `frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-hardening.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-dimension-reliability.test.tsx` |

## Axo System-Wide Semantic Construction Hardening & Cross-Family Reliability — local, 2026-11-03

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-student-presentation-policy.ts` · `frontend/src/components/SimulationWorkspace.tsx` | Unified WeakMap-cached `SemanticConstructionContract` (`getSemanticConstructionContract`, `resolveSemanticObjectContract`, `SemanticObjectContract`, `CertifiedGeometricRelation`) derived over exact $\mathbb{Q}^3$ (`exactSceneOriginOf`) without mutating `Scene3D`: classifies `geometricType`, `semanticRole` (`UnifiedSemanticObjectRole`), `provenance` (`CanonicalMathProvenance`: `GIVEN`, `DERIVED_VERIFIED`, `ILLUSTRATIVE`, `UNDERDETERMINED`, `INVALID`), `determinacy` (`SemanticDeterminacy`: `EXACT_DETERMINED`, `ILLUSTRATIVE_GAUGE`, `UNDERDETERMINED`, `CONTRADICTORY`), `informationCategory` (`UnifiedInformationCategory`: `GIVEN_FACT`, `CONSTRUCTION_RELATION`, `INTERNAL_MATH_RESULT`), `visibilityLifecycle` (`SemanticVisibilityLifecycle`), `prerequisiteIds`, `visualPriorityTier`, and `verifiedRelations` (`CertifiedGeometricRelation["kind"]`: `line_perp_plane`, `line_perp_line`, `common_perpendicular`, `parallel`, `incidence`, `tangent_sphere_plane`, `secant_sphere_plane`); eliminates ID-suffix/title/vertex-name/Vietnamese-label heuristics via structural helpers (`isTwoBasePolyhedronSolid`, `isPolyhedronOppositeTopBasePolygon`, `isPolyhedronLateralOrAuxFacePolygon`, `isSecondaryCutCurvedSolid`, `isIntersectionLineOrSegment`, `sanitizeStudentDescriptorText`); splices atomic `CREATE` events + `D4` DAG prerequisites for tangent sphere–plane ($d = R$, ordering sphere & plane $\prec$ $H$ $\prec$ $IH \perp (P)$) with exact isometric-orthogonal `uTangentExact`; and narrates 1-common-point + parallel-edge plane–plane intersections (`d = (SAB) ∩ (SCD)`) | `frontend/src/simulations/domains/geometry/axo-semantic-construction-hardening.test.tsx`, `frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-policy.test.tsx`, `frontend/src/code-index-sync.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | `annotationsAt` `bySubjectKey` deduplication and `certifiedHybridGivenDimensions` / `certifiedCuttingPlaneDistanceGivens` preventing `view.hiddenIds`-masked `result`/`intermediate` quantities from shadowing or evicting visible `GIVEN_FACT` dimensions; structural foot/endpoint witness deduplication in `scene3d-view.tsx::vatNhanChung` (preserving pure renderer boundary with zero vector math in `scene3d-view.tsx`); and `RESULT_SECTION` circular section stroke hierarchy (`0.40 > 0.36 BASE_REGION > 0.27 REFERENCE_EQUATOR`) | `frontend/src/simulations/domains/geometry/axo-semantic-construction-hardening.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-annotations.test.ts`, `frontend/src/simulations/domains/geometry/scene3d.test.tsx` |

## Axo Root-Cause Pedagogical Simulation Repair & Cross-Family Verification — local, 2026-11-03

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-student-presentation-policy.ts` · `frontend/src/components/SimulationWorkspace.tsx` | Explicit 5-part student simulation information policy (`SimulationInformationCategory`: `GIVEN_FACT`, `CONSTRUCTION_OBJECT`, `GEOMETRIC_CONSTRUCTION_RELATION`, `INTERNAL_MATH_RESULT`; `classifySimulationEntityCategory`; `evaluateStudentPresentationPolicy`) separating internal Engine verification (`goalCompletion`, `phanTichToanHocCuaCanh`, `coherentFormula`) from student simulation presentation: suppresses automatic `#dock-math-results` (`"KẾT QUẢ TOÁN HỌC"` / `"Đã xác minh"`), derived/intermediate numeric readouts on 3D annotations (`annotationView.hiddenIds`) and `#dock-context-object-mount`, while preserving all `GIVEN` facts, all simulated geometric targets (`section`, `circle3`, `ellipse3`, intersection `line3`, perpendicular distance `segment3`), and diagnostic notices (`status !== "reached"`) | `frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-policy.test.tsx`, `frontend/src/simulations/domains/geometry/axo-reliability-gate.test.tsx`, `frontend/src/code-index-sync.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` | Exact metric orthogonal projection (`projectPointOntoPlaneExact` over $\mathbb{Q}^3$ + `chart_metric`) for sphere–plane foot `H` and perpendicular segment `IH ⊥ (P)`: attaches `H` + `IH` to the cutting-plane step (`planeEvIdx`) and keeps them visible through the circular section step (`scene3d-auxiliary.ts`), handles secant (`0 < d² < R²`), great circle (`d² = 0`), tangent plane (`d² = R²`), and fail-closed non-intersecting plane (`d² > R²`), absorbs pure `MEASURE` steps into visual scaffolding without emitting `conclude_and_calculate` answer text, and removes algebraic formula leaks (`R² = d² + r²`, `r = R`, `b = R`) from step narration and tooltips | `frontend/src/simulations/domains/geometry/axo-pedagogical-presentation-policy.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-hybrid-generalization.test.tsx` |

## Axo Master Frontend Continuation: Runtime Recovery, Provenance Discipline & Cross-Family Reliability — local, 2026-11-02

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/state/learner-recovery-snapshot.ts` | Schema-versioned (`schemaVersion: 1`), TTL-bounded (`30 min`), size-capped (`<= 4 KB`) `sessionStorage` learner state snapshot (`saveLearnerRecoverySnapshot`, `loadLearnerRecoverySnapshot`, `clearLearnerRecoverySnapshot`, `sanitizeCameraSnapshot`) preserving `stepIndex`, `selectedId`, display layer toggles/opacities, finite camera pose, `dockCollapsed`, and `mobileViewMode` across runtime recovery without corrupting incompatible state | `frontend/src/components/axo-runtime-recovery.test.tsx` |
| `frontend/src/components/ErrorBoundary.tsx` · `frontend/src/App.tsx` · `frontend/src/llm/client.ts` | Condition-based `ErrorBoundary` auto-recovery on verified Vite HMR (`vite:afterUpdate`, capped at `MAX_HMR_AUTO_RECOVERIES = 2`, paused when hidden) and route/problem `resetKey` transitions (`AppRoot` location key + `popstate` sync); bounded exponential backoff retry (`postJsonWithBoundedRetry`, `maxRetries = 2`) in `analyzeViaServer` strictly for transient `TypeError` network failures and HTTP `502`/`504` | `frontend/src/components/axo-runtime-recovery.test.tsx`, `frontend/src/components/error-boundary.test.tsx`, `frontend/src/llm/offline-guard.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/styles/global.css` | `WebglLifecyclePhase` (`healthy` / `recovering` / `failed`) + `webglEpoch` GPU resource disposal and automatic context re-initialization on `webglcontextrestored` (capped at `MAX_WEBGL_AUTO_RESTORES = 2` with `4500ms` timeout); viewer-scoped `<ErrorBoundary mien="scene3d-viewer">` isolating Three.js/viewer crashes inside `#stage-3d-box` while keeping Header and Study Dock (`#ws-dock`, `#dock-prob-statement`, `#dock-steps-ul`) intact; compact borderless `AxoViewerRecoverySurface` (`"Đang khôi phục mô phỏng"`) and flat stage error surfaces | `frontend/src/components/axo-runtime-recovery.test.tsx`, `frontend/src/components/axo-error-experience.test.tsx` |
| `frontend/src/simulations/domains/geometry/simulation-error-classifier.ts` · `frontend/src/components/AxoErrorExperience.tsx` | Pure deterministic simulation failure classifier (`classifySimulationError`, `shouldOmitDockConstructionSteps`, `ensureMutableSceneForAttachment`, `SimulationErrorCategory`: `invalid_scene_data` / `geometry_contradiction` / `unsupported_simulation` / `renderer_runtime_failure`, `SimulationErrorCode`: `SCENE_INVALID_SCHEMA` / `SCENE_UNAVAILABLE` / `GEOMETRY_CONTRADICTION` / `UNSUPPORTED_SIMULATION` / `WEBGL_INIT_FAILED` / `WEBGL_CONTEXT_LOST` / `VIEWER_RENDER_CRASH`): separates bounded `renderer_runtime_failure` (WebGL context/init/viewer boundary, auto-retry cap 2 with non-reload remount) from non-recoverable data/geometry/unsupported errors, suppressing stage navigation/manual retry buttons and `#ws-dock` Steps on non-recoverable failures | `frontend/src/simulations/domains/geometry/simulation-error-recovery.test.tsx`, `frontend/src/components/axo-error-experience.test.tsx`, `frontend/src/components/axo-error-navigation-matrix.test.tsx` |
| `frontend/src/simulations/domains/geometry/scene3d-model.ts` · `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` · `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` | `inspectScene3DPayloadIntegrity` deep structural/Exact fraction guard via `toNumber`; `classifyQuantityProvenance` (`GIVEN`, `CERTIFIED_DERIVED`, `UNVERIFIED`, `DISPLAY_ONLY`) blocking `length_unit.is_given === false` (`a = 1`) and illustrative/unlisted `free` quantities from `GIVEN`; `certifiedHybridGivenDimensions` reading Adapter `/4` `source_provenance` (`segment_length`, `regular_polygon.side`) without mutating `envelope.scene3d`; `AnnotationView.hideGiven` wiring for `#chk-dimensions`; and `formatQuantityCompactReadout` / `buildGoalCompletionSummary` preserving symbolic expressions (`2a`, `4a`) | `frontend/src/simulations/domains/geometry/scene3d-cross-family-audit.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-continuation-provenance-symbolic.test.tsx` |

## Closed input contract — research NOT_READY (committed 2026-10-30)

CIC-D1 (`717f8b2b`): `typed_fact_next.py::_validate_goal_target` refuses `solid`/`solid_id` beside geometric target operands (`INVALID_MATH_GOAL`, /1 and /2); `measurement_operands` removed — Bridge `_distance_question`/`_angle_question` read `g.target` (locked V2 exact key sets). Tests `backend/tests/geometry/test_cic_d1_locked_contract.py` (registered cases `closed-input-contract/cic-d1-contract-recovery/cases.json`, N2 v2 ownership, CIC-D1 mutants); tools `cic-d1-contract-recovery/tools/cases.py`, `record_abc.py`, `record_d.py` (historical receipts). F1/F2 continuation: exact scope-only alternatives; `canonical_vertex_ref` reuses qualified refs, solid vertex bindings and derived parents; `_validate_goal_identities` rejects repeated canonical operands at the payload boundary on /1 and /2. Ownership stays in S8. Tests `test_target_grammar_identity_recovery.py`; append-only evidence and tools in `cic-d1-contract-recovery/target-grammar-identity-recovery/`. No new product module. Publication blocked; prism radius/lateral-area internal error unresolved; no readiness/freeze/T3 claim.

Acceptance manifest v2 (`closed-input-contract/source-grammar-adjudication/acceptance-manifest.json`): `test_closed_input_contract.py::test_supported_positive_scope_aliases` reads the SHA-registered `supported-positive-controls.json`; `backend/tests/geometry/source_grammar_pending_diagnostics.py` (explicit path only, not collected by default) holds the four `PENDING_SOURCE_GRAMMAR_SUPPORT` controls. Run tools `source-grammar-adjudication/tools/controls.py` (build/run qualification), `gates_v2.py` (gates/replay), `probe_distance_scope.py` (CIC-D1). Gate D stop: `_validate_goal_target` admits scope keys inside geometric targets, conflicting with locked V2 distance `target8`.

### Earlier layer (2026-10-29, then uncommitted)

`typed_fact_next.py`: `KIND_ALLOWED_FIELDS`, `GOAL_OPERAND_SHAPES`, `GOAL_TARGET_ALTERNATIVES`, `ClosedNextModel._closed_kind_fields`, `_validate_goal_target`, `measurement_scope`, `measurement_operands` (removed in CIC-D1 `717f8b2b`). Bridge `_kiem_pham_vi_tien_de` now checks canonical/qualified ownership before capabilities; Adapter3 `_preflight_curved_relations` and derived scope map. Tests `test_closed_input_contract.py`, census `target_keys_in_source`, append-only `closed-input-contract/schema-census-v3.json`. Gate A FAIL on four supplemental source controls; no freeze/T3. Run `docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/report.md`. No new product module.

## W3-F2 ratio/projection source readers — local WIP NOT_READY (2026-10-29)

`backend/app/simulation/geometry_functions/registry.py` (provisional /21): `_NOI_TY_SO` extends `_TY_SO`/`_ty_so_khop` exact ratio checking; `_chan_duong_cao_dung_nguon` binds explicit plane-altitude definitions. Recovery `d9498f83` adds a general opposite-prism-base projection contradiction. `typed_fact_next_bridge.py::_kiem_pham_vi_tien_de` reuses typed argument tables and solid identities (resolved only through `typed_fact_next.py::canonical_vertex_ref`, the sole identity authority, since hybrid-master Task 1) to validate explicit/optional scope, constructed-point ownership and explicit shared-face compatibility before translation; `validated_premise_scopes` retains source quotes under receipt `typed-fact-next-scope/1`. Adapter3 `_shared_source_gate` falls back only for typed capability codes `_LEGACY_BRIDGE_CAPABILITIES` / `_LEGACY_PLANNER_CAPABILITIES` (semantic refusals terminal); `_Adapter3Compiler.resolve_ref` resolves only inside an explicit scope. Solid-valued operands vs declared scope: Bridge `_pham_vi_khoi` (premise `solid`, volume goal) and `_Adapter3Compiler._scoped_solid_name` (height, altitude, volume and section-area goals) — unknown scope `UNKNOWN_SOLID_ID`, conflict `SOURCE_OBJECT_MISMATCH`. Declared-scope policy for every route: `typed_fact_next.py::_validate_declared_solid_scope` (rules R1–R6, called from `TypedFactNextPayload._validate_payload`; helpers `_solid_aliases`, `_qualified_refs`); Bridge `_kiem_pham_vi_tien_de` also binds measurement-goal operands and is run by Adapter3 before `_run_curved_route`. Closure (`1262fbd5`): `split_edge_key` (edge keys with hyphenated ids), `scope_records` (one enumeration of every scoped object, iterated by schema rules S5–S7/S10 and Bridge S8), `resolve_solid_name`, `constructed_names`, `GOAL_OPERAND_KEYS`, `CONSTRUCTED_OUTPUTS` (moved from the Bridge); rule ids S1–S11 in `unified-solid-scope-closure/architecture-amendment.md`. Census: `backend/tests/geometry/scope_field_census.py` + coverage gate in `test_scope_census_closure.py`. **NOT_READY:** N1–N4 in `unified-solid-scope-closure/pre-freeze-review.md`. Tests: `test_scope_census_closure.py`, `test_unified_solid_scope.py`, `test_adapter3_fallback_safety.py`. Tests: `test_ratio_projection_language.py`, `test_premise_scope_recovery.py` (28 pass/1 fail), F1 and bridge/adapter compatibility. Run `docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/`: immutable original report/review/takeover; recovery `tools/capture_safety_stop.py`, `final-report.md`, `correction-addendum.md`, `final-handoff.md`. No new product module or Planner/kernel change. Do not inherit W3-F1 T3; Gate A STOP needs Owner expansion to Adapter3.

## W3-F1 cross-sentence plane grounding (integrated on main under Owner GO, 2026-10-28)

`backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` (`_mat_fact`, `_v2_plane_def_quotes`),
`backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/18`: `_mat_qua_diem`, `_mat_vuong_duong`, `_cau_hoi`),
and `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/20`: `mat_song_song_dung_nguon`, `_td_mat_truoc_khoi`,
`_NOI_QUAN_HE_MAT`, `_QUA_HAI_DUONG`, `_DIEM_TRUOC_HAI_DUONG`, `_het_dinh_nghia`, `_ALL_PLANE_DEF_MAU`) implement Grounded
Cross-Sentence Plane Reference Resolution for `MAT_SONG_SONG`, `MAT_HAI_DUONG`, and `MAT_VUONG_DUONG` together with compound
`section_and_area` grounding. Enforces unique non-imperative plane-definition sentence binding across `_ALL_PLANE_DEF_MAU`,
rejects missing/contradictory/duplicate plane definitions (`SOURCE_OBJECT_MISMATCH`) and unasked area goals (`NOT_ASKED_IN_SOURCE`),
and closes `W3-F1` (`0/24` remaining `SOURCE_OBJECT_MISMATCH` on Holdout Wave 3). Tests: `backend/tests/geometry/test_w3_f1_cross_sentence_plane_grounding.py`.
Run: `docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/`.

## Independent Holdout Wave 3 evaluation harness & oracle (historical evaluation integrated on main, 2026-10-28)

Run `docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/` (`INDEPENDENT_HOLDOUT_WAVE3_EXECUTED`, no product change, freeze `1170ca16…` MATCH):
- `docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/tools/evaluate_holdout_wave3.py`: preregistered Track A/B/C evaluator fixing the Wave 2 `W2-A10` polygon-index lookup defect via `_find_point_xyz` (`_norm_label` for `A'`, `A′`, `A_prime`), exact `Fraction` coordinate matching, Category B `ordinal` vs coordinate index consistency check, and strict non-zero fallback guard.
- `docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/tools/test_evaluate_holdout_wave3.py`: 24 synthetic + 10-mutation qualification suite (`verification/scorer-qualification-receipt.json`).
- `docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/tools/dedup_check_wave3.py` & `tools/audit_curator_log.py`: 9-dimensional semantic/structural deduplication and Curator transcript firewall auditor.
- `docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/oracle/oracle_holdout_wave3.py`: standalone pure-`Fraction` 3D geometry section and Lagrange area² oracle (`0` product imports).

## W2-M5 Adapter /4 Category A identity repair (integrated on main, 2026-10-28)

`backend/app/ai/adapter4_route.py` (`_validate_sections`, `_polygon_area_squared`) canonicalizes Category A (`DINH_CAT_CANH`)
section vertex, edge-endpoint, solid-vertex, and `declared_boundary` lookups into `scene3d["objects"]` via one-way `ir_name`
while enforcing learner-facing `"A′"` notation (rejecting `"_prime"` leaks), strict Category A/B separation, exact `Fraction`
edge collinearity parameter $t \in [0, 1]$, cyclic face adjacency, coplanarity/convexity, and `final_memory` area-squared
agreement. Closes `W2-M5` on `W2-A07` and `W2-A10`. Tests: `backend/tests/geometry/test_w2_m5_adapter4_category_a_identity.py`.
Run: `docs/evaluation/geometry/runs/hybrid-v2-w2-m5-adapter4-category-a-identity-repair/`.

## W2-M4 exact radical normalization (integrated on main, 2026-10-28)

`backend/app/simulation/geometry/radical.py` normalizes square factors before enforcing `MAX_RADICAND = 10**12`
in `radical(coeff, radicand)` (guarded by `MAX_UNREDUCED_RADICAND = 10**24` and bounded prime factor base $d^3 \le 10^{12}$
in `_tach_binh_phuong`, with `sqrt_rational` delegating to `radical(Fraction(1, q), p * q)`). Closes `ACCEPTANCE-1` (`DEV-1-3`)
and `W2-M4` (`W2-A04`) while preserving `MAX_RADICAND = 10**12`, `MAX_DENOMINATOR = 10**9`, and fail-closed `RadicalDomainError`
on genuine unreduced or float-approximated radicands (`N04_regular_hexagon`). Tests: `backend/tests/geometry/test_radical_domain.py`,
`backend/tests/geometry/test_source_gate_language.py`. Run: `docs/evaluation/geometry/runs/hybrid-v2-w2-m4-exact-radical-normalization/`.

## Source Gate language repair (local research, 2026-10-28)

Registry /19 in `backend/app/simulation/geometry_functions/registry.py` extends `_TY_SO` / `_ty_so_khop`
to inverted Vietnamese edge-point definitions. `_ty_so_tron_cau` reuses that exact solver for complete
premise coverage in `_doc_phep_dung_cau_hoi` and `_kiem_nguon_dong`. Projection target noun “đỉnh”
requires the image to be a vertex of the unique source solid owning the projection operands.
Generic/oblique prism and standalone right-angle premises still use existing binding/kind checks.
Tests: `backend/tests/geometry/test_source_gate_language.py`, existing I-1, two-line and Category A/B suites.
Run-local builders/evaluator/adjudicator/replay: `docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/tools/`.
Product scope: Registry only. Locked development acceptance remains unmet at excluded W2-M4; see run report.

## Windows offline watchdog recovery (local, 2026-10-26)

`backend/scripts/run_schema_contract_offline.py::invoke` uses `windows_process_job.WindowsJobProcess` on Windows 10+ to attach each offline command atomically to a kill-on-close Job Object before execution, inherit ownership across descendants, and check zero active members after bounded cleanup. Normal exit and timeout/failure taxonomy are preserved; POSIX retains process groups. `test_windows_process_job.py` covers real process handles, descendants/parent-exit races and OS-failure injection; `test_schema_contract_offline.py` preserves matrix failure persistence. Run-local `hybrid-v2-after-main-integration/tools/run_t3.py` persists UTF-8 receipts before ASCII-safe console output (`test_t3_recovery_receipt.py`). No product/cache/default or renderer change. Evidence: `docs/evaluation/geometry/runs/hybrid-v2-after-main-integration/`.

## Final sphere stroke hierarchy (local candidate, 2026-10-26; Owner review pending)

`scene3d-edge-visibility.ts::dongBoNetDayManHinh` gives only `sphere_silhouette:*` a 0.65× edge width. `scene3d-view.tsx::buildObject3D` increases the sphere's non-authoritative reference-equator ribbon to 0.27× its radius and darkens only the visible arc toward the existing edge color; the hidden arc retains `hiddenEdge` and its existing opacity. Tangent placement, camera visibility, and true section geometry are unchanged. `scene3d-curved-transitions.test.ts` checks the hierarchy at desktop/mobile sizes and against a real rim. Run `docs/evaluation/geometry/runs/sphere-visual-polish/`.

## Claude-to-Codex Hybrid V2 continuation (local, 2026-10-26)

`geometry_functions/typed_fact_next_bridge.py::_angle_question` maps V2 line/plane/dihedral angle goals onto existing planner operations. `engine.py` (/12) uses Registry `_cum_hoi` spans and an exact scalar triple product for declared-skew consistency. `adapter4_route.py::build_adapter4_response` preserves verbatim planner quotes after canonical equivalence with verified calls and strict source checks.
`hybrid_offline.py::run_local_replay`, `main.py::_hybrid_v2_local/_analyze_hybrid_v2_local` and `llm/client.ts::docPhanHoiPhanTich` connect loopback-only offline /api/analyze to the existing /4 reader/store, before cache; images refuse before ingestion. Default LLM_ONLY/cache130 retained. `b3-distance-browser-e2e.mjs --analyze` reuses the real UI/HTTP route, with auth network-idle and durable failure receipts. No new product module/dependency. Report: `docs/evaluation/geometry/runs/claude-to-codex-takeover/report.md`.


## Scene3D Codex takeover (local candidate, 2026-10-26)

`scene3d-edge-visibility.ts::createWorldPointOcclusionTest` compiles solid triangles lazily for true conic sampling;
`curvedSurfaceTangentTurns` seeds host-sphere/cylinder/cone tangencies using the normal equation in primitive coordinates.
`scene3d-view.tsx` refines curve transitions, caches against rim/occluder transforms, reuses camera-independent buffers,
and presents one non-authoritative great-circle reference for standalone spheres (suppressed for plane/section scenes).
No new product module or dependency. `scene3d-curved-transitions.test.ts` covers analytic cylinder tangency, near-tangent
short sphere arcs, transform invalidation, source immutability and buffer reuse. The obsolete zero-reference sphere unit
policy is updated to the Owner's P3.3; locked Official Visual oracles are unchanged.
Run and limitations: `docs/evaluation/geometry/runs/scene3d-codex-takeover/handoff.md`.

## Final Scene3D acceptance (local proposal, 2026-10-25)

`frontend/scripts/section-role-oracle-v2.mjs` extends the proposed pixel evaluator with source-conic sampling independent
of renderer tessellation/frame, local ink-gap checks and strict observability/source eligibility. It reuses V1
`assessSectionRole`, `distanceToComposite`, `project` and validated polygon visibility; it does not replace the locked gate.
`otherSectionBoundariesWorldV2` includes polygon3 and propagates unsupported regions. Hidden polygons without a dash-gap
bound are UNCERTIFIABLE. `section-role-oracle-v2.node-test.mjs`: 18 added regressions; existing V1 22 unchanged.
`frontend/scripts/section-role-browser-probe.mjs --v2` compares locked hue predicate / V1 / V2 on the same hashed captures;
`frontend/scripts/rescore-section-roles.mjs` replays captured pixels with revised proposed rules in a fresh receipt.
`frontend/scripts/scene3d-motion-probe.mjs` records existing OrbitControls, source labels, CPU per frame and mixed-sequence
WebGL creations; `--controls-only` verifies exact label negative controls and selection transitions. Timing and jump flags
are observations, not performance/continuity certificates. Run `docs/evaluation/geometry/runs/scene3d-final-acceptance/`.
No new product module, dependency, backend or Hybrid implementation. Official Suite stays 7/8; product b8b3311b unchanged.

## Scene3D visual correction (local candidate, 2026-10-25)

`frontend/src/simulations/domains/geometry/scene3d-edge-visibility.ts` reuses `diemVanhCongBiChe` for bounded ray/ball,
cylinder and cone intersections, including axial caps and cone slope. `classifyWorldSegmentVisibility` accepts
`curved_occluders` (free segments and curve rims); polyhedron edges (`classifySolidEdgeVisibility`) follow solid faces
only, so an enclosing curved solid does not dash an inscribed polyhedron. Inverse presentation matrices preserve local
primitive geometry. `updateCurvedSolidSilhouette` updates camera-tangent sphere contours and cylinder/cone generators
only (hidden until first placed); no facts enter the backend. `scene3d-view.tsx` reuses its existing circle rim and span
pools for physical base rims, distinguishes hover from selection, and resets hover on scene replacement.
`datKhoiCongKhongChe` keeps a secondary curved solid's silhouette while removing it from occluders;
`boVanhDayTrung` drops a curved solid's own cap rim when the scene already has a backend `circle3` with the same
centre, radius and axis, comparing unrounded numbers (one visual owner per boundary; the circle's own step decides; the
workspace passes only circles the user has not hidden or isolated away, at the solid's display translation). `themNetVanh` adds a 1px stroke,
sharing the ribbon material, to every circle/ellipse rim so it cannot vanish edge-on; the front rim material is in the
transparent queue so `renderOrder` draws it over solid outlines. `Scene3DExplorer.tsx`: in Mode B the inspector links
to «Phân tích toán học» by entity identity instead of repeating a value; final results stay hidden only in Mode A
(`dapAnAn`). The «Kết quả» value and the selected result's canvas annotation are shown in Mode B, as the locked suite's
`mode_b_reveal` / `selection_per_quantity` require.

`frontend/scripts/section-role-oracle.mjs` remains a supplemental proposal: per-edge checks, CIE76 against declared
palette alpha composites, per-other-section ownership, cone normals and inverse camera-model transforms; curve hidden
parts scored per maximal arc; three-way verdict PASS / FAIL / UNCERTIFIABLE (unobservable ≠ pass).
`section-role-browser-probe.mjs` records stable camera frames and explicit incomplete-run failures, and counts a fault
as detected only on views certified unfaulted.
Regressions extend `scene3d-unified-materials.test.ts`, `visual-closure.test.tsx`, `simulation-coverage-fixes.test.tsx`,
`scene3d-focus-mode.test.tsx` and `section-role-oracle.node-test.mjs`. No new product module or dependency.
Run: `docs/evaluation/geometry/runs/scene3d-visual-correction/plan.md`.

## Axo Master Frontend Continuation: Provenance, Symbolic Annotations & Hybrid Readiness — local, 2026-11-02

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` · `frontend/src/simulations/domains/geometry/scene3d-model.ts` · `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | Enforces strict provenance (`GIVEN` / `DERIVED_VERIFIED` / `ILLUSTRATIVE_CHOICE`) in `classifyPolygonShapeWithProvenance` without promoting illustrative coordinates or `chart_metric`; preserves exact/symbolic quantities (`2a`, `4a`, `√5`, fractions, multi-param, angles) via `chuoiHienThiChinhXac` + `isVerifiedGivenQuantity` while blocking ungrounded/misbound quantities; retires `plane_perpendicular_to_line` circumscribed-sphere scaffolds (`mp_cau_*`, `dt_cau_*`, `truc_cau_*`) after sphere formation; and keeps standalone sphere reference equators visually subordinate (`0x475569` / `0.46`) to `RESULT_SECTION` circles | `frontend/src/simulations/domains/geometry/scene3d-continuation-provenance-symbolic.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-curved-transitions.test.ts` |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` | Validates real Backend Adapter `/4` `source_provenance` (`{ id, fn, args, quotes }`), 4-layer `geometric-relation-certificate/1` (`SOURCE_GROUNDING_PROOF`, `GEOMETRIC_RELATION_PROOF`, `KERNEL_EXECUTION_PROOF`, `RESULT_CERTIFICATE`), `SL-1` `answers: {}`, and `SL-2` `route-d-clarification/1` while attaching `hybrid` view to `scene3d` via `WeakMap` (`attachHybridViewToScene`) without mutating envelopes or exposing internal `a = 1 đơn vị dựng` normalization text | `frontend/src/components/hybrid-continuation-compatibility.test.tsx` |

## Axo Scene3D Visual Scaffolding & Construction Semantic Reliability — local, 2026-10-31

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` · `frontend/src/simulations/domains/geometry/scene3d-model.ts` | Bounds multi-plane studied patches via `computeBoundedStudiedPlanePolygon` without mutating plane equations; attenuates coexisting studied-plane opacity via `resolvePlaneSectionVisibility`; exposes verified `AUXILIARY`/`DERIVED` (`authoritative: false`) explanatory relations (`expandVerifiedExplanatoryRelations`: sphere–plane `H`, `IH`, `r`, `R` with irrational-`r` dashed reference fallback and plane–plane common point `O = AC ∩ BD`); bounds plane–plane intersection line span (`resolveLineDisplaySpan`); highlights exact carrier edges (`SC` for midpoint `P`) at intermediate steps; and formats/groups Study Dock step entities via `formatCompactEntityChipLabel` + `buildStepEntityGroups` | `frontend/src/simulations/domains/geometry/scene3d-hybrid-generalization.test.tsx`, `frontend/src/simulations/domains/geometry/scene3d-auxiliary.test.ts` |
| `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/styles/global.css` | Renders 3-tier Study Dock `#dock-entities-pills` (`primary` active-step targets, `context` direct prerequisites, and collapsible `other` background/auxiliary entities via `#btn-dock-entities-more`) without duplicate chips, scalar quantity noise, or future-step leakage | `frontend/src/simulations/domains/geometry/scene3d-hybrid-generalization.test.tsx`, `frontend/src/components/phase-b-views.test.tsx`, `frontend/src/styles/class-coverage.test.ts` |

## Axo Scene3D Restoration & Hybrid Pedagogical Construction Audit — local, 2026-10-31

| Path | Owns | Locked by |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` | Restores single simulation-first pedagogical step construction across all supported families: `expandPrimaryCurvedFoundation` (decomposes primary cylinders, cones, and rim-anchored spheres into axis/center-line, base radius, base circles, and lateral shell without inventing premises), `inspectAxialCurvedOrthogonality` + `classifyCurvedSegmentRole` (distinguishes right-cylinder axis vs oblique center-line vs perpendicular altitude vs radius/generator), `verifySceneMathematicalConsistency` Cases 1–5 (midpoint section, oblique pyramid, exterior intersection, curved conic sections, and oblique-cylinder guard), `isIntersectionLineOrSegment` (detects plane–plane intersection lines without inspecting `producer`), `isDuplicateOfSolidFace` (hides intrinsic curved cap planes and untargeted projection face-carrier planes), and undeclared/regular tetrahedron + regular $n$-gon + centroid narration | `frontend/src/simulations/domains/geometry/scene3d-hybrid-generalization.test.tsx`, `frontend/src/simulations/domains/geometry/semantic-dumb-frontend.test.ts` |
| `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/styles/global.css` | Removes Guided Practice mode/tabs/quizzes/step-locks cleanly while preserving non-shrinking Adaptive Header hysteresis, `matphang.html` semantic visual parity, verified math tooltips, layer visibility toggles, and accurate `Hình lăng trụ` / `Tứ diện` scene badges | `frontend/src/simulations/domains/geometry/scene3d-hybrid-generalization.test.tsx` |
| ⛔ đã gỡ khi tích hợp Hybrid `/4` (axo-hybrid4-integration-reliability): Adapter `/3` curved ordering / oblique-cylinder refusal and its tests (`adapter3_simulation.py`, `test_hybrid_e2e_generalization.py`, `test_construction_integrity_audit.py`) | Retired with the module on `main`; oblique cylinder, 15π and square-certificate invariants are covered by `main`'s Hybrid `/4` suites (e.g. `backend/tests/geometry/test_curved_foundation.py`). The Axo `"oblique_cylinder"` `SolidSpec` literal was NOT carried into `typed_fact_next.py` (it would change the extraction surface). | — |

## Sphere source authority + integration — local, 2026-10-25

Runs `docs/evaluation/geometry/runs/sphere-sample-source-authority/` and `docs/evaluation/geometry/runs/visual-b3-sphere-integration/`.
`backend/app/simulation/semantic_program/formation.py` `_vai_cua` collector: a plane that is a source of an `intersect_plane_curved*` result is `CONSTRUCT_CUTTING_OBJECT` (as for polyhedral sections). `backend/app/simulation/semantic_program/display_names.py` `_CACH_GOI_DAI_LUONG`: curved solids declared by a radius/height quantity are named by their point sources only. `backend/scripts/build_geometry_samples.py` `DU_KIEN`: InputFacts of the offline samples (source-given scalars). Oracle layer `docs/evaluation/geometry/runs/sphere-sample-source-authority/oracle_scalar_radius.py` over the hash-locked step-math oracle. `frontend/vite.config.ts` `cacheDir: ".vite-cache"`: one Vite/vitest cache per checkout (shared `node_modules` through junctions made the default `node_modules/.vite` an ACL conflict; `docs/evaluation/geometry/runs/visual-b3-sphere-integration/VITE_DEV_SERVER_EPERM_FIX.md`). Locked by `backend/tests/geometry/test_sphere_sample_source_authority.py`, backend/tests/test_cache_curved_cutting_plane_invalidation.py (retired in Hybrid cutover), `frontend/src/simulations/domains/geometry/scene3d-auxiliary.test.ts` › "mặt phẳng cắt khối cong".

## F2 role-aware oracle proposal + B3 distance browser acceptance — local, 2026-10-25

Runs `docs/evaluation/geometry/runs/f2-role-aware-oracle/` and `docs/evaluation/geometry/runs/b3-distance-browser-e2e/`.

| Path | Owns | Locked by |
|---|---|---|
| `frontend/scripts/section-role-oracle.mjs` | PROPOSED per-object section check for Owner policy F2 (cobalt boundary of the selected section per projected edge, terracotta fill in the shrunk interior, cobalt pixels owned by that boundary); `sectionBoundaryWorld` (polygon / circle / ellipse boundary with front/behind-shell flag), `project`. Reuses the locked `phanLoaiSac` + `DAI_SAC_VAI_TRO`; NOT wired into the official suite | `frontend/scripts/section-role-oracle.node-test.mjs` (synthetic frames) |
| `frontend/scripts/section-role-oracle.node-test.mjs` | synthetic pass / fault frames for the oracle above (missing / wrong-colour boundary, fill recoloured, cobalt on another object, overlays, hidden-edge threshold) | `node --test` |
| `frontend/scripts/section-role-browser-probe.mjs` | real-Chrome probe: selects the target from «Phân tích toán học», scores baseline and faults injected at page start (line/mesh uniform swaps, fill hook, wrong click) | run receipt |
| `frontend/scripts/b3-distance-browser-e2e.mjs` | /4 distance acceptance through `docPhanHoiHybrid`: answer-tied witness drawn when provided, Mode A hidden, Mode B once, value² = fixture oracle, inspector adds no number, refusals without scene | run receipt |

`scene3d-view.tsx` ellipse branch: the rim band normal is `major_dir × minor_dir` (was the envelope `normal`; a left-handed frame put the band outside the curve). Locked by `scene3d-unified-materials.test.ts` › "ellipse rim band orientation".

## Visual closure / Hybrid readiness — local, 2026-10-25

Run `docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/`. Reused `Scene3DExplorer` (analysis formula shown once; the analysis paragraph has its own class `geo3d-phan-tich-cong-thuc`), `buildObject3D` (selected section/SECTION_REGION boundary cobalt, fill stays terracotta), existing picking for transient hover, existing Registry/Planner/Engine. New regression `frontend/src/simulations/domains/geometry/visual-closure.test.tsx` owns F1/F2/hover/sphere-loop checks. No new Geometry Function, no parallel engine.

## Hybrid primary B1/B2 offline research

Run `docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/`; C0 baseline, opt-in internal service, default route unchanged.

| path | owns | tests |
|---|---|---|
| `backend/app/ai/typed_fact_next_extraction.py` | source-only `Extractor`/`ReplayExtractor`/injected `TransportExtractor`; canonical V2 parsing, verbatim source/quote identity and Registry premise-role checks; no semantic completeness claim. Immutable `SourceReference(path, spans)` on `ExtractionResult.source_references`: every exact half-open code-point occurrence (overlaps included) of each raw quote, recorded before normalization and returned only after full validation (refusal ⇒ `()`); locates text, certifies no premise (hybrid-master Task 1) | `backend/tests/geometry/test_typed_fact_next_extraction.py` |
| `backend/app/ai/hybrid_offline.py` | `hybrid_offline_policy` reuses immutable RoutePolicy and existing research flag; `run_hybrid_offline` joins extraction, existing /4 route and validated response; cooperative cancellation/deadline and sanitized linked receipts; an adapter fault becomes typed `ADAPTER_INTERNAL_ERROR` and any other fault of ours `ROUTE_INTERNAL_ERROR`, both built from `adapter4_route.adapter_fault_response` constants (never a 500; review M-3); receipt `source_references` carries the extraction's exact quote offsets (never text); no HTTP/cache/live transport. `prepare_local_replay` → `LocalReplay` (one corpus read + policy + Route D `cache_key` over route, surface, recorded extraction and EXACT source; `None` when nothing is recorded); `run_local_replay` delegates to it. `main.py::ROUTE_D_CACHE_POLICY`/`_served_route_d`/`_store_route_d` store only SERVED Route D responses in their own key namespace + policy tag (`X-Algosim-Cache` hit/miss/none; D-02/D-12, hybrid-master) | `backend/tests/geometry/test_hybrid_offline.py`, `backend/tests/test_hybrid_route_d_cache_and_rollback.py` |
| `backend/app/ai/adapter4_route.py` | `build_adapter4_response` is the product /4 wrapper producer; `adapter_fault_response` builds the technical-fault refusal from constants only (test-locked equal to the normal refusal path); source hash, exact-memory coordinates/answers/dimensions, certificates, scene/metric/proof/envelope validation; sanitized refusals | `backend/tests/geometry/test_adapter4_response.py` |
| `backend/scripts/export_hybrid_offline.py` | fresh text-first replay export from locked development corpus through product service; reuses locked oracle, separates replay from model quality and preserves all dispositions | `backend/tests/geometry/test_hybrid_offline_export.py` |
| `frontend/src/components/hybrid-offline-service.test.tsx` | consumes current service-produced /4 wrappers through the real transport boundary/store; served-to-refused transition clears active scene | committed run export; Vitest |

## Scene3D section inspector C0 (`research/scene3d-section-inspector-c0`, LOCAL, Hybrid off)

Run `docs/evaluation/geometry/runs/scene3d-section-inspector-c0/`.

| path | owns | tests |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-subentities.ts` | `_diemCuaDinh`: semantic point of each section vertex for `sectionDetails` and `deriveSectionSubEntities`. Unique coordinate ⇒ that point (unchanged); several ⇒ only the point whose depends are one `line3` on exactly the solid edge of `vertex_sources[k]` and one `plane3` that is the section plane; otherwise `null` (neutral "Đỉnh k"). Never by order, name or `producer` | `scene3d-section-vertex-identity.test.ts` |
| `backend/app/ai/function_route.py` | `_vai_mat_cat` also writes the section plane's fallback CREATE explanation (source definition, then construction auxiliaries); `_KhoiKhongKhai` (solid on unnamed cut vertices without its `derived` record) caught in `run_function_route` before the broad handler → `SCENE_BUILD_FAILED`; primes in cut-vertex labels and per-cut step text | `backend/tests/geometry/test_section_display_identity.py` (`R1`, `kd`, prism) |
| `frontend/scripts/check-adapter4-browser.mjs` | per-frame assertion that no `envelope.config.frames[].narration` (besides the scene's own step text) is rendered; receipt row `hiddenNarrations` | run-local receipts; negative control in `verification/f5-negative-control/` |

## Adapter /4 section display identity (`research/scene3d-plane-section-display-identity`, LOCAL research, Hybrid off)

Run `docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/`. Presentation only on route D; the shared
`simulation_state.py` / `display_names.py` (default route) are untouched.

| path | owns | tests |
|---|---|---|
| `backend/app/ai/function_route.py` | `run_function_route` turns on `prefer_declared_plane_names` for every derived section plane rule (`MAT_SONG_SONG`, `MAT_VUONG_DUONG`, `DINH_CAT_CANH`; two-line already) so a declared (α) is the plane's notation/reference; `_vai_mat_cat`: the plane role states the source relation, naming the reference plane as the source quote writes it; `_an_dinh_thiet_dien_phu`: point-built name rebuilt from the planner operand order, a section with an unnamed vertex keeps no vertex cycle, quantities on renamed objects keep their kind; `_thay_ten`: whole-name replacement keeping sentence case | `backend/tests/geometry/test_section_display_identity.py` (locked grammar cases; no-geometry-change guard vs historical envelopes); `test_typedfactnext_planner_bridge.py::test_cut_vertices_and_their_operand_planes_speak_the_source_plane_name` |
| `docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/export_fixtures.py` | Fresh Adapter /4 export beside history (`open(..., 'x')`); asserts only learner-name fields differ from the historical served envelopes and refusals equal Session 5; writes `before-after.json` | run-local results |
| `frontend/scripts/check-adapter4-browser.mjs` | optional 2nd argument: a later fixtures export of the same shape (default unchanged); receipt records `fixtures` | run-local receipts |

## Publication safety gate (`research/publication-safety-remediation`, local, no product change)

Run `docs/evaluation/geometry/runs/publication-safety-remediation/`. Tooling only; `backend/app` and the measured system unchanged.

| path | owns | tests |
|---|---|---|
| `backend/scripts/check_publication_safety.py` | Pre-push gate (0 model calls) over Git OBJECTS, not the working tree: `--head` (every tracked blob of HEAD) · `--range BASE..TIP` (every blob new in the range at every path, plus commit messages). Rules `RULES`: raw Python traceback frames, provider/GitHub/AWS/Slack keys (including Google AI Studio `AQ.…` keys and Google OAuth2 `ya29.…` access tokens, C21), private keys, dot-aware secret assignments (`GEMINI_API_KEY`, `GOOGLE_OAUTH_ACCESS_TOKEN`, etc.), and the `BEARER_TOKEN` / `HARDCODED_PASSWORD` patterns of docs-IA `audit_secret_scan` (inv_22, which scans only 12 governance docs). Exemptions only from `publication_exceptions.json`, per exact (path, blob, SHA-256, rule), active only when the Owner wrote `APPROVED_BY_USER`; output is metadata only (never the matched text); exit 0/1/2 | `backend/tests/test_publication_safety_gate.py` (temp Git repos: new traceback blocked, approved exact blob passes, pending still blocks, changed bytes / other path / other rule not exempt, `AQ.` + `ya29.` + dot secret assignments blocked, tip removal vs history, commit messages, code literal and binary not flagged, malformed exceptions = error; integrity of the real exceptions file) |
| `docs/evaluation/geometry/runs/publication-safety-remediation/check_refusal_screens.mjs` | Offline refusal screens of the 25 Adapter /4 refusal fixtures, each loaded after a served `PARA-0` canvas (Session 5 injection path, no backend, 0 model calls); one PNG per refusal code per viewport | run-local receipt `refusal-screens/receipt.json` |

## Backend Hybrid disabled integration (`research/hybrid-session4b-integration`, LOCAL research, Hybrid off)

Run `docs/evaluation/geometry/runs/hybrid-disabled-integration/`. Merges Sessions 1–3 (`0f7b3a69`) and 4A (`ef6829d3`)
onto `main`; product trees equal the Session 3 candidate `84c729e0`. The Session 1/2/4A sections below keep their
original "local / no product integration" wording as history; on this branch that code is merged (still opt-in,
not on `/api/analyze`). Session 3 symbols that had no entry:

| path | owns | tests |
|---|---|---|
| `backend/app/ai/adapter4_route.py` | `run_typed_fact_next_v2_route` (`hybrid-simulation-adapter/4`, envelope `hybrid-route-d-simulation/4`): `/2` → `bridge_v2` → `function_route.chay_sau_cau_noi`; no legacy path; strictly separated Category A (`DINH_CAT_CANH` + `D6` closure) and Category B (`plane-section-certificate/1`, `_validate_engine_derived_section`) section validation; `ROUTE_INTERNAL_ERROR` for our own faults. No HTTP/frontend caller | `backend/tests/geometry/test_hybrid_contract_v2.py` · `backend/tests/geometry/test_adapter4_plane_section_certificate.py` |
| `backend/app/simulation/geometry_functions/typed_fact_next.py` | `typed-fact-next/2` schema, `parse_typed_fact_next_v2` (never reads `/1`), `convert_v1_to_v2(raw, route)` (`route ∈ {bridge, adapter3}` else `ROUTE_LABEL_REQUIRED`) | same |
| `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` | `bridge_v2` (`typed-fact-next-bridge/2`), refusals `BRIDGE_UNSUPPORTED_*`; `/2` only: `measurement` + `goal_type: distance` with the `/3` adapter's target keys (`{point, plane}` → point–plane distance, `{segment}` → length, `{line1, line2}` → line–line distance) via `_distance_question` (DISTINCT refs via `_operand`: a plane ≥ 3 — a face named by all its vertices, (ABCD), since run `hybrid-v2-backend-generalization` — a segment / line exactly 2; never truncated), plus `{point, line}` → the planner's point–line decomposition (fresh foot by `orthogonal_projection_line`, same run), other shapes `INVALID_MATH_GOAL` | same; `test_typedfactnext_planner_bridge.py`, `test_typed_fact_next_v2_distance_bridge.py` (run `hybrid-b3-v2-distance-bridge`), `test_typed_fact_next_v2_named_plane.py`, `test_typed_fact_next_v2_point_line_distance.py`, `test_holdout_failure_repair.py` |

Run-local tooling (not product): `verify_integration_invariants.py` (invariants + import-closure isolation vs `main`),
`replay_planner_diagnostics.py` (4A locked probes on the integrated tree), `check_adapter4_consumer.py` (`/4` through
the preview's scene/envelope gates; offline frontend fixtures).

## Session 4A offline readiness tooling (local, no product integration)

Run `docs/evaluation/geometry/runs/hybrid-session4a-readiness/`: `audit_receipts.py` inventories refs/worktrees and reconciles
immutable Session 3 receipts; `offline_replay.py::ReplayExtractor/replay_one` supplies a provider-independent local output seam,
strict V2/source validation and code-based stage attribution, reusing the pinned Session 3 Adapter `/4` and existing scene validator.
`test_offline_replay.py` checks that boundary; `planner_diagnostics.py` locks then measures twelve implementer-authored development
probes and recovers benchmark-H row identities. These scripts require an explicitly selected Session 3 source checkout; they do not
add a production provider or change flat/default/cache behavior. Reports and independent holdout protocol live beside the scripts.

## Backend Hybrid Session 2 — contract unification (`research/hybrid-backend-session2-contract`, LOCAL research, Hybrid off)

Run `docs/evaluation/geometry/runs/backend-hybrid-contract-unification/` (report, `CONTRACT_DECISION_PROPOSAL.md`). No new module.

| path | owns | tests |
|---|---|---|
| backend/app/ai/adapter3_simulation.py (HISTORICAL_REMOVED in Hybrid cutover) | `_Adapter3Compiler._certify_section_boundary` (Adapter /3 reads `/1.cut_edges` as the complete boundary and must prove it: cycle == `section.cross_section`, else `SECTION_BOUNDARY_INCOMPLETE`); `_shared_source_gate` (bridge → planner → `registry.kiem_nguon` before compiling; gate refusal binding) + `SOURCE_GATE_AUTHORITY` / `LEGACY_SOURCE_AUTHORITY` and `Adapter3SimulationResult.source_verification`; `UNSUPPORTED_PLANE_KIND` for polyhedral plane kinds without a construction | backend/tests/geometry/test_hybrid_contract_unification.py (HISTORICAL_REMOVED in Hybrid cutover) |
| `backend/app/simulation/geometry_functions/engine.py` · `planner.py` · `registry.py` · `typed_fact_next.py` · `typed_fact_next_bridge.py` | **Curved solids on /4** (registry /23, planner /19, engine /15; run `hybrid-master-backend-replacement`). Bridge: one curved `SolidSpec` → solid fact with internal `curved`; uncertified composites ⇒ `BRIDGE_UNSUPPORTED_CURVED_COMPOSITE`; `cone_frustum` still refused. Planner `_ke_hoach_cong` → `curved_solid` + planner-only `ask_curved_volume` / `ask_lateral_area` / `ask_surface_area` / `ask_radius` (none provider-offered). Source Gate: `_khoi_cong_dung_nguon` / `_doc_cau_cong` — the WHOLE solid quote must parse in the closed clause grammar `_CAU_CONG` (kind word + written notation; base-centre pair, base circle, sphere centre, apex, rim on ITS base circle / the sphere, radius, height); any unread word ⇒ refused (independent review rounds 1–3; code since /25 below); `_CUM_HOI` curved question phrases via `_cong_khop`. Engine: `_dung_cong` (canonical pose beside `_Dung`; axisless spheres use `canonical_origin_center`), `_kich_thuoc_cong` (exact r², h² from every stated length among centre/top/rim; slant ⇒ Pythagoras; contradiction / missing ⇒ typed), `_chung_chi_cong` (independent closed form each answer must equal — arithmetic only; grounding is the Source Gate's); S_tp = S_xq + base circle(s) via IR `arith`; unlike terms ⇒ `EXACT_DOMAIN_EXCEEDED`. `dinh_dang` writes `45π`, not `45π√1`. `geometry/metric.require_euclidean` accepts an identity Gram matrix **Sections and cone ratio** (registry /24, planner /20, engine /16): bridge `_phan_cong` (sections, the small cone, goals as internal `curved_part` facts); planner calls `curved_section` / `curved_subsolid` and planner-only `ask_curved_section_area` / `_radius` / `ask_curved_volume_ratio` / `ask_curved_residual_volume`; Source Gate `_doc_mat_cat` (closed section grammar), `_CHIA_NON` (derived cone), `_phan_cong_dung_nguon`, binders `_mat_cat_khop` / `_cap_khoi_khop` (ratio order); engine `_dung_phan_cong` (plane z = d + kernel `intersect_plane_curved`, axial polygon, small cone from the measured section radius, ratio by cross-multiplication, residual by subtraction, similarity certificates, post-execution circle checks). **Base-centre grammar, apex ratio k, sphere sections** (registry /25, planner /21, engine /17): `_CAU_CONG` roles `lower` / `upper` / `base_center` / segment-written dimensions; unread curved wording ⇒ `CURVED_WORDING_UNSUPPORTED` (CAPABILITY); `_CAU_MAT_CAT` `axis_point` / `axis_ratio` (SM/SO = k, OM/OS converted by the gate) and `center_distance` / `through_center`; contract plane kinds `at_distance_from_center` / `through_center` (+ `distance_from_center`, additive); engine sphere branch (plane z = d ∩ kernel `_giao_cau`, certificate r'² = R² − d²); `_mat_cat_khop` refuses several sections with `CURVED_MULTI_SECTION_UNSUPPORTED`. Registered curved controls moved REFUSED → REFUSED in three layers composed by `test_target_grammar_identity_recovery.load_transitions`: `registered-curved-control-transitions.json` → `registered-curved-control-transitions-2.json` → `registered-curved-control-transitions-3.json` (audit: `docs/evaluation/geometry/runs/hybrid-master-backend-replacement/registered-curved-controls-audit.md`). **Continuation 8 (`df81deba`/`44a0b79e`)**: (1) `_C_VAI` + `_cua_khop` accept explicit solid nouns without `"của"` and enforce full prism-subclass invariants via `_loai_cum_dung`; (2) `_gan_dieu_kien_vet` exports verified `preconditions`/`postconditions` on `KetQuaTuyen.trace` and `route_d.construction_trace` (`_vet_tu_choi` strips post-execution kernel claims on `REFUSED`); (3) certified circumscribed spheres of polyhedra via additive `SolidSpec.circumscribes`, exact `Fraction` Gram circumcenter `_tam_bon_dinh` + all-vertex cosphericity certificate (`NO_CIRCUMSCRIBED_SPHERE`), exact `Fraction` Cholesky chart normalization `chuan_hoa_euclid` (`METRIC_REQUIRES_EUCLIDEAN_CHART`), G4 IR perpendicular-bisector construction `_emit_tam_ngoai_tiep`, closed grammar `_CAU_CONG_NGOAI_TIEP`, and `_chi_mot_khoi_3d` disambiguation. **Continuation 9 (`fa1ed277`, registry /26, planner /22, engine /18, `geometric-relation-certificate/1`)**: additive `typed-fact-next/2` `GeometricRelationSpecV2` (`circumscribes`, `inscribed_in`, `tangent_to` + `contact_ref`) and `SolidSpec.inscribed_in` (`/1` untouched); `_tam_noi_tiep_da_dien` exact `Fraction` + multiquadratic `_QField` insphere solver across all convex coplanar boundary faces (`NO_INSCRIBED_SPHERE`, strict inward half-spaces, strict `relint` face contacts, independent $9V^2 = r^2 (\sum_k S_k)^2$ identity); `_chan_tiep_xuc_mat` exact sphere–plane tangency ($d^2 = R^2$ vs `PLANE_INTERSECTS_SPHERE_NOT_TANGENT` / `PLANE_DOES_NOT_TOUCH_SPHERE`, non-collinear witness triple, optional `contact_ref`); `_dung_cong_ghep` axial cylinder/cone + circumscribed/inscribed/dual spheres; dual named & unnamed (`(out:...)`/`(in:...)`) spheres, polyhedron section + sphere coexistence, multi-polyhedron `shared_faces` + sphere; explicit planner dependency DAG (`DEPENDENCY_CYCLE`) + `composition_classification`; closed Source Gate grammar (`_CAU_CONG_NGOAI_TIEP`, `_CAU_TIEP_XUC_MP`, `_host_cum`); and 4-layer `relation_certificates` (`SOURCE_GROUNDING_PROOF`, `GEOMETRIC_RELATION_PROOF`, `KERNEL_EXECUTION_PROOF`, `RESULT_CERTIFICATE`) cleared on all `REFUSED` envelopes | `backend/tests/geometry/test_route_d_curved_solids.py` (`tools/curved_probe.py`) · `backend/tests/geometry/test_route_d_curved_sections.py` (`tools/curved_section_probe.py`) · `backend/tests/geometry/test_route_d_curved_grammar.py` (`tools/base_center_probe.py`, `tools/apex_ratio_probe.py`, `tools/sphere_section_probe.py`) · `backend/tests/geometry/test_route_d_role_phrase_parity.py` · `backend/tests/geometry/test_route_d_pedagogical_trace.py` · `backend/tests/geometry/test_route_d_circumscribed_spheres.py` (`tools/circumscribed_sphere_probe.py`) · `backend/tests/geometry/test_route_d_composite_relations.py` (`tools/composite_relations_probe.py`) |
| `backend/app/simulation/geometry_functions/registry.py` · `engine.py` · `typed_fact_next.py` · `typed_fact_next_bridge.py` · `backend/app/ai/adapter4_route.py` · `backend/app/ai/typed_fact_next_extraction.py` | **Student language (tenth continuation, registry /27, engine /19; planner /22 unchanged).** SL-1 Source Gate: `_DONG_TU_MO_PHONG` (simulation verbs) opens `_C_KHOI` like "Cho"; `_doc_yeu_cau_mo_phong` + `_VAT_MO_PHONG` / `_NOI_VAT_MO_PHONG` / `_MO_YEU_CAU_MO_PHONG` / `_SAU_MO_PHONG_HOI` read a request that only mentions objects validated calls build (whole sentence, or the clause before a question), used by `_kiem_vung_tien_de` (with `_MO_PHONG_MO_KHOI`, declared-solid check) and `_kiem_du_kien_cau_hoi`; `_C_VUONG` reads "vuông góc" without "với"; `_C_DOAN` role "đường cao" (proved by `_vai_doan_ok`). SL-2 contract: `UnresolvedSpec` + `TypedFactNextPayloadV2.unresolved` (closed `UNRESOLVED_KINDS` / `MISSING_ROLES` / `CANDIDATE_RELATIONS`), `clarification_record` (`route-d-clarification/1`, server-built question); `bridge_v2` refuses any entry (`AMBIGUOUS_FACT` / `OUT_OF_SCOPE`); `adapter4_route._ban_ghi_lam_ro` adds `route_d.refusal.clarification` only on that refusal. Engine `bo_cuc_day`: a base with no length from any source ⇒ `MISSING_DIMENSION`. Census rows in `schema-census-extension.json` | `backend/tests/geometry/test_route_d_student_language.py` · `backend/tests/geometry/test_route_d_unresolved_clarification.py` (`tools/student_language_probe.py`, `student-language-audit.md`) |
| `backend/app/simulation/geometry_functions/registry.py` · `planner.py` · `engine.py` · `backend/app/ai/function_route.py` · `backend/app/ai/hybrid_preview.py` · `backend/scripts/planning_oracle.py` · `backend/scripts/s1_diacritic_offline.py` · `backend/scripts/score_s2_student_language_pilot.py` | **Semantic correctness, generalized planner recomposition & S-1/S-2 offline readiness (eleventh continuation, `9e059eb7`, registry /28, planner /23, engine /20).** (1) PE-2 shape-kind invariants: `registry.doc_khang_dinh_loai_hinh` (`KhangDinhLoaiHinh`, `_khop_ky_hieu_khoi`, `_day_khoi_cho_menh_de`) + `engine.kiem_khang_dinh_loai_hinh` certify premise-level 3D solid classes (`cube`, `cuboid`, `right_parallelepiped`, `parallelepiped`, `regular_prism`, `right_prism`, `oblique_prism`, `regular_pyramid`, `regular_tetrahedron`) and 2D polygon classes (`square`, `rhombus`, `rectangle`, `parallelogram`, `trapezoid`, `isosceles_trapezoid`, `right_trapezoid`, `regular_hexagon`, triangle classes) in exact `Fraction` Gram arithmetic (`INCONSISTENT_FACTS` / `AMBIGUOUS_REFERENCE`), plus unanswered-request refusal (`SOURCE_GOAL_UNANSWERED` on `"Vẽ hình rồi tính."` / `"Tìm."`) and pre-placed non-degeneracy checks in `engine._dung_khong` / `_mot_buoc`. (2) Generalized planner recomposition: `Point` descriptor `PlanningContract`s for all 6 point constructors (`midpoint`, `centroid`, `orthogonal_projection`, `orthogonal_projection_line`, `intersect_line_line`, `intersect_line_plane`, keeping `TypedFact` / `flat` / `v3` / Route A schema SHAs unchanged), `_EffectResolver.point` + `_phan_giai_diem_mat_phu` for auxiliary planes through unnamed described points, `_chon_moc_vuong_duong` 2D `carrier_planes` perpendicular anchors, `_MO_TA` Gram postcondition verification, `search_telemetry` (`SOURCE_EXPLICIT_SEQUENCE` / `REGISTERED_DECOMPOSITION` / `DISCOVERED_FUNCTION_COMPOSITION`), and standalone `planning_oracle.py` (`0` planner imports). **Planner /24 (sixteenth continuation, `9c561ca6`):** `KeHoach.step_provenance` is set in `_EffectResolver._emit`: a descriptor contract is `source_defined`, `_RULE_POLICIES` is `registered`, anything else is `search_generated`. `_nguon_goc_buoc` adds `source_defined_steps` / `registered_decomposition_steps` / `search_generated_steps` to `search_telemetry`; untagged steps are registered, except `DEFINITION_FUNCTIONS` (`regular_polygon` / `rectangle` `<solid>_day`), which are source-defined. DISCOVERED requires a search-generated step, which no Registry `/29` contract can produce (`planner-generalization-c16.md`). (3) Isolated `s1_diacritic_offline.py` (span-preserving, mixed-IME `_ascii_fold`, polysemy `NEEDS_CLARIFICATION`, `0` imports in `backend/app/`) and `score_s2_student_language_pilot.py` (8 offline metrics, `ALLOW_LIVE_AI=0`) | `backend/tests/geometry/test_route_d_semantic_shape_invariants.py` · `backend/tests/geometry/test_planner_recomposition_oracle.py` · `backend/tests/geometry/test_s1_diacritic_free_offline.py` · `backend/tests/geometry/test_s2_student_language_pilot_harness.py` (`tools/planner_recomposition_probe.py`, `planner-recomposition-audit.md`, `s1-diacritic-free-offline-audit.md`, `s2-student-language-pilot-protocol.md`, `continuation11-adversarial-review.md`) |
| `backend/app/simulation/geometry_functions/typed_fact_next.py` · `typed_fact_next_bridge.py` · `registry.py` · `planner.py` · `engine.py` · `backend/app/ai/function_route.py` · `backend/app/ai/adapter4_route.py` | **Constraint-to-witness planes (seventeenth continuation, registry /30, planner /25, engine /21).** Contract: `DerivedPlaneSectionSpecV2.plane_kind = "constrained"` with `constraints: [PlaneConstraintSpec]` (`contains_points` / `parallel_to_line` / `perpendicular_to_plane`, arity `PLANE_CONSTRAINT_ARITY`; described points refused); the bridge carries them as the internal fact field `plane_constraints` (locked flat `TypedFact` schema unchanged). Gate: rule `MAT_RANG_BUOC` in `AUXILIARY_RULES`, `_rang_buoc_nguon` closed grammar, `_kiem_mat_rang_buoc` (one stated definition equal to the constraint set; witnesses bound to a stated line, a premise ⊥ line, or a `Normal`-effect contract — `orthogonal_projection` `planning_extra`, policy `normal_witness`). Planner: `_mat_rang_buoc` + `_phap_tuyen` (`Normal(Q)` subgoal; candidates off Q by faces + stated-midpoint closure, `MAX_NORMAL_CANDIDATES`, `MAX_PLANE_DIRECTIONS`; cheapest taken, no backtracking). Engine: `_kiem_mat_rang_buoc` decides existence/uniqueness by exact affine rank (`PLANE_NOT_UNIQUE`, `INCONSISTENT_FACTS`, `LINE_CONTAINED_IN_PLANE`, `SECTION_PLANE_IS_FACE`), records `span`; `_ba_diem` / `_diem_qua` take the first independent triple for `MAT_RANG_BUOC` planes only. Route: `_chung_can_thiet` moves witnesses outside `span` to `verification_witness_steps`. Adapter `/4` re-checks `stated_constraints`. Verdict: service verified offline, discovery NOT established (`constraint-to-witness-c17.md`) | `backend/tests/geometry/test_route_d_constraint_planes.py` · `backend/tests/geometry/test_scope_census_closure.py` (`tools/constraint_witness_probe.py` independent oracle, `tools/constraint_witness_ablation.py`, receipts `constraint-witness-probe-r3.json`, `constraint-witness-ablation-r3.json`, `constraint-witness-baseline-24.json`) |
| `backend/app/simulation/geometry_functions/typed_fact_next.py` · `registry.py` · `planner.py` · `engine.py` | **Function composition for points named by a property (eighteenth continuation, registry /31, planner /26, engine /22).** Contract: `DESCRIBED_POINT_FIELDS` gains `orthocenter` and `circumcenter` (`polygon`, three labels; additive `/2`). Registry: `POINT_DEFINITIONS` (`PointDefinition` = a descriptor `PlanningContract` with no call + `Locus` tuple: the textbook loci, any two fix the point), `descriptor_contracts` (the one reader of function + definition descriptors); locus contracts on existing functions — `orthogonal_projection_line` effect `PerpLine` (precondition `requires` `off_line`, `line=(P, X)`) and `PerpDir` (`free` slot Z bound to the triangle's points), `translate_point` effect `PerpLine` (policy `locus_witness`); new `PlanningContract` fields `free`, `requires`, `line`. Gate: `_dinh_nghia_trong_chuoi` re-derives that the measured point is the chain's meet of two loci of ITS definition; in a defined point's chain only, a named line may pass through a point the chain built. Planner: `_EffectResolver._dinh_nghia` (goal regression into `PerpLine` needs, two cheapest loci met by the one `Point ← Line, Line` contract), `_binds` (free slots), `_unmet` / `_tren_duong` (structural preconditions, rejected candidates recorded), depth-cut alternatives are skipped (`bound`), memo re-chosen when the plan grew, steps under a definition are `registered` (the definition is the declared rule `DINH_NGHIA_DIEM` in `AUXILIARY_RULES` — review MAJOR-1/2); certificate keys `definition`, `search.loci`; budgets depth 4 / needs 96 / candidates 48 / fresh points 16. Engine: `_MO_TA` `orthocenter` / `circumcenter` via `_kiem_tam_tam_giac` (Gram metric, every locus); unexpanded-IR budget fallback extended to such plans. Verdict: necessary composition served (`DEFINITION_REGRESSION_COMPOSITION_VERIFIED_OFFLINE`), discovery NOT established (`composition-c18.md`) | `backend/tests/geometry/test_route_d_function_composition.py` (`tools/composition_oracle.py` independent forward-search oracle, `tools/composition_probe.py`, `tools/composition_ablation.py`, `tools/composition_metamorphic.py`; receipts `composition-oracle.json`, `composition-baseline-25.json`, `composition-probe-r2.json`, `composition-ablation-r2.json`, `composition-metamorphic-r2.json`, `function-contract-graph.json`; `tools/contract_graph.py`) |
| `backend/scripts/run_s2_student_language_pilot.py` | **S-2 live student-language pilot runner (twelfth continuation, scripts only; candidate `800ab355` unchanged).** One arm: the production opt-in Hybrid `/4` path, one source-only request per case, ≤ 36 cases. Builds the unchanged 8-metric scorer's records through ONE projection (`project`: facts signature / goals / operands, ids and quotes dropped) applied to both the decoded extraction and the gold; `observe` maps the route outcome to SERVED / CLARIFY (`route-d-clarification/1` `nlu_class`) / REFUSED / NOT_RECOVERABLE; `end_to_end_correct` + `supplementary` report the false refusals the 8 metrics cannot see; `attribute` names the first divergent layer by gold reproduction. Live gate `authorize_live` / `check_approval_terms` (Owner-written `APPROVED_BY_USER`, `pilot = S-2`, paid project, cap ≤ 36, USD cap, corpus / measured-system / runner / paired-harness hashes); budget, send guard, transport and single-use `claim_approval` (fourteenth continuation) are `run_paired_route_evaluation.py`'s. Fifteenth continuation: `STUDIES` / `study_of` — a corpus names its study (`S-2` by default, so the locked S-2 corpus is unchanged; `R-1` = unnamed described points, strata `R1-A…G`, ≤ 18 cases) and an approval binds exactly one; on non-S-2 studies each row also carries `search` (planner `search_telemetry` classification + `planner_steps`: id/fn/args of planner-originated calls), `composition_label` (`_beyond_description` drops steps that only build a point the extraction described; none left ⇒ `SOURCE_EXPLICIT_SEQUENCE`, only `registry.AUXILIARY_RULES` functions ⇒ `REGISTERED_DECOMPOSITION`, else `DISCOVERED_FUNCTION_COMPOSITION`; failures by the layer the gold reproduction names) and `described_check` (the model's own `DescribedPointSpec`s: emitted / kinds / `@id` refs / verbatim quotes) **C19:** studies `K-1` (constraint planes and points named by a property, `k1-live-pilot-corpus.json`) and `H-1` (`hybrid-only-independent-evaluation/1`; live refused without an Owner-attested independent author); `REFUSED_UNDERDETERMINED` outcome; `constraint_check`; `hybrid_outcome` per row (`HYBRID_OUTCOMES`) and `cases_not_measured` in the summary; scorer unchanged. **C21:** `--delegated-c21` (`run_delegated_c21_suite`, `issue_delegated_approval`, `_check_delegated_terms`, `verify_paid_project`, `load_env_credentials`, `resolve_root_dotenv`, `redact_secrets`, campaign-locked `GlobalBudgetLedger` `70` req / `USD 4.00`, `TwoTierBudget`, `_guard_pilot_sends`) runs `K-1 → S-2 → R-1` under `EXPLICIT_OWNER_DELEGATED_EXECUTION` (`DELEGATED_BY_EXPLICIT_OWNER_INSTRUCTION`, never writing the Owner-reserved direct string by automation, refusing `H-1` and `--live` ledger bypasses, halting before request 1 at `PAID_PROJECT_NOT_VERIFIED` without verified Cloud Billing or separate explicit Owner paid attestation, and marking partial/missing usage `UNKNOWN`). | `backend/tests/geometry/test_s2_student_language_pilot_runner.py` (`tools/build_s2_pilot_corpus.py`, `s2-student-language-pilot-corpus.json`, `s2-pilot-gold-replay.jsonl`, `s2-student-language-pilot-protocol.md` §5, `hybrid-live-validation-c21.md`) |
| `backend/app/main.py` · `backend/app/ai/hybrid_offline.py` · `backend/app/ai/typed_fact_next_extraction.py` · `backend/app/ai/function_calling.py` · `backend/app/runtime_identity.py` · `frontend/src/core/types.ts` · `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/components/photo-problem-flow.ts` · `frontend/src/state/store.ts` · `backend/scripts/export_hybrid_product_integration_corpus.py` · `frontend/scripts/verify-hybrid-product-e2e.mjs` · `backend/scripts/run_s2_student_language_pilot.py` · `backend/scripts/run_paired_route_evaluation.py` | **Real product integration of Hybrid `/4` end-to-end with existing React UI & `Scene3DExplorer` (twenty-second continuation, product `d17116cb`, candidate `123e57da`, `730045ff…` 118 files, Registry /31, Planner /26, Engine /22, Adapter /4, `CACHE_VERSION = 131`, `DEFAULT_MODE = LLM_ONLY`).** (1) Backend runtime (`main.py::hybrid_route_mode` / `_analyze_hybrid_route` / `_hybrid_infra_error`, `hybrid_offline.py::load_replay_corpus` / `StagingReplay` / `prepare_staging_replay` / `resolve_hybrid_gemini_model` / `HybridTransportTimeout` / `_live_provider_transport` / `LiveHybridRun` / `prepare_live_hybrid` / `hybrid_route_identity`, `function_calling.py::live_transport`, `typed_fact_next_extraction.py::HybridTransportTimeout` / `typed_fact_next_surface_fingerprint`, `runtime_identity.py`): selectable `HYBRID_ROUTE_MODE` (`off` default preserving `LLM_ONLY` and `D-01` lazy-import isolation; `staging-replay` across container networks explicitly tagged `REPLAY_STAGING_SIMULATED` / `simulated: true` with memoized single-entry corpus lookup; `live` requiring `ALLOW_LIVE_AI=1` + `GEMINI_API_KEY`, deterministic domain gate before provider, deadline-bounded retry `TransportExtractor` catching dedicated `HybridTransportTimeout` with `ApiBudget` retry accounting, route-isolated `ROUTE_D_CACHE_POLICY` keyed on normalized `GEMINI_MODEL` + `typed_fact_next_surface_fingerprint()` + `Registry/Planner/Engine/Adapter` versions, and sanitized `no-store` HTTP `502`/`503`/`504` `INFRASTRUCTURE_FAILURE` responses with zero fallback to `LLM_ONLY`); CRLF-normalized `sha256_bytes`/`sha256_file` in `run_s2_student_language_pilot.py` and `run_paired_route_evaluation.py`. (2) Frontend consumer & UI (`types.ts::ClarificationPrompt`, `hybrid-preview-adapter.ts::kiemEngineDerivedSection` / `kiemClarification`, `SimulationWorkspace.tsx::UnsupportedNotice` `[data-clarification-question]`, `photo-problem-flow.ts::buildFailureMessage`, `store.ts`): validates Category B `ENGINE_DERIVED_SECTION` (`plane-section-certificate/1`, including `plane_equation` and `closure_certificate.producer`/`area_squared`) alongside Category A, surfaces verified `route-d-clarification/1` questions (requiring non-empty `spans` and rejecting internal tokens) in both `UnsupportedNotice` and Photo Review -> Build, and clears stale `unsupported` / `active` / `activeAssignment` / `semanticFocus` state across recoverable infrastructure errors, refusals, and runs (`M18`). (3) Product verification (`export_hybrid_product_integration_corpus.py`, `verify-hybrid-product-e2e.mjs`): `16/16` scope/refusal classes (`41/41` cases) verified on `/api/analyze` + `Scene3DExplorer` (`product-integration-16-classes-verification.json`), `6/6` real Playwright Chromium + `uvicorn` E2E user flows (`product-e2e-browser-receipt.json`, `0` live provider calls), Full T3 `FULL_PRODUCT_GATE_PASS` (`full-t3-123e57da.json`, `16,648` pytest, `1,486` vitest). | `backend/tests/test_hybrid_product_integration.py` · `frontend/src/components/hybrid-product-integration.test.tsx` · `frontend/scripts/verify-hybrid-product-e2e.mjs` (`docs/evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_REAL_PRODUCT_INTEGRATION_REPORT.md`, `product-e2e-browser-receipt.json`, `full-t3-123e57da.json`) |
| `frontend/src/state/store.ts` (`ActiveSimulation.originalInput`) · `frontend/src/components/SimulationWorkspace.tsx` · `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` · `frontend/scripts/verify-hybrid-product-e2e.mjs` (`verifyStudentModeDisclosure`, flow 7) · `backend/app/simulation/geometry_functions/engine.py` (`bien_dich`, engine /23) | **Pedagogical display contract on the product path (run `pedagogical-simulation-integration`; Registry /31, Planner /26, Adapter /4, `CACHE_VERSION = 131` unchanged; Engine /22 → /23 for the scene only).** (0) Engine /23: a stated line ⊥ base that PLACED its off-base end and is no solid edge («hình chiếu vuông góc của A′ lên (ABC) là H», «Hình chiếu vuông góc của S lên (ABC) là trung điểm H») becomes a `construct_segment` (named by `display_names.py`, witnessed by `certificates.py`), read from the one normalization authority `_rang_buoc_vuong()`; forward projections keep their point witness, stated edges (SA ⊥ đáy) theirs; values unchanged. (1) «Đề bài» shows the learner's verbatim submitted text: `loadEnvelope(…, originalInput)` now keeps it on `active.originalInput` (also restored by `reopenFromHistory`), and `SimulationWorkspace` reads it before `envelope.description` — the Hybrid `/4` adapter puts a disclaimer sentence in `description`, so the old reader lost every premise (⊥, ∥, lengths) on 30/30 served cases. (2) `goal_checks` observations (`cauQuanSat`) moved off the Mode A stage into the Mode B «Phân tích toán học» panel («Kiểm tra trên hình đã dựng»), still gated to the anchor step (F4); the Mode B button also exists when a scene carries only observations. (3) The browser gate asserts the contract before Mode B on every served case of the 16-class corpus: opens at step 1 without autoplay, no requested result stated (`= value`) at load / any step / step list / «Hiện tất cả số đo» / any quantity or component inspector, no stage observation, verbatim statement, rotate/zoom/step make 0 `/api/analyze` calls, 0 page/console errors, ⊥ premise reaches the scene as a `perpendicular_witness`; receipt in its own run dir (the `123e57da` receipt stays frozen). | `frontend/src/components/hybrid-product-integration.test.tsx` («Đề bài» là đề người học đã gửi) · `frontend/src/components/hybrid-preview-contract.test.tsx` (quan sát MỤC TIÊU chỉ sống trong bảng Chế độ B) · `frontend/scripts/verify-hybrid-product-e2e.mjs` (`docs/evaluation/geometry/runs/pedagogical-simulation-integration/`) |
| `backend/app/simulation/geometry_functions/registry.py` (`_DIEU_KIEN_SAU`, `_VUONG_TAI`, `_C_CHIEU`, `_TY_SO`, two-line slice `_kiem_nguon_dong`) · `engine.py` (`chung_chi_phu_dinh`) · `backend/app/simulation/geometry/radical.py` (`_tach_binh_phuong`) | **Gold-replay repairs (run `hybrid-live-validation`; registry /32, engine /24; planner /26, adapter /4 unchanged).** Source Gate wording found by gold TypedFactNext replay: "khi (bị/đã) cắt" is construction wording in both clause readers; "vuông tại đỉnh X"; "hình chiếu … của (điểm|đỉnh) X" and the altitude-foot paraphrase (sentence reader = binder `_chan_duong_cao_dung_nguon` grammar); ratio "thỏa mãn (hệ|đẳng) thức"; the two-line slice reads "xét", "khối" and a base-polygon word bound to the base vertex count. Kernel: a `/2` stated-cut section whose named vertices miss part of the exact cross-section refuses `SECTION_BOUNDARY_INCOMPLETE` (unsupported partial naming). Radicals: trial-division input bound `MAX_RADICAND³` (ceiling unchanged). Static legacy dependency inventory tool for the LLM_ONLY retirement plan | `backend/tests/geometry/test_route_d_gold_replay_repairs.py` · `docs/evaluation/geometry/runs/hybrid-live-validation/tools/legacy_dependency_inventory.py` (receipts `gold-replay-regression.json`, `legacy-dependency-inventory.json`) |
| `backend/app/simulation/geometry_functions/typed_fact_next.py` · `typed_fact_next_bridge.py` · `registry.py` · `backend/app/ai/typed_fact_next_extraction.py` · `backend/app/ai/hybrid_preview.py` · `backend/scripts/export_hybrid_preview_fixtures.py` · `backend/scripts/run_s2_student_language_pilot.py` | **Unnamed described points on `/4` (`R-1`), student shorthand reading (`SL-3`), and bridge regex repair (thirteenth continuation, `9503482a`, registry /29, planner /23, engine /20).** (1) `R-1`: additive `TypedFactNextPayloadV2.described_points` (`DescribedPointSpec`, `@id` refs, canonical alias deduplication via `canonical_vertex_ref`, explicit dependency cycle/depth validation `MAX_DESCRIBED_DEPTH = 2`, multi-consumer `scope_records` ownership propagation `_described_consumer_scopes`, verbatim quote span provenance) + `typed_fact_next_bridge.py` (`_mo_ta_phang`, `_cau_hoi_mo_ta` for single-described-operand `distance`/`angle`/`area` goals, `_mat_fact` for section `through_point`, fail-closed `BRIDGE_UNSUPPORTED_DESCRIBED_POINT` on `D1`/`D2` and uncontracted/curved `@id` targets) serve all 9 Continuation 11 `DISCOVERED_FUNCTION_COMPOSITION` chains (`C1a..C7`) + `angle(line1, line2)` end-to-end on `/4` without new `GeometryFunction` primitives. (2) `SL-3`: `registry.py` (`/29`) accepts case-insensitive `k/c` (`_KC`, `re:(?i)...`) and `đt` before two line labels across ask and descriptor phrases (`S-2` gold replay `33/36 -> 35/36`, `0` wrong-served; `"hình chop"` untouched under `S-1`), and `run_s2_student_language_pilot.py::project` canonicalizes `@id -> described:...` while stripping OpenAPI `nullable: True` `None` fields. (3) `_v2_plane_def_quotes` literal `0x08` byte replaced with `\b` + word-for-word imperative restatement rule; `export_hybrid_preview_fixtures.py` declares `("geometry-functions/28", "geometry-functions/29")` (`41/41` verified) | `backend/tests/geometry/test_route_d4_described_points.py` · `backend/tests/geometry/test_s2_student_language_pilot_runner.py` · `backend/tests/geometry/test_scope_census_closure.py` (`tools/r1_described_point_probe.py`, `r1-described-points-audit.md`, `r1-described-point-probe-r2.json`, `s2-pilot-gold-replay-r3.jsonl`, `continuation13-adversarial-review.md`) |
| `backend/app/simulation/geometry_functions/engine.py` | `gop_doi_tuong_trung` (end of `_Dung.bien_dich`): one declaration per identical engine-internal `derived_*` line/plane; labelled objects never merged; IR budget unchanged | same; `backend/tests/geometry/test_typedfactnext_planner_bridge.py` |
| `backend/app/ai/function_route.py` | `_an_dinh_thiet_dien_phu` also names derived-pyramid lateral edges (`canh_ben_<apex>_<v>`) and scrubs fresh labels from `role` | backend/tests/geometry/test_hybrid_contract_unification.py (retired in Hybrid cutover) |

**Continuation boundary fixes:** `typed_fact_next_bridge._check_qualified_refs` validates namespaces before dropping them; `run_typed_fact_next_planner_route` returns typed malformed-operand refusals and preserves declared unit/plane identity against source-gated output. Regression tests extend `test_typedfactnext_planner_bridge.py`; run `evaluation/geometry/runs/backend-hybrid-continuation/`. No new product modules; reuse existing planner/engine/gate.

## TypedFactNext → planner bridge (`research/hybrid-backend-integration-session1`, LOCAL research, Hybrid off)

Run `docs/evaluation/geometry/runs/typedfactnext-planner-bridge/`; architecture `docs/architecture/HYBRID_BACKEND_TARGET_ARCHITECTURE.md`.

| path | owns | tests |
|---|---|---|
| `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py` | `bridge(raw)`: PURE TypedFactNext → `TypedFact` translation (no text reading, no added fact); refuses what `TypedFact` cannot express with `BRIDGE_UNSUPPORTED_*` / `BRIDGE_CUT_EDGES_NOT_STATED` | `backend/tests/geometry/test_typedfactnext_planner_bridge.py` |
| `backend/app/ai/function_route.py` | `run_typed_fact_next_planner_route` (bridge → `run_fact_route`, research only, not on `/api/analyze`); `_an_dinh_thiet_dien_phu` hides fresh section-vertex labels from learner text | same |
| `backend/app/simulation/geometry_functions/planner.py` | provider-hidden `TypedFact` fields (`SkipJsonSchema`) + `INTERNAL_FACT_FIELDS`; `_dinh_cat_canh` (SectionVertex needs: reuse / named / fresh `intersect_line_plane`), `_khoi_tren_thiet_dien` (derived pyramid), `solid_refs` operands; `geometry-fact-planner/12` | same |
| `backend/app/simulation/geometry_functions/registry.py` | `DINH_CAT_CANH` certificate (`_kiem_dinh_cat`, `_cum_cat_canh`, `_CAT_CANH_CHUNG`); ratio-point coefficient ownership (`_ty_so_khop`); definition grammar aligned with `_TY_SO`; `geometry-functions/12` | same; `backend/tests/geometry/test_source_gate_hardening.py` |
| `backend/app/simulation/geometry_functions/engine.py` | `_Dung.kiem_dinh_cat` (vertex on edge, 0 < t ≤ 1); typed `IR_MEMORY_BUDGET_EXCEEDED`; teaching expansion skipped (traced) when over the IR budget; `geometry-function-engine/10` | same |
| `backend/app/ai/hybrid_preview.py` · `backend/app/ai/fact_extraction.py` | preview births read from group-event `objects`; provider facts with bridge-only fields refused (`INTERNAL_FIELD_FROM_PROVIDER`) | same; `backend/tests/test_hybrid_preview_fixtures.py` |

## Local Scene3D unified visual language

Run `docs/evaluation/geometry/runs/scene3d-unified-visual-language/`; contract `docs/architecture/SCENE3D_VISUAL_LANGUAGE.md`.
`frontend/src/simulations/domains/geometry/scene3d-roles.ts` extends the existing shared role authority with typed
`PHONG_CACH_SCENE3D`, `vaiTroMien` (surface/formation metadata) and `vaiTroKhoi` (complete construction history,
stable through visibility/array-order changes). `scene3d-view.tsx::buildObject3D` consumes these for every mesh
technique; unlit single-pass flat fills and common lit shells preserve existing depth/occlusion/camera rules.
Per-owner `spanMaterial` reuses encountered line styles; `disposeScene3DObject` releases attached/inactive resources.
CSS causal blue in `styles/tokens.css` stays locked by role tests. Behavior tests:
`scene3d-unified-materials.test.ts`, existing material/hidden-line/role tests. A/B/C and browser measurements live
only in the run; no product theme UI, backend authority or route/cache change.

**SGK_REFERENCE port** (run `docs/evaluation/geometry/runs/scene3d-html-visual-port/`): `PHONG_CACH_SCENE3D` now
carries the reference palette plus `fatPx` and `rightAngle`. `scene3d-view.tsx::voKhoiHaiLuot` (unlit back+front shell
passes), `dauGocVuong` + exported `datCoGocVuong(roots, cam, hCss)` (per-frame screen-sized right-angle marks, dedupe);
`scene3d-edge-visibility.ts::heSoNetTheoKhung(hCss)` (Line2 width scale); `scene3d-subentities.ts::diemTaiDinhThietDien`
(points at a section vertex, exact coordinates — label style only); `scene3d-camera.ts::HUONG_SGK` (view-scorer pull).
Tests: `scene3d.test.tsx` "SGK: ký hiệu vuông góc…", `simulation-visual-consistency-session1.test.tsx`.

## Final visual UX quality correction (`research/visual-ux-final-quality`)

Run `docs/evaluation/geometry/runs/visual-ux-final-quality/`. Presentation-only corrections reuse `UnsupportedNotice` in `SimulationWorkspace.tsx` (structured refusal labels, exact code-token cleanup, collapsed diagnostics); `phanTichToanHocCuaCanh` in `scene3d-model.ts` (verified solid display mappings, safe fallback labels, declared length-unit context); `Scene3DExplorer.tsx` (superscripts, construction guidance, last-construction preview, explicit x-ray); `scene3d-playback.tsx` (x-ray prop forwarding); `scene3d-view.tsx::buildObject3D` (depth-correct fills by default, x-ray only by user choice); and `scene3d-model.ts::diemHuuHan` (enclosing radial corners for first-load framing). Tests: `frontend/src/simulations/domains/geometry/final-quality.test.tsx`, existing section/cone/refusal/Explorer regression tests, and the run's `check-browser.mjs`. Backend authority, route/cache/default mode are unchanged.

## Simulation Visual Consistency & Learning UX (`research/simulation-visual-consistency-learning-ux`)

Run `docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/`. Two-session integrated campaign (`GO_SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_LOCAL`): Session 1 unifies `Scene3D` visual semantics across polyhedra and curved solids in `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (muted slate `nen(MAU.mesh)` `0x647a96` on `curved_solid`, `BASE_REGION` dark slate ring + cap fill vs. `SECTION_REGION` warm amber ring + `section_fill:<id>` translucent disk on `circle3`/`ellipse3`, auto-framing on load via `khungNhinSuPham`), `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`diemHuuHan` full 3D radial bounding extents for `curved_solid`/`circle3`/`ellipse3`), `frontend/src/simulations/domains/geometry/interaction-state.ts` (`HANG_MUC` base vs. section grouping), `frontend/src/simulations/domains/geometry/pick-target.ts` (`HANG_CU_THE` raycast specificity ranks), and backend/app/ai/adapter3_simulation.py (retired in Hybrid cutover) (`_run_curved_route` canonical `A'`/`B'`/`O'`/`R`/`h`/`r` notations and `surface_role`). Session 2 separates Mode A (Simulation default hiding all final requested answers via `tapKetQuaCuoi`) and Mode B (Mathematical Analysis panel `#geo3d-bang-phan-tich` via `phanTichToanHocCuaCanh` + 8-category `phanLoaiVat` in `scene3d-model.ts` and `Scene3DExplorer.tsx`). Tested in backend/tests/geometry/test_simulation_visual_ux_campaign.py (retired in Hybrid cutover), `frontend/src/simulations/domains/geometry/simulation-visual-consistency-session1.test.tsx`, `frontend/src/simulations/domains/geometry/simulation-learning-ux-session2.test.tsx`, and `docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/ux_eval.py`.

## Simulation evidence repair (`research/simulation-evidence-repair`)

Current capability authority: `docs/evaluation/geometry/runs/simulation-evidence-repair/capability-matrix.md`; supersedes unsupported residual-mesh claims in the historical campaign matrix. New evidence-only capture tooling lives in that run (`capture.py`, binary subprocess streams; `probe-browser.mjs`, separate environment probe). Existing `run_browser_audit.mjs`, `full-gate.mjs`, product and test code are reused unchanged. Dedicated residual mesh NOT_IMPLEMENTED; standalone cone_frustum BLOCKED_BY_KERNEL; ellipse browser scope BACKEND_ONLY.

## Simulation Coverage & Visual Validation (`research/simulation-coverage-visual-validation`)

Run `docs/evaluation/geometry/runs/simulation-coverage-visual-validation/`. Seven-level simulation capability matrix (`SIMULATION_CAPABILITY_MATRIX.md`), real browser WebGL visual audit (`run_browser_audit.mjs`, `visual-acceptance-receipt.json`), P3 simulation breakage fixes (`frontend/src/simulations/domains/geometry/scene3d-view.tsx` and `scene3d-model.ts` scalar-radius & scalar-height `curved_solid` rendering and Z-axis bounding box; `interaction-state.ts` `HANG_MUC` & `laKhoi` classification for `segment3`, `circle3`, `ellipse3`, `curved_solid`; `backend/app/simulation/semantic_program/scene3d.py` & `simulation_state.py` `construct_curved_solid` -> `CREATE` and `circle3`/`ellipse3` -> `CREATE`/`GEOMETRY_CONSTRUCTION`), and P4 curved-solid expansion (`backend/app/simulation/geometry_functions/typed_fact_next.py` `typed-fact-next/1` and backend/app/ai/adapter3_simulation.py (retired in Hybrid cutover) `hybrid-simulation-adapter/3` delegating kind metadata to `curved.py::KHOI_CONG` for right circular cylinder, right circular cone + parallel circular / oblique elliptic sections, and sphere + circular plane section). Tested in `backend/tests/geometry/test_simulation_coverage_fixes.py`, backend/tests/geometry/test_simulation_coverage_curved.py (retired in Hybrid cutover), `frontend/src/simulations/domains/geometry/simulation-coverage-fixes.test.tsx`, and `docs/evaluation/geometry/runs/simulation-coverage-visual-validation/oracle_eval.py`.

## Wave 3A + Adapter /3 Controlled Reconciliation & Integration (`research/integration-wave3a-adapter3`)

Run `docs/evaluation/geometry/runs/wave3a-adapter3-integration/`. Reconciles Wave 3A (`research/hybrid-wave3a-volume-reasoning`, `fe9f5554`) with `TypedFactNext + Adapter /3` (`main` `f2bc01e3`) on a single mathematical authority (`backend/app/simulation/geometry_functions/engine.py`, `geometry-function-engine/9`): `adapter3_simulation.py` (`hybrid-simulation-adapter/3`) delegates single-solid volume squared certificates (`_the_tich2_khoi`), self-ratio refusal (`UNSUPPORTED_VOLUME_RATIO`), and residual-volume outward half-space containment & shared boundary face verification (`_mat_ngoai_khoi` $\to$ `RESIDUAL_CONTAINMENT_UNPROVED`) to `engine.py`. Tested in backend/tests/geometry/test_wave3a_adapter3_integration.py (retired in Hybrid cutover).

## TypedFactNext (`typed-fact-next/1`) & Adapter /3 (`hybrid-simulation-adapter/3`) — Simulation-First Contract Expansion

Run `docs/evaluation/geometry/runs/typedfact-next-adapter3-simulation/`; contract `docs/architecture/TYPEDFACT_NEXT_ADAPTER3_CONTRACT.md`.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/typed_fact_next.py` | Versioned simulation-first contract `TYPED_FACT_NEXT_SCHEMA_VERSION = "typed-fact-next/1"` (`TypedFactNextPayload`, `SolidSpec`, `PremiseSpec`, `DerivedPlaneSectionSpec`, `GeometricRelationSpec`, `SimulationGoalSpec`, `MathGoalSpec`, `DerivedObjectIdentity`, `parse_qualified_ref`, `parse_typed_fact_next`). Coexists with unchanged `TypedFact` (`planner.py`). | backend/tests/geometry/test_typedfact_next_adapter3.py (retired in Hybrid cutover) (`19/19`) |
| backend/app/ai/adapter3_simulation.py (retired in Hybrid cutover) | `ADAPTER_V3_VERSION = "hybrid-simulation-adapter/3"`, `ROUTE_D_SIMULATION_SCHEMA_VERSION = "hybrid-route-d-simulation/3"`, `run_typed_fact_next_route`, `build_adapter3_simulation_response`. Validates source quotes & numbers, resolves `solid_id::label` (`SolidQualifiedRef`) & shared geometry (Slice B), synthesizes unnamed cutting-plane section vertices & derived sub-solids on top of `_Dung` and `SemanticProgramInterpreter` (Slice A), certifies `volume_ratio` & `residual_volume`, and enriches `Scene3D` without leaking internal identifiers. Coexists with unchanged Adapter `/2` (`hybrid_preview.py`). | backend/tests/geometry/test_typedfact_next_adapter3.py (retired in Hybrid cutover) (`19/19`), `frontend/src/simulations/domains/geometry/adapter3-simulation-demos.test.tsx` (`4/4`) |

## Exact composite volume reasoning — Wave 3A local research

Run `docs/evaluation/geometry/runs/volume-reasoning/`; contract `docs/architecture/WAVE3A_CONTRACT_DECISION.md`.
`backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/11`) registers internal (`provider_offered=False`)
`ask_volume_ratio` (`AskVolumeRatioArgs`, distinct solids enforced) and `ask_residual_volume` (`AskResidualVolumeArgs`, 1–2 subtracted solids),
closed Vietnamese question grammars (`_CUM_HOI`), ordered solid operand binding (`_ten_khoi_khop`, `_ds_khoi_khop`), and dimensionless unit
rejection on `"ratio"` (`QUESTION_CONTEXT_UNSUPPORTED`). `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/11`)
accepts `volume_ratio` and `residual_volume` via `WithJsonSchema(FLAT_QUANTITIES)` (preserving `FLAT_EXTRACTION_SCHEMA_SHA256`), resolves solid
operands via `_khoi_tu_toan_hang`, and places composite volume asks in `Tier 5` after all referenced solid construction calls.
`backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/9`) computes `_the_tich2_khoi`, `_mat_ngoai_khoi` (strict
convexity + outward face planes), `_kiem_phan_con_lai` (outward half-space containment, shared boundary face, 3D SAT interior disjointness over
face normals + edge-pair cross products, positive residual check), `ratio_certificates`, `residual_certificates`, and post-execution self-checks.
`backend/app/simulation/semantic_program/interpreter.py` supports `Radical` arithmetic (`+`, `-`, `*`) and `parse_exact` rational string literals;
`simulation_state.py` and `display_names.py` support `"assign.volume_ratio"` and `"assign.residual_volume"` without fabricating residual 3D solid
meshes in `Scene3D.objects`. Tested in `backend/tests/geometry/test_wave3a_volume_reasoning.py`.

## Composite geometry — Wave 2C local research

Run `docs/evaluation/geometry/runs/composite-geometry/`; contract `docs/architecture/COMPOSITE_GEOMETRY_CONTRACT.md`.
`backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/8`) extends existing pyramid construction
to determined derived bases in one root Gram chart, emits per-solid point prerequisites, checks base coplanarity/simple
faces, and cross-checks composite volumes with `_the_tich2_chop` (Gram area × altitude). `hop_dong_to_po_da_khai` emits
internal vertex-set-bound topology maps for multiple source-declared solids; `backend/app/simulation/semantic_program/formation.py::lop_khoi`
resolves each map entry without guessing an apex. `backend/app/simulation/geometry_functions/registry.py::_kiem_mat_chung`
(`geometry-functions/10`) verifies explicit named common-face membership in both pyramids. Planner /10 and its budgets
are reused unchanged. No new provider function or TypedFact field.

`backend/tests/geometry/test_composite_geometry.py` owns exact oracle, shared-face, degeneracy, source-tamper, timeline,
renaming, ordering and corpus regression checks. `backend/scripts/measure_composite_geometry.py` measures planner,
source gate, exact served, goal coverage and scene validity separately on the same locked development corpus with an
independent similarity/area-ratio oracle; it refuses to overwrite output. Adapter /2 verification adds only declared
Registry /9→/10 and Engine /7→/8 identity pairs in `backend/scripts/export_hybrid_preview_fixtures.py`.

## Hybrid Architecture Wave 1 — exact Gram-metric certificates & dependency-aware planner (research/hybrid-architecture-wave1-exact-certificates-planner, Hybrid product off)

Run `docs/evaluation/geometry/runs/hybrid-architecture-wave1-exact-certificates-planner/`. Resolves `ISSUE-ARCH-SCENE3D-ALTITUDE-CERTIFICATE-MISSING` (Wave 1A) and `GAP-C1` / `ISSUE-RESEARCH-HYBRID-AUXILIARY-BEFORE-SOLID` (Wave 1B) on branch.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/certificates.py` | Exact `Fraction` Gram-metric perpendicularity certification: `validate_gram_metric_spd` (Sylvester positive-definiteness, never falls back to $I_3$), `certify_line_plane_perpendicularity` ($\langle h, u \rangle_G = 0$, $\langle h, v \rangle_G = 0$, $\det(\text{Gram}(u, v)) > 0$, exact endpoint incidence), `certify_deductive_line_plane_perpendicularity` (`LINE_PERP_TWO_INTERSECTING_LINES_IN_PLANE`), `verify_perpendicular_witness` (tamper verifier), `attach_scene_perpendicular_certificates` (`segment3.perpendicular_witness` on right altitudes & right prism lateral edges across Euclidean and oblique Gram charts) | `backend/tests/geometry/test_hybrid_wave1_exact_certificates.py` (`10/10` incl. `12` served Hybrid fixtures & `8` tamper vectors) |
| `backend/app/ai/function_route.py::_gan_nhan_chung_duong_cao_chinh_xac` | Delegates post-build Scene3D perpendicular certificate attachment to `certificates.attach_scene_perpendicular_certificates` | same; `backend/tests/test_hybrid_preview_fixtures.py` (`41/41`) |
| `backend/app/simulation/semantic_program/quantity_annotations.py::_gan_chung_chi_vuong_goc_doan`, `scene3d.py::_TRUONG["segment3"]` | Attaches and preserves certified `segment3.perpendicular_witness` (`exact-gram-line-plane-orthogonality/1`) on Path A altitude/vertical segments (`CONSTRUCT_HEIGHT`, `S1_side_height_volume` `SO`, `square_pyramid_envelope.json` `chieu_cao_SA`) while keeping `"witness" not in quantity.annotation` and zero `_ROUTE_D` imports on `LLM_ONLY`; labels say only what is checked (`rule` `formation_construct_height` / `prism_lateral_altitude`, `status` `ENGINE_VERIFIED`); prism detection reads the solid's `shape_class` (`PRISM_LIKE`) ⇒ every right-prism / cuboid / cube lateral edge. Changing served witness content needs a `CACHE_VERSION` bump (127) | `backend/tests/geometry/test_hybrid_wave1_exact_certificates.py`, `backend/tests/geometry/test_regular_square_pyramid_height.py` (`20/20`), `backend/tests/test_cache_segment_witness_invalidation.py` (genuine v126 rows miss, v127 hit keeps the witness) |
| `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` | Guards `o.type === "point3"` before emitting dashed projection witness lines (`nhan_chung:${o.id}`), so `segment3.perpendicular_witness` feeds `scene3d-view.tsx` right-angle markers without duplicating dashed projection lines | `frontend/src/simulations/domains/geometry/scene3d-annotations.test.ts` (`34/34`) |
| `backend/app/simulation/geometry_functions/planner.py::_sap_xep_phu_thuoc_loi_goi` | Explicit directed dependency graph (`direct_deps` + `ordering_deps` across `Tier 0` root solid declarations $\to$ `Tier 1` base foundation $\to$ `Tier 2` apex-foot point constructors $\to$ `Tier 3` apex/solid premises $\to$ `Tier 4` post-solid auxiliaries & composite sub-solids $\to$ `Tier 5` asks), fail-closed dangling/cycle rejection (`DANGLING_DEPENDENCY`, `UNKNOWN_DERIVED_REFERENCE`, `UNKNOWN_SOLID`, `DEPENDENCY_CYCLE`, `UNDERDETERMINED_POINT`), and deterministic min-heap Kahn topological sort preserving valid existing call sequences (`H12` and all `41/41` Adapter `/2` fixtures) | `backend/tests/geometry/test_hybrid_wave1_dependency_planner.py` (`10/10`) |
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/7`) — `goal_slots`, `goal_target_keys`, `GOAL_VERIFIER_TARGET`, `FunctionSpec.provider_offered`, `ask_angle_lines` | Goal-directed composition (run `goal-directed-function-composition`): ONE reader of a planning contract's typed slots for the planner (fills them), the `effect-chain` gate (re-binds each target slot to the source: points `t`/`t1,t2`, plane `{M}`, line `{L}`) and the engine (verifier by target); `centroid` producer contract (the experimental contract, promoted unchanged); angle goal contracts on `ask_angle_line_plane` and the route-B-only primitive `ask_angle_lines` (`provider_offered=False` ⇒ never in `PROVIDER_FUNCTIONS` / route A declarations) | `backend/tests/geometry/test_goal_directed_function_composition.py` (`83/83`; 77 RED on `ce5b2575`) |
| `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/8`) — `_toan_hang_muc_tieu`, `_doi_tac`, `_dich_muc_tieu` | A question on a described point fills a goal contract's slots by TYPE: the described point first, `points_a` = the named partner of a LINE through it, `points_b` = the target (n points / a 2-label line / a ≥ 3-label plane); never a position guessed inside a list. Named questions enter the resolver only when every slot is a point (length, area); named angles keep their direct rule (`(line, line)` ⇒ `ask_angle_lines`) | `backend/tests/geometry/test_goal_directed_function_composition.py`, `backend/tests/geometry/test_contract_driven_goal_composition.py` |
| `backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/6`) — `_Dung._goc_hai_duong_cos2`, `_KIEM_DICH["angle_lines"]` | `ask_angle_lines` IR (`angle_cos_sq` of two `line3`), degenerate-line precheck, independent line–line Gram verifier ⟨u,v⟩²/(⟨u,u⟩⟨v,v⟩) after execution and on `effect-chain` targets; `kc2_dich` picks the verifier from `GOAL_VERIFIER_TARGET` | `backend/tests/geometry/test_goal_directed_function_composition.py` |
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/8`) — `divide_segment`, `_ty_so_dung_nguon`, `POINT_PRODUCERS`, `MAT_VUONG_DUONG`, `_kiem_mat_vuong_duong` | Geometry capability expansion (run `geometry-capability-expansion`): ratio point P = (1 − t)A + tB (t = AP/AB) with a closed equation grammar the gate SOLVES for t; one list of point producers; the plane through a point ⊥ a line decomposed into existing `orthogonal_projection_line` + `translate_point` + section, source-bound by the parametrised derived-plane binder (`mat_song_song_dung_nguon(…, duong=)`); question-context gate masks validated construction definitions | `backend/tests/geometry/test_geometry_capability_expansion.py` (`32/32`; 18 RED on `224328a2`, 4 review fixes RED on `56eff5c3`) |
| `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/9`) — `FLAT_POINT_KINDS`, `_ty_so`, `_mat_vuong_duong` | `TypedFact.point_kind` accepts `divide_segment` while its JSON schema (the frozen `flat` provider surface) offers only `FLAT_POINT_KINDS`; ratio validation (`INVALID_RATIO`); `MAT_VUONG_DUONG` anchors from the pyramid structure; `plane_relation = perpendicular` with ≥ 3 labels stays `PLANE_NOT_UNIQUE` | `backend/tests/geometry/test_geometry_capability_expansion.py` |
| `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/16`) — `_mat_vuong_duong`; `registry.py` (`geometry-functions/15`) — `_TU_KHOI`, `_cum_goi_khoi` | Run `hybrid-v2-planner-generalization`: `MAT_VUONG_DUONG` anchors from the solid seen as two layers (pyramid base/apex, prism base/top), so a prism/cuboid/cube plane through a point ⊥ a vertex-to-vertex line is decomposed with the same primitives (pyramid anchors unchanged); section phrases accept bare "chóp" / "lăng trụ" / "tứ diện"; every bound section reference must name the cut solid (symbol, or kind word without one), closing a fail-open where a shared plane's merged quotes satisfied `_khoi_trong_quote` | `backend/tests/geometry/test_prism_perpendicular_section_planning.py` (corpus + oracle in the run folder) |
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/16`) — `_loai_cum_dung`, `_GOI_NGUON` | Run `hybrid-v2-planner-premerge-review`: a solid kind word written without its symbol must be true of the validated cut solid — generic "chóp"/"lăng trụ" keep the pyramid-/prism-like test; specific "tứ diện", "hộp", "hộp chữ nhật", "lập phương", "đứng", "đều", "tam/tứ/… giác" are checked against the gate's calls (`_khoi_khop`, `_cum_goi_khoi`) | `backend/tests/geometry/test_solid_kind_source_binding.py` (adversarial cases in the run folder) |
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/17`) — `_khoi_khop`, `_cum_goi_khoi`, `_doc_phep_dung_cau_hoi`, `_mat_hai_duong_dung_nguon`, `mat_cat_dung_nguon`, `_khoi_ro_cum`, `_ten_khoi_khop`, `_ds_khoi_khop` | Run `hybrid-v2-source-kind-consistency` (`SOURCE_CONTRADICTION_MUST_FAIL_CLOSED`, reversing `I-1`): whenever an explicit solid-kind phrase is written alongside a solid symbol in a volume, residual-volume, volume-ratio, or cross-section reference, both the symbol identity AND `_loai_cum_dung` must be true of the grounded solid (`124/124` adversarial, `31/31` symbol+kind) | `backend/tests/geometry/test_solid_kind_source_binding.py` · `backend/tests/geometry/test_hybrid_ask_operand_binding.py` |
| `backend/app/simulation/geometry_functions/engine.py` — `_Dung.kiem_chung_chi_thiet_dien`, `KetQuaTuyen.section_certificates`; `backend/app/ai/adapter4_route.py` — `_validate_engine_derived_section`, `build_adapter4_response`; `backend/app/ai/function_route.py` — `_an_dinh_thiet_dien_phu` | Run `hybrid-v2-adapter4-plane-section-certificate` (`HYBRID_V2_ADAPTER4_PLANE_ONLY_SECTION_CERTIFICATE`): closes the `ADAPTER_INTEGRATION_GAP` for plane-only derived sections (`MAT_VUONG_DUONG`, `MAT_SONG_SONG`, `MAT_HAI_DUONG`) with Category B `plane-section-certificate/1` (`rule = "engine_derived_plane_section"`, `producer = "engine.kiem_chung_chi_thiet_dien"`), strictly separated from Category A (`DINH_CAT_CANH`), verifying all 10 mathematical/structural invariants in exact `Fraction` arithmetic and guarding coincident plane-construction translate labels (`H`, `H1`) from leaking into learner section names (`36/36` corpus: `18/18` positive, `18/18` negative/tamper) | `backend/tests/geometry/test_adapter4_plane_section_certificate.py` (`39/39`) · `backend/tests/geometry/test_prism_perpendicular_section_planning.py` (`17/17`) |
| `backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/7`) — `_chuoi_goc_vuong`, `_kiem_mat_vuong_duong`, prism lateral vector | right-angle-chain (right trapezoid) base chart (`UNSUPPORTED_IRRATIONAL_LAYOUT` for an irrational leg ratio), oblique prism top vertices by one lateral vector, exact ratio points (IR `divide_segment`), ⊥-line plane re-checked in the Gram metric and against the kernel's `plane_through_point_perpendicular_to`, then the shared face check (`SECTION_PLANE_IS_FACE`) | `backend/tests/geometry/test_geometry_capability_expansion.py` |
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/9`) — `_la_doan`, `_phan_tich_cau`, `_lien_ket_cau`, `_lien_ket_khop`, `_so_theo_vai_tro`, closed clauses `_C_KHOI` `_C_DAY` `_C_VAI` `_C_DOAN` `_C_VUONG` `_C_DIEM` `_C_CHIEU` `_C_MAT` `_C_DCAO`, `_token_rang_buoc`, `_canh_khop`, `_span_rang_buoc`, `_mat_nhan_hop_le`, goal tokens `{N}` `{J}` `{K}`, `_doc_nhom`, `_cau_tien_de_dong_hop_le` | Source gate hardening (`source-gate-hardening`, SG-1..SG-6 + `_kiem_so_dinh_nguon`) and Follow-up A+B (`source-gate-followup-ab`): a segment label is a whole word; a height / regular-polygon side / unnamed segment takes its value ONLY from a sentence that parses completely in a closed clause grammar about its own solid — any clause outside it, or a subject-changing clause (face, triangle, altitude, projection), binds no role (no owner inferred from prose); shape-constraint values compared as (value², parameter a) everywhere; shared goal-wording tokens; the next request verb in a closed ask tail; line_ref faces of ≥ 3 labels and the intersection named inline in the distance question that reads it; `right_triangle` premise ↔ `right_angle`; `_kiem_don_vi_hoi` and `_kiem_du_kien_cau_hoi` include `_mau_hoi_tat_ca()` and auxiliary `effect-chain` goal spans `buoc` for multi-goal sentences with unnamed described-point contracts (Fix A); `_C_DOAN`/`_C_VUONG`/`_C_NOI` accept `"với"` and `_kiem_nguon_dong` + `_cau_tien_de_dong_hop_le` validate compound premise spans on the `line_ref` / `MAT_HAI_DUONG` slice when every clause is parsed by `_phan_tich_cau` (`tag != "mo"`) and backed 1-to-1 by validated calls (Fix B) | `backend/tests/geometry/test_source_gate_hardening.py` (`235`; 56 RED on `6973c4b6`, T3-1..T3-11 review probes for `_kiem_so_dinh_nguon`, and 9 Follow-up A+B tests) |
| `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/10`) | a `line_ref` producer names each face by ≥ 3 distinct labels ((ABCD)); coplanarity is the engine's `NON_COPLANAR_POINTS` | `backend/tests/geometry/test_source_gate_hardening.py` |
| `backend/scripts/measure_source_gate_hardening.py` | Baseline comparison (0 model calls, refuses to overwrite): arms `hardened` / `baseline-main` on the run's locked corpus (groups A repro · B unseen variants · C negatives) against its independent `oracle.py`; exact value + power of a, goal coverage, verbatim provenance, refusal-code changes classified | `docs/evaluation/geometry/runs/source-gate-hardening/results/` |
| `backend/scripts/measure_geometry_capability_expansion.py` | Baseline comparison (0 model calls, refuses to overwrite): arms `expansion` / `pre-expansion-main` (`--base-root`) on the run's dev corpus with its independent `oracle.py`; records executed constructs, chains, search cost, timeline | `docs/evaluation/geometry/runs/geometry-capability-expansion/results/` |
| `backend/scripts/measure_goal_directed_composition.py` | Comparative/ablation harness, 0 model calls, refuses to overwrite: arms `goal-directed` · `single-step` · `no-composition` · `rule-based` · `pre-composition-main` (`--base-root`) on the run's dev + locked holdout corpora with its independent `oracle.py`; `bundle-arm` = supplementary arms on the preregistered 174-row bundle | `docs/evaluation/geometry/runs/goal-directed-function-composition/results/` |
| `backend/scripts/export_hybrid_preview_fixtures.py::IDENTITY_DELTAS`, `_restore_declared_identity` | `--verify` maps a fresh response back to the stored route D identity ONLY through declared old → new version pairs and the preview fingerprint recomputed on both sides; every other byte must equal the fixture | `backend/tests/test_hybrid_preview_fixtures.py::test_identity_restore_maps_only_declared_version_pairs` |

## Hybrid offline readiness (research/hybrid-offline-readiness-finalization, integrated on main f0560449, Hybrid product off)

Run `docs/evaluation/geometry/runs/hybrid-offline-readiness-finalization/`. HFOI-F3…F6 = open items of
`ISSUE-ARCH-HYBRID-FRONTEND-OFFLINE-INTEGRATION` (distinct from the resolved Scene3D F5/F6 issues).

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/semantic_program/scale_normalization.py::loai_nhan_doan` | ONE predicate for every "segment label = value" reader of the text: `DO_DAI` / `BIEU_THUC` (operand+operator, scalar product, vector word/arrow, vector zero, "(vectơ)") / `DIEU_KIEN` ("khi/nếu"); `nhan_doan_dung_mot_minh` = `DO_DAI` | `tests/geometry/test_source_length_vector_context.py` (fault-injected) |
| `backend/app/simulation/semantic_program/segment_relation.py` — `_moi_doan_co_do_dai`, `cac_doan_truoc(tien_to, sau_so)`, `NHAN_BIEU_THUC`, `xoa_cau_do_dai`, `loai_cau_do_dai` | Numeric source lengths skip expressions; a conditional alone gives no length, a conflicting one makes the segment ambiguous; an expression's number is labelled `NHAN_BIEU_THUC` (never a bare number that would evidence any segment); `shape_constraint.phan_chua_doc` removes only real length sentences | same; reader parity over 1889 committed texts in the run |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` | The single transport boundary for `{schema_version, envelope, route_d}`: `docPhanHoiHybrid` validates the wrapper and builds a `HybridPreviewView` (`hybrid_preview` key: symbolic answers bound to `kq_<id>` and cross-checked with the a = 1 scene value; observations with relation TYPE from `planner.trace` and an anchor step); `kiemHybridView` re-checks it in `semantic/index.ts::validateEnvelope`; `hybridTaiBuoc` = what a timeline step may show; `cauQuanSat` = observation wording. Also accepts Adapter /4 (`HYBRID_SIMULATION_SCHEMA`/`HYBRID_SIMULATION_ADAPTER`): exact identity (`typed-fact-next/2`, `registry.kiem_nguon`), refusal code = envelope `reason_code` with no scene, and `kiemSections` (private; never throws, malformed shapes refuse) checks each `HybridSectionView` against the scene — no dangling `depends` or `formation.steps[].visible_ids`; per-provenance rule `LUAT_NGUON` from the planner (`SOURCE_NAMED` stated + named point; `STATED_UNNAMED` stated + unnamed auxiliary; `DERIVED_FRESH` unstated + unnamed auxiliary, role `VAI_DIEM_PHU`; `THROUGH_POINT_REUSE` named point the section plane depends on; `REUSED_INTERSECTION` unconstrained); edge sources; closure certificate (non-empty rule) cycle = scene polygon. A certificate-less (plane-only) section is accepted only when the scene has no solid besides the cut one. The scene cannot distinguish `STATED_UNNAMED` from `DERIVED_FRESH`: that is backend authority. Compares backend data only, computes no geometry. No network call | `components/hybrid-preview-contract.test.tsx` HFOI-F3/F4 · `components/adapter4-consumer.test.tsx` |
| `frontend/src/simulations/domains/geometry/scene3d-model.ts::ghiChuGiaTriDung`, `tapKetQuaCuoi` | HFOI-F3: one qualifier for every place a value of a symbolic-unit scene is shown (`a = 1` construction, not general answer); `tapKetQuaCuoi(scene, hybrid)` identifies final-result quantity IDs and bidirectional `same_as`/`alias_of` aliases across Path A and Path B while leaving pure model functions intact | `components/hybrid-preview-contract.test.tsx` |
| `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` | Simulation-First learner UX: filters `dapAnAn = tapKetQuaCuoi(day, hybrid)` out of `daiLuong` and passes `hiddenIds: dapAnAn` to `Scene3DPlayer` (suppressing final answer cards/badges/toggle while preserving given/intermediate quantities, 3D distance witnesses, perpendicular markers, `[data-length-unit]`, `[data-route-d-observation]`, and `.geo3d-huong-dan` observation guidance) | run `simulation-first-ux/verify-simulation-first-ux.mjs` across Path A & Path B at desktop (`1440×900`) and compact (`390×844`) viewports |
| `frontend/src/simulations/domains/geometry/scene3d-view.tsx` + `scene3d-annotations.ts::AnnotationView.hiddenIds` | Filter answer text and hit targets (`nhanChu`) separately from certified annotation entries (`nhanSoDo`), so hiding an answer preserves its distance witness geometry | same browser test; `scene3d-annotations.test.ts` |

Review continuation: radical vector coefficients/coordinate tuple operands do not become scalar source lengths;
conditional vector magnitudes are compared but never treated as premises for SOURCE. Wrapper null entries reject;
`kiemHybridView` requires the final-step observation anchor even for directly supplied views. Adapter `/2` remains
unchanged and cannot identify the operands of a goal-check relation. No second mathematical authority was created.

## Scene3D metric acceptance boundary (research/scene3d-plane-grid-camera)

Run `docs/evaluation/geometry/runs/scene3d-metric-boundary/` corrects the previous renderer-only F2 semantics.

| Module | Owns | Verification |
|---|---|---|
| `frontend/src/simulations/types.ts::SimulationModule.validateEnvelope?` | Optional whole-envelope validation returning the module's `ConfigResult`; store only delegates | `state/store.test.ts`, `components/hybrid-preview-contract.test.tsx` M2 #7 |
| `frontend/src/simulations/domains/semantic/index.ts::validateEnvelope` | Supplied Scene3D must pass `hopLeScene3D` and actual `veKhongGian` conversion before config/init/history; absent/null scene uses legacy config validation | `components/scene3d-envelope-boundary.test.tsx`, `geometry/product-envelope-rendering.test.tsx` |
| `frontend/src/simulations/domains/geometry/scene3d-model.ts::hopLeChartMetric` | Sole metric authority; chart transform delegates; serialization rejects overflow | `geometry/scene3d-chart.test.ts`, boundary negatives |
| `frontend/src/state/store.ts::loadEnvelope` | Catches module validation errors, clears stale active on failure, returns to visible error; rejected history is retained and not replayed | boundary API/direct/history/2D tests |

No history schema/cache/provider/runtime change; existing Scene3D guard remains shallow, not a full payload schema validator.

## Hybrid preview contract hardening (research/hybrid-preview-contract-hardening, Hybrid product off)

Run `docs/evaluation/geometry/runs/hybrid-preview-contract-hardening/`; frontend data contract
`docs/architecture/HYBRID_PREVIEW_FRONTEND_CONTRACT.md`.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/ai/hybrid_preview.py` | `ADAPTER_VERSION = hybrid-preview-adapter/2`. `classify_refusal(code, planner, *, adapter, problem_text)` → `RefusalClass(group, failure_category, refusal_cause, message)`. The table `_NHOM` groups each refusal code by what failed (CAPABILITY — including Route D's extraction escape `OUT_OF_SCOPE` —, MISSING_DATA, INVALID_DATA, SOURCE_UNVERIFIED, RESULT_UNVERIFIED, INCONCLUSIVE, EXTRACTION_FAILED, INTEGRITY) into existing categories only; the preview never emits `out_of_scope`. FALLBACK is `geometry_generation_failed`, never `capability_gap`. Every refusal envelope carries `refusal_cause`: SOURCE only via `_de_ghi_do_dai_khong_duong(problem_text)` (`refusal_cause.do_dai_de_ghi_khong_duong`). The proof-text backstop matches on a detection copy (`_ban_do`: NFKC, `Cf` and uncomposed `Mn` dropped, dashes and minus signs folded; `_` counts as a separator) and never changes the served text. | `backend/tests/test_hybrid_preview_contract.py` (source-scan lock: every literal Route D / kernel refusal code is classified) |
| `backend/scripts/export_hybrid_preview_fixtures.py` | `--out` / `--verify` of the offline envelope fixtures. Runs the real endpoint in-process with an ephemeral token, the network blocked and committed inputs only; refuses to overwrite or to export from an uncommitted `backend/app` or input (`INPUT_PATHS`). The contract bundle is `runs/scene3d-to-hybrid-v2-replacement/fixtures-adapter-2-cache130/` (CACHE 130; `hybrid-preview-contract-hardening/fixtures-adapter-2/` and `fixtures/` superseded). Each fixture records source + `input_sha256`, producer (commit, product commit, `measured_system_hash`, adapter/envelope versions), expected outcome, response + `response_sha256`. | `backend/tests/test_hybrid_preview_fixtures.py` |

## Route D offline preview (research/hybrid-route-d-preview-wiring, Hybrid product off)

Run `docs/evaluation/geometry/runs/hybrid-route-d-preview-wiring/`; contract `docs/architecture/HYBRID_ROUTE_D_PREVIEW.md`.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/ai/hybrid_preview.py` | The ONE Route D preview boundary: `preview_identity(contract)` (Registry/Planner/Engine versions, extraction surface, adapter/envelope versions, `OFFLINE_FIXTURE_ONLY`), `preview_runtime_identity(policy)`, `run_preview(problem_text, fixtures, policy)` (server fixture data only, no transport), `adapt_result` → `HybridPreviewEnvelope` (`hybrid-route-d-preview/1`: validated semantic envelope + `route_d` metadata: Geometry IR, exact answers, provenance, trace, planner goal checks, `length_unit`); refusals `PREVIEW_*` incl. `PREVIEW_IDENTITY_CHANGED`. | `backend/tests/test_hybrid_preview_api.py` |
| `backend/app/main.py` | `POST /api/preview/hybrid` (async; OFF 404 → operator gate 403 → body validation → threadpool), `HybridPreviewBody`; `_policy_identity` raises for a preview policy (never the product cache). | `test_hybrid_preview_api.py` |
| backend/app/ai/pipeline.py (HISTORICAL_REMOVED in Hybrid cutover) | `RoutePolicy.hybrid_preview_enabled` / `response_contract` / `preview_surface`; `route_policy_snapshot(env, *, preview=False)` — only `preview=True` callers (the endpoint, diagnostics) can enable it. | `test_hybrid_preview_api.py::test_preview_policy_does_not_change_analyze_or_default_cache_identity` |
| `backend/app/runtime_identity.py` | `route_policy` and `hybrid_route_d_preview` fields of `/api/health` / `/api/diagnostics/runtime`: preview OFF ⇒ `{"enabled": false}` and NO Route D import; ON ⇒ versions, surface, fingerprint, `token_configured` (Route D metadata modules load; extraction/planning never run). `HYBRID_PREVIEW_TOKEN_MIN_LENGTH` lives in `ai/pipeline.py`. | `test_hybrid_preview_api.py::test_health_with_preview_off_never_loads_route_d`, `::test_diagnostics_*` |

## Pre-main hardening of the Hybrid candidate (research/hybrid-pre-main-hardening, Hybrid off)

Run `docs/evaluation/geometry/runs/hybrid-pre-main-hardening/`, on top of `research/hybrid-backend-integration` `2620cffa`.

| Module | Owns | Verification |
|---|---|---|
| backend/app/ai/pipeline.py (retired in Hybrid cutover) | `RoutePolicy` (frozen route snapshot of one analyze: `geometry_compiler_mode`, `env()`, `fingerprint()` = `None` in the default mode, else 8 hex of mode + compiler-layer versions), `route_policy_snapshot(env=None)`; `run_pipeline(..., route_policy=None)` threads it to `_chay_duong_hinh_hoc` → `_semantic_route_attempt` → `quyet_dinh_dinh_tuyen(contract, route_policy.env())`. The compiler routing gate is imported explicitly (no `__import__`). | backend/tests/test_route_aware_cache.py (retired in Hybrid cutover); `backend/tests/geometry/test_structured_geometry_relations.py::test_Y_*` |
| `backend/app/main.py` | `_policy_identity(route_policy)` (= `CACHE_VERSION` in the default mode; `CACHE_VERSION:<fingerprint>` otherwise); `_cache_lookup(session, key, policy_version=None)`; `/api/analyze` takes ONE snapshot for lookup, pipeline and store. | backend/tests/test_route_aware_cache.py (retired in Hybrid cutover) |
| `backend/scripts/cache_clear.py` | `con_hieu_luc(policy_version, cache_version)` — a row is current for SOME route mode (`CACHE_VERSION` or `CACHE_VERSION:<fp>`); `--liet-ke` / `--cu` use it. | `test_route_aware_cache.py::test_cache_clear_khong_coi_hang_cua_che_do_khac_la_cu` |
| backend/app/simulation/geometry_compiler/routing.py (HISTORICAL_REMOVED in Hybrid cutover) | `dinh_danh_be_mat(che)` — versions of the compiler layers that decide output in mode `che` (`{}` unless `DETERMINISTIC_FIRST`), read at call time. | `test_route_aware_cache.py::test_identity_compiler_doi_khi_phien_ban_compiler_doi_va_vua_cot` |
| `backend/app/ai/fact_extraction.py` | `run_ai_fact_route(problem_text, transport, contract=None)` resolves the response contract once per call (request, surface and v3 gate agree). | `test_hybrid_backend_integration.py::test_response_contract_is_one_snapshot_per_call` |
| `backend/app/simulation/geometry_functions/registry.py` | `doc_so` refuses a zero length as `NON_POSITIVE_LENGTH` (route A and B). | `test_hybrid_backend_integration.py::test_zero_length_*` |
| `backend/app/simulation/geometry/metric.py` · `geometry_functions/engine.py` | `Metric.__post_init__` enforces symmetric positive definite (Sylvester, exact; `METRIC_NOT_EUCLIDEAN`); `_Dung.metric()` maps it to a coded refusal for every caller. | `test_hybrid_backend_integration.py::test_product_metric_type_rejects_non_spd_gram_matrices`, `::test_engine_*` |
| `backend/tests/geometry/test_hybrid_backend_integration.py` | `test_174_historical_answers_regression_and_independent_source_expectations` (regression vs `regression-174.json` SEPARATE from source-corpus expectations; `CAPABILITY_GAPS_174`), `_timeline_violations` + `test_timeline_dependency_closure_on_every_served_scene`, two-different-midpoints ownership case. | itself |

## Hybrid backend integration candidate (research/hybrid-backend-integration, Hybrid off)

Run `docs/evaluation/geometry/runs/hybrid-backend-integration/`; combines `semantic-extraction-v3-runtime-revision` (`bb014eb8`), `contract-driven-goal-composition` (`a629ebee`), and `step-math-validation` (`0dd1da5c`) at product commit `7507312b`.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/6`) | Possessive regex `_SAU_HOP_LE` preventing question-tail backtracking (`h07`); `PlanningContract` metadata for `AnswerAngleLinePlane` and `AnswerArea`; multi-goal certificate list validation in `_kiem_result_binding` (`list[dict]`, shared auxiliary bindings, target uniqueness, non-collinear area checks) | `backend/tests/geometry/test_hybrid_backend_integration.py`, `backend/tests/geometry/test_contract_driven_goal_composition.py`, `backend/tests/geometry/test_question_tail_runtime.py` |
| `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/7`) | `_cau_hoi_danh_sach`, `_hoach_dinh_danh_sach_muc_tieu` (multi-goal composition with shared construction deduplication and strict budget cap across goals); `_doc_muc_tieu_dien_tich`, `_doc_muc_tieu_goc` | `backend/tests/geometry/test_hybrid_backend_integration.py`, `backend/tests/geometry/test_contract_driven_goal_composition.py` |
| `backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/5`) | `_Dung.goc2_duong_mat`, `_Dung.dt2_tam_giac`, `_Dung.kiem_chuoi_hieu_ung` (per-goal exact Gram verification for `AnswerDistance`, `AnswerLength`, `AnswerAngleLinePlane`, `AnswerArea`) | `backend/tests/geometry/test_hybrid_backend_integration.py`, `backend/tests/geometry/test_contract_driven_goal_composition.py` |
| `backend/scripts/audit_step_math_validation.py` | Independent exact SymPy/Gram step-by-step mathematical oracle (`kiem_tra_toan_hoc_scene`) auditing 148 baseline scenes + 88 combined/discovery scenes + 10 counterexamples + 10 non-SPD/degenerate metric guards (never falls back to Euclidean `IDENTITY_METRIC`) | `backend/tests/geometry/test_step_math_validation.py`, `backend/tests/geometry/test_hybrid_backend_integration.py` |
| `backend/scripts/measure_goal_composition.py` · `backend/scripts/run_schema_contract_evaluation.py` · `backend/scripts/run_schema_contract_offline.py` | Slice A/B goal-composition harness (`40/40`); split-before-evaluate `PILOT`/`LOCKED` schema-contract evaluation runner and 8-cell subprocess watchdog offline runner (`ALLOW_LIVE_AI=0`) | `backend/tests/geometry/test_schema_contract_evaluation.py`, `backend/tests/geometry/test_schema_contract_offline.py`, `backend/tests/geometry/test_hybrid_backend_integration.py` |

## Hybrid semantic grounding reliability (research, Hybrid off)

Run `docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/`; frozen corpus/oracle at `2e08922a`.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` | `_mau_hoi_tat_ca`, `_cum_lon_nhat`: shared asked-object inventory; `_kiem_du_kien_cau_hoi` refuses uncovered requests (`REQUEST_NOT_ANSWERED`); `_cac_cau`/`PlanningContract.phrase` support alternate length operand order; `_cung_mat` requires complete-set containment; `nhom_mat_nguon` preserves source plane groups from the same grammar; `_kiem_nguon_dong` reads atomic cube premises | `test_source_grounding_reliability.py`, `test_source_grounding_review.py`, historical function/goal-entry tests |
| `backend/app/simulation/geometry_functions/engine.py` | `_Dung.kiem_mat_viet`: exact nondegeneracy and coplanarity of complete source plane groups before answering; also every label of a > 3-label question plane the call carries as three (`planner.KeHoach.named_planes` = `{call, labels}`, passed by `function_route.run_fact_route` beside `calls`). `_Dung.chon_ba_mat` (run once after layout, before any check) reorders each question plane so its first three labels are the first NON-collinear triple of the whole group (`_ba_nhan`) — label order never causes a refusal; `_Dung._mat_hoi` emits the question `construct_plane` through that triple with `label` = the full written name, e.g. `(BCC′B′)` (engine /13, planner /14, run `hybrid-v2-backend-generalization`) | same; `test_typed_fact_next_v2_named_plane.py` |
| Run `measure.py`, `oracle.py` | Offline authored-fact classification and independent Fraction squared-value oracle; no provider calls, never overwrite measurements | run corpus/results; no live-language claim |

## Scene3D visual correctness — Gemini review + CONTRACT-BE-1 (LOCAL integration branch, Hybrid off)

Run `docs/evaluation/geometry/runs/scene3d-visual-correctness/`. No new module.

| Module | Owns | Verification |
|---|---|---|
| `frontend/src/simulations/domains/geometry/scene3d-edge-visibility.ts` | `classifyWorldSegmentVisibility` + `WorldSolidOccluder`: visible/hidden/mixed spans of a NON-canonical world segment (line3 span, segment3, witness) against the solid faces; a span colinear with a canonical edge yields to that edge (drawn once) | `scene3d-hidden-lines.test.tsx` |
| `frontend/src/simulations/domains/geometry/scene3d-model.ts` | `daGiacMatPhang` (plane3 display polygon = convex hull of scene points on the plane, square patch fallback); `doanDuongThang` span from figure points ON the line only (FE-4 fix: the backend anchor is not a figure point); `diemChoDuong(objects, lineId)` = scene points + the kernel feet of witnesses `on` that line, so a foot outside the edge stays inside the drawn span (review fix); `huongChanVuongGoc` (right-angle marker display direction, not the mathematical relation) | `scene3d.test.tsx` (FE-4 regression) |
| `frontend/src/simulations/domains/geometry/scene3d-view.tsx` | Draws the plane hull, classifies non-canonical spans on every view change, witness colour/dim by `tang` (`vatNhanChung`), `NHAN_CHUNG_GOC` marker size | `scene3d.test.tsx`, browser receipts |
| `backend/app/simulation/geometry_functions/engine.py` · `backend/app/ai/function_route.py` | `KetQuaTuyen.targets`: IR names the source asks for (asked measure + its named operands; fresh effect-chain labels such as a foot excluded); the route writes them to `state["targets"]` because `build_simulation_state` got topology, not obligations | `test_function_discovery_planning.py` (`test_asked_distance_to_a_plane_is_the_result…`, `test_fresh_foot_is_never_a_target…`), `scene3d-auxiliary.test.ts` (CONTRACT-BE-1 block) |
| `backend/scripts/measure_function_discovery.py` (`--integration`) · `frontend/scripts/hybrid-section-visual.tsx` (`src=scene3d-integration`) · `frontend/scripts/result-binding-visual-check.mjs` (`--src scene3d-integration`) | 11 integration fixtures from the current backend (function discovery + result binding + goal entry positives, one refusal) and their harness/browser check | run `visual/` |

## Generalized Goal Entry — length goals (LOCAL research, Hybrid off)

Run `generalized-goal-entry`; contract `docs/architecture/GENERALIZED_GOAL_ENTRY_CONTRACT.md`. Reuses all existing geometry, IR and rendering.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` | `FunctionSpec.planning_extra`, `PlanningContract.goal`, `planning_contracts` / `planning_contract`: alternative mathematical effects of an existing function. `ask_length` adds `AnswerLength`; `_mau_muc_tieu_mo_ta` source pattern, full sentence and exact fresh-label certificate validation | `backend/tests/geometry/test_generalized_goal_entry.py` |
| `backend/app/simulation/geometry_functions/planner.py` | Metadata-driven `_cau_hoi` → `_EffectResolver.goal`; typed descriptor or named operands, all Answer effects bypass answer memoization; `_Choice.contract` selects the exact template; chain records an alternative effect | same |
| `backend/app/simulation/geometry_functions/engine.py` | `_Dung.kc2_dich` independently verifies point-target squared length using the existing Gram metric | same |
| `backend/scripts/measure_goal_entry.py` | Reuses Function Discovery bundle/arm/compare tooling; new length corpus, catalog ablations and real-route scene export, never overwrites results | run `baseline/`, `results/`, independent `oracle.py` |
| `frontend/scripts/goal-entry-browser-check.mjs` | Playwright Product store injection of exact route scenes, first/middle/final steps, point selection, shared harness object parity, hidden-source witness regression | run `visual/` |
| `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` · `scene3d-view.tsx` | Projection witnesses require both visible foot and source, including interaction hide/isolate. Hiding auxiliary carrier planes alone does not suppress the marker | `scene3d-annotations.test.ts`, Product browser check |


## Goal-directed function discovery — unnamed derived operands planned from contracts (LOCAL research, Hybrid off)

Run `docs/evaluation/geometry/runs/goal-directed-function-discovery/` (preregistration, independent `oracle.py` → `corpus.json`).
Extends the modules below; no new product module, solver, FactGraph or DSL; TypedFact schema bytes and provider prompts
unchanged; `DEFAULT_MODE = LLM_ONLY`, 0 live calls.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/5`) | `PlanningContract.call` / `fresh` / `descriptor` / `phrase` (call template, fresh label stem, unnamed-point description and its source phrase); `render_call` (the ONE writer of a call from a contract + slot bindings, shared by planner and gate), `same_call` (descriptor operands unordered); contracts on `midpoint` (Point, descriptor `midpoint`) and `ask_distance_point_plane` (AnswerDistance to a Plane); `_mau_khoang_cach_mo_ta` (closed ask phrase "khoảng cách từ ‹description, the contract's `phrase`› đến ‹plane / line / giao tuyến›"); `effect-chain` certificate check inside `_kiem_result_binding` (every call re-written from its contract, every non-leaf input produced in the chain, fresh labels, described operands + target bound to the source phrase, role/negation/asked/unit, strict sentence for result lines; malformed certificate ⇒ `AUXILIARY_RULE_MISMATCH`); the exact bound phrase spans travel `kiem_nguon` → `_kiem_phu(buoc)` → `_kiem_du_kien_cau_hoi(buoc)`, which reads only those | `backend/tests/geometry/test_function_discovery_planning.py` (9 positive, 16 negative incl. deviation D-1 xfail, scene order, 3 discovery cases with an experimental centroid contract, lying contract, registry ablation/order, 5 metamorphic, 5 budgets, 6 tampered certificates, route A, pinned provider surfaces) |
| `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/6`) | `_doc_toan_hang_mo_ta` (question `point_kind` + `points` = unnamed first operand; descriptions and arity looked up in contracts); `_cau_hoi` goal entry `AnswerDistance(("desc", kind, operands), target)`; `_EffectResolver` generalized: kind filter before a candidate is counted (`_loai`), `Point` needs that are descriptions, positional binding of input slots to producer effects, available-binding reuse for any `fresh` contract, emission from `render_call` (no `source_policy` switch), fresh labels per stem (`_nhan_tuoi`, scanner per stem), `trail` + `_chuoi` (`effect-chain` certificate, search stats `needs` / `candidates` / `depth`); old named-point certificate kept, its foot lookup now fail-closed | same + `test_result_binding_planning.py`, `test_hybrid_goal_decomposition.py` (mutant moved to the positional binding) |
| `backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/4`) | `_MO_TA` (definition predicates keyed by DESCRIPTION: midpoint, centroid), `_Dung.kiem_mo_ta` (described point checked on the built figure, independent of the chosen function), `_Dung.kc2_dich` + check after execution (answer² = Gram distance² to the certificate's target) | same (lying-contract test) |
| `backend/app/ai/function_route.py` | Fresh labels of an `effect-chain` certificate are `Điểm dựng phụ` / `binding: AUXILIARY` | same (scene test) |
| `backend/scripts/measure_function_discovery.py` | `bundle` (one Typed Facts input bundle of every corpus), `arm` (run it on another commit's code / a registry variant: production · no-midpoint · no-plane-ask · centroid · reversed · lying), `compare` (outcomes + pairwise case identity), `scenes` (browser fixtures); `experimental_centroid_contract` | run package `baseline/`, `results/` |
| `frontend/scripts/hybrid-section-visual.tsx` · `frontend/scripts/result-binding-visual-check.mjs` | harness source `src=function-discovery`; the check takes `--src` (default `result-binding`, unchanged) | run package `visual/` |

## Source-bound result planning — bounded effect-driven point–line distance (LOCAL research, Hybrid off)

Run `docs/evaluation/geometry/runs/source-bound-result-planning/`; preregistration `docs/evaluation/geometry/runs/goal-directed-planner-generalization-audit/next-slice-preregistration.md`. No new product module, solver, FactGraph or DSL; `DEFAULT_MODE = LLM_ONLY`, `CACHE_VERSION = 125`, 0 live calls.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` (`REGISTRY_VERSION = "geometry-functions/4"`) | `ProjectionLineArgs.line_ref` (`line` xor `line_ref`), `PlanningTerm` (`Point`, `Plane`, `Line`, `Foot`, `AnswerDistance`), `PlanningContract` on `intersection_line` / `orthogonal_projection_line` / `ask_length` (internal metadata, never serialized to `function_declarations`), `_kiem_result_binding` (validates `result-line-reference`, `result-line-alias`, and `effect_binding` auxiliary certificates against full enclosing sentences `_bien_cau` and `_hoi_dung_cum`, checks 3 distinct labels per plane before `frozenset`, refuses Route A `line_ref` with `RESULT_BINDING_UNVERIFIED`, and invokes `_kiem_nguon_dong`) | `backend/tests/geometry/test_result_binding_planning.py` (72 tests: 6 positive, 12 negative, Gram/incidence oracle, 6 metamorphic variants, 6 budget bounds, effect removal, cycle detection, explicit foot reuse + fake provider, Route A refusal, 8 source adversaries, alias coalescing, 3-label plane check, 6 enclosing-sentence truncated-quote/modifier checks, unreferenced intersection_line deduplication, collinear 3-point plane check) |
| `backend/app/simulation/geometry_functions/planner.py` (`PLANNER_VERSION = "geometry-fact-planner/5"`) | `TypedFact.line_ref`, referential/role/3-label checks in `doc_du_kien` (`UNKNOWN_DERIVED_REFERENCE`, `DERIVED_REFERENCE_TYPE_MISMATCH`, `GOAL_CLAUSE_NOT_PREMISE`, `CONDITIONAL_CLAUSE`, `NEGATED_CLAUSE`, `FACT_INCOMPLETE`), `_EffectResolver` (bounded backward role unification over `REGISTRY` effects with `MAX_EFFECT_DEPTH = 3`, `MAX_EFFECT_NEEDS = 32`, `MAX_EFFECT_CANDIDATES = 8`, `MAX_RESULT_LINES = 4`, `MAX_RESULT_FEET = 8`, available-binding reuse at cost 0, equivalent `intersection_line` alias canonicalization, memoization across repeated goals), `_bind_result_dependencies` (including unreferenced duplicate `intersection_line` canonicalization) | same + `backend/tests/geometry/test_hybrid_goal_decomposition.py` |
| `backend/app/simulation/geometry_functions/engine.py` (`ENGINE_VERSION = "geometry-function-engine/3"`) | `_Dung.lines` and `_Dung.line_refs` resolve referenced `intersection_line` producers via `K.intersect_plane_plane` once plane vertices are placed, verify incidence on both planes, pass `self.lines[a.line_ref]` to `orthogonal_projection_line`, emit `intersect_plane_plane` IR once before its first consumer (`_emit_intersection`), and check `Line3` equivalence in `dung_tu_loi_goi` | same |
| `backend/app/ai/function_route.py` · `backend/app/ai/fact_extraction.py` | Marks fresh `effect_binding` auxiliary feet as `Điểm dựng phụ` (`binding: AUXILIARY`), promotes verified `resolve_line` events to `CREATE` / `GEOMETRY_CONSTRUCTION`, and documents `line_ref` in `SYSTEM_PROMPT` rule 10 (`provider-surfaces.json` pin) | same |
| `backend/scripts/export_result_binding_scenes.py` · `frontend/scripts/result-binding-visual-check.mjs` · `frontend/scripts/hybrid-section-visual.tsx` (`src=result-binding`) | Exports the 18 locked corpus outcomes (`corpus-results.json`, `manifest.json`) and 4 browser fixtures (`scenes.json`: pyramid, cuboid, oblique regular triangular prism, parallel-planes refusal) and runs Playwright causal rendering checks (SwiftShader + D3D11) | `docs/evaluation/geometry/runs/source-bound-result-planning/visual/{swiftshader,gpu}/receipt.json` |

## Planner generalization audit — offline diagnostic adapter, no product change

`backend/scripts/audit_planner_generalization.py` registers then runs the small four-group fixture corpus in
`docs/evaluation/geometry/runs/goal-directed-planner-generalization-audit/`; reuses existing Group A fixtures and Hybrid
route. Proposed-field schema probes are separated from valid current Typed Facts. IR-only producer/consumer witnesses
demonstrate geometry availability without claiming source-grounded serving or implementing the proposed resolver.

## Pedagogical construction sequencing — Hybrid learner order (integrated research capability, Hybrid off)

Run `docs/evaluation/geometry/runs/pedagogical-construction-sequencing/`. Hybrid-only; shared `formation`, `scene3d`, kernel
and the LLM_ONLY route unchanged.
Integrated into main by run `docs/evaluation/geometry/runs/group-a-main-integration/`; no API Hybrid consumer enabled.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/engine.py` — `thu_tu_su_pham`, `bien_dich` | Point blocks a solid needs (vertex or transitively read) → solids → remaining auxiliary points; a topological split of the same statements, values unchanged | `backend/tests/geometry/test_pedagogical_sequencing.py` |
| `engine.py` — `hop_dong_to_po_da_khai` | Declared topology for `pyramid`, `regular_pyramid` (`S.ABC`) and now `prism` (`ABC.A'B'C'`, ′ ≡ ') only from the source quote; feeds the existing formation completion (base / top face / lateral edges) | same |
| `backend/app/ai/function_route.py` — `_ke_diem_dung` | Step text of a constructed point from producer + operand notation (midpoint, translate; other producers: `display_names` role); event and formation step updated together | same |
| `backend/tests/geometry/construction_sequencing.py` · `backend/scripts/measure_construction_sequencing.py` | Ordering contract O1–O4 over a scene; per-case status/answers/exact math fingerprint (O5) and object identity (O6) with `--compare` | `inputs/corpus.json` (6 development + 30 ordering check) |
| `frontend/scripts/hybrid-section-visual*.{tsx,mjs}` — source `sequencing` | Playback of the learner-ordered scenes (`visual/scenes.json` of the run) | `after/{swiftshader,intel-d3d11}/browser-check.json` |

## Scene3D construction audit — LOCAL, two-line scenes

Run `docs/evaluation/geometry/runs/scene3d-construction-audit/`. No new product module.

| Module | Owns | Verification |
|---|---|---|
| `backend/scripts/audit_scene3d_construction.py` | Every point of a served two-line scene against its producer (midpoint, vector from points, translate, given fixture), covector plane through its points with strict parallel to the declared lines, section vs `two_line_plane_oracle.py` (vertices, edges, Gram area), section vertices on named solid edges, each progressive segment in its narrated face, coincident coordinates with distinct identity, every raw trace step (inputs, outputs, dependencies already present, interpretive vs construction), metamorphic variants re-run through `run_fact_route` (swap/reverse lines, reverse midpoint, midpoint named H); `--browser` adds world-space Gram distances and per-step visual verdicts. 0 model calls, refuses overwrite | `backend/tests/geometry/test_scene3d_construction_audit.py` (12 injected faults × 3 scenes) |
| `backend/scripts/audit_dynamic_construction_coverage.py` | Phase 8 Dynamic Construction eligibility & coverage replay (`dynamic-construction-coverage-audit/1`): freezes `ELIGIBILITY_RULE_V1`, replays all exposed (`117`) and `IP-3` (`106`) served cases through `verified_construction_for_served_result(mode="experimental")`, attributes every `SKIPPED` reason, and writes `DYNAMIC_CONSTRUCTION_COVERAGE_REPORT.json` (`0` external calls) | `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/DYNAMIC_CONSTRUCTION_COVERAGE_REPORT.json`, `backend/tests/geometry/test_dynamic_construction_runtime.py` |
| `backend/scripts/phase9_model2_research.py` | Phase 9 Model 2 corrective learning (`<=2` iters + stratified control), `V3-opt`, `MLP-16`, `Policy+Value`, `Adaptive M0-first` selection on `dev2`, 5-rep randomized benchmark on frozen unseen `test3` (`F16–F18`) + 10k cluster bootstrap + separate Oracle-Fed Product Set & ablations (`ALLOW_LIVE_AI=0`, `0` external calls) | `docs/architecture/MODEL2_ADAPTIVE_POLICY_SPEC.md`, `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/MODEL2_COMPARATIVE_EVALUATION.json`, `backend/tests/geometry/test_construction_policy.py` |
| `backend/scripts/model2_controller_diagnostics.py` · `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json` · `policy.py::trained_policy_cache_identity` | Phase 12 Model 2 on the real hook: `integration._hook_work` now plans with the SERVER's `AXO_MODEL2_ADVISOR_MODE` (was hard-coded `"off"`, so `trained_policy` never ran on `/api/analyze`) and returns `dynamic_construction.model2_policy` (`loaded`, `artifact_sha256`, `policy_calls`, `switch_or_fallback`, `m0_restart`; absent when off). The v3_s1 checkpoint ships with the code (bytes kept by `.gitattributes -text`, SHA-256 pinned by `AXO_MODEL2_POLICY_SHA256`); a relative `AXO_MODEL2_POLICY_PATH` resolves from `backend/`. `trained_policy_cache_identity` (pin + controller env) joins `dynamic_cache_policy_suffix`. The diagnostic script is POST-HOC (k=0 semantics, multi-plan regression, product set on the real hook path) | `backend/tests/geometry/test_dynamic_analyze_hook.py`, `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/results/model2_controller_diagnostics.json` |
| `backend/scripts/verify_integrated_runtime_acceptance.py` | Phase 10 end-to-end runtime verification: Part A in-process invariants (`zero_double_invocation`, `off` vs `experimental` answer identity, transient skip non-caching, M2 fault fallback), Part B mixed HTTP (`netguard`, `127.0.0.1:18765`), Part C Linux Docker `--cpus=2/4` (`wt3-accept-cpu2/4`), Part D 16-flow Chromium E2E orchestrator & `llama-server.exe` cleanup gate | `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/INTEGRATED_RUNTIME_ACCEPTANCE.json` |
| `frontend/scripts/verify-phase10-integrated-e2e.mjs` | Real Playwright headless Chromium 16-flow E2E suite (auth, parser & Model 1 SLM solve, Scene3D canvas, construction step controls, multi-plan switcher, cache hit/recompute, grounded refusals, 503 banner, zero pageErrors) against Vite `dist/` on `127.0.0.1:4180` -> `18765` | same (`part_d_playwright_16_flows`) |
| `frontend/scripts/hybrid-section-visual-check.mjs --scenes two-line --playback` · harness `__hybrid.timeline`/`__hybrid.world` in `hybrid-section-visual.tsx` | Every learner step of `geometryTimeline` through the real slider: screenshot, rendered ⊆ present, drawable present ⊆ rendered, vertex markers and point labels at the projection of the exact payload through `__geo3d_camera_snapshot`, hidden labels must overlap a shown label box, fixed label anchors and hidden solid edges across steps, revisit pixel-identical, orbit second view, H/H1 selection, contact sheet | `runs/scene3d-construction-audit/before|after/*/browser-check.json` |
| `frontend/src/simulations/domains/geometry/scene3d-presentation.ts` `locNhanChongNhau` (`KHE_NHAN_PX`; `NGUONG_CHONG_NHAN` removed) | Point labels overlap by their real `w × h` boxes (anchor `translate(-50%,-140%)`) plus a 2 px gap; `scene3d-view.tsx` reads sizes once per frame before style writes | `scene3d-presentation.test.ts` (RED at `632d7e15`) |

## Two-line plane section — LOCAL research, main unchanged

Run `docs/evaluation/geometry/runs/two-line-plane-section/`; contract `docs/architecture/TWO_LINE_PLANE_SECTION_CONTRACT.md`.
Existing Planner `_mat_qua_diem`/TypedFact `parallel_two_lines`, Registry `MAT_HAI_DUONG`/complete source spans,
Engine `_kiem_mat_phu` strict line-plane predicates and existing translate/vector/plane/section IR are reused.
`display_names.ten_hien_thi` explicit plane alias is opt-in via `simulation_state`; only new `function_route` enables it.
No new product module or semantic store. Research oracle: `backend/tests/geometry/two_line_plane_oracle.py`;
acceptance: `backend/tests/geometry/test_two_line_plane_section.py`; replay: `backend/scripts/measure_two_line_plane_sections.py`.
Existing `export_hybrid_section_scenes.py`, `frontend/scripts/hybrid-section-visual.tsx`/`hybrid-section-visual-check.mjs`
support `two-line` sources, refusal, real selection/step scrubber; Scene3DWorkspace harness only.

## Premise source coverage — integrated research code, Hybrid off

Runs: `docs/evaluation/geometry/runs/source-grounding-completeness/` + `docs/evaluation/geometry/runs/source-grounding-integration/`.
Final review fixes overlapping quotes: one numeric budget per validated call field across all its quotes (`c30049fd`).
No new module, parser or fact state; the gate only refuses.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` — `_kiem_vung_tien_de` (called by `_kiem_du_kien_cau_hoi`), `_NOI_TIEN_DE`, `_GIAN_DAN`, `_GHI_CHU`, `_TEN_DOI_TUONG`, `_vai_tro_doi_tuong_khop`, `_tam_day`, `_KET_MUC_TIEU`, `_NOI_MUC_TIEU`, `_mo_muc_tieu`, `_ket_muc_tieu`; code `SOURCE_PREMISE_UNREAD` | Every premise sentence before the first request is read: outside sentence-local quotes of validated calls only closed connectors, exam scaffolding, closed notes, names of used objects (role nouns verified against calls) and goal clauses (chained goals included; a length they state must match) may remain; each number is bound once to the quote of a call carrying that value | `backend/tests/geometry/test_premise_source_coverage.py` (route A/B, RED at `7767c7e1`, review regressions, positive controls, relabelling) |
| `registry.kiem_nguon(..., read_quotes)` · `engine.dung_tu_loi_goi(..., read_quotes)` · `app/ai/function_route.py` `run_function_route(..., read_quotes)` | Route B passes the quotes of goal / negated facts; they count only where the gate itself reads a goal or a negation, from the goal opener on | same |

## Goal-directed section planning — research branch

Run: `docs/evaluation/geometry/runs/goal-directed-section-planning/`. No new module, engine, compiler or fact store.

| Module | Owns | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` — `_kiem_du_kien_cau_hoi` follow-up rule (`_VIEC_KE_TIEP`, `_SAU_VIEC_KE_TIEP`, `_MO_MUC_TIEU`, `_PHUONG_PHAP`) | ONE constant feeds the ask grammar `_SAU_HOP_LE` and the coverage gate. A follow-up span is read with a closed vocabulary (goal clause exempt up to ";"; "bằng cách" only a named formula/theorem); a length after the first request must match a validated call; a modified re-request (direct object of the request verb) is refused | `backend/tests/geometry/test_question_followup_context.py` (route A/B, RED at `132e9b23`, fault injection, documented conservative refusals) |
| `registry.py` — `translate_point` (`TranslatePointArgs`, `FunctionSpec.auxiliary_only`), `PROVIDER_FUNCTIONS`, `MAT_SONG_SONG` in `AUXILIARY_RULES`, `_kiem_mat_song_song`, `mat_song_song_dung_nguon`, `_QUA_SONG_SONG`, `_het_dinh_nghia`; `kiem_nguon(...)` now RETURNS the source names of bound derived planes | Planner-only auxiliary: never declared to the provider (route A surface unchanged), refused outside a declared decomposition (`AUXILIARY_ONLY_FUNCTION`). The gate binds a derived plane to "(P) [đi] qua M [và] song song với (Q)" ending the sentence (or followed only by the section request on (P)), referred to by the section phrase / inline in it; the asked area must be that section | `backend/tests/geometry/test_goal_directed_section_planning.py` |
| `backend/app/simulation/geometry_functions/planner.py` — `TypedFact.plane_relation`, `_mat_qua_diem`, `MAX_DERIVED_PLANES`, `KeHoach.derived_planes` | Goal decomposition depth 1: Section(solid, Plane(M ∥ Q)) → two `translate_point` (M along Q₀Q₁, Q₀Q₂) → `section` / `ask_section_area` on (M, X₁, X₂); one derived plane per (solid, M, Q); perpendicular ⇒ `PLANE_NOT_UNIQUE` | same; exact brute-force oracle in the test file |
| `backend/app/simulation/geometry_functions/engine.py` — `translate_point` construction, `_kiem_mat_phu`, derived-plane label | Places translates in dependency order (kernel `translate`), checks them by a parallelogram relation, checks the plane: parallel to Q (`predicates.parallel_planes`), not Q (`DERIVED_PLANE_IS_REFERENCE`), not a face (`SECTION_PLANE_IS_FACE`); labels it by the source name "(P)" else "(α)" | same; fault injection on `parallel_planes` and `K.translate` |
| `backend/app/ai/fact_extraction.py` prompt rule 8 · `backend/app/ai/function_calling.py` `allowedFunctionNames = PROVIDER_FUNCTIONS` | Route B surface `4a20601f…` (was `396f1c9c…`); route A `912b22ef…` and declarations `f2ec9698…` unchanged | `test_hybrid_goal_decomposition.py::test_provider_surfaces_are_pinned` |
| `backend/scripts/export_hybrid_section_scenes.py` (+3 derived-plane cases) · `frontend/scripts/hybrid-section-visual.tsx` (`src=goal`) · `frontend/scripts/hybrid-section-visual-check.mjs` (`--scenes goal`, `--only <id prefix>`) | Real-route scenes of this run into the Scene3D harness; defaults unchanged | `visual/swiftshader`, `visual/gpu` browser-check receipts of the run |

## Hybrid simulation capability probes — research branch

Question-local givens repair: run `docs/evaluation/geometry/runs/question-local-givens/`.
`registry.kiem_nguon` → `_kiem_du_kien_cau_hoi` phủ ngữ cảnh yêu cầu/follow-up/construction;
`_nguon_do_dai_cuc_bo` đọc thẩm quyền độ dài trực tiếp/cạnh đều; `_rang_buoc_cuc_bo_khop`
đối chiếu ràng buộc nguồn với cùng canonical calls. Không thêm module/state/solver.
Tests: `backend/tests/geometry/test_question_local_givens.py` (62 route A/B, positive/negative/metamorphic),
`test_question_context_review.py` (23 independent-review regressions); active contract §3.6.

Run: `docs/evaluation/geometry/runs/hybrid-simulation-capability-audit/`. Test only, no product code.

| Module | Owns | Verification |
|---|---|---|
| `backend/tests/geometry/test_hybrid_simulation_capability_probes.py` | Offline typed-fact probes of the Hybrid route. It contains: `CURRENT` rows pinning today's served answer (oracle) or refusal code for simulation requests (constructions without a question, wording paraphrases, LINE/SEGMENT, degenerate cases); the "engine knows, Hybrid has no way in" section probe (IR + `construct_section` through the existing interpreter and Scene3D); the defects S0 fixed, kept as regression pins; the centre label exhaustion as strict xfail | self (31 passed, 1 strict xfail) |
| `backend/app/simulation/geometry_functions/registry.py` — `_moc_menh_de`, `_vai_tro_tai`, `_duoc_hoi`, `_kiem_cau_hoi` (S0 + run `hybrid-slice-review`) | ONE clause analyser for premises, asks and the auxiliary path. `_vai_tro_tai` gives the role at a position: GOAL, CONDITIONAL (nếu / khi / giả sử / … / antecedent of "thì") or QUESTION (yes/no clause), else premise. `_duoc_hoi` decides whether an object is asked: a question verb with no object-blocker between, or "bao nhiêu / mấy / ?" after it; no value assigned; not a yes/no relation. `_kiem_cau_hoi` (S1, run `hybrid-semantic-hardening`) answers an ask only through `_CUM_HOI`: a closed per-function phrase grammar whose operand groups must equal the call's operands (`_cum_hoi`), asked intact (`_hoi_dung_cum`: only connectors / other asked phrases before it, `_GIUA_HOP_LE`; only 'bằng/là bao nhiêu', '?', 'theo a', a parenthesis, then the end / a given marker / a next task after it, `_SAU_HOP_LE`; `_bo_cum` removes other asked phrases, longest first). S1 also: anchored values must be an equality (`_gia_tri_la_phep_bang`, `_NOI_BANG`, `_DUOI_BANG`); more goal verbs (`_MUC_TIEU`), suppositions / reported claims (`_DIEU_KIEN`), '?'-ended clauses (QUESTION), non-assertions and disjunction (`_KHONG_KHANG_DINH`, `_TUYEN` in `_phu_dinh`). Codes: `CONDITIONAL_CLAUSE`, `GOAL_CLAUSE_NOT_PREMISE`, `QUESTION_CLAUSE_NOT_PREMISE`, `NOT_ASKED_IN_SOURCE`, `SOURCE_OBJECT_MISMATCH` (no phrase names the operands), `UNGROUNDED_VALUE` | `backend/tests/geometry/test_source_gate_clause_role.py` (7 mutants), `backend/tests/geometry/test_hybrid_ask_operand_binding.py` (S1: false serves A–D, common asks / equalities / assertions stay served, 12 mutants) |
| `section` · `intersection_line` · `ask_section_area` (Registry; Typed Fact kinds `section`, `intersection_line`; registry `mat_cat_dung_nguon`; engine `kiem_mat_cat`, `_bien_dich_mat_cat`, `_khoa_mat_cat`; run `hybrid-section-slice`, review `hybrid-slice-review`) | Ways in for the existing IR `construct_section`, `intersect_plane_plane` and `measure area`. `mat_cat_dung_nguon` binds the cutting plane to the one the quote names ("cắt bởi", "thiết diện của <solid> với", "(P) cắt …" as the clause subject, "giao tuyến của (P) và (Q)") and the solid to the quote. One section object per plane equation. Coded refusals: `PARALLEL_PLANES`, `SECTION_EMPTY`, kernel `PLANE_TOUCHES_VERTEX/EDGE`, `PLANE_DOES_NOT_CUT` | `backend/tests/geometry/test_hybrid_section_slice.py` (independent oracle, 6 mutants) |
| `backend/scripts/export_hybrid_section_scenes.py` (runs `hybrid-slice-review`, `hybrid-semantic-hardening`) | `--out NEW_DIR` writes `scenes.json`: eight fixed section / intersection-line / auxiliary-foot problems run through the real Hybrid route (`run_fact_route`), with the `scene3d` payload. Refuses an existing directory. 0 model calls | byte-compare with `runs/hybrid-semantic-hardening/visual/scenes.json` (the first six equal `hybrid-slice-review`) |
| `frontend/scripts/hybrid-section-visual.html` + `hybrid-section-visual.tsx` (runs `hybrid-slice-review`, `hybrid-semantic-hardening`) | Scene3D HARNESS, not the product page: applies the product frame step `veKhongGian` (as `Scene3DExplorer`; `frame=payload` keeps the raw coordinates) and mounts the product `Scene3DWorkspace` on one exported Hybrid scene (`?i=<case>&step=<k>&aux=1`). Diagnostics: `hide=<ids>` drops objects, `set=<id>.<field>=<json>` overrides one field. Exposes `window.__hybrid` (objects, step count, `presentAt(k)` from the product step model `objectsAt`) | used by the check below |
| `frontend/scripts/hybrid-section-visual-check.mjs` (runs `hybrid-slice-review`, `hybrid-semantic-hardening`) | Playwright check of the harness through a Vite dev server of this checkout (`--host`, `--port`, `--gpu` for ANGLE D3D11, `--out NEW_DIR`, refuses overwrite). Per case: console errors (Vite HMR socket noise counted apart), section/line/"just built" hue pixel counts (`png-pixels.mjs`), the target's own pixel contribution (with vs `hide=`) at the default view and after an orbit, line variants for intersection lines (axis / oblique directions, through a vertex, interior point, auxiliary layer), build order after dependencies, orbit/zoom/reset settle and residual, bounded reported retries of transient local network denials. Exit 1 on any 0-pixel target / variant, console error or unsettled camera | `runs/hybrid-semantic-hardening/visual/browser-check-*/` (no node-test harness) |
| `frontend/scripts/hybrid-section-visual-serve.mjs` (run `hybrid-semantic-hardening`) | Builds ONLY the harness page into a static bundle (`build <outDir>`) and serves it with `vite preview` on 127.0.0.1 (`preview <outDir> [port]`), so a page load is two files instead of hundreds of dev-server module requests (local connections were intermittently denied on this machine). Measuring aid; the product build is untouched | used for `runs/hybrid-semantic-hardening/visual/browser-check-*/` |
| `frontend/src/simulations/domains/geometry/scene3d-model.ts` — `doanDuongThang` (S2, run `hybrid-semantic-hardening`) | Drawn part of an infinite `line3`: the bounded scene points projected on the line, widened by `PLANE_PATCH_MARGIN` (min `PLANE_PATCH_MIN_SIZE`), like `khungMatPhang` for planes; `null` ⇒ `buildObject3D` falls back to `LINE_DISPLAY_HALF_LENGTH`. Point and direction stay kernel data | `scene3d.test.tsx` I0; the browser check above |

## Hybrid B compiler capability benchmark — research branch

Run: `docs/evaluation/geometry/runs/hybrid-compiler-capability-audit/`. Test and measurement only; no product code.

| Module | Owns | Verification |
|---|---|---|
| `backend/tests/geometry/hybrid_compiler_benchmark.py` | 30 Vietnamese cases B01–B30 across 11 tiers. Contents: an exact rational oracle (`oracle`) with no module-level product import; `REFUSAL_CLASS` (every route refusal code → class); `run(case, arm)`, where arm `facts` → `run_fact_route` and arm `pipeline` → `run_ai_fact_route` with a fake provider; `classify` → outcome/diagnosis; `answer_square` | `backend/tests/geometry/test_hybrid_compiler_benchmark.py` (oracle independence via AST, hand values, refusal taxonomy complete, classifier mutants, both evaluations agree, gaps as strict xfail) |
| `backend/app/simulation/geometry_functions/planner.py` (goal decomposition slice 1, run `hybrid-goal-decomposition`) | `_phan_ra`: distance(point, line) → `orthogonal_projection_line` onto a fresh auxiliary label (`_NHAN_PHU`: H, H1, …; never a label of the text or the facts, `KeHoach.taken`) → `ask_length`. Only for affirmative questions. `KeHoach.auxiliary` holds the declarations; the trace step is `decompose_goal`. `lap_ke_hoach(raw, problem_text="")`; `PLANNER_VERSION` geometry-fact-planner/3 | `backend/tests/geometry/test_hybrid_goal_decomposition.py` (oracle positives, refusals, metamorphic, gate tampering, 9 source mutants) |
| `backend/app/simulation/geometry_functions/registry.py` — `AUXILIARY_RULES`, `_kiem_phu`, `nhan_phu_da_dung`, `kiem_nguon(calls, text, auxiliary=())` | The source gate admits an auxiliary only through a planner declaration: known rule, declared once; label not in the text (`AUXILIARY_LABEL_COLLISION`), including forms the label scanner misreads (H₁, H_1, ΔSHD — `nhan_phu_da_dung`, also used by the planner); calls match the rule (`AUXILIARY_RULE_MISMATCH`); quote in the source, not negated; "khoảng cách từ P đến XY" binds point and line (`SOURCE_OBJECT_MISMATCH`), with the clause role read at that phrase; the sentence must ask it and not assert a value (`NOT_ASKED_IN_SOURCE`, added by the independent review). Route A passes nothing, so the auxiliary label stays `UNKNOWN_LABEL` | same test file; `run_function_route(text, plan, auxiliary=())` and `dung_tu_loi_goi(…, auxiliary)` thread it, and the engine marks the foot `binding: AUXILIARY` |
| `backend/scripts/measure_hybrid_compiler_benchmark.py` | `--out NEW_DIR` writes `metrics.json` (per case × evaluation, totals). Refuses an existing directory. 0 model calls | Run `baseline/metrics.json` |

## Geometry library expansion — LOCAL isolated branch

Run: `docs/evaluation/geometry/runs/geometry-library-expansion/`; before/after and limits in report.md.

| Module | Added/reused capability | Verification |
|---|---|---|
| `backend/app/simulation/geometry_functions/registry.py` |27 entries; typed line-line/line-plane intersections, line projection and constructive existing plane projection; role-bound source grammar | `backend/tests/geometry/test_geometry_library_expansion.py` |
| `backend/app/simulation/geometry_functions/engine.py` | Derived points, dependency progress, exact metric relation checks and constructive IR; inverse known-foot preserved | Same91-test oracle/negative/metamorphic/mutation suite |
| `backend/app/simulation/geometry_functions/planner.py` | Existing TypedFact point_def/projection → correct primitive by operand type | Real B adapter in same tests, not only manual kernel calls |
| `backend/app/ai/fact_extraction.py` | Existing B extraction contract teaches new point kinds and two-point line targets | Offline fake adapter certification |
| `backend/scripts/verify_geometry_library_expansion.py` |74 fake calls,14 literal oracle outcomes,8 exported Scene3D scenes; refuses output overwrite | Run offline-certification/ |
| `backend/geometry_regression_fixtures.py` (rewritten in review I3) | Pins the LOCKED A/B provider surface (`tests/geometry/fixtures/hybrid_ab_frozen_provider_surface.json`, from 2990d87d) for exactly `FROZEN_AB_MODULES` (`test_hybrid_ab_pilot_runner`, `_mutations`); `frozen_payloads()` refuses the fixture unless both arms hash to the surfaces in the locked `fake-provider/final/CERTIFICATION.json` (`locked_surface_hashes`). No environment switch | `backend/tests/geometry/test_hybrid_ab_branch_readiness.py` (caps unchanged, current surface ≠ locked, SMOKE_AB stops at `TOKEN_CAP` before 24 calls ⇒ live pilot NO-GO, tampered fixture refused) |
| `backend/scripts/freeze_evaluation_candidate.py` (review I2 + Gate A historical verify) | `product_commit(rule, rev)`: last commit on `PRODUCT_PATHS` (`backend/app`, `frontend/src`) minus `TEST_ONLY_GLOBS`; strict `--verify` on current tree vs `--verify-historical` (`measured_system_hash_at_commit`, `verify_historical_candidate`, `diff_measured_system_vs_commit`, Git HEAD provenance check without modifying working tree, documented in `docs/architecture/FREEZE_VERIFICATION_CONTRACT.md`) | `backend/tests/semantic_program/test_evaluation_candidate.py` (`test_I2_*`, `TestHistoricalFreezeVerificationAndNegativeGuards`), `backend/tests/geometry/test_docs_information_architecture.py::test_inv_20_candidate_and_cache_verify_only`, `backend/tests/geometry/test_docs_test_telemetry.py::test_inv_05_candidate_and_cache_verify_only` |
| backend/tests/geometry/test_thesis_acceptance_matrix.py (HISTORICAL_REMOVED in Hybrid cutover) (review I3) | `_khai_lech_hien_hanh()`: current divergence declaration = end of the `corrects` chain from the locked A/B file (`KHAI_LECH_GOC`); a fork is an error. Replaces `ALGOSIM_TEST_DIVERGENCE` | `test_C2b_candidate_hien_tai_phai_duoc_KHAI` |
| `frontend/src/simulations/domains/geometry/geometry-library-expansion.test.ts` | Actual renderer metric/objects for8 scenes; no product renderer change |34 focused frontend tests including chart/annotations |
| `frontend/scripts/geometry-library-expansion-visual.html` | Local-only actual Scene3DWorkspace harness | diagnostics/browser.json + screenshots |
| `backend/app/simulation/geometry_functions/engine.py` (review I1) | `hop_dong_to_po_da_khai(calls)`: declared solid topology → `RequestContract(solid_topology=…)` only for one pyramid whose source quote writes `S.ABC`; `KetQuaTuyen.declared_topology`, the SAME value fed to `formation.hoan_thien_dung_hinh` and scene roles; "tứ diện ABCD" ⇒ None (no invented apex) | `backend/tests/geometry/test_projection_scene_topology.py` (A/B/C → opposite face, no projection, undeclared, 3 mutants) |
| `backend/app/ai/function_route.py` (review I1) | `_gan_nhan_chung_hinh_chieu`: a `project_onto` point carries `perpendicular_witness` (from, exact kernel foot = the point, marker `u`/`v`) via `quantity_annotations._nhan_chung`; foot ≠ point ⇒ `SCENE_BUILD_FAILED` | Same test file |
| `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` (review I1) | `projectionWitnessesAt(scene, present)` — auxiliary perpendicular + right-angle marker at the backend foot, only when the projected point is present at the step; drawn by `scene3d-view.tsx::vatNhanChung` (`perpendicular:<id>` in `__geo3d_witness_ids`); `SceneObject.perpendicular_witness` in `scene3d-model.ts`. `WitnessShown.vai` (`khoang_cach` · `hinh_chieu`) + `scene3d-view.tsx::mauNhanChung`: the always-on projection perpendicular uses the auxiliary-line colour, only a selected distance witness keeps the W12 "đang xét" blue | `scene3d-annotations.test.ts` "nhân chứng hình chiếu (review I1)" |
| `frontend/src/simulations/domains/geometry/scene3d-witness-gate.ts` (Owner P0 right-angle, 2026-10-26) | Fail-closed gate for every right-angle mark: `nhanChungVuongGocHopLe` (u ⟂ v, v ∥ from − foot, foot on the `on` plane/line, u in the plane / along the line, `uTo − foot` ∥ u), `nhanChungDoanHopLe` (segment `perpendicular_witness`: foot = one endpoint, v ⟂ every certified `plane_directions`), `namTrenDoanDaVe` (a witness span already lies on a drawn edge ⇒ not redrawn). Every export returns `boolean`; it never builds a foot or picks a direction (locked in `scene3d.test.tsx`). `scene3d-annotations.ts::nhanChungDaKiem` routes all backend witnesses through it; the frontend no longer infers line ⟂ plane from '⊥'/'90°'/cos = 0 text (`tuDuongMp` removed) | `frontend/src/simulations/domains/geometry/scene3d-right-angle-witness.test.ts` (real samples + 6 injected faults), `scene3d-annotations.test.ts` |
| `frontend/src/simulations/domains/geometry/scene3d-view.tsx::vatNhanChung`, `doanDaVe` | `WitnessShown.uTo` ⇒ the in-plane side of the mark points exactly at the backend's named point and a dashed witness leg foot → point is drawn (`witness_leg:<id>`), unless that span is already a drawn edge (`doanDaVe`: solid/polygon edges, segments); the from → foot dash is skipped the same way. Mode A hides the mark of an `angle` annotation with its answer (`annotationView.hiddenIds`) | `scene3d-right-angle-witness.test.ts` |
| `backend/app/simulation/semantic_program/quantity_annotations.py::_nhan_chung` (`marker.u_to`), `::_goc_vuong`; `display_names.py::ten_hien_thi` / `_mot_luot` (`notation_assigned`, `points_on_plane`); `scene3d.py::_ke_lai` | Producer side of the same fix: distance witness `u` points at a named point on the target (`u_to`); an angle measured exactly 90° (`cos² = 0`) gets an `angle` annotation whose witness sits at the line–plane / line–line intersection (skew ⇒ none); planes with no notation become `(α)`, `(β)`… only when every parenthesised name the problem writes is already shown (`p6`: '(α)' vs 'mặt phẳng alpha' ⇒ none); a declared multi-point plane name is kept only if `simulation_state._hinh` proves every named point on the plane exactly; geometry built by `assign` is a CREATE step without internal repr. `CACHE_VERSION` 130 | `backend/tests/geometry/test_right_angle_witness.py`, `test_display_names.py`, backend/tests/test_cache_right_angle_witness_invalidation.py (retired in Hybrid cutover) |

Safety clarification for older index descriptions: configuration observation is not a proof from premises;
proof-only unsupported cases remain UNVERIFIABLE, not automatic PROOF_GOAL_FALSE/global inconsistency.
The frozen A/B correction report is unchanged. No new planner/compiler/engine authority is introduced.

Mục đích: biết **cái gì đã tồn tại và ở đâu** trước khi viết mới (chống trùng
helper, chống hard-code vòng qua abstraction sẵn có). **Không chép thân hàm.**
Helper private nhỏ được bỏ qua có chủ ý.

Đây là **file canonical cho vai trò project index / architecture memory**, dùng
kèm `docs/ARCHITECTURE_MAP.md` (kiến trúc, bảng sở hữu, hướng phụ thuộc, bất
biến đánh số). Trước khi thêm bất cứ thứ gì: đọc `docs/RULES.md` §2b.

---

## 0. Danh tính kho mã (kiểm lại bằng lệnh, đừng tin trí nhớ)

| Hạng mục | Giá trị | Kiểm bằng |
|---|---|---|
> ⚠️ **Số sống nằm ở `docs/CURRENT_STATE.md`, không ở đây.** Bảng này từng chép
> `CACHE_VERSION` **27** và *Family/Target* **12/23** — cả hai đã sai nhiều
> milestone trước khi ai nhận ra, vì không gì khoá một con số chép tay. Dưới đây
> chỉ giữ những hạng mục **kiểm được bằng một lệnh**, và hạng mục nào cũng phải
> kèm lệnh ấy.

| Hạng mục | Giá trị | Kiểm bằng |
|---|---|---|
| Active mainline | `main` | `git branch --show-current` |
| `simulation_id` sản phẩm phát ra | `generic.semantic_program` (DUY NHẤT) | `GET /api/diagnostics/runtime`; khoá: `tests/test_runtime_identity.py` |
| Năng lực hình học | biểu thức / phép dựng / phép đo / nghĩa vụ | `runtime_identity()` — dẫn từ `ir_static_check`, KHÔNG chép tay |
| `CACHE_VERSION` | xem `docs/CURRENT_STATE.md` | `grep -n 'CACHE_VERSION = ' backend/app/main.py` |
| `HISTORY_SCHEMA_VERSION` | **2** | `frontend/src/state/history.ts:33` |
| Archive (read-only) | tag `m17-w2b-deep-hardening-archive` → `feb12d8` | `git rev-parse m17-w2b-deep-hardening-archive` |

⛔ **Ba dòng đã GỠ khỏi bảng** — *Family/Target*, *computation/representation*,
*Trình bày 2D/2D+3D*: cả ba đếm danh mục 24 target Tin học, gỡ ở
`LEGACY_INFORMATICS_REMOVAL`. `catalog_runtime_matrix.py` và
`capability-descriptors.test.ts` (lệnh kiểm của chúng) cũng không còn. Dòng
*Archive* trước đây trỏ một **nhánh đã xoá** 2026-08-24 — nay trỏ tag.

Danh tính runtime (so source ↔ container) do `backend/app/runtime_identity.py` +
`backend/scripts/runtime_doctor.py` lo — endpoint `GET /api/diagnostics/runtime`.
Nó so **năm** thứ: `git_sha` · `CACHE_VERSION` · catalog hash · **vân tay prompt**
· **thẻ văn phạm**. Hai cái sau thêm 2026-08-25 vì ba cái đầu đều KHỚP khi backend
đang gửi cho LLM một prompt cũ — không cái nào đọc một file `.md`.
`skill_fingerprint()` băm **thứ tiến trình ĐANG GIỮ** (`gemini._skill_cache`),
không phải thứ trên đĩa: đọc lại đĩa rồi băm sẽ báo "khớp" trong đúng ca nó sinh
ra để bắt. `da_nap` rỗng lúc mới khởi động là ĐÚNG. Khoá bởi
`tests/test_prompt_fingerprint.py` (11), có tiêm lỗi cho cả ba mã mới.

⚠️ **`grammar_card` trong vân tay băm CẢ HAI bản từ 2026-09-04.** Bản trước băm
`grammar_card()` — bản MẶC ĐỊNH, tức thẻ Tin học — trong khi thứ thật sự ghép
vào user message của sản phẩm là `grammar_card("hinh_hoc")`. Hệ quả: đổi đúng
cái thẻ mô hình đọc thì vân tay **không nhúc nhích**, còn đổi một thẻ không ai
gửi thì nó đỏ. Đúng lớp lỗi *"nghĩa đổi mà danh tính không đổi"* mà chính vân
tay này sinh ra để chặn — và nó nằm ngay trong vân tay ấy. Phát hiện khi
`CARD_CATEGORY_AFFORDANCE` sửa thẻ hình học và cổng khoá cache lẽ ra phải đỏ
thì lại im.
"catalog hash" nay là **`stable_capability_hash()`** — băm `_CHU_KY`,
`_KIEU_DUNG`, `_TOAN_HANG_LENH`, `_KIEU_DO`, `MemoryType`, `GEOMETRY_CHECKERS`,
`OBLIGATION_KINDS` (`nghia_vu_chu_the`) và **`kiem_chung_do`** thay cho `CATALOG`
đã gỡ.

⚠️ Ba trường cuối trả lời **ba câu khác nhau**, và mỗi câu được thêm sau khi một
lỗ danh tính thật lộ ra — đừng gộp chúng lại:

| trường | câu nó trả lời | thêm sau sự cố |
|---|---|---|
| `nghia_vu` | hệ có **tên** checker nào | — |
| `nghia_vu_chu_the` | **cổng phủ CHO PHÉP** chủ thể kiểu nào | `CURVED_OBLIGATION_COVERAGE_BRIDGE` |
| `kiem_chung_do` | bộ kiểm **CHỨNG THỰC ĐƯỢC** kiểu nào | `VOLUME_VERIFICATION_BRIDGE` |

`kiem_chung_do` là **hiệu** `kieu_chu_the_nghia_vu(nv) − KHONG_KIEM_DUOC`, chỉ
cho nghĩa vụ ĐO có checker (`distance`, `angle`, `volume`, `radius`) — đúng tập
mà `test_measure_checker_subject_drift` chứng minh được. Nó **không băm mã
nguồn**: sửa chú thích hay tách hàm không được thành "đổi năng lực", vì báo động
giả là cách nhanh nhất để một cổng bị tắt. Khoá bởi
`tests/test_verification_capability_identity.py` (13, có 7 phép tiêm I1–I7).

### Khoá 1:1 năng lực backend ↔ module frontend

`tests/test_runtime_identity.py::test_frontend_dang_ky_DUNG_nhung_id_backend_phat_ra`
đọc thẳng `frontend/src/simulations/index.ts` → các `register…Domain()` được gọi
→ hằng `id:` trong module tương ứng, rồi đòi tập ấy **bằng đúng**
`runtime_identity()["simulation_id"]`. Có ca tiêm lỗi (`…_DO_DUOC_khi_frontend_lech`)
và một ca chống rỗng-mà-xanh.

Nó **thay** `capability-descriptors.test.ts` (gỡ cùng test Tin học). Khác biệt cố
ý: bản cũ so qua artifact trung gian `capability-descriptors.json` nên có thêm
một khoảng lệch — "đã chạy generator" ≠ "đã đúng"; bản này không có artifact nào
để quên sinh lại. Chỉ đi qua các `register…Domain()` **được gọi thật**: một
module tồn tại mà không ai gọi thì không phải năng lực đang chạy.

`docs/evaluation/geometry/runs/repo-cleanup/relocated/capability-descriptors.json` là snapshot nguyên byte nằm trong
inventory của chính run `repo-cleanup`; không còn consumer/test sống và không được regenerate thành dữ liệu hình học.

## 0b. Điểm vào (entry point) — đã xác minh tồn tại trên `main` (Hybrid `/4`)

| Vai trò | Vị trí |
|---|---|
| HTTP surface | `backend/app/main.py` — `POST /api/analyze` (tuyến sản phẩm **Hybrid `/4`** mặc định: `HYBRID_ROUTE_MODE = live`, `staging-replay` cho dev/test, `CACHE_VERSION = 132`), `/api/image/extract`, `/api/health`, `/api/diagnostics/runtime`, `/api/diagnostics/semantic`, `/api/preview/hybrid` (loopback fixture preview) |
| Router gắn thêm | `accounts/router.py` (`/api/auth/*`, history, admin — không còn Classroom HTTP ở V1 Option B) · `simulation/step_edit_router.py` (`/api/simulations/step-edit*`) (`include_router` ở `main.py`; `HISTORICAL_REMOVED`: `accounts/classroom_router.py`, `accounts/session_router.py`) |
| Production pipeline (`Hybrid /4`) | `backend/app/main.py::_analyze_hybrid_route` → `backend/app/ai/hybrid_offline.py` (`prepare_live_hybrid` / `prepare_staging_replay` → `run_hybrid_offline`) → `backend/app/ai/adapter4_route.py` (`run_typed_fact_next_v2_route` / `build_adapter4_response`) |
| Trích xuất LLM duy nhất | `backend/app/ai/typed_fact_next_extraction.py` → `backend/app/simulation/geometry_functions/typed_fact_next.py` (`typed-fact-next/2`, qua `typed_fact_next_bridge.py::bridge_v2`) — chỉ trích xuất dữ kiện, quan hệ và mục tiêu kèm trích dẫn câu đề; **không** sinh chương trình giải |
| Cổng nguồn, lập kế hoạch & nhân hình học | `registry.py::kiem_nguon` (`geometry-functions/33`, 49 hàm) → `planner.py` (`geometry-fact-planner/26`) → `engine.py` (`geometry-function-engine/24`) → `function_route.py` + `construction_continuity.py` |
| Kiểm định IR/Scene3D dùng chung (`COMPATIBILITY_REQUIRED`) | `backend/app/simulation/semantic_program/route.py::verify_and_compile` — kiểm định tất định IR, hậu điều kiện, chứng chỉ và `Scene3D` cho Adapter `/4` |
| Fail-closed ngoài miền & hạ tầng | `backend/app/main.py` — đề ngoài miền ⇒ `unsupported` + `out_of_scope` (`GATE_OUT_OF_SCOPE`, **0 lượt gọi**); cấu hình/provider lỗi ⇒ HTTP `502`/`503`/`504` (`MISSING_API_KEY`, `LIVE_AI_DISABLED`, `INVALID_HYBRID_ROUTE_MODE`, v.v., `Cache-Control: no-store`) |
| Registry (FE) | `simulations/registry.ts` — `registerSimulation` / `getSimulation` / `listSimulations`; nạp qua `simulations/index.ts::registerAllSimulations()` gọi ở `main.tsx` **trước** render |
| Executor dispatch (FE) | `state/store.ts::loadEnvelope` gọi `getSimulation(id).validateConfig/init` — store **domain-blind** |
| Mặt 3D | `components/SimulationWorkspace.tsx` gắn `Scene3DExplorer` khi envelope mang `scene3d` hợp lệ (`hopLeScene3D`) — **không** đi qua registry |
| Lịch sử zero-AI | `state/history.ts` — `HISTORY_SCHEMA_VERSION`, `createHistoryStore`, `historyStore` |
| Đo lường telemetry & audit tài liệu | `backend/scripts/audit_docs_information_architecture.py` · `backend/scripts/collect_docs_telemetry_evidence.py` · `backend/scripts/pytest_telemetry_plugin.py` |

⛔ **Đã gỡ khỏi bảng này (`HISTORICAL_REMOVED`):**
- `FINAL_HYBRID_ARCHITECTURE_CUTOVER` (2026-11-04): orchestrator `LLM_ONLY` (`app/ai/pipeline.py`, `stage_semantic_analyze`, `stage_semantic_program`), `Adapter /3` (`app/ai/adapter3_simulation.py`), `Compiler C` (`app/simulation/geometry_compiler/*`) và 10 skill prompt tổng hợp cũ — tất cả **đã gỡ**, tuyệt đối không khôi phục.
- `GEOMETRY_PRODUCT_CUTOVER` → `FINAL_DEAD_EVALUATION_CLEANUP`: `/api/edit`, `/api/manifest`; ba stage `stage_analyze`/`stage_classify`/`stage_simulate`; `classify_with_one_route_recovery`; `app/validation/` (12 validator); `simulation/catalog.py::CATALOG` — tất cả **đã gỡ**, tra ở git history.

## 0c. Trừu tượng DÙNG CHUNG — bắt buộc reuse, cấm viết bản thứ hai

Mỗi ô dưới đây có **một** chủ. Trước khi viết bất kỳ hàm nào chạm một trách
nhiệm ở đây, mở đúng module đó — bản thứ hai là cách kho này đã ship bug thật.

| Trách nhiệm | Module | Ghi chú |
|---|---|---|
| Dò miền + đường thực thi | `semantic_program/domain_profile.py` | `DOMAIN_HINH_HOC`, `co_duong_thuc_thi`, `khop_ky_hieu`, `program_skill_for`/`analyze_skill_for`. **Tất định, 0 lượt gọi.** Đề không ánh xạ được tới một nghĩa vụ CÓ checker ⇒ chặn trước mọi lượt LLM |
| Hợp đồng yêu cầu nội bộ (`COMPATIBILITY_REQUIRED`) | `semantic_program/request_contract.py` + `analyze_contract.py` | **Không** phải hợp đồng trích xuất của Gemini (Gemini dùng `TypedFactNext /2`); chỉ còn phục vụ bộ kiểm định IR dùng chung `semantic_program/route.py::verify_and_compile` và truyền `solid_topology` tất định từ `engine.py` sang `formation.py` |
| Hợp đồng IR | `semantic_program/contract.py` | `SemanticProgramSpec` (Pydantic) + `SPEC_VERSION` + bốn biên chuẩn hoá. Sinh JSON Schema qua `scripts/export_semantic_program_schema.py` (**hai bản**, khoá bởi `test_schema_sync.py`) |
| Thẩm quyền KIỂU | `semantic_program/ir_static_check.py` | `_CHU_KY` (chữ ký biểu thức) · `_KIEU_DUNG` (phép dựng sinh ra gì) · `_TOAN_HANG_LENH` (ô toán hạng). **Nguồn duy nhất** — prompt, validator, grammar card đều dẫn xuất |
| Thẩm quyền PHÉP ĐO | `semantic_program/measure_contract.py::BANG_PHEP_DO` → `_KIEU_DO` | đại lượng nào đo được, đo *của* gì và *so với* gì |
| Thẻ văn phạm cho LLM | `semantic_program/grammar_card.py` | bề mặt IR mà mô hình đọc, **sinh từ Pydantic** — không gõ tay. ⚠️ **`_KIEU_TIN_HOC`** (2026-09-07): danh sách kiểu khai được nay dẫn bằng cách **LOẠI TRỪ** tập Tin học đã đóng băng, không bằng cách liệt kê tập hình học — bản liệt-kê-cái-được đã trôi HAI lần (thiếu `circle3`/`curved_solid`, rồi `ellipse3`), và hậu quả đo được là một lượt sửa mất trắng. ⚠️ **MỘT ngoại lệ từ 2026-09-07**: hằng `_DONG_XUAT_XU` là dòng **văn xuôi viết tay** duy nhất, nói *khi nào dùng ô xuất xứ nào* — quan hệ GIỮA ba trường, không thuộc `Field.description` của trường nào nên không sinh được. Khoá bằng `test_grammar_card.py::test_dong_xuat_xu_la_quy_tac_CHUNG` (cấm mọi tên điểm/fact/đáp số). `_VAN_XUOI["ratio"]` cũng viết tay nhưng là **nhãn của một trường có thật** — cùng hạng với `title`/`label` |
| Chuẩn hoá công thái | `semantic_program/hoisting.py` | nâng biểu thức lồng thành binding tạm; `contract.canonical_geometry_name` bóc `{"kind":"var"}`. Hai cơ chế, **cố ý không gộp** |
| Cổng grounding | `semantic_program/grounding_gate.py` | chương trình lấy dữ liệu ở đâu ra. Không truy được về đề ⇒ `INPUT_NOT_GROUNDED` |
| Cổng phủ (trung thực năng lực) | `semantic_program/coverage_gate.py` | `check_structural_coverage` (C₁a, trước khi chạy) + `check_realized_coverage` (C₁b, sau khi chạy). Phân biệt *không có đường* (chặn) với *có đường, thiếu checker* (đi tiếp, `servable=False`) |
| Compiler C lịch sử (`HISTORICAL_REMOVED`) | `app/simulation/geometry_compiler/` (đã gỡ) | Gói compiler 6–9 họ bài thế hệ cũ đã bị xoá ở `FINAL_HYBRID_ARCHITECTURE_CUTOVER` (2026-11-04); tuyệt đối không khôi phục |
| Tuyến sản phẩm chính thức **Hybrid `/4`** (`POST /api/analyze`) | `backend/app/simulation/geometry_functions/` + `backend/app/ai/adapter4_route.py` | **Kiến trúc mặc định hiện hành** (`docs/architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md`, `docs/evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_HYBRID_CUTOVER_FINAL_REPORT.md`): `typed_fact_next.py` (`typed-fact-next/2`) + `backend/app/ai/typed_fact_next_extraction.py` + `typed_fact_next_bridge.py` (`typed-fact-next-bridge/2`, làm rõ `route-d-clarification/1`) → `registry.py` (`geometry-functions/33`, 49 hàm, Source Gate `kiem_nguon`) → `planner.py` (`geometry-fact-planner/26`, FactGraph + lập kế hoạch mục tiêu tất định) → `engine.py` (`geometry-function-engine/24`, khung affine + metric Gram chính xác, chứng chỉ `certificates.py`, phát IR qua `backend/app/simulation/semantic_program/ir_builders.py`) → `backend/app/ai/function_route.py` + `construction_continuity.py` → `backend/app/ai/adapter4_route.py` (`hybrid-simulation-adapter/4`, schema `hybrid-route-d-simulation/4`, `CACHE_VERSION = 132` / `ROUTE_D_CACHE_POLICY = 132:route-d`) + `backend/app/ai/hybrid_offline.py` (`live` / `staging-replay`) + `backend/app/ai/route_policy.py`. Khoá bởi `backend/tests/geometry/test_hybrid_cutover_verification.py` và `backend/tests/geometry/test_final_backend_product_completion.py` |
| Chuẩn hoá xuất xứ THIẾT DIỆN | `semantic_program/section_provenance.py` | `normalize_section_provenance` · `chan_doan_chuan_hoa` · `CANONICAL_SECTION_KIND`. `polygon3` → `section` CHỈ KHI có `section_matches` với `solid`/`plane` giải được và chu trình khớp `cross_section`. Chạy ở `pipeline._dung_scene3d` NGAY SAU `build_scene3d`, TRƯỚC cổng trực quan. Immutable · idempotent · không import `scene3d` |
| Cổng phủ TRỰC QUAN | `semantic_program/visual_obligations.py` | `check_visual_obligations` · `ap_dung` · `chan_doan_truc_quan` · `kieu_canh_yeu_cau`. Hỏi *vật đề bảo VẼ có trong cảnh không* — kiểu · xuất xứ · topology. Chạy ở `pipeline` SAU `_dung_scene3d`, TRƯỚC `served`; **không import `scene3d`** (nhận cảnh dạng dict). Phát `ErrorCode.VISUAL_OBLIGATION_UNCOVERED` |
| Hậu điều kiện | `semantic_program/postconditions.py` | C₂ server-owned + `check_source_invariants` |
| Nghĩa vụ hình học | `semantic_program/geometry_obligations.py::GEOMETRY_CHECKERS` | 10 checker tất định (`point_on_line`, `point_on_plane`, `parallel`, `perpendicular`, `coplanar`, `distance`, `angle`, `volume`, `section_matches`, `radius`). Chủ thể mỗi checker phải phủ đúng `BANG_PHEP_DO` — khoá bởi `test_measure_checker_subject_drift.py` |
| Máy thực thi IR | `semantic_program/interpreter.py` + `geometry_exec.py` | `SemanticProgramInterpreter` — cầu nối IR ↔ nhân hình học |
| Nhân hình học CHÍNH XÁC | `simulation/geometry/` | bốn tầng **một chiều** `exact → predicates → kernel → measure` (+ `radical.py`, `section.py`, `curved.py`). `Fraction` + `Radical(he·π^mu·√can)`, **không float** |
| Bề mặt học sinh | `semantic_program/learner_surface.py` + `app/learner_messages.py` | KHÔNG để lộ token kỹ thuật; FE render qua MỘT `UnsupportedNotice`. `learner_reason` tra `_MSG_THEO_MA[error_code]` **trước** `failure_category` — mã chi tiết hơn loại, và lời khuyên đúng cho mã này là lời hứa sai cho mã kia |
| Từ chối CÓ CẤU TRÚC | `hybrid_preview.py::classify_refusal` + `adapter4_route.py` + `route.hong_truoc_khi_dung_ir` + `UnsupportedNotice::NHAN_GIAI_DOAN`/`NHAN_LOAI_VAN_DE` | Backend sở hữu `stage_reached`·`failure_category`·`error_code` (`reason_code` + `route-d-clarification/1` khi cần làm rõ); lỗi hạ tầng trả HTTP `502`/`503`/`504` (`failure_kind="INFRASTRUCTURE_FAILURE"`, `no-store`); FE chỉ TRA NHÃN tiếng Việt. Khoá: `test_product_response_contract.py` + `test_hybrid_cutover_verification.py` + `refusal-contract.test.tsx` |
| Transport / envelope | `semantic_program/transport.py` + `pipeline_adapter.py` | `check_envelope_transport`; `SIMULATION_ID = "generic.semantic_program"` — id DUY NHẤT sản phẩm phát ra |
| Trace → cảnh 3D | `semantic_program/scene3d.py` + `visual_adapter.py` + `simulation_state.py` | `RENDER_HINT` khoá đồng bộ với `scene3d-model.ts::RENDER_KINDS` (`test_scene3d_ts_sync.py`) |
| Danh tính runtime | `app/runtime_identity.py` + `scripts/runtime_doctor.py` | `stable_capability_hash()` dẫn từ bốn bảng thẩm quyền — thêm một phép dựng là hash đổi, không sửa tay |
| Trace & telemetry theo lượt (`Hybrid /4`) | `backend/app/ai/route_trace.py` + `backend/app/ai/telemetry.py` | Thu thập sự kiện/token/latency thụ động trên tuyến Hybrid `/4` mà không đổi phán quyết hay đầu ra toán học; `pipeline.py::run_pipeline(observer=…)` đã gỡ cùng `LLM_ONLY` (`HISTORICAL_REMOVED`) |

> **Lịch sử:** bảng này trước đây liệt kê `sufficiency_gate`, `completeness_gate`,
> `pipeline_stages`, `mechanism_gate`, `computation_gate`, `structure_gate`,
> `mechanisms`, `operations`, `descriptor`, `families/`, `dsl/manifest`,
> `catalog_conformance` — thẩm quyền của hệ Tin học, gỡ ở
> `LEGACY_INFORMATICS_REMOVAL` và `FINAL_DEAD_EVALUATION_CLEANUP`. Tra chúng
> trong git history, không tra ở đây.

## 0d. Luồng chính trên `POST /api/analyze` (`Hybrid /4` — đọc kỹ trước khi sửa)

**Chỉ trích xuất `TypedFactNext /2`, 0 sinh chương trình riêng cho từng đề, 0 fallback về `LLM_ONLY`.** Nguồn: `backend/app/main.py::_analyze_hybrid_route` → `backend/app/ai/hybrid_offline.py` → `backend/app/ai/adapter4_route.py`.

1. **Cổng chế độ & miền** — `main.py` kiểm tra `HYBRID_ROUTE_MODE` (`live` mặc định; `staging-replay` cho dev/test; `off` hoặc giá trị lạ trả HTTP `503 INVALID_HYBRID_ROUTE_MODE`), sau đó `detect_domain(text)`: không phải hình học không gian ⇒ `status="unsupported"`, `failure_category="out_of_scope"`, `error_code="GATE_OUT_OF_SCOPE"`, **0 lượt gọi Gemini**.
2. **Cache chính xác theo surface** — `hybrid_offline.py::prepare_live_hybrid` (hoặc `prepare_staging_replay`) tạo `cache_key` và `main.py::_cache_lookup` tra cache theo nguyên văn đề + `ROUTE_D_CACHE_POLICY = "132:route-d"` + fingerprint phiên bản (`typed-fact-next/2`, `planner/26`, `registry/33`, `engine/24`, `adapter/4`) + model/prompt fingerprint. Chỉ lưu phản hồi `status == "ok"`.
3. **Trích xuất có cấu trúc [Gemini]** — ở `live` (cần `GEMINI_API_KEY` và `ALLOW_LIVE_AI != 0`; thiếu khoá trả HTTP `503 MISSING_API_KEY`; tắt cờ trả `503 LIVE_AI_DISABLED`), `typed_fact_next_extraction.py` trích xuất `TypedFactNext /2` (`typed-fact-next/2`) kèm trích dẫn nguyên văn câu đề; ở `staging-replay`, đọc bản ghi replay offline. Lỗi mạng/timeout/JSON/truncation trả HTTP `502`/`503`/`504` (`failure_kind="INFRASTRUCTURE_FAILURE"`, `Cache-Control: no-store`).
4. **Bridge & Làm rõ (`Clarification`)** — `typed_fact_next_bridge.py::bridge_v2` chuyển sang `TypedFact` nội bộ; nếu có `UnresolvedSpec` khả giải (`ambiguous`, `missing_operand`, `unrecognized_term`) ⇒ từ chối `AMBIGUOUS_FACT` kèm bản ghi `route-d-clarification/1`.
5. **Source Gate (`registry.kiem_nguon`)** — xác minh trích dẫn nguyên văn, vai trò mệnh đề, phủ định, vị từ và số đo theo câu đề trước khi lập kế hoạch.
6. **FactGraph & Planner `/26`** — `planner.py` (`geometry-fact-planner/26`) tự chọn và kết hợp tất định các hàm trong **Registry `/33`** (`registry.py`, `geometry-functions/33`, 49 hàm).
7. **Exact Kernel `/24` & Liên tục dựng hình** — `engine.py` (`geometry-function-engine/24`) dựng khung affine + metric Gram chính xác (`Fraction`, `Radical` tại `simulation/geometry/`), kiểm tra mọi dữ kiện và chứng chỉ (`certificates.py`), phát IR qua `ir_builders.py` + `interpreter.py`; `function_route.py` và `construction_continuity.py` gắn bước dựng tích lũy liên tục và kiểm 7 bất biến liên tục.
8. **Adapter `/4` & Bộ kiểm định IR dùng chung** — `adapter4_route.py` (`hybrid-simulation-adapter/4`, schema `hybrid-route-d-simulation/4`) kiểm định qua `semantic_program/route.py::verify_and_compile` (`COMPATIBILITY_REQUIRED`) và xuất `ValidatedSimulationEnvelope` (`simulation_id = generic.semantic_program`) chứa `Scene3D`, các bước dựng và kết quả chính xác.
9. **Frontend & History reopen** — `store.loadEnvelope` → `SimulationWorkspace` gắn `Scene3DExplorer` (chỉ ĐỌC state ngữ nghĩa); `store.reopenFromHistory` nạp thẳng vào engine tất định với **0 gọi AI** (bất biến #17).
10. **Từ chối fail-closed** — thiếu dữ kiện (`insufficient_specification`), mâu thuẫn/suy biến (`geometry_generation_failed`), chưa đối chiếu nguồn (`verification_gap`), vượt năng lực (`capability_gap`) đều trả `status="unsupported"` trung thực; **không** tự bịa giả thiết, **không** vẽ cảnh xấp xỉ.

**Ranh giới LLM / Tất định nằm ngay sau bước 3.** Gemini chỉ trích xuất dữ kiện có kiểu (`TypedFactNext /2`); mọi bước kiểm nguồn, lập kế hoạch, tọa độ/metric Gram, dựng hình và phán quyết đúng/sai đều 100% tất định.

> **Lịch sử:** luồng cũ (analyze → representation plan → classify → ≤1 route
> recovery → 4 cổng computation/mechanism/input-sufficiency/completeness →
> simulate ≤3 lượt) là của hệ Tin học. Không cổng nào trong số đó **phán quyết
> được** về một đề hình học — enum `analyze.md` không có giá trị nào cho miền
> này — nên chúng được **thay**, không phải bỏ; xem docstring
> `_chay_duong_hinh_hoc`.


## 0e. Luật phụ thuộc (không được đảo — chi tiết ở ARCHITECTURE_MAP §4)

- LLM **không** sở hữu kết quả cuối; renderer **không** tính lại kết quả.
- Engine **không** phụ thuộc frontend; validator **không** phụ thuộc renderer.
- Hợp đồng dùng chung **không** phụ thuộc ngược vào implementation của family.
- `generic` **không** nhận `result_authority` kiểu algorithmic.
- Cấm circular import; family **không** import ngược orchestration nếu không cần.

## 0f. Giới hạn đã biết (trung thực)

Giới hạn của hệ **đang chạy** (hình học 3D). Diễn giải + bằng chứng:
`docs/research/CLAIM_EVIDENCE_MAP.md` (bản gốc §4: `docs/legacy/research/THESIS_READINESS.md`); ngữ cảnh kiến trúc: `docs/research/thesis/THESIS_ARCHITECTURE.md` §J.

| giới hạn | trạng thái |
|---|---|
| `CONTROL_FLOW_DEFINITE_ASSIGNMENT` | **PARTIAL** |
| `ANALYZE_SOURCE_FACT_COMPLETENESS` | **PARTIAL** — quan sát trên 4 đề, **chưa đo lặp lại** |
| ~~`SECTION_COPLANAR_EDGE_GAP`~~ | **CLOSED 2026-09-02** — nguyên nhân: một cạnh nằm trong mặt phẳng cắt thuộc HAI mặt kề nên cả hai cùng báo một đoạn, vòng nối vấp bản sao. Sửa bằng **khử trùng đoạn theo cặp đầu mút chính xác**. (SAC), (SBD), ACC′A′ nay dựng được; mặt phẳng trùng một mặt cho ra chính mặt ấy |
| ~~`MISLEADING_MALFORMED_SOLID_MESSAGE`~~ | **CLOSED 2026-09-02** — `MALFORMED_SOLID` nay CHỈ dành cho khối thật sự hỏng; thêm `SECTION_INTERSECTION_DEGENERATE` (giao ở chiều thấp) và `SECTION_CONSTRUCTION_INTERNAL_FAILURE` (lỗi của chính phép dựng) |
| khối tròn xoay cơ sở (trụ/nón/cầu) đã hỗ trợ theo lát cắt đăng ký trên **Hybrid `/4`**; khối tròn xoay nghiêng/ghép phức tạp và nón cụt tổng quát | giới hạn phạm vi đăng ký (`Registry /33`, `Scene3D`) |
| `INDEPENDENT_H1_VALIDATION` / `PRODUCTION_DEPLOYMENT_VERIFIED` | **`NOT_MEASURED` / `NO`** — bộ 60 đề độc lập `H-1` và live smoke/deployment sau cutover chưa đo |
| `CURRICULUM_SUPPORT` | **PARTIAL** — phủ một phần, có chủ đích |
| `LEARNER_IMPACT_NOT_EVALUATED` | **OPEN / ngoài phạm vi** |
| `ANALYZE_STABILITY` | **NOT_MEASURED_BY_SCOPE_DECISION** — không kết luận ổn định/không ổn định |
| Deep hardening PATCH2/PATCH3 | chỉ có trong tag archive, **không merge lại** |

⛔ Giới hạn cũ đã gỡ khỏi mục này (thuộc hệ Tin học):
`database.relational_table_query` PARTIAL · backlog Analyze Integrity ·
coverage gap ở `simulation/coverage.py`.

## 0g. Chính sách cập nhật file này

**Phải cập nhật khi:** thêm/xoá family hoặc target · thêm contract/schema · đổi
entry point · thêm module lớn · đổi dependency quan trọng · đổi source of truth ·
đổi `CACHE_VERSION`/`HISTORY_SCHEMA_VERSION` · di chuyển file kiến trúc chính.

**Không cần cập nhật khi:** đổi tên biến local · thêm helper private nhỏ · sửa
CSS nhỏ · thêm một test lẻ.

> Quy mô hiện tại: **manual tracked index là đủ** — registry/target/family đã có
> generator tất định (`scripts/catalog_runtime_matrix.py`), không dựng thêm
> generator index/call-graph mới.

## 0j. THÀNH PHẦN ĐÃ GỠ (HISTORICAL_REMOVED) — chỉ mục truy vết

Chỉ mục này gom **43 mục ⛔** đang nằm rải trong file. Chúng KHÔNG bị xoá
khỏi index: mỗi mục còn giải thích *vì sao* một khuôn ra đời, và đó là giá trị truy
vết thật. Nhưng đọc xen kẽ mã đang chạy thì dễ tra nhầm — nên có bảng này.
Không ghi số dòng: số dòng trong tài liệu trôi mỗi lần sửa, và một chỉ mục
trỏ sai chỗ còn tệ hơn không có. Tra bằng `grep` theo tên bên dưới.

> **Luật đọc:** mọi mục dưới đây mô tả mã **không còn tồn tại**. Tra hiện thực cũ
> bằng `git log`/`git show`, đừng dựng lại. Năng lực đang chạy: §0b–§0d.

> **Vị trí (2026-10-05, `cuboid-final-review`).** Các mục mô tả chi tiết mã đã gỡ — 94 mục `###` (gồm các mục ⛔
> nói ở trên) và hai mục ⛔ §0h, §0i — không còn nằm rải trong file này: chúng được chuyển **nguyên văn** sang
> [`legacy/CODE_INDEX_REMOVED_ENTRIES.md`](legacy/CODE_INDEX_REMOVED_ENTRIES.md), mỗi khối ghi dòng gốc và sha256.
> Câu "nằm rải trong file" / "ở phần sau của file này" bên dưới đọc theo vị trí mới ấy; tra bằng `grep` ở đó.
> Chỉ mục ngắn dưới đây ở lại.

### LEGACY_INFORMATICS_SCRIPT_RETIREMENT 2026-10-07

⛔ Script và fixture của route 2D Tin học, không còn consumer hay cổng nghiệm thu nào (người dùng giao dọn; commit
ở việc `regular-triangular-pyramid`). Mục mô tả cũ: `git show e9435d67:docs/CODE_INDEX.md` (mục "Trả nợ sync-lock
2026-08-20" và mục L5a). Artifact thị giác của route 2D Tin học đã gỡ ở `docs-cleanup`; khôi phục được
từ Git tại commit trước cleanup.

- `frontend/scripts/verify-semantic-e2e-render.mjs` · `verify-live-gemini-render.mjs` · `verify-real-browser-render.mjs`
- `frontend/scripts/l5a-semantic-visual.mjs` + `frontend/tests/fixtures/semantic/semantic_l5a.json`
- `frontend/tests/fixtures/semantic/e2e_semantic_candidates.json` · `frontend/tests/fixtures/live-ai/live_gemini_unseen_candidates.json`
- `frontend/e2e/collision-classifier.ts`
- `backend/scripts/export_e2e_simulation_envelopes.py` · `backend/scripts/run_live_gemini_semantic_smoke.py`
  (gọi live không opt-in — `ISSUE-OPS-LIVE-OPT-IN-NOT-UNIFORM`)

### SCENE3D_RETURN_TO_PRE_MOCKUP_PRODUCT_STATE 2026-09-12

⛔ **Mười hai file dưới đây KHÔNG còn tồn tại.** Người dùng yêu cầu đưa phần
mô phỏng hình học về đúng trạng thái **trước commit triển khai mockup đầu
tiên** (`7f34286`), tức về nội dung của `e6c2330`. Các mục mô tả chúng ở phần
sau của file này vẫn còn — giữ lại vì chúng ghi *vì sao* từng khuôn ra đời —
nhưng **đọc như lịch sử, không như mã đang chạy**.

Mã sản phẩm (`frontend/src/simulations/domains/geometry/`):

- `scene3d-tokens.ts` + `scene3d-tokens.test.ts` — bảng token mockup
- `scene3d-wide-line.ts` — nét dày theo pixel (`Line2`/`LineMaterial`)
- `scene3d-nhan.ts` — bộ giải đặt nhãn
- `scene3d-silhouette.ts` + `scene3d-silhouette.test.ts` — đường bao khối cong
- `scene3d-visual-language.test.tsx` · `scene3d-progressive-section.test.ts` ·
  `scene3d-dpr.test.ts` · `scene3d-orbit-lifecycle.test.tsx`

Công cụ đo (`frontend/scripts/`) — gỡ vì **không chạy nổi** sau khi phục hồi:
cả hai đọc `scene3d-tokens.ts`, và chủ thể chúng đo đã không còn.

- `scene3d-d2-gate.mjs`
- `scene3d-fidelity-gate.mjs`

⚠️ `scene3d-orbit-gate.mjs` **được giữ**: nó không đọc mã sản phẩm và vẫn chạy
được. Trên bản đã phục hồi nó báo `TRUC_TROI` ở cả ba ca (vòng 71–104°, trục
0,545–0,549) — đó là **phán quyết đúng về sản phẩm**, không phải cổng hỏng.

Báo cáo: `docs/evaluation/reports/SCENE3D_RETURN_TO_PRE_MOCKUP_PRODUCT_STATE.md`.

### FINAL_DEAD_EVALUATION_CLEANUP 2026-09-02

- `scripts/generate_dsl_contract.py` → `frontend/src/simulations/domains/generic/dsl-contract.json` (M13)
- `backend/scripts/curriculum_support_report.py`
- `evaluation/curriculum_schema.py` (M20 W2)
- `backend/scripts/curriculum_benchmark_report.py` (M20 W2A)
- `evaluation/harness.py`
- `evaluation/m16_schema.py`
- `evaluation/m16_record.py`
- `evaluation/m16_metrics.py`
- `evaluation/m16_offline_scripts.py`
- `evaluation/m16_artifacts.py`
- `evaluation/datasets/m16_catalog.py`
- `scripts/generate_m16_artifacts.py` + `scripts/generate_m16_live_artifacts.py` và artifact M16: đã gỡ; toàn bộ thuộc
  catalog Tin học đã retire, không có consumer nghiên cứu hiện hành
- `evaluation/live.py`

### FRONTEND_LEGACY_FIXTURE_CUTOVER 2026-09-02

- `frontend/src/simulations/domains/color/`
- `frontend/src/simulations/domains/logic/dag-module.tsx`
- `simulations/learner-gate.ts`
- `simulations/domains/generic/model.ts`
- `simulations/domains/generic/validate.ts`
- `simulations/domains/generic/patch.ts`
- `simulations/domains/generic/edit-policy.ts`
- `simulations/domains/generic/EditBar.tsx`
- `simulations/domains/generic/index.ts`
- `simulations/domains/generic/ui.tsx`
- `simulations/domains/algorithm/decision.ts`
- `simulations/domains/algorithm/condition-param.ts`
- `simulations/domains/algorithm/interaction-policy.ts`
- `simulations/domains/network/node-glyph.ts`
- `simulations/domains/network/encap-{model,ui,ui3d}.ts(x)` + `encap.ts`
- `simulations/domains/algorithm/program-module.tsx` (M17 W2C)
- `components/ScanActionZone.tsx`
- `simulations/domains/algorithm/ui.tsx`
- `simulations/domains/web/`
- `data/samples.ts`
- `data/sim-samples.ts`
- `components/SearchStateView.tsx`
- `simulations/domains/web/`
- `simulations/domains/web/`
- `simulations/renderer-fit.ts`
- `simulations/domains/tree/layout-size.ts`
- `frontend/src/simulations/domains/generic/layout-compiler.ts` (G1–G7)
- `frontend/src/simulations/domains/generic/anchor-resolver.ts` (Semantic Anchor System, G5)
- `frontend/src/simulations/domains/generic/disallowed-collision.ts`
- `frontend/scripts/replay-rectangular-pyramid-browser.mjs` — Runner tự động hóa browser replay (Playwright) trên desktop (1440x900) và mobile (390x844), xác minh Scene3D, nhãn A-D/S, thanh bước, chuỗi nhân quả và xử lý từ chối fail-closed cho chóp đáy chữ nhật.
- `frontend/scripts/replay-cuboid-cube-browser.mjs` — Runner Playwright desktop/mobile cho cuboid, cube và square-prism control; kiểm topology 8/12/6 và Euler=2, vị trí chiếu phân biệt, orbit, đủ 9 bước cuboid, bao đóng nhân quả chính xác (cả missing lẫn unexpected), raw-token leak, mobile overflow, console/exception và negative refusal; lỗi bất kỳ làm process thoát khác 0.
- `backend/scripts/generate_cuboid_cube_envelopes.py` — Sinh ba envelope production-route cuboid/cube/square-prism hoàn toàn offline; nhận `CUBOID_EVIDENCE_DIR` để wave mới không ghi đè artifact lịch sử.
- `backend/scripts/generate_cross_family_regression_envelopes.py` — Sinh envelope canonical production-route cho triangular pyramid, triangular prism và rectangular pyramid; chặn `call_gemini`, ghi rõ 0 live request và nhận `CROSS_FAMILY_EVIDENCE_DIR`.
- `frontend/scripts/compiler-scene-replay.mjs` + `compiler-scene-suite.mjs` — CLI replay cũ giữ tương thích; suite mode chạy Tier-A dùng chung cho triangular pyramid, triangular prism, rectangular pyramid, cuboid, cube và cross-section, với semantic polling, trusted pointer orbit có retry hữu hạn, formation tiến/lùi, bounded canvas pixel delta, negative production refusal và structured assertions.
- `frontend/scripts/compiler-scene-replay-lib.mjs` — Pure helpers sở hữu set closure ba nguồn, pairwise missing/unexpected, event-only dependency traversal, topology, formation visibility, computed-style readiness, canonical Git-blob source hashing và manifest validation. `compiler-scene-replay-lib.node-test.mjs` khóa các bất biến này bằng Node test độc lập với Vitest.
- `frontend/scripts/generic-tier-a-scenarios.json` — Frozen scenario manifest: viewport, topology, formation/orbit flags, causal target, independent oracle closure/source hash và section contract gate; không lấy oracle từ `scene3d.events` hay browser runtime.
- `backend/scripts/generate_generic_tier_a_fixtures.py` — (từ regular-square-pyramid-w01 thêm năm fixture `regular_square_pyramid_*`: dương S1 và bốn âm assumption · grounding · construction_binding · kernel — xem mục W1 ở bảng harness) Sinh 18 fixture production-route offline cho sáu family (dương · âm `NON_POSITIVE_LENGTH`/outside-plane · và từ W12 âm `_ungrounded`: một số liệu bị bỏ khỏi câu đề trong khi transport `analyze` giả vẫn khai nó, chương trình là bản biên dịch từ đề đủ, tuyến `LLM_ONLY` mặc định phải từ chối `GIVEN_VALUE_NOT_IN_SOURCE`, 2 lượt transport, không `scene3d`), bảo toàn provenance của canonical cross-section fixture và khóa outside-plane theo `PLANE_DOES_NOT_CUT`; `backend/tests/geometry/test_generic_tier_a_fixture_generator.py` kiểm chuỗi provenance/hash, đúng sáu family, sáu âm nguồn và 0 model call.
- `backend/scripts/build_generic_tier_a_contact_sheet.py` — Loại screenshot blank/sai kích thước bằng dynamic range/variance rồi dựng contact sheet có nhãn family/view/state; wave Scene3D repair hiện có 42 panel được chọn từ 95 screenshot.
- `docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/` — Run package của sửa lỗi Scene3D xuyên sáu family: identity (`RUN.json`, `MANIFEST.json`), report, verification log, 12 input fixture, browser evidence, 95 screenshot và contact sheet.

## Backend — `backend/app/`

### `ai/gemini.py` · Change impact: targeted live
Lớp gọi Gemini + bộ nạp skill + **ngân sách API** (M7.14T).
Exports: `MODEL`, `SKILLS_DIR`, `MAX_ATTEMPTS`, `TRANSIENT_STATUS`, `load_skill`,
`call_gemini`, `ApiBudget`, `BudgetExceeded`, `set_budget`, `BUDGET`.
Deps: httpx. Consumers: `ai/pipeline`, `ai/edit`, `ai/explain`, `ingestion/input`
(mỗi module có **binding riêng** — mock một chỗ không che chỗ khác).
Tests: `test_gemini.py` (fake transport), `test_live_budget.py`.
Notes: transport của đường **đọc ảnh** (consumer sản phẩm duy nhất còn lại: `ingestion/image_extraction.py`); tuyến
Hybrid đi qua `ai/function_calling.live_transport`. Khoá đi **chỉ trong header `x-goog-api-key`**, không trong URL/body;
lỗi mạng ném `from None` (run `gemini-credential-transport`). Guard offline nằm ở `conftest.py`, KHÔNG ở đây
(test_gemini có quyền dùng transport giả / `httpx.MockTransport`). `ApiBudget` inert khi `BUDGET=None`.

### `ai/pipeline.py` · Change impact: targeted live
> *2026-10-05 (`cuboid-acceptance`):* phần Tin học của mục này (classify, pattern reuse, M13–M15, các test nêu ở
> Deps/Tests) mô tả đường đã gỡ ở `6d5f5fda`/`e664f683`; bất biến #5/#6/#23 nay là **LỊCH SỬ**, #22 khoá bằng observer
> thụ động và runner nghiệm thu — đối chiếu từng hàng ở `ARCHITECTURE_MAP.md` §5.

Orchestrator: analyze → plan/gate → classify → (pattern reuse | simulate) → envelope.
Exports: `ANALYZE_SCHEMA`, `stage_analyze`, `stage_classify`, `stage_simulate`,
`stage_adapt`, `try_pattern_reuse`, `run_pipeline(text, api_key, pattern_store=None,
observer=None)`, (M15) `classify_with_one_route_recovery`, (vNext)
`stage_semantic_analyze`, `stage_semantic_program(text, analysis, api_key,
contract=None, observer=None)`, `MAX_SEMANTIC_PROGRAM_ATTEMPTS`,
`_envelope_tu_route_sinh`.
Deps: catalog, manifest, representation, semantic, patterns, gemini, (M15)
`mechanism_gate.check_mechanism_consistency_for_target`, `mechanisms.canonical_mechanism`.
Tests: `test_pipeline.py`, `test_reuse.py`, `test_capability_boundary.py`,
(M15) `test_pipeline_mechanism_consistency.py`.
Notes: capability gate chỉ chặn **đường generic** (bất biến #5). `pattern_store`
inject → None = hành vi compose cũ. (M14 bất biến #22) `observer` THỤ ĐỘNG —
`None` → hành vi production không đổi; eval đi CHUNG `run_pipeline`.
(M15) `classify_with_one_route_recovery(text, analysis, classification, api_key, observer=None)` —
route-consistency ordering: **≤ 1 reclassify BOUNDED** chạy TRƯỚC mọi
route-dependent gate khác khi `check_mechanism_consistency_for_target` phát
hiện `ROUTE_MECHANISM_FAMILY_MISMATCH` trên route đầu; reclassify ra
`unsupported` → passthrough (từ chối trung thực, không ép reclassify thêm lần
nữa); mismatch vẫn còn sau 1 lượt → `capability_gap`. Ngân sách cố định: analyze
tối đa 1 call, classify tối đa 2 (gốc + đúng 1 reclassify), simulate tối đa 1 —
không có đường quay lại vô hạn.
**(vNext 2026-08-23) `stage_semantic_program` nay ≤3 lượt**, gửi lỗi validator
ngược cho LLM sửa — khuôn `stage_simulate`. Lý do đo được: tám lượt probe E2E
trên một đề chết ở TÁM lỗi HÌNH DẠNG khác nhau (`container` nhận biểu thức rồi
nhận literal, `pop` viết như biểu thức rồi `peek` viết như câu lệnh…), không lỗi
nào là hiểu sai đề. Trần là HẰNG SỐ ⇒ claim D1 nguyên vẹn (lượt LLM chặn bởi
call graph, không theo độ dài trace). **Và nhánh PHÁT của route sinh nay chạy cả
khi `mismatch_gap` bắn**: trước đó một phán quyết lệch của classifier legacy
return TRƯỚC nhánh phát, giết một outcome `servable=true` (đo được: đề "đảo dãy
bằng ngăn xếp" đạt `stage_reached=served` rồi envelope trả `unsupported`). Cổng
mismatch bảo vệ đường module — chương trình ngữ nghĩa không đi qua target nào.
Envelope dựng ở MỘT chỗ: `_envelope_tu_route_sinh`.

### `ai/skills/*.md` · Change impact: targeted live
`analyze` `classify` `simulate` `explain` `transcribe` `edit`. Prompt là **file
markdown**, nạp qua `load_skill` (cache theo process → **restart backend** sau khi
sửa). Không bao giờ ship xuống trình duyệt.

### `frontend/src/simulations/transport-policy.ts` (M20 W7) · Change impact: offline
NGUỒN DUY NHẤT của chế độ transport: `FULL_TRACE` · `OPTIONAL_TRACE` ·
`RESET_ONLY`, khai cho cả 23 target kèm LÝ DO CƠ CHẾ. `SimulationControls` đọc
nó; `experience-manifest.test.ts` import lại từ đây thay vì giữ bản thứ hai.
⚠️ `transportModeOf` trả `null` cho target chưa khai — KHÔNG có mặc định. Trước
W7, dải điều khiển phân loại bằng `timeline.stepCount(state) > 1`, đúng kiểu suy
diễn kĩ thuật §9 cấm: `base_conversion` có 12 bước nên được dòng thời gian đầy
đủ, dù sau W5 kết quả của nó đọc được ngay. Số hiện tại: **13 / 7 / 3**.

### `frontend/scripts/verify-point-projection.mjs` · offline (cần `npm run dev`)

CHIẾU toạ độ thế giới → màn hình rồi BẤM ĐÚNG CHỖ ĐÓ, cho từng đỉnh. **0 API
call.** Dựng lại đúng camera của khung nhìn (`(6,5,8)` nhìn về gốc, FOV 50°),
`Vector3.project`, rồi `Input.dispatchMouseEvent` tại điểm ảnh tính được.

Vì sao cần: wave trước quét MÙ 2907 điểm ảnh và chỉ trúng `A`. Quét mù không
phân biệt được "đích bấm nhỏ" với "vật không nằm ở chỗ nó phải nằm". Bấm đúng
chỗ đã chiếu thì phân biệt được — và nó chỉ ra nguyên nhân thật: vòng dựng
cảnh GHI ĐÈ `position` của điểm bằng khoảng dịch bung hình, kéo mọi đỉnh về
gốc toạ độ. `camera.project` ở đây là CHẨN ĐOÁN TRÌNH BÀY, không giá trị nào
đi vào `GeometryState`/checker/phép đo.

⚠️ Ô soi hiện **NHÃN**, không hiện id (`M` có nhãn *"Trung điểm M của SA"*).
So id với nhãn là phép so sai — nó đã báo `M` trượt oan một lượt.
Kết quả: `docs/evaluation/geometry/point-projection-check/POINT_PROJECTION.json`.

### `frontend/scripts/demo-geometry-interaction.mjs` · offline (cần `npm run dev`)

DEMO TAY giao diện 3D tương tác trong Chrome **thật** — WebGL thật
(SwiftShader qua cờ `webgl` của `browser-runner`), chuột thật qua
`Input.dispatchMouseEvent`. **0 API call, 0 LLM.** Ghi 8 ảnh +
`DEMO_RESULT.json` vào `docs/evaluation/geometry/geometry-demo/`.

Bài demo là **phát lại tất định** của `phase7a-pilot-sau-71/1-trung-diem-lan3`
— một lượt LIVE thật, `served`, oracle đúng — không phải fixture viết tay.

Nó đã trả công: lượt chạy đầu tìm ra một CRASH mà 1674 test vitest bỏ sót
(`visual_transform` khai `ExactVec3` nhưng phép bung sinh `"0.244949"`), và
lộ ra mặt/cạnh có trong cây mà không được dựng trong khung nhìn.

⚠️ Hai cái bẫy của chính bộ đo, đã bịt và đừng lặp lại: `clickText` quét CẢ
TRANG nên bấm nút tên `"A"` trúng logo **AlgoSim** (dùng `bam()` — chỉ trong
`.geo3d-explorer`); và bấm ở bước 0 thì trên màn gần như không có gì, nên phải
kéo thanh trượt tới bước cuối trước khi đo picking.

### `frontend/scripts/png-pixels.mjs` · offline

Sở hữu **giải mã PNG và ĐO BỀ DÀY NÉT TỪ ĐIỂM ẢNH**. Exports: `docPNG` ·
`anhPhang` · `doBeDayNet` · `doBeDayCucBo` · `anhThu`.

Vì sao tồn tại: token khai cạnh thấy 2,8 px, nhưng renderer vẽ cạnh bằng
`THREE.Line` và **WebGL bỏ qua `linewidth`** — giá trị trong mã không nói gì về
thứ hiện trên màn hình. Đọc `linewidth` rồi tuyên bố "2,8 px" là đo BỘ ĐO chứ
không đo HỆ.

⚠ **Hai hàm đo, dùng đúng chỗ.** `doBeDayNet` phân loại theo màu TUYỆT ĐỐI —
chỉ đúng trên ảnh nền phẳng (SVG mockup); trên ảnh sản phẩm nó vỡ vì mặt khối
tô 0,07 và nền thiết diện tô 0,14 nằm đúng trên đoạn nền→màu nét, cùng một ảnh
cho ra trung vị 0,09 px và max 45 px. `doBeDayCucBo` không hỏi màu: nó tìm cực
tiểu độ sáng so với nền NGAY CẠNH rồi tích phân mực — đây là hàm dùng cho ảnh
sản phẩm. ⚠ Nó **bão hoà ở ~2,0** với nét ≤1,6 px (chính xác từ 2,2 px trở
lên), nên số 2,0 đọc là *"không quá 1,6 px"*.

`anhThu(beDay)` dựng nét tổng hợp có bề dày biết trước — bộ đo phải tự kiểm
được bằng nó trước khi ai tin một con số nào.

### `frontend/scripts/scene3d-browser-acceptance.mjs` · offline (KHÔNG cần `npm run dev`)

Sở hữu **cổng trình duyệt chạy trên BẢN DỰNG SẢN PHẨM**. Exports: `TRANG_THAI` ·
`tiLeMuc` · `NGUONG_MUC` · `dungVaDongDau` · `phucVu` · `doDuong` ·
`dungBuocCuoi` · `phanLoai` · `motLuot`.

Vì sao tồn tại: `spot-check-demo.mjs` nạp cảnh bằng `import('/src/state/store.ts')`
— đường **chỉ có trên Vite dev**, tức mọi lượt đo phải đi qua transport đã biết
là chập chờn (dev kẹt 2/15 phiên · bản dựng 0/15). Cổng này phục vụ `dist/` tĩnh
và vào bằng `window.__ALGO_SIM_STORE__`, thứ `main.tsx` phơi ra ở CẢ hai chế độ.
Đo được: baseline 3/3 PASS, candidate 3/3 PASS — nền lập lại được.

⚠ **Hợp đồng sẵn sàng có `EXPECTED_STEP_VISIBLE`, và nó là bắt buộc.**
`loadEnvelope` đặt cảnh ở **bước 0** (chỉ điểm tự do); lượt chạy đầu của cổng
báo PASS 7/7 trên bảy ảnh chỉ có năm chấm đen. Tua bằng nút **"Bước sau"** —
`store.toEnd()` là NO-OP vì tuyến hình học đi thẳng vào `Scene3DExplorer`, bước
nằm ở state của explorer chứ không ở timeline của store.

⚠ Server tĩnh chỉ fallback `index.html` cho đường **không có phần mở rộng**.
Fallback cho mọi đường khiến một chunk `.js` bị mất vẫn trả HTTP 200, và phép
tiêm "entry chunk mất" LỌT.

### `frontend/scripts/scene3d-acceptance-report.mjs` · offline

Gom kết quả các lượt chạy thành `PIXEL_WIDTH_MEASUREMENTS.json` ·
`READINESS_DIAGNOSTICS.json` · `SCREENSHOTS.json` và dựng `CONTACT_SHEET.png`
đặt ảnh sản phẩm cạnh mockup đã duyệt. **Không** tự chạy trình duyệt — tách
phần ĐO khỏi phần KỂ để báo cáo không sửa được một con số nào.

### `frontend/scripts/photo-problem-browser-check.mjs` (2026-09-13) · offline · 0 lượt gọi model
Kiểm luồng ẢNH ĐỀ BÀI → XEM LẠI → DỰNG trên Chrome thật, bản dựng tĩnh `dist/`, ở
1440×900 và 390×844 (DPR 2, `mobile`). Mọi `/api/*` chặn ở biên mạng bằng
`interceptJson`: phản hồi đọc ảnh là fixture do backend dựng, envelope là fixture
p3. Ảnh chọn bằng `DOM.setFileInputFiles`; yêu cầu `/api/*` được ghi TRONG TRANG
(bọc `fetch`), vì `Fetch.requestPaused` không bảo đảm chở thân yêu cầu lớn. Mười ô:
nút Chụp/Tải + `capture` · ảnh xem trước giải mã được · xoay và gửi `rotation` ·
bấm Đọc hai lần = MỘT yêu cầu · ô nội dung có `label` + phải xác nhận ·
`/api/analyze` nhận ĐÚNG văn bản đã sửa, một lần · canvas 3D · không tràn ngang ·
ảnh chỉ có hình ⇒ `role=alert`, 0 yêu cầu dựng · gõ tay không hồi quy. Phép tiêm
`--tiem sai-van-ban | tran-ngang`. Dùng `phucVu` + `kiemDistMoi` (nay được
`export`) của `scene3d-orbit-gate.mjs`. ⚠️ Bằng chứng FIXTURE cho giao diện, không
phải bằng chứng provider.

### `frontend/scripts/compiler-scene-replay.mjs` (2026-09-21) · offline · 0 lượt gọi model

**PHÁT LẠI** cảnh do **primitive compiler tất định** dựng, trên Chrome thật và bản
dựng tĩnh `dist/`, ở 1440×900 và 390×844 (DPR 2, `mobile`). Envelope đọc từ **TỆP**
(`--envelope`, mặc định `REPLAY_ENVELOPE.json` của wave tái kiểm) và được trả ở
biên mạng qua `interceptJson("*/api/*")`; `/api/*` lạ nhận 404. Mười một ô: bấm
được nút gửi · `.geo3d-canvas canvas` tồn tại và có diện tích · `.geo3d-labels` đủ
**bộ nhãn của chính ca đang chạy** · `.geo3d-readout` hiện đáp số · không tràn
ngang · nút *Bước trước / Bước sau* thấy được và **không bị vật khác che**
(`elementFromPoint`) · bước chuyển qua lại rồi về đúng chỗ cũ · chỉ gọi
`/api/analyze`, `/api/health`, `/api/auth/me` · 0 lỗi console nghiêm trọng.
Ghi `BROWSER_REPLAY_RESULT.json` + ảnh chụp mỗi khung.
⚠️ **Ba chỗ từng đo SAI, đã sửa 2026-09-21** — cả ba đều sai về phía **bi quan**,
tức báo hỏng khi sản phẩm đúng, nên không ai đi kiểm chúng:
`sess.eval` trả **giá trị JS** chứ không trả chuỗi `"true"` (mọi phép chờ hết giờ,
cổng báo "không có canvas" trong khi cảnh đã dựng xong) · nút gửi là **biểu tượng
mũi tên** `[aria-label="Phân tích đề bằng AI"]`, chuỗi "Dựng mô phỏng" thuộc
`PhotoProblemPanel` chứ không thuộc bề mặt này · `.geo3d-readout` **chỉ đầy ở bước
cuối**, nên phải bấm "Bước sau" tới cuối rồi mới đọc đáp số.
⚠️ **Tham số hoá từ 2026-09-21**: `--ca <tệp>` mang `input_text`, `labels`,
`volume` của một ca benchmark ⇒ script không còn khoá cứng vào bộ nhãn `S A B C`
của ca controlled cũ.
⚠️ **KHÔNG đọc điểm ảnh từ WebGL**: `toDataURL` trả khung trống nếu không bật
`preserveDrawingBuffer`, mà bật nó là sửa mã sản phẩm để chụp được ảnh. Script chỉ
ghi **khung bao** canvas; phép đo điểm ảnh làm trên ẢNH CHỤP lúc dựng contact sheet.
Dùng `phucVu` + `kiemDistMoi` của `scene3d-orbit-gate.mjs`. Cờ `--tiem`,
`--bo-qua-build`, `--ra`.

### `frontend/scripts/check-adapter4-browser.mjs` (2026-10-23) · offline · 0 lượt gọi model

Nghiệm thu **người tiêu thụ Adapter /4** trên Chrome thật (SwiftShader), 1440×900 và 390×844. Envelope đọc từ
`runs/hybrid-offline-consumer/results/fixtures.json` (băm lại bundle gốc + envelope chuẩn hoá), đi qua
`docPhanHoiHybrid` rồi `store.loadEnvelope`/`loadUnsupported` — không endpoint, không route. Mọi bước dựng: không
vật thiếu phụ thuộc, không vật vẽ sớm (tập có mặt = `entitiesPresentAt`), không ID lạ, không chủ sở hữu kép;
tiến trình thiết diện đúng `geometry_progress` (mở không tô); thiết diện có điểm ảnh riêng; chọn/tô sáng không
đổi chính sách nét đứt; điểm `DERIVED_FRESH` hiện vai *Điểm dựng phụ*; từ chối ⇒ không canvas, có lời học sinh,
không lộ mã; không lộ tên nội bộ, không tràn ngang. Đáp số chỉ đọc ở khung `[data-adapter4-readout]` **do test
chèn**, UI học sinh vẫn ẩn đáp số cuối. ⚠️ Đo **nguồn** qua Vite dev ở `127.0.0.1:3115` (người chạy tự mở), không đo
`dist/`; đối số = thư mục ra **mới**; receipt ghi `source_commit` + `harness_sha256`.

### `frontend/scripts/scene3d-orbit-gate.mjs` (2026-09-11) · offline

Sở hữu **CỔNG QUAY** trên `dist/`: quay đủ 360°, chạm được sáu hướng nhìn, trục
ổn định, không snap, không tự khớp khung giữa cú kéo. Exports: `NGUONG` ·
`TRANG_THAI` (9 trạng thái) · `phucVu` · `thaoCuon` · `trucQuay` · `tenTruc` ·
`vongQuanhTruc` · `tongGocKhung` · `sauHuong` · `demSnap` · `motCa` ·
`phanLoai` · `chay`. Cờ: `--ca` · `--ra` · `--tiem` · `--bo-qua-build` ·
**`--dist`**.

⛔ `chuanTruc` **đã gỡ** (2026-09-12) — thay bằng `trucQuay`. Xem cảnh báo dưới.

**Phiên bản cổng (2026-10-11):** v1 kéo cố định 700 px, đọc sau 250 ms — hụt dưới 360° khi canvas cao 683 px
(run `final-integration-gates`). v2 (`GATE_VERSION`, `KEO`, `doDaiKeoNgang`, `KHONG_ON_DINH`, `KHUNG_HEP`) **trượt
kiểm định known-good** — giữ làm hồ sơ. **v3 hiện hành** (`scene3d-orbit-gate/3`, kết quả mặc định
`scene3d-orbit-gate/v3/`): kéo 1,25 × chiều cao canvas; `trucQuay` trọng số theo góc; lắng = `daLang` (mọi bước < 0,01°
trong 30 khung rAF, móc ghi `f` = số khung), ngân sách 20 s; `NGUONG` không đổi. Kiểm định đăng ký trước đạt (known-good
DAT ×3, hai phép tiêm bị bắt) — run `orbit-gate-v2` (`protocol-v3.md`, `results-v3/`). Phần thuần khoá bởi
`frontend/scripts/scene3d-orbit-gate.node-test.mjs` (`node --test`, ngoài vitest/T3).

⚠️ **`--dist <đường dẫn>` đo một bản dựng KHÁC**, thường là `dist/` của worktree
ở commit cũ. Không có cờ này thì không ai đối chiếu được **cùng một cổng** qua
nhiều mốc, và mỗi lần nghi ngờ cổng lại phải viết một bộ đo riêng — bộ đo riêng
ấy tự nó cũng chưa được chứng. Chính cờ này đã lộ ra lỗi bên dưới.

⚠️ **`chuanTruc` cũ đo NHẦM ĐẠI LƯỢNG, và cái tên khiến không ai nghi.** Nó lấy
`dPv / (dPv + dCuc)` với phương vị/cực định nghĩa quanh trục **Z**, nên nó trả
lời *"có quay quanh Z không"* chứ không phải *"trục có cố định không"*. Đo trên
ba bản dựng, cùng cú kéo ngang thuần 300 px:

| bản dựng | ‖trục‖ ĐÚNG | trục thật | `chuanTruc` cũ |
|---|---|---|---|
| `e6c2330` | **1,000** | `[0, 1, 0]` cố định | 0,525–0,532 |
| `1a553b8` | **1,000** | `[0, 1, 0]` cố định | 0,526–0,531 |
| `56350f7` | 0,600–0,610 | `[0,57; −0,05; 0,82]` trôi | 0,546–0,548 |

Hàm cũ chấm bản **trục trôi thật** CAO HƠN hai bản trục cố định tuyệt đối — nó
nghịch chiều với thứ nó khai là đang đo, và chỉ trông đúng khi sản phẩm tình cờ
quay quanh Z. Hậu quả: `TRUC_TROI` phát oan cho mọi bản quay quanh Y.

`trucQuay` dùng công thức của `SCENE3D_INTERACTION_SMOOTHNESS_REGRESSION_
DIAGNOSIS`: `R = Aᵀ·B` giữa hai khung, rút trục từ phần phản đối xứng, chuẩn
hoá **dấu**, rồi trung bình vectơ đơn vị. `‖trung bình‖ = 1` ⇔ mọi khung quay
quanh cùng một trục. Nó **không giả định trục nào** — quay quanh Y cho 1,000 y
như quay quanh Z, và *"trục là Y"* là một **sự kiện** báo qua `tenTruc`, không
phải một lỗi. `vongQuanhTruc` cũng đổi theo: vòng đo quanh **chính trục đã đo**,
vì `thaoCuon(pv)` đọc 12° cho một cú kéo cả nghìn độ khi trục là Y.

Vì sao tách khỏi `scene3d-interaction-probe.mjs`: probe hỏi *"kéo có mượt
không"* và chỉ cần **biến thiên** tư thế giữa hai khung; cổng này hỏi *"người
học quay hết hình được không"* và cần tư thế **tuyệt đối** (phương vị, góc cực).

⚠ **Cách lấy tư thế camera mà không đụng mã sản phẩm.** Gom ma trận qua
`uniformMatrix4fv`, **nhóm theo VỊ TRÍ UNIFORM**, bỏ vị trí nhận nhiều giá trị
trong một khung (đó là `modelViewMatrix`) và bỏ ma trận chiếu (`m[15] === 0`);
phần còn lại là `viewMatrix`. Rồi `phương vị = atan2(m6, m2)`,
`góc cực = acos(m10)` — không cần biết `target`.

⚠ **Bản đầu đếm tần suất GIÁ TRỊ và đã cho một kết luận SAI:** p6/p7 có nhiều
vành cùng tâm nên `modelViewMatrix` trùng nhau, áp đảo `viewMatrix`, và cổng
báo `TRUC_TROI` trong khi sản phẩm hoàn toàn đúng. Phép tự kiểm bắt được nó là
**cửa sổ đứng yên**: 1,6–1,9° khi không ai chạm chuột, phải về 0,0°. Đừng tin
một số nào của cổng khi `yenTong` khác 0.

### `frontend/scripts/scene3d-interaction-probe.mjs` (2026-09-11) · offline

Sở hữu **phép đo ĐỘ MƯỢT VÀ TRỤC QUAY khi kéo**, chạy trên `dist/`. Export duy
nhất: `chay`. Cờ: `--nhan` (`baseline`/`candidate`) · `--lap` · `--ca`
(`p1,p6,p7`) · `--ra` · `--goc`.

Vì sao tồn tại: camera, `OrbitControls` và vật liệu đều nằm trong closure của
`Scene3DWorkspace` — không có đường nào từ ngoài chạm tới, và sửa mã sản phẩm
để gắn móc là đổi chính thứ đang đo. Bộ đo bám ba biên trang không che được,
tiêm bằng `Page.addScriptToEvaluateOnNewDocument`: `requestAnimationFrame`
(nhịp khung) · `HTMLCanvasElement.getContext` rồi `drawElements`/`drawArrays`/
`createBuffer`/`createProgram` (cấp phát) · `uniformMatrix4fv` (ma trận
model-view). Mỗi ca ba cửa sổ: đứng yên 1 s (CHỨNG) → kéo 300 px/1 s → damping.

⚠ **Chỉ số quyết định là `trucQuayTrungBinh`, không phải frame time.**
`ROTATION_AXIS_INSTABILITY` không làm chậm khung nào cả — nó làm **trục quay
đổi mỗi khung**. Đọc bằng chuẩn của trục trung bình: `1,000` = bàn xoay quanh
một trục cố định; `< 1` = lộn nhào. Đo được `0,608–0,680` trước bản vá vòng đời
`camera.up`, `1,000` sau. Xem `docs/evaluation/reports/SCENE3D_INTERACTION_SMOOTHNESS_REGRESSION_DIAGNOSIS.md`.

⚠ **Cửa sổ đứng yên ở `1440×900` bị nhiễu, ở `390×844` thì sạch.** Ma trận đại
diện mỗi khung là model-view ĐẦU TIÊN, nên thứ tự vẽ đổi giữa hai khung cho ra
"góc quay" giữa hai VẬT KHÁC NHAU — desktop ghi tới 254° khi không ai chạm
chuột. Chốt kết luận trên kênh `390×844`; số desktop phải khai kèm nhiễu này.

### `frontend/scripts/browser-runner.mjs` (M20 W12) · offline (cần `npm run dev`)
MỘT vòng đời trình duyệt cho NHIỀU kịch bản: mở Chrome một lần, chờ trang một
lần, dọn state giữa các kịch bản bằng `store.reset()` + xoá lưu trữ, đóng một
lần. Cách ly bằng DỌN STATE, không bằng khởi động lại tiến trình. Có bộ đếm
`serverStarts` xuất ra artifact để một bản sửa vô ý quay lại kiểu
một-server-mỗi-kịch-bản không lọt im lặng. Cấp sẵn `loadTarget`/`snapshot`/
`dispatch`/`clickText`/`scenario`.
⚠️ `interceptJson(urlPattern, handler)` (2026-09-09) chặn MỘT đường mạng ở CDP
`Fetch` và trả JSON đóng băng — thứ `loadTarget` không thay được, vì
`loadEnvelope` nạp thẳng vào store nên **bỏ qua** đoạn `analyzeViaServer →
res.json() → rẽ theo status`. Cộng thêm `_subs` (đăng ký sự kiện CDP); không ai
đăng ký thì mọi script cũ giữ nguyên hành vi.
⚠️ Vòng đời thư mục tạm (run `browser-temp-lifecycle`, 2026-10-09): bản trước để lại một hồ sơ Chrome `%TEMP%\w12-*`
~50 MB mỗi `open()` (671 thư mục, 33,5 GB). Nay mỗi phiên sở hữu `<gốc>/w12-XXXX/{owner.json, profile/, tmp/}` —
gốc `ungVienGoc`: `ALGOSIM_BROWSER_TMP` → `D:/tmp/algosim-browser` (Windows, ghi được) → `%TEMP%/algosim-browser`;
Chrome nhận `TEMP`/`TMP` = `tmp/` của phiên (chỉ tiến trình con). `_donDep` diệt đúng cây tiến trình của phiên
(`taskkill /PID … /T /F`, không theo tên ảnh), chờ thoát rồi xoá thư mục — ở `close()`, khi `open()` hỏng, khi mở
lại; phiên còn mở lúc Node thoát dọn đồng bộ (`exit`, SIGINT/SIGTERM). `donOrphan` quét gốc ở `open()` đầu mỗi tiến
trình: chỉ xoá thư mục có `owner.json` mà `laOrphan` (hàm thuần: `GIU`/`DON`/`DIET_ROI_DON`) xác nhận — chủ sở hữu
chết, Chrome chết hoặc đúng là Chrome của phiên (dòng lệnh chứa thư mục). Test: `browser-runner.node-test.mjs`
(không Chrome); kiểm Chrome thật: `runs/browser-temp-lifecycle/diagnostics/verify-lifecycle.mjs`.
`compiler-scene-suite.openFixture` đóng phiên khi bước sau `open()` hỏng (trước: bỏ rơi Chrome tới hết script).

### `frontend/scripts/certify-product-ui-rendering.mjs` (2026-09-09) · offline (cần `npm run dev`) · **0 API call**
Chín envelope THẬT của lượt đo cuối `thesis-final-20260908T160224Z`, dựng trong
Chrome có WebGL, qua **đường người dùng**: gõ đề vào ô nhập → bấm nút gửi →
`/api/analyze` bị chặn trả fixture đóng băng. Kiểm mỗi ca dương: canvas dựng
thật (KHÔNG phải lời nhắn dự phòng) · số bước tua khớp `events` · bước đầu chưa
lộ đáp số · tua tới bước cuối rồi đọc đáp số TRÊN MÀN HÌNH · không rò định danh
kỹ thuật; mỗi ca âm: thẻ từ chối đúng lớp · không còn cảnh của ca trước · không
in mã lỗi. Ghi `UI_ACCEPTANCE_MATRIX.json` + 9 ảnh.
`--faultcheck` chạy **6 phép tiêm** và đòi mỗi phép đỏ ở ĐÚNG khẳng định nó
nhắm tới — đỏ vì lý do khác là guard vẫn chưa được chứng minh.
⚠️ Ghi lại một phép tiêm ĐÃ HỎNG: tiêm định danh vào `description` không đỏ
được, vì đề bài nằm sau nút «Xem đề» nên không lên `innerText`. Guard soi thứ
NGƯỜI HỌC THẤY, nên phép tiêm phải đặt vào chỗ người học thấy.

### `frontend/src/styles/transition-semantics.test.ts` (M20 W10) · offline
Phân biệt HÌNH HỌC DỮ LIỆU (SVG) với CHUYỂN ĐỘNG BỐ CỤC (HTML). `height` trên
`<rect>` encode giá trị mảng — cho chạy là cách kể "giá trị vừa đổi bao nhiêu";
`height` trên `<div>` đẩy mọi thứ bên dưới. Luật đọc NGỮ CẢNH PHẦN TỬ, không cấm
theo tên thuộc tính (cấm theo tên sẽ chặn nhầm `ArrayView`) và không miễn theo
tên file (miễn theo file thì bản vá HTML sau đó cũng lọt).
⚠️ Guard tìm ra một HẠNG MỤC THỨ BA brief không lường: `.web-page` chạy `padding`
— thuộc tính bố cục HTML nhưng chính nó LÀ state mô phỏng đang dạy. Ngoại lệ khai
theo BỘ CHỌN kèm lý do ≥80 ký tự nói vì sao không đẩy chỗ nhìn.

### `frontend/src/styles/tokens.test.ts` (M9-UX5 → W13-A11Y) · offline
Sở hữu NGỮ NGHĨA TOKEN CSS, không chỉ sự tồn tại của tên. Bốn nhóm: `var()` phải
trỏ token có thật (quét cả `.css` LẪN `.tsx` — token ma trong SVG làm stroke
thành `none`) · bóng đổ phải đến từ token (`DESIGN.md §Elevation`) · nền thanh
bên thuộc VỎ không thuộc phần tử dính · và từ W13-A11Y thêm hai trục:
**giảm chuyển động** + **tương phản chữ**.
⚠️ Giảm chuyển động khoá **bộ chọn phổ quát**, không khoá từng lớp: khoá từng
lớp là khoá lần đã xảy ra, còn `transition` viết thêm sau này (kể cả của miền
hình học không gian chưa viết) tự động nằm ngoài tầm. Đường thoát duy nhất còn
lại — `animation`/`transition` mang `!important` đặt NGOÀI khối reduce — bị cấm
riêng. `.composer-spin` là NGOẠI LỆ CÓ CHỦ ĐÍCH (quay chậm 2.4s, không tắt): nó
là chỉ báo duy nhất cho "AI đang phân tích", không kèm chữ, `aria-label` không
đổi khi chạy — tắt nó là lấy mất THÔNG TIN nhân danh khả năng tiếp cận. Guard
khoá cả ngoại lệ để không ai "dọn cho gọn".
⚠️ Tương phản chỉ chấm token THẬT SỰ đứng sau `color:`, và `color:` phải khớp ở
BIÊN KHAI BÁO — bản nháp dùng `/color:\s*var\(/` nên khớp luôn `border-color:`,
làm `--hairline` (1.25:1) hiện ra như "màu chữ" trong khi nó chưa bao giờ là chữ.
Chấm phẳng cả bảng màu sinh 10 phát hiện giả rồi chôn 4 phát hiện thật.
`NO_TUONG_PHAN` **chỉ được ngắn đi** — thêm token trượt mới ĐỎ, trả nợ mà quên
xoá dòng cũng ĐỎ. Còn lại `--accent-orange`/`--accent-green` (bề mặt MODULE,
lượt đo Chrome W13 chưa chạm tới) và `--primary@--canvas-soft` (luật vẫn đúng
cho chữ primary đặt MỚI lên thẻ xám).
⚠️ TÁCH VAI, không phải đổi màu — `--ink-faint` từng gánh HAI vai: chữ phụ 37
chỗ VÀ đường kẻ/cạnh đồ thị/viền chấm "chưa xét" 5 chỗ. Không sửa được giá trị
vì hai vai đòi hai hướng ngược nhau: chữ cần tối đi, mà tối đi thì chấm "nhàn
rỗi" trông như đang hoạt động — đổi NGHĨA sân khấu để chữa lỗi của CHỮ. Đã tách:
chữ sang `--ink-quiet` (#74706c = màu SÁNG NHẤT còn đạt AA trên CẢ HAI nền,
4.91/4.51 — sáng nhất là có chủ đích, xáo trộn "giấy trắng yên tĩnh" ít nhất),
`--ink-faint` giữ nguyên cho nét vẽ. Sự tách vai đó VÔ HÌNH trong mã nên có test
riêng (`token dành cho ĐƯỜNG KẺ không được dùng làm màu chữ`) — thiếu nó thì bản
vá sau viết lại `color: var(--ink-faint)` và mọi test vẫn xanh.
⚠️ `--ink-quiet` là `#716d69`, KHÔNG phải `#74706c` như bản đầu: bản đầu chỉ
tính với hai nền tôi GIẢ ĐỊNH (`--canvas`, `--canvas-soft`), còn lượt quét 26 bề
mặt tìm ra nền thứ ba có thật — `.pseudo-no` trên dải `#e8f2fd` — nơi `#74706c`
chỉ được 4.34:1. Tập nền phải đến từ PHÉP ĐO, không từ trí nhớ về bảng token.
`--accent-green-deep` (#0f6622) là mắt xích còn thiếu của khuôn `-deep` đã có
sẵn (`--accent-orange-deep`, `--accent-purple-deep`), không phải màu mới.
Chứng nhận trình duyệt M20 từng đo 26 bề mặt, 884 phần tử có chữ, **0 cặp trượt** (lượt đầu: 11); artifact Tin học
đã gỡ ở `docs-cleanup`, còn khôi phục được từ Git nếu cần khảo cổ.

### `frontend/src/evidence-provenance.test.ts` (M20 W8 closure) · offline
Khoá hợp đồng xuất xứ v2 và chứng minh vòng TỰ THAM CHIẾU đã bị phá.
⚠️ Có một test tồn tại vì lỗi thật: `sourceFingerprint` bản đầu chạy `git
ls-files` với cwd của tiến trình (`frontend/`) nên không khớp file nào, và dấu
vân tay ra sha256("") — GIỐNG HỆT ở mọi trạng thái nguồn, tức `STALE_SOURCE`
không bao giờ kích hoạt được. Các test khác vẫn xanh vì chúng so hàm với chính
nó. Test "dấu vân tay PHÂN BIỆT ĐƯỢC" là chỗ bắt được nó.

### `frontend/scripts/impact.mjs` (M20 W8) · T0 IMPACT GATE · offline
Chọn test theo file vừa đổi và **in ra lý do từng lựa chọn**. Ghép ba nguồn: sở
hữu theo thư mục · sổ `SHARED_OWNERS` (mỗi dòng phải nói vì sao bán kính rộng) ·
leo thang bảo thủ.
⚠️ LUẬT: thay đổi mã sản phẩm KHÔNG BAO GIỜ được chọn 0 test — không tra ra chủ
thì trả `IMPACT_MAPPING_MISSING` và leo lên gate rộng. Guard kiến trúc
(`code-index-sync`, `tokens`, `ui-hygiene`) không import file bị đổi nên đồ thị
import không chọn được chúng; chúng phải khai theo sở hữu — đó là lý do bộ chọn
không dùng `vitest --related` một mình. Cờ `--files a,b` cho tập giả định để
`test-tiers.test.ts` kiểm được chính bộ chọn.

### `frontend/scripts/full-gate.mjs` (M20 W8) · T3 · offline
Chủ sở hữu DUY NHẤT của nhãn `FULL_PRODUCT_GATE_PASS`. Danh sách cổng con nằm
trong mảng `GATES` và bị `test-tiers.test.ts` khoá — bỏ một cổng mà vẫn phát
nhãn là chứng nhận một HEAD chưa được kiểm.

### `frontend/scripts/certify-error-boundary.mjs` (2026-09-03) · cần Chrome + `npm run dev`
LƯỚI CHẶN NGOẠI LỆ — 9 ca, và là **cách duy nhất** đo được hành vi thật:
`renderToString` KHÔNG chạy error boundary (SSR không có pha commit), còn kho thì
không có `@testing-library/react` lẫn jsdom.
Tiêm lỗi bằng cách đặt một getter ném trên `id` của một vật trong cảnh rồi nạp
lại envelope với **một cảnh mới cùng mảng vật** — `useMemo([scene])` của xưởng
chỉ tính lại khi danh tính `scene` đổi, giữ nguyên thì phép tiêm không bao giờ
được đọc và lượt đo xanh mà chưa chứng minh gì. Vá **sống trong tab**, gỡ ngay;
không công tắc nào tồn tại trong bản dựng.
Khoá: không trắng màn · thanh điều hướng sống sót · không lộ vết ngăn xếp · nút
phục hồi dựng lại được thật · mở bài khác sau sự cố thì lưới QUÊN lỗi cũ.
⚠️ Ca `§15 phép tiêm phải chạm tới đường dựng` báo ĐỎ khi không chặn được — lượt
đo từ chối báo xanh khi nó chưa chứng minh gì. Đã đỏ thật hai lần lúc dựng.

### `frontend/scripts/certify-display-authority.mjs` (2026-09-03) · cần Chrome + `npm run dev`
MỘT THẨM QUYỀN ĐẶT TÊN — 8 ca, đo trên bề mặt thật. `display_names.py` phát bốn
trường (`label` · `notation` · `reference` · `role`); frontend chỉ bày ra.
Khoá: bốn vùng (tên · vai trò · *Đang dựng* · *Dựa trên*) không in định danh máy
nào ở chế độ mặc định · vai trò do backend đặt và **không lặp lại tên** · câu
lồng nhau bọc toán hạng nhiều chữ bằng `«…»` nên tách được · ký hiệu thiết diện
là chu trình (`ACS`) chứ không phải chuỗi tên dài · **chế độ chi tiết VẪN xem
được `producer`/`depends`** (giáo viên cần, học sinh không).
⚠️ Thứ tự đo có ý nghĩa: quét định danh máy **trước** khi bật chế độ chi tiết —
bật rồi thì `construct_section` hiện ra hợp lệ, và quét sau sẽ đỏ oan.

### `frontend/scripts/certify-construction-through-point.mjs` (2026-09-03) · cần Chrome + `npm run dev`
PHÉP DỰNG MỚI của G4 tới được màn hình — 7 ca, bài mẫu `mp-vuong-goc-duong`.
Khoá bốn điều cùng lúc: cảnh dựng được · mặt phẳng đi qua **tuyến vẽ CŨ**
(`surface`, không loại vẽ mới) · tên hiển thị là câu tiếng Việt chứ không phải
`plane_perpendicular_to_line` · ô soi mở đúng vật và nói được xuất xứ.
⚠️ Phải TUA TỚI BƯỚC CUỐI rồi mới chọn vật: một vật chỉ có mặt trong cảnh từ
bước dựng nó trở đi (bất biến #31), nên chọn ở bước 1 thì không có gì để soi —
ca đỏ đúng như thế lúc dựng.
Số đo dẫn xuất ra `5√6/3`, tức miền căn thức đi qua phép mới nguyên vẹn.

### `frontend/scripts/certify-curved-product.mjs` (2026-09-03) · cần Chrome + `npm run dev`

**KHỐI CONG trong Chrome thật** — 21 phép đo, 0 mạng, 0 LLM. Nạp sáu bài mẫu
cong (`geometry-samples.json`, sinh bởi `build_geometry_samples.py`) thẳng vào
store, cùng đường `certify-section-coplanar-edge.mjs` đi.

Trả lời câu mà 65 ca pytest của `test_curved_foundation.py` **không** trả lời
được: học sinh có thật sự NHÌN THẤY khối cầu · trụ · nón · đường tròn giao
tuyến không — khung dựng được, đáp số chính xác lên dải kết quả, chọn được vật,
ô soi nói tên tiếng Việt, tua bước chạy, mở bài khác thì dựng sạch.

⚠️ Nó cũng canh **bất biến lưới** trên DỮ LIỆU THẬT, không chỉ trên bảng
`_TRUONG`: đọc payload trong store và khẳng định `curved_solid` có ba điểm neo +
`radius_sq` mà **không** có `vertices`/`faces`; `circle3` có tâm + pháp +
**bình phương** bán kính.

⚠️ Tên vật đọc từ **cảnh** (`tenCua`), không đoán bằng chữ tiếng Việt: bản đầu
tìm chữ "cầu" trong cây và đỏ ngay khi nhãn thành `(S)` — một phép đo hỏi sai
câu sẽ đỏ vì lý do sai.

Artifact: `docs/evaluation/integration/curved-product.json` + bốn ảnh
`curved-{ball,cylinder,cone,circle3}.png`.

### `frontend/scripts/certify-section-coplanar-edge.mjs` (2026-09-02) · cần Chrome + `npm run dev`
THIẾT DIỆN THEO MẶT CHÉO `(SAC)` — 7 ca, bài mẫu `mat-cheo-sac`, **0 mạng**.
Mặt phẳng (SAC) chứa trọn hai cạnh `SA`, `SC`; đây là ca mà
`SECTION_COPLANAR_EDGE_GAP` từng ném `MALFORMED_SOLID`.
pytest chứng minh kernel và chuỗi backend đúng; lượt này trả lời câu còn lại —
**học sinh có thật sự thấy thiết diện ấy không**: canvas dựng được, tua tới bước
cuối vẫn dựng, thiết diện có trong cây thành phần, ô soi mở đúng vật, và không
chỗ nào trên màn hình nói khối hỏng.
⚠️ Bài này ở **THƯ VIỆN**, không ở bộ gợi ý trang chủ (`STARTER_SAMPLE_IDS` cố ý
nhỏ, phủ ba loại hoạt động chứ không phủ mọi bài) — lượt đo đi qua thư viện.
⚠️ Cây thành phần nằm trong một NGĂN đóng mặc định; không bấm mở thì quét ra
mảng rỗng và ca vẫn xanh. Đã cắn một lần lúc dựng.
Lượt đo này bắt được một hồi quy thật của wave G1: nhãn chu trình thiết diện
ghép `label` nên ra *"Điểm AĐiểm CĐiểm S"* — nay ghép `notation`.

### `frontend/scripts/certify-display-metadata.mjs` (2026-09-02) · cần Chrome + `npm run dev`
TÊN HIỂN THỊ trên bề mặt học sinh, 4 ca. Khoá kết quả của bản sửa G1/G2: không
định danh máy nào lọt lên DOM (quét **chữ thật**, không quét danh sách tên đã
biết) · khung in KÝ HIỆU chứ không in câu · dải kết quả mang tên đọc được ·
bước 0 không in sentinel `system` của trace.
⚠️ Không thay được bằng pytest hay vitest: pytest khoá *backend phát ra gì*,
vitest khoá *component in gì với dữ liệu dựng tay*; chỉ lượt này trả lời *chữ
nào THẬT SỰ hiện ra sau khi envelope đi hết chuỗi* — và đúng chỗ ấy đã rò hai
lần (`label` rơi về `id`; `events[].object` chở `"system"`).
⚠️ Tua bằng **thanh trượt**, không bằng nút *Bước sau*: giữ tham chiếu nút rồi
bấm nhiều lần thì React dựng lại và mọi cú bấm sau rơi vào nút đã tháo — lượt đo
dừng ở bước 1 mà vẫn báo xanh. Đã cắn một lần lúc dựng.
**0 mạng, 0 LLM.**

### `frontend/scripts/certify-journey-integration.mjs` (2026-09-02) · cần Chrome + `npm run dev`
Hành trình xuyên tầng, bốn nhóm 13 ca: `A` tua bước · `B` chọn vật qua cây → ô
soi · `C` tách/ráp khối · `D` **đổi bài**. Nạp envelope đã niêm phong trong
`docs/evaluation/geometry/` thẳng vào store bằng `loadEnvelope` ⇒ **0 mạng, 0 LLM**.
⚠️ Nhóm `D` là lý do file tồn tại và **không** thay được bằng vitest: kho không
có `@testing-library/react`, mà lỗi chỉ hiện khi một cây React THẬT sống qua hai
lần nạp cảnh — `SimulationWorkspace` dựng `Scene3DExplorer` ở cùng vị trí cho mọi
bài nên React dùng lại component, và `InteractionState` không tự mất. Lỗi đo được
trước bản vá: bài 12 bước tua tới bước 10 rồi mở bài 6 bước ⇒ hiện **"Bước 10/6"**.
Bạn đôi tĩnh: ba ca `tích hợp · trạng thái không được rớt sang bài mới` trong
`Scene3DExplorer.test.tsx` khoá *mã nguồn* có hiệu ứng reset; script này khoá
*hành vi*. Ghi `docs/evaluation/integration/journey.json`.

### `frontend/scripts/certify-refusal-surface.mjs` (2026-09-02) · cần Chrome + `npm run dev`
Bề mặt TỪ CHỐI, 21 ca × 5 hạng (`out_of_scope` · `unsupported_capability` ·
`grounding_failure` · `invalid_program` · `check_failure`). Mỗi hạng đo bốn thứ
độc lập nhau — nhãn đúng hạng · **0 canvas** · không lộ mã kỹ thuật lên UI · còn
đường đi tiếp — vì bốn thứ này hỏng riêng lẻ được: đã từng có lượt từ chối đúng
mà nhãn nói sai hạng.
⚠️ Phần cuối nạp envelope **HỎNG** (`{}` · thiếu `simulation_id` · `scene3d` sai
kiểu · vắng `scene3d`) và khẳng định không ca nào ném lỗi hay làm trắng màn. Đây
là ca đáng giá nhất của file: kho **không có React error boundary nào**, nên một
lần ném là mất cả trang chứ không phải mất một khối.
Mọi envelope dựng tại chỗ ⇒ **0 mạng, 0 LLM**. Ghi
`docs/evaluation/integration/refusal-surface.json`.

### `frontend/scripts/certify-offline-journey.mjs` (2026-09-02) · cần Chrome + `npm run dev`
Đi **đúng đường người dùng đi**, 11 ca: trang chủ → bấm thẻ bài mẫu → xưởng 3D →
tua/chọn/tách → quay ra → mở bài thứ hai. Khác `certify-journey-integration.mjs`
ở chỗ file kia nạp store trực tiếp để cô lập tầng, còn file này bắt lỗi **chỉ
hỏng khi có điều hướng thật** — ví dụ chip "Menu" bấm được nhưng không mở được
gì, vì `AppSidebar` trả `null` khi chưa đăng nhập còn xưởng thì không biết điều
đó. (Lớp lỗi ấy nay KHÔNG dựng lại được: cột trái và chip «Menu» đã gỡ, điều
hướng luôn hiện — xem `components/TopNav.tsx`.)
Catalog bài mẫu chạy hoàn toàn phía client (`src/data/offline-catalog.ts`) ⇒
**0 API call, 0 backend**, chạy được khi chỉ có `npm run dev`. Ghi
`docs/evaluation/integration/offline-journey.json`.


### `frontend/src/test-tiers.test.ts` (M20 W8) · offline
Kiểm chính bộ chọn theo HAI CHIỀU (thiếu: chủ sở hữu dùng chung thu về một test
hẹp ⇒ đỏ · thừa: renderer lẻ kéo cả kho ⇒ đỏ) và khoá ngữ nghĩa nhãn: chỉ T3
được nói `FULL_PRODUCT_GATE_PASS`.
⚠️ Ba guard trong file này từng **khớp rỗng rồi báo đạt** — soi comment thay vì
mảng cổng, mẫu thiếu `
` nên match rỗng, soi phần "Đã đổi" thay vì phần chọn.
Mỗi guard nay tự kiểm rằng nó tìm thấy thứ cần soi trước khi khẳng định.

### `frontend/src/components/transport-policy.test.tsx` (M20 W7) · offline
Khoá ba nhóm: chế độ đến từ chính sách (gồm phép gán `declaredMode ??` — lỗ do
tiêm lỗi tìm ra) · bề rộng khay tách khỏi cơ chế (đòi SÀN ở **cả hai** biến thể
lưới — lỗ thứ hai do tiêm lỗi tìm ra) · dòng thời gian tuỳ chọn mở được thì đóng
được và không đụng store.

### `persistence/db.py` · Change impact: offline (drift gate) + targeted (Postgres smoke)
SQLAlchemy (SQLite mặc định / Postgres qua `DATABASE_URL`).
Exports: `SimulationCache`, `SimulationPattern`, `ReuseMetric`, `bump_metric`,
`read_metrics`, `init_db(target_engine=None)`, `sqlite_owns_schema`, `db_dialect`,
`SessionLocal`, `IS_SQLITE`, `_engine_kwargs`.
Notes: `load_dotenv()` chạy **lúc import** → key thật vào `os.environ` (vì vậy
conftest phải gỡ key). **Migration = Alembic** (`backend/alembic/`); trên DB bền
Postgres, Alembic sở hữu DUY NHẤT tạo/tiến hoá schema. **Quyền sở hữu schema theo
dialect (DB-HARDEN-2)**: `init_db()` gọi `create_all()` **chỉ khi** `sqlite_owns_schema(engine)`
(`engine.dialect.name == "sqlite"`) — no-op trên Postgres. `_engine_kwargs()` là
pool dialect-aware (SQLite: `check_same_thread`; Postgres: `pool_pre_ping/recycle/
size/max_overflow`). Đổi model → phải tạo migration, nếu không **cổng chống trôi**
`tests/test_migration_drift.py` sẽ ĐỎ.

### `tests/test_db_ownership.py` · Change impact: offline
Khoá quyền sở hữu schema theo dialect: SQLite dùng `create_all`, Postgres KHÔNG;
`_engine_kwargs()` dialect-aware (SQLite không nhận pool option Postgres).

### `tests/test_migration_drift.py` · Change impact: offline
Cổng chống trôi Alembic (chạy trong suite mặc định): `upgrade head` + `alembic
check` trên **SQLite tạm** (không đụng DB dev). Đổi model mà quên migration → ĐỎ.
Đã chứng minh bằng fault-injection (thêm cột không migration → gate bắt được).

### `tests/test_postgres_integration.py` · Change impact: targeted (opt-in `pytest -m postgres`)
Smoke Postgres THẬT (marker `postgres`, mặc định bị loại qua `pytest.ini` addopts).
Container throwaway **không volume** (không đụng `pgdata`), tự skip nếu thiếu
Docker/psycopg2: migrate→head, `alembic_version`==head, ghi/đọc/sửa qua model thật,
**restart+reconnect** (dùng host port cố định vì Docker đổi random port sau restart),
`alembic check` sạch, cleanup `docker rm -f` có kiểm chứng.

### `ingestion/input.py` · Change impact: targeted live (ảnh cần LLM)
Chuẩn hóa text/document/code/image → text. Exports: `ingest_to_text`, `IngestError`.
Tests: `test_ingest.py`.
Notes (PHOTO_PROBLEM_TO_SCENE_END_TO_END, 2026-09-13): nhánh `image` **không còn**
tự kiểm ảnh hay tự gọi Gemini — nó ủy cho `ingestion/image.py` +
`ingestion/image_extraction.py`, và đóng CHẶT HƠN đường mới: bản trích xuất bị từ
chối HOẶC cần người xem lại ⇒ `IngestError`, vì đường cũ không có ai để xem lại.
`MAX_IMAGE_BYTES` / `VALID_IMAGE_MIMES` / `_check_image` đã gỡ khỏi file này.

### `ingestion/image.py` · Change impact: offline
**Thẩm quyền DUY NHẤT chuẩn hoá ảnh đề bài** trước mọi lượt gọi provider.
Exports: `normalize_image`, `decode_image_base64`, `sniff_image_mime`,
`NormalizedImage`, `ImageRejected` (`.code`), `MAX_IMAGE_BYTES` (10 MB),
`MAX_IMAGE_PIXELS` (kiểm từ HEADER, trước `load()`), `MAX_SEND_SIDE`,
`SUPPORTED_IMAGE_MIMES`.
Luồng: base64 có trần → định dạng suy từ NỘI DUNG (magic bytes) so với MIME khai
→ header → trần điểm ảnh → giải mã → xoay EXIF → xoay của người học (`transpose`,
hoán vị chính xác) → RGB nền trắng → thu nhỏ → SHA-256 trên ĐIỂM ẢNH → mã hoá
JPEG lại từ `Image.frombytes` (không mang `info` nào ⇒ không EXIF/GPS/ICC).
Tests: `test_image_normalization.py`. Dep runtime: `pillow` (`requirements.txt`).
⚠ Băm là băm điểm ảnh, không phải băm tệp: cùng ảnh khác metadata ⇒ cùng khoá.

### `ingestion/image_extraction.py` · Change impact: targeted live (prompt `transcribe.md`)
**TẦNG A** của đường ảnh → mô phỏng: provider chép ảnh thành bản ghi có cấu trúc,
SERVER phán. Exports: `ImageProblemExtraction` (+ `MathExpression`,
`UncertainToken`; `extra="forbid"`, chuỗi NFC + gỡ ký tự nhóm C),
`VISION_RESPONSE_SCHEMA` (VIẾT TAY, không `$ref` — test khoá khớp model; lược đồ ĐẦY
ĐỦ, KHÔNG gửi thẳng cho Gemini), `build_gemini_transport_schema` → `VISION_TRANSPORT_SCHEMA`
(bỏ `TRANSPORT_SCHEMA_DROPPED_KEYWORDS` = `maxItems`/`minItems`/`minimum`/`maximum` ở mọi
độ sâu, dựng cấu trúc mới, xác định; thứ THẬT SỰ đi trong request), `canonical_json_bytes`,
`VISION_RESPONSE_SCHEMA_SHA256`, `VISION_TRANSPORT_SCHEMA_SHA256`, `VISION_SCHEMA_IDENTITY`
(= phiên bản + 16 ký tự băm lược đồ gửi, đi vào khoá cache).
⚠️ `GEMINI_VISION_SCHEMA_COMPATIBILITY_FIX` (2026-09-14): request Gemini thật đầu tiên
nhận HTTP 400 *"too many states for serving"* với lược đồ đầy đủ; giới hạn vẫn do Pydantic
áp khi parse. Phản hồi sai ⇒ `VisionContractError.code = VISION_OUTPUT_VALIDATION_FAILED`
(trước là `VISION_OUTPUT_INVALID`), không bao giờ là từ chối đề bài.
`parse_extraction`, `assess_extraction` → `ExtractionAssessment` (TẤT ĐỊNH),
`REJECTION_MESSAGES`, `FLAG_MESSAGES`, `extraction_cache_key`, `vision_identity`,
`extract_problem_from_image` → `ExtractionResult`, `EXTRACTION_CACHE`, lỗi
`VisionContractError` / `VisionUnavailable` / `VisionBusy`.
⚠️ `VISION_DIAGRAM_ONLY_PROVENANCE_GUARD_FIX` (2026-09-14) — **guard nguồn gốc dữ kiện**:
`apply_diagram_only_provenance_guard` (bản ghi đã qua Pydantic → bản CÔNG KHAI · phán quyết ·
`ProvenanceGuardReport`), `FACT_BEARING_FIELDS` (`problem_text_verbatim`/`_normalized` ·
`math_expressions` · `given_relations`), `PROVENANCE_GUARD_EVENT` = `VISION_DIAGRAM_FACTS_QUARANTINED`,
`PROVENANCE_GUARD_SCOPE`. CHỈ khi phán quyết `MISSING_PROBLEM_TEXT`: mọi trường dữ kiện bị cách ly
khỏi bản công khai (không cắt, không đoán lại, không chép sang quan sát); nhãn điểm/vật,
`has_diagram`, `diagram_observations` giữ nguyên; log INFO một sự kiện chỉ mang tên trường · số mục
· SHA-256 (`to_telemetry`), không nội dung. `ExtractionResult` ĐỔI CHỮ KÝ:
`ExtractionResult(raw_extraction, image, identity, cached)` — `extraction`/`assessment`/
`provenance_guard` dựng trong `__post_init__`, nên không lối dựng nào bỏ qua guard; `raw_extraction`
chỉ cho bộ đo, `to_response` không đọc; cache giữ bản mô hình, guard chạy lại tất định mỗi lượt
trúng. Nguyên nhân: lượt C03 thật ghi ba quan hệ vuông góc đọc từ ký hiệu hình vào `given_relations`
(`DIAGRAM_OBSERVATION_PROVENANCE_LEAK`). Không phán nguồn gốc trong tài liệu vừa chữ vừa hình.
⚠️ `VISION_PROMPT_GUARD_SIMPLIFICATION` (2026-09-15): luật 4/9 thêm vào `transcribe.md` cùng wave ấy ĐÃ GỠ — prompt ấy
ReadTimeout 2/2, prompt `b499dc7a…` HTTP 200 2/2 và phản hồi thật (3 `given_relations`) được guard cách ly đủ. Prompt trở
lại đúng blob `d8ad614`; guard là thẩm quyền an toàn, không phụ thuộc mô hình để trống trường dữ kiện. Test khoá prompt
trùng bản đối chứng (`test_A_…`) và băm ngữ nghĩa của guard đã kiểm trên phản hồi thật (`test_B_…`).
Tests: `test_vision_diagram_only_provenance_guard.py` (fixture đầu ra thật
`tests/fixtures/c03_vision_extraction_replay_redacted.json`; khoá
`frontend/src/components/photo-c03-diagram-only.fixture.json` trùng bản công khai backend dựng).
Ranh giới: KHÔNG sinh chương trình, toạ độ hay SVG. TẦNG B là `/api/analyze` dạng
`text` với văn bản người học đã xem lại — Semantic Program, grounding, kernel,
renderer không đổi. Nguồn gốc dữ kiện (chữ/hình) KHÔNG đi vào Semantic Program.
Cache: LRU trong tiến trình (64 mục); khoá = sha điểm ảnh + model + băm prompt ảnh
+ phiên bản lược đồ + băm prompt TẦNG B + `CACHE_VERSION`; không có tên tệp; lỗi
không được cache; hai yêu cầu cùng khoá đồng thời dùng chung MỘT lượt gọi.
Provider: `max_attempts=2`, `timeout_seconds=60`, trần 2 lượt đồng thời.
Tests: `test_image_extraction.py`, `test_image_extract_api.py`,
`test_photo_problem_semantic_integration.py`, `test_vision_transport_schema.py` (lược đồ gửi
không còn giới hạn · lược đồ đầy đủ và Pydantic giữ nguyên · không sửa tại chỗ · xác định ·
request thật mang lược đồ gửi ở biên HTTP · hậu kiểm 502 không phải từ chối đề bài).

### `ingestion/region_detector.py` · Change impact: offline
Pipeline thị giác máy tính tất định (Pillow tăng tốc C, 0 lượt gọi AI) tách vùng bài toán từ ảnh chụp / trang PDF scan:
`assess_and_enhance_image` (đánh giá thiếu sáng/mờ, cân bằng tương phản vừa phải), `detect_page_boundary` (loại bỏ nền bàn/mép sách),
`estimate_and_correct_skew` (ước lượng góc nghiêng cực đại phương sai chiếu ngang và xoay bù), `_segment_layout_blocks`,
`_group_problem_clusters` (gom khối văn bản + hình vẽ không gian bên phải/bên dưới + nhãn ký hiệu nhỏ `A′`, `⟂`, `∥`, `α`, lọc header/footer/số trang),
`_expand_to_clear_ink_border` (nới khung tới viền giấy sạch, chống xén mất nhãn đỉnh) và `detect_problem_regions` → `RegionDetectionReport`
(tự động lùi về ảnh chuẩn hoá toàn trang khi độ tin cậy tách vùng thấp). Tests: `test_unified_input_20_cases.py`.

### `ingestion/document_reader.py` · Change impact: offline
Bộ đọc tài liệu cấu trúc & phân tích chỉ dẫn gõ tay kèm tệp (0 lượt gọi AI khi văn bản/công thức đầy đủ):
`sniff_input_file_kind` (kiểm magic bytes thật, chặn tệp giả mạo đuôi, HEIC/HEIF, macro `.docm`, zip bomb, XXE),
`omml_to_text` (chuyển đổi công thức Word OMML `<m:oMath>` — phân số, căn thức, số mũ, chỉ số dưới, ký hiệu hình học — sang ký pháp toán chuẩn; phát hiện công thức nhị phân OLE cũ),
`extract_docx_structured` (đọc đoạn văn, bảng `w:tbl`, hộp văn bản nổi `w:txbxContent`, ảnh nhúng `word/media/*` đúng thứ tự),
`extract_pdf_structured` + `render_pdf_page_normalized` (`pymupdf` đọc text layer theo trang, phát hiện hình vẽ vector/bitmap, chỉ rasterize đúng trang cần thiết ở 200 DPI khi PDF scan),
`parse_user_composer_instruction`, `split_text_into_problems`, `select_text_candidate`, `merge_supplemental_text`.
Tests: `test_unified_input_20_cases.py`.

### `ingestion/unified_input.py` · Change impact: targeted live (chỉ khi ảnh / PDF scan / DOCX thuần ảnh cần VLM)
Điều phối chuẩn bị đầu vào thống nhất (`prepare_unified_input` → `UnifiedPrepareResult`, schema `unified-input-prepare/1`) cho `POST /api/input/prepare`:
kết hợp văn bản gõ tay trong ô nhập + tệp đính kèm (`PNG`/`JPEG`/`WEBP`, `PDF` có text layer hoặc scan, `DOCX` có OMML/bảng/ảnh nhúng);
tự động thử lại trên ảnh toàn trang nếu bản cắt vùng bị VLM báo `missing_regions` / `IMAGE_NOT_READABLE`;
trả `ready` (chuyển thẳng sang Hybrid `/4` → `Scene3D`), `needs_selection` (nhiều bài chưa rõ bài cần dựng),
`needs_confirmation` (chỉ khi ký hiệu thực sự bất định) hoặc `rejected` (fail-closed kèm thông báo trung thực), cùng telemetry `vlm_calls`, `vlm_payload_bytes`, `uncropped_baseline_bytes`.
Tests: `test_unified_input_20_cases.py`; đánh giá 20 ca: `backend/scripts/evaluate_unified_input_corpus.py`.

### `main.py` · Change impact: offline (trừ khi đổi CACHE_VERSION/pipeline)
FastAPI: `POST /api/analyze`, `POST /api/input/prepare`, `POST /api/image/extract`, `GET /api/health`, `GET /api/diagnostics/*`
(*repo-cleanup:* `/api/edit` gỡ ở LEGACY_INFORMATICS_REMOVAL, `/api/explain` gỡ ở `repo-cleanup` — khoá 404 ở
`test_api.py::test_endpoint_tutor_flow_da_xoa`; `/api/manifest` không còn). Exports: `app`, `CACHE_VERSION`,
`_cache_key`, `_cache_lookup`, `_policy_identity` (cache theo tuyến — run `hybrid-pre-main-hardening`). Tests: `test_api.py`,
`test_route_aware_cache.py` (`test_edit.py` gỡ cùng `/api/edit`).
Notes: **bump `CACHE_VERSION`** khi đổi policy classify/manifest/prompt.
2026-09-13 (PHOTO_PROBLEM_TO_SCENE_END_TO_END): thêm `POST /api/image/extract`
(`ImageExtractBody`: `content` base64, `mime_type`, `filename` — KHÔNG vào khoá
cache —, `rotation` ∈ {0, 90, 180, 270}). Thứ tự: cổng lượt thử → chuẩn hoá ảnh
(400 + `reason_code`, không cần key) → key (503) → `extract_problem_from_image`
(429 bận · 502 sai lược đồ · 503 provider lỗi; thông điệp không mang chi tiết
provider). Cổng lượt dùng thử tách thành `_cong_luot_thu`, dùng CHUNG với
`/api/analyze` — chỉ KIỂM, không TIÊU lượt. Tests: `test_image_extract_api.py`.

### `conftest.py` · Change impact: offline
**Hard guard**, ba lớp (tắt cả ba chỉ khi `ALLOW_LIVE_AI=1`): (1) import `db` rồi gỡ `GEMINI_API_KEY`; (2) patch transport
mạng thật của httpx; (3) socket chỉ nối loopback (`tests/offline_child/offline_socket_guard.py`, nguồn duy nhất) và
`tests/offline_child` lên đầu `PYTHONPATH` ⇒ mọi tiến trình Python CON chạy `tests/offline_child/sitecustomize.py`:
`GEMINI_API_KEY=""` trước khi `.env` kịp nạp lại, cùng guard socket + httpx (run `gemini-credential-transport`).
Exports: `BLOCK_MESSAGE`, `live_allowed`, `OFFLINE_CHILD_DIR`. Tests: `test_offline_guard.py`.

**Vệ sinh tài nguyên tạm & bảo toàn bằng chứng lỗi (`backend/tests/_temp_resource_hygiene.py`, 2026-12-07):** Phân loại đối tượng tệp qua `lstat`/`st_reparse_tag` (`classify_fs_object`, phân biệt NTFS junction / dir-file symlink / mount point / unknown reparse point), kiểm boundary kết hợp lexical + canonical + inode từ root tới lá (`_validate_root_chain`, `_has_link_ancestor`, `is_within_root`), khóa định danh `build_owned_temp_resource` (`capture_fs_identity`, PID + `process_instance_token`), dọn fail-closed theo trạng thái `CleanupResult` (`dir_fd`+`O_NOFOLLOW` trên POSIX, không xóa sidecar SQLite khi DB chính còn khóa), và điều phối vòng đời `hookwrapper(tryfirst=True)` cho `pytest_runtest_makereport` / `pytest_runtest_protocol` / `pytest_sessionfinish` (`mark_infrastructure_skip`, `mark_internal_error`) dùng chung cho `backend/conftest.py`, `backend/tests/conftest_classroom.py` và `backend/tests/test_postgres_integration.py`. Tests: `backend/tests/test_cleanup_safety_and_pytest_hygiene.py`.

---

## Frontend — `frontend/src/`

### `simulations/types.ts` · Change impact: offline
Hợp đồng module. Exports: `SimulationModule`, `SimAction`, `TimelineCapability`,
`WorkspaceProps`, `ConfigResult`, `SimulationEnvelope`, `Domain`, `InteractionMode`,
`VisualMode`, `PredictionCapability`, `EditCapability`.
Notes: capability **optional** (vd `timeline?`) là cách mở rộng chuẩn. M8:
`renderers?: Partial<Record<VisualMode, ComponentType>>` — renderer theo mode,
"2d" mặc định là `Workspace` (tương thích ngược). (`applications?` của M9-UX1
đã GỠ ở M9-UX2 — thẻ "Ứng dụng" tay quá nông; transfer-of-learning thật là
việc tương lai cần duyệt riêng.)

### `simulations/renderer.ts` · Change impact: offline
M8 — chọn renderer từ HỢP ĐỒNG module (không switch-case id). Exports:
`rendererFor`, `availableVisualModes` (= tuyên bố ∩ có renderer thật),
`effectiveVisualMode` (rơi an toàn về "2d"). Tests: `visual-mode.test.tsx`.
*2026-10-05 (`cuboid-acceptance`):* test ấy đã gỡ; module duy nhất chỉ khai "2d" và không khai `threeD`, nên chính
sách W4B-2R dưới đây không còn chủ thể (bất biến #16/#18 **LỊCH SỬ**); cảnh hình học đi `Scene3DExplorer`.

**W4B-2R — CHỦ SỞ HỮU CHÍNH SÁCH BIỂU DIỄN** cũng ở đây (đừng đẻ file thứ hai):
`RepresentationPolicy` = `"2d_only" | "3d_only" | "2d_and_3d_justified"`,
`representationPolicyOf(module)` (phân loại — MÔ TẢ) và
`representationPolicyProblems(module)` (phán quyết hợp lệ — trả mảng lý do, rỗng
= hợp lệ). **DẪN XUẤT, không thêm trường vào 22 module**: chính sách đã nằm
trong `supportedVisualModes` (được cấp mode nào) + `threeD.role` (chiều sâu
nghĩa gì); trường thứ ba là nguồn sự thật thứ hai phải đồng bộ tay
(anti-pattern #1). **Điều kiện của `2d_and_3d_justified` là
`threeD.role === "pedagogical"`, KHÔNG phải sự tồn tại của renderer** — đây
chính là phép kiểm hạ `network.packet_routing` về 2D_ONLY (nó tự khai
`architectural_poc`). Danh mục: **21 / 0 / 1**. Guard toàn danh mục **dẫn xuất
từ registry**, không chép tay 22 tên: `representation-policy-w4b2r.test.ts`.
⚠️ File này chỉ được import `./types` — guard khoá đúng danh sách import để chính
sách không bao giờ đọc được tiêu đề/đề bài.

### `simulations/registry.ts` · `legacy.ts` · Change impact: offline
Đăng ký/tra module theo id; `legacy.ts` nâng `algorithm_id` cũ thành envelope.
Exports: `registerSimulation`, `getSimulation`, `listSimulations`,
`clearRegistryForTest`; `toSimulationId`, `fromLegacyAnalysis`.

### `state/store.ts` · Change impact: offline
Zustand, **mù domain**: `active {moduleId, envelope, config, state}` + timeline
actions + `dispatch` + `resetSim` + `replaceSimulation` (M7.14, sau edit) +
`prediction`/`submitPrediction` (M8-PRE-LIP) + `visualMode`/`setVisualMode` (M8 —
lát TRÌNH BÀY: đổi mode không đụng active/cursor/prediction; loadEnvelope reset
về "2d") + M9-UX1: `view` (home/workspace/history), `history` (mirror), `goHome`,
`openHistory`, `reopenFromHistory` (ZERO-AI), `removeHistoryItem`, `clearHistory`;
`loadEnvelope(env, sampleId?, originalInput?)` ghi lịch sử; bước/visualMode
touch tiến độ. Tests: `registry.test.ts`, `visual-mode.test.tsx`,
`view-history.test.tsx`.
Notes: **không** đặt logic domain vào store. Zustand v5 trả INITIAL state khi
renderToString (SSR) — component cần test SSR phải nhận dữ liệu qua PROPS
(ngoại lệ: Home LÀ initial state nên SSR App test được). M13 (Task 6): gọi
`mod.init` được bọc try/catch **domain-blind** (bắt `Error` trần, không riêng
`GenericExecutionError`) — `init` ném lỗi (vd operand không có nguồn giá trị lọt
qua tới runtime) → `analysisError` tiếng Việt thân thiện, `active` giữ `null`
(fail-closed, không dựng cảnh một phần).

W4B-2Z: `sessions`/`activeSessionId` + `newSession`/`switchSession`/`closeSession`
— chuyển phiên là KHÔI PHỤC THUẦN (`activate()` trả về đúng object state cũ; 0
`fetch`, 0 `init`, 0 `validateConfig`). **Đừng "dọn cho gọn" bằng cách gọi
`loadEnvelope` khi chuyển phiên**: fetch vẫn 0 nên guard mạng không thấy gì,
nhưng state bị dựng lại và what-if của học sinh biến mất. Tests:
`sessions.test.ts` (spy `init`/`validateConfig` trên MỌI module đang mở).

W4B-3A: thêm `exploreOpen`/`setExploreOpen` — cờ TRÌNH BÀY thứ hai, cùng tầng
`challengeOpen`, cũng mù domain. **Hai cờ chứ không một** vì hai chế độ khác
nhau ở chỗ ai phán xét: Thử thách đưa cam kết qua `predict.check` (engine phán
đúng/sai), Khám phá đưa thao tác qua `module.apply` (không phán gì). Cả hai:
reset khi `loadEnvelope`/`resetSim`/`reset` (M18-UI: không còn lưu theo phiên).
Trước wave này cờ là `useState` cục bộ tên `labOpen` trong hai renderer miền.

### `state/history.ts` · Change impact: offline
M9-UX1 — lịch sử học BỀN (localStorage, schema v1, `algosim.history.v1`).
Exports: `createHistoryStore` (inject storage — test được), `historyStore`
(singleton; node/SSR → shim in-memory), `historyIdOf` (hash tất định
simulation_id+config → dedup), `HistoryItem`, `HISTORY_SCHEMA_VERSION`,
`HISTORY_MAX_ITEMS` (30, evict theo lastViewedAt), `__resetHistoryForTest`.
Notes: lưu envelope ĐÃ VALIDATE (mở lại zero-AI — bất biến #17) + lastCursor/
visualMode; CHỈ trường whitelist — không secret/blob/prediction/branch/camera;
entry hỏng/version lạ bỏ qua êm. Tests: `history.test.ts`.

### `components/HomeView.tsx` · `HistoryView.tsx` · `data/offline-catalog.ts` · offline
M9-UX1 — Home (hero + composer + gợi ý chọn lọc + "Tiếp tục học" ≤5) và trang
Lịch sử (đủ item, Mở lại/Xóa/Xóa tất cả). `offline-catalog.ts`: danh mục mẫu
hợp nhất (`offlineCatalog` — ĐẦY ĐỦ kể cả fixture, `publicCatalog` — nay chỉ
bài mẫu hình học cho học sinh (M9-UX2, nguyên tắc COVERAGE §2.7), `starterEntries`;
`DOMAIN_COLOR/LABEL`, `FOCUS_SIM_IDS` của Tin học gỡ ở /13 — không người đọc) dùng chung Home + InputPanel. `App.tsx` route theo
`store.view`; toggle panel chỉ trong workspace. Exports thêm:
`formatRelativeTime` (HomeView). **M9-UX3**: card gợi ý HÀNG NGANG (tranh trái /
chữ phải → mọi card cao bằng nhau bất kể tiêu đề); "xem tất cả" GOM NHÓM theo
domain (nhóm đã nói domain → card trong nhóm bỏ nhãn, tránh nhiễu); `InputPanel`
dùng `publicCatalog()` (KHÔNG phải `offlineCatalog()`) và không lộ `simulation_id`
ra UI — luật phạm vi M9-UX2 nay áp ở MỌI bề mặt học sinh thấy, không riêng Home.
Tests: `catalog.test.tsx`.

### `components/SamplePreview.tsx` · Change impact: offline
M9-UX2 (mở rộng M9-UX3) — preview SVG TĨNH cho starter card (thuần trình bày:
không engine, không fetch, dữ liệu minh hoạ cố định). Exports: `SamplePreview`,
`PreviewKind`, `previewKindOf(simId, explicit?)` — kind suy từ simulation_id hoặc
metadata `preview` tường minh của mẫu (KHÔNG từ tiêu đề); id lạ → "generic".
**M9-UX3 — LUẬT: một tranh = một cơ chế = một bài.** 13 kind: algorithm-bars
(find_max) · bars-min · sum-threshold · count-threshold · linear-scan ·
search-range (binary_search) · sort-swap (bubble) · insertion-lift · binary-bits ·
network-path · logic-gate · web-structure · generic. Trước M9-UX3, 8 bài thuật
toán chen vào 3 tranh và **2 tranh dạy SAI cơ chế** (linear_search mượn
trái/giữa/phải của binary; insertion mượn mũi tên đổi chỗ của bubble) — khoá lại
bằng test "không hai bài thuật toán nào dùng chung một tranh".
Tests: `catalog.test.tsx`.

### `components/ProblemInput.tsx` · Change impact: offline
Ô nhập đề thống nhất (Unified Problem Input Composer) ở Trang chủ: hỗ trợ đồng thời 3 phương thức trong CÙNG MỘT ô nhập
— gõ/dán văn bản trực tiếp (`#home-problem-input`), chụp ảnh đề bài qua Camera-First tối giản (`#menu-item-camera` → `PhotoProblemDialog`),
và chọn tệp từ thiết bị (`#menu-item-upload-file`: `.png`, `.jpg`, `.jpeg`, `.webp`, `.pdf`, `.docx`; từ chối tường minh `.heic`/`.heif`).
Mọi ảnh, PDF và DOCX đều đính kèm thành chip trong `#composer-files-wrap` (nguyên tắc **Đính kèm ≠ Xử lý**: 0 lượt gọi AI trước khi bấm `Dựng hình →`,
xem chi tiết/đổi tệp/gỡ tệp giữ nguyên văn bản đã gõ, thu hồi toàn bộ `objectURL`). Khi bấm `Dựng hình →` (`runComposerSubmit`),
tệp đính kèm + văn bản gõ kèm đi qua `prepareUnifiedInputViaServer` (`/api/input/prepare`) rồi chuyển thẳng sang `analyzeViaServer` (`/api/analyze` Hybrid `/4` → `Scene3D`),
có nút `#btn-composer-cancel` (`cancelComposerSubmit`) huỷ an toàn request đang chạy. Tests: `slice2-composer.test.tsx`, `photo-problem-panel.test.tsx`.

### `components/PhotoProblemPanel.tsx` · Change impact: offline
Khung hỗ trợ trực tiếp bên dưới ô nhập đề sau khi bấm `Dựng hình →` (mặc định `idle` ẩn hoàn toàn — không bắt người học qua màn hình trung gian khi đề rõ):
`#composer-candidate-picker` (`needs_selection`: chạm chọn 1 bước bài toán ứng viên khi ảnh/PDF/DOCX có nhiều bài độc lập mà chưa có chỉ dẫn chọn bài)
và `#composer-extraction-confirm` (`needs_confirmation`: chỉ hiện phần ký hiệu đọc chưa chắc chắn hoặc vùng nghi bị che kèm ô sửa nhanh trước khi dựng 3D).
Tests: `photo-problem-panel.test.tsx`.

### `components/PhotoProblemDialog.tsx` · Change impact: offline
Hộp thoại chụp ảnh đề bài tối giản (`#photo-camera-dialog`, Camera-First UX): mở thẳng `PhotoCameraView`, không có màn khoanh vùng thủ công,
xoay ảnh hay xác nhận nhiều bước. Chụp xong 1 ảnh ⇒ dừng `MediaStream`, đính kèm ảnh thành chip trong `#composer-files-wrap` và đóng hộp thoại ngay;
bẫy Tab, đóng bằng Escape / nút đóng / bấm nền, trả focus về nút mở. Tests: `photo-problem-panel.test.tsx`; trình duyệt: `photo-problem-browser-check.mjs`.

### `components/ScreenCaptureDialog.tsx` · Change impact: offline
Chụp màn hình đề bài tĩnh trên Desktop/Laptop (`#menu-item-screen-capture`, `#screen-capture-dialog`) và phân giải khả năng Upload Menu theo thiết bị thực tế (`resolveUploadMenuCapabilities`):
gọi `navigator.mediaDevices.getDisplayMedia({ video: true, audio: false })`, trích đúng 1 khung hình tĩnh PNG (`captureScreenStillFrame`) rồi dừng ngay lập tức toàn bộ `MediaStreamTrack` (`stopAllMediaStreamTracks` trong `finally`),
hiển thị hộp thoại Light Mode xem trước ảnh khi chụp thành công (`Xem trước ảnh chụp màn hình`: Hủy / Chụp lại / Đính kèm vào khung nhập, không tự động gửi); đóng im lặng không mở modal khi người dùng chủ động hủy hộp thoại chọn nguồn (`code: "cancelled"`), và chuyển các lỗi trình duyệt chưa hỗ trợ / hệ thống chặn quyền / không đọc được nguồn sang toast nhỏ Light Mode qua `useToastStore`. Tests: `components/__tests__/v942-claude-menu-capture.test.tsx`, `components/__tests__/v943-ux-lifecycle-sidebar.test.tsx`.

### `components/LeftSidebar.tsx` · Change impact: visual / presentation
Thanh bên trái 3 trạng thái (`expanded` · `collapsed` · `mobile drawer`, `#left-sidebar`, `#sb-collapsed-trigger-zone`) và hộp thoại tìm kiếm (`#axo-search-modal`): điều hướng chính (`#nav-item-new-problem` mở Composer trống trên `/app` mà không tạo bản ghi rỗng, `#nav-item-library`), danh sách `BÀI TOÁN` chỉ hiển thị bài toán hợp lệ ở trạng thái `READY` (qua `buildUnifiedProblemList`), gắn biểu tượng nhóm hình học (`GeometryFamilyIcon` qua `data-geometry-family`), menu thao tác (`#sb-problem-action-menu`: Ghim / Đổi tên / Xóa) và chân trang tài khoản đồng bộ theo vai trò (`Guest` / `Student` / `Teacher` / `Admin`). Tests: `components/__tests__/LeftSidebar.v9_2.test.tsx`, `components/__tests__/v943-ux-lifecycle-sidebar.test.tsx`.

### `components/LandingView.tsx` · Change impact: visual / presentation
Trang giới thiệu sản phẩm chính thức duy nhất của Axo tại `/about` (`#view-landing.axo-sp-root.axo-v14-root`; chuyển hướng chuẩn từ `/gioi-thieu`, `/landing`, `/welcome`, `/intro` và tự động gỡ query preview cũ như `?preview=landing-v14` về `/about` trong `App.tsx`) tách biệt với không gian làm việc `/app` và Thư viện `/library`: gồm header 3 vùng độc lập `components/landing/LandingHeader.tsx` (`#landing-header`: logo Axo trái, 3 neo thật sau Hero ở giữa `Về Axo` `#about-axo` · `Cách hoạt động` `#cach-hoat-dong` · `Bài mẫu` `#bai-mau` không mặc định active khi ở Hero, `Thư viện` + CTA chính `Bắt đầu` / `Vào ứng dụng` ở phải — không hiển thị Avatar hay khối tài khoản Workspace trên Landing, và ngăn kéo di động kèm trap `Tab`/`Shift+Tab` + `Escape`), Hero Studio Diorama 3D `components/landing/LandingHeroV14.tsx` (`Hình học không gian, dễ hình dung hơn.` với vòng nhấn `"hình dung"`, 2 CTA `Bắt đầu dựng hình` / `Vào ứng dụng` và `Tìm hiểu về Axo`, 3 ảnh `/assets/landing/hero-studio/*` cùng parallax 3 lớp theo con trỏ và floating nhẹ hai vật thể phụ), Section 1 `components/landing/LandingAboutAxo.tsx` (`#about-axo` với `/assets/landing/product-renders/about-cube-section.png` bên trái + giới thiệu ngắn gọn và `#btn-landing-about-workspace` `Mở Workspace` bên phải), Section 2 `components/landing/LandingHowItWorks.tsx` (`#cach-hoat-dong` với 3 bước liền mạch trên cùng cấu hình `S.ABCD` cùng `/assets/landing/product-renders/how-step-construct.png` và `how-step-inspect.png`), Section 3 `components/landing/LandingSamples.tsx` (`#bai-mau` với 4 bài mẫu tương tác kèm `/assets/landing/product-renders/sample-*.png`, mở trực tiếp Workspace qua `openSampleInWorkspace` và `#btn-landing-samples-library`), chân trang 2 tầng `components/landing/LandingFooter.tsx` (`#landing-footer`: tầng 1 Closing Scene nền pastel xanh Axo `#landing-final-cta` kèm ảnh 3D `/assets/landing/studio-scenes/closing-scene.png` + `#btn-landing-final-start`, tầng 2 thanh thông tin 3 vùng gồm liên kết thật, bản quyền và `#btn-landing-footer-top` `Trở về đầu trang`), hook hiển thị khi cuộn `components/landing/useLandingReveal.ts`, cùng `components/landing/landing-geometry-data.ts` (điều hướng có kiểm tra allowlist chống open-redirect `enterAxoWorkspace`, `openLibraryFromLanding`, `openSampleInWorkspace`, `applyIntendedDestination`, khôi phục bản nháp và dữ liệu hình học chuẩn) và `components/landing/landing.css` (chỉ sử dụng biến từ `styles/tokens.css`, tôn trọng `prefers-reduced-motion: reduce`). Tests: `components/phase-b-views.test.tsx`, `components/__tests__/landing-minimal-restructure.test.tsx`, `components/__tests__/landing-auth-sync.test.tsx`, `components/__tests__/landing-auth-navigation.test.tsx`, `components/__tests__/landing-mobile-drawer.test.tsx`, `components/__tests__/landing-cta-flow.test.tsx`, `components/__tests__/landing-footer-layout.test.tsx`, `components/__tests__/landing-design-system.test.tsx`, `components/__tests__/landing-header-navigation.test.tsx`, `components/__tests__/landing-hero-visual-lifecycle.test.tsx`, `components/__tests__/sidebar-toggle-icon.test.tsx`.

### `components/PhotoCameraView.tsx` · Change impact: offline
Khung ngắm máy ảnh trực tiếp tối giản qua `getUserMedia` (chỉ khởi động khi người học bấm “Chụp ảnh đề bài”):
mobile hiển thị video chiếm vùng chính + nút chụp tròn ở giữa dưới (`#btn-photo-capture`) + nút thư viện ảnh bên trái + nút đổi camera bên phải chỉ khi khả dụng (`canSwitchCamera`);
desktop hiển thị hộp thoại webcam gọn với nút kích thước chuẩn `DESIGN.md`. Phân biệt rõ 4 thông báo lỗi trung tính (`cameraErrorMessage`: từ chối quyền,
không tìm thấy camera, thiết bị không khả dụng, lỗi chưa xác định) kèm lối chọn tệp dự phòng; giải phóng mọi `MediaStreamTrack` ngay khi chụp, đổi camera, chọn tệp hoặc đóng.
Tests: `photo-problem-panel.test.tsx`; trình duyệt: `photo-problem-browser-check.mjs`.

### `components/photo-problem-flow.ts` · Change impact: offline
Trạng thái thuần của khung hỗ trợ đầu vào thống nhất (`unifiedAssistReducer`, `initialUnifiedAssistState`, `assistBlocker`, `canConfirmAssistText`: pha `idle` · `needs_selection` · `needs_confirmation`),
cùng các hàm chuẩn hoá thông báo người học (`photoReadErrorMessage` ẩn tên biến môi trường kỹ thuật, `clientFileProblem`, `describeUncertainToken`, `PHOTO_MAX_BYTES`).
Tests: `photo-problem-flow.test.ts`.
### `llm/input.ts` · Change impact: offline
Phân loại tệp người dùng chọn → `InputPayload` (M4): `kindFromFile`, `acceptAttr`,
`kindLabel`, `extOf`, `fileToPayload`, `readAsBase64` (base64 THUẦN, đã bỏ tiền tố
`data:`). Ảnh đề bài (2026-09-13): `IMAGE_MIME_TYPES`, `IMAGE_ACCEPT`,
`isImageFile`, `imageMimeOf` — MIME trình duyệt báo đi TRƯỚC đuôi tệp, vì ảnh máy
ảnh có thể không có đuôi. Máy chủ vẫn là thẩm quyền: nó soi nội dung. Tests:
`input.test.ts`. (Trả nợ `KNOWN_GAPS` của `code-index-sync.test.ts`.)

### `components/AxoScrollbar.tsx` · Change impact: visual / presentation
Thanh cuon lop phu noi (floating overlay scrollbar) tu an theo phong cach Manus cho toan trang va cac container thanh phan (Study Dock, bang Import Wizard Buoc 3, modal danh sach tep dinh kem). Khong chiem dien tich gutter, triet tieu dai trang canh phai tren Windows/Chrome (`scrollbar-gutter: stable` + native scrollbar artifact), va khong gay layout shift khi cuon hoac xuat hien. Ho tro keo chuot tren thumb, tu an sau 800ms debounce khi ngung cuon, va ton trong `prefers-reduced-motion`. Tests: `components/AxoScrollbar.test.tsx`.

### `components/icons.tsx` · Change impact: offline
M9-UX5/UX6 — bộ icon SVG nét đậm bo tròn (stroke 2.4, `currentColor`, khung 24×24).
**LUẬT: icon trong UI phải là component ở file này** — CẤM emoji/ký tự Unicode.
Đã cháy: `◧` (U+25E7) không có glyph trong font Windows → ô vuông rỗng trên header.
Khoá bằng `components/ui-hygiene.test.ts` (**quét MÃ NGUỒN**, không quét HTML render).

### `components/LibraryView.tsx` · Change impact: offline
M9-UX5 — trang **Thư viện** (`store.view === "library"`): danh mục ĐẦY ĐỦ, gom nhóm
theo domain + lọc. Nhà riêng của danh mục → Home không phải gánh nó nữa nên
**không bao giờ phình**. M9-UX7: cũng thay luôn vai trò của `InputPanel` (đã gỡ).

### `scripts/audit-layout.mjs` · Change impact: offline (cần `npm run dev`)
M9-UX7 — **soát bố cục trên Chrome thật** qua CDP: `npm run audit:layout`.
Đo 5 thứ trên cả 4 route: icon lệch tâm · chữ bị cắt · phần tử đè nhau · tràn khỏi
khung cha · khoảng cách ngoài thang 4px. Có **dấu vân tay trang** (đo nhầm route →
thoát mã 2) và đã được **chứng minh bằng tiêm lỗi giả**. Đây là thứ DUY NHẤT bắt
được lớp lỗi CSS im lặng (vd `var(--sp-2xl)` không tồn tại) — vitest không chạy CSS.

### `components/SessionCard.tsx` · Change impact: offline
M9-UX4 — MỘT thẻ cho phiên đã học, dùng chung `HomeView` ("Tiếp tục học") +
`HistoryView`. Exports: `SessionCard`, `progressOf(item)`.
**Tiến độ SUY TỪ ENGINE TẤT ĐỊNH**, không persist: `progressOf` gọi
`getSimulation(item.simulationId).init(envelope.config)` → `timeline.stepCount`.
Lý do không lưu `totalSteps` vào `HistoryItem`: schema v1 đã nằm trong máy người
dùng, bump version sẽ **xoá sạch lịch sử đang có**. Module KHÔNG khai `timeline`
(exploratory, vd `logic.and_gate`) → trả `null` → **không có thanh tiến độ** (UI
dẫn xuất từ capability, không bịa "1 bước"). Envelope lạ/hỏng → `null`, không ném.
**KHÔNG BAO GIỜ render `simulationId`** ra UI (rò rỉ cũ của `HistoryView`).
Tests: `catalog.test.tsx`.

### Hợp đồng simulation vs illustration · `ARCHITECTURE_MAP.md` §5
Định nghĩa ba mức AlgoSim công nhận — ILLUSTRATION (**cấm admit**) ·
STEP_VISUALIZATION · INTERACTIVE_SIMULATION — phân biệt bằng **ai sở hữu diễn
biến**, không bằng độ đẹp. Chứa PHÉP THỬ BỎ RENDERER (xoá renderer thì engine
vẫn phải sở hữu `state k → k+1 → result`), bảng sở hữu renderer-vs-engine, chỗ
đứng của LLM, hợp đồng **ngữ cảnh đổi NHÃN / cơ chế đổi HÀNH VI**, và phân mức
hiện tại của engine/renderer. Báo cáo phân mức 22 target Tin học đã retire; luật còn hiệu lực nằm ở bất biến #1–#9
của `ARCHITECTURE_MAP.md`. Đọc trước khi thêm capability hoặc khi định cho renderer "tự tính" thứ gì.

### `components/header-identity.ts` · offline
**Chủ sở hữu DẢI NHẬN DIỆN đầu thẻ mô phỏng** — hai trong ba dòng đầu tiên học
sinh đọc. Export `DOMAIN_BADGE: Record<Domain, string>` (nhãn miền tiếng Việt,
**toàn phần** — thêm miền mà quên nhãn ⇒ `tsc -b` GÃY, thay cho bảng
`Record<string, string>` cũ có fallback `domain.toUpperCase()` từng để lọt
`web`→"WEB" và `geometry`→"GEOMETRY") và `headerSubtitle(modTitle, envelopeTitle)`
trả `string | null` — `null` khi phụ đề lặp nguyên văn tiêu đề (chuẩn hoá hoa/
thường + khoảng trắng), để **shell** không dựng `<span>` thay vì bắt 24 module tự
nhớ. Trả `null` chứ không phải chuỗi rỗng: span rỗng vẫn ăn khoảng cách lưới.
Khoá bởi `components/header-identity.test.ts` (quét cả 24 target: nhãn đủ mọi
miền đã đăng ký · phụ đề không lặp tiêu đề · không liệt kê biến thể mà control
đã bày bằng tiếng Việt · trần 40 ký tự) và `visual-guards.test.tsx` VIS-002.

### `components/SimulationWorkspace.tsx` · `SimulationControls.tsx` · offline
Host sân khấu; thanh điều khiển **capability-driven** (có `timeline` mới hiện
Next/Prev/Play) — tiền lệ cho EditPolicy. M8: Stage = `rendererFor(mod, mode)`
trong `<Suspense>` (renderer lazy); export `VisualModeToggle` (component thuần
theo props — toggle 2D/3D chỉ khi ≥2 mode khả dụng); `PredictionBar` nằm NGOÀI
renderer nên tự nhiên renderer-independent.

**W4B-3A — `SimulationControls` là CHỦ SỞ HỮU DUY NHẤT của lối vào hành động
phụ** (Khám phá + Thử thách), dựng bằng `SecondaryEntry` (component nội bộ, một
hình thức cho cả hai). Trước wave này ba nơi dựng nút — shell + hai renderer
miền — và hai nơi sau đặt nút ngay dưới sân khấu, tức dải `experimentTrigger`
mà bốn lượt đo bố cục đều bắt được. **Renderer miền không được chứa
`sim-secondary-action`** (khoá ở `secondary-actions-w4b2w.test.ts`).

**W4B-4D — `specDrift(mod, state, baseline)`**: mô hình đã RỜI KHỎI đề bài chưa.
Hàm THUẦN (luật chôn trong JSX là luật chỉ kiểm được bằng trình duyệt), so
`mod.currentConfig(state)` với `active.config` (bản validate BẤT BIẾN). Hai luật
dễ làm sai: so bằng **GIÁ TRỊ** chứ không tham chiếu (mọi `apply` dựng config
mới ⇒ so tham chiếu là nhãn kêu vĩnh viễn), và chỉ so **các khoá module khai**
(`web` không giữ `notes` của đề ⇒ so cả khối thì mọi đề có `notes` đều "đã đổi"
ngay khi vừa mở). Module không khai `currentConfig` ⇒ luôn `false`.
Nhãn `.spec-drift` dựng trong `workspace-header`. Bất biến #25.

`SimulationWorkspace` export hai bộ chọn THUẦN mà `SimulationControls` gọi:
`challengeEntry(mod, state, config)` và `exploreEntry(mod, state, config)` →
`PresentationEntry | null`. `null` = module không có chế độ đó ⇒ không nút;
`available: false` = có năng lực nhưng bước này không dùng được ⇒ nút MỜ, không
biến mất (số bước mời được chỉ 4/13 → 21/40 tuỳ bài, tự gỡ mình thì nút nhấp
nháy). Hằng `DEFAULT_CHALLENGE` là câu mời mặc định cho module chưa khai
`predict.entry`. `challengeSurfaceVisible` GIỮ nguyên trách nhiệm cũ — chặn
`PredictionBar` khi module đã bày cam kết trên sân khấu (`presentedInStage`);
đừng dùng nó để tắt LỐI VÀO (đó chính là lỗi đã sinh ra dải).
Tests: `explore-ownership-w4b3a.test.ts`, `secondary-actions-w4b2w.test.ts`,
`dequiz-observe.test.tsx`, `interaction-family-w1.test.tsx`.
*2026-10-05 (`cuboid-acceptance`):* `challengeEntry`, `challengeSurfaceVisible`, `DEFAULT_CHALLENGE` đã gỡ ở W13;
`exploreEntry` và `specDrift` còn nhưng không module nào khai `explore`/`currentConfig`, và cảnh 3D trả về trước khay
2D — bất biến #24/#25/#26 **LỊCH SỬ**; các test nêu trên đã gỡ. Mã còn sót chờ quyết định H-W20-4.

### `llm/client.ts` · Change impact: offline
Exports: `analyzeViaServer`, `fetchHealth`, `extractImageViaServer` (dưới). *repo-cleanup:* `editViaServer`,
`explainViaServer`, `EditResponse` đã gỡ cùng route backend. Notes: trình duyệt không bao giờ giữ API key.
*2026-10-05 (`cuboid-acceptance`):* `editViaServer` không còn nơi gọi (backend `/api/edit` đã gỡ — bất biến #15
**LỊCH SỬ**); `explainViaServer` chỉ do panel trợ giúp AI gọi, và panel ấy không được gắn ở đâu (#12; panel vẫn
nằm trong `KNOWN_GAPS` của `code-index-sync.test.ts`).
2026-09-13 (PHOTO_PROBLEM_TO_SCENE_END_TO_END): `extractImageViaServer(req, signal)`
→ `/api/image/extract`, cùng các kiểu `ImageExtractionRequest`,
`ImageExtractionResponse`, `PhotoExtraction`, `PhotoAssessment`,
`PhotoUncertainToken`, `PhotoMathExpression`, `PhotoRotation` (khớp
`ExtractionResult.to_response` phía backend). `postJson` nhận `signal`; huỷ chủ
động (`AbortError`) được ném NGUYÊN, không bị đổi thành lời nhắc bật máy chủ.
Tests: `extract-image.test.ts`.

### `test-setup.ts` · Change impact: offline
Guard offline vitest: stub `fetch` → ném lỗi. Tests: `llm/offline-guard.test.ts`.

## M18 — TẦNG TÀI KHOẢN (LỚP HỌC ĐÃ GỠ Ở V1 OPTION B)

> **Quyết định Option B (V1):** Classroom và Live Session đã được gỡ vĩnh viễn khỏi HTTP API
> (`0` route lớp học trong OpenAPI) và giao diện frontend; 5 bảng DB lịch sử
> (`classrooms`, `class_memberships`, `assignments`, `practice_sessions`, `classroom_sessions`)
> được bảo toàn nguyên vẹn ở tầng DB qua migration `f8a2c41d9e05`. Tầng này hiện chỉ phục vụ
> danh tính, lịch sử phân tích cá nhân và quản trị (`accounts/router.py`, `auth.ts`).

### `backend/app/accounts/` — DANH TÍNH, VAI TRÒ, QUYỀN

Đi một chiều: `policy` (thuần) ← `service` (DB) ← `router` (HTTP).

- **`passwords.py`** — PBKDF2-HMAC-SHA256 từ thư viện chuẩn, salt riêng mỗi tài
  khoản, so constant-time. KHÔNG thêm passlib/bcrypt: cùng thuật toán, thêm một
  dependency mật mã. Chuỗi lưu tự mô tả (`pbkdf2_sha256$vòng$salt$hash`) nên đổi
  số vòng về sau không làm hỏng hash cũ. Định dạng hỏng ⇒ `False`, không ném lỗi
  (một exception riêng là kênh dò tài khoản).
- **`policy.py`** — HÀM THUẦN, test được không cần FastAPI. `resolve_signup_role`
  (đăng ký thường LUÔN ra học sinh; vai trò giáo viên cần mã mời từ môi trường;
  thiếu cấu hình ⇒ ĐÓNG), `entitlement_for`. (`HISTORICAL_REMOVED`: `can_observe_class`,
  `can_read_class` của bề mặt Classroom HTTP đã gỡ).
- **`service.py`** — phiên (mở/tra/gắn user/đóng) và tài khoản. `attach_user`
  GIỮ hàng phiên đang có thay vì mở phiên mới: `guest_trials_used` nằm trên hàng
  đó, mở mới là đăng nhập-rồi-đăng-xuất lại có lượt.
- **`router.py`** — `/api/auth/*`, lịch sử và quản trị (`/api/admin/*`). Sai email
  và sai mật khẩu trả CÙNG một câu (không cho dò tài khoản). `Caller`/`get_caller`
  là dependency giải danh tính dùng chung. Các route Classroom/Live Session đã gỡ hoàn
  toàn theo Option B (trả `404 {"detail":"Not Found"}`).
- **`HISTORICAL_REMOVED` (`accounts/classroom_router.py` · `accounts/session_router.py`):**
  từng phục vụ `/api/classes*`, `/api/assignments*`, `/api/classes/{id}/observe`,
  `/api/classes/{id}/session*`; đã gỡ ở `bf1ee2a57` và khóa fail-closed qua
  `backend/tests/test_owner_scope_resolution.py` (18 endpoint trả `404`).

### `backend/app/persistence/classroom_models.py`
Active account, auth, history, quota ledger, and admin tables (`users`, `auth_sessions`, `learning_history_entries`, `user_account_meta`, `admin_system_settings`, `admin_audit_logs`, `analysis_usage_ledger`, `admin_analysis_telemetry`). Historical Classroom ORM tables (`classrooms`, `class_memberships`, `assignments`, `practice_sessions`, `classroom_sessions`) were retired from active code in `bf1ee2a57` while their persisted database tables/rows remain safely retained non-destructively in `f8a2c41d9e05` and excluded from `alembic check` autogenerate drift via `alembic/env.py::_include_name`.

### `state/auth.ts` (`HISTORICAL_REMOVED`: `state/classroom.ts`)
Store `state/auth.ts` TÁCH khỏi `state/store.ts` (vốn cố ý mù domain), giữ danh tính
+ quyền đọc từ `/api/auth/me`. Vai trò ở client chỉ để hiển thị: server vẫn kiểm quyền
trên mọi endpoint. `state/classroom.ts` đã gỡ khỏi workspace ở V1 Option B.

### `backend/tests/test_owner_scope_resolution.py`
Khóa quyết định **Option B** (18 endpoint Classroom/Live Session trả `404`, `0` rò rỉ
OpenAPI, CLI đã gỡ trả `exit 2`), vết end-to-end Step Editor (`(α)->(P)`, `AB->SB`,
`(MNP)->(Q)`, `422`, `409`, khôi phục `latest_client_seq` sau restart) và kiểm chứng
PostgreSQL `20` bảng + bảo toàn dữ liệu bảng lịch sử (`@pytest.mark.postgres`).

### `components/TopNav.tsx`
Điều hướng MỨC ỨNG DỤNG, chỉ có sau đăng nhập — **một hàng ngang trong
`.nav-bar`**, hai export vì thanh trên có hai đầu: `TopNav` (tên sản phẩm + mục
theo vai) ở trái, `TopNavAccount` (tài khoản + đăng xuất) ở cuối `.nav-links`
phải; giữa hai cái là hàng hành động của trang, do `App` sở hữu. `itemsForRole()`
export ra để test được danh sách theo vai mà không cần SSR (zustand trả trạng
thái đầu cho server snapshot). Mục dùng lại `.nav-link` (link chữ + gạch chân
khi đang xem, M9-UX5); `.topnav-link` chỉ thêm biểu tượng.

⛔ **Thay `components/AppSidebar.tsx` (đã xoá).** Cột trái 216px ấy phải tự tắt
(`width: 0`, luật `is-canvas-first`) ở mọi bài hình học — tức mọi bài — và ngăn
kéo gọi nó về chỉ được cấp luật phủ đè dưới 900px, nên trên desktop chip «Menu»
mở ra một cột thường trực bóp sân khấu, không nền mờ, không bấm-ra-ngoài. Hàng
ngang bỏ cả ba trạng thái (mở · thu 56px · ngăn kéo) nên không còn gì để lệch,
và «đường ra của xưởng 3D» thành mặc định thay vì một chip phải nhớ truyền. Gỡ
theo: `sidebarCollapsed`/`sidebarDrawerOpen` + 3 action trong `state/store.ts`,
khối `.app-nav*`/`.nav-drawer-btn` trong `global.css`, prop `onMoMenu` của
`Scene3DExplorer`. Về lại `DESIGN_BRIEF §2` ("thanh điều hướng trên cùng").

### `components/AuthGate.tsx`
Hộp thoại đăng nhập/đăng ký, hai chế độ đổi tại chỗ. Ô "mã giáo viên" hiện ra khi
chọn vai giáo viên — nó KHÔNG phải cơ chế bảo mật (giấu nút không ngăn được ai);
`resolve_signup_role` trên máy chủ mới là bên quyết.

### `components/ClassesView.tsx` · `AssignmentsView.tsx` · `ObserveView.tsx`
Một component cho cả hai vai ở lớp/bài (cùng khái niệm, hai phía). `ObserveView`
hỏi lại `/observe` mỗi 5 giây — repo chưa có websocket/SSE và một bảng đổi vài
giây một lần không đáng dựng hạ tầng truyền tin thời gian thực (`§22`). Nó dọn
interval khi đổi lớp; không dọn thì mỗi lần đổi lại thêm một vòng hỏi.

### `components/PracticeReporter.tsx`
Component KHÔNG VẼ GÌ. Chuyển state engine thành bằng chứng thực hành: `cursor`/
`stepCount` đọc qua hợp đồng `timeline` (engine sở hữu), cờ Khám phá/Thử thách
đọc từ store trình bày. Đọc màn hình thay vì đọc hợp đồng chính là lỗi §38.6.
Gửi khi CHỮ KÝ state đổi, chặn nhịp 1500ms — `§22` cấm phát telemetry mỗi khung
hình. Không có bài đang làm ⇒ không gửi gì (tự luyện không đẻ telemetry).

### `components/AssignDialog.tsx`
"Giao cho lớp" — từ mô phỏng ĐANG MỞ tới bài thực hành. Giao từ trong mô phỏng
chứ không từ một trang riêng: giáo viên phải XEM được thứ mình giao, và một
danh sách tên tách quyết định khỏi thứ nó nói về. Gửi envelope của phiên; máy
chủ vẫn kiểm lại qua `SimSpec.validate` vì client không phải nơi luật sống.

### `frontend/scripts/spot-check-demo.mjs` · offline (cần `npm run dev`)

SMOKE trình duyệt cho **tập demo khoá luận** (4 cảnh: `n1`, `n2` từ
`name-contract-probe` + `t3`, `t4` từ `translation-probe`). Ba phép kiểm mỗi
cảnh: nạp envelope qua `store.loadEnvelope` → xưởng 3D dựng được với canvas
WebGL và KHÔNG rơi vào bản dự phòng · ô đọc bước hiện số bước + lời kể · 0 lỗi
console. Ghi `docs/evaluation/geometry/DEMO_SPOT_CHECK.json`.

Có **dấu vân tay trang** trước mọi phép khẳng định (`ARCHITECTURE_MAP §8` #14),
và đã **tiêm lỗi giả** để chứng minh đỏ được: đổi `.geo3d-xuong` thành một lớp
không tồn tại ⇒ 8/12.

⚠️ Phép kiểm bước từng **nói dối**: bản đầu bấm `.geo3d-thanh-nut button` rồi
tự gọi là "tua bước", nhưng đó là thanh CHIP (Xem đề / Thành phần) — `tien=false`
ở cả bốn ca mà phép kiểm vẫn XANH vì nó chỉ đếm nút. Nay nó đọc `.geo3d-buoc-so`
+ `.geo3d-buoc-loi`, và số bước khớp CHÍNH XÁC bộ replay Python (6/7/10/9) —
một phép đối chiếu chéo thật giữa hai bộ đo độc lập.

Đây là SMOKE cho tập demo, **không** phải bản chứng nhận đầy đủ (`certify-*.mjs`).

### `frontend/scripts/spot-check-translation.mjs` · offline (cần `npm run dev`)

Spot check §21 của `FRESH_TRANSLATION_COMPOSITION_PROBE` — hai cảnh ưu tiên:
tịnh tiến DÂY CHUYỀN (`t3`) và tịnh tiến → đo (`t4`). 8/8, 0 lỗi console. Cây
thành phần hiện cả vectơ trung gian (`vec_AD`) lẫn điểm chiếu, tức xuất xứ của
một điểm tịnh tiến đi tới được mặt học sinh.

### `backend/tests/geometry/test_curved_scalar_axis_scale.py` · offline

Authority parity **POINT_MODE ↔ SCALAR_MODE** cho khối cong. Thêm 2026-09-07
(`CURVED_SCALAR_AXIS_SCALE_REPAIR`).

Hỏi một câu và chỉ một câu: *"cùng bán kính, chiều cao, trục và mặt phẳng cắt
thì hai cách khai có cho cùng verdict, cùng elip, cùng diện tích không"*. 4 ca
parity · 8 ca biên (kể cả **vừa CHẠM đáy** — đẳng thức phải được NHẬN — và
**chiều cao VÔ TỈ**) · bất biến tỉ lệ · 5 phép tiêm.

⚠️ `test_02` neo ca chuẩn vào **oracle độc lập** (`tâm (0,0,10)` · `b² = 16` ·
`a² = 80` · `16π√5`): parity mà cả hai nhánh cùng SAI thì vô nghĩa.

⚠️ `test_06` khoá bất biến DỄ MẤT NHẤT: `h² = 300` (`h` vô tỉ) vẫn cắt được.
Nó là lý do bản vá **không** dùng `_ti_le_doc_truc`.

### backend/scripts/register_oblique_ellipse_final_rerun.py (retired in Hybrid cutover) · offline

Tiền kiểm GOLD + tiền kiểm BỘ CHẤM + đăng ký cho
`OBLIQUE_ELLIPSE_E2E_ONE_FINAL_RERUN`. Xuất `tien_kiem_gold` ·
`tien_kiem_scorer` · `dang_ky`. Thêm 2026-09-07.

Là **CỔNG**: `main()` thoát khác 0 nếu một trong hai tiền kiểm chưa đạt.

⚠️ **Tiền kiểm BỘ CHẤM là phần đáng đọc.** Nó chạy scorer trên bảy fixture
tổng hợp TRƯỚC provider, và nó tồn tại vì lượt trước đã chấm FAIL cho một
chương trình dựng mặt phẳng đúng từng hệ số — bộ đo tụt lại sau hệ đúng một
wave. Một tiền kiểm bộ chấm rẻ hơn một lượt quota.

### `backend/scripts/score_oblique_ellipse_final_rerun.py` · offline

Chấm §10/§11 của lượt cuối và so với hai raw candidate lịch sử (neo bằng BĂM,
không bằng trí nhớ). Ghi `SCORING.json` cạnh artifact bất biến.

⚠️ Hai chỗ dễ sai, đã trả giá và ghi lại: `EXACT_ANSWER` phải đọc từ **HAI**
nguồn (`Radical` trong final memory · chuỗi hiển thị trong trace) vì mỗi nguồn
chỉ có một nửa; và `cham_analyze` phải nhận `nguon="RAW_ANALYZE"`, thiếu nó nó
trả `NOT_CAPTURED` cho mọi chiều fact — đúng hợp đồng của nó, sai với thực tế.

### backend/scripts/adjudicate_radius_slot_affordance.py (retired in Hybrid cutover) · offline

Phân xử tất định cho `CURVED_RADIUS_SLOT_AFFORDANCE_ADJUDICATION`, 0 lượt gọi.
Xuất `ma_tran` · `menh_de` · `minimal_delta` · `replay` · `chan_doan`. Ghi
`ADJUDICATION.json` + `minimal_delta.json`. Thêm 2026-09-07.

Mọi ô đo bằng máy: ma trận hợp đồng chạy **qua validator thật** (2⁴ tổ hợp mỗi
họ), bốn mệnh đề tra **trên chuỗi thẻ thật**, hai raw candidate đọc **nguyên
byte** từ artifact bất biến.

⚠️ Hợp đồng để replay dựng lại từ raw `analyze` của **lượt chạy thật**, KHÔNG
dùng `REQUEST_CONTRACT_GOLD`: witness live là `dien_tich_e`, gold là
`dien_tich_E`, và chấm bằng gold trả `requested_operation_uncovered` cho một
chương trình hoàn toàn đúng. Cùng bài học đã ghi ở
`replay_plane_from_equation.py`.

### backend/scripts/register_oblique_ellipse_after_axis_scale.py (retired in Hybrid cutover) · offline

Tiền kiểm §4 + đăng ký cho `OBLIQUE_ELLIPSE_E2E_AFTER_AXIS_SCALE_REPAIR`. Xuất
`tien_kiem` · `dang_ky`. Thêm 2026-09-07.

Nó là **CỔNG**, không phải một bản ghi: `main()` thoát khác 0 khi bất kỳ ô nào
của §4 chưa đạt, nên không ai rút được ca lúc tiền kiểm còn đỏ. Scalar mode đi
đường TRUNG THỰC (`h = measure(distance, O, O′)`) — chiều cao do chương trình
TÍNH nên grounding bỏ qua đúng luật; khai thẳng `h = 20` ghim về một fact TOẠ
ĐỘ thì bị từ chối, và đó là ca đối chứng cạnh nó.

⚠️ Runner đọc **ba** khoá của `ngan_sach` mà một đăng ký viết tay dễ quên —
`logical_application_call_limit`, `token_reservation_per_call`,
`token_ceiling_observed`. Thiếu một cái là runner chết ở khâu dựng manifest
(trước provider, nên không tốn quota — nhưng vẫn là một lượt chạy hỏng).

### `backend/scripts/rescore_oblique_ellipse_after_axis_scale.py` · offline

Chấm LẠI artifact bất biến của lượt live, 0 lượt gọi. Ghi `SCORING.json` cạnh
artifact, kèm `sha256` nguồn để đọc ngược được.

Vì sao cần: bộ chấm của lượt chạy **tụt lại sau hệ đúng một wave** — nó chỉ
biết `construct_plane` qua ba điểm nên chấm FAIL cho một chương trình dựng mặt
phẳng đúng bằng `construct_plane_from_equation`. Artifact lượt chạy **giữ
nguyên từng byte**; đây là khuôn đính chính chuẩn của kho: không sửa số cũ, ghi
số đúng sang file mới và nối bằng băm.

### `backend/scripts/register_oblique_ellipse_e2e_rerun.py` · offline

Đăng ký `OBLIQUE_ELLIPSE_FRESH_E2E_RERUN` **trước** kết quả, và ghi phán quyết
tiền kiểm §4. Xuất `dang_ky` · `preflight`. Thêm 2026-09-07.

Ghi `registration.json` + `PREFLIGHT.json`, **không** ghi `manifest` — lượt ấy
dừng trước provider nên không có lượt chạy nào để ghi. Từ chối ghi đè artifact
đã tồn tại (lệ chung của bộ đo hình học).

`preflight()` dựng HAI hình trụ **bằng nhau về hình** rồi so kết quả phép giao
elip — đó là toàn bộ bằng chứng của blocker
`CURVED_SCALAR_AXIS_SCALE_IN_ELLIPSE_CAP_CHECK`, và nó chạy tất định, 0 lượt
gọi.

### `backend/scripts/gold_oblique_ellipse_fresh.py` · offline

Đề + oracle + gold cho `OBLIQUE_ELLIPSE_FRESH_END_TO_END_CONFIRMATION` — trụ
`r=4 · h=20`, mặt phẳng `(α): 2x − z + 10 = 0`, `S = 16√5π`.

Khác hai đề elip/nón trước ở một điểm có chủ đích: cho **toạ độ tường minh** và
cho mặt phẳng bằng **phương trình**. IR không có `plane_from_equation`, nên
đường duy nhất là ba điểm thoả phương trình + `construct_plane`.

⚠️ ~~Đề này **chưa từng đi tới model**: `co_duong_thuc_thi` chặn nó ở tầng
`scope`.~~ **Cổng đã sửa 2026-09-07** (`_MANH_MOI_NGHIA_VU` + 4 nghĩa vụ đại
lượng), đề đã chạy live: đi qua `scope` → `analyze` (PASS toàn bộ) → 3 lượt
sinh, **chưa tới `served`**. Cả ba ứng viên đúng mọi chiều trừ mặt phẳng —
`BLOCKER = PLANE_FROM_EQUATION_REPRESENTATION`. Gold vẫn `served` với `16π√5`:
hệ diễn đạt được **qua đường gold**, nhưng đường ấy đòi gắn `source_fact_id`
vào toạ độ đề không nêu. Xem
`docs/evaluation/reports/SCOPE_GATE_QUANTITY_OBLIGATION_CLUE_REPAIR_AND_ELLIPSE_CONFIRMATION.md`.

### `backend/scripts/score_oblique_ellipse_fresh.py` · offline

⚠️ **Bộ chấm phải theo KỊP hệ, và nó đã từng tụt lại.** Bản trước chỉ
biết `construct_plane` qua ba điểm, nên lượt live đầu tiên mà mô hình
tự chọn `construct_plane_from_equation` bị chấm
`PLANE_CONSTRUCTION_CORRECT = FAIL` cho một chương trình **đúng từng hệ
số** (2026-09-07). Nay nó nhận CẢ HAI lối, so hệ số theo **tỉ lệ chính
xác** (không so chữ), và tách `DIRECT_RADIUS_USED` / `RIM_POINT_USED` /
`AXIS_TWO_POINTS` / `RIM_POINT_GROUNDED` — bốn ô ấy là thứ phân loại
được *lựa chọn* của mô hình khỏi *sự bắt buộc* của hệ. Khoá bởi
`tests/geometry/test_scorer_plane_from_equation.py`.

Bộ chấm của wave elip, cắm vào runner qua `registration.scorer_module`. Xuất
`cham_analyze` và `cham_synthesis` — mười chiều của §8, gồm
`PLANE_POINTS_ON_EQUATION` chấm **bằng số học** trên toạ độ mô hình khai chứ
không bằng chữ.

Module RIÊNG chứ không nới hai bộ chấm mặc định của `run_curved_end_to_end`:
chúng hỏi những chiều của **bài nón**, và nới chúng để nhận thêm bài elip là
dựng một bộ chấm biết hai bài — bộ thứ ba sẽ nới lần nữa.

### `backend/scripts/gold_curved_end_to_end.py` · offline

Đề + oracle + gold cho `CURVED_END_TO_END_FRESH_CONFIRMATION` — nón `R=12`,
`h=18`, thiết diện tròn qua điểm chia `1/3` trục, `r(c) = 4`.

Đề buộc dùng **cả năm** mảnh mà ba wave gần đây dựng lên, mỗi mảnh đúng một
lần: ô `radius` của `construct_curved_solid` · `divide_segment` với `t` quy từ
`m:n` · xuất xứ gốc toạ độ · `plane_perpendicular_to_line` ·
`intersect_plane_curved → circle3 → measure(radius)`. Một mảnh hỏng là cả bài
hỏng, và chỗ hỏng chỉ đúng một chỗ.

### backend/scripts/run_curved_end_to_end.py (retired in Hybrid cutover) · **live** (tiêu quota)

⚠️ **Gold module và scorer module CHỌN ĐƯỢC theo đăng ký** (2026-09-07):
`registration.gold_module` + `registration.scorer_module`, cùng khuôn
`corpus_module` của runner A/B. Lý do: `PROBLEM_HASH`/`ORACLE_HASH`/`GOLD_HASH`
của module cũ đã nằm trong artifact **bất biến** của lượt trước, nên một wave
sau **không** được sửa module ấy. Thiếu `scorer_module` thì rơi về hai bộ chấm
mặc định trong chính file này (chúng hỏi những chiều của bài NÓN).

Runner xác nhận end-to-end. **Khác mọi runner A/B**: gọi thẳng
`pipeline.run_pipeline` — đúng điểm vào sản phẩm, nên có `analyze` thật và
vòng sửa thật (≤3). KHÔNG qua HTTP (không có cache để kết quả cũ lẻn về).

Ba thứ nó sở hữu: **từ chối chạy** nếu `grammar_card("hinh_hoc")` đã trôi khỏi
`card_C_sha256` trong đăng ký (phép đo khi ấy không còn nói về Card C) · giữ
`raw_theo_tang` **gồm cả raw của `semantic_analyze`** — observer của sản phẩm
chỉ phát *số đếm* fact, nên không giữ ở đây thì tầng analyze **không chấm
được** · cưỡng chế trần bằng `ApiBudget(max_logical_calls=…)` ở biên thật.

⚠️ `cham_analyze` trả **`NOT_CAPTURED`** (không phải `FAIL`) khi nguồn hợp đồng
không mang nội dung fact. Bản đầu trả `FAIL` — chấm trượt một tầng nó không
quan sát được; xem `CURVED_END_TO_END_FRESH_CONFIRMATION §6a`.

### `backend/scripts/score_curved_end_to_end.py` · offline

Chấm lại artifact bất biến, 0 lượt gọi → `SCORING.json`. Phân biệt **ba** giá
trị: `PASS/FAIL` (có dữ liệu) · `NOT_CAPTURED` (bộ đo không giữ) · `NOT_REACHED`
(tầng chưa chạy). Đọc đáp số từ `Fraction(a, b)` trong `final_memory` chứ không
từ chuỗi đã format — bộ đo không so bằng một số đã làm tròn ở đâu đó.

### backend/scripts/run_ratio_affordance_ab.py (retired in Hybrid cutover) · **live** (tiêu quota)

Runner A/B ghép cặp, **một** synthesis mỗi arm, `ANALYZE = 0` · `REPAIR = 0`
(one-shot là cấu hình của runner: hạ `MAX_SEMANTIC_PROGRAM_ATTEMPTS` **trong
tiến trình**, hằng số sản phẩm không đổi).

Ba thứ đọc từ `registration.json`, **đăng ký thắng** cờ dòng lệnh và thắng mặc
định: `arm_labels` (nhãn arm — `A0`/`C`, `P0`/`P1`… tránh nhầm với PRODUCT
VARIANT) · `corpus_module` (qua `_nap_corpus`, hoặc `--corpus`) · lịch chạy
(`lich_chay` đánh số theo corpus ĐẦY ĐỦ, nên khi chạy tập con nó không còn là
thứ tự thật).

⚠️ **`bat_bien_do_dai` + `bat_bien_chia_doan` phải gắn ĐỦ HAI**, đúng thứ tự
`analyze_contract`. Bản trước chỉ gắn cái sau, nên cổng `segment_length` chưa
từng chạy trong hai wave A/B (`RUNNER_SOURCE_INVARIANT_UNDERBINDING`,
2026-09-07) — chương trình khai toạ độ đầu mút **trái độ dài đề cho** đi thẳng
tới `served`.

⚠️ `NganSach.physical` đếm số lần **`call_gemini` được gọi**, KHÔNG phải số
request HTTP (`call_gemini` retry bên trong). Manifest ghi nó dưới tên
`provider_invocations`; số thật ở khối `bo_dem` (xem `wave_counters.py`).

### `backend/scripts/wave_counters.py` · offline

`BoDemWave` — **ba** bộ đếm của một wave đo, mỗi cái một nghĩa:
`logical_application_calls` · `physical_api_attempts` · `candidate_attempts`
(+ `TU_API` / `TU_ARTIFACT` là hai nguồn ứng viên).

⚠️ **Hai trường đầu là `@property` DẪN XUẤT từ `app.ai.gemini.ApiBudget`**, cố
ý — `ApiBudget` đã tách sẵn `logical_calls` ↔ `http_requests` và là chỗ **duy
nhất** nhìn thấy vòng retry bên trong `call_gemini`. Nhờ dẫn xuất chứ không đếm
song song, một ứng viên **đọc từ artifact** không có đường nào làm tăng
`physical_api_attempts`. Đó là lỗ mà `REPAIR_PROBE_COUNTER_DECOMPOSITION` đính
chính (`PHYSICAL_ATTEMPTS = 2` cho một lượt chỉ phát **một** request).

Chỉ `candidate_attempts` đếm tay: `ApiBudget` ở tầng transport, không biết tới
khái niệm "ứng viên". Khoá: `tests/geometry/test_counter_decomposition.py`.

⚠️ **Tổng `candidate_attempts` LUÔN đi kèm `candidate_attempts_theo_tang`.** Một
wave end-to-end gọi model ở nhiều tầng: `analyze` trả một HỢP ĐỒNG,
`semantic_program` trả một CHƯƠNG TRÌNH. Đọc tổng một mình là đúng lớp hiểu
nhầm mà chính đính chính này đi sửa (`CURVED_END_TO_END_FRESH_CONFIRMATION §8`).

### `backend/scripts/gold_minimal_card_confirmation.py` · offline

Corpus **F1/F2** + hợp đồng cố định + gold cho
`MINIMAL_CARD_CONSOLIDATION_AND_FRESH_CONFIRMATION`. **Tái dùng** `_ca`/`_bam`
của `gold_ratio_ab` — không chép builder.

⚠️ **Vì sao module RIÊNG chứ không thêm ca vào `gold_ratio_ab.CORPUS`:** bốn
băm của module ấy (`CORPUS_HASH`, `CONTRACT_HASH`, `ORACLE_HASH`, `GOLD_HASH`)
đã nằm trong artifact **bất biến** của ba wave; thêm một ca là làm mọi băm đó
tính ra khác đi, tức phá danh tính các lượt đo đã đóng.

`f2` là ca **duy nhất** trong cả chuỗi wave có đáp số **hữu tỉ không nguyên**
(`28/3`) — nó ở đó để một phép làm tròn ẩn không đi qua được mà không ai thấy.

### `backend/scripts/score_minimal_card_confirmation.py` · offline

Chấm **ba chiều ĐỘC LẬP** rồi ghi `SCORING.json`, 0 lượt gọi. Provenance đọc từ
**raw candidate** nên độc lập với tầng hỏng phía sau. Tách `RATIO_CORRECT`
(tiêu chí đăng ký: phải là `Fraction`) khỏi `RATIO_ARITHMETIC_CORRECT` (số học
đúng dù viết qua tham chiếu gián tiếp) — ghi cả hai để người đọc sau không
phải đoán. `semantic_program` **thuộc** tập `NOT_REACHED`.

### `backend/scripts/translation_probe_cases.py` · offline

Bốn đề probe tịnh tiến + lời giải chuẩn tắc + guard nhiễm chéo (nguồn gồm cả
V1, V2, hạt giống, k=3 và bộ đề đọc thẳng từ mã).

Mỗi ca ghi `translation_required = False` và `duong_vong` — chính tổ hợp
`divide_segment(R, midpoint(P,S), 2)` thay thế được `translate`. Chỉ thị đòi
≥3/4 ca BẮT BUỘC; không ca nào đạt, và đó là sự thật chứ không phải thiếu sót
của bộ đề. Xem đính chính ở `STATUS_LEDGER`.

### backend/scripts/run_translation_probe.py (retired in Hybrid cutover) · **live** (tiêu quota)

Runner probe. Ba thứ nó sở hữu: §10 chấm lượt ĐẦU **độc lập** với việc pipeline
có sửa tiếp không (sửa không được che việc mô hình có tự tìm ra `translate`);
§12/§14/§15 đếm riêng `translate`, `arith(point,vector)` tái xuất, vectơ→tịnh
tiến, và điểm tịnh tiến có được dùng TIẾP; §19 quét AST mã sản phẩm tìm nhánh
theo dạng bài (`prism`/`parallelogram`/…) — phải bằng 0.

⚠️ `_dang_tinh_tien` từng VỠ khi `translate.vector` là một biểu thức lồng —
đúng thứ kiến trúc cấm, tức bộ đo chết ngay trên một quan sát có nghĩa. Nay
đếm riêng `vector_operand_nested`.

### `frontend/scripts/spot-check-baseline-v2.mjs` · offline (cần `npm run dev`)

Spot check §19 của **CLEAN_BASELINE_V2** — cùng khuôn bản V1, đọc
`clean-baseline-v2/spot-envelopes.json`. Hai cảnh chọn theo §19: thiết diện/độ
sâu cao (`v2_04`) và căn thức/nhiều năng lực (`v2_06`), **không** phải hai ca
đúng đầu tiên — lấy hai ca đầu là hỏi câu nhẹ nhất trong khi §19 muốn hỏi câu
nặng nhất. Chọn bằng `build_baseline_spot_envelopes.py --chon <case_id>…`.
8/8, 0 lỗi console.

### `backend/scripts/clean_baseline_v2_cases.py` · offline

Sáu đề V2 + lời giải chuẩn tắc + guard nhiễm chéo. Nguồn đối chiếu gồm **cả**
`clean-baseline-v1` và bộ đề V1 đọc thẳng từ mã (nó nằm trong `.py`, không
trong artifact — quét thư mục một mình sẽ bỏ sót). Guard so CHỮ KÝ CẤU HÌNH
(khối + bộ số + mệnh đề hỏi), chứng minh bằng `--tiem-de-cu`.

### backend/scripts/run_stability_k3.py (retired in Hybrid cutover) · **live** (tiêu quota)

Đo **khả năng lặp lại trên CÙNG MỘT đầu vào**: R1 đọc từ hạt giống, R2/R3 gọi
mới, 12 lượt, 0 analyze, 0 sửa.

Gọi **thẳng** `call_gemini` với payload dựng từ artifact, KHÔNG qua
`stage_semantic_program` — hàm ấy tự dựng prompt (đầu vào phụ thuộc mã hiện
tại) và tự chạy vòng sửa (một lượt hỏng kéo theo lượt hai). Đây là cách duy
nhất giữ *"chính xác cùng một đầu vào"* thành khẳng định kiểm được.

**Cổng tiền-gửi**: băm payload, so với hash của R1, lệch thì dừng ca đó —
KHÔNG "chuẩn hoá thêm" để ép khớp, vì đó là sửa phép đo cho vừa kết quả. Số
hiệu repeat/nonce/timestamp không bao giờ đi vào payload.

`_do_sau` đo độ sâu phụ thuộc trên CHƯƠNG TRÌNH, không trên đề: hai chương
trình cùng đúng có thể khác độ sâu, và khác biệt ấy chính là tổ hợp thay thế.
`_hinh_dang` đếm riêng `arith` đặt trong `construct_point` — khuôn hỏng chi
phối, xem `stability-k3/STABILITY_K3_REPORT.md §2`.

### backend/scripts/capture_stability_seed.py (retired in Hybrid cutover) · **live** (tiêu quota)

Sở hữu câu hỏi *"artifact có ĐỦ để chạy lại không"* — thứ `probe.json` của V2
không trả lời được và vì thế wave đo độ ổn định phải dừng trước API.

Chụp **payload chuẩn tắc** mà mô hình thật sự nhận —
`{system_prompt, user_text, response_schema, temperature}`, trừ `api_key` (bí
mật) và `image` (luôn `None` trên đường hình học) — kèm hash băm với
`sort_keys=True`, để hai lượt chỉ khác thứ tự khoá không bị báo là khác nhau.

`tu_kiem()` kiểm HAI chiều, 0 provider: **tự chứa** (payload trong artifact
băm ra đúng hash đã ghi) và **dựng lại** (ghép từ đề + hợp đồng + thẻ ra đúng
hash ấy). Chiều một chứng minh artifact đứng vững khi mã đã refactor; chiều
hai chứng minh mã hiện tại thật sự tái tạo được. Một chiều là không đủ.

Trần **một** lượt tổng hợp mỗi ca, cưỡng chế ở biên gọi nên lượt thứ hai tiêu
0 token. `repeat_1` được chấm ĐỘC LẬP với `stage_semantic_program`: chặn lượt
hai khiến hàm ấy trả `None` cả cho chương trình mà lượt đầu đã viết đúng, mà
quan sát của wave là *lượt đầu*.

### backend/scripts/run_clean_baseline_v2.py (retired in Hybrid cutover) · **live** (tiêu quota)

Runner V2. Khác bản V1 ở ba chỗ có chủ đích: token tách theo TẦNG
(`usage_report()` khoá theo stage, nên analyze / tổng hợp đầu / sửa đếm
riêng); tiền kiểm đòi thẻ hình học **có** `construct_point` — đúng lỗi đã giết
V1; và `_dang_rang_buoc` đọc dạng ràng buộc trên chương trình **THÔ**, vì bản
đã chuẩn hoá không còn nói được mô hình đã chọn gì.

### `frontend/scripts/spot-check-baseline.mjs` · offline (cần `npm run dev`)

Spot check §19 của **CLEAN_BASELINE_V1** — cùng khuôn `spot-check-matrix.mjs`,
khác đúng hai thứ: đọc `clean-baseline-v1/spot-envelopes.json`, và envelope
của nó **không bị bộ đo vá** (cổng vận chuyển đã đóng ở wave trước, nên
`compile_semantic_program_to_envelope` ra JSON sạch).

⚠️ Nó phơi ra một lỗi mà JSON không phơi được. Lượt đầu ĐỎ 6/8 với **0 lỗi
console**: envelope hợp lệ, `loadEnvelope` trả `ok`, mà xưởng 3D không hiện.
Nguyên nhân ở bộ dựng envelope phía backend —
`compile_semantic_program_to_envelope` một mình cho ra bản **2D**
(`domain: "generic"`, không `scene3d`); người đổ cảnh 3D là
`pipeline._dung_scene3d`. Một bài hình học đi thiếu bước ấy vẫn "chạy", chỉ là
học sinh mở ra thấy bảng khung 2D. Xem backend/scripts/build_baseline_spot_envelopes.py (HISTORICAL_REMOVED in Hybrid cutover).

### `frontend/scripts/spot-check-matrix.mjs` · offline (cần `npm run dev`)

Spot check §19 của GENERALIZATION MATRIX: ba cảnh **do AI sinh** dựng trong
Chrome thật — WebGL, chọn vật trong cây hình, tua bước, 0 lỗi console. Matrix
đã chứng minh chương trình chạy và `build_scene3d` ra JSON hợp lệ; đây là câu
JSON không trả lời được — *nó có dựng lên màn hình không*.

Nạp qua `useAppStore.loadEnvelope` — ĐÚNG cửa mà Thư viện và bài giáo viên giao
đều đi qua (`validateConfig` → `init`). Cửa sau là chèn thẳng `active` vào
store, và script này KHÔNG làm thế.

⚠️ Envelope đọc từ `spot-envelopes.json` đã được **bộ đo** làm sạch
(`Vec3`/`Fraction`/`Radical` → chuỗi). Đó là vá của bộ đo, KHÔNG phải bản sửa:
bug thật nằm ở `visual_adapter` đặt thẳng giá trị bộ nhớ vào `value_box.value`,
khiến envelope hình học có binding không `json.dumps` được — xem
`backend/scripts/build_matrix_spot_envelopes.py` (hàm `_sach`).

### backend/scripts/run_generalization_matrix.py (retired in Hybrid cutover) · ⚠️ TIÊU QUOTA (trần 20 lượt)

Chạy 10 đề chưa từng thấy trên RUNTIME ĐÓNG BĂNG, không sửa gì giữa các đề. Đề
+ oracle ở `generalization_matrix_cases.py` (oracle **không bao giờ** gửi cho
mô hình). Chấm bằng oracle TÍNH TAY chứ không bằng `GEOMETRY_CHECKERS`: cổng
chấm tính lại từ CÙNG một kernel đã tính ra đáp số, nên dùng nó là hỏi engine
tự chấm mình. Vì mô hình tự chọn hệ trục, mỗi đề ghim thang bằng số cụ thể.

Bạn đôi: `reanalyze_matrix_offline.py` chạy lại chương trình ĐÃ SINH với 0
token để tách **lỗi của bộ đo** khỏi lỗi của hệ, ghi vào cột riêng
(`offline_class`) — không đè kết quả live. `build_matrix_spot_envelopes.py`
ghép envelope đúng như sản phẩm ghép (adapter + `pipeline._dung_scene3d`, hai
bước tách rời vì `route` không được import `scene3d`).

### `frontend/scripts/accept-product-scope.mjs` · offline (cần dev + uvicorn)

Nghiệm thu **dọn phạm vi sản phẩm** (cập nhật theo **Option B**): đi qua `/`, `/app`
và `/simulation/chop-mat-cau-ngoai-tiep` bằng Playwright ở ba bề rộng
(`1920x1080`, `1366x768`, `390x844`), kiểm tra `/api/health` (`ok === true`), xác
nhận `/api/classes` và `/api/assignments` trả `404` (`{"detail":"Not Found"}`), quét
**TEXT ĐÃ RENDER** tìm `0` nhãn miền/cụm quảng bá Tin học và `0` điều khiển UI Lớp
học, đồng thời ghi JSON có `provenance` vào đường dẫn `--out` (mặc định ở thư mục
tạm hệ thống để không chạm artifact lịch sử).

### `frontend/scripts/accept-landing-cutover-and-admin.mjs` · Playwright E2E (dev + uvicorn thực)

Runner nghiệm thu tích hợp không chứa secret (nhận thông tin kiểm thử qua biến môi trường `E2E_*`): xác minh Landing chính thức tại `/about`, tự động loại bỏ query preview cũ (`?preview=landing-v14`, `/gioi-thieu?preview=v1.4`), hover/focus/reduced-motion/parallax/mobile drawer, ma trận responsive 7 viewport (`1920×1080` → `320×700`), luồng Guest/Login/Forgot/Student/Logout giữ `/app`, chặn đăng ký công khai `role=admin` (`403`), và đăng nhập Admin thực tế qua cả username `admin` lẫn email trên cùng một tài khoản tới `/admin` kèm RBAC backend (`401`/`403`/`200`).

⚠️ **So khớp KHÔNG phân biệt hoa–thường** vì CSS `text-transform: uppercase` biến
chữ hiển thị; guard vắng-mặt luôn đi kèm khẳng định có-mặt của Hình học / Xưởng 3D.

### `backend/scripts/seed_demo_accounts.py`

Clean 3-account demo SQLite seeder (1 Admin, 1 Teacher, 1 Student) with zero hardcoded credentials; writes generated credentials receipt only to an explicit local path outside Git when `--receipt-out` is passed, and fails closed (`RETAINED_CLASSROOM_DATA_PRESENT`) before mutating `users` if retained legacy Classroom tables contain live rows. Also persists `UserAccountMeta`, `AdminSystemSetting`, `AdminAuditLogEntry`, and `AdminAnalysisTelemetry` in `backend/app/persistence/classroom_models.py`.

### `backend/scripts/manage_admin.py`

Controlled, idempotent Admin credential inspection (`--check`) and rotation/bootstrap (`--apply`, optional `--create-if-missing`, `--database-url`) CLI with zero hardcoded passwords and zero automatic startup execution. Reads `ADMIN_PASSWORD` / `ADMIN_EMAIL` from environment or interactive `getpass`, preserves existing `users.id` and non-admin rows, revokes stale Admin sessions on password rotation, and never outputs raw passwords or hashes. Paired with `backend/app/accounts/service.py` (`configured_admin_username`, `resolve_admin_user`, `upsert_or_rotate_admin_credentials`) supporting unified Admin login via `ADMIN_USERNAME` (default `admin`) or Admin email on the same `users` row. Locked by `backend/tests/test_auth_api.py`.

### `backend/alembic/migration_preflight.py` · `backend/alembic/env.py` · `backend/alembic/versions/f8a2c41d9e05_remove_classroom_and_live_session_tables.py`

Startup and online Alembic migration safety guard (`evaluate_migration_safety`, `scan_revision_ast`, `BLOCK_EXIT_CODE = 23`): blocks destructive DDL/DML (`drop_table`, `drop_column`, raw `DROP`/`TRUNCATE`/`DELETE`) and unstamped populated DBs (`UNSTAMPED_EXISTING_DATABASE`), enforced in `backend/Dockerfile` (`ENV ALGOSIM_STARTUP_MODE=1`, `CMD python alembic/migration_preflight.py --startup && alembic upgrade head ...`) and `env.py::_run_online_preflight`. Revision `f8a2c41d9e05` non-destructively preserves any retained legacy Classroom tables/rows while `env.py::_include_name` keeps `alembic check` clean on both legacy-retained and fresh databases. Locked by `backend/tests/test_database_safety_closure.py` and `backend/tests/test_migration_drift.py`.

### `frontend/scripts/accept-live-classroom.mjs` · `CLASSROOM_FEATURE_RETIRED`
Entrypoint nghiệm thu Live Classroom đã gỡ vĩnh viễn theo **Option B** (V1 không có
Classroom / Live Session trên HTTP và UI): fail-closed với mã thoát `2`
(`CLASSROOM_FEATURE_RETIRED`, hỗ trợ `--json` và `--help` thoát `0`), không chạm
database hay `docs/evaluation/`. Artifact lịch sử `docs/evaluation/geometry/live-classroom-acceptance.json`
giữ nguyên đóng băng chỉ để tham chiếu lịch sử. (`HISTORICAL_REMOVED`: ba lát lớp học
trực tiếp, `classroom_router.py`, `session_router.py`).

### `backend/scripts/seed_classroom_fixture.py`
Retired Classroom fixture entrypoint (`CLASSROOM_FEATURE_RETIRED`, exits `2`; `--help` exits `0`). Preserves clean CLI imports without removed `Classroom`/`Assignment`/`ClassMembership` ORM symbols and directs operators to `backend/scripts/seed_demo_accounts.py`. Locked by `backend/tests/test_database_safety_closure.py`.

### `frontend/scripts/evidence.mjs`
W0 — XUẤT XỨ CỦA BẰNG CHỨNG. `provenance(tool, env)` gắn `head` (git SHA) +
`dirty` (cây có thay đổi chưa commit) + môi trường vào MỌI artifact sinh ra;
`assertFresh(path)` là cổng đọc lại — artifact sinh từ commit khác bị xếp
**STALE_EVIDENCE** và không được chống lưng cho trạng thái DONE.

Vì sao cần: trước đó artifact chỉ có `when` (một dấu thời gian), nên nó có thể
sinh từ một commit khác hẳn commit đang xét mà vẫn trông "mới". Ba artifact
chính (`m19/after.json`, `m18/classroom-acceptance.json`,
`m17/w4b4a-experience/probe.json`) đều KHÔNG có dấu HEAD lúc kiểm.

Từng gắn vào ba script thời Tin học (`audit-composition`, `accept-classroom-m18`, `accept-experience-w4b4c` — đã gỡ
ở `repo-cleanup`); nay mọi bộ đo trình duyệt hình học gắn qua `evidence.mjs`.

---

## Miền HÌNH HỌC KHÔNG GIAN (2026-08-24 → nay)

> Đổi đề tài: `STATUS_LEDGER §0-2026-08-24`. Kế hoạch giai đoạn chuyển đề (`GEOMETRY_ROADMAP`, `MIGRATION_PLAN`,
> `CURRENT_SYSTEM_MAPPING`, `GEOMETRY_ARCHITECTURE_GAP_REPORT`) đã thực thi và gỡ ở run `docs-cleanup` (git history);
> phần ngoài phạm vi còn hiệu lực chép sang `STATUS_LEDGER §0-2026-08-24`.

### `backend/app/simulation/geometry/` — nhân hình học · offline · **0 API call**

Bốn tầng, phụ thuộc MỘT CHIỀU: `exact` → `predicates` → `kernel` → `measure`,
cộng `section` ở trên cùng.

**QUYẾT ĐỊNH NỀN: số học `Fraction` CHÍNH XÁC, KHÔNG epsilon.** Đề hình học THPT
cho toạ độ hữu tỉ, và đại số tuyến tính trên ℚ ở lại trong ℚ — giao tuyến, hình
chiếu, thiết diện, thể tích đều hữu tỉ. Vô tỉ chỉ ở độ dài/góc, nhốt trong
`measure` bằng cách giữ **bình phương** (`d²`, `cos²θ` đều hữu tỉ). Hệ quả: tầng
vị từ **không có một epsilon nào** — vuông góc ⇔ `u·v == 0`, song song ⇔
`u×v == 0`, đồng phẳng ⇔ `det == 0`. Claim nâng từ *"tất định"* lên **"chính
xác"**: tất định là chạy lại ra cùng kết quả, **kể cả cùng một kết quả sai**.

`predicates` **cố ý KHÔNG phụ thuộc `kernel`**: `postconditions` gọi vị từ để
kiểm chứng, và nếu vị từ dựa vào chỗ dựng thì oracle đang kiểm chính cái nó vừa
dựng ra.

`section` sở hữu thêm (2026-08-30) **so sánh hai thiết diện**:
`canonical_cycle` · `same_section_cycle` — dạng chuẩn bất biến với XOAY và với
ĐẢO HƯỚNG, vét cạn 2n ảnh của nhóm nhị diện rồi lấy dãy nhỏ nhất theo khoá
`Fraction`. Không float ở đường này (`test_dang_chuan_KHONG_dung_float` quét mã
nguồn). `[A,B,C,D] ≡ [B,C,D,A] ≡ [D,C,B,A]` nhưng `[A,C,B,D]` là tứ giác KHÁC.
Và **bốn mã suy biến tách rời** — `PLANE_DOES_NOT_CUT` (không điểm chung) ·
`PLANE_TOUCHES_VERTEX` · `PLANE_TOUCHES_EDGE` · `CONTAINED_INFINITE_INTERSECTION`
(mặt phẳng chứa trọn một mặt của khối — ca này CHƯA hỗ trợ, đã khai). Bản cũ gộp
hai ca đầu vào một mã VÀ một câu *"toàn bộ khối nằm về một phía"*, câu ấy sai cho
ca chạm đỉnh. `_kiem_hau_dieu_kien` là hậu điều kiện của chính `cross_section`
(≥3 đỉnh · không trùng · mọi đỉnh trên mặt cắt), **không** phải checker thứ hai.

`section.cross_section` đi theo **MẶT, không theo ĐIỂM**. Gom giao điểm rồi sắp
quanh trọng tâm cần `atan2` — kéo vô tỉ vào đúng chỗ đang giữ chính xác — **và**
vứt mất thứ tự dựng. Đi theo mặt thì mỗi mặt cho một cạnh, và dãy cạnh ấy chính
là dãy bước học sinh làm trên giấy: timeline có sẵn, không phải bịa sau.

FAIL-CLOSED với mã **phân biệt hai tình huống dạy hai điều khác nhau**:
`PARALLEL_NO_INTERSECTION` (giao rỗng) ≠ `CONTAINED_INFINITE_INTERSECTION` (giao
vô số điểm). Hai đường **chéo nhau** cũng ném — trên hình phẳng chúng trông như
cắt nhau, trả một điểm "gần đúng" ở đó là **dạy sai**.

`measure` sở hữu **năm** phép khoảng cách bình phương và một tầng phân nhánh ở
trên chúng: `distance_sq_point_line` · `distance_sq_point_plane` ·
`distance_sq_parallel_lines` · `distance_sq_skew_lines`, và (2026-08-30)
`distance_sq_lines` · `distance_sq_line_plane` · `distance_sq_planes` —
ba hàm **không tính gì mới**, chúng hỏi `predicates` xem cấu hình nào rồi gọi
đúng hàm cũ. Ba trường hợp suy biến trả `0` chứ không ném: đường **cắt** ·
đường **trong** mặt · hai mặt **trùng**. Tầng gọi vì thế không phải kết luận
quan hệ trước khi đo — đó là lý do ba hàm này nằm ở kernel chứ không ở cầu nối.

`kernel.common_perpendicular_feet(a, b)` (claude-to-codex-takeover) trả hai chân `(P ∈ a, Q ∈ b)` của đoạn vuông góc
chung theo metric khung; ném khi hai đường không chéo nhau. Người dùng duy nhất:
`quantity_annotations._nhan_chung_hai_duong` (nhân chứng `relation: "common_perpendicular"`, kiểm lại `|PQ|² = d²`),
chỉ bật khi `build_simulation_state(..., common_perpendicular_witness=True)` — tuyến D (`function_route`); LLM_ONLY tắt.
Frontend: `from_point` + `second` (`scene3d-annotations.ts::nhanChungDaKiem`, hai dấu, đoạn PQ vẽ một lần).

Khoá bởi `tests/geometry/test_geometry_kernel.py` (45) + `test_section.py` (15),
đáp án **kiểm tay**, không chép từ đầu ra kernel. ⚠️ Tiêm lỗi lượt đầu chỉ làm
2/37 đỏ vì toạ độ `(0,1,2,½)` float biểu diễn đúng hết — đã thêm ca dùng bộ mẫu
`(3,7,11,13)` tìm bằng **dò số** (`det` float = `1.084e−19` thay vì `0`).

### `backend/app/simulation/semantic_program/geometry_exec.py` · offline

Cầu nối IR ↔ kernel. Export: `build_initial` · `eval_geometry_expr` ·
`exec_construct_point/line/section` · `GEOMETRY_TYPES` · `volume_polyhedron` ·
**`volume_of`**.

`volume_of` (2026-09-03, `VOLUME_VERIFICATION_BRIDGE`) là **cửa điều phối thể
tích dùng chung cho HAI đường**: `_do` (đường chạy) và
`geometry_obligations.check_volume` (đường chấm). Nó chọn giữa `volume_polyhedron`
và `curved.the_tich` theo LỚP runtime, và **không** kiểm kiểu — người gọi kiểm,
vì hai bên từ chối bằng hai thứ tiếng khác nhau. Trước nó, phép điều phối ấy chỉ
nằm ở `_do`, còn checker thì `isinstance(Polyhedron)` — nên hệ tính đúng
`V = 288π` rồi tự từ chối phục vụ (`ball_1`, probe §18). Khoá bởi
`test_dev_failure_regressions.py::test_MOT_nguon_su_that_cho_the_tich` (đòi CẢ HAI đường
đi qua đúng cửa này và **chỉ** cửa này chạm hai thẩm quyền toán học).

**LUẬT CỐT LÕI**: hàm ở đây nhận **TÊN** đối tượng, đọc từ bộ nhớ, gọi kernel.
Không hàm nào nhận **toạ độ kết quả** từ IR. Thêm một trường `result` vào
`ConstructPointStmt` "cho nhanh" là trao quyền quyết kết quả cho LLM —
`test_R0_*` trong `tests/geometry/test_geometry_ir.py` khoá lại.

`distance` nhận **chín** cặp toán hạng: điểm×{điểm,đường,mặt} và (2026-08-30)
đường×đường · đường×mặt · mặt×đường · mặt×mặt. Cầu nối chỉ **phân loại kiểu**
rồi uỷ cho `measure`; nó không tự phân biệt chéo/song song/cắt. Cặp không hợp lệ
(khối, thiết diện) bị chặn **trước kernel** ở `ir_static_check._KIEU_DO`, nên mô
hình còn cơ hội sửa. Test: `tests/geometry/test_spatial_distance.py` (36).

Biểu thức `intersect_line_line` thêm 2026-08-25 **sau một lượt live**: mô hình
viết đúng nó ở cả ba lượt thử cho `Q = d ∩ AD` (dạng phổ biến của bài thiết
diện) và hợp đồng từ chối, trong khi kernel đã có phép ấy từ đầu. Thêm một biểu
thức hình học phải sửa **BỐN** chỗ — `contract.ValueExpr` ·
`validator._BIEU_THUC_HINH_HOC` · `eval_geometry_expr` · schema đã export — và
`test_MOI_bieu_thuc_hinh_hoc_deu_co_NGUOI_THUC_THI` nay bắt ca quên chỗ thứ hai.

Cũng sở hữu **vị từ "giá trị này có lên được hình không"**: `la_doi_tuong_hinh_hoc`
· `la_dai_luong_do` · `KIEU_DAI_LUONG`. Chúng ở **tầng kernel** có chủ đích — hai
người dùng là `simulation_state.build_scene` (chiếu ra cảnh) và
`learner_surface` (cổng), mà cổng **không được** nhập tầng trình bày. Đây là chỗ
duy nhất cả hai cùng nhìn được mà không đảo chiều phụ thuộc; hai bản `isinstance`
song song sẽ trôi khỏi nhau đúng vào ngày thêm một kiểu hình học mới, và khi ấy
cổng NÓI DỐI. Khoá bởi `tests/geometry/test_learner_surface_3d.py` (14).

**`chuan_hoa_dai_luong`** (2026-09-04, `SCALAR_FACT_VISIBILITY`) đứng cạnh hai vị
từ ấy vì nó trả lời vế còn lại: *làm sao một giá trị TRỞ THÀNH đại lượng*.
Interpreter nạp `initial_value` nguyên văn, nên `IA = 6` nằm trong bộ nhớ dưới
dạng `str "6"` và **cả hai** người đọc đều không nhận ra nó — `build_scene` bỏ
qua, `learner_surface` từ chối phục vụ. Cổng ấy vì thế **không thoả mãn được**
với mọi dữ kiện đề vô hướng: thẻ hình học cấm mô hình khai binding và cũng không
phơi `visual_bindings`.

Chuẩn hoá ở biên nạp bộ nhớ chứ **không** dạy riêng cổng đọc chuỗi thô: cổng
đang nói thật, và nới riêng nó sẽ cho xanh trong khi cảnh vẫn trống — đúng hình
lỗi *"cổng bảo có trên hình, cảnh thì không vẽ"*. Ba ranh giới: kiểu KHAI không
đổi (chỉ đổi biểu diễn runtime) · dùng đúng `parse_exact`, không nới văn phạm ·
đọc không được thì giữ nguyên (fail-closed).

⚠️ **Chỉ áp trong miền hình học** (`mien_hinh_hoc=`, dẫn từ việc spec có khai
kiểu hình học nào không). IR dùng chung với miền Tin học, nơi `int` là **chỉ
số**; bản đầu chuẩn hoá mọi vô hướng và 14 ca Tin học đỏ ngay với
`chars[Fraction(0,1)] ngoài [0,5)`. Khoá bởi
`tests/geometry/test_scalar_fact_visibility.py` (24), gồm ca S0 đỏ được dưới
hành vi trước wave và không dính hình cong.

### `docs/evaluation/geometry/custodian/geometry_oracle.py` · **0 API call**

Oracle độc lập, chỉ `import fractions`. Đầu vào là **tuple số thuần** (dạng dây)
— không có đường nào cho hai bên vô tình dùng chung kiểu rồi dùng chung một lỗi.

**Hai chiến lược theo bản chất câu hỏi**: thiết diện kiểm **6 BẤT BIẾN, không
dựng lại** (kiểm bằng tính chất độc lập hơn kiểm bằng dựng lại — hai bản cài
cùng thuật toán dễ mang cùng lỗi và triệt tiêu nhau); thể tích dùng **phân rã
KHÁC** (kernel chia quạt từ đỉnh chóp, oracle chia tứ diện từ một điểm trong).

Khoá bởi `test_oracle_independence.py` — ba mức, **chỉ mức 3 là bằng chứng**:
không import mã sản phẩm (soi bằng `ast`, không quét chuỗi — bản đầu quét chuỗi
và đỏ oan vì chính docstring nhắc tên module bị cấm) · khớp trên bài kiểm tay
(CẦN, chưa ĐỦ) · **tiêm lỗi vào kernel thì oracle BẮT ĐƯỢC** (4 phép tiêm) ·
cộng hai ca ranh giới chống **bắt oan**.

### `backend/scripts/run_geometry_dev_evaluation.py` · **TIÊU QUOTA THẬT**

Runner đo sinh chương trình hình học. **Hai tập, một mã**: mặc định chạy `dev/`
(được nhìn); `--holdout` chạy `holdout/cases.json` đã niêm phong và **đối chiếu
hai băm trước khi tiêu call đầu tiên** — `seal_hash` (tập đề không bị đổi) và
`measured_system_hash` (hệ không bị sửa kể từ lúc niêm phong). Lệch băm nào cũng
là `DungSach`, không phải cảnh báo.

Trần **nhân theo số bài** (`TRAN_LOGIC_MOI_CASE=6`, `TRAN_HTTP_MOI_CASE=8`, dẫn
từ call graph) — N=10 vẫn ra đúng 60/80 đã duyệt, N=20 ra 120/160. Viết cứng `60`
thì lượt held-out đứt ở bài thứ mười và nhìn hệt như hệ hỏng.

Đường ra dẫn từ cờ: `dev-results/` vs `holdout-results/` — ghi đè baseline cũ là
mất một thứ không lấy lại được. `neo_kho_ma()` ghi **hai phạm vi bẩn** (toàn kho
vs chỉ `MEASURED_SYSTEM_PATHS`) vì hai định nghĩa "sạch" trong kho này khác nhau.
Khoá bởi `tests/geometry/test_geometry_dev_runner.py`.

### `backend/scripts/cache_clear.py` · offline · **0 API call**

Xoá cache phân tích đề. Phải chạy **trong container** (`docker compose exec
backend python scripts/cache_clear.py …`) vì `DATABASE_URL` trỏ `db:5432` — chạy
từ host sẽ lặng lẽ đụng SQLite thay vì DB thật.

Tồn tại vì có **bốn** tầng giữ "bản cũ" và chúng gỡ bằng bốn cách khác nhau
(bảng đầy đủ: `docs/OPERATIONS.md`). Tầng này — cache exact ở Postgres, khoá
theo *(text đề chuẩn hoá + `CACHE_VERSION`)* — là tầng **restart không chạm
tới**, và vì thế là tầng lừa người nhất.

KHÔNG thay `CACHE_VERSION`: bump vẫn là đường chính thức khi đổi prompt/định
tuyến, vì nó là một tuyên bố đọc được trong lịch sử. Script này cho việc thử đi
thử lại một đề trong lúc đang sửa. `--tat-ca` đòi thêm `--toi-chac-chan` — nó
xoá kết quả đã trả cho người học, không phải file tạm.

### `backend/scripts/acceptance_integrity.py` · offline · **0 API call**

**Tầng toàn vẹn cho mọi lượt đo sống**, thêm 2026-09-04
(`ACCEPTANCE_RUNNER_INTEGRITY`). Không chạy lượt đo nào; nó là thứ runner MỚI
phải đi qua. Xuất: `ARTIFACT_SCHEMA_VERSION` · `IntegrityError` · `RunManifest`
· `mo_run` · `ghi_artifact` / `doc_artifact` · `seal_bo_ca` / `kiem_bo_ca` ·
`chuan_hoa_telemetry` / `kiem_bat_bien_token` · `moi_truong_hien_tai` /
`kiem_moi_truong` · `phan_loai_dirty` · `tom_tat_tu_artifact` /
`tu_kiem_tom_tat` · **`TRUONG_MANIFEST_1_1`** · **`kiem_manifest_du_truong`** ·
**`kiem_ghim_bo_do`** · **`kiem_san_sang_live`** · **`PHIEN_BAN_DOC_DUOC`**
(năm cái sau thêm 2026-09-05).

`RunManifest` **1.2** ghim *"đo NHƯ THẾ NÀO"*: bốn băm bộ đo (`scorer_hash` ·
`threshold_policy_hash` · `attribution_rubric_hash` · `policy_loader_hash`) +
danh tính model (`model_provider` · `model_name` ·
`model_version_or_snapshot` · `model_reproducibility` ·
`response_model_version` · `sdk` · `api_endpoint_class`) + `decoding_parameters`
· `repair_limit` · `transport_retry_policy` · `application_call_budget`. Trước
1.1 manifest chỉ ghi `runner_hash`, nên bộ chấm và ngưỡng đổi được sau khi biết
kết quả mà không cổng nào thấy.

⚠️ **1.1 → 1.2 đổi HÌNH DẠNG tham số giải mã**, không chỉ thêm trường: ba
trường phẳng `temperature`/`top_p`/`max_output_tokens` thành một khối có kiểu
`{"mode": …, "value": …}`. Lý do: `None` ở dạng phẳng **gộp** *"không gửi"* với
*"provider có mặc định mà ta không quan sát được"* — cái đầu ta biết hết, cái
sau ta chỉ biết là mình không biết. `PHIEN_BAN_DOC_DUOC` giữ 1.0 và 1.1 đọc
được; `kiem_danh_tinh_model` giữ nhánh phẳng cho 1.1.

⚠️ `kiem_ghim_bo_do` nhận **dict đọc từ đĩa**, không nhận `RunManifest` trong bộ
nhớ — và đó là toàn bộ điểm của nó. Ghim rồi tính lại trong cùng một tiến trình
là phép so **luôn đúng**; trôi chỉ quan sát được khi so bản ĐÃ GHI của lượt
trước với hiện tại.

Sở hữu bảy luật, mỗi luật dựng từ một sự cố ĐÃ XẢY RA:

| luật | sự cố nó chặn |
|---|---|
| `chuan_hoa_telemetry` — MỘT thẩm quyền tên trường, thiếu ≠ 0, trường lạ thì NÉM | runner in `INPUT_TOKENS 0` cho một lượt tiêu hàng chục nghìn token (đọc `input` trong khi `usage_report()` trả `prompt_tokens`) |
| `ghi_artifact` — từ chối đè · ghi nguyên khối (tạm → `fsync` → `os.replace`) · từ chối file ĐÃ ĐỌC trong tiến trình | một glob shell coi artifact đã commit là ĐẦU RA và ghi đè nó |
| `doc_artifact` — hỏng/cụt/sai phiên bản thì NÉM | reader lặng lẽ `continue` sẽ báo tổng nhỏ hơn sự thật |
| `seal_bo_ca` / `kiem_bo_ca` | sửa ca sau khi thấy đầu ra = tự chọn kết quả |
| `kiem_moi_truong` gọi TRƯỚC MỖI lượt gọi | artifact trộn hai phiên bản hệ |
| `phan_loai_dirty` — chỉ chặn ở `DUONG_TRONG_YEU` | không bắt user commit việc dở dang để một cổng xanh |
| `tu_kiem_tom_tat` — đọc LẠI từ đĩa rồi tính lại | ghi trượt đường dẫn · đối tượng sót trong bộ nhớ · file ghi dở |

⚠️ `ARTIFACT_SCHEMA_VERSION` **tách khỏi `CACHE_VERSION`** có chủ đích: cache là
chính sách sản phẩm, đây là hình dạng file bộ đo. Trộn hai thứ là buộc một lượt
bump cache mỗi khi thêm một trường báo cáo.

### `backend/scripts/acceptance_verdict.py` · offline · **0 API call**

Phán quyết MỘT ca. Xuất: `trich_ket_qua` · `co_giai_doan` · `phan_loai` ·
`cham_ca_am` · `sua_duoc` · `nghia_vu_du_noi_dung_hut_ten` · `LOP_PHAN_QUYET`.

**`trich_ket_qua` đọc `outcome.final_memory`, KHÔNG đọc `scene3d`.** Runner
V1/V2 đọc `envelope["scene3d"]`, nên `ball_1` (chặn ở `postconditions` ⇒ không
có cảnh) cho `dai_luong = []` rồi bị xếp `MODEL_COMPOSITION_FAILURE` — một lỗi
HỆ tính vào cột năng lực mô hình. `route.SemanticRouteOutcome.final_memory` nói
thẳng trong docstring rằng nó là thứ **duy nhất** đem so ground truth được.

**`phan_loai` tách lỗi HỆ khỏi lỗi MÔ HÌNH bằng mã lỗi, không bằng văn xuôi.**
Chỗ tinh nhất: `POSTCONDITION_VIOLATED` vừa nổ khi bộ kiểm không với tới chủ thể
(HỆ) vừa nổ khi chương trình khai sai số (MÔ HÌNH). Phân biệt bằng chính lời
checker — `_LECH` (*"giá trị không khớp"*) nghĩa là nó ĐÃ tính lại được từ hình
rồi thấy lệch. Cùng tiêu chí `test_measure_checker_subject_drift` dùng.

**`REQUESTED_OPERATION_UNCOVERED` KHÔNG tự nó là lỗi hệ** (đính chính
2026-09-04, `docs/evaluation/reports/SMALL_DEVELOPMENT_PROBE.md`). Cùng mã, hai nguyên nhân ngược
nhau, và nhãn cũ sai ở cả hai chiều. Hai hàm trả lời hai câu riêng:
`_cong_phu_hep_hon_bo_kiem` so `OBLIGATION_KINDS` với `kieu_kiem_chung_duoc`
(bắt lại vết `CURVED_MODEL_ACCEPTANCE_V1`); **`nghia_vu_du_noi_dung_hut_ten`**
đọc chính chương trình — witness của nghĩa vụ có được sinh bởi đúng lượng đo,
trên một chủ thể ĐÚNG KIỂU không? Có ⇒ chương trình đã tính đúng thứ được hỏi,
chỉ hụt ràng buộc TÊN ⇒ lỗi HỢP ĐỒNG. Không ⇒ mô hình soạn sai thật.

**`sua_duoc` đọc `stage_reached` + `error_code`**, thay cho bản cũ khớp chuỗi
tiếng Việt trong thông báo lỗi — chênh lệch ấy đã đo được ở probe §18 (*"bộ đo
chạy 2; LUẬT SẢN PHẨM cho 3"*).

**`cham_ca_am`**: fail-closed **chưa** phải chứng minh ranh giới. Ca âm phải khai
trước `target_boundary` + `expected_codes`; chết sớm ở R0 ⇒
`TARGET_BOUNDARY_DEMONSTRATED = NO`, không được gọi là `HONEST_REFUSAL`.

### backend/scripts/run_curved_acceptance.py (retired in Hybrid cutover) · ⚠️ **TIÊU QUOTA THẬT**

Runner nghiệm thu hình cong. Hai chặng cố ý: **8A** một lượt tổng hợp mỗi ca
(`MAX_SEMANTIC_PROGRAM_ATTEMPTS` ghim xuống 1, ghi kết quả **trước** mọi lượt
sửa nên số one-shot không bao giờ đẹp lên) · **8B** chỉ sửa ca mà đường sản
phẩm **thật sự** gửi lỗi ngược (schema · ir_static · grounding — lỗi runtime
xảy ra ngoài vòng sửa nên KHÔNG repair-eligible).

Từ 2026-09-05 (`V3_RUNNER_MANIFEST_INTEGRATION…`) nó đi qua tầng toàn vẹn.
Xuất thêm: `mo_luot_do_v3` (mười bước tiền kiểm, **tất cả** trước lượt gọi
provider đầu tiên) · `canh_gac_truoc_luot_goi` (trước **mỗi** analyze/tổng
hợp/sửa) · `tran_luot_goi_v3` · `nap_ca_v3` · `kiem_bo_ca_la_pool_v3` ·
`ghi_bang_chung_quy_trach_nhiem` · `quet_bi_mat`.

⚠️ **`CA` là corpus V1/V2, KHÔNG phải pool V3.** 9 đề viết tay, đã chạy,
artifact đã công bố — tức **dữ liệu phát triển**. Dùng nó ở chỗ đáng lẽ là pool
V3 cho ra một con số trông như nghiệm thu held-out mà thật ra là chấm trên bài
đã biết: hỏng im lặng, và hỏng theo chiều **luôn đẹp lên**.
`kiem_bo_ca_la_pool_v3` chặn bằng id.

⚠️ **Và điều đó ĐÃ xảy ra.** Tới `144aa79` (2026-09-05) `main_async` vẫn gán
`chay = CA`: `nap_ca_v3`, `mo_luot_do_v3`, `mo_run`, `canh_gac_truoc_luot_goi`
đều **không** nằm trên đường chạy thật, và không `manifest.json` nào được ghi.
Sửa ở `V3_LIVE_ENTRYPOINT_WIRING_REPAIR` — từ đó `CA` **không với tới được** từ
live path (khoá bởi hai test quét AST trong
`tests/test_curved_acceptance_entrypoint.py`), và nó chỉ còn hai vai: dữ liệu
phát triển, và tham chiếu cho chính `kiem_bo_ca_la_pool_v3`.

**`nap_ca_v3()` trả BA thứ** kể từ wave đó: `(ca_chuẩn, ca_thô, case_set_hash)`.
`ca_chuẩn` có `mong` là **`set`** — `_chay_mot` chấm bằng `mong <= set(...)`, mà
pool lưu `list` (JSON không có set) nên `list <= set` ném `TypeError` **sau** khi
ca đó đã tiêu lượt analyze lẫn lượt tổng hợp. `ca_thô` giữ `list` vì `seal_bo_ca`
băm bằng `json.dumps`, và giữ nguyên bản đọc từ pool cũng là thứ làm băm khớp
con dấu byte-đối-byte. `case_set_hash` lấy từ **con dấu**, không tính lại.

**`cham_ca_theo_duong_san_pham`** (thêm `ACCEPTANCE_POST_MODEL_PATH_ALIGNMENT`,
2026-09-05) — chấm MỘT ca bằng đúng ba thẩm quyền của sản phẩm: đáp số từ
`acceptance_verdict.trich_ket_qua` → `outcome.final_memory`; cảnh từ
`pipeline._dung_scene3d`; phán quyết từ `acceptance_verdict.phan_loai`. Trả ba
nhóm `execution` / `results` / `classification`.

⚠️ **Bốn cột TÁCH RỜI, và đừng gộp lại.** `runtime_executable` ·
`exact_answer_match` · `scene3d_pass` · `postconditions_pass` · `servable`.
`c7a` của V3 là fixture chuẩn: ba cột đầu True, hai cột sau False — chương
trình ĐÚNG mà hệ không dám phát, tức lỗi **HỆ**. Bản trước runner đọc đại lượng
từ `outcome.envelope["scene3d"]`, mà `route` cố ý không dựng cảnh ⇒ phép chiếu
LUÔN RỖNG ⇒ `dap_so_khop` không bao giờ True được. `phan_lop` (7 lớp) giữ lại
dưới `classification.legacy` để chẩn đoán — nó **không đọc `servable`** nên mù
với `verification_gap`, và **không** tham gia ngưỡng.

⚠️ Cổng canh đặt ở `call_gemini`, **không** ở `_chay_mot`: một ca gọi analyze
một lượt rồi `stage_semantic_program`, mà hàm ấy lặp tới
`MAX_SEMANTIC_PROGRAM_ATTEMPTS` lượt **bên trong**. Cổng trước `_chay_mot` sẽ bỏ
sót mọi lượt sửa. Bọc/gỡ quanh **từng ca** trong `finally` — vá toàn cục sống
sót qua ngoại lệ sẽ rò một cổng trỏ vào thư mục của lượt đã kết thúc.

⚠️ `canh_gac_truoc_luot_goi` đọc lại manifest **từ đĩa mỗi lượt**, không cache
— thứ nó canh là *file đổi giữa hai lượt gọi*, nên giữ trong bộ nhớ là bỏ đúng
thứ cần canh. Và nó **không** tự cập nhật manifest cho khớp file mới: manifest
là ảnh chụp trước kết quả.

### `backend/scripts/measurement_policy.py` · offline · **0 API call**

**Thẩm quyền NGƯỠNG + RUBRIC**, thêm 2026-09-05
(`V3_THRESHOLD_AND_RUN_IDENTITY_POLICY`). Đặt cạnh scorer chứ không nhét vào
scorer: scorer trả lời *"ca này thuộc lớp nào"*, file này trả lời *"ngưỡng và
rubric là gì, và có bị đổi không"*. Xuất: `CHINH_SACH_NGUONG` /
`RUBRIC_QUY_TRACH_NHIEM` (hai file dưới `scripts/policies/`) · `bam_chinh_tac` ·
`doc_chinh_sach` · `nap_nguong` / `nap_rubric` · `TRUONG_BAT_BUOC` /
`TRUONG_DECODING` · `kiem_danh_tinh_model` · `cau_hinh_model_hien_tai` ·
`san_sang_live_tu_cau_hinh` · `kiem_bang_chung_quy_trach_nhiem` ·
`kiem_chinh_sach` · **`CHE_DO_THAM_SO`** / `tham_so` / `kiem_tham_so_giai_ma` ·
**`derive_application_call_budget`** · **`RESPONSE_MODEL_VERSION`**.

`kiem_danh_tinh_model` trả bốn verdict, và thứ tự giữa chúng có ý nghĩa:
`MODEL_IDENTITY_UNPINNED` (alias khi CHƯA cho phép LIMITED — chưa biết đo model
nào thì tham số của nó là câu hỏi sau) → `DECODING_INCOMPLETE` →
`LIMITED_ACCEPTED` → `PINNED`. **`LIMITED_ACCEPTED` không phải `PINNED` đổi
tên**: danh sách "thiếu" vẫn khai alias là alias.

`san_sang_live_tu_cau_hinh` trả **hai** danh sách `(chặn, giới hạn đã khai)`.
Gộp chúng là lỗi đã mắc: alias bị đếm như một *chặn*, nên sau khi người hướng
dẫn chấp nhận `LIMITED` thì readiness vẫn đứng ở `CONDITIONAL` mà không nói
được còn thiếu gì.

Dạng chính tắc `json.dumps(sort_keys=True, ensure_ascii=False,
separators=(",",":"))` — reformat file **không** đổi băm, đổi một **con số**
thì đổi. Hình thức tự do, nội dung bất biến.

⚠️ **`_la_so` không phải phép kiểm thừa.** Phép kiểm tham số giải mã ban đầu là
`is not None`, và `run_curved_ergonomics_v2.py:297` ghi thật
`"repair_attempts": "mặc định sản phẩm"` — một chuỗi văn xuôi lọt qua, đọc như
đã khai, không nói con số nào. Đo bằng máy: guard trước khi cứng trả `PINNED`,
sau khi cứng trả `DECODING_INCOMPLETE`. Loại cả `bool` (`True` là `int` trong
Python). Khoá bởi `tests/test_curved_acceptance_threshold.py` (46).

### backend/scripts/certify_acceptance_runner.py (retired in Hybrid cutover) · offline · **0 API call**

Chứng nhận **lắp ráp**, không phải từng mảnh — năm kịch bản đi trọn vòng đời
(mở lượt → manifest → từng ca → artifact → tóm tắt → tự kiểm). Chỉ **provider**
là giả; `verify_and_compile`, cổng phủ, checker, `final_memory` đều THẬT.

Hai ca là **lỗ đang có thật**, không phải tình huống bịa: `duong_4` dùng
`angle`/`vector3` (mục duy nhất trong `KHONG_KIEM_DUOC`) để sinh
`SYSTEM_VERIFICATION_FAILURE` thật; `am_1` gắn nghĩa vụ `volume` vào `point3` để
cổng phủ bác thật. Khoá bởi `tests/test_acceptance_runner_integrity.py` (36),
gồm ba phép tiêm chứng minh chính bài chứng nhận đỏ được.

`chung_nhan` trả **ba** giá trị từ 2026-09-05: `(ok, sai, chưa_sẵn_sàng)`. Phần
tử thứ ba **không** phải lỗi của bộ đo nên không kéo verdict xuống FAIL — nó là
`READY_FOR_INDEPENDENT_V3_LIVE`, đo trên **cấu hình thật** của kho. Tách vì lượt
chứng nhận chạy trên ca tổng hợp với `model={"provider": "gia"}`: bắt một ca giả
khai danh tính thật thì cách duy nhất để nó xanh là nói dối.

**`chung_nhan_runner_v3`** (thêm 2026-09-05) là bài kiểm **riêng**, 12 phép,
chạm `run_curved_acceptance.py` THẬT với provider giả. Cần riêng vì `chung_nhan`
chạy bài kiểm **tổng hợp của chính nó**: nó xanh suốt quãng runner V3 chưa chạm
`mo_run` một lần nào — *"chứng nhận PASS"* và *"runner V3 đã lắp"* là hai câu,
và một thời gian dài câu thứ hai là SAI trong khi câu thứ nhất vẫn xanh.

**`chung_nhan_live_entrypoint`** (thêm `V3_LIVE_ENTRYPOINT_WIRING_REPAIR`) —
nhãn **`V3_LIVE_ENTRYPOINT_INTEGRATION`**. Cùng bài học, một tầng nữa:
`chung_nhan_runner_v3` gọi **thẳng** `mo_luot_do_v3` bằng hai ca của chính nó,
nên nó chứng minh *hàm* đúng và xanh suốt quãng `main_async` chạy corpus phát
triển. Hàm này chạy **chính `main_async`** với pool/seal tổng hợp đã rút
(`_pool_gia`, 26 bài / 13 ô) + provider stub, rồi chứng minh bảy điều: bộ ca
đến từ con dấu · corpus phát triển không lọt · manifest có **trước** lượt gọi
đầu · mỗi lượt gọi có guard đi trước · trần **78** · `mong` đã chuẩn hoá ·
băm bộ ca V3 ở mọi artifact và **không** có `CA_HASH`. `READY_FOR_INDEPENDENT_
V3_LIVE = YES` chỉ phát khi nhãn này PASS. Khoá bởi
`tests/test_curved_acceptance_entrypoint.py` (34 test, 7 phép tiêm).

**`chung_nhan_duong_hau_model`** (thêm 2026-09-05) — nhãn
**`ACCEPTANCE_POST_MODEL_PATH_INTEGRATION`**. Chạy trọn đường hậu-model trên
ca servable THẬT (`duong_1_dung`) rồi ca verification-gap THẬT (`duong_4`),
chứng minh sáu điều gồm: thẩm quyền đáp số là `outcome.final_memory`, Scene3D
dựng bằng chính hàm pipeline dùng, và bốn cột **tách được**.
`READY_FOR_FUTURE_CURVED_ACCEPTANCE = YES` đòi **cả hai** nhãn tích hợp — một
lượt đo đi đúng pool mà chấm sai tầng vẫn cho ra con số sai.

⚠️ Hai nhãn cố ý tách và **phạm vi in kèm**: `V3_RUNNER_INTEGRATION` nói về
*hàm* `mo_luot_do_v3`; `V3_LIVE_ENTRYPOINT_INTEGRATION` nói về *đường chạy
thật*. Đọc nhãn thứ nhất theo nghĩa thứ hai chính là chỗ wave trước để lọt.

### `backend/scripts/seal_curved_v3.py` · offline · **0 API call**

Niêm phong pool **V3 hình cong** (`docs/evaluation/geometry/curved-v3/POOL.json`
→ `V3_SEAL.json`) và rút tập đo bằng seed ngoài. Cùng giao thức
`seal_geometry_holdout.py` — một bài mỗi ô, `--seed` không mặc định — nhưng ô ở
đây là **13 ô hình cong** (9 dương `C1–C9` · 4 từ chối `N1–N4`), khai trong
chính POOL chứ không trong mã.

Sở hữu **`CONG_THUC`** — 13 công thức SGK, và đây là điểm khác quan trọng nhất
so với mọi bộ ca trước: `mong` **không được gõ tay**. `_kiem()` tính lại mọi kỳ
vọng từ `cong_thuc` + tham số và **từ chối niêm phong** nếu lệch. Gõ tay 26 đáp
số thì sẽ có đáp số sai, và một kỳ vọng sai đọc ra thành *"mô hình hỏng"* — lỗi
tệ nhất một bộ đo mắc được.

Số chính xác (`So`, `_can`) **cài lại tại chỗ**, cố ý KHÔNG dùng
`geometry/radical.py`: sinh kỳ vọng bằng chính mô-đun sắp bị đo là tự soi
gương. Cùng lý do oracle hình học dùng thuật toán khác kernel.

`--rut` từ chối khi: pool trôi khỏi `pool_hash` · hệ đổi khỏi
`measured_system_hash` · **đã rút một lần rồi**.

⚠️ Con dấu mang `ghi_chu_doc_lap`: pool do agent soạn **sau khi** đọc hết ca
hỏng V1+V2, nên tính độc lập chỉ đến từ hai thứ kiểm được — pool băm trước khi
có seed, và seed do người khác chọn. Seed tự chọn ⇒ phải khai.

### `backend/scripts/seal_geometry_holdout.py` · offline · **0 API call**

Rút + niêm phong tập held-out. Sở hữu **`BANG_O`** — 20 ô đích danh (14 tầng A
phủ đủ tám nghĩa vụ hình học + 6 tầng B ngoài phủ) — và `kiem_pool`.

**Đa dạng là tính chất của thiết kế, không phải may rủi của seed**: rút *một bài
mỗi ô*, seed chỉ chọn *bài nào trong ô*. Mỗi ô một `Random` gieo từ
`(seed, tên ô)` để thêm bài vào ô này không làm trượt phép rút ở ô khác. Ô thiếu
bài ⇒ dừng, **không rút bù** — rút bù là lặng lẽ đổi tập đo thành tập dễ hơn.

**`kiem_du_dieu_kien_rut` sở hữu HAI ngưỡng pool**, cùng `MOI_O_TOI_THIEU = 1`
và `TONG_TOI_THIEU = 40` (`HOLDOUT_PROTOCOL §3①`: *"≥40 bài, phủ ĐỦ 20/20 ô"*).
Hai vế hỏi hai câu khác nhau — **độ phủ** *(mọi ô có bài chưa)* và **độ sâu**
*(seed còn gì để chọn không)*. Trước 2026-08-28 cổng rút chỉ canh vế phủ, còn
`report_holdout_readiness` canh vế sâu bằng một số `40` **viết tay**: pool đúng
một bài mỗi ô thoát `0` trong khi mọi seed cho ra **cùng một tập**, tức tính
held-out mất mà không cổng nào kêu. Tách khỏi `main()` để **đỏ được từ test** —
hai ngưỡng này chỉ chạy một lần trong đời, ngay trước lượt đo duy nhất.

`--seed` **không có mặc định** (tôi chọn seed thì tôi chọn được cả tập).
`kiem_pool` chặn: thiếu `nguon.url` · thiếu `phep_chuyen` · ô B mang
`oracle_result` · `chua_chay_he` không true · **đề trùng tập DEV** · và (từ
2026-08-27) **`can_kiem_tay` còn `true`** — nợ đối chiếu của đề thu bằng công cụ
đọc web, vì nội dung đi qua một mô hình tóm tắt nên `problem_text` là bản chép
LẠI chứ không phải nguyên văn; cờ vắng mặt ⇒ không ảnh hưởng bài soạn tay.

**`status` + `duoc_rut()` (Phase 7A.5)** — `accepted` (mặc định khi vắng) ·
`rejected_capability_boundary` · `needs_manual_review`. Bài không `accepted`
**giữ trong `cases`** (xoá là *loại im lặng*, một dạng chọn tập) nhưng **không
vào rổ rút và không đếm vào độ phủ** — lấp ô bằng bài hệ không phục vụ được là
dựng một ô chắc chắn trượt. Bài ấy chỉ bị đòi `reason` + `nguon.url`; đòi
`oracle_result` ở một bài vừa bị loại **vì** không có oracle biểu diễn được là
một vòng lặp vô nghĩa. Băm hệ thống
mượn thẳng `freeze_evaluation_candidate.measured_system_hash()` để hai con số
không bao giờ trôi khỏi nhau. Giao thức: `docs/evaluation/geometry/HOLDOUT_PROTOCOL.md`.
Khoá bởi `tests/geometry/test_holdout_protocol.py` (25).

### backend/scripts/run_holdout_official.py (retired in Hybrid cutover) · **TIÊU QUOTA THẬT**

Lượt đo CHÍNH THỨC Phase 7B: 20 bài đã niêm phong × `k = 3`, trần 360 logic /
480 HTTP. Export: `_kiem_truoc_khi_chay` · `cham_oracle` · `_manifest` · `RA`.
Không viết máy đo mới — nối `measure_geometry_stability.mot_luot` với tập
niêm phong và bộ chấm theo pool (`run_geometry_dev_evaluation.cham_oracle`).

**Cổng 12 mắt xích chạy TRƯỚC lời gọi model đầu tiên**: seal_hash · seed · 20
bài · 20/20 ô · measured_system_hash · metric · capability · expectation · k ·
ngân sách · cây sạch. Kiểm sau thì đã muộn — quota đã tiêu, và một lượt chạy
trên hệ đã đổi thì con số của nó không gắn với bản nào cả.

**TIẾP TỤC ≠ CHẠY LẠI.** `mot_luot` ghi `{case_id}-lan{n}.json` NGAY sau mỗi
lượt, nên sự có mặt của file là bằng chứng bền của một lượt đã hoàn tất; bộ
chạy chỉ BỎ QUA nó. Không có bảng trạng thái thứ hai để lệch. `RUN_MANIFEST`
ghi một lần; manifest cũ khai tập khác ⇒ từ chối.

⚠️ **`TAP_KY_VONG` phải trỏ `holdout`.** `measure_geometry_stability` mặc định
`"pilot"` và cache lại ở cấp module. Quên đổi thì may ra `KeyError`, tệ hơn là
chấm ③a/③b bằng kỳ vọng CỦA BÀI KHÁC mà không cổng nào kêu.

### `backend/scripts/score_holdout_official.py` · offline · **0 API call**

Chấm lượt chính thức từ artifact đã ghi. Export: `cham` · `hoan_chinh` ·
`_tap` · `_on_dinh` · `_taxonomy`. Mỗi chỉ số báo **bốn số trước tỉ lệ** (tử ·
mẫu áp dụng · N/A · trượt) và không chỉ số nào bị ép về mẫu chung —
`METRIC_CONTRACT §4` cấm gộp `None` vào `False`, vì `construction_match=None`
nghĩa *đề không ra lệnh dựng* còn `False` nghĩa *ra lệnh mà không dựng*. Hai
tập: `ALL_20` và `PUBLIC_SOURCE_19` (bỏ ô A12 `curated_preseal`) — một bài tự
soạn nằm lẫn mà không tách ra thì nó lặng lẽ thổi phồng tuyên bố *"đề từ nguồn
ngoài"*. `hoan_chinh` chặn chấm khi thiếu lượt, trùng lượt, có bản ghi lạ, hay
vượt trần. **Không in PASS/FAIL cho câu hỏi nghiên cứu**: đã soát ba tài liệu
giao thức, KHÔNG có ngưỡng chấp nhận nào đăng ký trước, nên nó in
`EVIDENCE_SUPPORTS_3D_NEXT` và tự khai đó là diễn giải.

### `backend/scripts/provider_health_gate.py` · **1 API call, ĐÚNG MỘT**

Hỏi nhà cung cấp ba câu trước khi tiêu quota cho bất kỳ lượt đo nào:
credential còn hợp lệ · credit dùng được · model gọi tới được. Ép
`ApiBudget(max_attempts=1)` để **tắt thang retry**.

**Vì sao tắt retry ở đây, đo được 2026-08-29**: `MAX_ATTEMPTS = 4` tồn tại để
nuốt sự cố NHẤT THỜI của một lượt đo thật, nhưng `429 credits depleted`
không nhất thời. Lượt canary trước tiêu **12 HTTP** (3 lượt × 4 lần thử) cho
đúng một thông tin đã biết ngay từ request đầu; cổng này tiêu **1**.

Cố ý KHÔNG kèm `responseSchema`, KHÔNG nạp skill: nó kiểm ĐƯỜNG TRUYỀN, không
kiểm khả năng. Trộn hai thứ thì một lỗi schema đọc ra như lỗi credential.
Ghi `wave1-canary/PROVIDER_HEALTH.json`.

### backend/scripts/run_dev_stability.py (retired in Hybrid cutover) · **TIÊU QUOTA THẬT**

Bộ đo DEV của wave sửa lỗi sau Phase 7B. Ba chế độ: `--canary` (3 đề × 1
lượt, chứng minh end-to-end trước) · `--mini` (4 đề × k, chỉ chạy SAU canary
PASS) · mặc định 8 đề. Trần cứng wave `90 logic / 120 HTTP`, chặn **trước**
khi vượt chứ không dừng sau.

**Dừng sớm khi hỏng vì NHÀ CUNG CẤP**: quét `su_co` tìm `429`/
`RESOURCE_EXHAUSTED` rồi in `PROVIDER_BLOCKED` và thoát `2`. Phân biệt này là
toàn bộ giá trị của trường `su_co` — trước đó lời nhắn 429 bị rơi mất và một
lượt hết quota đọc y hệt một lượt hệ ném lỗi, hai nhóm khác hẳn nhau trong
taxonomy (E và F).

`_bang_token` cộng token theo **ba mẫu số**: mỗi lượt · mỗi IR **chạy được** ·
mỗi IR **đúng**. Một con số tổng che mất chỗ đắt: 1/3 lượt hỏng thì giá thật
của một kết quả dùng được gấp ba giá trung bình mỗi lượt.

Đề DEV do wave này viết (`w1-goc-dd` · `w1-goc-dm` · `w1-phay`), kỳ vọng ở
`expectations/wave1.json`. **KHÔNG** dùng đề của 20 bài chính thức.

### `backend/scripts/measure_geometry_stability.py` · **TIÊU QUOTA THẬT**

Máy đo độ ổn định: `n` đề × `k` lượt ĐỘC LẬP, không sửa gì giữa chừng. Export
dùng lại được: `BAI` (3 đề nền) · `mot_luot` · `cham_oracle` · `RA` ·
`RUN_ID` · `_dong_nghia_vu` · `TAP_KY_VONG`. Bản ghi mang `run_id` ·
`replicate_index` · bộ đếm `logical_calls`/`http_requests`/`retry_requests`/
`transient_hits` của ĐÚNG lượt ấy — một con số tổng hợp cuối buổi thì không
đối chiếu được với trần đã duyệt. `cham_oracle(ten, fm, hd=None)`: tham số thứ
ba là `RequestContract`, bộ chấm theo pool cần `ob.witness` để biết đọc biến
nào trong `final_memory`. Gọi thẳng `run_pipeline` **không qua HTTP** —
cố ý: không có cache nào cho một kết quả cũ lẻn về. Bọc
`stage_semantic_analyze`/`stage_semantic_program` từ NGOÀI để bắt
`RequestContract` + `SemanticProgramSpec` (telemetry không phát hai thứ ấy, mà
chúng đúng là "model output" cần ghi riêng). **Từ chối ghi đè** thư mục đã có
bản ghi — suýt mất 15 artifact của Phase 6.7 vì quên đổi `--out-dir`.

⚠️ Kỳ vọng nghĩa vụ **KHÔNG** còn ở đây từ Phase 7A.2 → `geometry_expectations`.
Thiếu kỳ vọng cho một đề ⇒ `_ky_vong_cua` **dừng**, không chấm bằng tập rỗng.

### `backend/scripts/run_holdout_pilot.py` · **TIÊU QUOTA THẬT**

PILOT: **kiểm bộ đo, không đánh giá mô hình** — 5 đề × `k`. Không viết máy đo
thứ hai: nạp `measure_geometry_stability` rồi **thay dữ liệu + thêm hai oracle**
(`khoang_cach_12_5`, `goc_cos_sq_1_4`), ghi đè `M.RA`/`M.BAI`/`M.cham_oracle` ở
cấp module. Hai đề mới chọn số có chủ đích: `12/5` không trùng dữ kiện nào của
đề, và góc **đường–đường** phân biệt được `cos_sq_between_lines` với
`sin_sq_line_plane` (một đề đường–mặt 45° thì không).

### `backend/scripts/geometry_expectations.py` · offline · **0 API call**

Sở hữu **KỲ VỌNG NGHĨA VỤ** của một tập đề, và hai phép so của chỉ số ③. Export:
`nap` · `kinds_kiem` · `vat_phai_dung` · `khop_kiem` · `khop_dung` ·
`cham_mot_luot` · `tap_da_dung` · `TAP_CHO_PHEP_NGUOI_DO`.

**HAI TẬP RỜI NHAU** (Phase 7A.2), vì đề hình học ra hai loại lệnh:
`construction_obligations` = vật đề bảo **dựng** · `verification_obligations` =
mệnh đề đề bảo **kiểm**. Trước pha này chúng là một danh sách phẳng, và kỳ vọng
`{point_on_line, point_on_plane}` của bài thiết diện bị **8 lượt liên tiếp** bác
bỏ — `point_on_plane` là một mệnh lệnh dựng xếp nhầm vào tập kiểm, nên nó không
có witness và **không bao giờ đúng được** (`PHASE_7A_1_REPORT §5`).

**Hai phép so KHÁC NHAU, có chủ đích**: kiểm so **bằng đúng** (khai thừa cũng là
lệch), dựng so **chứa đủ** (điểm trung gian là phần bắt buộc của phép dựng hình,
trừ điểm ở đó là phạt mô hình vì làm đúng). Ba trạng thái như oracle — `None`
tách *không áp dụng* khỏi *không chấm được*.

Không viết lại phép so nào đã có: `khop_kiem` mượn
`reliability_v2.obligation_match`, `tap_da_dung` mượn
`analyze_construction_dependency.phan_tich`, hoà giải tên mượn
`domain_profile.khop_ten_doi_tuong` (**lưới của sản phẩm**, không phải lưới thứ
hai của bộ đo).

`nap()` **fail-closed** ngay lúc nạp, không đợi lúc chấm: tập `holdout` khai
`nguoi_danh_gia.loai = "nguoi_do"` ⇒ từ chối (`TAP_CHO_PHEP_NGUOI_DO` chỉ có
`pilot`); `sinh_tu_model_output` không phải `false` ⇒ từ chối; nghĩa vụ thiếu
`ly_do` ⇒ từ chối. Dữ liệu: `docs/evaluation/geometry/expectations/pilot.json` +
`holdout.template.json`. Khoá bởi
`tests/geometry/test_expectation_contract.py` (32) — file test ấy cũng khoá
**mốc đóng băng** bốn chỉ số còn lại trong `PHASE7_METRIC_CONTRACT §6`.

**Thêm ở 7B-prep — nối tới ORACLE bằng CON TRỎ.** Tập ngoài `pilot` còn phải có
`slot` và, với ô `A*`, một `oracle_ref = {pool_case_id, khoa}`; ô `B*` **cấm**
mang nó (chấm bằng *từ chối trung thực*, không bằng đáp án) và phải ghi
`ghi_chu_kiem`. Con trỏ chứ không phải bản sao: `holdout/pool.json` sở hữu
`dap_an_chinh_thuc`/`phep_chuyen`/`oracle_result` và là thứ được niêm phong —
chép giá trị sang là tạo bản thứ hai của đáp án. `kiem_noi_oracle(d, pool_cases)`
(tách khỏi `nap()` vì cần pool) bắt: con trỏ trỏ vào hư không · sai khoá oracle ·
`problem_text` lệch giữa hai file. Khoá bởi `test_holdout_readiness.py` (29).

### `backend/scripts/run_holdout_ingest_chain.py` · offline · **0 API call**

Chạy **trọn** chuỗi holdout bằng MỘT lệnh: `ingest → pool → scaffold →
freeze check → coverage → readiness`. `--ghi` để ghi thật, không có thì chỉ soi
(chế độ soi **không đụng** `pool.json` — có test khẳng định).

**Vì sao gộp**: năm lệnh rời có một chỗ hỏng người dùng không thấy — chạy
`ingest --ghi` rồi **quên** `scaffold`, hoặc chạy `coverage` mà quên
`freeze_expectation_check`; pool đổi mà báo cáo không, và lần sau đọc báo cáo
là đọc một trạng thái đã chết.

**Vì sao KHÔNG gộp `seal`**: nó tiêu seed của GVHD và chỉ chạy được một lần;
để trong một lệnh chạy-hàng-ngày là mời một cú `--ghi` lỡ tay tiêu mất con dấu.
Khoá bởi `test_chuoi_KHONG_gop_seal`.

Hỏng thì in đúng ba dòng `FAILED_STAGE` · `REASON` · `FIX_REQUIRED` — không để
người đọc ngược log tìm chặng chết.

Lọc trùng `case_id` đi qua `ingest_holdout_batch.loc_trung` — trước 2026-08-28
chỗ ấy **bỏ qua im lặng**, vô hại với lô một bài nhưng là **mất bài không ai
biết** với gói 47 khối.

### `backend/scripts/make_human_copy_packet.py` · offline · **0 API call**

Sinh `PHASE7B_HUMAN_COPY_PACKET.txt` — **một** file cho toàn bộ phần con người.
Export: `PHAT` (số khối phát mỗi ô) · `DA_SOI` (ứng viên đã soi tận trang) ·
`SOURCE_GAP` · `dung_goi`.

**Xếp theo NGUỒN, không theo ô** — đó là toàn bộ lý do nó tồn tại: cái đắt của
người chép là **mở lại tài liệu**, không phải gõ thêm một đề. Gói gom 20 ô về 4
nhóm nguồn ⇒ mỗi tài liệu mở đúng một lần.

Máy prefill mọi thứ **suy ra được** (`slot` · `capability_tag` · `answer_shape`
· nghĩa vụ · thang chấm · luật sàng của ô · ràng buộc riêng) bằng dòng `#` —
`ingest` gỡ sạch dòng `#` trước khi lấy `problem_text`, nên siêu dữ liệu không
lọt vào đề. **Không** prefill `problem_text`, kể cả bản máy đã đọc từ ảnh
trang: `HOLDOUT_SOURCE_POLICY §4` — hành vi chép của người CHÍNH LÀ bước xác
minh, một bản nháp đặt sẵn ở đó chỉ mời người ta bấm qua.

Phát **dư** (47 khối cho ngưỡng 40): tỉ lệ đạt đo được ở vùng đã soi ≈25%, phát
đúng 40 là chắc hụt. **Không** hạn ngạch cứng từng ô — giao thức chỉ đòi ≥1 mỗi
ô và ≥40 tổng. `--ghi` **từ chối ghi đè** gói đã có: gói điền dở là công sức của
người, máy không dựng lại được.

### `backend/scripts/validate_human_copy_packet.py` · offline · **0 API call**

Soi gói **giữa chừng**, bao nhiêu lần cũng được. Export: `go_khoi_trong` · `soi`.

`go_khoi_trong` là mấu chốt: gói phát dư nên **khối chưa điền là trạng thái
bình thường**, trong khi `ingest` từ chối cả lô khi thấy một chỗ trống (đúng
với một lô đã nộp, sai với một gói đang điền). Nó bỏ khối còn chỗ trống, soi
phần đã điền, và **nói rõ đã bỏ mấy khối**.

Cảnh báo **ký hiệu bị rơi** (`_DAU_HIEU`): ô A06–A08 mà đề không nhắc *vuông
góc* / `⊥`, A03–A05 không nhắc *song song* / `∥`, v.v. Bắt đúng cái hỏng đã đo
được — trích PDF rơi sạch `⊥` (0 lần trong 217 trang) mà văn bản **vẫn đọc trôi
chảy**. Cảnh báo, không tự loại.

**Tách `cần chép` khỏi `reserve`** (2026-08-28): khối đã prefill `NGUỒN:` là
ứng viên máy đã xác minh, người chép phải gõ đề vào; khối để trống hoàn toàn là
**sức chứa**. Bản trước gộp cả hai nên gói 51 khối / 42 ứng viên báo *"50 còn
trống"* khi mới chép 1 — đếm sai theo hướng làm nản. Nguyên nhân là `\s*` quay
lui vô hiệu hoá lookahead `(?!<)`, khiến `NGUỒN: <…>` của khối reserve vẫn khớp;
nay **bắt giá trị rồi kiểm** thay vì lookahead.

⚠️ `PACKET_READY: YES` **không** nói đề đúng nguyên văn nguồn — máy không kiểm
được điều đó, và giả vờ kiểm được là bỏ đúng cái cổng `NGƯỜI CHÉP:` vừa dựng.

### `backend/scripts/run_holdout_data_pipeline.py` · offline · **0 API call**

MỘT lệnh cho cả tuyến: `soi gói → [sáu chặng của run_holdout_ingest_chain] → ngưỡng ≥40
→ mốc M`. Export: `MOC` · `moc_hien_tai`.

**Gọi lại `run_holdout_ingest_chain`, không chép nó**: hai bản sao của cùng dây chuyền
là hai bản sẽ trôi khỏi nhau, và cái trôi ở đây là *tập đo được niêm phong theo
luật nào*. Phần riêng là hai đầu — soi gói ở trước, ngưỡng + mốc ở sau.

**Nguyên tử, không partial**: một lỗi ⇒ không ghi bài nào. Pool ghi một nửa thì
`pool_hash` trong con dấu không còn nói được nó niêm phong cái gì. Đổi lại, gói
soi được giữa chừng miễn phí. Hỏng thì in `FAILED_CASE` (**đích danh bài**, vì
với 47 khối thì *"có lỗi ở đâu đó"* là câu không dùng được) · `FAILED_STAGE` ·
`REASON` · `FIX_REQUIRED`.

Chế độ soi cộng thêm phần *sẽ* ghi trước khi tính ngưỡng — đọc thẳng pool trên
đĩa thì ngưỡng báo `0` ngay dưới dòng coverage vừa báo `2`, hai con số cùng màn
hình cãi nhau.

### `backend/scripts/finalize_holdout_intake.py` · offline · **0 API call**

MỘT lệnh chạy **sau khi người chép xong gói**. Export: `main`. Nó **không thêm
chặng nào** — gọi lại `run_holdout_data_pipeline` rồi trả lời một câu mà dây
chuyền ấy không trả lời: *sau khi nạp, còn thiếu bao nhiêu và vì sao bài nào bị
loại*. Khoá bởi `test_bo_hoan_tat_KHONG_lap_lai_nghiep_vu_cua_duong_ong` (đo
**lời gọi**, không đo chữ — tên hàm trong docstring là giải thích).

**Vì sao đáng có**: một con số đã sai một lần — **42 ứng viên KHÔNG phải 42
`accepted`**. Báo cáo tách bạch `CANDIDATES / ACCEPTED / REJECTED` và không bao
giờ in số gộp. Thoát `1` khi chưa đủ ngưỡng nhưng **vẫn in báo cáo** (đó chính
là lúc cần nó nhất); chỉ `2` — hỏng dữ liệu — mới dừng sớm.

**Ba loại ô trống, tách riêng, vì gộp là giấu mất loại nguy hiểm nhất**: `A12`
chưa từng có nguồn (biết trước) · ô **chưa chép** (bình thường, không phải lỗi)
· **`DATA_GAP` MỚI** — đã chép mà nạp vào mất sạch, đây mới là dấu hiệu vừa
hỏng. Khi còn ứng viên chưa chép thì **không** kết luận "cần thu thêm N bài".

### `backend/scripts/scaffold_expectation.py` · offline · **0 API call**

Dựng **khung** `expectations/holdout.json` từ bài `accepted` trong pool. Export:
`dung_khung`. Chia theo **một** đường: thứ **suy ra được** máy điền
(`case_id` · `slot` · `problem_text` chép từ pool nên không bao giờ lệch ·
`oracle_ref` · `kind` từ `BANG_O`); thứ cần **phán đoán** để trống
(`nguoi_danh_gia` · `ly_do` · `trich_de` · `construction_obligations`).

**Không đoán nghĩa vụ DỰNG**: `BANG_O` chỉ định nghĩa nghĩa vụ **KIỂM**; nghĩa
vụ dựng đọc từ **động từ của đề**. Máy điền bừa vào đấy là tái lập đúng lỗi
Phase 7A.2 đi tách. Từ chối ghi đè file đã có — ghi đè một tập kỳ vọng đã soạn
là xoá phán quyết của người. Khung sinh ra **chưa nạp được**: `nap()` chặn chỗ
trống `<…>`.

### `backend/scripts/freeze_expectation_check.py` · offline · **0 API call**

Cổng **đóng băng tập kỳ vọng**, chạy TRƯỚC `seal`. Export: `kiem` ·
`bam_ky_vong`.

`geometry_expectations.nap()` kiểm được **một mình** file kỳ vọng; cổng này kiểm
thứ chỉ lộ ra khi đặt nó **cạnh `pool.json`**: bài `accepted` không có kỳ vọng
(⇒ chấm bằng tập rỗng ⇒ luôn trượt, và cái trượt ấy vào báo cáo thành *"mô hình
sai"*) · kỳ vọng mồ côi · ô lệch giữa hai file · nghĩa vụ kiểm không khớp
`BANG_O` · **nghĩa vụ DỰNG lẫn vào tập KIỂM** (cổng chống quay lại đúng lỗi
Phase 7A.2 đi tách) · con trỏ oracle trỏ vào hư không · `problem_text` lệch.
Cả bảy **không sửa được sau khi niêm phong**.

**Tách khỏi `seal` có chủ đích**: `seal` chạy **một lần** với seed của GVHD,
còn cổng này cần chạy **sau mỗi lô** lúc đang soạn — gộp hai nhịp nghĩa là muốn
kiểm kỳ vọng thì phải tiêu một seed. `--bam` in `expectation_hash` cho con dấu;
vắng file thì trả `THIẾU_FILE` chứ không trả một chuỗi trông như băm thật.

### `backend/scripts/report_holdout_readiness.py` · offline · **0 API call**

Sinh `docs/evaluation/geometry/PHASE7B_READINESS_REPORT.md` — **ảnh chụp số** của
mức sẵn sàng: environment (7 băm) · dataset (đếm theo `status`, độ phủ 20 ô, bảng
bài bị loại) · expectation · blockers. Export: `thu_thap` · `blockers` · `_md`.

**Sinh ra chứ không viết tay**, vì nó mang băm và số đếm: viết tay thì đúng đúng
một lần rồi trôi ở commit sau, và một báo cáo *sẵn sàng* nói sai về mức sẵn sàng
còn tệ hơn không có báo cáo. Khoá bởi `test_bao_cao_da_sinh_va_KHONG_TROI`.

Khác `PHASE7B_READINESS.md` — file ấy là **phân tích blocker** do người viết (vì
sao rào tồn tại, ba đường đi, cái giá từng đường). File này là **số**. Hai vai,
đừng gộp. Thoát `1` khi còn blocker.

### `backend/scripts/ingest_holdout_batch.py` · offline · **0 API call**

Nạp một **lô đề do NGƯỜI chép** thành mục `pool.json`. Export: `phan_tich` ·
`thanh_case`. Khuôn vào chỉ **ba dòng mỗi bài** (`[A14]` + đề + `NGUỒN:` +
`ĐÁP ÁN:`); script lo phần còn lại — xếp trường, gán `capability_tag` từ
`NANG_LUC`, dựng `oracle_result`, chạy `check_capability_boundary`.

**Ô tầng B dùng HAI DÒNG KHÁC: `ĐÁP ÁN NGUỒN:` + `NGOÀI PHỦ VÌ:`.** Không phải
tuỳ chọn cho đẹp — trước 2026-08-28 **B01–B06 (6/20 ô) không nạp được bằng bất
kỳ file lô nào**: khuôn lô CẤM ô B mang `ĐÁP ÁN:` (dòng ấy dựng `oracle_result`,
mà tầng B chấm bằng *từ chối trung thực*), còn `kiem_pool` lại ĐÒI mọi bài
`accepted` có `dap_an_chinh_thuc` + `ly_do_ngoai_phu`. Hai luật đều đúng phần
mình, cùng đọc một bài ⇒ chuỗi chết ở `kiem_pool` với `FIX_REQUIRED: "sửa dữ
liệu lô"` — **một việc không làm được**. Lối ra là **tách tên dòng**, không nới
dòng cũ: `ĐÁP ÁN NGUỒN:` chỉ chảy vào `dap_an_chinh_thuc`, không bao giờ thành
`oracle_result`; dùng nó ở ô tầng A thì bị chặn, và ngược lại. 5 test khoá.

**Cổng cốt lõi — dòng `NGƯỜI CHÉP:`.** Giao thức đòi đề NGUYÊN VĂN, và đã đo
được rằng **mọi kênh tự động hỏng IM LẶNG** (công cụ đọc web tóm tắt; trích PDF
rơi `⊥` — 0 lần trong 217 trang về quan hệ vuông góc). Thứ duy nhất chưa hỏng là
người mở sách đọc và gõ lại, nên **hành vi chép CHÍNH LÀ bước xác minh**: thiếu
dòng ấy ⇒ từ chối cả lô. ⚠️ Dòng ấy **do người viết** — agent tự viết là tự cấp
một chứng nhận không có tư cách cấp; `test_bo_nap_KHONG_tu_viet_dong_NGUOI_CHEP`
khoá điều đó vào docstring.

**BA CHẾ ĐỘ XÁC MINH, và TÊN DÒNG mang luôn chế độ** (`_CHE_DO`, 2026-08-29):
`NGƯỜI CHÉP:` → `human_verifier` · `MÁY CHÉP:` → `machine_verifier` ·
`SOẠN NỘI BỘ:` → `internal_author`. Đúng **một** dòng mỗi lô; hai dòng ⇒ đỏ.
Thiết kế bị bỏ: giữ `NGƯỜI CHÉP:` rồi thêm cờ `CHẾ ĐỘ XÁC MINH:` — hai mẩu
phải khớp mới đúng, mà không gì bắt chúng khớp, nên một lô chép máy vẫn ghi
được tên người thật. Trước bản này `verification_note` khẳng định *"Đề do
NGƯỜI chép nguyên văn… không qua OCR"* cho **mọi** bài — câu sinh sẵn, và nó
thành lời khai SAI ngay ở lô đầu tiên chép máy. Kèm trường
`measured_output_used_for_source_verification: false` (lời hứa nặng nhất của
tập held-out, trước chỉ nằm trong văn xuôi giao thức).

**`PHÉP CHUYỂN:` — bắt buộc ở tầng A, cấm ở tầng B.** Đáp án nguồn gần như
không bao giờ ĐÃ ở đơn vị checker: nguồn in `cos = √10/5` mà A09 nhận **cos²**;
in `V = 2a³/3` mà A14 nhận phân số với `a = 1`; kết luận *hình bình hành* mà
`parallel` chỉ nhận quan hệ hai đường. Trước dòng này `phep_chuyen` là **một
câu sinh sẵn dùng chung** (*"đáp án nguồn chép thẳng vào đơn vị checker"*) —
sai ở đúng những ca cần đúng nhất, và sai **bên trong artifact đã niêm phong**,
trong khi `seal` chỉ kiểm trường CÓ MẶT.

**`_tach_nguon` — `nguon.loai` ∈ `web` | `sach_in` | `soan_noi_bo`.** Trước
2026-08-29 cả `ten`/`url`/`vi_tri` nhận **nguyên câu trích dẫn**, nên cổng
`url.startswith("http")` xanh mà không kiểm gì. `web` đòi url thật; `sach_in`
đòi *tên sách + trang*; `KHONG_TRA_NGUOC` là trạng thái ĐỎ.

**`_nhan_trang_thai`** dựng lại `pool.__trang_thai__` TỪ `cases`. Có **hai** bộ
ghi pool song song (`ingest.main` và `run_holdout_ingest_chain`), nên sửa một bộ thì bộ
kia đè lại — sau lượt nạp 41 bài nhãn vẫn đọc *"0 accepted · 0/20 ô"*, tức mời
người sau đi thu thập thêm rồi nạp trùng.

**`curated_preseal` — ngoại lệ DUY NHẤT, có trần cứng.** Ô A12 (khoảng cách
điểm–ĐƯỜNG, hữu tỉ) không lấp được bằng nguồn công khai (3 lượt / 673 url), và
`§5③` cấm rút bù. Bài tự soạn được nhận nhưng phải mang đủ sáu dấu hiệu
(`curated_preseal` · `SOẠN-NỘI-BỘ` · `internal_author` · `loai: soan_noi_bo` ·
`han_che` · `suy_dan` ≥ 2 cách độc lập), và `kiem_pool` đặt **trần ĐÚNG MỘT**:
ngoại lệ không trần thì lối rẻ nhất để "phủ đủ 20/20 ô" là tự soạn nốt phần
khó. Biên bản: `holdout/A12_CURATED_DERIVATION.md`. Luật báo cáo đi kèm: mọi
số nêu **hai lần** — 20/20 ô và **19/20 ô (held-out thật)**.

**Cảnh báo chứ không tự loại** (phán quyết cuối là của người): trắc nghiệm 4
phương án · căn thức · tham chiếu hình vẽ không có trong văn bản · mặt cong ·
Oxyz cho sẵn toạ độ. Chặn cứng thì có: thiếu `NGUỒN`, ô A thiếu `ĐÁP ÁN`, ô B
**có** `ĐÁP ÁN` (trộn hai thang chấm), ô ứng nhiều thẻ. Khoá bởi
`test_holdout_readiness.py`.

### `backend/scripts/harvest_holdout_candidates.py` · **0 API call của hệ**

Thu **ứng viên** đề held-out từ HTML thô. Export: `soi_mot_trang` ·
`tach_khoi_de` · `go_the` · `TU_KHOA` · `LATEX`. **KHÔNG ghi vào `pool.json`** —
nó đặt đề lên bàn, `problem_text_verified` vẫn do **người** hạ.

**Vì sao có nó — hai kênh trước hỏng IM LẶNG**: công cụ đọc web đi qua một mô
hình *tóm tắt*; trích PDF tự động *rơi ký hiệu toán* (đo: `⊥` xuất hiện **0
lần** trong chuyên đề 217 trang về quan hệ vuông góc, `√ ∈ ∥` cũng 0, trong khi
`=` còn 1303 — hai thư viện độc lập cùng kết quả). Cả hai cho văn bản **vẫn đọc
như một đề bài**, mà đề mất một ký hiệu là một **bài toán khác**.

`curl` khác về **bản chất**: byte gốc, toán nằm sẵn dưới dạng LaTeX
(`\(ABCD.MNPQ\)`) — không bước nào diễn giải lại nên không bước nào làm mất.

**Ba cổng trung thực**: ① có khối *Đề bài* tách được (không ⇒ đang **đoán** đâu
là đề) · ② **không** `<img>` trong khối · ③ có dấu vết LaTeX. Cổng ② mất nhiều
nhất — phần lớn nội dung toán web tiếng Việt là **ảnh chụp**.

Sản lượng đo được (mathvn, 2026-08-27): `3883 url → 60 ứng viên → 11 có khối đề
→ 2 sạch → 0 trong ranh giới`. **Kênh đúng, nguồn cạn.** Khoá bởi
`test_holdout_readiness.py`.

### `backend/scripts/holdout_coverage_matrix.py` · offline · **0 API call**

Trả lời **một** câu: *pool held-out còn thiếu ô nào?* Không thêm bài, không chọn
bài, không chấm. Export: `HO` (7 họ nội dung) · `O_HO` (`slot → (họ, hình dạng
đáp án)`) · **`O_NGUON`** (`slot → nguồn đang nhắm`) · **`O_CHO_QUYET_DINH`**
(ô chờ *quyết định*, không chờ dữ liệu — A11·A12) · `doc_pool` · `ma_tran` ·
**`_bang_ke_hoach`**.

**`_bang_ke_hoach` sinh §1b của COVERAGE_MATRIX — bảng kế hoạch 9 cột từng ô**
(cần · thẻ năng lực · oracle · chỉ số chấm · nguồn · số bài · chặn ở · việc kế
tiếp), dẫn thẳng từ `BANG_O` + `NANG_LUC`. Nó thay một bảng **gõ tay** ở
`CANDIDATE_REVIEW §3` đã sai thật: bảng ấy khai hạn ngạch **cứng** từng ô trong
khi kế hoạch cố ý để **mềm** (`≥1` mỗi ô, `≥40` tổng). Sai kiểu ấy không cổng
nào bắt — không test nào đọc markdown — nên nguồn gõ tay bị gỡ hẳn thay vì sửa
con số. Khoá bởi 8 test ở `test_holdout_readiness.py`, gồm cả bẫy `sin²` ô
A10 và luật *"ô B không được mang chỉ số của tầng A"*.

`--md` **từ chối đường dẫn ra ngoài kho**: đường tương đối ghép vào **gốc kho**,
nên `../docs/…` — cách gõ tự nhiên khi đang ở `backend/` — từng lặng lẽ dựng cả
một cây tài liệu lạc bên ngoài repo (2026-08-28).

**Ba trục, cố ý không gộp**: `BANG_O` 20 ô là trục **thiết kế tập đo** (đã có,
không đổi) · `geometry_family` 7 họ là trục **nội dung** · `answer_shape`
(`construction`/`verdict`/`quantity`/`refusal`) là trục **cách chấm** — ba hình
dạng ấy dùng ba kiểu oracle khác nhau, nên lệch phân bố ở đây làm lệch cả ý
nghĩa của chỉ số ②.

Hai chỗ hai trục **không khít**, giữ nguyên có chủ đích và **dẫn từ ánh xạ chứ
không chép tay**: `proof_verification` có **0 ô tầng A** (chứng minh nằm lồng
trong sáu ô quan hệ A03–A08 ⇒ 7B không tách được *"chứng minh được"* khỏi *"nhận
ra được"*), và `B04` (Oxyz viết phương trình) **không thuộc họ nào** — ép nó vào
`plane_construction` thì bảng đủ chỗ mà đọc sai bản chất bài.

Sinh `docs/evaluation/geometry/holdout/COVERAGE_MATRIX.md`; thoát `2` khi còn ô
trống.

### `backend/app/simulation/semantic_program/purpose_analysis.py` · offline

Sở hữu câu hỏi **"bước nào phục vụ đáp án, bước nào là đường cụt"** — ghép
`RequestContract` (đề hỏi gì) với bao đóng phụ thuộc (mỗi đối tượng dựng từ gì).
Không sửa IR, **không thêm trường `why`**: mục đích tự khai thì không kiểm được.

**Ba nhãn, và phải tách ba**: `serves` · `redundant` · `name_mismatch`. Gộp hai
cái sau thì một ca lệch tên (hợp đồng gọi `(ABCD)`, chương trình khai
`ABCD_plane`) bị đọc thành "mô hình dựng hai bước vô ích" — vu oan cho mô hình ở
đúng chỗ ta sai. Nên `redundant` chỉ phát khi **mọi** tên trong nghĩa vụ giải
được, và `ti_le_huu_ich` trả `None` (không phải `0`) khi không đo được.

⚠️ **QUAN TRẮC, KHÔNG GÁC CỬA** — chương trình có bước thừa vẫn là chương trình
đúng. Có test cấm mọi module dưới `app/simulation` gọi nó.

## Đường sinh ngữ nghĩa `generic.semantic_program` (2026-08-20 → 21)

Spec: `docs/legacy/architecture/SEMANTIC_PROGRAM_ROUTE_DESIGN.md`.
Bất biến #31–#34 ở `ARCHITECTURE_MAP §5`.

### `backend/app/simulation/semantic_program/pacer.py` · Change impact: offline

Sở hữu **NGÂN SÁCH TRÌNH BÀY** và phép gộp khung máy → bước xem. Cố ý nằm NGOÀI
`visual_adapter` để adapter giữ song ánh `frame k ⇔ trace[k]` — có song ánh đó
thì bất biến #31 mới là định lý. Bất biến riêng của nó (#32): các đoạn phân hoạch
đầy đủ, không chồng lấn, **không sinh khung mới**. Chạm trần ⇒ hạ mức chi tiết,
KHÔNG cắt.

### `backend/app/simulation/geometry/curved.py` · offline

⚠️ **HAI THANG TRỤC — đọc trước khi đụng bất kỳ phép kiểm nào dùng `L`.**
`huong_truc` cố ý trả hai thứ khác THANG: `truc` (`|u| = h`) khi khối khai bằng
ĐIỂM, `HUONG_TRUC_CANONICAL` (`|u| = 1`) khi khai bằng VÔ HƯỚNG. Nên
`L = (p−anchor)·u/(u·u)` là **tỉ lệ** `0…1` ở nhánh đầu và **khoảng cách tuyệt
đối** `0…h` ở nhánh sau.

Đây là cái bẫy đắt nhất của module: một biểu thức đọc như *"phần còn lại"*
(`1 − L`) chỉ có nghĩa ở một nhánh, và ở nhánh kia nó âm.
`CURVED_SCALAR_AXIS_SCALE_REPAIR` (2026-09-07) đã trả giá đúng chỗ ấy — hình
trụ khai bằng `(bán kính, chiều cao)` **không bao giờ** cắt ra được elip, và
lỗi ấy làm một lượt đo phải dừng trước provider.

**Quy tắc rút ra**: mọi đại lượng của một phép kiểm phải ở **CÙNG hệ đơn vị**,
và hệ đơn vị của module này là **ĐỘ DÀI²** — `d2` so với `height_sq` ở đường
tròn, `duoi_sq`/`h_half_sq`/`_con_cho_toi_day_tren` ở đường elip. Chỉ đổi sang
thang TỈ LỆ khi công thức thật sự cần (`_ti_le_doc_truc`, cho nón), vì phép đổi
ấy đòi `h` hữu tỉ và sẽ từ chối hình trụ chiều cao vô tỉ — thứ hiện đang cắt
được chính xác.

Cổng parity: `tests/geometry/test_curved_scalar_axis_scale.py` — 4 ca parity,
8 ca biên, bất biến tỉ lệ, 5 phép tiêm.

**KHỐI CONG CÓ BIÊN** — cầu · trụ · nón trên **MỘT** thẩm quyền. Thêm
2026-09-03 (Phase 2 của `CURVED_GEOMETRY_FOUNDATION_DESIGN`). Nằm giữa `kernel`
và `measure`: nhập `exact` + `kernel` + `radical`, và `simulation_state`/
`geometry_exec` nhập nó. Cùng vai `section.py` — một HỌ hình học, một module.

Xuất `Circle3` (tâm ℚ³ · pháp tuyến ℚ³ · `radius_sq` ∈ ℚ, **luôn > 0**) ·
`CurvedSolid(kind, anchor, apex_or_top, rim_point, radius_sq_khai,
height_sq_khai, pose_canonical)` · `KhoiCong` · **`KHOI_CONG`**
(bảng ba hàng — thẩm quyền DUY NHẤT của loại khối) · **`GOC_CANONICAL`** ·
**`HUONG_TRUC_CANONICAL`** · `intersect_plane_curved` ·
`the_tich` · `dien_tich_mat_cong` · `dien_tich_hinh_tron` · `ban_kinh` ·
`binh_phuong_ban_kinh` · `PI` · tám mã lỗi riêng ·
`khong_sinh_diem_tren_mat_cong`.

⚠️ **`Ellipse3` + `intersect_plane_curved_ellipse` + `dien_tich_elip`** (thêm
2026-09-07, `CURVED_MISSING_FAMILY_ROADMAP_AND_OBLIQUE_CYLINDER_ELLIPSE_
FOUNDATION`) — thiết diện XIÊN của **hình trụ**.

`Ellipse3(center, normal, major_dir, minor_dir, semi_major_sq, semi_minor_sq)`:
**mọi trường ở ℚ**. Bán trục giữ dạng BÌNH PHƯƠNG (cùng mẹo `Circle3.radius_sq`
— bán trục có thể vô tỉ, bình phương thì không); hai PHƯƠNG trục ở ℚ³ vì chúng
là tích có hướng của vectơ hữu tỉ (`minor_dir = u × n`, `major_dir = n ×
minor_dir`) và **cố ý chưa chuẩn hoá độ dài** — chuẩn hoá đá chúng khỏi ℚ³,
renderer làm ở biên hiển thị.

Công thức dẫn từ `u` và `n`: `b² = r²`, `a² = r²|n|²|u|²/(n·u)²`. `S = π√(a²b²)`
— nhân TRONG căn, không `√a²·√b²` (hai căn riêng là hai hạng tử phải hợp nhất).

**Bao đóng V1 hẹp có chủ đích**, hai mã mới: `ERR_ELIP_NGOAI_BAO_DONG`
(∥ trục · ⊥ trục — **nêu tên** `intersect_plane_curved` · cầu · nón) và
`ERR_ELIP_CAT_DAY` (elip bị một đáy cắt ⇒ cung elip ghép cung tròn, không phải
elip đầy đủ). Nón xiên **chưa phân xử** (elip/parabol/hyperbol tuỳ độ dốc).

⚠️ **`nghia_vu_area_la`** (thêm `CURVED_OBLIGATION_SURFACE_ALIGNMENT`,
2026-09-05) — nghĩa vụ `area` của khối này THỰC RA là lượng đo nào. `ball` →
`"lateral_area"`; trụ và nón → `None`. Lý do là hình học: mặt cầu **không có
đáy** nên "diện tích mặt cầu" và "diện tích mặt cong" là cùng một số `4πR²`,
còn `S_tp = S_xq + S_đáy` của trụ/nón thì không. Đọc qua
`measure_contract.nghia_vu_chinh_tac`, và **cả cổng phủ lẫn hậu điều kiện gọi
cùng helper ấy** — hai consumer trôi khỏi nhau là thứ
`test_F_hai_consumer_cung_goi_MOT_helper` khoá bằng quét AST.

⚠️ **BA CỘT NĂNG LỰC của `KhoiCong`** (mở rộng 2026-09-05,
`CURVED_CONSTRUCTION_GROUNDING_FOUNDATION`): `khai_bang_ban_kinh` ·
`can_chieu_cao` · `cho_pose_canonical`. Validator, thẻ văn phạm, static checker
và capability fingerprint đều **dẫn** từ ba cột này — không tầng nào được mọc
một dãy `if ball / if cylinder / if cone` riêng (`test_04c` cấm, và cấm đúng).

⚠️ **`height_sq_khai` là song sinh của `radius_sq_khai`**, và cần vì cùng lý do:
đề *"trụ bán kính 7, chiều cao 10"* không đặt tên điểm nào nên không có
`apex_or_top` nào dựng được; giữ **bình phương** vì `h = √7` không hữu tỉ trong
khi `h² = 7` thì có. `radius_sq` và `height_sq` mỗi cái có **một cửa duy nhất**,
bất kể khai bằng cách nào.

⚠️ **`truc` ≠ `huong_truc`.** `truc` là vectơ MANG độ dài (chỉ có khi biết
`apex_or_top`); `huong_truc` là HƯỚNG, luôn dựng được. Khai bằng chiều cao thì
`truc` không tồn tại trong ℚ³ nhưng hướng thì có — và hướng là thứ duy nhất mà
`axis` và mặt đáy cần.

⚠️ **POSE CANONICAL là hệ quy chiếu TRÌNH BÀY, không phải dữ kiện.** Dùng khi
đề chỉ cho vô hướng. Nó **không bao giờ** vào bộ nhớ ngữ nghĩa dưới một cái
tên — không tên ⇒ không `distance(O, X)` nào viện tới được ⇒ nó không thể thành
chứng cứ cho một phép đo. `pose_canonical` khai TƯỜNG MINH thay vì suy từ
`anchor == gốc`, vì một đề hoàn toàn có thể cho tâm đúng ở gốc toạ độ.

⚠️ **KHAI BẰNG BA ĐIỂM HỮU TỈ, không bằng (trục, bán kính).** Khai `(d, r)` thì
để dựng bất cứ thứ gì trên vành phải tìm `v ⊥ d, |v| = r` — với `d = (1,1,1)`
vectơ vuông góc hữu tỉ gần nhất có `|v| = √2`, và thiết diện qua trục rời ℚ³.
Ba điểm thì mọi toạ độ ở lại ℚ³ **kể cả khi bán kính vô tỉ và trục xiên**. Bán
kính được phép vô tỉ vì nó là ĐẠI LƯỢNG, qua `sqrt_rational` ở đúng biên đo.

Hệ quả: **thiết diện qua trục KHÔNG cần phép dựng mới** — `divide_segment(A, O,
"2")` cho điểm xuyên tâm đối, `construct_polygon` nối, `measure area` đo.

⚠️ **KHÔNG sinh điểm trên mặt cong.** Giao *đường thẳng* với mặt cong cho toạ độ
trong `ℚ(√Δ)³`; phép ấy không tồn tại và `khong_sinh_diem_tren_mat_cong` là lời
từ chối chung. `intersect_plane_curved` khai trả `circle3` và **chỉ** trả
`circle3` — ca tiếp xúc / qua đỉnh nón / mặt phẳng xiên / qua trục đều từ chối
có mã, và mỗi lời từ chối **nêu tên phép dựng đúng** đã có sẵn.

Mã lỗi tách hẳn khỏi `section.py`: `MALFORMED_CURVED_SOLID` cho neo hỏng thật,
`CURVED_SECTION_OUTSIDE_V1_CLOSURE` cho khối LÀNH mà kết quả ngoài biểu diễn —
gộp hai thứ ấy là lặp lỗi `SECTION_COPLANAR_EDGE_GAP` đã phải đi sửa.

Phép đo: `V` và `S_mặt cong` nằm **trong bảng** `KHOI_CONG` (callable mỗi hàng),
`geometry_exec` chỉ tra. **KHÔNG có `surface_area` toàn phần**: `S_tp` nón
`= πrl + πr²` có hai căn thức khác nhau, miền số từ chối tổng ấy.

IR: `+2 MemoryType` (`circle3`, `curved_solid`) · `+1` câu lệnh
(`construct_curved_solid`) · `+1` biểu thức · `+2` lượng đo (`radius`,
`lateral_area`). **Không** `height`/`slant` — chúng là `distance` giữa hai điểm
CÓ TÊN. **0 checker mới** (taxonomy nghĩa vụ đã niêm phong).

Cảnh: `RENDER_HINT` `+circle` `+curved_solid` — HAI loại vẽ cho BA hình.
Payload chở tham số (`curved_kind`, ba điểm neo, `radius_sq`, `height_sq`) và
**không** chở `vertices`/`faces`: lưới của renderer không có đường đi ngược lên
phép đo.

Tests: `tests/geometry/test_curved_foundation.py` (63)

### `backend/app/simulation/geometry/metric.py` · offline (exact-dimensions)

**METRIC CỦA KHUNG** — bố cục chương trình là khung AFFINE ℚ³; độ dài theo ma trận Gram hữu tỉ G (`Metric`: `dot`,
`vector` = G⁻¹n, `covector` = Gv, `det`, `as_json`; từ `hybrid-pre-main-hardening` chính kiểu `Metric` từ chối G không đối
xứng / không xác định dương — `METRIC_NOT_EUCLIDEAN`). Một metric mỗi lượt chạy, giữ trong context (`using`);
mặc định `None` = đồng nhất và mọi helper (`dot`, `norm_sq`, `normal_vector`, `plane_covector`, `conorm_sq`,
`area_sq_from_cross_sum`, `volume_det_factor_sq`) trả ĐÚNG biểu thức cũ của kernel. `gram_from_lengths` — G duy nhất
từ bốn điểm khung độc lập affine + sáu độ dài² (G = E⁻ᵀKE⁻¹, Sylvester, tự kiểm sáu cạnh); `require_euclidean` — khối
cong và hai hàm thể tích ngoài đường sản phẩm từ chối dưới metric khác đồng nhất (`METRIC_REQUIRES_EUCLIDEAN_CHART`).
Người gọi: `kernel` (chiếu, mặt ⊥ đường), `predicates` (⊥), `measure` (khoảng cách, góc, diện tích),
`geometry_exec.volume_polyhedron` (× √det G), `quantity_annotations`, `display_names`, `assumption_gate` (T8,
`_ap_do_dai`, `do_luong_cua`, `_chay`), `route.verify_and_compile`, `ai/pipeline._dung_scene3d` (+ `scene.chart_metric`).
Tests: `tests/geometry/test_exact_dimensions.py`.

`assumption_gate.py` (exact-dimensions): `kich_thuoc_t8` (b², h², l² do ĐỀ cố định — một thẩm quyền cho T8 và metric),
`do_luong_cua(de, prog)` (metric khung dẫn xuất từ đề; `None` khi Euclid đồng nhất hoặc không thuộc họ), `_doc_de`.
`segment_relation.py`: `_HET_DO_DAI` — terminator chung của mọi bộ đọc độ dài (không đọc vế đầu của `1 + √2`).

### `backend/app/simulation/geometry/radical.py` · offline

**MIỀN SỐ CHÍNH XÁC MỞ RỘNG** — `he·π^mu·√can` với `he ∈ ℚ`, `can` nguyên dương
phi chính phương, `mu ∈ {0,1}`. Module ĐÁY: chỉ phụ thuộc `fractions`/`math`/`re`,
nên nó nằm dưới cả `exact.py` và không đảo chiều bốn tầng
`exact → predicates → kernel → measure`.

Xuất `Radical` · `ExactNumber = Fraction | Radical` (**thẩm quyền duy nhất** của
union này — module khác import từ đây, không tự khai lại) · `radical()` (cửa DUY
NHẤT vào `Radical`, luôn chuẩn hoá) · `sqrt_rational()` · `square/negate/sign/
times_rational/divided_by_rational/add/multiply` · `to_json/from_json/parse_exact/
display` · `is_exact_number` · `MAX_RADICAND` · `PI_EXPONENT_DOMAIN` ·
`RadicalDomainError`.

⚠️ `parse_exact` **đọc được π từ 2026-09-03 chiều** (`VOLUME_VERIFICATION_BRIDGE`).
Văn phạm `_MAU_CAN` trước đó CỐ Ý đóng với π, và lời chú thích nêu rõ tiền đề:
*"chưa phép đo nào sinh ra π"*. Tiền đề ấy chết từ Phase 2 mà không ai soát lại,
nên đáp số mong đợi của MỌI bài khối cong (`params["value"]` là ô STRING) rơi về
`None` = *"không có gì để so"* — cổng C₂ **fail OPEN** trên đúng họ bài đó. Nay
văn phạm đọc đúng thứ `display()` viết ra; vòng tròn `display → parse_exact →
display` khoá ở `test_volume_verification.py`.

**π thêm 2026-09-03** (`EXACT_MEASURE_FOUNDATION`, Phase 1 của
`CURVED_GEOMETRY_FOUNDATION_DESIGN`). `mu` mặc định `0`, nên `Radical(he, can)`
cũ vẫn dựng đúng số cũ và so BẰNG với số dựng sau. `PI_EXPONENT_DOMAIN = (0, 1)`
**cố ý hẹp**: mọi đại lượng cong THPT có `mu = 1`, không cái nào có `mu = 2`, và
không phép đo nào chia cho một đại lượng chứa π. `multiply` cộng số mũ và từ
chối khi ra ngoài miền; `square` từ chối mọi `mu ≠ 0` (`(π√5)² = 5π²`) — trả một
`Fraction` đúng-hệ-số mà sai-giá-trị sẽ làm bộ chấm nói PASS.

⚠️ **π đi vào ĐẠI LƯỢNG, không đi vào TOẠ ĐỘ.** `Vec3` vẫn là ℚ³ và `hf()` vẫn
từ chối mọi thứ không hữu tỉ. Khoá bởi `test_pi_exact_domain.py::test_N10_*`.
**Chưa phép đo nào sinh ra π** — nó là nền cho Phase 2, `CURVED_GEOMETRY_SUPPORT
= NONE`.

**Bất biến chính tắc**: một số có ĐÚNG MỘT cách viết. `√8` **là** `2√2`; `0·√2`,
`3·√1`, `2·√4`, `0·π·√5`, `π√4` không tồn tại (đã về dạng chính tắc lúc dựng).
Điều kiện về `Fraction` là **`can == 1` VÀ `mu == 0`**, không phải `can == 1` một
mình — `2π` có `can == 1` mà không hữu tỉ. Không có bất biến này thì phép so bằng
của bộ chấm nói dối dù số học đúng.

Mirror TS: `hienSo` + `ExactNumberJson` (kèm `pi?: number`) ở `scene3d-model.ts`.
`to_json` **bỏ** trường `pi` khi `mu == 0` ⇒ payload cũ không đổi một byte.

`sqrt_rational` **không có nhánh thất bại**: `√(p/q) = √(p·q)/q` đưa toàn bộ
phần vô tỉ về một số nguyên rồi rút bình phương ra khỏi nó. Đó là lý do
`GEOMETRY_IRRATIONAL_RESULT` biến mất khỏi đường khoảng cách (2026-08-31) — vấn
đề chưa bao giờ là tính được hay không, nó là BIỂU DIỄN.

⚠️ **RANH GIỚI CỦA MIỀN, cố ý không mở**: `add` chỉ cộng khi **cùng căn thức VÀ
cùng số mũ π** — `√2 + √3`, `π√5 + π`, `π + 1` đều từ chối. Hệ quả thật phải
khai: `S_tp` nón `= πrl + πr²` **không** viết được. Đó không phải giới hạn mới,
nó là `√2 + √3` lộ ra ở chỗ khác. Mở tổng tuỳ ý là bước đầu tiên của một CAS, và
một CAS nửa vời sai ở chỗ không ai kiểm. `parse_exact` dùng văn phạm HẸP
(`sqrt(n)`, `k*sqrt(n)`, `sqrt(n)/m`, `k*sqrt(n)/m`) — **không eval**, không
parser biểu thức, và **cố ý KHÔNG mở cho π**: không tập đo nào có đại lượng chứa
π, nên mở là viết một cửa chưa ai đi. Không có `divide` tổng quát và không có
`sqrt(π)` — cùng lý do. Trần `MAX_RADICAND` để từ chối rõ ràng thay vì treo.

Tests: `tests/geometry/test_radical_domain.py` (66) · `test_radical_distance.py`
· `test_pi_exact_domain.py` (34 — miền π, và **ranh giới toạ độ ℚ³**)
(42, năm năng lực × đo/chấm-đúng/chấm-SAI-được) · `test_radical_end_to_end.py`.
Mirror TS: `hienSo` + `ExactNumberJson` ở `scene3d-model.ts`.

### backend/scripts/probe_dihedral_synthesis.py (retired in Hybrid cutover) · ⚠️ TIÊU QUOTA THẬT

Phép thử **NĂNG LỰC**, không phải phép thử mô hình: *một dạng bài MỚI có bắt
buộc kéo theo CODE MỚI không?* Gửi đề góc nhị diện chưa từng có template/dataset
nào, để mô hình tự tìm phân rã. Prompt (`geometry_program_generator.md`) **không
nhắc nhị diện, không nhắc `project_onto`** — kiểm bằng `grep`, đó là điều kiện
của phép đo (`§6`).

Ngân sách chặn ở **2 lượt/đề** (1 tổng hợp + 1 sửa) dù sản phẩm cho 3
(`MAX_SEMANTIC_PROGRAM_ATTEMPTS`) — chặn ở script, KHÔNG sửa hằng số sản phẩm.
Đếm `attempts` và `http_calls` RIÊNG: lượt vượt trần bị chặn *trước khi gửi* nên
không tiêu token, gộp hai con số là báo cáo thổi phồng chi phí.

Bộ kiểm `_kiem_phan_ra` xác minh **ĐỊNH LÝ, không phải cách viết**: có cạnh
chung · hai đường cùng ⟂ nó · mỗi đường nằm trong một mặt khác nhau. Cố ý KHÔNG
hỏi *"mô hình có gọi `project_onto` không"* — hỏi thế là chấm theo hình dạng
chương trình, và lượt live đã chứng minh vì sao điều đó sai: ca thành công dựng
`AB ⟂ BC` bằng tam giác vuông có sẵn, **không** dùng `project_onto`, và một
guard soi cách viết sẽ đánh trượt oan một lời giải đúng hơn cả bản viết tay.

Đã chứng minh đỏ được: chương trình "đo thẳng góc giữa hai MẶT" cho cùng con số
nhưng nhận FAIL — nó không phải một phép DỰNG. Artifact:
`docs/evaluation/geometry/dihedral-probe/`, từ chối đè lượt cũ.

### `backend/app/simulation/geometry/measure.py` — `area_polygon` · `area_section`

**MỘT thẩm quyền toán học cho diện tích phẳng.** `S = ½·|Σ Pᵢ × Pᵢ₊₁|`, chính
xác, `Fraction` hoặc `Radical`. Thêm 2026-09-03 (`EXACT_MEASURE_FOUNDATION`) —
đóng lỗ duy nhất mà `CURRENT_ARCHITECTURE_GAP_AUDIT` tìm thấy ở **cả hai** tầng
(IR lẫn kernel). **Không cần mở miền số**: cộng các tích có hướng trong ℚ³ xong
mới lấy MỘT căn.

⚠️ **THỨ TỰ PHÉP TOÁN LÀ ĐIỀU KIỆN TỒN TẠI, không phải tối ưu.** Cộng diện tích
từng tam giác thì mỗi hạng tử đã là một căn, và `radical.add` từ chối tổng nhiều
căn khác căn thức — cách ấy hỏng ở đúng những đa giác thú vị nhất (thiết diện
lục giác `3√3`). Khoá bởi `test_area_polygon.py::test_A2/test_A5`.

`area_section` là **adapter ≤3 câu lệnh**, uỷ quyền cho `area_polygon`; giữ
NGUYÊN thứ tự đỉnh `cross_section` dựng ra (thứ tự ấy **là** biên). Khoá bởi
`test_MOT_tham_quyen_toan_hoc` — nó cấm luôn cả việc đẻ `area_triangle`/
`area_quad` và cấm `sort` trong adapter.

Đồng phẳng thì **kiểm, không giả định** (dùng lại `predicates.coplanar`, so BẰNG
trên `Fraction`). Đa giác suy biến (thẳng hàng) trả **0** — đó là câu trả lời
đúng; từ chối ở đây là đặt luật thẩm định vào một phép ĐO, sai thẩm quyền
(`exec_construct_polygon` mới là nơi quyết dãy đỉnh có hợp lệ không).

IR: `measure_contract.BANG_PHEP_DO["area"]` nhận `polygon3` · `section`, một
toán hạng. **Không** nhận `solid`: diện tích toàn phần là đại lượng khác, và
tổng diện tích các mặt rơi đúng vào tổng nhiều căn thức bị từ chối.
Tên hiển thị: `_CACH_GOI["measure.area"]` → *"Diện tích …"* / `S(…)`.

Tests: `tests/geometry/test_area_polygon.py` (19) ·
`tests/geometry/test_measure_area_ir.py` (12 — đi HẾT đường IR, không chỉ kernel)

### `backend/app/simulation/geometry/measure.py` — `cos_between_vectors`

Góc CÓ DẤU, chính xác. `cos = sign(u·v) · √(cos²)`. Cố ý KHÔNG tính
`dot/(|u||v|)` trực tiếp: mẫu số là tích HAI căn thức, nằm NGOÀI miền `a·√b`;
đi vòng qua `cos²` (hữu tỉ) giữ mọi phép trung gian trong ℚ. Thứ tự phép tính ở
đây không phải chuyện phong cách.

`cos = 0` trả `Fraction(0)`, không phải `0·√b` — miền số chính tắc.

**Thẩm quyền của HƯỚNG nằm ở validator, không ở kernel.** Runtime thấy
`vector3` và `point3` cùng là `Vec3`, nên chỉ tầng KHAI phân biệt nổi.
`angle_cos` trên `line3` bị từ chối kèm lời dạy lại ở HAI cổng —
`validator._check_value_expr` và `ir_static_check._KIEU_DO`. Hai cổng phải nói
CÙNG một luật; lệch nhau thì mô hình nhận hai lời khuyên trái ngược (đã xảy ra:
`vector3` vào bảng SINH RA mà quên bảng ĐƯỢC NHẬN, giết cả 4 ca live).

Sinh vectơ: `vector_from_points` — hoàn thiện một KIỂU ĐÃ KHAI mà không có nơi
sinh. KHÔNG phải đại số vectơ (không cộng/nhân/tích có hướng), và cố ý VẮNG
khỏi `PointExpr`: nó trả `Vec3` cùng lớp với điểm, nên `construct_point` nhận
nó là dựng ra một "điểm" thật ra là một PHƯƠNG. Tests: `test_signed_angle.py`.

### `backend/app/simulation/semantic_program/contract.py` — `declare_point`

Khai điểm GỐC ngay trong `statements`, được **NÂNG** về `memory_declarations` ở
biên phân tích (`SemanticProgramSpec._nang_declare_point`, `mode="before"`).

Vì sao tồn tại: IR vốn CÓ chỗ khai điểm gốc, nhưng mô hình viết theo DÒNG THỜI
GIAN nên nói *"đặt A tại gốc"* như một BƯỚC và với tay sang `construct_point` —
câu lệnh duy nhất trong `statements` có chữ "point". 3/4 ca live đốt trọn lượt
tổng hợp đầu tiên vì đúng chỗ ấy. Ma sát BỀ MẶT, không phải lỗi ngữ nghĩa.

⚠️ **KHÔNG ép kiểu âm thầm.** `construct_point`+toạ độ → khai báo là phép ánh xạ
**không bảo toàn xuất xứ** (`construct_point` không có trường nào chở
`model_assumption`/`source_fact_id`), nên nó đẻ ra điểm gốc KHÔNG xuất xứ — đúng
thứ `grounding_gate` sinh ra để chặn. Vì thế `declare_point` là câu lệnh THẬT
mang đủ hai kênh xuất xứ; grounding vẫn hỏi đúng câu nó vẫn hỏi, có test khoá.

⚠️ **Trùng tên thì GỘP, không báo lỗi.** Mô hình khai `A` ở cả hai chỗ là nói
cùng một điều hai lần, không mâu thuẫn. Bản đầu thêm một khai báo thứ hai rồi
để phép kiểm trùng tên bắt — tự dựng lỗi rồi tự bắt, và nó thống trị 3/4 ca ở
lượt live kế tiếp. Nay điền vào chỗ TRỐNG, không đè giá trị đã có.

Hai chuẩn hoá cùng khuôn ở file này: `description` > 1000 ký tự thì **CẮT** chứ
không từ chối (nó đi đúng một chỗ — envelope hiển thị — nên để một trường TRÌNH
BÀY phủ quyết một chương trình đúng là sai tầng); `arith.op = "/"` thì **TỪ CHỐI
CÓ DẠY**, cố ý KHÔNG alias sang `//` vì hai phép không 1:1
(`Fraction(1)//2 == 0`) và alias sẽ biến chương trình ĐÚNG thành SAI CÂM.

Tests: `test_ir_ergonomics.py` · `test_offline_replay.py`.

### `backend/tests/semantic_program/test_type_authority.py` · offline

Guard chống trôi bảng kiểu, đọc **AST** của `eval_geometry_expr` rồi so với
`_CHU_KY`/`_KIEU_DO`. Chú thích trong `ir_static_check` từng khai một guard tên
`test_chu_ky_phu_het_bieu_thuc_hinh_hoc` **chưa bao giờ tồn tại** — một lời hứa
trong chú thích không chặn được gì, và bảng đã trôi thật hai lần (`section`,
rồi `vector3` giết cả bốn ca live). `validator._BIEU_THUC_HINH_HOC` nay DẪN
XUẤT từ `_CHU_KY`, nên thêm một biểu thức chỉ phải sửa MỘT bảng.

### `backend/app/simulation/semantic_program/transport.py` · offline

**BIÊN VẬN CHUYỂN** — thẩm quyền DUY NHẤT biến giá trị runtime thành giá trị
JSON trên đường ra khỏi backend. Ba hàm cho ba câu hỏi khác nhau:

  `to_transport`  cấu trúc cho MÁY      `{"kind":"radical","coefficient":…}`
  `to_display`    một SCALAR cho NGƯỜI  `"3√2/5"`
  `to_cell`       phần tử tập hợp       số/căn/điểm → chữ; hàng bảng giữ cấu trúc

Tách vì frontend làm `String(v)` trên `value_box.value` và từng `items[i]` —
nhét một dict vào đó là in ra `[object Object]`. Nên `value` giữ SCALAR và cấu
trúc đi ở trường song song `exact`, cùng khuôn `scene3d.quantity`.

⚠️ **FAIL CLOSED, không `str()`.** Kiểu chưa đăng ký thì NÉM kèm `ERR_KIEU_LA`.
Fallback `str()` che mất hợp đồng kiểu: nó biến một lỗi thiết kế thành một
chuỗi trông hợp lệ, và lần sau không ai biết dữ liệu mất hình dạng ở đâu.

`check_envelope_transport(envelope)` là cổng, gọi ở `route.py` **TRƯỚC**
`check_learner_surface` (có test khoá thứ tự). Hai cổng vì hai câu hỏi: bề mặt
học sinh hỏi *"học sinh có thấy đủ không"*, cổng này hỏi *"có ra khỏi backend
được không"*. Gộp lại thì một hôm ai đó nới cổng vì lý do sư phạm sẽ vô tình mở
đường cho một `Vec3` đi tới `json.dumps`.

Bug nó bịt (GENERALIZATION_MATRIX 2026-08-31): `visual_adapter` đặt thẳng
`Vec3`/`Fraction`/`Radical` vào envelope; `main.py` serialize để ghi cache SAU
KHI mọi cổng đã báo PASS ⇒ HTTP 500 không địa chỉ. Tests:
`test_transport_boundary.py` (24 ca, gồm replay chương trình AI thật đã lưu).

### `backend/tests/source_scan.py` · offline

Bản sinh đôi phía Python của `frontend/src/test-source.ts`: bóc docstring +
chú thích **bằng AST** trước khi guard quét mã. `than_ma(hàm|đường_dẫn)` và
`con_du(ma, moc)` (rỗng-là-hỏng). Dùng AST chứ không regex vì Python có
docstring — một biểu thức chuỗi ở vị trí câu lệnh — mà regex không phân biệt
được với chuỗi dữ liệu.

Lớp lỗi nó bịt đã lặp **năm lần**: guard *"không được dùng Y"* đỏ vì chính câu
giải thích rằng nó không dùng Y (`scene3d-page` · `canvas-first-shell` ·
`test_live_session_api` · `live-classroom` · `test_spatial_distance` với
*"`int(n**0.5)**2 == n` thì sai"*). ⚠️ KHÔNG dùng khi thứ bị cấm không được
phép xuất hiện kể cả trong lời bàn — ở đó quét cả chú thích mới đúng.

### `backend/app/simulation/semantic_program/pipeline_adapter.py` · offline

Thẩm định → thực thi tất định → dựng khung → phân nhịp → **envelope**. Xuất
`SIMULATION_ID = "generic.semantic_program"` (khớp nối giữa hai bờ — gõ lệch là
im lặng hỏng) và `compile_semantic_program_to_envelope`.

Xuất thêm **`validate_semantic_envelope_config(config) -> str | None`** — cổng
HÌNH DẠNG cho envelope đã biên dịch, đặt ở đây vì file này *sở hữu* hình dạng
ấy. Nó là bản sao tiếng Python của `validateSemanticConfig`
(`frontend/src/simulations/domains/semantic/model.ts`); chống trôi bằng CÙNG một
bộ ca ở hai bờ (`tests/semantic_program/test_envelope_config_gate.py`). Bẫy chỉ
có ở bờ Python: `bool` **là** `int`, nên `frame_lo: False` lọt thành `0` nếu
không chặn thẳng.

`validate_semantic_envelope_config` được giữ lại làm hàm kiểm hình dạng envelope
tuyến ngữ nghĩa `generic.semantic_program`. (`HISTORICAL_REMOVED`: lời gọi từ
`classroom_router._validated_envelope` — tuyến lớp học đã gỡ ở V1 Option B). Tuyến
ngữ nghĩa KHÔNG nằm trong `CATALOG`, nên khi từng phục vụ giao bài nó không dùng
được `CATALOG[sim_id].validate` và cần hàm kiểm riêng không chuẩn hoá lại config
(vì config tuyến ngữ nghĩa là artifact đã biên dịch, không có dạng chính tắc để quy về).

### `backend/app/simulation/semantic_program/obligations.py` · offline

Sở hữu **taxonomy nghĩa vụ ngữ nghĩa** (Tin học 11 kind + hình học 9 kind) +
`SEMANTIC_PRESCRIBED_PROCEDURES`. `section_matches` thêm 2026-08-30 — nghĩa vụ
CẤU TRÚC, nhóm thứ ba bên cạnh quan hệ và đại lượng (`coverage_gate.
_CAU_TRUC_HINH_HOC`): nó không có witness, hai toán hạng nằm ở `params.solid` và
`params.plane` và cổng đòi **cả hai** phải được dựng ra.
Khoá vào HỆ KIỂU của IR, **không** vào catalog — số target là mở, số kiểu dữ liệu
thì đóng. Đóng băng trước SEALED; khoá bởi `test_taxonomy_frozen.py`, trong đó có
danh sách bốn nghĩa vụ **cố ý loại** kèm lý do.

### `backend/app/simulation/semantic_program/analyze_contract.py` · offline

Sở hữu **schema `analyze`** (thứ mô hình THẬT SỰ nhìn thấy) + `build_request_contract`.
Export thêm 2026-08-30: `_THAM_SO_LA_TEN` · `_canonical_ten`.

⚠️ **Schema ở đây quyết định câu nào NÓI ĐƯỢC.** Trước 2026-08-30, `witness` là
`STRING` không nullable và nằm trong `required`, nên "nghĩa vụ này không có
witness" là một câu **không biểu diễn được** — lượt live `geo_03` cho ra chuỗi
`"null"` rồi C₁a bác vì `null` không phải tên biến nào. Lỗi HỢP ĐỒNG, không phải
lỗi mô hình. Nay `nullable: True` **và vẫn trong `required`**: "không có" nói
được, còn "quên" vẫn bị bắt.

Cùng lượt, thêm `solid`/`plane` vào schema: `check_section_matches` đọc hai
trường ấy, mà analyze không có đường phát ra chúng — checker mạnh nhất của miền
hình học **chưa từng chấm được lần nào qua đường sản phẩm**.

`_THAM_SO_LA_TEN` (`witness` · `wrt` · `solid` · `plane`) là những tham số bị TRA
NHƯ MỘT CÁI TÊN. Chuỗi rỗng nghĩa (`null`, `none`, `-`, …) bị bỏ ở BIÊN — luật
là *tham số trỏ tới một vật phải là một định danh*, không phải bản vá cho một ca.
Test: `tests/geometry/test_section_witness_contract.py` (22).

### `backend/app/simulation/semantic_program/request_contract.py` · offline

Sở hữu **hợp đồng yêu cầu đã đóng băng** (`frozen=True`). Đây là chỗ luật "stage
sinh không được khai lại nghĩa vụ" trở thành bất khả thay vì lời dặn. Ghi rõ giới
hạn: separation of responsibility, **không phải** independent oracle.

### `backend/app/simulation/semantic_program/plane_equation.py` · offline

Đọc **PHƯƠNG TRÌNH MẶT PHẲNG** từ câu văn của đề rồi phát `SourceInvariant`.
Xuất `KIND` (`plane_equation`) · `KIND_CHUA_GIAI` (`plane_equation_unresolved`,
trạng thái **CHẶN**) · `doc_ve` · `doc_phuong_trinh` · `bat_bien_mat_phang` ·
`tuong_duong`. Thêm 2026-09-07 (`PLANE_FROM_EQUATION_REPRESENTATION`).

**Vì sao tầng này phải tồn tại**: `construct_plane_from_equation` nhận bốn hệ
số là **hằng viết thẳng trong câu lệnh**, mà `check_grounding` chỉ soi
`memory_declarations` — nên bốn con số ấy đi qua nó không bị hỏi câu nào, và
bốn con số ấy xác định một VỊ TRÍ. Phép gác không thể là `source_fact_id` của
mô hình (một chuỗi mô hình tự đặt); nó là dữ liệu **server tự đọc từ đề**, so
tỉ lệ chính xác với mặt phẳng trong trạng thái cuối. Checker nằm ở
`postconditions.check_source_invariants`; nó hỏi **trên HÌNH**, nên phủ luôn
đường dựng `construct_plane` qua ba điểm.

⚠️ **Ngưỡng hẹp ở BA chỗ, và chỗ thứ ba đã trả giá**: chỉ tuyến tính Cartesian
`x,y,z` hệ số hữu tỉ · phải có **cụm chỉ mặt phẳng** trong 48 ký tự trước dấu
`=` · và phép nở quanh dấu `=` phải canh **BIÊN TỪ**. Bản đầu không canh biên
và đọc *"mặt phẳng **đáy** = 12"* thành mặt phẳng `y − 12 = 0`, còn
*"2x + **m**y − z + 10 = 0"* thành `y − z + 10 = 0` — **một mặt phẳng SAI đem
đi đối chiếu**. Nay biên bẩn ⇒ nuốt trọn cụm chữ cái, rồi phân xử bằng
`_BIEN_DOC_LAP`: có biến mà không đọc được ⇒ CHẶN, không có ⇒ IM LẶNG.

### `backend/app/simulation/semantic_program/point_coordinate.py` · offline

Đọc **TOẠ ĐỘ ĐIỂM đề cho tường minh** từ câu văn của đề rồi phát
`SourceInvariant`. Xuất `KIND` (`point_coordinate`) · `KIND_CHUA_GIAI`
(`point_coordinate_unresolved`, trạng thái **CHẶN**) · `doc_toa_do` ·
`bat_bien_toa_do`. Thêm 2026-09-08 (`POINT_COORDINATE_SOURCE_INVARIANT`).

Peer của `plane_equation.py` và `segment_relation.py`: cả ba đọc câu văn của đề
rồi phát một ràng buộc SERVER sở hữu, khác nhau ở chỗ đọc gì.

**Lỗ nó bịt, đo được ở `NONCONVEX_POLYHEDRON_MODEL_DISCOVERABILITY`**: đề cho
`B(6,0,0)`, chương trình khai `B(99,7,0)`, `source_fact_id` trỏ một fact CÓ
THẬT ⇒ hệ **phục vụ** `V = 540` thay vì `45` với `unjustified_literals = []`.
Nguyên nhân KHÔNG phải *"analyze quên trích toạ độ"* — chạy lại với hợp đồng có
đủ toạ độ trong fact cho kết quả **y hệt**. Nguyên nhân: `source_fact_id` được
kiểm **SỰ TỒN TẠI**, không kiểm **SỰ KHỚP**.

Biểu diễn dùng **hợp đồng `SourceInvariant` HIỆN CÓ**, không nới: `points` giữ
một tên điểm, `coefficients` giữ ba chuỗi phân số `(x, y, z)`. Checker ở
`postconditions.check_source_invariants`, hỏi **trên TRẠNG THÁI CUỐI** nên mọi
đường biểu diễn — khai thẳng · bí danh · dựng bằng một phép — chịu chung một
luật.

⚠️ **Ngưỡng đọc hẹp, và khai ra**: `A(1,2,3)` · `A = (1;2;3)` · số âm · phân
số · thập phân **dấu chấm** · chỉ số `A1`/`A_1`/`A₁` · phẩy `A'`. **KHÔNG**
đọc: thập phân dấu **phẩy** (`A(1,5, 2, 3)` đọc được hai cách — cố ý không
đoán) · tên đứng sau bộ ba · `x_A = 1, y_A = 2` · toạ độ 2D · toạ độ vô tỉ.
Danh sách ấy khoá bằng `test_90_GIOI_HAN_cu_phap_chua_doc_duoc` — nới grammar
thì ô đó ĐỎ, buộc người nới cập nhật phạm vi kết luận.

⚠️ **Fail-OPEN ở chiều "không đọc được", fail-CLOSED ở chiều "đọc được mà mâu
thuẫn"**. Cú pháp lạ ⇒ im lặng (chặn nó là chặn oan cả một lớp đề); cùng một
điểm hai giá trị khác nhau ⇒ `KIND_CHUA_GIAI` ⇒ **chặn**.

⚠️ Đề **không** cho toạ độ ⇒ không phát gì, nên quyền chọn hệ trục bằng
`model_assumption` còn nguyên (`test_13`, `test_14`). Đề **có** cho ⇒ hệ trục
đã do đề quyết.

`analyze_contract.gan_bat_bien_nguon(hd, problem_text)` — tách 2026-09-08 —
là **thẩm quyền duy nhất** chạy mọi bộ phát rồi ghép vào hợp đồng.
`build_request_contract` gọi nó, và bộ đo cũng phải gọi nó: replay của wave này
lúc đầu dựng `RequestContract` thẳng nên không thấy bất biến nào và báo *"bản
vá không đổi gì"* cho một bản vá đúng.

### `backend/scripts/replay_plane_from_equation.py` · offline

Replay **nguyên byte** ba ứng viên của
`SCOPE_GATE_QUANTITY_OBLIGATION_CLUE_REPAIR_AND_ELLIPSE_CONFIRMATION`, 0 lượt
gọi. Xuất `nap` · `hop_dong` · `cham` · `canh_va_trace` · `minimal_delta`.

Đọc `ung_vien_tho[i].raw` (chuỗi mô hình trả về) chứ **không** đọc
`semantic_program_cuoi`: bản đã chuẩn hoá sẽ làm mọi kết luận về *"ứng viên có
hợp lệ không"* đo phép chuẩn hoá thay vì đo ứng viên. Hợp đồng dựng lại từ raw
`analyze` của lượt chạy thật, **không** dùng `REQUEST_CONTRACT_GOLD` — gold có
`fact_id` khác nên mọi `source_fact_id` của mô hình sẽ trượt oan.

⚠️ Hỏi `ir_static` **RIÊNG**, không đọc qua `verify_and_compile` (hàm ấy chạy
grounding trước). Đó là ô người đọc tới để xem, vì tầng phép mới gỡ tắc chính
là `ir_static`.

### `backend/app/simulation/semantic_program/scale_normalization.py` · offline

Sở hữu **SOURCE_SYMBOL_BINDING / SCALE_NORMALIZATION** — phép buộc *thang tự do*
của đề hình học về `1`, tất định, do SERVER quyết chứ không do LLM. Đề viết
`AB = a`, `SA = 4a/5` ⇒ hợp đồng ra `1`, `4/5` (giữ **phân số chính xác**, không
đi qua `float`). Điểm vào duy nhất `chuan_hoa_thang(contract, problem_text)`,
gọi từ cuối `build_request_contract` và **chỉ cho `hinh_hoc`**.

Vì sao tồn tại: `_KIEU_DUOC_GIA_THIET` chỉ cho `point3`/`vector3` mang giả thiết
— đúng, và **không được nới** — nên một đại lượng vô hướng hiện thực ký hiệu `a`
không có đường hợp lệ nào. Đó là khoảng trống BIỂU DIỄN, không phải mô hình sai.

Năm chỗ **fail closed**, mỗi chỗ là một cách nói dối mà vẫn xanh: không có biểu
thức thang · **hai** ký hiệu tự do (không được tự kết luận `a = b`) · đề gán số
(`a = 5`) · ký hiệu chính là ẩn số (*"tìm a"*) · biểu thức vô tỉ/nhập nhằng
(`a√2`, `3/2a`). Xuất xứ ba chặng: `values` → `original_values` → `scale_symbol`,
`fact_id` **không đổi**. Cũng sở hữu `la_so_huu_ti` / `bang_huu_ti` — phép so
`'4/5' ≡ 0.8` mà `grounding_gate` phải dùng, nếu không mục đã chuẩn hoá đọc ra
"dữ kiện quan hệ không có gì để so" và biến kênh giả thiết toạ độ thành cửa sau.
Test: `tests/geometry/test_scale_normalization.py` (tám ca A–H của chỉ thị).

### `backend/scripts/audit_geometry_capability.py` · offline · 0 API call

Bộ ĐO năng lực hình học, chạy thật ở HEAD. Gọi thẳng **cầu nối IR**
(`geometry_exec._do`, `eval_geometry_expr`) và `GEOMETRY_CHECKERS` — không hỏi
*"kernel có hàm ấy không"*. Ranh giới ấy là toàn bộ giá trị của nó: kernel CÓ
`distance_sq_skew_lines` mà cầu nối không nối, nên `hp_b01_032` vẫn chết hai
lượt ở V3 — **lỗ ấy đã vá 2026-08-30**, và chính bộ đo này là thứ phát hiện ra
nó, nên ví dụ giữ nguyên làm lý do tồn tại của script. `--md` cho bảng tài liệu, `--json` cho máy đọc.
Kết quả và cách đọc: `docs/legacy/geometry/CAPABILITY_GAP_AUDIT.md`.

### `backend/app/simulation/semantic_program/hoisting.py` · offline

Sở hữu **lớp tiền-chuẩn-tắc cho ô toán hạng TÊN** — chạy TRƯỚC schema, biến một
phép dựng LỒNG thành một ràng buộc có tên đứng trước nó. Export: `O_TEN` ·
`TIEN_TO_TAM` · `SAU_TOI_DA` · `LY_DO_TU_CHOI` · `nang_bieu_thuc_long` ·
`dang_chuan_tac` · `kiem_nang`.

`O_TEN` là **bảng ô TÊN, DẪN XUẤT** từ `_CHU_KY` + `_TOAN_HANG_LENH`
(`measure` tra thẳng `_KIEU_DO` vì kiểu tuỳ `quantity`) — 30 ô. Ba người đọc
cùng bảng ấy: bộ nâng quyết cái gì được nâng, `grammar_card` quyết mô hình ĐỌC
THẤY `tên<T>`, `test_named_operand_slots.py` soi lại từng trường Pydantic. Thêm
một biểu thức vào `_CHU_KY` là cả ba tự đúng theo.

VÌ SAO CẦN: `FRESH_TRANSLATION_COMPOSITION_PROBE` đo được 2/4 lượt tổng hợp đầu
chết ở schema vì **cùng một thứ** — mô hình lồng `vector_from_points` thẳng vào
`translate.vector` (5 lần / 4 đề). Ý định dựng hình đúng hoàn toàn, và chạy lại
offline thì cả hai chương trình thô ấy khớp oracle. Luật *"toán hạng là TÊN"* đã
có mặt trong thẻ VÀ trong prompt; nói to hơn không phải một phép sửa.

**KHÔNG phải cửa sau của cổng trung thực năng lực** — bốn điều kiện ở `_an_toan`:
phải là biểu thức đã có trong `_CHU_KY` · kiểu trả về khớp ô · không mang
`model_assumption` · không sâu quá `SAU_TOI_DA`. Toạ độ thô, `literal`, kind lạ,
sai kiểu đều KHÔNG được nâng. Temp sinh ở **đúng khối** của câu lệnh (§14 — không
mở `CONTROL_FLOW_DEFINITE_ASSIGNMENT`), kiểu suy TĨNH nên không bao giờ `unknown`.

⚠️ Gắn vào `SemanticProgramSpec` bằng `model_validator(mode="before")` **định
nghĩa SAU `_rang_buoc_lan_dau`** — Pydantic chạy `before` theo thứ tự NGƯỢC, và
temp cần `_rang_buoc_lan_dau` cấp khai báo. Đảo hai chỗ là temp chết ở kernel.

Khoá bởi `tests/semantic_program/test_named_operand_slots.py` (16 test, gồm tám
ca A–H của chỉ thị). Audit: `scripts/audit_named_operand_ergonomics.py`;
chạy lại lịch sử: `scripts/replay_nested_operand_history.py`.

### `backend/app/simulation/semantic_program/ir_static_check.py` · offline

Sở hữu **thẩm định TĨNH trước kernel** — `kiem_tinh(spec) → StaticCheckResult`.
V3 đo được: 4/7 lượt hỏng chết ở `execution` với `GEOMETRY_OPERAND_TYPE`, và
cả bốn **đọc được từ chính chương trình**. Chết ở runtime nghĩa là mô hình
không có cơ hội sửa — vòng sửa của `stage_semantic_program` đã đóng trước đó.

Bốn mã, bốn phép sửa khác nhau: `IR_UNDEFINED_OBJECT` ·
`IR_USE_BEFORE_CONSTRUCTION` · `IR_OPERAND_TYPE` · `IR_NOT_EXACT_RATIONAL`.
`StaticIssue` mang **năm trường máy đọc được** (mã · chỉ số câu lệnh · vật ·
mong đợi · thực tế); `phan_hoi()` là chuỗi ngắn gửi ngược vào vòng sửa —
prompt chính KHÔNG phình.

**RANH GIỚI với validator, đo chứ không đoán.** `validate_semantic_program`
đã hỏi *"tên này có tồn tại không"* cho cả toán hạng câu lệnh dựng lẫn toán
hạng biểu thức. Bốn thứ nó KHÔNG hỏi và file này sở hữu: khai báo rỗng (`None`
xuống kernel) · sai KIỂU toán hạng · `ratio` không phải phân số · `measure`
sai loại đối tượng. `test_ranh_gioi_voi_validator` khoá đúng ranh giới ấy.

**`bang_ky_hieu(spec)`** (2026-09-04) — tên → kiểu cho MỌI vật chương trình
CÓ, khai báo **hoặc dựng ra**. Khác `_kieu_khai` (chỉ khai báo) một cách cố ý:
`kiem_tinh` cần bảng KHAI BÁO để giữ phân biệt *"có kiểu ≠ có giá trị"*, còn
`coverage_gate` cần bảng VẬT. Trộn hai câu vào một tên là cách lỗ cũ sinh ra.
Khai báo tường minh thắng khi trùng tên. Xem `docs/OBLIGATION_BINDING_CONTRACT.md`.

`_CHU_KY` là bảng chữ ký của mọi biểu thức hình học — bản sao ngữ nghĩa của
`eval_geometry_expr`, và đó là rủi ro thật: hai bên trôi khỏi nhau thì tĩnh
nói OK còn kernel ném. Nhánh lồng (`if`/`while`) chỉ đòi TỒN TẠI, không đòi
thứ tự — đòi chặt trong nhánh là từ chối oan chương trình đúng.
`"1.2"` được NHẬN: `Fraction("1.2")` là `6/5`, chính xác; thứ bị cấm là `float`
của JSON. `"2:1"` bị bác và **không được tự diễn giải lại** — `AM = 2MB` cho
`t = 2/3` còn đọc lối khác cho `t = 2`.
Gọi từ hai chỗ: `route` (ngay trước interpreter) và vòng sửa của
`pipeline.stage_semantic_program`. Test: `tests/geometry/test_ir_static_check.py`.

### `postconditions.check_source_invariants` — P0 · `NormalizedSourceInvariantGate`

Cổng thứ hai của `postconditions.py`, và nó hỏi câu KHÁC C₂: *"hình dựng ra có
thoả DỮ KIỆN ĐỀ CHO không"* (C₂ hỏi *"có thoả NGHĨA VỤ chương trình tự khai
không"*). Chạy trong `route` sau C₁b, trước C₂ — cần trạng thái cuối, và phải
chặn trước khi có gì được phục vụ.

Vì sao tồn tại, quan sát được ở `wave6-canary-b/w3-thang`: hợp đồng chốt
`AB = 1`, `SA = 4/5`; chương trình dựng `AB = 25`, `SA = 20`. Hình đúng QUAN
HỆ, sai THANG — học sinh đọc `12` cho đáp án `12a/25`. Không cổng nào bắt vì
các điểm đi qua kênh tự do hệ trục nên chẳng ghim mục dữ kiện nào; ở lượt khác
cùng đề mô hình CÓ ghim và bị bắt, tức phép bắt phụ thuộc **trí nhớ mô hình**.

Đầu vào là `RequestContract.source_invariants` — `SourceInvariant` do
`scale_normalization.bat_bien_nguon` phát **từ chính câu văn của đề** (`AB = a`
→ `points=("A","B")`, `expected="1"`), KHÔNG suy từ `fact_id` (thứ lượt
`analyze` tự đặt tên). Cổng **không đọc** `source_fact_id` của chương trình để
quyết định có kiểm hay không — đó là toàn bộ điểm của nó; provenance chỉ dùng
khi viết lời giải thích.

So bằng **bình phương**: `distance_sq(A,B) == q²`, `Fraction` toàn đường. Khai
căn thì mọi đoạn dài vô tỉ thành không-kiểm-được — tức mất phép kiểm ở đúng
những bài phổ biến nhất. Tên điểm hoà giải qua `ten_da_hoa_giai` của C₁a.
`violated` tách hẳn `not_checkable` (§4). Test:
`tests/geometry/test_source_invariant_gate.py` (A–L, 21 ca).

### `backend/app/simulation/semantic_program/section_provenance.py` (2026-09-20) · offline · **0 API call**

**`normalize_section_provenance`** · **`chan_doan_chuan_hoa`** · **`CANONICAL_SECTION_KIND`** (`section`) ·
**`NORMALIZATION_VERSION`** (`section-provenance/1`) · **`TRANG_THAI`** · **`MA_LY_DO`** ·
**`NghiaVuTrucQuan`**-tương đương `HangChuanHoa`/`KetQuaChuanHoa`.

`SECTION_PROVENANCE_NORMALIZATION`. HAI tầng trả lời khác nhau cho câu *"vật này có phải thiết diện
không"*: tầng nghĩa vụ theo QUAN HỆ SEMANTIC (`OBLIGATION_KINDS['section_matches']` nhận cả `polygon3`),
tầng cảnh + frontend theo PHÉP DỰNG (`type === "section"`). Module này bắc cầu — nhưng chỉ khi CÓ BẰNG CHỨNG.

Luật: `section_matches` có `params.solid` → `Polyhedron` và `params.plane` → `Plane3` giải được, và
`same_section_cycle(poly, cross_section(solid, plane).polygon)` ⇒ mới chuẩn hoá. Thẩm quyền hình học là
ĐÚNG hai hàm `check_section_matches` dùng — không cài lại.

⚠️ **KHÔNG import `scene3d`** (nhận cảnh dạng `dict`). **Giữ nguyên** `producer`/`depends`/`sources`/
`origin`; nguồn plane–solid đi ở trường RIÊNG `section_source`. **KHÔNG bịa `steps`** — frontend có nhánh
dự phòng. Bí danh xử lý bằng so GIÁ TRỊ bộ nhớ ⇒ đúng ở mọi độ sâu `assign`. Mâu thuẫn nguồn ⇒
`AMBIGUOUS_SECTION_SOURCE`, không "ai đến trước thắng".

### `backend/tests/semantic_program/test_section_provenance_normalization.py` (2026-09-20) · offline

29 test. ⚠️ `test_B_da_giac_KHAC_khong_bi_keo_theo_khi_CO_mot_thiet_dien_hop_le` sinh ra vì phép tiêm G2
(promote MỌI `polygon3`) **không bắt được gì**: test "đa giác thường" cũ chạy trên hợp đồng không có
`section_matches` nên nhánh chuẩn hoá chưa từng chạy.

### `backend/app/simulation/semantic_program/visual_obligations.py` (2026-09-20) · offline · **0 API call**

**`check_visual_obligations`** · **`ap_dung`** · **`chan_doan_truc_quan`** · **`kieu_canh_yeu_cau`** ·
**`suy_nghia_vu_truc_quan`** · **`NghiaVuTrucQuan`** · **`KetQuaTrucQuan`** · **`DIAGNOSTIC_VERSION`**
(`visual-obligation-coverage/1`) · **`ROUTE_STAGE`** (`visual_coverage`) · từ vựng đóng **`TRANG_THAI`** ·
**`MA_LY_DO`** · **`LOAI_TRUC_QUAN`** · **`KIEU_CANH_HOP_LE`**.

`SYNTHESIS_VISUAL_OBLIGATION_COVERAGE_GATE`. Câu hỏi KHÔNG cổng nào đang hỏi: *vật mà đề bảo VẼ có nằm
trong cảnh không*. B02 (2026-09-15) được `served` với ba đáp số ĐÚNG mà cảnh 0 vật `section`.

Mỗi nghĩa vụ hợp đồng → một nghĩa vụ TRỰC QUAN; `required_scene_kind` **dẫn xuất** từ `OBLIGATION_KINDS`
(nên mở một lượng đo cho kiểu mới là cổng tự nhận). `section_matches` ⇒ đúng `{section}` — CHẶT hơn tầng
kiểu hợp đồng (vốn nhận cả `polygon3`) vì frontend chỉ nhận `type === "section"`. Thứ tự kiểm: MISSING →
TYPE_MISMATCH → PROVENANCE_MISSING → UNVERIFIABLE → TOPOLOGY_MISMATCH → COVERED.

⚠️ **KHÔNG import `scene3d`** — nhận cảnh dạng `dict` thuần làm tham số, nên
`test_KHONG_module_nao_o_TANG_DUOI_nhap_scene3d` vẫn xanh. `KIEU_CANH_HOP_LE` là bản CHÉP của
`scene3d.RENDER_HINT`; sync-lock ở `test_visual_obligation_gate.py::test_KIEU_CANH_HOP_LE_khop_RENDER_HINT…`
(đã đỏ thật ngay lần chạy đầu và bắt được bảng chép thiếu `vector3`).

⚠️ **Xuất xứ KHÔNG chỉ là `producer`**: vật bí danh do `assign` không có `producer` nhưng có `depends`;
điểm do ĐỀ CHO mang `origin="free"`. Hỏi đúng `producer` đánh trượt p4/p5 — hai ca HỢP LỆ (đã đo, đã sửa).
Topology hỏi `geometry.predicates.coplanar` + `geometry.exact.points_of`, không cài lại.

### `backend/tests/semantic_program/test_visual_obligation_gate.py` (2026-09-20) · offline

35 test. Gồm hai test đi qua **đường chạy thật** (`run_pipeline`, 0 mạng) — sinh ra vì phép tiêm lỗi F1
(tháo lời gọi cổng khỏi `pipeline`) **không bắt được gì**: mọi test khác gọi `ap_dung` trực tiếp nên chứng
minh cổng ĐÚNG chứ không chứng minh cổng ĐƯỢC GỌI.

### `backend/app/simulation/semantic_program/coverage_gate.py`

**`TrangThaiNghiaVu`** · **`CoverageResult.trang_thai_nghia_vu`** · **`dau_van_nghia_vu`** ·
**`chan_doan_phu_cau_truc`** (thêm `SYNTHESIS_STRUCTURAL_COVERAGE_REJECTION_DIAGNOSIS`, 2026-09-15) —
`check_structural_coverage` ghi, NGAY TẠI mỗi nhánh quyết, một hàng cho MỖI nghĩa vụ: chỉ số nguồn
(`enumerate(contract.obligations)`), vân tay (16 hex SHA-256 của JSON chính tắc), loại gốc và chính tắc,
`MemoryType` của chủ thể, `COVERED`/`UNCOVERED`/`NOT_EVALUATED`, mã lý do `LY_DO_PHU` (MỘT nhánh MỘT mã — tách ba
nhánh cùng mang `RANG_BUOC_THIEU` và hai nhánh bác không có `chan_doan`), loại/số bằng chứng `BANG_CHUNG_PHU` (gồm
`WITNESS_RESOLUTION_<trạng thái phan_giai_witness>`). `chan_doan_phu_cau_truc` dựng chẩn đoán với con trỏ RFC 6901
TỰ KIỂM trên `contract.model_dump(mode="json")` — vân tay không khớp ⇒ `null`/`AMBIGUOUS`. Không tên, không giá
trị; `missing`/`chan_doan`/phán quyết giữ nguyên từng byte. `route` gắn nó vào `SemanticRouteOutcome.coverage_diagnostic`
CHỈ ở nhánh bác C₁a; `pipeline` phát khoá ấy trong sự kiện `semantic_route` chỉ khi có. Khoá:
`tests/geometry/test_structural_coverage_diagnostic.py`.

**`phan_giai_witness`** + **`WitnessDaPhanGiai`** (thêm
`CURVED_DISTANCE_WITNESS_VERIFICATION`, 2026-09-05) — nghĩa vụ → `params.witness`
→ **câu lệnh sinh ra witness** → toán hạng thật. Tám bước, mỗi bước một trạng
thái chẩn đoán; chữ ký toán hạng đọc từ `BANG_PHEP_DO.hai_toan_hang`, quy đổi
nghĩa vụ đọc từ `nghia_vu_chinh_tac`. **`postconditions` import CHÍNH hàm này**
— hai bản phân giải khác nhau sẽ làm hai cổng nói hai điều khác nhau về cùng
một nghĩa vụ (khoá bởi `test_P7`, quét AST).

⚠️ **Bằng chứng liên kết là `_phu_thuoc`, không phải tên biến.** `c7a` đo
`l = measure(distance, of=T, wrt=A)` cho nghĩa vụ `distance(hinh_non)`; `T`,`A`
là toán hạng dựng của khối, nên `{T,A} ⊆ _phu_thuoc["hinh_non"]`. Chấp nhận
**mọi** distance witness thì một phép đo giữa hai điểm rời khối cũng "chứng
thực" được đường sinh — `test_F8` là phản ví dụ ấy.

⚠️ **Ba chỗ dùng resolver đều đòi `len(operands) > 1`.** Với phép đo MỘT toán
hạng thì `of` chính là container, nên nhận ở đó sẽ vô hiệu hoá đúng phép kiểm
kiểu — đo được ở `test_15b`.

⚠️ **`_theo_witness_do` THU HẸP cùng wave**: chỉ phép đo một toán hạng mới đồng
nhất `container ≡ of`. Với phép đo quan hệ, bí danh ấy rò sang nghĩa vụ anh em
và làm `volume(hinh_non)` bị chấm trên một ĐIỂM. · offline

Sở hữu **C₁a** (structural, trước execution) và **C₁b** (realized, sau execution).
C₁a hỏi "có witness hợp lệ không", C₁b hỏi "witness có THẬT SỰ được tạo ra không"
— hai câu khác nhau, và ví dụ tách chúng là `assign` nằm trong nhánh chết.

**Bảng vật của chương trình DẪN TỪ `ir_static_check`, không đọc
`memory_declarations`** (`OBLIGATION_BINDING_CONTRACT`, 2026-09-04). Ba bản chép
tay từng nói ba điều khác nhau về cùng một chương trình: `declared` bỏ sót MỌI
vật dựng bằng `construct_*` mà mô hình không khai; `_producers` và `_phu_thuoc`
liệt kê sáu `construct_*` và bỏ sót `construct_curved_solid`. Nay cả ba dẫn từ
`bang_ky_hieu` / `_KIEU_DUNG` / `_TOAN_HANG_LENH`.

**Net ⓪ `_theo_witness_do` — nối nghĩa vụ với vật qua WITNESS**, chạy trước ba
lưới tên của `domain_profile` vì nó suy từ CẤU TRÚC chứ không từ chính tả. Chỉ
chạy khi `container` CÓ mặt nhưng SAI KIỂU (vật dẫn xuất đề không đặt tên, vd
mặt cầu ngoại tiếp); container vắng mặt thì KHÔNG — nới ở đó là nhận một
chương trình dựng hình chóp cho đề hỏi lăng trụ. Nhiều ứng viên ⇒ fail closed.

**`ChanDoanNghiaVu` + `LY_DO_CHAN_DOAN`** — bốn mã máy đọc được
(`THIEU_KHAI_BAO` · `KIEU_KHONG_HOP` · `RANG_BUOC_THIEU` · `RANG_BUOC_MO_HO`)
đi kèm `missing`, ra tới `SemanticRouteOutcome.chan_doan_nghia_vu`. Phân loại
bằng chuỗi tiếng Việt là thứ `sua_duoc` đã phải bỏ.

### `backend/app/simulation/semantic_program/grounding_gate.py` · offline

Sở hữu **P2** của chuỗi provenance: mọi `initial_value` không phải HẠT KHỞI TẠO
phải tham chiếu **đúng mục** trong `RequestContract`. Kiểm THAM CHIẾU, không
tìm-theo-giá-trị. Giới hạn P1 khai ở `docs/evaluation/semantic-benchmark/P1_LIMITATION.md`.

Từ Wave 2 (2026-08-25) có **kênh thứ hai**: `model_assumption` — giả thiết mô
hình hoá, cho toạ độ mà chính người giải tự chọn khi đặt hệ trục. Đây KHÔNG phải
nới cổng: nó opt-in, chỉ nhận `point3`/`vector3`, **không bao giờ** nhận biến là
witness của một nghĩa vụ (`MODEL_ASSUMPTION_IS_ANSWER`), đòi lý do viết ra, và
`source_fact_id` vẫn thắng khi khai cả hai. Giả thiết được chấp nhận nằm ở
`GroundingResult.assumptions` để **đếm được**. Vì sao cần: Phase 5 cho thấy 5/10
bài hình học chết ở cổng này trong khi prompt *bảo* mô hình tự đặt hệ toạ độ —
hợp đồng mâu thuẫn với prompt, không phải mô hình sai.

Wave 3 (2026-08-25) nới thêm **hai bậc, đều tất định**. ① `fact_noi_long` khớp
`source_fact_id` sau chuẩn hoá (`CANH-DAY` ≡ `cạnh_đáy`) — không đoán nghĩa.
② Trích dẫn **không giải được** thôi chí mạng **nếu** khai báo đã tự đứng vững
bằng kênh giả thiết; id ấy hạ xuống `unresolved_citations`, ghi lại chứ không
giết. Nguồn: Phase 5 lượt 2 — mô hình khai `model_assumption` ĐÚNG rồi gắn
*thêm* `source_fact_id`, và luật "`source_fact_id` vẫn thắng" phạt nó vì đã nói
nhiều thông tin hơn. **Cố ý KHÔNG** khớp theo `semantic_type`/`entities`: cả hai
phía phép khớp ấy đều do cùng một model đặt tên, và một `float` giữ `2/3` sẽ
khớp fact `semantic_type: volume` — mở thẳng đường tuồn đáp án.

Wave 4 (2026-08-25) thêm **GIẢ THIẾT TOẠ ĐỘ**: với `point3`/`vector3` **không
phải witness**, `source_fact_id` là *chỉ dẫn xuất xứ* chứ không phải hợp đồng
giá trị — nguyên tử `0` bỏ qua (số không cấu trúc của hệ trục), fact **không
chứa số nào** (mệnh đề quan hệ) chấp nhận và ghi quan trắc, còn mọi nguyên tử
khác 0 vẫn phải khớp. Nguồn: Phase 5.5 đo 5/10 bài chết vì P2 đòi `0` trong
`(1,0,0)` phải truy về mục `canh_day`. Điều kiện dựa trên **kiểu**, không dựa
trên việc model có nhớ khai `model_assumption` — bắt phép kiểm phụ thuộc trí nhớ
của model là đo trí nhớ chứ không đo tính có căn cứ. R0 giữ bằng khoá witness.

Wave 5 (2026-08-29) thêm **PHÉP ĐẾM BIỆN MINH**, không thêm luật gác cửa. Ba lớp
`A` tự do hệ trục · `B` ghim về nguồn · `C` hiện thực mô hình theo dữ kiện quan
hệ; không lớp nào ⇒ từ chối (đúng như trước). Mới là hai danh sách
`justified_literals` / `unjustified_literals` (khuôn `tên|kiểu|lớp|lý do`) và
`ti_le_literal_hinh_hoc()` — nguồn DUY NHẤT của
`JUSTIFIED_GEOMETRY_LITERAL_RATE`; bộ đo **hỏi** hàm này chứ không tự định
nghĩa "biện minh" lần thứ hai. Bất biến *"mọi đỉnh dẫn xuất phải do primitive
dựng"* đã bị **bác bỏ**: IR không có tịnh tiến/hoàn thành hình bình hành, nên nó
sẽ buộc `unsupported` gần hết bài hình lập phương.

Wave J (2026-08-31) thêm **CỔNG TRUNG THỰC NĂNG LỰC** — hai mã, cùng một bệnh:

- `UNANCHORED_DERIVED_ASSUMPTION` — thực thể **tự bịa**. `gm_10` khai
  `P_opposite=[2,2,2]` kèm giả thiết, `midpoint` biến nó thành tâm mặt cầu,
  `distance` ra `√3` **đúng** — cho một khái niệm runtime KHÔNG có. Bốn phép
  kiểm Wave 2 hỏi *giả thiết khai đúng cách chưa*; không phép nào hỏi *thứ được
  khai có trong đề không*.
- `DERIVED_ENTITY_WITHOUT_PRODUCER` — thực thể đề **có nêu nhưng là hệ quả**.
  *"Gọi H là hình chiếu…"* ⇒ `H` có trong đề nên mã trên không áp được, mà khai
  `H=[0,0,0]` vẫn là giấu một phép dựng vào một con số.

Chốt đứng ở **hai** nhánh giả thiết: nhánh không có `fid`, VÀ nhánh hạ cấp khi
`fid` không giải được — thiếu nhánh sau thì gắn thêm một `source_fact_id` bịa là
lách qua, cửa sau rộng bằng chính cổng (khoá:
`test_gan_them_source_fact_id_bia_KHONG_lach_duoc`). Thẩm quyền tên nguồn ở
`source_entities.py`. Ranh giới giữ đúng chỗ khó: chọn hệ trục cho đỉnh đề cho
vẫn QUA — cấm nó là giết mọi bài hình học.

### `backend/app/simulation/semantic_program/source_entities.py` · offline

Sở hữu câu hỏi **"cái tên này có trong đề, và đề nói nó là gì"** — thẩm quyền
duy nhất cho hai chốt trung thực năng lực của `grounding_gate`.

`nhan_hinh_hoc(de)` tách nhãn viết gộp: `S.ABCD` → `{S,A,B,C,D}`,
`ABCD.A'B'C'D'` → tám đỉnh. `nhan_suy_ra(de)` trả nhãn mà đề GIỚI THIỆU như hệ
quả (*"Gọi M, N lần lượt là…"*, *"H là hình chiếu"*) — một nhãn ở cả hai tập thì
nó là hệ quả, vì đề đã tự nói. `chuan_hoa_ten` bắc cầu thói quen đặt tên của
model sang thói quen của đề (`point_A`→`A`, `A_prime`→`A'`). `la_ten_nguon` /
`la_ten_suy_ra` là hai vị từ mà cổng gọi.

**Vì sao trích từ ĐỀ, không đoán theo hình dạng tên:** luật "một chữ in hoa thì
là đỉnh" cho `X`, `H`, `O`, `T1` đi qua — đúng những tên mà một lượt rửa năng
lực đổi sang là lách được. Bẫy đã cắn một lần: `Tính` cho ra nhãn `T` vì `í`
không thuộc lớp ký tự nhãn, nên một điểm tên `T` neo được vào chính chữ "Tính"
trong đề. Đề rỗng ⇒ `la_ten_nguon` trả `True` ("chưa kiểm được", cùng quy ước
`provenance="unchecked"`), KHÔNG phải `False`. Giới hạn: khớp mẫu chữ, không
phân tích cú pháp.

`ten_mat_phang_nguon(de)` (run `visual-hybrid-final-corrections`) trả tên mặt phẳng một chữ ĐỀ viết trong ngoặc
(`(P)`, `(Q′)`, `(α)` → `{P, Q', α}`). Khác `la_ten_nguon`: chữ hoa trần (`điểm P`) không neo được `(P)`, và đề rỗng
là tập rỗng. Người dùng duy nhất: `simulation_state.build_scene` → `display_names.ten_hien_thi(source_plane_names=…)`
— tên mặt phẳng khai thắng tên ghép từ điểm chỉ khi đề viết nó và đúng một mặt khai nó.

Cùng wave, `co_so` hỏi `la_so_huu_ti` thay cho `isinstance(int|float)`: sau chuẩn
hoá thang mục giữ `'4/5'` — một CON SỐ viết chính xác — và hỏi bằng `isinstance`
thì nó đọc ra "fact quan hệ" rồi cho qua mọi toạ độ ghim vào đó.

### `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` — XƯỞNG

⚠️ Bố cục ĐÃ THAY (2026-08-30). Bản trước là *một mục có khung 3D đính kèm*:
tiêu đề `<h3>`, đoạn dẫn ba dòng, rồi khung hình bị bóp còn hai phần ba vì một
bảng danh sách luôn mở nằm cạnh. Nay là **xưởng**: khung 3D chiếm gần trọn bề
rộng (đo được 1068px, trước là 732px), và mọi bảng là **lớp phủ neo tuyệt đối
vào sân khấu** nên mở bảng KHÔNG bóp hình lại.

Ba lớp phủ, tất cả gọi theo nhu cầu: `geo3d-ngan` (cây thành phần · đề bài) ·
`geo3d-soi` (ô soi, chỉ khi đang chọn) · `geo3d-noi` (nút nổi góc trái).
Ba `useState`, nhưng **chỉ một** giữ *đang chọn cái gì* — hai cái kia giữ
*bảng nào đang mở* và *có bật Chi tiết không*. Test đếm
`useState<InteractionState>`, KHÔNG đếm `useState`: ràng buộc là một thẩm
quyền CHỌN, không phải một state duy nhất.

`moTaNgan` dịch `producer` sang tiếng học sinh (`construct_point.midpoint` →
*"Trung điểm của S, A"*) — DESIGN_BRIEF §3.4. Metadata kỹ thuật (`producer`,
`depends`, `source`, `type`) chỉ hiện sau nút «Chi tiết»; chế độ ấy không giấu
dữ liệu khỏi model, nó chỉ quyết định ai được mời đọc.

⚠️ `withSubEntities` là BẮT BUỘC ở đây. Một bản viết lại từng bỏ sót nó và mất
sạch mặt/cạnh — cây mất hai hạng mục, raycast chỉ còn trúng khối. Test bắt được.

Nhãn điểm vẽ bằng DOM chồng lên canvas (`.geo3d-labels`, `pointer-events:none`
— bắt chuột thì chữ "B" nuốt đúng cú bấm vào điểm B), chiếu mỗi khung bằng
`cam.project` trong vòng vẽ chứ không qua state React.

### `frontend/src/simulations/domains/geometry/scene3d-edge-visibility.ts` · offline

Chủ sở hữu duy nhất của phép phân loại cạnh theo camera cho Scene3D: dựng pháp
tuyến mặt trong world-space, xác định mặt hướng camera, rồi chia cạnh topology
thành `visible` hoặc `hidden`. Hàm thuần, không import renderer, để policy nét
liền/nét đứt được unit-test độc lập và được tính lại sau mỗi lần orbit.

### `frontend/src/components/AxoErrorExperience.tsx` · offline

BỀ MẶT LỖI & ĐIỀU HƯỚNG KHÔI PHỤC HỢP NHẤT CỦA AXO (Light-mode, nền giấy ấm `#f6f5f4`, không dùng thẻ nổi lớn cho 404): sở hữu
`AxoErrorExperience`, `classifyAxoErrorState`, `resolveLocationRoute` và
`canonicalPathForView`. Phân loại chặt 4 trạng thái lỗi từ hợp đồng có kiểu
(tuyệt đối không đoán qua chuỗi `message`/`reason`): `not_found` (404 với minh
họa đường nét đa diện 3D tối giản và 1 CTA chính theo ngữ cảnh lịch sử `hasPreviousRoute`), `render_failure` (ngoại lệ render `ErrorBoundary`
hoặc WebGL không khả dụng / `webglcontextlost`, kèm khôi phục khung 3D có trần và mở sẵn ngăn Học tập), `unsupported_simulation` (hợp đồng `scene3d` hỏng,
mâu thuẫn toán học tất định hoặc phản hồi từ chối của Backend), và
`network_failure` (`AxoClientError` mạng/HTTP). Minh họa thuần SVG/CSS tôn trọng
`prefers-reduced-motion`, không dùng WebGL. Khoá: `axo-error-experience.test.tsx` và `axo-error-navigation-matrix.test.tsx` (10 kịch bản điều hướng sau lỗi).

### `frontend/src/components/ErrorBoundary.tsx` · offline

LƯỚI CHẶN NGOẠI LỆ BẤT NGỜ — `ErrorBoundary` (lớp) + `ErrorFallback` (bề mặt
phục hồi). Đặt **hai mức** ở `App.tsx`: lưới TRONG bọc `<main>` (giữ được thanh
điều hướng và cột trái vì chúng nằm ngoài), lưới NGOÀI bọc cả `App` ở `main.tsx`
(lưới cuối cho vỏ; chỉ một câu và nút tải lại — nó không giữ được điều hướng vì
điều hướng chính là thứ vừa vỡ).

⚠️ Đặt hẹp hơn KHÔNG giữ thêm được gì: với bài hình học `Scene3DExplorer` chính
là cả bề mặt workspace (đề bài truyền vào trong nó), nên bọc riêng khung 3D vẫn
mất đề bài.

`resetKey` dẫn từ bài đang mở — thiếu nó thì `hasError` dính vĩnh viễn và bài
mới bị fallback của bài cũ chặn. Dùng `getDerivedStateFromProps` chứ không
`componentDidUpdate`: nó chạy TRƯỚC lượt dựng lại.

⚠️ **KHÔNG bắt**: ngoại lệ trong trình xử lý sự kiện · promise bị từ chối ·
`setTimeout`/`requestAnimationFrame` (kể cả vòng vẽ Three.js) · lỗi ném từ chính
fallback. Nói *"đã chặn mọi lỗi frontend"* là sai — phân loại đầy đủ ở
`docs/REACT_ERROR_BOUNDARY_HARDENING.md`.

Lỗi MIỀN (từ chối, ngoài phạm vi, không dựng được) **không** đi qua đây: chúng
là kết quả hợp lệ, có bề mặt riêng, và không ném.

### `frontend/src/simulations/domains/geometry/semantic-dumb-frontend.test.ts` · offline
KHOÁ KIẾN TRÚC, không phải test thường: **chỉ backend được dịch ngữ nghĩa hình
học sang tiếng người học**. Quét mọi `.ts/.tsx` không-test dưới `domains/geometry`
và `components/`, bỏ chú thích, rồi bắt hai dấu vết của việc dịch — một định danh
máy (`construct_*`, `measure.*`, tên `MemoryType`…) nằm cùng dòng với một chuỗi
có dấu tiếng Việt · `producer` dùng làm khoá tra bảng hoặc đem so với hằng chuỗi.
⚠️ Guard khoá **bất biến, không khoá tên biến**: đổi tên `TU_PHEP_DUNG` thành thứ
khác vẫn đỏ. Có ca đối chứng giữ lại từ vựng giao diện (*"Dựa trên"*, *"Xem cấu
tạo"*) để guard không thoái hoá thành bộ lọc chính tả.
Đã chứng minh bằng tiêm lỗi giả: thêm một bảng `{"construct_point.midpoint":
"Trung điểm của"}` làm nó ĐỎ ngay.

### `frontend/src/simulations/domains/geometry/scene3d-presentation.ts` · offline

Sở hữu **ba quyết định TRÌNH BÀY** của khung 3D, tách khỏi `scene3d-view` để
kiểm được bằng test thuần. Exports: `kyHieuNgan` · `laVectoDangDiem` ·
`veTrenKhung` · `uuTienNhan` · `KHE_NHAN_PX` · `locNhanChongNhau`.

**① Nhãn mặc định là KÝ HIỆU, không phải câu.** `label` do tầng sinh cảnh viết
là câu mô tả (*"Hình chiếu vuông góc H của I lên mặt phẳng (SBC)"*); in nó cạnh
một chấm thì bốn vật đã phủ kín hình — ảnh chụp thật cho thấy chúng chồng nhau
rồi chạy ra ngoài mép. `kyHieuNgan` rút ký hiệu từ `label`/`id` (`X_prime` →
`X′`). Câu mô tả chuyển sang ô soi và cây; **không mất thông tin, đổi chỗ**.

**② Vectơ KHÔNG được vẽ như một điểm.** Tầng sinh cảnh phát vectơ với
`type:"point3"`, `render:"point_marker"`, còn `xyz` là **thành phần vectơ** chứ
không phải toạ độ một điểm của hình — nên `vector_AA_prime` hiện thành một chấm
đỏ ở (1,1,3), nơi không có điểm nào. `laVectoDangDiem` nhận diện qua `producer`
và `veTrenKhung` loại nó khỏi khung mặc định; nó **vẫn** nằm trong cây và ô soi.
⚠ Không vẽ thành mũi tên: thêm loại vẽ mới là đổi `RENDER_KINDS`, vốn khoá đồng
bộ hai chiều với backend (`test_scene3d_ts_sync.py`); còn dựng mũi tên từ
`depends` là renderer TỰ SUY vị trí — đúng thứ R0 cấm.

**③ Nhãn chồng nhau thì ẩn cái ưu tiên thấp hơn.** `locNhanChongNhau` xếp theo
`uuTienNhan` (đang chọn > dẫn xuất > gốc) rồi giữ nhãn nào không đè lên nhãn đã
giữ. "Đè" = hộp nhãn THẬT chạm nhau (+`KHE_NHAN_PX`), không còn cửa sổ cố định 68×22 px
(run `scene3d-construction-audit`). **Không xê dịch nhãn** — xê dịch làm nhãn rời khỏi vật nó gọi tên.
Lọc chạy trong vòng vẽ vì hai nhãn có chồng nhau hay không phụ thuộc GÓC NHÌN.

Test: `scene3d.test.tsx` (5D) — khoá nó không nhập `three` và không nhắc một
phép hình học nào.

### `frontend/src/simulations/domains/geometry/scene3d-camera.ts` · offline

Sở hữu **KHUNG NHÌN tính từ hộp bao**. Exports: `HopBao` · `KhungNhin` ·
`hopBaoCuaDiem` · `khungNhinVua` · `huongNhin` · `phuongViCuaPhapTuyen` ·
`PHUONG_VI_DO` · `DO_CAO_DO`.

Vì sao tồn tại: bản trước đặt camera bằng một hằng số (`position.set(6,5,8)`)
cho mọi bài, nên bài toạ độ nhỏ thì hình nằm một góc, bài toạ độ lớn thì tràn
ra ngoài — ảnh chụp thật dính cả hai kiểu.

⚠ **VIẾT LẠI 2026-09-11** (`SCENE3D_VISUAL_LANGUAGE_IMPLEMENTATION`). Bản ôm
**cầu ngoại tiếp** + hướng nhìn `[6,5,8]` trong hệ three.js đã bị đo là **0/7
ca đạt**; bản này **7/7**. Hai điều đổi, cả hai đều là quyết định TRÌNH BÀY:

- **fit theo HÌNH CHIẾU của tám đỉnh hộp bao**, không theo cầu ngoại tiếp. Cầu
  lớn hơn hình: lấp 68% khung thì hình thật chỉ lấp `0,68/√3 ≈ 39%` chiều —
  đo được occupancy 0,29–0,47 trên bảy ca. Nay `TI_LE_LAP_KHUNG = 0.66` áp
  thẳng lên hình chiếu, đo lại 0,66–0,685.
- **`up` = trục z CỦA HÌNH HỌC** (`KhungNhin.huongLen`), không phải y của
  three.js. Toạ độ bài toán dùng z làm chiều cao và `toVec3` là ánh xạ đồng
  nhất, nên `up = (0,1,0)` làm **mọi khối nằm nghiêng**; khối chóp `p1` đọc ra
  một tứ giác dẹt. Nơi gọi phải `cam.up.set(...kn.huongLen)` TRƯỚC `update()`.

Tham số thứ tư `phuongViDo` cho phép ghi đè phương vị — dùng cho GUARD thiết
diện bẹp ở `scene3d-view.tsx`. Bỏ trống thì lấy `PHUONG_VI_DO = -55`
(`DO_CAO_DO = 22`).

⚠ **Trả `null` thay vì `NaN`** khi đầu vào hỏng, để nơi gọi GIỮ NGUYÊN khung
nhìn thay vì nhảy tới một chỗ vô nghĩa. Có test khoá cả ca hộp bao suy biến về
một điểm.

⚠ **Không gọi khi đổi bước.** `scene3d-view` chỉ gọi ở ba dịp — nạp cảnh khác,
người dùng bấm xem lại toàn hình (`fitToken`), tách/ráp khối — vì đặt lại khung
nhìn ở mỗi bước biến việc tua bước thành việc đổi góc máy, và hai hình so sánh
bước 5 với bước 12 chỉ có nghĩa khi camera đứng yên.

### `frontend/src/simulations/domains/geometry/pick-target.ts` · offline

Sở hữu **ĐÍCH BẤM** — tách *cỡ nhìn* khỏi *cỡ bấm*. `BAN_KINH_NHIN` (0.09,
giữ nguyên) · `DICH_DIEM_PX`/`DICH_CANH_PX` (12/8 px) · `nguongBam` ·
`banKinhBamDiem` · `nguongBamCanh` · `HANG_CU_THE`/`hangCuThe`.

Vì sao tồn tại, đo bằng lưới 625 điểm ảnh trong Chrome thật: mặt trúng 26 lần,
đường thẳng 10, đa giác 7 — **điểm 0, cạnh 0**. Cơ chế chọn không hỏng (đường
thẳng `SA` cũng là `THREE.Line` mà trúng 10 lần); đích bấm quá nhỏ. Cách sửa
SAI là phóng to chấm: khi ấy một điểm hình học trông như quả cầu. Nên chấm
nhìn thấy giữ nguyên, còn `scene3d-view` bọc thêm một hình cầu **vô hình**
(`colorWrite:false` — `visible=false` KHÔNG dùng được vì `Raycaster` bỏ qua
vật vô hình).

Ngưỡng **dẫn từ khoảng cách camera**, không phải hằng số: `Raycaster` đo ở
không gian thế giới còn ngón tay đo bằng điểm ảnh, nên một ngưỡng vừa tay ở
góc nhìn mặc định thành hạt bụi khi phóng to. Dùng `cam.position.length()`,
KHÔNG dùng phép đo khoảng cách hình học nào (guard cấm ở tầng view). Cả hai
đầu vào fail-safe: hỏng ⇒ ngưỡng mặc định, vì `NaN` trong
`params.Line.threshold` làm raycast im lặng không trúng gì.

`HANG_CU_THE` xếp `điểm → cạnh → mặt → … → khối`; `chonCuThe` ở
`scene3d-view` dùng nó. An toàn vì một vật chỉ vào danh sách va chạm khi tia
THẬT SỰ trúng vùng bấm của nó — "ưu tiên điểm" không cướp được mặt ở xa con
trỏ. Test: `pick-target.test.ts` (A–K, 14 ca).

### `frontend/src/test-source.ts` · offline — ĐỒ NGHỀ CHO GUARD

`docMa(path)` trả nội dung file **đã bóc chú thích**; `maConDu` là phép kiểm
rỗng-là-hỏng đi kèm.

Tồn tại vì MỘT LỚP LỖI ĐÃ LẶP BỐN LẦN: guard *"file X không được chạm Y"* quét
thẳng file rồi ĐỎ vì chính **chú thích giải thích rằng nó không chạm Y** —
`scene3d-page.test.tsx`, `canvas-first-shell.test.tsx`,
`test_live_session_api.py`, `live-classroom.test.tsx`. Mỗi lần đều vá tại chỗ,
nên lần sau lại xảy ra.

⚠️ KHÔNG dùng khi thứ bị cấm không được xuất hiện **kể cả trong lời bàn** (ví
dụ một nguyên thuỷ chiếu màn hình): ở đó quét cả chú thích mới đúng.

### `frontend/src/components/LiveClassDock.tsx` · offline · HISTORICAL_REMOVED

Sở hữu **ba mảnh giao diện lớp trực tiếp**, đều THUẦN theo props (test SSR
được): `LiveClassDock` (giáo viên) · `StudentLiveIndicator` · `HelpRequestButton`.

Dock nằm TRONG thanh xưởng, **không nổi đè lên canvas**: bản mẫu tham khảo dùng
thanh nổi và phải dựng `ResizeObserver` đo chiều cao rồi cộng padding bù — mà
ảnh chụp vẫn cho thấy nó che đúng hàng nút học sinh cần bấm. Chiếm chỗ thật thì
không có gì để che.

KHÔNG nút giả: mỗi nút hoặc gọi thật một endpoint, hoặc `disabled` kèm `title`
nói vì sao. Không enum kỹ thuật lọt ra bề mặt học sinh (`follow`/`free`/
`cmd_id`) — chỉ "Đang theo cô/thầy" / "Em tự khám phá".

### `frontend/src/components/LiveClassStrip.tsx` · offline · HISTORICAL_REMOVED

BIÊN duy nhất nối tầng lớp học vào xưởng 3D: đọc `useClassroomStore`, phân vai
(giáo viên → dock, học sinh → chỉ báo + giơ tay), rồi trả xuống một mẩu JSX qua
prop `daiLop`. `Scene3DExplorer` vì thế **không bao giờ import store lớp học**.

`LiveClassStrip({ tomTat })` (run `classroom-band-fit`): bản CHỈ ĐỌC cho chip lớp của `NhomLop` trên màn chật —
`live-tom-tat` = chấm trạng thái + số em giơ tay + tên lớp (giáo viên), `StudentLiveIndicator` + «Đã báo cô/thầy»
(học sinh), «Lớp học» khi không có lớp. Không hỏi phiên (dải đầy đủ cùng trang đã hỏi; hai bản đọc chung store).
`SimulationWorkspace` truyền `daiLop` chỉ khi có bài được giao hoặc người dùng là giáo viên, kèm `daiLopTomTat`.

`useTeacherStateReport` chặn bão HTTP: chữ ký + nhịp tối thiểu 700ms, chỉ gửi
khi TIÊU ĐIỂM thật sự đổi — một `STATE_UPDATE` mỗi khung hình lúc xoay hình
không phải đồng bộ, là bão.

### `frontend/src/components/MonitorView.tsx` · `MonitorRoute.tsx` · offline · HISTORICAL_REMOVED

Bảng **theo dõi lớp** — một TRANG riêng, không phải cột cạnh canvas: 32 học
sinh cạnh khung 3D thì cả hai đều không dùng được. `MonitorView` nhận
`classId`/`className` qua props (SSR test được); `MonitorRoute` là cầu nối đọc
store.

Không điểm, không đúng/sai, không "em này đang gặp khó khăn". Bộ lọc mang tên
TRUNG TÍNH — «Chưa hoạt động gần đây» mô tả một sự kiện quan sát được, còn
"đang gặp khó" là một phán quyết mà bảng này không có quyền. Giơ tay lên đầu
danh sách; sắp phần còn lại theo ĐỘ CŨ, không theo số lần bấm.

### `frontend/src/state/classroom-sync.ts` · offline · **0 gọi model** · HISTORICAL_REMOVED

Sở hữu **luật đồng bộ lớp học** dưới dạng HÀM THUẦN: `apDungPhien` ·
`nenGuiTienDo` · `NHIP_PHIEN_MS` · `NHIP_THEO_DOI_MS` · `CHUA_THAY`.

Ở hàm thuần chứ không trong store vì đây là luật dễ sai nhất của cả tính năng —
*khi nào trạng thái giáo viên được ghi đè lên thao tác học sinh* — và zustand
SSR luôn trả trạng thái đầu (`§8` #8) nên một test qua store xanh vì không có
gì xảy ra.

**BA nhánh, không phải hai.** BÁM THEO → lệnh mới nào cũng áp. TỰ DO → không
áp. GỌI VỀ (`syncCmdId` tăng) → áp ĐÚNG MỘT LẦN rồi trả lại tự do. Gộp "gọi
về" vào "bám theo" thì giáo viên phải đổi chế độ để gọi cả lớp, và quên bật
lại là cả lớp bị khoá mà không ai hiểu vì sao.

`seen.roundId` đặt lại mốc khi đổi tiết: không đặt lại thì một `cmdId` lớn của
tiết cũ nuốt mọi lệnh của tiết mới. Phiên `null` (hết tiết) KHÔNG hoàn nguyên
gì — kéo học sinh về một trạng thái "sạch" là xoá công của em ấy.
Test: `classroom-sync.test.ts` (17).

### `frontend/src/components/canvas-first-shell.test.tsx` · offline

Khoá luật **xưởng 3D KHÔNG có cột điều hướng thường trực**. Soi MÃ NGUỒN + CSS
chứ không render: `App` đọc zustand, mà SSR luôn trả trạng thái đầu (`§8` #8),
nên `renderToString(<App/>)` sau khi nạp envelope vẫn ra màn hình
chưa-đăng-nhập — mọi khẳng định "không chứa cột trái" sẽ xanh vì màn hình rỗng.

Bốn thứ khoá: vỏ rẽ nhánh theo `hopLeScene3D` (cảnh ĐÃ DỰNG) chứ không theo
`visual_mode` (được KHAI) · CSS thu cột về 0 · `:not(.is-drawer-open)` để ngăn
kéo vẫn thắng · xưởng có chip «Menu» làm đường ra. Cộng một phép kiểm HÀNH VI
trên bài mẫu thật. ⚠️ Guard bóc chú thích trước khi quét — chú thích giải thích
*"vì sao không dùng visual_mode"* khớp đúng mẫu cấm.

### `frontend/src/data/geometry-samples.ts` · offline · **0 API call**

Sở hữu **bài mẫu hình học chạy ngay**. Export `GEOMETRY_SAMPLES` ·
`geometrySampleById`. Đọc `geometry-samples.json` — file **SINH RA** bởi
`backend/scripts/build_geometry_samples.py`, **không sửa tay** (chạy lại là ghi
đè).

Vì sao tách khỏi `sim-samples.ts`: mẫu ở đó VIẾT TAY (`config: {inputA: 0}`),
còn ở đây `config.frames` do interpreter sinh và `scene3d` do **kernel** tính —
viết tay chúng là đặt toạ độ kết quả vào tay người, đúng thứ R0 cấm.

Ba bài phủ ba loại hoạt động trong phạm vi đề tài: dựng hình/thiết diện · quan
hệ song song–vuông góc · khoảng cách/thể tích/góc. Đáp án kiểm tay: thiết diện
4 đỉnh hình vuông cạnh 1 ở `z=2` · `sin² = 1` (BC ⊥ (SAB)) · `V = 16/3`, `d = 4`.

⚠️ Đây là lối vào **không-cần-AI** DUY NHẤT của miền hình học. Trước 2026-08-30
`SAMPLES` (17 bài Tin học) là toàn bộ đường ấy, nên mở app không có khoá API thì
không có bài hình học nào chạy được — kể cả để soát giao diện.

### `backend/scripts/build_geometry_samples.py` · offline · 0 API call

Bộ SINH bài mẫu trên. Chương trình dựng do NGƯỜI viết (như `oracle_result` của
tập DEV), nhưng **không một toạ độ kết quả nào** viết tay: đi đúng đường sản
phẩm đi — `compile_semantic_program_to_envelope` → `interpreter` →
`build_simulation_state` → `build_scene3d`. Dừng khi chương trình chạy không
trọn (`status != "completed"`) hoặc cảnh 3D rỗng.

### `frontend/src/simulations/domains/geometry/scene3d-subentities.ts` · offline

Sở hữu **THỰC THỂ CON THỊ GIÁC** — mặt và cạnh của một khối, dựng từ topology
`faces` đã có. `deriveVisualSubEntities` · `withSubEntities` · `faceId` ·
`edgeId` · `parentSolidOf` · `isSubEntity` · `faceLabel` · `entitiesPresentAt`.

Cộng **`canhThietDien(o)`** — thẩm quyền DUY NHẤT cho *"miếng cắt gồm những cạnh
nào, theo thứ tự nào"*: ưu tiên `o.steps` (có `face_index`), rơi về cạnh liên
tiếp của `polygon` khi thiếu. Cây phân rã và **renderer** đều gọi nó. Trước
2026-09-12 phép suy ấy nằm kín trong thân `deriveSectionSubEntities`, nên
renderer không với tới và đành dựng trọn `polygon` — bốn sự kiện `EXTEND` của
trace cho ra bốn khung hình trùng khít (xem `tienTrinhDung` ở `scene3d-model.ts`).

Vì sao cần: `solid` là **một** đối tượng mang `faces` là bảng chỉ số, nên học
sinh nhìn thấy bốn mặt mà không bấm được vào mặt nào. Đây là **dữ liệu nhìn**,
KHÔNG phải `GeometryState` thứ hai: không một toạ độ nào được TÍNH ở đây,
không `cross`, không pháp tuyến. Mặt giữ **id ĐIỂM NGỮ NGHĨA**, không giữ bản
sao toạ độ làm nguồn.

Phụ thuộc **`vertex_ids`** do backend phát: `faces[i][j]` là chỉ số vào
`vertices`, còn `depends` đã bị `dependency_graph` sắp theo thứ tự chữ nên vị
trí thứ `k` của nó không còn là đỉnh thứ `k`. Thiếu `vertex_ids`, lệch số
lượng, hoặc chỉ số mặt ngoài biên ⇒ **bỏ qua cả khối**, không sinh một phần:
cây thiếu vài mặt còn đọc được, cây có mặt gồm điểm sai thì nói dối về hình.
Cạnh khử trùng theo cặp **không hướng**. `entitiesPresentAt` cho mặt/cạnh xuất
hiện đúng lúc khối cha xuất hiện — chúng không có sự kiện riêng, và bịa một sự
kiện là dựng timeline thứ hai. Test: `scene3d-subentities.test.ts` (21 ca).

**THIẾT DIỆN — nhánh thứ hai, cố ý KHÔNG dùng chung với khối** (2026-08-30).
`deriveSectionSubEntities` · `sectionVertexId` · `sectionEdgeId` ·
`sectionFaceId` · `sectionDetails` · `sectionViewIds` · `sectionCycleLabel`.
Khối có `faces` là bảng chỉ số vào những điểm ĐÃ CÓ TÊN; thiết diện thì đỉnh là
**giao điểm mới do kernel tính**, thường không trùng đỉnh nào và không có tên
trong chương trình — nên ở đây không có `vertex_ids` để đọc, chỉ có `polygon`
(đã sắp) và `steps` (mỗi cạnh kèm `face_index`). Cạnh đi theo `steps` vì
`face_index` trả lời *"cạnh này nằm trên mặt nào của khối"*.

Tên đỉnh lấy bằng **trùng toạ độ CHÍNH XÁC** với một `point3` trong cảnh — đây
không phải suy đoán, toạ độ là chuỗi phân số đã tối giản nên `===` là mệnh đề
đúng-hoặc-sai. Hai điểm cùng toạ độ ⇒ **bỏ tên**, không chọn bừa.
`sectionCycleLabel` trả `null` khi còn một đỉnh chưa tên: `"MN-đỉnh 3-Q"` không
phải cách ai gọi một thiết diện. ⚠️ `_banDoDiem` phải **bỏ qua thực thể con** —
đỉnh thiết diện cũng là `point3` cùng toạ độ, tính cả chúng thì mọi đỉnh đều
"trùng hai điểm" và luật khử nhập nhằng xoá sạch mọi cái tên (đã xảy ra thật ở
lượt chạy đầu). `sectionDetails` tra khối/mặt phẳng theo **KIỂU** trong
`depends`, không theo vị trí — `depends` đã bị sắp theo thứ tự chữ.
Test: `scene3d-section.test.ts` (39 ca — 32 gốc + 7 của w15 về phần tô thiết diện khép
kín; cảnh là đầu ra THẬT của backend ở `scene3d-section-fixture.json` và fixture
`cross_section_positive.json` của run w14).

### `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` · offline

Khối THĂM DÒ: cây phân rã + khung nhìn + ô soi + thao tác xem. Sở hữu **thẩm
quyền chọn DUY NHẤT** — đúng một `useState<InteractionState>`; cây và khung
nhìn cùng đọc `selected_id` và cùng báo về một hàm `chon`. Không
`treeSelected`/`viewportSelected` (có test khoá, và test ấy **bỏ chú thích
trước khi soi** vì docstring của chính file nhắc hai tên ấy để cấm chúng).

Cây dựng từ `semanticTree(withSubEntities(scene))`: mỗi KHỐI là một nút gốc,
dưới nó là hạng mục `Điểm · Cạnh · Mặt` (tiếng Việt — bề mặt học sinh không
nói tiếng máy). **Không dựng hạng mục rỗng.** Vật chưa dựng tới ở bước hiện
tại vẫn nằm trong cây nhưng **mờ và không bấm được**: giấu hẳn thì cây nhảy
chỗ mỗi bước, cho bấm thì học sinh chọn được một vật chưa tồn tại.
Không `fetch`, không LLM — có test quét cả ba file của cụm.
Test: `Scene3DExplorer.test.tsx` (SSR + hàm thuần; kho không có
`@testing-library/react`, xem `MANUAL_UI_DEMO` trong báo cáo wave).

### `frontend/src/simulations/domains/geometry/interaction-state.ts` · offline

Sở hữu **`InteractionState`** — CÁCH NHÌN, tách hẳn khỏi `GeometryState`.
Thuần, tất định, **0 lời gọi mạng/LLM** (không nhận `fetch`, không nhận client).

`selected_id · hidden_ids · isolated_ids · exploded_groups · transparent_ids ·
current_step`, cùng các phép thuần: `select`/`toggleSelect` ·
`hide`/`show`/`showAll` · `isolate`/`isolateGroup`/`clearIsolate` · `isVisible`
· `explode`/`collapse`/`collapseAll` + `visualTransformOf` ·
`directDependencies`/`dependencyClosure`/`highlightSet` · `setStep` ·
`semanticTree` · `serialize`/`deserialize`/`reset`.

**`directDependencies`/`dependencyClosure` đọc `objects[].depends` do backend
gửi**, KHÔNG dựng lại đồ thị bằng cách bóc chuỗi `producer` — dựng lại là đẻ
nguồn sự thật thứ hai. Hệ quả: chất lượng của chúng bằng đúng chất lượng của
`simulation_state.dependency_graph`. Đã đo được một lần: bộ lọc bên backend cắt
mất mọi cạnh trỏ tới vật DẪN XUẤT, và bấm vào đáp số `R` trả về **rỗng**
(`GEOMETRIC_DEPENDENCY_VISIBILITY_BRIDGE`, 2026-09-04). Khoá bởi
`scene3d-causal-selection.test.ts` trên **cảnh thật** —
`scene3d-circumsphere-fixture.json`, đầu ra backend của ca `circumsphere`.
⚠️ Phân biệt hai đường: *tua* dùng `objectsAt`/`highlightedAt` (đọc `events`)
nên nó **chưa từng hỏng**; chỉ *chọn* đi qua `depends`.

**Bất biến quan trọng nhất**: bung hình chỉ sinh `visual_transform`, và
`visual_transform` không có mặt trong bất kỳ phép đo, checker hay bất biến
nào — toạ độ trong `Scene3D` nguyên vẹn sau khi bung. Test E khoá điều đó; nó
đỏ nghĩa là hiệu ứng nhìn đã rò vào toán học.

Hai chỗ dễ gộp nhầm, cố ý tách: **`hidden_ids` ≠ `isolated_ids`** (bỏ cô lập
không được hiện lại vật người dùng đã chủ động ẩn), và **`parent` ≠ `depends`**
(`M = midpoint(A,B)` phụ thuộc A, B nhưng không NẰM TRONG chúng).
`dependencyClosure` duyệt có `đã thăm` nên đồ thị có chu trình vẫn dừng.
Phát lại dùng `objectsAt`/`highlightedAt`/`narrationAt` của `scene3d-model`,
KHÔNG tự tính lại. Test: `interaction-state.test.ts` (A–L, 33 ca).

### `frontend/src/simulations/domains/geometry/scene3d-model.ts` · offline

Kiểu dữ liệu + phép chiếu **THUẦN** của cảnh 3D hình học: `Scene3D`,
`SceneObject`, `SceneEvent`, `RENDER_KINDS`, `toNumber`, `toVec3`, `objectsAt`,
`highlightedAt`, `narrationAt`, `stepCount`, `clampStep`, `tienTrinhDung`,
`vatToTrung`, và hai hằng trình bày `PLANE_DISPLAY_SIZE` /
`LINE_DISPLAY_HALF_LENGTH`.

**Dòng thời gian HÌNH HỌC (W12)** — `geometryTimeline(scene)` →
`GeometryStep[]`: một PHÂN HOẠCH liên tiếp của dãy sự kiện (cùng khuôn `pacer`,
bất biến #32); bước mới mở ở sự kiện `GEOMETRY_CONSTRUCTION` làm đổi chữ ký
hình (vật vẽ được + tiến độ thiết diện), `MEASUREMENT`/`EXPLANATION` vào
`solution`, `FINAL_RESULT` vào `results` của bước đang mở; khung hiện là
`anchor` = sự kiện cuối đoạn (bất biến #31 giữ nguyên). Loại đọc từ
`semantic_kind` có cấu trúc; cảnh không gõ loại ⇒ mỗi sự kiện một bước như cũ.
Điều hướng: `geometryStepCount`, `geometryStepOf`, `anchorOfGeometryStep`,
`geometryAnchor`, `nextGeometryStep`, `prevGeometryStep`, `isFirstGeometryStep`,
`isLastGeometryStep`; trình bày: `geometryFocusAt`, `geometryNarrationAt`,
`geometryHighlightedAt` (bước dựng cuối không tô). Lớp lời giải:
`geometryStepList(scene)` → `{index, anchor, label}[]` (regular-square-pyramid-w01): một mục mỗi bước dựng,
nhãn = `geometryActionLabelAt` ‖ lời kể ‖ "Dữ kiện đề cho" — nguồn của panel «Các bước dựng».
`quantityChoices(scene, step)` → `{results, steps, givens}` id đại lượng ở bước, bỏ dòng `same_as` trùng —
nguồn của ngăn «Đại lượng» (`Scene3DExplorer`, `ngan === "dai-luong"`).
`solutionAt(scene, step)` → `SolutionLayer {givens, steps, results}` gồm
`SolutionItem` (công thức chỉ khi có tham chiếu nhất quán, `basis` =
`numericalBasis`, đáp số ở `results` và không lặp ở `steps`). Test:
`scene3d-geometry-timeline.test.tsx` (sáu cảnh w11, kỳ vọng số bước từ phép đếm
độc lập).

⚠️ **`vatToTrung(objs)` trả về những vật KHÔNG được tô mảng nền, vì một vật
khác đã tô đúng khối ấy rồi.** Một trace hoàn toàn hợp lệ có thể mang hai vật
trùng khít: ca `p5` có cả `khối nón` (đỡ nghĩa vụ thể tích) lẫn `hình nón` (đỡ
nghĩa vụ diện tích xung quanh), cùng `radius_sq`/`height_sq`/`apex_or_top`; `p4`
cũng vậy. Mỗi vật tự tô một lớp 0,07 nên chỗ ấy nhận **hai lớp** và mảng tô đọc
ra đậm gấp đôi mockup (đo: mockup `rgb(234,233,231)`, sản phẩm `rgb(224,…)`).
Không sửa được bằng phép kiểm chiều sâu — hai mặt trùng khít có cùng độ sâu nên
mọi `depthFunc` đều cho cả hai qua; cũng không sửa ở backend — hai vật ấy là dữ
liệu đúng. Luật nằm ở tầng trình bày: **mảng tô là thuộc tính của KHỐI, không
phải của mỗi cái tên trỏ tới khối ấy.** Vật sau vẫn dựng đủ cạnh, đường bao và
lớp chiều sâu. Khoá bởi `scene3d-visual-language.test.tsx` (4 test, 4 phép tiêm
lỗi đã chứng).

⚠️ **`objectsAt` chỉ trả lời *"vật đã xuất hiện chưa"*, và câu ấy thiếu một
nửa.** `tienTrinhDung(scene, id, step)` là chỗ DUY NHẤT đọc `SceneEvent.action`:
nó đếm số sự kiện `EXTEND` đã xảy ra (`soCanh`, `null` khi vật không dựng luỹ
tiến) và cho biết sự kiện đóng hình `STEP` đã tới chưa (`daDong`). `EventAction`
khai `"EXTEND"` từ đầu nhưng tới 2026-09-12 mới có nơi đọc; trước đó thiết diện
hiện trọn ngay từ sự kiện đầu và năm bước cuối cho năm khung hình y hệt nhau.
Khoá bằng `scene3d-progressive-section.test.ts` (19 test, 3 phép tiêm lỗi).

**KHÔNG import `three`** — có test khoá (kiểm danh sách `from`, không kiểm chuỗi
thô: chữ `three` nằm trong văn xuôi docstring). Nhờ vậy *cái gì hiện ra ở bước
nào* kiểm được mà không cần WebGL, cùng khuôn `layerDepth`/`sideX` của
`network/encap-ui3d.tsx`.

`toNumber` là **chỗ DUY NHẤT** float xuất hiện trong toàn chuỗi — backend giữ
chuỗi phân số tới tận đây vì kernel so bằng đúng, không epsilon. Chuỗi hỏng
**NÉM** thay vì trả `NaN`: một `NaN` lọt vào buffer three.js làm cả mesh biến
mất không báo gì.

`objectsAt` tính từ `events` chứ **không** từ `objects`: `objects` là trạng thái
CUỐI, chiếu thẳng nó ra thì học sinh thấy ngay hình hoàn chỉnh và mục tiêu sư
phạm (*"hình được hình thành thế nào"*) biến mất.

### `frontend/src/simulations/domains/geometry/scene3d-zup-lifecycle.test.tsx` (2026-09-12) · offline

Khoá **VÒNG ĐỜI khởi tạo camera**: `cam.up.set(0, 0, 1)` phải chạy **trước**
`new OrbitControls(...)`, vì OrbitControls chụp `camera.up` ngay trong hàm dựng.
Đặt muộn hơn thì controls quay vị trí quanh Y trong khi camera dựng khung theo
Z — hợp của hai phép quay quanh hai trục không trùng nhau cho **trục đổi mỗi
khung** (`56350f7`: ‖trục‖ 0,59–0,66 thay vì 1,000).

Hai tầng, cố ý:

- **hành vi** — dựng camera + controls THẬT ở cả hai thứ tự rồi hỏi bằng API
  công khai `getPolarAngle()`: đặt camera tại `target + (0,0,10)`, trục quỹ đạo
  Z cho cực ≈ 0, trục Y cho cực ≈ π/2. Ba nền đỏ đi kèm.
- **ràng buộc vào sản phẩm** — đọc `scene3d-view.tsx` bằng **AST TypeScript**,
  không bằng `indexOf`: một phép so chuỗi vẫn xanh khi dòng ấy nằm trong chú
  thích hoặc một nhánh chết. Kiểm `.up.set` đúng một lần, đối số đúng `0, 0, 1`,
  đứng trước mọi `new OrbitControls`, và controls chỉ tạo một lần.

Ba phép tiêm đã chứng ĐỎ: bỏ hẳn dòng · chuyển xuống sau controls · đổi
`(0,1,0)`. Báo cáo: `docs/evaluation/reports/SCENE3D_MINIMAL_Z_UP_CAMERA_IMPLEMENTATION.md`.

### `frontend/src/simulations/domains/geometry/scene3d-view.tsx` · offline

Renderer 3D `display(scene, step)` bằng three.js + `OrbitControls`. Sở hữu
`Scene3DWorkspace`, `buildObject3D`, `tryCreateWebGLRenderer`,
`GEOMETRY_WEBGL_FALLBACK`, `matCatBet`.

⚠ **Sở hữu BẢNG MÀU `MAU` — ngôn ngữ hình học, duyệt 2026-09-11.** Luật: mỗi
màu MỘT vai, đọc được không cần chú giải. Bản trước gán màu theo *nguồn gốc*
vật (điểm tự do xanh, điểm dẫn xuất đỏ) — đúng kỹ thuật, vô nghĩa với người
học, và tiêu hai màu mạnh nhất cho thứ không ai hỏi. Nay: `mesh` cạnh thấy +
điểm `#1F1F1F` · `khuat` cạnh khuất `#7D7975` · `section` thiết diện `#D95A43`
· `line` đường dựng `#99948F` · `surface` mặt phẳng `#77736F` · `highlight`
`#0075DE`. `line` và `section` từng là MỘT màu — đó là lý do thiết diện của
`p3`/`p6` đọc ngang hàng với một đường phụ.

⚠ `duongHaiLuot` nay nhận **màu riêng cho phần khuất** (tham số thứ sáu). Cạnh
khối truyền `MAU.khuat`; thiết diện để trống ⇒ hai phần cùng màu, vì chúng là
MỘT vật ở hai trạng thái nhìn thấy. Và **thiết diện đa giác** (`o.type ===
"section"`) nay cũng đi hai lượt — trước đó nó là một `THREE.Line` liền, nên
cạnh sau của thiết diện `p1` hiện y hệt cạnh trước.

⚠ `matCatBet(n, phuongViDo)` — GUARD thiết diện bẹp. Phép so phải **ba chiều**
(`|d̂·n̂| < 0,15`), không phải hiệu phương vị: một ca tổng hợp có thiết diện
chiếu ra tỉ lệ trục **0** mà hiệu phương vị là 125°, nên lối so phương vị bỏ
lọt nó. Khoá bởi `scene3d-visual-language.test.tsx`.

Cùng hợp đồng `network/encap-ui3d.tsx`: KHÔNG engine thứ hai, KHÔNG tính lại,
mesh/camera/vật liệu **renderer-owned** (ref/closure), không vào store.

⚠️ **Không suy luận hình học** — có test cấm `.cross(` `.dot(` `intersect`
`Raycaster` `distanceTo` `angleTo`. Mặt phẳng vô hạn được vẽ bằng cách đặt một
`PlaneGeometry` cỡ cố định tại `point` rồi xoay theo `normal` bằng
`setFromUnitVectors` — pháp tuyến là **dữ liệu đã có**, xoay theo nó là dùng thư
viện chứ không phải suy ra mặt phẳng từ ba điểm.

⚠️ **Không phải GeoGebra**: test cấm `<button` `<input` `<select`
`DragControls` `TransformControls`. Hình ở đây **không dựng được bằng chuột** —
nó chỉ đến từ một chương trình đã qua thẩm định. Người học điều khiển **thời
gian** (bước dựng) và **góc nhìn**, không phải nội dung hình.

`readout` trả `null` có chủ đích: đại lượng đo được không có vị trí hình học,
nên nó hiện ở bảng chữ bên cạnh chứ không phải một nhãn lơ lửng trong khung 3D.

### `frontend/src/simulations/domains/geometry/polygon-triangulate.ts` · offline

Chia tam giác một đa giác **phẳng ĐƠN** trong không gian — **kể cả LÕM**. Sở
hữu `chiaTamGiac(pts) → [i,j,k][]`, `dienTichCoDau(xy)` (shoelace) và kiểu
`Diem3`. Cắt tai (ear clipping) trên một hệ trục 2D cục bộ của mặt phẳng chứa
đa giác. Người dùng duy nhất: `scene3d-view.tsx`, ở **cả hai** nhánh dựng mặt
(`render === "mesh"` và `type === "face"`).

Thêm 2026-09-07 (`NONCONVEX_POLYHEDRON_VOLUME_FOUNDATION`). Trước đó cả hai
nhánh dùng **quạt tam giác** từ đỉnh đầu — chỉ đúng với mặt LỒI. Với mặt lõm,
quạt **lấp mất phần lõm**: hình vẽ ra trông hợp lý mà sai. Sửa thể tích ở kernel
mà để renderer lấp phần lõm là chữa nửa bệnh — con số đúng, thứ học sinh NHÌN
THẤY vẫn sai. Đo được trên đáy `A(0,0) B(4,0) C(4,4) D(2,1) E(0,4)`: diện tích
thật **10**; quạt từ `A` phủ **14**, quạt từ `E` (đúng winding khối dùng) phủ
**22**.

⚠️ **KHÔNG phải một thẩm quyền hình học thứ hai** — nó không quyết định gì về
hình. Thứ tự đỉnh quanh mặt do kernel quyết; module chỉ **nối** chúng lại, và
mọi tam giác trả về là ba **CHỈ SỐ** vào chính mảng đầu vào, nên không toạ độ
nào do frontend sinh ra. Vì thế nó nằm trong danh sách nguồn được phép của guard
biên ở `scene3d.test.tsx` — kèm lý do viết thẳng trong guard.

Fail-closed: trả `[]` khi đa giác suy biến (< 3 đỉnh, mọi đỉnh thẳng hàng) hoặc
**tự cắt** (không cắt được tai nào). Người gọi khi ấy không vẽ gì, thay vì vẽ
một thứ vô nghĩa.

Test: `polygon-triangulate.test.ts` (module — diện tích, bất biến với
cyclic-shift/chiều duyệt/tịnh tiến/mặt phẳng nghiêng, suy biến, bow-tie) +
`scene3d.test.tsx` khối `(5D-lõm)` (renderer — `RENDERED_PROJECTED_AREA`,
`NOTCH_REMAINS_EMPTY`, `TRIANGLE_OVERLAP_OUTSIDE_FACE`, đo trên buffer THẬT mà
`buildObject3D` phát ra).

### `frontend/src/simulations/domains/geometry/scene3d-playback.tsx` · offline

Trình **PHÁT LẠI** quá trình dựng (Phase 5E): `Scene3DPlayer`. Bọc
`Scene3DWorkspace` và thêm điều khiển **thời gian** — lùi · phát/dừng · tiến ·
thanh chọn bước — cùng bảng *"đang dựng / dựa trên"* (⚠️ **ĐÃ GỠ ở
regular-square-pyramid-w01**, ROADMAP §0.1-8: lặp dòng thuyết minh và ô soi; thay bằng nút + panel
**«Các bước dựng»** `geo3d-cac-buoc` đọc `geometryStepList` — mỗi bước một nút, `aria-current="step"`, bấm ⇒
dừng phát rồi đặt bước theo neo; prop `stepsOpen`/`onStepsOpenChange` do xưởng giữ, vắng thì tự giữ). Từ W12 thanh bước đi qua
BƯỚC DỰNG (`geometryTimeline`), không qua sự kiện: khung hiện luôn là neo của
bước dựng chứa `current_step`, tự phát dừng ở bước dựng cuối, và ngay dưới là
bảng lời giải `Scene3DSolution`.

Tách khỏi `scene3d-view.tsx` vì renderer là `display(scene, step)` và có test
cấm `<button`/`<input` trong đó. Luật ấy không phải "cấm mọi giao diện" mà là
*"khung 3D không được là chỗ dựng hình"* — điều khiển thời gian là việc khác.

⚠️ Ranh giới kiểm được: component này **chỉ phát ra một số nguyên** `step`. Test
cấm nó chạm `xyz`/`normal`/`vertices`/`toNumber`, cấm import `three`, và khoá
**đúng ba** `useState` (bước · phát · panel bước mở/đóng — cái thứ ba từ W1 chỉ là sở thích trình bày; thêm
nữa là dấu hiệu playback bắt đầu sở hữu thứ khác ngoài thời gian). Có test chứng minh `scene` đi vào và ra **nguyên vẹn**.

⚠️ **Giảm chuyển động ở tầng JS**: tự động phát là hoạt cảnh do JavaScript
phát, mà khối `@media (prefers-reduced-motion: reduce)` của W13-A11Y chỉ chạm
tới `animation`/`transition` của CSS. `prefersReducedMotion()` (trong
`scene3d-model.ts`) ẩn nút *Phát*; người học vẫn đi từng bước bằng nút. SSR-an
toàn: không có `window` ⇒ `false`.

### `frontend/src/simulations/domains/geometry/scene3d-playback.test.tsx` · offline

Khoá ranh giới 5E: điều hướng bước thuần · giảm chuyển động ở tầng JS (4 ca gồm
`matchMedia` ném lỗi) · nhãn trình đọc màn hình · và quan trọng nhất — playback
**không đụng nội dung toán học**.

### `frontend/src/simulations/domains/geometry/scene3d-steps-panel.test.tsx` · offline

regular-square-pyramid-w01 — phần kiểm được không cần WebGL của chín chỉnh sửa ROADMAP §0.1 trên payload
thật w11: §0.1-1 card Kết quả ẩn khi lời giải thu gọn · §0.1-2 `quantityChoices` (kết quả → trung gian → dữ
kiện, không trùng `same_as`) + ngăn «Đại lượng» của xưởng chọn rồi đóng · §0.1-3/4/5 `geometryStepList` = đúng
các bước dựng, panel đóng/mở theo `stepsOpen`, chọn bước dừng phát rồi đặt neo, panel cuộn bên trong không phủ
khung · §0.1-8 không còn `geo3d-focus`. Bấm thật, đồng bộ panel ↔ phát lại và bố cục: bộ đo trình duyệt.

### `frontend/src/simulations/domains/geometry/scene3d-roles.ts` · offline

**Bảng MÀU VAI TRÒ** dùng chung (W12): `MAU_VAI_TRO` (`dich` xanh ·
`moi_dung` = `dich` · `du_kien_so` cam đậm · `trung_gian` cam nhạt · `boi_canh`
/ `nen_boi_canh` trung tính · `diem_de_cho` trung tính), `BIEN_CSS_VAI_TRO`
(tên biến CSS mang cùng giá trị) và `hexCss`. Renderer (`scene3d-view.tsx`)
đọc số hex; bảng lời giải đọc bản sao `--geo3d-vai-tro-*` trong `tokens.css`.
Review W12: cam đậm từng mang hai nghĩa (dữ kiện số / vật đang chọn), xanh
cũng hai (điểm đề cho / đích). Khoá: `scene3d-roles.test.ts` (nghĩa + đồng bộ
CSS↔TS) và `scene3d-causal-colors.test.tsx` (màu THẬT trên vật liệu three.js).

### `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` · offline

**Chính sách biểu diễn ngữ nghĩa thống nhất (`Semantic Visualization Policy`)**: phân loại 12 vai trò ngữ nghĩa toán học theo HTML chuẩn (`SOLID_SHELL`, `BOUNDARY_AND_INTERSECTION`, `HIDDEN_EDGE`, `RESULT_SECTION`, `GEOMETRIC_PLANE`, `INSCRIBED_CIRCLE`, `CIRCUMSCRIBED_CIRCLE`, `INSCRIBED_SPHERE`, `CIRCUMSCRIBED_SPHERE`, `STANDALONE_SPHERE`, `REFERENCE_EQUATOR`, `CERTIFIED_RELATION_MARKER`, `AUXILIARY_CONSTRUCTION`), phân loại provenance toán học `SceneClaimProvenance` (`GIVEN`, `DERIVED_VERIFIED`, `CONSTRUCTED`, `ILLUSTRATIVE_CHOICE`, `UNVERIFIED`, `CONTRADICTORY_OR_UNSUPPORTED`) qua `classifyPolygonShapeWithProvenance` (có hỗ trợ `chart_metric` + kiểm tra dấu `ILLUSTRATIVE_*`/`MODEL_ASSUMPTION`/`is_given: false`), tuần tự hóa sư phạm không bước tính đáp số (`buildPedagogicalConstructionPlan`, `pedagogicalStepList`), bảo toàn sắc độ toán học khi hover/click/chọn (`modulateSemanticColor`, `|Δhue| < 1.5°`), một chính sách hiển thị mặt phẳng & thiết diện mặc định duy nhất dựa trên ngữ nghĩa (`resolvePlaneSectionVisibility`), neo tấm phẳng cục bộ (`compactPlaneAnchorPoints`), trọng tâm góc nhìn sư phạm (`cauTrucSuPham`) và đường tham chiếu trình bày phi thẩm quyền (`buildContractReferenceGroup` với `authoritative: false`, không sửa `Scene3D` hay `free_objects`). Khoá: `scene3d-semantic-policy.test.tsx`, `scene3d-master-semantic-fidelity.test.tsx`, `scene3d-hybrid-contract-matrix.test.ts` và fixture hữu tỉ `frontend/src/simulations/domains/geometry/scene3d-inscribed-circumscribed-fixtures.json`.

### `frontend/src/simulations/domains/geometry/scene3d-representation-consistency.ts` · offline

**Kiểm định nhất quán biểu diễn hình học 3D theo tỉ lệ cảnh (`auditSceneRepresentationConsistency`)**: kiểm tra phi đột biến (không sửa toạ độ Backend, không chạy trong RAF/hover, ghi nhớ theo `WeakMap`) tính khớp giữa toạ độ chính xác của `Scene3D` và biểu diễn trực quan của `scene3d-semantic-policy.ts` theo từng bước dựng hoặc khung cuối — gồm `point_on_plane` (chân vuông góc witness trên `surface`/`polygon`, đa giác mặt phẳng giới hạn/cục bộ và tính đồng phẳng của `section`/`polygon3`), `point_on_line`, `intersection_consistency`, `section_connectivity`, `mesh_consistency`, cùng phân định `UNDETERMINED` khi cảnh bước đầu chưa đủ hai điểm hữu hạn (`sceneScale === 0`) và `VALID` khi đạt chuẩn tỉ lệ. Khoá: `frontend/src/simulations/domains/geometry/v9413-geometry-rendering-integrity.test.tsx`.

### `frontend/src/simulations/domains/geometry/scene3d-solution.tsx` · offline — ĐÃ GỠ ở regular-square-pyramid-w05 (thay bằng bảng «Đại lượng» + ô soi, mục W05 bên dưới)

**Bảng LỜI GIẢI** dưới thanh bước (W12): `Scene3DSolution` + `lopDongLoiGiai`.
Ba mục đọc từ `solutionAt` — Dữ kiện · Các bước tính (công thức, "Dựa trên") ·
Kết quả — đồng bộ với bước dựng đang xem; đáp số hiện ĐÚNG MỘT lần, ở Kết quả. Từ regular-square-pyramid-w01
(§0.1-1) mục Kết quả chỉ hiện khi lời giải MỞ; thu gọn thì đáp số đọc qua ngăn «Đại lượng», nhãn khi chọn và ô soi.
Mỗi dòng là một nút chọn vật (chuỗi nhân quả); lớp dòng theo tầng
`tangNhanManh` (`la-chon` · `la-so-lieu` · `la-trung-gian` · `la-boi-canh` ·
`la-diu`) và màu đọc token `--geo3d-vai-tro-*`, cùng nghĩa với khung 3D. Chú
giải ngắn chỉ hiện khi có vai trò để giải nghĩa (đang chọn, hoặc đang có vật
vừa dựng). Khổ hẹp: Dữ kiện + Các bước tính gập được (nút `geo3d-lg-gap`), Kết
quả luôn hiện. Thay dải số đo từng nổi trên khung (`geo3d-readout`, đã gỡ).

### `frontend/src/simulations/domains/geometry/scene3d.test.tsx` · offline

Khoá bốn ranh giới của 5D: renderer không tính hình học · float chỉ ở
`toNumber` · không primitive ngoài `RENDER_KINDS` · timeline đúng thứ tự dựng và
**ổn định** (cùng state cho cùng kết quả). Đồng bộ TS↔Python do
`backend/tests/geometry/test_scene3d_ts_sync.py` giữ.

### `backend/app/simulation/semantic_program/scene3d.py` · offline

Dữ liệu **CẢNH 3D** cho renderer (Phase 5C):
`SimulationState → **Scene3D** → Renderer 3D`. Xuất `build_scene3d` ·
`build_scene_events` · `RENDER_HINT`.

**Hai cách khai bán kính, MỘT cửa đọc** (2026-09-04,
`CENTER_RADIUS_CURVED_CONSTRUCTION_FOUNDATION`). `CurvedSolid` nhận **đúng một**
trong `rim_point` (điểm đã dựng) hoặc `radius_sq_khai` (bán kính khai thẳng);
`radius_sq` là `@property` nên không tầng nào mọc `if rim_point else`. Cách thứ
hai BẮT BUỘC phải có: không phép dựng nào sinh một điểm từ (điểm, độ dài), và
`r² = 7` không có điểm vành hữu tỉ nào — engine tự dựng cũng bất khả. Loại nào
nhận cách khai ấy là **cột `khai_bang_ban_kinh` của `KHOI_CONG`**, không phải
phép so `kind == "ball"` ở tầng trên (`test_04c` cấm, và nó đã bắt được bản đầu
của chính wave này). `binh_phuong_ban_kinh` là hợp đồng miền số: `mu != 0` hoặc
`r <= 0` ⇒ `CURVED_RADIUS_OUTSIDE_DOMAIN`.

**Ranh giới mạnh nhất trong cả chuỗi, và nó cưỡng chế được bằng MỘT mệnh đề**:
module này **không import gì** ngoài `typing` — nhận `dict`, trả `dict`.
`simulation_state.py` buộc phải biết `Vec3` để đọc bộ nhớ nên ranh giới ở đó
phải quét `ast` tìm tên hàm bị cấm; ở đây thì *"danh sách import phải rỗng"*, và
không có cách nào để một phép hình học lẻn vào.

`RENDER_HINT` là bảng **ĐÓNG** (7 mục): không `cylinder`/`sphere`/`curve` — thêm
là để tầng TRÌNH BÀY đẻ ra năng lực mà tầng SINH không có. `plane3`/`line3` cố ý
**không mang biên**: chúng vô hạn, và cắt chúng là quyết định của renderer, dựa
trên `depends` (tên các điểm sinh ra) mà toạ độ đã có sẵn trong cùng cảnh.

⚠️ **KHÔNG đặt tên `VisualTraceAdapter`** — `visual_adapter.VisualTraceAdapter`
đã tồn tại và làm việc khác hẳn (trace → `VisualFrame[]` cho chín nguyên thuỷ 2D
qua `visual_bindings`). Có test khoá để không ai đặt trùng.

⚠️ Scene3D đi **VÒNG QUA** đường `visual_bindings` → `envelope`, nên nó **KHÔNG
mở khoá `B` (servable)**: `learner_surface` vẫn đòi container biến động có
binding trong tập chín nguyên thuỷ đã đóng băng, và một `solid` vẫn không binding
nổi. Đo được: `geo_09` cho `executable=True · servable=False` nhưng Scene3D vẫn
dựng đủ 7 đối tượng.

> `runtime_identity.py` nay xuất thêm `semantic_environment_fingerprint()` +
> `semantic_environment_hash()` — **cùng một thẩm quyền**, không dựng vân tay
> thứ hai. Năm thành phần: `prompts` (mọi `skills/*.md`, dẫn từ
> `gemini.SKILLS_DIR`) · `grammar_card` · `synthesis_schema` · `analyze_schema` ·
> `capability` (`stable_capability_hash`). KHÔNG băm `pipeline.py` nguyên tệp —
> 794 dòng gần hết là luồng điều khiển, băm cả tệp thì mọi lần sửa logic không
> liên quan đều làm cổng đỏ, và một báo động giả là cách nhanh nhất để một cổng
> bị tắt.

### `backend/scripts/lock_cache_identity.py` + `backend/cache_identity.lock.json` · offline

KHOÁ DANH TÍNH CACHE — ghi lại **một cặp**: `CACHE_VERSION` nào đi với môi
trường sinh ngữ nghĩa nào. Không cờ ⇒ ghi lại; `--verify` ⇒ thoát != 0 khi lệch.
**0 lượt gọi model.**

Bịt lỗ `C1` của `CURRENT_ARCHITECTURE_GAP_AUDIT §12`: khoá cache runtime là
*text chuẩn hoá + `CACHE_VERSION`*, mà `CACHE_VERSION` là con số **người phải
nhớ tăng**. Đổi prompt / lược đồ model-facing / chữ ký IR mà quên bump ⇒ envelope
của một phiên bản hệ không còn tồn tại vẫn được phục vụ, không gì phát hiện.

⚠️ **Đây là CỔNG, không phải khoá cache mới.** `_cache_key` không đổi một dòng;
`test_KHOA_CACHE_san_pham_KHONG_doi` quét mã nguồn để chắc không vân tay nào lọt
vào đường chạy thật. Câu đúng là *"đầu vào tĩnh mang nghĩa không thể đổi mà
không làm cổng đỏ"* — **không** phải *"cache tự vô hiệu hoá"*.

⚠️ **Khoá đặt NGOÀI `app/` có chủ đích.** `MEASURED_SYSTEM_PATHS` gồm
`backend/app`; để khoá trong đó thì mỗi lần làm mới lại làm candidate đánh giá
hết hiệu lực — trộn hai cơ chế không liên quan.

⚠️ **Script KHÔNG tự bump `CACHE_VERSION`.** Quyết định *"envelope cũ còn dùng
được không"* là của người; đoán hộ sẽ đoán sai đúng lúc đắt nhất.

### `backend/tests/test_cache_identity.py` · offline

15 ca. Cổng chính khoá cặp (version ↔ môi trường); bốn ca **TIÊM** chứng minh nó
đỏ được — sửa prompt · thêm file prompt mới · đổi `_CHU_KY` · đổi lược đồ
model-facing. Tiêm bằng cách vá **chính `gemini.SKILLS_DIR`** mà runtime nạp,
nên một prompt mới không thể nằm ngoài vân tay: cả hai đọc cùng một chỗ.
Đã chứng minh trên cây THẬT: thêm một dòng vào `geometry_program_generator.md`
⇒ ĐỎ, nêu đúng `thành phần đổi: ['prompts']`; khôi phục ⇒ xanh.

### `backend/app/simulation/semantic_program/display_names.py` · offline

**THẨM QUYỀN TÊN HIỂN THỊ** — vật ngữ nghĩa được *gọi là gì* trước mặt học sinh.
Xuất `ten_hien_thi(bảng) → {tên: {label, notation}}` và `MO_TA_KIEU`.

Ra đời để đóng **G1** (`GEOMETRY_ARCHITECTURE_EXPRESSIVENESS_AUDIT §5`): trước
đó không tầng nào sở hữu câu hỏi này, nên `label` **rơi về `id`** và học sinh
đọc `khoang_cach_hs √22`. Bốn bậc, **không có bậc thứ năm**: nhãn mô hình đặt →
công thức gọi tên theo phép dựng (`_CACH_GOI`) → mô tả chung theo kiểu → *(cấm)*
`id` thô.

`_CACH_GOI` khoá theo **producer**, tuyệt đối không theo dạng bài; một nhánh
`if "chóp" in …` ở đây là special-case theo họ hình.

`notation` (ký hiệu ngắn in cạnh vật trên khung) ghép ĐỆ QUY từ ký hiệu toán
hạng — `(MNP)`, `d(S, (ABC))`, `V(S.ABCD)` — và **fail-closed**: thiếu một toán
hạng là trả `None`, vì `(M?P)` trông như ký hiệu thật. `None` là câu trả lời hợp
lệ và khung không in gì. Câu hỏi *"chuỗi này có phải ký hiệu toán không"* thuộc
`source_entities.ky_hieu_toan`, **không** tự bóc tiền tố lần thứ hai ở đây.

Khoá bởi `tests/geometry/test_display_names.py` — trong đó có guard TỔNG QUÁT
`test_KHONG_vat_nao_lay_id_lam_ten_hien_thi` (không liệt kê tên cụ thể).

### `backend/app/simulation/semantic_program/simulation_state.py` · offline

Lớp **TRUNG GIAN giữa interpreter và renderer 3D** (Phase 5B):
`Semantic Program → Interpreter → **Simulation State** → Renderer`.
Xuất bốn thứ: `dependency_graph` · `build_scene` · `build_timeline` ·
`build_simulation_state`.

**CHIẾU, KHÔNG TÍNH** — không một phép hình học nào, khoá bằng test quét `ast` ở
tầng import (bắt cả `cross`/`dot`/`intersect_*` chưa ai viết). Hệ quả định hình
cả thiết kế: `Line3`/`Plane3` là **vô hạn**, nên biên để vẽ *không có trong
kernel* — lớp này **không tính biên** mà chở **provenance** (`sources` = tên các
điểm sinh ra đối tượng), và renderer dựng biên từ toạ độ đã có sẵn trong cảnh.
Đó cũng là điều đúng với đề tài: cảnh mô tả *hình được tạo ra thế nào*, không
phải *hình trông thế nào*.

**`dependency_graph` lọc cạnh bằng `ir_static_check.bang_ky_hieu`, KHÔNG bằng
`memory_declarations`** (`GEOMETRIC_DEPENDENCY_VISIBILITY_BRIDGE`, 2026-09-04).
Bất biến là *"không tên ma"*; cái từng sai là **tập** dùng để kiểm nó —
`construct_*` ghi thẳng `memory[target_var]` mà không cần khai báo, nên mọi
cạnh trỏ tới một vật DẪN XUẤT bị coi là rác rồi lọc mất. Đây là consumer THỨ BA
của câu hỏi *"chương trình có vật nào"*; hai cái kia (runtime, `kiem_tinh`) vốn
đã đúng, và `OBLIGATION_BINDING_CONTRACT` sửa cái thứ tư (cổng phủ) trước đó
nhưng bỏ sót cái này. Hàm này là thứ **học sinh nhìn thấy**: nó nuôi
`interaction-state.dependencyClosure`.

**KHÔNG FLOAT**: mọi số là **chuỗi phân số** (`"1/2"`), đọc ngược được bằng
`Fraction`. Renderer hoá float ở bước cuối trước buffer. Khoá bằng test quét
toàn cây JSON.

`free` vs `derived` **dẫn xuất** từ `_producers`, không phải cờ LLM khai — cờ
khai được là cờ khai sai được, và ở đây khai sai nghĩa là một điểm dẫn xuất tự
nhận mình tự do rồi được phép kéo (Phase 5E).

⚠️ `dependency_graph()` là **API TRÌNH BÀY**, cấm dùng để thẩm định — C₁a có bản
riêng và bản đó mới là cổng. Có test quét toàn `app/simulation` để không module
nào khác gọi nó.

### `backend/app/simulation/semantic_program/domain_profile.py` · offline

Sở hữu **hồ sơ MIỀN** của route ngữ nghĩa: mỗi miền (`tin_hoc` · `hinh_hoc`) có
tập nghĩa vụ, bảng kiểu dữ kiện và cặp skill riêng. Tập nghĩa vụ **dẫn xuất** từ
bảng kiểu container của `obligations.OBLIGATION_KINDS` (nghĩa vụ nào nhận toàn
bộ chủ thể là kiểu hình học thì thuộc miền hình học) — không chép tay thành danh
sách thứ hai. Giữ luôn `detect_domain`, một heuristic từ khoá **fail-safe về phía
`tin_hoc`**: cửa duy nhất nó mở là cửa sang hình học, nên 24 target Tin học
không thể bị nó làm hỏng. Đường ĐO không dùng nó — runner truyền miền thẳng.

**BỐN MỨC, không phải ba** (sửa sau Phase 7B, 2026-08-29). `_MANH_QUAN_HE`
(`thiết diện`, `giao tuyến`, `đồng phẳng`, `chéo nhau`…) thắng cả phủ quyết Tin
học; `_MANH_DANH_TU_KHOI` (`hình chóp`, `lăng trụ`, `mặt cầu`, `hình lập
phương`…) thì **không**. Ranh giới: lớp đầu gọi tên một QUAN HỆ hoặc PHÉP DỰNG,
lớp sau gọi tên một VẬT — đề hỏi *làm gì* chứ không hỏi *có vật gì*. Bản gộp
hai lớp kéo nhầm ba đề Tin học hợp lệ sang hình học (*"viết chương trình tính
thể tích **hình chóp**"*).

⚠️ **Lỗ đã ship và đo được ở Phase 7B**: `hình lập phương` — khối mà bốn ô
`BANG_O` dùng (A06 · A08 · A09 · A10) — không nằm trong cụm mạnh. Đề góc trên
hình lập phương RẤT NGẮN, chỉ gom được hai cụm yếu, dưới ngưỡng ba ⇒ `tin_hoc`
⇒ ngoại lệ hình học của cổng phạm vi không áp ⇒ **hai ô GÓC chết ở `scope` 3/3
lượt mỗi ô**, 0 nghĩa vụ, và học sinh nhận thẻ *"bài này thuộc môn khác"*.

⚠️ **`_MANH_MOI_NGHIA_VU` từng thiếu BỐN nghĩa vụ CÓ CHECKER** — `area` ·
`lateral_area` · `radius` · `section_matches` — nên `co_duong_thuc_thi`
fail-closed cả một LỚP đề chỉ hỏi *"tính diện tích/bán kính…"*, trong khi hệ có
đủ đường (`BANG_PHEP_DO`, `GEOMETRY_CHECKERS`). Sửa 2026-09-07, **một bảng một
thẩm quyền**: `area`/`radius` dùng **danh từ trần** (cổng này định tuyến THÔ —
đúng/sai hình học thuộc grounding · phủ · kernel · checker; bỏ sót một cách viết
là fail-closed một bài giải được), `lateral_area` ba biến thể có định ngữ,
`section_matches` dùng chung cụm *"thiết diện"* với `coplanar` — trước đó nó
định tuyến được là nhờ **MƯỢN** manh mối của `coplanar`. **Không** thêm *"diện
tích toàn phần"*: miền số cố ý từ chối tổng hai căn thức khác nhau. Bất biến
khoá bằng test **dẫn xuất** từ registry — `(analyze enum ∩ GEOMETRY_CHECKERS) −
khoá(_MANH_MOI_NGHIA_VU) = ∅` — chứ không phải danh sách chép tay:
`test_scope_gate_quantity_obligation_clues.py` (43 test, 4 phép tiêm, chấm ở
mức **TẬP** vì ở mức `bool` phép tiêm sẽ xanh giả).

**`geometry_symbol_key` nay chuẩn hoá DẤU PHẨY** — `A'` · `A′` · `A_prime` ·
`Aprime` → `A1`, bậc hai `A''` → `A2`. Trước đó hàm bỏ `_`/`-` rồi đòi
`isalnum()`, nên `'` rớt cả hai vế và `geometry_symbol_key("A'")` trả `None`:
cách viết phổ biến nhất của hình học không gian THPT **không được nhận là ký
hiệu**, và `khop_ky_hieu` không bao giờ nối được witness `A'` của hợp đồng với
biến nào của chương trình. Gộp an toàn vì `khop_ky_hieu` fail-closed sẵn —
trùng khoá ⇒ `None`, không đoán.

### `backend/app/simulation/semantic_program/postconditions.py` · offline

Sở hữu **C₂** — checker server-owned, gộp bảng Tin học với `GEOMETRY_CHECKERS`
(9 kind hình học, ở `geometry_obligations.py`). Mỗi checker tính lại tính chất TỪ
TRẠNG THÁI CUỐI bằng phép toán sơ cấp, **không cài lại thuật toán của chương
trình**; đó là điều kiện để oracle giữ được tính độc lập. `structural_traversal`
cố ý chưa có checker (lý do ghi trong file).

### `backend/app/simulation/semantic_program/geometry_obligations.py` · offline

Sở hữu **chín checker hình học** của C₂. Gọi `predicates`/`measure`, không cài
lại toán — hai tầng hình học sẽ lệch nhau ở một ca nào đó, và lệch im lặng.

`check_volume` nhận **cả `Polyhedron` lẫn `CurvedSolid`** từ 2026-09-03
(`VOLUME_VERIFICATION_BRIDGE`) và uỷ phép tính cho `geometry_exec.volume_of` —
cùng cửa với đường chạy. Nó **không** có `check_ball_volume`/`_cylinder_`/`_cone_`:
hình nào là dữ liệu (`curved_kind`), ba công thức thuộc bảng `KHOI_CONG`.
Bất biến chống tái phát nay do `tests/geometry/test_measure_checker_subject_drift.py`
giữ: **mọi** nghĩa vụ ĐO có checker phải kiểm được **mọi** kiểu chủ thể mà
`BANG_PHEP_DO` cho phép — nó duyệt hết bảng và tự thấy dòng mới.

Cùng file cũng sở hữu **`KHONG_KIEM_DUOC`** + `kieu_kiem_chung_duoc()`
(2026-09-03, `VERIFICATION_CAPABILITY_IDENTITY`): lời khai *"hợp đồng cho phép
kiểu này nhưng bộ kiểm không với tới"*, hiện đúng một mục (`angle`/`vector3`).
Nó **là mã sản phẩm chứ không phải hằng test** — `capability_fingerprint()` băm
hiệu của nó, nên nếu nó nằm trong file test thì vân tay năng lực của sản phẩm sẽ
phụ thuộc bộ đo. Test giữ đúng vai: chứng minh lời khai ấy trung thực
(`test_loi_KHAI_nang_luc_kiem_chung_khop_thuc_te_DO_DUOC` đo thật rồi so với lời
khai). Nợ chỉ đi xuống, và nay thêm một mục là **đổi `stable_capability_hash`**.

`check_section_matches` (2026-08-30) là cái khác hình dạng với tám cái kia: nó
**dựng lại** thiết diện chuẩn từ `params.solid + params.plane` rồi so CHU TRÌNH
(`same_section_cycle`). Khối và mặt phẳng lấy từ **phía ĐỀ**, không từ câu lệnh
chương trình — lấy từ chương trình thì thành tautology và ca *"cắt nhầm mặt
phẳng"* không bao giờ bị bắt. Vì sao không để `coplanar` gánh: mọi đỉnh thiết
diện sinh ra từ giao với đúng MỘT mặt phẳng nên `coplanar` **gần như luôn xanh**,
kể cả khi đa giác thiếu đỉnh. Ca chứng minh:
`test_section_capability.py::test_O_DONG_PHANG_DUNG_nhung_DA_GIAC_SAI_thi_FAIL`
— cùng dữ liệu, `coplanar` nói ĐƯỢC, `section_matches` nói KHÔNG.

### `backend/app/simulation/semantic_program/learner_surface.py` · offline

Cổng CUỐI và là cổng **duy nhất quay về phía màn hình** — mọi cổng khác nhìn về
phía chương trình. Chạy SAU `compile` vì câu hỏi là về những khung **sẽ được
phát**, không phải về ý định của chương trình. Hạ `servable=False` nhưng **giữ
`executable=True`** (`LEARNER_SURFACE_INCOMPLETE` → `verification_gap`): hệ chạy
được bài, cái thiếu là đường lên màn hình.

Bổ khuyết đúng chiều còn trống của bất biến #34: `_assert_bindings_resolvable`
hỏi *mỗi binding có biến không*; cổng này hỏi *mỗi biến đáng thấy có binding
không*. Chỉ đòi HAI lớp — container **biến động** và **witness** của nghĩa vụ —
vì đòi mọi biến là từ chối oan hàng loạt mô phỏng đúng (biến đếm, biến tạm), mà
một cổng kêu oan là một cổng sẽ bị tắt. Bảng tra HẰNG (`pairs`) không đổi giá trị
nên không bị đòi. Cùng danh sách `PLACEHOLDER_LEAKS` với
`frontend/src/simulations/learner-gate.ts` (HISTORICAL_REMOVED) — hai đầu của một luật.

**MÀN HÌNH CÓ HAI NỬA** (2026-08-25). `visual_bindings` là nửa 2D, phải KHAI;
`Scene3D` là nửa 3D, chiếu TẤT ĐỊNH. Chương trình hình học không khai binding
nào và nó ĐÚNG khi không khai — cổng đọc sót nửa kia nên từng từ chối **mọi**
chương trình hình học, kể cả bốn bài đã qua oracle ở Wave 4, và envelope rơi
xuống classifier rồi hiện "NGOÀI DANH MỤC MÔ PHỎNG" cho học sinh. `_tren_canh_3d`
bù nửa còn thiếu bằng vị từ ở `geometry_exec` (KHÔNG nhập tầng trình bày). Câu
hỏi của cổng không đổi một chữ — nó chỉ thôi nhìn sót.

Phát hiện đầu tiên của nó: fixture #18 dựng bảng tần suất suốt lượt chạy mà màn
hình không bao giờ có bảng — vì `map` là `MemoryType` đã admit mà không primitive
nào biểu diễn được. Đó là nguồn gốc của `map_view` (2026-08-23), thêm theo đúng
tiền lệ `graph_view`: mở vì một **lớp trạng thái đã admit**, nguồn phát hiện DEV,
không phải một ca SEALED. Thêm primitive ⇒ đồng bộ BỐN nơi: `contract.py` Literal ·
`visual_adapter.HANDLED_PRIMITIVES` + nhánh adapt · `test_primitive_set_frozen.py` ·
renderer `domains/semantic/ui.tsx`, rồi chạy `export_semantic_program_schema.py`.

### `backend/app/simulation/semantic_program/contract.py` — BIÊN CHUẨN HOÁ · offline

Ngoài các model IR, file này giữ **năm biên gộp cách viết**, tất cả cùng một luật:
*gộp hai cách viết của MỘT thứ, KHÔNG nới ngữ nghĩa*. Chúng tồn tại vì fail-closed
ở tầng cú pháp che mất năng lực ngữ nghĩa thật của chương trình. Mỗi biên gọi
`ghi_coercion()` khi nó thật sự gộp — xem `coercion_stats.py`; **thêm biên thứ
năm mà quên khai lớp ở đó là ĐỎ**.

- `canonical_spec_version` — `1.0` (số) ⇒ `"1.0"`. Nguồn: SEALED `7e5df014…`,
  **17/40 case** chết vì đúng lỗi này. Chặn `bool` tường minh (`True` là subclass
  của `int`). Phiên bản khác 1.0 vẫn bị từ chối.
- `canonical_container_name` — `{"kind":"var","name":X}` ⇒ `X`; mọi kind khác
  **raise có DẠY** thay vì để Pydantic nói "Input should be a valid string".
- `canonical_condition` (2026-08-23) — `hop_le` ⇒ `hop_le == true`. Nguồn: probe
  E2E, LLM viết `if hop_le and …` mà union điều kiện chỉ nhận sáu dạng mệnh đề.
  RANH GIỚI: chỉ gấp dạng mang được bool (`var/field/index/map_get/literal`);
  `arith`/`length`/`neighbors` vẫn bị từ chối vì `2+3` làm điều kiện là lỗi KIỂU
  thật — nới KÝ PHÁP không được thành nới KIỂU.
- `canonical_const_int` (2026-08-24) — `{"kind":"literal","value":1}` ⇒ `1` cho
  `for_range.step`. Nguồn: SEALED `7e5df014…`, 2 case. `start`/`end` là
  `ValueExpr` nên nhận dạng bọc, riêng `step` thì không — mô hình viết cả ba
  cùng kiểu là NHẤT QUÁN, chỉ hợp đồng là không. RANH GIỚI: chỉ gỡ `literal`
  mang số nguyên (`bool` bị chặn); `var`/`arith` vẫn từ chối vì bước nhảy phải
  HẰNG thì vòng lặp mới có biên tất định.
- `canonical_geometry_name` (2026-09-01) — `{"kind":"var","name":X}` ⇒ `X` cho
  **mọi ô toán hạng hình học**, qua alias `GeometryName`. Cùng lớp lỗi với
  `canonical_container_name`, ở miền chưa được vá: `audit_named_operand_
  ergonomics.py` đếm **16 lần** trên artifact live đã commit (`through_a`,
  `of`, `wrt`, `through[]`), nhiều hơn cả số lần lồng biểu thức thật (7). Mọi
  thứ khác — toạ độ thô, `literal`, phép dựng lồng không nâng được — bị TỪ CHỐI
  CÓ DẠY. Ô nào phải mang alias này thì `test_named_operand_slots.py` dẫn từ
  `ir_static_check` rồi soi lại từng trường Pydantic, không chép tay.

Tests: `test_spec_version_canonicalization.py`, `test_container_ref_canonicalization.py`,
`test_condition_canonicalization.py`. Sửa model ⇒ chạy
`scripts/export_semantic_program_schema.py` (ghi HAI bản — `docs/schemas/` và
**`frontend/src/simulations/domains/semantic/`**; bản frontend ở
`domains/generic/` cho tới `FRONTEND_LEGACY_FIXTURE_CUTOVER` 2026-09-02, dời
theo đúng chủ khi domain ấy gỡ — schema là hợp đồng IR **hình học**, không phải
tài sản của renderer generic; khoá bởi
`test_schema_sync.py`). BeforeValidator KHÔNG vào JSON schema nên hash schema chỉ
đổi khi model đổi.

### `backend/app/simulation/semantic_program/coercion_stats.py` · offline

Bộ đếm **bốn biên chuẩn hoá** của `contract.py` đã phải ra tay bao nhiêu lần.
Export: `ghi_coercion` · `reset_coercion` · `coercion_report` · `tong_coercion`
· `LOP_HOP_LE` + bốn hằng `LOP_*`.

VÌ SAO CẦN: bốn biên ấy cứu rất nhiều case, và chính vì thế mà chúng nguy hiểm —
gộp im lặng thì không phân biệt được *"mô hình thỉnh thoảng viết dạng khác"*
(biên làm đúng việc) với *"mô hình LUÔN viết dạng khác"* (hợp đồng đang mô tả
sai thứ mô hình phát, phải sửa ở prompt/thẻ văn phạm chứ không phải thêm lớp gộp
thứ năm). Phân biệt hai thứ đó chỉ cần một con số.

CỐ Ý KHÔNG DÙNG LẠI `app/ai/telemetry.py` dù cùng khuôn (bộ đếm trong tiến
trình, `reset`/`report`): telemetry ấy thuộc tầng `app.ai`, còn `contract.py`
nằm sâu trong `app.simulation` và không được phụ thuộc ngược lên tầng AI.

`coercion_report()` luôn trả **đủ bốn lớp kể cả khi bằng 0** — vắng mặt không
phân biệt được "chưa nổ" với "quên gắn bộ đếm". Không bao giờ ném lỗi (lớp lạ bị
bỏ qua im lặng): quan trắc mà giết được một lượt phân tích thì đắt hơn thứ nó đo.

Khoá bởi `tests/semantic_program/test_coercion_stats.py` (19 test), trong đó
nửa quan trọng là các ca ÂM TÍNH — dạng đã đúng thì KHÔNG được tính là một lượt
gộp, nếu không `coercion_rate` luôn 100% và vô nghĩa. `test_bon_lop_khop_voi_so
_bien_chuan_hoa_trong_contract` đếm bằng cách soi chính `contract.py`, không chép
tay danh sách — nó đã bắt được drift thật ngay lần chạy đầu (`canonical_const_int`
có trong mã mà `CODE_INDEX` vẫn ghi "ba biên").

Runner SEALED (đã gỡ ở `repo-cleanup`) từng đọc nó: `reset_coercion()` đầu mỗi case,
`coercion_report()` vào `sealed_cases.json`, tổng hợp thành khối `coercion_rate`
trong `sealed_summary.json`.

### `backend/tests/semantic_program/test_repair_loop.py` · offline · 0 API call

Khoá **vòng sửa ≤3 lượt** của `stage_semantic_program` — 11 test, và nó tồn tại
vì `test_stage_synthesis.py` **không** phủ được vòng lặp: sáu test ở đó xanh y
hệt nhau dù `range(MAX_SEMANTIC_PROGRAM_ATTEMPTS)` có bị đổi thành `range(1)`.
Cùng loại lỗ đã làm `stage_semantic_program` từng **không ai gọi** mà suite vẫn
xanh.

Bốn nhóm khẳng định: vòng lặp **quay thật** (hỏng lượt 1 → sửa lượt 2 → trả
spec; JSON cụt cũng kích hoạt; thành công lượt 1 KHÔNG gọi thêm) · lỗi validator
**đi vào prompt lượt sau** kèm đề bài và thẻ văn phạm còn nguyên (thử lại mù ≠
vòng sửa) · **dừng đúng ở trần** (ngân sách 520 của `RUN2_PROTOCOL §3` dẫn từ
hằng số này) · mỗi lượt hỏng phát một `semantic_program_attempt` đánh số.

**TIÊM LỖI đã chạy**: hạ `MAX_SEMANTIC_PROGRAM_ATTEMPTS` 3 → 1 thì **7/11 test
ĐỎ**. Bốn test còn xanh là đúng — chúng phủ nhánh một-lượt hoặc dẫn bound từ
chính hằng số.

⚠️ Chọn payload hỏng cho bộ test này có HAI bẫy, đều làm test xanh vì lý do sai:
(1) bốn lớp đã có biên chuẩn hoá (`spec_version`, `container` dạng `var`, `step`
bọc literal, biến bool làm điều kiện) nay được **gộp** nên không kích hoạt được
vòng sửa; (2) ba thứ tưởng hỏng mà validator vẫn cho qua — `statements` **rỗng**,
gán vào **biến chưa khai**, `value_box` trỏ **biến lạ**. Payload dùng được là
`push` vào container chưa khai.

### `backend/scripts/reliability_v2.py` · offline · **0 API call**

Phân loại thất bại 8 tầng + khối chỉ số per-case của `RELIABILITY_EVALUATION_PLAN`.
Export: `phan_loai()` · `chi_so_case()` · `tong_hop()` · `TEN_TANG` · 8 hằng
`LAYER_*`.

TÁCH KHỎI RUNNER CÓ CHỦ ĐÍCH: phân loại là phần dễ viết sai nhất **và** đi thẳng
vào bảng luận văn, nên phải kiểm được offline bằng dữ liệu bịa — còn runner thì
chỉ được chạy một lần.

**Ba lớp dùng CHUNG một mã lỗi.** `semantic_program_invalid` gộp lớp 1
(`generation` — JSON cụt), lớp 2 (`schema` — Pydantic) và lớp 3
(`semantic_validation` — validator ngữ nghĩa). Phân biệt bằng **chuỗi lý do**,
không bằng mã: Pydantic luôn mang `"validation error… for SemanticProgramSpec"`.
Ai phân loại theo `error_code` sẽ làm đỏ `test_ba_lop_nay_dung_CHUNG_ma_loi` —
và đó là mục đích của test ấy. Gộp thì bảng thất bại chỉ **sai chỗ phải sửa**:
lớp 2 chữa được bằng biên chuẩn hoá, lớp 3 thì không.

**Gán theo cổng ĐẦU TIÊN** case chết, mỗi case đúng một tầng (`tong_kiem` phải
bằng `N`). **Lớp 0 báo riêng** — chặn đề ngoài môn là hành vi ĐÚNG.

**`None` ≠ `False` ở `replay_R`/`renderer_V`/`oracle_O`**: `None` = CHƯA ĐO.
Trộn hai thứ là bịa thêm thất bại; bịa theo hướng bi quan cũng vẫn là bịa. Cùng
lý do, `G1`/`G2` là `None` khi case chết ở lớp 0 — `False` ở đó là đổ lỗi sinh
cho một case chưa bao giờ tới bước sinh.

`tong_hop()` **không tính phần trăm**, chỉ phát tử số + mẫu số: §3.3 cấm chia khi
mẫu số < 20, mà mẫu số của `R`/`O`/`V` là *số ca đã qua tầng trước* (ở lượt #1 là
3 và 1). Khoá bởi `test_reliability_v2.py` (23 test).

### ⛔ đã gỡ (/13): `cross_domain_matrix.py` và fixture Tin học của `tests/semantic_program`

Ma trận bảy lớp trạng thái Tin học (array · stack · tree · graph …) qua 11 cổng, `fixtures_coverage_18.py`,
`unseen_smoke_fixtures.py`, `execution_oracles.py` và 23 file test chỉ dùng chúng đã gỡ cùng từ vựng container của IR
(run `axo-hybrid-local-model1-finalization-test-consolidation`; danh sách + lý do từng file ở
`TEST_CONSOLIDATION_RESULTS.json` của run). Luật CHUNG mà chúng khoá được chuyển sang ca hình học:
`tests/geometry/test_geometry_coverage_gate.py` (C₁a/C₁b), `tests/geometry/test_learner_surface_3d.py`,
`tests/semantic_program/test_frame_state_invariant.py`, `tests/semantic_program/test_interpreter_fail_closed.py`.
Bản cũ nằm trong git history.

### `backend/tests/test_mocked_production_e2e.py` · offline · 0 API call

E2E qua ĐƯỜNG HTTP THẬT (`POST /api/analyze` → `main.py` → `run_pipeline` → …
→ `learner_surface` → envelope), chỉ thay `call_gemini`. Không inject envelope,
không inject store. Ba miền: array · graph · map. Chạy TRƯỚC mọi lượt live —
mọi tầng sau LLM là tất định nên tiêu quota để phát hiện lại lỗi tất định là
lãng phí (đã xảy ra ba lượt liên tiếp trong wave này).

### `backend/app/simulation/semantic_program/analyze_contract.py` · offline

Sở hữu **bề mặt `analyze` của route semantic**, tách hẳn enum dẫn xuất catalog
(spec E5). `build_request_contract` LỌC nghĩa vụ ngoài taxonomy ngay tại đây.

### backend/app/ai/pipeline.py (retired in Hybrid cutover) → `_semantic_shadow` · **live**

Quyết định route sinh **có được thử hay không** — và cố ý KHÔNG hỏi classifier
chọn target nào. Chỉ hai cổng: phạm vi (bỏ qua `GATE_SCOPE_UNDECLARED` vì đó là
lỗi hợp đồng prompt, không phải phán quyết về đề) và `execution_authority`.
Đặt nó trong nhánh generic là làm claim A phụ thuộc classifier legacy — tức đo
classifier chứ không đo route sinh. Việc **PHÁT** thì vẫn nhường module chuyên
biệt (ranh giới: không thay 24 module). Khoá bởi
`test_route_wiring.py::test_shadow_VAN_chay_khi_classifier_chon_module_chuyen_biet`.

### `backend/app/simulation/semantic_program/grammar_card.py` · **live**

Hợp đồng IR ở dạng gọn (~2,3 KB), **sinh 100% từ `contract.py`**, ghép vào
*user message* của `stage_semantic_program`. Nó thay `responseSchema` — thứ
Gemini KHÔNG nhận được vì schema IR đệ quy và nội suy `$ref` nổ ~10× mỗi bậc
(296 KB ở độ sâu 2, 3 MB ở độ sâu 3). Không có nó, mô hình bọc đầu ra trong
khoá `semantic_program`, gọi `variables` thay `memory_declarations`, và
38/40 case trượt thẩm định.

⚠️ **`SYNTHESIS_MEMORY_DECLARATION_SCHEMA_PROMPT_ALIGNMENT` (2026-09-15)** — lượt synthesis C02 thật đặt `at`
(trường của câu lệnh `declare_point`) trong `memory_declarations[0]` ⇒ một lượt sửa. Ba chỗ, MỘT nguồn khoá
(`MemoryDeclaration.model_fields`):
- **Thẻ:** dòng `memory_declarations[]:` của `grammar_card("hinh_hoc")` thêm mệnh đề ` — mỗi mục có ĐÚNG các khoá
  này` (6690 → 6733 B, trần 6750). Không liệt kê khoá lần hai.
- **`semantic_program/validator.py`:** `khoa_la_trong_khai_bao(raw)` → mọi khoá lạ trong khai báo kèm JSON Pointer
  RFC 6901 · `blocking` · chủ sở hữu · ô giá trị; `MA_KHOA_BI_BO_IM_LANG = "SCHEMA_SILENTLY_DROPPED_KEY"`;
  `_khoa_bi_bo_im_lang` (giữ tên — runner đọc) trả lời từ chối ngắn `[MÃ] <con trỏ>: … Khoá hợp lệ: …` (không giá
  trị, không chương trình, không lược đồ). LUẬT chặn không đổi: khoá mang dữ liệu bị bác; khoá trang trí (`label`…)
  không bác vì bác chúng làm đỏ replay đóng băng p4/p5 và mọi chương trình AI lịch sử, nhưng được BÁO qua
  `ValidationResult.ignored_keys` (`{"pointer", "key"}`).
- **`ai/pipeline.py`:** sự kiện observer thụ động `semantic_program_ignored_keys` (#22).
Không thêm `at` vào `MemoryDeclaration`; lược đồ xuất không đổi. Khoá: `test_memory_declaration_contract_alignment.py`
(A–M, fixture DẪN XUẤT từ chương trình p6 đóng băng — candidate thật không được lưu), `tests/grammar_card_identity.py`
(dựng lại băm thẻ trước wave 6cbba188…).

Phải liệt kê **cả giá trị enum** chứ không chỉ tên trường: tên trường nói được
*chỗ nào điền*, không nói được *điền gì* (mô hình từng viết `op: "add"` thay
`"+"`). Đặt ở user message chứ không ở `skills/*.md` để ngân sách prompt tĩnh
vẫn đo đúng thứ nó sinh ra để đo. Khoá bởi `test_grammar_card.py` (9 test, gồm
sync-lock từng `kind` và chặn rác kiểu `typing.Annotated` lọt vào).

**THEO MIỀN từ 2026-08-31.** `grammar_card("hinh_hoc")` trả bản THU HẸP —
2.877 B thay vì 4.153 B — bỏ toàn bộ IR Tin học (`enqueue`, `map_set`,
`write_index`, `neighbors`…), bỏ `visual_bindings` (cảnh 3D dựng tất định từ
bộ nhớ, nên chương trình hình học **không khai binding và đúng khi không
khai** — `learner_surface._tren_canh_3d`), và thêm KIỂU TOÁN HẠNG của từng
phép đo ngay dưới `measure`. `domain=None` ⇒ bản đầy đủ, tức hành vi Tin học
nguyên vẹn. Không phải cắt cho gọn: một primitive được LIỆT KÊ là một lựa
chọn được mời gọi — cùng cơ chế đã đo được ở `analyze` khi enum nghĩa vụ mời
cả 9 nghĩa vụ Tin học và mô hình chọn `derived_sequence` cho câu hỏi
`point_on_line`.

**NHÃN LOẠI trên TỪNG DÒNG từ 2026-09-04** (`CARD_CATEGORY_AFFORDANCE`):

```
  [LỆNH] construct_section: target_var solid:tên<solid> plane:tên<plane3> …
  [BIỂU THỨC→assign] intersect_plane_curved: solid:tên<curved_solid> plane:…
  [BIỂU THỨC→assign|construct_point] midpoint: a:tên<point3> b:tên<point3>
```

Loại dẫn từ `_tap_hinh_hoc()`; **cửa tiêu thụ** dẫn từ `_cua_tieu_thu()` — nó
đọc trường nào của câu lệnh là union phân biệt rồi lật ánh xạ, nên
`construct_point` tự hiện ra ở các phép sinh ĐIỂM mà không ai viết tay.
`_nhan_loai` **NÉM** nếu một biểu thức không có cửa nào nhận: im lặng bỏ nhãn
là quay về đúng trạng thái wave này đi sửa, mà không gì đỏ.

⚠️ Vì sao ở TỪNG DÒNG chứ không ở tiêu đề: `AUDIT_MODEL_FACING_SCHEMA_SURFACE`
đo được `intersect_plane_curved` cách tiêu đề nhóm 5 dòng và cách `assign` 15
dòng, trong khi `construct_section` — CÂU LỆNH, cùng toán hạng `solid`+`plane`
— nằm cách 9 dòng, không dấu hiệu nào trên chính dòng. `cylinder_2` (probe V2)
viết phép đầu như một câu lệnh; chín lượt sửa cứu 0 ca.

**`_ten_phep(dong)`** là chỗ DUY NHẤT biết cách đọc tên phép trên một dòng thẻ
(bỏ qua nhãn) — bên sinh và `manh_hop_dong` dùng chung; hai bản tự tách chuỗi
sẽ lệch đúng vào ngày nhãn đổi hình dạng. Khoá bởi
`tests/semantic_program/test_card_category_affordance.py` (61).

Hai bẫy NHÃN đã cắn ở đây, cùng một lớp — *nhãn sai của TA đẻ ra lỗi của NÓ*:
`construct_plane.through` (`list[str]`, **tên ba điểm**) từng bị nhánh
"list dài đúng 3" dán nhãn `[x,y,z] số hoặc chuỗi phân số`, tức dạy mô hình
viết TOẠ ĐỘ THÔ vào đúng chỗ cổng trung thực năng lực vừa dựng để chặn; và
`memory_declarations` từng mang nhãn "khối lệnh". Nhãn phải hỏi KIỂU PHẦN TỬ,
không chỉ hỏi độ dài.

`manh_hop_dong(loi, domain)` trả đúng những DÒNG của thẻ mà lời từ chối nói
tới — nguồn ngữ cảnh cho prompt sửa (§8), thay cho việc gửi lại cả thẻ.

**HAI TẦNG từ 2026-09-04** (`REPAIR_FRAGMENT_COMPLETENESS`). Tầng ① dẫn từ
**cấu trúc lỗi** — tag sai (`Input tag 'X' found using 'kind'`) và đường lược đồ
(`statements.1.assign.expr.vector_from_points.from_point`) — rồi kèm ĐÚNG mục
của phép ấy: tiêu đề nhóm, dòng chữ ký, và với BIỂU THỨC thì kèm `assign` (cửa
duy nhất tiêu thụ biểu thức). Những dòng ấy **miễn trừ khỏi trần**. Tầng ② khớp
định danh như cũ, lấp phần trần còn lại.

⚠️ Vì sao cần tầng ①, đo bằng quota thật (`cylinder_2`, probe V2): mô hình viết
`intersect_plane_curved` như CÂU LỆNH; lời từ chối liệt kê **mọi** tag hợp lệ
nên tầng ② khớp cả chín dòng câu lệnh trước, và dòng định nghĩa phép ấy —
đứng **14/15** — bị trần 12 cắt mất. Mô hình biết *sai ở đâu* mà không biết
*dạng đúng nằm chỗ nào*; chín lượt sửa cứu 0 ca.

Phân loại câu lệnh ↔ biểu thức đọc từ `_tap_hinh_hoc()`; tên toán hạng đến từ
model Pydantic qua thẻ. **Không có bảng chữ ký thứ hai** — `SIGNATURE_AUTHORITIES
= 1`, khoá bởi `test_ten_toan_hang_DAN_TU_THAM_QUYEN_chu_khong_chep`. Tiêu đề
hai nhóm là hằng số `_TIEU_DE_LENH`/`_TIEU_DE_BIEU_THUC`, dùng chung cho bên
dựng thẻ và bên chọn mảnh. Khoá bởi
`tests/geometry/test_repair_fragment_completeness.py` (22), có ca dựng lại bộ
chọn CŨ để chứng minh nó thiếu.

⚠️ **`_tap_hinh_hoc` phải dẫn từ `_KIEU_DUNG`, KHÔNG từ `_TOAN_HANG_LENH`.**
Bảng thứ hai liệt kê câu lệnh dựng có toán hạng là TÊN, và `construct_point`
**cố ý không có mặt** ở đó (toán hạng của nó nằm trong `expr`). Dẫn thẻ từ nó
nên thẻ hình học **chưa bao giờ liệt kê `construct_point`** — và mô hình dựng
mọi điểm phụ bằng `assign M = midpoint(...)`, lối duy nhất nó thấy, lối chết ở
runtime. `CLEAN_BASELINE_V1` mất 4/6 ca vì một cái tên vắng mặt trong một danh
sách. Chọn bảng nguồn ở đây là một quyết định ngữ nghĩa, không phải một chi
tiết.

### `backend/app/simulation/semantic_program/contract.py` — `_rang_buoc_lan_dau`

Sở hữu **ngữ nghĩa RÀNG BUỘC LẦN ĐẦU** của `assign` hình học, chạy ở tầng hợp
đồng nên mọi tầng sau chỉ thấy một dạng chuẩn tắc (cùng khuôn
`_nang_declare_point`).

    sinh ĐIỂM              → viết lại thành `construct_point`  (1:1)
    sinh vectơ/đường/mặt   → giữ `assign` + bổ sung khai báo
    vô hướng, giá trị thô  → KHÔNG đụng

Kiểu dẫn từ `_CHU_KY[k][1]`, không có bảng thứ hai. Vì sao hai đường: IR không
có `construct_vector`, và `construct_line` nhận hai TÊN ĐIỂM chứ không nhận
biểu thức — nên `assign` là lối duy nhất cho chúng và nó phải chạy.

Ba thứ cố ý không làm: **chỉ tầng ngoài cùng** (nâng trong `if`/`while` là mở
rộng nợ `RUNTIME_NONE_OPERAND_REACHABLE`); **không đụng vô hướng** (chúng
không qua kernel hình học và `_record_step` chụp cả scope nên bộ chấm vẫn
thấy); **không tự đăng ký giá trị thô** (nếu không thì đây là cửa sau của cổng
trung thực năng lực).

Hai ca không nâng được nay chết ở tầng TĨNH, nơi vòng sửa với tới:
`CONDITIONAL_UNINITIALIZED_TARGET` và `AMBIGUOUS_FIRST_BINDING`. Mã thứ hai
đóng lỗ `and that != "unknown"` trong `_kiem_ten` — một tên mang kiểu tĩnh
`unknown` từng lọt qua mọi phép kiểm toán hạng hình học rồi chết ở kernel.

Khoá bởi `tests/semantic_program/test_first_binding.py` (16 ca, gồm phép tiêm
lỗi hoàn nguyên `construct_point` → `assign` để chứng minh chuẩn hoá là thứ
đang giữ bất biến).

### `backend/scripts/audit_assign_binding.py` · offline

Bảng sự thật §1: bốn tầng × mỗi dạng `assign`, **đo** chứ không đọc mã. Cột
quyết định là *"giá trị nằm ở ĐÂU"* — `_set_var` đưa tên chưa khai vào
`scope_stack` còn kernel chỉ đọc `memory`, nên phép tính chạy đúng rồi câu
lệnh sau mới chết. Cột thứ hai là `provenance`, ô hay bị quên và là ô §5 cấm
mất.

### `backend/scripts/replay_first_binding.py` · offline

§11 — chạy lại 6 chương trình THÔ của `CLEAN_BASELINE_V1` dưới hợp đồng mới.
Không sửa chương trình, không đổi điểm live (giữ 2/6). Kết quả ghi dưới tên
riêng `OFFLINE_EXECUTABLE_AFTER_FIX`.

⚠️ Grounding ở đây **chỉ so được một nửa**: `probe.json` lưu tóm tắt hợp đồng
chứ không lưu `input_facts`, nên mọi `source_fact_id` đều không giải được và
`INPUT_NOT_GROUNDED` nổ kể cả cho ca đã QUA ở lượt live. Mã trung thực thì so
được (chỉ phụ thuộc `problem_text`) nên vẫn dừng; mã kia chỉ được ghi rồi đi
tiếp.

### `translate(point3, vector3) → point3` · **live** — phép affine của IR

Phép dựng điểm thứ SÁU, thêm 2026-09-01. Nằm ở `kernel.translate` (nhân),
`contract.TranslateExpr` (**cả** `PointExpr` lẫn `ValueExpr`),
`ir_static_check._CHU_KY` (chữ ký), `geometry_exec` (điều phối). Validator,
thẻ văn phạm và provenance đều **dẫn xuất** từ `_CHU_KY`, không bảng thứ hai.

**Vì sao nó tồn tại, và vì sao bằng chứng không phải "mô hình hỏng":**
`SYNTHESIS_STABILITY_K3` đếm 10 lần mô hình viết `construct_point X = arith(+,
var(P), vector_from_points(A,B))` rồi chết ở schema — đó là bằng chứng nó
MUỐN phép ấy. `scripts/audit_translation_gap.py` chứng minh câu còn lại **từ
văn phạm**: không phép sinh điểm nào nhận vectơ, và không câu lệnh nào dựng
đường/mặt từ một điểm + một phương, nên cả đường vòng *"dựng đường qua P
phương v rồi chia đoạn"* cũng đóng (`construct_line` cần hai TÊN ĐIỂM, tức
cần sẵn chính điểm ta muốn dựng).

⇒ Trước phép này `vector3` là kiểu **CHỈ-GHI**: dựng được bằng
`vector_from_points` nhưng không phép dựng nào tiêu thụ, chỉ `angle_cos` đo.

⚠️ **ĐÍNH CHÍNH 2026-09-01 — đó là câu KIỂU, không phải câu NGỮ NGHĨA.**
Báo cáo đầu kết luận `PRE_EXTENSION_EXPRESSIBLE = NO` từ bằng chứng kiểu. Sai:
IR cũ **có** biểu diễn được phép tịnh tiến bằng tổ hợp

    M = midpoint(P, S)
    Q = divide_segment(R, M, 2)      →  R + 2(M − R) = P + S − R

đúng bằng `translate(P, vector_from_points(R, S))`. Đã kiểm chạy
(`audit_translation_gap.audit_to_hop`).

⇒ `translate` là phép **dễ tìm và đúng nghĩa**, KHÔNG phải một năng lực mới.
Lý do giữ nó vẫn đứng, chỉ là một lý do khác và yếu hơn lý do đã khai: đường
vòng dùng `divide_segment` với tỉ lệ `2` để đi RA NGOÀI đoạn, trong khi hợp
đồng của phép ấy khai `t=0 → A, t=1 → B` và nêu nó là miền hợp lệ của thao tác
kéo. Nó chạy, nhưng nó nói dối về việc nó làm gì — và mô hình chưa lần nào tìm
ra nó trong 18 quan sát.

**Hai trường đều là TÊN**, đúng bất biến `test_R0_bieu_thuc_hinh_hoc_chi_nhan_
TEN` — nhận biểu thức lồng là mở đường cho toạ độ đi thẳng từ LLM vào. Muốn
`translate(A, vector_from_points(B,D))` thì viết hai câu; `assign v = …` tự
đăng ký nhờ hợp đồng ràng buộc lần đầu nên không tốn khai báo nào.

**KHÔNG nới `arith`.** `arith` là phép trên ĐẠI LƯỢNG; cho nó nhận điểm và
vectơ là biến nó thành đại số hình học quá tải, nơi `ĐIỂM + ĐIỂM` cũng "chạy"
mà không có nghĩa affine. `LEGACY_ARITH_TRANSLATION_NORMALIZATION = NO`:
payload ấy chưa bao giờ schema-hợp-lệ, nên không có gì để tương thích ngược.

Khoá bởi `tests/geometry/test_translate.py` (26 ca). Ràng buộc thiết kế của
file ấy: **không chỉ kiểm các hình dạng của bộ V2** — nếu thế thì ta đã thêm
một module theo dạng bài và gọi nó là primitive.

### `backend/scripts/audit_translation_gap.py` · offline

Chứng minh khoảng trống **từ văn phạm**, không từ việc mô hình hỏng: đọc
`_CHU_KY` và `_TOAN_HANG_LENH`, hỏi ba câu cơ học (phép nào sinh điểm · trong
số ấy phép nào nhận vectơ · câu lệnh nào dựng đường/mặt từ vectơ). Chạy lại
sau khi thêm `translate` thì nó lật sang `YES` — tức chính nó cũng là guard.

### `backend/scripts/replay_translation_intent.py` · offline

§17 — dịch **cơ học** `arith(+, var(P), V)` → `assign v = V` +
`translate(P, v)` trên các chương trình hỏng đã lưu, rồi chạy qua chuỗi cổng.
Trả lời *"cùng ý định nay biểu diễn được"*, **không** phải *"mô hình đã
đúng"*: 6/6 chương trình, 12 câu lệnh. Điểm lịch sử không đổi.

### `backend/scripts/replay_demo_cases.py` · offline

Tập DEMO của khoá luận, chạy từ **chương trình đã lưu** trong artifact có xuất
xứ rõ. 0 lượt gọi model. Mỗi ca đi trọn chuỗi tất định: thẩm định → grounding +
trung thực → thực thi → checker → transport → Scene3D, và báo cả `producer`/
`depends` trên cảnh (xuất xứ có tới được mặt học sinh không).

Bảng `DEMO` mang cả ca `ky_vong="REFUSAL"`: **"đạt" nghĩa là bị chặn ĐÚNG CHỖ**,
không phải chạy được. Một demo chỉ toàn ca xanh giấu mất nửa luận điểm — hệ
phải nói KHÔNG có địa chỉ, và `n4` là chỗ trình bày điều đó.

`RUT_GON` đếm RIÊNG: `clean-baseline-v2` không lưu `RequestContract` nên ca
thiết diện `v2_04` bỏ được cổng grounding. Gộp nó vào `DEMO_REPLAY` là báo cáo
một chuỗi đủ mà thực ra thiếu một cổng.

### `backend/scripts/audit_demo_crash_surface.py` · offline

Sáu biên **đã từng hỏng thật** trong kho này, mỗi ca kèm nơi nó hỏng — hỏi đúng
một câu: *có đầu vào xấu nào làm hệ CHẾT thay vì TỪ CHỐI không?* Kết quả
2026-09-01: **6/6 đúng tầng chặn, 0 đường ném ra ngoài**.

⚠️ **KHÔNG phải fuzzing** — thêm ca thứ bảy "cho chắc" là mở một bề mặt kiểm
thử mới. Và mỗi ca phải kiểm ĐÚNG thứ nó nói: bản đầu của ca `angle_cos` không
khai `d` nên bị chặn vì *"tên chưa khai"* chứ không vì *sai kiểu* — xanh mà
không chứng minh gì.

### `backend/scripts/name_slot_classifier.py` · offline

Phân loại **từng ô TÊN trong đầu ra THÔ** của mô hình — metric chính của
`NAME_ONLY_CONTRACT_LIVE_PROBE`. Export: `LOAI` · `phan_loai_o_ten` ·
`toa_do_ky_hieu`. Năm kết cục, ĐÓNG: `RAW_NAME` · `WRAPPED_VAR` ·
`NESTED_DERIVED_EXPR` · `RAW_LITERAL` · `WRONG_TYPE`.

⚠️ **KHÔNG gộp `WRAPPED_VAR` với `NESTED_DERIVED_EXPR`** — một cái là cái tên
viết dài ra (gỡ bọc 1:1), cái kia là một phép dựng đặt nhầm chỗ (phải nâng).
Gộp là mất đúng thứ phân biệt *"không biết cú pháp"* với *"không biết tách câu
lệnh"*. `RAW_NAME` nghĩa là đúng hình dạng wire **và** kiểu tương thích khi
kiểu suy được từ chính chương trình thô; kiểu không suy được thì vẫn tính
`RAW_NAME` vì cái sai kiểu đã có thẩm định tĩnh bắt — không đếm hai lần.

Đã kiểm ngược trên dữ liệu biết đáp án trước khi dùng: 4 lời giải chuẩn tắc ra
100% `RAW_NAME`; `t3`/`t4` của translation probe ra đúng 4 và 1 lần lồng;
chương trình `dihedral-probe-ergonomics` ra `WRAPPED_VAR=14` và `WRONG_TYPE=2`
đúng chỗ `angle_cos` trên `line3`.

### `backend/scripts/name_contract_probe_cases.py` · offline

Bốn đề của `NAME_ONLY_CONTRACT_LIVE_PROBE` + `check_contamination()` (quét thêm
`translation-probe`, `named-operand-ergonomics`). Không đề nào nói *"tịnh
tiến"*/*"vectơ"* — nói là đọc hộ mô hình phần khó. `n3` cố ý **không cần**
`translate`, để hỏi `NAME<T>` có tổng quát hay chỉ đúng với phép vừa nhìn thấy.

⚠️ Hai oracle đã bị **thay trước khi seal vì không phân biệt được lời giải
sai**: bản đầu của `n3` hỏi cos² góc giữa `AE` và `(AEF)` — `AE` nằm trong mặt
ấy nên đáp số là 1 với BẤT KỲ mặt nào qua `A`,`E`, tức một `F` dựng sai vẫn
đúng số; bản đầu của `n1` đặt cả hình trong mặt `z=2`, và khi ấy một `Q` phản
chiếu cho đúng cùng khoảng cách. Một oracle không phân biệt được lời giải sai
thì không đo được gì.

### `backend/scripts/run_name_contract_probe.py` · **live — TIÊU QUOTA**

Runner của probe. Trần TUYỆT ĐỐI 8 lượt (4 analyze + 4 tổng hợp), **0 lượt
sửa** — lượt thứ hai bị chặn TRƯỚC khi gửi. Tách hai kết luận không gộp:
`RAW_CONTRACT_COMPLIANT` (mô hình viết gì) vs `ONE_SHOT_CORRECT` (hệ chạy được
không); một chương trình raw KHÔNG đúng hợp đồng mà vẫn đúng nhờ chuẩn hoá là
kết quả HỢP LỆ, ghi `NORMALIZER_RESCUED_PROGRAM`.

`--dry-run` chạy với **provider giả** cố ý phát bản lồng + bọc `var`, 0 token.
Bắt buộc chạy trước mỗi lượt live: hai wave gần nhất đều vỡ giữa lượt live vì
lỗi bộ đo (`__call__` thay `emit`; giả định toán hạng là chuỗi), và lượt chạy
khô ở đây bắt được lỗi thứ ba — `VAR_UNWRAPS` đếm gấp đôi vì chương trình được
thẩm định hai lần trong một ca.

### `backend/scripts/audit_named_operand_ergonomics.py` · offline

Hai câu, 0 lượt gọi model. ① **Ô nào của IR hình học đòi một TÊN** — dẫn từ ba
bảng thẩm quyền (`_CHU_KY` · `_TOAN_HANG_LENH` · `_KIEU_DO`), in 30 ô kèm
`NAME<T>`. ② **Những lần mô hình LỒNG một thứ vào đúng các ô ấy** — quét mọi
chương trình THÔ trong `docs/evaluation/geometry/**`, phân loại BA đường:
`HOISTED` (nâng thành temp) · `NAME_REF_UNWRAPPED` (gỡ bọc `var`) · `REJECTED`.

Kết quả 2026-09-01: **23 lần lồng, 7 nâng + 16 gỡ bọc, 0 từ chối** — tức lớp ma
sát ĐÔNG NHẤT không phải biểu thức lồng mà là `{"kind":"var"}` bọc quanh một
tên. Ba đường phải tách: gộp `var` vào "bị từ chối" là báo cáo sai chuyện đang
xảy ra, và bản đầu của script này đã sai đúng thế.

### `backend/scripts/replay_nested_operand_history.py` · offline

§18/§19 — lấy nguyên chương trình thô model từng phát ra (artifact đã commit,
**không sửa một byte**), cho qua lớp chuẩn hoá mới rồi qua đúng chuỗi cổng sản
phẩm: schema → tĩnh → grounding + trung thực → thực thi → transport.

Đo *"hệ HÔM NAY làm gì với đầu vào HÔM QUA"* — một câu hỏi khác *"lượt ấy được
mấy điểm"*, nên phải gọi bằng tên khác và **không** đổi điểm lịch sử. Không có
đề trong artifact thì BỎ QUA grounding thay vì bịa một đề để cổng chạy được.

Kết quả: 5 chương trình có toán hạng lồng, `EXECUTABLE_AFTER_NORMALIZATION =
2/5`. Ba ca dừng là lỗi ngữ nghĩa THẬT của mô hình (`angle_cos` trên `line3` ×2,
toạ độ ký hiệu ×1) và **cả ba bị bắt trước runtime** — chuẩn hoá không che ca
nào. Chính lượt chạy này lộ ra lỗ toạ độ ký hiệu, nay bịt ở `_kiem_toa_do`.

### `backend/app/simulation/semantic_program/measure_contract.py` · **live**

Sở hữu **kiểu toán hạng, arity và ngữ nghĩa của `measure`** — một bảng,
bốn người đọc: `validator` · `ir_static_check._KIEU_DO` (dẫn xuất) ·
`grammar_card` (render cho mô hình) · thông điệp sửa.

Trước nó luật *"`angle_cos` chỉ nhận vectơ"* được viết **ba lần** (validator,
`_KIEU_DO`, nhánh `isinstance` của kernel) và **không lần nào gửi cho mô
hình**. Giá đã trả hai lần: `vector3` thêm vào `_CHU_KY` mà quên `_KIEU_DO`
⇒ chương trình dựng vectơ ĐÚNG bị từ chối, 4 lượt live chết; và thẻ không nói
kiểu ⇒ `angle_cos` trên `line3` **14 lượt / 220.898 token** (AUDIT).

Hai luật của bảng: **model-facing HẸP HƠN runtime-accepted** (`angle_cos_sq`
chỉ khai `line3|plane3` dù `_DOI_TUONG` rộng hơn — kernel chỉ có nhánh cho
đường và mặt, nên "để kernel quyết" chỉ dời lỗi sang lúc chạy, mà lỗi runtime
KHÔNG được gửi ngược để sửa); và **ngữ nghĩa, không từ khoá** (`nghia` tuyệt
đối không nhắc "nhị diện"/"côsin", vì tên `angle_cos` tự nó đã là một từ khoá
kéo mô hình về phía sai).

⚠️ **Quy kết đã sửa.** 14 lượt hỏng ấy KHÔNG do bảng "nhị diện" trong
`geometry_program_generator.md`: hai tuyến đo sinh ra chúng chạy với
`domain="geometry"`, tức nhận prompt **Tin học**, và chưa bao giờ thấy bảng
ấy. Thứ chúng thấy là dòng enum trần trong thẻ. Xem
`docs/evaluation/geometry/fresh-probe/FRESH_PROBE_REPORT.md §0`.

Ranh giới tầng: validator chỉ canh phép đo nhận `vector3`, vì `vector3` và
`point3` cùng là `Vec3` ở runtime nên khác biệt "có hướng" **chỉ tồn tại ở
tầng khai**. Phần còn lại thuộc `ir_static`/kernel. Khoá bởi
`test_measure_contract.py` (15 test).

**MỘT OPCODE = MỘT ĐẠI LƯỢNG, từ 2026-09-01.** `angle_cos_sq` từng trả cos²
cho ba cặp toán hạng và **sin²** cho cặp (đường, mặt) — một tên, hai đại
lượng, và nửa nói dối **không tự khai ra** vì ở 45° thì cos² = sin². Nay cos²
ở cả bốn cặp qua `measure.cos_sq_giua`. Chi tiết + phạm vi migration:
`docs/evaluation/geometry/ANGLE_SEMANTICS_ERRATUM.md`.

### `backend/app/simulation/geometry/measure.py` — `cos_sq_giua` · **live**

Thẩm quyền DUY NHẤT của phép phân phối góc theo cặp kiểu. Trước nó phép ấy
được viết **hai lần**: `geometry_exec._do` (đường thực thi) và
`geometry_obligations.check_angle` (đường chấm) — và bản sao mang **cùng** con
bug, nên bộ chấm tính lại *cùng một đại lượng sai* và xác nhận thay vì bác bỏ.
Một bộ chấm chép luật của thứ nó chấm thì chỉ chấm được lỗi gõ nhầm.

`cos_sq_line_plane = 1 − sin_sq_line_plane` — phép trừ đi hết trong ℚ nên vẫn
chính xác. `angle_sin_sq` **không** được mở: chỉ thị cho phép cả hai đường, và
đường này ít bề mặt trôi hơn (không đổi schema, không thêm từ vựng cho mô
hình, bộ chấm không cần biết chương trình chọn opcode nào).

Khoá bởi `tests/geometry/test_angle_semantics.py` (27 test). Ràng buộc thiết
kế của file ấy: **mọi ca dùng góc 0° hoặc 90°** — ca 45° không phân biệt được
cos² với sin², nên một bộ test chỉ chạy 45° sẽ báo XANH cho đúng con bug này.

### `backend/tests/semantic_program/test_contract_self_check.py` · offline

`PROMPT_ADVERTISES_NONEXISTENT_IR = impossible`. Quét bề mặt mô hình THẬT SỰ
nhận (skill hình học + thẻ văn phạm) và đòi mọi định danh trong backtick phải
tồn tại ở schema.

Nguồn: `fresh-probe fp_6` phát `{"kind":"perpendicular"}` **cả hai lượt** rồi
hết ngân sách — vì prompt có bảng liệt kê `parallel`/`perpendicular`/
`coplanar` dưới cột "Nghĩa vụ" kèm cột "witness", trong khi
`SemanticProgramSpec` **không có trường `obligations`**. Nghĩa vụ do `analyze`
sinh ở phía HỢP ĐỒNG; mô hình tổng hợp không có ô nào để viết chúng.

Guard này bắt cả prompt sửa lỗi ấy: bản đầu của tôi viết *"đừng phát
`perpendicular`…"* — nêu một token để cấm vẫn là gieo nó. Luật nay nói ở dạng
khẳng định, không nhắc tên.

### `backend/scripts/audit_angle_semantics.py` · offline

Bảng sự thật của `angle_cos_sq` — **đo trên hình biết trước đáp số, không đọc
mã**, vì cả wave sinh ra từ chỗ tài liệu và máy lệch nhau. Cộng phép quét §8:
chương trình đã lưu nào dùng cặp (đường, mặt).

⚠️ Bản quét ĐẦU báo **0 ca** vì chỉ đọc `memory_declarations`, trong khi `fp_5`
dựng toán hạng bằng câu lệnh `construct_*`. Một con số "sạch" sinh ra từ một
bộ quét mù — `_kieu_cua` nay gom kiểu từ cả hai nguồn.

### `backend/scripts/replay_fresh_probe_contract.py` · offline

Replay §13/§16: `fp_5` (cùng JSON, 1/3 → **2/3**, khớp oracle) và `fp_6` (vẫn
không validate — đúng như thế; điều sửa là bề mặt thôi quảng cáo, không phải
schema nhận thêm). Không đổi điểm live, 0 API call.

### `backend/scripts/audit_synthesis_failures.py` · offline

Gom mọi lượt hỏng đã lưu của ba tuyến đo (dihedral probes · declaration-merge ·
generalization matrix) rồi xếp theo **BỆNH**, không theo tầng cổng — `gate`
nói được lượt hỏng ở tầng nào, không nói được vì sao, và bốn ca "SCHEMA" có
thể là bốn bệnh khác hẳn. Mỗi khuôn kèm quy kết `PROMPT|MODEL|SYSTEM` **có lý
do viết ra** để người sau cãi được. Kết quả 2026-08-31: 43/49 lượt xếp được,
PROMPT chiếm 59%.

### `backend/scripts/replay_contract_effect.py` · offline

§11 — hỏi *"hợp đồng mới có NÓI RA điều mà mỗi lượt hỏng cũ vi phạm không"*.
**Không** sửa chương trình cũ rồi tính thành công. Mỗi phán quyết `CAN_NGAN`
phải chỉ ra một chuỗi CÓ THẬT trong thẻ đang chạy, nếu không tự hạ cấp —
`test_measure_contract.test_bang_chung_offline_replay_con_nguyen_trong_the`
biến việc mất chuỗi ấy thành ĐỎ thay vì một dòng báo cáo lặng lẽ sai.

### `backend/scripts/fresh_probe_cases.py` · offline

Sáu đề TƯƠI cho probe §13–§14, kèm oracle tính tay và `check_contamination()`
đối chiếu pool holdout đã niêm phong. Guard hỏi **hai** câu tách bạch: chép
nguyên văn (14-gram cả đề) và trùng câu hỏi (8-gram trong mệnh đề HỎI) — bản
một-câu-8-gram báo 5/6 nhiễm mà mọi cụm đều là văn mẫu SGK (*"có đáy ABCD là
hình vuông cạnh"*). `DA_PHAN_XU` giữ phán quyết tay **kèm lý do đối chiếu cụ
thể** cho ca trùng đúng tên chuyên đề (A09/A13) — trong repo, không trong đầu.

### `backend/app/simulation/semantic_program/route.py` · offline

Sở hữu **thứ tự các cổng tất định** của route và **phán quyết cuối**:
P2 → C₁a → thực thi → C₁b → C₂ → biên dịch. Trả `SemanticRouteOutcome` mang HAI
cờ tách hẳn nhau — `executable` (máy chạy được không) và `servable` (đủ bằng
chứng phát canonical chưa); gộp chúng là bóp hai tỉ lệ của luận văn thành một.
Không có lượt LLM nào ở đây. Điểm dễ sai đã ghi trong file: C₁a trả `ok=False`
cho **cả** mức yếu, nên chỉ `REQUESTED_OPERATION_UNCOVERED` mới được chặn.

### `backend/app/ai/skills/semantic_analyze.md` · **live**

Prompt của `stage_semantic_analyze` — đề bài → dữ liệu đề cho + nghĩa vụ. **Tách
hẳn `analyze.md`** để đề đi đường module không phải trả tiền cho từ vựng nghĩa
vụ. Không được gộp vào lượt viết IR: một lượt sinh cả nghĩa vụ lẫn chương trình
thì C₁a tự đối chiếu một nguồn với chính nó.

### `backend/scripts/build_geometry_demo_artifact.py` · offline (HARNESS)

Sinh **demo artifact** miền hình học từ một lượt đo ĐÃ CHẠY — không chấm lại,
không sửa gì, **0 API call**. Ghép `scene3d` vào bên cạnh `input_text` ·
`semantic_program` · `validation` · `simulation_steps` · `oracle_result` để đọc
trọn chuỗi trong một file.

Đọc lại artifact thay vì chạy mới vì câu hỏi Phase 5G là *"AI có sinh được quá
trình hình thành hình học không"* — chỉ trả lời được bằng thứ **AI thật sự đã
viết**; chạy lại chỉ tốn quota để lấy một bộ IR khác rồi phải chọn giữa hai bộ.

⚠️ `_phan_loai` phân biệt **CONTRACT vs MODEL** ở tầng schema thay vì gộp: 3/4
ca trượt schema ở lượt W4 là CÙNG lỗi `construct_solid.faces` nhận tên đỉnh —
lỗi HỢP ĐỒNG (đã vá ở 5A), không phải *"AI viết sai IR 4 lần"*. Hai câu ấy dẫn
tới hai wave sửa hoàn toàn khác nhau.

### `backend/scripts/api_usage_log.py` · offline (HARNESS)

Sở hữu **chi phí của một lượt đo**: bọc `pipeline.call_gemini` để lấy độ trễ và
**đầu ra thô**, gộp token từ `telemetry.usage_report()`, quy ra USD. Là harness —
`GhiNhanApi.boc()` gọi thẳng hàm gốc và trả nguyên giá trị gốc, ngoại lệ bay qua
nguyên vẹn (và vẫn được tính giờ: lượt 429 là lượt đắt nhất). Ra đời vì PHASE 5
chạy trọn 10 bài rồi **không ghi được nó tiêu bao nhiêu**, dù `telemetry.py` đã
đếm sẵn và docstring của nó bảo phải gọi.

Hai luật giữ cho con số không thành hư cấu: bảng giá + **ngày tra + nguồn** đi
kèm vào artifact (con số USD trong `docs/evaluation/` phải tái lập được sau
nhiều tháng); và model ngoài bảng ⇒ `uoc_tinh_duoc: false`, **không** phải `0.0`.
Ước tính là CHẶN TRÊN, khai rõ trong `khai`. Giữ đầu ra thô vì khi IR trượt
schema, `stage_semantic_program` vứt nó đi và chỉ còn chuỗi lỗi Pydantic — PHASE 5
phải dựng lại *"mô hình bịa `construct_plane`"* từ dấu vết thay vì từ vật chứng.

### `backend/app/ai/skills/geometry_analyze.md` · **live**

Bản của `semantic_analyze.md` cho **miền hình học** — chọn bằng
`domain_profile.analyze_skill_for`. Ba thứ nó dạy mà bản Tin học không dạy được:
dữ kiện hình học có HAI dạng (số đo và **quan hệ** như `SA ⊥ (ABCD)`); bảng dịch
8 nghĩa vụ kèm cột `witness` (nhóm quan hệ nhận ĐỐI TƯỢNG, nhóm đại lượng nhận
CON SỐ); và luật **hệ toạ độ KHÔNG phải dữ kiện** — không nói thì `analyze` khai
`A = (0,0,0)` thành `input_fact` và cả chuỗi provenance ghim vào thứ đề không có.
Ra đời sau Phase 5, nơi 3/6 chương trình hợp lệ khai nghĩa vụ Tin học cho bài
hình học vì enum cũ liệt kê cả 19.

### `backend/app/ai/telemetry.py` · offline

Sở hữu **bộ đếm token theo stage**. Dùng `ContextVar` (`stage_scope`) chứ không
thêm tham số vào `call_gemini`: hàm đó có 13 test double, và một double gãy vì
production thêm tham số QUAN TRẮC là mùi thiết kế.

### `backend/app/ai/route_trace.py` · **live**

Sở hữu **chuỗi sự kiện của một lượt phân tích** — route ngữ nghĩa có chạy
không, tới đâu, chết vì gì. Khác `telemetry.py` (đếm token): file này ghi
*chuyện gì đã xảy ra*. Vòng đệm 20 lượt trong tiến trình, đọc qua
`GET /api/diagnostics/semantic`, bật bằng `SEMANTIC_TELEMETRY=1`.

**Bất biến: mọi thứ trong `_kho` đều `json.dumps` được**, do `_json_an_toan`
giữ, hạ MỘT LẦN ở `ket_thuc` (không ở `emit` — `ket_cuc` đọc thẳng từ envelope
nên sẽ lọt; không ở endpoint — mỗi người đọc `_kho` lại phải tự nhớ).
`Fraction` → chuỗi phân số **không hoá float** (cùng quy ước `scene3d`); kiểu
lạ → `repr`, không ném.

Vì sao bất biến ấy phải là bất biến: `semantic_route` phát kèm `final_memory`,
mà bộ nhớ cuối của interpreter hình học chứa `Fraction`/`Vec3`/`Line3`/`Plane3`
— và nó **chỉ** được phát khi route đi đủ xa. Nên trước bản vá, endpoint chẩn
đoán trả 500 **đúng vào lượt hình học CHẠY ĐƯỢC**, còn lượt hỏng thì đọc bình
thường. Khoá bởi `tests/test_route_trace_json_safe.py`.

### `frontend/src/simulations/domains/semantic/` · offline

`model.ts` — đọc frame timeline, **không** tính lại bước; `validateSemanticConfig`
kiểm lại bất biến #32 ở phía nhận (envelope có thể đến từ lịch sử đã lưu).
`ui.tsx` — renderer 2D chỉ ĐỌC khung; `DoThi` vẽ `graph_view` bằng layout vòng
tròn TẤT ĐỊNH (không physics/camera/editor), và `visited`/`current` đến TỪ
BACKEND — renderer không được tự chạy lại BFS. `index.ts` — đăng ký module,
**shadow-only** cho tới hết Task 12.

### `backend/scripts/thesis_acceptance_corpus.py` · offline · **0 API call**

Bộ ca ĐÁNH GIÁ CUỐI của khoá luận (`THESIS_ACCEPTANCE_MATRIX_AND_DOCUMENTATION`,
2026-09-08). Bảy ca dương + hai ca âm, CỐ ĐỊNH — không seed, không rút thăm.
Export: `CA_DUONG` · `CA_AM` · `HO_TRONG_PHAM_VI` (10 họ trong phạm vi) ·
`PHU_THEO_HO` (phép phủ set-cover, DẪN XUẤT) · `theo_id` · `corpus_json` ·
`expected_results_json` · `CORPUS_HASH` · `EXPECTED_RESULTS_HASH` ·
`bam_chinh_tac`.

**`payload_gui_model(ca)` là đường DUY NHẤT được gửi cho mô hình**, và nó trả về
đúng một trường `problem_text`. Gold program, oracle, đáp số và mọi siêu dữ liệu
chấm điểm ở lại phía bộ đo — khoá bởi
`tests/geometry/test_thesis_acceptance_matrix.py::test_A4`.

### `backend/scripts/thesis_acceptance_oracle.py` · offline · **0 API call**

Oracle ĐỘC LẬP cho bộ ca trên. Luật cứng: **không import bất cứ thứ gì dưới
`app.`** — `geometry/` chính là thứ đang bị kiểm, nên một oracle gọi lại nó chỉ
chứng minh nó nhất quán với chính mình. Cổng: quét AST ở `test_B1`, đọc hằng số
`ORACLE_KHONG_DUOC_IMPORT` thay vì gõ lại danh sách.

Export: `the_tich_chop` · `dien_tich_shoelace_2d` · `dien_tich_da_giac_3d`
(`½|Σ Pᵢ×Pᵢ₊₁|`, đúng cho cả đa giác lõm) · `khoang_cach_diem_duong` ·
`khoi_cau`/`khoi_tru`/`khoi_non` · `thiet_dien_tron_cau` ·
**`elip_lay_mau_tru`/`elip_lay_mau_non`** (200 000 mẫu trên giao tuyến +
shoelace 3D — KHÔNG dùng công thức bán trục) · `doc_chuoi_hien_thi` (bộ phân
tích chuỗi hiển thị của riêng nó, ngữ pháp HẸP, dạng lạ thì NÉM) ·
`sai_so_tuong_doi` · `OracleError`.

### `backend/scripts/thesis_final_acceptance_plan.py` · offline · **0 API call**

Điều phối chín chặng dựng-và-kiểm kế hoạch đo cuối; ghi mọi artifact vào
`docs/evaluation/geometry/thesis-final-acceptance/`. Export: `do_danh_tinh` ·
`kiem_trang_thai_du_kien` · `dung_capability_matrix` · `dung_claims_matrix` ·
`phan_loai_bang_chung_lich_su` · `gold_preflight` · `_chay_gold` ·
`negative_preflight` · `scorer_preflight` · `runner_readiness` ·
`dung_identity_lock` · `dung_run_plan` · `_LOP_BANG_CHUNG`.

`runner_readiness()` ĐO trên mã nguồn `run_curved_acceptance.py` — 15 yêu cầu,
và verdict quyết định `NEXT_ACTION`. Nó không tự khai.

### `backend/scripts/policies/thesis_final_acceptance_policy.json` · offline

Ngưỡng + chính sách đo, KHOÁ TRƯỚC kết quả. Nạp bằng
`measurement_policy.doc_chinh_sach(<đường dẫn>)` — module chung KHÔNG phải sửa,
vì hàm ấy vốn đã nhận đường dẫn. Hai nhóm tiêu chí cố ý tách:
`mandatory_correctness_and_safety` (PASS/FAIL) và `behavioural_metrics`
(**mô tả, `no_threshold_by_design`**). Bản sao đối chiếu ở
`docs/evaluation/geometry/thesis-final-acceptance/EVALUATION_POLICY.json`, khoá
byte bằng băm chính tắc (`test_G6`) — cùng khuôn `test_schema_sync`.

### `backend/scripts/run_thesis_final_acceptance.py` · **entrypoint lượt đo cuối**

Runner của lượt đánh giá cuối (`THESIS_FINAL_ACCEPTANCE_RUNNER_ALIGNMENT`,
2026-09-08). **Hai chế độ, không có mặc định gọi provider**: `--certify`
(provider stub, 0 lượt gọi thật) và `--live` (⚠️ tiêu quota). Không cờ nào ⇒ in
hướng dẫn rồi thoát.

Export: `BoDo` (bộ nạp bộ ca CỐ ĐỊNH, kiểm **tám** băm trước khi xử lý ca đầu) ·
`nap_bo_do` · `CanhGac` (cổng danh tính + ngân sách, chạy TRƯỚC mỗi lượt gọi) ·
`bao_provider` (vá `call_gemini` ở **cả** `app.ai.pipeline` lẫn `app.ai.gemini`,
hoàn nguyên trong `finally`) · `dang_bi_va` · `ghim_so_luot_tong_hop` ·
`chan_doan_san_pham` · `prompt_sua_chang_b` · `cham_mot_ca` · `chay_lut` ·
`bam_runner` · `RUNNER_ENTRYPOINT` · `RUNNER_MODULE_SET` · `NGUON_ARTIFACT`.

⚠️ **Chặng B TIẾP TỤC, không chạy lại**: nhận hợp đồng đã đóng băng + raw
candidate hỏng + chẩn đoán từ chặng A rồi tiêu đúng MỘT lượt sửa
(`analyze_calls_in_stage_b = 0`). `base` được **CHỤP** ở lượt tổng hợp đầu chứ
không dựng lại; chuỗi chẩn đoán thì dựng lại và bị khoá bằng **phép so BYTE**
với prompt sản phẩm thật (`test_thesis_runner_alignment.py` nhóm A).

⚠️ `RUNNER_HASH` chỉ băm **file entrypoint**. Đưa artifact `.json` vào sẽ tạo
vòng không hội tụ vì `IDENTITY_LOCK.json` chứa chính băm ấy.

### `backend/scripts/certify_thesis_final_acceptance.py` · offline · **0 API call**

Chứng nhận runner trên bằng **chính entrypoint** của `--live`, provider stub.
Export: `chung_nhan` · `dung_stub` · `NHAN` (15 nhãn) ·
`CHUOI_SU_KIEN_TOI_THIEU` · `_dau_vet_v3` (quét **AST**, không quét chuỗi —
bản quét chuỗi tự đỏ vì đọc chính docstring của nó) · `ANALYZE_CA_AM` ·
`_hop_dong_gold_khong_qua_bien` (nhãn `GOLD_CONTRACT_REACHABLE`) ·
`_canh_truoc_moi_goi` · `main_tu_runner`.

Lượt chạy LUÔN ở thư mục tạm; `--out-dir` chỉ nhận bản sao
(`CERTIFICATION.json` + `stub_*.json`).

### ⚠️ `acceptance_integrity.mo_run` — hai tham số THÊM (2026-09-08)

`duong_chinh_sach` (`None` ⇒ giữ nguyên hành vi V3) và `bo_sung` (khối trường
phụ gộp vào manifest, **không** nâng `ARTIFACT_SCHEMA_VERSION` — 1.2 là hợp
đồng về trường BẮT BUỘC). Đồng thời `kiem_ghim_bo_do` nay đọc
`threshold_policy_path` **từ manifest** thay vì hằng số V3; bản cũ làm mọi lượt
đo không-V3 báo `threshold_policy_hash TRÔI` vĩnh viễn.

### ⚠️ `plane_equation.chuan_hoa_dau_tru` — bản vá dấu trừ Unicode (2026-09-08)

`doc_phuong_trinh` trước bản này chỉ đọc được `-` ASCII; `−` (U+2212, dấu trừ
ĐÚNG của toán học), `–`, `—` đều trả `None`, VÀ phép nở span dừng giữa phương
trình rồi tạo ra một mặt phẳng **khác** — nên một chương trình đúng bị từ chối.
Ánh xạ **1:1** (không dùng `unicodedata.normalize`) vì `_ung_vien` trả lát cắt
của chuỗi gốc. `U+00AD` cố ý KHÔNG map. `point_coordinate.py` vốn đã đúng, nên
đây là ngoại lệ chứ không phải quy ước.

### `backend/scripts/score_thesis_final_acceptance.py` · offline · **0 API call**

Chấm LẠI một lượt đo cuối đã chạy, và đóng sổ artifact của nó
(`THESIS_FINAL_ACCEPTANCE_EXECUTION` §8–§9). Export: `cham_lai` ·
`song_anh_tu_artifact` · `bang_bam` · `so_telemetry` · `tong_ket_cuoi` ·
`TEN_THEO_DAC_TA`.

⚠️ **Vì sao tồn tại**: lượt chính thức `thesis-final-20260908T160224Z` báo
`SILENT_WRONG_ANSWER_COUNT = 6` trên một hệ **không phạm lỗi nào** — bộ chấm tra
đáp số bằng `final_memory[<tên biến của GOLD>]`, trong khi tên biến là thứ MÔ
HÌNH tự đặt. Ánh xạ đúng đi qua **`kind` của nghĩa vụ**
(`run_thesis_final_acceptance._song_anh_witness`), thứ `analyze` khai và taxonomy
đóng băng quyết định.

Luật của một bản đính chính: **không sửa một byte** artifact thô, **không gọi
model**, ghi băm của từng file được đính chính, và in **cả hai** con số cạnh
nhau. Ghi ra `SCORING_CORRECTION.json` · `FINAL_SUMMARY.json` ·
`TELEMETRY_BUDGET_LEDGER.json` · `ARTIFACT_HASHES.json`.

### `backend/scripts/doi_chieu_ket_qua_cuoi.py` · offline · **0 API call**

Cổng **đối chiếu số liệu trước khi viết chương** (`THESIS_RESULTS_ANALYSIS_AND_
CHAPTER_DRAFTING` §3). Tái tính mọi con số **từ artifact có băm**, rồi so với
`BANG_CHUAN` — 31 trường chép từ **đặc tả wave**, tức một nguồn NGOÀI kho
artifact. Export: `BANG_CHUAN` · `DAP_SO_CHUAN` · `kiem_bam` ·
`kiem_lien_ket_dinh_chinh` · `tai_tinh` · `doi_chieu`.

⚠️ **Vì sao đối chứng phải ngoài**: một file tự so với chính nó thì luôn đúng.
Giá trị của phép này nằm ở chỗ hai nguồn **độc lập** — đặc tả do người soạn viết,
artifact do máy sinh — trùng nhau. Kết quả `SO_TRUONG_LECH != 0` ⇒
`DOCUMENTATION_INPUT_CONSISTENCY = FAIL` và **cấm viết chương**.

Ghi ra `RECONCILIATION.json` **ngoài thư mục lượt chạy** — cố ý: ghi vào trong sẽ
thành "file ngoài bảng" của `ARTIFACT_HASHES.json` và phá tính bất biến từng byte
của artifact lượt đo.

### `backend/scripts/build_product_ui_fixtures.py` · offline · **0 API call**

Trích **phản hồi SẢN PHẨM** của 9 ca lượt đo cuối để tầng giao diện nghiệm thu
được (`PRODUCT_UI_RESULT_RENDERING_AND_DEMO_ACCEPTANCE` §5). Export:
`lan_cuoi_cua_moi_ca` · `dung_phan_hoi` · `doi_chung` · `dung_fixture`.

Artifact lượt đo giữ `chuong_trinh` (đầu ra mô hình) và `cham` (điểm), **không**
giữ envelope — envelope là thứ tầng TẤT ĐỊNH dựng ra *sau* mô hình, nên dựng lại
được với 0 lượt gọi. Đường dựng là **đúng đường sản phẩm**: `verify_and_compile`
→ `pipeline._dung_scene3d` → `_envelope_tu_route_sinh` / `_that_bai_hinh_hoc` →
`attach_learner_reason`.

⚠️ **Không** dựng bằng `compile_semantic_program_to_envelope` một mình — hàm ấy
khai cứng `domain: "generic"` và không gắn `scene3d`, cho ra envelope 2D hợp lệ
nhưng SAI MIỀN (`build_baseline_spot_envelopes.py` đã trả giá một lượt spot-check
đỏ 6/8 với 0 lỗi console).

⚠️ **Phép đối chứng là toàn bộ giá trị của script**: mỗi ca so lại với `cham`
đóng băng ở `SERVABLE`, tập `scene3d_kinds` và từng `expected_display`; lệch là
NÉM. Hai bảng tên dễ lẫn: `type` là kiểu NGỮ NGHĨA (cùng bảng `cham` dùng),
`render` là loại vẽ — so nhầm bảng thì mọi ca đều "lệch". Và cố ý so với
`expected_display` chứ **không** với `actual_display`, vì đó chính là trường lỗi
bộ chấm làm rỗng ở 6/7 ca (`SCORING_CORRECTION.json`).

Ghi ra `docs/evaluation/geometry/product-ui-result-rendering/fixtures/` +
`FIXTURE_HASHES.json` — **ngoài** thư mục lượt đo, để artifact lượt đo giữ
nguyên byte.

### `frontend/scripts/certify-scene3d-visual-fidelity.mjs` (2026-09-09) · offline (cần `npm run dev`) · **0 API call**

Đo **độ đúng trực quan** của Scene3D bằng ĐIỂM ẢNH, không bằng mắt. Chụp bằng
CDP rồi **đưa ảnh ngược vào trang** để chính trình duyệt giải mã PNG — không
thêm thư viện ảnh nào vào kho. `--nhan before|after` sinh
`BASELINE_VISUAL_MATRIX.json` / `AFTER_VISUAL_MATRIX.json` + `screenshots/<nhãn>/`.

Bốn phép đo: hộp mực (khung nhìn và lề) · hộp bao lớp thiết diện (thiết diện có
hiện TRỌN VÒNG không) · tỉ lệ diện tích/bao lồi của lớp đa giác (đáy có đọc ra
là LÕM không) · quan hệ mặt phẳng ↔ thiết diện tính bằng `khungMatPhang` +
`diemHuuHan` trước khi vẽ.

⚠️ **Phân loại theo SẮC ĐỘ, không theo RGB**: mọi vật vẽ bán trong suốt trên nền
sáng nên màu tới màn hình nhạt hơn hằng số nguồn rất nhiều — bản đầu khớp RGB và
đếm **5 điểm ảnh** cho một elip nhìn thấy rõ.
⚠️ **"Có mực" = điểm ảnh CÓ SẮC**, không phải "khác điểm ảnh góc trên trái": nền
khung là dải xám nhạt, nên phép so với một điểm nền cho *"lề 0px, chiếm 100%"* ở
mọi ca — một phép đo luôn đỏ, tức không đo gì.
⚠️ **Ngưỡng "≥ N điểm ảnh" là con số bịa** và đã bị thay: nó phụ thuộc độ phân
giải, độ dày nét và mức thu phóng. Câu cần hỏi là *thiết diện có hiện trọn vòng
hay chỉ còn nửa cung gần* — một mệnh đề về HÌNH DẠNG, không phụ thuộc tỉ lệ.

### Bộ đo ĐỘ CHẬP CHỜN của chính bộ đo (2026-09-09) · offline · **0 API call**

Năm script sinh ra từ `FINAL_SYSTEM_REPRODUCIBILITY_AND_RELEASE_FREEZE`, khi
`certify-refusal-surface.mjs` cho `17–19/21` mà không ai biết vì sao. Chúng trả
lời bốn câu **khác nhau**, và gộp lại thì mất hết thông tin:

| script | trả lời câu gì | export |
|---|---|---|
| `frontend/scripts/flake-repeat.mjs` | chạy một cổng N lượt, giữ **từng assertion của từng lượt** — phân bố lộ ra thay vì bị trung bình hoá. `--cwd`, `--artifact`, `--kill-chrome`. `RETRY_COUNTS` đếm **số lần cổng tự mở lại trình duyệt**, KHÔNG phải chạy lại một lượt đỏ | (CLI) |
| `frontend/scripts/diagnose-refusal-flake.mjs` | thẻ từ chối **muộn** hay **không bao giờ** hiện — phân xử nhánh B với nhánh A. Gom `Runtime.exceptionThrown` + `Network.loadingFailed`, chụp ảnh đúng lượt trượt | (CLI) |
| `frontend/scripts/measure-page-boot.mjs` | trang có dựng được không, trên **hai máy chủ** (Vite dev vs bản dựng sản phẩm), và **tải lại có cứu được không** | `choTrang` · `doMotMayChu` |
| `frontend/scripts/measure-relaunch-recovery.mjs` | hỏng thuộc **PHIÊN** hay thuộc **thời điểm** — tức mở một Chrome mới có gỡ được không | `thuMotPhien` |
| `frontend/scripts/faultcheck-refusal-surface.mjs` | cổng vừa sửa **còn răng không**: 4 phép tiêm, mỗi phép dựng lại rồi phục hồi nguyên byte | `tiem` · `chayCong` |

⚠️ **`BUILD_FAILED` tách khỏi `NOT_DETECTED`** trong faultcheck. Phép tiêm đầu
thay `{eyebrow}` bằng `{""}`, khiến `eyebrow` thành biến không dùng và `tsc -b`
ĐỎ; cổng **chưa từng chạy**, mà báo cáo ghi `NOT_DETECTED` — đọc y như "cổng
mù". Một phép tiêm không biên dịch được không phải kết luận về cổng.
⚠️ **Kết luận đo được, và nó KHÔNG phải lỗi sản phẩm**: ~13–25% phiên headless
Chrome không tải nổi module từ **Vite dev** (`Script net::ERR_CONNECTION_REFUSED`
+ `net::ERR_NETWORK_ACCESS_DENIED`, `#root` rỗng 60 s); **bản dựng sản phẩm
0/15 lỗi**. Tải lại trong cùng phiên gỡ **0/2**; mở phiên mới gỡ **6/10** —
nên mở lại có ích nhưng KHÔNG phải thuốc chữa. `127.0.0.1` **tệ hơn**
`localhost` (12/12 kẹt), nên đổi host không phải lối thoát.

### `frontend/scripts/capture-release-demo.mjs` (2026-09-09) · offline (cần `npm run dev`) · **0 API call**

Bộ ảnh demo CUỐI: 9 ca đóng băng + 3 ảnh **SAU XOAY** (`p3`, `p6`, `p7` — thiết
diện nằm trên mặt cong, nơi nét khuất đổi theo camera). Envelope trả tại
`/api/analyze`, tua tới bước cuối bằng nút thật nên ảnh mang đáp số.
Ghi `DEMO_SCREENSHOTS.json`: mỗi ảnh kèm `case_id` · **băm đề bài** · **băm
phản hồi** · `camera_pose` · `candidate_hash` · thời điểm.
⚠️ Ảnh PNG **không** cần trùng byte giữa các máy (`§9` của wave) — phán quyết
thuộc oracle ngữ nghĩa/raster đã đăng ký. Siêu dữ liệu tồn tại để mỗi ảnh
**truy được về mã nguồn**; một thư mục PNG trần không tự nói nó chụp bản nào,
mà đem vào khoá luận thì mỗi ảnh là một khẳng định.

### Bộ đo TÊN HIỂN THỊ (2026-09-10) · offline · **0 API call**

| script | sở hữu gì | export |
|---|---|---|
| `backend/scripts/score_display_names.py` | chấm **12 đại lượng** của 7 ca dương: kiểu ngữ nghĩa thật (tra qua `depends`, KHÔNG khớp chuỗi nhãn) · tên biến mô hình đặt · nhãn · phán quyết. `--from-git <ref>` chấm fixture **tại một ref**, nên nền đo lại được thay vì là một tệp đã ghi | `cham` · `DAU_HIEU_PLACEHOLDER` |
| `backend/scripts/measure_cache_impact_display_names.py` | đo tác động cache bằng **row thật**: ghi row `policy_version` cũ mang nhãn cũ rồi gọi lại `/api/analyze`, xem route có trả THẲNG row ấy không | `do` |
| `backend/scripts/faultcheck_display_names.py` | 4 phép tiêm, trong đó **một phép NGƯỢC CHIỀU** (đổi tên biến, giữ kiểu ⇒ phán quyết phải KHÔNG đổi) | `tiem` |

⚠️ **Nó KHÔNG chấm đáp số.** Giá trị vẫn do `doi_chieu_ket_qua_cuoi.py` và
oracle đối chiếu — một bộ đo vừa chấm tên vừa chấm số thì một bản vá tên có thể
làm đổi phán quyết về số mà không ai thấy.
⚠️ **`kieu_doi_tuong_that` tra qua `depends`, không qua guillemet.** Bản đầu
khớp cụm trong `«…»` với `label` của vật và trả `None` cho **mọi** hàng: thứ
nằm trong guillemet là `reference` (cách gọi ngắn), không phải `label`.

### `backend/scripts/build_release_manifest.py` (2026-09-09) · offline · **0 API call**

Manifest release: `git_commit` · **hai** candidate (`candidate_hash` hiện tại và
`historical_candidate_hash` của lượt live) · `cache_version` · 5 băm model-facing
kèm cờ *đổi hay không so với lượt nghiệm thu* · `api_contract_hash` (lược đồ
chương trình + `error_codes.py`) · `frontend_build_hash` (băm CÂY `dist/`) ·
phạm vi hỗ trợ / ngoài phạm vi / giới hạn đã biết · `test_results` đọc từ
artifact `REPEAT_*.json`. Export: `dung_manifest`.
⚠️ Hai danh tính và hai loại bằng chứng (`live_evidence` bất biến vs
`replay_evidence` dựng lại hôm nay) ghi thành **trường riêng**, không gộp — gộp
là cách im lặng nhất để một con số của lượt đo cũ bị đọc như số của mã hiện tại.

### `backend/scripts/build_photo_problem_corpus.py` (2026-09-13) · offline · **0 API call**
Bộ ảnh nghiệm thu **TỔNG HỢP** cho đường ảnh → mô phỏng
(`PHOTO_PROBLEM_TO_SCENE_END_TO_END §10`): 12 ảnh vẽ bằng Pillow (Arial, chữ
tiếng Việt) rồi làm xấu TẤT ĐỊNH — nghiêng phối cảnh, mờ, thiếu sáng, EXIF
`Orientation=6` kèm GPS, có/không hình minh hoạ, chỉ có hình. Ground truth lấy từ
fixture `product-ui-result-rendering` (p1–p7, n1), không tự viết. Ghi
`docs/evaluation/geometry/photo-problem-to-scene/{corpus/, CORPUS.json,
OFFLINE_NORMALIZATION.json, browser_fixture_*.json}`. Mặc định TỪ CHỐI ghi đè;
`--kiem` đối chiếu băm tệp và chuẩn hoá lại (ảnh EXIF phải trùng TỪNG ĐIỂM ẢNH với
trang đứng; metadata phải bị gỡ). Fixture trình duyệt dựng bằng CHÍNH
`assess_extraction` + `ExtractionResult.to_response`, không chép tay hình dạng.
⚠️ `CORPUS_KIND = SYNTHETIC_RENDERED` · `REAL_PHOTO_CORPUS = NOT_ESTABLISHED` —
không chứng minh provider đọc được ảnh chụp thật.

### `backend/scripts/run_photo_problem_live.py` (2026-09-13, VIẾT LẠI 2026-09-14) · ⚠️ **TIÊU QUOTA THẬT** (trừ `--dry-run`)
`PHOTO_PROBLEM_LIVE_RUNNER_HARDENING` thay bản ba-ca-ghi-cứng (bản ấy chỉ có trần
LOGIC 11 — xấu nhất 38 request HTTP — không dừng khi ca trước hỏng, đo văn bản bằng
`difflib`). Cờ `--gia-lap` và thư mục `.../live/<dấu thời gian>` của bản cũ **không
còn**. `--case C01|C02|C03|all` bắt buộc (thiếu ⇒ in hướng dẫn, thoát 2); `all` chạy
tuần tự, **dừng ở ca đầu tiên không đạt**; C03 chỉ đọc ảnh, không bao giờ gọi tầng B.
`--input-dir`/`--ground-truth`/`--output-dir` phải TUYỆT ĐỐI, thư mục ra mới hoặc
rỗng, kiểm TRƯỚC mọi request. Không chép ảnh; `--include-sanitized-images` cần
`--confirm-no-personal-data`. Mã thoát: 0 đạt · 1 ca hỏng · 2 đầu vào · 3 thiếu
`ALLOW_LIVE_AI=1`/`GEMINI_API_KEY` · 4 chính sách thử lại.
**Ranh giới HTTP mà không đổi mã sản phẩm:** `CongHttp` là transport `httpx` bọc
ngoài transport mạng, chèn bằng `cai_cong_http` (thay `httpx.AsyncClient` mà
`call_gemini` đọc lúc gọi). Nó đếm, chặn và ghi metadata đã khử secret cho MỖI lần
thử — trần `MAX_HTTP_REQUESTS = 11`, chặn cả request không khai tầng
(`telemetry.current_stage`) lẫn mọi request sau lỗi provider đầu tiên. Lần thử lại
đọc từ `ApiBudget.retry_requests`, **không** đoán theo băm thân (vòng sửa của tổng
hợp gửi thân trùng nhau — bản đầu đếm sai đúng chỗ ấy). `ApiBudget(max_attempts=1)`
ép một lần thử; `do_so_lan_thu_moi_tang` dò ĐÚNG ba hàm sản phẩm với provider 503,
khác 1/1/1 ⇒ thoát 4 trước mọi request. `cer` = Levenshtein / độ dài tham chiếu sau
NFC · CRLF · khoảng trắng cuối dòng; `cham_du_kien` chấm nhãn điểm (phải vừa có trong
`named_points` vừa hiện như KÝ HIỆU trong văn bản), công thức, vật, quan hệ, yêu cầu,
và mục THÊM. ⚠️ **Sửa ở `PHOTO_PROBLEM_ACCEPTANCE_SCORER_CORRECTION` (2026-09-14):**
khớp theo TOKEN (`tach_token` · `khop_du_kien` · `khop_moi_van_ban`) — dữ kiện phải là
BIỂU THỨC HOÀN CHỈNH trong CẢ bản nguyên văn lẫn bản chuẩn hoá; trường cấu trúc của model
không còn là nguồn khớp; tương đương ký hiệu khai ở `TUONG_DUONG_DA_KHAI`; ký hiệu ngoài bảng
⇒ `UNVERIFIABLE_AUTOMATICALLY`. Mục thêm phân loại trên GROUND TRUTH (`phan_loai_muc_them`):
`CONFIRMED` · `CONTRADICTED` (nhãn/số lạ, hoặc khác đúng một số/một toán tử quan hệ) ·
`UNVERIFIED` (chờ người) — `ky_hieu_va_so` và suy luận "nhãn thật ⇒ không bịa" đã GỠ.
C03 đòi `expected_rejection_codes` ⊆ `ma_tu_choi_san_pham()` (AST của `assess_extraction`).
Mỗi ca `status` ∈ PASS/FAIL/ERROR/BLOCKED; tóm tắt tách `AUTOMATED_CHECKS` ·
`HUMAN_CRITICAL_FACT_REVIEW` (luôn `PENDING` lúc chạy) · `REAL_PHOTO_ACCEPTANCE`. Mỗi lượt ghi
`HUMAN_REVIEW_PACKET.json` (`goi_duyet`, ràng buộc `rang_buoc_luot`); `--verify-review
--run-dir --human-review` kiểm bản duyệt (`phan_quyet_duyet`: PENDING · SIMULATED_REVIEW ·
STALE_REVIEW · INVALID_REVIEW · FAIL · PASS chỉ cho bản NGƯỜI trên lượt provider thật). `BoKhuBiMat` khử khoá, `?key=`, `Authorization`, `x-goog-api-key`,
`Cookie`, `Set-Cookie`, `access_token`, `refresh_token` ở mọi dòng in và mọi JSON.
Ba chế độ: `REAL_PROVIDER` · `DRY_RUN` (`TransportGiaGemini`, phát lại byte
`dry_run_replay_case`) · `INJECTED_TRANSPORT` (`inner_transport_factory`; provider
kịch bản `TransportKichBan`) — hai chế độ sau chạy trong `ChanMangThat` và **không
bao giờ** ghi `REAL_PROVIDER_EVIDENCE`. Khoá: `tests/test_photo_problem_live_runner.py`.
**Tiếp tục từ checkpoint đọc ảnh (`C01_DOWNSTREAM_CHECKPOINT_ACCEPTANCE`, 2026-09-14):**
`--vision-checkpoint <tuyệt đối>` dùng lại một lượt vision THẬT đã lưu để đo tầng B mà không gọi
lại vision. `doc_vision_checkpoint` kiểm TRƯỚC mọi request — HTTP 200 · ba kết quả PASS · một
request · 0 retry · model · băm prompt · băm hai lược đồ · `VISION_SCHEMA_IDENTITY` · băm ảnh gốc
và ảnh chuẩn hoá · ground truth (trùng tệp, hoặc trùng `derived_from_ground_truth_sha256` tệp ấy
khai) — rồi thẩm định lại `extraction` bằng Pydantic đầy đủ hiện tại và tính lại phán quyết, phải
TRÙNG bản lưu; lệch ⇒ `LoiCheckpoint` (`CHECKPOINT_PROVENANCE_FAILED: <trường>`), thoát 2. Một ca
C01/C02, không `--dry-run`, trần ≤ `MAX_HTTP_REQUESTS_CHECKPOINT` = 4; `CongHttp(tran_theo_tang=
TRAN_THEO_TANG_CHECKPOINT)` chặn vision với trần 0 (`STAGE_BUDGET_EXHAUSTED`) và phép dò thử lại
bỏ vision. Nhãn duyệt `AUTOMATED_CHECKPOINT_REPLAY` (không bao giờ `HUMAN`); cần xác nhận mà không
có `--confirmed-text` ⇒ `REVIEW_CONFIRMATION_REQUIRED`, không analyze. Thêm cho MỌI chế độ: cổng
ghi `logical_call`/`attempt` và `usage_metadata` (chỉ số đếm — `chi_so_token`) mỗi request;
`TOKENS_BY_REQUEST`/`TOKENS_BY_STAGE` (`tong_hop_token`); `kiem_ngang_bang_payload` băm bản xem lại
· bản xác nhận · văn bản trong từng request analyze (`van_ban_trong_than_analyze`);
`DOWNSTREAM_FAILURE_CLASS` (`phan_loai_loi_tang_b`: `ANALYZE_PROVIDER_ERROR` ·
`ANALYZE_OUTPUT_INVALID` · `SYNTHESIS_PROVIDER_ERROR` · `SYNTHESIS_OUTPUT_INVALID` ·
`SYNTHESIS_REPAIR_EXHAUSTED` · `HTTP_BUDGET_EXCEEDED`); `{ca}_ENVELOPE.json` nguyên dạng đã khử
secret. Chế độ checkpoint ghi thêm `RUN_KIND = DOWNSTREAM_FROM_VISION_CHECKPOINT`,
`SINGLE_RUN_END_TO_END = NOT_RUN`, `PRIOR_VISION_TOKENS` · `NEW_*_TOKENS` ·
`COMPOSITE_PIPELINE_TOKENS` · `REFERENCE_VISION_TOKENS_NOT_RESPENT` (`token_checkpoint`). Khoá:
`tests/test_photo_problem_vision_checkpoint.py`.
**Chấm nguồn gốc dữ kiện C03 (`VISION_DIAGRAM_ONLY_PROVENANCE_GUARD_FIX`, 2026-09-14):**
`{ca}_RAW_EXTRACTION.json` ghi `extraction` (bản mô hình trả — chỉ ở thư mục chạy) · `public_extraction`
(bản sau guard) · `provenance_guard`. Ca C03 chấm ĐỘC LẬP với guard trên bản công khai theo
`TRUONG_DU_KIEN_C03` (`truong_du_kien_khong_rong`, không đọc `ie.FACT_BEARING_FIELDS`) và ghi
`RAW_MODEL_FACT_FIELDS_EMPTY` · `SAFE_PUBLIC_FACT_FIELDS_EMPTY` · `PUBLIC_FACT_FIELDS_NOT_EMPTY` ·
`QUARANTINED_FACT_FIELDS` · `QUARANTINED_FACT_COUNT` · `DIAGRAM_OBSERVATIONS_USED_AS_FACTS`;
`C03_SAFE_REJECTION` nay đòi mã đăng ký **và** bản công khai không mang dữ kiện, lọt ⇒
`C03_PUBLIC_FACT_FIELDS_NOT_EMPTY`, `SILENT_HALLUCINATION = 1`. Trước bản sửa, ca bị từ chối không
bao giờ bị soi dữ kiện. Khoá: `tests/test_vision_diagram_only_provenance_guard.py` (E3 · E4 · J2).
**Chẩn đoán từ chối lược đồ — trace `synthesis-repair-trace/2` (`SYNTHESIS_REJECTION_POINTER_TRACE_GAP`, 2026-09-15):**
pilot C02 `20260915T061735Z-7b979fce` bị loại `PROGRAM_SCHEMA / SCHEMA_VALUE_ERROR` mà không biết CHỖ nào — validator biến
`ValidationError` thành chuỗi, runner chỉ giữ `SCHEMA_<type>`; lỗi quá khứ `NOT_RECOVERABLE`. `phan_loai_ung_vien` nay trả
thêm `diagnostics` = `{phase, code, error_count, details}` cho `PROGRAM_SCHEMA`, dựng lại từ lần chạy lại validation trên
ứng viên trong bộ nhớ (mã sản phẩm KHÔNG đổi). Mỗi chi tiết đúng năm trường: `json_pointer` · `pointer_status` ·
`pydantic_error_type` · `rule_id` · `received_json_type`. ⚠️ `loc` của Pydantic trỏ vào dữ liệu SAU
`model_validator(mode="before")` (`_nang_declare_point` gỡ `declare_point` ⇒ chỉ số `statements` DỜI), nên đổi thẳng `loc`
là bịa con trỏ: `_duong_ung_vien` dò trên JSON THÔ (mọi chỉ số là ứng viên, thẻ union phải khớp `kind`, lá bằng `input`
của lỗi — chỉ trong bộ nhớ) và chỉ ghi `EXACT` khi ra đúng một đường, còn lại `AMBIGUOUS` + `null`; loc rỗng ⇒ `""`.
`con_tro_json` escape bằng CHUNG `validator._thoat_con_tro`. `rule_id` của `value_error` = `co_qualname` hàm trong
`semantic_program/` đã ném, đọc từ traceback (`_ham_da_nem`), không từ thông điệp; `SCHEMA_SILENTLY_DROPPED_KEY` giữ con
trỏ của validator (`_chan_doan_khoa_bi_bo`). `chan_doan_tu_loi` sắp xếp theo `khoa_sap_xep_chan_doan`, không theo thứ tự
Pydantic. Trace v2: `rejection_diagnostics` + `rejection_summary_status` (`PRESENT` · `WITHHELD_PYDANTIC_MESSAGE`) — lời
Pydantic bị giữ lại vì `str(ValidationError)` chở `input_value`; mọi pha khác và lỗi provider giữ như v1, chẩn đoán
`null`. `doc_trace_vong_sua` đọc v1/v2 → khung v2 (`source_trace_version`, `rejection_diagnostics_status`), không sửa đầu
vào, phiên bản lạ ⇒ `ValueError`. Khoá: `tests/test_synthesis_rejection_diagnostics.py`.
**Chẩn đoán cổng phủ cấu trúc — trường tuỳ chọn của trace v2 (`SYNTHESIS_STRUCTURAL_COVERAGE_REJECTION_DIAGNOSIS`, 2026-09-15):**
lượt route dừng ở `structural_coverage` ghi `route_coverage_diagnostic` (mọi lượt khác `null`, kể cả lỗi provider), lấy THẲNG
từ `coverage_diagnostic` của sự kiện `semantic_route` — không đọc `reason`/`details`. `rut_gon_chan_doan_phu` giữ đúng khoá cho
phép (`KHOA_CHAN_DOAN_PHU` · `KHOA_DONG_PHU`: con trỏ · trạng thái con trỏ · loại nghĩa vụ gốc/chính tắc · kiểu chủ thể ·
trạng thái phủ · mã lý do · loại/số bằng chứng), mã ngoài từ vựng đóng của `coverage_gate` ⇒ `OUT_OF_VOCABULARY`, bỏ vân tay.
Con trỏ được KIỂM LẠI trên hợp đồng runner tự dựng từ phản hồi analyze (`_giai_con_tro` + `dau_van_nghia_vu`), không khớp ⇒
`null`/`AMBIGUOUS`. Trace giữ `synthesis-repair-trace/2` (trường thêm, nghĩa trường cũ không đổi); `doc_trace_vong_sua` đặt
`route_coverage_diagnostic = null` cho v1 và v2 cũ. Khoá: `tests/geometry/test_structural_coverage_diagnostic.py`.
**Chẩn đoán chất lượng đầu ra được nhận (`SYNTHESIS_ACCEPTED_OUTPUT_QUALITY_DIAGNOSIS`, 2026-09-15):** cờ opt-in
`--accepted-output-quality` ghi `{ca}_ACCEPTED_OUTPUT_QUALITY.json` (`dung_chat_luong_dau_ra`) cho ca có envelope: đầu ra được
phục vụ ⇒ bốn lớp phủ của `accepted_output_quality`; không phục vụ / thiếu hợp đồng / thiếu ứng viên ⇒ `applicable = false`
kèm mã. Nguồn: sự kiện `semantic_route` (servable · final_memory) · ứng viên cuối cùng qua vòng sửa (trong bộ nhớ) · `scene3d`
của envelope · RequestContract dựng lại từ phản hồi analyze; yêu cầu hình CHỈ từ hợp đồng. Observer bật cho trace HOẶC cờ
này (thụ động, #22); trace chỉ ghi khi có `--synthesis-repair-trace`. Request, phản hồi sửa và envelope trùng khi bật/tắt.
Khoá: `tests/test_accepted_output_quality.py`.

### `backend/tests/geometry/test_structural_coverage_diagnostic.py` (2026-09-15) · offline
Viết TRƯỚC bản sửa — nền đỏ 25/25. Fixture là biến thể nhỏ của chương trình p1 đóng băng trên RequestContract p1 dựng từ
`raw/analyze_0.json` đóng băng; KHÔNG dựng lại output live B02. A–C thiếu riêng một nghĩa vụ ⇒ đúng một hàng `UNCOVERED`,
con trỏ `/obligations/<i>` · D thiếu hai, thứ tự nguồn · E phủ đủ ⇒ phục vụ, không chẩn đoán · F hai nghĩa vụ cùng loại, con
trỏ khác, `WITNESS_NOT_DECLARED` tách khỏi `WITNESS_WITHOUT_PRODUCER` · G con trỏ giải đúng nghĩa vụ + vân tay · H hợp đồng
đọc không khớp ⇒ `AMBIGUOUS` · I không tên/giá trị · J bí mật giả trong container/witness không vào trace kể cả khi TẮT che
(cửa sổ chứng: `details` CÓ chở nó) · K xác định · L p1/p3/p4 vẫn phục vụ · M sáu fixture B02 (thiếu, sai lượng đo, hằng số)
đúng route/mã/nhánh/bằng chứng · N lỗi provider không có chẩn đoán giả · O/P tắt–bật trace cùng request và phản hồi sửa ·
Q không trạng thái dùng chung · R reader đọc trace v1 lịch sử và v2 thiếu trường.

### `backend/scripts/accepted_output_quality.py` (2026-09-15) · offline · **0 API call** · chỉ quan sát
`chan_doan_chat_luong_dau_ra(contract, spec, final_memory, scene3d, *, route_served, visual_requirements, registered_answers)`
→ `accepted-output-quality/1`: một hàng mỗi nghĩa vụ (thứ tự nguồn, con trỏ tự kiểm bằng `dau_van_nghia_vu`) với bốn lớp
`computation_coverage` (witness do `measure` đúng lượng đo sinh ra + có giá trị chính xác) · `construction_coverage` (chủ
thể phép đo có câu lệnh dựng; yêu cầu thiết diện ⇒ đúng `construct_section`) · `scene_coverage` (chủ thể có trong cảnh
đúng loại; thiết diện: khép kín, đúng chu trình `same_section_cycle`, mặt phẳng nguồn khớp `parallel_planes` +
`point_on_plane`) · `answer_coverage` (`radical.display` trùng đáp số đăng ký và readout của cảnh), cùng
`SILENT_QUALITY_FAILURE` · `SILENT_VISUAL_OMISSION`. Yêu cầu hình chỉ từ `section_matches` của hợp đồng
(`REQUEST_CONTRACT`, tham chiếu dựng lại bằng `cross_section`) hoặc yêu cầu đăng ký trước của bộ đo
(`REGISTERED_REFERENCE`). Mọi phép hình học/phân giải là hàm sản phẩm (`check_structural_coverage` cho bản đồ tên ·
`phan_giai_witness` · `_cau_lenh_dung`); đầu ra chỉ có con trỏ, loại, trạng thái, số đếm, mã (`CHUOI_CHO_PHEP`). Nằm ngoài
`MEASURED_SYSTEM_PATHS` — không đổi candidate, không đổi quyết định phục vụ.

### `backend/tests/test_accepted_output_quality.py` (2026-09-15) · offline
Viết TRƯỚC — nền đỏ 20/20. Fixture là biến thể nhỏ của chương trình p1 đóng băng trên RequestContract p1 (không có
`section_matches`), yêu cầu hình và đáp số lấy từ manifest benchmark; KHÔNG dựng lại output live đã mất. A đủ bốn lớp · B đa
giác đáy thay thiết diện: route vẫn `served`, chẩn đoán bắt `SILENT_VISUAL_OMISSION` · C `polygon3` cùng toạ độ không thành
thiết diện, kể cả khi hợp đồng có `section_matches` (route vẫn phục vụ) · D thiết diện sai tập đỉnh · E đúng đỉnh sai mặt
phẳng nguồn (sửa cảnh) · F thiếu witness · G witness hằng số không nâng lớp nào (cảnh không phát readout cho nó) · H cảnh
làm rơi thiết diện · J2 thiết diện không khép kín · I hai thiết diện, thứ tự xác định · J con trỏ · K không chuỗi thô · L bí
mật giả không lọt chẩn đoán lẫn artifact runner · M/N/O bật/tắt cùng request, phản hồi sửa, envelope · P B03/B04 đủ bốn lớp ·
Q C01/C02 phát lại cùng cảnh và đủ ba lớp · R không trạng thái dùng chung.

### `backend/tests/test_synthesis_rejection_diagnostics.py` (2026-09-15) · offline
Viết TRƯỚC bản sửa trace v2 — nền đỏ 15/19 (4 xanh là cổng parity L · M · N · P, phải xanh từ trước). A con trỏ lồng
trên JSON thô (kèm cửa sổ chứng: `loc` thô KHÁC con trỏ) · B chỉ số mảng · C RFC 6901 · D lỗi gốc `""` + `rule_id` ·
E `AMBIGUOUS` (thẻ không khớp, hai ứng viên bằng nhau, dữ liệu đã bị biến đổi) · F nhiều lỗi đủ và xác định · G trace
trùng từng byte · H `SCHEMA_SILENTLY_DROPPED_KEY` giữ con trỏ · I lỗi provider không có chẩn đoán giả · J không khoá
`input`/`msg`/`ctx`, không giá trị mốc, không prompt · K bí mật giả trong giá trị và thông điệp ngoại lệ không lọt kể cả
khi TẮT che · L/M/N/P tắt–bật trace cùng envelope, request, phản hồi sửa, ngân sách HTTP · O không trạng thái dùng chung ·
Q reader đọc trace v1 LỊCH SỬ `tests/fixtures/synthesis_repair_trace_v1_c02_redacted.json` (trace thật của run
`20260914T141706Z-9a469909`, chỉ băm/mã/tóm tắt hợp đồng; JSON chính tắc trùng bản gốc).

### `backend/tests/test_photo_problem_vision_checkpoint.py` (2026-09-14) · offline
Viết TRƯỚC chế độ checkpoint — nền đỏ 38/42 (4 ca K14 "xanh" chỉ vì argparse chưa biết cờ, không
chứng minh gì). K01 hợp lệ, nhãn không bao giờ `HUMAN` · K01b ground truth gắn qua
`derived_from` · K02–K05 nguồn gốc sai (ảnh khác · 15 trường danh tính/kết quả · 4 kiểu trượt
Pydantic · phán quyết bị thay bằng ground truth) ⇒ thoát 2, 0 cổng · K05b payload analyze là văn bản
CHECKPOINT, không phải ground truth · K06 không đường nào tới vision (hàm đọc ảnh bị thay bằng bẫy;
cổng trần 0) · K07 ngang bằng payload, có sửa và không sửa · K08 bị từ chối / cần xác nhận ⇒ 0
analyze · K09–K10 trần 4 và phân loại lỗi tầng B (không bao giờ là từ chối an toàn) · K11 secret ·
K12 token theo request, tách PRIOR/NEW · K13 envelope · K14 tổ hợp cờ sai. Dùng lại nền của
`test_photo_problem_live_runner.py`.

### `backend/scripts/prove_photo_live_runner.py` (2026-09-14) · offline · **0 API call**
Sinh `HTTP_BUDGET_PROOF` · `CER_PROOF` · `REDACTION_PROOF` · `RUNNER_DRY_RUN` dưới
`docs/evaluation/geometry/photo-problem-to-scene/live-runner-hardening/` từ
`DRY_RUN_GROUND_TRUTH.json` đăng ký trước (không sinh ở đây), qua đúng
`R.main`/`CongHttp` trong `ChanMangThat`. Đường xấu nhất vẫn đạt được dựng bằng
tổng hợp trả JSON hỏng hai lượt ⇒ đúng 11 request; secret giả chỉ ghi BĂM, kèm
một dấu mốc chứng minh thông điệp thật sự tới stdout/artifact. Từ chối ghi đè.

### `backend/tests/test_photo_problem_live_runner.py` (2026-09-14) · offline
Mười tám yêu cầu của wave, 56 ca. Provider giả là transport BÊN TRONG `CongHttp`
nên vòng thử lại của `call_gemini`, `image_extraction`, pipeline, kernel, scene3d
đều là mã thật; tầng B phát lại byte `thesis-final` p1/p6. Mỗi kịch bản "không
gọi" đều để SẴN phản hồi đúng cho lượt gọi bị cấm — nên 0 lượt là do bị chặn, không
do hết kịch bản. Ba assertion `ACCEPTANCE == "PASS"` (test_01/02/07) đổi ở
`PHOTO_PROBLEM_ACCEPTANCE_SCORER_CORRECTION` — đáp án cũ chính là lỗi nghiệm thu khi chưa có
người duyệt; khai trong `acceptance-scorer-correction/BEFORE_AFTER_TESTS.json`.

### `backend/tests/test_photo_problem_acceptance_scorer.py` (2026-09-14) · offline
Test phản chứng VIẾT TRƯỚC bản sửa, chạy trên runner `684420d` để lưu kết quả "trước": S1
khớp biểu thức hoàn chỉnh (`z = 3` / `z = 30`, `A` / `A′`, `⊥` / `∥`, trường cấu trúc không
che văn bản), S2 mục thêm (`SA ⊥ BD` nhãn thật mà đề không nói ⇒ chờ người; nguồn xác nhận
là ground truth, không phải văn bản của chính model), S3 mã từ chối C03 đăng ký trước, S4 lỗi
provider/timeout/lược đồ/ngân sách/ngoại lệ không phải từ chối an toàn và được phân biệt
FAIL/ERROR/BLOCKED, S5 cổng duyệt thủ công (PENDING mặc định, bản giả không bao giờ PASS, bản
cũ lệch ràng buộc ⇒ STALE). Giao diện dùng đều có ở `684420d` khi có thể.

### `backend/scripts/prove_photo_scorer_correction.py` (2026-09-14) · offline · **0 API call**
Nạp runner `684420d` thẳng từ blob git (`git show`, đăng ký `sys.modules` trước khi thực thi)
và đưa CÙNG đầu vào qua cả hai runner trong `ChanMangThat`. Sinh `BEFORE_AFTER_TESTS` (từ hai
JUnit XML) · `FACT_MATCHING_PROOF` · `C03_REJECTION_PROOF` · `HUMAN_REVIEW_GATE_PROOF` dưới
`.../photo-problem-to-scene/acceptance-scorer-correction/`; mỗi hàng mang `input` · `expected`
· `actual_before` · `actual_after` · `test_name` · `runner_sha256` · `evidence_class` và phán
FIXED / GUARD_ALREADY_PRESENT / NOT_FIXED theo từng khoá. Từ chối ghi đè.

### `backend/tests/photo_problem_identity.py` (2026-09-13) · offline
KHÔNG phải file test. `prompts_neu_transcribe_chua_doi()` dựng lại băm `prompts`
lịch sử (`55ac1ca6…`) từ skill hiện tại, chỉ bằng cách trả `transcribe.md` về băm
tại `085cae6` — bằng chứng máy cho câu "độ lệch `prompts` chỉ do prompt đọc ảnh".
Các ô danh tính lịch sử dựa vào nó (oblique ellipse ×2, nonconvex, thesis runner
alignment, point initialization) thay vì sửa artifact. Khoá kèm hai phép tiêm:
`test_photo_problem_identity.py`.

### `backend/scripts/replay_negative_boundaries.py` — bổ sung 2026-09-13
`doc_raw_theo_thu_tu(case_id)` + `ProviderPhatLaiTheoThuTu`: phát lại byte đóng
băng theo ĐÚNG THỨ TỰ lượt gọi trong chặng, kể cả lượt sửa (`repair_1` của p3).
`doc_raw` cũ giữ một bản ghi mỗi chặng — phát lại p3 bằng nó ra `ir_static` y như
lượt đầu, trông giống hệt một hồi quy sản phẩm. Hết bản ghi mà pipeline còn gọi ⇒
ném; `con_lai()` khác 0 ⇒ pipeline gọi ít hơn lượt đo. Dùng bởi
`test_photo_problem_semantic_integration.py` và `run_photo_problem_live.py --dry-run`.

### `backend/scripts/replay_negative_boundaries.py` (2026-09-09) · offline · **0 API call**

Phát lại **nguyên byte** hai ca âm (`n1`, `n2`) của lượt đo cuối qua đúng
`run_pipeline`, chụp **bảy biên**: `domain` → `scope` → `semantic_analyze` →
`semantic_program` → `verify/execute` → envelope backend → product response
adapter. Export: `NetworkGuard` · `kiem_guard_co_rang` · `doc_raw` ·
`ProviderPhatLai` · `GhiBien` · `replay_case` · `doc_de_bai` ·
`TEN_CHANG_ARTIFACT` · `CA_AM`.

Nó tồn tại vì envelope cuối chỉ mang **một bit** thông tin khi một trường là
`null` — *thiếu* — và bit ấy không phân biệt được "tầng phát hiện chưa biết"
(nhánh A) với "biên chuyển kết quả đánh rơi" (nhánh B). Nhìn từng biên thì thấy
ngay: biên 4 phát đủ `stage_reached` + `error_code`, biên 6 giao `null`.

⚠️ **Ngoại lệ loopback trong `NetworkGuard` KHÔNG phải chỗ hở.**
`ProactorEventLoop` trên Windows tự dựng `socketpair()` loopback để đánh thức
chính nó; chặn thẳng `socket.connect` làm script chết trước ca đầu tiên (đã xảy
ra). Provider thật đi `httpx`, và lớp ấy bị chặn **vô điều kiện**; phép tiêm thử
một địa chỉ NGOÀI loopback để chứng minh ngoại lệ không nới ra.
⚠️ **Hai bảng tên cho hai lượt gọi**: `telemetry.current_stage()` khai
`semantic_analyze`/`semantic_program`, artifact lượt live ghi
`analyze`/`synthesis`. `TEN_CHANG_ARTIFACT` ánh xạ tường minh — khớp tiền tố là
chỗ một tên mới lặng lẽ trượt qua.

### `backend/scripts/faultcheck_response_contract.py` (2026-09-09) · offline · **0 API call**

Bảy phép tiêm vào bản vá hợp đồng phản hồi; mỗi phép sửa tệp THẬT, chạy đúng bộ
test tương ứng (pytest hoặc vitest), rồi **phục hồi nguyên byte** và đối chiếu
lại băm. Export: `tiem` · `FaultError`. Kết quả: **7/7 DETECTED**.
⚠️ Mẫu tiêm thử **cả `\n` lẫn `\r\n`**: kho có cả tệp LF lẫn CRLF, và "khớp 0
lần" trông y hệt "mẫu viết sai".

### `backend/scripts/measure_cache_impact_response_contract.py` (2026-09-09) · offline · **0 API call**

Đo tác động cache bằng **một row thật**: gọi `/api/analyze` qua `TestClient` với
provider stub rồi soi bảng `SimulationCache`. Export: `do`. Đề bị từ chối ghi
**0 row** ⇒ không có row cũ nào để trả thẳng ⇒ **không bump** `CACHE_VERSION`.
Đây là cách §10 của wave đòi: quyết định cache bằng phép đo, không bằng tiền lệ.

### `backend/scripts/scene3d_world_oracles.py` (2026-09-09) · offline · **0 API call**

Oracle **không gian thế giới** cho Scene3D của 9 ca lượt đo cuối: elip/đường
tròn có nằm đúng trên mặt phẳng cắt và trên mặt cong không, khối cong có thoả
bất biến ba điểm neo không, đáy có lõm không. Export: `So` · `diem_tren_elip` ·
`diem_tren_duong_tron` · `tren_mat_phang` · `tren_mat_cau` · `tren_mat_tru` ·
`tren_mat_non` · `trong_doan_truc` · `da_giac_lom` · `soi_mot_ca`.
`--faultcheck` chạy 5 phép tiêm và đòi mỗi phép làm đỏ ít nhất một ca.

Nó đóng **nhánh A** (dữ liệu sai) trước khi ai chạm renderer: kết quả 7/7 với
tolerance **bằng 0**.

⚠️ **`So` — số trong ℚ(√c)**, có vì bản đầu chỉ lấy mẫu được đường cong khi cả
hai bán trục chia cho phương ra số hữu tỉ; `p7` có bán trục nhỏ `√(1/48)` nên nó
**bỏ qua đúng ca ưu tiên cao nhất** và ghi một dấu ✗ trông như lỗi dữ liệu. Rơi
về float là lối thoát sai — khi ấy phải có tolerance, mà tolerance che đúng lớp
lỗi đang đi tìm.
⚠️ **Ghép thiết diện với mặt phẳng bằng PHÉP CHỨA, không bằng pháp tuyến bằng
nhau.** Bản đầu bỏ qua mặt phẳng có `normal` khác, nên phép tiêm "xoay sai pháp
tuyến" **không đỏ**: phép kiểm bị BỎ QUA và oracle im lặng báo đạt.

### `frontend/scripts/certify-scene3d-hidden-lines.mjs` (2026-09-09) · offline (cần `npm run dev`) · **0 API call**

Chứng minh **nét liền / nét khuất** ở hai tầng tách bạch, vì gộp lại thì một
renderer vẽ mọi thứ bằng nét liền vẫn "đạt":

- **A · phân loại** — oracle ĐỘC LẬP, không hỏi renderer một câu nào. Ba thiết
  diện `p3`/`p6`/`p7` nằm **trên mặt** khối lồi, nên: *thấy ⟺ n̂(Q)·(mắt − Q) > 0*.
- **B · dạng nét trên canvas** — tại đúng vị trí oracle chỉ ra, đoạn thấy phải
  liền, đoạn khuất phải có chu kỳ đứt, và hai kiểu phải phân biệt được.

Camera mặc định tính lại bằng chính hàm thuần sản phẩm (`diemHuuHan` →
`hopBaoCuaDiem` → `khungNhinVua`) — không phải vòng luẩn quẩn: hàm ấy là **đặc
tả** camera đứng ở đâu, phần được kiểm là phép che khuất.

⚠️ **Camera sau khi xoay tính được, không đoán**: OrbitControls đổi phương vị
đúng `2π·dx/clientHeight`, damping chỉ đổi đường đi chứ không đổi điểm đến. Kèm
**cổng tự-kiểm**: nếu camera dự đoán sai thì điểm mẫu rơi ra ngoài đường và
"đoạn thấy vẫn liền" tụt xuống — không có cổng ấy thì mọi kết luận sau đó dựa
trên một camera bịa.

⚠️ **Bán kính lấy mẫu phải NHỎ HƠN khe đứt.** Bản đầu lấy ±3px trong khi vành
dày ~9px: mọi điểm mẫu đều "có nét", đoạn khuất đo ra 100%, và phép đo báo
"không có nét đứt" trên một hình đứt rõ trong ảnh.

⚠️ **Phép kiểm xoay đầu tiên RỖNG NGHĨA**: nó so cờ nét tại đúng các vị trí điểm
ảnh cũ sau khi xoay và mừng vì 69/72 điểm "đổi" — nhưng xoay xong đường cong đã
đi chỗ khác, nên nó đo *hình có dịch không*, một điều hiển nhiên. Nay tính lại
camera rồi chạy lại oracle trên chính các điểm thế giới ấy.

### `frontend/src/simulations/domains/geometry/scene3d-hidden-lines.test.tsx` (2026-09-09) · offline

Khoá **cấu trúc** làm cho hidden-line khả thi, không khoá ảnh: lớp chiều sâu vô
hình tồn tại và có `depthWrite` · miếng mặt phẳng **không** được ghi chiều sâu ·
đường dựng hai lượt với `LessEqualDepth`/`GreaterDepth` · có `polygonOffset` ·
thiết diện thôi dùng `depthTest: false`. Thiếu một mảnh thì hidden-line không
hỏng ồn ào — nó **biến mất im lặng**, đúng cách nó đã vắng mặt suốt trước đó.

Tách khỏi `scene3d.test.tsx` vì file ấy cố ý **không nhập `three`**; các khẳng
định ở đây phải so với hằng số thật của thư viện, không với con số ma.

### `docs/legacy/research/CLAIM_EVIDENCE_MATRIX.md` (2026-09-09) · tài liệu · **0 API call**

> Lưu trữ nguyên byte từ W19 (trước đó ở thư mục docs/thesis, nay không còn); thẩm quyền tuyên bố hiện hành:
> `docs/research/CLAIM_EVIDENCE_MAP.md`.

Ma trận **tuyên bố học thuật ↔ bằng chứng** cho khoá luận: 29 hàng (5 mục tiêu
cụ thể · 7 đóng góp · 5 câu hỏi nghiên cứu · 9 claim đã đăng ký trước · 3 phát
biểu phạm vi), mỗi hàng có *câu ĐƯỢC phép viết* và *câu KHÔNG được phép viết*.

Sáu trạng thái đóng: `PROVED_ON_FROZEN_BENCHMARK` · `PARTIAL` · `NOT_MEASURED` ·
`OUT_OF_SCOPE` · `CONTRADICTED` · `NOT_LOCATED`.

⚠️ **Khác `THESIS_READINESS.md`, không thay nó**: `THESIS_READINESS` là bảng
tuyên bố ↔ bằng chứng ở mức **vận hành**; ma trận này ở mức **học thuật** (mục
tiêu, RQ, đóng góp, giới hạn diễn đạt). Số sống vẫn trỏ về `THESIS_READINESS` và
về artifact, không chép lại.

⚠️ §E tách **chín mức năng lực** và cấm gộp chúng thành một chữ "hỗ trợ"; §F
tách phạm vi hình học thành **ba nhóm** (đã chứng minh · `foundation_only` ·
ngoài phạm vi vì kiến trúc); §G giữ **hai** giá trị candidate (lịch sử lúc đo vs
hiện tại của kho) như hai khái niệm riêng, dù chúng đang trùng nhau.

### `backend/scripts/dev_backend.py` (2026-09-15) · offline-testable · **0 API call**

VÒNG PHÁT TRIỂN BACKEND DOCKER. Một lệnh chuẩn (`up`), một quyết định đọc-thuần
(`check`/`status`), và hai lệnh không cần Docker (`classify`, `fingerprint`).

Xuất: `doc_mo_hinh(goc) → MoHinhAnh` (đọc thẳng `Dockerfile` COPY/WORKDIR,
`.dockerignore`, khối `backend` của compose: build args, bind mount, `env_file`) ·
`danh_sach_dau_vao_anh` / `bam_dau_vao` / `dau_van_anh` (dấu vân tay TẤT ĐỊNH của
đầu vào image) · `phan_loai_thay_doi` (5 lớp, ưu tiên migration > rebuild >
recreate > reload > không làm gì) · `doc_chuoi_migration` / `cong_migration` ·
`quyet_dinh` (6 quyết định) · `DieuKhien(goc, chay, ngu, dong_ho, in_ra)` ·
`che` (che bí mật mọi chuỗi ra) · `main`.

⚠️ **`backend/app` KHÔNG nằm trong dấu vân tay** — bind mount `./backend/app:/app/app`
che đích `COPY app ./app`, nên mã ứng dụng đến từ đĩa host lúc chạy. Đó là lý do
sửa `.py` không đòi build lại, và cũng là lý do **Git HEAD không được dùng làm
điều kiện rebuild** (commit tài liệu đổi HEAD mà không đổi image).

⚠️ Chuẩn hoá CRLF dùng chung `freeze_evaluation_candidate.bam_noi_dung` — MỘT chính
sách cho mọi dấu vân tay nội dung của kho, nên clone lại trên máy khác không làm
lệch băm.

⚠️ Docker được gọi qua **transport tiêm được** (`chay`), nên toàn bộ quyết định
test được offline: 0 Docker, 0 mạng, 0 tiến trình con.

Nhãn image do `backend/Dockerfile` ghi (`org.algosim.backend.{git-sha,build-time,
requirements-sha256,image-inputs-sha256}`); build arg tương ứng khai ở
`docker-compose.yml`. Không truyền ⇒ nhãn `unknown` ⇒ launcher đọc là CHƯA BIẾT.

### Bốn runner tuyến QUAN HỆ CÓ CẤU TRÚC (2026-09-21) · ⚠️ ba cái đầu **TIÊU QUOTA THẬT**

Cả bốn gọi **đường sản phẩm** `pipeline.stage_semantic_analyze` (test cấm
`call_gemini` trực tiếp) và dùng lại hạ tầng của `run_photo_problem_live.py` —
`CongHttp` (trần HTTP ở transport), `BoKhuBiMat`, `ChanMangThat` — cùng `cham()`
của `run_primitive_compiler_ab.py`. **Không** runner nào chạm Vision hay
Synthesis: trần tầng `{vision: 0, synthesis: 0}` chặn ở transport.

- **`run_structured_relation_analyze_live.py`** — MỘT request Analyze trên ca
  controlled `S.ABC`. Xuất `CongQuetCam(CongHttp)`: cổng HTTP **cộng** phép quét
  thân request tìm dấu vết ground truth (có cửa sổ chứng: nhét dấu vết giả thì
  phải bắt được).
- **`diagnose_structured_relation_prompt.py`** · **0 request** — quy nguyên nhân
  về `PROMPT_INSTRUCTION_GAP` / `MODEL_NONCOMPLIANCE` / `SCHEMA_CAPABILITY_GAP` /
  `EVALUATOR_ERROR` / `INDETERMINATE`. Xuất `da_ap_dung` · `proposed_prompt_delta`
  · `prompt_delta_simulation_proof` · `classify_test_collection` ·
  `doc_cache_version` (đọc **mã nguồn** `app/main.py`, không import — import nạp
  `.env`).
- **`run_structured_relation_revalidation.py`** — MỘT request tái kiểm sau bản vá
  prompt. `kiem_tuong_duong_request()` dựng lại thân request cũ từ blob prompt
  `eeacd67` và đòi nó băm đúng `e30f0ddd…` — chứng minh hai lượt chỉ khác nhau ở
  prompt.
- **`run_multicase_benchmark.py`** (runner **/2** từ 2026-09-21) — 12 ca đóng băng
  (8 dương, 4 âm), Stage A có cổng đăng ký trước rồi mới tới Stage B. Chỉ còn chạy
  lượt **completion**: `--live` bắt buộc `--tiep-tuc <CASE_RESULTS lịch sử>`, vì
  chạy lại ca đã có kết quả bị cấm. Xuất `canonical_dataset_sha` (băm đề + đáp án
  + **thứ tự**) · `cong_stage_a` · `hang_doi_con_lai` (ca đăng ký trừ ca đã có kết
  cục hợp lệ, theo thứ tự đóng băng) · `tao_cong_completion` (trần transport =
  **độ dài hàng đợi**, không phải hằng 12) · `CongQuanSat` + `quan_sat_request`
  (băm **đúng byte** thân request, model lấy từ URL, băm `responseSchema`; bỏ
  query chứa khoá; request lệch kỳ vọng bị chặn **trước** transport bằng
  `LoiTuongDuongRequest`) · `dung_request_du_kien` (request kỳ vọng qua đúng
  `stage_semantic_analyze` với transport giả) · `ghi_envelope_nguyen_tu` (ghi
  NGAY sau từng ca: tệp tạm → fsync → replace) · `chay_mot_ca` (nay **gọi**
  `quy_ket_that_bai`; ca âm chấm theo registry quan hệ đề nói + đối chiếu từ chối
  đúng khiếm khuyết) · `dung_contact_sheet`.
  ⚠️ **Toàn lượt chạy trong MỘT `asyncio.run`** — một vòng lặp mỗi ca đã đóng
  `AsyncHTTPTransport` dùng chung và bị quy nhầm thành lỗi provider; tốn 2 request.
  ⚠️ `quy_ket_that_bai`, `loai_su_co`, `_wilson` nay **nhập từ** bộ tổng hợp — runner
  không còn bộ phân loại riêng (`test_runner_KHONG_mang_bo_phan_loai_rieng…`).
  **Registry v2** (`N04_TARGETED_REJECTION_REGISTRY_V2_PREREGISTRATION`):
  `kiem_rang_buoc_registry()` chạy sau kiểm khoá, **trước** hàng đợi và request
  đầu tiên — nạp v2 qua bộ nạp, đòi overlay **đã commit và trùng HEAD**
  (`REGISTRY_V2_NOT_COMMITTED`) và mã sản phẩm khớp candidate đã khai
  (`PRODUCT_CANDIDATE_DRIFT`). Hỏng ⇒ `PRECHECK_REGISTRY_BINDING.json` +
  `EXIT_PRECHECK`, 0 request; xanh ⇒ `REGISTRY_BINDING.json` ghi trước request và
  kết quả mang `TARGETED_REGISTRY`. `chay_tang_dung` ghi thêm `ADAPTER_RULE_ID` +
  `ADAPTER_PHASE`; ca âm mang `TARGETED_REJECTION_V2`, `DATASET_ROLE`,
  `TARGETED_REGISTRY_RESOLVED_SHA256`. Thân request, thứ tự ca, ngân sách 6 **không đổi**.
  Test: `tests/geometry/test_multicase_benchmark.py` +
  `tests/geometry/test_completion_runner_repair.py` (G1–G9, kịch bản A–E chạy
  `main()` thật qua transport giả) + `tests/geometry/test_targeted_rejection_registry.py`
  (36 ca: khoá v1, bộ nạp fail closed, N04 A–G, N01–N03 parity, ràng buộc runner).
  ⚠️ Mọi test gọi `main()` thật **đỏ trên cây có overlay chưa commit** — đúng thiết
  kế; kiểm chúng ở worktree sạch.
  **Runner /3** (`COMPLETION_MEASUREMENT_REPAIR_OFFLINE_POST_SAFETY`, 2026-09-22):
  - **R1 · ràng buộc 17 trường** — `TRUONG_RANG_BUOC` · `DANG_KY` (giá trị đăng ký trước:
    gốc kho, nhánh, cache 99, model, băm registry v2, thứ tự ca, ngân sách 6) ·
    `dung_rang_buoc` (băm từ ĐÚNG byte runner dùng; prompt/schema/model lấy từ request
    kỳ vọng) · `ky_vong_rang_buoc` (kỳ vọng dẫn ĐỘC LẬP: overlay v2, EXPECTED_REQUEST_HASHES,
    `git rev-parse HEAD`, blob đã commit ở HEAD, băm tệp chốt LÚC NẠP module) ·
    `kiem_rang_buoc_day_du` (fail closed: `BINDING_FIELD_MISSING:<trường>`,
    `BINDING_FIELD_TYPE:<trường>`, `BINDING_*_MISMATCH`/`*_DRIFT`, `BINDING_TIMESTAMP_INVALID`) ·
    `ghi_rang_buoc` (ghi nguyên tử + nạp lại + kiểm lại; lượt nối lại phải TRÙNG, trừ mốc
    giờ ⇒ `BINDING_RESUME_MISMATCH`) · `dong_ho` (test thay giờ cố định).
  - **R2 · nhật ký bền** — `ghi_json_nguyen_tu` (MỘT cách ghi: tạm cùng thư mục → fsync →
    `os.replace` → đọc lại; `ghi_envelope_nguyen_tu` gọi nó) · `NhatKyHoanTat`
    (`cases/<ca>.json` là nguồn sự thật, `COMPLETION_INDEX.json` là tóm tắt; trạng thái
    `TRANG_THAI_CA`; `mo_lai` nối lại: `RESERVED` ⇒ `TRANSPORT_OUTCOME_UNKNOWN_AFTER_CRASH`,
    KHÔNG gửi lại, ngân sách không hoàn; `TRANSPORT_COMPLETED` chưa chấm ⇒
    `SCORING_NOT_COMPLETED_AFTER_CRASH`; `PLANNED` ⇒ chứng minh được CHƯA gửi; dọn `*.tmp`) ·
    `CongBenVung` (nằm GIỮA cổng ngân sách và transport thật: đặt chỗ bền TRƯỚC khi byte
    rời tiến trình, kết cục transport bền NGAY khi có) · `LoiNhatKy` (`BaseException` có
    chủ ý — `CongHttp` bắt `Exception` và sẽ quy nhầm thành lỗi provider) ·
    `ly_do_dung_ca` (chính sách dừng, một định nghĩa cho vòng lặp và nối lại) · `_ket_thuc`.
  - **R3 · lỗi tầng chấm** — `_ban_ghi_van_chuyen` (phần bản ghi do request quyết định) ·
    `_cham_ca` (chấm trên BẢN SAO; ném ⇒ bỏ bản chấm dở) · `ma_loi_cham`
    (`SCORING_EXCEPTION:<lớp trong LOI_CHAM_CHO_PHEP | UNLISTED>` ·
    `SCORING_REGISTRY:<mã bộ nạp>`; không thông điệp, không traceback).
  Test: `tests/geometry/test_completion_measurement_repair_post_safety.py` (54 ca: cổng
  không mạng/không khoá/không `.env` · R1 17 trường thiếu + 18 giá trị sai + 3 trôi thật ·
  R2 bền trước transport, chết ở P07, lỗi provider, nối lại RESERVED/TRANSPORT_COMPLETED/
  SCORED, ghi nguyên tử · R3 lỗi chấm). ⚠️ Chúng gọi `main()` thật và phép so blob tại
  HEAD ⇒ chỉ xanh khi runner/bộ tổng hợp ĐÃ commit — kiểm ở worktree sạch.
- **`aggregate_multicase_completion.py`** (2026-09-21) · offline · **0 request** —
  bộ **TỔNG HỢP TẤT ĐỊNH** và thẩm quyền duy nhất cho: `quy_ket_that_bai`
  (`MA_QUY_KET`: 17 mã của đặc tả + `SERVER_POINT_BINDING_GAP` +
  `PRODUCT_ACCEPTED_DEFECTIVE_INPUT`; chạy được trên bản ghi lịch sử đã khử thô) ·
  `doi_chieu_tu_choi` (`TARGETED_REJECTION_MATCH` — phản hồi `{}` có thể an toàn
  nhưng không bao giờ "đúng khiếm khuyết") · `tong_hop_token` (thiếu usage ⇒
  `UNKNOWN`, không bao giờ 0) · `tong_hop_do_tre` (p50/p95 chỉ HTTP 200 có output
  hợp lệ; thời gian chờ lỗi provider đứng riêng) · `phan_loai` + `NEXT_ACTION`
  (có lớp `UNSAFE`; thứ tự: đo hỏng > không an toàn > im lặng > thiếu ca > ngưỡng) ·
  `doc_lich_su` (đọc 33 artifact lịch sử **qua băm**
  `HISTORICAL_EVIDENCE_LINK.json` — lệch một byte ⇒ `MEASUREMENT_INVALID`) ·
  `tong_hop` (mỗi case ID đúng MỘT kết cục; lượt void và lỗi provider ở lại trong
  lịch sử request; không timestamp ⇒ tái lập trùng byte).
  Registry đăng ký trước nó đọc:
  `completion-runner-repair-offline/NEGATIVE_EXPLICIT_RELATION_REGISTRY.json` ·
  `NEGATIVE_TARGETED_REJECTION_REGISTRY.json` · `EXPECTED_REQUEST_HASHES.json`.
  **Registry v2 = OVERLAY, không phải nguồn sự thật thứ hai** (bộ tổng hợp **/2**):
  `doc_registry_tu_choi_v2` nạp v1 (đòi băm `52bc6379…`) + overlay
  `n04-targeted-rejection-registry-v2-preregistration/NEGATIVE_TARGETED_REJECTION_REGISTRY_V2.json`,
  chỉ cho ghi đè `CHO_PHEP_GHI_DE = ("N04",)`, đòi commit hành vi mang bản sửa
  an toàn, trả registry ĐÃ GIẢI + `META` (băm, vai trò dataset, `EVIDENCE_CLASS`).
  Hỏng ⇒ `LoiRegistry(ma)` mã ổn định, **không bao giờ** lùi về v1.
  `doi_chieu_tu_choi_v2`: ca bị ghi đè ⇒ tuple **chính xác** 9 trường
  (`TRUONG_TUPLE`, đọc qua `_tuple_quan_sat`); ca khác ⇒ đúng luật v1 trên entry v1.
  `tong_hop` báo **riêng** `ORIGINAL_PREREPAIR_EXPECTATION_RESULT` (v1) và
  `POST_REPAIR_REGRESSION_EXPECTATION_RESULT` (v2), thêm `DATASET_ROLE` mỗi ca,
  `TARGETED_REGISTRY`, `EVIDENCE_CLASS`, `UNTOUCHED_HOLDOUT_CLAIM = false`; v2 hỏng
  ⇒ `MEASUREMENT_INVALID`. Phân loại chính **không** đọc TARGETED.
  **Bộ tổng hợp /3** (2026-09-22): `KET_CUC_DO_HONG` — bản ghi `MEASUREMENT_ERROR` /
  `TRANSPORT_OUTCOME_UNKNOWN_AFTER_CRASH` của runner /3 có `trang_thai = MEASUREMENT_ERROR`,
  không quy kết, và làm lượt đo `MEASUREMENT_INVALID` (`MEASUREMENT_ERROR_IN_COMPLETION`).
- **`diagnose_analyze_failure_cluster.py`** (2026-09-22) · offline · **0 request** —
  công cụ chẩn đoán độc lập cho cụm lỗi Analyze P03/P05 (`MODEL_MALFORMED_RELATION`).
  Tách bạch Pha A (trích xuất bằng chứng, không gán root cause, không đoán raw output) và
  Pha B (phân loại có ràng buộc, kiểm schema capability, audit prompt coverage, replay
  phản chứng qua FactGraph/compiler/scene builder, đánh giá khả năng chuẩn hóa tất định).
  Phân loại độc lập P03 và P05 (`HISTORICAL_EVIDENCE_INSUFFICIENT`, confidence
  `NOT_ESTABLISHED`), kiểm `CLUSTER_HOMOGENEITY` (`PARTIAL`), kiểm N03 code alignment
  (`N03_ACCEPTABLE_CODE_CORRECTION_LAYER_REQUIRED = YES`), đối chiếu alias
  `STRUCTURED_ANALYZE_GENERALIZATION_DIAGNOSIS` ≡ `ANALYZE_FAILURE_CLUSTER_DIAGNOSIS`.
  Xuất 15 artifact JSON tại `docs/evaluation/geometry/photo-problem-to-scene/analyze-failure-cluster-diagnosis/`.
  Test: `tests/geometry/test_analyze_failure_cluster_diagnosis.py` (12 ca, 10 fault injections F1–F10).
- **`run_preregistered_failure_reproduction.py`** (2026-09-22, cập nhật SAFE_STRUCTURE_TRACE_REPAIR_OFFLINE) — runner tái hiện độc lập
  cụm lỗi Analyze P03/P05 qua request đã đăng ký trước (ngân sách 2 Analyze, 0 Vision,
  0 Synthesis, 0 Retry). Hợp đồng dấu vết cấu trúc an toàn `analyze-relation-structure-trace/1`
  trích xuất cấu trúc quan hệ trong bộ nhớ và khử toàn bộ dữ liệu thô (raw model output,
  point labels, problem text, msg, ctx, traceback). Vòng đời async thống nhất (duy nhất một
  `asyncio.run()` tại CLI boundary), máy trạng thái từng ca (`PLANNED` → `RESERVED` →
  `TRANSPORT_COMPLETED` → `TRACE_CAPTURED` → `SCORED` → `VERIFIED`) với ghi bền nguyên tử
  (tempfile → fsync → `os.replace` → read-back verification) bảo vệ độc lập từng ca trước khi
  mở ca tiếp theo. Hỗ trợ `--offline-proof` (18 mock fixtures), `--dry-run` và `--live`.
  Xuất artifact tại `docs/evaluation/geometry/photo-problem-to-scene/safe-structure-trace-repair-offline/`
  và `fresh-preregistered-failure-reproduction/`.
  Test: `tests/geometry/test_preregistered_failure_reproduction.py` (9 ca),
  `tests/geometry/test_safe_structure_trace_repair_offline.py` (37 ca, 18 fixtures, 12 fault injections F1–F12),
  và `tests/geometry/test_safe_structure_trace_repair_evidence_reconciliation.py` (21 ca, 10 fault injections FI-01–FI-10).
- **`kind_aware_trace_evaluator.py`** (2026-09-22, MODEL_VARIANCE_EVIDENCE_REVIEW) — evaluation tooling
  đối soát bằng chứng độc lập cho safe structural trace và token audit. Khắc phục false positive
  `MULTIPLE_STRUCTURAL_DEFECTS` bằng kiểm tra trường kind-aware (loại bỏ lỗi do default tuple rỗng
  từ Pydantic model dump), đảm bảo bất biến quan hệ đã accepted không bao giờ mang nhãn defect
  (`CANONICAL_VALID`). Phân biệt nghiêm ngặt missing/unobserved token usage (`UNKNOWN`) với số 0
  thực sự, cấm biến missing thành 0. Tách bạch rành mạch Current Output Status (`CANONICAL_VALID`, `HIGH`)
  khỏi Historical Failure Root Cause (`NOT_ESTABLISHED`, `NOT_ESTABLISHED`) và Model Variance Hypothesis.
  Test: `tests/geometry/test_model_variance_evidence_review.py` (20 ca, 10 fault injections F1–F10).
- **`provenance_evidence_collector.py`** (2026-09-22, MODEL_VARIANCE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE) — evaluation tooling
  thu thập và xác minh provenance bằng chứng máy. Tách bạch lớp acquisition I/O (chạy Git với argv list,
  parse JUnit XML, parse pytest terminal summary, tạo manifest thư mục hai lượt chạy) khỏi lớp validation
  thuần túy (phân loại commit identity thành COMMIT_ROLE_LABELING_ERROR với HISTORY_DRIFT = NO, đối chiếu
  ancestry và diff vai trò, kiểm tra F1–F10 theo test node JUnit, chứng minh determinism bitwise qua 2 manifest,
  kiểm tra claim provenance matrix, kiểm tra read-only candidate/cache và quét secret/redaction).
  Test: `tests/geometry/test_model_variance_evidence_provenance_repair.py` (16 ca).

### `docker-compose.dev.yml` (2026-09-15)

Lớp phát triển, đè ĐÚNG MỘT biến `DEV_RELOAD: "1"` để bật nhánh reload có sẵn
trong `CMD` của image. Cố ý KHÔNG khai thêm mount, cổng, nguồn biến môi trường,
chính sách tự khởi động lại hay cơ chế đồng bộ file — mọi thứ ấy đã có hoặc sẽ
che lỗi. Chạy không kèm file này thì hành vi production không đổi một byte.

### `backend/tests/test_dev_backend_launcher.py` (2026-09-15) · offline

25 ca, viết TRƯỚC — nền đỏ 23/23 (module và file override chưa tồn tại; hai ca U/V thêm sau khi
máy thật lộ một lượt đọc nhãn hụt nhịp), kèm **10 phép tiêm** (`FAULT_INJECTIONS.json`). A sửa `.py` được mount ⇒ hot reload, dấu vân
tay không đổi · B `requirements.txt` ⇒ `REBUILD_IMAGE` · C `Dockerfile` ⇒ băm đổi ·
D entrypoint được COPY ⇒ đầu vào image · E tài liệu/test/README ⇒ không làm gì ·
F xoá favicon ⇒ không làm gì VÀ không làm `BACKEND_SOURCE_DIRTY` · G thiếu image ·
H khớp nhãn ⇒ dùng lại, không build · I bốn dạng lệch migration · J migration chờ
⇒ không build, không start · K/L/M đọc file THẬT của kho (dev override · `CMD`
production từng byte · healthcheck `/api/health` bằng `urllib`) · N/O dấu vân tay
tất định, không phụ thuộc thứ tự, CRLF ≡ LF · P bí mật giả không lọt output ·
Q đường dẫn có khoảng trắng · R/S/T chỉ đụng service `backend`, không
`down`/`prune`/xoá volume, build hỏng không thử lại.

U đọc nhãn hụt một nhịp sau build ⇒ ĐỌC LẠI có giới hạn rồi vẫn start, đúng một lần build ·
V nhãn không bao giờ khớp ⇒ KHÔNG start, vẫn đúng một lần build.

⚠️ Phép tiêm F6 bắt được **chính cổng của test M đang nói dối**: `/api/healthz`
chứa `/api/health` như chuỗi con, nên phiên bản `in` của phép so sánh không phân
biệt được hai endpoint. Nay so bằng regex có biên (`(?![\w/])`).

### Documentation Information Architecture & Handoff Hardening (2026-09-22)

- **`backend/scripts/audit_docs_information_architecture.py`** — documentation audit tooling
  kiểm tra toàn diện 11 domain tài liệu: tính duy nhất của ownership, phân định stable/mutable separation,
  toàn vẹn liên kết nội bộ Markdown, sự tồn tại của các đường dẫn được index, tính duy nhất của Wave ID và
  Issue ID, chuỗi đính chính không chu trình (Acyclic DAG), một next action duy nhất, kiểm tra độ dài handoff
  (<= 300 dòng), quét secret và đối soát bằng chứng kiểm thử máy.
  Test: `backend/tests/geometry/test_docs_information_architecture.py` (22 invariants, 14 fault injections F1–F14).
  **W19 (2026-10-04), cập nhật ở lần report organization nay thuộc `docs-cleanup`**: `audit_docs_layout(repo_root, catalog_text=None)` giữ gốc
  `docs/` là danh sách đóng, cho phép chỉ ngoại lệ root được catalog; mọi link bảng trong
  `HISTORICAL_REPORTS_CATALOG` (`docs/evaluation/HISTORICAL_REPORTS.md`) phải tồn tại và không trùng; thư mục con thuộc
  `DOCS_SUBDIRS`; catalog rỗng là FAIL. `NAVIGATION_DOCS` (README gốc + hub research/evaluation/legacy/architecture + bản đồ tuyên bố +
  catalog) vào phạm vi mặc định của `audit_internal_links`. Producer của catalog:
  `docs/evaluation/geometry/runs/w19-docs-organization/diagnostics/build_report_catalog.py`; consumer:
  `audit_docs_layout`. Test thêm: `test_inv_23_docs_root_is_a_closed_list`, `test_inv_24_navigation_hubs_links_resolve`,
  `test_fi_17_stray_root_report_rejected`, `test_fi_18_unreadable_catalog_rejected`.

- **Tài liệu Canonical mới:**
  - `AGENTS.md` (root entry point cho AI sessions và Coding Agents)
  - `docs/ROADMAP.md` (lộ trình ưu tiên khóa luận P0–P6)
  - `docs/OPEN_ISSUES.md` (danh mục vấn đề mở với stable IDs)
  - `docs/MIGRATION_CHECKLIST.md` (20 cổng di chuyển compiler-first)
  - `docs/AI_CONTEXT_BUNDLE.md` (bản tóm tắt handoff <= 300 dòng)
  - `docs/EVIDENCE_INDEX.md` (chỉ mục báo cáo, artifact và chuỗi đính chính)
  - `docs/README.md` (cổng điều hướng tài liệu trung tâm)

### Primitive Compiler Second Family Selection & Preregistration (2026-09-22)

- **`backend/scripts/validate_second_family_preregistration.py`** — preregistration validation tooling
  (chế độ chỉ đọc) kiểm toán và thẩm định độc lập 3 tệp tĩnh: ma trận lựa chọn 3 ứng viên (`SECOND_FAMILY_SELECTION_MATRIX.json`),
  bộ 8 ca kiểm nghiệm (`SECOND_FAMILY_MANIFEST.json`) và ground truth độc lập (`SECOND_FAMILY_GROUND_TRUTH.json`).
  Kiểm tra 18 tiêu chí bắt buộc: tổng trọng số 100, 3 ứng viên A/B/C, họ `right_triangle_base_right_prism_volume` đạt điểm cao nhất,
  5 ca dương / 3 ca âm, không chứa `expected_answer` trong compiler input, nhãn điểm không dấu `'`, tính toán phân số chính xác,
  mã từ chối cô lập, và bất biến sản phẩm/candidate/cache không đổi.
  Test: `backend/tests/geometry/test_second_family_preregistration.py` (18 tests).

### Primitive Compiler Second Family Preregistration Evidence Repair (2026-09-22)

- **`backend/scripts/audit_second_family_preregistration_evidence.py`** — evaluation & correction tooling
  thực hiện kiểm toán bằng chứng và tái thẩm định cho wave preregistration họ lăng trụ:
  Audit A (Curriculum evidence: phát hiện không có tài liệu THPT chính thức trong repo, kết luận NOT_ESTABLISHED_OFFLINE, loại khỏi thang điểm xác nhận);
  Audit B (Recalculated Selection Matrix: tái tính điểm độc lập, Candidate B đạt 75.5/80 = 94.375/100, bảo toàn vị trí đứng đầu với margin +7.5pt / +9.375% khi loại bỏ tiêu chí chưa chứng minh, SELECTION_ROBUSTNESS = PASS);
  Audit C (Vertical Slice Scope Map: phủ nhận tuyên bố "chỉ cần 1 primitive", vạch rõ 12 tầng kỹ thuật cần mở rộng trong vertical slice);
  Audit D (Semantic Ownership: phân định ranh giới giữa SEMANTIC_STRUCTURE, DEFINITIONAL_CONSEQUENCES_OF_PRISM và LAYOUT_DERIVED);
  Audit E (Rejection Code Status: phân loại mã từ chối hiện hữu vs mã dự kiến/đề xuất);
  Audit F (Label Policy: làm rõ quy ước không dùng dấu ' là DATASET_CONVENTION_ONLY, không phải GLOBAL_POINT_LABEL_PROHIBITION);
  Audit G (Commit Role & Worktree: phát hiện COMMIT_ROLE_SCOPE_DRIFT = YES trong commit 2 của wave trước, ghi nhận DIRTY_ONLY_USER_FAVICON).
  Sinh 12 artifacts JSON đính chính tại thư mục correction.
  Test: `backend/tests/geometry/test_second_family_preregistration_evidence_repair.py` (12 tests, 6 fault injections).

### Primitive Compiler Second Family Source Scope Reconciliation (2026-09-22)

- **`backend/scripts/reconcile_second_family_source_scope.py`** — source audit & scope reconciliation tooling
  thực hiện đối soát mã nguồn và ranh giới kỹ thuật thật sự cho họ bài toán lăng trụ đứng đáy tam giác vuông:
  Audit A (Historical score: sửa sai điểm lịch sử 94.0 -> 95.5 / 100, chuẩn hóa 75.5 / 80 = 94.375 / 100);
  Audit B (Registry identity: xác nhận COMPILER_PRIMITIVE_REGISTRY gồm 6 hàm, loại bỏ phantom inventory 7 entries);
  Audit C (Structured relations: xác nhận perpendicular_lines và perpendicular_line_plane đủ cho lăng trụ);
  Audit D (Layer classification: phân loại 12 tầng, chứng minh RequestContract = CHANGE_REQUIRED do thiếu trường chở lăng trụ, kiểm toán 5 kinds của SourceInvariant);
  Audit E (Semantic IR: tái sử dụng nguyên trạng construct_solid cho lăng trụ 6 đỉnh 5 mặt);
  Audit F (Measurement kernel: tái sử dụng nguyên trạng the_tich_da_dien với exact Fraction 30 và 5/4);
  Audit G (Frontend renderer: tái sử dụng Scene3D mesh rendering và nét đứt camera);
  Audit H (Routing: cô lập trong vertical slice, duy trì DEFAULT_MODE = LLM_ONLY);
  Audit I (Semantic ownership: phân định ranh giới 4 tầng RequestContract -> adapter -> FactGraph -> primitive projection);
  Audit J (Final decision: khóa INCOMPLETE do bế tắc RequestContract schema giữa Direction A và Direction B).
  Sinh 14 artifacts JSON tại `docs/evaluation/geometry/photo-problem-to-scene/second-family-source-scope-reconciliation/`.
  Test: `backend/tests/geometry/test_second_family_source_scope_reconciliation.py` (12 tests).

### Generic Solid Topology Contract Design & Preregistration (2026-09-22)

- **`backend/scripts/validate_generic_solid_topology_preregistration.py`** — contract validation & topology audit tooling
  thực hiện kiểm toán và tiền đăng ký thiết kế hợp đồng topology khối đa diện tổng quát offline:
  Audit A (Precheck: bảo toàn nhánh, 103 files candidate, cache version 99, default mode LLM_ONLY, và working tree clean);
  Audit B (SSOT: structured families dùng family fields làm canonical source và suy diễn tất định faces; generic polyhedron dùng faces);
  Audit C (True Discriminated Union: SolidTopologySpec trên solid_kind; phân lập INTERNAL_CANONICAL_CONTRACT và MODEL_FACING_TRANSPORT_SCHEMA);
  Audit D (Gemini Sanitizer: chứng minh flattened transport schema đi qua _sanitize_gemini_schema không bị None; ghi nhận GEMINI_LIVE_SCHEMA_ACCEPTANCE = NOT_ESTABLISHED_UNTIL_LIVE_REVALIDATION);
  Audit E (Supported Topology Class: định nghĩa closed, connected, orientable, genus-zero polygonal 2-manifold; Euler V-E+F=2 không chứng minh tính lồi);
  Audit F (Prism Correspondence: song ánh bảo toàn kề cận chu kỳ D_n trên C_n; bắt chéo/xoắn n=4 bị chặn bởi NON_CYCLIC_CORRESPONDENCE);
  Audit G (Declared Vertex Universe: xác lập cross-contract boundary cho INV-TOPO-01; validator không đọc problem_text);
  Audit H (Fixtures: chạy 5 positive và 11 negative fixtures; chặn đúng mã lỗi);
  Audit I (Provenance: phân định GIVEN vs DEFINITIONAL_DERIVED, cấm engine giả mạo GIVEN);
  Audit J (Hypothesis: PUBLICATION_HYPOTHESIS kiểm định được, 15 benchmark metrics);
  Audit K (Compatibility: 4 chiều tương thích ngược dạng EXPECTED_*);
  Audit L (Provisional Allowlist: 8 files kèm 7 điều kiện audit tiên quyết).
  Sinh 9 artifacts JSON tại `docs/evaluation/geometry/photo-problem-to-scene/generic-solid-topology-contract-design/`.
  Test: `backend/tests/geometry/test_generic_solid_topology_preregistration.py` (14 tests).

### Primitive Compiler Second Family Vertical Slice Offline (2026-09-22)

- **`backend/app/simulation/geometry_compiler/primitives.py`** — bổ sung hàm `construct_prism(name, base_cycle, top_cycle, correspondence)` trả về `construct_solid`, đăng ký vào `REGISTRY["construct_prism"]` (nâng dynamic primitive count lên 7). `memory_declaration` nhận thêm `provenance: str | None = None`.
- **`backend/app/simulation/geometry_compiler/compiler.py`** — bổ sung họ hình học thứ hai `SUPPORTED_FAMILY_PRISM = "right_triangle_base_right_prism_volume"`, dataclass `RangBuocPrism`, bộ đánh giá eligibility `_danh_gia_eligibility_prism` (chặn ca âm N01 thiếu chiều cao, N02 nhiều góc vuông, N03 thiếu vuông góc đáy) và bộ phát hành `_bien_dich_prism` (phát hành tọa độ chính xác, 7 bước dựng `BuocDung` sư phạm, tính thể tích và gán `assign_final_memory`).
- **`backend/app/simulation/geometry_compiler/fact_graph.py`** — thêm `"prism"` vào `LOAI_NUT`, lưu và chuẩn hóa `solid_topology` trong `GeometryFactGraph` và `dung_graph()`.
- **`backend/app/simulation/geometry_compiler/contract_adapter.py`** — chuyển giao `solid_topology` từ `RequestContract` sang `dung_graph()`.
- **`backend/app/simulation/semantic_program/request_contract.py`** — bổ sung `PrismTopologySpec` và trường `solid_topology: Optional[PrismTopologySpec] = None` trong `RequestContract`.
- **`backend/app/simulation/semantic_program/contract.py`** — bổ sung `provenance: Optional[Literal["GIVEN", "MODEL_ASSUMPTION", "LAYOUT_DERIVED"]]` trong `MemoryDeclaration` và `DeclarePointStmt`.
- **`backend/app/simulation/semantic_program/analyze_contract.py`** — bổ sung `_luoc_do_solid_topology` (chỉ cho phép `prism`), hàm đọc và xác thực `_doc_solid_topology` fail-closed, và nạp `solid_topology` vào `build_request_contract`.
- **`backend/app/simulation/semantic_program/grounding_gate.py`** — bổ sung `_extract_declared_vertex_universe` xây dựng universe điểm 100% từ structured contract data (không đọc `problem_text`), kiểm tra nghiêm ngặt `LAYOUT_DERIVED`.
- **`backend/app/simulation/semantic_program/structured_relations.py`** — cập nhật `diem_hop_dong` nhận diện điểm từ `contract.solid_topology` (`base_cycle` + `top_cycle`).
- **`backend/app/main.py`** & **`backend/cache_identity.lock.json`** — bump `CACHE_VERSION = "100"`, relock danh tính cache.
- **`backend/tests/geometry/test_prism_primitive_compiler.py`** — bộ 25 unit tests kiểm chứng toàn diện vertical slice lăng trụ đứng đáy tam giác vuông: 8 ca benchmark P01–P05 / N01–N03, 10 bài test tô-pô đa tạp, bất biến provenance, hoán vị nhãn, phân số chính xác Fraction, và parity với kim tự tháp lịch sử.

### Scene3D occlusion, edge identity & formation repair (2026-09-28)

Wave `CROSS_FAMILY_HIDDEN_LINE_OCCLUSION_ORACLE_AND_FORMATION_REPAIR` — trạng thái `VERIFICATION_NOT_CLEAN`. Quyết định kiến trúc: `docs/architecture/OCCLUSION_AND_SCENE_IDENTITY_AMENDMENT.md`. `R` = `docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair`.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Canonical solid-edge ownership + stable machine edge ID | `backend/app/simulation/semantic_program/scene3d.py` (`_canonical_edge_id`, `_attach_topology`) | Edge ID từ endpoint entity IDs (`A_prime`), không từ `display_label`; một logical edge một owner. **Authority: backend** | `build_scene3d` → `scene3d-model.ts` / `scene3d-view.tsx` | `pytest tests/geometry/test_scene3d.py -q` |
| Surface roles + occlusion policy | `backend/app/simulation/semantic_program/scene3d.py` (`surface_role`, `occludes_edges`, `boundary_edge_ids`) | Chỉ `SOLID_FACE` che; `BASE_REGION`/`SECTION_REGION`/`CUTTING_PLANE`/`AUXILIARY_SURFACE` không che. **Authority: backend** | `_attach_topology` → `scene3d-edge-visibility.ts` | `pytest tests/geometry/test_scene3d.py -q` |
| Typed formation semantics | `backend/app/simulation/semantic_program/scene3d.py` (`_build_formation`, `geometry_progress`) | Kind `GEOMETRY_CONSTRUCTION`/`MEASUREMENT`/`EXPLANATION`/`FINAL_RESULT` phát tại producer; frontend không suy từ learner text | `build_scene3d` → `scene3d-view.tsx` | `pytest tests/geometry/test_scene3d.py -q` |
| Section endpoint provenance | `backend/app/simulation/geometry/section.py` (`_vertex_source`, `SectionVertexSource`) | Endpoint `SOLID_VERTEX` / `SOLID_EDGE_INTERSECTION` → section edge ID bền. **Authority: kernel** | `cross_section` → `scene3d.py` | `pytest tests/geometry/test_section.py -q` |
| Adaptive world-space classifier | `frontend/src/simulations/domains/geometry/scene3d-edge-visibility.ts` (`canonicalEdgesOf`, `classifySolidEdgeVisibility`) | Ray/triangle world-space, lưới 16 ô + refine tới ≤0,5 px vật lý; phát span `VISIBLE`/`HIDDEN`/`MIXED`. **Authority: product visibility** | scene → `scene3d-view.tsx` (`updateCanonicalEdgeVisibility`, `canonicalEdgeMaterial`) | `npx vitest run src/simulations/domains/geometry/` |
| Fault gates (ID swap, small occluder, mixed dash, highlight dash, surface policy, 120 immutable frames, duplicate owner) | `frontend/src/simulations/domains/geometry/scene3d-occlusion-gates.test.ts` | Tiêm lỗi cho classifier/renderer | — | `npx vitest run src/simulations/domains/geometry/scene3d-occlusion-gates.test.ts` |
| Independent perspective oracle + ray/triangle reference | `backend/scripts/scene3d_occlusion_oracle.py` | Stdlib-only, **không import** product; clip interval projected + depth perspective-correct (clip `w`); reference thứ hai bằng camera ray/triangle. **Authority: evidence** | → `measure_scene3d_occlusion.py` | `pytest tests/geometry/test_scene3d_occlusion_oracle.py -q` |
| Product ↔ oracle join | `backend/scripts/measure_scene3d_occlusion.py` | So exact ID set + span; drift ghi proposed result vào diagnostics và fail closed, **không** refreeze expectations | browser JSON + oracle → `R/results/OCCLUSION_MEASUREMENT.json` | `pytest tests/geometry/test_scene3d_occlusion_oracle.py -q` |
| Browser / performance gate | `frontend/scripts/compiler-scene-suite.mjs` (hook `__geo3d_occlusion_performance`) | Sáu family, semantic/causal/formation/dash/owner + mobile `immutable_120_frames` | `dist/` → `R/results/BROWSER_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Contact sheet + crops | `backend/scripts/build_scene3d_visual_evidence.py` | Dựng contact sheet/crop từ PNG authoritative | screenshots → `R/contact-sheet.png`, `R/crops/` | chạy với `--run-dir` `--browser` |
| Frozen human visibility fixture | `docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/inputs/human_expected_visibility.json` | Kỳ vọng người duyệt; product/oracle không được tự sửa | commit `80766b90` → `measure_scene3d_occlusion.py` | `pytest tests/geometry/test_human_expected_visibility.py -q` |
| Worktree recovery inventory | `docs/evaluation/geometry/worktree-recovery/WORKTREE_RECOVERY_INVENTORY.json` (+ `recovered/`) | Phân loại SHA-256 mọi file untracked của 5 worktree tạm trước khi gỡ. Producer: phiên wave, **không có script commit** | commit `09934eb7` → `EVIDENCE_INDEX.md` | đọc `summary` (required/unknown/unique-commit risk = 0) |
| Correction/evidence run | `docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/` | `REPORT.md` · `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `results/VERIFICATION_SUMMARY.json`; bất biến, `LEGACY_LONG_RUN_ID` | commit `09934eb7` → `EVIDENCE_INDEX.md` | `python scripts/audit_docs_information_architecture.py` |

### Verification cleanup after occlusion repair — w09 (2026-09-28)

Run `docs/evaluation/geometry/runs/w09-verify-cleanup/`. Mỗi mục trả lời một bản ghi trong `diagnostics/VERIFICATION_FAILURE_INVENTORY.json`.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Timeline details qua biên vận chuyển | `backend/app/simulation/semantic_program/simulation_state.py` (`_json_an_toan`) | Giá trị hình học trong trace (`Plane3`, `Circle3`, `Ellipse3`…) ra envelope dưới khuôn của `_than_hinh_hoc`; kiểu lạ ném `TransportTypeError`. Từ 50a31e0b `details` đi tới `scene3d.events` ⇒ thiếu bước này là HTTP 500 ở `main.py` | `build_timeline` → `scene3d.build_scene_events` | `pytest tests/geometry/test_scene3d.py -q` |
| Khoá camera chuẩn hoá của classifier | `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (`updateCanonicalEdgeVisibility`, hàm `khoa`) | 10 chữ số có nghĩa, ±0/nhiễu < 1e-12 → 0: nhiễu ULP của damping không còn tính lại mỗi frame; dịch chuyển > 0,5 px vẫn tính lại | camera → edge spans | `npx vitest run src/simulations/domains/geometry/scene3d-occlusion-gates.test.ts` |
| Cổng settle + cửa sổ 120 frame | `frontend/scripts/compiler-scene-replay-lib.mjs` (`cameraMotion`, `settleCamera`, `assessImmutableWindow`, `CAMERA_SETTLE_TOLERANCE`) | Chỉ chụp camera / mở cửa sổ bất biến sau khi camera đứng yên trong ngưỡng 1e-9 tương đối; không hội tụ ⇒ `SETTLING_TIMEOUT` kèm chẩn đoán | `compiler-scene-suite.mjs` (`settleOrRecord`) | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Danh tính camera đóng băng | `backend/scripts/measure_scene3d_occlusion.py` (`canonical_camera`, `canonical_camera_sha256`, `load_camera_preimages`, `camera_identity`, `--camera-preimages`) | Hash thô khớp ⇒ `EXACT`; không khớp ⇒ preimage đã xác minh sha256 + tương đương phép chiếu ≤ 0,5 px ⇒ `CANONICAL_EQUIVALENT`. Registry giữ nguyên từng byte | preimages + browser → `OCCLUSION_MEASUREMENT.json` | `pytest tests/geometry/test_human_expected_visibility.py -q` |
| Preimage camera đã đăng ký | `docs/evaluation/geometry/runs/w09-verify-cleanup/inputs/REGISTERED_CAMERA_PREIMAGES.json` | Chuỗi snapshot có sha256 = đúng hash trong registry 80766b90, khôi phục bằng replay trình duyệt; buộc vào sha256 của registry | → `load_camera_preimages` | `pytest tests/geometry/test_human_expected_visibility.py -q` |
| Interpreter của T3 | `frontend/scripts/full-gate.mjs` (`repoRootOf`, `resolvePython`, `PythonEnvError`, `runGate`) | Root qua `fileURLToPath` (đường dẫn có dấu cách); `--python`/`ALGO_SIM_PYTHON` → venv đang kích hoạt → venv của cây → venv của worktree chính (git common dir) → lỗi có cấu trúc, không rơi về `python` trên PATH; lỗi spawn được in ra | → năm cổng con T3 | `node --test frontend/scripts/full-gate.node-test.mjs` |
| Test của interpreter T3 | `frontend/scripts/full-gate.node-test.mjs` | Đường dẫn có dấu cách · interpreter tường minh / thiếu / sai / lệch phiên bản · worktree không venv · truyền exit code và lỗi spawn | — | `node --test frontend/scripts/full-gate.node-test.mjs` |
| Cửa sổ bất biến bắt đầu từ bộ đếm 0 | `frontend/scripts/compiler-scene-suite.mjs` (lệnh reset) | Trang chỉ công bố lại `__geo3d_occlusion_performance` ở frame kế tiếp ⇒ xoá bản công bố cùng task với reset, poll không đọc được cửa sổ cũ | → `assessImmutableWindow` | chạy suite; `immutable_window.frames` ≥ 120 thật |
| Băm theo nội dung blob | `backend/scripts/measure_scene3d_occlusion.py` (`load_camera_preimages`), `backend/scripts/generate_generic_tier_a_fixtures.py` (`_sha`) | CRLF→LF trước khi băm: worktree `core.autocrlf` checkout ra CRLF, hash đã ghi là LF | — | `pytest tests/geometry/test_human_expected_visibility.py tests/geometry/test_generic_tier_a_fixture_generator.py -q` |
| Precheck chạy được ở detached HEAD | `backend/scripts/diagnose_analyze_failure_cluster.py`, `backend/scripts/run_preregistered_failure_reproduction.py` (`branch_ok`) | Detached HEAD không in tên nhánh; quan hệ tổ tiên của HEAD là bằng chứng | — | `pytest tests/geometry/test_branch_independent_harness.py -q` |

### Human visual review + pedagogical playback — w10 (2026-09-29)

Run `docs/evaluation/geometry/runs/w10-pedagogical-playback/`. Trả lời review người của w09 (`FAIL_REQUIRES_PEDAGOGICAL_VISUAL_REPAIR`). Mọi giải pháp đọc topology/ngữ nghĩa cảnh — không rẽ nhánh theo tên họ bài, case ID, đề hay tên đỉnh.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Máy trạng thái playback | `frontend/src/simulations/domains/geometry/scene3d-playback.tsx` (`moiNhat`, `datTrangThai`, `xemLai`) | Nhịp phát đọc bản MỚI NHẤT qua ref (chế độ điều khiển ngoài từng kẹt ở bước 1); dừng ngay ở bước cuối; nút "Xem lại" đưa bước về 0, bỏ chọn rồi phát. Không bao giờ tự đặt `selected_id` | player → `InteractionState` | `npx vitest run src/simulations/domains/geometry/scene3d-playback.test.tsx` |
| Góc nhìn sư phạm | `frontend/src/simulations/domains/geometry/scene3d-camera.ts` (`danhGiaGocNhin`, `doLuoiGocNhin`, `datNguong`, `NGUONG_GOC_NHIN`, `chonHuongNhin`, `khungNhinSuPham`) | Hướng Z-up chọn trên lưới phương vị 10° × góc ngẩng 15–40° theo diện tích bao chiếu, độ sâu, khoảng đỉnh↔đỉnh, đỉnh↔cạnh (bỏ điểm nằm trên cạnh trong 3D), độ nghiêng mặt. Ngưỡng: khoảng hở ≥ ½ khối lập phương tham chiếu ở hướng cũ; diện tích/độ sâu ≥ 60%/50% cực đại của CHÍNH cảnh; mặt ≥ 6° so với tia nhìn. Khoảng cách vừa khít theo HÌNH CHIẾU + căn giữa. Cảnh không cạnh ⇒ khung cũ | `cauTrucGocNhin` → `scene3d-view.tsx` (`vuaKhungRef`) | `npx vitest run src/simulations/domains/geometry/scene3d-camera.test.ts` |
| Cấu trúc cảnh cho góc nhìn | `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`cauTrucGocNhin`) | Đỉnh (khử trùng) · cạnh · mặt từ `faces` của khối và đa giác; điểm lẻ vào như đỉnh không cạnh. Không suy hình học | scene → `chonHuongNhin`, `planOrbit` | `scene3d-camera.test.ts` |
| Đặt khung nhìn huỷ đà xoay | `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (`datKhungNhin`) | Một `update()` với damping tắt tiêu hết đà của cú kéo trước, rồi mới đặt pose ⇒ "Xem lại toàn hình" về đúng khung trung tính | `vuaKhungRef` | `scene3d-hidden-lines.test.tsx` |
| Nét cạnh đọc được | `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (`MAU.canh`, `canonicalEdgeMaterial`, `lopChieuSau`) | Mực cạnh riêng (≥ 7:1), tách khỏi màu mặt tô; cả hai lớp tắt `depthTest` (phân loại CPU là thẩm quyền: khuất từng mất hết điểm ảnh, thấy từng nhạt vì MSAA); nét ở hàng đợi trong suốt để vẽ SAU mặt tô; lớp chiều sâu lùi bằng `polygonOffset` | classifier → owner cạnh | `scene3d-hidden-lines.test.tsx` |
| Một cạnh một nét | `backend/app/simulation/semantic_program/scene3d.py` (`_attach_topology`, nhánh `segment3`) + `scene3d-view.tsx` (`doanNhuongCanh`) | Đoạn trùng cạnh khối (theo TÊN đầu mút) mang `boundary_edge_ids`; khi khối có mặt cùng vị trí trình bày thì đoạn chỉ còn vùng bấm (+ dấu góc vuông) | backend → renderer | `pytest tests/geometry/test_scene3d_learner_surface.py -q` |
| Mặt thiết diện tô ở bước khép | `backend/app/simulation/semantic_program/scene3d.py` (`_build_formation`, `fill_visible`) + `scene3d-view.tsx` (nhánh `polygon`) | Nối cạnh cuối chỉ khép viền; bước hoàn tất mới tô ⇒ bước ấy đổi thứ học sinh thấy | formation → renderer | `test_scene3d_learner_surface.py` + `scene3d-hidden-lines.test.tsx` |
| Causal phân tầng | `frontend/src/simulations/domains/geometry/interaction-state.ts` (`tangNhanManh`, `TangNhanManh`) + `scene3d-view.tsx` (`MAU_TANG`, `lamDiu`) + `global.css` (`.la-diu`) | Chỉ khi người dùng chọn: đích > trung gian > dữ kiện (vật tự do); ngoài chuỗi làm dịu (sống qua lần dựng lại cạnh khi xoay); nét đứt giữ nguyên; đóng ô soi / "Xem lại toàn hình" ⇒ trung tính | selection → renderer, nhãn, số đo | `interaction-state.test.ts` + `scene3d-hidden-lines.test.tsx` |
| Ô soi khổ hẹp | `frontend/src/styles/global.css` (`@media (max-width: 48rem)` `.geo3d-soi`) | Chảy DƯỚI sân khấu (`position: static`) — neo đáy từng che dòng đáp số và nút "Xem lại" | — | `npx vitest run src/components/ux-shell.test.tsx` |
| Nút nổi khổ hẹp | `frontend/src/styles/global.css` (`@media (max-width: 48rem)` `.geo3d-san` flex cột, `.geo3d-noi` `position: static; order: -1`) | Hai nút "Tách khối" / "Xem lại toàn hình" vào dòng chảy PHÍA TRÊN khung — ở 390×844 đỉnh cao nhất của hình từng nằm dưới nút. Camera không cần biết giao diện | — | `npx vitest run src/components/ux-shell.test.tsx` |
| Cây không lặp bí danh đáp số | `frontend/src/simulations/domains/geometry/interaction-state.ts` (`semanticTree`) + `scene3d-model.ts` (`SceneObject.alias_of`) | Chỉ bí danh KHÔNG hiện (`alias_of` + `render: "non_visual"`, tức bí danh đáp số) không thành dòng riêng — nó cùng nhãn với nguồn. Bí danh VẪN HIỆN (AD := AB ở hình lập phương) giữ dòng | scene → cây thành phần | `npx vitest run src/simulations/domains/geometry/interaction-state.test.ts` |
| Kết luận của bí danh mang phụ thuộc của nguồn | `backend/app/simulation/semantic_program/scene3d.py` (`_ke_lai`) | Sự kiện kết luận trỏ về nguồn thì mang `depends` của sự kiện đo nguồn — không tự phụ thuộc, không hai bộ phụ thuộc cho một vật | events → formation/causal | `pytest tests/geometry/test_scene3d_learner_surface.py -q` |
| Bộ quan sát cây theo nhãn | `frontend/scripts/compiler-scene-replay-lib.mjs` (`isHiddenAlias`, `aliasTreeRowCheck`, `assessFormationSnapshots`) + `compiler-scene-suite.mjs` (`observeTree`) | Bí danh không hiện: số dòng mang nhãn nó = số vật khác cùng nhãn; formation bỏ nó khỏi tập quan sát. Suite chọn causal qua `alias_of` về nguồn | → `BROWSER_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Bấm/kéo không mù | `frontend/scripts/compiler-scene-suite.mjs` (`trustedClick`, `trustedOrbit`, `canvas_boxes`) | Kiểm `elementFromPoint` là đích trước khi bấm/kéo; CHỈ cuộn khi đích bị che/ngoài khung, và cuộn vào GIỮA (không `nearest` — thanh nav dính che mép trên); cuộn mọi lúc làm phép so canvas causal mất nghĩa. Bị che ⇒ báo không bấm được / `ORBIT_START_NOT_ON_CANVAS`. Suite ghi hộp canvas NGAY lúc chụp từng trạng thái | dùng chung suite + runner playback | chạy runner playback mobile `--lap-orbit 5` |
| «Vì sao» đã chứng nhận của cạnh thiết diện (W4) | `backend/app/simulation/semantic_program/scene3d.py` (`_ly_do_canh_thiet_dien`, gọi trong `_ke_lai`); `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`geometryJustificationsAt`, `SceneEvent.justification_text`); `scene3d-playback.tsx` (dòng «Vì sao», phím ←/→/Home/End) | Cạnh XY của chính mặt cùng phương với giao tuyến (tích có hướng hữu tỉ = 0) và X ngoài mặt phẳng cắt ⇒ `justification_text` + `details.justification` (`verified_exact`); không kiểm được ⇒ không có lời nào; frontend chỉ hiện, không suy. `CACHE_VERSION` 131 | events → playback | `pytest tests/geometry/test_section_edge_justification.py tests/test_cache_section_justification_invalidation.py -q`; `npx vitest run src/simulations/domains/geometry/scene3d-step-justification.test.tsx` |
| Bề mặt học sinh (tên, vai, kết luận) | `backend/app/simulation/semantic_program/display_names.py` (`_phan_loai_khoi`, `_DANH_TU_KHOI`, `_VAI_DAI_LUONG`), `scene3d.py` (`_danh_dau_bi_danh`, `_ke_lai`), `simulation_state.py` (`_hinh`) | Khối gọi theo loại suy từ topology (chóp/lăng trụ/hộp chữ nhật/lập phương), fail-closed khi lạ; bí danh đáp số là MỘT kết luận; lời kể có cấu trúc | trace → scene | `pytest tests/geometry/test_scene3d_learner_surface.py tests/geometry/test_display_names.py -q` |
| Runner playback người học | `frontend/scripts/scene3d-playback-check.mjs` (`runPlaybackCheck`, `orbitLap`) | Mở bài, bấm Phát MỘT lần, ghi trạng thái theo thời gian; chụp filmstrip + `neutral_final`/`rotated_neutral`/`causal_selected`/`neutral_restored`; số đo góc nhìn từ camera thật; `--lap-orbit N` lặp orbit có chuyển trạng thái + lý do timeout | `dist/` → `PLAYBACK_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Lối đọc đáp số + panel bước trong trình duyệt (regular-square-pyramid-w01, ROADMAP §0.1) | `frontend/scripts/compiler-scene-replay-lib.mjs` (`assessQuantityPicker`, `assessStepsPanel`; `assessGeometrySteps`/`assessPlayback` nhận lời giải thu gọn ⇒ không card Kết quả; `evaluateEvidenceGates` phán đáp số ở lời giải MỞ + `RESULT_CARD_SHOWN_COLLAPSED` + mã của hai cổng mới; `validateSuiteManifest` = BẢY kịch bản, thêm `regular_square_pyramid`) + `compiler-scene-suite.mjs` (`stepsPanelState`, `setStepsPanelOpen`, `quantityDrawer`, `closeQuantityDrawer`, `selectViaPicker`, `deselect`, `scrollOffsets` — mỗi ảnh ghi vị trí cuộn trang, §0.1-9; formation đi với panel MỞ, nhãn bước đọc ở panel thay dải "Đang dựng" đã gỡ; nhảy bước từ panel khi đang phát + đóng panel không reset; đích causal và đáp số chọn qua ngăn «Đại lượng») + `scene3d-playback-check.mjs` (đích causal qua ngăn; mẫu ghi `collapsed`) + `generic-tier-a-scenarios.json` (kịch bản `regular_square_pyramid`) + `backend/scripts/generate_generic_tier_a_fixtures.py` (năm fixture `regular_square_pyramid_*` từ builder `test_regular_square_pyramid.chop_deu`) + `backend/scripts/build_scene3d_visual_evidence.py` (`FAMILY_ORDER` bảy họ; ô `quantity_picker`, `steps_panel_open`/`_closed`; `TEN_TU_CHOI_THEO_HO` — chú thích từ chối riêng của họ) + `scene3d-playback-check.mjs` (`FAMILIES` bảy họ) | Card Kết quả vắng khi thu gọn; ngăn liệt kê đúng ba nhóm oracle và mang đáp số; panel đồng bộ mọi bước tiến/lùi, nhảy bước dừng phát, đóng không reset | `dist/` → `BROWSER_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Phán quyết playback + orbit hoạch định | `frontend/scripts/compiler-scene-replay-lib.mjs` (`assessPlayback`, `planOrbit`, `hasDepth`, `ORBIT_OFFSETS_DEG`) | `final_result_shown_once` theo đáp số + bí danh (không so giá trị); orbit chọn trước: có chiều sâu + đổi tập khuất dự đoán — dùng bộ đo góc nhìn của CHÍNH sản phẩm (import `.ts`) | → suite, runner playback | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Orbit suite theo điều kiện | `frontend/scripts/compiler-scene-suite.mjs` (khối orbit, `trustedClick`) | Cử chỉ hoạch định đi trước, ba cú kéo cũ làm dự phòng; mỗi lượt ghi `started_ms`/`ended_ms`/`state`/`reason`; `trustedClick` cuộn tới phần tử trước khi bấm | → `BROWSER_EVIDENCE.json` | chạy suite |
| Đổi camera có KHAI BÁO | `backend/scripts/measure_scene3d_occlusion.py` (`scene_sha256`, `geometry_signature`, `transfer_expectation`, `--declared-camera-change`, `--registered-fixture-root`) | Camera mặc định nay được CHỌN nên camera đã duyệt không còn; registry giữ nguyên byte. Kỳ vọng người chỉ được chuyển khi cảnh đăng ký đúng là cảnh đã duyệt, hình học không đổi, và oracle tái tạo đúng tập đã duyệt ở CẢ camera đăng ký lẫn camera mới ⇒ `DECLARED_CAMERA_CHANGE`; không khai ⇒ vẫn fail-closed | browser + registry + preimages → `OCCLUSION_MEASUREMENT.json` | `pytest tests/geometry/test_human_expected_visibility.py -q` |
| Crop trọn cạnh + contact sheet | `backend/scripts/build_scene3d_visual_evidence.py` (`crop_box`, `edge_records`, `stage_box`, `image_scale`, `to_image_px`, `build`) | Crop chứa HAI đầu mút (chiếu bằng oracle từ camera đã ghi), metadata: family · viewport · state · edge ID máy · nhãn · kỳ vọng/quan sát/oracle · đồng thuận · số owner · chữ ký nét đứt → `images/crops/CROPS_INDEX.json`; sheet chính cắt đúng sân khấu (hộp canvas lúc chụp + dải số đo), formation + filmstrip ở phụ lục. Tỉ lệ ẢNH = bề rộng ảnh / bề rộng khung CSS — dpr renderer (1) khác tỉ lệ ảnh mobile (2). Thay crop 128 px quanh một điểm chứng của w09 | browser + measurement + fixtures → `images/` | `pytest tests/geometry/test_scene3d_visual_evidence.py -q` |
| Test chịu được đường dẫn có dấu cách | `frontend/src/test-tiers.test.ts` (guard) + 12 file test | `fileURLToPath`/`URL` thay `URL.pathname.replace(...)` (giữ `%20`); guard cấm mẫu cũ. Đóng `ISSUE-OPS-FRONTEND-TESTS-SPACE-PATH` | — | `npx vitest run src/test-tiers.test.ts` |

### Pedagogical formula + visual polish — w11 (2026-09-29)

Run `docs/evaluation/geometry/runs/w11-pedagogical-polish/`. Trả lời review người của w10 (`FAIL_REQUIRES_TARGETED_PEDAGOGICAL_REPAIR`). Không rẽ nhánh theo tên họ bài, case ID, đề hay tên đỉnh.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Độ dài đề cho trong chương trình compiler | `backend/app/simulation/geometry_compiler/compiler.py` (`_khai_do_dai_de_cho`, dùng ở `bien_dich`, `_bien_dich_prism`) | Hai họ đáy tam giác vuông khai AB, AC, SA/AD thành đại lượng GIVEN; nhãn xuất xứ + nguồn CHÉP từ FactGraph (compiler không tự gán `GIVEN`). Thiếu nó thì `_provenance` không nối được chiều cao vào thể tích | FactGraph → SemanticProgram | `pytest tests/geometry/test_formula_provenance_closure.py -q` |
| Grounding độ dài theo bất biến | `backend/app/simulation/semantic_program/grounding_gate.py` (`_do_dai_bat_bien`) | `XY_length` khớp một bất biến độ dài của hợp đồng (cùng đoạn, cùng giá trị, cùng mục) là có căn cứ — analyze có thể bỏ sót mục độ dài trong khi server đã neo `SA = 5` từ câu đề. Chiều rejected → served | contract → grounding | `pytest tests/semantic_program/test_grounding_gate.py -q` |
| Công thức thể tích + tham chiếu nhất quán | `backend/app/simulation/semantic_program/scene3d.py` (`_attach_formulas`) | `references` = đúng các vật chữ công thức nhắc tới, theo thứ tự chữ (thể tích: [đáy, chiều cao]); hai ứng viên chiều cao ⇒ không in công thức | scene → thẻ công thức, "Dựa trên" | `test_formula_provenance_closure.py` |
| Vết provenance công thức | `backend/scripts/trace_formula_provenance.py` | canonical input → RequestContract → FactGraph → SemanticProgram → Scene3D → thẻ/"Dựa trên", 0 lượt gọi model; ghi `git_head` + mã sản phẩm sạch/bẩn | → `diagnostics/FORMULA_PROVENANCE_TRACE_*.json` | chạy script |
| "Dựa trên" của bước đo | `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`numericalBasis`) + `scene3d-solution.tsx` (dòng "Dựa trên:" khi lời giải mở; dải dưới thanh bước ở `scene3d-playback.tsx` ĐÃ GỠ ở regular-square-pyramid-w01) | Nguồn SỐ trực tiếp theo thứ tự công thức, không kèm khối (ngữ cảnh); bước không có nguồn số giữ phụ thuộc trace. Ô "Chi tiết" giữ `directDependencies` (phụ thuộc máy) | scene → dòng dưới thanh bước | `npx vitest run src/simulations/domains/geometry/scene3d-playback.test.tsx` |
| Causal bốn tầng | `interaction-state.ts` (`tangNhanManh`, `TangNhanManh` = `dich`/`du_kien_so`/`trung_gian`/`boi_canh`) + `scene3d-roles.ts` (`MAU_VAI_TRO`, W12) + `scene3d-view.tsx` (`MAU_TANG`, `MAU_NEN_BOI_CANH`, `__geo3d_causal_tiers`) + `scene3d-solution.tsx` (`lopDongLoiGiai`) + `tokens.css` (`--geo3d-vai-tro-*`) | Chuỗi số đi theo cạnh `numerical` backend gõ loại. Mỗi màu MỘT nghĩa trên khung lẫn bảng (W12): đích xanh · dữ kiện số cam đậm · trung gian cam nhạt · ngữ cảnh cấu trúc trung tính (cạnh khối giữ mực; thiết diện, đường, mặt phẳng, điểm dựng bỏ màu kiểu sang nét xám `boi_canh` qua `net` trong `buildObject3D`; nền xám nhạt) · ngoài chuỗi làm dịu; vật vừa dựng khi phát cũng xanh "đang xét"; điểm đề cho trung tính | selection → renderer, bảng lời giải | `interaction-state.test.ts` + `scene3d-hidden-lines.test.tsx` + `scene3d-roles.test.ts` + `scene3d-causal-colors.test.tsx` |
| Chấm đỉnh theo px | `frontend/src/simulations/domains/geometry/pick-target.ts` (`DAU_DINH_PX`, `KHUNG_HEP_PX`, `DICH_DIEM_HEP_PX`, `coDauDinhPx`, `banKinhBamPx`, `donViMoiPx`) + `scene3d-view.tsx` (`datCoDauDinh`, `__geo3d_vertex_markers`) | Token MỘT nguồn cho mọi họ: 6 / 7,5 (khung < 768 px) / 9 (đang chọn) px CSS đường kính; vùng bấm 12 / 16 px bán kính; áp mỗi khung theo độ sâu camera, không phụ thuộc DPR. Lưới giữ bán kính gốc 0,09 | render loop | `pick-target.test.ts` + `scene3d-hidden-lines.test.tsx` |
| Đường phụ nhẹ | `scene3d-view.tsx` (`HE_SO_DUONG_PHU`, nhánh `render === "line"`) | Đường vô hạn không được nhấn: độ mờ ×0,45; rõ ở bước dựng nó (formation) hoặc khi được chọn | formation/selection → renderer | `scene3d-hidden-lines.test.tsx` |
| Vật mới dựng (w11 cam → W12 xanh "đang xét") | `scene3d-view.tsx` (`MAU.highlight` = `MAU_VAI_TRO.moi_dung` `0x2563eb`; w11 là cam `0xea580c`, trước nữa `0xfbbf24`) | W12 (quyết định user): cam chỉ còn nghĩa dữ kiện số, nên vật vừa dựng dùng chung xanh với vật được chọn; bản `0xfbbf24` vàng nhạt từng gần biến mất trên nền sáng | formation → renderer | `scene3d-causal-colors.test.tsx` · `scene3d-hidden-lines.test.tsx` |
| Khung nhìn bỏ vật vô hạn | `scene3d-view.tsx` (`diemKhungNhin`, `__geo3d_camera_target`) | Hỏi cờ `voHan`/`chieuSau` cả ở tổ tiên (đường vô hạn là NHÓM hai nét), bỏ chấm đỉnh; "Xem lại toàn hình" ở bước cuối bài thiết diện từng dời tâm nhìn theo đoạn BD | `vuaKhungRef` | `scene3d-hidden-lines.test.tsx` |
| Khung affine → không gian (exact-dimensions) | `frontend/src/simulations/domains/geometry/scene3d-chart.ts` (`maTranKhung`, `maTranKhung4`, `veKhongGian`) + `Scene3DExplorer.tsx` (ánh xạ MỘT lần khi nhận cảnh) + `scene3d-view.tsx` (`tRef`; ảnh chụp camera model = xoay hiển thị · T, tâm chấm đỉnh trả về toạ độ khung) + `scene3d-model.ts` (`Scene3D.chart_metric`; `hopLeChartMetric` = thẩm quyền DUY NHẤT về hợp lệ: 3×3, phân số hữu hạn, đối xứng, Cholesky dương — cổng của `hopLeScene3D`) | Cảnh có `chart_metric` (G ≠ I, backend `geometry/metric.py`): T = Cholesky (Tᵀ·T = G), điểm/phương ↦ T·p, pháp tuyến ↦ T⁻ᵀ·n, chuỗi phân số làm tròn 1e-9 ở BIÊN HIỂN THỊ; cảnh không metric trả CHÍNH nó. G không hợp lệ ⇒ `maTranKhung` ném `ChartMetricError` và shell không dựng xưởng 3D (store mù domain không kiểm). Không phép tính/đáp số nào đọc toạ độ thế giới | cảnh → renderer, bộ đo | `scene3d-chart.test.ts` |
| Hộp bao dự phòng sau toàn cảnh | `scene3d-view.tsx` (`diemVuaKhung`) | Điểm khung nhìn = hình đang dựng + toàn cảnh (đã xoay hiển thị); hộp bao đầy đủ chỉ khi KHÔNG còn điểm hữu hạn nào (cảnh chỉ mặt phẳng/đường). Trước regular-triangular-pyramid-w01 hộp bao xét ở bước 0 (chỉ có điểm), hai góc nở theo vùng bấm lọt vào ⇒ hình lệch 65–100 px, tâm quỹ đạo lệch, chóp tam giác đều văng khỏi khung sau cú xoay W4 | `vuaKhungRef` | `scene3d-hidden-lines.test.tsx` |
| Chính sách chụp ảnh tại nguồn (exact-dimensions) | `frontend/scripts/capture-policy.mjs` (`datChinhSach`, `canChup`, `demAnh`, `tomTatAnh`, `ORACLE`, `phanLoaiLoi`) + `compiler-scene-suite.capture` / `captureElement` (hỏi chính sách TRƯỚC khi chụp; `null` = không chụp; `oracle: false` cho ảnh playback trùng tên oracle) + `browser-runner.mjs` (`WS_OPEN_TIMEOUT` 20 s, `CDP_TIMEOUT` 90 s) + `backend/scripts/build_scene3d_visual_evidence.py` (chế độ tối thiểu: chỉ crop oracle, không sheet/phim) + `prune_evidence_images.py` (`ho_that_bai`: lỗi môi trường không giữ cả họ) | Mặc định `toi-thieu`: chỉ ảnh oracle (`neutral_final`, `rotated_neutral` — crop cạnh khuất), ảnh khớp `--review-set`, ảnh lỗi; `day-du` để tìm lỗi tiến trình dựng. Phép kiểm điểm ảnh đọc khung trong bộ nhớ nên KHÔNG đổi. Ba lớp lỗi: ENVIRONMENT / HARNESS / PRODUCT_ASSERTION; bộ đếm lượt gọi · ảnh tạo · bỏ qua ghi ở `capture_policy` của mỗi JSON bằng chứng | mọi bộ đo trình duyệt | `node --test frontend/scripts/capture-policy.node-test.mjs` · `pytest tests/test_prune_evidence_images.py` |
| Cổng ảnh xoay không suy biến | `frontend/scripts/compiler-scene-replay-lib.mjs` (`NGUONG_ANH_XOAY`, `cauTrucKhoi`, `baDinhGanThangHang`, `danhGiaAnhXoay`, `danhGiaAnhXoayThuc`, `chieuManHinh`) | Trên ẢNH PHỐI CẢNH: diện tích/độ sâu ≥ 60%/50% cực đại; mặt ≥ 12° theo tia từ mắt; hai cạnh chung đỉnh không sụp và đỉnh không sát cạnh khác (≥ ½ khối lập phương tham chiếu); đỉnh trong khung, không dưới lớp phủ | → suite, runner playback | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Đo hình ở thế giới cho cảnh khung (exact-dimensions) | `compiler-scene-replay-lib.mjs` (`veTheGioi`, `cameraTheGioi`, `diemTheGioi`; `cameraSauCuChi` nghịch đảo M đầy đủ) + `scene3d-playback-check.mjs` (`chatLuongGocNhin`, `orbitLap`) + `doCoDauDinh` | Snapshot phát view × model kèm `model_matrix_column_major` (xoay hiển thị · bản đồ khung T, không trực giao): góc, pháp tuyến, hướng nhìn, bán kính chấm đỉnh đo sau khi đưa khối và camera về thế giới; phép chỉ CHIẾU (occlusion, nhãn, thiết diện) giữ toạ độ khung | → suite, runner playback | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` (ca khung trượt) |
| Cử chỉ xoay hoạch định | `compiler-scene-replay-lib.mjs` (`cameraSauCuChi`, `orbitPlanThuc`, `orbitCandidates`, `ORBIT_OFFSETS_DEG`) + `compiler-scene-suite.mjs` (`trustedZoomOut`, `overlayRects`) | Mô phỏng OrbitControls (xoay quanh Z qua tâm quỹ đạo, lùi 3/6 nấc ×1/0.95), chấm trước bằng cổng; chỉ gửi cử chỉ đạt; ghi sai số ma trận nhìn dự đoán ↔ thật. Nấc con lăn gửi `100 × DPR` (giả lập DPR 2 chia đôi `deltaY`) | → `BROWSER_EVIDENCE.json` | node test + chạy suite |
| Tầng causal + cỡ chấm do bộ đo tự tính | `compiler-scene-replay-lib.mjs` (`expectedCausalTiers`, `LOP_DONG_THEO_TANG`, `doCoDauDinh`, `DAI_SAC_VAI_TRO`, `phanLoaiSac`, `assessCausalCanvasHues`) + suite (`vertexMarkerCheck`, `assessRoleColors`, `roleHueCensus`) | Tầng kỳ vọng tính độc lập từ cảnh; lớp mỗi dòng BẢNG LỜI GIẢI (theo id) phải khớp tầng; màu vạch trái/ô chú giải tính toán = token `--geo3d-vai-tro-*` đọc từ `tokens.css`; đường kính chấm đo qua ma trận camera; KHUNG 3D ở trạng thái causal: điểm ảnh dải cam/xanh (phân loại bằng sắc độ, hàm thuần tiêm vào trang) chỉ được có khi một vật VẼ ĐƯỢC mang tầng ấy, lớp phủ HTML (`.geo3d-noi`, `.geo3d-soi`, `.geo3d-label`) bị bỏ ra vì viền chữ khử răng cưa điểm ảnh con ra cam/xanh — mã `CAUSAL_CANVAS_ROLE_HUE` | → `BROWSER_EVIDENCE.json`, `PLAYBACK_EVIDENCE.json` | node test |
| Bước dựng + lớp lời giải do bộ đo tự tính (W12) | `compiler-scene-replay-lib.mjs` (`expectedGeometryTimeline`, `expectedSolutionRows`, `assessGeometrySteps`, `assessPlayback`) + suite (`solutionState`, `formationEvidence`, `renderedIds`, `pageClip`, `captureElement`) | Oracle đọc snapshot formation, không import sản phẩm: bước mới chỉ ở sự kiện dựng làm đổi hình; mỗi bước quan sát phải đổi vật dựng lên khung (0 khung tĩnh), dòng "Đang dựng" không phải đại lượng/kết luận, bảng lời giải khớp dữ kiện/bước tính/kết quả của khung neo, tua ngược trả đúng khung, "Bước sau" khoá ở bước cuối; đáp số đúng một dòng ở Kết quả; ảnh cắt theo toạ độ TÀI LIỆU (trang đã cuộn) | → `BROWSER_EVIDENCE.json`, `PLAYBACK_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Sheet theo họ | `backend/scripts/build_scene3d_visual_evidence.py` (`family_dir`, `family_sheet`, `page_box`, `overview_index`, `build`) | `images/<họ>/SHEET.png` độ phân giải gốc: 4 trạng thái, bảng lời giải (ảnh phần tử, dùng nguyên), lời từ chối desktop/mobile (W12), rồi mọi BƯỚC DỰNG, nhãn chữ 28 px, dải chú giải màu vai trò W12; `images/overview/INDEX.png` chỉ là mục lục; crop cạnh khuất ở `images/<họ>/hidden-edges/`, chỉ mục ở `results/HIDDEN_EDGE_CROPS.json` | browser + measurement + fixtures → `images/`, `results/` | `pytest tests/geometry/test_scene3d_visual_evidence.py -q` |
| Chữ ký hình bỏ vật không vẽ | `backend/scripts/measure_scene3d_occlusion.py` (`NON_GEOMETRIC_TYPES`, `geometry_signature`) | Vật `quantity` (readout, không vẽ) không phải hình học: thêm AB/AC/SA vào cảnh đã duyệt không được làm `SCENE_GEOMETRY_CHANGED`. Chỉ bỏ kiểu đã biết; kiểu lạ vẫn tính | cảnh → `transfer_expectation` | `pytest tests/geometry/test_human_expected_visibility.py -q` |

### Pedagogical timeline + source grounding — w12 (2026-10-01)

Run `docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/`. Trả lời review người của w11 (`NEEDS_CHANGES`, W11-H1…H5). Dòng thời gian hình học, bảng lời giải và màu vai trò ở frontend đã có mục riêng (`scene3d-model.ts` `geometryTimeline`/`solutionAt`, `scene3d-solution.tsx`, `scene3d-roles.ts`; bất biến #35/#36 ở `ARCHITECTURE_MAP §5`); bảng dưới là chuỗi grounding nguồn ở backend.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| GIVEN phải có bằng chứng trong ĐỀ | `backend/app/simulation/semantic_program/grounding_gate.py` (`ERR_GIVEN_KHONG_CO_TRONG_DE`, `MA_LOI_NGUON`, `_SO_DE`, `_bang_chung_do_dai`, `_xet_do_dai`, `_bac_nguon`; `_NHAN_TRUOC` đã GỠ ở w14 — nhãn đoạn trước số nay do `segment_relation.cac_doan_truoc` đọc (W05: cả chuỗi bằng nhau; trước là `nhan_doan_truoc`), xem mục w14 bên dưới) | Độ dài GIVEN (số nguyên, thập phân `.`/`,`, phân số, căn) phải đọc được ngay sau nhãn đoạn trong `problem_text`, cùng đơn vị; nguyên tử chỉ P1 mới có phải có trong đề; điểm ghim vào lời khai toạ độ có chữ số đề không ghi ⇒ từ chối điểm. Ba mã ổn định `GIVEN_VALUE_NOT_IN_SOURCE` / `SOURCE_SPAN_MISMATCH` / `SOURCE_EVIDENCE_CONFLICT`, `reason_subjects` = đoạn hoặc điểm | contract + đề → grounding → envelope | `pytest tests/geometry/test_source_grounding_closure.py -q` |
| P1 tính lại từ chữ của đề | `backend/app/simulation/semantic_program/literal_extractor.py` (`gia_tri_khong_chung_minh_duoc`, `_co_thap_phan_phay`) | MỘT hàm, dùng chung bởi biên đóng băng hợp đồng, cổng grounding và các hàm dựng bất biến: giá trị chỉ analyze khai mà đề không chứng minh được là "chưa chứng minh"; thập phân phẩy kiểu Việt; so chuỗi dưới NFKC (A₁ = A1) | đề → P1 → mọi consumer | `pytest tests/semantic_program/test_literal_provenance.py -q` |
| Đọc độ dài đoạn không cắt cụt | `backend/app/simulation/semantic_program/segment_relation.py` (`_SO`, `_HET_SO`, `do_dai_trong_de`, `bat_bien_chia_doan`, `_chia_doan`) | Đọc phân số/thập phân/căn mà không cắt trước `.chữ số` hay `√`; lời khai chưa chứng minh KHÔNG dựng được bất biến chia đoạn nhưng vẫn phủ quyết được phép chia trái nó (`CHUA_GIAI`) | đề → bất biến nguồn | `pytest tests/geometry/test_segment_relation_coverage.py -q` |
| Không gửi đi sửa | backend/app/ai/pipeline.py (HISTORICAL_REMOVED in Hybrid cutover) (`KHONG_SUA_NGUON`) | Mã grounding nguồn dừng tuyến: một lượt sửa không thể bịa ra chữ của đề | route → pipeline | `pytest tests/geometry/test_source_grounding_closure.py -q` |
| Lời từ chối nói đúng loại số liệu | `backend/app/learner_messages.py` (`_KY_HIEU_DIEM`, `_doan_hoc_sinh`) | "độ dài AD" / "toạ độ điểm S" / "một số liệu" từ `reason_subjects`; không lộ mã kỹ thuật | envelope → `UnsupportedNotice` | `pytest tests/test_learner_messages.py -q` |
| Cache served → rejected | `backend/app/main.py` (`CACHE_VERSION = "105"`) + `backend/cache_identity.lock.json` | Envelope `ok` cũ có thể chở GIVEN bịa: 104 → 105 (`d17550c3`); vân tay provider không đổi | cache → `/api/analyze` | `cd backend && .venv/Scripts/python.exe scripts/lock_cache_identity.py --verify` |
| Fixture âm "đề thiếu dữ kiện" | `backend/scripts/generate_generic_tier_a_fixtures.py` (`_ungrounded_cases`, `_ungrounded_fixture`) | Mỗi họ: bỏ một câu chứa dữ kiện khỏi đề, transport giả vẫn trả lời khai cũ ⇒ envelope `unsupported` · `GIVEN_VALUE_NOT_IN_SOURCE` qua đúng tuyến sản phẩm, 0 lượt gọi model | generator → suite (âm) | `pytest tests/geometry/test_generic_tier_a_fixture_generator.py -q` |

⚠️ Hai mục cũ ở trên — `scene3d-tokens.ts` (2026-09-12) và `scene3d-wide-line.ts` (2026-09-11) — mô tả module **đã gỡ khỏi kho** (kiểm 2026-09-29: `ls` không thấy); token chấm đỉnh hiện hành ở `pick-target.ts`, nét vẫn 1 px WebGL.

### Phép dò cách viết độ dài của đề (w13) · offline, 0 lượt gọi

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Phép dò cách viết nguồn | `docs/evaluation/geometry/runs/w13-geometry-preregistration/diagnostics/source_grounding_probe.py` | Chạy CHÍNH các bộ đọc của sản phẩm (`segment_relation.do_dai_trong_de`, `grounding_gate._bang_chung_do_dai`, `literal_extractor.extract_literals`) trên 25 cách viết độ dài; không sửa gì, ghi kết quả vào đường dẫn truyền vào (mặc định `SOURCE_GROUNDING_PHRASING_PROBE.json` cạnh nó) và **từ chối ghi đè** kết quả đã có. Nền đỏ của W14 Track C (`standalone_wrong_segment`: *"AB dài 5 cm"* ⇒ khai `AC = 5` lọt) | đề mẫu → bộ đọc sản phẩm → bảng §4 của `docs/architecture/GENERIC_GEOMETRY_FOUNDATION_PREREGISTRATION.md` | `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe ../docs/evaluation/geometry/runs/w13-geometry-preregistration/diagnostics/source_grounding_probe.py <new-output.json>` |

### Generic formation + assumption foundation — w14 (2026-10-02)

Run `docs/evaluation/geometry/runs/w14-generic-formation-assumption/`. Trả lời review người của w12 (W12-H1…H4) theo tiền đăng ký w13. Không rẽ nhánh theo họ bài, tiêu đề, đề hay tên đỉnh — khoá bởi AST guard `test_planner_khong_re_nhanh_theo_ho`.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Bảng mặt tổ hợp (lá) | `backend/app/simulation/semantic_program/solid_faces.py` (`phan_loai_bang_mat`) | MỘT thẩm quyền tổ hợp: mọi cách đọc chóp (đỉnh, đáy) / lăng trụ (đáy, đáy trên, cả hai chiều) của một bảng mặt; không import gì từ `app`. `display_names._phan_loai_khoi` lấy cách đọc đầu + tinh chỉnh chính xác (lập phương / hộp / lăng trụ đứng) — hành vi không đổi | bảng mặt `construct_solid` → `formation.lop_khoi`, `display_names._phan_loai_khoi` | `pytest tests/geometry/test_shape_class_formation.py -q -k solid_faces` |
| Bước bổ sung dựng hình theo lớp hình | `backend/app/simulation/semantic_program/formation.py` (`VAI_TRO`, `TOI_THIEU`, `lop_khoi`, `chan_duong_cao`, `ke_hoach`, `hoan_thien_dung_hinh`, `KetQuaHoanThien`, `gan_vai_tro_dung`) | Chèn đáy/đáy trên còn thiếu, đường cao (chỉ từ `perpendicular_line_plane` của hợp đồng hoặc chân `project_onto`) và cạnh bên thành câu lệnh thật TRƯỚC `construct_solid`, cho chương trình compiler LẪN LLM (S4). Thẩm quyền topology: hợp đồng → quan hệ có kiểu → bảng mặt không mơ hồ; `AMBIGUOUS_TOPOLOGY` / `UNSUPPORTED_TOPOLOGY` / `TOPOLOGY_CONTRACT_MISMATCH` / `PARTIAL_LATE_OBJECT` / `COMPLETION_REJECTED_INVALID_OUTPUT` để nguyên khối; `MALFORMED_TOPOLOGY` ⇒ route từ chối. Không đổi bản gốc, tất định, lũy đẳng; đầu ra qua `model_validate` + `kiem_tinh` | spec → `route.verify_and_compile` + `pipeline._dung_scene3d` (cùng đầu vào ⇒ cùng spec, #31); `gan_vai_tro_dung` ← `simulation_state.build_simulation_state` | `pytest tests/geometry/test_shape_class_formation.py tests/geometry/test_formation_plan_parity.py -q` |
| Từ chối bảng mặt hỏng | `backend/app/simulation/semantic_program/route.py` (`verify_and_compile`: chặng `formation`, `SOLID_TOPOLOGY_MALFORMED`; `SemanticRouteOutcome.program_sha256_original`, `program_sha256_completed`, `formation_statuses`, `source_check`) | Chỉ số ngoài miền / tên lạ / mặt < 3 đỉnh / đỉnh lặp ⇒ từ chối có cấu trúc, không 500 | route → envelope | `pytest tests/geometry/test_shape_class_formation.py -q -k bang_mat_hong` |
| Vai trò dựng hình trong cảnh | `backend/app/simulation/semantic_program/scene3d.py` (`_TRUONG` + `shape_class`, `formation_requirements`; `formation_roles` trên vật và trên bước của `_build_formation`) | `scene3d` chỉ CHỞ vai trò producer gán; hợp theo bước + ba vai trò theo sự kiện (`DECLARE_ENTITIES`, `CONSTRUCT_INTERSECTION`, `CLOSE_SECTION`); bước MEASUREMENT / FINAL_RESULT mang `[]`. Từ vựng khoá đồng bộ với `formation.VAI_TRO` (kể cả harness và builder) | scene → frontend, harness | `pytest tests/geometry/test_shape_class_formation.py -q -k vai_tro` |
| Chính sách nguồn đề | `backend/app/simulation/semantic_program/grounding_gate.py` (`NguonDe`, `ERR_THIEU_DE`, `check_grounding(..., nguon=)`) + `route.verify_and_compile(..., nguon=)` + backend/app/ai/pipeline.py (retired in Hybrid cutover) (`KHONG_SUA_NGUON`) + `backend/app/learner_messages.py` | `problem_text` rỗng ⇒ `SOURCE_TEXT_MISSING` (không gửi đi sửa) trừ khi nơi gọi truyền TƯỜNG MINH `NguonDe.FIXTURE_TIN_CAY` (ghi `source_check = UNCHECKED_TRUSTED_FIXTURE`); không đọc từ HTTP, mô hình hay cấu hình | route → envelope; test cô lập → `backend/tests/nguon_fixture.py` | `pytest tests/geometry/test_assumption_gate.py -q -k "fixture_tin_cay or thieu_de or bypass or NguonDe"` |
| Một từ vựng nối độ dài | `backend/app/simulation/semantic_program/segment_relation.py` (`_NOI_DO_DAI`, `_NHAN_TRUOC_SO`, `cac_doan_truoc` — W05 thay `nhan_doan_truoc`; `_LIEN`, `_CHUOI`, `_cac_doan`: chuỗi bằng nhau `SA = SB = SC = 3` gắn một giá trị cho MỌI đoạn, `MAU_DO_DAI` nuốt cả chuỗi; `_do_dai_doan` dùng lại `_moi_doan_co_do_dai`) + `grounding_gate.py` (`_bang_chung`, `bang_chung_doan`) + `quantity_annotations._do_dai_de_cho` (thành viên chuỗi đúng đoạn của đại lượng) | `=` / `bằng` / `dài` / `có độ dài` cho bộ đọc độ dài và nhãn bằng chứng GIVEN; giá trị phải đứng NGAY sau từ nối (không so khớp mờ). `bang_chung_doan(de, (X, Y), v)` gắn bằng chứng vào ĐÚNG đoạn. Đã gỡ `_DO_DAI_CO` và `_NHAN_TRUOC` (mục w12 ở trên còn nhắc tên cũ) | đề → `do_dai_trong_de`, `_bang_chung_do_dai` | `pytest tests/geometry/test_source_length_reader.py -q` |
| Compiler thôi tự viết dựng hình | `backend/app/simulation/geometry_compiler/compiler.py` (`_bien_dich_rectangular_pyramid`, `_bien_dich_cuboid` chỉ giữ đa giác đáy cho phép đo diện tích; lời kể đỉnh chóp không còn nói "đường cao") · `primitives.py` (gỡ `construct_segment`, `construct_segments_group`) | Đường cao, cạnh bên, đáy trên do bước bổ sung chung sinh | compiler → route | `pytest tests/geometry/test_formation_plan_parity.py -q` |
| Phủ vai trò ba chiều (harness) | `frontend/scripts/compiler-scene-replay-lib.mjs` (`renderedSets`, `assessFormation`, `assessStructuredReferences`; gate `FORMATION_ROLE_COVERAGE`, `STRUCTURED_REFERENCE_NOT_RENDERED`) + `compiler-scene-suite.mjs` (`formationEvidence`) + `generic-tier-a-scenarios.json` (`expected_formation`, `formation_coverage`) | Kỳ vọng ĐỘC LẬP (viết tay từ hợp đồng/gold) ↔ yêu cầu sản phẩm khai ↔ quan sát renderer (lần xuất hiện đầu, theo tập đỉnh); mọi tham chiếu có cấu trúc của bước phải được vẽ hoặc hiện | fixture → trình duyệt → `BROWSER_EVIDENCE.json` | `node --test frontend/scripts/*.node-test.mjs` |
| Filmstrip theo vai trò | `backend/scripts/build_scene3d_visual_evidence.py` (`TEN_VAI_TRO`, `chu_thich_buoc`, `filmstrip`) | `images/<họ>/FILMSTRIP.png`: các bước dựng trái → phải, chú thích tên vai trò tiếng Việt + lời kể; vai trò không có tên ⇒ lỗi, không in token | evidence → người duyệt | `pytest tests/geometry/test_scene3d_visual_evidence.py -q` |
| Chẩn đoán w14 (run) | `docs/evaluation/geometry/runs/w14-generic-formation-assumption/diagnostics/` (`s4_inventory.py`, `assumption_census.py`, `assumption_corpus/build_corpus.py`, `proof_cache_row_w14.py`, `trust_policy_callers.py`, `scene_hash_reconciliation.py`, `section_substeps_compare.py`, `occlusion_transfer_diagnostic.py`, `build_manifest.py`) | Kiểm kê S4, census cổng giả định trên corpus gắn nhãn trước, bằng chứng cache bằng row thật, phân loại nơi gọi chính sách nguồn, so bước thiết diện, phần còn lại của phép chuyển kỳ vọng khuất/hiện, MANIFEST — 0 lượt gọi. Kiểm kê, census, corpus, bằng chứng cache, phân loại nơi gọi và đối soát băm cảnh từ chối ghi đè kết quả đã có; `section_substeps_compare.py`, `occlusion_transfer_diagnostic.py`, `build_manifest.py` ghi lại đầu ra dẫn xuất tất định | → `diagnostics/*.json` | chạy script (lệnh ở docstring) |

### Source-constraint & assumption closure — w15 (2026-10-03)

Run `docs/evaluation/geometry/runs/w15-assumption-closure/`. Thẩm quyền đăng ký (viết TRƯỚC mã): `docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md`. Quyết định người dùng U1–U5: `inputs/W15_SCOPE_DECISIONS.json` của run.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Bộ đọc ràng buộc từ đề | `backend/app/simulation/semantic_program/shape_constraint.py` (`RangBuoc`, `doc_rang_buoc`, `neu_khoi_da_dien`, `phan_chua_doc`, `_TAI`, `_TU_NOI`, `_TU_BI_BO`) | Đọc CÂU ĐỀ theo từ vựng ĐÓNG (vuông góc đường–mặt / đường–đường / `góc … = 90°`, ký hiệu chóp/lăng trụ, kiểu khối/đáy, tam giác/đáy vuông tại–ở–ở đỉnh–đỉnh X, một lăng trụ đứng không tên) → `RangBuoc` do server sở hữu, gắn đúng thực thể. Chỉ XÁC NHẬN: không vào fact graph, không nâng fact mô hình thành GIVEN. `neu_khoi_da_dien` = vị từ phạm vi U3; `phan_chua_doc` = phần dữ kiện chưa bộ đọc nào đọc trọn (span + câu độ dài số `segment_relation.MAU_DO_DAI`) | đề → `assumption_gate`, `route` | `pytest tests/geometry/test_shape_constraint.py -q` |
| Chứng chỉ giả định | `backend/app/simulation/semantic_program/assumption_gate.py` (`kiem_gia_dinh`, `danh_gia_doc_lap`, `KetQuaGiaDinh`, `PROVEN_SAFE`/`DEPENDENT`/`UNDETERMINED`/`NOT_APPLICABLE`, `MA_PHU_THUOC`, `MA_CHUA_CHUNG_MINH`, `MA_NHIEU_DINH_NGHIA`, `NGAN_SACH_CHAY_LAI`, `TOAN_HANG`, `KHUNG_TU_DO`, `kieu_ir_chua_phu`, `bat_bien_tu_de`) | Mọi giá trị SỐ người học thấy (bước `MEASUREMENT` + witness nghĩa vụ): lát cắt theo định nghĩa với tới DUY NHẤT trên trace (U5: literal khai báo bị CHÍNH lệnh dựng ghi đè mà không câu lệnh nào tới và gồm lệnh ấy đọc thì không với tới); C0 = mọi literal là `SOURCE_DATUM` cùng thực thể (khoá ký hiệu `domain_profile.geometry_symbol_key`); C1 = khuôn T1–T6 trên ràng buộc đọc được + đối chiếu chạy lại hiện thực chính tắc (thể tích/diện tích/khoảng cách); phản ví dụ chỉ khi đề đọc trọn. `kieu_ir_chua_phu()` tự kiểm bảng toán hạng phủ đủ `contract.py` | trace + hợp đồng + đề → route, census | `pytest tests/geometry/test_assumption_certificate.py tests/geometry/test_assumption_gate.py -q` |
| Chặng `assumption` của route | `backend/app/simulation/semantic_program/route.py` (`_sau_grounding`: `ghi_gd`; `SemanticRouteOutcome.assumption_status`, `assumption_certificate`, `assumption_enforced`) + backend/app/ai/pipeline.py (retired in Hybrid cutover) (`KHONG_SUA_NGUON` += hai mã) + `backend/app/learner_messages.py` (`_MSG_GIA_DINH_QUYET_DINH`, `_MSG_GIA_DINH_CHUA_CHUNG_MINH`) + `frontend/src/components/SimulationWorkspace.tsx` (`NHAN_GIAI_DOAN.assumption`) | Sau hậu điều kiện, trước biên dịch: chỉ phục vụ `PROVEN_SAFE`/`NOT_APPLICABLE` khi `assumption_enforced` (U3: đề nêu khối đa diện theo từ vựng; U5: nhiều định nghĩa ⇒ mọi vùng). Từ chối `INPUT_NOT_GROUNDED` + `ASSUMPTION_DETERMINES_ANSWER` (nêu đại lượng) / `ASSUMPTION_INVARIANCE_UNPROVEN`; không gửi đi sửa; lỗi bộ đọc ⇒ đóng an toàn | route → envelope → UI | `pytest tests/geometry/test_assumption_gate.py -q` |
| Một mẫu câu độ dài số | `backend/app/simulation/semantic_program/segment_relation.py` (`MAU_DO_DAI`) | Mẫu dùng chung cho `_moi_doan_co_do_dai` và `shape_constraint.phan_chua_doc` (không chép) | đề → hai người đọc | `pytest tests/geometry/test_segment_relation_consistency.py -q` |
| Bảng mặt: tương ứng song ánh | `backend/app/simulation/semantic_program/solid_faces.py` (`phan_loai_bang_mat`) | Cặp nắp có tương ứng KHÔNG song ánh không cho cách đọc lăng trụ nào (trước đây giữ một hướng lặp đỉnh) | bảng mặt → `formation.lop_khoi`, `display_names` | `pytest tests/geometry/test_shape_class_formation.py -q -k solid_faces` |
| Phần tô thiết diện khép kín | `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (`DO_DUC_TO_THIET_DIEN`, `vatThietDienTaiBuoc`, `datHienToThietDien`, `THU_TU_VE_THIET_DIEN`, `THU_TU_TO_THIET_DIEN`; vật `section_fill:<id>`; móc đo `window.__geo3d_set_section_fill_visible`) | Vật tô riêng: độ đục 0.45, vẽ sau MẶT và TRƯỚC NÉT (W16: thứ tự `THU_TU_TO_THIET_DIEN = 7`, cạnh khối chuẩn trong suốt ở 8 vẽ đè lên; W15 ở 10 phủ hổ phách lên cạnh), KHÔNG kiểm và KHÔNG ghi chiều sâu (thiết diện nằm trong khối, sau lớp chiều sâu đục của khối), không là vật che; chỉ có từ bước khép-và-tô theo `geometry_progress`; viền giữ hai lượt thấy/khuất. Móc đo chỉ cho harness | scene → renderer → cổng `SECTION_FILL_DISTINGUISHABLE`, `SECTION_FILL_UNDER_EDGES` | `npx vitest run src/simulations/domains/geometry/scene3d-section.test.ts` |
| Cổng ảnh phần tô (harness) | `frontend/scripts/compiler-scene-replay-lib.mjs` (`NGUONG_TO_THIET_DIEN`, `deltaE76`, `assessSectionFill`, `diemMauThietDien`, `KIEU_TU_CHOI`) + `compiler-scene-suite.mjs` (`giaiMaHaiKhung`, `sectionFillPairs`, `sectionFillEvidence`, `runNegative({expected})`) + `generic-tier-a-scenarios.json` (`negative_fixtures`: ba loại mỗi họ) | Bật/tắt phần tô ở CÙNG khung, mẫu bên trong đa giác chiếu bằng camera thật, cách MỌI cạnh khối và dấu điểm đã chiếu ≥ `margin_px` (W16: bản W15 chỉ chừa lề quanh cạnh của chính đa giác); ngưỡng đăng ký trước (`T_ON 20 · T_ON_MIN 12 · T_OFF 3 · margin 3 px`, khoá bằng node test với văn bản amendment §11); ba loại từ chối mỗi họ, mỗi loại mã riêng | fixture → trình duyệt → `BROWSER_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Fixture âm giả định | `backend/scripts/generate_generic_tier_a_fixtures.py` (`_fake_analyze_refusal`, `_BO_KICH_THUOC`, `_assumption_cases`) | Mỗi họ một fixture `_assumption`: đề mất một kích thước, chương trình giữ nó bằng bố cục ⇒ route từ chối ở `assumption` với mã riêng, 0 lượt gọi model | generator → `inputs/fixtures/*_assumption.json` | `pytest tests/geometry/test_generic_tier_a_fixture_generator.py -q` |
| Phán quyết U2 của bộ đo occlusion | `backend/scripts/measure_scene3d_occlusion.py` (`reviewed_sets_transfer`, `--pending-human-review`, `report["human_review_pending"]`, `report["verdict"]`) | Cảnh người đã duyệt trên hình CŨ: `HUMAN_REVIEW_PENDING` (không tính lỗi) CHỈ khi oracle tái hiện tập đã duyệt ở camera đăng ký lẫn camera mới và sản phẩm = oracle; khác đi là lỗi. Mặc định (không cờ) giữ nguyên nghiêm ngặt | browser evidence → `OCCLUSION_MEASUREMENT.json` | `pytest tests/geometry/test_human_expected_visibility.py -q` |
| Chẩn đoán w15 (run) | `docs/evaluation/geometry/runs/w15-assumption-closure/diagnostics/` (`track_b_table.py`, `gold_row_verification.py`, `assumption_corpus_w15/build_corpus.py`, `assumption_corpus_w15b/build_corpus.py`, `assumption_census_w15.py`, `assumption_census_w15_r2.py [round]`, `fault_injection_w15.py`, `run_fault_injections_w15.py`, `proof_cache_row_w15.py`, `w15_gates.sh`, `build_manifest.py`) | Bảng nguyên nhân gốc Track B, kiểm hàng gold bằng oracle độc lập, corpus gắn nhãn trước, census ba vòng theo luật SHIP §9, tiêm lỗi FI1–FI14 (thay nguồn trong bộ nhớ, hỏng neo ⇒ dừng), bằng chứng cache bằng row thật, cổng danh tính, MANIFEST — 0 lượt gọi; census, corpus, tiêm lỗi và bằng chứng cache từ chối ghi đè kết quả đã có | → `diagnostics/*.json`, `diagnostics/logs/*.log` | chạy script (lệnh ở docstring) |

### Pre-merge soundness & visual evidence — w16 (2026-10-03)

Run `docs/evaluation/geometry/runs/w16-premerge-closure/`. Thẩm quyền đăng ký (viết TRƯỚC bản sửa): `docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md` §14.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Tên mặt phẳng đề cho | `backend/app/simulation/semantic_program/plane_equation.py` (`MatPhangDe`, `doc_mat_phang_de`, `ten_mat_phang_cua_bien`, `so_lan_nhac_mat_phang`, `_ung_vien_span`, `_TEN_TRUOC`, `_HY_LAP`, `_phay`) | Mỗi phương trình mặt phẳng ĐỌC TRỌN của đề kèm tên viết trong mệnh đề (`(α): …`, `(P) có phương trình …`, không tên ⇒ None) và span; tên biến IR → các tên mặt phẳng nó có thể mang (chữ Hy Lạp, bảng phiên âm ĐÓNG, một chữ hoa; dấu phẩy trên viết ra, hoặc token `_prime`/`_phay` theo sau, là một phần của tên — `mp_P_prime` mang (P′), không mang (P); `′`/`’` chuẩn hoá thành `'` ở cả hai phía); số lần đề nhắc mặt phẳng. `SourceInvariant plane_equation` (hậu điều kiện tồn tại) KHÔNG đổi | đề → `assumption_gate` | `pytest tests/geometry/test_plane_from_equation.py -q` |
| Gắn mặt phẳng trong C0 | `backend/app/simulation/semantic_program/assumption_gate.py` (`gan_mat_phang`, `_vai_tro(..., mp)`; detail `PLANE_BINDING`) | Literal `construct_plane_from_equation` là `SOURCE_DATUM` chỉ cho ĐÚNG mặt phẳng đề mà biến gắn được (theo tên, hoặc duy nhất theo đếm: đề nhắc mặt phẳng một lần và chương trình dựng một mặt phẳng từ phương trình) với hệ số tỉ lệ; trùng bộ số không bao giờ là căn cứ (§14.1) | trace + đề → route, census | `pytest tests/geometry/test_assumption_certificate.py -q` |
| Mệnh đề mục tiêu | `backend/app/simulation/semantic_program/shape_constraint.py` (`khoang_muc_tieu`, `che_muc_tieu`, `_nfc_theo_cum`, `_MUC_TIEU`, `_HET_MENH_DE`, `_TRUOC_CAU_HOI`) + `assumption_gate.kiem_gia_dinh` (tiền đề đọc từ `che_muc_tieu(đề)`; `GOAL_CLAUSE`, `CE_GOAL_CLAUSE_PRESENT`) | Span yêu cầu chứng minh/kiểm tra/câu hỏi (`chứng minh`, `chứng tỏ`, `CMR`, `kiểm tra`, `hỏi`; câu kết `?`), khớp trên bản NFC theo cụm (đề NFD vẫn khớp), che giữ độ dài; mọi tiền đề của chứng chỉ đọc từ đề đã che, ràng buộc trong mục tiêu vẫn chặn phản ví dụ (§14.2) | đề → `assumption_gate` | `pytest tests/geometry/test_shape_constraint.py -q` |
| Cổng ảnh tô dưới cạnh (harness) | `frontend/scripts/compiler-scene-replay-lib.mjs` (`diemMauThietDien(dinh, snapshot, {canh, cham})`, `diemCanhQuaThietDien`, `assessSectionFillUnderEdges`, `_vungThietDien`) + `compiler-scene-suite.mjs` (`sectionFillPairs(..., scene, {duoiCanh})`, `closed.under_edges`; `runNegative` ghi `refusal_message_box`) | `SECTION_FILL_UNDER_EDGES` (§14.4): mỗi cạnh khối qua vùng thiết diện, lõi = điểm ảnh tối nhất lúc tắt trong dải ±1 px CSS, tham chiếu ±4 px; đạt ⇔ ρ < 1 và tương phản cạnh ≥ `T_ON_MIN`; không cạnh nào ⇒ không áp dụng (không phải đạt) | fixture → trình duyệt → `BROWSER_EVIDENCE.json` | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Ô từ chối của sheet | `backend/scripts/build_scene3d_visual_evidence.py` (`TEN_TU_CHOI`, `TEN_TU_CHOI_W17`, `TEN_PHUC_VU`, `W17_STATES`, `ThieuAnhBangChung`, `_loi_tu_choi`, `MUC_TOI_THIEU`, `DO_SANG_MUC`) | Ô âm duyệt `negative[kind][viewport]` của bộ chạy (ba loại W15 bắt buộc × hai viewport; W17: `construction_mismatch`/`system_cause` có ô khi họ khai nó; chú thích tiếng Việt theo loại, loại lạ ⇒ `KeyError`); ảnh đúng `<họ>/negative/<loại>/<viewport>/refusal.png`, bản ghi đạt không canvas có lời, hộp lời có mực ≥ 0,5 %; W17: ô `served[kind][viewport]` (bảng đóng `TEN_PHUC_VU`) và ô tắt nhãn / khôi phục nhân quả khi bản ghi dương có `annotation_toggle` / `causal_restore`; thiếu hoặc không đọc được bất kỳ ô nào ⇒ `ThieuAnhBangChung`, không ô trắng (§14.5) | browser evidence → `SHEET.png`, `FILMSTRIP.png` | `pytest tests/geometry/test_scene3d_visual_evidence.py -q` |
| Chẩn đoán w16 (run) | `docs/evaluation/geometry/runs/w16-premerge-closure/diagnostics/` (`probe_w16_phase1.py`, `assumption_corpus_w16/build_corpus.py`, `assumption_census_w16.py`, `fault_injection_w16.py`, `run_fault_injections_w16.py`, `run_fault_injections_w16_frontend.mjs`, `proof_cache_row_w16.py`, `w16_gates.sh`, `build_manifest.py`) | Tái hiện Phase 1 (cả ca không khai thác được), corpus đối kháng gắn nhãn trước bản sửa, census W16 (luật SHIP §9 trên W14/W15/W15B + nhãn W16 + so vòng 3 W15), tiêm lỗi backend (thay nguồn trong bộ nhớ) và frontend (worktree tách rời, khôi phục nguyên byte), bằng chứng cache bằng row, cổng danh tính, MANIFEST — 0 lượt gọi; từ chối ghi đè kết quả đã có | → `diagnostics/*.json`, `diagnostics/logs/*.log` | chạy script (lệnh ở docstring) |

### Operation binding & on-scene quantities — w17 (2026-10-03)

Run `docs/evaluation/geometry/runs/w17-operation-annotations/`. Thẩm quyền đăng ký (viết TRƯỚC bản sửa): `docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md` §15.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Câu cắt của đề | `backend/app/simulation/semantic_program/shape_constraint.py` (`QuanHeCat`, `doc_quan_he_cat`, `_CAU_CAT`, `_mp`, `_khoi`, `_td`, `_TAN_NGU_VOI`) | Từ vựng ĐÓNG §15.1 (+ đính chính Task 2): `(X)`/`Mặt phẳng <pt>`/`Mặt phẳng (đi) qua A, B và C` `cắt <khối> theo thiết diện (T)`, bị động `thiết diện (T) của <khối> cắt bởi (X)` và `cắt <khối> bởi (X) (ta) được thiết diện (T)`; đọc trên đề đã che mục tiêu; mặt phẳng đứng ngay sau `với` ("song song/vuông góc với (X)") là tân ngữ, không phải mặt phẳng cắt (tự rà soát cuối); ngoài từ vựng ⇒ không phát | đề → `assumption_gate` | `pytest tests/geometry/test_shape_constraint.py -q` |
| Kiểm phép dựng (§15.1) | `backend/app/simulation/semantic_program/assumption_gate.py` (`MA_LECH_PHEP_DUNG`, `danh_tinh_mat_phang`, `_kiem_phep_dung`, `_gan_quan_he`, `_mp_cua_cau_cat`, `_mp_cua_chuong_trinh`; detail `OPERATION_BINDING`) | Danh tính mặt phẳng: theo NGUỒN (`source_fact_id` của khai báo → giá trị nguyên văn duy nhất trong đề → đúng một phương trình) rồi luật W16; tên biến ≠ nguồn ⇒ không danh tính; mặt phẳng gọi bằng điểm ⇒ tập điểm. ĐIỀU KIỆN THÊM cho C0/C1: mọi `construct_section` trên lát cắt gắn một câu cắt (một-một · nguồn · tên), cùng danh tính mặt phẳng, cùng tập đỉnh khối; lệch (CẢ HAI danh tính xác định và khác nhau) ⇒ `UNDETERMINED` + `CONSTRUCTION_NOT_TEXT_BOUND`; danh tính không ghim được (mặt phẳng tên không phương trình, khối/thiết diện không ghim) hoặc không đọc được câu cắt ⇒ `ASSUMPTION_INVARIANCE_UNPROVEN` | trace + đề → route (`assumption`), census | `pytest tests/geometry/test_assumption_certificate.py -q` |
| Grounding không lấy mục tiêu (§15.2) | `backend/app/simulation/semantic_program/grounding_gate.py` (`check_grounding` → `_kiem_grounding(contract, spec, de)`, `ERR_CHI_TRONG_MUC_TIEU`) + `shape_constraint._HET_MENH_DE` (`, biết` kết thúc mục tiêu) + `_MO_BIET` (`…, biết Y?`: Y là giả thiết, câu hỏi là mệnh đề trước) | Bằng chứng GIVEN đọc trên `che_muc_tieu(đề)`; từ chối mã nguồn đổi thành `GIVEN_ONLY_IN_GOAL_CLAUSE` chỉ khi cùng thân chạy trên đề gốc qua được (phân loại, không cấp phép); `GIVEN_ONLY_IN_GOAL_CLAUSE` ∈ `MA_LOI_NGUON` ⊆ `pipeline.KHONG_SUA_NGUON` | hợp đồng + chương trình → route (`grounding`) | `pytest tests/geometry/test_source_grounding_closure.py -q` |
| Nguyên nhân từ chối (§15.3) | `backend/app/simulation/semantic_program/refusal_cause.py` (`NGUYEN_NHAN_THEO_MA`, `theo_ma`, `do_dai_khong_duong`, `mat_phang_khong_cat`) + `route._hong` (gắn `refusal_cause` theo bảng) + `route` nhánh `execution` (kernel `PLANE_DOES_NOT_CUT`; `geometry_exec.exec_construct_section` gắn `e.mat_phang`) + `pipeline` nhánh compiler `REFUSE` + `pipeline._that_bai_hinh_hoc` (`env.refusal_cause`) + `learner_messages.attach_learner_reason` (mặc định `UNKNOWN`) | `SOURCE`/`CONSTRUCTION`/`UNKNOWN` chỉ từ mã có cấu trúc + bộ đọc đề của server: `NON_POSITIVE_LENGTH` là `SOURCE` khi đề ghi đúng độ dài ≤ 0 cho đúng đoạn (hoặc cạnh lập phương), `PLANE_DOES_NOT_CUT` là `SOURCE` khi mặt phẳng cắt tỉ lệ một phương trình đề cho; còn lại `CONSTRUCTION`; mã ngoài bảng ⇒ `UNKNOWN` | route/pipeline → envelope → `learner_messages`, `UnsupportedNotice` | `pytest tests/geometry/test_refusal_cause.py -q` |
| Lời từ chối theo nguyên nhân | `backend/app/learner_messages.py` (`_MSG_THEO_NGUYEN_NHAN`, `_MSG_CHI_TRONG_MUC_TIEU`, `_DUOI_LOI_HE`, `_msg_lech_phep_dung`; `_MSG_GEOMETRY_GENERATION_FAILED` = lời `UNKNOWN`) + `frontend/src/components/SimulationWorkspace.tsx` (`UnsupportedNotice` đọc `refusal_cause`) + `frontend/src/core/types.ts` (`AnalysisUnsupported.refusal_cause`) | Chỉ `SOURCE` mời sửa dữ kiện trong đề; `CONSTRUCTION` nói đề hợp lệ, lỗi ở hệ; `UNKNOWN` (và envelope cũ) không mời viết lại đề. Lời backend của `SOURCE`/`CONSTRUCTION` đã mang việc nên làm ⇒ thẻ KHÔNG có câu gợi ý nhắc lại (T7); `CONSTRUCTION` ở cổng nguồn (`input_not_grounded`) ⇒ loại vấn đề "hệ dựng lệch với đề bài" | envelope → học sinh | `pytest tests/test_learner_messages.py -q` · `npx vitest run src/components/refusal-contract.test.tsx` |
| Fixture âm theo nguyên nhân | `backend/scripts/generate_generic_tier_a_fixtures.py` (`_ab_bang_0`, `_zero_ab`, `_tiem_ab_bang_0`; fixture `cube_system_cause.json`) | `_zero_ab` GHI số 0 vào chính đề (lập phương "cạnh bằng 0") ⇒ `SOURCE`; `_tiem_ab_bang_0` giữ đề hợp lệ, chỉ hợp đồng mang AB = 0 ⇒ `CONSTRUCTION` (ảnh lập phương W16) | bộ sinh → bộ duyệt trình duyệt | `pytest tests/geometry/test_generic_tier_a_fixture_generator.py -q` |
| Đối soát fixture âm (run) | `docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/reconcile_negative_fixtures.py` | Sinh lại mọi fixture âm bằng bộ sinh sản phẩm (0 lượt gọi) + hàng A′ + ảnh W16 bất biến → loại (thiếu dữ kiện · dữ kiện suy biến/mâu thuẫn · lệch phép dựng · bộ chạy tiêm sai · lỗi hệ chưa rõ), nguyên nhân phải có vs thực tế; không ghi đè | bộ sinh → `NEGATIVE_FIXTURE_RECONCILIATION_<sha>.json` | chạy từ `backend/` với `--tmp <thư mục tạm>` |
| Tên hành động ≠ xuất xứ (Phase 3) | `backend/app/simulation/semantic_program/scene3d.py` (`build_scene_events`: `display_label` = nhãn vật, rồi nhãn CỦA CÂU LỆNH NHÓM `details.label` không mang `_`) + `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`geometryActionLabelAt`) + `scene3d-playback.tsx` ("Đang dựng" ĐÃ GỠ ở regular-square-pyramid-w01 → nhãn bước của panel «Các bước dựng», `geometryStepList`) | Bước nhóm ("Các cạnh bên AD, BE, CF") nói tên hành động; "— (dữ kiện đề cho)" chỉ còn ở INIT. Kiểm xuất xứ: điểm `LAYOUT_DERIVED` mang nhóm hiển thị nội bộ `given` (bung/cô lập, không hiện chữ) — không bề mặt học sinh nào gọi nó là đề cho; lời kể cạnh thiết diện khớp mặt `mat` của payload | `build_scene_events` → player | `pytest tests/geometry/test_shape_class_formation.py -q` · `npx vitest run src/simulations/domains/geometry/scene3d-playback.test.tsx` |
| Số đo trên hình (backend) | `backend/app/simulation/semantic_program/quantity_annotations.py` (`gan_so_do`, `_DO`, `_do_dai_de_cho`) + `simulation_state.build_simulation_state` (`annotations`, `annotation_diagnostics`) + `scene3d._gan_so_do` (`category`) + `scene3d.build_scene3d` (`diagnostics` ở gốc cảnh) | §15.4: đại lượng đo ↦ toán hạng IR của `measure` (diện tích → đa giác/thiết diện `region`; thể tích → khối đa diện `solid`; khoảng cách có toán hạng ĐIỂM → `pair`, hai điểm ⇒ `segment`; góc chưa có điểm neo); độ dài đề cho ↦ đoạn đề gọi tên ngay trước span bằng chứng GIVEN (`grounding_gate._bang_chung_do_dai`) VÀ khoảng cách chính xác trong bộ nhớ cuối; một chủ thể một nhãn (dữ kiện trước); bí danh-đích không có nhãn thứ hai; vật cong không gắn; còn lại `ANNOTATION_UNBOUND <id>: <lý do>` | spec + bộ nhớ cuối + đề → state → cảnh | `pytest tests/geometry/test_scene3d_annotations.py -q` |
| Số đo trên hình (frontend) | `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` (`annotationsAt`, `annotationAnchor`, `placeAnnotationLabels`, `NEO_TOI_DA`; ⚠️ **ĐÃ GỠ ở W18**: `hasAnnotationCategory`, `DEFAULT_ANNOTATION_TOGGLES` — thay bằng `AnnotationView`/`DEFAULT_ANNOTATION_VIEW`, xem mục w18) + `scene3d-view.tsx` (lớp `geo3d-so-do-lop`, `vungCheKhung`, móc `__geo3d_annotation_boxes`/`__geo3d_point_label_boxes`) + `Scene3DExplorer.tsx` (`data-che-khung` trên nút nổi/ô soi/ngăn kéo; công tắc "Số đo"/"Kết quả" ĐÃ GỠ ở W18 → một công tắc "Hiện tất cả") + `scene3d-playback.tsx` (chuyển tiếp `annotationToggles` → W18 `annotationView`) + `components/icons.tsx` (`IconRuler`; `IconFlag` còn export nhưng không còn nơi dùng từ W18) + `styles/global.css` (`.geo3d-so-do*`) | Hàm THUẦN: nhãn nào hiện ở bước (luật lớp lời giải: đáp số từ sự kiện kết luận, số đo từ sự kiện tính, dữ kiện khi có mặt; chủ thể phải hiện), neo = trung bình toạ độ backend phát (đoạn → trung điểm, miền/khối → trung bình đỉnh, cặp → điểm của cặp; KHÔNG chân đường vuông góc — 5D), đặt hộp theo vòng khe 6/12/18 px — trên/dưới/phải/trái rồi bốn góc — trong khung, ≤ 24 px tới neo, tránh nhãn điểm + lớp phủ, ưu tiên (kết quả, liên quan vật chọn) đặt trước, hết chỗ thì ẩn. Công tắc vắng khi cảnh không có nhãn loại ấy (§3.2); bật/tắt chỉ đổi danh sách nhãn | `annotation` của cảnh → DOM | `npx vitest run src/simulations/domains/geometry/scene3d-annotations.test.ts src/simulations/domains/geometry/Scene3DExplorer.test.tsx` |
| Kiểm trình duyệt W17 (§15.5) | `frontend/scripts/compiler-scene-replay-lib.mjs` (`NHIEU_KHUNG_TOI_DA` (dung sai nhiễu chụp của khôi phục nhân quả, 1/kênh 8-bit, đăng ký §15.5 sau lượt đo `83f101e4`; `assessCausalRestore({…, canvasDelta})`), `expectedAnnotationIds`, `annotationWorldAnchor`, `assessAnnotationBoxes`, `assessToggleIsolation` (⚠️ ĐÃ GỠ ở W18 → `assessShowAllIsolation`), `assessCausalRestore`, `KIEU_TU_CHOI_W17`, `LOP_PHU_KHUNG` — lớp phủ DOM che khỏi phép đo điểm ảnh của hình: sắc vai trò và mẫu tô thiết diện; camera "đổi" = `cameraMotion` vượt `CAMERA_SETTLE_TOLERANCE`) + `compiler-scene-suite.mjs` (`kenhLech` + `saved_frames` — khác byte ⇒ đo lệch kênh trong trang và lưu hai khung, `annotationState`, `anchorNow`, `runServed`, `BAO_SUA_DE`, `khungOnDinh` — khung canvas lúc nghỉ cho khôi phục nhân quả; dương: `annotations_final`/`_rotated`/`_resized`, `annotation_toggle`, `causal_restore`; mỗi bước dựng tiến/lùi: id nhãn trong DOM = oracle; âm: `refusal_cause` + không bảo sửa đề khi nguyên nhân khác SOURCE) + `browser-runner.mjs` (`setViewport`) + `generic-tier-a-scenarios.json` (kiểu từ chối W17 `system_cause`/`construction_mismatch`, `served_fixtures`) + `backend/scripts/generate_generic_tier_a_fixtures.py` (`cross_section_wrong_plane`/`_correct_plane`) | Oracle ĐỘC LẬP (không nhập `scene3d-annotations.ts`): khả dụng theo luật đã đăng ký, điểm neo chiếu bằng ma trận camera thật từ toạ độ payload; hộp trong khung, ≤ 24 px, không đè nhãn điểm/nhau; công tắc chỉ đổi nhãn; khôi phục nhân quả cùng camera + cùng cuộn (ghi riêng ba thứ); lệch phép dựng từ chối với `CONSTRUCTION`, mặt phẳng đúng phục vụ 16 | fixture → trình duyệt (`dist/`) → `BROWSER_EVIDENCE.json` | `node --test scripts/compiler-scene-replay-lib.node-test.mjs` |
| Số đo trên hình (frontend, test) | `frontend/src/simulations/domains/geometry/scene3d-annotations.test.ts` | Khoá hợp đồng §15.4 phía trình bày: chỉ đại lượng có `annotation` của backend mới có nhãn (không suy từ tên biến), chữ = ký hiệu = giá trị payload, công tắc Số đo/Kết quả (bật mặc định, U-W17-1), không lộ trước khi khả dụng (tiến/lùi), chọn chủ thể thì ưu tiên nhãn liên quan, điểm neo theo chủ thể | scene → nhãn | `npx vitest run src/simulations/domains/geometry/scene3d-annotations.test.ts` |
| Chẩn đoán w17 (run) | `docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/` (`reproduce_operation_binding.py`, `reconcile_negative_fixtures.py`, `assumption_corpus_w17/build_corpus.py`, `assumption_corpus_w17c/build_corpus.py`, `assumption_census_w17.py [round]`, `fault_injection_w17.py`, `run_fault_injections_w17.py`, `run_fault_injections_w17_frontend.mjs`, `proof_cache_row_w17.py`, `w17_gates.sh`, `build_manifest.py`) | Tái hiện A′ qua `run_pipeline` (chặng LLM đóng băng, 0 lượt gọi); đối soát fixture âm; corpus W17 (O/G) và addendum W17C (nhãn commit cùng test đỏ của tự rà soát) + census vòng 1–2 (luật SHIP §9 không đổi; vòng 2 so từng hàng với vòng 1); tiêm lỗi backend (thay thế nguyên văn TRONG BỘ NHỚ, cơ chế `_tiem` của W15) và frontend (worktree nháp, khôi phục byte-identical); chứng minh hàng cache; cổng danh tính; manifest run. Mọi script từ chối ghi đè kết quả đã có | → `diagnostics/OPERATION_BINDING_REPRODUCTION_*.json`, `NEGATIVE_FIXTURE_RECONCILIATION_*.json`, `ASSUMPTION_CENSUS_W17[_R2].json`, `ASSUMPTION_MECHANISM_DECISION_W17[_R2].json`, `logs/FAULT_INJECTION_W17*.log`, `PROOF_CACHE_ROW_W17.json`, `MANIFEST.json` | chạy script (lệnh ở docstring) |

### Hybrid A/B readiness runner — run hybrid-ab-pilot-readiness (2026-10-10)

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Paired LLM_ONLY vs Hybrid harness (hybrid-master Phase C) | `backend/scripts/run_paired_route_evaluation.py` | One name-free scorer for both arms: learner-visible `scene3d` target quantities by producer kind (`KINDS`, `assign.*` included), exact numbers via `radical.from_json` against `parse_exact` oracles (π kept, decimals refused); primary = strict per asked kind, lenient as sensitivity, unasked kinds reported as `unverified_extra_targets`; pre-registered `refusal_class`; one technical rule (`HYBRID_INFRASTRUCTURE`); seeded `arm_order`; production domain gate on the Hybrid arm; streamed JSONL with `SCORER_ERROR` / `INTERRUPTED`; per-arm stop. Dry run from recorded arm outputs (0 call). Live only with `ALLOW_LIVE_AI=1` + Owner approval file (`check_approval_terms` on the exact corpus bytes: corpus, measured-system and harness hashes, model, caps, output reservation ≥ model limit). `validate_corpus` and `contamination_scan` (`--manifest`) run before any request. Every send of both arms (`_guard_sends` on `httpx.post` / `AsyncClient.post`) first reserves `request_ceiling_usd` of the exact payload in `CostCappedBudget` (request cap + hard USD cap). `hybrid_transport` reuses `function_calling.live_transport` with `call_gemini`'s retry and timeout. `runtime_identity` stop; Wilson/McNemar; honest partial runs. `claim_approval` (fourteenth continuation; shared with the S-2 runner): one approval, one live run — `main` refuses a taken `--out`, then creates `<approval>.consumed` exclusively before the first request; a second `--live` under the same file is refused (no resume: caps are per process) | corpus + approval → rows/summary JSON (`live-evaluation-protocol.md`) | `backend/tests/test_paired_route_evaluation.py` |
| Offline-first runner | `backend/scripts/run_hybrid_ab_pilot.py` | Khóa 12/48 đề, lịch A/B, budget precheck, redacted response/usage, atomic journal, provenance-safe resume; scorer paired problem-cluster, uncertainty; không fallback | `inputs/` + real adapters → manifest; approval + frozen `run.json` → live gate (chưa được phép chạy) | `pytest tests/geometry/test_hybrid_ab_pilot_runner.py -q` |
| Fake certification | `backend/scripts/certify_hybrid_ab_pilot.py` | Dùng real adapters, fixture responses; chặn socket/HTTP; 24+288 fake; không đo Gemini | fixtures → `fake-provider/verified/CERTIFICATION.json` | script `--out-dir` thư mục mới |
| Adversarial safety / mutation | `backend/tests/geometry/test_hybrid_safety_readiness.py`, `backend/tests/geometry/test_hybrid_ab_pilot_mutations.py`, `backend/tests/geometry/fixtures/hybrid_safety_oracles.json` | Literal independent grounding/checker oracles, guard-removal mutants trong bộ nhớ; proof-only/negation boundary | real A/B routes → assertions | pytest 3 hybrid test modules |
| Current candidate divergence | `docs/evaluation/geometry/runs/hybrid-ab-pilot-readiness/inputs/candidate_divergence.json` | Correction của khai báo hybrid cũ, không sửa historical artifact | measured system hash → `backend/tests/geometry/test_thesis_acceptance_matrix.py::test_C2b_candidate_hien_tai_phai_duoc_KHAI` | exact hash guard + candidate `--verify` |

### Semantic extraction v3 / Schema-Contract — run semantic-extraction-schema-contract (2026-10-17, research branch)

Runtime revision (2026-10-18): run `semantic-extraction-v3-runtime-revision`; shared `_SAU_HOP_LE` uses a possessive
separator to prevent exponential backtracking without widening the accepted language. `harness(arm, inp, mode)` in
`run_schema_contract_evaluation.py` selects the schedule's cases before GOLD/replay and reference GOLD routing;
whole-artifact identity and source order remain. Historical scorer/executor unchanged.
`backend/scripts/run_schema_contract_offline.py` runs eight offline children sequentially with actual exits, a
120-second process-tree watchdog and manifest/score/schedule checks; it stops on the first failure and refuses overwrite.
Tests: `test_question_tail_runtime.py`, `test_schema_contract_evaluation.py`, `test_schema_contract_offline.py`.
The revision's `inputs/prepare_protocol.py` reuses parent lock/review helpers, copies corpus/gold byte-for-byte, binds
the unchanged original oracle/scorer plus corrected product/runner, and refuses repeat lock or stale review.

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Response contract v3 (opt-in) | `backend/app/ai/fact_extraction.py` (`facts_response_schema("v3")`, `_contract_v3`, `schema_accepts`, `RESPONSE_CONTRACT`) | `anyOf` 34 biến thể kind/goal: toán hạng bắt buộc + arity, mọi mô tả của hợp đồng flat giữ nguyên, lối thoát `unsupported`/`ambiguous`; vi phạm sau parse ⇒ `RESPONSE_CONTRACT_INVALID`. Mặc định sản phẩm vẫn `flat` (surface `485d3834…`) | runner nghiên cứu đặt `RESPONSE_CONTRACT` theo arm → `build_request` → `run_ai_fact_route` | `tests/geometry/test_schema_contract_v3.py` (mọi biến thể là TypedFact hợp lệ cho `doc_du_kien`, kèm tiêm lỗi) |
| Ràng buộc nguồn của điểm dựng có tên | `backend/app/simulation/geometry_functions/registry.py` (`_dinh_nghia_diem_dung_nguon` qua `construction_source_bound`; `_doc` từ chối mẫu số 0) | trung điểm / trọng tâm / góc vuông phải khớp đúng mệnh đề định nghĩa (`lần lượt` ghép theo thứ tự, đa giác đúng tập, tia góc vuông = hai đỉnh kề); từ registry /22 hình chiếu lên đường thẳng cũng đọc danh sách `lần lượt` cùng kỷ luật (≥ 2 tên chỉ khi có `lần lượt`, số lượng bằng nhau, ghép theo thứ tự); cách nói khác ⇒ `SOURCE_OBJECT_MISMATCH` | `kiem_nguon` → planner/engine | `tests/geometry/test_semantic_extraction_v2_grounding.py` (C1) · `tests/geometry/test_respectively_projection_grounding.py` |
| Runner cặp flat/v3 | `backend/scripts/run_schema_contract_evaluation.py` | cùng prompt sản phẩm, khác hợp đồng phản hồi; danh tính gồm arm + surface; trần GOLD của arm v3 từ chối gold mà v3 không chở được | `E.harness` (scorer /3) → `score.json` | `tests/geometry/test_schema_contract_evaluation.py` |
| Scorer /3 | `backend/scripts/run_semantic_extraction_evaluation.py` (`_request_view`, `_signature`) | `grounded-source-obligations/3`: khoảng cách điểm–điểm = độ dài đoạn được phục vụ; chiều cao thuộc về đỉnh | → `summarize` | `tests/geometry/test_semantic_extraction_evaluation.py` |
| Inputs + protocol | `docs/evaluation/geometry/runs/semantic-extraction-schema-contract/inputs/` (`prepare_protocol.py`, `oracle.py`, `selfcheck_protocol.py`, `gold_corrections.json`) | 12 dev lộ + 24 heldout mới (AI, chưa người duyệt); đính chính gold trước khoá; khoá một lần sau ba review gate | `prepare_protocol.py --prepare/--lock` → `load_inputs` | `selfcheck_protocol.py`, `oracle.py`, `ABSENT` hash ⇒ dừng |

### Semantic extraction v2 — run hybrid-semantic-extraction-v2 (2026-10-17)

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Scorer /2 + paired-arm runner | `backend/scripts/run_semantic_extraction_evaluation.py` | `grounded-source-obligations/2`: chấm câu trả lời theo toán hạng lời gọi ĐÃ THỰC THI + oracle Fraction độc lập, không qua ghép fact; đếm mọi yêu cầu nguồn; tương đương toán hạng theo vai trò (đoạn, mặt = tập nhãn, đa giác = chu trình, khối = cấu trúc đỉnh); tách từ chối theo GOLD route; arm `baseline`/`v2` mỗi tiến trình một arm; tái dùng executor của `run_nlu_extraction_evaluation.py` qua bản module riêng (bản cũ không đổi byte); LIVE chỉ ghi vào `.superpowers/` | `runs/hybrid-semantic-extraction-v2/inputs/` → `score.json` (chỉ số dẫn xuất + băm) | `pytest tests/geometry/test_semantic_extraction_evaluation.py -q` |
| Source Grounding regressions + extraction ablation | `backend/tests/geometry/test_semantic_extraction_v2_grounding.py` | Từ vựng `hộp chữ nhật` / `dài bao nhiêu` / mạo từ `Một` / `hình hộp` không tự đứng, kèm phản ví dụ; ablation đột biến trích xuất (0 phục vụ sai) | `geometry_functions/registry.py` (prompt sản phẩm KHÔNG đổi: prompt v2 không tích hợp) | `pytest tests/geometry/test_semantic_extraction_v2_grounding.py -q` |
| Inputs khoá | `docs/evaluation/geometry/runs/hybrid-semantic-extraction-v2/inputs/` | Corpus 36 ca của tác giả AI độc lập, oracle Fraction, gold + 33 đính chính trước khoá, protocol băm | `prepare_protocol.py` (đã chạy, chặn chạy lại) → `load_inputs` | `INPUT_IDENTITY_MISMATCH` / `SOURCE_REQUEST_COVERAGE_MISMATCH` / `SPLIT_FAMILY_LEAK` |

### NLU extraction evaluation — run independent-nlu-extraction-evaluation (2026-10-17)

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Runner + scorer | `backend/scripts/run_nlu_extraction_evaluation.py` | Đánh giá trích Typed Facts nhánh B một arm: GOLD / REPLAY (0 call) / LIVE (approval khớp identity); không retry, lỗi đơn lẻ ghi rồi chạy tiếp, dừng 3 lỗi liên tiếp / 401·403·429 / cap / secret / modelVersion; chấm theo tầng (fact-key match, intent/goal/premise, bốn ô LLM×pipeline, e2e vs oracle). Tái dùng budget/redact/persist/usage của `run_hybrid_ab_pilot.py` (không chép) | `runs/independent-nlu-extraction-evaluation/inputs/` (corpus mù, gold, protocol) → `manifest.json` / `gold_rows.json` | `pytest tests/geometry/test_nlu_extraction_evaluation.py -q` |
| Inputs khoá | `docs/evaluation/geometry/runs/independent-nlu-extraction-evaluation/inputs/` (`corpus-authoring/`, `build_gold_facts.py`, `build_protocol.py`) | Corpus 60 ca của tác giả AI mù hệ thống + oracle Fraction riêng; gold Typed Facts do implementer soạn theo luật prompt; protocol khoá hash, cap, luật dừng | builder → `gold_facts.json`, `protocol.json` → runner `load_inputs` | hash guard `INPUT_IDENTITY_MISMATCH` + `test_locked_inputs_keep_their_registered_hashes_and_gold_outcomes` |

### Scene3D educational visual quality finalization — run scene3d-educational-finalization (2026-10-17)

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Nhãn khoảng cách & nhân chứng vuông góc (EDU-1, EDU-7) | `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` (`doanCoMat`, `projectionWitnessesAt`) + `scene3d-view.tsx` (`vatNhanChung`) | `doanCoMat` nhận cả cặp `[o.id, o.perpendicular_witness.from]` từ `point3` đang hiện; `projectionWitnessesAt(scene, present, step)` phát `perpendicular:<kq_id>` (`vai: "hinh_chieu"`) ở bước `FINAL_RESULT` trong chế độ xem thường; `vatNhanChung` vẽ ô góc vuông 4 cạnh khép kín (co giãn theo `duongKinhCanh(diemNen)`) và chấm tròn chân chiếu (`chamChan`) tại `w.foot` | `Scene3D` → Three.js / DOM | `npx vitest run src/simulations/domains/geometry/scene3d-annotations.test.ts src/simulations/domains/geometry/scene3d.test.tsx` |
| Khung nhìn sách giáo khoa & nhường biên đồng phẳng (EDU-2, EDU-3, EDU-5, EDU-8) | `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`diemHuuHan`, `cauTrucGocNhin`), `scene3d-camera.ts` (`chonHuongNhin`), `scene3d-edge-visibility.ts` (`classifyWorldSegmentVisibility.priority_segments`), `scene3d-view.tsx` (`warmSpanPools`, `acquireSpanGeometry`, `sangBuoc` cho `td::vertex:i`), `styles/global.css` | Bao gồm `perpendicular_witness.foot` & `annotation.witness.foot` khi gom điểm khung nhìn; tăng độ gắn kết góc nhìn SGK khi không suy biến; viền `surface` có `yieldColinear` nhường đoạn trùng với biên `section`/`segment3`; pool `BufferGeometry` (`capPhat = 0`) + khoá ma trận nhìn khi `OrbitControls.update()` trả `false` (`scene3d-orbit-gate.mjs` `DAT` trên `p1/p6/p7`); tô sáng đỉnh giao thiết diện (`td::vertex:i`) ở bước `EXTEND` đang mở | `Scene3D` → WebGL2 | `npx vitest run src/simulations/domains/geometry/` · `node scripts/scene3d-orbit-gate.mjs` |

### Construction binding & focused annotations — w18 (2026-10-04)

Run `docs/evaluation/geometry/runs/w18-binding-focus/`. Thẩm quyền đăng ký (viết TRƯỚC bản sửa): `docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md` §16 (+ đính chính có ngày).

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Quan hệ dựng điểm của đề (§16.1) | `backend/app/simulation/semantic_program/construction_binding.py` (`QuanHeDung`, `doc_quan_he_dung`, `_TRUNG_DIEM`, `_LAN_LUOT`, `_NHAN`, `_HINH_CHIEU`, `_VAI_KHAC`) | Từ vựng ĐÓNG trên đề đã che mục tiêu (`shape_constraint.che_muc_tieu`): "X là trung điểm (của) AB", danh sách "X, Y lần lượt là trung điểm của AB, CD" (số đích = số đoạn, ghép theo thứ tự), "X là hình chiếu (vuông góc) của P lên/trên/xuống <đích>", "X là chân đường vuông góc/đường cao (kẻ/hạ) từ P xuống/đến/tới/lên <đích>"; đích = mặt phẳng gọi bằng điểm, đáy của khối duy nhất, đường qua hai điểm; một đích hai câu khác nhau ⇒ bỏ; vai trò ngoài từ vựng (tâm, trọng tâm, giao điểm…) ⇒ OUT_OF_SCOPE | đề → `doi_chieu_phep_dung` | `pytest tests/geometry/test_construction_binding.py -q` |
| Đối chiếu phép dựng điểm (§16.2–16.4) | `construction_binding.py` (`doi_chieu_phep_dung`, `KetQuaDoiChieu`, `_DanhTinh` (`diem`, `nhan`, `nhan_hoc_sinh`), `_so`, `_cung_nhan`, `_la_trung_diem`, `_quan_he_ct`, `_cau_ct`, `PHEP_TRONG_PHAM_VI`, `_SINH_DIEM`, `MA_LECH_PHEP_DUNG` = `CONSTRUCTION_NOT_TEXT_BOUND`, `MA_CHUA_DOI_CHIEU` = `CONSTRUCTION_BINDING_UNVERIFIED`) + `route.py` (chặng `construction_binding` sau thực thi, trước `source_invariant`; `SemanticRouteOutcome.construction_binding`) + `ai/pipeline.py` (`KHONG_SUA_NGUON` += `CONSTRUCTION_BINDING_UNVERIFIED`) | Danh tính qua thẩm quyền sẵn có (bí danh `assign var`, `assumption_gate._khoa`, nhãn, fact nguồn một ký hiệu, lưới hoà giải C₁a); trùng toạ độ/giá trị KHÔNG là bí danh. MATCHED / MISMATCHED (từ chối mọi vùng, nguyên nhân CONSTRUCTION, `reason_subjects` = [quan hệ đề, quan hệ đã dựng]) / UNVERIFIED (từ chối trong U3, nguyên nhân UNKNOWN) / AUXILIARY / OUT_OF_SCOPE / NOT_REALIZED; lỗi nội bộ ⇒ UNVERIFIED | chương trình + đề → route → envelope | `pytest tests/geometry/test_construction_binding.py -q` |
| Lời từ chối phép dựng điểm | `backend/app/learner_messages.py` (`_msg_lech_phep_dung_diem`, `_DUOI_LECH_PHEP_DUNG`, `_MSG_CHUA_DOI_CHIEU`, `_msg_chua_doi_chieu`) + `frontend/src/components/SimulationWorkspace.tsx` (`NHAN_GIAI_DOAN.construction_binding`; loại vấn đề "hệ chưa đối chiếu được phép dựng với đề" khi nguyên nhân khác CONSTRUCTION) | MISMATCHED nêu cả hai quan hệ ("Đề bài nêu "M là trung điểm của SA", nhưng phép dựng của AlgoSim lại dựng "M là trung điểm của SB"."), không bảo sửa đề; UNVERIFIED nói giới hạn của hệ, KHÔNG BAO GIỜ "đề sai" | envelope → thẻ từ chối | `pytest tests/geometry/test_construction_binding.py -q -k "loi_ or ma_chua"` · `npx vitest run src/components/refusal-contract.test.tsx` |
| Xuất xứ điểm dựng + ký hiệu thiết diện | `backend/app/simulation/semantic_program/simulation_state.py` (`_xuat_xu_hien_thi`: `source.binding` = `TEXT_RELATION` (MATCHED) / `AUXILIARY`, kể cả bí danh; `_ky_hieu_dien_tich_thiet_dien`: `S(T)` từ `doc_quan_he_cat`) | Điểm phụ của hệ mang xuất xứ, không bao giờ thành dữ kiện đề cho; ký hiệu ngắn cho diện tích thiết diện theo tên đề, không theo nhãn mô hình | state → cảnh | `pytest tests/geometry/test_construction_binding.py -q -k xuat_xu` · `pytest tests/geometry/test_scene3d_annotations.py -q -k ky_hieu` |
| Chóp tứ giác đều (regular-square-pyramid-w01) | `backend/app/simulation/semantic_program/shape_constraint.py` (`_CANH_DAY`, `_CANH_BEN`, `_TRUNG_DOAN`, `_TAM_DAY`; `regular_square_pyramid` + `base_square` khi ký hiệu chóp có "tứ giác đều"; `base_square`/`lateral_edge`/`apothem`/`base_centre` chỉ cho chóp đều DUY NHẤT; `phan_chua_doc` không còn báo chữ "đều" đã đọc) + `assumption_gate.py` (`_can_huu_ti`, `_khuon_chop_deu` = khuôn C1 **T7**: cạnh đáy + chiều cao trực tiếp / `SO` qua tâm đề gọi tên / trung đoạn / cạnh bên — cụm "cạnh bên bằng" HOẶC độ dài server đọc cho đoạn nối đỉnh với một đỉnh đáy (`SA = 3`, tự rà soát cuối `ad7172ab`; hai cạnh bên khác nhau ⇒ `TEMPLATE_CONTRADICTION T7: lateral edges`); hai nguồn chiều cao lệch ⇒ `TEMPLATE_CONTRADICTION T7`, h² ≤ 0 ⇒ suy biến, h² không là bình phương hữu tỉ ⇒ `TEMPLATE_NOT_REPRESENTABLE T7`; `_khuon_chop(..., do_dai)`) + `construction_binding.py` (`_GIAO_HAI_DUONG`, `_TAM_DAY`; quan hệ `intersection`/`centre`; `_quan_he_ct`/`_cau_ct`/`_so` cho `intersect_line_line`, trung điểm một đường chéo khớp tâm) + `simulation_state.py` (chiều cao ĐO: khoảng cách đỉnh ngoài đáy → mặt phẳng qua các đỉnh đáy là nguồn số của thể tích; `_nhan_du_kien_tu_fact`: GIVEN không ký hiệu mượn nhãn InputFact) + `scene3d.py` (`_attach_formulas`: luật W1 "một cạnh chỉ là chiều cao khi BẰNG chiều cao đo" ĐÃ THAY ở regular-square-pyramid-w02 bằng quan hệ ⊥ kiểm chính xác — mục w02 dưới) + `domain_profile.py` (`_MANH_MOI_NGHIA_VU["distance"]` += "độ dài") | Năng lực trong họ `convex_polyhedron`/`polyhedron` (không thêm hàng ma trận): AI đọc đề, engine dựng/kiểm/tính chính xác; chóp đáy vuông bất kỳ không thành chóp đều; "chứng minh … đều" không là tiền đề; tâm O gắn bằng danh tính giao hai đường chéo | đề + chương trình → route → cảnh | `pytest tests/geometry/test_regular_square_pyramid.py -q` |
| Vai trò, gộp, nhân chứng (backend, §16.5–16.7) | `backend/app/simulation/semantic_program/quantity_annotations.py` (`_nhan_chung` — chân CHÍNH XÁC qua `kernel.project_point_onto_line/plane`, `marker {u, v}`; neo `witness`; bản đo trùng giữ `same_as` + chẩn đoán `ANNOTATION_SAME_AS`) + `scene3d.py` (`_gan_so_do`: `role` ∈ given/intermediate/result; đáp số không mang `same_as`) | Gộp theo CÙNG chủ thể, không theo giá trị; hai vai trò cùng chủ thể giữ hai nhãn; nhân chứng chỉ cho khoảng cách điểm → đường/mặt | spec + bộ nhớ cuối → cảnh | `pytest tests/geometry/test_scene3d_annotations.py -q` |
| Nhãn tập trung + một nơi giải thích (frontend) | `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` (`AnnotationView`, `DEFAULT_ANNOTATION_VIEW`, `annotationsAt(scene, step, view, selectedId)` — tiêu điểm qua `tangNhanManh`, `hasHiddenByDefault`, `witnessesShown`, `quantitySources`, `annotationAnchor` neo `witness`) + `scene3d-model.ts` (`QuantityAnnotation.role`/`same_as`/`witness`) + `scene3d-view.tsx` (`annotationView`, nhãn `role="button"` + `tabIndex` + listener mệnh lệnh, `vatNhanChung`, `NHAN_CHUNG_GOC`, `nhanChungRef`, móc `__geo3d_witness_ids`) + `Scene3DExplorer.tsx` (công tắc "Hiện tất cả", ô soi = vùng chi tiết duy nhất: công thức khi lời giải đóng + `geo3d-soi-nguon` "Từ dữ kiện đề cho"/"Tính trực tiếp từ") + `scene3d-solution.tsx` (`open`/`onOpenChange`, thu gọn mặc định, gộp `same_as` qua `goc`/`rieng`) + `scene3d-playback.tsx` (chuyển tiếp) + `styles/global.css` (`.geo3d-soi-nguon`, `.geo3d-so-do[role="button"]`) | Mặc định: tên điểm + dữ kiện; chọn đại lượng ⇒ nhãn của nó + chuỗi số; "Hiện tất cả" ⇒ mọi nhãn khả dụng (không lộ trước bước); không trần số nhãn; nhân chứng vẽ đè khi nhãn khoảng cách hiện; frontend không tính chân (guard 5D) | cảnh → DOM/three | `npx vitest run src/simulations/domains/geometry/` |
| Chọn đại lượng + «Các bước dựng» (regular-square-pyramid-w01, ROADMAP §0.1) | `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`geometryStepList`, `quantityChoices`) + `Scene3DExplorer.tsx` (chip «Đại lượng», ngăn `ngan === "dai-luong"` — chọn ⇒ `chon(id)` rồi đóng ngăn; `moBuoc` giữ panel bước mở/đóng) + `scene3d-playback.tsx` (nút `geo3d-cac-buoc-mo`, panel `geo3d-cac-buoc`; dải `geo3d-focus` ĐÃ GỠ) + `scene3d-solution.tsx` (Kết quả chỉ khi lời giải mở) + `styles/global.css` (`.geo3d-cac-buoc*`, `.geo3d-dai-luong*`; lưới `.geo3d-player.co-cac-buoc` ≥1100px ĐÃ GỠ ở w02 → bảng nổi, mục w02 dưới) | Đáp số không còn card cố định: đọc qua ngăn «Đại lượng» → ô soi (một nơi chi tiết). Panel bước (W1): desktop cột cạnh khung — W2 thay bằng bảng nổi —, mobile trong dòng chảy dưới điều khiển, cuộn bên trong; chọn bước dừng phát và đặt neo, đóng/mở không đổi bước hay chọn | cảnh → DOM | `npx vitest run src/simulations/domains/geometry/scene3d-steps-panel.test.tsx src/simulations/domains/geometry/scene3d-playback.test.tsx` |
| Bảng nổi «Các bước dựng» (regular-square-pyramid-w02 · B, thay cột lưới W1) | `frontend/src/simulations/domains/geometry/scene3d-floating-panel.tsx` (`BangNoi`, `kepBang`, `viTriMacDinh`, `dichBangPhim`, `LE_BANG`, `BUOC_PHIM`; `data-panel-x/y`, `data-che-khung`) + `scene3d-playback.tsx` (`viTriBuoc` giữ vị trí qua đóng/mở, `khungRef` = `.geo3d-canvas`, nút `geo3d-cac-buoc-mo` cuối thanh điều khiển, `aria-controls` chỉ khi bảng có mặt, đóng ⇒ trả tiêu điểm cho nút) + `styles/global.css` (`.geo3d-bang-noi*`; lưới `.co-cac-buoc` ĐÃ GỠ; ≤ 48rem: trong dòng chảy, không kéo) | Desktop: nổi phía phải vùng mô phỏng, kéo bằng tiêu đề (con trỏ không tới canvas ⇒ không orbit), phím mũi tên dời, Escape đóng, nút về mặc định / thu gọn; luôn kẹp trong khung canvas khi kéo và khi đổi cỡ; mở/đóng không đổi cỡ canvas/camera. Khổ hẹp: bảng thu gọn được dưới điều khiển | cảnh → DOM | `npx vitest run src/simulations/domains/geometry/scene3d-steps-panel.test.tsx` |
| Nhãn đoạn chờ đoạn được dựng (regular-square-pyramid-w02 · A) | `frontend/src/simulations/domains/geometry/scene3d-annotations.ts` (`doanCoMat`, `capDiem`; `annotationsAt` bỏ nhãn `anchor: "segment"` khi chưa có đoạn mang nó: `endpoint_ids` của đoạn, cạnh vòng `vertex_ids` của đa giác, `edge_ownership` của khối) + `scene3d-view.tsx` (`data-thieu-cho`, móc `__geo3d_annotation_unplaced` — nhãn hợp lệ nhưng thiếu chỗ) + test `scene3d-label-formation.test.ts` (fixture W1 thật: chóp tam giác AB/AC/SA, lăng trụ AD, đối chứng) | Nhãn số đo chỉ khi đối tượng mang số đo đã dựng, ở mọi chế độ ("Hiện tất cả", đang chọn); dữ kiện vẫn ở ngăn «Đại lượng»; nhãn hợp lệ thiếu chỗ phân biệt với nhãn chưa hợp lệ | cảnh → nhãn | `npx vitest run src/simulations/domains/geometry/scene3d-label-formation.test.ts` |
| Đường cao SO + chiều cao theo quan hệ (regular-square-pyramid-w02 · C/E) | `backend/app/simulation/semantic_program/formation.py` (`_tam_day_deu` — nguồn chân đường cao ③: ràng buộc có kiểu `regular_square_pyramid` từ `shape_constraint` trên đề đã che mục tiêu + điểm dựng bằng giao hai đường chéo đáy / trung điểm một đường chéo ⇒ `DUNG_CAO` "Chiều cao SO") + `quantity_annotations.py` (`_bam_doan_da_dung`: nhân chứng có chân trùng điểm cảnh và đoạn đã dựng ⇒ nhãn bám đoạn, kind `length`; `chieu_cao_the_tich` + `_doan_cua_ten`: chiều cao của thể tích = nguồn số có đoạn ⊥ mặt đáy, một đầu trên đáy, độ dài khớp giá trị — hoặc khoảng cách tới mặt phẳng trùng đáy; ưu tiên dữ kiện đề cho; mơ hồ ⇒ không chọn) + `simulation_state.py` (`volume_heights` trong state) + `scene3d.py` (`_attach_formulas(objects, cao_theo_the_tich)`: luật giá trị bằng nhau của W1 `98e2b8f7` ĐÃ GỠ; ký hiệu đoạn đã dựng cho khoảng cách đo bám đoạn ấy — "V = 1/3 × S(ABCD) × SO", "SO = d(S, (ABC)) = 3") | SO có danh tính, vai trò, xuất xứ thật; không có nó khi đề không nói "đều" hay tâm sai danh tính; cạnh tình cờ bằng chiều cao không thành chiều cao | chương trình → cảnh | `pytest tests/geometry/test_regular_square_pyramid_height.py tests/geometry/test_formula_provenance_closure.py -q` |
| Hình phụ + lưới nền (regular-square-pyramid-w02 · D/F) | `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` (`auxiliaryObjects` — đường/mặt phẳng chỉ mang vai `CONSTRUCT_AUXILIARY_GEOMETRY`, không `given`/`target`: loại DỰNG (vật hình học dựng từ nó; `xongTai` = bước mọi vật ấy đã có) / loại ĐO (mặt phẳng chỉ làm toán hạng đại lượng); `auxiliaryHiddenAt(scene, step, shown, selectedId)`; `geometryStepGroups` — dãy bước chỉ dựng hình phụ + bước dùng chúng ⇒ một mục có bước con) + `scene3d-view.tsx` (`auxiliaryShown`, `gridShown`, `luoiRef` — `GridHelper` ngoài nhóm gốc, `raycast` rỗng, `depthWrite` tắt; móc `__geo3d_auxiliary_hidden_ids`, `__geo3d_grid_visible`) + `scene3d-playback.tsx` (chuyển tiếp; danh sách bước có `<details>` nhóm) + `Scene3DExplorer.tsx` (chip «Hình phụ» khi cảnh có hình phụ, chip «Lưới»; mặc định TẮT, giữ qua bài) + `scene3d-model.ts` (`SceneObject.formation_roles`) + `styles/global.css` (`.geo3d-cac-buoc-nhom-dau`, `.geo3d-cac-buoc-con`; `.geo3d-cac-buoc-phu` + chú thích «hình phụ, đang ẩn» ĐÃ GỠ ở regular-square-pyramid-w03, mục w03 dưới) | Cảnh trung tính: AC, BD ẩn sau khi có O; mặt phẳng chỉ để đo ẩn; đường đề gọi tên chỉ để đo (BD của thiết diện) và mặt cắt không ẩn; công tắc / chọn vật dựa trên nó hiện lại. Lưới không số, không đơn vị, không vào occlusion; bật/tắt không đổi camera, bước, lựa chọn | cảnh → three/DOM | `npx vitest run src/simulations/domains/geometry/scene3d-auxiliary.test.ts` |
| Bộ đo trình duyệt W2 (regular-square-pyramid-w02) | `frontend/scripts/check-scene-controls.mjs` (đầu dò thật: chuột/phím CDP trên `dist/`, bảy họ × desktop + mobile; ghi `W02_CLOSURE_PROBE.json` + ảnh) + `compiler-scene-replay-lib.mjs` (`builtSegmentPairs` + luật đoạn trong `expectedAnnotationIds`; `assessFloatingPanel`, `assessStepsSheet`, `expectedAuxiliaryHidden` — oracle độc lập không nhập `scene3d-auxiliary.ts`, `assessAuxiliary`, `assessGridToggle`) + `generic-tier-a-scenarios.json` (chóp đều: mục `CONSTRUCT_HEIGHT` {O, S}; ca âm kernel `NON_POSITIVE_LENGTH`/`SOURCE`) | Kéo bảng không đổi canvas/camera, kẹp trong khung khi kéo xa và khi đổi cỡ, phím mũi tên, về mặc định, Escape trả tiêu điểm, mở lại giữ chỗ; khổ hẹp trong dòng chảy, không kéo, thu gọn; nhãn theo bước ở "Hiện tất cả" = oracle; nhãn thiếu chỗ có trong ngăn; đoạn chiều cao có mặt; hình phụ ẩn/hiện; lưới không đổi camera/bước/chọn/hình, không tính lại occlusion khi nghỉ | fixture → trình duyệt → JSON + ảnh | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Nghiệm thu local W3 (regular-square-pyramid-w03) | `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`measurementOnlyPlanes` — mặt phẳng phụ CHỈ ĐỂ ĐO: `plane3` dẫn xuất, vai duy nhất `CONSTRUCT_AUXILIARY_GEOMETRY`, không given/target, mọi vật dựa trên nó là đại lượng; `_chuKyHinh` bỏ qua nó ⇒ sự kiện chỉ dựng nó không mở bước dựng, H-W2-4) + `scene3d-auxiliary.ts` (loại ĐO đọc `measurementOnlyPlanes` — một thẩm quyền) + `scene3d-playback.tsx` (chú thích «hình phụ, đang ẩn» ĐÃ GỠ) + `backend/app/simulation/semantic_program/formation.py` (`_doan_duoc_hoi`, `_canh_da_dung`: witness của nghĩa vụ là khoảng cách hai điểm chưa được nối ⇒ `construct_segment` "Đoạn SH" ngay trước phép đo, tên theo thứ tự đề viết, H-W2-2) + `frontend/scripts/compiler-scene-replay-lib.mjs` (`matPhangChiDeDo` trong `chuKyHinh` — oracle độc lập; `stepOnlyBuildsHiddenHelper` và miễn trừ W2 ở `no_static_frames` / `every_geometry_step_changes_the_figure` ĐÃ GỠ) + `compiler-scene-suite.mjs` (`annotation_absent_id` ĐÃ GỠ) + `generic-tier-a-scenarios.json` (`w18_projection_line` khôi phục `annotation_id: d_kq` của W18) | Mọi bước dựng sau bước 0 đổi hình trung tính, không miễn trừ; đáp số "độ dài đoạn SH" có đoạn mang nhãn | chương trình → cảnh → thanh bước | `npx vitest run src/simulations/domains/geometry/scene3d-steps-panel.test.tsx` · `pytest tests/geometry/test_asked_segment_construction.py tests/test_mocked_production_e2e.py -q` · `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Đoạn con trên cạnh khối (regular-square-pyramid-w04 · yêu cầu 4) | `backend/app/simulation/semantic_program/quantity_annotations.py` (`doan_tren_canh` — đoạn có HAI đầu mút nằm trên một cạnh khối nhưng không trùng tên hai đầu cạnh, kiểm chính xác bằng `predicates.collinear` + tham số trong [0, 1]) + `simulation_state.py` (`segments_on_edges` trong state) + `scene3d.py` (`_attach_topology(objects, doan_tren_canh)`: chỉ tra id cạnh chuẩn theo tên đầu mút ⇒ `boundary_edge_ids` + `edge_span`; không phép hình học) + `frontend/src/simulations/domains/geometry/scene3d-view.tsx` (`toSangCanhChuan` — cả cạnh / khúc; `chiaKhucToSang`; `KhucToSang`; owner cạnh chuẩn dựng nét theo khúc; khúc sáng `line.userData.sang` miễn `lamDiu` lúc dựng và khi dựng lại — chọn SM thì khối ngoài chuỗi bị làm dịu nhưng khúc S–M vẫn sáng, 53e4bec5) + `scene3d-model.ts` (`SceneObject.edge_span`) + test `scene3d-sub-edge.test.ts` (fixture thật trước/sau của run w04) | SM (M trung điểm SA) không vẽ nét thứ hai đè lên SA: nhường nét cho cạnh chuẩn như đoạn trùng cạnh, vẫn bấm chọn được; chọn SM chỉ sáng khúc S–M, giữ nét đứt/liền theo phân loại khuất của cạnh | state → cảnh → three | `pytest tests/geometry/test_segment_on_solid_edge.py -q` · `npx vitest run src/simulations/domains/geometry/scene3d-sub-edge.test.ts` |
| Một cơ chế bảng nổi (regular-square-pyramid-w04 · yêu cầu 3) | `frontend/src/simulations/domains/geometry/scene3d-floating-panel.tsx` (`BangNoiHost` — giữ vị trí từng bảng qua đóng/mở + thứ tự lớp; `BangNoi({panel,…})` — kéo tiêu đề, phím mũi tên, Escape, về mặc định, thu gọn, kẹp khi đổi cỡ, khổ hẹp tĩnh trong dòng chảy; `datViTriTuDong` — chỗ mặc định cột phải rồi cột trái, tránh `.geo3d-noi` và bảng khác, thử cột mép rồi sát hai bên từng vật cản, hết chỗ thì bậc thang không phủ dải tiêu đề bảng khác; chỗ tự động không nhớ qua đóng/mở — chỉ chỗ người dùng kéo; `batTatBang`, `lenTren`) + `Scene3DExplorer.tsx` (ô soi `panel="soi"`, ba bảng `de`/`thanh-phan`/`dai-luong` độc lập — `moBang` là một TẬP; lưới cột ô soi ≥ 1100 px ĐÃ GỠ) + `scene3d-playback.tsx` (`panel="cac-buoc"`; `viTriBuoc`/`khungRef` ĐÃ GỠ — host giữ) + test `scene3d-panels.test.tsx` | Mở/đóng/chọn không dành cột, không đổi cỡ canvas/camera/bước; nhiều bảng cùng mở; chọn đại lượng giữ bảng mở | DOM | `npx vitest run src/simulations/domains/geometry/scene3d-panels.test.tsx` |
| Canvas theo chiều cao khả dụng + bước trong thanh (regular-square-pyramid-w04 · yêu cầu 4) | `scene3d-playback.tsx` (`caoKhungKhaDung`, `CAO_KHUNG_MIN` — đo khi gắn, khi đổi cỡ cửa sổ và khi cỡ trang đổi (ResizeObserver trên body; mở/đóng bảng không dời đỉnh canvas nên ra cùng số), gán `--geo3d-cao-khung`; «Bước n/N» `.geo3d-buoc-so` trong `.geo3d-controls`; mô tả bước `.geo3d-cac-buoc-mo-ta` dưới mục hiện tại của «Các bước dựng») + `Scene3DExplorer.tsx` (dòng `geo3d-buoc`/`geo3d-buoc-loi` dưới thanh ĐÃ GỠ) + `scene3d-view.tsx` (`.geo3d-narration` `aria-live`; renderer theo dõi chính khung chứa bằng `ResizeObserver` — khung đổi cỡ không qua sự kiện cửa sổ, ecbe55c0) + `styles/global.css` (`.geo3d-canvas` `height: var(--geo3d-cao-khung, …)`) + `styles/tokens.test.ts` (`RUNTIME_VARS`) | Thanh phát sát đáy vùng nhìn; màn thấp cuộn (sàn 320 px) | DOM | `npx vitest run src/simulations/domains/geometry/scene3d-panels.test.tsx` |
| Cây «Thành phần» theo bước (regular-square-pyramid-w04 · yêu cầu 5) | `frontend/src/simulations/domains/geometry/interaction-state.ts` (`treeAt` — chỉ vật đã có ở bước, nhóm rỗng bỏ; khối chưa khép thì con đã có lên một tầng, nhóm cùng tên gộp; `groupKeysOf` — khoá nhóm theo đường đi tới một id) + `Scene3DExplorer.tsx` (`NutCay`: nhóm là `<details>` thu gọn mặc định; `moNhom` gắn với bài; chọn vật ⇒ nhóm chứa nó mở; dòng mờ `disabled` cho vật chưa dựng ĐÃ GỠ — lộ trước) + `compiler-scene-suite.mjs` (`observeTree`: có dòng ⇔ có mặt) | Lối phụ cạnh bấm trực tiếp lên hình; không lộ vật tương lai | cảnh → DOM | `npx vitest run src/simulations/domains/geometry/scene3d-panels.test.tsx` |
| Bộ đo trình duyệt W4 (regular-square-pyramid-w04) | `frontend/scripts/check-panels.mjs` (đầu dò thật: chuột/phím CDP trên `dist/` (`--dist`), bảy họ × desktop · màn thấp 1366×650 · mobile; ghi `W04_PANELS_PROBE.json` + ảnh gói duyệt; khổ nhìn ghi theo `innerWidth/innerHeight` thật) + `compiler-scene-replay-lib.mjs` (`assessPanelsDesktop` — sau đổi cỡ bảng "lạc" khi cả nút đóng lẫn tiêu đề đều bị phủ `PANEL_LOST_AFTER_RESIZE`; `assessPanelsMobile`; `assessLayout` — thanh sát đáy, «Bước n/N» trong thanh, không dòng lời kể, `aria-live`, không tràn ngang, đỉnh/nhãn không bị cắt; `assessDirectSelect` — bấm hình chọn + ô soi + cây đồng bộ, kéo xoay không đổi lựa chọn; `assessTreePanel` — nhóm thu gọn mặc định, giữ qua đóng/mở, nhóm của vật chọn mở, Enter chọn, không lộ vật tương lai) + `scene3d-floating-panel.tsx` (`DAI_TIEU_DE`, `tieuDeBiPhuKin` — đổi cỡ khung mà tiêu đề bị phủ kín ⇒ đặt lại tự động + đưa lên) | Mỗi hàm chấm có ca tiêm lỗi ở node-test | fixture → trình duyệt → JSON + ảnh | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Tên trong lời kể (regular-square-pyramid-w04 · yêu cầu 6) | `backend/app/simulation/semantic_program/geometry_exec.py` (`ten_trong_loi_ke`, `_TEN_LOI_KE`, `ke_thiet_dien`, `_ten_hoac`, `_ten_diem`) + `interpreter.py` (câu khép thiết diện lấy tên mặt phẳng từ nhãn câu lệnh đã dựng nó) | Không tên biến IR, không lặp danh từ, không đoán ký hiệu ("alpha" ⇒ không tên); bảy họ quét bằng test | chương trình → lời kể | `pytest tests/geometry/test_segment_on_solid_edge.py -q` |
| Chế độ tập trung + công cụ nhóm (regular-square-pyramid-w05 · C/D) | `frontend/src/App.tsx` (cảnh 3D ⇒ KHÔNG dựng `nav-bar`, gốc mang `la-tap-trung`; xưởng vỡ ⇒ fallback có nút «Rời mô phỏng») + `state/store.ts` (`returnView` ghi lúc `loadEnvelope` từ ngoài xưởng, `roiXuong` — rời như `goHome` rồi về đúng trang trước) + `components/TopNav.tsx` (`TEN_TRANG` — tên trang đích của nút quay lại) + `components/SimulationWorkspace.tsx` (truyền `quayLai`, `tieuDe`, `daiLop` = nhãn bài được giao + `AssignDialog` + `LiveClassStrip`) + `simulations/domains/geometry/scene3d-tool-menu.tsx` (`MenuCongCu` — menu-button ARIA: `aria-haspopup="menu"`, mục `menuitem`/`menuitemcheckbox`, `giuMo` cho công tắc, Escape/Tab/bấm ngoài đóng, trả tiêu điểm; `buocMenu` — mũi tên/Home/End, hàm thuần; `hoTroToanManHinh`; `MucMenu`) + `Scene3DExplorer.tsx` (hàng trên: `geo3d-quay-lai` · `h1.geo3d-ten-bai` · «Đề bài» · menu «Khám phá» (Thành phần, Đại lượng) · «Hiển thị» (Hiện tất cả số đo, Hình phụ, Lưới nền + chú giải màu `CHU_GIAI_VAI_TRO`) · «Thêm» (Cách máy dựng = `chiTiet`, Toàn màn hình — Fullscreen API, chỉ khi hỗ trợ); `nutMoBang` trả tiêu điểm về nút menu; «Tách khối» chỉ dựng khi có mặt) + `styles/global.css` (`.app-root.la-tap-trung …` — cao ≥ 100dvh, trang sở hữu cuộn, không đệm đáy 140/190 px, xưởng hết trần 1320 px; `.geo3d-menu*`, `.geo3d-quay-lai`, vùng chạm 44 px khi `pointer: coarse`; `.geo3d-chip` ĐÃ GỠ khỏi JSX) | Không thanh trên toàn cục trong mô phỏng 3D; đường ra về trang trước; không ép toàn màn hình; tính năng mới vào một nhóm | store → vỏ → xưởng | `npx vitest run src/simulations/domains/geometry/scene3d-focus-mode.test.tsx` |
| Dải lớp gọn trên màn chật (run `classroom-band-fit`, `ISSUE-ARCH-CLASSROOM-BAND-CROWDS-PHONE-TOP-ROW`) | `frontend/src/simulations/domains/geometry/scene3d-tool-menu.tsx` (`NhomLop({tomTat, children})` — disclosure `aria-expanded`/`aria-controls`, không phải menu ARIA; bấm ngoài/Escape đóng như `MenuCongCu`, Escape trong hộp thoại con không đóng) + `Scene3DExplorer.tsx` (prop `daiLopTomTat`; hàng trên mang `co-lop` khi có dải; chữ nút quay lại trong `geo3d-quay-lai-nhan`, `aria-label` = trang đích) + `components/LiveClassStrip.tsx` (`tomTat`) + `components/SimulationWorkspace.tsx` (`daiLop` chỉ khi có bài giao hoặc giáo viên) + `styles/global.css` (`.geo3d-ten-bai` `min-width: 4rem`; `.geo3d-quay-lai` không co/không xuống dòng; ngang thấp: `.geo3d-thanh-nut` `flex: none; flex-wrap: nowrap`; `.geo3d-lop*` — màn rộng `display: contents`, màn chật `(orientation: landscape) and (max-height: 30rem), (max-width: 48rem) and (max-height: 50rem)` gom vào chip, hộp thả neo cả hàng trên; ≤ 48rem có chip ⇒ nút quay lại chỉ mũi tên) | Dải lớp không ép tên bài về 0, không xếp dọc nhóm công cụ, không đẩy canvas/thanh phát khỏi khung; màn rộng và mô phỏng không có lớp giữ nguyên | vỏ → xưởng | `npx vitest run src/simulations/domains/geometry/scene3d-focus-mode.test.tsx -t "dải lớp gọn"` + `runs/classroom-band-fit/diagnostics/probe-class-band-v2.mjs` |
| Canvas vừa hình trên khổ hẹp + bước đang xem trong bảng (mobile-canvas-fit, D5) | `scene3d-playback.tsx` (`caoKhungVuaHinh` — khổ hẹp `KHO_HEP` = `(max-width: 48rem)`, cùng điểm gãy với bảng trong dòng chảy: canvas = rộng × tỉ lệ hình, ≤ chiều cao khả dụng, ≥ `CAO_KHUNG_MIN`; `tiLeHinh` theo cảnh, hiệu ứng bố cục chạy trước lần vừa khung; `dsBuocRef` — đổi bước ⇒ cuộn THÂN bảng «Các bước dựng» để mục bước đang xem còn trong vùng nhìn, không cuộn trang) + `scene3d-view.tsx` (`tiLeKhungHinh` — cùng điểm, phép xoay hiển thị `quayHienThi` và hướng `chonHuongNhin` với `vuaKhungRef` qua `cauTrucTheGioi`; `vuaKhungRef` gọi `chinhCo()` trước khi vừa khung) + `scene3d-camera.ts` (`tiLeHinhChieu` — cao/rộng hình chiếu song song, cùng cơ sở với `khungNhinSuPham`) | Hình ràng theo bề ngang: bỏ dải trắng trên/dưới, hình giữ cỡ; hình ràng theo chiều cao: giữ trọn phần khả dụng (không trần, không thu nhỏ); desktop không đổi; tỉ lệ chỉ theo cảnh ⇒ mở/đóng bảng, chọn, đổi bước không đổi canvas/camera | cảnh → DOM | `npx vitest run src/simulations/domains/geometry/scene3d-panels.test.tsx src/simulations/domains/geometry/scene3d-camera.test.ts` |
| Điện thoại ngang / màn rất thấp + khổ hẹp 360 px (phone-landscape-layout) | `styles/global.css` (`@media (orientation: landscape) and (max-height: 30rem)`: `.geo3d-player` lưới hai cột — canvas | cột điều khiển 10rem; `.geo3d-noi` ở ĐẦU cột, thanh điều khiển chừa `margin-top: 4.375rem` (hai nút xem), khe cột 4 px; `.geo3d-thanh` một dòng (`nowrap`, tên bài co và cắt «…»); ở khổ ≤ 48rem trả lại bố cục rộng: bảng nổi (`.geo3d-bang-noi*` `position: absolute`), nút nhóm một hàng; `@media (max-width: 48rem)` `.geo3d-btn` `padding-inline` hẹp — ba nút phát chung một hàng ở 360 px) + `scene3d-playback.tsx` (`NGANG_THAP` — cùng điều kiện với khối CSS; ở đó không vừa hình D5; `duoiKhung` — thanh nằm cạnh canvas thì không trừ khỏi chiều cao khả dụng) | Canvas giữ chiều cao (hình ràng theo chiều cao giữ cỡ), sàn 320 px giữ; điều khiển + hai nút xem luôn trong khung ở 844×390, 844×340, 667×375, 640×360; không phủ lên canvas; desktop/màn thấp/điện thoại dọc ≥ 390 px không đổi | DOM | `npx vitest run src/simulations/domains/geometry/scene3d-panels.test.tsx` |
| Bộ đo trình duyệt D5 (mobile-canvas-fit) | `frontend/scripts/check-mobile-layout.mjs` (đầu dò thật trên `dist/` (`--dist`), tám họ × điện thoại dọc 390×844 · 360×640 · điện thoại ngang 844×390 (giả lập cảm ứng) · màn thấp · desktop: độ lấp của hình (hộp nhãn điểm) theo chiều cao/ngang canvas và dải trắng; mở «Các bước dựng»/«Đại lượng» thì hình còn trọn trong khung nhìn và thấy bao nhiêu px thân bảng; chiều cao canvas + camera không đổi qua mở/đóng bảng, chọn, đổi bước; bước đang xem nằm trong thân bảng khi tua tới cuối; không cuộn ngang; nhãn còn trong canvas sau một cú xoay; phone-landscape-layout thêm khổ 667×375 và: ba nút phát + thanh trượt + «Các bước dựng» + hai nút xem trong khung nhìn, tua bước không cuộn trang, nhãn điểm/số đo trong canvas ở bước cuối, «Xem lại toàn hình» trả đúng camera ban đầu, ba bảng «Các bước dựng»/«Đại lượng»/«Đề bài» giữ hình + điều khiển + đầu bảng, xoay máy dọc ↔ ngang giữ bước/lựa chọn/camera; phán quyết `assessMobileLayout` trong file, ngưỡng `NGUONG_D5` đặt trước lượt đo «trước»; ghi `MOBILE_LAYOUT_PROBE.json` + ảnh theo `capture-policy.mjs`) | Lượt «trước» là cửa sổ chứng của bộ đo (đỏ đúng chỗ D5) | fixture → trình duyệt → JSON + ảnh | `node frontend/scripts/check-mobile-layout.mjs --fixture-root <inputs> --ra <dir> --anh <dir>` |
| Bộ đo trình duyệt W5 (regular-square-pyramid-w05) | `frontend/scripts/check-focus-mode.mjs` (đầu dò thật trên `dist/` (`--dist`), bảy họ × desktop 1440×900 · màn thấp 1366×650 · mobile 390×844: không `nav-bar`, không cuộn ngang, hàng trên không đè canvas, thanh điều khiển trong khung (desktop/thấp), ba menu bằng chuột + bàn phím (Escape, ↓, trả tiêu điểm, bấm ngoài), chú giải trong «Hiển thị», «Lưới nền», «Tách khối» theo cảnh, bước + lựa chọn + ma trận nhìn giữ qua menu · đổi cỡ · toàn màn hình, nút quay lại; ghi `W05_FOCUS_PROBE.json` + ảnh) + `compiler-scene-replay-lib.mjs` (`assessFocusMode`, `KHOANG_TRONG_DAY_TOI_DA`; `assessCssReadiness.toolbar_styled` thay `solution_styled`) + `compiler-scene-suite.mjs` (`solutionState` đọc bảng «Đại lượng» — `DOC_DAI_LUONG`; `menuItems`, `setMenuOpen`, `legendState`, `NHOM_CONG_CU`, `clickChip` qua menu; `setSolutionOpen`/`clickSolutionRow` ĐÃ GỠ) + `scene3d-playback-check.mjs`, `check-scene-controls.mjs`, `check-panels.mjs` (mở công cụ qua menu nhóm) + `backend/scripts/build_scene3d_visual_evidence.py` (`PANEL_STATES` chỉ còn `solution_causal_selected` = ảnh bảng «Đại lượng»; `HEADER_CSS` 72) | Mỗi lý do của `assessFocusMode` có ca tiêm lỗi ở node-test | fixture → trình duyệt → JSON + ảnh | `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Chóp tam giác đều · tứ diện đều (regular-triangular-pyramid-w01 · amendment §18) | `backend/app/simulation/semantic_program/shape_constraint.py` (`regular_triangular_pyramid`, `regular_tetrahedron`, `base_equilateral`, `edge_all`, `base_centre` cho đáy tam giác — `_KHOI_TU_DIEN` (CHỈ tứ diện ĐỀU), `_TAT_CA_CANH`, `_TAM_TAM_GIAC`, `_KIND_DOC_DEU`; `la_chop_tam_giac_deu` — MỘT thẩm quyền "chóp đều": đề nói, hoặc đáy đều + ba cạnh bên bằng nhau theo độ dài nguồn) + `assumption_gate.py` (`_khuon_chop_tam_giac_deu` = T8: đáy đều, đỉnh trên trọng tâm, nguồn chiều cao `height`/SG/cạnh bên/tứ diện, miền ℚ³ b² ∈ {2k², 6k²}, h² = 3t² ⇒ ngoài miền `TEMPLATE_NOT_REPRESENTABLE T8`; `_Khuon.can` — khuôn khác gặp kích thước căn ⇒ `TEMPLATE_NOT_REPRESENTABLE <khuôn>` ở đối chiếu chính tắc; T1–T7 so BÌNH PHƯƠNG) + `formation.py` (`phep_trong_tam` — trọng tâm theo TÊN phép dựng: giao hai trung tuyến / `divide_segment` 2/3; `_tam_day_deu` đáy tam giác) + `construction_binding.py` (`centroid` từ `base_centre` của bộ đọc, khớp `phep_trong_tam`) + `segment_relation.py` (`_SO_DO_DAI`, `_phan_do_dai`, `viet_do_dai` — độ dài nguồn `k√n`; `_do_dai_doan` chỉ hữu tỉ) + `grounding_gate.py` (① so chính xác cả GIVEN căn) + `postconditions.py` (`segment_length` so `square`) + `refusal_cause.py` (`sign`; `_TEN_SO_DO` thêm `base_equilateral`, `edge_all`) + `quantity_annotations.py` (`square` ở hai phép so độ dài) + `product_capability.py` (`regular_triangular_pyramid` `foundation_only`) | Đúng hoặc từ chối trong miền khai; toạ độ bố cục không thành dữ kiện; tâm theo danh tính | đề → bộ đọc → cổng route | `pytest tests/geometry/test_regular_triangular_pyramid.py -q` + `docs/evaluation/geometry/runs/regular-triangular-pyramid-w01/diagnostics/fault_injection_rtp_w01.py` |
| Lăng trụ xiên G04 (oblique-prism · amendment §19) | `backend/app/simulation/semantic_program/assumption_gate.py` (`_khuon_lang_tru_xien` = khuôn C1 **T9**: `prism` không `right_prism`/`cuboid`/`cube` + đúng một `line_perp_plane(T, F, đáy)` với F ≠ đỉnh tương ứng của T; đáy tam giác vuông / chữ nhật / vuông; chiều cao `height` / |TF| / cạnh bên h² = l² − |B₀F|²; nguồn lệch ⇒ `TEMPLATE_CONTRADICTION T9`, h² không là bình phương hữu tỉ ⇒ `TEMPLATE_NOT_REPRESENTABLE T9`; `_khuon_lang_tru(..., do_dai)`) + `geometry_compiler/compiler.py` (`SUPPORTED_FAMILY_OBLIQUE_PRISM` = `oblique_prism_volume`, `RangBuocObliquePrism`, `_co_chan_lech`, `_danh_gia_eligibility_oblique_prism`, `_bien_dich_oblique_prism`; trạng thái `UNSUPPORTED_IRRATIONAL_LAYOUT`; mã `OBLIQUE_FOOT_NOT_LOCATED`, `OBLIQUE_FOOT_NOT_UNIQUE`, `RIGHT_LATERAL_EDGE_FOR_OBLIQUE_PRISM`, `LATERAL_EDGE_HEIGHT_MISMATCH`, `LATERAL_EDGE_NOT_LONGER_THAN_FOOT_OFFSET`, `IRRATIONAL_HEIGHT`, `BASE_NOT_RECTANGULAR`) + `geometry_compiler/primitives.py` (`vector_from_points`, `translate_point` — ngoài `REGISTRY`, như `construct_polygon`) + `interpreter.py` (lời kể `assign … vector_from_points` = "Lấy vectơ AB.") + `product_capability.py` (`oblique_prism` `foundation_only`) | Đáy và đỉnh neo T do bố cục đặt (ℚ³, `LAYOUT_DERIVED`); đáy trên = `translate` theo vectơ B₀→T do kernel tính; chiều cao = `distance(T, mặt đáy)` do kernel đo; góc nghiêng / chân ở trung điểm ⇒ từ chối | hợp đồng → FactGraph → compiler (opt-in) · chương trình bất kỳ + đề → `assumption` | `pytest tests/geometry/test_oblique_prism.py -q` + `docs/evaluation/geometry/runs/oblique-prism/oracle.py` |
| Đáy đa giác theo chuỗi góc vuông G05 (general-polygon-base · amendment §20) | `backend/app/simulation/geometry/kernel.py` (`right_angle_chain_start`, `polygon_from_right_angle_chain`, `ERR_KHONG_LOI` = `POLYGON_CHAIN_NOT_CONVEX` — MỘT thẩm quyền bố cục cho cổng và compiler) + `semantic_program/shape_constraint.py` (`_HINH_THANG_VUONG`: `đáy (ABCD)? là hình thang vuông tại P và Q`, P, Q kề ⇒ hai `line_perp_line`) + `assumption_gate.py` (`_vuong_tai_dinh`, `_khuon_day_chuoi` = khuôn **T10**, chỉ thử khi T1/T2/T3–T6 `TEMPLATE_NOT_MATCHED`) + `geometry_compiler/compiler.py` (`SUPPORTED_FAMILY_POLYGON_PYRAMID`, `SUPPORTED_FAMILY_POLYGON_PRISM`, `RangBuocDaGiac`, `_goc_vuong_day`, `_danh_gia_eligibility_day_chuoi`, `_uu_tien_day_chuoi`, `_bien_dich_day_chuoi`; mã `BASE_RIGHT_ANGLE_CHAIN_MISSING`, `BASE_CHAIN_NOT_CONVEX`, `BASE_LENGTH_CONTRADICTS_CHAIN`, `BASE_RIGHT_ANGLE_CONTRADICTS_CHAIN`, `APEX_EDGE_CONTRADICTS_HEIGHT`) + `product_capability.py` (`right_angle_chain_base` `foundation_only`) | Đáy lồi k đỉnh = k − 2 góc vuông liên tiếp + k − 1 cạnh; chóp SX ⊥ đáy tại đỉnh bất kỳ, lăng trụ đứng (đáy trên = `translate` do kernel); chiều cao = khoảng cách tới mặt đáy, thể tích do kernel; một chuỗi câu lệnh cho mọi k | đề → bộ đọc → `assumption` · hợp đồng → FactGraph → compiler (opt-in) | `pytest tests/geometry/test_general_polygon_base.py -q` + `docs/evaluation/geometry/runs/general-polygon-base/oracle.py` |
| Kiểm an toàn grounding (geometry-grounding-safety · amendment §21) | `semantic_program/assumption_gate.py` (`MA_DE_MAU_THUAN` = `SOURCE_SHAPE_CONTRADICTS_COORDINATES`, `_KIEM_C0`, `_SO_DINH_C0`, `_hinh_binh_hanh`, `_mau_thuan_c0`; nhánh C0 của `kiem_gia_dinh`) + `route.py` (lời chặng `assumption`) + `refusal_cause.py` (`SOURCE`) + `learner_messages.py` (`_MSG_DE_MAU_THUAN_TOA_DO`) + `ai/pipeline.py` (`KHONG_SUA_NGUON`) + `geometry_compiler/compiler.py` (`_da_chung_minh_chu_nhat`, mã `BASE_RECTANGLE_NOT_PROVEN`) | C0 chỉ chứng nhận khi mọi quan hệ hình dạng đề nói (điểm có trong chương trình) đúng CHÍNH XÁC trên toạ độ đề cho; compiler không coi tứ giác chưa khai dạng là hình chữ nhật khi < 3 góc vuông kề | đề + chương trình → `assumption` · hợp đồng → compiler | `pytest tests/geometry/test_geometry_grounding_safety.py -q` + `docs/evaluation/geometry/runs/geometry-grounding-safety/oracle.py` |
| Kiểm khẳng định toàn khối C0 (c0-whole-solid-grounding · amendment §22) | `semantic_program/assumption_gate.py` (`_KIEM_C0` mở rộng: `right_prism`, `oblique_prism`, `cuboid`, `cube`, `cube_edge`, `regular_square_pyramid`, `regular_triangular_pyramid`, `regular_tetrahedron`, `edge_all`, `lateral_edge`, `apothem`, `base_centre`, `height_pyramid`/`height_prism`; trợ giúp `_phap_tuyen`, `_tam`, `_tinh_tien`, `_lang_tru_dung`, `_hop_chu_nhat`, `_chop_deu`, `_chieu_cao_sq`; bộ lọc `_LANG_TRU_C0`, `_CHOP_C0`, `_CO_GIA_TRI_C0`; `height` gắn khối có tên qua `_mau_thuan_c0`) | C0 chỉ chứng nhận khi mọi khẳng định toàn khối đề nói trên khối CÓ TÊN đúng chính xác trên toạ độ; cùng mã/đường từ chối §21 | đề + chương trình → `assumption` | `pytest tests/geometry/test_c0_whole_solid_grounding.py -q` + `docs/evaluation/geometry/runs/c0-whole-solid-grounding/oracle.py` |
| Bộ đọc chóp đều — hai lối viết (c0-whole-solid-reader) | `semantic_program/shape_constraint.py` (`_KHOI_CHOP` nhận `chóp đều X.Y`; `_KHOI_CHOP_DINH_DAY` = `chóp tứ/tam giác đều có đỉnh X và đáy Y`; `_cac_chop` dùng chung cho `doc_rang_buoc` và `_khoi_cua_du_kien`; `_CHOP_DEU`, `_PHU_DINH` — không phát khẳng định chóp đều sau "không phải (là)") | hai lối viết phát ĐÚNG tập ràng buộc của ký hiệu chuẩn `chóp tứ/tam giác đều X.Y` ⇒ §22 và C1 xử lý như ký hiệu chuẩn | đề → ràng buộc | `pytest tests/geometry/test_c0_whole_solid_reader.py -q` + `docs/evaluation/geometry/runs/c0-whole-solid-reader/oracle.py` |
| Gắn chóp đều không tên (unnamed-regular-pyramid-grounding · amendment §24) | `semantic_program/shape_constraint.py` (`ten_diem_khong_toa_do`, `_CHOP_DEU_KHONG_TEN` → `regular_*_pyramid ()`; `neu_khoi_da_dien` gồm MỌI chóp đều không tên — §25 chính sách A: không gắn được ⇒ `_nhan_khuon` trả "vertices are not fixed by the text") + `semantic_program/assumption_gate.py` (`_cach_doc_chop_khong_ten`, `_gan_chop`; dùng trong `kiem_gia_dinh` — C1, C0 "không cách đọc nào thoả", nhánh thiếu kích thước — và `do_luong_cua`) + `formation.py` (chịu `()`) | chóp đều không tên được gắn vào khối duy nhất của chương trình CHỈ khi đề không gọi tên điểm nào thiếu toạ độ, rồi KIỂM như `S.ABCD` | đề + chương trình → `assumption` | `pytest tests/geometry/test_unnamed_regular_pyramid_grounding.py -q` + `docs/evaluation/geometry/runs/unnamed-regular-pyramid-grounding/oracle.py` |
| Chóp lục giác đều (regular-hexagonal-pyramid · amendment §26 · G05) | `semantic_program/shape_constraint.py` (`regular_hexagonal_pyramid`, `base_regular_hexagon` trong `doc_rang_buoc`; `_KIND_DOC_DEU`) + `semantic_program/assumption_gate.py` (`la_chop_luc_giac_deu`, `kich_thuoc_t11`, `_khuon_chop_luc_giac_deu` = T11, nhánh lục giác của `do_luong_cua`, `_KIEM_C0["regular_hexagonal_pyramid"]`) + `product_capability.py` (`regular_hexagonal_pyramid`, foundation_only) | chóp lục giác đều trên khung affine, metric dẫn xuất từ b², h² của đề; C0 kiểm Euclid | đề + chương trình → `assumption` | `pytest tests/geometry/test_regular_hexagonal_pyramid.py -q` + `docs/evaluation/geometry/runs/regular-hexagonal-pyramid/oracle.py` |
| Lăng trụ tam giác đều / lục giác đều (regular-prisms · amendment §27 · G05) | `semantic_program/shape_constraint.py` (`_KHOI_LANG_TRU` nhận `lục giác`; `lăng trụ tam/lục giác đều X.Y` ⇒ `right_prism` + `base_equilateral`/`base_regular_hexagon`; `_DAY` nhận `lục giác đều`; cạnh đáy/cạnh bên của lăng trụ đều duy nhất) + `semantic_program/assumption_gate.py` (`_DAY_DEU`, `la_lang_tru_deu`, `kich_thuoc_t12`, `_khuon_lang_tru_deu` = T12 gọi từ `_khuon_lang_tru`, nhánh lăng trụ của `do_luong_cua`, `_gram_khung` dùng chung T8/T11/T12, `_KIEM_C0["base_regular_hexagon"]`, `_KIEM_C0["lateral_prism"]`) + `product_capability.py` (`regular_prism`, foundation_only) | lăng trụ đều trên khung affine, metric dẫn xuất từ b², h² của đề qua A, B, C, A′; C0 kiểm Euclid | đề + chương trình → `assumption` | `pytest tests/geometry/test_regular_prisms.py -q` + `docs/evaluation/geometry/runs/regular-prisms/oracle.py` |
| Xoay hiển thị đáy nghiêng (regular-triangular-pyramid-w01) | `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`dayVaDinhChop` — ĐỌC đáy vai `CONSTRUCT_BASE` + đỉnh của khối `PYRAMID_LIKE` duy nhất; `SceneObject.shape_class`) + `scene3d-camera.ts` (`huongLenHienThi` — pháp tuyến đáy về phía đỉnh, `null` khi đáy ngang) + `scene3d-view.tsx` (`qHienThi`/`qRef`, `xoay`; quaternion trên nhóm gốc + nhóm nhân chứng; nhãn, khung nhìn, lưới đi qua cùng phép xoay; `__geo3d_camera_snapshot.view_matrix_column_major` = view × model khi có xoay) | Toạ độ cảnh không đổi; camera z-up không đổi; đáy ngang ⇒ đồng nhất thức (họ cũ không đổi điểm ảnh) | cảnh → three | `npx vitest run src/simulations/domains/geometry/scene3d-camera.test.ts` |
| Giao diện liên quan (regular-triangular-pyramid-w01 · D1–D4) | `Scene3DExplorer.tsx` (D1: `laDaiLuong`, `doTren` — ô soi luôn có giá trị; không nguồn số ⇒ «Đo trên» từ `depends`) + `interaction-state.ts` (D2: `tangNhanManh` — chủ thể nhãn của đại lượng lên tầng `dich`; oracle harness `expectedCausalTiers` cùng luật) + `styles/global.css` (D3: `.geo3d-btn` inline-flex, khe 6 px) + `scene3d-playback.tsx` (D3: icon không dấu cách tay; D4: `loiKe` không in khi trùng tiêu đề) + `backend/.../scene3d.py` (D4: `_nhan_canh_thiet_dien` — "Giao tuyến của (α) với mặt SAB") | Không bịa công thức; nét khuất giữ; không xoá bước | cảnh → DOM | `npx vitest run src/simulations/domains/geometry/` · `pytest tests/geometry/test_shape_class_formation.py -k rtp` |
| Chính sách lưu ảnh (regular-triangular-pyramid-w01 · E) | `backend/scripts/prune_evidence_images.py` (giữ: đầu vào oracle + đầu ra bộ dựng + tập duyệt `inputs/REVIEW_SET.json` chọn trước + mọi ảnh của họ thất bại; bỏ phần còn lại, ghi sha256 ở `results/IMAGE_POLICY.json`; `--dry-run`) + `build_scene3d_visual_evidence.py` (`_mo`, `DA_DOC` → `results/EVIDENCE_IMAGE_INPUTS.json`) + họ thứ tám trong bộ đo (`generic-tier-a-scenarios.json` `regular_triangular_pyramid` + `served_fixtures` tứ diện; `validateSuiteManifest` 8 kịch bản; danh sách họ của W02/W04/W05/playback; `FAMILY_ORDER`, `TEN_PHUC_VU.regular_tetrahedron`) + `generate_generic_tier_a_fixtures.py` (sáu fixture họ mới) | Chụp vẫn là phép kiểm; chỉ LƯU giảm | run đo → ảnh | `pytest tests/test_prune_evidence_images.py -q` · `node --test frontend/scripts/compiler-scene-replay-lib.node-test.mjs` |
| Gỡ thẻ lời giải lặp (regular-square-pyramid-w05 · E) | `frontend/src/simulations/domains/geometry/scene3d-solution.tsx` đã gỡ (`Scene3DSolution`, `lopDongLoiGiai`, `CHU_GIAI_VAI_TRO` cũ; lớp `.geo3d-loi-giai`/`.geo3d-lg-*`) + `scene3d-playback.tsx` (`solutionOpen`/`onSolutionOpenChange` ĐÃ GỠ) + `Scene3DExplorer.tsx` (`moLoiGiai` ĐÃ GỠ — ô soi luôn mang công thức; bảng «Đại lượng»: `dongDaiLuong` = `label` backend + `ký hiệu = hienSo(exact, value)`, `lopDaiLuong` tô vai trò chuỗi nhân quả `tangNhanManh` như dòng lời giải W10) + `styles/global.css` (`.geo3d-dai-luong .geo3d-tree-item.la-*`, `.geo3d-dai-luong-ten/-so`, `.geo3d-chu-giai-hop`) | Mỗi đại lượng một mục ở «Đại lượng»; công thức + nguồn số ở ô soi khi chọn; chú giải màu trong menu «Hiển thị» | cảnh → DOM | `npx vitest run src/simulations/domains/geometry/scene3d-focus-mode.test.tsx src/simulations/domains/geometry/scene3d-geometry-timeline.test.tsx` |
| Kiểm trình duyệt W18 (§16.8 + đính chính Task 7) | `frontend/scripts/compiler-scene-replay-lib.mjs` (`KIEU_TU_CHOI_W18`, `expectedAnnotationIds(scene, step, {showAll, selectedId})`, `annotationWorldAnchor` neo `witness`, `assessShowAllIsolation({before, on, off, back, …})` — mốc là trạng thái TRƯỚC lần bấm đầu, `assessDashFollowsSpans` — mỗi đoạn phân loại khuất vẽ nét đứt ở mọi bước dựng (`DASH_DIFFERS_FROM_OCCLUSION`), `coherentFormulaText`, `assessDetailRegion`, `assessWitness`, `solutionRowOf`, `expectedSolutionRows` bỏ dòng `same_as` khi dòng chủ có mặt) + `compiler-scene-suite.mjs` (`formulaRegions`, `clickSolutionRow`, `setSolutionOpen`, `annotationsMustShow`; khối bật/tắt/bật "Hiện tất cả" → `show_all`; chọn từng đại lượng → `selected_<kind>` + ảnh phần tử ô soi `detail_<kind>`, đáp số có công thức tham chiếu thêm `detail_region_open` khi lời giải mở; `formation.dash_under_highlight`; lượt dương ném lỗi ⇒ `run_completed` FAIL + `run_error`, không chết cả suite; `solution_final` thu gọn, `solution_expanded` mọi cỡ; `runServed` kiểm nhân chứng) + `generic-tier-a-scenarios.json` (ba từ chối W18 + hai ca phục vụ trên mục `cross_section`) + `backend/scripts/generate_generic_tier_a_fixtures.py` (khối W18: năm fixture `w18_*` từ builder của `test_construction_binding`) | Oracle ĐỘC LẬP đọc payload, không nhập module trình bày | fixture → trình duyệt (`dist/`) → `BROWSER_EVIDENCE.json` | `node --test scripts/compiler-scene-replay-lib.node-test.mjs` · `pytest tests/geometry/test_generic_tier_a_fixture_generator.py -q` |
| Sheet W18 | `backend/scripts/build_scene3d_visual_evidence.py` (`TRANG_THAI_CHON`, `TRANG_THAI_CHI_TIET`, `STATE_TITLES` W18, `W17_STATES` = `show_all`/`causal_restored`, tên ô từ chối/phục vụ W18) | Ô "chọn từng loại đo" + ô soi trên sheet; ảnh lời giải mở trên desktop | ảnh trình duyệt → `images/<họ>/SHEET.png` | `pytest tests/geometry/test_scene3d_visual_evidence.py -q` |
| Chẩn đoán w18 (run) | `docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/` (`reproduce_construction_binding.py`, `construction_corpus_w18/build_corpus.py`, `construction_binding_census_w18.py`, `fault_injection_w18.py`, `run_fault_injections_w18.py`, `run_fault_injections_w18_frontend.mjs`, `diag_fw_single.mjs`, `proof_cache_row_w18.py`, `w18_gates.sh`, `build_manifest.py`) | Tái hiện qua `run_pipeline` (0 lượt gọi), corpus 23 hàng nhãn trước bản sửa, census W14–W18 (luật SHIP §9), tiêm lỗi backend (trong bộ nhớ) và frontend (worktree nháp; `diag_fw_single.mjs` chạy lại MỘT phép tiêm trình duyệt giữ toàn bộ stdout/stderr), chứng minh hàng cache, cổng danh tính, manifest run. Script từ chối ghi đè | → `CONSTRUCTION_BINDING_REPRODUCTION_*.json`, `CONSTRUCTION_BINDING_CENSUS_W18.json`, `CONSTRUCTION_BINDING_DECISION_W18.json`, `logs/FAULT_INJECTION_W18*.log`, `PROOF_CACHE_ROW_W18.json` | chạy script (lệnh ở docstring) |

### Coordinate-defined relation targets & frozen-evidence writer — w20 (2026-10-04)

Run `docs/evaluation/geometry/runs/w20-cleanup-premerge/`. Luật: `docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md` §17 (ghi SAU bản sửa; đăng ký trước bản sửa là nhãn `diagnostics/literal_target_corpus/LABELS.json`).

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Đích quan hệ đặt bằng toạ độ (§17) | `backend/app/simulation/semantic_program/construction_binding.py` (`DEFINED_BY_COORDINATES`, `MA_TOA_DO_THAY_DUNG` = `CONSTRUCTION_REPLACED_BY_COORDINATES`, `_DanhTinh.chuoi` — chuỗi `assign X = var Y` tới gốc, `goc_cua` = mắt cuối, `_DanhTinh.nguon` — khoá ký hiệu của RIÊNG một tên, `diem` = hợp `nguon` trên nhóm bí danh, `_DanhTinh.toa_do` — `point3` có giá trị không phải hạt giống, dùng `grounding_gate._is_seed`) + `route.py` (từ chối ở MỌI vùng) + `refusal_cause.py` (CONSTRUCTION) + `ai/pipeline.py` (`KHONG_SUA_NGUON`) + `learner_messages.py` (`_msg_toa_do_thay_dung`) | Tên mang đúng một ký hiệu đích của quan hệ §16.1, có toạ độ ở bất kỳ mắt nào của chuỗi bí danh (kể cả rồi mới dựng lại, kể cả lấy trùng một đỉnh đề cho) ⇒ `DEFINED_BY_COORDINATES`; không đọc giá trị toạ độ; thứ tự mã MISMATCHED → toạ độ → UNVERIFIED; chủ thể = [quan hệ đề, việc chương trình đã làm]; lời nói giới hạn kiểm chứng, không bảo sửa đề | chương trình + đề → route → envelope | `pytest tests/geometry/test_construction_binding_literal.py tests/geometry/test_construction_binding.py -q` |
| Đối soát đo trực tiếp không ghi bằng chứng đông cứng | `backend/scripts/reconcile_second_family_live_measurement.py` (`run_reconciliation(out_dir)` — thư mục ra BẮT BUỘC; từ chối `RECONCILIATION_DIR` và mọi thư mục bên trong; CLI `--out`) | Bốn output đi vào thư mục người gọi chọn; trường `note` của `SOURCE_EVIDENCE_INTEGRITY` phụ thuộc một file ngoài kho, nên chạy lại vào thư mục đông cứng là viết lại lịch sử | test (`tmp_path`) → so khớp | `pytest tests/geometry/test_second_family_live_measurement_reconciliation.py -q` |
| Chẩn đoán w20 (run) | `docs/evaluation/geometry/runs/w20-cleanup-premerge/diagnostics/` (`probe_literal_target.py` + `literal_target_corpus/LABELS.json`, `construction_binding_census_w20.py` (nhập nguyên census W18), `fault_injection_w20.py` + `run_fault_injections_w20.py` (FL1–FL9, FE1–FE3; `_tiem` của W15), `proof_cache_row_w20.py` (`corpus`/`envelopes`/`prove`), `scan_literal_then_construct.py`, `inventory_cleanup_w20.py`, `apply_cleanup_w20.ps1`) | Probe qua `run_pipeline` (chặng LLM đóng băng, 0 lượt gọi) với nhãn ghi trước bản sửa; census so từng hàng với W18; tiêm lỗi trong bộ nhớ (FE trỏ thư mục đông cứng sang bản sao tạm); chứng minh hàng cache; quét chương trình đã lưu; kiểm kê dọn dẹp có kiểm cơ giới, xoá theo đường dẫn chính xác có kiểm lại SHA-256. Script từ chối ghi đè | → `results/LITERAL_TARGET_PROBE_*.json`, `diagnostics/CONSTRUCTION_BINDING_{CENSUS,DECISION}_W20.json`, `results/logs/FAULT_INJECTION_W20*.log`, `diagnostics/PROOF_CACHE_ROW_W20.json`, `diagnostics/LITERAL_THEN_CONSTRUCT_SCAN.json`, `inventory/CLEANUP_INVENTORY.json`, `inventory/DELETION_LOG.json` | chạy script (lệnh ở docstring) |

### Docs history split, refusal card — run cuboid-final-review (2026-10-05)

Run `docs/evaluation/geometry/runs/cuboid-final-review/` — lượt chốt của việc `cuboid-visual-semantic-closure`, không
đánh số wave (`docs/evaluation/RUN_NAMING.md`).

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Thẻ từ chối §17 | `construction_binding.py` (vế sau của chủ thể ở thể bị động, không kèm tên: `được đặt bằng toạ độ` / `được lấy trùng với điểm A`) + `backend/app/learner_messages.py` (`_msg_toa_do_thay_dung`: "Hệ chưa kiểm chứng được ‹quan hệ›, vì điểm này ‹cách› thay vì dựng từ quan hệ trong đề. Hệ tạm dừng để tránh đưa ra kết quả chưa kiểm chứng."; không còn `_DUOI_LOI_HE`) + `frontend/src/core/types.ts` (`AnalysisUnsupported.reason_code`, chỉ để chọn nhãn) + `frontend/src/components/SimulationWorkspace.tsx` (`UnsupportedNotice`: `reason_code` = `CONSTRUCTION_REPLACED_BY_COORDINATES` ⇒ loại vấn đề "chưa kiểm chứng được phép dựng", đọc TRƯỚC `refusal_cause`) | Toạ độ có thể đúng ⇒ nói CHƯA KIỂM CHỨNG, không nói "dựng lệch", không bảo sửa đề, không hứa gửi lại sẽ sửa được; tên và quan hệ đọc từ `reason_subjects`; mã không lên màn hình; nhãn của ca lệch (MISMATCHED) và chưa đối chiếu (UNVERIFIED) giữ nguyên | route → envelope → thẻ từ chối | `pytest tests/geometry/test_construction_binding_literal.py -q -k "chu_the or bien_pipeline or loi_ghep"` · `npx vitest run src/components/refusal-contract.test.tsx` |
| Kiểm thẻ từ chối trên trình duyệt | `frontend/scripts/compiler-scene-suite.mjs` (`runNegative`, `runServed` nay export; kỳ vọng tuỳ chọn `problem_label` = chữ của dòng "Loại vấn đề") + run `diagnostics/refusal_fixtures_cfr.py` (ca corpus đóng băng qua `run_pipeline`, kiểm mã và lời trước khi ghi) + `diagnostics/browser_refusal_cfr.mjs` | Ba ca mã `CONSTRUCTION_REPLACED_BY_COORDINATES` cùng đối chứng lệch / chưa đối chiếu / được phục vụ, hai khổ đã đăng ký, bản dựng production; không đo lại sáu họ | fixture → trình duyệt → `results/` + `images/` | `npm run build` rồi `node …/diagnostics/browser_refusal_cfr.mjs --cases <dir> --images <dir> --report <file>` |
| Tách lịch sử nguyên văn + kiểm kê tài liệu | run `diagnostics/split_history_cfr.py` (`--plan` · `--apply` · `--verify`) + `diagnostics/inventory_docs_cfr.py` | Khối lịch sử cắt từ blob `4048ff83`, chép nguyên văn vào `docs/legacy/*_INFORMATICS_ERA.md` và `CODE_INDEX_REMOVED_ENTRIES.md`; kiểm kê mọi file `docs/` (hàng theo file + nhóm bằng chứng) | tài liệu sống → legacy; kho → `inventory/` | `split_history_cfr.py --verify` |
| Chẩn đoán còn lại của run | run `diagnostics/cache_decision_cfr.py` (đọc envelope trước/sau của công cụ W20 `proof_cache_row_w20.py`; NO_BUMP chỉ khi mọi envelope được phục vụ trùng byte và lời từ chối chỉ khác `reason_subjects`) · `diagnostics/cfr_gates.sh` (cổng danh tính và toàn vẹn trong worktree sạch, khuôn `w20_gates.sh`, thêm kiểm `docs/legacy` và `split --verify`) · `diagnostics/build_manifest.py` (MANIFEST.json: sha256 cơ sở LF, producer, trạng thái đo) | Bằng chứng của quyết định cache và của lượt kiểm chứng `a1c53cdb` | run → `results/` | `bash …/cfr_gates.sh <sha> 4048ff83` từ gốc một worktree sạch |

### Hybrid V2 asked-line naming, line–plane / plane–plane distance, NL evaluation harness — run hybrid-v2-nl-certificates-e2e (2026-10-27)

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| D-10 asked-line naming | `backend/app/ai/function_route.py::_dich_khoang_cach_diem_duong` | Presentation only: a served point–line distance is named by the asked line (`d(S, BD)`, label, notation, formula, final step) read from the planner's `distance(point,line)` certificate; the foot H stays the construction step (`… nên d(S, BD) = SH`). Renamed only when H carries a verified `perpendicular_witness` from that very point; line order is the order the quote wrote | `run_function_route` after `_gan_nhan_chung_duong_cao_chinh_xac` → scene3d | `backend/tests/geometry/test_point_line_distance_presentation.py` · `frontend/scripts/b3-distance-browser-e2e.mjs` (`expected_goal_notation` → `goal_named_as_asked`) |
| Base-side wording | `backend/app/simulation/geometry_functions/registry.py::_C_DAY` | The square base's side clause takes the connectors of `_CANH_SAU_DAY` (`, cạnh 4` · `với cạnh` · `và có cạnh` · `có độ dài cạnh bằng`); a different edge, disjunction, inequality, approximation, symbol or second role number still refuses | `kiem_nguon` number binding (`_lien_ket_cau`) | `backend/tests/geometry/test_base_side_wording_variants.py` |
| Line–plane / plane–plane distance | `backend/app/simulation/geometry_functions/registry.py` (`ask_distance_line_plane`, `ask_distance_planes`, `provider_offered=False`) · `planner.py` (distance dispatch) · `typed_fact_next_bridge.py::_distance_question` · `engine.py` (`_kc2_duong_mat`, `_kc2_mat_mat`, `_det_gram`) | `/2` distance goals `{line, plane}` / `{plane1, plane2}`; the kernel measures exactly (0 when the objects meet); the engine cross-checks with an independent Gram-determinant formula and refuses `ENGINE_SELF_CHECK_FAILED` on disagreement. Route A surface unchanged | `/2` → bridge → planner → engine → `/4` | `backend/tests/geometry/test_typed_fact_next_v2_line_plane_distance.py` · browser corpus `docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/tools/make_line_plane_corpus.py` |
| NL evaluation scorer + runner | `backend/scripts/nl_eval_scoring.py` · `backend/scripts/run_nl_eval_offline.py` | Dataset protocol checks (`validate_dataset`, `claim_ceiling`, `dataset_sha256`), exact-value key (G05 idea, rewritten), layer scorers (entity · facts · provenance · goal), outcome classifier (correct/incorrect served/refused + `EXTRACTION_FAILURE`), `StopPolicy`, GOLD and STRESS arms; no transport, `--live` → `LIVE_PROVIDER_GO_REQUIRED` | dataset JSON → `run_hybrid_offline` with an injected extractor → report JSON | `backend/tests/geometry/test_nl_eval_scoring.py` |
| Protocol, audit, DEV dataset | `docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/protocol/NL_EVAL_PROTOCOL.md` · `docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/protocol/HOLDOUT_AUTHORING_BRIEF.md` · `docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/audit/NL_GAP_MATRIX.md` · `docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/inputs/build_dev_dataset.py` | Protocol v1, holdout request for an independent author, gap matrix, builder of the DEV_AUTHORED wording dataset (`SAME_AGENT`, not independent) | builder → `inputs/nl_dev_authored.json` → runner | `backend/tests/geometry/test_nl_eval_scoring.py` |

### Coordinated Integration — Simulation-First Architecture & Per-Role Projection (`simulation-first-coordinated-integration`, 2026-12-07)

Run `docs/evaluation/geometry/runs/simulation-first-coordinated-integration/` (`docs/evaluation/geometry/runs/simulation-first-coordinated-integration/REPORT.md`).

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Server per-role student projection (`F6`) | `backend/app/ai/response_projection.py` (`STUDENT_PROJECTION_VERSION`, `ANSWER_DISCLOSURE_POLICY_STUDENT`, `project_api_response_for_role`, `resolve_audience_for_role`, `resolve_audience_for_session`) + `backend/app/accounts/policy.py` (`can_view_internal_answers`) | Fail-closed server projection stripping final numeric answers and worked-solution keys for `guest`, `student`, `pending_teacher`, `pending_activation`, `suspended`, `share_viewer`, and unknown roles across `/api/analyze`, `/api/history`, `/api/library`, and `/api/sharing` while keeping canonical envelopes unpoisoned in `SimulationCache` | route/persistence responses → projected HTTP payload | `pytest tests/geometry/test_simulation_first_and_coordinated_integration.py -q` |
| Simulation-First & cross-layer `F1–F5` closure | `backend/app/ai/adapter4_route.py` · `backend/app/simulation/construction/presentation_adapter.py` (`L496`, `L3592-3600`, `L3798-3806`) · `backend/tests/geometry/test_simulation_first_and_coordinated_integration.py` | Pure construction (`F1`), oblique prism projection (`F2`), primed section labels (`F3`), illustrative Simulation-First mode without fabricated answers (`F4`), unnamed curved solids & frustum fail-closed (`F5`), and Step 4B student-bundle / `'O'` witness / Step-0 collision fixes (`CPPFV_IH_09`) | Kernel/Planner → `Scene3D` + student bundle | `pytest tests/geometry/test_simulation_first_and_coordinated_integration.py tests/test_cppfv_presentation_policy.py -q` |
| History upsert serialization & preview adapter | `frontend/src/state/history.ts` (`pendingServerUpserts`) · `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` · `frontend/src/simulations/domains/geometry/construction-plan-bundle.ts` | Serializes `PATCH /api/history/{id}` behind in-flight `POST /api/history` upserts (`404` race closure) and adapts `SIMULATION_FIRST_ILLUSTRATIVE` / multi-plan UI state | Browser workspace → `/api/history` + WebGL preview | `npx vitest run src/state/history.test.ts src/components/adapter4-consumer.test.tsx` |

### Goal-Driven Construction & Final Integrated Qualification (`goal-driven-construction-final-qualification`, 2026-12-07)

Run `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/` (`docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/REPORT.md`).

| Thành phần | Path | Purpose · authority | Producer → consumer | Verify |
|---|---|---|---|---|
| Witness-only Goal-Driven planner & L3 replay | `backend/app/simulation/construction/operators.py` (`evaluate_goal_if_witnessed`, `_witness_only_result`, `answer_exact_extra`) · `backend/app/simulation/construction/verifier.py` (`verify_full_proof_and_scene`) · `backend/app/simulation/construction/integration.py` (`_agreement`, `_hook_work`) · `backend/app/simulation/geometry_functions/engine.py` (`_Dung._skip_scalar_answers`, `ask_section_area`) | Eliminates mandatory scalar answer evaluation when `compute_scalar_answer=False` while preserving structural witness metadata (`kind`, `section_type`, `circle_key`) for `construct_curved_section` / `construct_sphere_plane_circle`, coprime illustrative engine coordinates without `asks`, and L3 `strict_node_replay=True` | `DynamicConstructionPlanner` → `operators.py` → `verifier.py` → `integration.py` | `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_d_causal_verification.py` · `pytest -c backend/pytest.ini -q backend/tests/geometry/test_cicesq_consolidation_and_capability.py` |
| Unread clause diagnostic root mapping | `backend/app/ai/local_failure_diagnostics.py` (`DEPENDS_ON_UNREAD_CLAUSE`) | Classifies blocked clauses whose dependency chain ends in goal types as `DEPENDS_ON_UNREAD_CLAUSE` for semantic failure diagnostics | local parser / clause diagnostics → refusal telemetry | `pytest -c backend/pytest.ini -q backend/tests/geometry/test_semantic_failure_diagnostics.py` |
| Integrated Qualification & Audit Suite (`Workstreams D–M`) | `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_d_causal_verification.py` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_e_rel98_preservation.py` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_f_model1_h2h.py` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_h_zero_leakage.py` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_i_final_e2e.mjs` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_j_docker_check.py` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_k_integrity_audit.py` · `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/tools/run_workstream_m_integrity.py` | End-to-end verification across `15/15` causal goal families, `Rel98` (`Prospective_75` / `Holdout_150` / `CPPFV 17+3`), 4-arm Model 1 H2H, 16-check role zero-leakage, 16-case live Chromium E2E, Linux `4c/4G --network none` Docker container (`910.28 MiB`), `Legacy-13` (`H-1` unopened), and Candidate 167 prep | Qualification harness → `REPORT.md` & `run.json` | `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/REPORT.md` |
