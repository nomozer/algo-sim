# -*- coding: utf-8 -*-
"""THẨM QUYỀN TÊN HIỂN THỊ — vật ngữ nghĩa được GỌI LÀ GÌ trước mặt học sinh.

    Semantic Program → Interpreter → **display_names** → Simulation State → Scene3D

─── VÌ SAO TỒN TẠI: MỘT THẨM QUYỀN ĐANG KHÔNG CÓ CHỦ ────────────────────────

`GEOMETRY_ARCHITECTURE_EXPRESSIVENESS_AUDIT §4` đo được: hợp đồng cảnh có đúng
**một** ô tên (`label`), và ô ấy gánh ba vai — ký hiệu ngắn in cạnh hình, tên
đọc được trong cây thành phần, mô tả trong ô soi. Khi mô hình không điền, `label`
**rơi về `id`**, và học sinh đọc `khoang_cach_hs √22` trên màn hình.

Hệ quả thứ hai, tệ hơn con số: tầng trình bày phải tự cắt gọt. `scene3d-
presentation.kyHieuNgan` đọc ngược `id` để có ký hiệu, `laVectoDangDiem` đọc
`producer` để đoán kiểu — renderer **suy lại ngữ nghĩa**, đúng thứ ranh giới R0
sinh ra để cấm.

Chỗ đúng để trả lời *"vật này gọi là gì"* là nơi biết **nó được dựng ra thế
nào**. Đó là tầng ngữ nghĩa, và đó là file này.

─── LUẬT SỐ MỘT: KHÔNG ĐỌC NGƯỢC ĐỊNH DANH ─────────────────────────────────

Tên hiển thị dẫn từ **phép dựng + toán hạng**, không từ hình dạng chuỗi của
`target_var`. Câu hỏi *"`A_prime` là ký hiệu gì"* có một thẩm quyền riêng đã tồn
tại — `source_entities.ky_hieu_toan` — và file này **gọi** nó chứ không tự bóc
tiền tố lần thứ hai.

─── LUẬT SỐ HAI: `id` KHÔNG BAO GIỜ LÀ TÊN MẶC ĐỊNH ────────────────────────

Thứ tự trả lời, đúng bốn bậc và **không có bậc thứ năm**:

    ① nhãn mô hình đã đặt, nếu nó thật sự là một cái tên;
    ② công thức gọi tên dẫn từ phép dựng (`_CACH_GOI`);
    ③ mô tả chung theo kiểu, kèm ký hiệu nếu có (*"Điểm A"*, *"Mặt phẳng"*);
    ✗ `id` thô — KHÔNG.

Bậc ① có một chốt: nhãn **trùng byte với `id`** chỉ được tin khi `id` ấy vốn là
một ký hiệu toán (`A`, `M`, `A'`). `label = "V_AMNP"` trùng `id = "V_AMNP"` thì
đó không phải mô hình đặt tên — đó là chưa ai đặt tên cả.

─── LUẬT SỐ BA: KÝ HIỆU CHỈ SINH KHI CÓ CĂN CỨ ────────────────────────────

`notation` là ký hiệu ngắn in cạnh vật trên khung 3D. Nó **được phép vắng**, và
`None` là câu trả lời đúng cho một khối tên `pyramid_S_ABCD`. Không bịa `M1`,
`P2` chỉ để có chữ — một nhãn bịa cạnh một vật là một mệnh đề sai về hình.

Hai nguồn hợp lệ, không có nguồn thứ ba:

  · **ghép từ ký hiệu của toán hạng** — `construct_plane(M,N,P)` → `(MNP)`,
    `measure.volume(khoi)` → `V(…)`. Đệ quy, và nó **đáy** ở ký hiệu của các
    điểm gốc.
  · **`ky_hieu_toan` của chính tên vật** — chỉ cho ĐIỂM và VECTƠ, những vật mà
    ký hiệu chính là tên. Với điểm gốc, `grounding_gate` đã chứng minh tên ấy
    **có trong đề** (`la_ten_nguon`, chốt ⑤ chống rửa năng lực), nên dùng nó
    không phải là tin lời mô hình.

Hai ngoại lệ cho MẶT PHẲNG (Owner 2026-10-26):

  · Tên nhiều điểm khai trong nhãn (`(ABCD)`, `(BCC′B′)`) được giữ NGUYÊN khi mọi
    điểm ấy nằm trên mặt phẳng — `points_on_plane` do tầng có bộ nhớ kiểm chính xác.
    Không rút thầm thành ba tên; khai một điểm ngoài mặt phẳng ⇒ nhãn không được tin.
  · Mặt phẳng dựng ra mà vẫn không có ký hiệu nào được GỌI là `(α)`, `(β)`… — chữ chưa
    có trong đề, theo thứ tự dựng — đánh dấu `notation_assigned` để lời kể nói "Gọi (α)
    là …". Đó là một tên trình bày, không phải dữ kiện; một dấu vuông góc ở chân H cạnh
    một mặt phẳng không tên khiến học sinh gán nhầm nó cho mặt phẳng có tên gần đó.

─── ĐIỀU FILE NÀY KHÔNG LÀM ────────────────────────────────────────────────

Không hình học, không đọc `memory`, không chạm `exact`/`value`. Nó nhận **xuất
xứ** (`producer` + `sources` + `label`) và trả **chữ**. Bảng `_CACH_GOI` khoá
theo **phép dựng**, tuyệt đối không theo dạng bài: một nhánh `if "chóp" in …` ở
đây là special-case theo họ hình, đúng thứ `§7` của audit chứng minh là hiện
không có chỗ nào.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Optional

from .solid_faces import phan_loai_bang_mat
from .source_entities import ky_hieu_toan

__all__ = ["ten_hien_thi", "ky_hieu_dai_luong", "MO_TA_KIEU"]


#: Mô tả chung theo kiểu — bậc ③, khi không có nhãn lẫn công thức gọi tên.
#:
#: Cố ý **không** kèm ký hiệu ở đây; `_bac_ba` ghép ký hiệu vào nếu có. Tách ra
#: để bảng này thuần là "kiểu này gọi là gì trong tiếng Việt".
MO_TA_KIEU: dict[str, str] = {
    "point3": "Điểm",
    "vector3": "Vectơ",
    "line3": "Đường thẳng",
    "plane3": "Mặt phẳng",
    "polygon3": "Đa giác",
    "solid": "Khối đa diện",
    "section": "Thiết diện",
    "circle3": "Đường tròn",
    "segment3": "Đoạn thẳng",
    # MỘT danh từ cho ba hình ở tầng KIỂU. Danh từ riêng của từng hình (khối
    # cầu · hình trụ · hình nón) do `curved.KHOI_CONG` sở hữu và `_CACH_GOI`
    # tra — không chép nó sang đây thành bảng thứ hai.
    "curved_solid": "Khối cong",
    # `ellipse3` vào `MemoryType` từ 2026-09-07 nhưng ba bảng ở tầng này không
    # đi theo, nên hai ca thiết diện xiên của lượt nghiệm thu cuối giao ra
    # `Diện tích «đối tượng»`. Xem `test_display_names_ellipse.py`.
    "ellipse3": "Elip",
    "quantity": "Đại lượng đo",
}

#: Kiểu mà ký hiệu **chính là tên vật** — điểm và vectơ.
#:
#: Đường/mặt/khối KHÔNG nằm đây: `line_AB` không phải ký hiệu của đường `AB`,
#: và ký hiệu đúng của nó ghép được từ hai đầu mút. Cho chúng vào đây là mở
#: đường cho `plane_MNP` hiện nguyên si lên khung.
_KIEU_KY_HIEU_LA_TEN = ("point3", "vector3")


def ky_hieu_dai_luong(ten: str) -> Optional[str]:
    """Ký hiệu ngắn của một biến đại lượng do compiler đặt tên.

    Đây là cùng một quy tắc mà readout và trace cần dùng. Giữ nó tại thẩm
    quyền display-name ngăn interpreter tự dựng thêm bảng/regex đặt tên.
    """
    if ten.endswith("_length"):
        kh = ky_hieu_toan(ten[:-7])
    elif re.fullmatch(r"[a-zA-Z][a-zA-Z0-9₀-₉'’′]*", ten):
        kh = ten
    else:
        kh = None
    return kh.replace("'", "′") if kh else None


#: Danh từ NGẮN của mỗi kiểu, viết thường — dùng khi phải nhắc tới một vật
#: bên trong một câu khác mà nó không có ký hiệu.
#:
#: Tách khỏi `MO_TA_KIEU` (viết hoa, đứng một mình) vì hai vai khác nhau về
#: chính tả: *"Mặt phẳng"* mở đầu một câu, *"mặt phẳng"* nằm giữa một câu.
_DANH_TU_NGAN: dict[str, str] = {
    "point3": "điểm", "vector3": "vectơ", "line3": "đường thẳng",
    "segment3": "đoạn thẳng",
    "plane3": "mặt phẳng", "polygon3": "đa giác", "solid": "khối",
    "section": "thiết diện", "quantity": "đại lượng",
    "circle3": "đường tròn", "curved_solid": "khối cong",
    "ellipse3": "elip",
}

#: Dấu bọc khi một CỤM TỪ được nhúng vào câu khác.
#:
#: ─── VÌ SAO CẦN, ĐO ĐƯỢC Ở WAVE G4 ─────────────────────────────────────
#:
#: Không bọc thì hai toán hạng dính vào nhau và câu thành mơ hồ:
#:
#:     Giao tuyến của Mặt phẳng qua B và vuông góc với SC và (ABCD)
#:                                   └── "và" của toán hạng ─┘ └── "và" nối ──┘
#:
#: Người đọc không tách được đâu là hết toán hạng thứ nhất. Bọc thì tách được
#: bằng CẤU TRÚC, không phải bằng cách đoán:
#:
#:     Giao tuyến của «Mặt phẳng qua B và vuông góc với SC» và (ABCD)
#:
#: Dùng guillemet chứ không dùng ngoặc đơn: ngoặc đơn đã mang nghĩa *mặt
#: phẳng* trong ký hiệu hình học (`(ABC)`), và mượn nó ở đây là dựng một nghĩa
#: thứ hai cho cùng một dấu.
_MO, _DONG = "«", "»"
_NO_WRAP_NOUNS: frozenset[str] = frozenset(_DANH_TU_NGAN.values()) | frozenset({
    "hình nón", "hình trụ", "hình nón cụt", "đường tròn giao tuyến", "giao tuyến",
})


def _boc(t: str) -> str:
    """Cụm nhiều chữ thì bọc; một ký hiệu thì để trần.

    Danh từ chung theo kiểu (*"thiết diện"*, *"hình nón"*, *"hình trụ"*) không
    phải một tên lồng, nên không bọc: *"Diện tích thiết diện"*, *"Thể tích hình nón"*.
    """
    if (
        " " not in t
        or t in _NO_WRAP_NOUNS
        or (t.startswith("giao tuyến ") and _MO not in t)
    ):
        return t
    return f"{_MO}{t}{_DONG}"


def _ghep(*phan: Optional[str]) -> Optional[str]:
    """Ghép ký hiệu toán hạng; thiếu **một** cái là hỏng cả — trả `None`.

    Fail-closed có chủ đích: `(M?P)` tệ hơn hẳn không có ký hiệu nào, vì nó
    trông như một ký hiệu thật.
    """
    return None if any(p is None for p in phan) else "".join(p for p in phan
                                                             if p is not None)


# ── ① CÔNG THỨC GỌI TÊN, khoá theo PHÉP DỰNG ───────────────────────────────
#
# Khoá là `producer` do `simulation_state._provenance` phát: `construct_point.
# <kind biểu thức>` cho điểm dựng, tên câu lệnh cho các phép dựng khác,
# `measure.<quantity>` cho phép đo, `<kind biểu thức>` cho `assign` hình học.
#
# Mỗi mục là `(dựng CÂU, dựng KÝ HIỆU)`. `None` ở vế thứ hai nghĩa là phép này
# không có ký hiệu ghép được — không phải quên.
#
# `s` là danh sách TÊN HIỂN THỊ của toán hạng, `k` là danh sách KÝ HIỆU của
# chúng (phần tử có thể `None`).
_CACH_GOI: dict[str, tuple[Callable[[list[str]], str],
                           Optional[Callable[[list[Optional[str]]], Optional[str]]]]] = {
    # ── điểm dựng ra ──────────────────────────────────────────────────────
    "construct_point.midpoint": (
        lambda s: f"Trung điểm của {s[0]} và {s[1]}", None),
    "construct_point.divide_segment": (
        lambda s: f"Điểm chia đoạn nối {s[0]} và {s[1]}", None),
    "construct_point.translate": (
        lambda s: f"Ảnh của {s[0]} qua phép tịnh tiến theo {s[1]}", None),
    "construct_point.project_onto": (
        lambda s: f"Hình chiếu của {s[0]} lên {s[1]}", None),
    "construct_point.intersect_line_plane": (
        lambda s: f"Giao điểm của {s[0]} và {s[1]}", None),
    "construct_point.intersect_line_line": (
        lambda s: f"Giao điểm của {s[0]} và {s[1]}", None),
    # ── vật dựng ra ───────────────────────────────────────────────────────
    "construct_line": (
        lambda s: f"Đường thẳng qua {s[0]} và {s[1]}", lambda k: _ghep(k[0], k[1])),
    "construct_segment": (
        lambda s: f"Đoạn thẳng nối {s[0]} và {s[1]}" if len(s) >= 2 else (f"Đoạn thẳng {s[0]}" if s else "Đoạn thẳng"),
        lambda k: _ghep(k[0], k[1]) if len(k) >= 2 else (k[0] if k else None),
    ),
    "construct_plane": (
        lambda s: f"Mặt phẳng qua {', '.join(s)}",
        lambda k: _ghep("(", *k, ")")),
    # KHÔNG toán hạng ⇒ không ghép được ký hiệu, nên vế ký hiệu là `None` và
    # nhãn của mô hình (`(α)`) là nguồn duy nhất — đúng nhánh ① của
    # `ten_hien_thi`. Vai trò nói CÁCH DỰNG chứ không chép lại phương trình:
    # phương trình đã có trong lời kể của bước dựng, và một chuỗi hệ số in
    # cạnh vật trên khung 3D thì dài mà không dạy thêm gì.
    "construct_plane_from_equation": (
        lambda s: "Mặt phẳng cho bằng phương trình", None),
    "construct_polygon": (
        lambda s: f"Đa giác {', '.join(s)}", lambda k: _ghep(*k)),
    "construct_solid": (
        lambda s: f"Khối đa diện dựng từ {', '.join(s)}", None),
    "construct_section": (
        lambda s: f"Thiết diện của {s[0]} cắt bởi {s[1]}", None),
    "intersect_plane_plane": (
        lambda s: f"Giao tuyến của {s[0]} và {s[1]}", None),
    "plane_perpendicular_to_line": (
        lambda s: f"Mặt phẳng qua {s[0]} và vuông góc với {s[1]}", None),
    "line_perpendicular_to_plane": (
        lambda s: f"Đường thẳng qua {s[0]} và vuông góc với {s[1]}", None),
    "vector_from_points": (
        lambda s: f"Vectơ từ {s[0]} đến {s[1]}", lambda k: _ghep(k[0], k[1])),
    # ── phép ĐO ───────────────────────────────────────────────────────────
    #
    # Tên phải nói đúng ĐẠI LƯỢNG, không nói đại lượng gần đúng: giá trị của
    # `angle_cos_sq` là **cos² của góc**, không phải góc. Gọi nó là "Góc giữa…"
    # rồi in ra `1/2` là để học sinh đọc một con số dưới một cái tên sai.
    "measure.distance": (
        lambda s: f"Khoảng cách giữa {s[0]} và {s[1]}",
        lambda k: _ghep("d(", k[0], ", ", k[1], ")")),
    "measure.angle_cos_sq": (
        lambda s: f"Côsin bình phương của góc giữa {s[0]} và {s[1]}",
        lambda k: _ghep("cos²(", k[0], ", ", k[1], ")")),
    "measure.angle_cos": (
        lambda s: f"Côsin của góc giữa {s[0]} và {s[1]}",
        lambda k: _ghep("cos(", k[0], ", ", k[1], ")")),
    "measure.volume": (
        lambda s: f"Thể tích {'khối cầu' + s[0][7:] if s[0].startswith('mặt cầu') else s[0]}",
        lambda k: _ghep("V(", k[0], ")")),
    # `S(…)` là ký hiệu SGK cho diện tích, cùng họ với `V(…)` ngay trên. Không
    # dựng một quy ước thứ hai cho cùng một loại đại lượng.
    "measure.area": (
        lambda s: f"Diện tích {'hình tròn' + s[0][10:] if s[0].lower().startswith('đường tròn') else s[0]}",
        lambda k: _ghep("S(", k[0], ")")),
    "measure.radius": (
        lambda s: f"Bán kính {s[0]}", lambda k: _ghep("R(", k[0], ")")),
    "measure.lateral_area": (
        lambda s: (
            f"Diện tích {'mặt cầu' + s[0][8:] if s[0].lower().startswith('khối cầu') else s[0]}"
            if "cầu" in s[0].lower()
            else f"Diện tích xung quanh của {s[0]}"
        ),
        lambda k: _ghep("S_xq(", k[0], ")")),
    "assign.volume_ratio": (
        lambda s: f"Tỉ số của {s[0]} và {s[1]}",
        lambda k: _ghep(k[0], "/", k[1])),
    "assign.residual_volume": (
        lambda s: f"Hiệu của {s[0]} trừ {', '.join(s[1:])}",
        lambda k: _ghep(k[0], *(f" - {x}" for x in k[1:]))),
    # ── hình cong ─────────────────────────────────────────────────────────
    "intersect_plane_curved": (
        lambda s: f"Đường tròn giao của {s[0]} và {s[1]}", None),
    # Thiết diện XIÊN — cùng hình dạng bài toán với đường tròn giao ngay trên,
    # khác đúng một kiểu. Nên câu gọi tên soi gương câu ấy thay vì phát minh
    # một cách viết thứ hai: học sinh gặp hai bài cạnh nhau và phải đọc được
    # rằng chúng cùng một phép dựng, chỉ khác mặt phẳng cắt nghiêng hay không.
    "intersect_plane_curved_ellipse": (
        lambda s: f"Elip giao của {s[0]} và {s[1]}", None),
}
#: Khối cong khai bằng ĐẠI LƯỢNG (`construct_curved_solid.radius` / `height`): cùng khoá producer, nhận chỉ các nguồn ĐIỂM.
_CACH_GOI_DAI_LUONG: dict[str, tuple[Callable[[list[str]], str], Optional[Callable[[list[Optional[str]]], Optional[str]]]]] = {}

# Ba cách gọi khối cong, **DẪN XUẤT** từ `curved.KHOI_CONG` chứ không viết tay:
# danh từ của mỗi hình thuộc về thẩm quyền của LOẠI, và chép nó sang đây là
# dựng bảng thứ hai — đúng thứ `TU_PHEP_DUNG` đã bị gỡ vì.
#
# Nhập trong hàm-thân-module để tránh vòng nhập ở thời điểm nạp: file này nằm
# ở tầng TRÌNH BÀY, `geometry.curved` ở tầng nhân.
def _nap_ten_khoi_cong() -> None:
    from ..geometry.curved import KHOI_CONG

    for kc in KHOI_CONG.values():
        if kc.co_truc:
            def cau(s: list[str], _n: str = kc.danh_tu,
                    _v: str = kc.vai_dinh) -> str:
                return f"{_n} đáy tâm {s[0]}, {_v} {s[1]}, qua {s[2]}"
        else:
            def cau(s: list[str], _n: str = kc.danh_tu) -> str:  # noqa: F811
                return f"{_n} tâm {s[0]}, đi qua {s[-1]}"
        _CACH_GOI[f"construct_curved_solid.{kc.kind}"] = (cau, None)

        # Khai bằng ĐẠI LƯỢNG (`radius` / `height`): không có điểm vành để "qua" — gọi tên bằng các ĐIỂM nguồn thôi.
        def cau_dl(s: list[str], _n: str = kc.danh_tu, _v: str = kc.vai_dinh, _truc: bool = kc.co_truc) -> str:
            if _truc and len(s) >= 2:
                return f"{_n} đáy tâm {s[0]}, {_v} {s[1]}"
            return f"{_n} {'đáy tâm' if _truc else 'tâm'} {s[0]}"
        _CACH_GOI_DAI_LUONG[f"construct_curved_solid.{kc.kind}"] = (cau_dl, None)


_nap_ten_khoi_cong()


def _phan_loai_khoi(dinh: list, mat: list) -> Optional[tuple[str, list[int], list[int]]]:
    """Loại khối HỌC SINH gọi tên được, suy từ TOPOLOGY + hình học chính xác.

    `(loai, a, b)`: chóp ⇒ `a = [đỉnh]`, `b = đáy`; lăng trụ ⇒ `a = đáy`,
    `b = đỉnh tương ứng của đáy kia`. Không nhận ra ⇒ `None` (giữ cách gọi
    chung). KHÔNG đọc tên bài, tên họ hay nhãn đỉnh — chỉ bảng mặt và toạ độ.

    Phần TỔ HỢP là `solid_faces.phan_loai_bang_mat` (thẩm quyền tô-pô chung với
    `formation`); ở đây lấy cách đọc ĐẦU TIÊN — đúng như trước khi tách — rồi tinh
    chỉnh bằng hình học chính xác (đứng · hình hộp · lập phương).
    """
    cach = phan_loai_bang_mat(len(dinh), mat)
    if not cach:
        return None
    loai, a, b = cach[0]
    if loai == "pyramid":
        return loai, a, b
    day, tren = a, b
    canh_ben = [dinh[tren[k]] - dinh[day[k]] for k in range(len(day))]
    canh_day = [dinh[day[(k + 1) % len(day)]] - dinh[day[k]] for k in range(len(day))]
    from ..geometry import metric as _m        # exact-dimensions: ⊥ và độ dài theo metric của khung
    dung = all(_m.dot(c, e) == 0 for c in canh_ben for e in canh_day)
    chu_nhat = dung and len(day) == 4 and all(
        _m.dot(canh_day[k], canh_day[(k + 1) % 4]) == 0 for k in range(4))
    if chu_nhat and _m.norm_sq(canh_ben[0]) == _m.norm_sq(canh_day[0]) == _m.norm_sq(canh_day[1]):
        return "cube", list(day), tren
    if chu_nhat:
        return "cuboid", list(day), tren
    return ("right_prism" if dung else "prism"), list(day), tren


#: Danh từ học sinh dùng cho từng loại khối đã nhận ra.
_DANH_TU_KHOI = {
    "pyramid": "Hình chóp", "prism": "Lăng trụ", "right_prism": "Lăng trụ đứng",
    "cuboid": "Hình hộp chữ nhật", "cube": "Hình lập phương",
}

#: *"Đại lượng này là gì"* theo PHÉP ĐO sinh ra nó — thay cho "Đại lượng đo".
_VAI_DAI_LUONG = {
    "measure.volume": "Thể tích khối", "measure.area": "Diện tích",
    "measure.distance": "Khoảng cách", "measure.angle_cos_sq": "Côsin bình phương của góc",
    "measure.angle_cos": "Côsin của góc", "measure.radius": "Bán kính",
    "measure.lateral_area": "Diện tích xung quanh",
    "assign.volume_ratio": "Tỉ số thể tích",
    "assign.residual_volume": "Thể tích phần còn lại",
}


def _la_ten_that(nhan: Any, ten: str) -> bool:
    """Nhãn mô hình đặt có phải một cái TÊN, hay chỉ là định danh chép lại?

    Trùng byte với `id` thì chỉ tin khi `id` ấy vốn là ký hiệu toán. `label =
    "A"` trên điểm `A` là mô hình nói đúng; `label = "V_AMNP"` trên `V_AMNP` là
    chưa ai đặt tên cả.
    """
    if not isinstance(nhan, str) or not nhan.strip():
        return False
    return nhan != ten or ky_hieu_toan(ten) is not None


#: Nhãn mô hình khai cho một mặt phẳng, khi nó là TÊN một chữ: `(P)`, `(Q′)`, `(α)`.
_TEN_MP_KHAI = re.compile(r"\(((?:[A-Z][0-9₀-₉]*|[α-ωΑ-Ω])['’′]?)\)")


def _ten_mp_khai(nhan: Any) -> Optional[str]:
    """`"(P′)"` → `"P'"`; không phải tên mặt phẳng một chữ ⇒ `None`."""
    m = _TEN_MP_KHAI.fullmatch(nhan.strip()) if isinstance(nhan, str) else None
    return m.group(1).replace("’", "'").replace("′", "'") if m else None


#: Nhãn khai cho một đường thẳng là TÊN một chữ: `Δ`, `Δ1`, `d`, `d′`.
_TEN_DUONG_KHAI = re.compile(r"(?:[Δa-z][0-9]*)['’′]?")


#: Nhãn mặt phẳng dạng tên nhiều điểm: `(ABCD)`, `(BCC′B′)`, `(A1B1C1)`.
_TEN_MP_NHIEU_DIEM = re.compile(r"\(((?:[A-Z][0-9]*['’′]*){3,})\)")

#: Tên trình bày cho mặt phẳng không có ký hiệu (Owner 2026-10-26), theo thứ tự dựng.
_CHU_MP_GAN = "αβγδεθλμπστφψω"


def _tach_ten_diem(than: str, ky: set[str]) -> Optional[list[str]]:
    """Tách `than` thành dãy ký hiệu điểm trong `ky`; không tách trọn được ⇒ `None`."""
    if not than:
        return []
    for k in sorted(ky, key=len, reverse=True):
        if than.startswith(k):
            sau = _tach_ten_diem(than[len(k):], ky)
            if sau is not None:
                return [k, *sau]
    return None


def ten_hien_thi(
    thong_tin: dict[str, dict[str, Any]], *, prefer_declared_plane_names: bool = False,
    source_plane_names: frozenset[str] = frozenset(), unresolved: Optional[set[str]] = None,
) -> dict[str, dict[str, Optional[str]]]:
    """`{tên: {type, producer, sources, label}}` → bốn trường hiển thị mỗi vật.

    `unresolved` (GEO-BE-001, optional): filled with the names whose sentence still depends on a half-resolved operand
    after both phases — a true definition cycle. Their presentation fields never carry an id (the operand is called by
    its kind), and the caller can refuse or report them.

    ─── BỐN VAI, KHÔNG PHẢI MỘT TRƯỜNG GÁNH TẤT ────────────────────────────

        `label`      TÊN của vật — thứ đứng ở tiêu đề, ở cây thành phần.
        `notation`   KÝ HIỆU toán, hoặc `None`. In cạnh vật trên khung 3D.
        `reference`  CÁCH GỌI NGẮN khi vật này bị nhắc **trong câu của vật
                     khác**. Luôn có; không bao giờ là một câu dài.
        `role`       *"vật này là gì"* — một dòng dưới tên, không lặp lại tên.

    Trước 2026-09-03 chỉ có hai trường đầu, nên hai chỗ phải chữa cháy: câu
    của vật này nhúng **nguyên tên** của vật kia (đẻ ra *"Giao tuyến của Mặt
    phẳng qua B và vuông góc với SC và (ABCD)"*), và `role` phải dựng ở
    **frontend** bằng một bảng `producer → tiếng Việt` thứ hai. Cả hai biến
    mất khi tách đúng bốn vai.


    Nhận **toàn bộ** bảng một lần chứ không từng vật, vì ký hiệu của một vật
    dựng ghép từ ký hiệu các toán hạng — `(MNP)` cần biết `M`, `N`, `P` trước.
    Giải bằng đệ quy có ghi nhớ; toán hạng chưa có mặt trong bảng (đã bị lọc
    khỏi cảnh, hoặc là một hằng) thì coi như **không có ký hiệu**, và
    `_ghep` fail-closed lo phần còn lại.

    Đồ thị phụ thuộc của Semantic Program là DAG — `ir_static_check` cưỡng chế
    thứ tự định-nghĩa-trước-dùng — nhưng vòng lặp vẫn được chặn bằng `dang_giai`
    thay vì tin vào lời hứa ấy: một vòng ở đây là đệ quy vô hạn giữa lúc dựng
    cảnh, tức mất cả lượt chạy chứ không phải một nhãn xấu.

    Tên trình bày `(α)` (Owner 2026-10-26) cần ký hiệu CUỐI của cả bảng, nên có HAI lượt: lượt một không gán; mặt
    phẳng nào còn trống thì lượt hai gán chữ và tính lại mọi câu nhắc tới nó (`d(S, (α))`). KHÔNG gán khi đề viết một
    tên trong ngoặc mà không vật nào hiện tên ấy — mặt phẳng trống có thể chính là `(α)` của đề (mô hình gọi nó
    "mặt phẳng alpha"), và gán `(β)` khi ấy là nói trái đề.
    """
    ra = _mot_luot(thong_tin, {}, prefer_declared_plane_names, source_plane_names, unresolved)
    gan: dict[str, str] = {}
    # Trục: đúng MỘT đường dựng qua một điểm vuông góc với một mặt phẳng, chưa có ký hiệu ⇒ tên trình bày `Δ`
    # (cách sách gọi trục đường tròn ngoại tiếp đáy), trừ khi `Δ` đã có chủ.
    truc = [t for t, o in thong_tin.items() if o.get("type") == "line3"
            and o.get("producer") == "line_perpendicular_to_plane" and ra[t]["notation"] is None]
    if len(truc) == 1 and not any("Δ" in str(r["notation"] or "") for r in ra.values()) and not any(
            "Δ" in str(o.get("label") or "") for o in thong_tin.values()):
        gan[truc[0]] = "Δ"
    trong = [t for t, o in thong_tin.items() if o.get("type") == "plane3" and ra[t]["notation"] is None
             and _ten_mp_khai(o.get("label")) is None]
    da_hien = {(r["notation"] or "").strip("()").replace("′", "'") for r in ra.values()}
    thieu = sorted(set(source_plane_names) - da_hien)
    if trong and thieu:
        # Chỉ gán tên từ đề khi có đúng 1 mặt phẳng vô danh (`label=None`) dựng vuông góc với đường thẳng
        # và đúng 1 tên trong đề chưa có chủ (tránh đoán sai khi có nhiều mặt/tên như `_HAI_MP_TRONG`).
        if (
            len(trong) == 1
            and len(thieu) == 1
            and thong_tin[trong[0]].get("label") is None
            and thong_tin[trong[0]].get("producer") == "plane_perpendicular_to_line"
        ):
            gan[trong[0]] = f"({thieu[0]})"
    elif trong:
        chu_da_dung = set(source_plane_names) | da_hien | {
            c for o in thong_tin.values() for c in str(o.get("label") or "") if c in _CHU_MP_GAN}
        tu_do = (c for c in _CHU_MP_GAN if c not in chu_da_dung)
        gan.update({t: f"({c})" for t, c in zip(trong, tu_do)})
    if not gan:
        return ra
    if unresolved is not None:
        unresolved.clear()
    return _mot_luot(thong_tin, gan, prefer_declared_plane_names, source_plane_names, unresolved)


def _mot_luot(
    thong_tin: dict[str, dict[str, Any]], gan_ten: dict[str, str], prefer_declared_plane_names: bool,
    source_plane_names: frozenset[str], chua_giai: Optional[set[str]] = None,
) -> dict[str, dict[str, Optional[str]]]:
    """Một lượt đặt tên; `gan_ten` = tên trình bày đã quyết cho các mặt phẳng còn trống (`ten_hien_thi`)."""
    ky_hieu: dict[str, Optional[str]] = {}
    nhan: dict[str, str] = {}
    goi_ngan: dict[str, str] = {}
    vai: dict[str, str] = {}
    dang_giai: set[str] = set()
    # Một tên khai cho HAI mặt phẳng thì không chỉ được mặt nào — không tên nào thắng tên ghép.
    so_mp_khai: dict[str, int] = {}
    for o in thong_tin.values():
        if o.get("type") == "plane3" and (t := _ten_mp_khai(o.get("label"))):
            so_mp_khai[t] = so_mp_khai.get(t, 0) + 1
    tu_dat: set[str] = set()
    nhan_sai: set[str] = set()
    # GEO-BE-001: names whose sentence was built while an operand was still being resolved (its symbol not final yet).
    dung_som: set[str] = set()

    def _dua_vao(p: str, dich: str) -> bool:
        """Does the DEFINITION of `p` (its `sources`, transitively) use `dich`?"""
        thay, ngan = set(), [p]
        while ngan:
            x = ngan.pop()
            for s in (thong_tin.get(x) or {}).get("sources") or ():
                if s == dich:
                    return True
                if isinstance(s, str) and s in thong_tin and s not in thay:
                    thay.add(s)
                    ngan.append(s)
        return False

    def _ky_hieu_diem_rieng(p: str) -> Optional[str]:
        o = thong_tin.get(p) or {}
        lb = o.get("label")
        return (ky_hieu_toan(lb.strip()) if isinstance(lb, str) else None) or ky_hieu_toan(p)

    def _goi_tam(s: str) -> str:
        """How operand `s` is called inside another sentence — never its id (the fallback names its kind)."""
        return goi_ngan.get(s) or _DANH_TU_NGAN.get((thong_tin.get(s) or {}).get("type") or "", "đối tượng")

    def giai(ten: str) -> None:
        if ten in ky_hieu or ten in dang_giai:
            return
        dang_giai.add(ten)
        o = thong_tin[ten]
        loai = o.get("type") or ""
        prod = o.get("producer")
        nguon = [s for s in (o.get("sources") or []) if isinstance(s, str)]
        for s in nguon:
            if s in thong_tin:
                giai(s)

        cong_thuc = _CACH_GOI.get(prod or "")
        if prod in _CACH_GOI_DAI_LUONG and any((thong_tin.get(s) or {}).get("type") == "quantity" for s in nguon):
            cong_thuc = _CACH_GOI_DAI_LUONG[prod]
            nguon = [s for s in nguon if (thong_tin.get(s) or {}).get("type") != "quantity"]
        du_nguon = cong_thuc is not None and all(s in thong_tin for s in nguon)

        # ── KÝ HIỆU ────────────────────────────────────────────────────────
        kh: Optional[str] = None
        # ① Nhãn mô hình đặt, KHI nó tự nó đã là một ký hiệu toán. `S.ABCD` là
        #    ký hiệu chuẩn của một khối chóp và không phép ghép nào dựng lại
        #    được nó — thứ tự đỉnh–đáy không suy ra từ bảng mặt. `(ABCD)` hay
        #    `thiết diện` thì không phải ký hiệu, và `ky_hieu_toan` nói không.
        nhan_khai = o.get("label")
        if isinstance(nhan_khai, str):
            kh = ky_hieu_toan(nhan_khai.strip())
            # A declared one-letter plane name cannot be reconstructed from its three construction points.
            # Keep that explicit alias in references too; (ABC) still follows ordinary operand notation.
            # Default route: only a name the PROBLEM writes for a plane, and only when one plane declares it.
            ten_mp = _ten_mp_khai(nhan_khai) if kh is None and loai == "plane3" else None
            if ten_mp and (prefer_declared_plane_names
                           or (ten_mp in source_plane_names and so_mp_khai.get(ten_mp) == 1)):
                kh = nhan_khai.strip()
            # Tên nhiều điểm: giữ nguyên khi MỌI điểm khai nằm trên mặt phẳng (kiểm chính xác ở `points_on_plane`).
            m_nhieu = _TEN_MP_NHIEU_DIEM.fullmatch(nhan_khai.strip()) if kh is None and loai == "plane3" else None
            tren = o.get("points_on_plane")
            if m_nhieu and tren is not None:
                # GEO-BE-001: a point ON the plane is an incidence, not a definition input. A point whose own definition
                # goes through this plane (F = SD ∩ (MNP)) is never resolved from here — that call would come back into
                # the plane half-built and name it by its id. Its symbol for splitting the declared name is its own name.
                for p in tren:
                    if p in thong_tin and not _dua_vao(p, ten):
                        giai(p)
                ky_tren = {k.replace("'", "′") for p in tren
                           if (k := ky_hieu.get(p) or _ky_hieu_diem_rieng(p))}
                phan = _tach_ten_diem(m_nhieu.group(1).replace("'", "′").replace("’", "′"), ky_tren)
                if phan is not None and len(set(phan)) == len(phan):
                    kh = f"({''.join(phan)})"
                else:
                    nhan_sai.add(ten)
        # ①b Đường thẳng khai tên một chữ thường hoặc chữ Hy Lạp (`Δ`, `d`, `d′`) — tên đề/giáo viên đặt cho
        #    trục hay đường dựng, không ghép lại được từ hai điểm.
        if kh is None and loai == "line3" and isinstance(nhan_khai, str) and _TEN_DUONG_KHAI.fullmatch(nhan_khai.strip()):
            kh = nhan_khai.strip()
        # ② Tên vật, cho những kiểu mà ký hiệu CHÍNH LÀ tên.
        if kh is None and loai in _KIEU_KY_HIEU_LA_TEN:
            kh = ky_hieu_toan(ten)
        # ③ Ghép từ ký hiệu các toán hạng.
        if kh is None and du_nguon and cong_thuc[1] is not None:
            try:
                kh = cong_thuc[1]([ky_hieu.get(s) for s in nguon])
            except (IndexError, TypeError):
                kh = None
        # ④ Ký hiệu cho đại lượng đo được: độ dài đoạn thẳng (AB_length -> AB), tham số khối tròn xoay (R_* / h_*), hoặc biến witness (v -> v)
        if kh is None and loai == "quantity" and (not du_nguon or cong_thuc[1] is None):
            if ten.endswith("_length"):
                raw = ten[:-7]
                kh = ky_hieu_toan(raw)
            elif not prod and ten.startswith("R_"):
                kh = "R"
            elif not prod and ten.startswith("h_"):
                kh = "h"
            elif prod == "assign" and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9₀-₉'’]*", ten):
                kh = ten

        # ⑤ Chuẩn hoá ký hiệu sư phạm cho khối và phép đo hình học
        if loai == "solid" and kh is None:
            lbl = str(o.get("label") or "")
            m = re.search(r"([A-Z][A-Z0-9′\']*\.[A-Z][A-Z0-9′\']*)", lbl)
            if m:
                kh = m.group(1)


        # ⑥ KHỐI nhận ra từ topology ⇒ ký hiệu dựng từ tên đỉnh (`S.ABC`,
        #    `ABC.DEF`) khi mô hình chưa đặt. Chỉ đọc bảng mặt và toạ độ.
        hinh = o.get("solid") if loai == "solid" else None
        khoi = (_phan_loai_khoi(hinh["vertices"], hinh["faces"])
                if isinstance(hinh, dict) and len(nguon) == len(hinh["vertices"]) else None)
        if khoi:
            ten_dinh = [ky_hieu.get(s) or ky_hieu_toan(s) or s for s in nguon]
            khoi_a = "".join(ten_dinh[i] for i in khoi[1])
            khoi_b = "".join(ten_dinh[i] for i in khoi[2])
            if kh is None:
                kh = f"{khoi_a}.{khoi_b}"
        # ⑦ Mặt phẳng mô hình đặt tên kiểu *"Mặt phẳng (α): z = 3"* ⇒ `(α)`.
        if kh is None and loai == "plane3" and isinstance(nhan_khai, str) and ten not in nhan_sai:
            m = re.search(r"\((\w{1,6}′*)\)", nhan_khai)
            if m:
                kh = f"({m.group(1)})"
        # ⑦b Mặt phẳng vẫn không có ký hiệu ⇒ tên trình bày `(α)` mà `ten_hien_thi` đã quyết ở lượt một.
        if kh is None and ten in gan_ten:
            tu_dat.add(ten)
            kh = gan_ten[ten]
        # ⑧ Thiết diện mà MỌI đỉnh trùng một điểm có tên ⇒ ký hiệu là chu trình, ghép từ đúng ký hiệu mỗi
        #    đỉnh HIỆN. Một đỉnh không có ký hiệu ⇒ không có chu trình (không bao giờ rơi về `id` của nó).
        chu_trinh = o.get("section_vertex_names") if loai == "section" else None
        if kh is None and chu_trinh:
            for s in chu_trinh:
                if s in thong_tin:
                    giai(s)
            ten_dinh = [ky_hieu.get(s) for s in chu_trinh]
            if all(ten_dinh):
                kh = "".join(ten_dinh)

        if kh:
            kh = kh.replace("'", "′")
        ky_hieu[ten] = kh

        # ── CÂU GỌI TÊN, dựng ở HAI ĐỘ CHI TIẾT ──────────────────────────
        #
        # Cùng một công thức, hai bộ toán hạng — nên chỉ có MỘT bảng và không
        # có chỗ cho hai bản lệch nhau:
        #
        #   câu ĐẦY ĐỦ  toán hạng = ký hiệu, hoặc CÁCH GỌI NGẮN của nó (bọc
        #               nếu là cụm từ). Đây là tên của vật.
        #   cách gọi    toán hạng = ký hiệu, hoặc DANH TỪ theo kiểu. Không bao
        #   NGẮN        giờ nhúng một cụm từ, nên đệ quy dừng ở một tầng và
        #               không có câu nào dài vô hạn.
        cau: Optional[str] = None
        cau_ngan: Optional[str] = None
        if any(s in dang_giai for s in nguon):
            dung_som.add(ten)              # an operand is half-built: this sentence is redone once every symbol is final
        if du_nguon:
            try:
                if prod == "plane_perpendicular_to_line" and len(nguon) == 2:
                    pt_s, ln_s = nguon[0], nguon[1]
                    pt_info = thong_tin.get(pt_s) or {}
                    ln_info = thong_tin.get(ln_s) or {}
                    pt_src = list(pt_info.get("sources") or ())
                    ln_src = list(ln_info.get("sources") or ())
                    ln_disp = ky_hieu.get(ln_s)
                    pt_pair_syms = (
                        {f"{ky_hieu.get(pt_src[0])}{ky_hieu.get(pt_src[1])}",
                         f"{ky_hieu.get(pt_src[1])}{ky_hieu.get(pt_src[0])}"}
                        if len(pt_src) == 2 and ky_hieu.get(pt_src[0]) and ky_hieu.get(pt_src[1]) else set()
                    )
                    if (
                        ky_hieu.get(pt_s) is None
                        and pt_info.get("producer") == "construct_point.midpoint"
                        and len(pt_src) == 2
                        and (
                            (ln_src and set(pt_src) == set(ln_src))
                            or (ln_disp and ln_disp in pt_pair_syms)
                        )
                    ):
                        ln_str = _boc(ln_disp or _goi_tam(ln_s))
                        cau = f"Mặt phẳng trung trực của đoạn {ln_str}"
                        ln_short = ln_disp or _DANH_TU_NGAN.get(ln_info.get("type") or "", "đoạn thẳng")
                        cau_ngan = f"Mặt phẳng trung trực của đoạn {ln_short}"
                if cau is None:
                    args_cau: list[str] = []
                    for s in nguon:
                        s_info = thong_tin.get(s) or {}
                        if (
                            prod == "construct_point.divide_segment"
                            and ky_hieu.get(s) is None
                            and s_info.get("producer") == "construct_point.midpoint"
                            and len(s_info.get("sources") or ()) == 2
                        ):
                            ma, mb = s_info["sources"][:2]
                            ka, kb = ky_hieu.get(ma), ky_hieu.get(mb)
                            if ka and kb:
                                args_cau.append(f"trung điểm {ka}{kb}")
                                continue
                        args_cau.append(_boc(ky_hieu.get(s) or _goi_tam(s)))
                    cau = cong_thuc[0](args_cau)
                    cau_ngan = cong_thuc[0]([
                        ky_hieu.get(s)
                        or _DANH_TU_NGAN.get(thong_tin.get(s, {}).get("type") or "",
                                             "đối tượng")
                        for s in nguon])
            except (IndexError, TypeError):
                cau = cau_ngan = None

        # ── TÊN HIỂN THỊ ──────────────────────────────────────────────────
        # ① nhãn mô hình đặt · ② câu gọi tên · ③ mô tả chung theo kiểu
        if _la_ten_that(o.get("label"), ten) and ten not in nhan_sai:
            nhan[ten] = str(o["label"]).strip()
        elif cau is not None:
            nhan[ten] = cau
        elif loai == "quantity" and kh is not None:
            nhan[ten] = kh
        else:
            nhan[ten] = _bac_ba(loai, kh)
        # Khối nhận ra được: danh từ học sinh dùng, khi nhãn chỉ là ký hiệu trần
        # hoặc chưa nói tới ký hiệu (*"S.ABCD"*, *"Khối chóp"* ⇒ *"Hình chóp …"*).
        if khoi and kh and (kh not in nhan[ten] or nhan[ten].strip() == kh):
            nhan[ten] = f"{_DANH_TU_KHOI[khoi[0]]} {kh}"
        # Thiết diện: gọi bằng chu trình đỉnh nếu có, không thì bằng câu dựng
        # (*"Thiết diện của S.ABCD cắt bởi (α)"*) — không bằng nhãn nội bộ `(T)`.
        if loai == "section":
            if kh:
                nhan[ten] = f"Thiết diện {kh}"
            elif cau is not None:
                nhan[ten] = cau

        # ── CÁCH GỌI NGẮN — dùng khi vật này bị NHẮC TRONG một câu khác ───
        #
        # Nhãn mô hình đặt được xét ở đây, và **chỉ khi nó ngắn như một ký
        # hiệu** (không có dấu cách — cùng phép thử `_boc` dùng để quyết có bọc
        # guillemet hay không). Thiếu bậc này thì một khối cầu mô hình đã đặt
        # tên `(S)` vẫn bị nhắc bằng cả câu gọi tên của nó, và câu ấy lồng vào
        # tên vật khác:
        #
        #     Đường tròn giao của «Khối cầu tâm I, đi qua A» và (HUW)
        #     Đường tròn giao của (S) và (HUW)                    ← đúng
        #
        # Đo được ở `certify-curved-product.mjs` trên bài mẫu `cau-cat-mat-phang`.
        nhan_ngan = (str(o["label"]).strip()
                     if _la_ten_that(o.get("label"), ten) and ten not in nhan_sai
                     and " " not in str(o["label"]).strip() else None)
        goi_ngan[ten] = (kh or nhan_ngan or cau_ngan
                         or _DANH_TU_NGAN.get(loai, "đối tượng"))
        if kh is None and nhan_ngan is None:
            if loai == "section":
                # Thiết diện không có tên đỉnh bị nhắc trong câu khác bằng danh từ:
                # *"Diện tích thiết diện"*, không lồng cả câu gọi tên của nó.
                goi_ngan[ten] = _DANH_TU_NGAN["section"]
            elif prod == "intersect_plane_plane":
                if len(nguon) == 2:
                    p1, p2 = ky_hieu.get(nguon[0]), ky_hieu.get(nguon[1])
                    if p1 and p2 and " " not in p1 and " " not in p2:
                        goi_ngan[ten] = f"giao tuyến {p1} ∩ {p2}"
                    else:
                        goi_ngan[ten] = "giao tuyến"
                else:
                    goi_ngan[ten] = "giao tuyến"
            elif loai == "circle3":
                goi_ngan[ten] = _DANH_TU_NGAN["circle3"]
            elif loai == "plane3":
                goi_ngan[ten] = _DANH_TU_NGAN["plane3"]
            elif prod in ("construct_curved_solid.cone", "construct_curved_solid.cylinder", "construct_curved_solid.frustum"):
                goi_ngan[ten] = {
                    "construct_curved_solid.cone": "hình nón",
                    "construct_curved_solid.cylinder": "hình trụ",
                    "construct_curved_solid.frustum": "hình nón cụt",
                }[prod]

        # ── VAI TRÒ — *"vật này là gì"*, một dòng dưới tên ────────────────
        #
        # Trùng tên thì nói danh từ theo kiểu thay vì lặp lại: hai dòng giống
        # hệt nhau không thêm thông tin nào, chỉ chiếm chỗ.
        vai[ten] = (MO_TA_KIEU.get(loai, "Đối tượng")
                    if cau is None or cau == nhan[ten] else cau)
        if khoi:
            vai[ten] = (f"Đỉnh {khoi_a}, đáy {khoi_b}" if khoi[0] == "pyramid"
                        else f"Hai đáy {khoi_a} và {khoi_b}")
        if loai == "quantity":
            # BÍ DANH: `assign` chép nguyên một đại lượng khác. Nó LÀ đại lượng
            # ấy — mượn tên và ký hiệu thay vì tụt xuống "Đại lượng đo". Nó là
            # đáp số hay chỉ là một phép suy (cạnh lập phương bằng nhau) là câu
            # hỏi của tầng cảnh, nơi biết mục tiêu của đề; ở đây nói trung lập.
            la_bi_danh = (prod == "assign" and len(nguon) == 1
                          and thong_tin.get(nguon[0], {}).get("type") == "quantity")
            if la_bi_danh and kh is None:
                ky_hieu[ten] = ky_hieu.get(nguon[0])
                nhan[ten] = nhan.get(nguon[0], nhan[ten])
                goi_ngan[ten] = goi_ngan.get(nguon[0], goi_ngan[ten])
            vai[ten] = (_VAI_DAI_LUONG.get(prod or "")
                        or (f"Bằng {_goi_tam(nguon[0])}" if la_bi_danh else None)
                        or ("Giá trị tính được" if prod else None)
                        or ("Bán kính đáy cho trong đề" if ten.startswith("R_")
                            else "Chiều cao cho trong đề" if ten.startswith("h_")
                            else "Độ dài cho trong đề" if ten.endswith("_length")
                            else "Giá trị cho trong đề"))
            if not prod and ten.startswith("R_") and nhan.get(ten) in (None, "Đại lượng đo", ten):
                nhan[ten] = "Bán kính đáy"
                goi_ngan[ten] = "bán kính R"
            elif not prod and ten.startswith("h_") and nhan.get(ten) in (None, "Đại lượng đo", ten):
                nhan[ten] = "Chiều cao"
                goi_ngan[ten] = "chiều cao h"
        dang_giai.discard(ten)

    for ten in thong_tin:
        giai(ten)

    # GEO-BE-001, second phase: every symbol is now final. Redo each sentence built against a half-resolved operand, and
    # every name whose definition uses one of them (their sentences quoted the provisional text), in dependency order.
    if dung_som:
        lai = {t for t in thong_tin if t in dung_som or any(_dua_vao(t, x) for x in dung_som)}
        for t in lai:
            for bang in (ky_hieu, nhan, goi_ngan, vai):
                bang.pop(t, None)
            nhan_sai.discard(t)
            tu_dat.discard(t)
        dung_som.clear()
        for ten in thong_tin:
            if ten in lai:
                giai(ten)
    if chua_giai is not None:
        chua_giai |= dung_som              # still half-built after the second phase: a true definition cycle

    return {t: {"label": nhan[t], "notation": ky_hieu[t],
                "reference": goi_ngan[t], "role": vai[t],
                **({"notation_assigned": True} if t in tu_dat else {})}
            for t in thong_tin}


def _bac_ba(loai: str, kh: Optional[str]) -> str:
    """Mô tả chung theo kiểu, kèm ký hiệu nếu có. **Không bao giờ trả `id`.**

    Kiểu lạ ⇒ *"Đối tượng"*. Nghèo nàn, và đó là điểm: một kiểu mới thêm vào
    `MemoryType` mà quên bảng này sẽ hiện ra ngay trên màn hình, thay vì lặng
    lẽ in định danh máy như bản trước.
    """
    goc = MO_TA_KIEU.get(loai, "Đối tượng")
    return f"{goc} {kh}" if kh else goc
