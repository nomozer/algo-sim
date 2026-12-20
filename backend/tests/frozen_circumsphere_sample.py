"""Bài 11 trước C178 — cảnh mặt cầu ngoại tiếp dựng bằng ba mặt phẳng trung trực, đóng băng.

C178 (construction-quality, Owner yêu cầu — RULES §11) rút bài mẫu thư viện
``chop-mat-cau-ngoai-tiep`` về MỘT mặt phẳng trung trực (bỏ M_AB/M_AD/mp_tt_AB/mp_tt_AD).
Các test bộ sửa bước dựng kiểm việc sửa và dựng lại cục bộ trên cấu trúc ba mặt phẳng, nên đọc
cảnh ấy từ fixture đóng băng thay vì bài mẫu thư viện đang sống: bản chiếu học sinh (dùng chung
với frontend, như ``advanced-geometry-samples.json``) hoặc bản nội bộ đủ đáp án (như
``build_all_advanced_samples()``).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

SLUG = "chop-mat-cau-ngoai-tiep"
FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend/src/simulations/domains/geometry/__fixtures__/circumsphere-three-bisector-planes.fixture.json"
)

INTERNAL_FIXTURE = Path(__file__).resolve().parent / "fixtures/circumsphere_three_bisector_planes_internal.json"


def frozen_circumsphere_sample(*, internal: bool = False) -> dict:
    sample = json.loads((INTERNAL_FIXTURE if internal else FIXTURE).read_text(encoding="utf-8"))["sample"]
    assert sample["id"] == SLUG
    return sample


def with_frozen_circumsphere(items, *, internal: bool = False):
    """Thay bài 11 thư viện bằng bản đóng băng; các bài khác giữ nguyên."""
    frozen = frozen_circumsphere_sample(internal=internal)
    return [copy.deepcopy(frozen) if isinstance(x, dict) and x.get("id") == SLUG else x for x in items]
