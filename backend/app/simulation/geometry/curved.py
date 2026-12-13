# -*- coding: utf-8 -*-
"""KHỐI CONG CÓ BIÊN — cầu · trụ · nón trên MỘT nền chung, chính xác tuyệt đối.

Phase 2 của `docs/CURVED_GEOMETRY_FOUNDATION_DESIGN.md`.

─── VÌ SAO KHÔNG PHẢI QUADRIC ─────────────────────────────────────────────

Một mặt bậc hai tổng quát `xᵀAx + bᵀx + c = 0` biểu diễn được cả ba hình, và
vẫn là lựa chọn **sai** ở đây, vì hai lý do đo được:

**① Quadric mất BIÊN.** Hình trụ hữu hạn *không phải* một quadric — quadric cho
một ống vô hạn. Muốn có KHỐI thì vẫn phải kèm mô tả biên, tức đã là biểu diễn
này rồi, chỉ khoác một cái áo phức tạp hơn.

**② Quadric mất DANH TÍNH THAM SỐ.** Từ `A, b, c` muốn biết *"đây là trụ, bán
kính r, chiều cao h"* phải chéo hoá, mà trị riêng của ma trận hữu tỉ **không
hữu tỉ**. Tầng đo sẽ phải suy lại thứ constructor vốn đã biết — đúng lối kho
này đã gỡ hai lần (`producer`-sniffing ở frontend, bảng `TU_PHEP_DUNG`).

`V = πr²h` cần `r` và `h` **được gọi tên**, không cần một phương trình.

─── PHÁT HIỆN TRUNG TÂM: KHAI BẰNG BA ĐIỂM, KHÔNG BẰNG (TRỤC, BÁN KÍNH) ────

Khai `(trục d, bán kính r)` thì để dựng bất cứ thứ gì trên vành phải tìm
`v ⊥ d` với `|v| = r`. Với `d = (1,1,1)` vectơ vuông góc hữu tỉ gần nhất có
`|v| = √2` — **vô tỉ**. Thiết diện qua trục lập tức rời ℚ³.

Khai bằng **ba điểm hữu tỉ** — đúng thành ngữ mà IR đã dùng cho đa diện — thì
mọi thứ ở lại ℚ³, **kể cả khi bán kính vô tỉ và trục xiên**:

    trụ (O,O′,A) = ((0,0,0), (0,0,2), (1,0,0))
      chữ nhật qua trục:  (1,0,0) (−1,0,0) (−1,0,2) (1,0,2)   ← toàn hữu tỉ
    trục XIÊN (1,2,2), A = (2,−1,0):  r = √5 VÔ TỈ mà mọi ĐỈNH vẫn hữu tỉ

Bán kính được phép vô tỉ vì nó là **đại lượng ĐO**, đi qua `sqrt_rational` ở
đúng biên đo — y hệt `distance_sq`. Toạ độ thì không bao giờ.

Hệ quả: **thiết diện qua trục KHÔNG cần phép dựng mới.** Điểm xuyên tâm đối
`B = 2O − A` là `divide_segment(A, O, ratio="2")`; nối `S, A, B` là
`construct_polygon`; đo là `measure area` của Phase 1. Ba phép đã có.

─── ĐIỀU MODULE NÀY CỐ Ý KHÔNG LÀM ────────────────────────────────────────

**Không sinh ĐIỂM trên mặt cong.** Giao một *đường thẳng* với mặt cong cho
`t = (−B ± √Δ)/2A`, và toạ độ giao điểm rơi vào `ℚ(√Δ)³` mà `Vec3` không chở
nổi. Đó là ràng buộc cứng hơn "chưa có mặt", và nó quyết định toàn bộ hình
dáng của v1. Yêu cầu phép ấy ⇒ **từ chối có mã**, không bao giờ xấp xỉ nghiệm.

**Không có kiểu conic.** Mặt phẳng xiên cắt trụ/nón cho elip; nó nằm ngoài bao
đóng v1 và bị từ chối bằng một mã nói đúng *"ngoài bao đóng"*, không phải một
mã nói *"khối hỏng"*.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Callable, Optional, Sequence

from . import metric as _m
from .exact import GeometryError, Line3, Plane3, Point3, Vec3, det3
from .kernel import (
    intersect_line_plane,
    intersect_plane_plane,
    midpoint,
    plane_through_point_perpendicular_to,
    project_point_onto_plane,
)
from .radical import (
    ExactNumber,
    Radical,
    display,
    multiply,
    radical,
    sqrt_rational,
    times_rational,
)

__all__ = [
    "Circle3",
    "CurvedSolid",
    "GOC_CANONICAL",
    "HUONG_TRUC_CANONICAL",
    "KHOI_CONG",
    "KhoiCong",
    "PI",
    "ERR_KHOI_CONG_HONG",
    "ERR_LOAI_KHOI_LA",
    "ERR_KHONG_CAT",
    "ERR_TIEP_XUC",
    "ERR_NGOAI_BAO_DONG",
    "ERR_KHONG_DO_DUOC",
    "intersect_plane_curved",
    "the_tich",
    "dien_tich_mat_cong",
    "ban_kinh",
    "binh_phuong_ban_kinh",
    "ERR_BAN_KINH_NGOAI_MIEN",
    "ERR_KHONG_NGOAI_TIEP",
    "circumscribed_sphere",
    "ERR_TIEP_XUC_DUONG_SINH",
    "intersect_plane_curved_planar_section",
]

# ── MÃ LỖI ────────────────────────────────────────────────────────────────
#
# Tách riêng khỏi mã của `section.py` có chủ đích. `MALFORMED_SOLID` nói *"khối
# này hỏng"*; một mặt phẳng xiên cắt một hình trụ HOÀN TOÀN LÀNH LẶN thì khối
# không hỏng — chỉ là kết quả nằm ngoài thứ v1 biểu diễn được. Dùng lại mã cũ
# ở đây là lặp đúng lỗi mà `SECTION_COPLANAR_EDGE_GAP` đã phải đi sửa.

#: Ba điểm neo không dựng nên một khối cong (vành trùng tâm, trục suy biến,
#: vành không vuông góc trục). Đây là **khối hỏng thật**.
ERR_KHOI_CONG_HONG = "MALFORMED_CURVED_SOLID"
#: `kind` không có trong `KHOI_CONG`. Không bao giờ tới được từ IR (lược đồ đã
#: đóng enum), nên nó canh đường gọi thẳng từ mã.
ERR_LOAI_KHOI_LA = "UNKNOWN_CURVED_KIND"
#: Mặt phẳng không chạm khối.
ERR_KHONG_CAT = "CURVED_PLANE_DOES_NOT_CUT"
#: Mặt phẳng TIẾP XÚC — giao là một ĐIỂM, không phải đường tròn.
ERR_TIEP_XUC = "CURVED_PLANE_TANGENT"
#: Mặt phẳng tiếp xúc dọc MỘT ĐƯỜNG SINH của trụ hoặc nón.
ERR_TIEP_XUC_DUONG_SINH = "CURVED_TANGENT_GENERATRIX"
#: Giao tồn tại nhưng không phải đường tròn (elip, conic, thiết diện qua trục).
#: **Khối không hỏng** — v1 không biểu diễn được kết quả.
ERR_NGOAI_BAO_DONG = "CURVED_SECTION_OUTSIDE_V1_CLOSURE"
#: Đại lượng không định nghĩa được cho loại khối này (vd chiều cao của khối cầu).
ERR_KHONG_DO_DUOC = "CURVED_MEASURE_UNDEFINED"
#: Bán kính khai thẳng nằm ngoài miền số: không dương, hoặc bình phương của nó
#: không hữu tỉ (bán kính có chứa π). **Không** phải "khối hỏng" — nó là biên
#: của MIỀN SỐ, và nói đúng tên biên là điều kiện để vòng sửa hành động được.
ERR_BAN_KINH_NGOAI_MIEN = "CURVED_RADIUS_OUTSIDE_DOMAIN"

#: `π` như một số chính xác. Dựng qua `radical()` để nó chính tắc như mọi số
#: khác — không có một hằng số π riêng ở đâu trong hệ.
PI: ExactNumber = radical(1, 1, 1)


# ── CIRCLE3 ───────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Circle3:
    """Đường tròn trong không gian: tâm ℚ³ · pháp tuyến ℚ³ · **bình phương**
    bán kính hữu tỉ.

    Giữ `radius_sq` chứ không giữ `radius` là cùng một mẹo mà `distance_sq` đã
    dùng từ đầu: bán kính có thể vô tỉ, bình phương của nó thì không. Nhờ vậy
    một đường tròn giao tuyến là **hoàn toàn chính xác trong ℚ** — và chỉ tới
    biên ĐO mới có một phép căn.

    `radius_sq > 0` là bất biến, không phải một phép kiểm phòng xa: `radius_sq
    == 0` nghĩa là hình ấy **là một điểm**, và trả về một `Circle3` bán kính 0
    là nói dối về kiểu. Đường sinh ra nó (`intersect_plane_curved`) từ chối ca
    tiếp xúc và chỉ sang `project_onto` — phép dựng ĐÚNG cho một điểm.
    """

    center: Point3
    normal: Vec3
    radius_sq: Fraction

    def __post_init__(self) -> None:
        if self.normal.is_zero():
            raise GeometryError(
                ERR_KHOI_CONG_HONG, "đường tròn cần pháp tuyến khác vectơ không")
        if self.radius_sq <= 0:
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                f"bán kính² phải dương, nhận {self.radius_sq} — một hình bán "
                "kính 0 là một ĐIỂM, không phải đường tròn")


# ── THẨM QUYỀN DUY NHẤT CỦA LOẠI KHỐI CONG ───────────────────────────────
@dataclass(frozen=True)
class KhoiCong:
    """Một loại khối cong: cần neo nào, kiểm gì, đo bằng công thức nào.

    ⚠️ **Đây là thẩm quyền DUY NHẤT.** Thẩm định, phép đo, chiếu cảnh và đặt
    tên đều tra bảng này; không tầng nào được mọc thêm một dãy
    `if ball / if cylinder / if cone` của riêng nó. Thêm một hình sau này =
    thêm **một hàng**, không thêm một module.
    """

    kind: str
    #: Khối này có điểm thứ hai trên trục không? Cầu thì không.
    co_truc: bool
    #: Danh từ tiếng Việt — dùng cho tên hiển thị. Thuộc về bảng này vì nó là
    #: metadata của LOẠI, và tách nó ra là dựng thẩm quyền thứ hai.
    danh_tu: str
    #: Tên của "mặt cong" theo cách SGK gọi, cho `lateral_area`.
    ten_mat_cong: str
    #: Vai của điểm thứ hai, cho thông báo lỗi đọc được.
    vai_dinh: str
    #: Loại này có được khai bằng **tâm + bán kính** thay cho một điểm vành
    #: không? (2026-09-04)
    #:
    #: Là một CỘT của bảng chứ không phải một phép so `kind == "ball"` ở tầng
    #: trên: `test_04c` cấm mọi tầng ngoài file này mọc nhánh theo tên hình, và
    #: cấm đúng — bản điều phối thứ hai là thứ trôi. Thêm hình thứ tư = thêm
    #: một hàng, và hàng ấy tự khai luôn nó nhận cách khai nào.
    #:
    #: ⚠️ **MỞ CHO CẢ BA từ `CURVED_CONSTRUCTION_GROUNDING_FOUNDATION`**
    #: (2026-09-05). Bản trước để trụ/nón `False` và gọi đó là quyết định
    #: phạm vi — *"lớp bài ấy đã có đường diễn đạt chạy được"*. Lượt V3
    #: held-out chứng minh câu ấy **SAI**: đường duy nhất cho trụ/nón là
    #: `rim_point`, tức một điểm trên vành đáy, mà đề SGK **không bao giờ đặt
    #: tên** cho điểm ấy — nên grounding gate chặn mọi cách khai nó, kể cả
    #: cách DỰNG. 0/6 ca trụ+nón đi qua được.
    khai_bang_ban_kinh: bool
    #: Khối này có cần một chiều cao VÔ HƯỚNG khi dựng bằng pose canonical
    #: không? Cầu thì không — bán kính đã xác định trọn hình.
    can_chieu_cao: bool
    #: Nghĩa vụ `area` của khối này THỰC RA là lượng đo nào — hoặc `None` nếu
    #: `area` không có nghĩa cho nó.
    #:
    #: ⚠️ Chỉ **khối cầu** có giá trị, và lý do là hình học chứ không phải tiện
    #: lợi: mặt cầu **không có đáy**, nên "diện tích mặt cầu" và "diện tích mặt
    #: cong" là CÙNG MỘT số, `4πR²`. Trụ và nón thì `S_tp = S_xq + S_đáy` — hai
    #: số khác nhau, và gộp chúng là nói dối về hình học.
    #:
    #: Là một CỘT của bảng vì họ hình là thứ quyết định, và `MemoryType` một
    #: mình KHÔNG đủ: cầu, trụ, nón dùng chung `curved_solid`, nên quyết định
    #: bằng kiểu bộ nhớ sẽ kéo cả trụ lẫn nón vào theo.
    nghia_vu_area_la: Optional[str]
    #: Khối này có được dựng bằng **pose canonical** không, tức khi đề chỉ cho
    #: vô hướng và **không đặt tên điểm nào**.
    #:
    #: Pose canonical là một lựa chọn HỆ QUY CHIẾU, không phải một dữ kiện.
    #: Nó không vào bộ nhớ ngữ nghĩa dưới bất kỳ cái tên nào, nên không phép
    #: đo hay quan hệ nào lấy nó làm chứng cứ được — đó là điều kiện để nó
    #: không thành một cửa rửa năng lực.
    cho_pose_canonical: bool
    #: `khoi → thể tích`, chính xác.
    the_tich: Callable[["CurvedSolid"], ExactNumber]
    #: `khoi → diện tích mặt cong`, chính xác.
    mat_cong: Callable[["CurvedSolid"], ExactNumber]


def _the_tich_cau(s: "CurvedSolid") -> ExactNumber:
    """`V = (4/3)πR³`.

    `R³ = R²·R = q·√q` với `q = radius_sq` hữu tỉ, nên tích ở lại dạng
    `he·π·√can` — **không** bao giờ phải bình phương một đại lượng chứa π.
    """
    q = s.radius_sq
    return multiply(times_rational(sqrt_rational(q), q * Fraction(4, 3)), PI)


def _mat_cau(s: "CurvedSolid") -> ExactNumber:
    """`S = 4πR² = 4πq` — hữu tỉ nhân π, luôn MỘT hạng tử."""
    return multiply(Fraction(4) * s.radius_sq, PI)


def _the_tich_tru(s: "CurvedSolid") -> ExactNumber:
    """`V = πr²h = π·q·√(h²)` — một căn duy nhất."""
    return multiply(times_rational(sqrt_rational(s.height_sq), s.radius_sq), PI)


def _mat_tru(s: "CurvedSolid") -> ExactNumber:
    """`S_xq = 2πrh = 2π√(q·h²)` — tích DƯỚI một dấu căn, nên vẫn một hạng tử.

    Nhân hai căn rồi mới lấy căn (`√q·√h² = √(q·h²)`) là điều kiện để kết quả
    ở lại trong miền: giữ chúng tách ra thì đây là tích hai căn thức, thứ miền
    số cố ý không nhận.
    """
    return multiply(times_rational(sqrt_rational(s.radius_sq * s.height_sq), 2), PI)


def _the_tich_non(s: "CurvedSolid") -> ExactNumber:
    """`V = (1/3)πr²h`."""
    return multiply(
        times_rational(sqrt_rational(s.height_sq), s.radius_sq * Fraction(1, 3)), PI)


def _mat_non(s: "CurvedSolid") -> ExactNumber:
    """`S_xq = πrl` với `l² = r² + h²` ⇒ `= π√(q·(q + h²))` — một căn."""
    q = s.radius_sq
    return multiply(sqrt_rational(q * (q + s.height_sq)), PI)


#: BA HÀNG. Thêm hình thứ tư = thêm hàng thứ tư.
#: POSE CANONICAL — hệ quy chiếu TRÌNH BÀY, không phải dữ kiện của đề.
#:
#: Dùng khi đề chỉ cho vô hướng và không đặt tên điểm nào. Hai hằng số này là
#: một lựa chọn hệ trục, và chúng phải **tất định** (cùng đề ⇒ cùng pose, mọi
#: lượt replay) và **hữu tỉ** (toạ độ ở lại ℚ³).
#:
#: ⚠️ Chúng KHÔNG bao giờ vào bộ nhớ ngữ nghĩa dưới một cái tên. Đó là toàn bộ
#: lý do chúng an toàn: không tên ⇒ không `distance(O, X)` nào viện được tới,
#: nên chúng không thể biến thành chứng cứ cho một phép đo.
GOC_CANONICAL = Point3(Fraction(0), Fraction(0), Fraction(0))
HUONG_TRUC_CANONICAL = Vec3(Fraction(0), Fraction(0), Fraction(1))

KHOI_CONG: dict[str, KhoiCong] = {
    k.kind: k for k in (
        KhoiCong("ball", False, "Khối cầu", "mặt cầu", "",
                 True, False, "lateral_area", True, _the_tich_cau, _mat_cau),
        KhoiCong("cylinder", True, "Hình trụ", "mặt xung quanh", "tâm đáy trên",
                 True, True, None, True, _the_tich_tru, _mat_tru),
        KhoiCong("cone", True, "Hình nón", "mặt xung quanh", "đỉnh",
                 True, True, None, True, _the_tich_non, _mat_non),
    )
}
#: `typed-fact-next/2` solid type of revolution → its kind HERE (the source contract writes "sphere"). Route D /4 reads
#: every per-kind fact from `KHOI_CONG` through this map, so no other layer branches on a kind name (hybrid-master).
LOAI_TU_NGUON = {"sphere": "ball", "cylinder": "cylinder", "cone": "cone"}


# ── KHỐI CONG ─────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class CurvedSolid:
    """Khối cong có biên, khai bằng **ba điểm neo hữu tỉ đã được dựng**.

        ball      (I,  —,  A)   tâm · điểm trên mặt
        cylinder  (O,  O′, A)   tâm đáy · tâm đáy kia · điểm trên vành đáy
        cone      (O,  S,  A)   tâm đáy · đỉnh · điểm trên vành đáy

    Mọi tham số (bán kính, chiều cao, trục) **dẫn xuất** từ ba điểm ấy và không
    được lưu trùng: một sự thật, một chỗ. Chúng là `@property` tính lại mỗi lần
    — phép tính là vài phép nhân hữu tỉ, và cái giá ấy rẻ hơn nhiều so với một
    trường có thể lệch khỏi các điểm sinh ra nó.
    """

    kind: str
    anchor: Point3
    apex_or_top: Optional[Point3]
    rim_point: Optional[Point3] = None
    #: HAI CÁCH KHAI BÁN KÍNH, và đúng một cái được dùng mỗi lần.
    #:
    #: `rim_point` là cách gốc: bán kính DẪN XUẤT từ một điểm đã dựng. Cách này
    #: giữ mọi toạ độ trong ℚ³ và không cho mô hình khai thẳng một con số.
    #:
    #: `radius_sq_khai` là cách thứ hai, mở 2026-09-04. Nó **bắt buộc phải có**
    #: vì cách gốc KHÔNG diễn đạt nổi lớp bài *"mặt cầu tâm O bán kính r"*:
    #: không phép dựng nào sinh được một điểm CÁCH một điểm cho trước đúng một
    #: độ dài cho trước, và ngay cả khi engine tự dựng thì nó vẫn bất khả —
    #: định lý ba bình phương hữu tỉ nói `r² = 7` **không** là tổng ba bình
    #: phương hữu tỉ, nên mặt cầu bán kính `√7` không có MỘT điểm vành hữu tỉ
    #: nào. Bịt bằng một điểm phụ là bịt bằng một thứ không tồn tại.
    #:
    #: Đây KHÔNG phải cửa cho toạ độ thô: `radius_sq` là một VÔ HƯỚNG, không
    #: phải một vị trí, và R0 vẫn đòi nó truy được về đề (xem `grounding_gate`).
    radius_sq_khai: Optional[Fraction] = None
    #: CHIỀU CAO² khai thẳng — song sinh của `radius_sq_khai`, thêm 2026-09-05
    #: (`CURVED_CONSTRUCTION_GROUNDING_FOUNDATION`).
    #:
    #: Cần vì cùng một lý do: đề *"hình trụ bán kính 7, chiều cao 10"* không
    #: đặt tên điểm nào, nên không có `apex_or_top` nào dựng được. Và giữ
    #: **bình phương** chứ không giữ chiều cao vì `h = √7` không hữu tỉ trong
    #: khi `h² = 7` thì có — y hệt mẹo của `radius_sq`.
    height_sq_khai: Optional[Fraction] = None
    #: Khối này được đặt bằng **pose canonical** (hệ quy chiếu trình bày) hay
    #: bằng các điểm của đề?
    #:
    #: Khai TƯỜNG MINH thay vì suy ra từ `anchor == gốc`: một đề hoàn toàn có
    #: thể cho tâm ở đúng gốc toạ độ, và khi ấy suy ra sẽ nói dối rằng vật
    #: không có liên kết với đề. Cột này là thứ `simulation_state` đọc để đánh
    #: dấu `presentation_only`, nên nó phải nói đúng nguồn gốc.
    pose_canonical: bool = False
    _radius_sq_cache: Fraction = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        kc = KHOI_CONG.get(self.kind)
        if kc is None:
            raise GeometryError(
                ERR_LOAI_KHOI_LA,
                f"loại khối cong '{self.kind}' không có trong {sorted(KHOI_CONG)}")
        # ⓪ ĐÚNG MỘT cách khai bán kính. Cho cả hai là mở đường cho hai lời
        #    khai mâu thuẫn về cùng một hình — và khi ấy phải CHỌN HỘ, thứ
        #    `_nang_declare_point` đã học là không được làm.
        if (self.rim_point is None) == (self.radius_sq_khai is None):
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                f"{kc.danh_tu.lower()}: phải khai ĐÚNG MỘT trong hai — một "
                "điểm trên vành, hoặc bán kính")
        if self.radius_sq_khai is not None:
            if self.radius_sq_khai <= 0:
                raise GeometryError(
                    ERR_BAN_KINH_NGOAI_MIEN,
                    f"{kc.danh_tu.lower()}: bán kính² = {self.radius_sq_khai} "
                    "phải dương — bán kính 0 là một ĐIỂM, không phải khối")
        # ① VÀNH KHÁC TÂM — chung cho cả ba loại. Bán kính 0 không phải một
        #    khối; nó là một điểm, và mọi phép đo phía sau sẽ vô nghĩa.
        elif (self.rim_point - self.anchor).is_zero():
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                f"{kc.danh_tu.lower()}: điểm trên vành TRÙNG với tâm — bán "
                "kính bằng 0")
        # ⓪b CHIỀU CAO KHAI THẲNG — miền và tính nhất quán với loại.
        if self.height_sq_khai is not None:
            if not kc.can_chieu_cao:
                raise GeometryError(
                    ERR_KHOI_CONG_HONG,
                    f"{kc.danh_tu.lower()} không có chiều cao — bán kính đã "
                    "xác định trọn hình")
            if self.height_sq_khai <= 0:
                raise GeometryError(
                    ERR_BAN_KINH_NGOAI_MIEN,
                    f"{kc.danh_tu.lower()}: chiều cao² = {self.height_sq_khai} "
                    "phải dương — chiều cao 0 thì không có khối")
        if not kc.co_truc:
            if self.apex_or_top is not None:
                raise GeometryError(
                    ERR_KHOI_CONG_HONG,
                    f"{kc.danh_tu.lower()} chỉ cần tâm và một điểm trên mặt")
            r_sq = self.radius_sq_khai if self.radius_sq_khai is not None else _m.dot(
                self.rim_point - self.anchor, self.rim_point - self.anchor  # type: ignore[operator]
            )
            if r_sq <= 0:
                raise GeometryError(
                    ERR_BAN_KINH_NGOAI_MIEN,
                    f"{kc.danh_tu.lower()}: bán kính² = {r_sq} phải dương")
            object.__setattr__(self, "_radius_sq_cache", r_sq)
            return
        # Trục do ĐÚNG MỘT trong hai xác định: một điểm thứ hai đã dựng, hoặc
        # một chiều cao vô hướng truy được về đề. Cho cả hai là mở đường cho
        # hai lời khai mâu thuẫn về cùng một trục.
        if (self.apex_or_top is None) == (self.height_sq_khai is None):
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                f"{kc.danh_tu.lower()}: trục phải do ĐÚNG MỘT trong hai xác "
                f"định — {kc.vai_dinh}, hoặc chiều cao khai thẳng")
        if self.apex_or_top is None:
            r_sq = self.radius_sq_khai if self.radius_sq_khai is not None else _m.dot(
                self.rim_point - self.anchor, self.rim_point - self.anchor  # type: ignore[operator]
            )
            object.__setattr__(self, "_radius_sq_cache", r_sq)
            return
        truc = self.apex_or_top - self.anchor
        # ② TRỤC KHÔNG SUY BIẾN — chiều cao 0 thì không có khối.
        if truc.is_zero():
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                f"{kc.danh_tu.lower()}: {kc.vai_dinh} TRÙNG tâm đáy — chiều "
                "cao bằng 0")
        # ③ VÀNH VUÔNG GÓC TRỤC — bất biến ba điểm. So BẰNG trên `Fraction`,
        #    không epsilon: lệch một phần triệu vẫn là một hình không tồn tại,
        #    và cho nó qua là dựng một vật rồi để renderer vẽ ra thứ trông hợp
        #    lý mà sai.
        #
        #    Khai bằng bán kính thì bất biến này KHÔNG áp được và cũng không
        #    cần: không có điểm vành nào để lệch. Mặt đáy vẫn xác định duy nhất
        #    bởi (tâm ⊥ trục), y như trước.
        if self.rim_point is not None and _m.dot(self.rim_point - self.anchor, truc) != 0:
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                f"{kc.danh_tu.lower()}: điểm trên vành KHÔNG nằm trong mặt đáy "
                "— nó phải vuông góc với trục tại tâm đáy")
        r_sq = self.radius_sq_khai if self.radius_sq_khai is not None else _m.dot(
            self.rim_point - self.anchor, self.rim_point - self.anchor  # type: ignore[operator]
        )
        object.__setattr__(self, "_radius_sq_cache", r_sq)

    # ── tham số DẪN XUẤT, chính xác, không lưu trùng ──────────────────────
    @property
    def loai(self) -> KhoiCong:
        return KHOI_CONG[self.kind]

    @property
    def radius_sq(self) -> Fraction:
        """MỘT cửa duy nhất cho bán kính², bất kể khai bằng cách nào.

        Mọi phép đo và mọi phép cắt đọc thuộc tính này, nên hai cách khai không
        đẻ ra hai đường tính — đó là điều kiện để `KHOI_CONG` vẫn là thẩm quyền
        duy nhất và không tầng nào mọc `if rim_point else`.
        """
        return self._radius_sq_cache

    @property
    def truc(self) -> Vec3:
        """Vectơ trục. `Vec3` không (chỉ với khối cầu) — cầu không có trục."""
        if self.apex_or_top is None:
            return Vec3(Fraction(0), Fraction(0), Fraction(0))
        return self.apex_or_top - self.anchor

    @property
    def huong_truc(self) -> Vec3:
        """HƯỚNG trục — tách khỏi `truc` vì độ dài có thể vô tỉ.

        Khai bằng chiều cao thì `h = √7` không có điểm hữu tỉ nào cách tâm
        đúng `h`, nên `truc` (một vectơ MANG độ dài) không dựng được. Nhưng
        *hướng* thì luôn dựng được, và hướng là thứ duy nhất mà mặt phẳng đáy
        và trục cần. Hai khái niệm khác nhau, nên hai thuộc tính.
        """
        if self.apex_or_top is not None:
            return self.truc
        if self.height_sq_khai is not None:
            return HUONG_TRUC_CANONICAL
        return Vec3(Fraction(0), Fraction(0), Fraction(0))

    @property
    def height_sq(self) -> Fraction:
        """MỘT cửa duy nhất cho chiều cao², bất kể khai bằng cách nào —
        y hệt hợp đồng của `radius_sq`."""
        if self.height_sq_khai is not None:
            return self.height_sq_khai
        d = self.truc
        return d.dot(d)

    @property
    def axis(self) -> Line3:
        if not self.loai.co_truc:
            raise GeometryError(
                ERR_KHONG_DO_DUOC, "khối cầu không có trục")
        return Line3(self.anchor, self.huong_truc)


# ── PHÉP ĐO — công thức nằm ở BẢNG, đây chỉ là cửa ───────────────────────
def the_tich(s: CurvedSolid) -> ExactNumber:
    return s.loai.the_tich(s)


def dien_tich_mat_cong(s: CurvedSolid) -> ExactNumber:
    """Diện tích **mặt cong**: mặt cầu · xung quanh trụ · xung quanh nón.

    ⚠️ **KHÔNG phải diện tích TOÀN PHẦN**, và sự vắng mặt ấy là một quyết định
    được chứng minh, không phải một thiếu sót. `S_tp` của nón `= πrl + πr²` có
    hai căn thức khác nhau, và miền số cố ý từ chối tổng ấy (`radical.add`).
    Mở một phép đo mà những ca hợp lệ thường gặp đều ném là dạy mô hình một cửa
    dẫn thẳng vào lỗi runtime — mà lỗi runtime không được gửi ngược để sửa.

    Ngược lại, ba công thức ở đây **luôn** biểu diễn được: mỗi cái là một phân
    số nhân π nhân **đúng một** căn của một số hữu tỉ không âm, và
    `sqrt_rational` không có nhánh thất bại trên miền ấy.
    """
    return s.loai.mat_cong(s)


def binh_phuong_ban_kinh(r: ExactNumber) -> Fraction:
    """`r → r²` cho một bán kính khai thẳng. **Nghịch đảo đúng của `ban_kinh`.**

    ─── HỢP ĐỒNG MIỀN SỐ ──────────────────────────────────────────────────

    Miền số là `he·π^mu·√can`. Bình phương nó cho `he²·π^(2mu)·can`, và thứ đó
    HỮU TỈ **khi và chỉ khi** `mu = 0`. Nên hàm này nhận trọn miền số trừ đúng
    một lát: bán kính có chứa π.

        13    → 169        hữu tỉ
        5/2   → 25/4       hữu tỉ
        √3    → 3          vô tỉ mà bình phương hữu tỉ — đúng chỗ mẹo
                           `radius_sq` phát huy
        2π    → TỪ CHỐI    `CURVED_RADIUS_OUTSIDE_DOMAIN`

    Từ chối bằng **mã có cấu trúc**, không bằng một phép làm tròn: một bán kính
    chứa π nghĩa là đề đang nói về thứ khác (chu vi? diện tích?), và đoán hộ ở
    đây là dựng một hình không ai định vẽ.
    """
    # DẤU phải kiểm TRƯỚC khi bình phương — bình phương xoá mất nó, và một
    # bán kính `-3` sẽ lặng lẽ thành `9`. Đúng lớp lỗi mà miền số này sinh ra
    # để chặn: một con số đi qua mà không ai nói nó vô nghĩa.
    if isinstance(r, Radical):
        if r.mu != 0:
            raise GeometryError(
                ERR_BAN_KINH_NGOAI_MIEN,
                f"bán kính {display(r)} chứa π — bình phương của nó không hữu "
                "tỉ, nên khối không biểu diễn được chính xác")
        am = r.he <= 0
        q = r.he * r.he * Fraction(r.can)
    elif isinstance(r, (Fraction, int)) and not isinstance(r, bool):
        am = Fraction(r) <= 0
        q = Fraction(r) * Fraction(r)
    else:
        raise GeometryError(
            ERR_BAN_KINH_NGOAI_MIEN,
            f"bán kính phải là một số chính xác, nhận {type(r).__name__}")
    if am or q <= 0:
        raise GeometryError(
            ERR_BAN_KINH_NGOAI_MIEN,
            f"bán kính {display(r)} phải DƯƠNG")
    return q


def ban_kinh(x: CurvedSolid | Circle3) -> ExactNumber:
    """Bán kính — dùng lại `sqrt_rational`, không tự viết phép căn."""
    return sqrt_rational(x.radius_sq)


def dien_tich_hinh_tron(c: Circle3) -> ExactNumber:
    """`S = πr²` — hữu tỉ nhân π, luôn một hạng tử."""
    return multiply(c.radius_sq, PI)


# ── GIAO MẶT PHẲNG × KHỐI CONG ───────────────────────────────────────────
#
# HỢP ĐỒNG KIỂU: hàm này trả về **`Circle3` hoặc ném**. Không bao giờ trả một
# `Point3` lén lút.
#
# Ca tiếp xúc (giao là MỘT ĐIỂM) bị từ chối, và lời từ chối **nêu tên phép dựng
# đúng**: `project_onto(tâm, mặt phẳng)` cho ra chính điểm ấy, chính xác, bằng
# IR đã có. Nên đây không phải một năng lực bị cắt — nó là một lối đi được chỉ
# sang đúng primitive, và nhờ vậy `_CHU_KY` khai được đúng MỘT kiểu trả về.


def _ti_le_doc_truc(s: CurvedSolid, L: Fraction) -> Fraction:
    """`L` (vị trí theo ĐƠN VỊ `|huong_truc|`) → **tỉ lệ** `t` dọc trục.

    `t = 0` ở đáy, `t = 1` ở đỉnh/đáy kia — thang duy nhất mà công thức đồng
    dạng của nón hiểu được.

    ─── VÌ SAO PHẢI ĐỔI THANG, VÀ VÌ SAO CHỈ Ở MỘT NHÁNH ──────────────────

    `huong_truc` **không chuẩn hoá**, và đó là chủ đích: khai bằng điểm thì nó
    *là* `truc`, mang đúng độ dài `h`. Nên cùng một biểu thức
    `(p−anchor)·u / u·u` cho hai đại lượng khác nhau:

        khai bằng ĐIỂM     |u| = h  ⇒  L đã LÀ tỉ lệ (0…1)
        khai bằng VÔ HƯỚNG |u| = 1  ⇒  L là KHOẢNG CÁCH tuyệt đối (0…h)

    Bỏ qua khác biệt ấy thì hình trụ vẫn đúng — bán kính nó không phụ thuộc vị
    trí — còn hình nón **sai im lặng**. Đó là kiểu hỏng đắt nhất, nên nó có
    lưới riêng (`test_TIEM_2`, `test_TIEM_4`).

    ─── VÀ VÌ SAO NHÁNH VÔ HƯỚNG CÓ THỂ TỪ CHỐI ───────────────────────────

    `t = L/h` cần `h` HỮU TỈ. `h² = 7` thì `h = √7`, và `r'² = r²(h−L)²/h²`
    chứa `h` — ngoài ℚ, tức ngoài kiểu `Circle3.radius_sq`. Trả một giá trị
    gần đúng là đưa float vào đúng chỗ cả nhân này được dựng để tránh, nên ca
    ấy **từ chối có mã**.

    Hình trụ không đi qua đây: bán kính nó là hằng, nên chiều cao vô tỉ vẫn
    cắt được chính xác.
    """
    if s.apex_or_top is not None:
        return L                        # |u| ≡ h ⇒ L đã là tỉ lệ
    # Đáy: `t = 0` bất kể `h` — không cần căn, nên không từ chối oan.
    if L == 0:
        return Fraction(0)
    h = sqrt_rational(s.height_sq)
    if not isinstance(h, Fraction):
        raise GeometryError(
            ERR_NGOAI_BAO_DONG,
            f"{s.loai.danh_tu.lower()}: chiều cao {display(h)} vô tỉ, nên bán "
            "kính thiết diện của hình nón rơi ra ngoài miền hữu tỉ. Khai khối "
            "bằng một ĐIỂM trên trục (`apex_or_top`) thì tỉ lệ dọc trục là số "
            "hữu tỉ và ca này tính được.")
    return L / h


def intersect_plane_curved(s: CurvedSolid, pl: Plane3) -> Circle3:
    """Giao của một mặt phẳng với một khối cong, **khi kết quả là đường tròn**.

    Bao đóng v1, khai thẳng:

        cầu   · MỌI mặt phẳng cắt thật     → đường tròn
        trụ   · mặt phẳng ⊥ trục, trong biên → đường tròn
        nón   · mặt phẳng ⊥ trục, trong biên, chưa tới đỉnh → đường tròn

    Mọi thứ khác **từ chối có mã**. Không xấp xỉ, không trả một đa giác gần
    đúng, không mượn mã lỗi của đa diện.
    """
    _m.require_euclidean("intersect_plane_curved")
    if s.kind == "ball":
        return _giao_cau(s, pl)
    return _giao_tron_xoay(s, pl)


def _giao_cau(s: CurvedSolid, pl: Plane3) -> Circle3:
    """`d² = distance²(tâm, mp)`; `r'² = r² − d²`. Toàn bộ hữu tỉ.

    Tâm đường tròn là **hình chiếu chính xác** của tâm cầu lên mặt phẳng, nên
    nó ở lại ℚ³ — đó là lý do ca này không cần một miền toạ độ rộng hơn.
    """
    from .measure import distance_sq_point_plane

    d2 = distance_sq_point_plane(s.anchor, pl)
    q = s.radius_sq
    if d2 > q:
        raise GeometryError(
            ERR_KHONG_CAT,
            "mặt phẳng không cắt khối cầu — nó nằm xa tâm hơn bán kính")
    if d2 == q:
        raise GeometryError(
            ERR_TIEP_XUC,
            "mặt phẳng TIẾP XÚC khối cầu: giao là một ĐIỂM, không phải đường "
            "tròn. Dựng điểm ấy bằng hình chiếu của tâm lên mặt phẳng "
            "(`project_onto`).")
    return Circle3(project_point_onto_plane(s.anchor, pl), pl.normal, q - d2)


def _giao_tron_xoay(s: CurvedSolid, pl: Plane3) -> Circle3:
    """Trụ và nón — chỉ mặt phẳng VUÔNG GÓC TRỤC cho đường tròn."""
    kc = s.loai
    # ⊥ trục ⇔ pháp tuyến CÙNG PHƯƠNG trục. Tích có hướng bằng vectơ không là
    # phép kiểm chính xác, không cần chuẩn hoá độ dài.
    #
    # ⚠️ Đọc HƯỚNG trục, không đọc VECTƠ trục. `truc` bằng vectơ không khi khối
    # khai bằng chiều cao, và `Vec3.cross` với vectơ không thì **luôn** bằng
    # không — nên bản cũ để chốt này im lặng nhận MỌI mặt phẳng, kể cả xiên,
    # rồi mới vỡ ở phép chia bên dưới.
    u = s.huong_truc
    if not u.cross(pl.normal).is_zero():
        raise GeometryError(
            ERR_NGOAI_BAO_DONG,
            f"{kc.danh_tu.lower()}: mặt phẳng không vuông góc với trục. Giao "
            "khi ấy là một elip (hoặc conic khác), thứ phiên bản này không "
            "biểu diễn được. Thiết diện QUA TRỤC thì dựng bằng đa giác: lấy "
            "điểm xuyên tâm đối bằng `divide_segment` rồi nối bằng "
            "`construct_polygon`.")
    # Tâm đường tròn **LÀ** giao điểm trục × mặt phẳng. Lấy thẳng nó thay vì
    # dựng `anchor + truc·t`: phép ấy cần một vectơ MANG độ dài, thứ cách khai
    # vô hướng không có — trong khi giao điểm thì hữu tỉ ở cả hai cách khai.
    tam = intersect_line_plane(s.axis, pl)
    L = (tam - s.anchor).dot(u) / u.dot(u)
    # TRONG BIÊN? So bằng BÌNH PHƯƠNG, nên không cần `√h`: điều kiện
    # `0 ≤ L·|u| ≤ h` tương đương `L ≥ 0` và `L²·(u·u) ≤ h²`. Nhờ vậy hình trụ
    # chiều cao vô tỉ vẫn cắt được — nó không bao giờ phải hỏi `h` là số nào.
    d2 = L * L * u.dot(u)
    if L < 0 or d2 > s.height_sq:
        raise GeometryError(
            ERR_KHONG_CAT,
            f"{kc.danh_tu.lower()}: mặt phẳng cắt trục NGOÀI khối — khoảng "
            f"cách² từ đáy là {d2 if L >= 0 else '(âm)'}, cần nằm trong đoạn "
            f"[0, {s.height_sq}]")
    if s.kind == "cylinder":
        return Circle3(tam, u, s.radius_sq)
    # Nón: bán kính co tuyến tính từ đáy (t=0) tới đỉnh (t=1).
    t = _ti_le_doc_truc(s, L)
    he = (1 - t) ** 2
    if he == 0:
        raise GeometryError(
            ERR_TIEP_XUC,
            "mặt phẳng đi qua ĐỈNH nón: giao là chính điểm đỉnh, không phải "
            "đường tròn. Đỉnh đã là một điểm có tên trong chương trình.")
    return Circle3(tam, u, he * s.radius_sq)


# ══ THIẾT DIỆN ELIP CỦA HÌNH TRỤ ═════════════════════════════════════════
#
# Bao đóng V1 của phép này, khai thẳng — và hẹp có chủ đích:
#
#     trụ · mặt phẳng XIÊN (không ⊥ trục, không ∥ trục) · elip nằm TRỌN
#           giữa hai đáy                                    → Ellipse3
#
# Cầu giữ nguyên hành vi cũ: mọi mặt phẳng cắt thật đều cho đường TRÒN, nên
# không có ca elip.
#
# ⚠️ **NÓN MỞ 2026-09-08** (`OBLIQUE_CONE_SECTION_FOUNDATION`). Bao đóng nay là:
#
#     trụ · mặt phẳng XIÊN · elip TRỌN giữa hai đáy            → Ellipse3
#     nón · mặt phẳng XIÊN · phân xử cho ELIP · elip TRỌN
#           giữa đỉnh và đáy                                    → Ellipse3
#
# Ghi chú cũ ở đây viết *"nón xiên cho elip/parabol/hyperbol tuỳ độ dốc, và
# phân xử ba nhánh ấy là một wave riêng"*. Câu ấy đúng về **việc chưa làm** và
# im lặng về **miền số** — `MISSING_FAMILY_ROADMAP_REFRESH` đo lại và thấy hai
# câu ấy khác nhau: phân xử là một phép so HỮU TỈ, và hai bán trục cũng hữu tỉ.
ERR_ELIP_NGOAI_BAO_DONG = "CURVED_ELLIPSE_OUTSIDE_V1_CLOSURE"
ERR_ELIP_CAT_DAY = "CURVED_ELLIPSE_CROSSES_CAP"
#: Giao tuyến là một PARABOL — conic mở, không có tâm, `Ellipse3` mô tả sai.
ERR_CONIC_PARABOL = "CURVED_CONE_SECTION_PARABOLIC"
#: Giao tuyến là một HYPERBOL — hai nhánh, cũng mở.
ERR_CONIC_HYPERBOL = "CURVED_CONE_SECTION_HYPERBOLIC"

#: Ba loại conic mà một mặt phẳng cắt nón cho ra.
CONIC_ELIP, CONIC_PARABOL, CONIC_HYPERBOL = "ellipse", "parabola", "hyperbola"


def phan_xu_conic(s: CurvedSolid, pl: Plane3) -> str:
    """Mặt phẳng cắt NÓN theo conic loại nào — **so hữu tỉ, không khai căn**.

    ─── DẪN ────────────────────────────────────────────────────────────────

    Gọi `α` nửa góc ở đỉnh (`tan²α = r²/h²`) và `φ` góc giữa pháp tuyến `n` và
    trục `u`. Giao là elip ⇔ mặt phẳng dốc hơn đường sinh ⇔ `cos²φ > sin²α`:

        (n·u)² / (|n|²|u|²)  >  r² / (r² + h²)

    Nhân chéo — cả hai mẫu dương — được một bất đẳng thức **thuần hữu tỉ**:

        L = (n·u)²(r² + h²)        R = r²(n·n)(u·u)
        L > R → elip   ·   L = R → parabol   ·   L < R → hyperbol

    Không chuẩn hoá vectơ nào, không `float` nào, và **không phụ thuộc hệ
    trục**: mọi số hạng là tích vô hướng.

    ⚠️ Mặt phẳng **song song trục** (`n·u = 0`) rơi vào `L = 0 < R` ⇒ hyperbol,
    và điều đó ĐÚNG với nón — khác hẳn hình trụ, nơi cùng cấu hình cho một cặp
    đường sinh. Nên nhánh nón không dùng lại phép loại trừ của nhánh trụ.
    """
    u, n = s.huong_truc, pl.normal
    L = n.dot(u) ** 2 * (s.radius_sq + s.height_sq)
    R = s.radius_sq * n.dot(n) * u.dot(u)
    if L > R:
        return CONIC_ELIP
    return CONIC_PARABOL if L == R else CONIC_HYPERBOL


def _con_cho_toi_day_tren(
    height_sq: Fraction, duoi_sq: Fraction, h_half_sq: Fraction
) -> bool:
    """`h − duoi ≥ h_half` — hỏi CHÍNH XÁC mà không cần biết `h` là số nào.

    ─── VÌ SAO PHẢI CÓ HÀM NÀY (CURVED_SCALAR_AXIS_SCALE_REPAIR, 2026-09-07) ──

    Bản trước viết `tren = 1 − L` rồi `tren_sq = tren²·(u·u)`. Đó là **khoảng
    cách tới đáy trên theo TỈ LỆ**, và nó chỉ đúng khi `|u| = h` — tức chỉ ở
    cách khai bằng ĐIỂM. Ở cách khai bằng `(bán kính, chiều cao)` thì
    `|u| = 1`, `L` là khoảng cách TUYỆT ĐỐI, và `1 − L` mất nghĩa hoàn toàn:
    đo được `L = 10` ⇒ `tren = −9` ⇒ **mọi** hình trụ khai bằng vô hướng đều
    bị `ERR_ELIP_CAT_DAY` oan.

    Hai đại lượng còn lại của phép kiểm — `duoi_sq = L²(u·u)` và `h_half_sq` —
    đã ở **ĐỘ DÀI²** ở cả hai cách khai (đo được: 100 và 64, giống hệt nhau).
    Nên đơn vị chuẩn của cả phép kiểm là ĐỘ DÀI², **cùng đơn vị mà đường
    ĐƯỜNG TRÒN đã chọn** (`_giao_tron_xoay` so `d2` với `height_sq`). Hàm này
    đưa nốt vế cuối về đúng đơn vị ấy.

    ─── VÌ SAO KHÔNG DÙNG `_ti_le_doc_truc` ────────────────────────────────

    Nó đổi sang thang TỈ LỆ, và để làm thế nó cần `h = √height_sq` **hữu tỉ**
    — chính nó từ chối có mã khi `h` vô tỉ. Nhưng hình trụ **không cần** `h`:
    bán kính nó là hằng dọc trục, nên `h² = 3` (apex `(1,1,1)`) vẫn cắt được
    chính xác, và đường tròn hiện đang làm đúng thế. Đổi sang tỉ lệ ở đây sẽ
    **thu hẹp** một năng lực đang chạy để chữa một lỗi thang. Nên chọn ngược
    lại: kéo vế cuối về ĐỘ DÀI², giữ nguyên miền.

    ─── PHÉP KIỂM, KHÔNG MỘT CĂN NÀO ──────────────────────────────────────

    Cần `h − duoi ≥ h_half` với `h, duoi, h_half ≥ 0`, cả ba là căn của số
    hữu tỉ. Chuyển vế rồi bình phương HAI lần:

        h ≥ duoi + h_half
        ⇔ h² ≥ duoi² + 2·duoi·h_half + h_half²
        ⇔ A ≥ 2√(duoi_sq · h_half_sq),   với A = h² − duoi² − h_half²
        ⇔ A ≥ 0  ∧  A² ≥ 4·duoi_sq·h_half_sq

    Mọi vế đều `Fraction`. Bình phương hợp lệ vì hai vế không âm — `A < 0` bị
    loại trước, và vế phải là căn của một tích không âm.

    ⚠️ Ở cách khai bằng ĐIỂM, hàm này cho **đúng** phán quyết cũ: khi
    `|u| = h` thì `duoi = L·h` và `h − duoi = h(1 − L) ≥ 0`, nên
    `(h − duoi)² = (1−L)²·(u·u)` — chính là `tren_sq` cũ. Tức đây là một phép
    TỔNG QUÁT HOÁ, không phải một luật mới cho một nhánh.
    """
    du = height_sq - duoi_sq - h_half_sq
    if du < 0:
        return False
    return du * du >= 4 * duoi_sq * h_half_sq


@dataclass(frozen=True)
class Ellipse3:
    """Elip trong không gian — **mọi trường đều ở ℚ**, không một float nào.

    Giữ `semi_*_sq` chứ không giữ độ dài, cùng mẹo mà `Circle3.radius_sq` đã
    dùng: bán trục có thể vô tỉ (`3√2`), bình phương thì không. Nhờ vậy một
    elip giao tuyến là **hoàn toàn chính xác trong ℚ**, và chỉ tới biên ĐO mới
    có đúng một phép căn.

    Hai phương trục cũng ở ℚ³ và đó **không hiển nhiên** — nó là hệ quả của
    cách dựng: `minor_dir = u × n` nằm trong mặt phẳng và ⊥ trục, còn
    `major_dir = n × minor_dir` nằm trong mặt phẳng và ⊥ `minor_dir`. Cả hai
    là tích có hướng của hai vectơ hữu tỉ, nên hữu tỉ. Chuẩn hoá độ dài — thứ
    sẽ đá chúng ra khỏi ℚ³ — **không** làm ở đây; renderer làm.

    `normal` xác định mặt phẳng chứa elip; `center` nằm trên mặt phẳng ấy.
    """

    center: Point3
    normal: Vec3
    major_dir: Vec3
    minor_dir: Vec3
    semi_major_sq: Fraction
    semi_minor_sq: Fraction

    def __post_init__(self) -> None:
        if self.normal.is_zero():
            raise GeometryError(ERR_KHOI_CONG_HONG,
                                "elip: pháp tuyến bằng vectơ không")
        if self.major_dir.is_zero() or self.minor_dir.is_zero():
            raise GeometryError(ERR_KHOI_CONG_HONG,
                                "elip: phương trục bằng vectơ không")
        if self.semi_minor_sq <= 0 or self.semi_major_sq <= 0:
            raise GeometryError(ERR_KHOI_CONG_HONG,
                                "elip: bán trục² phải dương")
        if self.semi_major_sq < self.semi_minor_sq:
            raise GeometryError(
                ERR_KHOI_CONG_HONG,
                "elip: bán trục LỚN nhỏ hơn bán trục NHỎ — hai trục bị hoán "
                "chỗ ở nơi dựng ra nó")


def dien_tich_elip(e: Ellipse3) -> ExactNumber:
    """`S = π·a·b = π·√(a²·b²)` — một căn, một hạng tử, ở lại trong miền số.

    Cố ý **không** tính `√a² · √b²`: hai căn riêng rồi nhân là hai hạng tử mà
    `radical.multiply` phải hợp nhất lại, và ca `√2 · √3` sẽ đi qua một đường
    khác đường này. Nhân TRONG căn thì phép rút thừa số chính phương chỉ chạy
    một lần, ở `sqrt_rational`.
    """
    return multiply(sqrt_rational(e.semi_major_sq * e.semi_minor_sq), PI)


def _elip_non(s: CurvedSolid, pl: Plane3) -> Ellipse3:
    """Giao mặt phẳng XIÊN × hình NÓN hữu hạn, khi conic là một elip đầy đủ.

    ─── CÔNG THỨC, KHÔNG PHỤ THUỘC HỆ TRỤC ─────────────────────────────────

    Đặt `ν² = (n·u)²/(u·u)` (bình phương thành phần của `n` dọc trục, đã chuẩn
    hoá theo `u`), `|m⃗|² = |n|² − ν²` (phần vuông góc trục), `t = r²/h²`, và

        K = ν² − t·|m⃗|²

    Dấu `K` chính là phán quyết conic (`K > 0` ⇔ elip) — cùng một điều
    `phan_xu_conic` nói, viết theo một đường khác, nên hai vế **kiểm chéo lẫn
    nhau**.

    Gọi `T` là giao điểm trục × mặt phẳng và `q` là tỉ lệ từ `T` tới ĐỈNH
    (`q = 1 − tỉ_lệ_đáy→đỉnh`). Khoảng cách từ đỉnh tới mặt phẳng, đo dọc trục
    và bình phương, là `d² = q²·h²·ν²`. Khi ấy:

        b² = t·d² / K              a² = t·d²·|n|² / K²

    Cả hai **hữu tỉ**, nên diện tích `π√(a²b²)` ở lại trong `Radical`. Kiểm
    chứng bằng ca chuẩn `r = 6`, `h = 8`, `(α): x − 3z + 9 = 0`:
    `a² = 32/5`, `b² = 27/5`, `S = 12√6π/5` — đối chiếu oracle số (lấy mẫu
    300 000 điểm trên giao tuyến rồi shoelace 3D), lệch `~1e-9`.

    ─── VÌ SAO KHÔNG DÙNG ĐIỂM ĐỈNH ────────────────────────────────────────

    Ở cách khai bằng vô hướng, đỉnh nón **không phải một điểm hữu tỉ** khi
    `h = √7`. Nên công thức đi qua `_ti_le_doc_truc` — thẩm quyền đã có, biết
    `|u|` là `h` hay `1`, và **từ chối có mã** đúng khi `h` vô tỉ. Tự chia ở
    đây là dựng bản thứ hai của đúng cái bẫy `CURVED_SCALAR_AXIS_SCALE_REPAIR`
    đã trả giá.

    ─── CHỨA TRONG NÓN HỮU HẠN ─────────────────────────────────────────────

    Toạ độ dọc trục của elip trải quanh tâm một nửa-độ-rộng `Δ`, với
    `Δ² = |m⃗|²·t·q²·ν² / K²`. Elip không vượt qua ĐÁY ⇔

        K − q·ν² ≥ 0    và    (K − q·ν²)² ≥ |m⃗|²·t·q²·ν²

    Cả hai vế bình phương ⇒ **không cần biết `h` là số nào**, cùng kỹ thuật mà
    `_con_cho_toi_day_tren` đã dùng cho hình trụ.

    Phía ĐỈNH thì không cần kiểm: với `K > 0` và `q > 0`, đại số cho thấy điều
    kiện *"không vượt qua đỉnh"* **tự thoả** — một elip nằm trọn trên một nappe
    và chỉ chạm đỉnh khi mặt phẳng đi qua đỉnh, tức `q = 0`, ca đã loại riêng.
    """
    u, n = s.huong_truc, pl.normal
    if u.is_zero():
        raise GeometryError(ERR_KHOI_CONG_HONG,
                            "hình nón: không đọc được hướng trục")
    loai = phan_xu_conic(s, pl)
    if loai == CONIC_PARABOL:
        raise GeometryError(
            ERR_CONIC_PARABOL,
            "hình nón: mặt phẳng SONG SONG với một đường sinh — giao tuyến là "
            "một PARABOL, conic MỞ không có tâm. `ellipse3` mô tả sai nó, và "
            "trả về một elip ở đây là nói dối về kiểu.")
    if loai == CONIC_HYPERBOL:
        raise GeometryError(
            ERR_CONIC_HYPERBOL,
            "hình nón: mặt phẳng dốc hơn đường sinh — giao tuyến là một "
            "HYPERBOL (hai nhánh, cũng mở), không phải một elip. Mặt phẳng "
            "SONG SONG trục rơi vào đúng nhánh này.")

    uu, nn, nu = u.dot(u), n.dot(n), n.dot(u)
    nu2 = nu * nu / uu
    msq = nn - nu2
    t = s.radius_sq / s.height_sq
    K = nu2 - t * msq
    # `K > 0` là điều `phan_xu_conic` vừa khẳng định, viết theo đường khác.
    # Giữ như BẤT BIẾN: nếu hai đường từng nói ngược nhau thì phải đỏ ở đây
    # chứ không âm thầm chia cho 0.
    if K <= 0:                                              # pragma: no cover
        raise GeometryError(
            ERR_KHOI_CONG_HONG,
            f"hình nón: phân xử conic nói ELIP nhưng K = {K} ≤ 0 — hai đường "
            "dẫn mâu thuẫn")

    tam_truc = intersect_line_plane(s.axis, pl)
    L = (tam_truc - s.anchor).dot(u) / uu
    q = 1 - _ti_le_doc_truc(s, L)
    if q <= 0:
        raise GeometryError(
            ERR_KHONG_CAT,
            "hình nón: mặt phẳng cắt trục TẠI hoặc NGOÀI đỉnh — giao với phần "
            "nón hữu hạn hoặc suy biến thành một điểm, hoặc nằm trên nappe đối "
            f"diện. Tỉ lệ tới đỉnh = {q}, cần dương.")

    d2 = q * q * s.height_sq * nu2
    semi_minor_sq = t * d2 / K
    semi_major_sq = t * d2 * nn / (K * K)

    ve = K - q * nu2
    if ve < 0 or ve * ve < msq * t * q * q * nu2:
        raise GeometryError(
            ERR_ELIP_CAT_DAY,
            "hình nón: elip BỊ ĐÁY CẮT — giao tuyến khi ấy không còn là một "
            "elip đầy đủ mà là cung elip ghép cung tròn, thứ phiên bản này "
            f"không biểu diễn được. (K − q·ν²) = {ve}, cần ≥ 0 và bình phương "
            f"≥ {msq * t * q * q * nu2}.")

    # Hai phương trục — CÙNG cách dựng với nhánh trụ, nên cùng quy ước hướng:
    # `minor_dir` ⊥ trục và nằm trong mặt phẳng; `major_dir` ⊥ nó, cũng trong
    # mặt phẳng. Cả hai là tích có hướng của vectơ hữu tỉ ⇒ ở lại ℚ³.
    minor_dir = u.cross(n)
    if minor_dir.is_zero():
        # `n ∥ u` ⇒ mặt phẳng ⊥ trục ⇒ giao là ĐƯỜNG TRÒN, không phải elip.
        raise GeometryError(
            ERR_ELIP_NGOAI_BAO_DONG,
            "hình nón: mặt phẳng VUÔNG GÓC với trục. Giao khi ấy là một đường "
            "TRÒN — dựng bằng `intersect_plane_curved`, phép đã có.")
    major_dir = n.cross(minor_dir)

    # ─── TÂM: KHÔNG phải giao điểm trục × mặt phẳng ──────────────────────
    #
    # Khác hẳn hình trụ. Với nón, trục cắt mặt phẳng ở một điểm **lệch** khỏi
    # tâm elip, vì bán kính nón co dần dọc trục nên hai đầu trục lớn không cách
    # đều điểm ấy. Dẫn (ký hiệu như trên, `V` là đỉnh, `ξ = (P−V)·û`):
    #
    #     ξ_c = d·ν/K       y₁c = −t·d·|m⃗|/K       d = ν·ξ_T
    #     ⇒ C − T = (ξ_T·t/K)·(|n|²·û − ν·n)
    #
    # và `|n|²·û − ν·n` tỉ lệ đúng với `major_dir`: tích ba vectơ cho
    # `n × (u × n) = |n|²·u − (n·u)·n`. Với `ξ_T = −q·h`:
    #
    #     C = T − (q·t·(h/√(u·u)) / K) · major_dir
    #
    # ⚠️ `h/√(u·u)` là **1 ở cách khai bằng điểm** và **h ở cách khai bằng vô
    # hướng** — đúng cái thang mà `_ti_le_doc_truc` sở hữu. Lấy nó từ chính
    # thẩm quyền ấy (`1/ti_le(1)`) thay vì viết `if apex_or_top is None`: một
    # nhánh `if` ở đây là bản thứ hai của cùng một tri thức, và
    # `CURVED_SCALAR_AXIS_SCALE_REPAIR` đã trả giá cho đúng lỗi ấy.
    #
    # Đo được (ca chuẩn): `κ = −1/40`, `T = (0,0,3)`, `major_dir = (−24,0,−8)`
    # ⇒ `C = (3/5, 0, 16/5)` — khớp trọng tâm của 200 000 điểm lấy mẫu.
    he_dai = 1 / _ti_le_doc_truc(s, Fraction(1))
    tam = tam_truc + major_dir.scale(-q * t * he_dai / K)

    return Ellipse3(tam, n, major_dir, minor_dir, semi_major_sq, semi_minor_sq)


def intersect_plane_curved_ellipse(s: CurvedSolid, pl: Plane3) -> Ellipse3:
    """Giao mặt phẳng XIÊN × hình trụ hoặc hình NÓN, khi kết quả là elip đầy đủ.

    ─── CÔNG THỨC, DẪN TỪ `u` VÀ `n` ────────────────────────────────────────

    Gọi `u` là vectơ trục, `n` pháp tuyến mặt phẳng, `r` bán kính trụ, `θ` góc
    giữa `n` và `u`:

        b² = r²                              (bán trục NHỎ — luôn bằng bán kính)
        a² = r² / cos²θ = r²·|n|²|u|² / (n·u)²   (bán trục LỚN)

    Cả hai **hữu tỉ**: `|n|²`, `|u|²`, `(n·u)²` đều là tích vô hướng của vectơ
    hữu tỉ. Không có phép chia nào cho một căn, nên không có float nào lọt vào.

    Kiểm chứng bằng ca chuẩn `r = 3`, `u = (0,0,20)`, `n = (1,0,−1)`:
    `a² = 9·2·400/400 = 18` (`a = 3√2`), `b² = 9` ⇒ `S = π√162 = 9√2π`.

    ─── VÌ SAO ELIP PHẢI NẰM TRỌN GIỮA HAI ĐÁY ──────────────────────────────

    Cắt qua một đáy thì giao tuyến **không còn là một elip** — nó là một cung
    elip ghép với một cung tròn, một hình có biên hỗn hợp mà `Ellipse3` mô tả
    sai. Trả về một elip ở đó là nói dối về kiểu, đúng loại sai lặng lẽ mà cả
    nhân này dựng ra để chặn. Nửa chiều cao mà elip trải theo trục:

        h_half² = r²·(|n|²|u|² − (n·u)²) / (n·u)²

    So bằng bình phương ở cả hai đầu, nên chiều cao vô tỉ vẫn kiểm được.
    """
    _m.require_euclidean("intersect_plane_curved_ellipse")
    kc = s.loai
    if s.kind == "cone":
        return _elip_non(s, pl)
    if s.kind != "cylinder":
        raise GeometryError(
            ERR_ELIP_NGOAI_BAO_DONG,
            f"{kc.danh_tu.lower()}: thiết diện xiên NGOÀI bao đóng v1 của phép "
            "này. Chỉ hình trụ và hình nón cho một elip; mặt cầu cắt xiên vẫn "
            "ra đường TRÒN — dựng bằng `intersect_plane_curved`.")
    u = s.huong_truc
    if u.is_zero():
        raise GeometryError(ERR_KHOI_CONG_HONG,
                            "hình trụ: không đọc được hướng trục")
    n = pl.normal
    nu = n.dot(u)
    if nu == 0:
        raise GeometryError(
            ERR_ELIP_NGOAI_BAO_DONG,
            "hình trụ: mặt phẳng SONG SONG với trục. Giao khi ấy là một cặp "
            "đường sinh (hoặc rỗng), không phải elip — NGOÀI bao đóng v1.")
    if u.cross(n).is_zero():
        raise GeometryError(
            ERR_ELIP_NGOAI_BAO_DONG,
            "hình trụ: mặt phẳng VUÔNG GÓC với trục. Giao khi ấy là một đường "
            "TRÒN — dựng bằng `intersect_plane_curved`, phép đã có.")

    nn, uu = n.dot(n), u.dot(u)
    r2 = s.radius_sq
    # a² = r²·|n|²|u|²/(n·u)² — và nó LỚN HƠN r² thật sự, vì `nn·uu > nu²`
    # với hai vectơ không cùng phương (bất đẳng thức Cauchy–Schwarz NGẶT).
    semi_major_sq = r2 * nn * uu / (nu * nu)
    semi_minor_sq = r2

    # Tâm elip **LÀ** giao điểm trục × mặt phẳng — hữu tỉ ở cả hai cách khai.
    tam = intersect_line_plane(s.axis, pl)
    L = (tam - s.anchor).dot(u) / uu
    # Nửa chiều cao elip trải theo trục, bình phương. BẤT BIẾN THANG: tử và
    # mẫu cùng bậc hai theo `u`, nên đại lượng này là ĐỘ DÀI² ở cả hai cách
    # khai (đo được: 64 ở cả hai).
    h_half_sq = r2 * (nn * uu - nu * nu) / (nu * nu)
    # Khoảng cách² từ tâm elip tới đáy DƯỚI, đo dọc trục. Cũng ĐỘ DÀI² ở cả
    # hai cách khai: `L` là tỉ lệ khi `|u| = h` và là khoảng cách khi `|u| = 1`,
    # và `L²·|u|²` triệt tiêu đúng khác biệt ấy (đo được: 100 ở cả hai).
    duoi_sq = L * L * uu
    if L < 0 or duoi_sq > s.height_sq:
        raise GeometryError(
            ERR_KHONG_CAT,
            "hình trụ: mặt phẳng cắt trục NGOÀI khối — tâm thiết diện không "
            f"nằm giữa hai đáy (khoảng cách² từ đáy = "
            f"{duoi_sq if L >= 0 else '(âm)'}, cần trong [0, {s.height_sq}])")
    if duoi_sq < h_half_sq or not _con_cho_toi_day_tren(
            s.height_sq, duoi_sq, h_half_sq):
        raise GeometryError(
            ERR_ELIP_CAT_DAY,
            "hình trụ: elip BỊ MỘT ĐÁY CẮT — giao tuyến khi ấy không còn là "
            "một elip đầy đủ mà là cung elip ghép cung tròn, thứ phiên bản này "
            f"không biểu diễn được. Nửa trục dọc² = {h_half_sq}, cách đáy dưới² "
            f"= {duoi_sq}, chiều cao² = {s.height_sq}.")

    # Hai phương trục, cả hai ở ℚ³ — xem docstring của `Ellipse3`.
    minor_dir = u.cross(n)
    if minor_dir.is_zero():          # đã loại ở trên; giữ như bất biến
        raise GeometryError(ERR_KHOI_CONG_HONG,
                            "hình trụ: trục và pháp tuyến cùng phương")
    major_dir = n.cross(minor_dir)
    return Ellipse3(tam, n, major_dir, minor_dir, semi_major_sq, semi_minor_sq)


def khong_sinh_diem_tren_mat_cong(ten_phep: str) -> GeometryError:
    """Lời từ chối CHUNG cho mọi phép đòi một điểm nằm trên mặt cong.

    Giao đường thẳng với mặt cong cho `t = (−B ± √Δ)/2A`, và toạ độ rơi vào
    `ℚ(√Δ)³`. `Vec3` là ℚ³ và **phải ở lại ℚ³**: mọi vị từ so bằng của kernel
    (`same_point`, `coplanar`, `point_on_plane`) dựa vào điều đó. Xấp xỉ nghiệm
    là đưa float vào đúng chỗ cả nhân này được dựng để tránh.
    """
    return GeometryError(
        ERR_NGOAI_BAO_DONG,
        f"'{ten_phep}' cần một điểm NẰM TRÊN mặt cong, và toạ độ của nó nói "
        "chung không hữu tỉ — phiên bản này không biểu diễn được. Các điểm "
        "hữu tỉ trên mặt (tâm, điểm vành đã khai) thì dùng được.")


#: Các điểm đồng phẳng hoặc không cùng nằm trên một mặt cầu duy nhất.
ERR_KHONG_NGOAI_TIEP = "NO_CIRCUMSCRIBED_SPHERE"


def circumscribed_sphere(points: Sequence[Point3]) -> tuple[Point3, Fraction]:
    """Tâm `I` và bình phương bán kính `R²` của mặt cầu ngoại tiếp hệ điểm `points` trong ℚ³.

    Dựng tất định từ giao của ba mặt phẳng trung trực không đồng trục, sau đó
    kiểm tra mọi điểm trong `points` đều cách đều `I` theo metric hiện hành.
    Ném `NO_CIRCUMSCRIBED_SPHERE` khi hệ điểm đồng phẳng hoặc không đồng cầu.
    """
    if len(points) < 4:
        raise GeometryError(
            ERR_KHONG_NGOAI_TIEP,
            "cần ít nhất 4 điểm không đồng phẳng để xác định duy nhất mặt cầu ngoại tiếp",
        )
    p0 = points[0]
    rest = list(points[1:])
    chosen: tuple[Point3, Point3, Point3] | None = None
    n = len(rest)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if det3(rest[i] - p0, rest[j] - p0, rest[k] - p0) != 0:
                    chosen = (rest[i], rest[j], rest[k])
                    break
            if chosen is not None:
                break
        if chosen is not None:
            break
    if chosen is None:
        raise GeometryError(
            ERR_KHONG_NGOAI_TIEP,
            "các điểm đồng phẳng hoặc suy biến — không xác định duy nhất mặt cầu ngoại tiếp",
        )
    pa, pb, pc = chosen
    pl1 = plane_through_point_perpendicular_to(midpoint(p0, pa), Line3.through(p0, pa))
    pl2 = plane_through_point_perpendicular_to(midpoint(p0, pb), Line3.through(p0, pb))
    pl3 = plane_through_point_perpendicular_to(midpoint(p0, pc), Line3.through(p0, pc))
    axis = intersect_plane_plane(pl1, pl2)
    center = intersect_line_plane(axis, pl3)
    r_sq = _m.norm_sq(p0 - center)
    if r_sq <= 0:
        raise GeometryError(ERR_KHONG_NGOAI_TIEP, "bán kính mặt cầu ngoại tiếp không dương")
    for pt in points[1:]:
        if _m.norm_sq(pt - center) != r_sq:
            raise GeometryError(
                ERR_KHONG_NGOAI_TIEP,
                "các đỉnh không cùng cách đều tâm — khối đa diện không có mặt cầu ngoại tiếp",
            )
    return center, r_sq


def intersect_plane_curved_planar_section(s: CurvedSolid, pl: Plane3) -> dict[str, Any]:
    """Dispatch & compute exact curved-solid planar section witness fields in ONE authoritative place.

    Supports sphere circles (`CIRCLE_PERP_AXIS`), cylinder rectangles parallel to axis
    (`RECTANGLE_PARALLEL_TO_AXIS`), cone isosceles triangles through apex
    (`ISOSCELES_TRIANGLE_THROUGH_APEX`), perpendicular-axis circles (`CIRCLE_PERP_AXIS`),
    and full interior oblique ellipses (`ELLIPSE_OBLIQUE_INTERIOR`).
    """
    _m.require_euclidean("intersect_plane_curved_planar_section")
    if s.kind == "ball":
        circ = intersect_plane_curved(s, pl)
        return {
            "section_type": "CIRCLE_PERP_AXIS",
            "center": circ.center,
            "normal": circ.normal,
            "radius_sq": circ.radius_sq,
            "area_sq": circ.radius_sq * circ.radius_sq,
            "is_pi_multiple": True,
        }

    from .measure import distance_sq_point_plane

    u = s.huong_truc
    n = pl.normal
    uu = u.dot(u)
    nu = n.dot(u)
    r2 = s.radius_sq

    if s.kind == "cylinder" and nu == 0:
        d_sq = distance_sq_point_plane(s.anchor, pl)
        if d_sq > r2:
            raise GeometryError(ERR_KHONG_CAT, "Plane misses finite cylinder.")
        if d_sq == r2:
            raise GeometryError(ERR_TIEP_XUC_DUONG_SINH, "Plane is tangent to cylinder along a single generatrix line.")
        area_sq = Fraction(4) * s.height_sq * (r2 - d_sq)
        foot0 = project_point_onto_plane(s.anchor, pl)
        foot1 = project_point_onto_plane(s.apex_or_top, pl)
        w = u.cross(n)
        ww = w.dot(w)
        h_sq = Fraction(r2 - d_sq, ww) if ww > 0 else None
        lam = None
        if h_sq is not None and h_sq >= 0:
            sr = sqrt_rational(h_sq)
            if isinstance(sr, Fraction):
                lam = sr
        poly_verts = (
            (foot0 - w.scale(lam), foot0 + w.scale(lam), foot1 + w.scale(lam), foot1 - w.scale(lam))
            if lam is not None
            else None
        )
        return {
            "section_type": "RECTANGLE_PARALLEL_TO_AXIS",
            "center": (foot0 + foot1).scale(Fraction(1, 2)),
            "normal": pl.normal,
            "area_sq": area_sq,
            "is_pi_multiple": False,
            "polygon_vertices": poly_verts,
            "chord_midpoint": foot0,
            "apex_or_top_foot": foot1,
            "chord_dir": w if ww > 0 else None,
            "half_chord_sq": h_sq,
        }

    if s.kind == "cone" and pl.signed_eval(s.apex_or_top) == 0:
        if u.cross(n).is_zero():
            raise GeometryError(ERR_TIEP_XUC, "Plane only meets finite cone at its apex point.")
        nn = n.dot(n)
        denom = uu * nn - nu * nu
        d_chord_sq = Fraction(nu * nu * uu, denom)
        if d_chord_sq > r2:
            raise GeometryError(ERR_KHONG_CAT, "Plane through apex misses cone base disk.")
        if d_chord_sq == r2:
            raise GeometryError(ERR_TIEP_XUC_DUONG_SINH, "Plane through apex is tangent along one generatrix.")
        area_sq = (r2 - d_chord_sq) * (s.height_sq + d_chord_sq)
        w = u.cross(n)
        ww = w.dot(w)
        v_rad = u.cross(w)
        nv = n.dot(v_rad)
        poly_verts = None
        m_chord = None
        h_sq = None
        if nv != 0 and ww > 0:
            t_mid = Fraction(-pl.signed_eval(s.anchor), nv)
            m_chord = s.anchor + v_rad.scale(t_mid)
            h_sq = Fraction(r2 - d_chord_sq, ww)
            if h_sq >= 0:
                sr = sqrt_rational(h_sq)
                if isinstance(sr, Fraction):
                    poly_verts = (s.apex_or_top, m_chord - w.scale(sr), m_chord + w.scale(sr))
        return {
            "section_type": "ISOSCELES_TRIANGLE_THROUGH_APEX",
            "normal": pl.normal,
            "area_sq": area_sq,
            "is_pi_multiple": False,
            "polygon_vertices": poly_verts,
            "chord_midpoint": m_chord,
            "apex_or_top_foot": s.apex_or_top,
            "chord_dir": w if ww > 0 else None,
            "half_chord_sq": h_sq,
        }

    if u.cross(n).is_zero():
        circ = intersect_plane_curved(s, pl)
        return {
            "section_type": "CIRCLE_PERP_AXIS",
            "center": circ.center,
            "normal": circ.normal,
            "radius_sq": circ.radius_sq,
            "area_sq": circ.radius_sq * circ.radius_sq,
            "is_pi_multiple": True,
        }

    el = intersect_plane_curved_ellipse(s, pl)
    return {
        "section_type": "ELLIPSE_OBLIQUE_INTERIOR",
        "center": el.center,
        "normal": el.normal,
        "semi_major_sq": el.semi_major_sq,
        "semi_minor_sq": el.semi_minor_sq,
        "area_sq": el.semi_major_sq * el.semi_minor_sq,
        "is_pi_multiple": True,
        "major_dir": el.major_dir,
        "minor_dir": el.minor_dir,
    }
