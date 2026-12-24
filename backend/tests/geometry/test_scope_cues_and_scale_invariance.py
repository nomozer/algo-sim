# -*- coding: utf-8 -*-
"""Bảng manh mối của cổng phạm vi phải PHỦ tập đề.

`hp_a03_007` từng chết ở cổng phạm vi **2/2 lượt**. Đề nói *"Chứng minh MPNQ là
**hình bình hành**"* — không có chữ "song song" nào — nên bảng manh mối không
tới được nghĩa vụ `parallel`, `co_duong_thuc_thi` trả False, và cổng chặn. Trớ
trêu: chính bài ấy đã mang `phep_chuyen` ghi rõ
`parallelogram(M,P,N,Q) ⇒ MP ∥ NQ và PN ∥ MQ`.

─── VÌ SAO DẪN TỪ POOL, KHÔNG CHÉP TAY ───────────────────────────────────

Một danh sách manh mối viết tay sẽ lệch khỏi tập đề đúng ở bài tiếp theo.
Test dưới quét **mọi bài `accepted` của pool** và đòi manh mối tới được đúng
nghĩa vụ mà `oracle_result` khai. Thêm đề mới mà quên dạy cách nói của nó là
ĐỎ ngay, không phải đỏ ở một lượt đo đã tiêu quota.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.simulation.semantic_program.domain_profile import (
    DOMAIN_NGOAI_PHAM_VI,
    _MANH_MOI_NGHIA_VU,
    co_duong_thuc_thi,
    detect_domain,
    nghia_vu_ung_vien,
)
from app.simulation.semantic_program.geometry_obligations import (
    GEOMETRY_CHECKERS,
)

ROOT = Path(__file__).resolve().parents[3]
GEO = ROOT / "docs" / "evaluation" / "geometry"


def _pool_tang_a() -> list[dict]:
    p = json.loads((GEO / "holdout" / "pool.json").read_text(encoding="utf-8"))
    return [c for c in p["cases"]
            if c.get("status", "accepted") == "accepted" and c.get("oracle_result")]


def test_manh_moi_PHU_moi_bai_tang_A_cua_pool():
    """Dẫn từ dữ liệu, không từ danh sách. Đây là test đã bắt `hp_a03_007`."""
    thieu = [(c["case_id"], c["slot"], next(iter(c["oracle_result"])))
             for c in _pool_tang_a()
             if next(iter(c["oracle_result"]))
             not in nghia_vu_ung_vien(c["problem_text"])]
    assert not thieu, f"bảng manh mối không tới được nghĩa vụ: {thieu}"


@pytest.mark.parametrize("de", [
    "Cho tứ diện ABCD. Gọi M, N, P, Q lần lượt là trung điểm của AB, CD, BC, "
    "AD. Chứng minh MPNQ là hình bình hành.",
    "Cho hình chóp S.ABCD. Chứng minh tứ giác MNPQ là hình thoi.",
    "Cho hình lăng trụ ABC.A'B'C'. Chứng minh ABB'A' là hình chữ nhật.",
])
def test_HINH_BINH_HANH_va_ho_hang_deu_toi_duoc_parallel(de):
    """Hình bình hành · thoi · chữ nhật · vuông đều có hai cặp cạnh đối song
    song **theo định nghĩa SGK** — không phải một định lý phải chứng minh."""
    assert "parallel" in nghia_vu_ung_vien(de), de
    assert co_duong_thuc_thi(de, "hinh_hoc"), de


@pytest.mark.parametrize("de", [
    "Viết chương trình tính diện tích hình chữ nhật.",
    "Viết chương trình kiểm tra một tứ giác có phải hình vuông không.",
    "Cho mảng các hình bình hành, viết thuật toán đếm số hình có diện tích lớn "
    "hơn 10.",
])
def test_tu_vung_MOI_khong_keo_de_TIN_HOC_sang_hinh_hoc(de):
    """Nửa kia của phép mở: thêm `hình chữ nhật`/`hình vuông` vào manh mối mà
    kéo nhầm đề Tin học thì đổi một lỗi lấy một lỗi khác."""
    assert detect_domain(de) == DOMAIN_NGOAI_PHAM_VI, de
    assert not co_duong_thuc_thi(de, detect_domain(de)), de


def test_moi_khoa_manh_moi_deu_co_CHECKER():
    """Thêm manh mối cho nghĩa vụ không có checker là MỞ NĂNG LỰC lén."""
    assert set(_MANH_MOI_NGHIA_VU) <= set(GEOMETRY_CHECKERS)
