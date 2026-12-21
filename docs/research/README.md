# research/ — nghiên cứu, khoá luận, bài báo

> Tài liệu **viết** (khác bằng chứng đo ở `../evaluation/`). Luật trích dẫn ở
> [`thesis/THESIS_REFERENCES.md`](thesis/THESIS_REFERENCES.md) áp dụng cho **mọi** file trong thư mục này: không trích
> theo tiêu đề, không bịa DOI, preprint không trình bày như bài đã phản biện, không suy *"Không"* từ im lặng.

## Dùng chung

| file | vai trò |
|---|---|
| [`CLAIM_EVIDENCE_MAP.md`](CLAIM_EVIDENCE_MAP.md) | **thẩm quyền duy nhất**: tuyên bố ↔ bằng chứng ↔ giới hạn, mức, mục dùng được |
| [`GEOMETRY_CURRICULUM_COVERAGE.md`](GEOMETRY_CURRICULUM_COVERAGE.md) | độ phủ chương trình hình học THPT (snapshot 2026-09-04; `backend/tests/geometry/test_curriculum_coverage.py` đọc) |
| [`RESEARCH_GAP_AND_CONTRIBUTIONS.md`](RESEARCH_GAP_AND_CONTRIBUTIONS.md) | khoảng trống nghiên cứu và đóng góp |
| [`LITERATURE_COMPARISON_MATRIX.md`](LITERATURE_COMPARISON_MATRIX.md) | so sánh công trình liên quan |
| [`SYSTEMATIC_LITERATURE_GAP_SYNTHESIS.md`](SYSTEMATIC_LITERATURE_GAP_SYNTHESIS.md) + `systematic_literature_*.json` | tổng hợp tài liệu có hệ thống, dữ liệu máy và nhật ký tìm kiếm |
| [`RELATED_WORK_SEARCH_PROTOCOL.md`](RELATED_WORK_SEARCH_PROTOCOL.md) | phương pháp tìm công trình liên quan |
| [`HYBRID_ARCHITECTURE_EVALUATION_PROTOCOL.md`](HYBRID_ARCHITECTURE_EVALUATION_PROTOCOL.md) + manifest | tiền đăng ký đánh giá kiến trúc lai (chưa chạy) |
| [`LLM_ONLY_PAIRED_BASELINE_COLLECTION_PREREGISTRATION.md`](LLM_ONLY_PAIRED_BASELINE_COLLECTION_PREREGISTRATION.md) + registry | tiền đăng ký baseline cặp. Bộ thu thập lịch sử nằm ở `52205f45f^:backend/scripts/collect_llm_only_paired_baseline.py` |

Hai tiền đăng ký niêm phong giữ đường dẫn nguyên bản. Dùng tên hiển thị của liên kết làm đường dẫn tương đối từ gốc kho.
Mã thu thập, test fake transport và bộ định tuyến `LLM_ONLY` ở cây `52205f45f^`. Manifest prism đã chuyển vào
`1e73a6d12:tests/fixtures/geometry/probes/photo-problem-to-scene/primitive-compiler-second-family-selection/SECOND_FAMILY_MANIFEST.json` (và bộ fixture hiện hành tại [`backend/tests/fixtures/`](../../backend/tests/fixtures/)).
Manifest pilot của bài chóp có thể đọc bằng `git show 95656fa4d^:docs/evaluation/geometry/photo-problem-to-scene/primitive-compiler-ab-benchmark/PRIMITIVE_COMPILER_AB_MANIFEST.json`.

## [`thesis/`](thesis/) — khoá luận

| file | vai trò |
|---|---|
| [`thesis/THESIS_DRAFT.md`](thesis/THESIS_DRAFT.md) | bản thảo chính (cập nhật lần cuối 2026-09-09; chưa phản ánh w09–w18) |
| [`thesis/CHAPTER_4_RESULTS_AND_DISCUSSION.md`](thesis/CHAPTER_4_RESULTS_AND_DISCUSSION.md) · [`thesis/CHAPTER_5_CONCLUSION_AND_LIMITATIONS.md`](thesis/CHAPTER_5_CONCLUSION_AND_LIMITATIONS.md) | kết quả lượt nghiệm thu cuối và giới hạn tương ứng, bổ sung cho bốn lượt lịch sử trong bản thảo |
| [`thesis/THESIS_ARCHITECTURE.md`](thesis/THESIS_ARCHITECTURE.md) | kiến trúc hệ đóng băng 2026-09-02 cho chương thiết kế; hệ **hiện tại** ở [`../architecture/overview.md`](../architecture/overview.md) |
| [Công trình liên quan](thesis/THESIS_DRAFT.md#18-công-trình-liên-quan) · [`thesis/references_geometry_systems.bib`](thesis/references_geometry_systems.bib) | phần khảo sát trong bản thảo và nguồn BibTeX |
| [`thesis/THESIS_REFERENCES.md`](thesis/THESIS_REFERENCES.md) · [`thesis/THESIS_CITATION_MATRIX.md`](thesis/THESIS_CITATION_MATRIX.md) · [`thesis/THESIS_REFERENCE_NEEDS.md`](thesis/THESIS_REFERENCE_NEEDS.md) | luật trích dẫn + danh mục, ma trận trích dẫn, nhu cầu tài liệu |
| [`thesis/THESIS_DEMO.md`](thesis/THESIS_DEMO.md) | kịch bản trình bày demo |
| [Hồ sơ hình](thesis/figures/FIGURE_MANIFEST.md) | SVG/PNG, xuất xứ, chú thích và cách dựng lại |
| [`thesis/THESIS_SUBMISSION_CHECKLIST.md`](thesis/THESIS_SUBMISSION_CHECKLIST.md) | checklist nộp |

## [`paper/`](paper/) — bài báo & Đối chứng Chuỗi Bước Dựng

- [`paper/PUBLICATION_READINESS_ASSESSMENT.md`](paper/PUBLICATION_READINESS_ASSESSMENT.md) — đánh giá sẵn sàng bài báo (`system/demo` vs hội nghị chính cần thêm mẫu độc lập `H-1`).
- **Đối chứng phương pháp sinh chuỗi bước dựng (từ nhánh `research/construction-sequence-evaluation`):** tách biệt 4 độ dài dựng (số phép toán nội bộ, số bước toán học, số đối tượng phụ và số bước trình bày), đối chứng baseline xếp hạng thủ công nhãn-bất-biến `B2a/B2b` (`backend/scripts/handcrafted_ranking_eval.py`) và kiểm chứng tính không dư thừa qua phép loại bỏ từng bước (`backend/scripts/construction_quality.py`).

## Bằng chứng & Đánh giá Hiện hành

Kết quả đối soát mẫu số, cổng kiểm chuẩn và hướng dẫn tái lập nằm tập trung tại [`../evaluation/results.md`](../evaluation/results.md) và [`../evaluation/reproducibility.md`](../evaluation/reproducibility.md).
