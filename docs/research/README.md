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
| [`LLM_ONLY_PAIRED_BASELINE_COLLECTION_PREREGISTRATION.md`](LLM_ONLY_PAIRED_BASELINE_COLLECTION_PREREGISTRATION.md) + registry | tiền đăng ký baseline cặp; `backend/scripts/collect_llm_only_paired_baseline.py` đọc registry |

Ngoại lệ đã ghi: [`RECTANGULAR_BASE_PYRAMID_COMPILER_VERTICAL_SLICE.md`](RECTANGULAR_BASE_PYRAMID_COMPILER_VERTICAL_SLICE.md)
là **báo cáo wave** (bằng chứng) do wave của nó đặt ở đây; giữ đường dẫn theo luật bất biến của bằng chứng, không phải
tài liệu nghiên cứu.

Hai tiền đăng ký niêm phong — `HYBRID_ARCHITECTURE_EVALUATION_PROTOCOL.md` và
`LLM_ONLY_PAIRED_BASELINE_COLLECTION_PREREGISTRATION.md` — giữ nguyên byte, nên 9 link của chúng vẫn là đường dẫn tuyệt
đối theo máy (`file:///d:/Documents/projects/algo-sim/…`). Bỏ tiền tố ấy là ra đường dẫn trong kho; chữ hiển thị của
mỗi link đã ghi sẵn đường dẫn đó (ghi nhận 2026-10-05, `cuboid-final-review`).

## [`thesis/`](thesis/) — khoá luận

| file | vai trò |
|---|---|
| [`thesis/THESIS_DRAFT.md`](thesis/THESIS_DRAFT.md) | bản thảo chính (cập nhật lần cuối 2026-09-09; chưa phản ánh w09–w18) |
| [`thesis/CHAPTER_4_RESULTS_AND_DISCUSSION.md`](thesis/CHAPTER_4_RESULTS_AND_DISCUSSION.md) · [`thesis/CHAPTER_5_CONCLUSION_AND_LIMITATIONS.md`](thesis/CHAPTER_5_CONCLUSION_AND_LIMITATIONS.md) | chương 4–5 viết riêng (bản thảo có **hai thân Chương 4 rời nhau** — hợp nhất là việc của wave viết bản thảo) |
| [`thesis/THESIS_ARCHITECTURE.md`](thesis/THESIS_ARCHITECTURE.md) | kiến trúc hệ đóng băng 2026-09-02 cho chương thiết kế; hệ **hiện tại** ở [`../architecture/overview.md`](../architecture/overview.md) |
| [`thesis/RELATED_WORK_DRAFT.md`](thesis/RELATED_WORK_DRAFT.md) · [`thesis/references_geometry_systems.bib`](thesis/references_geometry_systems.bib) | công trình liên quan — bản thứ hai bên cạnh `THESIS_DRAFT` §1.8 |
| [`thesis/THESIS_REFERENCES.md`](thesis/THESIS_REFERENCES.md) · [`thesis/THESIS_CITATION_MATRIX.md`](thesis/THESIS_CITATION_MATRIX.md) · [`thesis/THESIS_REFERENCE_NEEDS.md`](thesis/THESIS_REFERENCE_NEEDS.md) | luật trích dẫn + danh mục, ma trận trích dẫn, nhu cầu tài liệu |
| [`thesis/THESIS_DEMO.md`](thesis/THESIS_DEMO.md) | kịch bản trình bày demo |
| [`thesis/THESIS_FIGURE_CAPTURE_PLAN.md`](thesis/THESIS_FIGURE_CAPTURE_PLAN.md) · [`thesis/figures/`](thesis/figures/FIGURE_MANIFEST.md) | kế hoạch chụp hình và hình (SVG/PNG + nhật ký chụp) |
| [`thesis/THESIS_SUBMISSION_CHECKLIST.md`](thesis/THESIS_SUBMISSION_CHECKLIST.md) | checklist nộp |

## [`paper/`](paper/) — bài báo & Đối chứng Chuỗi Bước Dựng

- [`paper/PUBLICATION_READINESS_ASSESSMENT.md`](paper/PUBLICATION_READINESS_ASSESSMENT.md) — đánh giá sẵn sàng bài báo (`system/demo` vs hội nghị chính cần thêm mẫu độc lập `H-1`).
- **Đối chứng phương pháp sinh chuỗi bước dựng (từ nhánh `research/construction-sequence-evaluation`):** tách biệt 4 độ dài dựng (số phép toán nội bộ, số bước toán học, số đối tượng phụ và số bước trình bày), đối chứng baseline xếp hạng thủ công nhãn-bất-biến `B2a/B2b` (`backend/scripts/handcrafted_ranking_eval.py`) và kiểm chứng tính không dư thừa qua phép loại bỏ từng bước (`backend/scripts/construction_quality.py`).

## Bằng chứng & Đánh giá Hiện hành

Kết quả đối soát mẫu số, cổng kiểm chuẩn và hướng dẫn tái lập nằm tập trung tại [`../evaluation/results.md`](../evaluation/results.md) và [`../evaluation/reproducibility.md`](../evaluation/reproducibility.md).
