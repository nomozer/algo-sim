# -*- coding: utf-8 -*-
"""ENGINE TẤT ĐỊNH của đường text → function calls → dựng → kiểm → Scene3D (run `text-to-geometry-functions`).

    lời gọi có kiểu (registry.doc_ke_hoach) → cổng nguồn (registry.kiem_nguon)
      → giải phụ thuộc + chọn BỐ CỤC (khung affine hữu tỉ + metric Gram G, `geometry.metric`)
      → kiểm lại MỌI dữ kiện trên bố cục (mâu thuẫn ⇒ INCONSISTENT_FACTS; dữ kiện engine đã dùng mà sai ⇒
        ENGINE_SELF_CHECK_FAILED)
      → IR `SemanticProgramSpec` HIỆN CÓ qua bộ tạo câu lệnh dùng chung `semantic_program.ir_builders`
      → `SemanticProgramInterpreter` + kernel HIỆN CÓ dưới `metric.using(G)` → `build_scene3d` HIỆN CÓ + `chart_metric`.

─── BỐ CỤC: VÌ SAO KHUNG AFFINE ─────────────────────────────────────────────
Tam giác đều / lục giác đều cạnh hữu tỉ không có toạ độ Euclid trong ℚ³ (pilot G05: mô hình viết `sqrt(3)` và bị
`IR_NOT_EXACT_RATIONAL`). Engine đặt đáy trong một khung affine chuẩn của hình (tam giác: (0,0),(1,0),(0,1); lục giác:
u, u+v, v, −u, −u−v, −v) và lấy ĐỘ DÀI từ ma trận Gram 2×2 dẫn xuất từ dữ kiện đề. Trục thứ ba e₃ vuông góc đáy theo
metric (G₁₃ = G₂₃ = 0), |e₃|² = h² ⇒ đỉnh ngoài đáy luôn ở z = 1, kể cả khi h vô tỉ. Bố cục là lựa chọn của engine
(`LAYOUT_DERIVED`), không mang độ dài nào — độ dài chỉ đến từ dữ kiện có nguồn.

─── CHÂN ĐƯỜNG CAO KHÔNG SUY ĐOÁN ───────────────────────────────────────────
Một điểm ngoài đáy chỉ được đặt khi CÓ lời gọi xác định chân: `perpendicular_line_plane` với một đầu nằm trong đáy
(chân = chính đầu ấy), hoặc `regular_pyramid` (chân = tâm đáy đều, theo định nghĩa). Không có ⇒ UNDERDETERMINED_POINT.
"""
from __future__ import annotations

import itertools
import json
import os
import re
import unicodedata
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import combinations
from math import gcd, isqrt, lcm
from typing import Any

from app.simulation.geometry import metric as _metric
from app.simulation.geometry.exact import GeometryError, Line3, Plane3, Vec3
from app.simulation.geometry.expression import (
    AREA,
    LENGTH,
    VOLUME,
    DerivedQuantityRecord,
    ExprDimensionError,
    ExprDomainError,
    ExprParseError,
    SymbolEnvironment,
    parse_quantity_expr,
)
from app.simulation.geometry import kernel as K
from app.simulation.geometry.predicates import parallel_planes, point_on_line, point_on_plane, parallel_line_plane, line_in_plane
from app.simulation.semantic_program import ir_builders as P

from .registry import (
    DINH_CAT_CANH,
    MAT_HAI_DUONG,
    MAT_RANG_BUOC,
    MAT_SONG_SONG,
    MAT_VUONG_DUONG,
    LoiGoi,
    TuChoi,
    _BAC_HAM_HOI_TAT_CA,
    _DIHEDRAL_BRACKET_RE,
    _P1,
    _cum_hoi,
    _muc_dai_luong_cua_goi,
    binh_phuong,
    chuan_hoa,
    doc_ke_hoach,
    doc_khang_dinh_loai_hinh,
    doc_so,
    kiem_nguon,
    nhan_cua_de,
    nhom_mat_nguon,
)
from .trig_construction_certificates import (
    ID_ADJ_FROM_HYP_COS,
    ID_ADJ_FROM_OPP_COT,
    ID_HYP_FROM_ADJ_COS,
    ID_HYP_FROM_OPP_SIN,
    ID_OPP_FROM_ADJ_TAN,
    ID_OPP_FROM_HYP_SIN,
    ID_PYTH_EQUAL_LEGS,
    ID_PYTH_HYP_FROM_LEGS,
    ID_PYTH_LEG_FROM_HYP,
    ID_PYTH_LEG_RATIO,
    ID_RHOMBUS_HALF_DIAG_COS,
    TrigCertificateError,
    build_trig_construction_certificate,
)

#: /6 (run `goal-directed-function-composition`): `ask_angle_lines` IR + independent line–line Gram verifier.
#: /7 (run `geometry-capability-expansion`): ratio points, right-angle-chain base, prism lateral vector, ⊥-line plane check.
#: /8 (run `composite-geometry`): determined derived bases, per-solid formation, independent volume certificates.
#: /9 (run `volume-reasoning`): exact volume ratio (`ask_volume_ratio`) and residual volume (`ask_residual_volume`) certificates.
#: /10 (run `typedfactnext-planner-bridge`): section vertices verified on their edge segment (0 < t ≤ 1, `kiem_dinh_cat`).
#: /11 (run `hybrid-contract-v2`, owner D5/D6): section closure certificate (`chung_chi_khep_kin` = exact `cross_section`),
#: declared-boundary verification; IR canonicalization limited to engine-owned names.
#: /12 (run `claude-to-codex-takeover`): `ask_distance_lines` refuses `SKEW_CLAIM_CONTRADICTED` when the question calls the
#: two lines "chéo nhau" but they are coplanar (NFC-normalised quote).
#: /13 (run `hybrid-v2-backend-generalization`): question planes are measured through the first non-collinear triple of
#: the whole label group (`chon_ba_mat`), every named label is checked coplanar, and the IR plane carries the full name.
#: /17 (run `hybrid-master-backend-replacement`): a named point on the axis is the section circle's centre and the small
#: cone's base centre, placed at the ratio height and kernel cross-checked with the solid's named points.
#: /18 (run `hybrid-master-backend-replacement`): certified inscribed spheres on convex polyhedra, sphere–plane tangency
#: with optional contact point, composite multi-sphere / axial-sphere execution, and 4-layer `relation_certificates`.
#: /19 (same run): student simulation requests, honest exit, empty base, and solid-class semantic invariants (PE-2).
#: /20 (same run): independent Gram/affine postcondition verifiers (`_MO_TA`) for composed projection and intersection
#: `Point` descriptors across goal chains and derived planes (`point_operand`).
#: /22 (C18): the definitions of a point named by a property — orthocenter, circumcenter — checked on the built figure in
#: the Gram metric (`_MO_TA`), every locus included, whatever composition the planner found.
#: /23 (run `pedagogical-simulation-integration`): a stated line ⊥ base that is no solid edge (projection foot, altitude
#: to a non-vertex foot) is drawn as a segment so its exact right-angle witness is shown — scene only, values unchanged.
#: /24 (run `hybrid-live-validation`): a `/2` stated-cut section whose named vertices do not cover the exact cross-section
#: refuses `SECTION_BOUNDARY_INCOMPLETE` (it reached the adapter as an invalid result); exact radicals accept intermediates
#: above `MAX_RADICAND²` whose square part is made of small primes (the domain ceiling itself is unchanged).
ENGINE_VERSION = "geometry-function-engine/24"
PLANE_SECTION_CERTIFICATE_VERSION = "plane-section-certificate/1"
PLANE_SECTION_CERTIFICATE_RULE = "engine_derived_plane_section"
PLANE_SECTION_CERTIFICATE_PRODUCER = "engine.kiem_chung_chi_thiet_dien"
RELATION_CERTIFICATE_VERSION = "geometric-relation-certificate/1"
Z = Fraction(0)
V3 = tuple[Fraction, Fraction, Fraction]


def ir_name(label: str) -> str:
    """Nhãn đề → tên máy của IR (`A'` → `A_prime`)."""
    return label.replace("'", "_prime")


# ── primitive bố cục: đa giác đều trong khung affine ────────────────────────
def regular_polygon_chart(k: int, side_sq: Fraction):
    """(đỉnh khung 2D theo vòng, Gram 2×2) của đa giác đều k cạnh, cạnh² = side_sq. Chỉ k ∈ {3, 4, 6}: với k khác,
    cos(2π/k) vô tỉ ⇒ không có Gram hữu tỉ ⇒ từ chối có mã thay vì xấp xỉ."""
    o, h = Fraction(1), Fraction(1, 2)
    if k == 3:
        return ((Z, Z), (o, Z), (Z, o)), ((side_sq, side_sq * h), (side_sq * h, side_sq))
    if k == 4:
        return ((Z, Z), (o, Z), (o, o), (Z, o)), ((side_sq, Z), (Z, side_sq))
    if k == 6:
        return (((o, Z), (o, o), (Z, o), (-o, Z), (-o, -o), (Z, -o)),
                ((side_sq, -side_sq * h), (-side_sq * h, side_sq)))
    raise TuChoi("UNSUPPORTED_REGULAR_POLYGON",
                 f"đa giác đều {k} cạnh không có khung hữu tỉ chính xác (chỉ 3, 4, 6)")


def _sqrt_q(x: Fraction) -> Fraction | None:
    if x < 0:
        return None
    a, b = isqrt(x.numerator), isqrt(x.denominator)
    return Fraction(a, b) if a * a == x.numerator and b * b == x.denominator else None


def _tach_nguyen(n: int) -> tuple[int, int]:
    """Exact integer decomposition `n = s² · sf` (`s >= 1`, `sf >= 1` squarefree)."""
    r = isqrt(n)
    if r * r == n:
        return r, 1
    s, sf, m = 1, 1, n
    c = 0
    while (m & 1) == 0:
        m >>= 1
        c += 1
    if c >> 1:
        s <<= (c >> 1)
    if c & 1:
        sf *= 2
    d = 3
    while d * d <= m:
        if m % d == 0:
            c = 0
            while m % d == 0:
                m //= d
                c += 1
            if c >> 1:
                s *= d ** (c >> 1)
            if c & 1:
                sf *= d
            r2 = isqrt(m)
            if r2 * r2 == m:
                return s * r2, sf
        d += 2
    if m > 1:
        sf *= m
    return s, sf


def _tach_can_q(q: Fraction, cids: tuple[str, ...] = ()) -> tuple[Fraction, int]:
    """Exact decomposition `q = coef² · d` (`coef ∈ ℚ_{>0}`, `d >= 1` squarefree)."""
    if q.numerator > 10**12 or q.denominator > 10**12:
        raise TuChoi("EXACT_DOMAIN_EXCEEDED", "hệ số hữu tỉ vượt ngưỡng phân tích căn chính xác", cids)
    sn, dn = _tach_nguyen(q.numerator)
    sd, dd = _tach_nguyen(q.denominator)
    coef = Fraction(sn, sd * dd)
    d = dn * dd
    if coef <= 0 or coef * coef * d != q:
        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "phân tích căn hữu tỉ không khớp bình phương gốc", cids)
    return coef, d


def _thua_so_nguyen_to_tap(ds: list[int]) -> list[int]:
    primes: set[int] = set()
    for x in ds:
        m = x
        if (m & 1) == 0:
            primes.add(2)
            while (m & 1) == 0:
                m >>= 1
        d = 3
        while d * d <= m:
            if m % d == 0:
                primes.add(d)
                while m % d == 0:
                    m //= d
            d += 2
        if m > 1:
            primes.add(m)
    return sorted(primes)


def _qf_norm(x: dict[int, Fraction]) -> dict[int, Fraction]:
    return {d: v for d, v in x.items() if v != 0}


def _qf_scale(x: dict[int, Fraction], s: Fraction) -> dict[int, Fraction]:
    return {} if s == 0 else {d: v * s for d, v in x.items() if v != 0}


def _qf_add(a: dict[int, Fraction], b: dict[int, Fraction]) -> dict[int, Fraction]:
    out = dict(a)
    for d, v in b.items():
        nv = out.get(d, Z) + v
        if nv == 0:
            out.pop(d, None)
        else:
            out[d] = nv
    return out


def _qf_sub(a: dict[int, Fraction], b: dict[int, Fraction]) -> dict[int, Fraction]:
    out = dict(a)
    for d, v in b.items():
        nv = out.get(d, Z) - v
        if nv == 0:
            out.pop(d, None)
        else:
            out[d] = nv
    return out


def _qf_mul(a: dict[int, Fraction], b: dict[int, Fraction]) -> dict[int, Fraction]:
    out: dict[int, Fraction] = {}
    for d1, v1 in a.items():
        for d2, v2 in b.items():
            g = gcd(d1, d2)
            d3 = (d1 // g) * (d2 // g)
            nv = out.get(d3, Z) + v1 * v2 * g
            if nv == 0:
                out.pop(d3, None)
            else:
                out[d3] = nv
    return out


def _qf_inv(x: dict[int, Fraction], primes: list[int]) -> dict[int, Fraction]:
    x = _qf_norm(x)
    if not x:
        raise ZeroDivisionError("zero multiquadratic element")
    if not primes:
        return {1: Fraction(1) / x[1]}
    p = primes[-1]
    rest = primes[:-1]
    even = {d: v for d, v in x.items() if d % p != 0}
    odd_div = {d // p: v for d, v in x.items() if d % p == 0}
    if not odd_div:
        return _qf_inv(even, rest)
    if not even:
        inv_b = _qf_inv(odd_div, rest)
        return _qf_norm({d * p: v / p for d, v in inv_b.items()})
    conj = _qf_norm({**even, **{d * p: -v for d, v in odd_div.items()}})
    norm = _qf_mul(x, conj)
    return _qf_mul(conj, _qf_inv(norm, rest))


def _qf_sign(x: dict[int, Fraction]) -> int:
    """Exact sign (`-1`, `0`, `+1`) in `ℝ` of `∑ c_d √d` via Besicovitch zero test + integer `isqrt` intervals."""
    x = _qf_norm(x)
    if not x:
        return 0
    den_lcm = lcm(*(v.denominator for v in x.values()))
    terms = [(v.numerator * (den_lcm // v.denominator), d) for d, v in x.items()]
    for exp in range(0, 512, 4):
        scale2 = 1 << (2 * exp)
        lo = hi = 0
        for a, d in terms:
            m = a * a * d * scale2
            r = isqrt(m)
            hi_r = r if r * r == m else r + 1
            if a > 0:
                lo += r
                hi += hi_r
            else:
                lo -= hi_r
                hi -= r
        if lo > 0:
            return 1
        if hi < 0:
            return -1
    raise TuChoi("EXACT_DOMAIN_EXCEEDED", "không tách được dấu biểu thức nhiều căn trong giới hạn bit chính xác")


@dataclass
class KetQuaTuyen:
    """Kết cục của đường mới. `REFUSED` luôn có `code` + `reason`; `SERVED` luôn có `scene3d` + `answers`."""

    status: str
    code: str | None = None
    reason: str | None = None
    failed_calls: tuple[str, ...] = ()
    answers: dict[str, str] = field(default_factory=dict)
    scene3d: dict[str, Any] | None = None
    trace: list[dict[str, Any]] = field(default_factory=list)
    program: dict[str, Any] | None = None
    points: dict[str, V3] = field(default_factory=dict)
    metric: list[list[str]] | None = None
    kernel_check: bool | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)
    #: Chương trình ĐÃ bổ sung dựng hình + kết quả thực thi + metric — đầu vào của tầng bày cảnh.
    spec: Any = None
    exec_result: Any = None
    chart_metric: Any = None
    #: Đáp số chính xác có cấu trúc: {"coef": hệ số, "dim": bậc theo a (0 khi đề dùng số), "unit": "a" | None}.
    answer_exact: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: "a" khi mọi độ dài đề cho theo a (bố cục dựng ở a = 1, đơn vị — không phải dữ kiện); None khi đề dùng số.
    length_unit: str | None = None
    #: Chẩn đoán của adapter AI (số lời gọi, usage, lời gọi trùng đã bỏ…) — rỗng khi lời gọi đến từ fixture.
    ai: dict[str, Any] = field(default_factory=dict)
    #: Dữ liệu có cấu trúc của lời từ chối (vd điểm chưa xác định) — để tầng trên chẩn đoán mà không phân tích câu chữ.
    details: dict[str, Any] = field(default_factory=dict)
    #: Chẩn đoán của planner nhánh B (lời gọi sinh ra, mục tiêu chứng minh đã kiểm…) — rỗng ở nhánh A.
    planner: dict[str, Any] = field(default_factory=dict)
    #: Kiểm một lời gọi (dict) trên hình ĐÃ dựng: True/False, None = không kiểm được. Chỉ có khi SERVED.
    checker: Any = field(default=None, repr=False, compare=False)
    #: Hợp đồng CHỈ mang tô-pô khối đề đã khai (`hop_dong_to_po_da_khai`) — cùng một giá trị cho bổ sung dựng hình và bày cảnh.
    declared_topology: Any = None
    #: Route-D `/4` envelope (run `hybrid-contract-v2`, `app/ai/adapter4_route.py`); None on every other route.
    route_d: dict[str, Any] | None = None
    #: Tên IR mà ĐỀ hỏi (CONTRACT-BE-1): biến đáp số của mỗi lời hỏi đã qua cổng nguồn + toán hạng phép đo của nó, trừ điểm
    #: phụ tươi do planner dựng. Cùng nghĩa `targets` mà tuyến LLM_ONLY đọc từ nghĩa vụ của `RequestContract`.
    targets: tuple[str, ...] = ()
    #: Chứng chỉ thiết diện dẫn xuất từ mặt phẳng (`plane-section-certificate/1`) do `kiem_chung_chi_thiet_dien` xác minh.
    section_certificates: tuple[dict[str, Any], ...] = ()
    #: Chứng chỉ quan hệ hình học 4 tầng (`geometric-relation-certificate/1`) cho `circumscribes`, `inscribed_in`, `tangent_to`.
    relation_certificates: tuple[dict[str, Any], ...] = ()


def hop_dong_to_po_da_khai(calls: tuple[LoiGoi, ...]) -> Any:
    """Tô-pô khối ĐỀ ĐÃ KHAI → `RequestContract(solid_topology=…)`, thẩm quyền ① của `formation.lop_khoi`.

    Khi câu nguồn viết ký hiệu chấm khớp lời gọi: chóp `S.ABC` (đỉnh + đáy), lăng trụ
    `ABC.A'B'C'` (đáy + đáy trên, ′ ’ ≡ ') hoặc lăng trụ viết liền có dấu phẩy `ABCA'B'C'`
    (cùng quy tắc đóng của `registry._tach_lang_tru_lien`).
    "Tứ diện ABCD" không nêu đỉnh — đỉnh trong lời gọi là lựa chọn của mô hình/planner ⇒ None, không bịa tô-pô.
    Nhiều khối trả map theo tập đỉnh IR; thiếu tô-pô trả None. Không đoán đỉnh từ bảng mặt của tứ diện.
    """
    from app.simulation.semantic_program.request_contract import PyramidTopologySpec, RequestContract

    from app.simulation.semantic_program.request_contract import PrismTopologySpec

    khoi = [c for c in calls if c.fn in ("pyramid", "regular_pyramid", "prism")]   # the calls `thu_khoi` builds solids from
    if len(khoi) != 1:
        # Internal per-solid contracts, never a provider/schema extension. Formation resolves by exact vertex identity.
        result = {}
        for c in khoi:
            contract = hop_dong_to_po_da_khai((c,))
            if contract is None:
                continue
            key = frozenset(map(ir_name, _labels(c)))
            if key in result and result[key] != contract:
                raise TuChoi("AMBIGUOUS_REFERENCE", "cùng tập đỉnh nhận hai tô-pô khối khác nhau", (c.id,))
            result[key] = contract
        return result or None
    a, nhan = khoi[0].args, r"A-Za-z0-9'′"
    phay = lambda s: s.replace("′", "'").replace("’", "'")    # A′, A’ and A' are the same source name
    dau = [phay(x) for x in (list(a.base) if khoi[0].fn == "prism" else [a.apex])]
    sau = [phay(x) for x in (list(a.top) if khoi[0].fn == "prism" else list(a.base))]
    lien_duoc = (
        khoi[0].fn == "prism"
        and 3 <= len(dau) <= 6
        and not any(x.endswith("'") for x in dau)
        and sau == [x + "'" for x in dau]
    )
    dau_cham = r"(?:\s*\.\s*)?" if lien_duoc else r"\s*\.\s*"
    ky_hieu = "".join(map(re.escape, dau)) + dau_cham + "".join(map(re.escape, sau))
    if not any(re.search(rf"(?<![{nhan}]){ky_hieu}(?![{nhan}])", phay(q)) for q in khoi[0].quotes):
        return None
    if khoi[0].fn == "prism":     # pedagogical-construction-sequencing: base / top face / lateral edges, source-declared
        return RequestContract(solid_topology=PrismTopologySpec(
            base_cycle=tuple(a.base), top_cycle=tuple(a.top), correspondence=tuple(zip(a.base, a.top)),
            lateral_structure="right" if a.right else None))           # review C3: an oblique prism is not declared right
    return RequestContract(solid_topology=PyramidTopologySpec(apex=a.apex, base_cycle=tuple(a.base)))


def thu_tu_su_pham(khoi_diem: list[tuple[str, list[dict[str, Any]]]], dinh_khoi: set[str]
                   ) -> tuple[list[tuple[str, list[dict[str, Any]]]], list[tuple[str, list[dict[str, Any]]]]]:
    """Point blocks `(name, statements)` in dependency order → (blocks the solids need, the rest), each in its original
    order. A block is needed when it is a solid vertex or (transitively) read by a needed block — a topological split, no
    statement is changed, so the kernel computes the same values (run `pedagogical-construction-sequencing`)."""
    ten = {t for t, _ in khoi_diem}

    def doc(x: Any) -> set[str]:
        if isinstance(x, str):
            return {x} & ten
        if isinstance(x, dict):
            return set().union(*map(doc, x.values())) if x else set()
        if isinstance(x, list):
            return set().union(*map(doc, x)) if x else set()
        return set()

    can = set(dinh_khoi) & ten
    for t, l in reversed(khoi_diem):               # reads only point to earlier blocks ⇒ one backward pass closes
        if t in can:
            can |= doc(l) - {t}
    return [b for b in khoi_diem if b[0] in can], [b for b in khoi_diem if b[0] not in can]


#: Fields of an IR statement that are never a reference to another variable (run `hybrid-contract-v2`, P1).
_KHONG_THAM_CHIEU = frozenset({"kind", "label", "target_var"})


def gop_doi_tuong_trung(khai: list[dict[str, Any]], lenh: list[dict[str, Any]], so_huu: set[str] | frozenset[str]
                        ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """IR canonicalization (run `backend-hybrid-contract-unification`), on the FINAL statement order: an engine-OWNED line
    / plane (`so_huu`: names `bien_dich` itself created for an operand, never a source name nor a labelled object) whose
    construction (IR kind + operand names) repeats one already in the program IS that object — the repeat is dropped and
    every later reference goes to the first. The kernel builds the same object from the same named operands, so values
    are unchanged; only declarations shrink. References are rewritten only in reference fields (`_KHONG_THAM_CHIEU`)."""
    dau: dict[tuple, str] = {}
    doi: dict[str, str] = {}

    def ve(x: Any, khoa_cha: str = "") -> Any:
        if isinstance(x, str):
            return x if khoa_cha in _KHONG_THAM_CHIEU else doi.get(x, x)
        if isinstance(x, dict):
            return {k: ve(v, k) for k, v in x.items()}
        if isinstance(x, list):
            return [ve(v, khoa_cha) for v in x]
        return x

    giu = []
    for st in lenh:
        st = ve(st) if doi else st
        if st["kind"] in ("construct_line", "construct_plane"):
            khoa = (st["kind"], st.get("through_a"), st.get("through_b"), tuple(st.get("through") or ()))
            if khoa in dau and st["target_var"] in so_huu and "label" not in st:
                doi[st["target_var"]] = dau[khoa]
                continue
            dau.setdefault(khoa, st["target_var"])
        giu.append(st)
    return [d for d in khai if d["name"] not in doi], giu


@dataclass
class _Khoi:
    name: str
    kind: str                  # pyramid | prism
    base: tuple[str, ...]
    apex: str | None = None
    top: tuple[str, ...] = ()
    right: bool = False
    regular: bool = False
    call: str = ""


def _key(c: LoiGoi) -> tuple:
    """Thứ tự CHÍNH TẮC của lời gọi — theo nội dung, không theo thứ tự AI liệt kê."""
    return (c.fn, json.dumps(c.args.model_dump(), ensure_ascii=False, sort_keys=True), c.id)


#: Pseudo call id of the internal similarity-scale unit (`_Dung._scale_unit`): names no source call.
SCALE_UNIT_ID = "__scale_unit__"


class _Dung:
    def __init__(self, calls: tuple[LoiGoi, ...], text: str, ky_hieu: str | None = None,
                 _flip_apices: frozenset[str] = frozenset(),
                 _free_h2_sample: Fraction | None = None, _scale_unit: Fraction | None = None,
                 _shape_units: tuple[tuple[frozenset, Fraction], ...] = (),
                 _free_tilt_sample: tuple[Fraction, int] | None = None) -> None:
        self.calls = tuple(sorted(calls, key=_key))
        self.text = text
        self.ky_hieu = ky_hieu
        self._flip_apices = _flip_apices
        #: Height-invariance probe (`dung_tu_loi_goi`): a placeholder h² used ONLY where the source fixes no height.
        self._free_h2_sample = _free_h2_sample
        #: Determinacy-audit trial tilt (`determinacy_audit.py` only, `None` in production): `(tau, dir_idx)` over ℚ.
        self._free_tilt_sample = _free_tilt_sample
        #: Similarity-scale probe (`_thu_chuan_hoa_ty_le`, run `certified-scale-cache-safety`): an INTERNAL construction
        #: unit given to ONE segment — the first edge of the first solid's base in its declared order — used only when
        #: the source states no length at all. It is never a call: the Source Gate grounds every call value, and this
        #: one has no source; it lives in `do_dai` under the pseudo id `SCALE_UNIT_ID` and in the scene's
        #: `scene_configuration`, never in the premises.
        self._scale_unit = _scale_unit
        goc = next((c for c in self.calls if c.fn in ("pyramid", "regular_pyramid", "prism")), None)
        self._scale_segment = (frozenset(list(goc.args.base)[:2]) if goc is not None and _scale_unit is not None
                               else None)
        #: Target-invariance probe (`_thu_bat_bien_muc_tieu`): ILLUSTRATIVE lengths for further base edges, used only once
        #: a `target-invariance-certificate/2` proved the goal independent of every free parameter — same channel
        #: (`do_dai`, pseudo id `SCALE_UNIT_ID`), never a call.
        self._shape_units = dict(_shape_units)
        self.free_height_for: set[str] = set()
        self.free_affine_for: set[str] = set()
        self.length_ratio_certificates: dict[str, tuple[Fraction, Fraction, Fraction]] = {}
        self.area_ratio_certificates: dict[str, tuple[Fraction, Fraction, Fraction]] = {}
        self.mirror_apices: set[str] = set()
        self.off_base_anchors: list[str] = []
        self.centroids: dict[str, tuple[str, ...]] = {}
        self.text_labels = nhan_cua_de(text)
        self.pts: dict[str, V3] = {}
        self.G2: tuple | None = None
        self.h2: Fraction | None = None
        self._deferred_h2: bool = False
        self._deferred_h2_calls: set[str] = set()
        self.dihedral_certificates: list[dict[str, Any]] = []
        self.trace: list[dict[str, Any]] = []
        self.dung: set[str] = set()             # id lời gọi engine ĐÃ DÙNG để dựng bố cục
        self.ten_mat_hoi: dict[tuple[str, str], list[str]] = {}   # `chon_ba_mat`
        self.khoi: dict[str, _Khoi] = {}
        self.tam: str | None = None
        self.midpoints: dict[str, tuple[str, str]] = {}
        self.divisions: dict[str, tuple[str, str, Fraction]] = {}   # P = (1 − t)A + tB (`divide_segment`)
        self.constructions: dict[str, LoiGoi] = {}
        self.lines: dict[str, Line3] = {}       # existing entity store: verified source-bound line results
        self.line_refs = {c.args.line_ref for c in calls if c.fn=='orthogonal_projection_line' and c.args.line_ref}
        self.line_aliases = {}
        if self.line_refs:
            groups={}
            for c in self.of('intersection_line'):
                key=tuple(sorted((tuple(sorted(c.args.plane1)),tuple(sorted(c.args.plane2)))))
                groups.setdefault(key,[]).append(c.id)
            self.line_aliases={cid:min(ids) for ids in groups.values() for cid in ids}
        self.sections: list[str] = []           # biến IR của thiết diện đã dựng (kiểm khép kín sau khi thực thi)
        self.section_records: list[dict[str, Any]] = []  # thiết diện đã biên dịch → chứng chỉ mặt phẳng cắt khối
        self.section_certificates: list[dict[str, Any]] = []  # `plane-section-certificate/1` đã kiểm trên hình thực thi
        self.mat_phu: list[dict] = []           # mặt phẳng dẫn xuất đã khai (`MAT_SONG_SONG`), kiểm ở `kiem_mat_cat`
        self.ten_mat_phu: dict[str, str | None] = {}   # tên đề đặt cho mỗi mặt dẫn xuất — do `kiem_nguon` trả về
        self.circumcenters: dict[str, tuple[str, str, str, str]] = {}
        self.incenters: dict[str, str] = {}
        self.tangent_contacts: dict[str, tuple[LoiGoi, str, tuple[str, ...]]] = {}
        self.curved_certificates: dict[str, dict[str, Any]] = {}
        self.tangent_records: list[dict[str, Any]] = []
        self.relation_certificates: list[dict[str, Any]] = []
        self.derived_quantities: list[dict[str, Any]] = []
        self._derived_seen: set[tuple[str, str]] = set()
        self.trig_certificate_specs: list[dict[str, Any]] = []
        self._trig_cert_seen: set[tuple[Any, ...]] = set()
        self.khoi_cong_ir: dict[str, tuple[str, Any, Fraction, V3, str, str | None]] = {}

    def _ghi_chung_chi_luong_giac(self, spec: dict[str, Any]) -> None:
        tri = tuple(spec["derived_right_triangle"])
        key = (spec["trig_identity"], spec["derived_role"], tri)
        if key in self._trig_cert_seen:
            return
        if any(
            cid == SCALE_UNIT_ID
            for grp in ("perpendicularity_calls", "angle_witness_calls", "extra_premise_calls")
            for cid in spec.get(grp, ())
        ):
            return
        self._trig_cert_seen.add(key)
        self.trig_certificate_specs.append(spec)

    def _ghi_dan_xuat(
        self,
        rule_id: str,
        target_object: str,
        target_dim: Any,
        value_sq: Fraction,
        premise_call_ids: tuple[str, ...],
        certificate: str,
    ) -> None:
        key = (rule_id, target_object)
        if key in self._derived_seen:
            return
        self._derived_seen.add(key)
        clean_ids = tuple(c for c in dict.fromkeys(premise_call_ids) if c != SCALE_UNIT_ID)
        rec = DerivedQuantityRecord(
            rule_id=rule_id,
            target_entity=target_object,
            target_dimension=target_dim,
            premise_call_ids=clean_ids,
            value_sq_unit=value_sq,
            symbolic_unit=self.ky_hieu,
            positivity_certified=True,
        )
        rec_d = rec.to_dict()
        rec_d["certificate"] = certificate
        self.derived_quantities.append(rec_d)
        self.trace.append(
            {
                "step": "derive_quantity",
                "object": target_object,
                "rule": rule_id,
                "calls": list(clean_ids),
                "value_sq": str(value_sq),
                "provenance": "VERIFIED_DERIVED_QUANTITY",
                "fact_role": "VERIFIED_DERIVED_QUANTITY",
                "certificate": certificate,
            }
        )

    def of(self, *fns: str) -> list[LoiGoi]:
        return [c for c in self.calls if c.fn in fns]

    # ── khối ────────────────────────────────────────────────────────────────
    def thu_khoi(self) -> None:
        for c in self.of("pyramid", "regular_pyramid", "prism"):
            a = c.args
            if c.fn == "prism":
                if len(a.base) != len(a.top):
                    raise TuChoi("SCHEMA_INVALID", f"{c.id}: hai đáy lăng trụ khác số đỉnh", (c.id,))
                k = _Khoi("".join(a.base) + "." + "".join(a.top), "prism", tuple(a.base), top=tuple(a.top),
                          right=a.right, call=c.id)
            else:
                k = _Khoi(a.apex + "." + "".join(a.base), "pyramid", tuple(a.base), apex=a.apex,
                          regular=c.fn == "regular_pyramid", call=c.id)
            cu = self.khoi.get(k.name)
            if cu:
                cu.regular = cu.regular or k.regular
            else:
                self.khoi[k.name] = k
        if not self.khoi:
            raise TuChoi("NO_SOLID", "bản này chỉ dựng khối chóp / lăng trụ; kế hoạch không có khối nào")
        for c in self.of("height", "solid_volume", "ask_volume"):
            if c.args.solid not in self.khoi:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {c.args.solid} chưa được dựng bằng lời gọi nào", (c.id,))
        cong_by_name: dict[str, LoiGoi] = {}
        for c in self.of("curved_solid"):
            host = c.args.circumscribes or c.args.inscribed_in
            if (c.args.circumscribes is not None and c.args.inscribed_in is not None) or host not in self.khoi:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {host} chưa được dựng bằng lời gọi nào", (c.id,))
            if c.args.solid in cong_by_name:
                raise TuChoi("AMBIGUOUS_REFERENCE", f"{c.id}: trùng ký hiệu khối tròn xoay {c.args.solid}", (c.id,))
            cong_by_name[c.args.solid] = c
        cong_names = set(cong_by_name)
        from app.simulation.geometry import curved as CV

        for c in self.of("sphere_tangent_plane"):
            sc = cong_by_name.get(c.args.solid)
            if sc is None or CV.KHOI_CONG[CV.LOAI_TU_NGUON[sc.args.kind]].co_truc:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: mặt cầu {c.args.solid} chưa được khai báo", (c.id,))
        if extra_cong := self.of("curved_section", "curved_subsolid", *_HOI_PHAN_CONG):
            raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{extra_cong[0].id}: phần của khối cong chưa chứng nhận trên hình ghép", (extra_cong[0].id,))
        for c in self.of(*_HOI_CONG):
            if c.args.solid not in cong_names:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối tròn xoay {c.args.solid} chưa được khai báo", (c.id,))
        for c in self.of("ask_volume_ratio"):
            for s in (c.args.numerator_solid, c.args.denominator_solid):
                if s not in self.khoi:
                    raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {s} chưa được dựng bằng lời gọi nào", (c.id,))
        for c in self.of("ask_residual_volume"):
            for s in (c.args.original_solid, *c.args.subtracted_solids):
                if s not in self.khoi:
                    raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {s} chưa được dựng bằng lời gọi nào", (c.id,))
            if len(set(c.args.subtracted_solids)) != len(c.args.subtracted_solids):
                raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: danh sách khối bị cắt bỏ lặp khối", (c.id,))
        self.root = next(iter(self.khoi.values()))
        self.composite = len({frozenset(k.base) for k in self.khoi.values()}) != 1 or len(self.khoi) > 1
        if self.composite:
            # A new base is admitted only as a derived object in the SAME chart (or a sub-pyramid on host+derived vertices).
            outputs = {c.args.point for c in self.of("midpoint", "centroid", "divide_segment", "intersect_line_line",
                                                    "intersect_line_plane")}
            outputs |= {c.args.image for c in self.of("orthogonal_projection", "orthogonal_projection_line",
                                                      "translate_point", "point_reflection")}
            outputs |= {c.args.center for c in self.of("curved_solid") if c.args.center}
            outputs |= {c.args.point for c in self.of("sphere_tangent_plane") if c.args.point}
            unproduced = [k for k in self.khoi.values() if not (set(k.base) | set(k.top) | {k.apex}) & outputs]
            # Exclude sub-pyramids (`B'.ACC'A'`, `A'.ABC`, `O.MNP`) whose vertices lie wholly inside another unproduced host solid (+ derived outputs).
            roots = [
                k for k in unproduced
                if not (
                    k.kind == "pyramid"
                    and any(
                        h is not k
                        and (set(k.base) | {k.apex}) <= (set(h.base) | set(h.top) | ({h.apex} if h.apex else set()) | outputs)
                        and (h.kind != "pyramid" or len(h.base) > len(k.base))
                        for h in unproduced
                    )
                )
            ]
            if not roots:
                roots = unproduced
            if not roots or len({frozenset(k.base) for k in roots}) != 1:
                raise TuChoi("UNSUPPORTED_MULTIPLE_BASES", "cần một đáy gốc; các đáy khác phải dùng đỉnh đã dựng duy nhất")
            self.root = roots[0]
            if any(k.kind != "pyramid" for k in self.khoi.values() if k not in roots):
                raise TuChoi("UNSUPPORTED_MULTIPLE_BASES", "khối có đáy dẫn xuất hiện chỉ hỗ trợ hình chóp")

    # ── độ dài ──────────────────────────────────────────────────────────────
    def _lop_bang(self, s: frozenset) -> list[tuple[frozenset, tuple[str, ...]]]:
        """Các đoạn bằng `s` qua chuỗi `equal_length` (kèm id lời gọi của chuỗi)."""
        lop, hang = {s: ()}, [s]
        while hang:
            u = hang.pop()
            for c in self.of("equal_length"):
                a, b = frozenset(c.args.segment_a), frozenset(c.args.segment_b)
                for p, q in ((a, b), (b, a)):
                    if p == u and q not in lop:
                        lop[q] = lop[u] + (c.id,)
                        hang.append(q)
        return sorted(lop.items(), key=lambda kv: sorted(kv[0]))

    def do_dai(self, x: str, y: str, _suy: bool = True) -> list[tuple[Fraction, tuple[str, ...]]]:
        """Độ dài² của đoạn xy từ MỌI nguồn tất định: `segment_length`, lớp `equal_length`, hình đã dựng (hai đầu đã
        đặt), cạnh khác của một đa giác đều chứa xy (cả `side` của nó). Hai nguồn lệch ⇒ INCONSISTENT_FACTS NGAY —
        mâu thuẫn của đề, không để lọt thành lỗi tự kiểm của engine."""
        ra: list[tuple[Fraction, tuple[str, ...]]] = []
        for s, chuoi in self._lop_bang(frozenset((x, y))):
            ra += [(binh_phuong(c.args.value), (c.id, *chuoi)) for c in self.of("segment_length")
                   if frozenset(c.args.segment) == s]
            if self._scale_segment is not None and s == self._scale_segment:
                ra.append((self._scale_unit * self._scale_unit, (SCALE_UNIT_ID, *chuoi)))
            if s in self._shape_units:
                ra.append((self._shape_units[s] * self._shape_units[s], (SCALE_UNIT_ID, *chuoi)))
            for c in self.of("polygon_area"):
                vp = tuple(c.args.polygon)
                np = len(vp)
                canh_p = [frozenset((vp[i], vp[(i + 1) % np])) for i in range(np)]
                if s not in canh_p:
                    continue
                if c.args.shape == "square" or (
                    np == 4
                    and any(
                        cr.fn == "regular_polygon" and frozenset(cr.args.vertices) == frozenset(vp)
                        for cr in self.calls
                    )
                ):
                    s2_sq = _sqrt_q(binh_phuong(c.args.value))
                    if s2_sq is None or s2_sq <= 0:
                        raise TuChoi(
                            "EXACT_DOMAIN_EXCEEDED",
                            f"diện tích hình vuông {c.args.value!r} không cho cạnh² hữu tỉ dương",
                            (c.id,),
                        )
                    self._ghi_dan_xuat(
                        "SQUARE_AREA_TO_SIDE",
                        "".join(sorted(s)),
                        LENGTH,
                        s2_sq,
                        (c.id, *chuoi),
                        "certified_square_polygon_and_positive_length_domain",
                    )
                    ra.append((s2_sq, (c.id, *chuoi)))
                elif c.args.shape == "equilateral_triangle" or (
                    np == 3
                    and any(
                        cr.fn == "regular_polygon" and frozenset(cr.args.vertices) == frozenset(vp)
                        for cr in self.calls
                    )
                ):
                    s2_eq = _sqrt_q(Fraction(16, 3) * binh_phuong(c.args.value))
                    if s2_eq is None or s2_eq <= 0:
                        raise TuChoi(
                            "EXACT_DOMAIN_EXCEEDED",
                            f"diện tích tam giác đều {c.args.value!r} không cho cạnh² hữu tỉ dương",
                            (c.id,),
                        )
                    self._ghi_dan_xuat(
                        "EQUILATERAL_TRIANGLE_AREA_TO_SIDE",
                        "".join(sorted(s)),
                        LENGTH,
                        s2_eq,
                        (c.id, *chuoi),
                        "certified_equilateral_triangle_and_positive_length_domain",
                    )
                    ra.append((s2_eq, (c.id, *chuoi)))
                elif _suy and np == 4 and (
                    c.args.shape == "rectangle"
                    or any(
                        cr.fn == "rectangle" and frozenset(cr.args.vertices) == frozenset(vp)
                        for cr in self.calls
                    )
                    or any(
                        cp.fn == "prism"
                        and cp.args.right
                        and frozenset(vp)
                        in [
                            frozenset(
                                (
                                    cp.args.base[i],
                                    cp.args.base[(i + 1) % len(cp.args.base)],
                                    cp.args.top[(i + 1) % len(cp.args.base)],
                                    cp.args.top[i],
                                )
                            )
                            for i in range(len(cp.args.base))
                        ]
                        for cp in self.of("prism")
                    )
                ):
                    e1_p = (frozenset((vp[0], vp[1])), frozenset((vp[2], vp[3])))
                    e2_p = (frozenset((vp[1], vp[2])), frozenset((vp[3], vp[0])))
                    if s in e1_p:
                        adj = self.do_dai(*sorted(e2_p[0]), _suy=False) or self.do_dai(*sorted(e2_p[1]), _suy=False)
                        if adj:
                            adj_sq = binh_phuong(c.args.value) / adj[0][0]
                            self._ghi_dan_xuat(
                                "RECTANGLE_AREA_AND_SIDE_TO_ADJACENT_SIDE",
                                "".join(sorted(s)),
                                LENGTH,
                                adj_sq,
                                (c.id, *adj[0][1], *chuoi),
                                "certified_rectangle_and_known_adjacent_side",
                            )
                            ra.append((adj_sq, (c.id, *adj[0][1], *chuoi)))
                    elif s in e2_p:
                        adj = self.do_dai(*sorted(e1_p[0]), _suy=False) or self.do_dai(*sorted(e1_p[1]), _suy=False)
                        if adj:
                            adj_sq = binh_phuong(c.args.value) / adj[0][0]
                            self._ghi_dan_xuat(
                                "RECTANGLE_AREA_AND_SIDE_TO_ADJACENT_SIDE",
                                "".join(sorted(s)),
                                LENGTH,
                                adj_sq,
                                (c.id, *adj[0][1], *chuoi),
                                "certified_rectangle_and_known_adjacent_side",
                            )
                            ra.append((adj_sq, (c.id, *adj[0][1], *chuoi)))
                elif _suy and np == 3:
                    for rv in vp:
                        r_others = [p for p in vp if p != rv]
                        e_l1 = frozenset((rv, r_others[0]))
                        e_l2 = frozenset((rv, r_others[1]))
                        if s not in (e_l1, e_l2):
                            continue
                        r_cid = next(
                            (
                                cr.id
                                for cr in self.calls
                                if (cr.fn == "right_angle" and cr.args.vertex == rv and set(cr.args.rays) == set(r_others))
                                or (cr.fn == "perpendicular_lines" and {frozenset(cr.args.line1), frozenset(cr.args.line2)} == {e_l1, e_l2})
                                or (
                                    cr.fn == "perpendicular_line_plane"
                                    and (
                                        (frozenset(cr.args.line) == e_l1 and e_l2 <= frozenset(cr.args.plane))
                                        or (frozenset(cr.args.line) == e_l2 and e_l1 <= frozenset(cr.args.plane))
                                    )
                                )
                            ),
                            None,
                        )
                        if r_cid is None:
                            continue
                        other_leg = e_l2 if s == e_l1 else e_l1
                        area2 = binh_phuong(c.args.value)
                        known_leg = self.do_dai(*sorted(other_leg), _suy=False)
                        if known_leg:
                            leg_sq = Fraction(4, 1) * area2 / known_leg[0][0]
                            self._ghi_dan_xuat(
                                "RIGHT_TRIANGLE_AREA_TO_LEG",
                                "".join(sorted(s)),
                                LENGTH,
                                leg_sq,
                                (c.id, r_cid, *known_leg[0][1], *chuoi),
                                "certified_right_triangle_and_known_other_leg",
                            )
                            ra.append((leg_sq, (c.id, r_cid, *known_leg[0][1], *chuoi)))
                        else:
                            eq_ids = next((ids for seg_eq, ids in self._lop_bang(s) if seg_eq == other_leg), None)
                            if eq_ids is not None:
                                leg_sq = _sqrt_q(Fraction(4, 1) * area2)
                                if leg_sq is None or leg_sq <= 0:
                                    raise TuChoi(
                                        "EXACT_DOMAIN_EXCEEDED",
                                        f"diện tích tam giác vuông cân {c.args.value!r} không cho cạnh góc vuông² hữu tỉ dương",
                                        (c.id, r_cid),
                                    )
                                self._ghi_dan_xuat(
                                    "RIGHT_TRIANGLE_AREA_TO_LEG",
                                    "".join(sorted(s)),
                                    LENGTH,
                                    leg_sq,
                                    (c.id, r_cid, *eq_ids, *chuoi),
                                    "certified_isosceles_right_triangle_and_positive_length_domain",
                                )
                                ra.append((leg_sq, (c.id, r_cid, *eq_ids, *chuoi)))
            if _suy:
                for cv in self.of("solid_volume"):
                    kv = self.khoi.get(cv.args.solid)
                    if kv is None:
                        continue
                    vb = kv.base
                    nb = len(vb)
                    if nb not in (3, 4) or s not in [frozenset((vb[i], vb[(i + 1) % nb])) for i in range(nb)]:
                        continue
                    reg_b = next(
                        (cr for cr in self.calls if cr.fn == "regular_polygon" and frozenset(cr.args.vertices) == frozenset(vb)),
                        None,
                    )
                    if reg_b is None:
                        continue
                    h_cands: list[tuple[Fraction, tuple[str, ...]]] = [
                        (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid == kv.name
                    ]
                    if kv.kind == "pyramid":
                        for cp in self.of("perpendicular_line_plane"):
                            if kv.apex in cp.args.line and frozenset(cp.args.plane) <= frozenset(vb):
                                foot_v = cp.args.line[1] if cp.args.line[0] == kv.apex else cp.args.line[0]
                                if foot_v in vb:
                                    h_cands += [(d, (cp.id, *ids)) for d, ids in self.do_dai(kv.apex, foot_v, _suy=False)]
                    elif kv.kind == "prism" and kv.right:
                        for b_v, t_v in zip(kv.base, kv.top):
                            h_cands += self.do_dai(b_v, t_v, _suy=False)
                    if not h_cands:
                        continue
                    h_sq, h_ids = sorted(h_cands)[0]
                    vol_sq = binh_phuong(cv.args.value)
                    base_area_sq = (Fraction(9, 1) if kv.kind == "pyramid" else Fraction(1, 1)) * vol_sq / h_sq
                    side_sq = _sqrt_q(base_area_sq if nb == 4 else Fraction(16, 3) * base_area_sq)
                    if side_sq is None or side_sq <= 0:
                        raise TuChoi(
                            "EXACT_DOMAIN_EXCEEDED",
                            f"thể tích {cv.args.value!r} và chiều cao không cho cạnh đáy² hữu tỉ dương",
                            (cv.id, reg_b.id, *h_ids),
                        )
                    self._ghi_dan_xuat(
                        "SOLID_VOLUME_AND_HEIGHT_TO_BASE_SIDE",
                        "".join(sorted(s)),
                        LENGTH,
                        side_sq,
                        (cv.id, reg_b.id, *h_ids, *chuoi),
                        "certified_solid_volume_regular_base_and_height",
                    )
                    ra.append((side_sq, (cv.id, reg_b.id, *h_ids, *chuoi)))
            a, b = sorted(s)
            if a in self.pts and b in self.pts and (self.h2 is not None or self.pts[a][2] == self.pts[b][2]):
                ra.append((self.d2(a, b), chuoi))
        if _suy:
            for c in self.of("segment_ratio"):
                r2 = binh_phuong(c.args.ratio)
                sa, sb = frozenset(c.args.segment_a), frozenset(c.args.segment_b)
                if frozenset((x, y)) == sa:
                    ra += [(r2 * d, (c.id, *ids)) for d, ids in self.do_dai(*c.args.segment_b, _suy=False)]
                elif frozenset((x, y)) == sb:
                    ra += [(d / r2, (c.id, *ids)) for d, ids in self.do_dai(*c.args.segment_a, _suy=False)]
            for c in self.of("regular_polygon", "rhombus"):
                v, n = c.args.vertices, len(c.args.vertices)
                canh = [frozenset((v[i], v[(i + 1) % n])) for i in range(n)]
                if frozenset((x, y)) not in canh:
                    continue
                if c.args.side is not None:
                    ra.append((binh_phuong(c.args.side), (c.id,)))
                for e in canh:
                    if e != frozenset((x, y)):
                        ra += [(d, (c.id, *ids)) for d, ids in self.do_dai(*sorted(e), _suy=False)]
            for c in self.of("parallelogram"):
                v = c.args.vertices
                for e1, e2 in ((frozenset((v[0], v[1])), frozenset((v[2], v[3]))), (frozenset((v[1], v[2])), frozenset((v[3], v[0])))):
                    if frozenset((x, y)) == e1:
                        ra += [(d, (c.id, *ids)) for d, ids in self.do_dai(*sorted(e2), _suy=False)]
                    elif frozenset((x, y)) == e2:
                        ra += [(d, (c.id, *ids)) for d, ids in self.do_dai(*sorted(e1), _suy=False)]
            ra += self._suy_do_dai_day_tu_goc(x, y)
            # Off-base or in-plane right-isosceles leg deduction when hypotenuse is directly given:
            # if |xy| == |vz| with shared right-angle vertex v and hypotenuse |other_leg_end - z|² known.
            seg_xy = frozenset((x, y))
            for seg_eq, eq_ids in self._lop_bang(seg_xy):
                if seg_eq == seg_xy or not (seg_eq & seg_xy):
                    continue
                v_rt = next(iter(seg_eq & seg_xy))
                o1 = next(iter(seg_xy - {v_rt}))
                o2 = next(iter(seg_eq - {v_rt}))
                hyp_cands = self.do_dai(o1, o2, _suy=False)
                if not hyp_cands:
                    continue
                p_info: tuple[str, str] | None = next(
                    (
                        ("explicit_right_angle", cr.id)
                        for cr in self.of("right_angle")
                        if cr.args.vertex == v_rt and set(cr.args.rays) == {o1, o2}
                    ),
                    None,
                )
                if p_info is None:
                    p_info = next(
                        (
                            ("explicit_perpendicular_lines", cp.id)
                            for cp in self.of("perpendicular_lines")
                            if {frozenset(cp.args.line1), frozenset(cp.args.line2)} == {seg_xy, seg_eq}
                        ),
                        None,
                    )
                if p_info is None:
                    p_info = next(
                        (
                            ("line_perpendicular_to_plane", cp.id)
                            for cp in self.of("perpendicular_line_plane")
                            if (frozenset(cp.args.line) == seg_xy and seg_eq <= frozenset(cp.args.plane))
                            or (frozenset(cp.args.line) == seg_eq and seg_xy <= frozenset(cp.args.plane))
                        ),
                        None,
                    )
                if p_info is not None:
                    p_rule_rt, p_cid_rt = p_info
                    leg_sq_rt = hyp_cands[0][0] * Fraction(1, 2)
                    self._ghi_dan_xuat(
                        "RIGHT_ISOSCELES_HYPOTENUSE_TO_LEGS",
                        "".join(sorted(seg_xy)),
                        LENGTH,
                        leg_sq_rt,
                        (p_cid_rt, *eq_ids, *hyp_cands[0][1]),
                        "certified_right_isosceles_triangle_hypotenuse_to_legs",
                    )
                    self._ghi_chung_chi_luong_giac({
                        "derived_role": "both_legs",
                        "derived_right_triangle": (v_rt, o1, o2),
                        "perpendicularity_rule": p_rule_rt,
                        "perpendicularity_calls": (p_cid_rt,),
                        "angle_witness_kind": "equal_legs_witness",
                        "angle_witness_calls": tuple(eq_ids),
                        "sin_sq": Fraction(1, 2),
                        "cos_sq": Fraction(1, 2),
                        "angle_unit": "deg",
                        "angle_raw_value": "45",
                        "trig_identity": ID_PYTH_EQUAL_LEGS,
                        "known_side_roles": ("hypotenuse",),
                        "non_side_input_role": "equal_legs",
                        "non_side_input_dimension": "SCALAR",
                        "extra_premise_calls": tuple(hyp_cands[0][1]),
                    })
                    ra.append((leg_sq_rt, (p_cid_rt, *eq_ids, *hyp_cands[0][1])))
        if len({d for d, _ in ra}) > 1:
            raise TuChoi("INCONSISTENT_FACTS", f"đoạn {x}{y} nhận hai độ dài khác nhau từ các dữ kiện",
                         tuple(sorted({i for _, ids in ra for i in ids})))
        return ra

    def _goc_tham_so(
        self, value: str, unit: str = "deg", *, allow_obtuse: bool = False, calls: tuple[str, ...] = ()
    ) -> tuple[Fraction, Fraction, int | None]:
        """Exact rational `(sin²α, cos²α, cos_sign)` for supported angles/trig ratios; refuses non-rational or out-of-domain."""
        val2, has_a = doc_so(value)
        if has_a:
            raise TuChoi("UNGROUNDED_VALUE", f"số đo góc {value!r} không được mang đơn vị độ dài a", calls)
        if unit == "deg":
            deg = _sqrt_q(val2)
            if deg is None:
                raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"góc {value}° không thuộc tập lượng giác hữu tỉ chính xác", calls)
            if deg <= 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"số đo góc {deg}° phải dương", calls)
            if deg >= 180 or (deg > 90 and not allow_obtuse):
                raise TuChoi("INCONSISTENT_FACTS", f"số đo góc {deg}° nằm ngoài miền hợp lệ của loại góc này", calls)
            table: dict[Fraction, tuple[Fraction, Fraction, int]] = {
                Fraction(30): (Fraction(1, 4), Fraction(3, 4), 1),
                Fraction(45): (Fraction(1, 2), Fraction(1, 2), 1),
                Fraction(60): (Fraction(3, 4), Fraction(1, 4), 1),
                Fraction(90): (Fraction(1, 1), Fraction(0, 1), 0),
                Fraction(120): (Fraction(3, 4), Fraction(1, 4), -1),
                Fraction(135): (Fraction(1, 2), Fraction(1, 2), -1),
                Fraction(150): (Fraction(1, 4), Fraction(3, 4), -1),
            }
            if deg not in table:
                raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"góc {value}° ngoài tập lượng giác hữu tỉ chính xác", calls)
            return table[deg]
        if unit == "sin":
            if val2 <= 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"sin = {value} phải dương", calls)
            if val2 > 1:
                raise TuChoi("INCONSISTENT_FACTS", f"sin = {value} vượt quá 1", calls)
            c2 = Fraction(1) - val2
            return val2, c2, (0 if c2 == 0 else (None if allow_obtuse else 1))
        if unit == "cos":
            if val2 < 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"cos = {value} không hợp lệ", calls)
            if val2 > 1:
                raise TuChoi("INCONSISTENT_FACTS", f"cos = {value} vượt quá 1", calls)
            return Fraction(1) - val2, val2, (0 if val2 == 0 else 1)
        if unit == "tan":
            if val2 <= 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"tan = {value} phải dương", calls)
            return val2 / (1 + val2), Fraction(1) / (1 + val2), 1
        if unit == "cot":
            if val2 <= 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"cot = {value} phải dương", calls)
            return Fraction(1) / (1 + val2), val2 / (1 + val2), 1
        raise TuChoi("SCHEMA_INVALID", f"đơn vị góc {unit!r} không được hỗ trợ", calls)

    def _suy_do_dai_day_tu_goc(self, x: str, y: str) -> list[tuple[Fraction, tuple[str, ...]]]:
        """Deduce exact base segment² `|xy|²` before base placement when a vertical height/edge + `line_plane_angle` fix it."""
        root = getattr(self, "root", None)
        if root is None or x == y or not ({x, y} <= frozenset(root.base)):
            return []
        base_set = frozenset(root.base)
        out: list[tuple[Fraction, tuple[str, ...]]] = []
        # 1) Off-base perpendicular anchor (pyramid altitude / perpendicular_line_plane / orthogonal_projection)
        for c_p, (pa, pb), mp, _luat, chan_khai in self._rang_buoc_vuong():
            if not (set(mp) <= base_set):
                continue
            if chan_khai is not None:
                foot, apex = chan_khai, (pa if pb == chan_khai else pb)
            elif pa in base_set and pb not in base_set:
                foot, apex = pa, pb
            elif pb in base_set and pa not in base_set:
                foot, apex = pb, pa
            else:
                continue
            if foot not in (x, y):
                continue
            other = y if foot == x else x
            solids_s = [k.name for k in self.khoi.values() if k.apex == apex and frozenset(k.base) == base_set]
            h2_cands = list(self.do_dai(apex, foot, _suy=False)) + [
                (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid in solids_s
            ] + self._chieu_cao_tu_the_tich(solids_s)
            slant_cands = self.do_dai(apex, other, _suy=False)
            for c_ang in self.of("line_plane_angle"):
                if frozenset(c_ang.args.line) == frozenset((apex, other)) and frozenset(c_ang.args.plane) <= base_set:
                    sin2, cos2, _ = self._goc_tham_so(c_ang.args.value, c_ang.args.unit, allow_obtuse=False, calls=(c_ang.id,))
                    if cos2 == 0:
                        raise TuChoi(
                            "INCONSISTENT_FACTS",
                            f"{c_ang.id}: đường {apex}{other} qua điểm {other} khác chân vuông góc {foot} không thể tạo góc 90° với đáy",
                            (c_p.id, c_ang.id),
                        )
                    if 0 < sin2 < 1:
                        for h2_v, h_ids in h2_cands:
                            out.append((h2_v * cos2 / sin2, (c_p.id, c_ang.id, *h_ids)))
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "adjacent_leg",
                                "derived_right_triangle": (foot, other, apex),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (c_p.id,),
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (c_ang.id,),
                                "sin_sq": sin2,
                                "cos_sq": cos2,
                                "angle_unit": c_ang.args.unit,
                                "angle_raw_value": c_ang.args.value,
                                "trig_identity": ID_ADJ_FROM_OPP_COT,
                                "known_side_roles": ("opposite_leg",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": tuple(h_ids),
                            })
                        for sl2_v, sl_ids in slant_cands:
                            out.append((sl2_v * cos2, (c_p.id, c_ang.id, *sl_ids)))
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "adjacent_leg",
                                "derived_right_triangle": (foot, other, apex),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (c_p.id,),
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (c_ang.id,),
                                "sin_sq": sin2,
                                "cos_sq": cos2,
                                "angle_unit": c_ang.args.unit,
                                "angle_raw_value": c_ang.args.value,
                                "trig_identity": ID_ADJ_FROM_HYP_COS,
                                "known_side_roles": ("hypotenuse",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": tuple(sl_ids),
                            })
        # 2) Right prism on root base (`top[i]` projects orthogonally to `base[i]`)
        for k in self.khoi.values():
            if k.kind != "prism" or not k.right or frozenset(k.base) != base_set:
                continue
            h2_prism: list[tuple[Fraction, tuple[str, ...]]] = [
                (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid == k.name
            ] + self._chieu_cao_tu_the_tich([k.name])
            for b_v, t_v in zip(k.base, k.top):
                h2_prism += self.do_dai(b_v, t_v, _suy=False)
            for b_i, t_i in zip(k.base, k.top):
                if b_i not in (x, y):
                    continue
                other = y if b_i == x else x
                slant_cands = self.do_dai(other, t_i, _suy=False)
                for c_ang in self.of("line_plane_angle"):
                    if frozenset(c_ang.args.line) == frozenset((other, t_i)) and frozenset(c_ang.args.plane) <= base_set:
                        sin2, cos2, _ = self._goc_tham_so(c_ang.args.value, c_ang.args.unit, allow_obtuse=False, calls=(c_ang.id,))
                        if cos2 == 0:
                            raise TuChoi(
                                "INCONSISTENT_FACTS",
                                f"{c_ang.id}: đường chéo {other}{t_i} không thể tạo góc 90° với đáy lăng trụ đứng",
                                (k.call, c_ang.id),
                            )
                        if 0 < sin2 < 1:
                            for h2_v, h_ids in h2_prism:
                                out.append((h2_v * cos2 / sin2, (k.call, c_ang.id, *h_ids)))
                                self._ghi_chung_chi_luong_giac({
                                    "derived_role": "adjacent_leg",
                                    "derived_right_triangle": (b_i, other, t_i),
                                    "perpendicularity_rule": "line_perpendicular_to_plane",
                                    "perpendicularity_calls": (k.call,),
                                    "angle_witness_kind": "line_plane_angle",
                                    "angle_witness_calls": (c_ang.id,),
                                    "sin_sq": sin2,
                                    "cos_sq": cos2,
                                    "angle_unit": c_ang.args.unit,
                                    "angle_raw_value": c_ang.args.value,
                                    "trig_identity": ID_ADJ_FROM_OPP_COT,
                                    "known_side_roles": ("opposite_leg",),
                                    "non_side_input_role": "angle",
                                    "non_side_input_dimension": "ANGLE",
                                    "extra_premise_calls": tuple(h_ids),
                                })
                            for sl2_v, sl_ids in slant_cands:
                                out.append((sl2_v * cos2, (k.call, c_ang.id, *sl_ids)))
                                self._ghi_chung_chi_luong_giac({
                                    "derived_role": "adjacent_leg",
                                    "derived_right_triangle": (b_i, other, t_i),
                                    "perpendicularity_rule": "line_perpendicular_to_plane",
                                    "perpendicularity_calls": (k.call,),
                                    "angle_witness_kind": "line_plane_angle",
                                    "angle_witness_calls": (c_ang.id,),
                                    "sin_sq": sin2,
                                    "cos_sq": cos2,
                                    "angle_unit": c_ang.args.unit,
                                    "angle_raw_value": c_ang.args.value,
                                    "trig_identity": ID_ADJ_FROM_HYP_COS,
                                    "known_side_roles": ("hypotenuse",),
                                    "non_side_input_role": "angle",
                                    "non_side_input_dimension": "ANGLE",
                                    "extra_premise_calls": tuple(sl_ids),
                                })
        return out

    def _suy_canh_day_chop_deu(self, reg_call: LoiGoi, vong: tuple[str, ...]) -> tuple[Fraction, set[str]] | None:
        """Deduce regular `n`-gon base side² `s²` on a `regular_pyramid` when height or lateral edge + angle is given."""
        n_v = len(vong)
        if n_v not in (3, 4, 6):
            return None
        base_set = frozenset(vong)
        k_R_map = {3: Fraction(1, 3), 4: Fraction(1, 2), 6: Fraction(1, 1)}
        k_in_map = {3: Fraction(1, 12), 4: Fraction(1, 4), 6: Fraction(3, 4)}
        k_R, k_in = k_R_map[n_v], k_in_map[n_v]
        for k_reg in sorted(self.khoi.values(), key=lambda kk: kk.name):
            if k_reg.kind != "pyramid" or not k_reg.regular or frozenset(k_reg.base) != base_set or not k_reg.apex:
                continue
            apex = k_reg.apex
            h2_cands: list[tuple[Fraction, tuple[str, ...]]] = [
                (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid == k_reg.name
            ] + self._chieu_cao_tu_the_tich([k_reg.name])
            for c_p, (pa, pb), mp, _luat, chan_khai in self._rang_buoc_vuong():
                if set(mp) <= base_set and apex in (pa, pb):
                    foot_c = chan_khai or (pa if pb == apex else pb)
                    if foot_c not in base_set:
                        h2_cands += [(d, (c_p.id, *ids)) for d, ids in self.do_dai(apex, foot_c, _suy=False)]
            lat_cands: list[tuple[Fraction, tuple[str, ...], str]] = [
                (d, ids, vb) for vb in vong for d, ids in self.do_dai(apex, vb, _suy=False)
            ]
            # 1) Lateral edge `line_plane_angle` with base
            for c_ang in self.of("line_plane_angle"):
                if apex in c_ang.args.line and frozenset(c_ang.args.plane) <= base_set:
                    vb = c_ang.args.line[1] if c_ang.args.line[0] == apex else c_ang.args.line[0]
                    if vb not in base_set:
                        continue
                    sin2, cos2, _ = self._goc_tham_so(c_ang.args.value, c_ang.args.unit, allow_obtuse=False, calls=(c_ang.id,))
                    if cos2 == 0:
                        raise TuChoi(
                            "INCONSISTENT_FACTS",
                            f"{c_ang.id}: cạnh bên {apex}{vb} của chóp đều không thể vuông góc với mặt đáy",
                            (k_reg.call, c_ang.id),
                        )
                    if 0 < sin2 < 1:
                        if h2_cands:
                            h2_v, h_ids = sorted(h2_cands)[0]
                            s2_val = (h2_v * cos2 / sin2) / k_R
                            deps = (reg_call.id, k_reg.call, c_ang.id, *h_ids)
                            self._ghi_dan_xuat(
                                "REGULAR_PYRAMID_ANGLE_TO_BASE_SIDE",
                                f"{vong[0]}{vong[1]}",
                                LENGTH,
                                s2_val,
                                deps,
                                "certified_regular_pyramid_height_and_lateral_edge_angle",
                            )
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "adjacent_leg",
                                "derived_right_triangle": ("__regular_base_center__", vb, apex),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (k_reg.call,),
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (c_ang.id,),
                                "sin_sq": sin2,
                                "cos_sq": cos2,
                                "angle_unit": c_ang.args.unit,
                                "angle_raw_value": c_ang.args.value,
                                "trig_identity": ID_ADJ_FROM_OPP_COT,
                                "known_side_roles": ("opposite_leg",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": (reg_call.id, *h_ids),
                            })
                            return s2_val, set(deps)
                        if lat_cands:
                            l2_v, l_ids, _vb0 = sorted(lat_cands)[0]
                            s2_val = (l2_v * cos2) / k_R
                            deps = (reg_call.id, k_reg.call, c_ang.id, *l_ids)
                            self._ghi_dan_xuat(
                                "REGULAR_PYRAMID_ANGLE_TO_BASE_SIDE",
                                f"{vong[0]}{vong[1]}",
                                LENGTH,
                                s2_val,
                                deps,
                                "certified_regular_pyramid_slant_edge_and_angle",
                            )
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "adjacent_leg",
                                "derived_right_triangle": ("__regular_base_center__", vb, apex),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (k_reg.call,),
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (c_ang.id,),
                                "sin_sq": sin2,
                                "cos_sq": cos2,
                                "angle_unit": c_ang.args.unit,
                                "angle_raw_value": c_ang.args.value,
                                "trig_identity": ID_ADJ_FROM_HYP_COS,
                                "known_side_roles": ("hypotenuse",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": (reg_call.id, *l_ids),
                            })
                            return s2_val, set(deps)
            # 2) Lateral face `plane_plane_angle` / `dihedral_angle` with base
            base_edges = [frozenset((vong[i], vong[(i + 1) % n_v])) for i in range(n_v)]
            for c_ang in self.of("plane_plane_angle", "dihedral_angle"):
                edge_pair: tuple[str, str] | None = None
                if c_ang.fn == "dihedral_angle":
                    e_set = frozenset(c_ang.args.edge)
                    pts_ab = {c_ang.args.point_a, c_ang.args.point_b}
                    if e_set in base_edges and apex in pts_ab and (pts_ab - {apex}) <= base_set:
                        edge_pair = tuple(c_ang.args.edge)
                else:
                    p1, p2 = frozenset(c_ang.args.plane1), frozenset(c_ang.args.plane2)
                    for pf, pb_s in ((p1, p2), (p2, p1)):
                        if pb_s <= base_set and apex in pf and (pf - {apex}) in base_edges:
                            edge_pair = tuple(v for v in vong if v in (pf - {apex}))
                            break
                if edge_pair is None:
                    continue
                allow_obt = c_ang.fn == "dihedral_angle"
                sin2, cos2, cos_sign = self._goc_tham_so(c_ang.args.value, c_ang.args.unit, allow_obtuse=allow_obt, calls=(c_ang.id,))
                if cos_sign is not None and cos_sign <= 0:
                    raise TuChoi(
                        "INCONSISTENT_FACTS",
                        f"{c_ang.id}: góc giữa mặt bên chóp đều và mặt đáy phải nhọn (< 90°)",
                        (k_reg.call, c_ang.id),
                    )
                if 0 < sin2 < 1 and cos2 > 0:
                    if h2_cands:
                        h2_v, h_ids = sorted(h2_cands)[0]
                        s2_val = (h2_v * cos2 / sin2) / k_in
                        deps = (reg_call.id, k_reg.call, c_ang.id, *h_ids)
                        self._ghi_dan_xuat(
                            "REGULAR_PYRAMID_ANGLE_TO_BASE_SIDE",
                            f"{vong[0]}{vong[1]}",
                            LENGTH,
                            s2_val,
                            deps,
                            "certified_regular_pyramid_height_and_dihedral_angle",
                        )
                        aux_mid = next(lbl for lbl in ("_aux_edge_mid", "_aux_reg_mid") if lbl not in self.text_labels)
                        self._ghi_chung_chi_luong_giac({
                            "derived_role": "adjacent_leg",
                            "derived_right_triangle": ("__regular_base_center__", aux_mid, apex),
                            "perpendicularity_rule": "line_perpendicular_to_plane",
                            "perpendicularity_calls": (k_reg.call,),
                            "angle_witness_kind": "dihedral_angle",
                            "angle_witness_calls": (c_ang.id,),
                            "sin_sq": sin2,
                            "cos_sq": cos2,
                            "angle_unit": c_ang.args.unit,
                            "angle_raw_value": c_ang.args.value,
                            "trig_identity": ID_ADJ_FROM_OPP_COT,
                            "known_side_roles": ("opposite_leg",),
                            "non_side_input_role": "angle",
                            "non_side_input_dimension": "ANGLE",
                            "extra_premise_calls": (reg_call.id, *h_ids),
                            "deferred_midpoint_aux": (aux_mid, edge_pair[0], edge_pair[1]),
                        })
                        return s2_val, set(deps)
                    if lat_cands:
                        l2_v, l_ids, _vb0 = sorted(lat_cands)[0]
                        s2_val = l2_v / (k_in / cos2 + Fraction(1, 4))
                        deps = (reg_call.id, k_reg.call, c_ang.id, *l_ids)
                        self._ghi_dan_xuat(
                            "REGULAR_PYRAMID_ANGLE_TO_BASE_SIDE",
                            f"{vong[0]}{vong[1]}",
                            LENGTH,
                            s2_val,
                            deps,
                            "certified_regular_pyramid_slant_edge_and_dihedral_angle",
                        )
                        return s2_val, set(deps)
        return None

    # ── đáy ─────────────────────────────────────────────────────────────────
    def _suy_canh_lap_phuong(self, reg_call: LoiGoi, vong: tuple[str, ...]) -> tuple[Fraction, set[str]] | None:
        """Exact cube edge² derivation from any combination of edge, face diagonal (`df = a√2`), or space diagonal (`d = a√3`).

        Applies ONLY when `self.root` is a verified 4-vertex right prism whose base is square (`reg_call`) AND whose
        lateral edge is certified equal to a base edge via `equal_length` (all 12 edges equal, `h² == s²`).
        Distinguishes edge (`coeff=1`), face diagonal (`coeff=2`), and space diagonal (`coeff=3`) strictly by 8-vertex
        prism topology `(vong[0..3], top_v[0..3])`, checks consistency across ALL simultaneous metric constraints, and
        emits `DerivedQuantityRecord` certificates without hardcoding any problem ID or vertex labels.
        """
        k = self.root
        if k.kind != "prism" or not k.right or len(vong) != 4 or frozenset(k.base) != frozenset(vong) or len(k.top) != 4:
            return None
        top_map = dict(zip(k.base, k.top))
        if any(v not in top_map for v in vong):
            return None
        top_v = tuple(top_map[v] for v in vong)
        base_edges = {frozenset((vong[i], vong[(i + 1) % 4])) for i in range(4)}
        lat_edges = [frozenset((vong[i], top_v[i])) for i in range(4)]

        cube_eq_ids: set[str] | None = None
        for le in lat_edges:
            for seg_eq, eq_cids in self._lop_bang(le):
                if seg_eq in base_edges and eq_cids:
                    cube_eq_ids = set(eq_cids)
                    break
            if cube_eq_ids is not None:
                break
        if cube_eq_ids is None:
            from .registry import _LAP_PHUONG, chuan_hoa

            p_call = next((c for c in self.calls if c.id == k.call), None)
            if p_call is not None and any(_LAP_PHUONG.search(chuan_hoa(q)) for q in p_call.quotes):
                cube_eq_ids = {k.call}
            else:
                return None

        # Collect every implied `s²` candidate `(s2_val, call_ids, rule_id, cert_name)` across the 8 cube vertices
        candidates: list[tuple[Fraction, set[str], str, str]] = []
        if reg_call.args.side is not None:
            candidates.append((binh_phuong(reg_call.args.side), {reg_call.id}, "EXPLICIT_SIDE", "explicit_cube_side"))

        for hc in self.of("height"):
            if hc.args.solid == k.name:
                candidates.append((binh_phuong(hc.args.value), {k.call, reg_call.id, *cube_eq_ids, hc.id}, "CUBE_HEIGHT_TO_EDGE", "certified_cube_height_equals_edge"))

        # 12 cube edges (4 base + 4 top + 4 lateral): L² = 1 * s²
        edge_pairs = (
            [(vong[i], vong[(i + 1) % 4]) for i in range(4)]
            + [(top_v[i], top_v[(i + 1) % 4]) for i in range(4)]
            + [(vong[i], top_v[i]) for i in range(4)]
        )
        for u, w in edge_pairs:
            for d_sq, cids in self.do_dai(u, w):
                candidates.append((d_sq, {k.call, reg_call.id, *cube_eq_ids, *cids}, "CUBE_EDGE_EQUALITY", "certified_cube_equal_edges"))

        # 12 face diagonals (2 base + 2 top + 8 lateral square diagonals where `(i - j) % 4 in (1, 3)`): L² = 2 * s²
        face_diag_pairs = [
            (vong[0], vong[2]), (vong[1], vong[3]),
            (top_v[0], top_v[2]), (top_v[1], top_v[3]),
        ]
        for i in range(4):
            face_diag_pairs.append((vong[i], top_v[(i + 1) % 4]))
            face_diag_pairs.append((vong[i], top_v[(i - 1) % 4]))
        for u, w in face_diag_pairs:
            for d_sq, cids in self.do_dai(u, w):
                candidates.append((
                    d_sq * Fraction(1, 2),
                    {k.call, reg_call.id, *cube_eq_ids, *cids},
                    "CUBE_FACE_DIAGONAL_TO_EDGE",
                    "certified_cube_face_diagonal_pythagoras_d2_eq_2a2",
                ))

        # 4 space diagonals (`(i - j) % 4 == 2`, opposite vertices across all 3 orthogonal axes): L² = 3 * s²
        space_diag_pairs = [(vong[i], top_v[(i + 2) % 4]) for i in range(4)]
        for u, w in space_diag_pairs:
            for d_sq, cids in self.do_dai(u, w):
                candidates.append((
                    d_sq * Fraction(1, 3),
                    {k.call, reg_call.id, *cube_eq_ids, *cids},
                    "CUBE_SPACE_DIAGONAL_TO_EDGE",
                    "certified_cube_space_diagonal_pythagoras_d2_eq_3a2",
                ))

        if not candidates:
            return None

        distinct_s2 = {cand[0] for cand in candidates}
        if len(distinct_s2) > 1:
            all_cids: set[str] = set()
            for _val, cids, _r, _cert in candidates:
                all_cids |= cids
            raise TuChoi(
                "INCONSISTENT_FACTS",
                "các ràng buộc cạnh, đường chéo mặt và đường chéo không gian của hình lập phương mâu thuẫn nhau",
                tuple(sorted(all_cids)),
            )

        s2_val = candidates[0][0]
        merged_ids: set[str] = set()
        chosen_rule = candidates[0][2]
        chosen_cert = candidates[0][3]
        for _val, cids, r_id, cert_name in candidates:
            merged_ids |= cids
            if r_id in ("CUBE_SPACE_DIAGONAL_TO_EDGE", "CUBE_FACE_DIAGONAL_TO_EDGE"):
                chosen_rule, chosen_cert = r_id, cert_name

        if chosen_rule == "EXPLICIT_SIDE":
            return s2_val, {reg_call.id}
        self._ghi_dan_xuat(
            chosen_rule,
            f"{vong[0]}{vong[1]}",
            LENGTH,
            s2_val,
            tuple(sorted(merged_ids)),
            chosen_cert,
        )
        return s2_val, merged_ids

    def bo_cuc_day(self) -> None:
        dat = frozenset(self.root.base)
        reg = [c for c in self.of("regular_polygon") if frozenset(c.args.vertices) == dat]
        rect = [c for c in self.of("rectangle") if frozenset(c.args.vertices) == dat]
        rhom = [c for c in self.of("rhombus") if frozenset(c.args.vertices) == dat]
        para = [c for c in self.of("parallelogram") if frozenset(c.args.vertices) == dat]
        iso_trap = [c for c in self.of("isosceles_trapezoid") if frozenset(c.args.vertices) == dat]
        if reg:
            c = reg[0]
            vong = tuple(c.args.vertices)
            cube_derived = self._suy_canh_lap_phuong(c, vong)
            if cube_derived is not None:
                s2, dung = cube_derived
            elif c.args.side is not None:
                s2, dung = binh_phuong(c.args.side), {c.id}
            else:
                ung = sorted((d, ids) for i in range(len(vong)) for d, ids in self.do_dai(vong[i], vong[(i + 1) % len(vong)]))
                if ung:
                    s2, dung = ung[0][0], {c.id, *ung[0][1]}
                elif len(vong) == 4 and (
                    (d_02 := sorted(self.do_dai(vong[0], vong[2])))
                    or (d_13 := sorted(self.do_dai(vong[1], vong[3])))
                ):
                    d_02 = sorted(self.do_dai(vong[0], vong[2]))
                    d_13 = sorted(self.do_dai(vong[1], vong[3]))
                    if d_02 and d_13 and d_02[0][0] != d_13[0][0]:
                        raise TuChoi(
                            "INCONSISTENT_FACTS",
                            "hai đường chéo hình vuông nhận hai độ dài khác nhau",
                            (c.id, *d_02[0][1], *d_13[0][1]),
                        )
                    if d_02:
                        diag_sq, diag_ids = d_02[0]
                        tri_sq = (vong[1], vong[0], vong[2])
                    else:
                        diag_sq, diag_ids = d_13[0]
                        tri_sq = (vong[0], vong[1], vong[3])
                    s2 = diag_sq * Fraction(1, 2)
                    dung = {c.id, *diag_ids}
                    self._ghi_dan_xuat(
                        "SQUARE_DIAGONAL_TO_SIDE",
                        f"{vong[0]}{vong[1]}",
                        LENGTH,
                        s2,
                        (c.id, *diag_ids),
                        "certified_square_diagonal_right_isosceles",
                    )
                    self._ghi_chung_chi_luong_giac({
                        "derived_role": "both_legs",
                        "derived_right_triangle": tri_sq,
                        "perpendicularity_rule": "explicit_right_angle",
                        "perpendicularity_calls": (c.id,),
                        "angle_witness_kind": "equal_legs_witness",
                        "angle_witness_calls": (c.id,),
                        "sin_sq": Fraction(1, 2),
                        "cos_sq": Fraction(1, 2),
                        "angle_unit": "deg",
                        "angle_raw_value": "45",
                        "trig_identity": ID_PYTH_EQUAL_LEGS,
                        "known_side_roles": ("hypotenuse",),
                        "non_side_input_role": "equal_legs",
                        "non_side_input_dimension": "SCALAR",
                        "extra_premise_calls": tuple(diag_ids),
                    })
                elif (reg_pyr_side := self._suy_canh_day_chop_deu(c, vong)) is not None:
                    s2, dung = reg_pyr_side
                else:
                    raise TuChoi("MISSING_DIMENSION", "đa giác đều đáy chưa có độ dài cạnh", (c.id,))
            khung, G2 = regular_polygon_chart(len(vong), s2)
            luat = "regular_polygon_chart"
        elif rect:
            c = rect[0]
            vong = tuple(c.args.vertices)
            a = self.do_dai(vong[0], vong[1]) or self.do_dai(vong[2], vong[3])
            b = self.do_dai(vong[1], vong[2]) or self.do_dai(vong[3], vong[0])
            diag = self.do_dai(vong[0], vong[2]) or self.do_dai(vong[1], vong[3])
            if (not a or not b) and diag and (a or b):
                known = a or b
                rem = diag[0][0] - known[0][0]
                if rem <= 0:
                    raise TuChoi("INCONSISTENT_FACTS", "đường chéo hình chữ nhật không dài hơn cạnh", (c.id, *diag[0][1], *known[0][1]))
                if not a:
                    a = [(rem, (*diag[0][1], *known[0][1]))]
                else:
                    b = [(rem, (*diag[0][1], *known[0][1]))]
            if not a or not b:
                raise TuChoi("MISSING_DIMENSION", "hình chữ nhật đáy thiếu một cạnh", (c.id,))
            khung = ((Z, Z), (Fraction(1), Z), (Fraction(1), Fraction(1)), (Z, Fraction(1)))
            G2, dung, luat = ((a[0][0], Z), (Z, b[0][0])), {c.id, *a[0][1], *b[0][1]}, "rectangle_chart"
        elif rhom or para:
            c = (rhom or para)[0]
            vong = tuple(c.args.vertices)
            khung, G2, dung = self._hinh_binh_hanh_thoi(c, vong)
            luat = "rhombus_chart" if c.fn == "rhombus" else "parallelogram_chart"
        elif iso_trap:
            c = iso_trap[0]
            vong, khung, G2, dung = self._hinh_thang_can(c, tuple(c.args.vertices))
            luat = "isosceles_trapezoid_chart"
        elif len(dat) == 3:
            vong = self.root.base
            khung, G2, dung = self._tam_giac(vong)
            luat = "triangle_by_sides"
        elif (chuoi := self._chuoi_goc_vuong(self.root.base)) is not None:
            vong, khung, G2, dung = chuoi
            luat = "right_angle_chain_chart"
        elif (aff_trap := self._hinh_thang_affine(self.root.base)) is not None:
            vong, khung, G2, dung = aff_trap
            luat = "trapezoid_affine_chart"
        elif not any(self.do_dai(x, y) for x in dat for y in dat if x < y):
            # D02 (tenth continuation): no source gives ANY length between base vertices, so no layout rule could fix the
            # base whatever its shape — missing data, not an unsupported shape ("Vẽ hình chóp S.ABCD.")
            raise TuChoi("MISSING_DIMENSION", f"đáy {len(dat)} đỉnh chưa có độ dài nào để xác định hình")
        else:
            raise TuChoi("UNSUPPORTED_BASE_SHAPE",
                         f"đáy {len(dat)} đỉnh không có lời gọi xác định hình (đa giác đều / hình chữ nhật)")
        if not (G2[0][0] > 0 and G2[0][0] * G2[1][1] - G2[0][1] * G2[1][0] > 0):
            raise TuChoi("INCONSISTENT_FACTS", "các độ dài đáy không tạo thành một đa giác (vi phạm bất đẳng thức tam giác)",
                         tuple(sorted(dung)))
        self.G2, self.dung = G2, self.dung | dung
        for v, (x, y) in zip(vong, khung):
            self._dat(v, (x, y, Z), luat, dung)

    def _co_the_dung_affine_minh_hoa(self) -> bool:
        asks = [c for c in self.calls if c.fn in BAC_DAI_LUONG]
        return (
            self._free_h2_sample is not None
            and bool(asks)
            and all(c.fn in ("ask_length_ratio", "ask_area_ratio", "ask_volume_ratio") for c in asks)
            and not self.of(
                "right_angle",
                "vertex_angle",
                "perpendicular_lines",
                "perpendicular_line_plane",
                "altitude",
                "orthogonal_projection",
                "orthogonal_projection_line",
                "face_perpendicular_base",
                "line_line_angle",
                "line_plane_angle",
                "plane_plane_angle",
                "dihedral_angle",
                "regular_pyramid",
            )
        )

    def _hinh_binh_hanh_thoi(self, c: LoiGoi, vong: tuple[str, ...]):
        """Exact rational Gram chart for `parallelogram` and `rhombus` on cyclic vertices `vong = (v0, v1, v2, v3)`.
        Never assumes a 60° angle on a bare rhombus: requires either a vertex angle or a diagonal (or both diagonals)."""
        dung: set[str] = {c.id}
        d_ac = sorted(self.do_dai(vong[0], vong[2]))
        d_bd = sorted(self.do_dai(vong[1], vong[3]))
        a2: Fraction | None = None
        b2: Fraction | None = None
        m_val: Fraction | None = None
        if c.fn == "rhombus":
            if c.args.side is not None:
                a2 = b2 = binh_phuong(c.args.side)
            else:
                edges = sorted((d, ids) for i in range(4) for d, ids in self.do_dai(vong[i], vong[(i + 1) % 4]))
                if edges:
                    a2 = b2 = edges[0][0]
                    dung |= set(edges[0][1])
                elif d_ac and d_bd:
                    a2 = b2 = (d_ac[0][0] + d_bd[0][0]) / 4
                    m_val = (d_ac[0][0] - d_bd[0][0]) / 4
                    dung |= set(d_ac[0][1]) | set(d_bd[0][1])
                elif d_ac or d_bd:
                    # Single diagonal + right_angle or vertex_angle on rhombus uniquely fixes side² and Gram inner product:
                    # |v2 - v0|² = 2·s²·(1 + c0), |v3 - v1|² = 2·s²·(1 - c0) where c0 = cos(∠v0) ∈ ℚ ∩ (-1, 1).
                    for cr in self.of("right_angle"):
                        if cr.args.vertex in vong:
                            kr = vong.index(cr.args.vertex)
                            if frozenset(cr.args.rays) == frozenset((vong[(kr - 1) % 4], vong[(kr + 1) % 4])):
                                diag_sq, diag_ids = d_ac[0] if d_ac else d_bd[0]
                                a2 = b2 = diag_sq * Fraction(1, 2)
                                m_val = Z
                                dung |= {cr.id, *diag_ids}
                                self._ghi_dan_xuat(
                                    "RHOMBUS_DIAGONAL_AND_ANGLE_TO_SIDE",
                                    f"{vong[0]}{vong[1]}",
                                    LENGTH,
                                    a2,
                                    (c.id, cr.id, *diag_ids),
                                    "certified_rhombus_diagonal_and_right_angle",
                                )
                                break
                    if a2 is None:
                        for ca_v in self.of("vertex_angle"):
                            if ca_v.args.vertex not in vong:
                                continue
                            kv = vong.index(ca_v.args.vertex)
                            if frozenset(ca_v.args.rays) != frozenset((vong[(kv - 1) % 4], vong[(kv + 1) % 4])):
                                continue
                            _sin2, cos2, cos_sign = self._goc_tham_so(
                                ca_v.args.value, ca_v.args.unit, allow_obtuse=True, calls=(ca_v.id,)
                            )
                            if cos_sign is None:
                                raise TuChoi(
                                    "AMBIGUOUS_FACT",
                                    "góc đỉnh hình thoi từ sin chưa phân biệt nhọn hay tù",
                                    (ca_v.id,),
                                )
                            if cos2 == 0:
                                c0 = Z
                            else:
                                cos_abs = _sqrt_q(cos2)
                                if cos_abs is None:
                                    raise TuChoi(
                                        "EXACT_DOMAIN_EXCEEDED",
                                        "cos của góc đỉnh hình thoi chứa căn ngoài miền Gram hữu tỉ ℚ",
                                        (c.id, ca_v.id),
                                    )
                                cos_k = cos_abs if cos_sign > 0 else -cos_abs
                                c0 = cos_k if kv in (0, 2) else -cos_k
                            if d_ac:
                                diag_sq, diag_ids = d_ac[0]
                                s2_rh = diag_sq / (2 * (Fraction(1) + c0))
                                known_half_role = "adjacent_leg"
                            else:
                                diag_sq, diag_ids = d_bd[0]
                                s2_rh = diag_sq / (2 * (Fraction(1) - c0))
                                known_half_role = "opposite_leg"
                            a2 = b2 = s2_rh
                            m_val = s2_rh * c0
                            dung |= {ca_v.id, *diag_ids}
                            self._ghi_dan_xuat(
                                "RHOMBUS_DIAGONAL_AND_ANGLE_TO_SIDE",
                                f"{vong[0]}{vong[1]}",
                                LENGTH,
                                s2_rh,
                                (c.id, ca_v.id, *diag_ids),
                                "certified_rhombus_diagonal_and_vertex_angle",
                            )
                            aux_lbl = next(
                                lbl for lbl in ("_aux_diag_mid", "_aux_rhom_mid") if lbl not in self.text_labels
                            )
                            half_cos2 = (Fraction(1) + c0) * Fraction(1, 2)
                            half_sin2 = (Fraction(1) - c0) * Fraction(1, 2)
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "hypotenuse",
                                "derived_right_triangle": (aux_lbl, vong[0], vong[1]),
                                "perpendicularity_rule": "rhombus_perpendicular_diagonals",
                                "perpendicularity_calls": (c.id,),
                                "angle_witness_kind": "rhombus_bisected_vertex_angle",
                                "angle_witness_calls": (ca_v.id, c.id),
                                "sin_sq": half_sin2,
                                "cos_sq": half_cos2,
                                "angle_unit": ca_v.args.unit,
                                "angle_raw_value": ca_v.args.value,
                                "trig_identity": ID_RHOMBUS_HALF_DIAG_COS,
                                "known_side_roles": (known_half_role,),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": tuple(diag_ids),
                                "auxiliary_witness_points": {
                                    aux_lbl: {
                                        "rule": "segment_midpoint",
                                        "endpoints": [vong[0], vong[2]],
                                        "coincident_midpoint_of": [vong[1], vong[3]],
                                        "xyz": (Fraction(1, 2), Fraction(1, 2), Z),
                                    }
                                },
                            })
                            break
            if a2 is None or b2 is None:
                if self._co_the_dung_affine_minh_hoa():
                    self.free_affine_for.add(self.root.name)
                    khung = ((Z, Z), (Fraction(1), Z), (Fraction(1), Fraction(1)), (Z, Fraction(1)))
                    return khung, ((Fraction(1), Z), (Z, Fraction(1))), dung
                raise TuChoi("MISSING_DIMENSION", "hình thoi đáy chưa có độ dài cạnh hoặc hai đường chéo", (c.id,))
        else:
            ca = sorted(self.do_dai(vong[0], vong[1]) + self.do_dai(vong[2], vong[3]))
            cb = sorted(self.do_dai(vong[1], vong[2]) + self.do_dai(vong[3], vong[0]))
            if not ca or not cb:
                if self._co_the_dung_affine_minh_hoa():
                    self.free_affine_for.add(self.root.name)
                    khung = ((Z, Z), (Fraction(1), Z), (Fraction(1), Fraction(1)), (Z, Fraction(1)))
                    return khung, ((Fraction(1), Z), (Z, Fraction(1))), dung
                raise TuChoi("MISSING_DIMENSION", "hình bình hành đáy thiếu độ dài hai cạnh kề", (c.id,))
            a2, b2 = ca[0][0], cb[0][0]
            dung |= set(ca[0][1]) | set(cb[0][1])

        if m_val is None:
            if d_ac:
                m_val = (d_ac[0][0] - a2 - b2) / 2
                dung |= set(d_ac[0][1])
            elif d_bd:
                m_val = (a2 + b2 - d_bd[0][0]) / 2
                dung |= set(d_bd[0][1])
            else:
                for cr in self.of("right_angle"):
                    if cr.args.vertex in vong:
                        k = vong.index(cr.args.vertex)
                        if frozenset(cr.args.rays) == frozenset((vong[(k - 1) % 4], vong[(k + 1) % 4])):
                            m_val = Z
                            dung.add(cr.id)
                            break
                if m_val is None:
                    for ca_v in self.of("vertex_angle"):
                        if ca_v.args.vertex not in vong:
                            continue
                        k = vong.index(ca_v.args.vertex)
                        rays = frozenset(ca_v.args.rays)
                        adj_rays = frozenset((vong[(k - 1) % 4], vong[(k + 1) % 4]))
                        side_diag_rays = {
                            frozenset((vong[(k - 1) % 4], vong[(k + 2) % 4])),
                            frozenset((vong[(k + 1) % 4], vong[(k + 2) % 4])),
                        }
                        if rays == adj_rays:
                            _sin2, cos2, cos_sign = self._goc_tham_so(
                                ca_v.args.value, ca_v.args.unit, allow_obtuse=True, calls=(ca_v.id,)
                            )
                            if cos_sign is None:
                                raise TuChoi("AMBIGUOUS_FACT", "góc đỉnh hình bình hành/hình thoi từ sin chưa phân biệt nhọn hay tù", (ca_v.id,))
                            if cos2 == 0:
                                m_val = Z
                            else:
                                m_abs = _sqrt_q(a2 * b2 * cos2)
                                if m_abs is None:
                                    raise TuChoi(
                                        "EXACT_DOMAIN_EXCEEDED",
                                        "tích vô hướng hai cạnh kề chứa căn lồng ngoài miền Gram hữu tỉ ℚ",
                                        (c.id, ca_v.id),
                                    )
                                ip = m_abs if cos_sign > 0 else -m_abs
                                m_val = ip if k in (0, 2) else -ip
                            dung.add(ca_v.id)
                            break
                        if (c.fn == "rhombus" or a2 == b2) and a2 == b2 and rays in side_diag_rays:
                            # In a rhombus, diagonals bisect the interior angles: angle alpha between a side and the
                            # diagonal at vertex `k` satisfies 0 < alpha < 90° and cos(2*alpha) = 2*cos²(alpha) - 1 ∈ Q.
                            _sin2, cos2, cos_sign = self._goc_tham_so(
                                ca_v.args.value, ca_v.args.unit, allow_obtuse=False, calls=(ca_v.id,)
                            )
                            if cos_sign is None:
                                raise TuChoi("AMBIGUOUS_FACT", "góc cạnh–đường chéo hình thoi từ sin chưa phân biệt", (ca_v.id,))
                            if cos_sign <= 0 or cos2 <= 0 or cos2 >= 1:
                                raise TuChoi(
                                    "INCONSISTENT_FACTS",
                                    "góc giữa cạnh và đường chéo hình thoi phải nhọn (0° < α < 90°)",
                                    (c.id, ca_v.id),
                                )
                            ip = a2 * (2 * cos2 - 1)
                            m_val = ip if k in (0, 2) else -ip
                            dung.add(ca_v.id)
                            break
        if m_val is None:
            if self._co_the_dung_affine_minh_hoa():
                self.free_affine_for.add(self.root.name)
                m_val = Z
            else:
                raise TuChoi(
                    "MISSING_DIMENSION",
                    "hình thoi / hình bình hành đáy thiếu góc ở đỉnh hoặc đường chéo để xác định hình duy nhất",
                    (c.id,),
                )
        khung = ((Z, Z), (Fraction(1), Z), (Fraction(1), Fraction(1)), (Z, Fraction(1)))
        return khung, ((a2, m_val), (m_val, b2)), dung

    def _hinh_thang_affine(self, vong: tuple[str, ...]):
        """Affine chart for a `trapezoid` when only parallel base ratio is fixed and all goals are affine ratios."""
        if len(vong) != 4 or not self._co_the_dung_affine_minh_hoa():
            return None
        traps = [c for c in self.of("trapezoid") if frozenset(c.args.vertices) == frozenset(vong)]
        if not traps:
            return None
        ct = traps[0]
        ba, bb = frozenset(ct.args.base_a), frozenset(ct.args.base_b)
        for i in range(4):
            vi, vj, vp, vn = vong[i], vong[(i + 1) % 4], vong[(i - 1) % 4], vong[(i + 2) % 4]
            if {frozenset((vi, vp)), frozenset((vj, vn))} != {ba, bb}:
                continue
            ad = self.do_dai(vi, vp)
            bc = self.do_dai(vj, vn)
            dung: set[str] = {ct.id}
            r: Fraction | None = None
            ad_sq = Fraction(1)
            if ad and bc:
                ad_sq = sorted(ad)[0][0]
                r = _sqrt_q(sorted(bc)[0][0] / ad_sq)
                dung |= set(sorted(ad)[0][1]) | set(sorted(bc)[0][1])
            else:
                for sr in self.of("segment_ratio"):
                    sa, sb = frozenset(sr.args.segment_a), frozenset(sr.args.segment_b)
                    if {sa, sb} == {frozenset((vi, vp)), frozenset((vj, vn))}:
                        r_sr = _sqrt_q(binh_phuong(sr.args.ratio))
                        if r_sr is not None and r_sr > 0:
                            r = r_sr if sa == frozenset((vj, vn)) else (Fraction(1) / r_sr)
                            dung.add(sr.id)
                            break
            if r is None or r <= 0:
                raise TuChoi("MISSING_DIMENSION", "hình thang đáy thiếu tỉ số độ dài hai đáy song song", (ct.id,))
            self.free_affine_for.add(self.root.name)
            o = Fraction(1)
            dat = {vi: (Z, Z), vj: (o, Z), vp: (Z, o), vn: (o, r)}
            return vong, tuple(dat[v] for v in vong), ((o, Z), (Z, ad_sq)), dung
        return None

    def _hinh_thang_can(self, c: LoiGoi, vong: tuple[str, ...]):
        """Exact rational orthogonal chart for `isosceles_trapezoid` with parallel bases `c.args.base_a`, `c.args.base_b`."""
        dung: set[str] = {c.id}
        ba, bb = frozenset(c.args.base_a), frozenset(c.args.base_b)
        if {ba, bb} == {frozenset((vong[0], vong[1])), frozenset((vong[3], vong[2]))}:
            v0, v1, v2, v3 = vong[0], vong[1], vong[2], vong[3]
        elif {ba, bb} == {frozenset((vong[1], vong[2])), frozenset((vong[0], vong[3]))}:
            v0, v1, v2, v3 = vong[1], vong[2], vong[3], vong[0]
        else:
            raise TuChoi("INCONSISTENT_FACTS", "hai đáy hình thang cân không phải hai cạnh đối diện", (c.id,))
        b1_c = sorted(self.do_dai(v0, v1))
        b2_c = sorted(self.do_dai(v3, v2))
        if not b1_c or not b2_c:
            raise TuChoi("MISSING_DIMENSION", "hình thang cân thiếu độ dài hai đáy song song", (c.id,))
        a2, b2 = b1_c[0][0], b2_c[0][0]
        dung |= set(b1_c[0][1]) | set(b2_c[0][1])
        r = _sqrt_q(b2 / a2)
        if r is None:
            raise TuChoi("UNSUPPORTED_IRRATIONAL_LAYOUT", "tỉ số hai đáy hình thang cân vô tỉ — ngoài miền toạ độ hữu tỉ ℚ", (c.id,))
        delta = (Fraction(1) - r) / 2
        sigma = (Fraction(1) + r) / 2
        ht2: Fraction | None = None
        leg_c = sorted(self.do_dai(v0, v3) + self.do_dai(v1, v2))
        diag_c = sorted(self.do_dai(v0, v2) + self.do_dai(v1, v3))
        if leg_c:
            ht2 = leg_c[0][0] - delta * delta * a2
            dung |= set(leg_c[0][1])
        elif diag_c:
            ht2 = diag_c[0][0] - sigma * sigma * a2
            dung |= set(diag_c[0][1])
        else:
            for cp in self.of("perpendicular_lines"):
                if {frozenset(cp.args.line1), frozenset(cp.args.line2)} == {frozenset((v0, v2)), frozenset((v1, v3))}:
                    ht2 = sigma * sigma * a2
                    dung.add(cp.id)
                    break
            if ht2 is None:
                ordered = (v0, v1, v2, v3)
                for ca_v in self.of("vertex_angle"):
                    if ca_v.args.vertex not in ordered:
                        continue
                    k = ordered.index(ca_v.args.vertex)
                    if frozenset(ca_v.args.rays) != frozenset((ordered[(k - 1) % 4], ordered[(k + 1) % 4])):
                        continue
                    sin2, cos2, cos_sign = self._goc_tham_so(
                        ca_v.args.value, ca_v.args.unit, allow_obtuse=True, calls=(ca_v.id,)
                    )
                    if cos_sign is None:
                        raise TuChoi("AMBIGUOUS_FACT", "góc ở đáy hình thang cân từ sin chưa phân biệt nhọn hay tù", (ca_v.id,))
                    exp_sign = (1 if delta > 0 else (-1 if delta < 0 else 0)) * (1 if ca_v.args.vertex in (v0, v1) else -1)
                    if cos_sign != exp_sign or cos2 == 0:
                        raise TuChoi("INCONSISTENT_FACTS", "góc ở đáy hình thang cân mâu thuẫn với thứ tự đáy lớn / đáy nhỏ", (c.id, ca_v.id))
                    ht2 = delta * delta * a2 * sin2 / cos2
                    dung.add(ca_v.id)
                    break
        if ht2 is None:
            raise TuChoi("MISSING_DIMENSION", "hình thang cân thiếu cạnh bên, đường chéo hoặc góc ở đáy", (c.id,))
        if ht2 <= 0:
            raise TuChoi("INCONSISTENT_FACTS", "cạnh bên / đường chéo hình thang cân không đủ dài để tạo hình phẳng", tuple(sorted(dung)))
        coords = {v0: (Z, Z), v1: (Fraction(1), Z), v2: (sigma, Fraction(1)), v3: (delta, Fraction(1))}
        return vong, tuple(coords[v] for v in vong), ((a2, Z), (Z, ht2)), dung

    def _chuoi_goc_vuong(self, vong: tuple[str, ...]):
        """Quadrilateral base with right angles at two CONSECUTIVE vertices Vi, Vj (right trapezoid), each angle between the
        polygon's own two sides there (or a declared `trapezoid` with parallel bases ViVp // VjVn and a right angle at Vi or Vj).
        Also derives perpendicular leg |ViVj|² from oblique leg |VpVn|² when both parallel bases are known."""
        if len(vong) != 4:
            return None
        goc = {(c.args.vertex, frozenset(c.args.rays)): c.id for c in self.of("right_angle")}
        for cv in self.of("vertex_angle"):
            _s2, c2, _cs = self._goc_tham_so(cv.args.value, cv.args.unit, allow_obtuse=True, calls=(cv.id,))
            if c2 == 0:
                goc.setdefault((cv.args.vertex, frozenset(cv.args.rays)), cv.id)
        traps = [
            c for c in self.of("trapezoid") if frozenset(c.args.vertices) == frozenset(vong)
        ]
        for i in range(4):
            vi, vj, vp, vn = vong[i], vong[(i + 1) % 4], vong[(i - 1) % 4], vong[(i + 2) % 4]
            gi, gj = goc.get((vi, frozenset((vp, vj)))), goc.get((vj, frozenset((vi, vn))))
            trap_match = next(
                (
                    ct.id
                    for ct in traps
                    if {frozenset(ct.args.base_a), frozenset(ct.args.base_b)} == {frozenset((vi, vp)), frozenset((vj, vn))}
                ),
                None,
            )
            if not ((gi and gj) or (trap_match and (gi or gj))):
                continue
            call_ids = tuple(x for x in (gi, gj, trap_match) if x)
            ab, ad, bc = self.do_dai(vi, vj), self.do_dai(vi, vp), self.do_dai(vj, vn)
            if not ad or not bc:
                thieu = [s for s, l in ((vi + vj, ab), (vi + vp, ad), (vj + vn, bc)) if not l]
                raise TuChoi("MISSING_DIMENSION", f"đáy hình thang vuông tại {vi}, {vj} chưa biết {thieu}", call_ids)
            r = _sqrt_q(sorted(bc)[0][0] / sorted(ad)[0][0])
            if r is None:
                raise TuChoi("UNSUPPORTED_IRRATIONAL_LAYOUT", f"{vj}{vn} : {vi}{vp} vô tỉ — chưa dựng đáy chính xác trong ℚ",
                             call_ids)
            if not ab:
                if cd := self.do_dai(vp, vn):
                    ab_val = sorted(cd)[0][0] - (Fraction(1) - r) ** 2 * sorted(ad)[0][0]
                    if ab_val <= 0:
                        raise TuChoi(
                            "INCONSISTENT_FACTS",
                            f"cạnh bên xiên {vp}{vn} không dài hơn hiệu hai đáy song song",
                            (*call_ids, *sorted(cd)[0][1], *sorted(ad)[0][1], *sorted(bc)[0][1]),
                        )
                    ab = [(ab_val, (*sorted(cd)[0][1], *sorted(ad)[0][1], *sorted(bc)[0][1]))]
                else:
                    raise TuChoi("MISSING_DIMENSION", f"đáy hình thang vuông tại {vi}, {vj} chưa biết {[vi + vj]}", call_ids)
            o = Fraction(1)
            dat = {vi: (Z, Z), vj: (o, Z), vp: (Z, o), vn: (o, r)}
            dung = {*call_ids, *sorted(ab)[0][1], *sorted(ad)[0][1], *sorted(bc)[0][1]}
            return vong, tuple(dat[v] for v in vong), ((sorted(ab)[0][0], Z), (Z, sorted(ad)[0][0])), dung
        return None

    def _tam_giac(self, vong: tuple[str, ...]):
        """Ba cạnh² từ độ dài + góc vuông (Pythagore / lượng giác nhọn / tỉ số cạnh) + đường cao tam giác cân + định lý cos SAS."""
        canh = {frozenset(p): None for p in ((vong[0], vong[1]), (vong[0], vong[2]), (vong[1], vong[2]))}
        edge_ids: dict[frozenset[str], tuple[str, ...]] = {e: () for e in canh}
        dung: set[str] = set()
        for e in canh:
            if l := sorted(self.do_dai(*sorted(e))):
                canh[e] = l[0][0]
                edge_ids[e] = tuple(l[0][1])
                dung |= set(l[0][1])
        goc: list[tuple[str, str, str, str, str]] = [
            (c.args.vertex, *c.args.rays, c.id, "explicit_right_angle") for c in self.of("right_angle")
        ]
        goc += [
            (V, *sorted(set(c.args.line1) ^ set(c.args.line2)), c.id, "explicit_perpendicular_lines")
            for c in self.of("perpendicular_lines")
            if len(set(c.args.line1) | set(c.args.line2)) == 3
            for V in set(c.args.line1) & set(c.args.line2)
        ]
        for cv90 in self.of("vertex_angle"):
            if {cv90.args.vertex, *cv90.args.rays} == set(vong):
                _s90, c90, _cs90 = self._goc_tham_so(cv90.args.value, cv90.args.unit, allow_obtuse=True, calls=(cv90.id,))
                if c90 == 0:
                    goc.append((cv90.args.vertex, *cv90.args.rays, cv90.id, "explicit_right_angle"))
        for cp in self.of("perpendicular_line_plane"):
            line_pts = tuple(cp.args.line)
            plane_pts = set(cp.args.plane)
            shared = [p for p in line_pts if p in plane_pts]
            other = [p for p in line_pts if p not in plane_pts]
            if len(shared) == 1 and len(other) == 1:
                v0, e0 = shared[0], other[0]
                for w0 in sorted(plane_pts - {v0}):
                    goc.append((v0, e0, w0, cp.id, "line_perpendicular_to_plane"))
        for V, X, Y, cid, p_rule in goc:
            hy = frozenset((X, Y))
            if V not in vong and hy in canh:
                la, lb = sorted(self.do_dai(V, X)), sorted(self.do_dai(V, Y))
                if la and lb and canh[hy] is None:
                    canh[hy] = la[0][0] + lb[0][0]
                    edge_ids[hy] = (cid, *la[0][1], *lb[0][1])
                    dung |= {cid, *la[0][1], *lb[0][1]}
                elif la and lb and canh[hy] != la[0][0] + lb[0][0]:
                    raise TuChoi("INCONSISTENT_FACTS", f"{X}{Y}² ≠ {V}{X}² + {V}{Y}² dù {V}{X} ⊥ {V}{Y}",
                                 (cid, *la[0][1], *lb[0][1]))
                continue
            if {V, X, Y} != set(vong):
                continue
            l1, l2 = frozenset((V, X)), frozenset((V, Y))
            if canh[hy] is None and canh[l1] is not None and canh[l2] is not None:
                canh[hy] = canh[l1] + canh[l2]
                edge_ids[hy] = (cid, *edge_ids[l1], *edge_ids[l2])
                dung.add(cid)
                self._ghi_chung_chi_luong_giac({
                    "derived_role": "hypotenuse",
                    "derived_right_triangle": (V, X, Y),
                    "perpendicularity_rule": p_rule,
                    "perpendicularity_calls": (cid,),
                    "angle_witness_kind": "pythagorean_lengths",
                    "angle_witness_calls": (),
                    "sin_sq": canh[l2] / canh[hy],
                    "cos_sq": canh[l1] / canh[hy],
                    "angle_unit": "sin",
                    "angle_raw_value": None,
                    "trig_identity": ID_PYTH_HYP_FROM_LEGS,
                    "known_side_roles": ("adjacent_leg", "opposite_leg"),
                    "non_side_input_role": None,
                    "extra_premise_calls": (*edge_ids[l1], *edge_ids[l2]),
                })
            elif canh[hy] is not None and (canh[l1] is None) != (canh[l2] is None):
                biet = l1 if canh[l1] is not None else l2
                con = canh[hy] - canh[biet]
                if con <= 0:
                    raise TuChoi("INCONSISTENT_FACTS", "cạnh huyền không dài hơn cạnh góc vuông", (cid,))
                target_e = l2 if biet == l1 else l1
                canh[target_e] = con
                edge_ids[target_e] = (cid, *edge_ids[hy], *edge_ids[biet])
                dung.add(cid)
                self._ghi_chung_chi_luong_giac({
                    "derived_role": "opposite_leg" if biet == l1 else "adjacent_leg",
                    "derived_right_triangle": (V, X, Y),
                    "perpendicularity_rule": p_rule,
                    "perpendicularity_calls": (cid,),
                    "angle_witness_kind": "pythagorean_lengths",
                    "angle_witness_calls": (),
                    "sin_sq": canh[l2] / canh[hy],
                    "cos_sq": canh[l1] / canh[hy],
                    "angle_unit": "sin",
                    "angle_raw_value": None,
                    "trig_identity": ID_PYTH_LEG_FROM_HYP,
                    "known_side_roles": ("hypotenuse", "adjacent_leg") if biet == l1 else ("hypotenuse", "opposite_leg"),
                    "non_side_input_role": None,
                    "extra_premise_calls": (*edge_ids[hy], *edge_ids[biet]),
                })
            elif canh[hy] is not None and canh[l1] is None and canh[l2] is None:
                eq_ids = next((ids for seg_eq, ids in self._lop_bang(l1) if seg_eq == l2), None)
                if eq_ids is not None:
                    leg_sq = canh[hy] * Fraction(1, 2)
                    canh[l1] = canh[l2] = leg_sq
                    edge_ids[l1] = edge_ids[l2] = (cid, *eq_ids, *edge_ids[hy])
                    dung |= {cid, *eq_ids}
                    self._ghi_dan_xuat(
                        "RIGHT_ISOSCELES_HYPOTENUSE_TO_LEGS",
                        f"{V}{X}",
                        LENGTH,
                        leg_sq,
                        (cid, *eq_ids, *edge_ids[hy]),
                        "certified_right_isosceles_triangle_hypotenuse_to_legs",
                    )
                    self._ghi_chung_chi_luong_giac({
                        "derived_role": "both_legs",
                        "derived_right_triangle": (V, X, Y),
                        "perpendicularity_rule": p_rule,
                        "perpendicularity_calls": (cid,),
                        "angle_witness_kind": "equal_legs_witness",
                        "angle_witness_calls": tuple(eq_ids),
                        "sin_sq": Fraction(1, 2),
                        "cos_sq": Fraction(1, 2),
                        "angle_unit": "deg",
                        "angle_raw_value": "45",
                        "trig_identity": ID_PYTH_EQUAL_LEGS,
                        "known_side_roles": ("hypotenuse",),
                        "non_side_input_role": "equal_legs",
                        "non_side_input_dimension": "SCALAR",
                        "extra_premise_calls": tuple(edge_ids[hy]),
                    })
                else:
                    for csr in self.of("segment_ratio"):
                        sa, sb = frozenset(csr.args.segment_a), frozenset(csr.args.segment_b)
                        if {sa, sb} != {l1, l2}:
                            continue
                        r2 = binh_phuong(csr.args.ratio)
                        if sa == l2 and sb == l1:
                            sin_r, cos_r = r2 / (Fraction(1) + r2), Fraction(1) / (Fraction(1) + r2)
                        else:
                            sin_r, cos_r = Fraction(1) / (Fraction(1) + r2), r2 / (Fraction(1) + r2)
                        canh[l1] = canh[hy] * cos_r
                        canh[l2] = canh[hy] * sin_r
                        edge_ids[l1] = edge_ids[l2] = (cid, csr.id, *edge_ids[hy])
                        dung |= {cid, csr.id}
                        self._ghi_dan_xuat(
                            "RIGHT_TRIANGLE_RATIO_HYPOTENUSE_TO_LEGS",
                            f"{V}{X}",
                            LENGTH,
                            canh[l1],
                            (cid, csr.id, *edge_ids[hy]),
                            "certified_right_triangle_leg_ratio_and_hypotenuse",
                        )
                        self._ghi_chung_chi_luong_giac({
                            "derived_role": "both_legs",
                            "derived_right_triangle": (V, X, Y),
                            "perpendicularity_rule": p_rule,
                            "perpendicularity_calls": (cid,),
                            "angle_witness_kind": "leg_ratio_witness",
                            "angle_witness_calls": (csr.id,),
                            "sin_sq": sin_r,
                            "cos_sq": cos_r,
                            "angle_unit": "tan",
                            "angle_raw_value": csr.args.ratio if sa == l2 else None,
                            "trig_identity": ID_PYTH_LEG_RATIO,
                            "known_side_roles": ("hypotenuse",),
                            "non_side_input_role": "leg_ratio",
                            "non_side_input_dimension": "SCALAR",
                            "extra_premise_calls": tuple(edge_ids[hy]),
                        })
                        break
            # Acute `vertex_angle` at a non-right vertex + ANY one known side fixes all three sides exactly in ℚ_{>0}
            for cva in self.of("vertex_angle"):
                if {cva.args.vertex, *cva.args.rays} != set(vong) or cva.args.vertex == V:
                    continue
                v_adj = cva.args.vertex
                v_opp = Y if v_adj == X else X
                sin2, cos2, cos_sign = self._goc_tham_so(cva.args.value, cva.args.unit, allow_obtuse=True, calls=(cva.id,))
                if cos_sign is not None and cos_sign <= 0:
                    raise TuChoi(
                        "INCONSISTENT_FACTS",
                        f"{cva.id}: góc tại đỉnh {v_adj} của tam giác vuông tại {V} phải nhọn (< 90°)",
                        (cid, cva.id),
                    )
                if not (0 < sin2 < 1 and 0 < cos2 < 1):
                    continue
                e_adj = frozenset((V, v_adj))
                e_opp = frozenset((V, v_opp))
                e_hyp = frozenset((v_adj, v_opp))
                common_spec = {
                    "derived_right_triangle": (V, v_adj, v_opp),
                    "perpendicularity_rule": p_rule,
                    "perpendicularity_calls": (cid,),
                    "angle_witness_kind": "vertex_angle",
                    "angle_witness_calls": (cva.id,),
                    "sin_sq": sin2,
                    "cos_sq": cos2,
                    "angle_unit": cva.args.unit,
                    "angle_raw_value": cva.args.value,
                    "non_side_input_role": "angle",
                    "non_side_input_dimension": "ANGLE",
                }
                if canh[e_hyp] is not None and (canh[e_adj] is None or canh[e_opp] is None):
                    src_ids = edge_ids[e_hyp]
                    if canh[e_adj] is None:
                        canh[e_adj] = canh[e_hyp] * cos2
                        edge_ids[e_adj] = (cid, cva.id, *src_ids)
                        self._ghi_chung_chi_luong_giac({
                            **common_spec,
                            "derived_role": "adjacent_leg",
                            "trig_identity": ID_ADJ_FROM_HYP_COS,
                            "known_side_roles": ("hypotenuse",),
                            "extra_premise_calls": src_ids,
                        })
                    if canh[e_opp] is None:
                        canh[e_opp] = canh[e_hyp] * sin2
                        edge_ids[e_opp] = (cid, cva.id, *src_ids)
                        self._ghi_chung_chi_luong_giac({
                            **common_spec,
                            "derived_role": "opposite_leg",
                            "trig_identity": ID_OPP_FROM_HYP_SIN,
                            "known_side_roles": ("hypotenuse",),
                            "extra_premise_calls": src_ids,
                        })
                    dung |= {cid, cva.id}
                elif canh[e_adj] is not None and (canh[e_opp] is None or canh[e_hyp] is None):
                    src_ids = edge_ids[e_adj]
                    if canh[e_opp] is None:
                        canh[e_opp] = canh[e_adj] * sin2 / cos2
                        edge_ids[e_opp] = (cid, cva.id, *src_ids)
                        self._ghi_chung_chi_luong_giac({
                            **common_spec,
                            "derived_role": "opposite_leg",
                            "trig_identity": ID_OPP_FROM_ADJ_TAN,
                            "known_side_roles": ("adjacent_leg",),
                            "extra_premise_calls": src_ids,
                        })
                    if canh[e_hyp] is None:
                        canh[e_hyp] = canh[e_adj] / cos2
                        edge_ids[e_hyp] = (cid, cva.id, *src_ids)
                        self._ghi_chung_chi_luong_giac({
                            **common_spec,
                            "derived_role": "hypotenuse",
                            "trig_identity": ID_HYP_FROM_ADJ_COS,
                            "known_side_roles": ("adjacent_leg",),
                            "extra_premise_calls": src_ids,
                        })
                    dung |= {cid, cva.id}
                elif canh[e_opp] is not None and (canh[e_adj] is None or canh[e_hyp] is None):
                    src_ids = edge_ids[e_opp]
                    if canh[e_adj] is None:
                        canh[e_adj] = canh[e_opp] * cos2 / sin2
                        edge_ids[e_adj] = (cid, cva.id, *src_ids)
                        self._ghi_chung_chi_luong_giac({
                            **common_spec,
                            "derived_role": "adjacent_leg",
                            "trig_identity": ID_ADJ_FROM_OPP_COT,
                            "known_side_roles": ("opposite_leg",),
                            "extra_premise_calls": src_ids,
                        })
                    if canh[e_hyp] is None:
                        canh[e_hyp] = canh[e_opp] / sin2
                        edge_ids[e_hyp] = (cid, cva.id, *src_ids)
                        self._ghi_chung_chi_luong_giac({
                            **common_spec,
                            "derived_role": "hypotenuse",
                            "trig_identity": ID_HYP_FROM_OPP_SIN,
                            "known_side_roles": ("opposite_leg",),
                            "extra_premise_calls": src_ids,
                        })
                    dung |= {cid, cva.id}
        # Isosceles triangle altitude propagation (`orthogonal_projection_line` / `midpoint` foot H on opposite side XY)
        for V in vong:
            X, Y = [p for p in vong if p != V]
            e_vx, e_vy, e_xy = frozenset((V, X)), frozenset((V, Y)), frozenset((X, Y))
            eq_chain = next((ids for s, ids in self._lop_bang(e_vx) if s == e_vy), None)
            if eq_chain is None:
                continue
            for cp in self.of("orthogonal_projection_line"):
                if cp.args.point == V and cp.args.line and frozenset(cp.args.line) == e_xy:
                    vh = sorted(self.do_dai(V, cp.args.image))
                    if not vh:
                        continue
                    ht2 = vh[0][0]
                    if canh[e_xy] is not None and canh[e_vx] is None and canh[e_vy] is None:
                        canh[e_vx] = canh[e_vy] = ht2 + canh[e_xy] / 4
                        dung |= {cp.id, *eq_chain, *vh[0][1]}
                    elif canh[e_xy] is None and (canh[e_vx] is not None or canh[e_vy] is not None):
                        leg2 = canh[e_vx] if canh[e_vx] is not None else canh[e_vy]
                        rem = leg2 - ht2
                        if rem <= 0:
                            raise TuChoi("INCONSISTENT_FACTS", "đường cao tam giác cân không ngắn hơn cạnh bên", (cp.id, *vh[0][1]))
                        canh[e_xy] = 4 * rem
                        dung |= {cp.id, *eq_chain, *vh[0][1]}
        # SAS Law of Cosines (`vertex_angle` between two known sides of `vong`)
        for cv in self.of("vertex_angle"):
            V = cv.args.vertex
            if {V, *cv.args.rays} != set(vong):
                continue
            X, Y = cv.args.rays
            e1, e2, e_opp = frozenset((V, X)), frozenset((V, Y)), frozenset((X, Y))
            if canh[e1] is not None and canh[e2] is not None and canh[e_opp] is None:
                _sin2, cos2, cos_sign = self._goc_tham_so(cv.args.value, cv.args.unit, allow_obtuse=True, calls=(cv.id,))
                if cos_sign is None:
                    raise TuChoi("AMBIGUOUS_FACT", "góc đỉnh tam giác từ sin chưa phân biệt nhọn hay tù", (cv.id,))
                if cos2 == 0:
                    prod = Z
                else:
                    m_abs = _sqrt_q(canh[e1] * canh[e2] * cos2)
                    if m_abs is None:
                        raise TuChoi(
                            "EXACT_DOMAIN_EXCEEDED",
                            "định lý cos cho cạnh thứ ba chứa căn lồng ngoài miền Gram hữu tỉ ℚ",
                            (cv.id,),
                        )
                    prod = m_abs if cos_sign > 0 else -m_abs
                opp_val = canh[e1] + canh[e2] - 2 * prod
                if opp_val <= 0:
                    raise TuChoi("INCONSISTENT_FACTS", "cạnh thứ ba từ định lý cos không dương", (cv.id,))
                canh[e_opp] = opp_val
                dung.add(cv.id)
        # Inverse base-side deduction from right-prism lateral-face `line_plane_angle` (`sin²α = h_base² / |W_end V_end|²`)
        if (
            any(v is None for v in canh.values())
            and getattr(self, "root", None) is not None
            and self.root.kind == "prism"
            and any(cp.fn == "prism" and cp.args.right for cp in self.of("prism") if frozenset(cp.args.base) == frozenset(vong))
        ):
            hp_cands: list[tuple[Fraction, tuple[str, ...]]] = [
                (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid == self.root.name
            ] + self._chieu_cao_tu_the_tich([self.root.name])
            for b_v, t_v in zip(self.root.base, self.root.top):
                hp_cands += self.do_dai(b_v, t_v)
            if hp_cands:
                h_p2, h_ids = sorted(hp_cands)[0]
                b_to_t = dict(zip(self.root.base, self.root.top))
                t_to_b = dict(zip(self.root.top, self.root.base))
                for cla in self.of("line_plane_angle"):
                    for V in vong:
                        X, Y = [p for p in vong if p != V]
                        e_vx, e_vy, e_xy = frozenset((V, X)), frozenset((V, Y)), frozenset((X, Y))
                        lat_face = {X, Y, b_to_t[X], b_to_t[Y]}
                        v_col = {V, b_to_t[V]}
                        if not (
                            frozenset(cla.args.plane) <= lat_face
                            and len(frozenset(cla.args.plane)) >= 3
                            and len(set(cla.args.line) & v_col) == 1
                            and len(set(cla.args.line) & lat_face) == 1
                        ):
                            continue
                        v_end = next(p for p in cla.args.line if p in v_col)
                        w_end = next(p for p in cla.args.line if p in lat_face)
                        dz = Z if ((v_end in self.root.base) == (w_end in self.root.base)) else Fraction(1)
                        sin2, cos2, _ = self._goc_tham_so(cla.args.value, cla.args.unit, allow_obtuse=False, calls=(cla.id,))
                        if not (0 < sin2 < 1 and cos2 > 0):
                            continue
                        if canh[e_xy] is not None and canh[e_vx] is None and canh[e_vy] is None:
                            eq_chain = next((ids for s, ids in self._lop_bang(e_vx) if s == e_vy), None)
                            if eq_chain is not None:
                                leg2 = (canh[e_xy] / 4 + sin2 * dz * h_p2) / cos2
                                if leg2 <= canh[e_xy] / 4:
                                    raise TuChoi("INCONSISTENT_FACTS", "góc đường–mặt bên mâu thuẫn với cạnh đáy tam giác cân", (cla.id,))
                                canh[e_vx] = canh[e_vy] = leg2
                                dung |= {cla.id, *eq_chain, *h_ids}
                                break
                            for r_v, r_x, r_y, r_cid, _r_rule in goc:
                                if {r_v, r_x, r_y} == set(vong) and r_v in (X, Y):
                                    X_perp, Y_other = (X, Y) if r_v == X else (Y, X)
                                    e_perp = frozenset((V, X_perp))
                                    e_hyp = frozenset((V, Y_other))
                                    u_base = w_end if w_end in self.root.base else t_to_b[w_end]
                                    perp2 = (
                                        (sin2 * dz * h_p2 / cos2)
                                        if u_base == X_perp
                                        else (sin2 * (canh[e_xy] + dz * h_p2) / cos2)
                                    )
                                    if perp2 <= 0:
                                        raise TuChoi("INCONSISTENT_FACTS", "cạnh góc vuông suy từ góc mặt bên không dương", (cla.id, r_cid))
                                    canh[e_perp] = perp2
                                    canh[e_hyp] = perp2 + canh[e_xy]
                                    dung |= {cla.id, r_cid, *h_ids}
                                    break
        # Similarity-determined triangle base scale from projected slant lateral edge (`s² = d_horiz² / u_dist²`)
        if (
            all(v is None for v in canh.values())
            and getattr(self, "root", None) is not None
            and frozenset(self.root.base) == frozenset(vong)
        ):
            e01, e02, e12 = frozenset((vong[0], vong[1])), frozenset((vong[0], vong[2])), frozenset((vong[1], vong[2]))
            unit_edges: dict[frozenset[str], Fraction] | None = None
            unit_ids: set[str] = set()
            for cr in self.of("regular_polygon"):
                if frozenset(cr.args.vertices) == frozenset(vong):
                    unit_edges = {e01: Fraction(1), e02: Fraction(1), e12: Fraction(1)}
                    unit_ids.add(cr.id)
                    break
            if unit_edges is None:
                for V, X, Y, r_cid, _ in goc:
                    if {V, X, Y} != set(vong):
                        continue
                    e_vx, e_vy, e_xy = frozenset((V, X)), frozenset((V, Y)), frozenset((X, Y))
                    if any(s == e_vy for s, _ in self._lop_bang(e_vx)):
                        eq_cids = next(ids for s, ids in self._lop_bang(e_vx) if s == e_vy)
                        unit_edges = {e_vx: Fraction(1), e_vy: Fraction(1), e_xy: Fraction(2)}
                        unit_ids = {r_cid, *eq_cids}
                        break
                    for cva in self.of("vertex_angle"):
                        if {cva.args.vertex, *cva.args.rays} != set(vong) or cva.args.vertex == V:
                            continue
                        sin2, cos2, cos_sign = self._goc_tham_so(cva.args.value, cva.args.unit, allow_obtuse=True, calls=(cva.id,))
                        if (cos_sign is not None and cos_sign <= 0) or not (0 < sin2 < 1 and 0 < cos2 < 1):
                            continue
                        e_adj = frozenset((V, cva.args.vertex))
                        e_opp = frozenset((V, Y if cva.args.vertex == X else X))
                        unit_edges = {e_xy: Fraction(1), e_adj: cos2, e_opp: sin2}
                        unit_ids = {r_cid, cva.id}
                        break
                    if unit_edges is not None:
                        break
            if unit_edges is not None:
                def _bary(pt: str, seen: set[str]) -> tuple[Fraction, Fraction, Fraction] | None:
                    if pt in seen:
                        return None
                    if pt == vong[0]:
                        return Fraction(1), Fraction(0), Fraction(0)
                    if pt == vong[1]:
                        return Fraction(0), Fraction(1), Fraction(0)
                    if pt == vong[2]:
                        return Fraction(0), Fraction(0), Fraction(1)
                    nx = seen | {pt}
                    for cm in self.of("midpoint"):
                        if cm.args.point == pt:
                            ba, bb = _bary(cm.args.segment[0], nx), _bary(cm.args.segment[1], nx)
                            if ba and bb:
                                return tuple((ba[i] + bb[i]) / 2 for i in range(3))  # type: ignore[return-value]
                    for cc in self.of("centroid"):
                        if cc.args.point == pt and len(cc.args.polygon) == 3:
                            bs = [_bary(p, nx) for p in cc.args.polygon]
                            if all(b is not None for b in bs):
                                return tuple(sum(b[i] for b in bs) / 3 for i in range(3))  # type: ignore[return-value]
                    for cd in self.of("divide_segment"):
                        if cd.args.point == pt:
                            ba, bb = _bary(cd.args.segment[0], nx), _bary(cd.args.segment[1], nx)
                            t = Fraction(cd.args.ratio)
                            if ba and bb:
                                return tuple((1 - t) * ba[i] + t * bb[i] for i in range(3))  # type: ignore[return-value]
                    return None

                u01, u02, u12 = unit_edges[e01], unit_edges[e02], unit_edges[e12]
                g00, g11, g01 = u01, u02, (u01 + u02 - u12) / 2
                scale_cands: list[tuple[Fraction, tuple[str, ...]]] = []
                base_set = frozenset(vong)
                chart_map = {vong[0]: (Z, Z), vong[1]: (Fraction(1), Z), vong[2]: (Z, Fraction(1))}
                lat_pairs = (
                    tuple((b, self.root.apex) for b in self.root.base)
                    if self.root.kind == "pyramid"
                    else tuple(zip(self.root.base, self.root.top))
                )
                for cproj in self.of("orthogonal_projection"):
                    if frozenset(cproj.args.plane) > base_set or len(frozenset(cproj.args.plane)) < 3:
                        continue
                    b_proj = next((b for b, t in lat_pairs if t == cproj.args.point), None)
                    if b_proj is None or b_proj not in chart_map:
                        continue
                    wb = _bary(cproj.args.image, set())
                    if wb is None:
                        continue
                    dx, dy = wb[1] - chart_map[b_proj][0], wb[2] - chart_map[b_proj][1]
                    u_dist2 = g00 * dx * dx + 2 * g01 * dx * dy + g11 * dy * dy
                    if u_dist2 <= 0:
                        continue
                    edge_len2: list[tuple[Fraction, tuple[str, ...]]] = self.do_dai(b_proj, cproj.args.point, _suy=False)
                    if self.root.kind == "prism" and not edge_len2:
                        for b_j, t_j in lat_pairs:
                            edge_len2 += self.do_dai(b_j, t_j, _suy=False)
                    if not edge_len2:
                        continue
                    l2_v, l_ids = sorted(edge_len2)[0]
                    for cla in self.of("line_plane_angle"):
                        if frozenset(cla.args.plane) > base_set or len(frozenset(cla.args.plane)) < 3:
                            continue
                        le = frozenset(cla.args.line)
                        is_lat = (
                            le == frozenset((b_proj, cproj.args.point))
                            or (self.root.kind == "prism" and any(le == frozenset((b_j, t_j)) for b_j, t_j in lat_pairs))
                        )
                        if not is_lat:
                            continue
                        sin2_l, cos2_l, _ = self._goc_tham_so(cla.args.value, cla.args.unit, allow_obtuse=False, calls=(cla.id,))
                        if 0 < sin2_l < 1 and cos2_l > 0:
                            scale_cands.append(((l2_v * cos2_l) / u_dist2, (cproj.id, cla.id, *l_ids)))
                    for ch in self.of("height"):
                        if ch.args.solid == self.root.name:
                            h2_v = binh_phuong(ch.args.value)
                            dh2 = l2_v - h2_v
                            if dh2 <= 0:
                                raise TuChoi("INCONSISTENT_FACTS", "cạnh bên không dài hơn chiều cao khi chân chiếu xác định tỉ lệ đáy", (cproj.id, ch.id, *l_ids))
                            scale_cands.append((dh2 / u_dist2, (cproj.id, ch.id, *l_ids)))
                if scale_cands:
                    s2_val = scale_cands[0][0]
                    if any(sc != s2_val for sc, _ in scale_cands[1:]):
                        raise TuChoi("INCONSISTENT_FACTS", "tỉ lệ cạnh đáy suy từ góc/chiều cao cạnh bên mâu thuẫn", tuple({cid for _, ids in scale_cands for cid in ids}))
                    extra_ids = scale_cands[0][1]
                    for e in (e01, e02, e12):
                        canh[e] = unit_edges[e] * s2_val
                        edge_ids[e] = (*unit_ids, *extra_ids)
                    dung |= unit_ids | set(extra_ids)
        if any(v is None for v in canh.values()):
            raise TuChoi("MISSING_DIMENSION", "đáy tam giác chưa xác định đủ ba cạnh")
        d01, d02, d12 = (canh[frozenset((vong[0], vong[1]))], canh[frozenset((vong[0], vong[2]))],
                         canh[frozenset((vong[1], vong[2]))])
        m = (d01 + d02 - d12) / 2
        o = Fraction(1)
        return ((Z, Z), (o, Z), (Z, o)), ((d01, m), (m, d02)), dung

    # ── đặt điểm ────────────────────────────────────────────────────────────
    def _dat(self, ten: str, xyz: V3, luat: str, calls: set[str] | tuple, nguon: str = "LAYOUT_DERIVED") -> None:
        self.pts[ten] = xyz
        self.trace.append({"step": "place_point", "object": ten, "rule": luat, "calls": sorted(calls),
                           "provenance": nguon})

    def g(self, u: V3, v: V3) -> Fraction:
        G2, h2 = self.G2, self.h2 or Fraction(1)
        return (u[0] * (G2[0][0] * v[0] + G2[0][1] * v[1]) + u[1] * (G2[1][0] * v[0] + G2[1][1] * v[1])
                + u[2] * h2 * v[2])

    def d2(self, a: str, b: str) -> Fraction:
        u = tuple(self.pts[b][i] - self.pts[a][i] for i in range(3))
        return self.g(u, u)

    def trong_day(self, ten: str) -> bool:
        return ten in self.pts and self.pts[ten][2] == 0

    def _co_the_hoan_h2(self) -> bool:
        return (
            self.h2 is None
            and not self._deferred_h2
            and not self.off_base_anchors
            and bool(
                self.of(
                    "line_plane_angle",
                    "plane_plane_angle",
                    "dihedral_angle",
                    "line_line_angle",
                    "perpendicular_lines",
                    "right_angle",
                    "segment_length",
                )
            )
        )

    def _dien_tich2_day(self, base: tuple[str, ...]) -> tuple[Fraction, tuple[str, ...]] | None:
        """Exact squared area of polygon `base` from either a `polygon_area` premise or the placed planar Gram metric `G2`."""
        for c_pa in self.of("polygon_area"):
            if frozenset(c_pa.args.polygon) == frozenset(base):
                return binh_phuong(c_pa.args.value), (c_pa.id,)
        if len(base) >= 3 and all(p in self.pts and self.pts[p][2] == 0 for p in base) and self.G2 != ((Z, Z), (Z, Z)):
            u = tuple(self.pts[base[1]][i] - self.pts[base[0]][i] for i in range(3))
            v = tuple(self.pts[base[2]][i] - self.pts[base[0]][i] for i in range(3))
            det_ij = u[0] * v[1] - u[1] * v[0]
            if det_ij != 0:
                proj = sum(
                    self.pts[a][0] * self.pts[b][1] - self.pts[a][1] * self.pts[b][0]
                    for a, b in zip(base, (*base[1:], base[0]))
                )
                scale = proj / det_ij
                area2 = (self.g(u, u) * self.g(v, v) - self.g(u, v) ** 2) * scale ** 2 / 4
                if area2 > 0:
                    return area2, ()
        return None

    def _chieu_cao_tu_the_tich(self, khoi_ten: list[str]) -> list[tuple[Fraction, tuple[str, ...]]]:
        """Derive `h²` of solid(s) in `khoi_ten` from `solid_volume` and certified base area (`SOLID_VOLUME_AND_BASE_AREA_TO_HEIGHT`)."""
        out: list[tuple[Fraction, tuple[str, ...]]] = []
        for cv in self.of("solid_volume"):
            if cv.args.solid not in khoi_ten:
                continue
            kv = self.khoi.get(cv.args.solid)
            if kv is None:
                continue
            ba = self._dien_tich2_day(kv.base)
            if ba is None or ba[0] <= 0:
                continue
            vol_sq = binh_phuong(cv.args.value)
            h2_val = (Fraction(9, 1) if kv.kind == "pyramid" else Fraction(1, 1)) * vol_sq / ba[0]
            deps = (cv.id, *ba[1])
            self._ghi_dan_xuat(
                "SOLID_VOLUME_AND_BASE_AREA_TO_HEIGHT",
                f"height({kv.name})",
                LENGTH,
                h2_val,
                deps,
                "certified_solid_volume_and_base_area",
            )
            out.append((h2_val, deps))
        return out

    def _chieu_cao(
        self,
        dinh: str,
        chan: str,
        khoi_ten: list[str],
        *,
        perp_calls: tuple[str, ...] = (),
        perp_rule: str = "line_perpendicular_to_plane",
    ) -> tuple[Fraction | None, set[str]]:
        """h² của đỉnh `dinh` có chân `chan` trong đáy — (a) độ dài đoạn đỉnh–chân, (b) chiều cao khối, (c) độ dài
        đỉnh tới một điểm khác trong đáy (Pythagore trong G), (d) góc đường `dinh-x` với mặt đáy, hoặc hoãn giải đa thức
        h² nếu đề cho ràng buộc góc/chéo phụ thuộc đỉnh. Thiếu tất cả ⇒ MISSING_DIMENSION."""
        if l := sorted(self.do_dai(dinh, chan)):
            return l[0][0], set(l[0][1])
        if h := sorted((binh_phuong(c.args.value), c.id) for c in self.of("height") if c.args.solid in khoi_ten):
            return h[0][0], {h[0][1]}
        if hv := sorted(self._chieu_cao_tu_the_tich(khoi_ten)):
            return hv[0][0], set(hv[0][1])
        base_set = frozenset(self.root.base)
        for x in sorted(p for p in self.pts if self.trong_day(p) and p != chan):
            if l := sorted(self.do_dai(dinh, x)):
                u = tuple(self.pts[x][i] - self.pts[chan][i] for i in range(3))
                proj2 = self.g(u, u)
                h2 = l[0][0] - proj2
                if h2 <= 0:
                    raise TuChoi("INCONSISTENT_FACTS", f"{dinh}{x} không dài hơn khoảng cách từ chân {chan} tới {x}",
                                 tuple(l[0][1]))
                used_cids = set(l[0][1])
                if isinstance(chan, str) and proj2 > 0 and perp_calls:
                    ang_on_slant = next(
                        (
                            ca
                            for ca in self.of("line_plane_angle")
                            if frozenset(ca.args.line) == frozenset((dinh, x))
                            and frozenset(ca.args.plane) <= base_set
                            and ca.id in self.dung
                        ),
                        None,
                    )
                    if ang_on_slant is not None:
                        sin2_s, cos2_s, _ = self._goc_tham_so(
                            ang_on_slant.args.value,
                            ang_on_slant.args.unit,
                            allow_obtuse=False,
                            calls=(ang_on_slant.id,),
                        )
                        used_cids.add(ang_on_slant.id)
                        self._ghi_chung_chi_luong_giac({
                            "derived_role": "opposite_leg",
                            "derived_right_triangle": (chan, x, dinh),
                            "perpendicularity_rule": perp_rule,
                            "perpendicularity_calls": perp_calls,
                            "angle_witness_kind": "line_plane_angle",
                            "angle_witness_calls": (ang_on_slant.id,),
                            "sin_sq": sin2_s,
                            "cos_sq": cos2_s,
                            "angle_unit": ang_on_slant.args.unit,
                            "angle_raw_value": ang_on_slant.args.value,
                            "trig_identity": ID_OPP_FROM_HYP_SIN,
                            "known_side_roles": ("hypotenuse",),
                            "non_side_input_role": "angle",
                            "non_side_input_dimension": "ANGLE",
                            "extra_premise_calls": tuple(l[0][1]),
                        })
                    else:
                        base_cids = tuple(sorted(cid for cid in self.dung if cid != SCALE_UNIT_ID))
                        self._ghi_chung_chi_luong_giac({
                            "derived_role": "opposite_leg",
                            "derived_right_triangle": (chan, x, dinh),
                            "perpendicularity_rule": perp_rule,
                            "perpendicularity_calls": perp_calls,
                            "angle_witness_kind": "pythagorean_lengths",
                            "angle_witness_calls": (),
                            "sin_sq": h2 / l[0][0],
                            "cos_sq": proj2 / l[0][0],
                            "angle_unit": "sin",
                            "angle_raw_value": None,
                            "trig_identity": ID_PYTH_LEG_FROM_HYP,
                            "known_side_roles": ("hypotenuse", "adjacent_leg"),
                            "non_side_input_role": None,
                            "extra_premise_calls": (*l[0][1], *base_cids),
                        })
                return h2, used_cids
        f_xy = self.pts[chan] if isinstance(chan, str) else chan
        for c_ang in self.of("line_plane_angle"):
            if dinh in c_ang.args.line and frozenset(c_ang.args.plane) <= base_set:
                other = c_ang.args.line[1] if c_ang.args.line[0] == dinh else c_ang.args.line[0]
                if self.trong_day(other):
                    u_proj = (self.pts[other][0] - f_xy[0], self.pts[other][1] - f_xy[1], Z)
                    proj2 = self.g(u_proj, u_proj)
                    sin2, cos2, _ = self._goc_tham_so(c_ang.args.value, c_ang.args.unit, allow_obtuse=False, calls=(c_ang.id,))
                    if proj2 > 0 and cos2 == 0:
                        raise TuChoi(
                            "INCONSISTENT_FACTS",
                            f"{c_ang.id}: đường {dinh}{other} qua điểm {other} khác chân vuông góc không thể tạo góc 90° với đáy",
                            (*perp_calls, c_ang.id),
                        )
                    if proj2 == 0 and cos2 != 0:
                        raise TuChoi(
                            "INCONSISTENT_FACTS",
                            f"{c_ang.id}: đường vuông góc {dinh}{other} phải tạo góc 90° với đáy",
                            (*perp_calls, c_ang.id),
                        )
                    if proj2 > 0 and 0 < sin2 < 1:
                        h2_res = proj2 * sin2 / cos2
                        if isinstance(chan, str) and perp_calls:
                            base_cids = tuple(sorted(cid for cid in self.dung if cid != SCALE_UNIT_ID))
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "opposite_leg",
                                "derived_right_triangle": (chan, other, dinh),
                                "perpendicularity_rule": perp_rule,
                                "perpendicularity_calls": perp_calls,
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (c_ang.id,),
                                "sin_sq": sin2,
                                "cos_sq": cos2,
                                "angle_unit": c_ang.args.unit,
                                "angle_raw_value": c_ang.args.value,
                                "trig_identity": ID_OPP_FROM_ADJ_TAN,
                                "known_side_roles": ("adjacent_leg",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": base_cids,
                            })
                        return h2_res, {c_ang.id}
        if self._co_the_hoan_h2():
            return None, set()
        if self._free_h2_sample is not None:
            self.free_height_for.add(dinh)
            return self._free_h2_sample, set()
        raise TuChoi("MISSING_DIMENSION", f"chưa có dữ kiện cho chiều cao của {dinh}")

    def _dat_ngoai_day(self, ten: str, chan: str | tuple, h2: Fraction | None, luat: str, calls: set[str]) -> None:
        """Đặt `ten` trên đường vuông góc đáy tại chân (`chan` = tên điểm đáy, hoặc toạ độ khung (x, y) dẫn xuất)."""
        if h2 is None:
            self._deferred_h2 = True
            self._deferred_h2_calls |= set(calls)
            z = Fraction(1)
        elif self.h2 is None:
            self.h2 = h2
            z = Fraction(1)
        elif (z := _sqrt_q(h2 / self.h2)) is None:
            raise TuChoi("UNSUPPORTED_MULTIPLE_HEIGHTS", "hai độ cao độc lập có tỉ số vô tỉ — chưa dựng chính xác được")
        if ten in self._flip_apices:
            z = -z
        f = self.pts[chan] if isinstance(chan, str) else chan
        self.dung |= calls
        if ten not in self.off_base_anchors:
            self.off_base_anchors.append(ten)
            if len(self.off_base_anchors) > 1 + MAX_SECONDARY_HEIGHT_ANCHORS:
                raise TuChoi(
                    "AMBIGUOUS_FACT",
                    f"hình có {len(self.off_base_anchors)} điểm neo độ cao độc lập vượt trần tổ hợp dấu an toàn (2^{MAX_SECONDARY_HEIGHT_ANCHORS} = 16)",
                    tuple(sorted(calls)),
                )
        self._dat(ten, (f[0], f[1], z), luat, calls)

    def giai_phu_thuoc(self) -> None:
        """Đặt mọi điểm còn lại theo thứ tự PHỤ THUỘC: mỗi vòng đặt MỘT điểm có luật áp được (ưu tiên cố định, thứ
        tự chính tắc), rồi bắt đầu lại — trace vì thế là một thứ tự topo hợp lệ và không đổi khi AI xáo lời gọi."""
        while True:
            if not self._mot_buoc():
                break
        if self._deferred_h2:
            if self._free_h2_sample is None or self.h2 is not None:
                raise TuChoi("MISSING_DIMENSION", "chưa có dữ kiện xác định chiều cao", tuple(sorted(self._deferred_h2_calls)))
            # No stated constraint fixed the deferred height: probe it as a free parameter (`dung_tu_loi_goi`).
            self.h2 = self._free_h2_sample
            self._deferred_h2 = False
            self.free_height_for |= set(self.off_base_anchors) or {"<deferred>"}
            while self._mot_buoc():
                pass
        can = set()
        for k in self.khoi.values():
            can |= set(k.base) | set(k.top) | ({k.apex} if k.apex else set())
        for c in self.calls:
            if c.fn == "curved_solid":
                if c.args.center:
                    can.add(c.args.center)
            elif c.fn == "sphere_tangent_plane":
                can |= set(c.args.plane) | ({c.args.point} if c.args.point else set())
            elif c.fn in _HOI_CONG:
                continue
            elif c.spec.kind in ("fact", "ask", "construct") and c.fn != "height":
                can |= {x for x in _labels(c)}
        if thieu := sorted(can - set(self.pts)):
            base_set = frozenset(self.root.base) if getattr(self, "root", None) else frozenset()
            height_known_no_foot = any(
                p in thieu
                and any(
                    frozenset(ca.args.line) == frozenset((p, b))
                    and frozenset(ca.args.plane) <= base_set
                    and bool(self.do_dai(p, b, _suy=False))
                    for ca in self.of("line_plane_angle")
                    for b in base_set
                )
                for p in thieu
            )
            extra = (
                {"points": thieu, "height_uniquely_determined": True, "foot_determined": False, "scene3d_unique": False}
                if height_known_no_foot
                else {"points": thieu}
            )
            raise TuChoi("UNDERDETERMINED_POINT",
                         f"không lời gọi nào xác định vị trí của {thieu} (thiếu quan hệ vuông góc / trung điểm / khối đều)",
                         data=extra)

    def _mot_buoc(self) -> bool:
        if self._deferred_h2 and self._thu_giai_h2():
            return True
        if not self._deferred_h2:
            for c in self.of('intersection_line'):
                if c.id in self.line_refs and c.id not in self.lines and set(c.args.plane1+c.args.plane2) <= self.pts.keys():
                    try:
                        with _metric.using(self.metric()):
                            planes = (self._plane(c.args.plane1),self._plane(c.args.plane2))
                            line = K.intersect_plane_plane(*planes)
                            verified = all(p.signed_eval(line.point)==0 and p.normal.dot(line.direction)==0 for p in planes)
                            if not verified:
                                raise TuChoi('ENGINE_SELF_CHECK_FAILED','giao tuyến không thuộc hai mặt',(c.id,))
                            self.lines[c.id]=line
                    except GeometryError as e:
                        raise TuChoi(e.code,str(e),(c.id,)) from None
                    sources = sorted(cid for cid,canonical in self.line_aliases.items() if canonical==c.id) or [c.id]
                    self.trace.append({'step':'resolve_line','object':f'gt_{c.id}','producer':c.fn,'calls':sources,
                                       'dependencies':list(dict.fromkeys(c.args.plane1+c.args.plane2)),
                                       'provenance':'DERIVED','relation_verified':verified})
                    return True
        for c in self.of("intersect_line_line", "intersect_line_plane", "orthogonal_projection_line", "orthogonal_projection",
                         "translate_point", "point_reflection"):
            if self._deferred_h2 and c.fn in ("orthogonal_projection_line", "orthogonal_projection"):
                continue
            a = c.args
            p = a.point if c.fn.startswith("intersect") else a.image
            if c.fn in ("orthogonal_projection", "translate_point", "point_reflection") and a.point == a.image:
                raise TuChoi("PRECONDITION_FAILED", f"{c.id}: ảnh trùng tên điểm đầu vào", (c.id,))
            if c.fn == "point_reflection" and (a.point == a.center or a.image == a.center):
                raise TuChoi("PRECONDITION_FAILED", f"{c.id}: đối xứng qua chính nó hoặc ảnh trùng tâm", (c.id,))
            if (p not in self.pts and all(v in self.pts for v in self._construction_dependencies(c))
                    and (not getattr(a,'line_ref',None) or a.line_ref in self.lines)):
                xyz = self._construct(c)
                self.constructions[p] = c
                self._dat(p, xyz, c.fn, {c.id}, "DERIVED")
                self.trace[-1].update(producer=c.fn, dependencies=list(self._construction_dependencies(c)),
                                      relation_verified=self._construction_relation(c))
                if getattr(a,'line_ref',None):
                    self.trace[-1]['dependencies'].append(f'gt_{a.line_ref}')
                    self.trace[-1]['result_binding'] = a.line_ref
                if not self.trace[-1]["relation_verified"]:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: quan hệ dựng không được thỏa", (c.id,))
                self.dung.add(c.id)
                return True
        for c in self.of("divide_segment"):
            p, (a, b), t = c.args.point, c.args.segment, Fraction(c.args.ratio)
            if p not in self.pts and a in self.pts and b in self.pts:
                if self.pts[a] == self.pts[b]:
                    raise TuChoi("DEGENERATE_POINTS", f"{c.id}: đoạn {a}{b} suy biến ({a} trùng {b})", (c.id,))
                self.divisions[p] = (a, b, t)
                self._dat(p, tuple((1 - t) * self.pts[a][i] + t * self.pts[b][i] for i in range(3)), f"divide_segment_t={t}",
                          {c.id}, "DERIVED")
                self.trace[-1]["dependencies"] = [a, b]
                self.dung.add(c.id)
                return True
        for c in self.of("midpoint"):
            p, (a, b) = c.args.point, c.args.segment
            if p not in self.pts and a in self.pts and b in self.pts:
                if self.pts[a] == self.pts[b]:
                    raise TuChoi("DEGENERATE_POINTS", f"{c.id}: đoạn {a}{b} suy biến ({a} trùng {b})", (c.id,))
                self.midpoints[p] = (a, b)
                self._dat(p, tuple((self.pts[a][i] + self.pts[b][i]) / 2 for i in range(3)), "midpoint", {c.id},
                          "DERIVED")
                self.trace[-1]["dependencies"] = [a, b]
                self.dung.add(c.id)
                return True
        for c in self.of("centroid"):
            p, da = c.args.point, c.args.polygon
            if len(da) != 3:
                raise TuChoi("UNSUPPORTED_CENTROID", f"{c.id}: bản này dựng trọng tâm TAM GIÁC", (c.id,))
            if p not in self.pts and all(v in self.pts for v in da):
                pa, pb, pc = (self.pts[v] for v in da)
                if Vec3(pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]).cross(
                    Vec3(pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
                ).is_zero():
                    raise TuChoi("COLLINEAR_POINTS", f"{c.id}: ba điểm {da} thẳng hàng — không tạo thành tam giác", (c.id,))
                self.centroids[p] = tuple(da)
                self._dat(p, tuple(sum(self.pts[v][i] for v in da) / 3 for i in range(3)), "centroid_of_triangle", {c.id},
                          "DERIVED")
                self.trace[-1]["dependencies"] = list(da)
                self.dung.add(c.id)
                return True
        for k in sorted(self.khoi.values(), key=lambda k: k.name):
            if k.kind == "pyramid" and k.regular and k.apex not in self.pts:
                if frozenset(k.base) != frozenset(self.root.base):
                    continue  # Derived solids consume known vertices; they never seed another chart or choose an apex.
                reg = [c for c in self.of("regular_polygon") if frozenset(c.args.vertices) == frozenset(k.base)]
                if not reg:
                    raise TuChoi("REGULAR_PYRAMID_NEEDS_REGULAR_BASE", f"chóp đều {k.name} nhưng đáy chưa được khai là đa giác đều",
                                 (k.call,))
                if self.tam is None:
                    n = len(k.base)
                    ctr_xyz = tuple(sum(self.pts[v][i] for v in k.base) / n for i in range(3))
                    existing_ctr = next(
                        (lbl for lbl, xyz in self.pts.items() if lbl != k.apex and xyz == ctr_xyz),
                        None,
                    )
                    if existing_ctr is not None:
                        self.tam = existing_ctr
                    else:
                        alt_feet = [
                            c_alt
                            for c_alt in self.of("altitude")
                            if c_alt.args.solid == k.name
                            and c_alt.args.apex == k.apex
                            and c_alt.args.foot not in self.pts
                            and c_alt.args.foot not in k.base
                        ]
                        if len({c_alt.args.foot for c_alt in alt_feet}) == 1:
                            c_alt = alt_feet[0]
                            self.tam = c_alt.args.foot
                            self._dat(
                                self.tam,
                                ctr_xyz,
                                "altitude_foot_at_center_of_regular_base",
                                {k.call, reg[0].id, c_alt.id},
                                "DERIVED",
                            )
                            self.trace[-1]["dependencies"] = list(k.base)
                        else:
                            self.tam = next(t for t in ("O", "I", "O1", "O2") if t not in self.text_labels and t not in self.pts)
                            self._dat(self.tam, ctr_xyz, "center_of_regular_base", {k.call, reg[0].id}, "DERIVED")
                            self.trace[-1]["dependencies"] = list(k.base)
                h2, cs = self._chieu_cao(
                    k.apex,
                    self.tam,
                    [k.name],
                    perp_calls=(k.call,),
                    perp_rule="line_perpendicular_to_plane",
                )
                self._dat_ngoai_day(k.apex, self.tam, h2, "apex_over_center", {k.call, reg[0].id} | cs)
                return True
        for c, (a, b), mp, luat, chan_khai in self._rang_buoc_vuong():
            if c.fn == "orthogonal_projection" and (c.args.point in self.pts or c.args.image not in self.pts):
                continue  # forward construction waits for all plane operands; never infer its input
            if not (set(mp) <= set(self.pts) and all(self.trong_day(v) for v in mp)):
                if set(mp) <= set(self.pts) or not (set(mp) & set(self.pts)):
                    continue
                if c.fn == "perpendicular_line_plane" and any(v not in self.pts for v in mp):
                    continue
                raise TuChoi("UNSUPPORTED_PLANE", f"{c.id}: mặt phẳng {sorted(mp)} không phải mặt đáy đã dựng", (c.id,))
            if not any(
                self.g(self._vec(mp[0], x), self._vec(mp[0], x)) * self.g(self._vec(mp[0], y), self._vec(mp[0], y))
                - self.g(self._vec(mp[0], x), self._vec(mp[0], y)) ** 2 > 0
                for i, x in enumerate(mp[1:], 1)
                for y in mp[i + 1:]
            ):
                raise TuChoi("COLLINEAR_POINTS", f"{c.id}: ba điểm {list(mp)} thẳng hàng — không tạo thành mặt phẳng", (c.id,))
            if chan_khai is not None:                          # đường cao / hình chiếu: CHÂN do chính lời gọi nêu
                chan, dinh = chan_khai, (a if b == chan_khai else b)
                if chan not in self.pts or dinh in self.pts:
                    continue                                   # chân chưa dựng ⇒ đợi; đỉnh đã có ⇒ chỉ còn kiểm
                if not self.trong_day(chan):
                    raise TuChoi("FOOT_NOT_IN_PLANE", f"{c.id}: chân {chan} không nằm trên mặt {''.join(mp)}", (c.id,))
            else:
                chan, dinh = ((a, b) if self.trong_day(a) and b not in self.pts else
                              (b, a) if self.trong_day(b) and a not in self.pts else (None, None))
                if chan is None:
                    if a in self.pts and b in self.pts:
                        continue                               # đã dựng ⇒ chỉ còn là dữ kiện để kiểm
                    if (a in self.pts and not self.trong_day(a)) or (b in self.pts and not self.trong_day(b)):
                        raise TuChoi("FOOT_NOT_DETERMINED", f"{c.id}: không đầu nào của {a}{b} nằm trên mặt đáy", (c.id,))
                    continue                                   # chân chưa dựng (vd trung điểm chưa có) ⇒ đợi
            ten_khoi = [k.name for k in self.khoi.values() if k.apex == dinh and frozenset(k.base) == frozenset(self.root.base)]
            h2, cs = self._chieu_cao(
                dinh,
                chan,
                ten_khoi,
                perp_calls=(c.id,),
                perp_rule="line_perpendicular_to_plane",
            )
            self._dat_ngoai_day(dinh, chan, h2, luat + chan, {c.id} | cs)
            return True
        if self._hai_duong_cat_nhau():
            return True
        if self._mat_ben_vuong_goc_day():
            return True
        for k in sorted(self.khoi.values(), key=lambda k: k.name):
            if k.kind == "prism" and k.right and all(t not in self.pts for t in k.top) and all(b in self.pts for b in k.base):
                h2, cs = self._chieu_cao_lang_tru(k)
                for i, (b, t) in enumerate(zip(k.base, k.top)):
                    if i == 0:
                        self._dat_ngoai_day(t, b, h2, "right_prism_translate", {k.call} | cs)
                    else:
                        f = self.pts[b]
                        self._dat(t, (f[0], f[1], self.pts[k.top[0]][2]), "right_prism_translate", {k.call} | cs)
                return True
        # Any prism (oblique included): once the base is placed and ONE top vertex is fixed by the facts (projection, an
        # edge), every other top vertex is its base vertex + that same lateral vector — the definition of a prism, exact in
        # ℚ³. The prism fact check (`_dung_khong`: one vector for all pairs) still verifies a top vertex placed otherwise.
        for k in sorted(self.khoi.values(), key=lambda k: k.name):
            if k.kind != "prism" or not all(b in self.pts for b in k.base):
                continue
            biet = [(b, t) for b, t in zip(k.base, k.top) if t in self.pts]
            if biet and len(biet) < len(k.top):
                b0, t0 = biet[0]
                v = tuple(self.pts[t0][i] - self.pts[b0][i] for i in range(3))
                if v[2] == 0:
                    raise TuChoi("INCONSISTENT_FACTS", f"{k.name}: đỉnh {t0} nằm trên mặt đáy — lăng trụ suy biến", (k.call,))
                b, t = next((b, t) for b, t in zip(k.base, k.top) if t not in self.pts)
                self._dat(t, tuple(self.pts[b][i] + v[i] for i in range(3)), f"prism_lateral_vector_{b0}{t0}", {k.call},
                          "DERIVED")
                return True
        if self._deferred_h2:
            return False
        for c in self.of("curved_solid"):
            a = c.args
            if a.center and a.center not in self.pts and a.circumscribes in self.khoi:
                k = self.khoi[a.circumscribes]
                verts = [k.apex, *k.base] if k.kind == "pyramid" else [*k.base, *k.top]
                if all(v in self.pts for v in verts):
                    bon = self._bon_dinh_khoi(k)
                    res = self._tam_bon_dinh(*bon)
                    if res is None:
                        raise TuChoi("DEGENERATE_SOLID", f"{k.name}: bốn đỉnh không tạo thành tứ diện không suy biến", (c.id,))
                    xyz, _r2 = res
                    self.circumcenters[a.center] = bon
                    self._dat(a.center, xyz, "perpendicular_bisector_intersection", {c.id}, "DERIVED")
                    self.trace[-1]["dependencies"] = list(bon)
                    self.dung.add(c.id)
                    return True
            elif a.center and a.center not in self.pts and a.inscribed_in in self.khoi:
                k = self.khoi[a.inscribed_in]
                verts = [k.apex, *k.base] if k.kind == "pyramid" else [*k.base, *k.top]
                if all(v in self.pts for v in verts):
                    cert = self._giai_mat_cau_noi_tiep(c, k)
                    self.incenters[a.center] = c.id
                    self._dat(a.center, cert["center"], "incenter_of_polyhedron", {c.id}, "DERIVED")
                    self.trace[-1]["dependencies"] = list(verts)
                    self.trace[-1]["relation_verified"] = True
                    self.dung.add(c.id)
                    return True
        for c in self.of("sphere_tangent_plane"):
            a = c.args
            if a.point and a.point not in self.pts and all(p in self.pts for p in a.plane):
                sc = next((s for s in self.of("curved_solid") if s.args.solid == a.solid), None)
                if sc is None:
                    continue
                host = sc.args.circumscribes or sc.args.inscribed_in
                if host not in self.khoi:
                    continue
                k = self.khoi[host]
                verts = [k.apex, *k.base] if k.kind == "pyramid" else [*k.base, *k.top]
                if not all(v in self.pts for v in verts) or (sc.args.center and sc.args.center not in self.pts):
                    continue
                center, r2 = self._tam_ban_kinh_cau_da_dien(sc, k)
                foot, _d2, witness_triple = self._chan_tiep_xuc_mat(c, center, r2)
                self.tangent_contacts[a.point] = (c, sc.id, witness_triple)
                deps = [*([sc.args.center] if sc.args.center else list(verts)), *a.plane]
                self._dat(a.point, foot, "sphere_plane_tangency_foot", {c.id, sc.id}, "DERIVED")
                self.trace[-1]["dependencies"] = list(dict.fromkeys(deps))
                self.trace[-1]["relation_verified"] = True
                self.dung.add(c.id)
                return True
        return (
            self._dinh_tu_ba_canh_ben()
            or self._dinh_tu_goc_canh_ben_bang_nhau()
            or self._dinh_affine_minh_hoa()
            or self._dinh_nghieng_thu_nghiem()
        )

    def _dinh_nghieng_thu_nghiem(self) -> bool:
        """Determinacy-audit trial placement (`self._free_tilt_sample` non-None ONLY) for unanchored oblique prisms
        and unanchored pyramid apices (e.g. single line-perp-line `SA ⊥ BC` without `SA ⊥ (ABC)`). Every resulting
        model must still pass 100% of `dung.kiem()` and `SemanticProgramInterpreter` (`kernel_check == True`)."""
        if self._free_tilt_sample is None:
            return False
        root = getattr(self, "root", None)
        G2 = self.G2
        if root is None or G2 is None:
            return False
        det_g2 = G2[0][0] * G2[1][1] - G2[0][1] * G2[1][0]
        if det_g2 <= 0:
            return False
        tau, dir_idx = self._free_tilt_sample

        def _ortho_base_dir(u: V3) -> V3 | None:
            alpha = G2[0][0] * u[0] + G2[0][1] * u[1]
            beta = G2[1][0] * u[0] + G2[1][1] * u[1]
            wx, wy = -beta, alpha
            if wx == 0 and wy == 0:
                return None
            scale = max(abs(wx), abs(wy))
            return (wx / scale, wy / scale, Z)

        def _place_tilted(
            ten: str,
            b0: str,
            delta_0: tuple[Fraction, Fraction],
            w: V3,
            l2_rem: Fraction | None,
            h2_known: Fraction | None,
            solid_name: str,
            call_ids: set[str],
        ) -> bool:
            q_w = self.g(w, w)
            if q_w <= 0:
                return False
            if l2_rem is not None:
                if l2_rem <= 0:
                    return False
                if h2_known is not None:
                    rem = l2_rem - h2_known
                    if rem < 0:
                        return False
                    s_abs = _sqrt_q(rem / q_w) if rem > 0 else Z
                    if s_abs is None:
                        return False
                    s = s_abs if tau == 0 else -s_abs
                    h2_val = h2_known
                elif tau == 0:
                    s = Z
                    h2_val = l2_rem
                else:
                    r = l2_rem / q_w
                    q_root = _sqrt_q(r)
                    if q_root is not None:
                        s = tau * q_root
                    else:
                        s = tau if r >= 1 else r * tau
                    h2_val = l2_rem - s * s * q_w
                    if h2_val <= 0:
                        return False
            else:
                if h2_known is not None:
                    h2_val = h2_known
                    s = tau
                else:
                    unit2 = (self._scale_unit or Fraction(1)) ** 2
                    h2_val = unit2 if tau == 0 else unit2 * (Fraction(1) + tau) ** 2
                    s = tau
            if h2_val <= 0:
                return False
            if self.h2 is not None and _sqrt_q(h2_val / self.h2) is None:
                return False
            self.free_height_for.add(solid_name)
            fx = self.pts[b0][0] + delta_0[0] + s * w[0]
            fy = self.pts[b0][1] + delta_0[1] + s * w[1]
            self._dat_ngoai_day(ten, (fx, fy), h2_val, f"trial_tilt_{b0}", call_ids)
            return True

        def _base_perp_constraints(off_pts: set[str], pair_map: dict[str, str]) -> list[tuple[str, V3, str]]:
            specs: list[tuple[str, V3, str]] = []
            for cp in self.of("perpendicular_lines"):
                l1, l2 = tuple(cp.args.line1), tuple(cp.args.line2)
                for la, lb in ((l1, l2), (l2, l1)):
                    if len(la) == 2 and len(lb) == 2 and all(self.trong_day(v) for v in lb):
                        off_hits = [v for v in la if v in off_pts]
                        base_hits = [v for v in la if self.trong_day(v)]
                        if len(off_hits) == 1 and len(base_hits) == 1:
                            t_v, b_v = off_hits[0], base_hits[0]
                            if not pair_map or pair_map.get(t_v) == b_v:
                                u_vec = self._vec(lb[0], lb[1])
                                if self.g(u_vec, u_vec) > 0:
                                    specs.append((b_v, u_vec, cp.id))
            for cr in self.of("right_angle"):
                v_at = cr.args.vertex
                r1, r2 = cr.args.rays
                if self.trong_day(v_at):
                    for r_off, r_base in ((r1, r2), (r2, r1)):
                        if r_off in off_pts and self.trong_day(r_base):
                            if not pair_map or pair_map.get(r_off) == v_at:
                                u_vec = self._vec(v_at, r_base)
                                if self.g(u_vec, u_vec) > 0:
                                    specs.append((v_at, u_vec, cr.id))
            return specs

        base_set = frozenset(root.base)
        for k in sorted(self.khoi.values(), key=lambda kk: kk.name):
            if (
                k.kind == "prism"
                and not k.right
                and all(b in self.pts and self.trong_day(b) for b in k.base)
                and all(t not in self.pts for t in k.top)
            ):
                b0, t0 = k.base[0], k.top[0]
                l2_rem: Fraction | None = None
                cids: set[str] = {k.call}
                for b_i, t_i in zip(k.base, k.top):
                    d_list = sorted(self.do_dai(b_i, t_i))
                    if d_list:
                        b0, t0 = b_i, t_i
                        l2_rem = d_list[0][0]
                        cids |= set(d_list[0][1])
                        break
                h_cands = [
                    (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid == k.name
                ] + self._chieu_cao_tu_the_tich([k.name])
                h2_known = sorted(h_cands)[0][0] if h_cands else None
                if h_cands:
                    cids |= set(sorted(h_cands)[0][1])
                t_to_b = dict(zip(k.top, k.base))
                p_specs = _base_perp_constraints(set(k.top), t_to_b)
                if p_specs:
                    w = _ortho_base_dir(p_specs[0][1])
                    cids.add(p_specs[0][2])
                else:
                    w = (Fraction(1), Z, Z) if dir_idx == 0 else (Z, Fraction(1), Z)
                if w is not None and _place_tilted(t0, b0, (Z, Z), w, l2_rem, h2_known, k.name, cids):
                    return True

            if (
                k.kind == "pyramid"
                and not k.regular
                and k.apex
                and k.apex not in self.pts
                and frozenset(k.base) == base_set
                and all(b in self.pts and self.trong_day(b) for b in k.base)
            ):
                apex = k.apex
                placed_base = sorted(p for p in self.pts if self.trong_day(p))
                slant = [
                    (b_v, d_list[0][0], d_list[0][1])
                    for b_v in placed_base
                    if (d_list := sorted(self.do_dai(apex, b_v)))
                ]
                h_cands = [
                    (binh_phuong(ch.args.value), (ch.id,)) for ch in self.of("height") if ch.args.solid == k.name
                ] + self._chieu_cao_tu_the_tich([k.name])
                h2_known = sorted(h_cands)[0][0] if h_cands else None
                h_ids = set(sorted(h_cands)[0][1]) if h_cands else set()
                p_specs = _base_perp_constraints({apex}, {})
                if len(slant) == 2 and not p_specs:
                    (b0, l0_sq, ids0), (b1, l1_sq, ids1) = slant
                    u = self._vec(b0, b1)
                    guu = self.g(u, u)
                    if guu > 0:
                        t_foot = (l0_sq - l1_sq + guu) / (2 * guu)
                        d0 = (t_foot * u[0], t_foot * u[1])
                        l2_rem = l0_sq - self.g((d0[0], d0[1], Z), (d0[0], d0[1], Z))
                        w = _ortho_base_dir(u)
                        if w is not None and l2_rem > 0 and _place_tilted(
                            apex, b0, d0, w, l2_rem, h2_known, k.name, {k.call, *ids0, *ids1, *h_ids}
                        ):
                            return True
                elif len(slant) <= 1:
                    if slant:
                        b0, l2_rem, s_ids = slant[0][0], slant[0][1], set(slant[0][2])
                    elif p_specs:
                        b0, l2_rem, s_ids = p_specs[0][0], None, set()
                    else:
                        b0, l2_rem, s_ids = k.base[0], None, set()
                    perp_on_b0 = [item for item in p_specs if item[0] == b0]
                    if perp_on_b0:
                        w = _ortho_base_dir(perp_on_b0[0][1])
                        p_ids = {perp_on_b0[0][2]}
                    else:
                        w = (Fraction(1), Z, Z) if dir_idx == 0 else (Z, Fraction(1), Z)
                        p_ids = set()
                    if w is not None and _place_tilted(
                        apex, b0, (Z, Z), w, l2_rem, h2_known, k.name, {k.call, *s_ids, *p_ids, *h_ids}
                    ):
                        return True
        return False

    def _dinh_affine_minh_hoa(self) -> bool:
        """Illustrative pyramid apex placement when all goals are affine ratios (`ask_length_ratio`, `ask_area_ratio`, `ask_volume_ratio`)."""
        root = getattr(self, "root", None)
        if root is None or not self._co_the_dung_affine_minh_hoa():
            return False
        base_set = frozenset(root.base)
        for k in sorted(self.khoi.values(), key=lambda k: k.name):
            if (
                k.kind == "pyramid"
                and k.apex
                and k.apex not in self.pts
                and frozenset(k.base) == base_set
                and all(b in self.pts for b in k.base)
            ):
                self.free_height_for.add(k.name)
                self.free_affine_for.add(k.name)
                self._dat_ngoai_day(
                    k.apex,
                    k.base[0],
                    self._free_h2_sample,
                    f"affine_illustrative_apex_over_{k.base[0]}",
                    {k.call},
                )
                return True
        return False

    def _dinh_tu_goc_canh_ben_bang_nhau(self) -> bool:
        """Apex of a pyramid on the root base when >= 3 non-collinear placed base vertices have equal `line_plane_angle`
        with the base: foot F is uniquely the circumcenter of (P0, P1, P2) in Q², and h² = R²·tan²α ∈ Q."""
        root = getattr(self, "root", None)
        if root is None:
            return False
        base_set = frozenset(root.base)
        for k in sorted(self.khoi.values(), key=lambda k: k.name):
            if (
                k.kind != "pyramid"
                or not k.apex
                or k.apex in self.pts
                or frozenset(k.base) != base_set
                or not all(b in self.pts for b in k.base)
            ):
                continue
            by_sin2: dict[Fraction, list[tuple[str, str]]] = {}
            for c in self.of("line_plane_angle"):
                if frozenset(c.args.plane) <= base_set and k.apex in c.args.line:
                    other = c.args.line[1] if c.args.line[0] == k.apex else c.args.line[0]
                    if self.trong_day(other):
                        sin2, cos2, _ = self._goc_tham_so(c.args.value, c.args.unit, allow_obtuse=False, calls=(c.id,))
                        if 0 < sin2 < 1:
                            by_sin2.setdefault(sin2, []).append((other, c.id))
            for sin2, items in sorted(by_sin2.items()):
                cos2 = Fraction(1) - sin2
                dedup: dict[str, str] = {}
                for pt_b, cid in items:
                    dedup.setdefault(pt_b, cid)
                if len(dedup) < 3:
                    continue
                for (p0, i0), (p1, i1), (p2, i2) in combinations(sorted(dedup.items()), 3):
                    u, v = self._vec(p0, p1), self._vec(p0, p2)
                    gu, gv, guv = self.g(u, u), self.g(v, v), self.g(u, v)
                    det = gu * gv - guv * guv
                    if det == 0:
                        continue
                    b1, b2 = gu / 2, gv / 2
                    s, t = (b1 * gv - b2 * guv) / det, (b2 * gu - b1 * guv) / det
                    f = tuple(s * u[i] + t * v[i] for i in range(3))
                    r2 = self.g(f, f)
                    h2 = r2 * sin2 / cos2
                    ids = {i0, i1, i2}
                    if h2 <= 0:
                        raise TuChoi("INCONSISTENT_FACTS", f"{k.apex}: ba góc cạnh bên không dựng được đỉnh ngoài mặt đáy", tuple(sorted(ids)))
                    o = self.pts[p0]
                    self.mirror_apices.add(k.apex)
                    self._dat_ngoai_day(
                        k.apex,
                        (o[0] + f[0], o[1] + f[1]),
                        h2,
                        f"apex_from_equal_lateral_angles_circumcenter_{p0}{p1}{p2}",
                        {k.call} | ids,
                    )
                    return True
        return False

    def _thu_giai_h2(self) -> bool:
        """Solve exact rational polynomial equation in `H = h² > 0` from the first fully-placed constraint fixing `h²`."""
        G2 = self.G2
        assert G2 is not None
        det_g2 = G2[0][0] * G2[1][1] - G2[0][1] * G2[1][0]

        def g_poly(u: V3, v: V3) -> tuple[Fraction, Fraction]:
            g0 = u[0] * (G2[0][0] * v[0] + G2[0][1] * v[1]) + u[1] * (G2[1][0] * v[0] + G2[1][1] * v[1])
            return g0, u[2] * v[2]

        def ev_lin(p: tuple[Fraction, Fraction], H: Fraction) -> Fraction:
            return p[0] + p[1] * H

        def mul_lin(p: tuple[Fraction, Fraction], q: tuple[Fraction, Fraction]) -> tuple[Fraction, Fraction, Fraction]:
            return p[0] * q[0], p[0] * q[1] + p[1] * q[0], p[1] * q[1]

        def lin_det(
            a1: tuple[Fraction, Fraction],
            b1: tuple[Fraction, Fraction],
            a2: tuple[Fraction, Fraction],
            b2: tuple[Fraction, Fraction],
        ) -> tuple[Fraction, Fraction]:
            m1, m2 = mul_lin(a1, b1), mul_lin(a2, b2)
            assert m1[2] == m2[2]
            return m1[0] - m2[0], m1[1] - m2[1]

        def det3(u: V3, v: V3, w: V3) -> Fraction:
            return (
                u[0] * (v[1] * w[2] - v[2] * w[1])
                - u[1] * (v[0] * w[2] - v[2] * w[0])
                + u[2] * (v[0] * w[1] - v[1] * w[0])
            )

        for c in self.calls:
            a = c.args
            poly: tuple[Fraction, Fraction, Fraction] | None = None
            ok_root = lambda H: True  # noqa: E731
            if c.fn == "segment_length" and all(p in self.pts for p in a.segment):
                w = self._vec(*a.segment)
                if w[2] != 0:
                    gw = g_poly(w, w)
                    poly = (gw[0] - binh_phuong(a.value), gw[1], Z)
            elif c.fn == "height" and a.solid in self.khoi:
                k = self.khoi[a.solid]
                dinh = k.apex if k.kind == "pyramid" else (k.top[0] if k.top else None)
                if dinh and dinh in self.pts and all(b in self.pts for b in k.base[:3]):
                    mp = k.base[:3]
                    u, v, w = self._vec(mp[0], mp[1]), self._vec(mp[0], mp[2]), self._vec(mp[0], dinh)
                    duv = lin_det(g_poly(u, u), g_poly(v, v), g_poly(u, v), g_poly(u, v))
                    d3_c = (det3(u, v, w) ** 2) * det_g2
                    val2 = binh_phuong(a.value)
                    poly = (-val2 * duv[0], d3_c - val2 * duv[1], Z)
            elif c.fn in ("perpendicular_lines", "right_angle"):
                pts_needed = (a.line1 + a.line2) if c.fn == "perpendicular_lines" else [a.vertex, *a.rays]
                if all(p in self.pts for p in pts_needed):
                    u, v = (
                        (self._vec(*a.line1), self._vec(*a.line2))
                        if c.fn == "perpendicular_lines"
                        else (self._vec(a.vertex, a.rays[0]), self._vec(a.vertex, a.rays[1]))
                    )
                    guv, guu, gvv = g_poly(u, v), g_poly(u, u), g_poly(v, v)
                    if guv[1] != 0:
                        poly = (guv[0], guv[1], Z)
                        ok_root = lambda H, guu=guu, gvv=gvv: ev_lin(guu, H) > 0 and ev_lin(gvv, H) > 0  # noqa: E731
            elif c.fn == "line_line_angle" and all(p in self.pts for p in (*a.line1, *a.line2)):
                sin2, cos2, _ = self._goc_tham_so(a.value, a.unit, allow_obtuse=False, calls=(c.id,))
                u, v = self._vec(*a.line1), self._vec(*a.line2)
                guu, gvv, guv = g_poly(u, u), g_poly(v, v), g_poly(u, v)
                if guu == (Z, Z) or gvv == (Z, Z):
                    raise TuChoi("DEGENERATE_LINE", f"{c.id}: đường thẳng suy biến", (c.id,))
                lhs, rhs = mul_lin(guv, guv), mul_lin(guu, gvv)
                poly = (lhs[0] - cos2 * rhs[0], lhs[1] - cos2 * rhs[1], lhs[2] - cos2 * rhs[2])
                ok_root = lambda H, guu=guu, gvv=gvv: ev_lin(guu, H) > 0 and ev_lin(gvv, H) > 0  # noqa: E731
            elif c.fn == "line_plane_angle" and all(p in self.pts for p in (*a.line, *a.plane)):
                sin2, _cos2, _ = self._goc_tham_so(a.value, a.unit, allow_obtuse=False, calls=(c.id,))
                mp = self._ba_diem(a.plane)
                u, v, w = self._vec(mp[0], mp[1]), self._vec(mp[0], mp[2]), self._vec(*a.line)
                gww = g_poly(w, w)
                if gww == (Z, Z):
                    raise TuChoi("DEGENERATE_LINE", f"{c.id}: đường thẳng suy biến", (c.id,))
                duv = lin_det(g_poly(u, u), g_poly(v, v), g_poly(u, v), g_poly(u, v))
                if duv == (Z, Z):
                    raise TuChoi("COLLINEAR_POINTS", f"{c.id}: ba điểm mặt phẳng thẳng hàng", (c.id,))
                d3_c = (det3(u, v, w) ** 2) * det_g2
                prod = mul_lin(gww, duv)
                poly = (sin2 * prod[0], sin2 * prod[1] - d3_c, sin2 * prod[2])
                ok_root = lambda H, gww=gww, duv=duv: ev_lin(gww, H) > 0 and ev_lin(duv, H) > 0  # noqa: E731
            elif c.fn == "dihedral_angle" and all(p in self.pts for p in (a.point_a, *a.edge, a.point_b)):
                _sin2, cos2, cos_sign = self._goc_tham_so(a.value, a.unit, allow_obtuse=True, calls=(c.id,))
                X, Y = a.edge
                e, uP, uQ = self._vec(X, Y), self._vec(X, a.point_a), self._vec(X, a.point_b)
                if e == (Z, Z, Z):
                    raise TuChoi("DEGENERATE_LINE", f"{c.id}: cạnh giao tuyến suy biến", (c.id,))
                if Vec3(*e).cross(Vec3(*uP)).is_zero() or Vec3(*e).cross(Vec3(*uQ)).is_zero():
                    raise TuChoi("COLLINEAR_POINTS", f"{c.id}: điểm định hướng góc nhị diện thuộc giao tuyến", (c.id,))
                gee, guP, guQ = g_poly(e, e), g_poly(uP, uP), g_poly(uQ, uQ)
                geP, geQ, gPQ = g_poly(uP, e), g_poly(uQ, e), g_poly(uP, uQ)
                DP = lin_det(gee, guP, geP, geP)
                DQ = lin_det(gee, guQ, geQ, geQ)
                NPQ = lin_det(gee, gPQ, geP, geQ)
                lhs, rhs = mul_lin(NPQ, NPQ), mul_lin(DP, DQ)
                poly = (lhs[0] - cos2 * rhs[0], lhs[1] - cos2 * rhs[1], lhs[2] - cos2 * rhs[2])

                def _dihedral_ok(
                    H: Fraction,
                    DP=DP,
                    DQ=DQ,
                    NPQ=NPQ,
                    cos_sign=cos_sign,
                ) -> bool:
                    if not (ev_lin(DP, H) > 0 and ev_lin(DQ, H) > 0):
                        return False
                    nv = ev_lin(NPQ, H)
                    if cos_sign == 1:
                        return nv > 0
                    if cos_sign == -1:
                        return nv < 0
                    if cos_sign == 0:
                        return nv == 0
                    return True

                ok_root = _dihedral_ok
            elif c.fn == "plane_plane_angle" and all(p in self.pts for p in (*a.plane1, *a.plane2)):
                _sin2, cos2, _ = self._goc_tham_so(a.value, a.unit, allow_obtuse=False, calls=(c.id,))
                p1, p2 = self._ba_diem(a.plane1), self._ba_diem(a.plane2)
                u1a, u1b = self._vec(p1[0], p1[1]), self._vec(p1[0], p1[2])
                u2a, u2b = self._vec(p2[0], p2[1]), self._vec(p2[0], p2[2])
                n1 = Vec3(*u1a).cross(Vec3(*u1b))
                n2 = Vec3(*u2a).cross(Vec3(*u2b))
                if n1.is_zero() or n2.is_zero():
                    raise TuChoi("COLLINEAR_POINTS", f"{c.id}: mặt phẳng suy biến", (c.id,))
                ev = n1.cross(n2)
                if ev.is_zero():
                    raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: hai mặt phẳng song song hoặc trùng nhau không tạo góc > 0°", (c.id,))
                e = (ev.x, ev.y, ev.z)
                u1 = u1a if not Vec3(*u1a).cross(ev).is_zero() else u1b
                u2 = u2a if not Vec3(*u2a).cross(ev).is_zero() else u2b
                gee, gu1, gu2 = g_poly(e, e), g_poly(u1, u1), g_poly(u2, u2)
                ge1, ge2, g12 = g_poly(u1, e), g_poly(u2, e), g_poly(u1, u2)
                D1 = lin_det(gee, gu1, ge1, ge1)
                D2 = lin_det(gee, gu2, ge2, ge2)
                N12 = lin_det(gee, g12, ge1, ge2)
                lhs, rhs = mul_lin(N12, N12), mul_lin(D1, D2)
                poly = (lhs[0] - cos2 * rhs[0], lhs[1] - cos2 * rhs[1], lhs[2] - cos2 * rhs[2])
                ok_root = lambda H, D1=D1, D2=D2: ev_lin(D1, H) > 0 and ev_lin(D2, H) > 0  # noqa: E731

            if poly is None or poly == (Z, Z, Z):
                continue
            c0, c1, c2 = poly
            if c2 == 0:
                if c1 == 0:
                    raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: ràng buộc góc/độ dài mâu thuẫn trên cấu hình đã dựng", (c.id,))
                r = -c0 / c1
                if r <= 0 or not ok_root(r):
                    raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: không có chiều cao dương thỏa giả thiết {c.quote!r}", (c.id,))
                roots = [r]
            else:
                if c2 < 0:
                    c0, c1, c2 = -c0, -c1, -c2
                disc = c1 * c1 - 4 * c2 * c0
                if disc < 0:
                    raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: phương trình chiều cao vô nghiệm thực cho {c.quote!r}", (c.id,))
                s_disc = _sqrt_q(disc)
                if s_disc is None:
                    has_pos_real = c0 < 0 or (c0 >= 0 and c1 < 0)
                    if not has_pos_real:
                        raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: không có chiều cao thực dương cho {c.quote!r}", (c.id,))
                    raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{c.id}: chiều cao dẫn xuất từ góc không biểu diễn được trong ℚ", (c.id,))
                roots = sorted({r for r in ((-c1 - s_disc) / (2 * c2), (-c1 + s_disc) / (2 * c2)) if r > 0 and ok_root(r)})
                if not roots:
                    raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: không có chiều cao dương thỏa giả thiết (kể cả hướng nửa mặt phẳng) {c.quote!r}", (c.id,))
                if len(roots) > 1:
                    raise TuChoi("AMBIGUOUS_FACT", f"{c.id}: giả thiết góc cho hai cấu hình chiều cao khác nhau đều thỏa mãn", (c.id,))
            self.h2 = roots[0]
            self._deferred_h2 = False
            self.dung.add(c.id)
            self.trace.append({
                "step": "resolve_height_scale",
                "object": "h2",
                "rule": f"exact_rational_polynomial_from_{c.fn}",
                "calls": sorted({c.id, *self._deferred_h2_calls}),
                "provenance": "DERIVED",
                "h2": str(self.h2),
            })
            self._ghi_chung_chi_chieu_cao_hoan(c)
            return True
        return False

    def _ghi_chung_chi_chieu_cao_hoan(self, c: LoiGoi) -> None:
        """Emit a `trig-construction-certificate/1` spec when `_thu_giai_h2` resolves `h²` via dihedral / plane-plane angle."""
        if c.fn not in ("dihedral_angle", "plane_plane_angle") or not self.off_base_anchors:
            return
        apex_h = self.off_base_anchors[0]
        if apex_h not in self.pts or self.pts[apex_h][2] not in (Fraction(1), Fraction(-1)):
            return
        foot_h = next(
            (
                lbl
                for lbl, xyz in self.pts.items()
                if xyz == (self.pts[apex_h][0], self.pts[apex_h][1], Z)
            ),
            None,
        )
        if foot_h is None:
            return
        perp_cids: tuple[str, ...] = ()
        for c_p, (pa, pb), _mp, _luat, chan_khai in self._rang_buoc_vuong():
            f_c = chan_khai or (pa if self.trong_day(pa) else (pb if self.trong_day(pb) else None))
            a_c = (pa if pb == f_c else pb) if f_c else None
            if f_c == foot_h and a_c == apex_h:
                perp_cids = (c_p.id,)
                break
        if not perp_cids:
            for k_s in self.khoi.values():
                if k_s.kind == "pyramid" and k_s.regular and k_s.apex == apex_h and foot_h == self.tam:
                    perp_cids = (k_s.call,)
                    break
                if k_s.kind == "prism" and k_s.right and (foot_h, apex_h) in zip(k_s.base, k_s.top):
                    perp_cids = (k_s.call,)
                    break
        if not perp_cids:
            return
        if c.fn == "dihedral_angle":
            pl_a = [*c.args.edge, c.args.point_a]
            pl_b = [*c.args.edge, c.args.point_b]
            shared = list(c.args.edge)
        else:
            pl_a = list(c.args.plane1)
            pl_b = list(c.args.plane2)
            shared = [x for x in pl_a if x in set(pl_b)]
        if len(shared) < 2 or not all(self.trong_day(v) for v in shared[:2]):
            return
        if all(self.trong_day(v) for v in pl_a) and apex_h in pl_b:
            pass
        elif all(self.trong_day(v) for v in pl_b) and apex_h in pl_a:
            pass
        else:
            return
        try:
            sin2_d, cos2_d, _ = self._goc_tham_so(c.args.value, c.args.unit, allow_obtuse=False, calls=(c.id,))
        except TuChoi:
            return
        if not (0 < sin2_d < 1 and 0 < cos2_d < 1):
            return
        e0, e1 = shared[0], shared[1]
        ev_vec = self._vec(e0, e1)
        ee = self.g(ev_vec, ev_vec)
        if ee <= 0:
            return
        t_proj = self.g(self._vec(e0, foot_h), ev_vec) / ee
        h_xyz = tuple(self.pts[e0][k] + t_proj * ev_vec[k] for k in range(3))
        if h_xyz == self.pts[foot_h]:
            return
        # Verify that the solved h² matches |foot_h - H_e|² * tan²α (not an overhanging obtuse supplement)
        adj_vec = tuple(self.pts[foot_h][k] - h_xyz[k] for k in range(3))
        adj_sq = self.g(adj_vec, adj_vec)
        if self.h2 != adj_sq * sin2_d / cos2_d:
            return
        real_match = next((lbl for lbl, xyz in self.pts.items() if xyz == h_xyz), None)
        aux_pts_d: dict[str, Any] | None = None
        if real_match is not None:
            v_adj_d = real_match
        else:
            v_adj_d = next(lbl for lbl in ("_aux_dih_foot", "_aux_edge_foot") if lbl not in self.text_labels)
            aux_pts_d = {
                v_adj_d: {
                    "rule": "orthogonal_projection_foot_on_line",
                    "from_point": foot_h,
                    "line": [e0, e1],
                    "xyz": h_xyz,
                }
            }
        base_cids = tuple(sorted(cid for cid in self.dung if cid != SCALE_UNIT_ID and cid != c.id))
        spec_d: dict[str, Any] = {
            "derived_role": "opposite_leg",
            "derived_right_triangle": (foot_h, v_adj_d, apex_h),
            "perpendicularity_rule": "line_perpendicular_to_plane",
            "perpendicularity_calls": perp_cids,
            "angle_witness_kind": "dihedral_angle",
            "angle_witness_calls": (c.id,),
            "sin_sq": sin2_d,
            "cos_sq": cos2_d,
            "angle_unit": c.args.unit,
            "angle_raw_value": c.args.value,
            "trig_identity": ID_OPP_FROM_ADJ_TAN,
            "known_side_roles": ("adjacent_leg",),
            "non_side_input_role": "angle",
            "non_side_input_dimension": "ANGLE",
            "extra_premise_calls": base_cids,
        }
        if aux_pts_d:
            spec_d["auxiliary_witness_points"] = aux_pts_d
        self._ghi_chung_chi_luong_giac(spec_d)

    def _dinh_tu_ba_canh_ben(self) -> bool:
        """LAST rule: the apex of a pyramid on the root base, when nothing else placed it, from its distances to three
        non-collinear placed base points. Foot F (chart): g(F − P0, Pi − P0) = (|Pi − P0|² + d0² − di²)/2, i = 1, 2 —
        linear, exact in ℚ; h² = d0² − |F − P0|² ≤ 0 ⇒ INCONSISTENT_FACTS. Every other lateral length stays a fact the
        figure is checked against."""
        root = getattr(self, "root", None)                # curved-only figures have no root polyhedron
        if root is None:
            return False
        for k in sorted(self.khoi.values(), key=lambda k: k.name):
            if (k.kind != "pyramid" or not k.apex or k.apex in self.pts
                    or frozenset(k.base) != frozenset(root.base) or not all(b in self.pts for b in k.base)):
                continue
            biet = [(b, l[0]) for b in k.base if (l := sorted(self.do_dai(k.apex, b)))]
            for (p0, (r0, i0)), (p1, (r1, i1)), (p2, (r2, i2)) in combinations(biet, 3):
                u, v = self._vec(p0, p1), self._vec(p0, p2)
                gu, gv, guv = self.g(u, u), self.g(v, v), self.g(u, v)
                det = gu * gv - guv * guv
                if det == 0:
                    continue                               # collinear: try another triple
                b1, b2 = (gu + r0 - r1) / 2, (gv + r0 - r2) / 2
                s, t = (b1 * gv - b2 * guv) / det, (b2 * gu - b1 * guv) / det     # F − P0 = s·u + t·v
                f = tuple(s * u[i] + t * v[i] for i in range(3))
                h2 = r0 - self.g(f, f)
                ids = {*i0, *i1, *i2}
                if h2 <= 0:
                    raise TuChoi("INCONSISTENT_FACTS", f"{k.apex}: ba cạnh bên không dựng được đỉnh ngoài mặt đáy",
                                 tuple(sorted(ids)))
                o = self.pts[p0]
                self.mirror_apices.add(k.apex)
                self._dat_ngoai_day(k.apex, (o[0] + f[0], o[1] + f[1]), h2, f"apex_from_lateral_edges_{p0}{p1}{p2}",
                                    {k.call} | ids)
                return True
        return False

    def _rang_buoc_vuong(self):
        """CHUẨN HOÁ ba cách nói về một đường vuông góc mặt phẳng thành MỘT ràng buộc (lời gọi, đường, mặt, luật, chân):
        `perpendicular_line_plane` (chân = đầu mút nằm trên mặt); `altitude` (TIỀN ĐIỀU KIỆN: đỉnh là đỉnh của chính khối
        chóp được nêu, mặt = đáy khối ấy, chân = `foot` phải nằm trên đáy); `orthogonal_projection` (TIỀN ĐIỀU KIỆN: ảnh ≠
        điểm, ảnh nằm trên mặt). Tiền điều kiện hỏng ⇒ từ chối có mã — không suy diễn quan hệ khi ngữ cảnh không chứng minh."""
        for c in self.of("perpendicular_line_plane"):
            yield c, tuple(c.args.line), list(c.args.plane), "perpendicular_foot_at_", None
        for c in self.of("altitude"):
            k = self.khoi.get(c.args.solid)
            if k is None:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {c.args.solid} chưa được dựng bằng lời gọi nào", (c.id,))
            if k.kind != "pyramid" or k.apex != c.args.apex or c.args.foot == c.args.apex:
                raise TuChoi("PRECONDITION_FAILED", f"{c.id}: đường cao phải hạ từ ĐỈNH của khối chóp {k.name}", (c.id,))
            yield c, (c.args.apex, c.args.foot), list(k.base), "altitude_normalized_to_perpendicular_foot_at_", c.args.foot
        for c in self.of("orthogonal_projection"):
            if c.args.point == c.args.image:
                raise TuChoi("PRECONDITION_FAILED", f"{c.id}: hình chiếu trùng chính điểm — không xác định đường vuông góc", (c.id,))
            yield (c, (c.args.point, c.args.image), list(c.args.plane),
                   "orthogonal_projection_normalized_to_perpendicular_foot_at_", c.args.image)

    def _hai_duong_cat_nhau(self) -> bool:
        """ĐỊNH LÝ: PQ ⊥ hai đường (không song song) nằm trong đáy và Q thuộc đáy ⇒ PQ ⊥ đáy, chân Q. Một đường vuông
        góc thôi KHÔNG đủ — đỉnh để nguyên chưa xác định."""
        dau = {x for c in self.of("perpendicular_lines") for l in (c.args.line1, c.args.line2) for x in l}
        for p in sorted(dau - set(self.pts)):
            theo_chan: dict[str, list] = {}
            for c in self.of("perpendicular_lines"):
                for L, M in ((c.args.line1, c.args.line2), (c.args.line2, c.args.line1)):
                    if p in L and L[0] != L[1]:
                        q = L[1] if L[0] == p else L[0]
                        if self.trong_day(q) and all(self.trong_day(m) for m in M):
                            theo_chan.setdefault(q, []).append(
                                (tuple(self.pts[M[1]][i] - self.pts[M[0]][i] for i in range(2)), c.id))
            for q, ds in sorted(theo_chan.items()):
                for (d1, c1), (d2, c2) in combinations(ds, 2):
                    if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                        h2, cs = self._chieu_cao(
                            p,
                            q,
                            [k.name for k in self.khoi.values() if k.apex == p and frozenset(k.base) == frozenset(self.root.base)],
                            perp_calls=(c1, c2),
                            perp_rule="deductive_two_lines_in_plane",
                        )
                        self._dat_ngoai_day(p, q, h2, "line_perpendicular_to_two_intersecting_lines_foot_at_" + q,
                                            {c1, c2} | cs)
                        return True
        return False

    def _mat_ben_vuong_goc_day(self) -> bool:
        """(SAB) ⊥ đáy, A, B trên đáy: S nằm trong mặt phẳng qua AB vuông góc đáy. Chân F = hình chiếu của S lên AB —
        DẪN XUẤT từ SA², SB², AB² (t = (SA² − SB² + AB²)/2AB²), KHÔNG giả định là trung điểm; h² = SA² − t²AB²."""
        for c in self.of("face_perpendicular_base"):
            k = self.root                      # the sole root base, not whichever solid sorts first (review 2)
            if frozenset(c.args.base) != frozenset(k.base):
                raise TuChoi("UNSUPPORTED_PLANE", f"{c.id}: mặt {''.join(c.args.base)} không phải mặt đáy đã dựng", (c.id,))
            ngoai = [v for v in c.args.face if v not in k.base]
            if len(ngoai) != 1:
                raise TuChoi("PRECONDITION_FAILED", f"{c.id}: mặt bên phải gồm đúng một đỉnh ngoài đáy và một cạnh đáy", (c.id,))
            s = ngoai[0]
            A, B = [v for v in c.args.face if v != s]
            if s in self.pts or not (self.trong_day(A) and self.trong_day(B)):
                continue
            la, lb = sorted(self.do_dai(s, A)), sorted(self.do_dai(s, B))
            if not la or not lb:
                eq_ab = [
                    ids for seg_eq, ids in self._lop_bang(frozenset((s, A))) if seg_eq == frozenset((s, B))
                ] + [
                    (rc.id,) for rc in self.of("regular_polygon") if frozenset(rc.args.vertices) == frozenset((s, A, B))
                ]
                if eq_ab and self._co_the_hoan_h2():
                    t = Fraction(1, 2)
                    chan = tuple(self.pts[A][i] + t * (self.pts[B][i] - self.pts[A][i]) for i in range(2))
                    self._dat_ngoai_day(s, chan, None, f"face_perpendicular_base_isosceles_foot_on_{A}{B}", {c.id, *eq_ab[0]})
                    return True
                raise TuChoi("MISSING_DIMENSION", f"{c.id}: mặt ({s}{A}{B}) ⊥ đáy nhưng chưa biết {s}{A} và {s}{B}", (c.id,))
            ab2 = self.d2(A, B)
            t = (la[0][0] - lb[0][0] + ab2) / (2 * ab2)
            h2 = la[0][0] - t * t * ab2
            if h2 <= 0:
                raise TuChoi("INCONSISTENT_FACTS", f"{c.id}: tam giác {s}{A}{B} suy biến với các độ dài đã cho",
                             (c.id, *la[0][1], *lb[0][1]))
            chan = tuple(self.pts[A][i] + t * (self.pts[B][i] - self.pts[A][i]) for i in range(2))
            self._dat_ngoai_day(s, chan, h2, f"face_perpendicular_base_foot_on_{A}{B}_t={t}",
                                {c.id, *la[0][1], *lb[0][1]})
            return True
        return False

    def _chieu_cao_lang_tru(self, k: _Khoi) -> tuple[Fraction | None, set[str]]:
        if h := sorted((binh_phuong(c.args.value), c.id) for c in self.of("height") if c.args.solid == k.name):
            return h[0][0], {h[0][1]}
        for b, t in sorted(zip(k.base, k.top)):
            if l := sorted(self.do_dai(b, t)):
                return l[0][0], set(l[0][1])
        if k.right and (hv := sorted(self._chieu_cao_tu_the_tich([k.name]))):
            return hv[0][0], set(hv[0][1])
        if k.right:
            base_set = frozenset(k.base)
            # Face/space diagonal length `|b_i t_j|²` (`i != j`) on right prism
            for i_b, b_i in enumerate(k.base):
                for j_t, (b_j, t_j) in enumerate(zip(k.base, k.top)):
                    if i_b == j_t:
                        continue
                    if l_diag := sorted(self.do_dai(b_i, t_j)):
                        proj2 = self.d2(b_i, b_j)
                        h2_p = l_diag[0][0] - proj2
                        if h2_p <= 0:
                            raise TuChoi(
                                "INCONSISTENT_FACTS",
                                f"{b_i}{t_j} không dài hơn hình chiếu {b_i}{b_j} trên đáy lăng trụ đứng",
                                (k.call, *l_diag[0][1]),
                            )
                        used_p = set(l_diag[0][1])
                        ang_on_diag = next(
                            (
                                ca
                                for ca in self.of("line_plane_angle")
                                if frozenset(ca.args.line) == frozenset((b_i, t_j))
                                and frozenset(ca.args.plane) <= base_set
                                and ca.id in self.dung
                            ),
                            None,
                        )
                        if ang_on_diag is not None:
                            sin2_p, cos2_p, _ = self._goc_tham_so(
                                ang_on_diag.args.value,
                                ang_on_diag.args.unit,
                                allow_obtuse=False,
                                calls=(ang_on_diag.id,),
                            )
                            used_p.add(ang_on_diag.id)
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "opposite_leg",
                                "derived_right_triangle": (b_j, b_i, t_j),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (k.call,),
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (ang_on_diag.id,),
                                "sin_sq": sin2_p,
                                "cos_sq": cos2_p,
                                "angle_unit": ang_on_diag.args.unit,
                                "angle_raw_value": ang_on_diag.args.value,
                                "trig_identity": ID_OPP_FROM_HYP_SIN,
                                "known_side_roles": ("hypotenuse",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": tuple(l_diag[0][1]),
                            })
                        else:
                            base_cids = tuple(sorted(cid for cid in self.dung if cid != SCALE_UNIT_ID))
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "opposite_leg",
                                "derived_right_triangle": (b_j, b_i, t_j),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (k.call,),
                                "angle_witness_kind": "pythagorean_lengths",
                                "angle_witness_calls": (),
                                "sin_sq": h2_p / l_diag[0][0],
                                "cos_sq": proj2 / l_diag[0][0],
                                "angle_unit": "sin",
                                "angle_raw_value": None,
                                "trig_identity": ID_PYTH_LEG_FROM_HYP,
                                "known_side_roles": ("hypotenuse", "adjacent_leg"),
                                "non_side_input_role": None,
                                "extra_premise_calls": (*l_diag[0][1], *base_cids),
                            })
                        return h2_p, used_p
            # Face/space diagonal `line_plane_angle` `[b_i, t_j]` with base on right prism -> `h = p * tan(α)`
            for c_ang in self.of("line_plane_angle"):
                if not (frozenset(c_ang.args.plane) <= base_set):
                    continue
                for i_b, b_i in enumerate(k.base):
                    for j_t, (b_j, t_j) in enumerate(zip(k.base, k.top)):
                        if frozenset(c_ang.args.line) != frozenset((b_i, t_j)):
                            continue
                        sin2_p, cos2_p, _ = self._goc_tham_so(
                            c_ang.args.value, c_ang.args.unit, allow_obtuse=False, calls=(c_ang.id,)
                        )
                        if i_b == j_t:
                            if cos2_p != 0:
                                raise TuChoi(
                                    "INCONSISTENT_FACTS",
                                    f"{c_ang.id}: cạnh bên đứng {b_i}{t_j} phải tạo góc 90° với đáy",
                                    (k.call, c_ang.id),
                                )
                            continue
                        if cos2_p == 0:
                            raise TuChoi(
                                "INCONSISTENT_FACTS",
                                f"{c_ang.id}: đường chéo {b_i}{t_j} không thể tạo góc 90° với đáy lăng trụ đứng",
                                (k.call, c_ang.id),
                            )
                        proj2 = self.d2(b_i, b_j)
                        if proj2 > 0 and 0 < sin2_p < 1:
                            h2_p = proj2 * sin2_p / cos2_p
                            base_cids = tuple(sorted(cid for cid in self.dung if cid != SCALE_UNIT_ID))
                            self._ghi_chung_chi_luong_giac({
                                "derived_role": "opposite_leg",
                                "derived_right_triangle": (b_j, b_i, t_j),
                                "perpendicularity_rule": "line_perpendicular_to_plane",
                                "perpendicularity_calls": (k.call,),
                                "angle_witness_kind": "line_plane_angle",
                                "angle_witness_calls": (c_ang.id,),
                                "sin_sq": sin2_p,
                                "cos_sq": cos2_p,
                                "angle_unit": c_ang.args.unit,
                                "angle_raw_value": c_ang.args.value,
                                "trig_identity": ID_OPP_FROM_ADJ_TAN,
                                "known_side_roles": ("adjacent_leg",),
                                "non_side_input_role": "angle",
                                "non_side_input_dimension": "ANGLE",
                                "extra_premise_calls": base_cids,
                            })
                            return h2_p, {c_ang.id}
        if self._co_the_hoan_h2():
            return None, set()
        if self._free_h2_sample is not None:
            self.free_height_for.add(k.name)
            return self._free_h2_sample, set()
        raise TuChoi("MISSING_DIMENSION", f"lăng trụ {k.name} chưa có chiều cao hay cạnh bên", (k.call,))

    # ── kiểm lại MỌI dữ kiện trên bố cục ────────────────────────────────────
    def _construction_dependencies(self, c: LoiGoi) -> tuple[str, ...]:
        a = c.args
        if c.fn == "intersect_line_line":
            pts = a.line1 + a.line2
        elif c.fn == "intersect_line_plane":
            pts = a.line + a.plane
        elif c.fn == "orthogonal_projection_line":
            pts = [a.point] + (a.line or [])
        elif c.fn == "translate_point":
            pts = [a.point] + a.vector
        elif c.fn == "point_reflection":
            pts = [a.point, a.center]
        else:
            pts = [a.point] + a.plane
        return tuple(dict.fromkeys(pts))

    def _line(self, labels) -> Line3:
        return Line3.through(*(Vec3(*self.pts[p]) for p in labels))

    def _ba_nhan(self, nhan: list[str]) -> tuple[str, str, str] | None:
        """Bộ ba nhãn KHÔNG thẳng hàng đầu tiên (theo thứ tự đã viết) của một nhóm — chứng nhân xác định mặt; None nếu
        thiếu toạ độ hoặc mọi bộ ba đều thẳng hàng / trùng điểm (khi đó `kiem_mat_viet` từ chối)."""
        if any(p not in self.pts for p in nhan):
            return None
        return next(((a, b, c) for a, b, c in combinations(nhan, 3)
                     if not (Vec3(*self.pts[b]) - Vec3(*self.pts[a])).cross(Vec3(*self.pts[c]) - Vec3(*self.pts[a])).is_zero()),
                    None)

    def chon_ba_mat(self, named: list[dict[str, Any]]) -> None:
        """Mặt của câu hỏi được ĐO qua ba nhãn đầu (IR `construct_plane`, các công thức Gram). Sắp lại nhãn để ba nhãn
        đầu là bộ chứng nhân không thẳng hàng của CẢ nhóm — (BMCC′) với M ∈ BC đo qua (B, M, C′), không bị từ chối. Với
        khoảng cách (ô ba nhãn của registry) bộ ba lấy từ nhóm đầy đủ `named`. Chỉ sắp lại: không thêm, không bớt nhãn,
        không từ chối — đồng phẳng / suy biến vẫn do `kiem_mat_viet`. Nhóm đã có ba nhãn đầu hợp lệ giữ nguyên thứ tự.
        `ten_mat_hoi`: (lời gọi, ô) → nhóm đầy đủ > 3 nhãn như đề viết, để IR mang đúng tên học sinh thấy."""
        day_du = {g["call"]: list(g["labels"]) for g in named if isinstance(g, dict)}
        moi = []
        for c in self.calls:
            sua = {}
            for key in ("plane", "plane1", "plane2") if c.fn in ("ask_distance_point_plane", "ask_angle_line_plane",
                                                                 "ask_angle_plane_plane", "ask_distance_line_plane",
                                                                 "ask_distance_planes") else ():
                if (g := getattr(c.args, key, None)) is None:
                    continue
                g = day_du.get(c.id, g) if c.fn == "ask_distance_point_plane" else list(g)
                if len(g) > 3:
                    self.ten_mat_hoi[(c.id, key)] = g
                if (ba := self._ba_nhan(g)) is not None and list(ba) != g[:3]:
                    xep = [*ba, *(p for p in g if p not in ba)]
                    sua[key] = xep[:3] if c.fn == "ask_distance_point_plane" else xep
            moi.append(replace(c, args=c.args.model_copy(update=sua)) if sua else c)
        self.calls = tuple(moi)

    def _mat_hoi(self, c: LoiGoi, key: str, var: str, labels) -> dict[str, Any]:
        """IR của mặt câu hỏi: dựng qua bộ ba chứng nhân; mặt > 3 nhãn mang tên đầy đủ như đề viết (`label`), để học
        sinh thấy (BCC′B′) chứ không phải (BCC′)."""
        st = {"kind": "construct_plane", "target_var": var, "through": [ir_name(x) for x in labels[:3]]}
        if g := self.ten_mat_hoi.get((c.id, key)):
            st["label"] = "(" + "".join(g).replace("'", "′") + ")"
        return st

    def kiem_mat_viet(self, nhom: list[list[str]], named: list[dict[str, Any]] = ()) -> None:
        """Nhóm nhãn mặt phẳng nguồn phải không suy biến và đồng phẳng trên hình đã dựng (chính xác).
        Cùng `_cung_mat`, phép kiểm này không cho rút gọn một nhóm nguồn sai thành mặt ba nhãn.
        `named`: mặt câu hỏi > 3 nhãn mà lời gọi chỉ mang ba nhãn (`KeHoach.named_planes`)."""
        # Các nhãn dư trong lời gọi cũng phải thuộc cùng mặt, kể cả hàm góc chỉ phát ba nhãn đầu vào IR.
        goi = [g for c in self.calls for key in ("plane", "plane1", "plane2") if (g := getattr(c.args, key, None)) is not None]
        named = [list(g["labels"]) for g in named if isinstance(g, dict)]
        for g in [*nhom, *named, *goi]:
            if any(p not in self.pts for p in g):
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"({''.join(g)}) có nhãn chưa được dựng — không kiểm được là một mặt phẳng")
            v = [Vec3(*self.pts[p]) for p in g]
            ba = next(((a, b, c) for a, b, c in combinations(v, 3) if not (b - a).cross(c - a).is_zero()), None)
            if ba is None or any(Plane3.through(*ba).signed_eval(p) != 0 for p in v):
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"({''.join(g)}) không phải một mặt phẳng của hình — "
                             "không đọc nó thành mặt ba nhãn")

    def _ba_diem(self, labels) -> list[str]:
        """The first three labels of a coplanar list that are NOT collinear (exact; C17): the plane they all lie on. The
        first three when they already span it — every plane served before C17 — else the first independent triple."""
        for i, j, k in itertools.combinations(range(len(labels)), 3):
            u, v = self._vec(labels[i], labels[j]), self._vec(labels[i], labels[k])
            if (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) != (0, 0, 0):
                return [labels[i], labels[j], labels[k]]
        return list(labels[:3])                            # all collinear: the kernel reports it

    def _diem_qua(self, labels) -> list[str]:
        """The three points a plane is built through: the first independent triple ONLY for a `MAT_RANG_BUOC` plane (C17
        review NIT-2) — every other list keeps its first three, so a base or an area polygon never changes behaviour."""
        rb = {tuple(d["plane"]) for d in getattr(self, "mat_phu", ()) or () if d.get("rule") == MAT_RANG_BUOC}
        return self._ba_diem(labels) if tuple(labels) in rb else list(labels[:3])

    def _plane(self, labels) -> Plane3:
        plane = Plane3.through(*(Vec3(*self.pts[p]) for p in self._diem_qua(labels)))
        if any(plane.signed_eval(Vec3(*self.pts[p])) != 0 for p in labels[3:]):
            raise GeometryError("NON_COPLANAR_POINTS", "các điểm không cùng nằm trong một mặt phẳng")
        return plane

    def _construction_objects(self, c: LoiGoi):
        a = c.args
        if c.fn == "intersect_line_line":
            x, y = self._line(a.line1), self._line(a.line2)
            # Kernel's historic parallel code also covers skew; classify exactly here.
            if (y.point - x.point).dot(x.direction.cross(y.direction)) != 0:
                raise GeometryError("SKEW_NO_INTERSECTION", "hai đường chéo nhau không có giao điểm")
            return x, y
        if c.fn == "intersect_line_plane":
            return self._line(a.line), self._plane(a.plane)
        if c.fn == "translate_point":
            return Vec3(*self.pts[a.point]), Vec3(*self.pts[a.vector[1]]) - Vec3(*self.pts[a.vector[0]])
        if c.fn == "point_reflection":
            if self.pts[a.point] == self.pts[a.center]:
                raise TuChoi("DEGENERATE_CONSTRUCTION", f"{c.id}: điểm ban đầu trùng tâm đối xứng", (c.id,))
            return Vec3(*self.pts[a.center]), Vec3(*self.pts[a.center]) - Vec3(*self.pts[a.point])
        return Vec3(*self.pts[a.point]), ((self.lines[a.line_ref] if a.line_ref else self._line(a.line))
                                        if c.fn.endswith("_line") else self._plane(a.plane))

    def _construct(self, c: LoiGoi) -> V3:
        try:
            with _metric.using(self.metric()):
                x, y = self._construction_objects(c)
                fn = {"intersect_line_line": K.intersect_line_line, "intersect_line_plane": K.intersect_line_plane,
                      "orthogonal_projection_line": K.project_point_onto_line,
                      "orthogonal_projection": K.project_point_onto_plane, "translate_point": K.translate,
                      "point_reflection": K.translate}[c.fn]
                p = fn(x, y)
                return p.x, p.y, p.z
        except GeometryError as e:
            raise TuChoi(e.code, str(e), (c.id,)) from None

    def _construction_relation(self, c: LoiGoi) -> bool:
        """Independent incidence/orthogonality checks, not equality to a repeated kernel call."""
        try:
            with _metric.using(self.metric()):
                x, y = self._construction_objects(c)
                a = c.args
                p = Vec3(*self.pts[a.point if c.fn.startswith("intersect") else a.image])
                if c.fn == "translate_point":               # hình bình hành: X + B = M + A (không lặp lại phép cộng vectơ)
                    m, u, v = (self.pts[a.point], self.pts[a.vector[0]], self.pts[a.vector[1]])
                    return all(self.pts[a.image][i] + u[i] == m[i] + v[i] for i in range(3))
                if c.fn == "point_reflection":
                    return (
                        self.pts[a.point] != self.pts[a.center]
                        and all(self.pts[a.point][i] + self.pts[a.image][i] == 2 * self.pts[a.center][i] for i in range(3))
                    )
                if c.fn == "intersect_line_line":
                    return (not x.direction.cross(y.direction).is_zero() and point_on_line(p, x) and point_on_line(p, y))
                if c.fn == "intersect_line_plane":
                    return x.direction.dot(y.normal) != 0 and point_on_line(p, x) and y.signed_eval(p) == 0
                if c.fn.endswith("_line"):
                    return point_on_line(p, y) and _metric.dot(x - p, y.direction) == 0
                d = x - p
                return y.signed_eval(p) == 0 and all(self.g((d.x, d.y, d.z), self._vec(a.plane[0], v)) == 0 for v in a.plane[1:])
        except GeometryError as e:
            raise TuChoi(e.code, str(e), (c.id,)) from None

    def kiem(self) -> None:
        # Establish a real, coplanar base before any Gram distance divides by its area.
        for k in self.khoi.values():
            try:
                self._plane(k.base)
            except GeometryError as e:
                raise TuChoi(e.code, str(e), (k.call,)) from None
        hong = [c for c in self.calls if not self._dung_khong(c)]
        tu_hong = [c for c in hong if c.id in self.dung]
        if tu_hong:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "bố cục engine vi phạm chính dữ kiện nó đã dùng: "
                         + "; ".join(f"{c.id} {c.quote!r}" for c in tu_hong), tuple(c.id for c in tu_hong))
        if hong:
            raise TuChoi("INCONSISTENT_FACTS", "dữ kiện mâu thuẫn với phần còn lại của đề: "
                         + "; ".join(f"{c.id} {c.quote!r}" for c in hong), tuple(c.id for c in hong))
        self.volume_certificates = {}
        self.ratio_certificates: dict[str, Fraction] = {}
        self.residual_certificates: dict[str, Fraction] = {}
        if self.composite or self.of("ask_volume_ratio", "ask_residual_volume"):
            from app.simulation.geometry.section import Polyhedron, kiem_mat_phang_don
            for k in self.khoi.values():
                if k.kind == "pyramid":
                    labels = [k.apex, *k.base]
                    faces = P.construct_pyramid("solid", k.apex, k.base)["faces"]
                    rule = "gram_base_area_squared_times_height_squared_over_9"
                else:
                    labels = [*k.base, *k.top]
                    faces = P.construct_prism("solid", k.base, k.top, tuple((b, t) for b, t in zip(k.base, k.top)))["faces"]
                    rule = "gram_base_area_squared_times_height_squared"
                try:
                    kiem_mat_phang_don(Polyhedron(tuple(Vec3(*self.pts[p]) for p in labels),
                                                 tuple(tuple(labels.index(p) for p in face) for face in faces)))
                except GeometryError as e:
                    raise TuChoi(e.code, str(e), (k.call,)) from None
                v2 = self._the_tich2_khoi(k)
                if v2 <= 0:
                    raise TuChoi("DEGENERATE_SOLID", f"khối {k.name} có thể tích bằng 0 (suy biến)", (k.call,))
                self.volume_certificates[k.name] = v2
                self.trace.append({"step": "verify_solid", "object": k.name, "rule": rule,
                                   "calls": [k.call], "provenance": "DERIVED", "volume_squared": str(v2),
                                   "dependencies": labels, "base_coplanar": True})
            for c in self.of("ask_volume_ratio"):
                num_s, den_s = c.args.numerator_solid, c.args.denominator_solid
                if num_s == den_s:
                    raise TuChoi("UNSUPPORTED_VOLUME_RATIO", f"{c.id}: tỉ số thể tích cần hai khối phân biệt", (c.id,))
                v2_num, v2_den = self.volume_certificates[num_s], self.volume_certificates[den_s]
                ratio = _sqrt_q(v2_num / v2_den)
                if ratio is None or ratio <= 0:
                    raise TuChoi("UNSUPPORTED_VOLUME_RATIO", f"{c.id}: tỉ số thể tích giữa {num_s} và {den_s} không hữu tỉ dương", (c.id,))
                self.ratio_certificates[c.id] = ratio
                self.trace.append({
                    "step": "certify_volume_ratio", "object": c.id, "rule": "exact_gram_volume_ratio_certificate",
                    "calls": [c.id, self.khoi[num_s].call, self.khoi[den_s].call], "provenance": "DERIVED",
                    "numerator_solid": num_s, "denominator_solid": den_s,
                    "numerator_volume_squared": str(v2_num), "denominator_volume_squared": str(v2_den),
                    "ratio": str(ratio),
                })
            for c in self.of("ask_residual_volume"):
                self._kiem_phan_con_lai(c)
        for c in self.of("ask_length_ratio"):
            u = self._vec(*c.args.numerator_segment)
            v = self._vec(*c.args.denominator_segment)
            d2_num, d2_den = self.g(u, u), self.g(v, v)
            if d2_num <= 0 or d2_den <= 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"{c.id}: đoạn thẳng trong tỉ số độ dài suy biến", (c.id,))
            if self.free_affine_for and not Vec3(*u).cross(Vec3(*v)).is_zero():
                raise TuChoi("MISSING_DIMENSION", f"{c.id}: tỉ số hai đoạn không cùng phương phụ thuộc độ dài và góc chưa cho", (c.id,))
            ratio = _sqrt_q(d2_num / d2_den)
            if ratio is None or ratio <= 0:
                raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{c.id}: tỉ số độ dài không hữu tỉ dương", (c.id,))
            self.length_ratio_certificates[c.id] = (d2_num, d2_den, ratio)
            self.trace.append({
                "step": "certify_length_ratio",
                "object": c.id,
                "rule": "exact_gram_length_ratio_certificate",
                "calls": [c.id],
                "provenance": "DERIVED",
                "numerator_segment": list(c.args.numerator_segment),
                "denominator_segment": list(c.args.denominator_segment),
                "numerator_length_squared": str(d2_num),
                "denominator_length_squared": str(d2_den),
                "collinear_vectors": Vec3(*u).cross(Vec3(*v)).is_zero(),
                "ratio": str(ratio),
            })
        for c in self.of("ask_area_ratio"):
            try:
                with _metric.using(self.metric()):
                    self._plane(c.args.numerator_polygon)
                    self._plane(c.args.denominator_polygon)
            except GeometryError as e:
                raise TuChoi(e.code, str(e), (c.id,)) from None
            poly_num = [Vec3(*self.pts[p]) for p in c.args.numerator_polygon]
            poly_den = [Vec3(*self.pts[p]) for p in c.args.denominator_polygon]
            s2_num = self._dt2_da_giac(poly_num, (c.id,))
            s2_den = self._dt2_da_giac(poly_den, (c.id,))
            c1_num = (poly_num[1] - poly_num[0]).cross(poly_num[2] - poly_num[0])
            c1_den = (poly_den[1] - poly_den[0]).cross(poly_den[2] - poly_den[0])
            if self.free_affine_for and not c1_num.cross(c1_den).is_zero():
                raise TuChoi("MISSING_DIMENSION", f"{c.id}: tỉ số diện tích hai đa giác không nằm trên mặt phẳng song song phụ thuộc góc và cạnh chưa cho", (c.id,))
            ratio = _sqrt_q(s2_num / s2_den)
            if ratio is None or ratio <= 0:
                raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{c.id}: tỉ số diện tích không hữu tỉ dương", (c.id,))
            self.area_ratio_certificates[c.id] = (s2_num, s2_den, ratio)
            self.trace.append({
                "step": "certify_area_ratio",
                "object": c.id,
                "rule": "exact_gram_area_ratio_certificate",
                "calls": [c.id],
                "provenance": "DERIVED",
                "numerator_polygon": list(c.args.numerator_polygon),
                "denominator_polygon": list(c.args.denominator_polygon),
                "numerator_area_squared": str(s2_num),
                "denominator_area_squared": str(s2_den),
                "parallel_carrier_planes": c1_num.cross(c1_den).is_zero(),
                "ratio": str(ratio),
            })
        for c in self.of("curved_solid"):
            from app.simulation.geometry import curved as CV

            a = c.args
            kc = CV.KHOI_CONG[CV.LOAI_TU_NGUON[a.kind]]
            if kc.co_truc:
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: khối neo vào đa diện phải là mặt không có trục", (c.id,))
            if a.circumscribes is not None and a.inscribed_in is not None:
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: một mặt cầu không thể vừa ngoại tiếp vừa nội tiếp cùng lúc", (c.id,))
            if a.circumscribes is not None:
                if a.circumscribes not in self.khoi:
                    raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: khối {a.circumscribes!r} không phải đa diện đã dựng", (c.id,))
                k = self.khoi[a.circumscribes]
                verts = [k.apex, *k.base] if k.kind == "pyramid" else [*k.base, *k.top]
                bon = self._bon_dinh_khoi(k)
                res = self._tam_bon_dinh(*bon)
                if res is None or res[1] <= 0:
                    raise TuChoi("DEGENERATE_SOLID", f"{c.id}: khối {k.name} suy biến, không xác định được mặt ngoại tiếp", (c.id,))
                center, r2 = res
                for v in verts:
                    dv = tuple(self.pts[v][i] - center[i] for i in range(3))
                    if self.g(dv, dv) != r2:
                        raise TuChoi(
                            "NO_CIRCUMSCRIBED_SPHERE",
                            f"{c.id}: các đỉnh của khối {k.name} không cùng cách đều một điểm (|I{v}|² ≠ R²)",
                            (c.id,),
                        )
                if a.center is not None and self.pts.get(a.center) != center:
                    if c.id in self.dung:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: tâm {a.center} lệch chứng chỉ cách đều", (c.id,))
                    raise TuChoi(
                        "INCONSISTENT_FACTS",
                        f"{c.id}: điểm {a.center} đã dựng không trùng tâm ngoại tiếp của {k.name}",
                        (c.id,),
                    )
                self.curved_certificates[c.id] = {
                    "mode": "circumscribes",
                    "host": k.name,
                    "center": center,
                    "r2": r2,
                    "bon": bon,
                    "verts": tuple(verts),
                    "kc": kc,
                }
            elif a.inscribed_in is not None:
                if a.inscribed_in not in self.khoi:
                    raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: khối {a.inscribed_in!r} không phải đa diện đã dựng", (c.id,))
                k = self.khoi[a.inscribed_in]
                cert = self._giai_mat_cau_noi_tiep(c, k)
                center = cert["center"]
                if a.center is not None and self.pts.get(a.center) != center:
                    if c.id in self.dung:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: tâm {a.center} lệch chứng chỉ nội tiếp", (c.id,))
                    raise TuChoi(
                        "INCONSISTENT_FACTS",
                        f"{c.id}: điểm {a.center} đã dựng không trùng tâm nội tiếp của {k.name}",
                        (c.id,),
                    )
                self.curved_certificates[c.id] = cert
            else:
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: mặt cầu thiếu quan hệ ngoại tiếp / nội tiếp", (c.id,))
        for c in self.of("sphere_tangent_plane"):
            a = c.args
            sc = next((s for s in self.of("curved_solid") if s.args.solid == a.solid), None)
            if sc is None or sc.id not in self.curved_certificates:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: mặt cầu {a.solid!r} chưa được dựng để kiểm tiếp xúc", (c.id,))
            cert = self.curved_certificates[sc.id]
            foot, d2, witness_triple = self._chan_tiep_xuc_mat(c, cert["center"], cert["r2"])
            if a.point is not None and self.pts.get(a.point) != foot:
                if c.id in self.dung:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: tiếp điểm {a.point} lệch chân vuông góc", (c.id,))
                raise TuChoi(
                    "INCONSISTENT_FACTS",
                    f"{c.id}: điểm {a.point} không phải tiếp điểm của {a.solid} với mặt phẳng ({''.join(a.plane)})",
                    (c.id,),
                )
            self.tangent_records.append({
                "call": c,
                "sphere_call_id": sc.id,
                "sphere_solid": a.solid,
                "plane": tuple(a.plane),
                "witness_triple": witness_triple,
                "contact_point": a.point,
                "foot": foot,
                "d2": d2,
                "r2": cert["r2"],
            })

    def _bon_dinh_khoi(self, k: _Khoi) -> tuple[str, str, str, str]:
        dinh_ngoai = k.apex if k.kind == "pyramid" else k.top[0]
        for v0, v1, v2 in combinations(k.base, 3):
            u, w = self._vec(v0, v1), self._vec(v0, v2)
            if self.g(u, u) * self.g(w, w) - self.g(u, w) ** 2 != 0:
                return (v0, v1, v2, dinh_ngoai)
        return (k.base[0], k.base[1], k.base[2], dinh_ngoai)

    def _tam_bon_dinh(self, v0: str, v1: str, v2: str, v3: str) -> tuple[V3, Fraction] | None:
        """Exact `Fraction` solver for the unique point equidistant under `self.g` to `(v0, v1, v2, v3)`."""
        u = [self._vec(v0, v1), self._vec(v0, v2), self._vec(v0, v3)]
        aug = [[self.g(u[i], u[j]) for j in range(3)] + [self.g(u[i], u[i]) / 2] for i in range(3)]
        for col in range(3):
            piv = next((r for r in range(col, 3) if aug[r][col] != 0), None)
            if piv is None:
                return None
            aug[col], aug[piv] = aug[piv], aug[col]
            pv = aug[col][col]
            for j in range(col, 4):
                aug[col][j] /= pv
            for r in range(3):
                if r != col and aug[r][col] != 0:
                    fac = aug[r][col]
                    for j in range(col, 4):
                        aug[r][j] -= fac * aug[col][j]
        disp = tuple(sum(aug[j][3] * u[j][i] for j in range(3)) for i in range(3))
        p0 = self.pts[v0]
        return (p0[0] + disp[0], p0[1] + disp[1], p0[2] + disp[2]), self.g(disp, disp)

    def _he_so_euclid(self) -> tuple[Fraction, Fraction, Fraction, Fraction] | None:
        (g00, g01), (_g10, g11) = self.G2
        h2 = self.h2 if self.h2 is not None else Fraction(1)
        s0 = _sqrt_q(g00)
        px = (g01 / s0) if (s0 is not None and s0 > 0) else None
        s1 = _sqrt_q(g11 - px * px) if px is not None else None
        s2 = _sqrt_q(h2)
        if s0 is None or s1 is None or s2 is None or s0 <= 0 or s1 <= 0 or s2 <= 0:
            return None
        return (s0, px, s1, s2)

    def _ginv(self) -> tuple[tuple[Fraction, Fraction, Fraction], ...]:
        (g00, g01), (_g10, g11) = self.G2
        det2 = g00 * g11 - g01 * g01
        h2 = self.h2 if self.h2 is not None else Fraction(1)
        return (
            (g11 / det2, -g01 / det2, Z),
            (-g01 / det2, g00 / det2, Z),
            (Z, Z, Fraction(1) / h2),
        )

    def _dt2_mat_bien(self, face: tuple[str, ...]) -> Fraction:
        u, v = self._vec(face[0], face[1]), self._vec(face[0], face[2])
        i, j = next((i, j) for i, j in combinations(range(3), 2) if u[i] * v[j] != u[j] * v[i])
        proj = sum(
            self.pts[a][i] * self.pts[b][j] - self.pts[a][j] * self.pts[b][i]
            for a, b in zip(face, (*face[1:], face[0]))
        )
        scale = proj / (u[i] * v[j] - u[j] * v[i])
        return (self.g(u, u) * self.g(v, v) - self.g(u, v) ** 2) * scale ** 2 / 4

    def _diem_trong_da_giac(self, pt: V3, face: tuple[str, ...]) -> bool:
        u, v = self._vec(face[0], face[1]), self._vec(face[0], face[2])
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(n[idx] * (pt[idx] - self.pts[face[0]][idx]) for idx in range(3)) != 0:
            return False
        i, j = next((i, j) for i, j in combinations(range(3), 2) if u[i] * v[j] != u[j] * v[i])
        signs: set[bool] = set()
        for idx in range(len(face)):
            a, b = self.pts[face[idx]], self.pts[face[(idx + 1) % len(face)]]
            cr = (b[i] - a[i]) * (pt[j] - a[j]) - (b[j] - a[j]) * (pt[i] - a[i])
            if cr == 0:
                return False
            signs.add(cr > 0)
        return len(signs) == 1

    def _tam_ban_kinh_cau_da_dien(self, sc: LoiGoi, k: _Khoi) -> tuple[V3, Fraction]:
        if sc.id in self.curved_certificates:
            cert = self.curved_certificates[sc.id]
            return cert["center"], cert["r2"]
        if sc.args.circumscribes:
            bon = self._bon_dinh_khoi(k)
            res = self._tam_bon_dinh(*bon)
            if res is None or res[1] <= 0:
                raise TuChoi("DEGENERATE_SOLID", f"{sc.id}: khối {k.name} suy biến", (sc.id,))
            verts = [k.apex, *k.base] if k.kind == "pyramid" else [*k.base, *k.top]
            center, r2 = res
            for v in verts:
                dv = tuple(self.pts[v][i] - center[i] for i in range(3))
                if self.g(dv, dv) != r2:
                    raise TuChoi("NO_CIRCUMSCRIBED_SPHERE", f"{sc.id}: khối {k.name} không có mặt cầu ngoại tiếp", (sc.id,))
            return center, r2
        cert = self._giai_mat_cau_noi_tiep(sc, k)
        return cert["center"], cert["r2"]

    def _giai_mat_cau_noi_tiep(self, c: LoiGoi, k: _Khoi) -> dict[str, Any]:
        """Exact `Fraction` + integer `isqrt` solver for a sphere inscribed in convex polyhedron `k` across ALL faces."""
        if c.id in self.curved_certificates:
            return self.curved_certificates[c.id]
        from app.simulation.geometry import curved as CV

        kc = CV.KHOI_CONG[CV.LOAI_TU_NGUON[c.args.kind]]
        if kc.co_truc:
            raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: khối nội tiếp đa diện phải là mặt không có trục", (c.id,))
        _labels, faces, planes, _edges = self._mat_ngoai_khoi(k)
        ginv = self._ginv()
        face_rows: list[tuple[tuple[str, ...], V3, Fraction, V3, Fraction, Fraction, int]] = []
        for face, (n, d) in zip(faces, planes):
            gn = tuple(sum(ginv[r][col] * n[col] for col in range(3)) for r in range(3))
            q_i = sum(n[r] * gn[r] for r in range(3))
            if q_i <= 0:
                raise TuChoi("DEGENERATE_SOLID", f"{c.id}: mặt biên {''.join(face)} của {k.name} suy biến", (c.id,))
            s_i, d_i = _tach_can_q(q_i, (c.id,))
            face_rows.append((face, n, d, gn, q_i, s_i, d_i))
        disc_set = sorted({row[6] for row in face_rows})
        m_faces = len(face_rows)
        if len(disc_set) == 1:
            d0 = disc_set[0]
            aug = [[row[1][0], row[1][1], row[1][2], row[5], row[2]] for row in face_rows]
            for col in range(4):
                piv = next((r for r in range(col, m_faces) if aug[r][col] != 0), None)
                if piv is None:
                    raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: các mặt biên của {k.name} không xác định mặt cầu nội tiếp", (c.id,))
                aug[col], aug[piv] = aug[piv], aug[col]
                pv = aug[col][col]
                for j in range(col, 5):
                    aug[col][j] /= pv
                for r in range(m_faces):
                    if r != col and aug[r][col] != 0:
                        fac = aug[r][col]
                        for j in range(col, 5):
                            aug[r][j] -= fac * aug[col][j]
            if any(aug[r][4] != 0 for r in range(4, m_faces)):
                raise TuChoi(
                    "NO_INSCRIBED_SPHERE",
                    f"{c.id}: các mặt biên của {k.name} không cùng cách đều một điểm trong",
                    (c.id,),
                )
            center: V3 = (aug[0][4], aug[1][4], aug[2][4])
            u_val = aug[3][4]
            if u_val <= 0:
                raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: bán kính nội tiếp của {k.name} không dương", (c.id,))
            r2 = (u_val * u_val) / d0
            contacts: list[tuple[tuple[str, ...], V3]] = []
            for face, n, d, gn, q_i, _s_i, _d_i in face_rows:
                gap = d - sum(n[j] * center[j] for j in range(3))
                if gap <= 0 or gap * gap != r2 * q_i:
                    raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: tâm không nằm phía trong nghiêm ngặt mọi mặt của {k.name}", (c.id,))
                foot = tuple(center[j] + (gap / q_i) * gn[j] for j in range(3))
                disp = tuple(foot[j] - center[j] for j in range(3))
                if (sum(n[j] * foot[j] for j in range(3)) != d
                        or self.g(disp, self._vec(face[0], face[1])) != 0
                        or self.g(disp, self._vec(face[0], face[2])) != 0
                        or self.g(disp, disp) != r2):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: chân tiếp xúc trên mặt {''.join(face)} lệch trực giao", (c.id,))
                if not self._diem_trong_da_giac(foot, face):
                    raise TuChoi(
                        "NO_INSCRIBED_SPHERE",
                        f"{c.id}: chân tiếp xúc trên mặt {''.join(face)} không thuộc phần trong đa giác mặt",
                        (c.id,),
                    )
                contacts.append((face, foot))
            v2 = self._the_tich2_khoi(k)
            area_sq_list = [self._dt2_mat_bien(face) for face, *_ in face_rows]
            area_rad = [_tach_can_q(s2f, (c.id,)) for s2f in area_sq_list]
            ds_set = {dr[1] for dr in area_rad}
            sig_sum = sum((dr[0] for dr in area_rad), Z)
            if len(ds_set) != 1 or r2 * next(iter(ds_set)) * sig_sum * sig_sum != 9 * v2:
                raise TuChoi(
                    "ENGINE_SELF_CHECK_FAILED",
                    f"{c.id}: đẳng thức thể tích–diện tích toàn phần 9V² = r²(∑S_k)² không khớp trên {k.name}",
                    (c.id,),
                )
            cert = {
                "mode": "inscribed_in",
                "host": k.name,
                "center": center,
                "r2": r2,
                "kc": kc,
                "contacts": contacts,
                "volume_sq": v2,
                "face_areas_sq": [str(x) for x in area_sq_list],
                "volume_surface_identity_verified": True,
            }
            self.curved_certificates[c.id] = cert
            return cert

        primes = _thua_so_nguyen_to_tap(disc_set)
        if len(primes) > 5:
            raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{c.id}: bậc mở rộng căn của các mặt biên vượt ngưỡng chính xác", (c.id,))
        qaug = [
            [
                _qf_norm({1: row[1][0]}),
                _qf_norm({1: row[1][1]}),
                _qf_norm({1: row[1][2]}),
                _qf_norm({row[6]: row[5]}),
                _qf_norm({1: row[2]}),
            ]
            for row in face_rows
        ]
        for col in range(4):
            piv = next((r for r in range(col, m_faces) if qaug[r][col]), None)
            if piv is None:
                raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: các mặt biên của {k.name} không xác định mặt cầu nội tiếp", (c.id,))
            qaug[col], qaug[piv] = qaug[piv], qaug[col]
            inv_pv = _qf_inv(qaug[col][col], primes)
            for j in range(col, 5):
                qaug[col][j] = _qf_mul(qaug[col][j], inv_pv)
            for r in range(m_faces):
                if r != col and qaug[r][col]:
                    fac = qaug[r][col]
                    for j in range(col, 5):
                        qaug[r][j] = _qf_sub(qaug[r][j], _qf_mul(fac, qaug[col][j]))
        if any(qaug[r][4] for r in range(4, m_faces)):
            raise TuChoi(
                "NO_INSCRIBED_SPHERE",
                f"{c.id}: các mặt biên của {k.name} không cùng cách đều một điểm trong",
                (c.id,),
            )
        ic_qf = (qaug[0][4], qaug[1][4], qaug[2][4])
        r_qf = qaug[3][4]
        if _qf_sign(r_qf) <= 0:
            raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: bán kính nội tiếp của {k.name} không dương", (c.id,))
        for face, n, d, gn, q_i, _s_i, _d_i in face_rows:
            gap_qf = _qf_norm({1: d})
            for j in range(3):
                if n[j] != 0:
                    gap_qf = _qf_sub(gap_qf, _qf_scale(ic_qf[j], n[j]))
            if _qf_sign(gap_qf) <= 0:
                raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: tâm không nằm phía trong nghiêm ngặt mọi mặt của {k.name}", (c.id,))
            foot_qf = [
                _qf_add(ic_qf[j], _qf_scale(gap_qf, gn[j] / q_i))
                for j in range(3)
            ]
            u, v = self._vec(face[0], face[1]), self._vec(face[0], face[2])
            pi_i, pi_j = next((i, j) for i, j in combinations(range(3), 2) if u[i] * v[j] != u[j] * v[i])
            edge_signs: set[int] = set()
            for idx in range(len(face)):
                pa, pb = self.pts[face[idx]], self.pts[face[(idx + 1) % len(face)]]
                dx, dy = pb[pi_i] - pa[pi_i], pb[pi_j] - pa[pi_j]
                cr_qf = _qf_sub(
                    _qf_scale(_qf_sub(foot_qf[pi_j], _qf_norm({1: pa[pi_j]})), dx),
                    _qf_scale(_qf_sub(foot_qf[pi_i], _qf_norm({1: pa[pi_i]})), dy),
                )
                sg = _qf_sign(cr_qf)
                if sg == 0:
                    raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: chân tiếp xúc nằm trên biên của mặt {''.join(face)}", (c.id,))
                edge_signs.add(sg)
            if len(edge_signs) != 1:
                raise TuChoi("NO_INSCRIBED_SPHERE", f"{c.id}: chân tiếp xúc nằm ngoài mặt {''.join(face)}", (c.id,))
        if self._he_so_euclid() is None:
            raise TuChoi(
                _metric.ERR_CAN_EUCLID,
                "khung metric của khối đa diện có hệ số vô tỉ — chưa nhúng vào khung Euclid ℚ³ cho khối cong",
                (c.id,),
            )
        raise TuChoi(
            "EXACT_DOMAIN_EXCEEDED",
            f"{c.id}: mặt cầu nội tiếp {k.name} tồn tại nhưng tâm/bán kính chứa căn thức phức ngoài miền ℚ³",
            (c.id,),
        )

    def _chan_tiep_xuc_mat(self, c: LoiGoi, center: V3, r2: Fraction) -> tuple[V3, Fraction, tuple[str, str, str]]:
        plane_pts = c.args.plane
        p0 = p1 = p2 = None
        n = (Z, Z, Z)
        for q0, q1, q2 in combinations(plane_pts, 3):
            u, v = self._vec(q0, q1), self._vec(q0, q2)
            cand = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            if cand != (Z, Z, Z):
                p0, p1, p2, n = q0, q1, q2, cand
                break
        if p0 is None or p1 is None or p2 is None:
            raise TuChoi("COLLINEAR_POINTS", f"{c.id}: các điểm của mặt phẳng ({''.join(plane_pts)}) thẳng hàng", (c.id,))
        d = sum(n[j] * self.pts[p0][j] for j in range(3))
        if any(sum(n[j] * self.pts[x][j] for j in range(3)) != d for x in plane_pts):
            raise TuChoi("NON_COPLANAR_POINTS", f"{c.id}: các điểm của mặt phẳng ({''.join(plane_pts)}) không đồng phẳng", (c.id,))
        ginv = self._ginv()
        gn = tuple(sum(ginv[r][col] * n[col] for col in range(3)) for r in range(3))
        q = sum(n[r] * gn[r] for r in range(3))
        diff = d - sum(n[j] * center[j] for j in range(3))
        d2 = (diff * diff) / q
        if d2 < r2:
            raise TuChoi(
                "PLANE_INTERSECTS_SPHERE_NOT_TANGENT",
                f"{c.id}: mặt phẳng ({''.join(plane_pts)}) cắt mặt cầu theo đường tròn (d² = {d2} < R² = {r2}), không tiếp xúc",
                (c.id,),
            )
        if d2 > r2:
            raise TuChoi(
                "PLANE_DOES_NOT_TOUCH_SPHERE",
                f"{c.id}: mặt phẳng ({''.join(plane_pts)}) không chạm mặt cầu (d² = {d2} > R² = {r2})",
                (c.id,),
            )
        foot = tuple(center[j] + (diff / q) * gn[j] for j in range(3))
        disp = tuple(foot[j] - center[j] for j in range(3))
        if sum(n[j] * foot[j] for j in range(3)) != d or self.g(disp, disp) != r2:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: chân tiếp xúc lệch phương trình mặt hoặc bán kính", (c.id,))
        return foot, d2, (p0, p1, p2)

    def chuan_hoa_euclid(self) -> None:
        """Exact `Fraction` Cholesky isometry `(ℚ³, G) -> (ℚ³, I)` when Euclidean curved primitives execute."""
        hs = self._he_so_euclid()
        if hs is None:
            cids = tuple(c.id for c in self.of("curved_solid"))
            raise TuChoi(
                _metric.ERR_CAN_EUCLID,
                "khung metric của khối đa diện có hệ số vô tỉ — chưa nhúng vào khung Euclid ℚ³ cho khối cong",
                cids,
            )
        s0, px, s1, s2 = hs

        def phi(p: V3) -> V3:
            return (s0 * p[0] + px * p[1], s1 * p[1], s2 * p[2])

        self.pts = {t: phi(p) for t, p in self.pts.items()}
        self.lines = {
            lid: Line3(
                Vec3(*phi((ln.point.x, ln.point.y, ln.point.z))),
                Vec3(*phi((ln.direction.x, ln.direction.y, ln.direction.z))),
            )
            for lid, ln in self.lines.items()
        }
        self.G2 = ((Fraction(1), Z), (Z, Fraction(1)))
        self.h2 = Fraction(1)
        for cid, cert in list(self.curved_certificates.items()):
            ec = phi(cert["center"])
            r2 = cert["r2"]
            if cert["mode"] == "circumscribes":
                if any(sum((ec[i] - self.pts[v][i]) ** 2 for i in range(3)) != r2 for v in cert["verts"]):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{cid}: phép nhúng Euclid không bảo toàn khoảng cách tới các đỉnh", (cid,))
                cert["center"] = ec
            else:
                new_contacts: list[tuple[tuple[str, ...], V3]] = []
                for face, t_pt in cert["contacts"]:
                    et = phi(t_pt)
                    if sum((ec[i] - et[i]) ** 2 for i in range(3)) != r2 or not self._diem_trong_da_giac(et, face):
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{cid}: phép nhúng Euclid không bảo toàn tiếp điểm nội tiếp", (cid,))
                    new_contacts.append((face, et))
                cert["center"] = ec
                cert["contacts"] = new_contacts
        for trec in self.tangent_records:
            sc_cert = self.curved_certificates[trec["sphere_call_id"]]
            ef = phi(trec["foot"])
            if sum((sc_cert["center"][i] - ef[i]) ** 2 for i in range(3)) != trec["r2"]:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{trec['call'].id}: phép nhúng Euclid không bảo toàn tiếp điểm", (trec["call"].id,))
            trec["foot"] = ef

    def _the_tich2_chop(self, k: _Khoi) -> Fraction:
        """Independent of the interpreter's oriented boundary-volume sum: Gram base area × altitude / 3, squared."""
        u, v = self._vec(k.base[0], k.base[1]), self._vec(k.base[0], k.base[2])
        i, j = next((i, j) for i, j in combinations(range(3), 2) if u[i] * v[j] != u[j] * v[i])
        proj = sum(self.pts[a][i] * self.pts[b][j] - self.pts[a][j] * self.pts[b][i]
                   for a, b in zip(k.base, (*k.base[1:], k.base[0])))
        scale = proj / (u[i] * v[j] - u[j] * v[i])
        area2 = (self.g(u, u) * self.g(v, v) - self.g(u, v) ** 2) * scale ** 2 / 4
        return (area2 * self._kc2_mat(k.apex, k.base[:3]) / 9 if k.kind == "pyramid"
                else area2 * self._kc2_mat(k.top[0], k.base[:3]))

    def _the_tich2_khoi(self, k: _Khoi) -> Fraction:
        """Exact Gram-metric volume squared for a pyramid (`S_base² · h² / 9`) or prism (`S_base² · h²`), independent of IR execution."""
        return self._the_tich2_chop(k)

    def _mat_ngoai_khoi(self, k: _Khoi):
        labels = [k.apex, *k.base] if k.kind == "pyramid" else [*k.base, *k.top]
        faces = (P.construct_pyramid("solid", k.apex, k.base)["faces"] if k.kind == "pyramid"
                 else P.construct_prism("solid", k.base, k.top, tuple((b, t) for b, t in zip(k.base, k.top)))["faces"])
        planes: list[tuple[V3, Fraction]] = []
        edges: set[tuple[str, str]] = set()
        for face in faces:
            for i in range(len(face)):
                a_e, b_e = face[i], face[(i + 1) % len(face)]
                if (b_e, a_e) not in edges:
                    edges.add((a_e, b_e))
            u, v = self._vec(face[0], face[1]), self._vec(face[0], face[2])
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            if n == (Z, Z, Z):
                raise TuChoi("DEGENERATE_SOLID", f"khối {k.name} có mặt {''.join(face)} suy biến", (k.call,))
            p0 = self.pts[face[0]]
            d = n[0] * p0[0] + n[1] * p0[1] + n[2] * p0[2]
            if any(n[0] * self.pts[x][0] + n[1] * self.pts[x][1] + n[2] * self.pts[x][2] != d for x in face[3:]):
                raise TuChoi("NON_COPLANAR_POINTS", f"mặt {''.join(face)} của khối {k.name} không đồng phẳng", (k.call,))
            if len(face) >= 4:
                pi_i, pi_j = next((i, j) for i, j in combinations(range(3), 2) if u[i] * v[j] != u[j] * v[i])
                half_signs: set[bool] = set()
                for idx in range(len(face)):
                    ea, eb = face[idx], face[(idx + 1) % len(face)]
                    pa, pb = self.pts[ea], self.pts[eb]
                    for ew in face:
                        if ew in (ea, eb):
                            continue
                        pw = self.pts[ew]
                        cr = (pb[pi_i] - pa[pi_i]) * (pw[pi_j] - pa[pi_j]) - (pb[pi_j] - pa[pi_j]) * (pw[pi_i] - pa[pi_i])
                        if cr == 0:
                            raise TuChoi("DEGENERATE_SOLID", f"khối {k.name} có mặt {''.join(face)} không lồi nghiêm ngặt", (k.call,))
                        half_signs.add(cr > 0)
                if len(half_signs) != 1:
                    raise TuChoi("DEGENERATE_SOLID", f"khối {k.name} có mặt {''.join(face)} không lồi nghiêm ngặt", (k.call,))
            off = [n[0] * self.pts[x][0] + n[1] * self.pts[x][1] + n[2] * self.pts[x][2] - d for x in labels if x not in face]
            if not off or any(val == 0 for val in off) or ({val > 0 for val in off} == {True, False}):
                raise TuChoi("DEGENERATE_SOLID", f"khối {k.name} có mặt không lồi hoặc suy biến", (k.call,))
            if off[0] > 0:
                n, d = (-n[0], -n[1], -n[2]), -d
            planes.append((n, d))
        return labels, faces, planes, tuple(edges)

    def _kiem_phan_con_lai(self, c: LoiGoi) -> None:
        orig = self.khoi[c.args.original_solid]
        subs = [self.khoi[s] for s in c.args.subtracted_solids]
        _, _, orig_planes, _ = self._mat_ngoai_khoi(orig)
        v2_orig = self.volume_certificates[orig.name]
        sub_data = [self._mat_ngoai_khoi(sk) for sk in subs]
        sum_r = Fraction(0)
        for sk, (s_labels, s_faces, _s_planes, _s_edges) in zip(subs, sub_data):
            if sk.name == orig.name:
                raise TuChoi("NON_POSITIVE_RESIDUAL_VOLUME", f"{c.id}: không thể cắt bỏ chính khối gốc {orig.name}", (c.id,))
            for v_lb in s_labels:
                pt = self.pts[v_lb]
                if any(n[0] * pt[0] + n[1] * pt[1] + n[2] * pt[2] - d > 0 for n, d in orig_planes):
                    raise TuChoi("RESIDUAL_CONTAINMENT_UNPROVED",
                                 f"{c.id}: đỉnh {v_lb} của khối {sk.name} nằm ngoài khối gốc {orig.name}", (c.id,))
            if not any(
                all(n[0] * self.pts[v_lb][0] + n[1] * self.pts[v_lb][1] + n[2] * self.pts[v_lb][2] - d == 0 for v_lb in sf)
                for sf in s_faces for n, d in orig_planes
            ):
                raise TuChoi("RESIDUAL_CONTAINMENT_UNPROVED",
                             f"{c.id}: khối cắt bỏ {sk.name} không chung mặt biên với khối gốc {orig.name}", (c.id,))
            r_i = _sqrt_q(self.volume_certificates[sk.name] / v2_orig)
            if r_i is None or r_i <= 0:
                raise TuChoi("RESIDUAL_CONTAINMENT_UNPROVED",
                             f"{c.id}: tỉ lệ thể tích khối cắt bỏ {sk.name} không hữu tỉ dương", (c.id,))
            sum_r += r_i
        for i in range(len(subs)):
            la, _, pa, ea = sub_data[i]
            pts_a = [self.pts[x] for x in la]
            for j in range(i + 1, len(subs)):
                lb, _, pb, eb = sub_data[j]
                pts_b = [self.pts[x] for x in lb]
                sep = (
                    any(all(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - d >= 0 for p in pts_b) for n, d in pa)
                    or any(all(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - d >= 0 for p in pts_a) for n, d in pb)
                )
                if not sep:
                    for u1, u2 in ea:
                        du = self._vec(u1, u2)
                        p0 = self.pts[u1]
                        for v1, v2 in eb:
                            dv = self._vec(v1, v2)
                            n = (du[1] * dv[2] - du[2] * dv[1], du[2] * dv[0] - du[0] * dv[2], du[0] * dv[1] - du[1] * dv[0])
                            if n == (Z, Z, Z):
                                continue
                            d = n[0] * p0[0] + n[1] * p0[1] + n[2] * p0[2]
                            va = [n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - d for p in pts_a]
                            vb = [n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - d for p in pts_b]
                            if (all(x <= 0 for x in va) and all(y >= 0 for y in vb)) or (all(x >= 0 for x in va) and all(y <= 0 for y in vb)):
                                sep = True
                                break
                        if sep:
                            break
                if not sep:
                    raise TuChoi("OVERLAPPING_SUBTRACTED_SOLIDS",
                                 f"{c.id}: hai khối cắt bỏ {subs[i].name} và {subs[j].name} có phần trong giao nhau", (c.id,))
        rem_frac = Fraction(1) - sum_r
        if rem_frac <= 0:
            raise TuChoi("NON_POSITIVE_RESIDUAL_VOLUME",
                         f"{c.id}: tổng thể tích cắt bỏ không nhỏ hơn thể tích khối gốc {orig.name}", (c.id,))
        v2_res = rem_frac * rem_frac * v2_orig
        self.residual_certificates[c.id] = v2_res
        self.trace.append({
            "step": "certify_residual_volume", "object": c.id,
            "rule": "exact_halfspace_containment_and_sat_disjointness_certificate",
            "calls": [c.id, orig.call, *(sk.call for sk in subs)], "provenance": "DERIVED",
            "original_solid": orig.name, "subtracted_solids": [sk.name for sk in subs],
            "containment_verified": True, "shared_boundary_verified": True,
            "disjoint_interiors_verified": True, "positive_residual_verified": True,
            "residual_fraction": str(rem_frac), "residual_volume_squared": str(v2_res),
        })

    def _vec(self, a: str, b: str) -> V3:
        return tuple(self.pts[b][i] - self.pts[a][i] for i in range(3))

    def _kc2_mat(self, p: str, mp: tuple[str, ...]) -> Fraction:
        """Khoảng cách² từ p tới mặt (mp[0], mp[1], mp[2]) theo G: det Gram(u,v,w) / det Gram(u,v)."""
        u, v, w = self._vec(mp[0], mp[1]), self._vec(mp[0], mp[2]), self._vec(mp[0], p)
        M = [[self.g(x, y) for y in (u, v, w)] for x in (u, v, w)]
        d3 = (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
              + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
        return d3 / (M[0][0] * M[1][1] - M[0][1] * M[1][0])

    def _det_gram(self, u: V3, v: V3, w: V3) -> Fraction:
        """det Gram(u, v, w) — zero exactly when the three vectors are linearly dependent (any positive-definite G)."""
        M = [[self.g(x, y) for y in (u, v, w)] for x in (u, v, w)]
        return (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
                + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))

    def _kc2_duong_mat(self, line: tuple[str, ...], mp: tuple[str, ...]) -> Fraction:
        """Distance² between a line and a plane, from the chart Gram metric, independent of the kernel: the line meets the
        plane (⇒ 0, also when it lies in it) unless its direction is in the plane's direction space, then every point of
        the line is as far from the plane as its anchor."""
        u, e1, e2 = self._vec(*line), self._vec(mp[0], mp[1]), self._vec(mp[0], mp[2])
        return Fraction(0) if self._det_gram(u, e1, e2) != 0 else self._kc2_mat(line[0], mp)

    def _kc2_mat_mat(self, mp: tuple[str, ...], mq: tuple[str, ...]) -> Fraction:
        """Distance² between two planes: 0 unless both directions of `mq` lie in the direction space of `mp` (parallel or
        coincident), then the distance of one point of `mq` to `mp`."""
        e1, e2 = self._vec(mp[0], mp[1]), self._vec(mp[0], mp[2])
        f1, f2 = self._vec(mq[0], mq[1]), self._vec(mq[0], mq[2])
        if self._det_gram(f1, e1, e2) != 0 or self._det_gram(f2, e1, e2) != 0:
            return Fraction(0)
        return self._kc2_mat(mq[0], mp)

    def _canh_da_giac_deu(self, v) -> Fraction | None:
        """Exact Gram check: equal sides and equal distance to the vertex centroid ⇒ regular polygon; side² or None."""
        n = len(v)
        canh = {self.d2(v[i], v[(i + 1) % n]) for i in range(n)}
        O = tuple(sum(self.pts[x][i] for x in v) / n for i in range(3))
        r = {self.g(*(tuple(self.pts[x][i] - O[i] for i in range(3)),) * 2) for x in v}
        if len(canh) != 1 or len(r) != 1 or canh == {Z}:
            return None
        # Planar too: a regular tetrahedron's SABC has equal sides and centroid distances but is skew (review 2).
        u, w = self._vec(v[0], v[1]), self._vec(v[0], v[2])
        if self.g(u, u) * self.g(w, w) - self.g(u, w) ** 2 == 0 or any(self._kc2_mat(x, v[:3]) != 0 for x in v[3:]):
            return None
        return next(iter(canh))

    def _la_hinh_chu_nhat(self, v) -> bool:
        if len(v) != 4 or any(p not in self.pts for p in v):
            return False
        u, w = self._vec(v[0], v[1]), self._vec(v[0], v[3])
        return (
            self.g(u, u) > 0
            and self.g(w, w) > 0
            and self.g(u, w) == 0
            and all(self.pts[v[2]][i] - self.pts[v[1]][i] == w[i] for i in range(3))
        )

    def _la_hinh_binh_hanh(self, v: tuple[str, ...] | list[str]) -> bool:
        if len(v) != 4:
            return False
        u, w = self._vec(v[0], v[1]), self._vec(v[0], v[3])
        return (
            self.g(u, u) * self.g(w, w) - self.g(u, w) ** 2 > 0
            and all(self.pts[v[2]][i] - self.pts[v[1]][i] == w[i] for i in range(3))
        )

    def _cap_day_hinh_thang(self, v: tuple[str, ...] | list[str]) -> list[tuple[tuple[Fraction, ...], tuple[Fraction, ...]]]:
        if len(v) != 4:
            return []
        u0, w0 = self._vec(v[0], v[1]), self._vec(v[0], v[2])
        if self.g(u0, u0) * self.g(w0, w0) - self.g(u0, w0) ** 2 <= 0 or self._kc2_mat(v[3], v[:3]) != 0:
            return []
        pairs: list[tuple[tuple[Fraction, ...], tuple[Fraction, ...]]] = []
        for i0, i1, j0, j1 in ((0, 1, 3, 2), (1, 2, 0, 3)):
            b1, b2 = self._vec(v[i0], v[i1]), self._vec(v[j0], v[j1])
            u_tri = self._vec(v[i0], v[j1])
            if (
                self.g(b1, b1) * self.g(u_tri, u_tri) - self.g(b1, u_tri) ** 2 > 0
                and Vec3(*b1).cross(Vec3(*b2)).is_zero()
                and self.g(b1, b2) > 0
            ):
                pairs.append((b1, b2))
        return pairs

    def kiem_khang_dinh_loai_hinh(self) -> None:
        """Certify every premise shape-kind assertion on the constructed Gram coordinates (States 1/2/4/5)."""
        for ob in doc_khang_dinh_loai_hinh(self.text, self.calls):
            if ob.kind == "ambiguous_base":
                raise TuChoi(
                    "AMBIGUOUS_REFERENCE",
                    f"khẳng định loại hình {ob.quote!r} mơ hồ khi có nhiều khối có đáy khác nhau trong bài",
                )
            req_pts = (*ob.vertices, *ob.top, *((ob.apex,) if ob.apex else ()), *ob.at)
            if any(p not in self.pts for p in req_pts):
                raise TuChoi(
                    "UNDERDETERMINED_POINT",
                    f"khẳng định loại hình {ob.quote!r} ({ob.kind}) thiếu toạ độ đỉnh để kiểm chứng",
                )
            v = ob.vertices
            ok = False
            if ob.kind in ("cube", "cuboid", "parallelepiped", "right_parallelepiped", "right_prism", "oblique_prism", "regular_prism"):
                vecs = {self._vec(b, t) for b, t in zip(v, ob.top)} if len(v) == len(ob.top) >= 3 else set()
                if len(vecs) == 1:
                    d = next(iter(vecs))
                    d2_lat = self.g(d, d)
                    u0, w0 = self._vec(v[0], v[1]), self._vec(v[0], v[2])
                    base_nondeg = (
                        self.g(u0, u0) * self.g(w0, w0) - self.g(u0, w0) ** 2 > 0
                        and all(self._kc2_mat(x, v[:3]) == 0 for x in v[3:])
                    )
                    perp = all(self.g(d, self._vec(v[0], x)) == 0 for x in v[1:])
                    if d2_lat > 0 and base_nondeg and self._kc2_mat(ob.top[0], v[:3]) > 0:
                        if ob.kind == "right_prism":
                            ok = perp
                        elif ob.kind == "oblique_prism":
                            ok = not perp
                        elif ob.kind == "regular_prism":
                            ok = perp and self._canh_da_giac_deu(v) is not None
                        elif ob.kind == "parallelepiped":
                            ok = self._la_hinh_binh_hanh(v)
                        elif ob.kind == "right_parallelepiped":
                            ok = perp and self._la_hinh_binh_hanh(v)
                        elif ob.kind == "cuboid":
                            ok = perp and self._la_hinh_chu_nhat(v)
                        elif ob.kind == "cube":
                            s2 = self._canh_da_giac_deu(v)
                            ok = (
                                len(v) == 4
                                and perp
                                and s2 is not None
                                and d2_lat == s2
                                and (ob.side is None or s2 == binh_phuong(ob.side))
                            )
            elif ob.kind == "regular_pyramid":
                s2 = self._canh_da_giac_deu(v)
                ok = (
                    ob.apex is not None
                    and s2 is not None
                    and self._kc2_mat(ob.apex, v[:3]) > 0
                    and len({self.d2(ob.apex, b) for b in v}) == 1
                )
            elif ob.kind == "regular_tetrahedron":
                edges = {self.d2(v[i], v[j]) for i in range(4) for j in range(i + 1, 4)} if len(v) == 4 else set()
                u0, w0 = self._vec(v[0], v[1]), self._vec(v[0], v[2])
                nondeg = self.g(u0, u0) * self.g(w0, w0) - self.g(u0, w0) ** 2 > 0 and self._kc2_mat(v[3], v[:3]) > 0
                s2 = next(iter(edges)) if len(edges) == 1 else Z
                ok = nondeg and s2 > 0 and (ob.side is None or s2 == binh_phuong(ob.side))
            elif ob.kind in ("equilateral_triangle", "square", "regular_hexagon"):
                want_n = {"equilateral_triangle": 3, "square": 4, "regular_hexagon": 6}[ob.kind]
                s2 = self._canh_da_giac_deu(v) if len(v) == want_n else None
                ok = s2 is not None and (ob.side is None or s2 == binh_phuong(ob.side))
            elif ob.kind == "rectangle":
                ok = self._la_hinh_chu_nhat(v)
            elif ob.kind == "parallelogram":
                ok = self._la_hinh_binh_hanh(v)
            elif ob.kind == "trapezoid":
                ok = bool(self._cap_day_hinh_thang(v))
            elif ob.kind == "isosceles_trapezoid":
                ok = bool(self._cap_day_hinh_thang(v)) and self.d2(v[0], v[2]) == self.d2(v[1], v[3])
            elif ob.kind == "rhombus":
                if len(v) == 4:
                    u, w = self._vec(v[0], v[1]), self._vec(v[0], v[3])
                    s2 = self.g(u, u)
                    ok = (
                        s2 > 0
                        and self.g(w, w) == s2
                        and self.g(u, u) * self.g(w, w) - self.g(u, w) ** 2 > 0
                        and all(self.pts[v[2]][i] - self.pts[v[1]][i] == w[i] for i in range(3))
                        and (ob.side is None or s2 == binh_phuong(ob.side))
                    )
            elif ob.kind in ("right_triangle", "isosceles_triangle", "right_isosceles_triangle", "acute_triangle", "obtuse_triangle"):
                if len(v) == 3:
                    u0, w0 = self._vec(v[0], v[1]), self._vec(v[0], v[2])
                    if self.g(u0, u0) * self.g(w0, w0) - self.g(u0, w0) ** 2 > 0 and set(ob.at) <= set(v):
                        cands = ob.at if ob.at else v
                        if ob.kind == "right_triangle":
                            ok = any(
                                self.g(self._vec(vt, x), self._vec(vt, y)) == 0
                                for vt in cands
                                for x, y in ([p for p in v if p != vt],)
                            )
                        elif ob.kind == "isosceles_triangle":
                            ok = any(
                                self.d2(vt, x) == self.d2(vt, y)
                                for vt in cands
                                for x, y in ([p for p in v if p != vt],)
                            )
                        elif ob.kind == "right_isosceles_triangle":
                            ok = any(
                                self.g(self._vec(vt, x), self._vec(vt, y)) == 0 and self.d2(vt, x) == self.d2(vt, y)
                                for vt in cands
                                for x, y in ([p for p in v if p != vt],)
                            )
                        elif ob.kind == "acute_triangle":
                            ok = not ob.at and all(
                                self.g(self._vec(vt, x), self._vec(vt, y)) > 0
                                for vt in v
                                for x, y in ([p for p in v if p != vt],)
                            )
                        else:
                            ok = any(
                                self.g(self._vec(vt, x), self._vec(vt, y)) < 0
                                for vt in cands
                                for x, y in ([p for p in v if p != vt],)
                            )
            elif ob.kind == "right_trapezoid":
                if len(v) == 4 and set(ob.at) <= set(v):
                    u0, w0 = self._vec(v[0], v[1]), self._vec(v[0], v[2])
                    coplanar = (
                        self.g(u0, u0) * self.g(w0, w0) - self.g(u0, w0) ** 2 > 0
                        and self._kc2_mat(v[3], v[:3]) == 0
                    )
                    if coplanar:
                        legs = []
                        for i in range(4):
                            vi, vj, vp, vn = v[i], v[(i + 1) % 4], v[(i - 1) % 4], v[(i + 2) % 4]
                            e_leg, l1, l2 = self._vec(vi, vj), self._vec(vi, vp), self._vec(vj, vn)
                            if (
                                self.g(e_leg, e_leg) > 0
                                and self.g(l1, l1) > 0
                                and self.g(l2, l2) > 0
                                and self.g(e_leg, l1) == 0
                                and self.g(e_leg, l2) == 0
                                and self.g(l1, l2) > 0
                            ):
                                legs.append({vi, vj})
                        if len(ob.at) == 2:
                            ok = set(ob.at) in legs
                        elif len(ob.at) == 1:
                            ok = any(ob.at[0] in leg for leg in legs)
                        else:
                            ok = bool(legs)
            if not ok:
                raise TuChoi(
                    "INCONSISTENT_FACTS",
                    f"khẳng định loại hình {ob.quote!r} ({ob.kind}) mâu thuẫn với toạ độ/kích thước đã dựng",
                )
            self.trace.append({
                "step": "verify_shape_assertion",
                "object": ob.quote,
                "rule": f"exact_gram_{ob.kind}_invariant",
                "provenance": "DERIVED",
                "vertices": list(v),
            })

    def _dung_khong(self, c: LoiGoi) -> bool:
        a = c.args
        if c.fn in ("intersect_line_line", "intersect_line_plane", "orthogonal_projection_line", "translate_point", "point_reflection"):
            return self._construction_relation(c)
        if c.fn == "orthogonal_projection" and c.args.point in self.pts:
            return self._construction_relation(c)
        if c.fn == "segment_length":
            return self.d2(*a.segment) == binh_phuong(a.value)
        if c.fn == "regular_polygon":
            canh = self._canh_da_giac_deu(a.vertices)
            return canh is not None and (a.side is None or canh == binh_phuong(a.side))
        if c.fn == "rectangle":
            return self._la_hinh_chu_nhat(a.vertices)
        if c.fn == "parallelogram":
            return self._la_hinh_binh_hanh(a.vertices)
        if c.fn == "rhombus":
            u, w = self._vec(a.vertices[0], a.vertices[1]), self._vec(a.vertices[0], a.vertices[3])
            return (
                self._la_hinh_binh_hanh(a.vertices)
                and self.g(u, u) == self.g(w, w)
                and (a.side is None or self.g(u, u) == binh_phuong(a.side))
            )
        if c.fn in ("trapezoid", "isosceles_trapezoid"):
            v = a.vertices
            ba, bb = frozenset(a.base_a), frozenset(a.base_b)
            if {ba, bb} == {frozenset((v[0], v[1])), frozenset((v[3], v[2]))}:
                b1, b2, u_tri = self._vec(v[0], v[1]), self._vec(v[3], v[2]), self._vec(v[0], v[2])
            elif {ba, bb} == {frozenset((v[1], v[2])), frozenset((v[0], v[3]))}:
                b1, b2, u_tri = self._vec(v[1], v[2]), self._vec(v[0], v[3]), self._vec(v[1], v[3])
            else:
                return False
            trap_ok = (
                self._kc2_mat(v[3], v[:3]) == 0
                and self.g(b1, b1) * self.g(u_tri, u_tri) - self.g(b1, u_tri) ** 2 > 0
                and Vec3(*b1).cross(Vec3(*b2)).is_zero()
                and self.g(b1, b2) > 0
            )
            return trap_ok and (c.fn == "trapezoid" or self.d2(v[0], v[2]) == self.d2(v[1], v[3]))
        if c.fn == "right_angle":
            u, w = self._vec(a.vertex, a.rays[0]), self._vec(a.vertex, a.rays[1])
            return self.g(u, u) > 0 and self.g(w, w) > 0 and self.g(u, w) == 0
        if c.fn == "perpendicular_line_plane":
            d, mp = self._vec(*a.line), a.plane
            return (
                self.g(d, d) > 0
                and any(
                    self.g(self._vec(mp[0], x), self._vec(mp[0], x)) * self.g(self._vec(mp[0], y), self._vec(mp[0], y))
                    - self.g(self._vec(mp[0], x), self._vec(mp[0], y)) ** 2 > 0
                    for i, x in enumerate(mp[1:], 1)
                    for y in mp[i + 1:]
                )
                and all(self.g(d, self._vec(mp[0], x)) == 0 for x in mp[1:])
            )
        if c.fn == "midpoint":
            p, (x, y) = a.point, a.segment
            return self.pts[x] != self.pts[y] and all(2 * self.pts[p][i] == self.pts[x][i] + self.pts[y][i] for i in range(3))
        if c.fn == "centroid":
            return (
                len(a.polygon) == 3
                and not Vec3(*(self.pts[a.polygon[1]][i] - self.pts[a.polygon[0]][i] for i in range(3))).cross(
                    Vec3(*(self.pts[a.polygon[2]][i] - self.pts[a.polygon[0]][i] for i in range(3)))
                ).is_zero()
                and all(3 * self.pts[a.point][i] == sum(self.pts[v][i] for v in a.polygon) for i in range(3))
            )
        if c.fn == "divide_segment":
            t, (x, y) = Fraction(a.ratio), a.segment
            return self.pts[x] != self.pts[y] and all(self.pts[a.point][i] == (1 - t) * self.pts[x][i] + t * self.pts[y][i] for i in range(3))
        if c.fn == "equal_length":
            return self.d2(*a.segment_a) == self.d2(*a.segment_b)
        if c.fn == "segment_ratio":
            return self.d2(*a.segment_a) == binh_phuong(a.ratio) * self.d2(*a.segment_b)
        if c.fn == "polygon_area":
            try:
                self._plane(a.polygon)
            except GeometryError:
                return False
            return self._dt2_da_giac([Vec3(*self.pts[p]) for p in a.polygon], (c.id,)) == binh_phuong(a.value)
        if c.fn == "solid_volume":
            return self._the_tich2_khoi(self.khoi[a.solid]) == binh_phuong(a.value)
        if c.fn == "perpendicular_lines":
            u, w = self._vec(*a.line1), self._vec(*a.line2)
            return self.g(u, u) > 0 and self.g(w, w) > 0 and self.g(u, w) == 0
        if c.fn in ("altitude", "orthogonal_projection"):
            if c.fn == "altitude":
                k = self.khoi[a.solid]
                dinh, chan, mp = a.apex, a.foot, k.base
            else:
                dinh, chan, mp = a.point, a.image, a.plane
            d = self._vec(chan, dinh)
            return (self._kc2_mat(chan, mp[:3]) == 0 and self._kc2_mat(dinh, mp[:3]) > 0
                    and all(self.g(d, self._vec(mp[0], x)) == 0 for x in mp[1:]))
        if c.fn == "face_perpendicular_base":
            def phap(m):                                     # covector của mặt (tích có hướng trong khung)
                u, v = self._vec(m[0], m[1]), self._vec(m[0], m[2])
                return Vec3(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            n1, n2 = phap(a.face), phap(a.base)
            return not n1.is_zero() and not n2.is_zero() and self.metric().vector(n2).dot(n1) == 0     # hai mặt ⊥ ⇔ n₁ᵀ G⁻¹ n₂ = 0
        if c.fn == "height":
            k = self.khoi[a.solid]
            dinh = k.apex if k.kind == "pyramid" else k.top[0]
            return self._kc2_mat(dinh, k.base[:3]) == binh_phuong(a.value)
        if c.fn in ("pyramid", "regular_pyramid"):
            k = self.khoi[a.apex + "." + "".join(a.base)]
            ok = self._kc2_mat(k.apex, k.base[:3]) > 0
            if c.fn == "regular_pyramid":
                # Regular = REGULAR base + equal lateral edges (⇒ foot at the base centre). Equal lateral edges alone
                # only put the foot at a circumcentre: a non-square rectangle passes that test (review blocker).
                ok = (ok and self._canh_da_giac_deu(k.base) is not None
                      and len({self.d2(k.apex, b) for b in k.base}) == 1)
            return ok
        if c.fn == "prism":
            vec = {self._vec(b, t) for b, t in zip(a.base, a.top)}
            ok = len(vec) == 1 and next(iter(vec))[2] != 0
            if a.right:
                d = next(iter(vec))
                ok = ok and all(self.g(d, self._vec(a.base[0], x)) == 0 for x in a.base[1:])
            return ok
        if c.fn == "line_plane_angle":
            _sin2, cos2, _ = self._goc_tham_so(a.value, a.unit, allow_obtuse=False, calls=(c.id,))
            mp = self._ba_diem(a.plane)
            return self._goc_duong_mat_cos2(tuple(a.line), tuple(mp)) == cos2
        if c.fn == "line_line_angle":
            _sin2, cos2, _ = self._goc_tham_so(a.value, a.unit, allow_obtuse=False, calls=(c.id,))
            return self._goc_hai_duong_cos2(tuple(a.line1), tuple(a.line2)) == cos2
        if c.fn == "vertex_angle":
            _sin2, cos2, cos_sign = self._goc_tham_so(a.value, a.unit, allow_obtuse=True, calls=(c.id,))
            u, w = self._vec(a.vertex, a.rays[0]), self._vec(a.vertex, a.rays[1])
            uu, ww, uw = self.g(u, u), self.g(w, w), self.g(u, w)
            sign_actual = 1 if uw > 0 else (-1 if uw < 0 else 0)
            return uu > 0 and ww > 0 and uw * uw == cos2 * uu * ww and (cos_sign is None or sign_actual == cos_sign)
        if c.fn == "dihedral_angle":
            _sin2, cos2, cos_sign = self._goc_tham_so(a.value, a.unit, allow_obtuse=True, calls=(c.id,))
            X, Y = a.edge
            e, uP, uQ = self._vec(X, Y), self._vec(X, a.point_a), self._vec(X, a.point_b)
            ee = self.g(e, e)
            if ee == 0 or Vec3(*e).cross(Vec3(*uP)).is_zero() or Vec3(*e).cross(Vec3(*uQ)).is_zero():
                return False
            rP = tuple(ee * uP[i] - self.g(uP, e) * e[i] for i in range(3))
            rQ = tuple(ee * uQ[i] - self.g(uQ, e) * e[i] for i in range(3))
            assert self.g(rP, e) == 0 and self.g(rQ, e) == 0
            nPP, nQQ, nPQ = self.g(rP, rP), self.g(rQ, rQ), self.g(rP, rQ)
            if nPP <= 0 or nQQ <= 0:
                return False
            sign_actual = 1 if nPQ > 0 else (-1 if nPQ < 0 else 0)
            ok = nPQ * nPQ == cos2 * nPP * nQQ and (cos_sign is None or sign_actual == cos_sign)
            if ok:
                self.dihedral_certificates.append({
                    "call_id": c.id,
                    "point_a": a.point_a,
                    "edge": list(a.edge),
                    "point_b": a.point_b,
                    "ray_a_chart": [str(x) for x in rP],
                    "ray_b_chart": [str(x) for x in rQ],
                    "orthogonal_to_edge_verified": True,
                    "half_plane_sign": sign_actual,
                    "cos_squared": str(cos2),
                })
            return ok
        if c.fn == "plane_plane_angle":
            _sin2, cos2, _ = self._goc_tham_so(a.value, a.unit, allow_obtuse=False, calls=(c.id,))
            p1, p2 = self._ba_diem(a.plane1), self._ba_diem(a.plane2)
            u1a, u1b = self._vec(p1[0], p1[1]), self._vec(p1[0], p1[2])
            u2a, u2b = self._vec(p2[0], p2[1]), self._vec(p2[0], p2[2])
            n1 = Vec3(*u1a).cross(Vec3(*u1b))
            n2 = Vec3(*u2a).cross(Vec3(*u2b))
            if n1.is_zero() or n2.is_zero():
                return False
            ev = n1.cross(n2)
            if ev.is_zero():
                return cos2 == Fraction(1)
            e = (ev.x, ev.y, ev.z)
            ee = self.g(e, e)
            u1 = u1a if not Vec3(*u1a).cross(ev).is_zero() else u1b
            u2 = u2a if not Vec3(*u2a).cross(ev).is_zero() else u2b
            r1 = tuple(ee * u1[i] - self.g(u1, e) * e[i] for i in range(3))
            r2 = tuple(ee * u2[i] - self.g(u2, e) * e[i] for i in range(3))
            assert self.g(r1, e) == 0 and self.g(r2, e) == 0
            d1, d2, d12 = self.g(r1, r1), self.g(r2, r2), self.g(r1, r2)
            M = self.metric()
            v1, v2 = M.vector(n1), M.vector(n2)
            cov_ok = (v1.dot(n2) ** 2) * (d1 * d2) == (d12 ** 2) * v1.dot(n1) * v2.dot(n2)
            if not cov_ok:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: góc hai mặt theo tia vuông góc giao tuyến lệch công thức pháp tuyến", (c.id,))
            return d1 > 0 and d2 > 0 and d12 * d12 == cos2 * d1 * d2
        return True                                             # ask_* / unsupported: không phải dữ kiện

    # ── IR ──────────────────────────────────────────────────────────────────
    def _emit_tam_ngoai_tiep(
        self,
        prefix: str,
        target_var: str,
        label: str | None,
        bon: tuple[str, str, str, str],
        lenh: list[dict[str, Any]],
        khai: list[dict[str, Any]],
        so_huu: set[str],
    ) -> None:
        v0 = ir_name(bon[0])
        mps: list[str] = []
        for idx, vj_lbl in enumerate(bon[1:], 1):
            vj = ir_name(vj_lbl)
            mid = f"td_cau_{prefix}_{idx}"
            ln = f"dt_cau_{prefix}_{idx}"
            mp = f"mp_cau_{prefix}_{idx}"
            lenh.append({"kind": "construct_point", "target_var": mid, "expr": {"kind": "midpoint", "a": v0, "b": vj}})
            lenh.append(P.construct_line(ln, v0, vj))
            lenh.append({"kind": "assign", "target_var": mp, "expr": {"kind": "plane_perpendicular_to_line", "point": mid, "line": ln}})
            khai += [
                P.memory_declaration(mid, "point3"),
                P.memory_declaration(ln, "line3"),
                P.memory_declaration(mp, "plane3"),
            ]
            so_huu.add(ln)
            mps.append(mp)
        truc = f"truc_cau_{prefix}"
        lenh.append({"kind": "assign", "target_var": truc, "expr": {"kind": "intersect_plane_plane", "plane_a": mps[0], "plane_b": mps[1]}})
        khai.append(P.memory_declaration(truc, "line3"))
        pt_stmt: dict[str, Any] = {
            "kind": "construct_point",
            "target_var": target_var,
            "expr": {"kind": "intersect_line_plane", "line": truc, "plane": mps[2]},
        }
        if label is not None:
            pt_stmt["label"] = label
        lenh.append(pt_stmt)
        khai.append(P.memory_declaration(target_var, "point3"))

    def _kiem_nhi_dien_khong_tu(self, c: LoiGoi) -> None:
        """Fail closed when a bracketed dihedral `[pa, e1e2, pb]` is obtuse (> 90°, N_AB < 0) or underdetermined."""
        for q in c.quotes:
            for mb in _DIHEDRAL_BRACKET_RE.finditer(chuan_hoa(q)):
                pa = mb.group("pa")
                pb = mb.group("pb")
                edge_pts = re.findall(_P1, mb.group("edge"))
                if len(edge_pts) != 2:
                    continue
                e0, e1 = edge_pts[0], edge_pts[1]
                if any(p not in self.pts for p in (pa, e0, e1, pb)):
                    raise TuChoi(
                        "UNSUPPORTED_CAPABILITY",
                        f"{c.id}: góc nhị diện [{pa}, {e0}{e1}, {pb}] thiếu đỉnh đã dựng trên hình",
                        (c.id,),
                    )
                ev = self._vec(e0, e1)
                u_a = self._vec(e0, pa)
                u_b = self._vec(e0, pb)
                gee = self.g(ev, ev)
                gua = self.g(u_a, u_a)
                gub = self.g(u_b, u_b)
                gea = self.g(u_a, ev)
                geb = self.g(u_b, ev)
                gab = self.g(u_a, u_b)
                d_a = gee * gua - gea * gea
                d_b = gee * gub - geb * geb
                n_ab = gee * gab - gea * geb
                if gee <= 0 or d_a <= 0 or d_b <= 0 or n_ab < 0:
                    raise TuChoi(
                        "UNSUPPORTED_CAPABILITY",
                        f"{c.id}: góc nhị diện [{pa}, {e0}{e1}, {pb}] thuộc (90°, 180°], không được đồng nhất với góc nhọn giữa hai mặt phẳng",
                        (c.id,),
                    )

    def bien_dich(self, *, skip_scalar_answers: bool = False) -> tuple[dict[str, Any], dict[str, str]]:
        self.emitted_lines: set[str] = set()
        so_huu: set[str] = set()                 # operand lines / planes this compiler names itself (`gop_doi_tuong_trung`)
        khai: list[dict[str, Any]] = []
        lenh: list[dict[str, Any]] = []
        khoi_diem: list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]] = []
        for s in self.trace:
            if s["step"] != "place_point":
                continue
            t = s["object"]
            lenh, khai = [], []          # one block per point: its statements + declarations (moved as a unit)
            khoi_diem.append((ir_name(t), lenh, khai))
            if t in self.constructions:
                c = self.constructions[t]
                a = c.args
                prefix = "derived_" + ir_name(t)
                def line(suffix, labels):
                    name = prefix + suffix
                    lenh.append(P.construct_line(name, *map(ir_name, labels)))
                    khai.append(P.memory_declaration(name, "line3"))
                    so_huu.add(name)
                    return name
                def plane(labels):
                    name = prefix + "_plane"
                    lenh.append({"kind": "construct_plane", "target_var": name, "through": list(map(ir_name, labels[:3]))})
                    khai.append(P.memory_declaration(name, "plane3"))
                    so_huu.add(name)
                    return name
                if c.fn == "intersect_line_line":
                    expr = {"kind": c.fn, "line_a": line("_line1", a.line1), "line_b": line("_line2", a.line2)}
                elif c.fn == "intersect_line_plane":
                    expr = {"kind": c.fn, "line": line("_line", a.line), "plane": plane(a.plane)}
                elif c.fn == "translate_point":               # IR's own expression: vector_from_points, then translate
                    vec = prefix + "_vec"
                    lenh.append({"kind": "assign", "target_var": vec, "expr": {
                        "kind": "vector_from_points", "from_point": ir_name(a.vector[0]), "to_point": ir_name(a.vector[1])}})
                    khai.append(P.memory_declaration(vec, "vector3"))
                    expr = {"kind": "translate", "point": ir_name(a.point), "vector": vec}
                elif c.fn == "point_reflection":
                    vec = prefix + "_vec"
                    lenh.append({"kind": "assign", "target_var": vec, "expr": {
                        "kind": "vector_from_points", "from_point": ir_name(a.point), "to_point": ir_name(a.center)}})
                    khai.append(P.memory_declaration(vec, "vector3"))
                    expr = {"kind": "translate", "point": ir_name(a.center), "vector": vec}
                else:
                    if c.fn.endswith('_line') and a.line_ref:
                        producer = next(c for c in self.calls if c.id==a.line_ref)
                        target = self._emit_intersection(producer,khai,lenh)
                    else:
                        target = line("_line", a.line) if c.fn.endswith("_line") else plane(a.plane)
                    expr = {"kind": "project_onto", "point": ir_name(a.point), "target": target}
                lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t, "expr": expr})
                khai.append(P.memory_declaration(ir_name(t), "point3"))
            elif t in self.midpoints:
                a, b = self.midpoints[t]
                lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t,
                             "expr": {"kind": "midpoint", "a": ir_name(a), "b": ir_name(b)}})
                khai.append(P.memory_declaration(ir_name(t), "point3"))
            elif t in self.divisions:                        # the IR's own expression, exact ratio
                a, b, r = self.divisions[t]
                lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t,
                             "expr": {"kind": "divide_segment", "a": ir_name(a), "b": ir_name(b), "ratio": str(r)}})
                khai.append(P.memory_declaration(ir_name(t), "point3"))
            elif t in self.centroids:                        # trọng tâm = chia đoạn từ đỉnh tới trung điểm cạnh đối, 2/3
                a, b, c3 = self.centroids[t]
                m = ir_name(t) + "_mid_" + ir_name(b) + ir_name(c3)
                lenh.append({"kind": "construct_point", "target_var": m,
                             "expr": {"kind": "midpoint", "a": ir_name(b), "b": ir_name(c3)}})
                lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t,
                             "expr": {"kind": "divide_segment", "a": ir_name(a), "b": m, "ratio": "2/3"}})
                khai += [P.memory_declaration(m, "point3"), P.memory_declaration(ir_name(t), "point3")]
            elif t in self.circumcenters:
                self._emit_tam_ngoai_tiep(ir_name(t), ir_name(t), t, self.circumcenters[t], lenh, khai, so_huu)
            elif t in self.incenters:
                lenh.append(P.declare_point(ir_name(t), self.pts[t], t))
                khai.append(P.memory_declaration(ir_name(t), "point3", provenance="LAYOUT_DERIVED"))
            elif t in self.tangent_contacts:
                _tc_call, sc_id, witness_pts = self.tangent_contacts[t]
                sc_call = next((s for s in self.of("curved_solid") if s.id == sc_id), None)
                if sc_call is not None and sc_call.args.center:
                    mp_t = f"derived_{ir_name(t)}_plane"
                    lenh.append({"kind": "construct_plane", "target_var": mp_t, "through": list(map(ir_name, witness_pts))})
                    khai.append(P.memory_declaration(mp_t, "plane3"))
                    so_huu.add(mp_t)
                    lenh.append({
                        "kind": "construct_point",
                        "target_var": ir_name(t),
                        "label": t,
                        "expr": {"kind": "project_onto", "point": ir_name(sc_call.args.center), "target": mp_t},
                    })
                    khai.append(P.memory_declaration(ir_name(t), "point3"))
                else:
                    lenh.append(P.declare_point(ir_name(t), self.pts[t], t))
                    khai.append(P.memory_declaration(ir_name(t), "point3", provenance="LAYOUT_DERIVED"))
            elif t == self.tam and self.root is not None and len(self.root.base) >= 3:
                base = self.root.base
                n = len(base)
                if n == 3 and all(
                    3 * self.pts[t][i] == sum(self.pts[v][i] for v in base)
                    for i in range(3)
                ):
                    a, b, c3 = base
                    m = ir_name(t) + "_mid_" + ir_name(b) + ir_name(c3)
                    lenh.append({"kind": "construct_point", "target_var": m,
                                 "expr": {"kind": "midpoint", "a": ir_name(b), "b": ir_name(c3)}})
                    lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t,
                                 "expr": {"kind": "divide_segment", "a": ir_name(a), "b": m, "ratio": "2/3"}})
                    khai += [P.memory_declaration(m, "point3"), P.memory_declaration(ir_name(t), "point3")]
                elif n % 2 == 0 and all(
                    2 * self.pts[t][i] == self.pts[base[0]][i] + self.pts[base[n // 2]][i]
                    for i in range(3)
                ):
                    lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t,
                                 "expr": {"kind": "midpoint", "a": ir_name(base[0]), "b": ir_name(base[n // 2])}})
                    khai.append(P.memory_declaration(ir_name(t), "point3"))
                else:
                    v0, v1, v2 = base[0], base[1], base[2]
                    mps: list[str] = []
                    for idx, vj_lbl in enumerate((v1, v2), 1):
                        mid = f"td_tam_{ir_name(t)}_{idx}"
                        ln = f"dt_tam_{ir_name(t)}_{idx}"
                        mp = f"mp_tam_{ir_name(t)}_{idx}"
                        lenh.append({"kind": "construct_point", "target_var": mid,
                                     "expr": {"kind": "midpoint", "a": ir_name(v0), "b": ir_name(vj_lbl)}})
                        lenh.append(P.construct_line(ln, ir_name(v0), ir_name(vj_lbl)))
                        lenh.append({"kind": "assign", "target_var": mp,
                                     "expr": {"kind": "plane_perpendicular_to_line", "point": mid, "line": ln}})
                        khai += [
                            P.memory_declaration(mid, "point3"),
                            P.memory_declaration(ln, "line3"),
                            P.memory_declaration(mp, "plane3"),
                        ]
                        so_huu.add(ln)
                        mps.append(mp)
                    truc = f"truc_tam_{ir_name(t)}"
                    mp_day = f"mp_day_tam_{ir_name(t)}"
                    lenh.append({"kind": "assign", "target_var": truc,
                                 "expr": {"kind": "intersect_plane_plane", "plane_a": mps[0], "plane_b": mps[1]}})
                    lenh.append({"kind": "construct_plane", "target_var": mp_day,
                                 "through": list(map(ir_name, (v0, v1, v2)))})
                    lenh.append({"kind": "construct_point", "target_var": ir_name(t), "label": t,
                                 "expr": {"kind": "intersect_line_plane", "line": truc, "plane": mp_day}})
                    khai += [
                        P.memory_declaration(truc, "line3"),
                        P.memory_declaration(mp_day, "plane3"),
                        P.memory_declaration(ir_name(t), "point3"),
                    ]
                    so_huu.add(mp_day)
            else:
                lenh.append(P.declare_point(ir_name(t), self.pts[t], t))
                khai.append(P.memory_declaration(ir_name(t), "point3", provenance="LAYOUT_DERIVED"))
        # Learner order (run `pedagogical-construction-sequencing`): the points a solid needs, then the solid, then the
        # auxiliary points — a topological split of the same statements, values unchanged.
        # The height foot of a pyramid belongs to the solid's formation (base → height → lateral edges): ask the formation
        # authority itself which points it would accept as the foot, with the same declared topology it receives.
        from app.simulation.semantic_program.formation import _chan_ung_vien
        tat_ca, to_po = [st for _, l, _ in khoi_diem for st in l], hop_dong_to_po_da_khai(self.calls)
        khai_cua = {t: k for t, _, k in khoi_diem}
        lenh, khai = [], []
        sau = [(t, l) for t, l, _ in khoi_diem]
        point_order = {t: i for i, (t, _, _) in enumerate(khoi_diem)}
        # Original solid first; each later solid consumes only its own transitive point prerequisites.
        solid_order = sorted(self.khoi.values(), key=lambda k: (
            max(point_order[ir_name(x)] for x in (*k.base, *k.top, *([k.apex] if k.apex else []))), k.name))
        for k in solid_order:
            dinh = {ir_name(x) for x in (*k.base, *k.top, *([k.apex] if k.apex else []))}
            if k.apex:
                dinh |= set(_chan_ung_vien(tat_ca, to_po, ir_name(k.apex), tuple(map(ir_name, k.base))))
            truoc, sau = thu_tu_su_pham(sau, dinh)
            lenh += [st for _, l in truoc for st in l]
            khai += [d for t, _ in truoc for d in khai_cua[t]]
            ten = "khoi_" + ir_name(k.name.replace(".", "_"))
            st = (P.construct_pyramid(ten, ir_name(k.apex), tuple(map(ir_name, k.base)), k.name) if k.kind == "pyramid"
                  else {**P.construct_prism(ten, tuple(map(ir_name, k.base)), tuple(map(ir_name, k.top)),
                                            tuple((ir_name(b), ir_name(t)) for b, t in zip(k.base, k.top))), "label": k.name})
            lenh.append(st)
            khai.append(P.memory_declaration(ten, "solid"))
            self.trace.append({"step": "construct_solid", "object": k.name, "rule": k.kind, "calls": [k.call],
                               "provenance": "DERIVED"})
        lenh += [st for _, l in sau for st in l]
        khai += [d for t, _ in sau for d in khai_cua[t]]
        # A stated line ⊥ base that PLACED its off-base end («hình chiếu vuông góc của A′ lên (ABC) là H» puts A′ over H)
        # and is no edge of any solid is a GIVEN the learner must see: draw it as a segment, so the exact right-angle
        # witness (`certificates.attach_scene_perpendicular_certificates`) has an object to sit on. A forward projection (H := foot
        # of S) already carries its witness on the point H; a stated edge (SA ⊥ đáy) carries it on the edge.
        canh = {frozenset(e) for k in self.khoi.values() for e in (
            [(k.base[i - 1], k.base[i]) for i in range(len(k.base))]
            + [(k.top[i - 1], k.top[i]) for i in range(len(k.top))]
            + list(zip(k.base, k.top)) + [(k.apex, b) for b in k.base if k.apex])}
        dat_boi = {(s["object"], s.get("rule")) for s in self.trace if s.get("step") == "place_point"}
        for c, (a, b), _mp, luat, _chan in self._rang_buoc_vuong():
            if a not in self.pts or b not in self.pts or self.pts[a] == self.pts[b] or frozenset((a, b)) in canh:
                continue
            if not any((dinh, luat + chan) in dat_boi for dinh, chan in ((a, b), (b, a))):
                continue
            canh.add(frozenset((a, b)))
            ten = f"doan_gt_{ir_name(c.id)}"
            lenh.append({"kind": "construct_segment", "target_var": ten, "endpoint_a": ir_name(a), "endpoint_b": ir_name(b)})
            khai.append(P.memory_declaration(ten, "segment3"))
        td = self._bien_dich_mat_cat(khai, lenh)
        khoi_cong_ir: dict[str, tuple[str, Any, Fraction, V3, str, tuple[str, V3] | None]] = {}
        da_dat = set(self.text_labels) | set(self.pts)

        def ten_tam() -> str:
            """A centre the source leaves unnamed is still named on the figure — "I", never the word "điểm"."""
            ten = next(t for t in ("I", "J", "K", *(f"I{i}" for i in range(1, 50))) if t not in da_dat)
            da_dat.add(ten)
            return ten
        for c in self.of("curved_solid"):
            a = c.args
            cert = self.curved_certificates[c.id]
            center_xyz, r2, kc = cert["center"], cert["r2"], cert["kc"]
            solid_var = f"khoi_cong_{ir_name(c.id)}"
            if cert["mode"] == "circumscribes":
                bon = cert["bon"]
                if a.center:
                    tam_var = ir_name(a.center)
                else:
                    tam_var = f"tam_cau_{ir_name(c.id)}"
                    self._emit_tam_ngoai_tiep(ir_name(c.id), tam_var, ten_tam(), bon, lenh, khai, so_huu)
                rim_var = ir_name(bon[0])
                tx_info: tuple[str, V3] | None = None
                deps_cong = list(bon)
                rule_cong = "circumscribed_solid"
                if a.solid == "()" or a.solid.startswith(("(out:", "(in:")) or "." in a.solid:
                    nhan_cong = f"{kc.ten_mat_cong.capitalize()} ngoại tiếp {a.circumscribes}"
                else:
                    nhan_cong = f"{kc.ten_mat_cong.capitalize()} {a.solid}" + (
                        f" tâm {a.center}" if a.center and a.solid != a.center else ""
                    )
            else:
                face0, foot0 = cert["contacts"][0]
                if a.center:
                    tam_var = ir_name(a.center)
                else:
                    tam_var = f"tam_cau_{ir_name(c.id)}"
                    lenh.append(P.declare_point(tam_var, center_xyz, ten_tam()))
                    khai.append(P.memory_declaration(tam_var, "point3", provenance="LAYOUT_DERIVED"))
                mp_tx = f"mp_tx_{ir_name(c.id)}"
                tx_var = f"tx_cau_{ir_name(c.id)}"
                lenh.append({"kind": "construct_plane", "target_var": mp_tx, "through": list(map(ir_name, face0[:3]))})
                khai.append(P.memory_declaration(mp_tx, "plane3"))
                so_huu.add(mp_tx)
                lenh.append({
                    "kind": "construct_point",
                    "target_var": tx_var,
                    "expr": {"kind": "project_onto", "point": tam_var, "target": mp_tx},
                })
                khai.append(P.memory_declaration(tx_var, "point3"))
                rim_var = tx_var
                tx_info = (tx_var, foot0)
                k_in = self.khoi[a.inscribed_in]
                deps_cong = [k_in.apex, *k_in.base] if k_in.kind == "pyramid" else [*k_in.base, *k_in.top]
                rule_cong = "inscribed_solid"
                if a.solid == "()" or a.solid.startswith(("(out:", "(in:")) or "." in a.solid:
                    nhan_cong = f"{kc.ten_mat_cong.capitalize()} nội tiếp {a.inscribed_in}"
                else:
                    nhan_cong = f"{kc.ten_mat_cong.capitalize()} {a.solid}" + (
                        f" tâm {a.center}" if a.center and a.solid != a.center else ""
                    )
            lenh.append({
                "kind": "construct_curved_solid",
                "target_var": solid_var,
                "curved_kind": kc.kind,
                "anchor": tam_var,
                "apex_or_top": None,
                "rim_point": rim_var,
                "radius": None,
                "height": None,
                "label": nhan_cong,
            })
            khai.append(P.memory_declaration(solid_var, "curved_solid"))
            self.trace.append({
                "step": "construct_solid",
                "object": a.solid,
                "rule": rule_cong,
                "calls": [c.id],
                "dependencies": deps_cong,
                "provenance": "DERIVED",
            })
            khoi_cong_ir[a.solid] = (solid_var, kc, r2, center_xyz, tam_var, tx_info)
        self.khoi_cong_ir = khoi_cong_ir
        hoi: dict[str, str] = {}
        for c in self.of(*BAC_DAI_LUONG):
            kq, a = f"kq_{c.id}", c.args
            if skip_scalar_answers:
                if c.fn == "ask_distance_point_plane":
                    mp = f"mp_{c.id}"
                    lenh.append(self._mat_hoi(c, "plane", mp, a.plane))
                    khai.append(P.memory_declaration(mp, "plane3"))
                elif c.fn == "ask_angle_line_plane":
                    dt, mp = f"dt_{c.id}", f"mp_{c.id}"
                    lenh.append(P.construct_line(dt, ir_name(a.line[0]), ir_name(a.line[1])))
                    lenh.append(self._mat_hoi(c, "plane", mp, a.plane))
                    khai += [P.memory_declaration(dt, "line3"), P.memory_declaration(mp, "plane3")]
                elif c.fn in ("ask_angle_plane_plane", "ask_distance_planes"):
                    if c.fn == "ask_angle_plane_plane":
                        self._kiem_nhi_dien_khong_tu(c)
                    m1, m2 = f"mp1_{c.id}", f"mp2_{c.id}"
                    for m, key, mp in ((m1, "plane1", a.plane1), (m2, "plane2", a.plane2)):
                        lenh.append(self._mat_hoi(c, key, m, mp))
                        khai.append(P.memory_declaration(m, "plane3"))
                elif c.fn == "ask_distance_line_plane":
                    dt, mp = f"dt_{c.id}", f"mp_{c.id}"
                    lenh.append(P.construct_line(dt, ir_name(a.line[0]), ir_name(a.line[1])))
                    lenh.append(self._mat_hoi(c, "plane", mp, a.plane))
                    khai += [P.memory_declaration(dt, "line3"), P.memory_declaration(mp, "plane3")]
                elif c.fn in ("ask_distance_lines", "ask_angle_lines"):
                    d1, d2 = f"dt1_{c.id}", f"dt2_{c.id}"
                    for d, ln in ((d1, a.line1), (d2, a.line2)):
                        lenh.append(P.construct_line(d, ir_name(ln[0]), ir_name(ln[1])))
                        khai.append(P.memory_declaration(d, "line3"))
                elif c.fn == "ask_area":
                    dg = f"dg_{c.id}"
                    lenh.append(P.construct_polygon(dg, tuple(map(ir_name, a.polygon))))
                    khai.append(P.memory_declaration(dg, "polygon3"))
                self.trace.append({"step": "construct_goal_target", "object": c.fn, "rule": c.fn, "calls": [c.id], "provenance": "DERIVED"})
                continue
            if c.fn == "ask_volume":
                lenh.append(P.measure_quantity(kq, "volume", "khoi_" + ir_name(a.solid.replace(".", "_"))))
            elif c.fn == "ask_length":
                lenh.append(P.measure_quantity(kq, "distance", ir_name(a.segment[0]), ir_name(a.segment[1])))
            elif c.fn == "ask_distance_point_plane":
                mp = f"mp_{c.id}"
                lenh.append(self._mat_hoi(c, "plane", mp, a.plane))
                khai.append(P.memory_declaration(mp, "plane3"))
                lenh.append(P.measure_quantity(kq, "distance", ir_name(a.point), mp))
            elif c.fn == "ask_angle_line_plane":
                dt, mp = f"dt_{c.id}", f"mp_{c.id}"
                lenh.append(P.construct_line(dt, ir_name(a.line[0]), ir_name(a.line[1])))
                lenh.append(self._mat_hoi(c, "plane", mp, a.plane))
                khai += [P.memory_declaration(dt, "line3"), P.memory_declaration(mp, "plane3")]
                lenh.append(P.measure_quantity(kq, "angle_cos_sq", dt, mp))
            elif c.fn in ("ask_angle_plane_plane", "ask_distance_planes"):
                if c.fn == "ask_angle_plane_plane":
                    self._kiem_nhi_dien_khong_tu(c)
                m1, m2 = f"mp1_{c.id}", f"mp2_{c.id}"
                for m, key, mp in ((m1, "plane1", a.plane1), (m2, "plane2", a.plane2)):
                    lenh.append(self._mat_hoi(c, key, m, mp))
                    khai.append(P.memory_declaration(m, "plane3"))
                lenh.append(P.measure_quantity(kq, "angle_cos_sq" if c.fn == "ask_angle_plane_plane" else "distance", m1, m2))
            elif c.fn == "ask_distance_line_plane":
                dt, mp = f"dt_{c.id}", f"mp_{c.id}"
                lenh.append(P.construct_line(dt, ir_name(a.line[0]), ir_name(a.line[1])))
                lenh.append(self._mat_hoi(c, "plane", mp, a.plane))
                khai += [P.memory_declaration(dt, "line3"), P.memory_declaration(mp, "plane3")]
                lenh.append(P.measure_quantity(kq, "distance", dt, mp))
            elif c.fn in ("ask_distance_lines", "ask_angle_lines"):
                d1, d2 = f"dt1_{c.id}", f"dt2_{c.id}"
                for d, ln in ((d1, a.line1), (d2, a.line2)):
                    lenh.append(P.construct_line(d, ir_name(ln[0]), ir_name(ln[1])))
                    khai.append(P.memory_declaration(d, "line3"))
                lenh.append(P.measure_quantity(kq, "distance" if c.fn == "ask_distance_lines" else "angle_cos_sq", d1, d2))
            elif c.fn == "ask_section_area":
                lenh.append(P.measure_quantity(kq, "area", td[self._khoa_mat_cat(c)]))
            elif c.fn == "ask_volume_ratio":
                v_num, v_den = f"v_tu_{c.id}", f"v_mau_{c.id}"
                s_num = "khoi_" + ir_name(a.numerator_solid.replace(".", "_"))
                s_den = "khoi_" + ir_name(a.denominator_solid.replace(".", "_"))
                lenh.append({**P.measure_quantity(v_num, "volume", s_num), "label": f"Thể tích khối {a.numerator_solid}"})
                lenh.append({**P.measure_quantity(v_den, "volume", s_den), "label": f"Thể tích khối {a.denominator_solid}"})
                khai += [P.memory_declaration(v_num, P.KIEU_DAI_LUONG), P.memory_declaration(v_den, P.KIEU_DAI_LUONG)]
                ratio = self.ratio_certificates[c.id]
                p_num, q_den = ratio.numerator, ratio.denominator
                cross = {"kind": "arith", "op": "-", "left": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": q_den}, "right": {"kind": "var", "name": v_num}}, "right": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": p_num}, "right": {"kind": "var", "name": v_den}}}
                expr = {"kind": "arith", "op": "+", "left": cross, "right": {"kind": "literal", "value": str(ratio)}}
                lenh.append({"kind": "assign", "target_var": kq, "expr": expr, "label": f"Tỉ số thể tích V({a.numerator_solid}) / V({a.denominator_solid})"})
            elif c.fn == "ask_residual_volume":
                v_orig = f"v_goc_{c.id}"
                s_orig = "khoi_" + ir_name(a.original_solid.replace(".", "_"))
                lenh.append({**P.measure_quantity(v_orig, "volume", s_orig), "label": f"Thể tích khối gốc {a.original_solid}"})
                khai.append(P.memory_declaration(v_orig, P.KIEU_DAI_LUONG))
                expr: dict[str, Any] = {"kind": "var", "name": v_orig}
                for idx, sub_s in enumerate(a.subtracted_solids, 1):
                    v_sub = f"v_cat_{c.id}_{idx}"
                    s_sub = "khoi_" + ir_name(sub_s.replace(".", "_"))
                    lenh.append({**P.measure_quantity(v_sub, "volume", s_sub), "label": f"Thể tích khối cắt bỏ {sub_s}"})
                    khai.append(P.memory_declaration(v_sub, P.KIEU_DAI_LUONG))
                    expr = {"kind": "arith", "op": "-", "left": expr, "right": {"kind": "var", "name": v_sub}}
                lenh.append({"kind": "assign", "target_var": kq, "expr": expr, "label": f"Thể tích phần còn lại của {a.original_solid}"})
            elif c.fn in _HOI_CONG:
                q_cong, _bac_cong = _HOI_CONG[c.fn]
                cong_ir = khoi_cong_ir.get(a.solid)
                if cong_ir is None:
                    raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {a.solid!r} chưa được dựng bằng lời gọi nào", (c.id,))
                solid_var, kc_cong, _r2_cong, _ec_cong, _tv_cong, _tx_cong = cong_ir
                if q_cong == "lateral_area" and not kc_cong.co_truc:
                    raise TuChoi("CURVED_MEASURE_UNDEFINED", f"{c.id}: {kc_cong.ten_mat_cong} không có diện tích xung quanh", (c.id,))
                iq = "lateral_area" if (q_cong == "area" and not kc_cong.co_truc) else q_cong
                lenh.append(P.measure_quantity(kq, iq, solid_var))
            elif c.fn == "ask_area":
                dg = f"dg_{c.id}"
                lenh.append(P.construct_polygon(dg, tuple(map(ir_name, a.polygon))))
                khai.append(P.memory_declaration(dg, "polygon3"))
                lenh.append(P.measure_quantity(kq, "area", dg))
            elif c.fn == "ask_length_ratio":
                l_num, l_den = f"l_tu_{c.id}", f"l_mau_{c.id}"
                lenh.append({**P.measure_quantity(l_num, "distance", ir_name(a.numerator_segment[0]), ir_name(a.numerator_segment[1])), "label": f"Độ dài {''.join(a.numerator_segment)}"})
                lenh.append({**P.measure_quantity(l_den, "distance", ir_name(a.denominator_segment[0]), ir_name(a.denominator_segment[1])), "label": f"Độ dài {''.join(a.denominator_segment)}"})
                khai += [P.memory_declaration(l_num, P.KIEU_DAI_LUONG), P.memory_declaration(l_den, P.KIEU_DAI_LUONG)]
                _d2n, _d2d, ratio = self.length_ratio_certificates[c.id]
                p_num, q_den = ratio.numerator, ratio.denominator
                cross = {
                    "kind": "arith",
                    "op": "-",
                    "left": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": q_den}, "right": {"kind": "var", "name": l_num}},
                    "right": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": p_num}, "right": {"kind": "var", "name": l_den}},
                }
                expr = {"kind": "arith", "op": "+", "left": cross, "right": {"kind": "literal", "value": str(ratio)}}
                lenh.append({"kind": "assign", "target_var": kq, "expr": expr, "label": f"Tỉ số độ dài {''.join(a.numerator_segment)} / {''.join(a.denominator_segment)}"})
            elif c.fn == "ask_area_ratio":
                dg_num, dg_den = f"dg_tu_{c.id}", f"dg_mau_{c.id}"
                dt_num, dt_den = f"dt_tu_{c.id}", f"dt_mau_{c.id}"
                lenh.append(P.construct_polygon(dg_num, tuple(map(ir_name, a.numerator_polygon))))
                lenh.append(P.construct_polygon(dg_den, tuple(map(ir_name, a.denominator_polygon))))
                khai += [P.memory_declaration(dg_num, "polygon3"), P.memory_declaration(dg_den, "polygon3")]
                lenh.append({**P.measure_quantity(dt_num, "area", dg_num), "label": f"Diện tích {''.join(a.numerator_polygon)}"})
                lenh.append({**P.measure_quantity(dt_den, "area", dg_den), "label": f"Diện tích {''.join(a.denominator_polygon)}"})
                khai += [P.memory_declaration(dt_num, P.KIEU_DAI_LUONG), P.memory_declaration(dt_den, P.KIEU_DAI_LUONG)]
                _s2n, _s2d, ratio = self.area_ratio_certificates[c.id]
                p_num, q_den = ratio.numerator, ratio.denominator
                cross = {
                    "kind": "arith",
                    "op": "-",
                    "left": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": q_den}, "right": {"kind": "var", "name": dt_num}},
                    "right": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": p_num}, "right": {"kind": "var", "name": dt_den}},
                }
                expr = {"kind": "arith", "op": "+", "left": cross, "right": {"kind": "literal", "value": str(ratio)}}
                lenh.append({"kind": "assign", "target_var": kq, "expr": expr, "label": f"Tỉ số diện tích S({''.join(a.numerator_polygon)}) / S({''.join(a.denominator_polygon)})"})
            else:
                raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{c.id}: đại lượng {c.fn} chưa được chứng nhận trên hình ghép", (c.id,))
            khai.append(P.memory_declaration(kq, P.KIEU_DAI_LUONG))
            hoi[c.id] = kq
            self.trace.append({"step": "measure", "object": c.fn, "rule": c.fn, "calls": [c.id], "provenance": "DERIVED"})
        khai, lenh = gop_doi_tuong_trung(khai, lenh, so_huu)
        return {"title": "Dựng hình từ lời gọi hàm có nguồn", "memory_declarations": khai, "statements": lenh}, hoi

    def kiem_mat_cat(self) -> None:
        """Tiền điều kiện của thiết diện / giao tuyến / tam giác / góc đường–mặt trên hình ĐÃ dựng — từ chối có mã thay vì để
        kernel ném lúc thực thi: mặt cắt/tam giác qua ba điểm thẳng hàng hay không cùng mặt ⇒ mã của kernel; hai mặt song song
        phân biệt ⇒ PARALLEL_PLANES; hai mặt trùng nhau ⇒ CONTAINED_INFINITE_INTERSECTION (giao là cả mặt phẳng)."""
        cur_id: tuple[str, ...] = ()
        try:
            with _metric.using(self.metric()):
                for d in self.mat_phu:
                    cur_id = tuple(d["constructs"]) + tuple(d["targets"])
                    self._kiem_mat_phu(d)
                for c in (*self.of("section"), *self.of("ask_section_area")):
                    cur_id = (c.id,)
                    self._plane(c.args.plane)
                for c in self.of("ask_area"):
                    cur_id = (c.id,)
                    self._plane(c.args.polygon)
                for c in self.of("ask_angle_line_plane"):
                    cur_id = (c.id,)
                    self._line(c.args.line)
                    self._plane(c.args.plane[:3])
                for c in self.of("ask_distance_line_plane"):
                    cur_id = (c.id,)
                    self._line(c.args.line)
                    self._plane(c.args.plane[:3])
                for c in self.of("ask_distance_planes"):
                    cur_id = (c.id,)
                    p1 = self._plane(c.args.plane1[:3])
                    p2 = self._plane(c.args.plane2[:3])
                    if p1.normal.cross(p2.normal).is_zero():
                        if point_on_plane(p2.point, p1):
                            raise TuChoi(
                                "CONTAINED_INFINITE_INTERSECTION",
                                f"{c.id}: hai mặt phẳng trùng nhau — không phải hai mặt phẳng phân biệt để tính khoảng cách",
                                (c.id,),
                            )
                    else:
                        self.trace.append({
                            "step": "measure_precondition",
                            "object": c.id,
                            "rule": "intersecting_planes_zero_distance",
                            "calls": [c.id],
                        })
                for c in (*self.of("ask_angle_lines"), *self.of("ask_distance_lines")):  # a line through two coincident points ⇒ kernel code
                    cur_id = (c.id,)
                    self._line(c.args.line1)
                    self._line(c.args.line2)
                for c in self.of("intersection_line"):
                    cur_id = (c.id,)
                    p1, p2 = self._plane(c.args.plane1), self._plane(c.args.plane2)
                    if p1.normal.cross(p2.normal).is_zero():
                        if point_on_plane(p2.point, p1):     # the same plane under two names: the "intersection" is all of it
                            raise TuChoi("CONTAINED_INFINITE_INTERSECTION",
                                         f"{c.id}: hai mặt phẳng trùng nhau — giao là cả mặt phẳng, không có một giao tuyến", (c.id,))
                        raise TuChoi("PARALLEL_PLANES", f"{c.id}: hai mặt phẳng song song phân biệt — không có giao tuyến",
                                     (c.id,))
                for c in self.of("common_perpendicular"):
                    cur_id = (c.id,)
                    d1_cp, d2_cp = self._line(c.args.line1), self._line(c.args.line2)
                    try:
                        K.common_perpendicular_feet(d1_cp, d2_cp)
                    except GeometryError:
                        raise TuChoi(
                            "SKEW_CLAIM_CONTRADICTED" if any("chéo" in chuan_hoa_vi(q) for q in c.quotes) else "LINES_NOT_SKEW",
                            f"{c.id}: hai đường thẳng không chéo nhau — không có đoạn vuông góc chung duy nhất",
                            (c.id,),
                        ) from None
        except GeometryError as e:
            raise TuChoi(e.code, str(e), cur_id or tuple(c.id for c in self.of("section", "ask_section_area", "intersection_line", "ask_area", "ask_angle_line_plane")))

    def kiem_dinh_cat(self, d: dict) -> None:
        """Postconditions of a `DINH_CAT_CANH` certificate on the built figure (run `typedfactnext-planner-bridge`): every
        vertex lies on its edge's LINE and on the derived plane, the edge IS a lateral edge of the solid and not parallel to
        the plane (unique cut), and the vertex lies on the SEGMENT oriented from the apex (pyramid, 0 < t ≤ 1) or from the base
        (prism, 0 ≤ t ≤ 1) — exact, chart coordinates (incidence is affine);
        a derived pyramid's base vertices are pairwise distinct. Reused points are checked like constructed ones."""
        ids = tuple(d.get("constructs") or ()) + ((d["derived"]["call"],) if d.get("derived") else ())
        k = self.khoi.get(d.get("solid"))
        if k is None:
            raise TuChoi("UNKNOWN_SOLID", "đỉnh thiết diện: khối bị cắt không có trên hình", ids)
        # lateral edges ORIENTED from the apex (pyramid) or the base vertex (prism): t is measured from that end
        canh_ben = {frozenset(e): e for e in ([(k.apex, b) for b in k.base] if k.apex else list(zip(k.base, k.top)))}
        canh_day = {
            frozenset(e): e
            for e in (
                [(k.base[i], k.base[(i + 1) % len(k.base)]) for i in range(len(k.base))]
                + ([(k.top[i], k.top[(i + 1) % len(k.top)]) for i in range(len(k.top))] if not k.apex else [])
            )
        }
        canh = dict(canh_ben)
        if d.get("base_edge_intersection"):
            canh = {**canh_day, **canh_ben}
        with _metric.using(self.metric()):
            mat = self._plane(d["plane"])
            for v in d["vertices"]:
                if frozenset(v["edge"]) not in canh:
                    raise TuChoi("SECTION_VERTEX_OFF_EDGE", f"{''.join(v['edge'])} không phải cạnh bên của {k.name}", ids)
                (u, w), x = canh[frozenset(v["edge"])], v["label"]
                pu, pw, px = (Vec3(*self.pts[n]) for n in (u, w, x))
                huong = pw - pu
                if huong.dot(mat.normal) == 0:
                    raise TuChoi("LINE_PARALLEL_TO_PLANE", f"cạnh {u}{w} song song (hoặc nằm trong) mặt cắt — không có giao duy "
                                 "nhất", ids)
                if not point_on_line(px, Line3(pu, huong)) or mat.signed_eval(px) != 0:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{x} không là giao của {u}{w} với mặt cắt", ids)
                i = next(j for j in range(3) if (huong.x, huong.y, huong.z)[j] != 0)
                t = ((px.x, px.y, px.z)[i] - (pu.x, pu.y, pu.z)[i]) / (huong.x, huong.y, huong.z)[i]
                # a pyramid's lateral edge starts at the apex: the cut may meet the base vertex, never the apex; a prism's
                # lateral edge has no apex, either endpoint may be met
                if not (d.get("base_edge_intersection") and frozenset(v["edge"]) not in canh_ben):
                    if not (0 < t <= 1 if k.apex else 0 <= t <= 1):
                        raise TuChoi("SECTION_VERTEX_OFF_EDGE", f"mặt cắt gặp đường {u}{w} ngoài cạnh (t = {t})", ids)
                self.trace.append({"step": "certify_section_vertex", "object": x, "edge": [u, w], "t": str(t),
                                   "choice": v["choice"], "rule": d["rule"], "relation_verified": True,
                                   "provenance": "DERIVED", "binding": "AUXILIARY"})
            if d.get("derived"):
                base = d["derived"]["base"]
                if len({self.pts[n] for n in base}) != len(base):
                    raise TuChoi("DEGENERATE_DERIVED_SECTION", "hai đỉnh thiết diện trùng nhau", ids)
        # Closure certificate (run `hybrid-contract-v2`): the polygon a derived solid stands on, and any author-declared
        # boundary, must BE the exact cross-section — same vertices, same cyclic order (rotation / reversal allowed).
        tren = {frozenset(v["edge"]): v["label"] for v in d["vertices"]}
        vong = None
        if d.get("declared_boundary") is not None:
            vong = [tren.get(frozenset(e)) for e in d["declared_boundary"]]
            if None in vong:
                raise TuChoi("SECTION_BOUNDARY_INCOMPLETE", "biên khai báo đi qua cạnh không có đỉnh thiết diện", ids)
            self.chung_chi_khep_kin(k.name, d["plane"], vong, ids)
        if d.get("derived"):
            vong = list(d["derived"]["base"])
            self.chung_chi_khep_kin(k.name, d["plane"], vong, ids)
        if vong is None and d.get("derive") and not d.get("base_edge_intersection"):
            self.chung_chi_phu_dinh(k.name, d["plane"], [v["label"] for v in d["vertices"]], ids)
        if vong is not None:
            d["closure"] = {"boundary": vong, "verified": True,
                            "rule": "boundary == cross_section(solid, plane) up to rotation/reversal; vertices 0 < t ≤ 1"}
            self.trace.append({"step": "certify_section_closure", "object": "".join(vong), "rule": d["rule"],
                               "relation_verified": True, "provenance": "DERIVED", "binding": "AUXILIARY"})

    def chung_chi_khep_kin(self, ten_khoi: str, mat: list[str], vong: list[str], ids: tuple = ()) -> None:
        """THE section-closure authority (run `hybrid-contract-v2`; Adapter /3 calls it too): the cycle `vong` of built
        points is exactly `section.cross_section(solid, plane through mat[:3])` up to rotation / reversal. Incidence only,
        exact Fractions, chart coordinates (affine-invariant). Anything else ⇒ `SECTION_BOUNDARY_INCOMPLETE`."""
        from app.simulation.geometry.section import Polyhedron, cross_section, same_section_cycle
        k = self.khoi[ten_khoi]
        if k.kind == "pyramid":
            dinh, mat_khoi = [k.apex, *k.base], P.construct_pyramid("solid", k.apex, k.base)["faces"]
        else:
            dinh = [*k.base, *k.top]
            mat_khoi = P.construct_prism("solid", k.base, k.top, tuple(zip(k.base, k.top)))["faces"]
        try:
            with _metric.using(self.metric()):
                that = cross_section(Polyhedron(tuple(Vec3(*self.pts[p]) for p in dinh),
                                                tuple(tuple(dinh.index(p) for p in f) for f in mat_khoi)),
                                     self._plane(mat[:3])).polygon
        except GeometryError as e:
            raise TuChoi(e.code, str(e), ids) from None
        if not same_section_cycle([Vec3(*self.pts[p]) for p in vong], that):
            raise TuChoi("SECTION_BOUNDARY_INCOMPLETE", f"chu trình {''.join(vong)} ({len(vong)} đỉnh) không phải thiết diện "
                         f"thật của {ten_khoi} ({len(that)} đỉnh) theo đúng thứ tự vòng", ids)

    def chung_chi_phu_dinh(self, ten_khoi: str, mat: list[str], nhan: list[str], ids: tuple = ()) -> None:
        """Coverage of a `/2` stated-cut section (run `hybrid-live-validation`): the vertices the certificate names (the
        through-point reuse and the source's stated cuts) must be EVERY vertex of `cross_section(solid, plane)`. A source
        that names only some of the cuts (or a section with a base/top-edge vertex, which this lateral-edge certificate
        cannot name) is an unsupported partial naming ⇒ `SECTION_BOUNDARY_INCOMPLETE`, a typed refusal here instead of an
        adapter-invalid result; nothing it refuses was ever served. Incidence only, exact Fractions, chart coordinates."""
        from app.simulation.geometry.section import Polyhedron, cross_section
        k = self.khoi[ten_khoi]
        if k.kind == "pyramid":
            dinh, mat_khoi = [k.apex, *k.base], P.construct_pyramid("solid", k.apex, k.base)["faces"]
        else:
            dinh = [*k.base, *k.top]
            mat_khoi = P.construct_prism("solid", k.base, k.top, tuple(zip(k.base, k.top)))["faces"]
        try:
            with _metric.using(self.metric()):
                that = cross_section(Polyhedron(tuple(Vec3(*self.pts[p]) for p in dinh),
                                                tuple(tuple(dinh.index(p) for p in f) for f in mat_khoi)),
                                     self._plane(mat[:3])).polygon
        except GeometryError as e:
            raise TuChoi(e.code, str(e), ids) from None
        co = {Vec3(*self.pts[p]) for p in nhan if p in self.pts}
        if len(co) != len(nhan) or set(that) != co:
            raise TuChoi("SECTION_BOUNDARY_INCOMPLETE", f"các đỉnh đã nêu {''.join(nhan)} ({len(nhan)}) không phủ hết thiết "
                         f"diện thật của {ten_khoi} ({len(that)} đỉnh)", ids)

    def _kiem_mat_vuong_duong(self, d: dict) -> None:
        """Postconditions of the plane through p ⊥ d (`MAT_VUONG_DUONG`), independent of how it was assembled: both
        auxiliary directions ⊥ d in the chart Gram metric, independent (a plane), and the same plane as the kernel's own
        `plane_through_point_perpendicular_to(p, d)` — the operation the IR's `PlanePerpendicularToLineExpr` evaluates."""
        p, (x1, x2), (a, b) = d["point"], d["labels"], d["perpendicular_to"]
        ids = tuple(d["constructs"]) + tuple(d["targets"])
        dv = self._vec(a, b)
        if self.g(dv, dv) == 0:
            raise TuChoi("DEGENERATE_LINE", "hai đầu mút của đường trùng tọa độ đã xác minh", ids)
        u1, u2 = self._vec(p, x1), self._vec(p, x2)
        if self.g(u1, dv) != 0 or self.g(u2, dv) != 0:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"phương phụ của mặt qua {p} không vuông góc {a}{b}", ids)
        mat = self._plane([p, x1, x2])                     # independent directions, else the kernel's own code
        ref = K.plane_through_point_perpendicular_to(Vec3(*self.pts[p]), self._line([a, b]))
        if not all(ref.signed_eval(Vec3(*self.pts[x])) == 0 for x in (p, x1, x2)) or not mat.normal.cross(ref.normal).is_zero():
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"mặt dẫn xuất qua {p} khác mặt qua {p} vuông góc {a}{b} của kernel", ids)

    def _kiem_mat_rang_buoc(self, d: dict) -> None:
        """Postconditions of a plane the source defines by relations (`MAT_RANG_BUOC`, C17), independent of the witnesses
        the planner chose:
        - every NORMAL witness direction is ⊥ its plane in the chart Gram metric, and non-zero;
        - EXISTENCE and UNIQUENESS from every stated constraint: the vectors it contributes (contained points − anchor,
          stated line directions, verified normals) have affine rank exactly 2 — rank < 2: infinitely many planes
          (`PLANE_NOT_UNIQUE`); a vector off the span of two independent ones: no plane satisfies all (`INCONSISTENT_FACTS`);
        - the section's plane is that plane; a stated ∥ line is not contained in it; not a face of the solid."""
        ids = tuple(d["constructs"]) + tuple(d["targets"])
        p, cs = d["point"], d["constraints"]

        def cheo(u, v):
            return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])

        vec = []
        for i, c in enumerate(cs):
            if c["kind"] == "contains_points":
                vec += [self._vec(p, x) for x in c["points"] if x != p]
            elif c["kind"] == "parallel_to_line":
                v = self._vec(*c["points"])
                if self.g(v, v) == 0:
                    raise TuChoi("DEGENERATE_LINE", "hai đầu mút của đường trùng tọa độ đã xác minh", ids)
                vec.append(v)
            else:
                w = next(x for x in d["witnesses"] if x["constraint"] == i)
                q0, q1, q2 = c["points"][:3]
                e1, e2, n = self._vec(q0, q1), self._vec(q0, q2), self._vec(*w["vector"])
                if not any(cheo(e1, e2)):
                    raise TuChoi("DEGENERATE_POINTS", f"({''.join(c['points'])}) không xác định một mặt phẳng", ids)
                if self.g(n, n) == 0 or self.g(n, e1) != 0 or self.g(n, e2) != 0:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"phương chứng không vuông góc ({''.join(c['points'])})", ids)
                vec.append(n)
        cap = next(((u, v) for i, u in enumerate(vec) for v in vec[i + 1:] if any(cheo(u, v))), None)
        if cap is None:
            raise TuChoi("PLANE_NOT_UNIQUE", "các quan hệ đã nêu thoả bởi vô số mặt phẳng", ids)
        n0 = cheo(*cap)
        if any(sum(a * b for a, b in zip(n0, v)) != 0 for v in vec):
            raise TuChoi("INCONSISTENT_FACTS", "không mặt phẳng nào thoả đồng thời mọi quan hệ đã nêu", ids)
        mat = self._plane(d["plane"])
        if any(cheo((mat.normal.x, mat.normal.y, mat.normal.z), n0)):
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "mặt của thiết diện khác mặt các quan hệ xác định", ids)
        for c in cs:
            if c["kind"] == "parallel_to_line" and line_in_plane(self._line(c["points"]), mat):
                raise TuChoi("LINE_CONTAINED_IN_PLANE", "đường nằm trong mặt phẳng, không song song nghiêm ngặt", ids)
        for c in self.of(*{"section", "ask_section_area"}):
            if c.id not in ids:
                continue
            k = self.khoi[c.args.solid]
            dinh = list(dict.fromkeys([*k.base, *k.top, *([k.apex] if k.apex else [])]))
            dau = [mat.signed_eval(Vec3(*self.pts[v])) for v in dinh]
            if sum(x == 0 for x in dau) >= 3 and not ({x > 0 for x in dau if x != 0} == {True, False}):
                raise TuChoi("SECTION_PLANE_IS_FACE", f"{c.id}: mặt dẫn xuất chứa một mặt biên của {k.name}", ids)
        d["span"] = self._ba_diem(d["plane"])           # the independent triple the plane is built through (C17)
        self.trace.append({"step": "construct_plane", "object": f"({d.get('plane_name') or 'α'})", "rule": d["rule"],
                           "calls": list(d["constructs"]), "dependencies": list(d["plane"]), "span": list(d["span"]),
                           "relation_verified": True,
                           "existence": "VERIFIED", "uniqueness": "VERIFIED",
                           "provenance": "DERIVED", "binding": "AUXILIARY"})

    def _kiem_mat_phu(self, d: dict) -> None:
        if d["rule"] == MAT_RANG_BUOC:
            return self._kiem_mat_rang_buoc(d)
        """Postconditions of a derived plane, independent of how the planner built it. It passes through the point by
        construction (built through it); checked here: parallel to the reference plane (normals, `predicates.parallel_planes`),
        not that plane, and not a face of the solid it cuts (a boundary plane is not a cutting section — no silent M4)."""
        vuong, two = d["rule"] == MAT_VUONG_DUONG, d["rule"] == MAT_HAI_DUONG
        p, q, (x1, x2), ids = d["point"], d.get("parallel_to"), d["labels"], tuple(d["constructs"]) + tuple(d["targets"])
        if vuong:                                          # ⊥ certificate first; the face check below is shared
            self._kiem_mat_vuong_duong(d)
        if two:
            if any(self.pts[a] == self.pts[b] for a,b in d['lines']):
                raise TuChoi('DEGENERATE_LINE', 'hai đầu mút của đường trùng tọa độ đã xác minh', ids)
            lines = [self._line(v) for v in d['lines']]
            if lines[0].direction.cross(lines[1].direction).is_zero():
                raise TuChoi('PLANE_NOT_UNIQUE', 'hai đường có phương phụ thuộc; mặt qua điểm không duy nhất', ids)
        mat = self._plane([p, x1, x2])
        if not point_on_plane(Vec3(*self.pts[p]),mat):
            raise TuChoi('ENGINE_SELF_CHECK_FAILED','mặt dẫn xuất không qua điểm đã xác minh',ids)
        if two:
            for line in lines:
                if line_in_plane(line,mat):
                    raise TuChoi('LINE_CONTAINED_IN_PLANE','đường nằm trong mặt phẳng, không song song nghiêm ngặt',ids)
                if not parallel_line_plane(line,mat):
                    raise TuChoi('ENGINE_SELF_CHECK_FAILED','mặt dẫn xuất không song song với cả hai đường',ids)
        elif not vuong:
            goc=self._plane(q)
            if not parallel_planes(mat, goc):
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"mặt dẫn xuất qua {p} không song song ({''.join(q)})", ids)
            if goc.signed_eval(Vec3(*self.pts[p])) == 0:
                raise TuChoi("DERIVED_PLANE_IS_REFERENCE", f"{p} nằm trên ({''.join(q)}): mặt qua {p} song song với nó là chính "
                             "nó — không có mặt cắt mới", ids)
        for c in self.of(*{"section", "ask_section_area"}):
            if c.id not in ids:
                continue
            k = self.khoi[c.args.solid]
            dinh = list(dict.fromkeys([*k.base, *k.top, *([k.apex] if k.apex else [])]))
            dau = [mat.signed_eval(Vec3(*self.pts[v])) for v in dinh]
            if sum(x == 0 for x in dau) >= 3 and not ({x > 0 for x in dau if x != 0} == {True, False}):
                raise TuChoi("SECTION_PLANE_IS_FACE", f"{c.id}: mặt dẫn xuất chứa một mặt biên của {k.name} — mặt biên không "
                             "phải thiết diện cắt xuyên", ids)
        ten = (f"({d['plane_name']})" if two else f"({p} ⊥ {''.join(d['perpendicular_to'])})" if vuong
               else f"({p} ∥ {''.join(q)})")
        self.trace.append({"step": "construct_plane", "object": ten, "rule": d['rule'],
                           "calls": list(d["constructs"]), "dependencies": [p, x1, x2], "relation_verified": True,
                           "provenance": "DERIVED", "binding": "AUXILIARY"})

    def _khoa_mat_cat(self, c: LoiGoi) -> tuple:
        """Một thiết diện = (khối, MẶT PHẲNG) — mặt so bằng phương trình chuẩn hoá trên hình đã dựng, nên (MAB) và (NAB) cùng
        một mặt là một thiết diện (review 2, M2). Pháp tuyến chia cho thành phần khác 0 đầu tiên; hệ số tự do d = n·điểm."""
        with _metric.using(self.metric()):
            mp = self._plane(c.args.plane)
        n = (mp.normal.x, mp.normal.y, mp.normal.z)
        k = next(x for x in n if x != 0)
        n = tuple(Fraction(x) / k for x in n)
        return c.args.solid, n, sum(a * Fraction(b) for a, b in zip(n, (mp.point.x, mp.point.y, mp.point.z)))

    def _bien_dich_mat_cat(self, khai: list, lenh: list) -> dict[tuple, str]:
        """Thiết diện và giao tuyến → câu lệnh IR SẴN CÓ (`construct_section`, `intersect_plane_plane`). Một thiết diện (khối,
        mặt) chỉ dựng MỘT lần dù được yêu cầu dựng và hỏi diện tích; trả {khoá: biến thiết diện}."""
        td: dict[tuple, str] = {}
        vet: dict[tuple, dict] = {}
        ban: dict[tuple, dict] = {}
        for c in (*self.of("section"), *self.of("ask_section_area")):
            if (khoa := self._khoa_mat_cat(c)) in td:
                vet[khoa]["calls"].append(c.id)                 # cùng thiết diện: một đối tượng, vết ghi mọi lời gọi (M3)
                ban[khoa]["calls"].append(c.id)
                continue
            ten, mp = f"td_{c.id}", f"mp_td_{c.id}"
            # A derived plane is named by its verified relation, never by the planner's auxiliary labels.
            dan = next((d for d in self.mat_phu if c.id in d["targets"]), None)
            dan_key = ((dan.get("constructs") or []) + (dan.get("targets") or []) or [None])[0] if dan else None
            nhan_mat = (f"({self.ten_mat_phu.get(dan_key) or dan.get('plane_name') or 'α'})" if dan
                        else "(" + "".join(c.args.plane) + ")")
            khoi_id = "khoi_" + ir_name(c.args.solid.replace(".", "_"))
            lenh.append({"kind": "construct_plane", "target_var": mp, "through": [ir_name(x) for x in self._diem_qua(c.args.plane)],
                         "label": nhan_mat})
            lenh.append({"kind": "construct_section", "target_var": ten, "solid": khoi_id,
                         "plane": mp, "label": "thiết diện"})
            khai += [P.memory_declaration(mp, "plane3"), P.memory_declaration(ten, "section")]
            td[khoa] = ten
            self.sections.append(ten)
            ban[khoa] = {"section_id": c.id, "section_object_id": ten, "plane_object_id": mp,
                         "solid": c.args.solid, "solid_object_id": khoi_id,
                         "plane": list(c.args.plane), "plane_label": nhan_mat,
                         "derived_plane": dan, "calls": [c.id]}
            self.section_records.append(ban[khoa])
            vet[khoa] = {"step": "construct_section", "object": ten, "rule": c.fn, "calls": [c.id], "provenance": "DERIVED"}
            self.trace.append(vet[khoa])
        for c in self.of("intersection_line"):
            self._emit_intersection(c,khai,lenh)
        for c in self.of("common_perpendicular"):
            with _metric.using(self.metric()):
                foot1, foot2 = K.common_perpendicular_feet(self._line(c.args.line1), self._line(c.args.line2))
            ln1_s, ln2_s = "".join(c.args.line1), "".join(c.args.line2)
            d1_id, d2_id = f"dt1_{ir_name(c.id)}", f"dt2_{ir_name(c.id)}"
            p1_id, p2_id = f"chan1_dvc_{ir_name(c.id)}", f"chan2_dvc_{ir_name(c.id)}"
            dvc_id = f"dvc_{ir_name(c.id)}"
            lenh.append(P.construct_line(d1_id, ir_name(c.args.line1[0]), ir_name(c.args.line1[1]), f"Đường thẳng {ln1_s}"))
            lenh.append(P.construct_line(d2_id, ir_name(c.args.line2[0]), ir_name(c.args.line2[1]), f"Đường thẳng {ln2_s}"))
            khai += [P.memory_declaration(d1_id, "line3"), P.memory_declaration(d2_id, "line3")]
            lenh.append(P.declare_point(p1_id, (foot1.x, foot1.y, foot1.z), f"Chân vuông góc chung trên {ln1_s}"))
            lenh.append(P.declare_point(p2_id, (foot2.x, foot2.y, foot2.z), f"Chân vuông góc chung trên {ln2_s}"))
            khai += [
                P.memory_declaration(p1_id, "point3", provenance="LAYOUT_DERIVED"),
                P.memory_declaration(p2_id, "point3", provenance="LAYOUT_DERIVED"),
            ]
            lenh.append({
                "kind": "construct_segment",
                "target_var": dvc_id,
                "endpoint_a": p1_id,
                "endpoint_b": p2_id,
                "label": f"Đoạn vuông góc chung của {ln1_s} và {ln2_s}",
            })
            khai.append(P.memory_declaration(dvc_id, "segment3"))
            self.trace.append({
                "step": "construct_common_perpendicular",
                "object": dvc_id,
                "rule": c.fn,
                "calls": [c.id],
                "endpoints": [p1_id, p2_id],
                "provenance": "DERIVED",
                "relation_verified": True,
            })
        return td

    def _emit_intersection(self, c, declarations, statements):
        """Emit the existing line IR once, inside the first consumer's dependency block."""
        if c.id in self.line_aliases:
            c=next(p for p in self.calls if p.id==self.line_aliases[c.id])
        name = f'gt_{c.id}'
        if c.id in self.emitted_lines:
            return name
        self.emitted_lines.add(c.id)
        m1, m2 = f'mp1_gt_{c.id}', f'mp2_gt_{c.id}'
        for m, labels in ((m1,c.args.plane1),(m2,c.args.plane2)):
            statements.append({'kind':'construct_plane','target_var':m,'through':[ir_name(p) for p in labels[:3]],
                               'label':'('+''.join(labels)+')'})
            declarations.append(P.memory_declaration(m,'plane3'))
        statements.append({'kind':'assign','target_var':name,'expr':{'kind':'intersect_plane_plane','plane_a':m1,'plane_b':m2}})
        declarations.append(P.memory_declaration(name,'line3'))
        if c.id not in self.lines:
            self.trace.append({'step':'construct_line','object':name,'rule':c.fn,'calls':[c.id],'provenance':'DERIVED'})
        return name

    def _kiem_nut_mo_ta(self, node: dict, ask: tuple[str, ...]) -> None:
        if isinstance(node.get("nested"), dict):
            self._kiem_nut_mo_ta(node["nested"], ask)
        items = node.get("arg_items")
        resolved_pts: list[V3] = []
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    self._kiem_nut_mo_ta(it, ask)
                    lbl_i = it.get("label")
                else:
                    lbl_i = it
                if lbl_i not in self.pts:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"điểm {lbl_i} chưa được dựng", ask)
                resolved_pts.append(self.pts[lbl_i])
        dung = _MO_TA.get(node.get("descriptor"))
        if dung is None:
            raise TuChoi("UNSUPPORTED_CAPABILITY", f"không có vị từ kiểm cho mô tả {node.get('descriptor')!r}", ask)
        x = node.get("label")
        if x not in self.pts:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"điểm {x} không phải {node.get('descriptor')}", ask)
        if isinstance(items, list):
            if not dung(self, self.pts[x], resolved_pts):
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"điểm {x} không phải {node.get('descriptor')}", ask)
            return
        pts = node.get("points") or []
        if any(p not in self.pts for p in pts) or not dung(self, self.pts[x], [self.pts[p] for p in pts]):
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"điểm {x} không phải {node.get('descriptor')} của {''.join(pts)}", ask)

    def kiem_mo_ta(self, d: dict) -> None:
        """`effect-chain` (planner): the unnamed point IS what the source describes, checked on the built figure by a
        predicate keyed by the DESCRIPTION — not by whichever function the planner's contract chose to construct it."""
        ask = (d.get("ask"),)
        if d.get("mode"):
            gt = d.get("operand_trees") or {}
            for k in ("point", "points", "line", "line1", "line2", "polygon"):
                val = gt.get(k)
                for it in (val if isinstance(val, list) else ([val] if isinstance(val, dict) else ())):
                    if isinstance(it, dict):
                        self._kiem_nut_mo_ta(it, ask)
            return
        self._kiem_nut_mo_ta(d.get("operand") or {}, ask)

    def _dt2_tam_giac(self, p: str, q: str, r: str) -> Fraction:
        """Squared area of triangle (p, q, r) directly from Gram determinant: (g(u,u)·g(v,v) - g(u,v)²) / 4."""
        u, v = self._vec(p, q), self._vec(p, r)
        det = self.g(u, u) * self.g(v, v) - self.g(u, v) ** 2
        if det <= 0:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"ba đỉnh {p}, {q}, {r} thẳng hàng — định thức Gram suy biến")
        return det / 4

    def _dt2_da_giac(self, poly: tuple[Vec3, ...] | list[Vec3], ids: tuple[str, ...] = ()) -> Fraction:
        """Exact squared area of a planar convex polygon in chart coordinates under the chart Gram metric G, without
        radicals: on the 2D subspace span(u₁, v₁), the chart cross product and the signed Euclidean area 2-form are
        proportional, so each fan triangle (P₀, Pₖ, Pₖ₊₁) has signed area ratio λₖ = (cₖ·c₁)/(c₁·c₁) > 0, detₖ = λₖ²·det₁,
        and S² = (∑ λₖ)² · det₁."""
        if len(poly) < 3:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đa giác thiết diện có ít hơn 3 đỉnh", ids)
        p0 = poly[0]
        c1 = (poly[1] - p0).cross(poly[2] - p0)
        c1_sq = c1.dot(c1)
        if c1_sq == 0:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "ba đỉnh đầu của thiết diện thẳng hàng", ids)
        u1 = (poly[1].x - p0.x, poly[1].y - p0.y, poly[1].z - p0.z)
        v1 = (poly[2].x - p0.x, poly[2].y - p0.y, poly[2].z - p0.z)
        det1 = (self.g(u1, u1) * self.g(v1, v1) - self.g(u1, v1) ** 2) / 4
        if det1 <= 0:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "định thức Gram của tam giác thiết diện không dương", ids)
        tong = Z
        for k in range(1, len(poly) - 1):
            uk = (poly[k].x - p0.x, poly[k].y - p0.y, poly[k].z - p0.z)
            vk = (poly[k + 1].x - p0.x, poly[k + 1].y - p0.y, poly[k + 1].z - p0.z)
            ck = (poly[k] - p0).cross(poly[k + 1] - p0)
            if ck.is_zero() or not ck.cross(c1).is_zero():
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đa giác thiết diện không đồng phẳng hoặc có ba đỉnh thẳng hàng", ids)
            lam = ck.dot(c1) / c1_sq
            if lam <= 0:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đa giác thiết diện tự cắt hoặc sai thứ tự vòng", ids)
            detk = (self.g(uk, uk) * self.g(vk, vk) - self.g(uk, vk) ** 2) / 4
            if detk != lam * lam * det1:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "tỉ số diện tích Gram của tam giác thành phần không nhất quán", ids)
            tong += lam
        return (tong ** 2) * det1

    def kiem_chung_chi_thiet_dien(self, fm: dict[str, Any], hoi: dict[str, str]) -> None:
        """Verify and emit `plane-section-certificate/1` for every compiled section on the executed figure."""
        from app.simulation.geometry.section import Polyhedron, cross_section, same_section_cycle

        self.section_certificates = []
        G = self.metric()
        for rec in self.section_records:
            ids = tuple(rec["calls"])
            k = self.khoi.get(rec["solid"])
            if k is None:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"thiết diện tham chiếu khối chưa dựng {rec['solid']!r}", ids)
            if k.kind == "pyramid":
                dinh = [k.apex, *k.base]
                mat_khoi = P.construct_pyramid("solid", k.apex, k.base)["faces"]
            else:
                dinh = [*k.base, *k.top]
                mat_khoi = P.construct_prism("solid", k.base, k.top, tuple(zip(k.base, k.top)))["faces"]
            faces_idx = tuple(tuple(dinh.index(p) for p in f) for f in mat_khoi)
            canh_khoi = {
                (min(f[i], f[(i + 1) % len(f)]), max(f[i], f[(i + 1) % len(f)]))
                for f in faces_idx for i in range(len(f))
            }
            with _metric.using(G):
                mp = self._plane(rec["plane"])              # C17: its independent triple, every point checked on it
                try:
                    cs = cross_section(Polyhedron(tuple(Vec3(*self.pts[p]) for p in dinh), faces_idx), mp)
                except GeometryError as e:
                    raise TuChoi(e.code, str(e), ids) from None
            sec_val = fm.get(rec["section_object_id"])
            if (sec_val is None or not getattr(sec_val, "is_closed", False)
                    or len(sec_val.polygon) < 3 or len(cs.polygon) < 3
                    or not same_section_cycle(sec_val.polygon, cs.polygon)
                    or list(sec_val.polygon) != list(cs.polygon)
                    or list(sec_val.vertex_sources) != list(cs.vertex_sources)):
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "thiết diện thực thi lệch kết quả giao phẳng–khối của kernel", ids)
            n = (mp.normal.x, mp.normal.y, mp.normal.z)
            nz = next((x for x in n if x != 0), Z)
            if nz == 0:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "pháp tuyến mặt cắt suy biến", ids)
            n_norm = tuple(Fraction(x) / nz for x in n)
            d_norm = sum(a * Fraction(b) for a, b in zip(n_norm, (mp.point.x, mp.point.y, mp.point.z)))
            dan = rec["derived_plane"]
            qua_diem = dan["point"] if dan else None
            if dan:
                if dan["rule"] == MAT_SONG_SONG:
                    quan_he = {"kind": "parallel_plane", "through_point": qua_diem, "parallel_to": list(dan["parallel_to"])}
                elif dan["rule"] == MAT_HAI_DUONG:
                    quan_he = {"kind": "parallel_lines", "through_point": qua_diem, "lines": [list(x) for x in dan["lines"]]}
                elif dan["rule"] == MAT_RANG_BUOC:          # C17: the stated relations, as the source gave them
                    quan_he = {"kind": "stated_constraints", "through_point": qua_diem,
                               "constraints": [{"kind": c["kind"], "points": list(c["points"])} for c in dan["constraints"]]}
                else:
                    quan_he = {"kind": "perpendicular_line", "through_point": qua_diem,
                               "perpendicular_to": list(dan["perpendicular_to"])}
                luat_mat = dan["rule"]
            else:
                for p in rec["plane"]:
                    if mp.signed_eval(Vec3(*self.pts[p])) != 0:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"điểm {p} không nằm trên mặt cắt đã dựng", ids)
                quan_he = {"kind": "explicit_points", "points": list(rec["plane"])}
                luat_mat = "explicit_plane"
            dinh_chung_chi: list[dict[str, Any]] = []
            da_thay_toa_do: set[V3] = set()
            da_thay_thuc_the: set[str] = set()
            for stt, (pt, src) in enumerate(zip(cs.polygon, cs.vertex_sources)):
                xyz = (pt.x, pt.y, pt.z)
                if sum(a * b for a, b in zip(n_norm, xyz)) != d_norm or mp.signed_eval(pt) != 0:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đỉnh thiết diện không nằm trên mặt phẳng cắt", ids)
                if xyz in da_thay_toa_do:
                    raise TuChoi("DEGENERATE_DERIVED_SECTION", "hai đỉnh thiết diện trùng tọa độ", ids)
                da_thay_toa_do.add(xyz)
                if src.kind == "SOLID_VERTEX":
                    iv = src.solid_vertex_index
                    if iv is None or not (0 <= iv < len(dinh)) or self.pts[dinh[iv]] != xyz:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đỉnh thiết diện loại SOLID_VERTEX lệch đỉnh khối", ids)
                    ke = sorted(u for a, b in canh_khoi if iv in (a, b) for u in (a, b) if u != iv)
                    if not ke:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đỉnh khối không có cạnh kề", ids)
                    ia, ib = (iv, ke[0]) if iv < ke[0] else (ke[0], iv)
                    t_val = Z if iv == ia else Fraction(1)
                    nhan_dinh = dinh[iv]
                    choice = "reuse_through_point" if (qua_diem and nhan_dinh == qua_diem) else "solid_vertex"
                    entity_id = ir_name(nhan_dinh)
                    solid_v_idx: int | None = iv
                elif src.kind == "SOLID_EDGE_INTERSECTION":
                    pair = src.solid_edge_vertex_indices
                    if pair is None or len(pair) != 2:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "giao điểm cạnh thiếu cặp chỉ số cạnh khối", ids)
                    ia, ib = (pair[0], pair[1]) if pair[0] < pair[1] else (pair[1], pair[0])
                    if (ia, ib) not in canh_khoi:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "giao điểm thiết diện nằm trên cặp đỉnh không phải cạnh khối", ids)
                    va, vb = self.pts[dinh[ia]], self.pts[dinh[ib]]
                    axis = next((j for j in range(3) if vb[j] != va[j]), None)
                    if axis is None:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "cạnh khối suy biến", ids)
                    t_val = (xyz[axis] - va[axis]) / (vb[axis] - va[axis])
                    if not (Z < t_val < Fraction(1)):
                        raise TuChoi("SECTION_VERTEX_OFF_EDGE", "giao điểm cạnh thiết diện không nằm phần trong cạnh", ids)
                    if any((1 - t_val) * va[j] + t_val * vb[j] != xyz[j] for j in range(3)):
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "tham số nội suy cạnh thiết diện không khớp tọa độ", ids)
                    if any(self.pts[v] == xyz for v in dinh):
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "giao điểm phần trong cạnh trùng đỉnh khối", ids)
                    trung_diem_qua = bool(qua_diem and qua_diem in self.pts and self.pts[qua_diem] == xyz)
                    nhan_dinh = qua_diem if trung_diem_qua else None
                    choice = "reuse_through_point" if trung_diem_qua else "engine_derived_edge_cut"
                    entity_id = (
                        f"section:{rec['section_object_id']}:point:on:{rec['solid_object_id']}"
                        f"::edge:{ir_name(dinh[ia])}-{ir_name(dinh[ib])}"
                    )
                    solid_v_idx = None
                else:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"loại nguồn đỉnh thiết diện không hợp lệ: {src.kind!r}", ids)
                if entity_id in da_thay_thuc_the:
                    raise TuChoi("DEGENERATE_DERIVED_SECTION", "hai đỉnh thiết diện trùng định danh thực thể", ids)
                da_thay_thuc_the.add(entity_id)
                dinh_chung_chi.append({
                    "ordinal": stt,
                    "entity_id": entity_id,
                    "label": ir_name(nhan_dinh) if nhan_dinh else None,
                    "display_notation": nhan_dinh,
                    "xyz": [str(xyz[0]), str(xyz[1]), str(xyz[2])],
                    "source_kind": src.kind,
                    "solid_vertex_index": solid_v_idx,
                    "solid_edge_vertex_indices": [ia, ib],
                    "edge": [dinh[ia], dinh[ib]],
                    "t": str(t_val),
                    "choice": choice,
                    "provenance": (
                        "THROUGH_POINT_REUSE" if choice == "reuse_through_point"
                        else "SOLID_VERTEX_INTERSECTION" if choice == "solid_vertex"
                        else "ENGINE_DERIVED_EDGE_CUT"
                    ),
                    "stated": False,
                })
            m = len(dinh_chung_chi)
            for i in range(m):
                v_cur, v_nxt = dinh_chung_chi[i], dinh_chung_chi[(i + 1) % m]
                faces_cur = {
                    fi for fi, f in enumerate(faces_idx)
                    if (v_cur["solid_vertex_index"] in f if v_cur["source_kind"] == "SOLID_VERTEX"
                        else set(v_cur["solid_edge_vertex_indices"]) <= set(f))
                }
                faces_nxt = {
                    fi for fi, f in enumerate(faces_idx)
                    if (v_nxt["solid_vertex_index"] in f if v_nxt["source_kind"] == "SOLID_VERTEX"
                        else set(v_nxt["solid_edge_vertex_indices"]) <= set(f))
                }
                if not (faces_cur & faces_nxt):
                    raise TuChoi("SECTION_BOUNDARY_INCOMPLETE", "hai đỉnh liên tiếp của thiết diện không cùng thuộc một mặt biên", ids)
            dt2 = self._dt2_da_giac(cs.polygon, ids)
            for cid in rec["calls"]:
                c_call = next((c for c in self.calls if c.id == cid), None)
                if c_call and c_call.fn == "ask_section_area" and cid in hoi:
                    if _binh_phuong(fm.get(hoi.get(cid, ""))) != dt2:
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "diện tích thiết diện thực thi khác định thức Gram độc lập", (cid,))
            boundary_ids = [v["entity_id"] for v in dinh_chung_chi]
            self.section_certificates.append({
                "certificate_version": PLANE_SECTION_CERTIFICATE_VERSION,
                "certificate_category": "ENGINE_DERIVED_SECTION",
                "section_id": rec["section_id"],
                "section_object_id": rec["section_object_id"],
                "solid": rec["solid"],
                "solid_object_id": rec["solid_object_id"],
                "plane_object_id": rec["plane_object_id"],
                "plane_points": self._diem_qua(rec["plane"]),
                "plane_label": rec["plane_label"],
                "plane_rule": luat_mat,
                "plane_relation": quan_he,
                "through_point": qua_diem,
                "plane_equation": {
                    "normal": [str(x) for x in n_norm],
                    "offset": str(d_norm),
                },
                "boundary": boundary_ids,
                "vertices": dinh_chung_chi,
                "closure_certificate": {
                    "verified": True,
                    "version": PLANE_SECTION_CERTIFICATE_VERSION,
                    "rule": PLANE_SECTION_CERTIFICATE_RULE,
                    "producer": PLANE_SECTION_CERTIFICATE_PRODUCER,
                    "boundary": boundary_ids,
                    "polygon": [v["xyz"] for v in dinh_chung_chi],
                    "area_squared": str(dt2),
                },
                "declared_boundary": None,
            })

    def _goc_duong_mat_cos2(self, line: tuple[str, ...], plane: tuple[str, ...]) -> Fraction:
        """Line–plane angle cos²(θ) = 1 - sin²(θ) directly from Gram determinants of (u, v, w), independent of kernel covectors."""
        u, v, w = self._vec(plane[0], plane[1]), self._vec(plane[0], plane[2]), self._vec(line[0], line[1])
        ww = self.g(w, w)
        if ww == 0:
            raise TuChoi("DEGENERATE_LINE", "đường thẳng suy biến (hai đầu mút trùng nhau)")
        M = [[self.g(x, y) for y in (u, v, w)] for x in (u, v, w)]
        det2 = M[0][0] * M[1][1] - M[0][1] * M[1][0]
        if det2 == 0:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "ba điểm xác định mặt phẳng thẳng hàng — định thức Gram suy biến")
        d3 = (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
              + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
        sin2 = d3 / (ww * det2)
        return Fraction(1) - sin2

    def _goc_hai_duong_cos2(self, line1: tuple[str, ...], line2: tuple[str, ...]) -> Fraction:
        """Line–line angle cos²(θ) = ⟨u,v⟩²_G / (⟨u,u⟩_G ⟨v,v⟩_G) from the chart Gram metric, independent of the kernel."""
        u, v = self._vec(*line1), self._vec(*line2)
        uu, vv = self.g(u, u), self.g(v, v)
        if uu == 0 or vv == 0:
            raise TuChoi("DEGENERATE_LINE", "đường thẳng suy biến (hai đầu mút trùng nhau)")
        return self.g(u, v) ** 2 / (uu * vv)

    def _kc2_goc_hai_duong(self, d: dict) -> Fraction:
        return self._goc_hai_duong_cos2((d["operand"]["label"], d["target"]["point"]), tuple(d["target"]["line"]))

    def _kc2_khoang_cach(self, d: dict) -> Fraction:
        p, t = d["operand"]["label"], d["target"]
        if "plane" in t:
            return self._kc2_mat(p, tuple(t["plane"][:3]))
        if "line" in t:
            o, u = self.pts[t["line"][0]], self._vec(*t["line"])
        else:
            line = self.lines[t["line_ref"]]
            o, u = (line.point.x, line.point.y, line.point.z), (line.direction.x, line.direction.y, line.direction.z)
        w = tuple(self.pts[p][i] - o[i] for i in range(3))
        return self.g(w, w) - self.g(w, u) ** 2 / self.g(u, u)

    def _kc2_do_dai(self, d: dict) -> Fraction:
        w = self._vec(d["operand"]["label"], d["target"]["point"])
        return self.g(w, w)

    def _kc2_dien_tich(self, d: dict) -> Fraction:
        q, r = d["target"]["points"]
        return self._dt2_tam_giac(d["operand"]["label"], q, r)

    def _kc2_goc_duong_mat(self, d: dict) -> Fraction:
        p, t = d["operand"]["label"], d["target"]
        return self._goc_duong_mat_cos2((p, t["point"]), tuple(t["plane"][:3]))

    def _kc2_khoang_cach_hai_duong(self, line1: tuple[str, ...], line2: tuple[str, ...]) -> Fraction:
        """Line–line distance² directly in the chart Gram metric, independent of kernel covectors."""
        u, v = self._vec(*line1), self._vec(*line2)
        uu, uv, vv = self.g(u, u), self.g(u, v), self.g(v, v)
        if uu == 0 or vv == 0:
            raise TuChoi("DEGENERATE_LINE", "đường thẳng suy biến (hai đầu mút trùng nhau)")
        w = self._vec(line1[0], line2[0])
        det2 = uu * vv - uv * uv
        if det2 == 0:
            return self.g(w, w) - self.g(w, u) ** 2 / uu
        return self._det_gram(u, v, w) / det2

    def _kc2_duong_hai_duong(self, d: dict) -> Fraction:
        gt = d.get("operand_trees") or {}
        lbl = lambda x: x["label"] if isinstance(x, dict) else x  # noqa: E731
        l1 = tuple(lbl(x) for x in gt.get("line1") or ())
        l2 = tuple(lbl(x) for x in gt.get("line2") or ())
        return self._kc2_khoang_cach_hai_duong(l1, l2)

    def _kc2_khoang_cach_duong_mat(self, d: dict) -> Fraction:
        gt = d.get("operand_trees") or {}
        ln = [x["label"] if isinstance(x, dict) else x for x in gt.get("line") or ()]
        return self._kc2_duong_mat(tuple(ln), tuple(gt["plane"][:3]))

    def kc2_dich(self, d: dict) -> Fraction:
        """Direct Gram-metric target verifier dispatched by `_KIEM_DICH` from the certified goal contract —
        independent of the chain whose measurement answered the question."""
        from .registry import GOAL_VERIFIER_TARGET, planning_contract

        ask_call = next((c for c in self.calls if c.id == d.get("ask")), None)
        if mode := d.get("mode"):
            _expected_verifier = {
                "distance_point_line": "distance",
                "distance_point_plane": "distance",
                "distance_line_plane": "distance_line_plane",
                "distance_lines": "distance_lines",
                "length": "length",
                "angle_line_plane": "angle_line_plane",
                "angle_lines": "angle_lines",
                "area": "area",
            }
            verifier = _expected_verifier.get(mode)
            if verifier is None:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"không có bộ kiểm độc lập cho chế độ {mode!r}", (d.get("ask", ""),))
            if ask_call is not None and d.get("chain"):
                ans_entry = d["chain"][-1]
                contract = planning_contract(ask_call.spec, ans_entry.get("effect"), ans_entry.get("descriptor"))
                if contract is None or contract.verifier != verifier or contract.verifier not in _KIEM_DICH:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "verifier của hợp đồng mục tiêu không khớp bộ kiểm độc lập",
                                 (ask_call.id,))
            gt = d.get("operand_trees") or {}
            lbl = lambda v: v["label"] if isinstance(v, dict) else v  # noqa: E731
            if mode == "distance_point_line":
                p = lbl(gt["point"])
                a, b = (lbl(x) for x in gt["line"])
                o, u = self.pts[a], self._vec(a, b)
                uu = self.g(u, u)
                if uu == 0:
                    raise TuChoi("DEGENERATE_LINE", "hai đầu mút của đường thẳng trùng nhau")
                w = tuple(self.pts[p][i] - o[i] for i in range(3))
                return self.g(w, w) - self.g(w, u) ** 2 / uu
            if mode == "distance_point_plane":
                return self._kc2_mat(lbl(gt["point"]), tuple(gt["plane"][:3]))
            if mode == "distance_line_plane":
                return self._kc2_khoang_cach_duong_mat(d)
            if mode == "distance_lines":
                return self._kc2_duong_hai_duong(d)
            if mode == "length":
                p1, p2 = (lbl(x) for x in gt["points"])
                w = self._vec(p1, p2)
                return self.g(w, w)
            if mode == "angle_line_plane":
                a, b = (lbl(x) for x in gt["line"])
                return self._goc_duong_mat_cos2((a, b), tuple(gt["plane"][:3]))
            if mode == "angle_lines":
                l1 = tuple(lbl(x) for x in gt["line1"])
                l2 = tuple(lbl(x) for x in gt["line2"])
                return self._goc_hai_duong_cos2(l1, l2)
            p, q, r = (lbl(x) for x in gt["polygon"])
            return self._dt2_tam_giac(p, q, r)

        # the verifier is the one whose target the certificate carries (one table with the gate); otherwise a distance
        verifier = next((v for v, keys in GOAL_VERIFIER_TARGET.items() if keys == frozenset(d["target"])), "distance")
        if ask_call is not None and d.get("chain"):
            ans_entry = d["chain"][-1]
            contract = planning_contract(ask_call.spec, ans_entry.get("effect"))
            if contract is None or contract.verifier != verifier or contract.verifier not in _KIEM_DICH:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "verifier của hợp đồng mục tiêu không khớp bộ kiểm độc lập",
                             (ask_call.id,))
        fn = _KIEM_DICH.get(verifier)
        if fn is None:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"không có bộ kiểm độc lập cho {verifier!r}", (d.get("ask", ""),))
        return fn(self, d)

    def metric(self) -> _metric.Metric:
        G2, h2 = self.G2, self.h2 or Fraction(1)
        try:
            return _metric.Metric(((G2[0][0], G2[0][1], Z), (G2[1][0], G2[1][1], Z), (Z, Z, h2)))
        except GeometryError as e:
            # The type enforces SPD. `kiem_mat_cat` already maps it inside its handler, but goal checkers call
            # `metric()` after serving, outside any handler: refuse with the code here, once, for every caller.
            raise TuChoi(e.code, f"khung toạ độ không có hình Euclid: {e}") from None


#: Independent Gram-metric verifiers keyed by goal contract `verifier` kind.
_KIEM_DICH = {
    "distance": _Dung._kc2_khoang_cach,
    "distance_line_plane": _Dung._kc2_khoang_cach_duong_mat,
    "distance_lines": _Dung._kc2_duong_hai_duong,
    "length": _Dung._kc2_do_dai,
    "area": _Dung._kc2_dien_tich,
    "angle_line_plane": _Dung._kc2_goc_duong_mat,
    "angle_lines": _Dung._kc2_goc_hai_duong,
}


#: Bậc theo độ dài của mỗi đại lượng được hỏi — đáp số với độ dài ký hiệu a là (hệ số tại a = 1) · a^bậc.
BAC_DAI_LUONG = {"ask_volume": 3, "ask_length": 1, "ask_distance_point_plane": 1, "ask_angle_line_plane": 0,
                 "ask_area": 2, "ask_angle_plane_plane": 0, "ask_distance_lines": 1, "ask_section_area": 2,
                 "ask_angle_lines": 0, "ask_volume_ratio": 0, "ask_residual_volume": 3,
                 "ask_length_ratio": 0, "ask_area_ratio": 0,
                 "ask_distance_line_plane": 1, "ask_distance_planes": 1,
                 "ask_curved_volume": 3, "ask_lateral_area": 2, "ask_surface_area": 2, "ask_radius": 1,
                 "ask_curved_section_area": 2, "ask_curved_section_radius": 1, "ask_curved_volume_ratio": 0,
                 "ask_curved_residual_volume": 3}


def _chon_phap_tuyen_mat(ps: list[V3]) -> tuple[V3, V3, V3, Vec3] | None:
    if len(ps) < 3:
        return None
    q0 = ps[0]
    for i in range(1, len(ps)):
        u = (ps[i][0] - q0[0], ps[i][1] - q0[1], ps[i][2] - q0[2])
        for j in range(i + 1, len(ps)):
            v = (ps[j][0] - q0[0], ps[j][1] - q0[1], ps[j][2] - q0[2])
            n = Vec3(*u).cross(Vec3(*v))
            if not n.is_zero():
                if any(n.dot(Vec3(q[0] - q0[0], q[1] - q0[1], q[2] - q0[2])) != 0 for q in ps[1:]):
                    return None
                return q0, u, v, n
    return None


def _kiem_mo_ta_chieu_duong(dung: _Dung, x: V3, ps: list[V3]) -> bool:
    if len(ps) != 3:
        return False
    p, a, b = ps
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ax = (x[0] - a[0], x[1] - a[1], x[2] - a[2])
    px = (x[0] - p[0], x[1] - p[1], x[2] - p[2])
    return dung.g(ab, ab) != 0 and Vec3(*ax).cross(Vec3(*ab)).is_zero() and dung.g(px, ab) == 0


def _kiem_mo_ta_chieu_mat(dung: _Dung, x: V3, ps: list[V3]) -> bool:
    if len(ps) < 4 or (mp := _chon_phap_tuyen_mat(ps[1:])) is None:
        return False
    q0, u, v, n = mp
    px = (x[0] - ps[0][0], x[1] - ps[0][1], x[2] - ps[0][2])
    return n.dot(Vec3(x[0] - q0[0], x[1] - q0[1], x[2] - q0[2])) == 0 and dung.g(px, u) == 0 and dung.g(px, v) == 0


def _kiem_mo_ta_giao_duong(_dung: _Dung, x: V3, ps: list[V3]) -> bool:
    if len(ps) != 4:
        return False
    a, b, c, d = ps
    ab = Vec3(b[0] - a[0], b[1] - a[1], b[2] - a[2])
    cd = Vec3(d[0] - c[0], d[1] - c[1], d[2] - c[2])
    return (not ab.cross(cd).is_zero()
            and Vec3(x[0] - a[0], x[1] - a[1], x[2] - a[2]).cross(ab).is_zero()
            and Vec3(x[0] - c[0], x[1] - c[1], x[2] - c[2]).cross(cd).is_zero())


def _kiem_tam_tam_giac(dung: _Dung, x: V3, ps: list[V3], loai: str) -> bool:
    """C18: x IS the orthocenter (x − P ⊥ the opposite side, for all three vertices) or the circumcenter (equidistant from
    all three) of the non-degenerate triangle ps, and lies in its plane — Gram metric, exact."""
    if len(ps) != 3:
        return False
    a, b, c = ps
    vec = lambda p, q: (q[0] - p[0], q[1] - p[1], q[2] - p[2])  # noqa: E731
    n = Vec3(*vec(a, b)).cross(Vec3(*vec(a, c)))
    if n.is_zero() or n.dot(Vec3(*vec(a, x))) != 0:
        return False
    if loai == "orthocenter":
        return all(dung.g(vec(p, x), vec(q, r)) == 0 for p, q, r in ((a, b, c), (b, c, a), (c, a, b)))
    d = [dung.g(vec(p, x), vec(p, x)) for p in ps]
    return d[0] == d[1] == d[2]


def _kiem_mo_ta_giao_mat(_dung: _Dung, x: V3, ps: list[V3]) -> bool:
    if len(ps) < 5 or (mp := _chon_phap_tuyen_mat(ps[2:])) is None:
        return False
    a, b = ps[0], ps[1]
    q0, _u, _v, n = mp
    ab = Vec3(b[0] - a[0], b[1] - a[1], b[2] - a[2])
    return (n.dot(ab) != 0
            and Vec3(x[0] - a[0], x[1] - a[1], x[2] - a[2]).cross(ab).is_zero()
            and n.dot(Vec3(x[0] - q0[0], x[1] - q0[1], x[2] - q0[2])) == 0)


#: Definitions of the unnamed points a planner `effect-chain` or `point_operand` may introduce (affine + Gram metric). A
#: description without a predicate here is not served, whatever contract proposes it.
_MO_TA = {
    "midpoint": lambda _dung, x, ps: len(ps) == 2 and ps[0] != ps[1] and all(2 * x[i] == ps[0][i] + ps[1][i] for i in range(3)),
    "centroid": lambda _dung, x, ps: (
        len(ps) == 3
        and not Vec3(ps[1][0] - ps[0][0], ps[1][1] - ps[0][1], ps[1][2] - ps[0][2]).cross(
            Vec3(ps[2][0] - ps[0][0], ps[2][1] - ps[0][1], ps[2][2] - ps[0][2])
        ).is_zero()
        and all(3 * x[i] == sum(p[i] for p in ps) for i in range(3))
    ),
    "orthogonal_projection_line": _kiem_mo_ta_chieu_duong,
    "orthogonal_projection": _kiem_mo_ta_chieu_mat,
    "intersect_line_line": _kiem_mo_ta_giao_duong,
    "intersect_line_plane": _kiem_mo_ta_giao_mat,
    "orthocenter": lambda dung, x, ps: _kiem_tam_tam_giac(dung, x, ps, "orthocenter"),
    "circumcenter": lambda dung, x, ps: _kiem_tam_tam_giac(dung, x, ps, "circumcenter"),
}


def _binh_phuong(v: Any) -> Fraction | None:
    from app.simulation.geometry.radical import Radical

    if isinstance(v, Radical):
        return None if getattr(v, "mu", 0) else Fraction(v.he) ** 2 * v.can
    return Fraction(v) ** 2 if isinstance(v, (int, Fraction)) else None


#: Thiết diện suy biến do kernel phát hiện khi thực thi — từ chối bằng chính mã ấy, không gộp vào ENGINE_EXECUTION_FAILED.
_MA_THIET_DIEN_SUY_BIEN = {"PLANE_DOES_NOT_CUT", "PLANE_TOUCHES_VERTEX", "PLANE_TOUCHES_EDGE"}
_MU = {1: "", 2: "²", 3: "³"}


def _labels(c: LoiGoi) -> set[str]:
    from .registry import nhan_cua_loi_goi

    return nhan_cua_loi_goi(c)


def dinh_dang(x: Any) -> str:
    """Số chính xác của kernel → chuỗi hiển thị (`4√3`, `12/5`, `√14`)."""
    from app.simulation.geometry.radical import Radical

    if isinstance(x, Radical):
        he, can = Fraction(x.he), x.can
        pi = "π" if getattr(x, "mu", 0) else ""
        dau = "-" if he < 0 else ""
        he = abs(he)
        tu = "" if he.numerator == 1 else str(he.numerator)
        tu = tu or ("1" if can == 1 and not pi else "")          # π with a rational coefficient (b = 1): "45π", not "45π√1"
        return f"{dau}{tu}{pi}" + (f"√{can}" if can != 1 else "") + (f"/{he.denominator}" if he.denominator != 1 else "")
    if isinstance(x, (int, Fraction)):
        return str(Fraction(x))
    raise TypeError(f"không phải số chính xác: {type(x).__name__}")


def _kiem_tren_hinh(dung: "_Dung"):
    """Kiểm MỘT mệnh đề (lời gọi dạng dict, chưa qua cổng nguồn) trên hình đã dựng — dùng cho điều phải chứng minh và mệnh đề
    phủ định của nhánh B. Không dựng thêm gì; điểm/khối chưa có ⇒ None (không kiểm được), không đoán."""
    def kiem(call: dict) -> bool | None:
        try:
            (c,) = doc_ke_hoach({"calls": [call]})
            if c.spec.kind in ("ask", "escape"):            # câu hỏi / mệnh đề ngoài thư viện: không có gì để kiểm
                return None
            return dung._dung_khong(c)
        except (TuChoi, KeyError, ZeroDivisionError):
            return None
    return kiem


def _don_vi(calls: tuple[LoiGoi, ...]) -> str | None:
    """Độ dài ký hiệu theo ngữ cảnh thứ nguyên: mọi đại lượng có thứ nguyên quy về duy nhất một tham số độ dài L¹
    (ví dụ `a`, `x`) ⇒ trả ký hiệu đó; tất cả là số ⇒ `None`; trộn số với ký hiệu hoặc xung đột thứ nguyên ⇒ từ chối."""
    entries = _muc_dai_luong_cua_goi(calls)
    if not entries:
        return None
    try:
        plan = SymbolEnvironment.bind_slots(entries, allow_unit=False)
        goal_degs = [_BAC_HAM_HOI_TAT_CA[c.fn] for c in calls if c.fn in _BAC_HAM_HOI_TAT_CA]
        if goal_degs:
            plan.check_goal_admissibility(goal_degs, target_invariant=all(d == 0 for d in goal_degs))
    except ExprDimensionError as e:
        raise TuChoi("INCONSISTENT_FACTS", e.message, tuple(sorted({it.call_id for it in entries}))) from None
    except ExprDomainError as e:
        cids = tuple(sorted({it.call_id for it in entries}))
        if e.code == "NON_HOMOGENEOUS_LENGTHS":
            raise TuChoi("NON_HOMOGENEOUS_LENGTHS", e.message, cids) from None
        if e.code == "EXACT_DOMAIN_EXCEEDED":
            raise TuChoi("EXACT_DOMAIN_EXCEEDED", e.message, cids) from None
        if e.code == "UNGROUNDED_SYMBOL":
            raise TuChoi("UNGROUNDED_VALUE", e.message, cids) from None
        if e.code == "NON_POSITIVE_QUANTITY":
            raise TuChoi("NON_POSITIVE_LENGTH", e.message, cids) from None
        raise TuChoi("INCONSISTENT_FACTS", e.message, cids) from None
    except ExprParseError as e:
        raise TuChoi("SCHEMA_INVALID", e.message, tuple(sorted({it.call_id for it in entries}))) from None
    return plan.length_unit_symbol


def _hien_thi_ky_hieu(x: Any, bac: int, ky_hieu: str) -> str:
    """hệ số · a^bậc → `a³√2/3`, `a√21/7`, `16a³`, `2πa³` (π kept: a curved measure)."""
    from app.simulation.geometry.radical import Radical

    he, can = (Fraction(x.he), x.can) if isinstance(x, Radical) else (Fraction(x), 1)
    pi = "π" if isinstance(x, Radical) and getattr(x, "mu", 0) else ""
    tu = "" if he.numerator == 1 else str(he.numerator)
    return f"{tu}{pi}{ky_hieu}{_MU[bac]}" + (f"√{can}" if can != 1 else "") + (f"/{he.denominator}" if he.denominator != 1 else "")


#: Ask on a solid of revolution → (IR quantity, answer degree). `ask_surface_area` of a cylinder / cone is composed below.
_HOI_CONG = {"ask_curved_volume": ("volume", 3), "ask_lateral_area": ("lateral_area", 2),
             "ask_surface_area": ("area", 2), "ask_radius": ("radius", 1)}


def _kich_thuoc_cong(k: LoiGoi, segs: list[LoiGoi], kc: Any) -> tuple[Fraction, Fraction | None, str | None, list[dict]]:
    """(r², h², length unit, derivation steps) of ONE solid of revolution, solved EXACTLY from what the source states. The
    canonical figure fixes three named points: centre O, top/apex T on the axis (|OT| = h), rim A on the base circle
    (|OA| = r, OA ⊥ OT) — so every stated length among {O, T, A} is ONE linear equation in (r², h²): radius, OA → r²;
    height, OT → h²; TA → r² + h² (the slant of a cone). Unknown ⇒ `MISSING_DIMENSION`; any two that disagree, or a
    non-positive solution ⇒ `INCONSISTENT_FACTS` — never a pick. A length between other points has no certificate here."""
    a = k.args
    roles = {frozenset((a.center, a.rim)): (1, 0), frozenset((a.center, a.top)): (0, 1), frozenset((a.top, a.rim)): (1, 1)}
    eqs: list[tuple[tuple[int, int], tuple[Fraction, bool], str]] = []
    if a.radius:
        eqs.append(((1, 0), doc_so(a.radius), k.id))
    if a.height:
        eqs.append(((0, 1), doc_so(a.height), k.id))
    for s in segs:
        role = roles.get(frozenset(s.args.segment)) if None not in (a.top, a.rim) or not kc.co_truc else None
        if not kc.co_truc and frozenset(s.args.segment) != frozenset((a.center, a.rim)):
            role = None
        if role is None:
            raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{s.id}: đoạn {''.join(s.args.segment)} không nối tâm, đỉnh/tâm đáy "
                         f"trên và điểm trên vành của {a.solid}", (s.id,))
        eqs.append((role, doc_so(s.args.value), s.id))
    if len({has_a for _r, (_v, has_a), _i in eqs}) > 1:
        raise TuChoi("NON_HOMOGENEOUS_LENGTHS", "độ dài vừa có vừa không có ký hiệu a", tuple(i for *_x, i in eqs))
    unit = eqs[0][1][1][0][0] if eqs and eqs[0][1][1] else None
    r2 = next((v for (x, y), (v, _a), _i in eqs if (x, y) == (1, 0)), None)
    h2 = next((v for (x, y), (v, _a), _i in eqs if (x, y) == (0, 1)), None)
    steps = []
    for (x, y), (v, _a), i in eqs:          # TA² = r² + h²: derive whichever one is still unknown
        if (x, y) == (1, 1) and (r2 is None) != (h2 is None):
            if r2 is None:
                r2 = v - h2
                steps.append({"step": "derive_dimension", "object": "radius", "rule": "pythagoras_axis_rim",
                              "calls": [i], "value_sq": str(r2), "note": f"{a.center}{a.rim}² = {a.top}{a.rim}² − {a.center}{a.top}²"})
            else:
                h2 = v - r2
                steps.append({"step": "derive_dimension", "object": "height", "rule": "pythagoras_axis_rim",
                              "calls": [i], "value_sq": str(h2), "note": f"{a.center}{a.top}² = {a.top}{a.rim}² − {a.center}{a.rim}²"})
    need_h = kc.co_truc
    if r2 is None or (need_h and h2 is None):
        raise TuChoi("MISSING_DIMENSION", f"{k.id}: thiếu {'bán kính' if r2 is None else 'chiều cao'} của {a.solid}", (k.id,))
    if r2 <= 0 or (need_h and h2 <= 0):
        raise TuChoi("INCONSISTENT_FACTS", f"{k.id}: kích thước suy ra không dương (r² = {r2}, h² = {h2})",
                     tuple(i for *_x, i in eqs))
    for (x, y), (v, _a), i in eqs:          # every stated length holds EXACTLY on the solved figure
        if x * r2 + y * (h2 or 0) != v:
            raise TuChoi("INCONSISTENT_FACTS", f"{i}: độ dài đã cho mâu thuẫn với bán kính / chiều cao của {a.solid}", (i,))
    return r2, (h2 if need_h else None), unit, steps


def _chung_chi_cong(kc: Any, q: str, r2: Fraction, h2: Fraction | None) -> Any:
    """INDEPENDENT closed form of an asked quantity, written from the geometry (not from `geometry/curved.py`'s formulas)
    and chosen by `KHOI_CONG` attributes, never by a kind name. No axis (a sphere): S = 4πr², V = 4πr³/3. With an axis:
    V = base · h, scaled by 1/3 when it ends in an apex (Cavalieri); the lateral surface unrolls to a rectangle 2πr × h, or
    to a sector πr·l with l = √(r² + h²) under an apex; S_tp adds one base under an apex, two otherwise. A sum of unlike
    terms is outside the exact domain ⇒ `RadicalDomainError` (the caller refuses)."""
    from app.simulation.geometry.radical import PI_EXPONENT_DOMAIN, add, multiply, radical, sqrt_rational, times_rational

    assert PI_EXPONENT_DOMAIN == (0, 1)
    pi, r = radical(1, 1, 1), sqrt_rational(r2)
    if q == "radius":
        return r
    if not kc.co_truc:
        return times_rational(pi, 4 * r2) if q == "area" else times_rational(multiply(pi, r), Fraction(4, 3) * r2)
    apex, h = kc.vai_dinh == "đỉnh", sqrt_rational(h2)
    if q == "volume":
        return times_rational(multiply(pi, h), r2 / (3 if apex else 1))
    side = multiply(pi, multiply(r, sqrt_rational(r2 + h2))) if apex else times_rational(multiply(pi, multiply(r, h)), 2)
    if q == "lateral_area":
        return side
    return add(side, times_rational(pi, r2 * (1 if apex else 2)))


#: A goal on a part of the solid of revolution → its answer degree (registry /24).
_HOI_PHAN_CONG = {"ask_curved_section_area": 2, "ask_curved_section_radius": 1, "ask_curved_volume_ratio": 0,
                  "ask_curved_residual_volume": 3}


def _dung_phan_cong(k: LoiGoi, kc: Any, secs: list[LoiGoi], subs: list[LoiGoi], phan: list[LoiGoi], r2: Fraction,
                    h2: Fraction | None, unit: str | None, solid: str, top: str | None, problem_text: str, decl: Any,
                    stmts: list, trace: list, pts: dict) -> tuple[dict, dict, set, list]:
    """Sections, the small cone and their asks for ONE axial solid of revolution (engine /16), on existing IR only:
    a parallel section is the plane z = d intersected by the KERNEL (`intersect_plane_curved`); an axial section is the
    polygon through the axis (rectangle 2r × h, or triangle with apex); the small cone is built by the kernel from the apex,
    the section circle's centre and the radius the kernel MEASURES on that circle. A ratio is certified by
    cross-multiplication (q·V₁ − p·V₂ = 0, the polyhedral `ask_volume_ratio` mechanism), a remaining volume by subtraction.
    Every answer has an independent similarity certificate (k = (h − d)/h: r' = k·r, V' = k³·V). Returns (asks → result var,
    certificates, targets, post-execution checks)."""
    from app.simulation.geometry.radical import radical, sqrt_rational, times_rational

    pi, r = radical(1, 1, 1), sqrt_rational(r2)
    h = sqrt_rational(h2) if h2 is not None else None
    apex = kc.vai_dinh == "đỉnh"
    if (secs or subs) and not (isinstance(r, Fraction) and (isinstance(h, Fraction) or not kc.co_truc)):
        raise TuChoi("CURVED_SECTION_OUTSIDE_V1_CLOSURE", f"{k.id}: thiết diện cần bán kính và chiều cao hữu tỉ", (k.id,))
    taken = set(nhan_cua_de(problem_text)) | {x for x in (k.args.center, k.args.top, k.args.rim) if x}

    def fresh(stem: str) -> str:
        for cand in (stem, *(f"{stem}{i}" for i in range(1, 50))):
            if cand not in taken:
                taken.add(cand)
                return cand
        raise TuChoi("AUXILIARY_LABEL_COLLISION", f"{k.id}: hết nhãn điểm phụ", (k.id,))

    def point(stem: str, xyz: tuple, why: str) -> str:
        lab = fresh(stem)
        trace.append({"step": "place_point", "object": lab, "rule": why, "binding": "AUXILIARY", "provenance": "DERIVED",
                      "calls": [k.id]})
        return decl(ir_name(lab), "point3", [str(x) for x in xyz])

    info: dict[str, dict] = {}            # section id → {"var", "z", "k", "kind"}
    kiem: list = []
    for c in secs:
        s = c.args
        if s.kind == "axial_section":
            rim = ir_name(k.args.rim) if k.args.rim else point("A", (r, 0, 0), "axial_section: rim point on the axis plane")
            opp = point("B", (-r, 0, 0), "axial_section: diametrically opposite rim point")
            if apex:
                tip = top or point(k.args.top or "S", (0, 0, h), "axial_section: apex")
                verts = [tip, rim, opp]
            else:
                verts = [rim, opp, point("B'", (-r, 0, h), "axial_section: top rim"),
                         point("A'", (r, 0, h), "axial_section: top rim")]
            var = decl("td_" + ir_name(s.section), "polygon3")
            mp = decl("mp_td_" + ir_name(c.id), "plane3")          # the plane through the axis, named as declared
            stmts += [{"kind": "construct_plane", "target_var": mp, "through": verts[:3], "label": f"({s.plane or 'α'})"},
                      {"kind": "construct_polygon", "target_var": var, "vertices": verts, "label": "Thiết diện qua trục"}]
            trace.append({"step": "construct_section", "object": s.section, "rule": "axial_section", "calls": [c.id],
                          "note": "mặt phẳng chứa trục cắt khối theo " + ("tam giác cân" if apex else "hình chữ nhật")})
            info[s.section] = {"var": var, "kind": "axial"}
            kiem.append(("axis", mp, [(Fraction(0), Fraction(0), Fraction(0)), (Fraction(0), Fraction(0), h)]))
            continue
        if s.kind == "parallel_to_axis_at_distance":    # a cylinder, axis Oz: the plane x = d cuts the rectangle ABB'A'
            if apex:
                raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{c.id}: mặt phẳng song song với trục hình nón cắt theo một "
                             "nhánh hypebol — ngoài phạm vi", (c.id,))
            d2, has_a = doc_so(s.distance)
            if (((unit, 1),) != (has_a or ()) if unit else bool(has_a)):
                raise TuChoi("NON_HOMOGENEOUS_LENGTHS", f"{c.id}: khoảng cách và kích thước khối khác đơn vị", (c.id,))
            dd = sqrt_rational(d2)
            if not isinstance(dd, Fraction):
                raise TuChoi("CURVED_SECTION_OUTSIDE_V1_CLOSURE", f"{c.id}: khoảng cách tới trục phải hữu tỉ", (c.id,))
            if dd <= 0:
                raise TuChoi("NON_POSITIVE_LENGTH", f"{c.id}: mặt phẳng cách trục 0 là mặt phẳng qua trục", (c.id,))
            if dd > r:
                raise TuChoi("CURVED_PLANE_DOES_NOT_CUT", f"{c.id}: mặt phẳng cách trục {dd} > R = {r}: không cắt hình trụ", (c.id,))
            if dd == r:
                raise TuChoi("CURVED_PLANE_TANGENT", f"{c.id}: mặt phẳng cách trục đúng R: tiếp xúc mặt trụ theo một đường "
                             "sinh, không có thiết diện", (c.id,))
            half = sqrt_rational(r2 - dd * dd)                  # HA = HB = √(R² − d²): the chord AB of the base circle
            if not isinstance(half, Fraction):
                raise TuChoi("CURVED_SECTION_OUTSIDE_V1_CLOSURE", f"{c.id}: nửa dây cung √(R² − d²) phải hữu tỉ", (c.id,))
            ctr = ir_name(k.args.center) if k.args.center else point("O", (0, 0, 0), "parallel_to_axis: centre of the base")
            foot = point("H", (dd, 0, 0), "parallel_to_axis: foot of the perpendicular from the axis to the plane")
            verts = [point("A", (dd, -half, 0), "parallel_to_axis: chord end on the lower base"),
                     point("B", (dd, half, 0), "parallel_to_axis: chord end on the lower base")]
            verts += [point("B'", (dd, half, h), "parallel_to_axis: generatrix through B"),
                      point("A'", (dd, -half, h), "parallel_to_axis: generatrix through A")]
            var = decl("td_" + ir_name(s.section), "polygon3")
            mp = decl("mp_td_" + ir_name(c.id), "plane3")
            oh = decl("kc_truc_" + ir_name(c.id), "segment3")
            stmts += [{"kind": "construct_plane", "target_var": mp, "through": verts[:3], "label": f"({s.plane or 'α'})"},
                      {"kind": "construct_polygon", "target_var": var, "vertices": verts, "label": "Thiết diện song song với trục"},
                      # OH after the chord AB exists: H is its midpoint, OH the axis-to-plane distance witness
                      {"kind": "construct_segment", "target_var": oh, "endpoint_a": ctr, "endpoint_b": foot}]
            trace.append({"step": "construct_section", "object": s.section, "rule": "cylinder_parallel_to_axis", "calls": [c.id],
                          "plane_distance": str(dd), "note": "OH ⊥ AB tại trung điểm H, OH = d ⇒ AB = 2√(R² − d²); "
                                                              "thiết diện là hình chữ nhật ABB'A' cao h"})
            info[s.section] = {"var": var, "kind": "parallel_axis", "area": 2 * half * h}
            # the plane contains the line x = d parallel to the axis: every point of it is at distance d from the axis
            kiem.append(("parallel_axis", mp, [(dd, Fraction(0), Fraction(0)), (dd, Fraction(0), h)]))
            continue
        if s.kind in ("at_distance_from_center", "through_center"):     # a sphere: centre at the origin, plane z = d
            if s.distance is None:
                z = Fraction(0)
            else:
                d2, has_a = doc_so(s.distance)
                if (((unit, 1),) != (has_a or ()) if unit else bool(has_a)):
                    raise TuChoi("NON_HOMOGENEOUS_LENGTHS", f"{c.id}: khoảng cách và kích thước khối khác đơn vị", (c.id,))
                z = sqrt_rational(d2)
                if not isinstance(z, Fraction):
                    raise TuChoi("CURVED_SECTION_OUTSIDE_V1_CLOSURE", f"{c.id}: khoảng cách cắt phải hữu tỉ", (c.id,))
            if z > r:
                raise TuChoi("CURVED_PLANE_DOES_NOT_CUT", f"{c.id}: mặt phẳng cách tâm {z} > R = {r}: không cắt mặt cầu", (c.id,))
            if z == r:
                raise TuChoi("CURVED_PLANE_TANGENT", f"{c.id}: mặt phẳng cách tâm đúng R: tiếp xúc tại một điểm, không có "
                             "đường tròn", (c.id,))
            rsq = r2 - z * z                          # r'² = R² − d², the independent closed form of the certificate
            mp = decl("mp_td_" + ir_name(c.id), "plane3")
            var = decl("td_" + ir_name(s.section), "circle3")
            stmts += [{"kind": "construct_plane_from_equation", "target_var": mp, "a": 0, "b": 0, "c": 1, "d": str(-z),
                       "label": f"({s.plane or 'α'})"},
                      {"kind": "assign", "target_var": var, "expr": {"kind": "intersect_plane_curved", "solid": solid, "plane": mp}}]
            trace.append({"step": "construct_section", "object": s.section, "rule": "sphere_plane_at_distance", "calls": [c.id],
                          "plane_distance": str(z), "note": "r'² = R² − d² (tâm đường tròn là hình chiếu của tâm cầu)"})
            info[s.section] = {"var": var, "z": z, "k": None, "rsq": rsq, "kind": "circle", "centre": None, "point": None}
            kiem.append(("circle", var, ((Fraction(0), Fraction(0), z), rsq)))
            continue
        if s.kind in ("parallel_to_base_at_distance", "parallel_to_base_at_apex_distance"):
            d2, has_a = doc_so(s.distance)
            if (((unit, 1),) != (has_a or ()) if unit else bool(has_a)):
                raise TuChoi("NON_HOMOGENEOUS_LENGTHS", f"{c.id}: khoảng cách và kích thước khối khác đơn vị", (c.id,))
            d_val = sqrt_rational(d2)
            if not isinstance(d_val, Fraction):
                raise TuChoi("CURVED_SECTION_OUTSIDE_V1_CLOSURE", f"{c.id}: khoảng cách cắt phải hữu tỉ", (c.id,))
            if s.kind == "parallel_to_base_at_apex_distance":
                if not apex:
                    raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: khoảng cách từ đỉnh chỉ có nghĩa với khối có đỉnh", (c.id,))
                if d_val <= 0:
                    raise TuChoi("NON_POSITIVE_LENGTH", f"{c.id}: khoảng cách cắt phải dương", (c.id,))
                z = h - d_val
            else:
                z = d_val
        else:                             # through the midpoint of the axis: ratio = distance from the apex / height
            if not apex:
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: tỉ số từ đỉnh chỉ có nghĩa với khối có đỉnh", (c.id,))
            z = (1 - Fraction(s.ratio)) * h
        if z > h or z < 0:
            raise TuChoi("CURVED_PLANE_DOES_NOT_CUT", f"{c.id}: mặt phẳng cách đáy {z} nằm ngoài khối (h = {h})", (c.id,))
        if z == h and apex:
            raise TuChoi("CURVED_PLANE_TANGENT", f"{c.id}: mặt phẳng qua đỉnh chỉ chạm khối tại một điểm", (c.id,))
        if z in (0, h):
            raise TuChoi("CURVED_SECTION_IS_A_BASE", f"{c.id}: mặt phẳng trùng một mặt đáy, không phải thiết diện", (c.id,))
        kk = (h - z) / h if apex else Fraction(1)
        mp = decl("mp_td_" + ir_name(c.id), "plane3")
        var = decl("td_" + ir_name(s.section), "circle3")
        stmts += [{"kind": "construct_plane_from_equation", "target_var": mp, "a": 0, "b": 0, "c": 1, "d": str(-z),
                   "label": f"({s.plane or 'α'})"},
                  {"kind": "assign", "target_var": var, "expr": {"kind": "intersect_plane_curved", "solid": solid, "plane": mp}}]
        trace.append({"step": "construct_section", "object": s.section, "rule": "parallel_to_base", "calls": [c.id],
                      "plane_height": str(z), "note": "mặt phẳng song song đáy cắt khối theo một đường tròn"})
        if apex:
            trace.append({"step": "derive_dimension", "object": s.section, "rule": "similar_cones", "calls": [c.id],
                          "ratio": str(kk), "note": "r' / r = (h − d) / h (hai tam giác đồng dạng qua trục)"})
        if s.point:                                 # the named point on the axis IS the section circle's centre
            if s.point in pts:
                raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: {s.point} đã là một điểm khác của khối", (c.id,))
            taken.add(s.point)
            pts[s.point] = (Fraction(0), Fraction(0), z)    # kernel cross-checked with the solid's named points
            centre_var = decl(ir_name(s.point), "point3", ["0", "0", str(z)])
            trace.append({"step": "place_point", "object": s.point, "rule": "point_on_axis_at_ratio", "calls": [c.id],
                          "provenance": "SOURCE_NAMED"})
        else:
            centre_var = None
        info[s.section] = {"var": var, "z": z, "k": kk, "kind": "circle", "centre": centre_var, "point": s.point}
        kiem.append(("circle", var, ((Fraction(0), Fraction(0), z), r2 * kk * kk)))
    vol = times_rational(multiply_pi_r2_h(pi, r2, h), Fraction(1, 3) if apex else Fraction(1)) if h is not None else None
    nho: dict[str, dict] = {}
    for c in subs:
        s, sec = c.args, info.get(c.args.section)
        if not apex or sec is None or sec["kind"] != "circle":
            raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{c.id}: khối con chỉ là nón nhỏ trên thiết diện song song đáy", (c.id,))
        centre = sec["centre"] or point("I", (0, 0, sec["z"]), "small cone: centre of the section circle on the axis")
        rr = decl("rr_" + ir_name(c.id), "float")
        small = decl("khoi_" + ir_name(s.derived), "curved_solid")
        hs = None if top else decl("hs_" + ir_name(c.id), "float", str(h - sec["z"]))
        stmts += [{"kind": "assign", "target_var": rr, "expr": {"kind": "measure", "quantity": "radius", "of": sec["var"]}},
                  {"kind": "construct_curved_solid", "target_var": small, "curved_kind": kc.kind, "anchor": centre,
                   "apex_or_top": top, "rim_point": None, "radius": rr, "height": hs, "label": "Khối nón nhỏ"}]
        trace.append({"step": "construct_subsolid", "object": s.derived, "rule": "cone_cut_by_parallel_plane",
                      "calls": [c.id], "parts": [sec["var"], rr], "note": "đỉnh của nón ban đầu + đường tròn thiết diện"})
        nho[s.derived] = {"var": small, "k": sec["k"]}
    hoi, cert, muc = {}, {}, set()
    for c in phan:
        kq = decl("kq_" + ir_name(c.id), "float")
        if c.fn in ("ask_curved_section_area", "ask_curved_section_radius"):
            sec = info.get(c.args.section)
            if sec is None or (c.fn == "ask_curved_section_radius" and sec["kind"] != "circle"):
                raise TuChoi("CURVED_MEASURE_UNDEFINED", f"{c.id}: đại lượng này không có trên thiết diện đã dựng", (c.id,))
            q = "area" if c.fn == "ask_curved_section_area" else "radius"
            stmts.append({"kind": "assign", "target_var": kq, "expr": {"kind": "measure", "quantity": q, "of": sec["var"]}})
            if sec["kind"] == "axial":
                cert[c.id] = r * h if apex else 2 * r * h
            elif sec["kind"] == "parallel_axis":       # AB · h with AB = 2√(R² − d²), the closed form, never the kernel's
                cert[c.id] = sec["area"]
            elif sec.get("rsq") is not None:          # a sphere section: r' = √(R² − d²), S = π(R² − d²)
                cert[c.id] = sqrt_rational(sec["rsq"]) if q == "radius" else times_rational(pi, sec["rsq"])
            else:
                cert[c.id] = times_rational(r, sec["k"]) if q == "radius" else times_rational(pi, r2 * sec["k"] ** 2)
            muc |= {sec["var"]}
        else:
            ids = {k.id: (solid, Fraction(1)), **{d: (v["var"], v["k"] ** 3) for d, v in nho.items()}}
            if c.args.first not in ids or c.args.second not in ids or vol is None:
                raise TuChoi("UNKNOWN_SOLID", f"{c.id}: hai khối của câu hỏi phải là nón ban đầu và nón nhỏ", (c.id,))
            (v1, f1), (v2, f2) = ids[c.args.first], ids[c.args.second]
            m1, m2 = decl("v1_" + ir_name(c.id), "float"), decl("v2_" + ir_name(c.id), "float")
            stmts += [{"kind": "assign", "target_var": m1, "expr": {"kind": "measure", "quantity": "volume", "of": v1}},
                      {"kind": "assign", "target_var": m2, "expr": {"kind": "measure", "quantity": "volume", "of": v2}}]
            if c.fn == "ask_curved_volume_ratio":
                ratio = f1 / f2
                pq, qq = ratio.numerator, ratio.denominator
                cross = {"kind": "arith", "op": "-",
                         "left": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": qq}, "right": {"kind": "var", "name": m1}},
                         "right": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": pq}, "right": {"kind": "var", "name": m2}}}
                stmts.append({"kind": "assign", "target_var": kq,
                              "expr": {"kind": "arith", "op": "+", "left": cross, "right": {"kind": "literal", "value": str(ratio)}}})
                cert[c.id] = ratio
                trace.append({"step": "compose_quantity", "object": c.id, "rule": "volume_ratio = (h'/h)³ (similar cones)",
                              "calls": [c.id], "parts": [m1, m2], "note": "tỉ số chiều dài k, tỉ số thể tích k³"})
            else:
                stmts.append({"kind": "assign", "target_var": kq, "expr": {"kind": "arith", "op": "-",
                              "left": {"kind": "var", "name": m1}, "right": {"kind": "var", "name": m2}}})
                cert[c.id] = times_rational(vol, f1 - f2)
                if f1 - f2 <= 0:
                    raise TuChoi("NON_POSITIVE_RESIDUAL_VOLUME", f"{c.id}: phần còn lại không dương", (c.id,))
                trace.append({"step": "compose_quantity", "object": c.id, "rule": "residual = V − V_small",
                              "calls": [c.id], "parts": [m1, m2]})
        hoi[c.id] = kq
        muc |= {kq}
    return hoi, cert, muc, kiem


def multiply_pi_r2_h(pi: Any, r2: Fraction, h: Any) -> Any:
    """π·r²·h, exact (an independent closed form for the certificate; never the kernel's formula)."""
    from app.simulation.geometry.radical import multiply, times_rational
    return times_rational(multiply(pi, h), r2)


def _dung_cong(calls: tuple[LoiGoi, ...], problem_text: str) -> KetQuaTuyen:
    """A plan of ONE solid of revolution (curved slice, engine /15): the same Source Gate (already run), IR validator,
    interpreter and exact kernel as every plan — only the LAYOUT differs: a canonical pose (centre at the origin, axis z)
    instead of a polygon chart. Dimensions are solved exactly (`_kich_thuoc_cong`); every answer is the executed kernel
    value AND equals an independent closed form (`_chung_chi_cong`), or the plan is refused."""
    from app.simulation.geometry.radical import RadicalDomainError, display, sqrt_rational
    from app.simulation.semantic_program.interpreter import SemanticProgramInterpreter
    from app.simulation.semantic_program.validator import validate_semantic_program

    (k,) = [c for c in calls if c.fn == "curved_solid"]
    a = k.args
    segs = [c for c in calls if c.fn == "segment_length"]
    asks = [c for c in calls if c.fn in _HOI_CONG]
    secs = [c for c in calls if c.fn == "curved_section"]
    subs = [c for c in calls if c.fn == "curved_subsolid"]
    phan = [c for c in calls if c.fn in _HOI_PHAN_CONG]
    if lac := [c.id for c in calls if c is not k and c not in (*segs, *asks, *secs, *subs, *phan)]:
        raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{lac}: lời gọi chưa có quan hệ đã chứng nhận với khối tròn xoay", tuple(lac))
    from app.simulation.geometry import curved as CV

    kc = CV.KHOI_CONG[CV.LOAI_TU_NGUON[a.kind]]          # every per-kind fact comes from the kernel's ONE table
    # a top / apex only with an axis; an unnamed centre only when the source names NO point (the kernel's canonical pose)
    apex_only_cone = a.center is None and a.top is not None and a.rim is None and kc.co_truc and kc.vai_dinh == "đỉnh"
    if (a.top is not None and not kc.co_truc) or (a.center is None and (a.top or a.rim) and not apex_only_cone):
        raise TuChoi("MALFORMED_CURVED_SOLID", f"{k.id}: điểm {a.top or a.rim} không có vai trò trong "
                     f"{kc.danh_tu.lower()} đã khai", (k.id,))
    r2, h2, unit, steps = _kich_thuoc_cong(k, segs, kc)
    r, h = sqrt_rational(r2), (sqrt_rational(h2) if h2 is not None else None)
    pose_rule = "canonical_axis_z" if kc.co_truc else "canonical_origin_center"
    pose_note = (f"{f'tâm {a.center}' if a.center else 'tâm'} tại gốc"
                 + (", trục là Oz" if kc.co_truc else "")
                 + " — một lựa chọn hệ quy chiếu, không phải dữ kiện")
    trace = [{"step": "choose_pose", "object": a.solid, "rule": pose_rule, "calls": [k.id],
              "provenance": "LAYOUT_DERIVED", "note": pose_note}, *steps]
    decls, stmts, pts = [], [], ({a.center: (Fraction(0),) * 3} if a.center else {})

    def decl(name: str, mtype: str, init: Any = None, source_fact_id: str | None = None) -> str:
        entry: dict[str, Any] = {"name": name, "type": mtype, "initial_value": init}
        if source_fact_id:
            entry["source_fact_id"] = source_fact_id
        decls.append(entry)
        return name
    o = decl(ir_name(a.center), "point3", [0, 0, 0]) if a.center else None
    top = rim = rad = hgt = None
    if a.top and not apex_only_cone and isinstance(h, Fraction):
        top, pts[a.top] = decl(ir_name(a.top), "point3", [0, 0, str(h)]), (Fraction(0), Fraction(0), h)
    if a.rim and isinstance(r, Fraction):
        rim, pts[a.rim] = decl(ir_name(a.rim), "point3", [str(r), 0, 0]), (r, Fraction(0), Fraction(0))
    if rim is None:
        rad = decl("R_" + ir_name(k.id), "float", display(r), source_fact_id=k.id)
    if h is not None and top is None:
        hgt = decl("h_" + ir_name(k.id), "float", display(h), source_fact_id=k.id)
    solid = decl("khoi_" + ir_name(k.id), "curved_solid")
    ten = kc.danh_tu if kc.co_truc else kc.ten_mat_cong.capitalize()        # "Hình trụ", "Hình nón", "Mặt cầu"
    stmts.append({"kind": "construct_curved_solid", "target_var": solid,
                  "curved_kind": kc.kind, "anchor": o,
                  "apex_or_top": top, "rim_point": rim, "radius": rad, "height": hgt,
                  "label": ten + ("" if a.solid == "()" else f" {a.solid}") + (f" đỉnh {a.top}" if apex_only_cone else ("" if kc.co_truc or not a.center else f" tâm {a.center}"))})
    trace.append({"step": "construct_solid", "object": a.solid, "rule": kc.kind, "calls": [k.id], "source_named": a.solid != "()"})
    hoi, tra, chinh_xac, muc_tieu, cert = {}, {}, {}, {solid}, {}
    for c in asks:
        q, bac = _HOI_CONG[c.fn]
        if c.args.solid != a.solid:
            raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {c.args.solid!r} không phải {a.solid}", (c.id,))
        if q == "lateral_area" and not kc.co_truc:
            raise TuChoi("CURVED_MEASURE_UNDEFINED", f"{c.id}: mặt cầu không có diện tích xung quanh", (c.id,))
        if q == "area" and kc.co_truc and not any("toàn phần" in chuan_hoa_vi(x) for x in c.quotes):
            raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: diện tích của {ten.lower()} phải là xung quanh hay toàn phần — "
                         "đề không nói rõ", (c.id,))
        try:
            cert[c.id] = _chung_chi_cong(kc, q, r2, h2)
        except RadicalDomainError:
            raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{c.id}: đáp số là tổng hai số hạng căn khác loại, ngoài miền số chính xác "
                         "a·π·√b — không làm tròn", (c.id,)) from None
        kq = decl("kq_" + ir_name(c.id), "float")
        if q == "area" and kc.co_truc:         # S_tp = S_xq + (1 | 2)·S_đáy: lateral area + base circle(s)
            mp, day = decl("mp_day_" + ir_name(k.id), "plane3"), decl("day_" + ir_name(k.id), "circle3")
            xq, sd = decl("sxq_" + ir_name(c.id), "float"), decl("sday_" + ir_name(c.id), "float")
            stmts += [{"kind": "construct_plane_from_equation", "target_var": mp, "a": 0, "b": 0, "c": 1, "d": 0,
                       "label": f"Mặt phẳng đáy ({a.center})" if a.center else "Mặt phẳng đáy"},
                      {"kind": "assign", "target_var": day, "expr": {"kind": "intersect_plane_curved", "solid": solid, "plane": mp}},
                      {"kind": "assign", "target_var": xq, "expr": {"kind": "measure", "quantity": "lateral_area", "of": solid}},
                      {"kind": "assign", "target_var": sd, "expr": {"kind": "measure", "quantity": "area", "of": day}},
                      {"kind": "assign", "target_var": kq, "expr": {"kind": "arith", "op": "+", "left": {"kind": "var", "name": xq},
                       "right": {"kind": "arith", "op": "*", "left": {"kind": "literal", "value": 1 if kc.vai_dinh == "đỉnh" else 2},
                                 "right": {"kind": "var", "name": sd}}}}]
            # the parts are intermediates, not answers: only the asked total is a target the learner reads as the result
            trace.append({"step": "compose_quantity", "object": c.id, "rule": "total_area = lateral + bases",
                          "calls": [c.id], "parts": [xq, sd]})
        else:   # a sphere has no base: its surface IS its curved surface (`dien_tich_mat_cong` = 4πR²)
            iq = "lateral_area" if q == "area" else q
            stmts.append({"kind": "assign", "target_var": kq, "expr": {"kind": "measure", "quantity": iq, "of": solid}})
        hoi[c.id], muc_tieu = kq, muc_tieu | {kq}
    ph_hoi, ph_cert, ph_muc, kiem_sau = _dung_phan_cong(k, kc, secs, subs, phan, r2, h2, unit, solid, top, problem_text,
                                                       decl, stmts, trace, pts)
    hoi, muc_tieu = {**hoi, **ph_hoi}, muc_tieu | ph_muc
    cert.update(ph_cert)
    program = {"program_id": "route_d_curved_solid", "title": problem_text[:120], "domain": "geometry",
               "memory_declarations": decls, "statements": stmts}
    vr = validate_semantic_program(program)
    if not vr.ok:
        raise TuChoi("ENGINE_IR_INVALID", f"IR khối tròn xoay không qua thẩm định: {vr.error}")
    G = _metric.Metric(((Fraction(1), Z, Z), (Z, Fraction(1), Z), (Z, Z, Fraction(1))))   # the Euclidean chart
    try:
        with _metric.using(G):
            ket = SemanticProgramInterpreter().execute(vr.spec)
    except Exception as e:  # noqa: BLE001 — kernel refusal ⇒ a typed refusal, never an approximation
        raise TuChoi(getattr(e, "code", None) or "ENGINE_EXECUTION_FAILED", f"{type(e).__name__}: {e}") from None
    fm = ket.final_memory
    for cid, kq in hoi.items():
        if fm.get(kq) != cert[cid]:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{cid}: giá trị thực thi khác công thức đóng độc lập", (cid,))
        fn = next(c.fn for c in (*asks, *phan) if c.id == cid)
        bac = _HOI_CONG[fn][1] if fn in _HOI_CONG else _HOI_PHAN_CONG[fn]
        chinh_xac[cid] = {"coef": dinh_dang(fm[kq]), "dim": bac if unit else 0, "unit": unit if bac else None}
        tra[cid] = _hien_thi_ky_hieu(fm[kq], bac, unit) if (unit and bac) else dinh_dang(fm[kq])
        trace.append({"step": "certify_answer", "object": cid, "rule": "independent_closed_form", "calls": [cid],
                      "value": chinh_xac[cid]["coef"]})
    for what, var, expected in kiem_sau:
        got = fm.get(var)
        if what == "circle":                      # each section circle is the one the similarity certificate states
            centre, rsq = expected
            if got is None or (got.center.x, got.center.y, got.center.z) != centre or got.radius_sq != rsq:
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đường tròn thiết diện thực thi khác chứng chỉ đồng dạng")
        elif got is None or not all(point_on_plane(Vec3(*p), got) for p in expected):
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "mặt phẳng thiết diện qua trục không chứa trục của khối" if what == "axis"
                         else "mặt phẳng thiết diện không chứa đường song song với trục ở khoảng cách đã cho")
    for t, p in pts.items():                       # every named point executed exactly where the layout put it
        v = fm.get(ir_name(t))
        if v is None or (v.x, v.y, v.z) != p:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "điểm kernel thực thi khác bố cục khối tròn xoay")
    _gan_dieu_kien_vet(trace, kernel_checked=True, checked_points=frozenset(pts))
    return KetQuaTuyen("SERVED", answers=tra, trace=trace, program=program, points=dict(pts), metric=G.as_json(),
                       kernel_check=True, spec=vr.spec, exec_result=ket, chart_metric=G, targets=tuple(sorted(muc_tieu)),
                       answer_exact=chinh_xac, length_unit=unit, checker=lambda call: None, declared_topology=None,
                       calls=[{"id": c.id, "fn": c.fn, "args": c.args.model_dump(), "quotes": list(c.quotes)} for c in calls])


def _gan_dieu_kien_vet(trace: list[dict[str, Any]], *, kernel_checked: bool,
                       checked_points: set[str] | frozenset[str] = frozenset()) -> list[dict[str, Any]]:
    """Attach machine-verified `preconditions` and `postconditions` to each construction trace entry."""
    for s in trace:
        st = s.get("step")
        obj = s.get("object")
        deps = [f"placed({d})" for d in s.get("dependencies", [])]
        calls = [f"source_verified({c})" for c in s.get("calls", [])]
        parts = [f"ready({p})" for p in s.get("parts", [])]
        if st == "choose_unit":
            pre = ["homogeneous_symbolic_lengths", *calls]
            post = [f"unit_scale({obj}==1)"]
        elif st == "choose_pose":
            pre = calls or ["canonical_pose_selected"]
            post = [f"pose_fixed({obj})", "axis(Oz)" if s.get("rule") == "canonical_axis_z" else "center_at_origin"]
        elif st == "derive_dimension":
            if "value_sq" in s:
                pre = ["axis_perpendicular_to_base_radius", *calls]
                post = [f"{obj}_sq=={s['value_sq']}", f"{obj}_sq>0"]
            else:
                pre = ["plane_parallel_to_base", "apex_cone", *calls]
                post = [f"similarity_ratio=={s['ratio']}", "0<similarity_ratio<1"]
        elif st == "place_point":
            pre = deps + calls if (deps or calls) else ["chart_spd_verified"]
            post = [f"coords_exact({obj})"]
            if s.get("relation_verified"):
                post.append("relation_verified")
            if kernel_checked and obj in checked_points:
                post.append("kernel_point_matched")
        elif st == "resolve_line":
            pre = [*deps, "planes_non_parallel"]
            post = [f"line_exact({obj})"]
            if s.get("relation_verified"):
                post.append("incidence_verified")
            if kernel_checked:
                post.append("kernel_line_matched")
        elif st == "verify_solid":
            pre = [*deps, "simple_planar_faces"]
            post = ["base_coplanar", f"volume_sq=={s['volume_squared']}", "volume_sq>0"]
        elif st == "certify_volume_ratio":
            pre = [f"volume_certified({s['numerator_solid']})", f"volume_certified({s['denominator_solid']})", "distinct_solids"]
            post = [f"ratio=={s['ratio']}", "ratio>0"]
        elif st == "certify_residual_volume":
            pre = [f"volume_certified({s['original_solid']})",
                   *(f"volume_certified({x})" for x in s.get("subtracted_solids", []))]
            post = ["containment_verified", "shared_boundary_verified", "disjoint_interiors_verified",
                    f"residual_volume_sq=={s['residual_volume_squared']}"]
        elif st == "construct_solid":
            pre = [*deps, *calls] or ["vertices_placed"]
            post = [f"solid_constructed({obj})"]
        elif st == "construct_plane":
            pre = [*deps, "non_collinear_support", "not_solid_face"]
            post = [f"plane_constructed({obj})", *(["relation_verified"] if s.get("relation_verified") else [])]
        elif st == "construct_line":
            pre = [*calls, "planes_non_parallel"]
            post = [f"line_constructed({obj})"]
        elif st == "construct_section":
            pre = [*calls, "cutting_plane_strict"]
            post = [f"section_constructed({obj})", *(["closed_section_verified"] if kernel_checked else [])]
        elif st == "construct_subsolid":
            pre = [*parts, *calls] or ["section_circle_constructed"]
            post = [f"subsolid_constructed({obj})"]
        elif st == "certify_section_vertex":
            e = "".join(s.get("edge", []))
            pre = [f"lateral_edge({e})", f"line_not_parallel_to_plane({e})"]
            post = [f"on_segment({obj},{e},t={s['t']})", "on_cutting_plane"]
        elif st == "certify_section_closure":
            pre = ["section_vertices_certified"]
            post = [f"cycle_matches_cross_section({obj})"]
        elif st in ("compose_quantity", "measure"):
            pre = [*parts, *calls] or ["operands_constructed"]
            post = [f"quantity_evaluated({obj})"]
        elif st == "certify_answer":
            pre = [f"executed({c})" for c in s.get("calls", [])] or ["quantity_executed"]
            post = [f"closed_form_matched({obj}=={s['value']})"]
        elif st == "formation_budget":
            pre = [f"declarations({s['declarations']})>limit({s['limit']})"]
            post = ["verified_ir_preserved_unexpanded"]
        elif st == "derive_quantity":
            pre = [*calls, f"certified_rule({s.get('rule')})"]
            post = [f"{obj}_sq=={s.get('value_sq')}", f"{obj}_sq>0", "role(VERIFIED_DERIVED_QUANTITY)"]
        else:
            pre = [*deps, *parts, *calls] or [f"step_ready({st})"]
            post = [f"step_completed({st})"]
        s["preconditions"] = pre
        s["postconditions"] = post
    return trace


def chuan_hoa_vi(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).lower().split())


def _dung_cong_ghep(calls: tuple[LoiGoi, ...], problem_text: str) -> KetQuaTuyen:
    """Composite revolution geometry: one axial host (`co_truc=True`) + certified inscribed/circumscribed sphere(s)."""
    from app.simulation.geometry import curved as CV
    from app.simulation.geometry.radical import RadicalDomainError, display, sqrt_rational
    from app.simulation.semantic_program.interpreter import SemanticProgramInterpreter
    from app.simulation.semantic_program.validator import validate_semantic_program

    cong_calls = [c for c in calls if c.fn == "curved_solid"]
    unanchored = [c for c in cong_calls if c.args.circumscribes is None and c.args.inscribed_in is None]
    anchored = [c for c in cong_calls if c not in unanchored]
    if len(unanchored) != 1 or not anchored:
        raise TuChoi(
            "CURVED_RELATION_UNSUPPORTED",
            "hình ghép khối tròn xoay cần đúng một khối trục gốc và ít nhất một mặt cầu neo quan hệ",
            tuple(c.id for c in cong_calls),
        )
    host = unanchored[0]
    ha = host.args
    host_kc = CV.KHOI_CONG[CV.LOAI_TU_NGUON[ha.kind]]
    if not host_kc.co_truc:
        raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{host.id}: khối gốc của hình ghép tròn xoay phải có trục", (host.id,))
    apex_only_host = ha.center is None and ha.top is not None and ha.rim is None and host_kc.co_truc and host_kc.vai_dinh == "đỉnh"
    if ha.center is None and (ha.top or ha.rim) and not apex_only_host:
        raise TuChoi("MALFORMED_CURVED_SOLID", f"{host.id}: thiếu tâm đáy cho điểm trục/vành đã khai", (host.id,))
    segs = [c for c in calls if c.fn == "segment_length"]
    asks = [c for c in calls if c.fn in _HOI_CONG]
    if lac := [c.id for c in calls if c not in (*cong_calls, *segs, *asks)]:
        raise TuChoi("CURVED_RELATION_UNSUPPORTED", f"{lac}: lời gọi chưa được chứng nhận trên hình ghép tròn xoay", tuple(lac))

    r2_host, h2_host, unit, steps = _kich_thuoc_cong(host, segs, host_kc)
    if h2_host is None:
        raise TuChoi("MALFORMED_CURVED_SOLID", f"{host.id}: khối trục thiếu chiều cao", (host.id,))
    r_rad, h_rad = sqrt_rational(r2_host), sqrt_rational(h2_host)
    h_q = _sqrt_q(h2_host)
    r_q = _sqrt_q(r2_host)
    la_non = host_kc.vai_dinh == "đỉnh"

    pose_note = (
        f"{f'tâm {ha.center}' if ha.center else 'tâm đáy'} tại gốc, trục là Oz"
        " — một lựa chọn hệ quy chiếu, không phải dữ kiện"
    )
    trace: list[dict[str, Any]] = [
        {
            "step": "choose_pose",
            "object": ha.solid,
            "rule": "canonical_axis_z",
            "calls": [host.id],
            "provenance": "LAYOUT_DERIVED",
            "note": pose_note,
        },
        *steps,
    ]
    decls: list[dict[str, Any]] = []
    stmts: list[dict[str, Any]] = []
    pts: dict[str, V3] = {ha.center: (Z, Z, Z)} if ha.center else {}

    def decl(name: str, mtype: str, init: Any = None, **source: str) -> str:
        decls.append({"name": name, "type": mtype, "initial_value": init, **source})
        return name

    o_var = decl(ir_name(ha.center), "point3", [0, 0, 0]) if ha.center else None
    top_var = rim_var = rad_var = hgt_var = None
    if ha.top and not apex_only_host and isinstance(h_rad, Fraction):
        top_var, pts[ha.top] = decl(ir_name(ha.top), "point3", [0, 0, str(h_rad)]), (Z, Z, h_rad)
    if ha.rim and isinstance(r_rad, Fraction):
        rim_var, pts[ha.rim] = decl(ir_name(ha.rim), "point3", [str(r_rad), 0, 0]), (r_rad, Z, Z)
    if rim_var is None:
        rad_var = decl("R_" + ir_name(host.id), "float", display(r_rad), source_fact_id=host.id)
    if top_var is None:
        hgt_var = decl("h_" + ir_name(host.id), "float", display(h_rad), source_fact_id=host.id)
    host_var = decl("khoi_" + ir_name(host.id), "curved_solid")
    stmts.append({
        "kind": "construct_curved_solid",
        "target_var": host_var,
        "curved_kind": host_kc.kind,
        "anchor": o_var,
        "apex_or_top": top_var,
        "rim_point": rim_var,
        "radius": rad_var,
        "height": hgt_var,
        "label": host_kc.danh_tu + ("" if ha.solid == "()" else f" {ha.solid}") + (f" đỉnh {ha.top}" if apex_only_host else ""),
    })
    trace.append({"step": "construct_solid", "object": ha.solid, "rule": host_kc.kind, "calls": [host.id]})

    solid_map: dict[str, tuple[str, Any, Fraction, Fraction | None, V3 | None, str | None]] = {
        ha.solid: (host_var, host_kc, r2_host, h2_host, None, o_var),
    }
    host_non_center_pts = {x for x in (ha.top, ha.rim) if x is not None}
    sp_records: list[dict[str, Any]] = []
    for sc in anchored:
        sa = sc.args
        if sa.solid in solid_map:
            raise TuChoi("AMBIGUOUS_REFERENCE", f"{sc.id}: trùng ký hiệu khối tròn xoay {sa.solid}", (sc.id,))
        sp_kc = CV.KHOI_CONG[CV.LOAI_TU_NGUON[sa.kind]]
        if sp_kc.co_truc:
            raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{sc.id}: khối ngoại tiếp/nội tiếp phải là mặt không có trục", (sc.id,))
        if (sa.circumscribes is not None) == (sa.inscribed_in is not None):
            raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{sc.id}: mặt cầu phải có đúng một quan hệ ngoại tiếp hoặc nội tiếp", (sc.id,))
        rel_mode = "circumscribes" if sa.circumscribes is not None else "inscribed_in"
        target_host = sa.circumscribes if rel_mode == "circumscribes" else sa.inscribed_in
        if target_host != ha.solid:
            raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{sc.id}: khối đích {target_host!r} không khớp khối gốc {ha.solid!r}", (sc.id,))
        if not la_non:
            if rel_mode == "circumscribes":
                if h_q is None:
                    raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{sc.id}: chiều cao hình trụ vô tỉ ngoài miền tọa độ tâm ℚ³", (sc.id,))
                center_xyz = (Z, Z, h_q / 2)
                r2_sp = r2_host + h2_host / 4
                inv_name = "cylinder_circumscribed_sphere_r2_plus_h2_over_4"
            else:
                if h2_host != 4 * r2_host:
                    raise TuChoi(
                        "NO_INSCRIBED_SPHERE",
                        f"{sc.id}: hình trụ {ha.solid} có h² = {h2_host} ≠ 4R² = {4 * r2_host} nên không tồn tại mặt cầu nội tiếp",
                        (sc.id,),
                    )
                if h_q is None:
                    raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{sc.id}: bán kính nội tiếp hình trụ vô tỉ ngoài miền tọa độ ℚ³", (sc.id,))
                center_xyz = (Z, Z, h_q / 2)
                r2_sp = r2_host
                if (h_q / 2) ** 2 != r2_sp:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{sc.id}: chứng chỉ nội tiếp hình trụ không nhất quán", (sc.id,))
                inv_name = "cylinder_inscribed_sphere_h_equals_2r"
        else:
            if rel_mode == "circumscribes":
                if h_q is None and h2_host != r2_host:
                    raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{sc.id}: tâm ngoại tiếp hình nón có cao độ vô tỉ ngoài miền ℚ³", (sc.id,))
                zc = Z if h2_host == r2_host else (h2_host - r2_host) / (2 * h_q)
                center_xyz = (Z, Z, zc)
                r2_sp = (r2_host + h2_host) ** 2 / (4 * h2_host)
                if r2_host + zc * zc != r2_sp or (h_q is not None and (h_q - zc) ** 2 != r2_sp):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{sc.id}: chứng chỉ ngoại tiếp hình nón không nhất quán", (sc.id,))
                inv_name = "cone_circumscribed_sphere_axial_circumcircle"
            else:
                l_q = _sqrt_q(r2_host + h2_host)
                if r_q is None or h_q is None or l_q is None:
                    raise TuChoi(
                        "EXACT_DOMAIN_EXCEEDED",
                        f"{sc.id}: mặt cầu nội tiếp hình nón {ha.solid} có bán kính chứa căn thức phức ngoài miền ℚ³",
                        (sc.id,),
                    )
                r_in = (r_q * h_q) / (r_q + l_q)
                if r_in <= 0:
                    raise TuChoi("NO_INSCRIBED_SPHERE", f"{sc.id}: bán kính nội tiếp hình nón không dương", (sc.id,))
                center_xyz = (Z, Z, r_in)
                r2_sp = r_in * r_in
                if r2_host * (h_q - r_in) ** 2 != r2_sp * (r2_host + h2_host):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{sc.id}: chứng chỉ tiếp xúc đường sinh hình nón không khớp", (sc.id,))
                inv_name = "cone_inscribed_sphere_axial_incircle"

        if sa.center:
            if sa.center in host_non_center_pts or (sa.center in pts and pts[sa.center] != center_xyz):
                raise TuChoi("INCONSISTENT_FACTS", f"{sc.id}: điểm {sa.center} mâu thuẫn với tâm mặt cầu trên trục", (sc.id,))
            if sa.center not in pts:
                pts[sa.center] = center_xyz
                tam_sp = decl(ir_name(sa.center), "point3", [str(center_xyz[0]), str(center_xyz[1]), str(center_xyz[2])])
                trace.append({
                    "step": "place_point",
                    "object": sa.center,
                    "rule": f"axial_{rel_mode}_center",
                    "calls": [sc.id],
                    "dependencies": [ha.solid],
                    "relation_verified": True,
                })
            else:
                tam_sp = ir_name(sa.center)
        else:
            tam_sp = decl("tam_cau_" + ir_name(sc.id), "point3", [str(center_xyz[0]), str(center_xyz[1]), str(center_xyz[2])])
        # Computed from the host's size, so never one of the problem's givens (it is often the very answer).
        rad_sp = decl("R_cau_" + ir_name(sc.id), "float", display(sqrt_rational(r2_sp)),
                      model_assumption=f"tính từ kích thước của {host_kc.danh_tu.lower()}")
        sp_var = decl("khoi_cong_" + ir_name(sc.id), "curved_solid")
        rel_vi = "ngoại tiếp" if rel_mode == "circumscribes" else "nội tiếp"
        host_ten = host_kc.danh_tu.lower() if ha.solid == "()" else ha.solid
        if sa.solid == "()" or sa.solid.startswith(("(out:", "(in:")) or "." in sa.solid:
            nhan_sp = f"{sp_kc.ten_mat_cong.capitalize()} {rel_vi} {host_ten}"
        else:
            nhan_sp = f"{sp_kc.ten_mat_cong.capitalize()} {sa.solid}" + (
                f" tâm {sa.center}" if sa.center and sa.solid != sa.center else ""
            )
        stmts.append({
            "kind": "construct_curved_solid",
            "target_var": sp_var,
            "curved_kind": sp_kc.kind,
            "anchor": tam_sp,
            "apex_or_top": None,
            "rim_point": None,
            "radius": rad_sp,
            "height": None,
            "label": nhan_sp,
        })
        trace.append({
            "step": "construct_solid",
            "object": sa.solid,
            "rule": "circumscribed_solid" if rel_mode == "circumscribes" else "inscribed_solid",
            "calls": [sc.id],
            "dependencies": [ha.solid],
        })
        solid_map[sa.solid] = (sp_var, sp_kc, r2_sp, None, center_xyz, tam_sp)
        sp_records.append({
            "call": sc,
            "mode": rel_mode,
            "invariant": inv_name,
            "sp_var": sp_var,
            "tam_var": tam_sp,
            "center_xyz": center_xyz,
            "r2": r2_sp,
        })

    hoi: dict[str, str] = {}
    tra: dict[str, str] = {}
    chinh_xac: dict[str, dict[str, Any]] = {}
    cert_asks: dict[str, Any] = {}
    muc_tieu: set[str] = {host_var, *(rec["sp_var"] for rec in sp_records)}
    for c in asks:
        q, bac = _HOI_CONG[c.fn]
        s_entry = solid_map.get(c.args.solid)
        if s_entry is None:
            raise TuChoi("UNKNOWN_SOLID", f"{c.id}: khối {c.args.solid!r} chưa được dựng", (c.id,))
        s_var, kc_ask, r2_ask, h2_ask, _ec_ask, _tv_ask = s_entry
        if q == "lateral_area" and not kc_ask.co_truc:
            raise TuChoi("CURVED_MEASURE_UNDEFINED", f"{c.id}: mặt cầu không có diện tích xung quanh", (c.id,))
        if q == "area" and kc_ask.co_truc and not any("toàn phần" in chuan_hoa_vi(x) for x in c.quotes):
            raise TuChoi("SOURCE_OBJECT_MISMATCH", f"{c.id}: diện tích khối trục phải ghi rõ xung quanh hay toàn phần", (c.id,))
        try:
            cert_asks[c.id] = _chung_chi_cong(kc_ask, q, r2_ask, h2_ask)
        except RadicalDomainError:
            raise TuChoi("EXACT_DOMAIN_EXCEEDED", f"{c.id}: đáp số ngoài miền số chính xác một căn", (c.id,)) from None
        kq = decl("kq_" + ir_name(c.id), "float")
        if q == "area" and kc_ask.co_truc:
            mp_b = decl("mp_day_" + ir_name(c.id), "plane3")
            day_b = decl("day_" + ir_name(c.id), "circle3")
            xq_b = decl("sxq_" + ir_name(c.id), "float")
            sd_b = decl("sday_" + ir_name(c.id), "float")
            stmts += [
                {"kind": "construct_plane_from_equation", "target_var": mp_b, "a": 0, "b": 0, "c": 1, "d": 0, "label": "Mặt phẳng đáy"},
                {"kind": "assign", "target_var": day_b, "expr": {"kind": "intersect_plane_curved", "solid": s_var, "plane": mp_b}},
                {"kind": "assign", "target_var": xq_b, "expr": {"kind": "measure", "quantity": "lateral_area", "of": s_var}},
                {"kind": "assign", "target_var": sd_b, "expr": {"kind": "measure", "quantity": "area", "of": day_b}},
                {
                    "kind": "assign",
                    "target_var": kq,
                    "expr": {
                        "kind": "arith",
                        "op": "+",
                        "left": {"kind": "var", "name": xq_b},
                        "right": {
                            "kind": "arith",
                            "op": "*",
                            "left": {"kind": "literal", "value": 1 if kc_ask.vai_dinh == "đỉnh" else 2},
                            "right": {"kind": "var", "name": sd_b},
                        },
                    },
                },
            ]
            trace.append({"step": "compose_quantity", "object": c.id, "rule": "total_area = lateral + bases", "calls": [c.id], "parts": [xq_b, sd_b]})
        else:
            iq = "lateral_area" if q == "area" else q
            stmts.append({"kind": "assign", "target_var": kq, "expr": {"kind": "measure", "quantity": iq, "of": s_var}})
        hoi[c.id] = kq
        muc_tieu.add(kq)

    program = {
        "program_id": "route_d_curved_composite",
        "title": problem_text[:120],
        "domain": "geometry",
        "memory_declarations": decls,
        "statements": stmts,
    }
    vr = validate_semantic_program(program)
    if not vr.ok:
        raise TuChoi("ENGINE_IR_INVALID", f"IR hình ghép tròn xoay không qua thẩm định: {vr.error}")
    G = _metric.Metric(((Fraction(1), Z, Z), (Z, Fraction(1), Z), (Z, Z, Fraction(1))))
    try:
        with _metric.using(G):
            ket = SemanticProgramInterpreter().execute(vr.spec)
    except Exception as e:  # noqa: BLE001
        raise TuChoi(getattr(e, "code", None) or "ENGINE_EXECUTION_FAILED", f"{type(e).__name__}: {e}") from None
    fm = ket.final_memory
    for cid, kq in hoi.items():
        if fm.get(kq) != cert_asks[cid]:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{cid}: giá trị thực thi khác công thức đóng độc lập", (cid,))
        fn = next(c.fn for c in asks if c.id == cid)
        bac = _HOI_CONG[fn][1]
        chinh_xac[cid] = {"coef": dinh_dang(fm[kq]), "dim": bac if unit else 0, "unit": unit if bac else None}
        tra[cid] = _hien_thi_ky_hieu(fm[kq], bac, unit) if (unit and bac) else dinh_dang(fm[kq])
        trace.append({"step": "certify_answer", "object": cid, "rule": "independent_closed_form", "calls": [cid], "value": chinh_xac[cid]["coef"]})
    for t, p in pts.items():
        v = fm.get(ir_name(t))
        if v is None or (v.x, v.y, v.z) != p:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "điểm kernel thực thi khác bố cục hình ghép tròn xoay")
    rel_certs: list[dict[str, Any]] = []
    for rec in sp_records:
        sc = rec["call"]
        pt_tam = fm.get(rec["tam_var"])
        cs_obj = fm.get(rec["sp_var"])
        ec = rec["center_xyz"]
        if (pt_tam is None or (pt_tam.x, pt_tam.y, pt_tam.z) != ec
                or cs_obj is None or (cs_obj.anchor.x, cs_obj.anchor.y, cs_obj.anchor.z) != ec
                or cs_obj.radius_sq != rec["r2"]):
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{sc.id}: mặt cầu thực thi lệch chứng chỉ tâm–bán kính")
        rel_goals = [c.id for c in asks if c.args.solid == sc.args.solid]
        rel_certs.append({
            "schema_version": RELATION_CERTIFICATE_VERSION,
            "relation_id": f"relcert:{sc.id}",
            "relation_kind": rec["mode"],
            "subject_id": sc.args.solid,
            "target_id": ha.solid,
            "SOURCE_GROUNDING_PROOF": {
                "verified": True,
                "call_id": sc.id,
                "fn": sc.fn,
                "quotes": list(sc.quotes),
                "subject": sc.args.solid,
                "target": ha.solid,
            },
            "GEOMETRIC_RELATION_PROOF": {
                "verified": True,
                "invariant": rec["invariant"],
                "host_kind": host_kc.kind,
                "host_radius_sq": str(r2_host),
                "host_height_sq": str(h2_host),
                "center_xyz": [str(x) for x in ec],
                "radius_sq": str(rec["r2"]),
            },
            "KERNEL_EXECUTION_PROOF": {
                "verified": True,
                "ir_object_var": rec["sp_var"],
                "anchor_var": rec["tam_var"],
                "executed_center_xyz": [str(cs_obj.anchor.x), str(cs_obj.anchor.y), str(cs_obj.anchor.z)],
                "executed_radius_sq": str(cs_obj.radius_sq),
            },
            "RESULT_CERTIFICATE": {
                "verified": True,
                "independent_cross_check": True,
                "answered_goal_ids": rel_goals,
                "certified_values": {gid: chinh_xac[gid]["coef"] for gid in rel_goals},
            },
        })
    _gan_dieu_kien_vet(trace, kernel_checked=True, checked_points=frozenset(pts))
    return KetQuaTuyen(
        "SERVED",
        answers=tra,
        trace=trace,
        program=program,
        points=dict(pts),
        metric=G.as_json(),
        kernel_check=True,
        spec=vr.spec,
        exec_result=ket,
        chart_metric=G,
        targets=tuple(sorted(muc_tieu)),
        relation_certificates=tuple(rel_certs),
        answer_exact=chinh_xac,
        length_unit=unit,
        checker=lambda call: None,
        declared_topology=None,
        calls=[{"id": c.id, "fn": c.fn, "args": c.args.model_dump(), "quotes": list(c.quotes)} for c in calls],
    )


MAX_SECONDARY_HEIGHT_ANCHORS = 4
_MIRROR_RETRY_CODES = frozenset({
    "INCONSISTENT_FACTS",
    "PARALLEL_NO_INTERSECTION",
    "SKEW_NO_INTERSECTION",
    "SECTION_EMPTY",
    "PLANE_DOES_NOT_CUT",
    "DEGENERATE_SOLID",
    "DEGENERATE_POINTS",
    "COLLINEAR_POINTS",
    "NON_COPLANAR_POINTS",
})


def _non_empty_anchor_flips(secondary_anchors: tuple[str, ...]) -> list[frozenset[str]]:
    return [
        frozenset(comb)
        for r in range(1, len(secondary_anchors) + 1)
        for comb in combinations(secondary_anchors, r)
    ]


def _goal_signature(res: KetQuaTuyen) -> dict[str, Any]:
    exact_sig = {
        gid: {
            "coef": (v or {}).get("coef"),
            "dim": (v or {}).get("dim"),
            "unit": (v or {}).get("unit"),
        }
        for gid, v in sorted((res.answer_exact or {}).items())
    }
    ans_sig = dict(sorted((res.answers or {}).items()))
    sec_sig = [
        {
            "solid": sc.get("solid"),
            "plane_label": sc.get("plane_label"),
            "boundary": list(sc.get("boundary") or ()),
            "vertex_count": len(sc.get("vertices") or ()),
            "area_squared": (sc.get("closure_certificate") or {}).get("area_squared"),
        }
        for sc in (res.section_certificates or ())
    ]
    return {
        "answer_exact": exact_sig,
        "answers": ans_sig,
        "sections": sec_sig,
    }


def _first_differing_goal_calls(res_a: KetQuaTuyen, res_b: KetQuaTuyen) -> tuple[str, ...]:
    exact_a = res_a.answer_exact or {}
    exact_b = res_b.answer_exact or {}
    for gid in sorted(set(exact_a) | set(exact_b)):
        if (exact_a.get(gid) or {}).get("coef") != (exact_b.get(gid) or {}).get("coef"):
            return (gid,)
    ans_a = res_a.answers or {}
    ans_b = res_b.answers or {}
    for gid in sorted(set(ans_a) | set(ans_b)):
        if ans_a.get(gid) != ans_b.get(gid):
            return (gid,)
    return ()


#: Goals whose squared value is a ratio of Gram determinants of ≤ 3 vertex-difference vectors (degree ≤ 3 in h²).
_HOI_BAT_BIEN_CHIEU_CAO = frozenset({
    "ask_length", "ask_distance_point_plane", "ask_distance_lines",
    "ask_distance_line_plane", "ask_distance_planes", "ask_angle_lines", "ask_angle_line_plane",
})
#: Distinct placeholder h² samples. A goal value g(s) = N(s)/D(s) with deg N, deg D ≤ 3 that is equal at ≥ 4 distinct
#: s is constant (N − g·D has degree ≤ 3 and ≥ 4 roots ⇒ ≡ 0); five samples keep a margin.
_MAU_H2_BAT_BIEN = tuple(Fraction(k) for k in (1, 2, 3, 5, 7))


def _thu_chieu_cao_bat_bien(
    problem_text: str,
    plan: Any,
    auxiliary: tuple[dict, ...],
    read_quotes: tuple[str, ...],
    *,
    _audit_sink: dict[str, Any] | None = None,
) -> KetQuaTuyen | None:
    """Formal symbolic height-invariance certification (`height-invariance-certificate/2`).

    When `MISSING_DIMENSION` arises solely because a single orthogonal height `h` (`t = h² ∈ (0, +∞)`) is unstated,
    builds one illustrative layout at `t₀ = 1` and verifies all 8 algebraic proof obligations (`PO-1` .. `PO-8`)
    symbolically over `ℚ[t]` (`P(t) - c·Q(t) ≡ 0`, bounded degree ≤ 2, strictly positive denominator on `(0, +∞)`,
    `t`-independent point/section coordinates, and all premises holding over all `t > 0`), plus standalone certificate
    self-verification. Never relies on finite-sample coincidence without symbolic proof.
    """
    from app.simulation.geometry_functions.height_invariance import (
        WITNESS_SAMPLES_H2,
        certify_height_invariance_symbolic,
        verify_height_invariance_certificate,
    )

    try:
        calls = doc_ke_hoach(plan)
    except TuChoi:
        return None
    hoi = [c for c in calls if c.fn.startswith("ask_")]
    if not hoi:
        return None

    holder: list[_Dung] = []
    res, anchors, _ = _dung_mot_nhanh(
        problem_text, plan, auxiliary, read_quotes, _free_h2_sample=Fraction(1), _out_dung=holder
    )
    free = (res.details or {}).get("free_height_for") if res.status == "SERVED" else None
    if not free or len(anchors) != 1 or not holder:
        if _audit_sink is not None:
            _audit_sink.update(
                certified=False,
                failed_obligation="po_single_free_height_orthogonal_chart".upper(),
                detail="Không dựng được cấu hình một tham số chiều cao trực giao duy nhất.",
            )
        return None

    ok, cert, fail_po, fail_detail = certify_height_invariance_symbolic(holder[0], res)
    if not ok or cert is None:
        if _audit_sink is not None:
            _audit_sink.update(certified=False, failed_obligation=fail_po, detail=fail_detail)
        return None

    verdict = verify_height_invariance_certificate(cert)
    if verdict.get("verified") is not True:
        if _audit_sink is not None:
            _audit_sink.update(
                certified=False,
                failed_obligation=verdict.get("failed_obligation"),
                detail="Bộ kiểm định chứng chỉ độc lập từ chối chứng chỉ bất biến.",
            )
        return None

    tham_so = cert["chart_summary"]["free_for"]
    res.details = {
        "scene_configuration": {
            "unique": False,
            "kind": "HEIGHT_INVARIANT_ILLUSTRATIVE",
            "free_parameter": "height",
            "free_for": tham_so,
            "illustrative_h2": "1",
            "invariance_certificate": cert,
        }
    }
    res.trace = [
        *res.trace,
        {
            "step": "certify_height_invariance",
            "rule": "rational_function_identity_in_h2",
            "object": tham_so,
            "samples_h2": [str(x) for x in WITNESS_SAMPLES_H2],
            "provenance": "DERIVED",
            "note": (
                "đề không cho chiều cao; đã chứng minh ký hiệu P(t) - c·Q(t) ≡ 0 trên toàn miền t = h² ∈ (0, +∞) "
                "cho mọi đại lượng được hỏi và mọi bước dựng — hình chỉ minh họa"
            ),
        },
    ]
    return res


#: Run `certified-scale-cache-safety`. Goals invariant under every similarity (angles and ratios of like quantities).
SCALE_FREE_ASKS = frozenset({"ask_angle_line_plane", "ask_angle_lines", "ask_angle_plane_plane",
                             "ask_length_ratio", "ask_area_ratio", "ask_volume_ratio", "ask_curved_volume_ratio"})
#: Premise functions whose numeric fields are dimensionless (an angle, a ratio): they hold for k·X iff for X.
_SCALE_FREE_VALUED = frozenset({"line_plane_angle", "plane_plane_angle", "dihedral_angle", "line_line_angle",
                                "vertex_angle", "segment_ratio"})
#: Exact metamorphic witnesses of the similarity argument (NOT the proof: PO-1..PO-3 are).
_SCALE_WITNESS_UNITS = (Fraction(2), Fraction(5))


def _gia_tri_so(v: Any) -> bool:
    if not isinstance(v, str):
        return False
    s = v.strip()
    if not s or re.fullmatch(r"[A-Z][0-9]*'?", s):
        return False
    try:
        parse_quantity_expr(s, allow_signed=False, allow_unit=False)
        return True
    except ExprParseError:
        return False


def _thu_chuan_hoa_ty_le(problem_text: str, plan: Any, auxiliary: tuple[dict, ...], read_quotes: tuple[str, ...],
                         *, _audit_sink: dict[str, Any] | None = None) -> KetQuaTuyen | None:
    """Certified similarity-scale normalisation (`similarity-scale-certificate/1`).

    Claim: if (PO-1) every premise is invariant under every homothety X ↦ kX, k > 0 (the source states NO length, area
    or volume — only incidences, perpendicularity, parallelism, equalities, regularity, midpoints, angles, ratios), (PO-2)
    every asked quantity is invariant under similarity (an angle, a ratio of like quantities), and (PO-3) fixing ONE
    segment to the internal unit leaves exactly one configuration (the engine builds it with no other free parameter —
    it refuses an underdetermined figure), then the solution set is one similarity class {kX₀ : k > 0}, so every asked
    quantity has one value and X₀ is a faithful representative. A configuration with a SHAPE freedom (a ratio the source
    leaves open) fails PO-3 and stays refused, whatever its goal. (PO-4) rebuilding at units 2 and 5 must give the same
    exact answers — a consistency witness only. (PO-5) the unit is never a call / premise / provenance: it is reported in
    `scene_configuration` as an internal construction convention."""
    def audit(**kw):
        if _audit_sink is not None:
            _audit_sink.update(**kw)

    try:
        calls = doc_ke_hoach(plan)
    except TuChoi:
        return None
    asks = [c for c in calls if c.fn.startswith("ask_")]
    solids = [c for c in calls if c.fn in ("pyramid", "regular_pyramid", "prism")]
    if asks:
        if any(c.fn not in SCALE_FREE_ASKS for c in asks):
            audit(certified=False, failed_obligation="PO-2_SCALE_FREE_GOALS",
                  detail="mục tiêu không bất biến qua phép đồng dạng (độ dài, diện tích hay thể tích tuyệt đối)")
            return None
    elif not solids:
        audit(certified=False, failed_obligation="PO-2_SCALE_FREE_GOALS",
              detail="không có khối đa diện hay mục tiêu bất biến qua phép đồng dạng")
        return None
    co_do_dai = [c.id for c in calls if not c.fn.startswith("ask_") and c.fn not in _SCALE_FREE_VALUED
                 and bool(_muc_dai_luong_cua_goi((c,)))]
    if co_do_dai:
        audit(certified=False, failed_obligation="PO-1_SCALE_FREE_PREMISES",
              detail=f"đề cho số đo có thứ nguyên ({', '.join(co_do_dai)}): không có tự do tỉ lệ để chuẩn hoá")
        return None
    holder: list[_Dung] = []
    res, anchors, _ = _dung_mot_nhanh(problem_text, plan, auxiliary, read_quotes, _scale_unit=Fraction(1), _out_dung=holder)
    # Soundness (run `target-invariant-regular-solid-semantics`): with ≥ 2 independent height anchors the engine's sign
    # branches (`_flip_apices`) are explored only by the mirror search this probe bypasses — one served branch is then
    # not "one configuration"; refuse rather than certify an unexplored branch.
    if res.status == "SERVED" and len(anchors) >= 2:
        audit(certified=False, failed_obligation="PO-3_UNIQUE_UP_TO_SCALE",
              detail=f"{len(anchors)} neo độ cao độc lập: các nhánh dấu chưa được xét trong phép chuẩn hoá")
        return None
    if res.status != "SERVED" and res.code == "MISSING_DIMENSION" and asks:
        # one unit leaves a SHAPE freedom: serve only if the GOAL is proven invariant over it
        ti = _thu_bat_bien_muc_tieu(problem_text, plan, auxiliary, read_quotes, calls, asks, audit)
        if ti is not None:
            return ti
    if res.status != "SERVED" or not holder or holder[0]._scale_segment is None \
            or (res.details or {}).get("free_height_for") or holder[0].free_affine_for:
        audit(certified=False, failed_obligation="PO-3_UNIQUE_UP_TO_SCALE",
              detail=(f"cố định một đoạn đơn vị vẫn chưa xác định hình ({res.code}): còn tự do HÌNH DẠNG, không chỉ tỉ lệ"
                      if res.status != "SERVED" else "hình còn tham số tự do ngoài tỉ lệ"))
        return None
    witnesses = []
    for k in _SCALE_WITNESS_UNITS:
        rk, _a, _t = _dung_mot_nhanh(problem_text, plan, auxiliary, read_quotes, _scale_unit=k)
        witnesses.append({"unit": str(k), "status": rk.status, "same_exact_answers": rk.answer_exact == res.answer_exact})
    if not all(w["status"] == "SERVED" and w["same_exact_answers"] for w in witnesses):
        audit(certified=False, failed_obligation="PO-4_SCALE_WITNESS", detail="đáp số chính xác đổi theo đơn vị nội bộ")
        return None
    seg = sorted(holder[0]._scale_segment)
    cert = {"schema_version": "similarity-scale-certificate/1",
            # What PO-3 establishes (soundness audit): uniqueness WITHIN THE ENGINE'S DOMAIN — the engine places each object
            # by a forced rule from the calls and refuses wherever a dimension or sign branch is left open (one height
            # anchor required). It is not a free-standing proof that every Euclidean model of the source is similar.
            "certification_level": "ENGINE_DOMAIN_CERTIFIED",
            "scope": "configurations the engine models from these calls; one height anchor; similarity-invariant goals",
            "obligations": {"PO-1_SCALE_FREE_PREMISES": True, "PO-2_SCALE_FREE_GOALS": True,
                            "PO-3_UNIQUE_UP_TO_SCALE": True, "PO-4_SCALE_WITNESS": witnesses,
                            "PO-5_NO_SOURCE_FABRICATION": True},
            "argument": "premises homothety-invariant + one unit fixes a unique configuration ⇒ one similarity class ⇒ "
                        "every similarity-invariant goal has one value",
            "goals": sorted(c.fn for c in asks)}
    res.details = {**(res.details or {}), "scene_configuration": {
        "unique": False, "kind": "SIMILARITY_SCALE_ILLUSTRATIVE", "free_parameter": "scale", "free_for": ["".join(seg)],
        "normalization_kind": "REPRESENTATIVE_SIMILARITY_SCALE", "scale_origin": "INTERNAL_CONSTRUCTION_CONVENTION",
        "source_length_supplied": False, "illustrative_unit_segment": seg, "invariance_certificate": cert}}
    res.trace = [*res.trace, {"step": "certify_similarity_scale", "rule": "homothety_invariant_premises_unique_up_to_scale",
                              "object": "".join(seg), "provenance": "INTERNAL_CONSTRUCTION_CONVENTION",
                              "fact_role": "ILLUSTRATIVE_CONSTRUCTION_QUANTITY",
                              "note": ("đề không cho độ dài nào; mọi giả thiết và mục tiêu bất biến qua phép đồng dạng, "
                                       "cố định một đoạn làm đơn vị cho đúng một hình — độ dài trên hình chỉ minh họa")}]
    return res


def _thu_bat_bien_muc_tieu(problem_text: str, plan: Any, auxiliary: tuple[dict, ...], read_quotes: tuple[str, ...],
                           calls: tuple[LoiGoi, ...], asks: list[LoiGoi], audit) -> KetQuaTuyen | None:
    """Run `target-invariant-regular-solid-semantics`. The figure keeps a SHAPE freedom after the similarity unit; serve it
    only if (TI-1) every goal is an angle (two planes, line–plane, two lines), (TI-2) `target-invariance-certificate/2`
    PROVES each goal equal to the angle AT A STATED VERTEX of a triangle whose shape the facts fix, or to 90° (synthetic
    proof over the calls), and (TI-3) the INDEPENDENT verifier re-derives every step and binds the certificate to that
    goal; then (TI-4) a representative is built with illustrative lengths on further base
    edges (internal, `do_dai` only), one height anchor, and (TI-5) other illustrative shapes/scales give the same exact
    answers (witness, not proof), and (TI-6) the kernel's exact cos² on the representative IS the proven one. The scene says the figure is NOT unique (`TARGET_INVARIANT_ILLUSTRATIVE`)."""
    from app.simulation.geometry_functions.target_invariance import (
        GOAL_FUNCTIONS, prove_angle_goal, verify_target_invariance_certificate)

    if not asks or any(c.fn not in GOAL_FUNCTIONS for c in asks):
        audit(certified=False, failed_obligation="TI-1_GOAL_KIND",
              detail="còn tự do hình dạng; chứng minh bất biến mục tiêu chỉ có cho góc (hai mặt phẳng, đường–mặt, hai đường)")
        return None
    certs = []
    for c in asks:
        cert = prove_angle_goal(calls, c)
        if not cert or cert.get("status") != "PROVEN":
            audit(certified=False, failed_obligation="TI-2_TARGET_PROOF",
                  detail=(cert or {}).get("status") or "không tìm được chứng minh mục tiêu bất biến theo phần hình bỏ ngỏ")
            return None
        ver = verify_target_invariance_certificate(cert, calls, c)
        if not ver.get("verified"):
            audit(certified=False, failed_obligation="TI-3_INDEPENDENT_VERIFICATION", detail=ver.get("reason"))
            return None
        certs.append({**cert, "independent_verification": ver})
    goc = next((k for k in calls if k.fn in ("pyramid", "regular_pyramid", "prism")), None)
    if goc is None:
        return None
    base = list(goc.args.base)
    edges = [frozenset((base[i], base[(i + 1) % len(base)])) for i in range(1, len(base))]
    units: list[tuple[frozenset, Fraction]] = []
    res, anchors = None, ()
    for e in edges:
        units.append((e, Fraction(1)))
        res, anchors, _ = _dung_mot_nhanh(problem_text, plan, auxiliary, read_quotes, _scale_unit=Fraction(1),
                                          _shape_units=tuple(units))
        if res.status == "SERVED" or res.code != "MISSING_DIMENSION":
            break
    if res is None or res.status != "SERVED" or len(anchors) >= 2 or (res.details or {}).get("free_height_for"):
        audit(certified=False, failed_obligation="TI-4_REPRESENTATIVE",
              detail="không dựng được hình đại diện một nhánh từ các độ dài minh họa")
        return None
    witnesses = []
    for scale, shape in ((Fraction(1), Fraction(2)), (Fraction(1), Fraction(5)), (Fraction(1), Fraction(1, 2)),
                         (Fraction(3), Fraction(1))):
        rk, _a, _t = _dung_mot_nhanh(problem_text, plan, auxiliary, read_quotes, _scale_unit=scale,
                                     _shape_units=tuple((e, shape) for e, _v in units))
        witnesses.append({"scale": str(scale), "shape_lengths": str(shape), "status": rk.status,
                          "same_exact_answers": rk.status == "SERVED" and rk.answer_exact == res.answer_exact})
    if any(w["status"] == "SERVED" and not w["same_exact_answers"] for w in witnesses) \
            or sum(w["same_exact_answers"] for w in witnesses) < 2:
        audit(certified=False, failed_obligation="TI-5_SHAPE_WITNESS", detail="đáp số chính xác đổi theo hình minh họa")
        return None
    # TI-6 VALUE BINDING: the proof fixes cos² of the asked angle; the exact kernel's answer on the representative must be
    # that very number — a certificate about another angle (another vertex of the same triangle) fails here even when a
    # special figure makes both angles equal elsewhere.
    for cert in certs:
        got = (res.answer_exact.get(cert["goal_id"]) or {}).get("coef")
        if got is None or Fraction(got) != Fraction(cert["conclusion"]["cos_sq"]):
            audit(certified=False, failed_obligation="TI-6_VALUE_BINDING",
                  detail=f"{cert['goal_id']}: kernel cos² {got} ≠ cos² đã chứng minh {cert['conclusion']['cos_sq']}")
            return None
    seg0 = sorted(frozenset(base[:2]))
    lam = [sorted(e) for e, _v in units]
    res.details = {**(res.details or {}), "scene_configuration": {
        "unique": False, "kind": "TARGET_INVARIANT_ILLUSTRATIVE", "free_parameter": "shape",
        "free_for": ["".join(seg0), *("".join(x) for x in lam)],
        "normalization_kind": "REPRESENTATIVE_OF_A_NON_UNIQUE_FIGURE", "scale_origin": "INTERNAL_CONSTRUCTION_CONVENTION",
        "source_length_supplied": False, "illustrative_unit_segment": seg0, "illustrative_shape_segments": lam,
        "invariance_certificate": {"schema_version": "target-invariance-certificate/2",
                                   "certification_level": "MATHEMATICALLY_PROVEN",
                                   "representative_level": "ENGINE_DOMAIN_CERTIFIED",
                                   "goals": certs, "witnesses": witnesses}}}
    res.trace = [*res.trace, {"step": "certify_target_invariance", "rule": "synthetic_angle_proof_bound_to_kernel_value",
                              "object": [c["goal_id"] for c in certs], "provenance": "INTERNAL_CONSTRUCTION_CONVENTION",
                              "fact_role": "ILLUSTRATIVE_CONSTRUCTION_QUANTITY",
                              "note": ("đề không xác định duy nhất hình; góc đề hỏi đã được chứng minh bằng một tam giác có "
                                       "hình dạng cố định — hình vẽ chỉ là một hình minh họa")}]
    return res


def _dung_mot_nhanh(
    problem_text: str,
    plan: Any,
    auxiliary: tuple[dict, ...] = (),
    read_quotes: tuple[str, ...] = (),
    *,
    _flip_apices: frozenset[str] = frozenset(),
    _free_h2_sample: Fraction | None = None,
    _out_dung: list[_Dung] | None = None,
    _scale_unit: Fraction | None = None,
    _shape_units: tuple[tuple[frozenset, Fraction], ...] = (),
    _free_tilt_sample: tuple[Fraction, int] | None = None,
    _skip_scalar_answers: bool = False,
) -> tuple[KetQuaTuyen, tuple[str, ...], list[dict]]:
    from app.simulation.semantic_program.formation import hoan_thien_dung_hinh
    from app.simulation.semantic_program.interpreter import SemanticProgramInterpreter
    from app.simulation.semantic_program.validator import validate_semantic_program

    dung: _Dung | None = None
    try:
        calls = doc_ke_hoach(plan)
        ten_mat_phu = kiem_nguon(calls, problem_text, auxiliary, read_quotes)
        if esc := [c for c in calls if c.fn == "unsupported"]:
            raise TuChoi("OUT_OF_SCOPE", "; ".join(f"{c.id}: {c.args.reason} ({c.quote!r})" for c in esc),
                         tuple(c.id for c in esc))
        cong_calls = [c for c in calls if c.fn == "curved_solid"]
        poly_calls = [c for c in calls if c.fn in ("pyramid", "regular_pyramid", "prism")]
        if cong_calls and not poly_calls:
            unanchored = [c for c in cong_calls if c.args.circumscribes is None and c.args.inscribed_in is None]
            if len(cong_calls) == 1 and len(unanchored) == 1:
                return _dung_cong(calls, problem_text), (), []
            return _dung_cong_ghep(calls, problem_text), (), []
        if any(c.args.circumscribes is None and c.args.inscribed_in is None for c in cong_calls):
            raise TuChoi("CURVED_RELATION_UNSUPPORTED", "chưa hỗ trợ trộn khối tròn xoay độc lập với khối đa diện", tuple(c.id for c in cong_calls))
        ky_hieu = _don_vi(calls)
        dung = _Dung(calls, problem_text, ky_hieu, _flip_apices=_flip_apices, _free_h2_sample=_free_h2_sample,
                     _scale_unit=_scale_unit, _shape_units=_shape_units, _free_tilt_sample=_free_tilt_sample)
        if ky_hieu:
            dung.trace.append({"step": "choose_unit", "object": ky_hieu, "rule": "symbolic_length_unit",
                               "calls": sorted(
                                   c.id for c in calls
                                   if any(getattr(c.args, f, None) is not None for f in c.spec.value_fields)
                                   or c.fn in ("polygon_area", "solid_volume")
                               ),
                               "provenance": "LAYOUT_DERIVED",
                               "fact_role": "ILLUSTRATIVE_CONSTRUCTION_QUANTITY",
                               "note": f"mọi độ dài đề cho tỉ lệ với {ky_hieu} ⇒ hình đồng dạng với hình tại {ky_hieu} = 1; "
                                       f"dựng ở {ky_hieu} = 1 (đơn vị, không phải dữ kiện), đáp số = hệ số · {ky_hieu}^bậc"})
        dung.thu_khoi()
        dung.bo_cuc_day()
        dung.giai_phu_thuoc()
        named = plan.get("named_planes") or [] if isinstance(plan, dict) else []
        dung.chon_ba_mat(named)
        phu = {
            x: d
            for d in auxiliary
            for x in (*(d.get("labels") or ([d["label"]] if d.get("label") else [])), *(d.get("point_labels") or ()))
        }
        for s in dung.trace:                             # điểm phụ: DẪN XUẤT, không phải nhãn của đề — ghi rõ ràng buộc
            if s["step"] == "place_point" and s["object"] in phu:
                s.update(binding="AUXILIARY", auxiliary_rule=phu[s["object"]]["rule"],
                         goal=phu[s["object"]].get("goal") or phu[s["object"]].get("premise"))
        dung.mat_phu = [d for d in auxiliary if d.get("rule") in (MAT_SONG_SONG, MAT_HAI_DUONG, MAT_VUONG_DUONG, MAT_RANG_BUOC)]
        dung.ten_mat_phu = ten_mat_phu
        dung.kiem()
        if dung.of("curved_solid"):
            can_use_gram_sphere = (
                not dung.tangent_records
                and all(
                    (cert := dung.curved_certificates.get(c.id)) is not None
                    and cert.get("mode") in ("circumscribes", "inscribed_in")
                    and not cert["kc"].co_truc
                    for c in dung.of("curved_solid")
                )
            )
            if dung._he_so_euclid() is not None or not can_use_gram_sphere:
                dung.chuan_hoa_euclid()
        for d in dung.mat_phu:
            if d.get("point_operand"):
                dung.kiem_mo_ta({"operand": d["point_operand"], "ask": (d.get("targets") or [""])[0]})
        dung.kiem_mat_cat()
        for d in auxiliary:                              # section vertices on stated cut edges (`DINH_CAT_CANH`)
            if d.get("rule") == DINH_CAT_CANH:
                dung.kiem_dinh_cat(d)
        dung.kiem_mat_viet(nhom_mat_nguon(problem_text), named)
        dung.kiem_khang_dinh_loai_hinh()
        chuoi = [d for d in auxiliary if d.get("rule") == "effect-chain"]
        for d in chuoi:
            dung.kiem_mo_ta(d)
        for d in auxiliary:
            if d.get("rule") == "premise-described-point" and isinstance(d.get("operand_tree"), dict):
                dung.kiem_mo_ta({"operand": d["operand_tree"], "ask": d.get("premise")})
        program, hoi = dung.bien_dich(skip_scalar_answers=_skip_scalar_answers)
        from app.simulation.semantic_program.validator import MAX_MEMORY_DECLARATIONS
        if (n := len(program["memory_declarations"])) > MAX_MEMORY_DECLARATIONS:   # a resource budget, typed
            raise TuChoi("IR_MEMORY_BUDGET_EXCEEDED", f"chương trình dựng cần {n} khai báo bộ nhớ > trần "
                         f"{MAX_MEMORY_DECLARATIONS} — không dựng một phần")
        vr = validate_semantic_program(program)
        if not vr.ok:
            raise TuChoi("ENGINE_IR_INVALID", f"IR engine sinh ra không qua thẩm định: {vr.error}")
        to_po = hop_dong_to_po_da_khai(calls)
        spec = hoan_thien_dung_hinh(vr.spec, to_po).spec
        def _co_dinh_nghia(v: Any) -> bool:
            if isinstance(v, dict):
                return bool(v.get("definition")) or any(_co_dinh_nghia(val) for val in v.values())
            if isinstance(v, list):
                return any(_co_dinh_nghia(val) for val in v)
            return False

        if (len(spec.memory_declarations) > MAX_MEMORY_DECLARATIONS
                and (any(d.get("rule") == DINH_CAT_CANH for d in auxiliary) or bool(dung.of("curved_solid"))
                     or (dung.composite and any(k.kind == "prism" for k in dung.khoi.values()))
                     or any(d.get("rule") == "premise-described-point" for d in auxiliary)
                     or any(_co_dinh_nghia(d) for d in auxiliary))):   # C18
            dung.trace.append({"step": "formation_budget", "rule": "pedagogical_expansion_skipped",
                               "declarations": len(spec.memory_declarations), "limit": MAX_MEMORY_DECLARATIONS})
            spec = vr.spec
        G = dung.metric()
        try:
            with _metric.using(G):
                ket = SemanticProgramInterpreter().execute(spec)
        except Exception as e:  # noqa: BLE001 — kernel từ chối ⇒ từ chối có mã, không xấp xỉ
            if getattr(e, "code", None) in _MA_THIET_DIEN_SUY_BIEN:     # giữ mã của kernel cho thiết diện suy biến (review 2, M1)
                raise TuChoi(e.code, str(e)) from None
            raise TuChoi("ENGINE_EXECUTION_FAILED", f"{type(e).__name__}: {e}") from None
        fm = ket.final_memory
        for c in dung.of("ask_distance_lines"):
            d1, d2 = fm.get(f"dt1_{c.id}"), fm.get(f"dt2_{c.id}")
            noi_cheo = any(re.search(r"chéo\s+nhau", unicodedata.normalize("NFC", q[a:b]).lower())
                           for q in c.quotes for a, b in _cum_hoi(c, q, 0, len(q), calls))
            if noi_cheo and d1 is not None and d2 is not None \
                    and (d2.point - d1.point).dot(d1.direction.cross(d2.direction)) == 0:
                raise TuChoi("SKEW_CLAIM_CONTRADICTED", f"{c.id}: đề gọi hai đường là chéo nhau nhưng chúng đồng phẳng "
                             "(cắt nhau hoặc song song) — không trả khoảng cách cho một cấu hình đề nói là khác", (c.id,))
        if not _skip_scalar_answers:
            for c in dung.of("ask_volume"):
                expected = dung.volume_certificates.get(c.args.solid)
                if expected is not None and _binh_phuong(fm.get(hoi[c.id])) != expected:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "thể tích thực thi khác chứng chỉ diện tích Gram × đường cao", (c.id,))
            for c in dung.of("ask_volume_ratio"):
                v_num, v_den = fm.get(f"v_tu_{c.id}"), fm.get(f"v_mau_{c.id}")
                if (_binh_phuong(v_num) != dung.volume_certificates.get(c.args.numerator_solid)
                        or _binh_phuong(v_den) != dung.volume_certificates.get(c.args.denominator_solid)
                        or fm.get(hoi[c.id]) != dung.ratio_certificates.get(c.id)):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "tỉ số thể tích thực thi khác chứng chỉ Gram độc lập", (c.id,))
            for c in dung.of("ask_residual_volume"):
                v_orig = fm.get(f"v_goc_{c.id}")
                if (_binh_phuong(v_orig) != dung.volume_certificates.get(c.args.original_solid)
                        or any(_binh_phuong(fm.get(f"v_cat_{c.id}_{idx}")) != dung.volume_certificates.get(sub_s)
                               for idx, sub_s in enumerate(c.args.subtracted_solids, 1))
                        or _binh_phuong(fm.get(hoi[c.id])) != dung.residual_certificates.get(c.id)):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "thể tích phần còn lại thực thi khác chứng chỉ Gram độc lập", (c.id,))
            for c in dung.of("ask_length_ratio"):
                d2_num, d2_den, ratio = dung.length_ratio_certificates[c.id]
                if (
                    _binh_phuong(fm.get(f"l_tu_{c.id}")) != d2_num
                    or _binh_phuong(fm.get(f"l_mau_{c.id}")) != d2_den
                    or fm.get(hoi[c.id]) != ratio
                ):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "tỉ số độ dài thực thi khác chứng chỉ Gram độc lập", (c.id,))
            for c in dung.of("ask_area_ratio"):
                s2_num, s2_den, ratio = dung.area_ratio_certificates[c.id]
                if (
                    _binh_phuong(fm.get(f"dt_tu_{c.id}")) != s2_num
                    or _binh_phuong(fm.get(f"dt_mau_{c.id}")) != s2_den
                    or fm.get(hoi[c.id]) != ratio
                ):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "tỉ số diện tích thực thi khác chứng chỉ Gram độc lập", (c.id,))
        kernel_ok = all((lambda v: v is not None and (v.x, v.y, v.z) == dung.pts[t])(fm.get(ir_name(t)))
                        for t in dung.pts)
        kernel_ok = kernel_ok and all(isinstance(fm.get(f'gt_{ref}'),Line3)
                                     and point_on_line(fm[f'gt_{ref}'].point,line)
                                     and not fm[f'gt_{ref}'].direction.is_zero()
                                     and fm[f'gt_{ref}'].direction.cross(line.direction).is_zero()
                                     for ref,line in dung.lines.items())
        if not kernel_ok:
            raise TuChoi("ENGINE_SELF_CHECK_FAILED", "điểm kernel thực thi khác bố cục engine")
        if not _skip_scalar_answers:
            for d in chuoi:                       # the composed answer is the asked quantity, not just a value of the chain
                with _metric.using(G):
                    c_ask = next((c for c in calls if c.id == d["ask"]), None)
                    raw_v = fm.get(hoi.get(d["ask"], ""))
                    got_v = Fraction(raw_v) if (c_ask and BAC_DAI_LUONG[c_ask.fn] == 0 and isinstance(raw_v, (int, Fraction))) else _binh_phuong(raw_v)
                    if got_v != dung.kc2_dich(d):
                        raise TuChoi("ENGINE_SELF_CHECK_FAILED", "đáp số của chuỗi khác đại lượng đích tính trực tiếp",
                                     (d["ask"],))
            for c in dung.of("ask_area"):
                if len(c.args.polygon) == 3 and _binh_phuong(fm.get(hoi.get(c.id, ""))) != dung._dt2_tam_giac(*c.args.polygon):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "diện tích tam giác thực thi khác định thức Gram độc lập", (c.id,))
            for c in dung.of("ask_angle_line_plane"):
                if fm.get(hoi.get(c.id, "")) != dung._goc_duong_mat_cos2(tuple(c.args.line), tuple(c.args.plane[:3])):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "góc đường–mặt thực thi khác công thức Gram độc lập", (c.id,))
            for c in dung.of("ask_distance_line_plane"):
                if _binh_phuong(fm.get(hoi.get(c.id, ""))) != dung._kc2_duong_mat(tuple(c.args.line), tuple(c.args.plane[:3])):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "khoảng cách đường–mặt thực thi khác công thức Gram độc lập", (c.id,))
            for c in dung.of("ask_distance_planes"):
                if _binh_phuong(fm.get(hoi.get(c.id, ""))) != dung._kc2_mat_mat(tuple(c.args.plane1[:3]), tuple(c.args.plane2[:3])):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "khoảng cách mặt–mặt thực thi khác công thức Gram độc lập", (c.id,))
            for c in dung.of("ask_angle_lines"):
                if fm.get(hoi.get(c.id, "")) != dung._goc_hai_duong_cos2(tuple(c.args.line1), tuple(c.args.line2)):
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "góc hai đường thực thi khác công thức Gram độc lập", (c.id,))
        if hong := [t for t in dung.sections if not fm[t].is_closed]:
            raise TuChoi("SECTION_EMPTY", f"mặt phẳng không cắt khối thành một đa giác ({hong}) — không có thiết diện để dựng")
        dung.kiem_chung_chi_thiet_dien(fm, hoi)
        for _sname, (solid_var, _kc_cong, r2_cong, ec_cong, tam_var, tx_info) in dung.khoi_cong_ir.items():
            pt_tam = fm.get(tam_var)
            cs_obj = fm.get(solid_var)
            if (pt_tam is None or (pt_tam.x, pt_tam.y, pt_tam.z) != ec_cong
                    or cs_obj is None or (cs_obj.anchor.x, cs_obj.anchor.y, cs_obj.anchor.z) != ec_cong
                    or cs_obj.radius_sq != r2_cong):
                raise TuChoi("ENGINE_SELF_CHECK_FAILED", "khối cầu kernel thực thi khác chứng chỉ tâm–bán kính")
            if tx_info is not None:
                tx_var, foot0 = tx_info
                pt_tx = fm.get(tx_var)
                if pt_tx is None or (pt_tx.x, pt_tx.y, pt_tx.z) != foot0:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", "tiếp điểm nội tiếp thực thi khác chứng chỉ chân vuông góc")
        if not _skip_scalar_answers:
            for c in dung.of(*_HOI_CONG):
                q_cong, _bac_cong = _HOI_CONG[c.fn]
                _svar, kc_cong, r2_cong, _ec_cong, _tv_cong, _tx_cong = dung.khoi_cong_ir[c.args.solid]
                want_cong = _chung_chi_cong(kc_cong, q_cong, r2_cong, None)
                if fm.get(hoi.get(c.id, "")) != want_cong:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{c.id}: giá trị khối cong thực thi khác công thức đóng độc lập", (c.id,))
                dung.trace.append({"step": "certify_answer", "object": c.id, "rule": "independent_closed_form",
                                   "calls": [c.id], "value": dinh_dang(fm[hoi[c.id]])})
        tra, chinh_xac = {}, {}
        for cid, kq in hoi.items():
            v = fm.get(kq)
            bac = BAC_DAI_LUONG[next(c.fn for c in calls if c.id == cid)]
            he = dinh_dang(v)
            chinh_xac[cid] = {"coef": he, "dim": bac if ky_hieu else 0, "unit": ky_hieu if bac else None}
            fn_cid = next(c.fn for c in calls if c.id == cid)
            tra[cid] = f"cos²={he}" if fn_cid.startswith("ask_angle_") else (_hien_thi_ky_hieu(v, bac, ky_hieu) if (ky_hieu and bac) else he)
        for c in dung.of("curved_solid"):
            cert = dung.curved_certificates[c.id]
            solid_var, _kc_c, r2_c, ec_c, tam_var, tx_info = dung.khoi_cong_ir[c.args.solid]
            cs_obj = fm[solid_var]
            rel_goals = [q_c.id for q_c in dung.of(*_HOI_CONG) if q_c.args.solid == c.args.solid and q_c.id in chinh_xac]
            if cert["mode"] == "circumscribes":
                geom_proof = {
                    "verified": True,
                    "invariant": "equidistant_all_polyhedron_vertices",
                    "center_xyz": [str(x) for x in ec_c],
                    "radius_sq": str(r2_c),
                    "vertex_count": len(cert["verts"]),
                    "vertices": list(cert["verts"]),
                }
            else:
                geom_proof = {
                    "verified": True,
                    "invariant": "equidistant_strict_inward_all_faces_and_interior_contacts",
                    "center_xyz": [str(x) for x in ec_c],
                    "radius_sq": str(r2_c),
                    "face_count": len(cert["contacts"]),
                    "contacts": [
                        {"face": list(f), "foot_xyz": [str(x) for x in pt], "strict_interior": True}
                        for f, pt in cert["contacts"]
                    ],
                    "volume_sq": str(cert["volume_sq"]),
                    "volume_surface_identity_verified": cert["volume_surface_identity_verified"],
                }
            exec_proof: dict[str, Any] = {
                "verified": True,
                "ir_object_var": solid_var,
                "anchor_var": tam_var,
                "executed_center_xyz": [str(cs_obj.anchor.x), str(cs_obj.anchor.y), str(cs_obj.anchor.z)],
                "executed_radius_sq": str(cs_obj.radius_sq),
            }
            if tx_info is not None:
                pt_tx = fm[tx_info[0]]
                exec_proof["executed_contact_xyz"] = [str(pt_tx.x), str(pt_tx.y), str(pt_tx.z)]
            dung.relation_certificates.append({
                "schema_version": RELATION_CERTIFICATE_VERSION,
                "relation_id": f"relcert:{c.id}",
                "relation_kind": cert["mode"],
                "subject_id": c.args.solid,
                "target_id": cert["host"],
                "SOURCE_GROUNDING_PROOF": {
                    "verified": True,
                    "call_id": c.id,
                    "fn": c.fn,
                    "quotes": list(c.quotes),
                    "subject": c.args.solid,
                    "target": cert["host"],
                },
                "GEOMETRIC_RELATION_PROOF": geom_proof,
                "KERNEL_EXECUTION_PROOF": exec_proof,
                "RESULT_CERTIFICATE": {
                    "verified": True,
                    "independent_cross_check": True,
                    "answered_goal_ids": rel_goals,
                    "certified_values": {gid: chinh_xac[gid]["coef"] for gid in rel_goals},
                },
            })
        for trec in dung.tangent_records:
            tc = trec["call"]
            solid_var, _kc_c, r2_c, ec_c, tam_var, _tx_i = dung.khoi_cong_ir[trec["sphere_solid"]]
            cs_obj = fm[solid_var]
            plane_label = "(" + "".join(trec["plane"]) + ")"
            exec_tan: dict[str, Any] = {
                "verified": True,
                "ir_object_var": solid_var,
                "anchor_var": tam_var,
                "executed_center_xyz": [str(cs_obj.anchor.x), str(cs_obj.anchor.y), str(cs_obj.anchor.z)],
                "executed_radius_sq": str(cs_obj.radius_sq),
            }
            if trec["contact_point"] is not None:
                pt_cp = fm[ir_name(trec["contact_point"])]
                if (pt_cp.x, pt_cp.y, pt_cp.z) != trec["foot"]:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"{tc.id}: tiếp điểm thực thi khác chứng chỉ tiếp xúc", (tc.id,))
                exec_tan["contact_var"] = ir_name(trec["contact_point"])
                exec_tan["executed_contact_xyz"] = [str(pt_cp.x), str(pt_cp.y), str(pt_cp.z)]
            tan_goals = [
                q_c.id for q_c in calls
                if q_c.id in chinh_xac and (
                    (getattr(q_c.args, "solid", None) == trec["sphere_solid"])
                    or (trec["contact_point"] and trec["contact_point"] in getattr(q_c.args, "segment", ()))
                )
            ]
            dung.relation_certificates.append({
                "schema_version": RELATION_CERTIFICATE_VERSION,
                "relation_id": f"relcert:{tc.id}",
                "relation_kind": "tangent_to",
                "subject_id": trec["sphere_solid"],
                "target_id": plane_label,
                "SOURCE_GROUNDING_PROOF": {
                    "verified": True,
                    "call_id": tc.id,
                    "fn": tc.fn,
                    "quotes": list(tc.quotes),
                    "subject": trec["sphere_solid"],
                    "target": plane_label,
                },
                "GEOMETRIC_RELATION_PROOF": {
                    "verified": True,
                    "invariant": "distance_sq_center_to_plane_equals_radius_sq",
                    "center_xyz": [str(x) for x in ec_c],
                    "plane": list(trec["plane"]),
                    "foot_xyz": [str(x) for x in trec["foot"]],
                    "contact_point": trec["contact_point"],
                    "distance_sq": str(trec["d2"]),
                    "radius_sq": str(r2_c),
                },
                "KERNEL_EXECUTION_PROOF": exec_tan,
                "RESULT_CERTIFICATE": {
                    "verified": True,
                    "independent_cross_check": True,
                    "answered_goal_ids": tan_goals,
                    "certified_values": {gid: chinh_xac[gid]["coef"] for gid in tan_goals},
                },
            })
        # CONTRACT-BE-1: what the source asks = each gate-certified ask's answer variable + the operands of its measure,
        # minus the planner's fresh auxiliary points (a foot H is a construction, not something the problem names; the
        # described point of an `effect-chain` IS named by the problem, "trung điểm của SC").
        gt_labels = {ir_name(d["operand"]["label"]) for d in chuoi if (d.get("operand") or {}).get("label")}
        for d in chuoi:
            for val in (d.get("operand_trees") or {}).values():
                for it in (val if isinstance(val, list) else [val]):
                    if isinstance(it, dict) and it.get("label"):
                        gt_labels.add(ir_name(it["label"]))
        phu_ir = ({ir_name(x) for x in phu} - gt_labels)
        muc_tieu: set[str] = set(gt_labels)
        for st in program["statements"]:
            e = st.get("expr") or {}
            if st.get("target_var") in hoi.values() and e.get("kind") == "measure":
                muc_tieu |= {st["target_var"], *(x for x in (e.get("of"), e.get("wrt")) if x and x not in phu_ir)}
            elif st.get("target_var") in hoi.values() and e.get("kind") == "arith":
                muc_tieu.add(st["target_var"])
        for c in dung.of("ask_volume_ratio"):
            muc_tieu |= {
                f"v_tu_{c.id}", f"v_mau_{c.id}",
                "khoi_" + ir_name(c.args.numerator_solid.replace(".", "_")),
                "khoi_" + ir_name(c.args.denominator_solid.replace(".", "_")),
            }
        for c in dung.of("ask_residual_volume"):
            muc_tieu |= {
                f"v_goc_{c.id}", *(f"v_cat_{c.id}_{i}" for i in range(1, len(c.args.subtracted_solids) + 1)),
                "khoi_" + ir_name(c.args.original_solid.replace(".", "_")),
                *("khoi_" + ir_name(s.replace(".", "_")) for s in c.args.subtracted_solids),
            }
        for c in dung.of("ask_length_ratio"):
            muc_tieu |= {f"l_tu_{c.id}", f"l_mau_{c.id}", f"doan_tu_{c.id}", f"doan_mau_{c.id}"}
        for c in dung.of("ask_area_ratio"):
            muc_tieu |= {f"dt_tu_{c.id}", f"dt_mau_{c.id}", f"dg_tu_{c.id}", f"dg_mau_{c.id}"}
        for c in dung.of("common_perpendicular"):
            muc_tieu.add(f"dvc_{c.id}")
        _gan_dieu_kien_vet(dung.trace, kernel_checked=True, checked_points=frozenset(dung.pts))
        res = KetQuaTuyen("SERVED", answers=tra, trace=dung.trace, program=program, points=dict(dung.pts),
                          metric=G.as_json(), kernel_check=True, spec=spec, exec_result=ket, chart_metric=G,
                          targets=tuple(sorted(muc_tieu)),
                          section_certificates=tuple(dung.section_certificates),
                          relation_certificates=tuple(dung.relation_certificates),
                          answer_exact=chinh_xac, length_unit=ky_hieu, checker=_kiem_tren_hinh(dung), declared_topology=to_po,
                          calls=[{"id": c.id, "fn": c.fn, "args": c.args.model_dump(), "quotes": list(c.quotes)}
                                 for c in calls])
        if dung.free_height_for:
            res.details = {"free_height_for": sorted(dung.free_height_for), "free_h2_sample": str(_free_h2_sample)}
        if dung.derived_quantities:
            res.details = {**(res.details or {}), "derived_quantities": list(dung.derived_quantities)}
        if (
            dung.trig_certificate_specs
            and _scale_unit is None
            and _free_h2_sample is None
            and not _shape_units
            and not dung.free_height_for
        ):
            trig_certs: list[dict[str, Any]] = []
            for spec_raw in dung.trig_certificate_specs:
                tri_resolved = [
                    (dung.tam if v == "__regular_base_center__" else v)
                    for v in spec_raw["derived_right_triangle"]
                ]
                if any(v is None for v in tri_resolved):
                    continue
                aux_map: dict[str, dict[str, Any]] = dict(spec_raw.get("auxiliary_witness_points") or {})
                if "deferred_midpoint_aux" in spec_raw:
                    aux_lbl, ep_a, ep_b = spec_raw["deferred_midpoint_aux"]
                    if ep_a not in dung.pts or ep_b not in dung.pts:
                        continue
                    mid_xyz = tuple((dung.pts[ep_a][k] + dung.pts[ep_b][k]) * Fraction(1, 2) for k in range(3))
                    aux_map[aux_lbl] = {
                        "rule": "segment_midpoint",
                        "endpoints": [ep_a, ep_b],
                        "xyz": mid_xyz,
                    }
                if any(v not in dung.pts and v not in aux_map for v in tri_resolved):
                    continue
                try:
                    tcert = build_trig_construction_certificate(
                        certificate_id=f"trig_cert_{len(trig_certs) + 1}",
                        derived_role=spec_raw["derived_role"],
                        derived_right_triangle=tuple(tri_resolved),
                        perpendicularity_rule=spec_raw["perpendicularity_rule"],
                        perpendicularity_calls=spec_raw["perpendicularity_calls"],
                        angle_witness_kind=spec_raw["angle_witness_kind"],
                        angle_witness_calls=spec_raw["angle_witness_calls"],
                        sin_sq=spec_raw["sin_sq"],
                        cos_sq=spec_raw["cos_sq"],
                        angle_unit=spec_raw.get("angle_unit", "deg"),
                        angle_raw_value=spec_raw.get("angle_raw_value"),
                        trig_identity=spec_raw["trig_identity"],
                        known_side_roles=spec_raw["known_side_roles"],
                        non_side_input_role=spec_raw.get("non_side_input_role"),
                        non_side_input_dimension=spec_raw.get("non_side_input_dimension", "ANGLE"),
                        calls=res.calls,
                        points_by_label=dung.pts,
                        chart_metric=G,
                        length_unit=ky_hieu,
                        auxiliary_witness_points=aux_map or None,
                        extra_premise_calls=spec_raw.get("extra_premise_calls", ()),
                    )
                except TrigCertificateError as exc:
                    raise TuChoi("ENGINE_SELF_CHECK_FAILED", f"chứng chỉ lượng giác không qua tự kiểm: {exc}") from None
                trig_certs.append(tcert)
            if trig_certs:
                res.details = {**(res.details or {}), "trig_construction_certificates": trig_certs}
        if _out_dung is not None:
            _out_dung.append(dung)
        return res, tuple(dung.off_base_anchors), dung.trace
    except TuChoi as e:
        vet = _gan_dieu_kien_vet(dung.trace, kernel_checked=False) if dung else []
        anchors = tuple(dung.off_base_anchors) if dung else ()
        det_data = dict(e.data or {})
        if dung is not None and "consumed_call_ids" not in det_data:
            det_data["consumed_call_ids"] = sorted(dung.dung)
        return KetQuaTuyen("REFUSED", e.code, e.reason, e.calls, trace=vet, details=det_data), anchors, vet


def _thu_mo_phong_minh_hoa(
    problem_text: str,
    plan: Any,
    auxiliary: tuple[dict, ...],
    read_quotes: tuple[str, ...],
    *,
    _audit_sink: dict[str, Any] | None = None,
) -> KetQuaTuyen | None:
    """Simulation-First illustrative realization when construction is feasible but numeric values are undetermined."""
    from .determinacy_audit import _collect_open_segment_representatives

    try:
        calls = doc_ke_hoach(plan)
    except TuChoi:
        return None
    asks = [c for c in calls if c.fn in BAC_DAI_LUONG]
    co_do_dai = [
        c.id
        for c in calls
        if c.fn not in BAC_DAI_LUONG
        and c.fn not in _SCALE_FREE_VALUED
        and bool(_muc_dai_luong_cua_goi((c,)))
    ]
    co_cong_so = any(
        c.fn == "curved_solid" and (c.args.radius is not None or c.args.height is not None)
        for c in calls
    ) or any(
        c.fn == "curved_section" and getattr(c.args, "distance", None) is not None
        for c in calls
    )
    if asks and (co_do_dai or co_cong_so):
        if _audit_sink is not None:
            _audit_sink.update(eligible=False, reason="partial_numeric_dimension_missing")
        return None

    open_reps = _collect_open_segment_representatives(calls, problem_text)
    sec = open_reps[1:] if open_reps else []
    trials: list[
        tuple[
            str,
            Fraction | None,
            Fraction | None,
            tuple[tuple[frozenset[str], Fraction], ...],
            tuple[Fraction, int] | None,
        ]
    ] = [
        ("scale=5", Fraction(5), None, (), None),
        ("scale=5,h2=13", Fraction(5), Fraction(13), (), None),
    ]
    if sec:
        s0 = sec[0]
        trials.extend([
            ("scale=5,shape0=7", Fraction(5), None, ((s0, Fraction(7)),), None),
            ("scale=5,shape0=7,h2=17", Fraction(5), Fraction(17), ((s0, Fraction(7)),), None),
            ("scale=5,shape0=7,h2=17,tilt=2/7", Fraction(5), Fraction(17), ((s0, Fraction(7)),), (Fraction(2, 7), 0)),
        ])
    if len(sec) >= 2:
        s0, s1 = sec[0], sec[1]
        trials.extend([
            ("scale=5,s0=7,s1=11", Fraction(5), None, ((s0, Fraction(7)), (s1, Fraction(11))), None),
            ("scale=5,s0=7,s1=11,h2=17", Fraction(5), Fraction(17), ((s0, Fraction(7)), (s1, Fraction(11))), None),
            ("scale=5,s0=7,s1=11,h2=19,tilt=2/7", Fraction(5), Fraction(19), ((s0, Fraction(7)), (s1, Fraction(11))), (Fraction(2, 7), 0)),
        ])
    trials.extend([
        ("scale=5,h2=17,tilt=2/7", Fraction(5), Fraction(17), (), (Fraction(2, 7), 0)),
        ("h2=13", None, Fraction(13), (), None),
        ("h2=17,tilt=2/7", None, Fraction(17), (), (Fraction(2, 7), 0)),
    ])

    chosen: tuple[str, Fraction | None, Fraction | None, tuple[tuple[frozenset[str], Fraction], ...], tuple[Fraction, int] | None, KetQuaTuyen, _Dung] | None = None
    for label, sc, fh2, su, ft in trials:
        holder: list[_Dung] = []
        rk, _anchors, _tr = _dung_mot_nhanh(
            problem_text,
            plan,
            auxiliary,
            read_quotes,
            _scale_unit=sc,
            _free_h2_sample=fh2,
            _shape_units=su,
            _free_tilt_sample=ft,
            _out_dung=holder,
            _skip_scalar_answers=True,
        )
        if rk.status == "SERVED" and rk.kernel_check is True and holder:
            chosen = (label, sc, fh2, su, ft, rk, holder[0])
            break
    if chosen is None:
        if _audit_sink is not None:
            _audit_sink.update(eligible=True, realized=False, reason="no_valid_illustrative_realization")
        return None

    label, sc, fh2, su, ft, rk, dung_obj = chosen
    ill_params: list[dict[str, Any]] = []
    free_for: list[str] = []
    if sc is not None and dung_obj._scale_segment is not None:
        seg_lbl = "".join(sorted(dung_obj._scale_segment))
        ill_params.append({"kind": "scale_segment", "object": seg_lbl, "value": str(sc)})
        free_for.append(seg_lbl)
    for seg_set, val in su:
        seg_lbl = "".join(sorted(seg_set))
        ill_params.append({"kind": "shape_segment", "object": seg_lbl, "value": str(val)})
        if seg_lbl not in free_for:
            free_for.append(seg_lbl)
    if fh2 is not None and dung_obj.free_height_for:
        for obj_name in sorted(dung_obj.free_height_for):
            ill_params.append({"kind": "height_squared", "object": obj_name, "value": str(fh2)})
            if obj_name not in free_for:
                free_for.append(obj_name)
    if ft is not None:
        ill_params.append({"kind": "tilt_parameter", "tau": str(ft[0]), "dir_idx": ft[1]})
        if "tilt" not in free_for:
            free_for.append("tilt")
    if not free_for:
        free_for.append("illustrative_configuration")

    free_for_unique = list(dict.fromkeys(free_for))
    scene_cfg: dict[str, Any] = {
        "unique": False,
        "kind": "SIMULATION_FIRST_ILLUSTRATIVE",
        "realization_mode": "illustrative_construction_only",
        "numeric_answer_determined": False,
        "free_parameter": "illustrative_parameters",
        "free_for": free_for_unique,
        "illustrative_parameters": ill_params,
        "source_length_supplied": bool(co_do_dai or co_cong_so),
        "scale_origin": "INTERNAL_CONSTRUCTION_CONVENTION",
        "invariance_certificate": None,
    }
    new_details = {**(rk.details or {}), "scene_configuration": scene_cfg}
    if asks:
        new_details["source_goal_completion"] = {
            "schema_version": "source-goal-completion/1",
            "source_goal_fully_satisfied": False,
            "numeric_answer_shown": False,
            "goals": [
                {
                    "goal_id": c.id,
                    "source_request": c.fn,
                    "function": c.fn,
                    "simulation_objective": "GEOMETRIC_TARGET_CONSTRUCTED_AND_VERIFIED",
                    "state": "GOAL_VISUALIZATION_READY",
                    "numeric_source_goal": "NOT_ANSWERED",
                }
                for c in asks
            ],
        }
    new_trace = [
        *rk.trace,
        {
            "step": "realize_simulation_first_illustrative",
            "rule": label,
            "object": free_for_unique,
            "provenance": "INTERNAL_CONSTRUCTION_CONVENTION",
            "fact_role": "ILLUSTRATIVE_CONSTRUCTION_QUANTITY",
            "note": (
                "đề chưa xác định duy nhất kích thước hoặc chỉ yêu cầu dựng hình; cấu hình dưới đây được dựng chính xác "
                "theo quy ước minh họa nội bộ thỏa mọi giả thiết nguồn, không phải đáp số của đề"
            ),
        },
    ]
    if _audit_sink is not None:
        _audit_sink.update(eligible=True, realized=True, rule=label)
    return replace(
        rk,
        answers={},
        answer_exact={},
        trace=new_trace,
        details=new_details,
    )


def dung_tu_loi_goi(problem_text: str, plan: Any, auxiliary: tuple[dict, ...] = (),
                    read_quotes: tuple[str, ...] = (), *,
                    _flip_apices: frozenset[str] = frozenset(),
                    _exploring_mirrors: bool = False,
                    allow_illustrative_construction: bool = False) -> KetQuaTuyen:
    """Dựng + kiểm + thực thi từ lời gọi hàm. Trả `KetQuaTuyen` CHƯA có cảnh (`scene3d=None`) nhưng có `spec` và
    `exec_result` — bày cảnh là việc của tầng trên (`app/ai/function_route.py`), cùng hướng phụ thuộc với
    `ai/pipeline._dung_scene3d`: không module nào trong `app/simulation` nhập `scene3d`/`simulation_state`."""
    res0, anchors0, trace0 = _dung_mot_nhanh(
        problem_text, plan, auxiliary, read_quotes, _flip_apices=_flip_apices
    )
    if (
        res0.status == "REFUSED"
        and (
            res0.code == "MISSING_DIMENSION"
            or (
                res0.code == "UNDERDETERMINED_POINT"
                and any(
                    (c.get("fn") if isinstance(c, dict) else getattr(c, "fn", None))
                    in ("ask_length_ratio", "ask_area_ratio", "ask_volume_ratio")
                    for c in (plan.get("calls") or () if isinstance(plan, dict) else ())
                )
            )
        )
        and not _exploring_mirrors
        and not _flip_apices
    ):
        audit_sink: dict[str, Any] = {}
        inv = _thu_chieu_cao_bat_bien(problem_text, plan, auxiliary, read_quotes, _audit_sink=audit_sink)
        if inv is not None:
            return inv
        if audit_sink:
            res0.details = {**(res0.details or {}), "height_invariance_audit": audit_sink}
        if res0.code == "MISSING_DIMENSION":
            scale_sink: dict[str, Any] = {}
            sc = _thu_chuan_hoa_ty_le(problem_text, plan, auxiliary, read_quotes, _audit_sink=scale_sink)
            if sc is not None:
                return sc
            if scale_sink:
                res0.details = {**(res0.details or {}), "similarity_scale_audit": scale_sink}
            if allow_illustrative_construction:
                ill_sink: dict[str, Any] = {}
                ill = _thu_mo_phong_minh_hoa(problem_text, plan, auxiliary, read_quotes, _audit_sink=ill_sink)
                if ill is not None:
                    return ill
                if ill_sink:
                    res0.details = {**(res0.details or {}), "illustrative_construction_audit": ill_sink}
    if (
        res0.status == "REFUSED"
        and not _exploring_mirrors
        and not _flip_apices
        and (len(anchors0) < 2 or res0.code not in _MIRROR_RETRY_CODES)
        and res0.code in ("MISSING_DIMENSION", "UNDERDETERMINED_POINT", "FOOT_NOT_DETERMINED", "PLANE_NOT_UNIQUE", "FIGURE_NOT_UNIQUE")
    ):
        from .determinacy_audit import audit_determinacy

        res0.details = {
            **(res0.details or {}),
            "determinacy_audit": audit_determinacy(problem_text, plan, auxiliary, read_quotes, res0),
        }
    if _exploring_mirrors or len(anchors0) < 2:
        return res0
    if res0.status != "SERVED" and res0.code not in _MIRROR_RETRY_CODES:
        return res0

    discovered_anchors: list[str] = list(anchors0)
    if len(discovered_anchors) - 1 > MAX_SECONDARY_HEIGHT_ANCHORS:
        vet = _gan_dieu_kien_vet(list(trace0), kernel_checked=False)
        return KetQuaTuyen(
            "REFUSED",
            "AMBIGUOUS_FACT",
            f"hình có {len(discovered_anchors)} điểm neo độ cao độc lập vượt trần tổ hợp dấu an toàn (2^{MAX_SECONDARY_HEIGHT_ANCHORS} = 16)",
            (),
            trace=vet,
        )

    evaluated_flips: set[frozenset[str]] = {frozenset()}
    valid_results: list[tuple[frozenset[str], KetQuaTuyen]] = (
        [(frozenset(), res0)] if res0.status == "SERVED" else []
    )

    while True:
        secondary_anchors = tuple(discovered_anchors[1:])
        pending = [f for f in _non_empty_anchor_flips(secondary_anchors) if f not in evaluated_flips]
        if not pending:
            break
        for flip_set in pending:
            evaluated_flips.add(flip_set)
            res_k, anchors_k, _ = _dung_mot_nhanh(
                problem_text, plan, auxiliary, read_quotes, _flip_apices=flip_set
            )
            for a in anchors_k:
                if a not in discovered_anchors:
                    discovered_anchors.append(a)
                    if len(discovered_anchors) - 1 > MAX_SECONDARY_HEIGHT_ANCHORS:
                        vet = _gan_dieu_kien_vet(list(trace0), kernel_checked=False)
                        return KetQuaTuyen(
                            "REFUSED",
                            "AMBIGUOUS_FACT",
                            f"hình có {len(discovered_anchors)} điểm neo độ cao độc lập vượt trần tổ hợp dấu an toàn (2^{MAX_SECONDARY_HEIGHT_ANCHORS} = 16)",
                            (),
                            trace=vet,
                        )
            if res_k.status == "SERVED":
                valid_results.append((flip_set, res_k))

    if not valid_results:
        return res0

    flip_base, res_base = valid_results[0]
    sig_base = _goal_signature(res_base)
    for flip_k, res_k in valid_results[1:]:
        if _goal_signature(res_k) != sig_base:
            diff_calls = _first_differing_goal_calls(res_base, res_k)
            diff_anchors = sorted(flip_k ^ flip_base) or sorted(discovered_anchors[1:])
            vet = _gan_dieu_kien_vet(list(trace0), kernel_checked=False)
            return KetQuaTuyen(
                "REFUSED",
                "AMBIGUOUS_FACT",
                f"{diff_anchors[0]}: nhiều cấu hình đối xứng qua mặt phẳng đáy thỏa dữ kiện nhưng cho kết quả mục tiêu khác nhau",
                diff_calls,
                trace=vet,
            )
    return res_base
