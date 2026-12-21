# -*- coding: utf-8 -*-
"""regular-hexagonal-pyramid (G05) — chóp lục giác đều qua đúng route sản phẩm (amendment §26, khuôn T11). 0 lượt gọi.

Nhãn ghi trước: `tests/fixtures/geometry/solids/regular-hexagonal-pyramid/labels.json` (oracle `oracle.py`, từ kích thước
đề) + lớp đính chính `label_corrections.json`. Chương trình kiểu mô hình: đáy lục giác đều trong KHUNG AFFINE (cơ sở 60°),
metric dẫn xuất từ đề (`do_luong_cua`), như T8.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
from pathlib import Path
import subprocess
import sys
from fractions import Fraction

import pytest

from tests.geometry.scene3d_test_helper import _dung_scene3d
from app.simulation.semantic_program.assumption_gate import do_luong_cua
from app.simulation.semantic_program.route import verify_and_compile
from app.simulation.semantic_program.shape_constraint import che_muc_tieu, doc_rang_buoc, phan_chua_doc

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = _REPO_ROOT / "tests/fixtures/geometry/solids/regular-hexagonal-pyramid"


def _load_diag_mod(name: str, rel_path: str):
    path = _REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_hex_cases = _load_diag_mod(
    "regular_hexagonal_pyramid_cases",
    "backend/scripts/eval_tools/geometry/regular-hexagonal-pyramid/diagnostics/cases.py",
)
LABELS = _hex_cases.LABELS
hop_dong_va_chuong_trinh = _hex_cases.hop_dong_va_chuong_trinh

SUA = json.loads((RUN / "label_corrections.json").read_text(encoding="utf-8"))["rows"]
MONG = {k: SUA[k]["now"] if k in SUA else r["expect"] for k, r in LABELS.items()}


def test_oracle_doc_lap():
    assert subprocess.run([sys.executable, str((Path(__file__).resolve().parents[3] / "backend/scripts/eval_tools/geometry/regular-hexagonal-pyramid/oracle.py"))], capture_output=True).returncode == 0


@pytest.mark.parametrize("rid", sorted(LABELS))
def test_route_theo_nhan(rid):
    contract, sp = hop_dong_va_chuong_trinh(rid)
    out = verify_and_compile(contract, sp)
    loai, _, gia_tri = MONG[rid].partition(":")
    if loai == "refused":
        assert not out.servable, (out.stage_reached, out.details)
        return
    assert out.servable and out.assumption_certificate == "C1", (out.stage_reached, out.reason_code, out.details)
    canh = _dung_scene3d(sp, contract)
    w = "V" if LABELS[rid]["ask"] == "volume" else "d_SA"
    assert next(o["value"] for o in canh["objects"] if o["id"] == w) == gia_tri
    # Scene3D: khối 7 đỉnh, 7 mặt; metric khung cho renderer (toạ độ cảnh là toạ độ khung, chính xác)
    assert "chart_metric" in canh
    khoi = next(o for o in canh["objects"] if o["id"] == "khoi")
    assert len(khoi["vertex_ids"]) == 7


def test_metric_dan_xuat_tu_de_khong_tu_bo_cuc():
    """Cùng đề, hai bố cục affine khác nhau (tịnh tiến) ⇒ cùng đáp số; đề thiếu chiều cao ⇒ không metric."""
    c, sp = hop_dong_va_chuong_trinh("H1_side_height")
    assert do_luong_cua(LABELS["H1_side_height"]["text"], sp) is not None
    c2, sp2 = hop_dong_va_chuong_trinh("N1_missing_height")
    assert do_luong_cua(LABELS["N1_missing_height"]["text"], sp2) is None


@pytest.mark.parametrize("rid", sorted(LABELS))
def test_bo_doc(rid):
    de = che_muc_tieu(LABELS[rid]["text"])
    rb = doc_rang_buoc(de)
    co = any(r.kind == "regular_hexagonal_pyramid" for r in rb)
    luc_giac = LABELS[rid]["text_claims_regular"] and len(LABELS[rid]["names"]) == 7   # ngũ giác đều: ngoài miền
    assert co == luc_giac, [(r.kind, r.entities) for r in rb]
    if co:
        assert not phan_chua_doc(de)                       # "lục giác đều", cạnh đáy… đều được đọc


_LUC_GIAC_HUU_TI = {"A": [1, -1, 0], "B": [1, 0, -1], "C": [0, 1, -1], "D": [-1, 1, 0], "E": [-1, 0, 1], "F": [0, -1, 1]}


@pytest.mark.parametrize("S, mong", [([1, 1, 1], "served:3"), ([2, 1, 0], "refused")], ids=["nhat_quan", "dinh_lech"])
def test_c0_luc_giac_deu_huu_ti(S, mong):
    """Lục giác đều CÓ toạ độ hữu tỉ (mặt x + y + z = 0, cạnh √2); đỉnh trên trục (1,1,1) cao √3 ⇒ V = (√3/2)·2·√3 = 3."""
    M = _load_diag_mod(
        "regular_hex_c0_whole_solid_cases",
        "backend/scripts/eval_tools/geometry/whole-solid-grounding/diagnostics/c0_whole_solid_cases.py",
    )
    M.LABELS["_hex"] = {"text": "Cho hình chóp lục giác đều S.ABCDEF với {coords}. Tính thể tích khối chóp S.ABCDEF.",
                        "points": {**_LUC_GIAC_HUU_TI, "S": S},
                        "solid": {"kind": "pyramid", "apex": "S", "base": list("ABCDEF")}}
    try:
        _de, c, sp = M.hop_dong_va_chuong_trinh("_hex")
    finally:
        M.LABELS.pop("_hex", None)
    out = verify_and_compile(c, sp)
    if mong == "refused":
        assert (out.servable, out.reason_code) == (False, "SOURCE_SHAPE_CONTRADICTS_COORDINATES")
        return
    from app.simulation.semantic_program.interpreter import SemanticProgramInterpreter
    assert out.servable and out.assumption_certificate == "C0"
    assert Fraction(str(SemanticProgramInterpreter().execute(sp).final_memory["V"])) == 3
