# -*- coding: utf-8 -*-
"""PHASE 6.7.1 — cổng phải dùng TÊN ĐÃ PHÂN GIẢI. **0 API call.**

─── LỖI ĐÃ ĐO ĐƯỢC (Phase 6.7, 2/15 lượt) ─────────────────────────────────

Hợp đồng khai `volume(container="S.ABCD", witness="V_S_ABCD")`. Chương trình
**CÓ TÍNH** thể tích:

    assign V_S_ABCD = measure(volume, of="S_ABCD_solid")

Cổng vẫn từ chối, và lời từ chối **vu oan**:

    "witness 'V_S_ABCD' không dẫn xuất từ 'S.ABCD'
     — chương trình khai đáp án chứ không tính nó"

Lưới hoà giải ĐÃ trả lời xong `S.ABCD ≡ S_ABCD_solid` và gán vào `con`; phép
kiểm dẫn xuất ngay dòng dưới lại tra `ob.container`, tức tra TÊN HỢP ĐỒNG trong
một bao đóng chỉ chứa TÊN CHƯƠNG TRÌNH.

─── VÌ SAO CÓ MỘT TEST BẤT BIẾN, KHÔNG CHỈ HAI TEST HIỆN TRƯỜNG ──────────

Đây là lần THỨ BA cùng một lớp lỗi: lưới áp ở cổng này mà không áp ở cổng kia
(C₁a có, C₂ không → sửa; `_semantic_shadow` có, cổng phạm vi đường module không
→ sửa; nay C₁a nửa trong nửa ngoài, và C₁b cũng thiếu).

Hai test hiện trường chỉ chặn đúng hai chỗ đã biết. `test_DOI_TEN_KHONG_DOI_PHAN_
QUYET` chặn CẢ LỚP: đổi tên mọi vật dựng mà giữ nguyên topology thì phán quyết
phải y hệt — bất kể có bao nhiêu cổng và cổng nào đọc tên gì.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path, PurePosixPath

import pytest

from app.simulation.semantic_program.contract import SemanticProgramSpec
from app.simulation.semantic_program.obligations import Obligation
from app.simulation.semantic_program.request_contract import RequestContract
from scripts.evidence_identity_collector import get_git_revision_bytes
from tests.nguon_fixture import verify_and_compile  # W14 5a: ISOLATED (artifact pilot không lưu đề)

GOC = Path(__file__).resolve().parents[3]
DO = GOC / "tests" / "fixtures" / "geometry" / "probes" / "stability-6.7"
RENAME_CORPUS_REVISION = "0146161916971395f4da4d39a453c5ef56c53fe6"


def _hd(rc: dict) -> RequestContract:
    return RequestContract(
        obligations=tuple(
            Obligation(kind=o["kind"], container=o["container"],
                       params=o.get("params") or {})
            for o in rc["obligations"]),
        input_facts=(),
    )


def _luot(ten: str) -> tuple[RequestContract, SemanticProgramSpec]:
    d = json.loads((DO / f"{ten}.json").read_text(encoding="utf-8"))
    return _hd(d["request_contract"]), \
        SemanticProgramSpec.model_validate(d["generated_program"])


# ══ HIỆN TRƯỜNG THẬT — hai lượt Phase 6.7 đã trượt oan ═══════════════════
@pytest.mark.parametrize("ten", ["2-the-tich-lan2", "2-the-tich-lan3"])
def test_luot_tung_TRUOT_OAN_nay_PHAI_QUA(ten):
    """IR thật của lượt đo, không phải spec viết cho vừa test.

    Cả hai lượt: `construct_solid` vào một tên khác `S.ABCD`, rồi
    `measure(volume, of=<tên ấy>)`. Đó là cách làm ĐÚNG.
    """
    hd, spec = _luot(ten)
    kq = verify_and_compile(hd, spec)
    assert kq.executable, f"{kq.stage_reached}: {kq.details}"
    assert kq.servable, kq.details


@pytest.mark.parametrize("ten", ["2-the-tich-lan2", "2-the-tich-lan3"])
def test_dap_an_dung_12_chu_khong_chi_QUA_CONG(ten):
    """Qua cổng mà ra số sai thì bản vá này chỉ mở đường cho một lỗi khác.
    `1/3 · 3² · 4 = 12`, kiểm tay."""
    hd, spec = _luot(ten)
    assert str((verify_and_compile(hd, spec).final_memory or {})
               .get("V_S_ABCD")) == "12"


# ══ BẤT BIẾN: ĐỔI TÊN KHÔNG ĐƯỢC ĐỔI PHÁN QUYẾT ═════════════════════════
#: Hậu tố dùng để đổi tên. Mỗi cái phải NẰM TRONG `_PHU_TO_KIEU` — và có test
#: khẳng định điều đó.
#:
#: ─── VÌ SAO KHÔNG BỊA HẬU TỐ ────────────────────────────────────────────
#:
#: Bản nháp dùng `_pt` cho `point3`, và bất biến đỏ. Đọc kỹ thì ĐỎ OAN: `pt`
#: không nằm trong danh sách phụ tố đã quan sát được, nên không lưới nào hoà
#: giải nổi — và thêm nó vào danh sách là "alias thủ công theo lỗi", đúng thứ
#: Phase 6.6 cấm và một test đang ghim độ dài danh sách để chặn.
#:
#: Bất biến này kiểm **CÁC CỔNG CÓ NHẤT QUÁN VỚI NHAU KHÔNG**, không kiểm lưới
#: phủ được bao nhiêu cách viết. Hai câu hỏi khác nhau: câu sau bị chặn bởi bằng
#: chứng (chỉ thêm phụ tố khi quan sát được mô hình dùng nó), câu trước thì
#: không — mọi cổng phải nhất quán, luôn luôn.
_HAU_TO = {"line3": "_line", "plane3": "_plane", "solid": "_solid",
           "polygon3": "_mat", "point3": "_point", "vector3": "_vector"}


def _ten_hop_dong_noi_toi(hd) -> set[str]:
    """Chữ cái mà HỢP ĐỒNG dùng để gọi tên một vật.

    ─── VÌ SAO CẦN, TỪ 2026-09-01 ─────────────────────────────────────────

    Hợp đồng gọi một mặt phẳng là `(PMN)` — tức nó định danh vật ấy **bằng
    chữ cái các đỉnh**. `P`, `M`, `N` vì thế là *"thứ hợp đồng dùng để nói về
    topology"*, đúng lớp mà docstring của `_doi_ten` đã cấm đổi tên; chúng chỉ
    tình cờ thoát vì trước đây chúng sinh bằng `assign` và fixture chỉ đổi tên
    `construct_*`.

    Chuẩn hoá ràng buộc lần đầu (`contract._rang_buoc_lan_dau`) làm hai dạng
    ấy GIỐNG HỆT nhau — đó là mục đích của nó — nên chỗ tình cờ biến mất và
    nguyên tắc phải được viết ra.

    ⚠️ Đây KHÔNG phải nới bất biến. Nó vẫn đòi mọi vật có đường phân giải
    NGUYÊN TẮC phải chịu được đổi tên. Nó chỉ thôi đòi hệ hoà giải
    `(PMN) ≡ (P_point M_point N_point)` — một phép khớp mờ mà Phase 6.6 đã
    cấm, và là giới hạn có thật đã ghi ở ledger.
    """
    # Tách bằng `nhan_hinh_hoc` — thẩm quyền đã có, đã khoá bằng test riêng.
    # Nó biết `(PMN)` nêu BA đỉnh `P`, `M`, `N`, còn một regex ngây thơ chỉ
    # thấy một chuỗi `PMN`. Viết bản thứ hai ở đây là dựng một luật tách nhãn
    # song song, và hai bản sẽ trôi.
    from app.simulation.semantic_program.source_entities import nhan_hinh_hoc

    chu: set[str] = set()
    for ob in getattr(hd, "obligations", ()) or ():
        for x in (getattr(ob, "container", None), getattr(ob, "witness", None)):
            if isinstance(x, str):
                chu |= set(nhan_hinh_hoc(x)) | {x}
    return chu


def _doi_ten(spec: SemanticProgramSpec, giu: set[str] = frozenset()
             ) -> SemanticProgramSpec:
    """Đổi tên MỌI vật DỰNG RA, giữ nguyên topology và mọi thứ khác.

    Chỉ đụng `target_var` của các câu lệnh dựng và khai báo tương ứng — điểm gốc
    giữ nguyên tên, vì chúng là thứ hợp đồng dùng để nói về topology.
    """
    kieu = {d.name: d.type for d in spec.memory_declarations}
    # ─── ĐỔI TÊN VẬT DỰNG, KHÔNG ĐỔI TÊN ĐẠI LƯỢNG VÔ HƯỚNG ────────────────
    #
    # Chỉ vật dựng bằng `construct_*` mới có TOPOLOGY, tức mới có đường phân
    # giải nguyên tắc. Một `float` sinh bằng `assign` thì danh tính CHÍNH LÀ cái
    # tên — đòi hệ hoà giải `V_S_ABCD ≡ V_total` là đòi khớp mờ, đúng thứ Phase
    # 6.6 đã cấm. Bất biến phải mạnh đúng mức, mạnh quá thì nó đòi một thứ sai.
    tao_ra = {st.target_var for st in spec.statements
              if getattr(st, "kind", "").startswith("construct")} - set(giu)
    doi = {t: t + _HAU_TO.get(kieu.get(t, ""), "_x") for t in tao_ra}

    raw = spec.model_dump(mode="json")
    van = json.dumps(raw, ensure_ascii=False)
    for cu, moi in sorted(doi.items(), key=lambda x: -len(x[0])):
        van = van.replace(f'"{cu}"', f'"{moi}"')
    return SemanticProgramSpec.model_validate(json.loads(van))


def _moi_luot_da_served() -> list:
    """MỌI artifact từng `served` tại mốc corpus C172.

    ⚠️ Đây là chỗ bất biến này TỪNG THỦNG, và nó thủng vì CORPUS chứ không vì
    logic. Bản đầu chỉ chạy trên hai lượt bài thể tích, nơi witness (`V_S_ABCD`)
    sinh bằng `assign` nên không bao giờ bị đổi tên — tức tên witness trong test
    không bao giờ khác tên hợp đồng.

    Bài thiết diện thì khác: witness `Q` sinh bằng `construct_point`, tức nó CÓ
    bị đổi tên. Đúng ca ấy đã lộ ra `check_learner_surface` là cổng THỨ TƯ chưa
    nhận ánh xạ — và bất biến cũ không thấy vì nó chưa từng đọc bài thiết diện.
    Đọc từ mốc bất biến trong Git để việc dọn tài liệu không làm mất ca kiểm thử.
    """
    paths = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", RENAME_CORPUS_REVISION, "docs/evaluation/geometry"],
        cwd=GOC,
        text=True,
        encoding="utf-8",
    ).splitlines()
    cases = []
    for rel in paths:
        path = PurePosixPath(rel)
        if not path.match("docs/evaluation/geometry/*/[0-9]*-lan*.json"):
            continue
        d = json.loads(get_git_revision_bytes(GOC, RENAME_CORPUS_REVISION, rel))
        if d["ban_ghi"].get("servable") and d.get("generated_program"):
            cases.append(pytest.param(d, id=f"{path.parent.name}/{path.stem}"))
    assert len(cases) == 62
    return cases


@pytest.mark.parametrize("d", _moi_luot_da_served())
def test_DOI_TEN_KHONG_DOI_PHAN_QUYET(d):
    """BẤT BIẾN chặn CẢ LỚP lỗi, không chặn từng ca.

    Đổi tên mọi vật dựng mà giữ nguyên topology ⇒ mọi cổng phải cho cùng một
    phán quyết. Cổng nào còn đọc tên gốc của hợp đồng sẽ lệch ở đây, bất kể nó
    nằm ở C₁a, C₁b, C₂, `learner_surface` hay một cổng chưa ai viết.
    """
    hd = RequestContract.model_validate(d["request_contract"])
    spec = SemanticProgramSpec.model_validate(d["generated_program"])
    goc = verify_and_compile(hd, spec)
    moi = verify_and_compile(hd, _doi_ten(spec, _ten_hop_dong_noi_toi(hd)))
    assert (moi.executable, moi.servable) == (goc.executable, goc.servable), (
        f"đổi tên làm đổi phán quyết: {goc.stage_reached} → {moi.stage_reached} "
        f"· {moi.details}"
    )


def test_HAU_TO_deu_DAN_TU_danh_sach_phu_to_that():
    """Nếu test tự bịa hậu tố thì nó đo lưới, không đo cổng — và sẽ đỏ oan."""
    from app.simulation.semantic_program.domain_profile import _PHU_TO_KIEU

    for kieu, h in _HAU_TO.items():
        assert h.lstrip("_") in _PHU_TO_KIEU, f"{kieu} → {h} không phải phụ tố thật"


@pytest.mark.parametrize("ten", ["2-the-tich-lan2", "2-the-tich-lan3"])
def test_DOI_TEN_van_ra_dung_dap_so(ten):
    hd, spec = _luot(ten)
    moi = verify_and_compile(hd, _doi_ten(spec, _ten_hop_dong_noi_toi(hd)))
    assert str((moi.final_memory or {}).get("V_S_ABCD")) == "12"


def test_C1b_cung_nhan_anh_xa():
    """C₁b tra `realized` — một tập TÊN CHƯƠNG TRÌNH. Không đổi tên trước khi
    tra thì mọi nghĩa vụ từng phải hoà giải bị báo "chưa hiện thực hoá" dù biến
    ấy có giá trị thật trong mọi bước."""
    import inspect

    from app.simulation.semantic_program.coverage_gate import (
        check_realized_coverage,
    )

    assert "ten_da_hoa_giai" in inspect.signature(
        check_realized_coverage).parameters
    from app.simulation.semantic_program import route

    assert "ten_da_hoa_giai=c1a.ten_da_hoa_giai" in inspect.getsource(
        route.verify_and_compile) or "ten_da_hoa_giai=c1a" in inspect.getsource(
        route)


# ══ R0 KHÔNG ĐƯỢC YẾU ĐI ═══════════════════════════════════════════════
def _spec_khai_dap_an() -> SemanticProgramSpec:
    """Chương trình KHAI THẲNG thể tích thay vì đo — đúng thứ cổng sinh ra để
    chặn, và bản vá này KHÔNG được mở đường cho nó."""
    return SemanticProgramSpec.model_validate({
        "title": "khai thang dap an",
        # `model_assumption` cho ĐIỂM GỐC — nếu không, grounding chặn trước và
        # test này không bao giờ tới được cổng phủ, tức nó xanh vì lý do sai.
        "memory_declarations": [
            {"name": n, "type": "point3", "initial_value": v,
             "model_assumption": "chọn hệ trục"} for n, v in
            [("A", [0, 0, 0]), ("B", [3, 0, 0]), ("C", [3, 3, 0]),
             ("D", [0, 3, 0]), ("S", [0, 0, 4])]
        ] + [{"name": "S_ABCD_solid", "type": "solid"},
             {"name": "V_S_ABCD", "type": "float"}],
        "statements": [
            {"kind": "construct_solid", "target_var": "S_ABCD_solid",
             "vertices": ["S", "A", "B", "C", "D"],
             "faces": [[1, 2, 3, 4], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]]},
            {"kind": "assign", "target_var": "V_S_ABCD",
             "expr": {"kind": "literal", "value": 12}},
        ],
    })


def test_KHAI_THANG_DAP_AN_van_bi_chan():
    """Vế thứ hai của bản vá, và là vế quan trọng hơn: cổng vẫn phải từ chối
    một chương trình gán thẳng đáp số — kể cả khi đáp số ấy ĐÚNG (12).

    ⚠️ Đọc kèm `test_GROUNDING_khong_bi_dung_toi`: bản nháp đầu của test này
    KHÔNG khai `model_assumption`, và nó "xanh" vì grounding chặn trước — tức
    xanh vì một lý do KHÁC với lý do nó được viết ra. Một test chặn đúng chỗ
    nhưng vì lý do sai là một test sẽ mất hiệu lực lặng lẽ."""
    hd = RequestContract(obligations=(
        Obligation(kind="volume", container="S.ABCD",
                   params={"witness": "V_S_ABCD"}),))
    kq = verify_and_compile(hd, _spec_khai_dap_an())
    assert not kq.servable
    assert any("khai đáp án" in d for d in kq.details), kq.details


def test_loi_tu_choi_NEU_CA_HAI_TEN_khi_da_hoa_giai():
    """Wave 3 đã học một lần: thông điệp chỉ nói tên một phía thì lượt phân tích
    sau phải chạy forensics. Nay nó nói `'S.ABCD' (≡ 'S_ABCD_solid')`."""
    hd = RequestContract(obligations=(
        Obligation(kind="volume", container="S.ABCD",
                   params={"witness": "V_S_ABCD"}),))
    d = verify_and_compile(hd, _spec_khai_dap_an()).details
    assert any("S.ABCD" in x and "S_ABCD_solid" in x for x in d), d


def test_GROUNDING_khong_bi_dung_toi():
    """Bản vá chỉ chạm cổng PHỦ. Grounding (P2) phải nguyên vẹn: một khai báo có
    `initial_value` mà thiếu cả `source_fact_id` lẫn `model_assumption` vẫn phải
    bị chặn."""
    from tests.nguon_fixture import check_grounding  # W14 5a: ISOLATED (hợp đồng không đề)

    spec = SemanticProgramSpec.model_validate({
        "title": "thieu xuat xu",
        "memory_declarations": [
            {"name": "A", "type": "point3", "initial_value": [0, 0, 0]}],
        "statements": [],
    })
    hd = RequestContract(obligations=(), input_facts=())
    assert not check_grounding(hd, spec).ok


def test_model_assumption_KHONG_duoc_mang_dap_an():
    """Khoá riêng điều Phase 6.7.1 nêu: `model_assumption` là kênh cho GIẢ THIẾT
    MÔ HÌNH HOÁ (chọn hệ trục), không phải cửa sau cho đáp số."""
    from tests.nguon_fixture import check_grounding  # W14 5a: ISOLATED (hợp đồng không đề)

    spec = SemanticProgramSpec.model_validate({
        "title": "gia thiet mang dap an",
        "memory_declarations": [
            {"name": "A", "type": "point3", "initial_value": [0, 0, 0],
             "model_assumption": "chọn A làm gốc"},
            {"name": "V", "type": "float", "initial_value": 12,
             "model_assumption": "giả thiết thể tích"},
        ],
        "statements": [],
    })
    hd = RequestContract(obligations=(
        Obligation(kind="volume", container="S", params={"witness": "V"}),),
        input_facts=())
    assert not check_grounding(hd, spec).ok
