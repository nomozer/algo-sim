# Kế Hoạch Thực Thi — Model 1 Phase 12: Live Semantic Validation & Simulation Integration

- **Run ID:** `model1-live-semantic-simulation-integration`
- **Nhánh SS1:** `feat/model1-development-optimization` (`start_commit = cccfca2262b2e948d699554505bdcfec15125acb`)
- **Mặc định sản phẩm bảo toàn (`active_model.json` `acbec944…` nguyên vẹn):** `AxoV10-R + P8-S` (`compact_tuple_v10`)
- **Cấu hình phát triển thử nghiệm opt-in cho Phase 12:** `AxoP11R2Mixed-Q5_K_M.gguf` (`c8fdc5b7…`) + `compact_clause_refs_v2` (`r2`) + `P11-Hybrid`
- **Snapshot SS2 đối chứng:** Historical `fc9a4bf662` (`5ffac1e8…`) + Latest verified UCP `9a7c73c5e` (chỉ đọc qua `git archive`)
- **Ngân sách external AI:** `0` (`ALLOW_LIVE_AI=0`)

## Lộ Trình Workstreams A → L

1. **Workstreams A & K (Baseline Audit & Storage Lifecycle):** Xác minh lại toàn bộ trạng thái Git, worktree, tiến trình, SHA model/manifest và toàn bộ metric + 9 giới hạn của Phase 11; phân loại tài sản và thu hồi an toàn artifact tái tạo được/state thừa sau 2026-12-05 (giữ nguyên mọi tài sản `PROTECTED` / `RESEARCH_COMPARATOR`).
2. **Workstreams B, C & H (Simulation-First Contract, Qualify Without Numeric Answers & Student Disclosure Audit):** Kiểm toán 15 họ mục tiêu trên 7 tầng, chứng minh dựng hình không cần đáp số số học trên 4 nhóm (gồm 6 đề mẫu §6), và kiểm toán `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `/api/analyze`, cache, history, share, export, client state và RBAC.
3. **Workstreams D & F (Khóa Corpora, Trace Lỗi, Sửa Nguyên Nhân Gốc & Unit Tests):** Khóa `inputs/phase12-acceptance-criteria.json`, `inputs/phase12-development-diagnostic.json` (`holdout_p11` tái phân loại `EXPOSED_DIAGNOSTIC_DEVELOPMENT`) và `inputs/phase12-live-acceptance.lock.json` (`24` đề THPT mới, `HUMAN_REVIEW_PENDING`); truy vết tầng lỗi đầu tiên và sửa dứt điểm nguyên nhân gốc trong phạm vi SS1 (gồm nối `wire_format`/`recovery_mode` + cách ly cache SQLite trong `hybrid_offline.py` và các lỗi trích xuất/normalizer/parser tổng quát được).
4. **Workstreams E & J (Live Browser E2E & Performance):** Build `frontend/dist` tươi và chạy Playwright Headless Chromium + backend `uvicorn` thật + `AxoP11R2Mixed-Q5_K_M` thật (cô lập trên port riêng, không đụng phiên đang chạy trên `3000`/`8000`) cho đủ `24` đề acceptance + replay cache hit/miss, kiểm tra `Scene3D`, các bước dựng hình và phân tách độ trễ từng tầng.
5. **Workstreams G & I (Dual SS2 Replay, P11 Q5 Direct Legacy/Generalization & Linux 4C4G):** Replay `git archive` bất biến `fc9a4bf662` và `9a7c73c5e` (kèm 7 ca `midpoint_construction` `MISSING_GOAL`); đánh giá trực tiếp `AxoP11R2Mixed-Q5_K_M` trên `IP3-41`, `Prospective-75_text`, kiểm kê đủ `13` suite dài lịch sử, kiểm thử bất biến biến thể, và kiểm chuẩn Docker `4 vCPU / 4 GiB / --network none`.
6. **Workstreams K (sau dọn) & L (Readiness, Report 25 câu §18 & Commit `OWNER_REVIEW`):** Hoàn thiện [MODEL1_PHASE12_REPORT.md](MODEL1_PHASE12_REPORT.md), quyết định theo 5 nhãn §19, cập nhật index, vượt toàn bộ cổng kiểm (`pytest`, `audit_docs_information_architecture.py`, `freeze --verify-historical`, `check_publication_safety.py`), commit trên nhánh SS1 và **dừng tại `OWNER_REVIEW`**.
