# -*- coding: utf-8 -*-
"""Cổng phạm vi có HAI vế.

Bài A10 (góc đường–mặt) từng chết ở **vế thứ hai** của cổng phạm vi,
`GATE_NOT_SIMULATION_SUITABLE`, vì chỉ vế `domain_scope` được miễn.
`REQUIRES_SIMULATION` = {INTERACTIVE_MODEL, INTERACTIVE_ARTIFACT,
MEANINGFUL_TRACE} không có nhãn nào cho một bài hình học tĩnh, nên phán quyết
của mô hình KHÔNG mang thông tin.

─── LUẬT MIỄN LÀ LUẬT DƯƠNG ──────────────────────────────────────────────

Không miễn theo *"là hình học ⇒ luôn mô phỏng được"*. Luật âm ấy miễn dựa
trên việc bài KHÔNG thuộc môn khác, nên nó thả đề ngoài năng lực đi sâu vào
tầng sinh rồi hỏng ở một cổng khó đọc hơn nhiều.

`co_duong_thuc_thi` đòi **bằng chứng dương**: đề ánh xạ được tới một nghĩa vụ
CÓ CHECKER thật. Khoá bảng manh mối dẫn từ `GEOMETRY_CHECKERS`, nên thêm một
manh mối cho nghĩa vụ không có checker là mở năng lực — và test dưới bắt.
"""
from __future__ import annotations

import pytest

from app.simulation.error_codes import ErrorCode
from app.simulation.semantic_program.domain_profile import (
    DOMAIN_HINH_HOC,
    DOMAIN_NGOAI_PHAM_VI,
    _MANH_MOI_NGHIA_VU,
    co_duong_thuc_thi,
    detect_domain,
    nghia_vu_ung_vien,
)
from app.simulation.semantic_program.geometry_obligations import (
    GEOMETRY_CHECKERS,
)

#: Đề DEV có năng lực — phải qua CẢ HAI vế cổng.
CO_NANG_LUC = (
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh 2. Tính góc giữa hai đường thẳng "
     "AC và B'C'.", "angle"),
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh 2. Tính góc giữa đường thẳng AC' "
     "và mặt phẳng (ABCD).", "angle"),
    ("Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2, SA vuông góc với đáy "
     "và SA = 2. Chứng minh BD vuông góc với SC.", "perpendicular"),
    ("Cho tứ diện ABCD. Gọi M, N là trung điểm AB, CD. Chứng minh MN song "
     "song với mặt phẳng (ACD).", "parallel"),
    ("Cho hình chóp S.ABC có SA vuông góc với đáy, SA = 3. Tính khoảng cách "
     "từ S đến mặt phẳng (ABC).", "distance"),
    ("Cho hình chóp S.ABC có đáy vuông tại A, AB = 3, AC = 4, SA = 2 và SA "
     "vuông góc với đáy. Tính thể tích khối chóp.", "volume"),
)

#: Đề Tin học mượn từ vựng hình học — KHÔNG được kéo sang hình học.
TIN_HOC = (
    "Viết chương trình tính thể tích hình chóp tam giác đều.",
    "Viết chương trình nhập vào toạ độ các đỉnh của một hình lập phương và "
    "tính khoảng cách giữa hai đỉnh xa nhau nhất.",
    "Cho mảng các điểm, viết thuật toán đếm số cặp vuông góc với gốc toạ độ.",
)


@pytest.mark.parametrize("de,kind", CO_NANG_LUC)
def test_de_CO_NANG_LUC_qua_ca_HAI_ve_cong(de, kind):
    assert detect_domain(de) == DOMAIN_HINH_HOC, de
    assert kind in nghia_vu_ung_vien(de), de
    assert co_duong_thuc_thi(de, DOMAIN_HINH_HOC), de
    # Cả hai mã lỗi của cổng đều phải được miễn.
    for ma in (ErrorCode.GATE_OUT_OF_SCOPE,
               ErrorCode.GATE_NOT_SIMULATION_SUITABLE):
        mien = (detect_domain(de) == DOMAIN_HINH_HOC
                and ma in (ErrorCode.GATE_OUT_OF_SCOPE,
                           ErrorCode.GATE_NOT_SIMULATION_SUITABLE)
                and co_duong_thuc_thi(de, DOMAIN_HINH_HOC))
        assert mien, f"{ma.value} vẫn phủ quyết: {de}"


@pytest.mark.parametrize("de", TIN_HOC)
def test_de_TIN_HOC_KHONG_bi_keo_sang_hinh_hoc(de):
    """Phủ quyết Tin học đứng trước danh từ khối — bảo vệ ở tầng miền, nên
    `co_duong_thuc_thi` không bao giờ được gọi tới cho nhóm này."""
    assert detect_domain(de) == DOMAIN_NGOAI_PHAM_VI, de
    assert not co_duong_thuc_thi(de, detect_domain(de)), de


#: Đề HÌNH HỌC nhưng NGOÀI năng lực — phải fail-closed ở cổng, không đi sâu.
#:
#: ⚠️ **Một mục đã RỜI khỏi danh sách này 2026-09-07** (`SCOPE_GATE_QUANTITY_
#: OBLIGATION_CLUE_REPAIR_AND_ELLIPSE_CONFIRMATION`): *"Cho hình nón có bán
#: kính đáy 3 và đường sinh 5. Tính diện tích xung quanh của hình nón."*
#:
#: Nó **chưa bao giờ** ngoài năng lực. Hệ tính đúng `S_xq = πrl = 15π` —
#: `check_lateral_area` + `BANG_PHEP_DO["lateral_area"]` + `KHOI_CONG.
#: dien_tich_mat_cong` đều có từ lâu. Nó nằm ở đây vì **cổng phạm vi từ chối
#: nó**, và cổng từ chối vì bảng manh mối thiếu `lateral_area` — tức danh sách
#: này đang mô tả một lỗ của cổng chứ không mô tả năng lực của hệ.
#:
#: Bài học ghi lại: một danh sách *"ngoài năng lực"* dẫn từ hành vi của cổng là
#: một vòng lặp — cổng sai thì danh sách sai theo, và cả hai cùng xanh.
#: Hai mục còn lại đứng vững vì lý do THẬT: chúng không hỏi một nghĩa vụ nào có
#: checker (một cái hỏi *phương trình*, một cái hỏi *hình chiếu để vẽ*).
NGOAI_NANG_LUC = (
    "Trong không gian Oxyz, viết phương trình mặt phẳng đi qua ba điểm "
    "A(1;0;0), B(0;2;0), C(0;0;3).",
    "Cho hình lập phương ABCD.A'B'C'D'. Hãy vẽ hình chiếu của nó lên một mặt "
    "phẳng theo phương chiếu AC'.",
)


def test_de_TUNG_bi_xep_nham_NGOAI_nang_luc_nay_DI_VAO_duoc():
    """Chống tái phát cho chính lỗi phân loại vừa sửa.

    Nếu ai đó đưa bài này về `NGOAI_NANG_LUC` lần nữa, test này ĐỎ và nói ra
    con số mà hệ tính được.
    """
    from fractions import Fraction as F

    from app.simulation.geometry import curved as CV
    from app.simulation.geometry.exact import Vec3
    from app.simulation.geometry.radical import display

    de = ("Cho hình nón có bán kính đáy 3 và đường sinh 5. Tính diện tích "
          "xung quanh của hình nón.")
    assert de not in NGOAI_NANG_LUC
    assert co_duong_thuc_thi(de, detect_domain(de)) is True
    non = CV.CurvedSolid("cone", Vec3(F(0), F(0), F(0)),
                         Vec3(F(0), F(0), F(4)), Vec3(F(3), F(0), F(0)))
    assert display(CV.dien_tich_mat_cong(non)) == "15π"


@pytest.mark.parametrize("de", NGOAI_NANG_LUC)
def test_de_HINH_HOC_NGOAI_nang_luc_van_bi_chan(de):
    """Fail-closed giữ nguyên. Đây là chỗ luật DƯƠNG khác luật ÂM: *"là hình
    học ⇒ luôn mô phỏng được"* sẽ thả cả ba đề này đi sâu vào tầng sinh."""
    assert not co_duong_thuc_thi(de, detect_domain(de)), de


def test_bang_manh_moi_KHONG_mo_nang_luc():
    """Mọi khoá phải có checker thật. Thêm khoá không checker = mở năng lực."""
    assert set(_MANH_MOI_NGHIA_VU) <= set(GEOMETRY_CHECKERS), \
        set(_MANH_MOI_NGHIA_VU) - set(GEOMETRY_CHECKERS)


def test_khong_manh_moi_thi_KHONG_mien():
    """Fail-closed ở cả ba chỗ: sai miền · không manh mối · rỗng."""
    assert not co_duong_thuc_thi("", DOMAIN_HINH_HOC)
    assert not co_duong_thuc_thi("Cho hình lập phương ABCD.A'B'C'D'.",
                                 DOMAIN_HINH_HOC)
    assert not co_duong_thuc_thi(
        "Cho hình chóp S.ABC. Tính thể tích.", DOMAIN_NGOAI_PHAM_VI)
