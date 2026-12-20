# -*- coding: utf-8 -*-
"""SYNC-LOCK — bảng DANH TÍNH KHO MÃ của `docs/CURRENT_STATE.md` phải khớp NGUỒN.

VÌ SAO CẦN. `CURRENT_STATE.md` là tài liệu có thẩm quyền về "số sống"; `CLAUDE.md`
và `RULES.md` đều cố ý KHÔNG chép số, chúng trỏ về đây. Nhưng bảng danh tính lại
là thứ phải sửa bằng tay sau mỗi wave, và nó đã trôi thật: bảng ghi
`CACHE_VERSION = 25` / `Family / Target = 11 / 22` trong khi nguồn là `26` và
`12 / 23`. Một bảng danh tính SAI còn tệ hơn không có bảng — nó tự tin trả lời
sai, kèm sẵn câu lệnh kiểm mà không ai chạy.

NGUYÊN TẮC: test này KHÔNG viết số nào. Mọi giá trị DẪN XUẤT từ nguồn
(`app.main.CACHE_VERSION`, `build_matrix()` đọc registry), nên nó không tạo ra
nguồn sự thật thứ hai — nó chỉ bắt tài liệu đi theo mã.

Cùng khuôn với các sync-lock đã có (`test_manifest_providers.py`,
`test_capability_descriptors.py`, `graphify-navigation.test.ts`): nhắc thì trôi,
đỏ thì không.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.main import CACHE_VERSION

_DOC = Path(__file__).resolve().parents[2] / "docs" / "evaluation" / "reproducibility.md"
_MARKER = "DANH TÍNH KHO MÃ"


def _identity_block() -> str:
    text = _DOC.read_text(encoding="utf-8")
    start = text.find(_MARKER)
    assert start > 0, f"không tìm thấy khối '{_MARKER}' trong {_DOC}"
    end = text.find("| Candidate |", start)
    assert end > start, "khối danh tính không có điểm kết thúc bảng nhận ra được"
    return text[start:end]


def _bullet(prefix: str) -> str:
    for line in _identity_block().splitlines():
        if prefix in line:
            return line
    raise AssertionError(f"khối danh tính thiếu dòng {prefix!r}")


def test_cache_version_trong_bang_danh_tinh_khop_nguon():
    line = _bullet("CACHE_VERSION")
    assert f'`"{CACHE_VERSION}"`' in line or f"**{CACHE_VERSION}**" in line, (
        f"docs/evaluation/reproducibility.md ghi {line!r} nhưng app.main.CACHE_VERSION là {CACHE_VERSION!r}"
    )


def test_nang_luc_hinh_hoc_trong_bang_danh_tinh_khop_tham_quyen():
    from app.simulation.semantic_program.ir_static_check import (
        _CHU_KY, _KIEU_DO, _KIEU_DUNG,
    )

    line = _bullet("Registry Counts")
    mong = f"`len(_CHU_KY) = {len(_CHU_KY)}`, `len(_KIEU_DUNG) = {len(_KIEU_DUNG)}`, `len(_KIEU_DO) = {len(_KIEU_DO)}`"
    assert mong in line, (
        f"docs/evaluation/reproducibility.md ghi {line!r} nhưng nguồn đếm được {mong}"
    )


def test_bang_danh_tinh_van_giu_cau_lenh_kiem_duoc():
    text = _DOC.read_text(encoding="utf-8")
    assert "freeze_evaluation_candidate.py --verify" in text
    assert "lock_cache_identity.py --verify" in text
