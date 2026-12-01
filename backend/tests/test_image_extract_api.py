# -*- coding: utf-8 -*-
"""`POST /api/image/extract` + nhánh `image` cũ của `/api/analyze`. 0 lượt gọi mạng.

Local-native decommissioning behavior: `/api/image/extract` validates auth/quota and image
bytes (`400`/`422`/`402`) and then fails closed locally (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED`,
`Cache-Control: no-store`), while `/api/input/prepare` and `image_extraction` fail closed
with zero cloud calls.
"""

from __future__ import annotations

import base64
import io
import json
import logging

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main as main_module
from app.ingestion import image_extraction as ie
from app.ingestion.image import normalize_image
from app.persistence.db import init_db

client = TestClient(main_module.app)


@pytest.fixture(autouse=True)
def _signed_in():
    """Image extraction runs nothing without a server-issued session (`session_required`)."""
    from tests.route_client import sign_in
    client.cookies.clear()
    sign_in(client)


DE = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với đáy và SA = 3. Tính thể tích khối chóp."
TRUONG_PROVENANCE = {"vision_model_identity", "vision_prompt_version", "vision_schema_version",
                     "semantic_prompt_version", "cache_version"}


@pytest.fixture(autouse=True)
def _cache_sach():
    ie.EXTRACTION_CACHE.clear()
    yield
    ie.EXTRACTION_CACHE.clear()


def _b64(fmt="PNG", mau=(255, 255, 255)) -> str:
    buf = io.BytesIO()
    Image.new("RGB", (48, 36), mau).save(buf, format=fmt)
    return base64.b64encode(buf.getvalue()).decode()


def _ban_ghi(**thay) -> dict:
    ban = {
        "problem_text_verbatim": DE, "problem_text_normalized": DE, "math_expressions": [],
        "named_points": ["S", "A", "B", "C", "D"], "named_lines": [], "named_planes": [],
        "named_solids": ["S.ABCD"], "given_relations": [], "has_diagram": False,
        "diagram_observations": [], "text_diagram_conflicts": [], "uncertain_tokens": [],
        "missing_regions": [], "confidence": 0.93,
    }
    ban.update(thay)
    return ban


def _gia(monkeypatch, tra):
    goi: list[int] = []

    class _FakeBoundary(ie.LocalImageOcrBoundary):
        def extract_text(self, image):
            goi.append(1)
            if isinstance(tra, BaseException):
                raise tra
            return tra if isinstance(tra, str) else json.dumps(tra, ensure_ascii=False)

    monkeypatch.setattr(ie, "_LOCAL_OCR_BOUNDARY", _FakeBoundary())
    return goi


def _post(**body):
    return client.post("/api/image/extract", json=body)


def test_base64_hong_400_truoc_khi_can_key():
    r = _post(content="@@@", mime_type="image/png")
    assert r.status_code == 400
    assert r.json()["reason_code"] == "IMAGE_INVALID_ENCODING"


def test_gia_duoi_400():
    r = _post(content=_b64("JPEG"), mime_type="image/png", filename="gia.png")
    assert r.status_code == 400
    assert r.json()["reason_code"] == "IMAGE_TYPE_MISMATCH"


def test_goc_xoay_la_bi_422():
    assert _post(content=_b64(), mime_type="image/png", rotation=45).status_code == 422


def test_anh_hop_le_fail_closed_503_local_only_cloud_vision_disabled(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-gia")
    monkeypatch.setenv("ALLOW_LIVE_AI", "1")
    r = _post(content=_b64(), mime_type="image/png")
    assert r.status_code == 503
    assert r.headers["cache-control"] == "no-store"
    assert r.json()["reason_code"] == "LOCAL_ONLY_CLOUD_VISION_DISABLED"
    assert r.json()["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert "khoa-gia" not in r.text


def test_khach_het_luot_thu_bi_chan_402():
    from app.accounts.policy import GUEST_TRIAL_LIMIT

    init_db()
    khach = TestClient(main_module.app)
    khach.get("/api/auth/me")
    token = khach.cookies.get("algosim_session")
    assert token
    with main_module.SessionLocal() as s:
        from app.accounts import service as accounts_service
        auth = accounts_service.load_session(s, token)
        for _ in range(GUEST_TRIAL_LIMIT):
            accounts_service.consume_guest_trial(s, auth)
        s.commit()
    r = khach.post("/api/image/extract", json={"content": _b64(), "mime_type": "image/png"})
    assert r.status_code == 402


def test_doc_anh_qua_boundary_cache_theo_noi_dung(monkeypatch):
    import asyncio
    goi = _gia(monkeypatch, _ban_ghi())
    anh = normalize_image(base64.b64decode(_b64()), "image/png")

    d = asyncio.run(ie.extract_problem_from_image(anh, "", cache_version=main_module.CACHE_VERSION)).to_response()
    assert d["status"] == "ok" and d["cached"] is False
    assert d["assessment"]["status"] == "ready_for_review"
    assert d["assessment"]["problem_text"] == DE
    assert TRUONG_PROVENANCE <= set(d["provenance"])
    assert d["provenance"]["cache_version"] == main_module.CACHE_VERSION

    d2 = asyncio.run(ie.extract_problem_from_image(anh, "", cache_version=main_module.CACHE_VERSION)).to_response()
    assert d2["cached"] is True and len(goi) == 1

    anh_rot = normalize_image(base64.b64decode(_b64()), "image/png", rotation=90)
    d3 = asyncio.run(ie.extract_problem_from_image(anh_rot, "", cache_version=main_module.CACHE_VERSION)).to_response()
    assert d3["cached"] is False and len(goi) == 2


def test_loi_boundary_va_output_sai_luoc_do(monkeypatch):
    import asyncio
    _gia(monkeypatch, RuntimeError("internal bi-mat-noi-bo"))
    anh = normalize_image(base64.b64decode(_b64()), "image/png")
    with pytest.raises(ie.VisionUnavailable) as exc:
        asyncio.run(ie.extract_problem_from_image(anh, "", cache_version=None))
    assert "bi-mat-noi-bo" not in str(exc.value)

    _gia(monkeypatch, "Đề bài trong ảnh là: Cho hình chóp S.ABCD…")
    with pytest.raises(ie.VisionContractError):
        asyncio.run(ie.extract_problem_from_image(anh, "", cache_version=None))


def test_KHONG_ghi_base64_vao_log(caplog):
    caplog.set_level(logging.DEBUG)
    anh = _b64()
    assert _post(content=anh, mime_type="image/png").status_code == 503
    assert _post(content="@@@", mime_type="image/png").status_code == 400
    assert anh[16:96] not in caplog.text


def test_analyze_image_truc_tiep_bi_tu_choi_400_khong_cham_hybrid(monkeypatch):
    goi: list[str] = []

    async def cam(*a, **k):
        goi.append("called")
        raise AssertionError("không được chạm _analyze_hybrid_route khi gửi image trực tiếp")

    monkeypatch.setattr(main_module, "_analyze_hybrid_route", cam)
    r = client.post("/api/analyze", json={"input": {"type": "image", "content": _b64(), "mime_type": "image/png"}})
    assert r.status_code == 400
    assert r.json()["reason_code"] == "IMAGE_DIRECT_UNSUPPORTED"
    assert goi == []


def test_boundary_to_analyze_staging_replay(monkeypatch, tmp_path):
    import asyncio
    from app.ai import hybrid_offline as HO
    from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism

    payload = _prism()
    corpus_file = tmp_path / "replay.json"
    corpus_file.write_text(
        json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {payload["problem_text"]: payload}}, ensure_ascii=False),
        encoding="utf-8",
    )
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus_file))
    init_db()
    _gia(monkeypatch, _ban_ghi(problem_text_verbatim=payload["problem_text"], problem_text_normalized=payload["problem_text"]))
    anh = normalize_image(base64.b64decode(_b64()), "image/png")
    ext = asyncio.run(ie.extract_problem_from_image(anh, "", cache_version=None)).to_response()
    assert ext["status"] == "ok" and ext["assessment"]["status"] == "ready_for_review"
    r = client.post("/api/analyze", json={"input": {"type": "text", "content": ext["assessment"]["problem_text"]}})
    assert r.status_code == 200
    assert r.json()["route_d"]["status"] == "SERVED"
