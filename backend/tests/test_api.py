# -*- coding: utf-8 -*-
"""Test API M3 bằng FastAPI TestClient — không cần mạng, không cần key.

Khóa chặt: contract /api/analyze (InputPayload), thông điệp khi thiếu key,
ngân hàng bài (cache envelope), endpoint đã gỡ (tutor-flow cũ, /api/explain) trả 404,
skill còn trên đĩa.
"""

import base64
import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.persistence.db import ReuseMetric, SessionLocal, SimulationCache, init_db
from app.main import DSL_VERSION
from app.main import _cache_key, app

client = TestClient(app)

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    """Mặc định các test chạy trong trạng thái CHƯA cấu hình key."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture(autouse=True)
def signed_in():
    """Routing/caching tests run as a signed-in account (a request without a session runs nothing)."""
    from tests.route_client import sign_in
    client.cookies.clear()
    sign_in(client)


def _analyze(text: str):
    return client.post("/api/analyze", json={"input": {"type": "text", "content": text}})


def _docx_b64(paragraphs) -> str:
    from docx import Document

    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["hasKey"] is False


def test_analyze_de_qua_ngan():
    res = _analyze("ngan")
    assert res.status_code == 400
    assert "quá ngắn" in res.json()["error"]


def test_analyze_input_sai_bi_400():
    """Lỗi chuẩn hóa input → 400 với thông điệp tiếng Việt (không phải 500)."""
    # docx giả (không phải zip)
    fake = base64.b64encode(b"khong phai docx").decode()
    res = client.post(
        "/api/analyze", json={"input": {"type": "document", "content": fake, "filename": "x.docx"}}
    )
    assert res.status_code == 400
    # ảnh mime sai
    img = base64.b64encode(PNG_HEADER + b"x").decode()
    res = client.post(
        "/api/analyze", json={"input": {"type": "image", "content": img, "mime_type": "image/gif"}}
    )
    assert res.status_code == 400


def test_analyze_anh_truc_tiep_bi_chan_va_image_extract_thieu_key_bao_503(monkeypatch):
    """`/api/analyze` từ chối ảnh trực tiếp (400); `/api/image/extract` mặc định local-only chặn đám mây và khi bật `live` thiếu key trả 503."""
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (255, 255, 255)).save(buf, format="PNG")
    img = base64.b64encode(buf.getvalue()).decode()
    r_direct = client.post(
        "/api/analyze", json={"input": {"type": "image", "content": img, "mime_type": "image/png"}}
    )
    assert r_direct.status_code == 400
    assert r_direct.json()["reason_code"] == "IMAGE_DIRECT_UNSUPPORTED"

    r_extract = client.post("/api/image/extract", json={"content": img, "mime_type": "image/png"})
    assert r_extract.status_code == 503
    assert r_extract.json()["reason_code"] == "LOCAL_ONLY_CLOUD_VISION_DISABLED"

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r_live = client.post("/api/image/extract", json={"content": img, "mime_type": "image/png"})
    assert r_live.status_code == 503
    assert r_live.json()["reason_code"] == "LOCAL_ONLY_CLOUD_VISION_DISABLED"
    assert "GEMINI_API_KEY" not in r_live.text


def test_moi_loai_input_van_ban_di_qua_cung_hybrid_route(monkeypatch, tmp_path):
    """text và docx sau chuẩn hóa đều đi qua chung `_analyze_hybrid_route` (không còn `run_pipeline`)."""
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
    with SessionLocal() as sess:
        sess.query(SimulationCache).filter_by(problem_text=payload["problem_text"]).delete()
        sess.commit()

    seen: list[str] = []
    real_hybrid = main_module._analyze_hybrid_route

    async def spy_hybrid(text, mode, api_key, session_cookie):
        seen.append(text)
        return await real_hybrid(text, mode, api_key, session_cookie)

    monkeypatch.setattr(main_module, "_analyze_hybrid_route", spy_hybrid)
    assert not hasattr(main_module, "run_pipeline")

    r1 = client.post("/api/analyze", json={"input": {"type": "text", "content": payload["problem_text"]}})
    r2 = client.post(
        "/api/analyze",
        json={"input": {"type": "document", "content": _docx_b64([payload["problem_text"]]), "filename": "de.docx"}},
    )
    assert r1.status_code == r2.status_code == 200
    assert r1.json()["route_d"]["status"] == "SERVED"
    assert r2.json()["route_d"]["status"] == "SERVED"
    assert len(seen) == 2 and all("ABC.A'B'C'" in s for s in seen)

    r_code = client.post(
        "/api/analyze",
        json={"input": {"type": "code", "content": "def binary_search(a, x):\n    return -1\n", "filename": "bs.py"}},
    )
    assert r_code.status_code == 200
    assert r_code.json()["status"] == "unsupported"
    assert r_code.json()["failure_category"] == "out_of_scope"

    with SessionLocal() as sess:
        sess.query(SimulationCache).filter_by(problem_text=payload["problem_text"]).delete()
        sess.commit()


def test_analyze_thieu_key_bao_huong_dan(monkeypatch):
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = _analyze("Cho hình chóp S.ABCD có đáy là hình vuông cạnh 4, SA = 6. Tính thể tích khối chóp S.ABCD.")
    assert res.status_code == 503
    body = res.json()
    assert body["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
    assert "GEMINI_API_KEY" not in body["error"]


def test_analyze_trung_de_lay_envelope_tu_ngan_hang(monkeypatch, tmp_path):
    """Cache Hybrid `/4`: đề trùng → phản hồi từ DB (`X-Algosim-Cache: hit`), không cần key."""
    from app.ai import hybrid_offline as HO
    from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism

    init_db()
    payload = _prism()
    text = payload["problem_text"]
    corpus_file = tmp_path / "replay.json"
    corpus_file.write_text(
        json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {text: payload}}, ensure_ascii=False),
        encoding="utf-8",
    )
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus_file))
    plan = HO.prepare_staging_replay(text, str(corpus_file))
    assert plan is not None and plan.cache_key is not None
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=plan.cache_key).delete()
        s.commit()

    r1 = _analyze(text)
    assert r1.status_code == 200 and r1.headers["x-algosim-cache"] == "miss"
    r2 = _analyze(text)
    assert r2.status_code == 200 and r2.headers["x-algosim-cache"] == "hit"
    assert r2.json()["route_d"]["status"] == "SERVED"

    with SessionLocal() as s:
        row = s.query(SimulationCache).filter_by(key=plan.cache_key).first()
        assert row is not None and row.hit_count == 1
        s.query(SimulationCache).filter_by(key=plan.cache_key).delete()
        s.commit()


def test_cache_version_o_cot_lech_la_miss():
    """M7.13B (thay cơ chế M7.9 §7): version lưu ở CỘT thay vì nướng vào key —
    policy_version/dsl_version lệch → lookup MISS (không dùng mù), row vẫn
    nhìn thấy được để dọn/thống kê."""
    from app.main import _cache_lookup

    init_db()
    text = "Đề kiểm version-aware cache M7.13B nhé"
    key = _cache_key(text)
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(
            key=key, problem_text=text, simulation_id="x.y",
            envelope_json="{}", dsl_version=DSL_VERSION, policy_version="phiên-bản-cũ",
        ))
        s.commit()
        assert _cache_lookup(s, key) is None  # policy_version lệch → miss

        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(
            key=key, problem_text=text, simulation_id="x.y",
            envelope_json="{}", dsl_version="0.1", policy_version=main_module.CACHE_VERSION,
        ))
        s.commit()
        assert _cache_lookup(s, key) is None  # dsl_version không hỗ trợ → miss

        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(
            key=key, problem_text=text, simulation_id="x.y",
            envelope_json="{}", dsl_version=DSL_VERSION, policy_version=main_module.CACHE_VERSION,
        ))
        s.commit()
        assert _cache_lookup(s, key) is not None  # version khớp → hit

        s.query(SimulationCache).filter_by(key=key).delete()
        s.commit()


def test_cache_version_9_cu_bi_invalidate_sau_bump_10():
    """M13 Task 9: CACHE_VERSION bump "9" → "10" (computation-ownership gate) —
    envelope cache dưới chính sách LUẬT CŨ (policy_version="9", trước khi gate
    tồn tại) không bao giờ được trả lại mù; phải MISS để đề được phân tích lại
    dưới luật mới."""
    from app.main import _cache_lookup

    # M17 W2B-PATCH (bump 19→20): hợp đồng simulate của truy vấn bảng đổi LUẬT
    # (marker ô trống, cột nullable, đòi ĐỦ TẦNG pipeline). Envelope cache sinh
    # dưới luật cũ có thể là spec THIẾU TẦNG — phải MISS để phân tích lại.
    # M17 W2C (bump 20→21): thêm family/target AI-reachable
    # `algorithm.bounded_control_flow` + enum analyze mới ⇒ chính sách classify
    # đổi, envelope cache dưới luật cũ phải MISS để đề được định tuyến lại.
    # M17 W3-LIVE-C1 (bump 23→24): CÙNG LÝ DO — enum `prescribed_procedure` nay
    # splat từ taxonomy nên analyze phát thêm được
    # `positional_representation.character_code_mapping`. Refusal vốn KHÔNG được
    # cache, nhưng envelope OK sinh dưới enum cũ có thể mang target kém phù hợp
    # (mã hoá ký tự từng chỉ lọt khi analyze tình cờ trả "none") ⇒ phải MISS.
    # M17 W3-LIVE-C2 (bump 24→25): `analyze.md` thêm luật phát cho họ positional
    # (quyết theo HÌNH DẠNG ĐẦU VÀO: ký tự ↔ số) và cho bounded_control_flow.
    # Chính sách analyze đổi ⇒ envelope OK sinh dưới luật cũ có thể mang target
    # kém phù hợp (đề mã hoá ký tự từng bị định tuyến theo cơ chế đổi cơ số).
    # W4B-3F (bump 26→27): hợp đồng config của `web.style_model` đổi HÌNH DẠNG —
    # `content` (một khối chữ) thành `heading` + `paragraph`, kèm hai thuộc tính
    # `headingColor`/`headingSize`. Đây là bề mặt LLM điền, nên envelope cache
    # sinh dưới hợp đồng cũ KHÔNG còn validate được; phải MISS để đề được phân
    # tích lại. Lý do đổi: một khối chữ không có tổ tiên/anh em nên bài HTML/CSS
    # không có gì để nói về quan hệ thẻ ↔ hiển thị.
    # W4B-2Z (bump 25→26): thêm family/target AI-reachable `web.style_model` +
    # phơi `web_presentation.*` vào enum `prescribed_procedure` và
    # `requested_operations` ⇒ chính sách định tuyến đổi. Envelope OK sinh dưới
    # luật cũ mang đúng những đề CSS đã bị `generic.rule_scene` nuốt — trả lại
    # mù thì bản sửa định tuyến này vô hiệu với chính các đề nó nhắm tới.
    # M20 W3 (bump 27→28): `analyze.md` + `ANALYZE_SCHEMA` thêm HAI trường bắt
    # buộc `domain_scope`/`simulatability`, và một cổng TẤT ĐỊNH mới đọc chúng
    # để từ chối đề ngoài môn hoặc đề không có cơ chế để mô phỏng. Envelope cache
    # sinh dưới luật cũ ra đời khi phán quyết phạm vi còn do LLM sở hữu — đúng
    # những đề cổng này nhắm tới lại là đúng những đề đã lọt và đã được cache.
    # Trả lại mù thì bản vá vô hiệu với chính chúng.
    # M20 W5 (bump 28→29): miền màu của `web.style_model` nới từ BẢY ô đóng sang
    # mọi mã hex 6 chữ số. Đây là bề mặt LLM ĐIỀN, nên envelope cache sinh dưới
    # luật cũ mang đúng những đề mà bản nới này nhắm tới — đề CSS/màu vốn chỉ
    # chọn được trong bảng. Trả lại mù thì học sinh vẫn nhận bản bảy-ô.
    # M20 (bump 29→30): schema web đưa cho LLM nay phơi thêm hai trường kiểu
    # chữ TIÊU ĐỀ — `headingSize`/`headingColor`. Validator và UI đã nhận chúng
    # từ W4B-3F, riêng schema thì bị bỏ quên, nên mọi bài CSS do AI sinh không
    # bao giờ nói được về kiểu của `<h1>` — mất đúng bài học phân cấp mà bản mẫu
    # dựng ra để dạy. Đây là bề mặt LLM ĐIỀN, nên envelope cache sinh dưới schema
    # cũ mang đúng những đề mà bản vá này nhắm tới; trả lại mù thì bản vá vô hiệu.
    # M20 (bump 30→31): schema web đưa cho LLM vẫn mô tả hợp đồng CŨ `content`,
    # trong khi validator đã chuyển sang `heading` + `paragraph` từ W4B-3F và
    # fail-closed với khoá lạ ⇒ MỌI spec web do AI sinh đều bị từ chối, tức
    # `web.style_model` không tới được qua đường sinh. Envelope cache sinh dưới
    # schema cũ mang đúng những đề mà bản vá này nhắm tới; trả lại mù thì vá vô hiệu.
    # W5A (bump 31→32): thêm family-member/target AI-reachable `color.rgb_model`
    # + phơi `positional_representation.rgb_channel_composition` vào enum
    # `prescribed_procedure` kèm luật phát trong `analyze.md` ⇒ chính sách định
    # tuyến đổi. Envelope OK sinh dưới luật cũ mang đúng những đề màu RGB đã bị
    # `generic.rule_scene` nuốt (dựng thành các bước hé lộ thay vì ba kênh trộn
    # được) — trả lại mù thì bản sửa định tuyến này vô hiệu với chính các đề nó
    # nhắm tới.
    # 33 (2026-08-20): `semantic_program.md` viết lại + `stage_semantic_program`
    # — bề mặt LLM đổi nên analysis cache cũ không còn đáng tin dưới luật mới.
    # 34 (2026-08-21): route ngữ nghĩa NỐI vào `run_pipeline` + thêm
    # `stage_semantic_analyze`. Chính sách định tuyến đổi thật: đề `algorithmic`
    # trước bị `computation_gate` từ chối, nay qua được `execution_authority_gate`
    # — envelope/analysis cache dưới luật cũ mang đúng lớp bài bị từ chối oan.
    # 35 (2026-08-23, vNext): route ngữ nghĩa nay THỰC SỰ được nối vào đường sản
    # phẩm — `main.py` trước đó gọi `run_pipeline` mà KHÔNG truyền
    # `semantic_route`, nên tham số rơi về mặc định `"off"` và
    # `stage_semantic_program` chưa từng chạy cho một người dùng thật. Chính sách
    # định tuyến đổi ở đúng nghĩa đen của nó. Envelope cache sinh dưới luật cũ là
    # kết quả của đường KHÔNG có route sinh — trả lại mù thì bản sửa này vô hiệu
    # với chính những đề nó nhắm tới (bài thuật toán rơi xuống
    # `generic.rule_scene` rồi hiện narration chạy trên hình đứng yên).
    # 36 (2026-08-23, vNext): prompt `semantic_program.md` thêm luật `container`
    # phải là TÊN vùng nhớ đã khai. Probe E2E sau khi bật `serve` bắt được LLM
    # viết `container: {"kind":"literal","value":"([{"}` — tham chiếu một vùng
    # nhớ chưa khai, nên chương trình bị Pydantic vứt trước mọi tầng ngữ nghĩa.
    # Đổi prompt mà không bump thì đề cũ vẫn trả chương trình sinh dưới prompt
    # cũ, và bản sửa đọc như không ăn thua.
    # 37: schema `analyze` ngữ nghĩa đổi hai chỗ — taxonomy thêm
    # `predicate_verdict`/`scalar_accumulation`, và `pred` thành ENUM vị từ kiểm
    # được. Live 24/08 cho thấy đề chuỗi ngoặc `executable=True` rồi rơi mức yếu
    # chỉ vì thiếu `pred`: trường ấy là chuỗi tự do nên mô hình chưa từng biết có
    # vị từ nào để gọi. Không bump thì phân tích cache theo schema cũ vẫn về
    # không kèm `pred`, và bản sửa đọc như không ăn thua.
    # 38: MIỀN HÌNH HỌC KHÔNG GIAN (đổi đề tài, `STATUS_LEDGER §0-2026-08-24`).
    # IR mở 6 `MemoryType` + 5 biểu thức + 3 câu lệnh dựng, và **thẻ văn phạm
    # dẫn xuất từ contract nên nó đi thẳng vào user message** — tức bề mặt prompt
    # đã đổi. Không bump thì mọi đề đã phân tích trả về envelope sinh dưới từ
    # vựng CŨ, nơi `point3`/`plane3` chưa tồn tại, và bản mở IR đọc như không ăn
    # thua.
    # 39: bề mặt `analyze` nay CÓ MIỀN — bài hình học đi qua `geometry_analyze.md`
    # với enum 8 nghĩa vụ, thay vì `semantic_analyze.md` với enum 19. Phase 5
    # (2026-08-24) đo được cái giá của việc không tách: 3/6 chương trình hình học
    # HỢP LỆ khai nghĩa vụ TIN HỌC — `derived_sequence` cho một bài hỏi
    # `point_on_line`, `structural_traversal` cho một bài hỏi `coplanar`. Không
    # bump thì đề hình học đã phân tích vẫn trả hợp đồng khai dưới enum cũ, và
    # bản tách miền đọc như không ăn thua ngay trên chính các đề nó nhắm tới.
    # 40: `geometry_analyze.md` đổi nội dung — gỡ một RÒ RỈ ĐÁP ÁN. Ví dụ cho
    # `params.value` viết "biết rằng thể tích bằng 2/3", mà `2/3` đúng là đáp án
    # `geo_09`/`geo_10`, và nó đứng ngay cạnh câu dạy mô hình khi nào được điền
    # đáp số. Bump theo nghĩa đen của luật (đổi `skills/*.md` ⇒ bump), không vì
    # có cache cần dọn — v39 chưa từng chạy live.
    # 41: mô tả `container`/`witness` trong schema `analyze` nay THEO MIỀN. Bản
    # cũ bắt snake_case cho cả hai — đúng ở Tin học, sai ở hình học (điểm gọi
    # bằng CHỮ HOA). `geo_01` ở Phase 5.5: hợp đồng `witness='m'`, chương trình
    # `M`, C₁a từ chối, và cả hai lượt LLM đều làm ĐÚNG luật được giao. Mô tả
    # trường đi thẳng vào structured output nên nó LÀ bề mặt prompt; không bump
    # thì đề đã phân tích vẫn trả `witness` hạ chữ thường.
    # 42: định tuyến MIỀN nối vào đường sản phẩm — `domain` đi xuống cả hai lượt
    # LLM của route sinh, và `stage_semantic_program` thôi viết cứng tên skill.
    # Khác mọi bump trước ở một điểm: lần này CÓ cache thật cần dọn. Đề hình học
    # nào đã gửi qua sản phẩm đều đang mang sẵn một lời từ chối "ngoài danh mục"
    # trong bảng cache; không bump thì học sinh gửi lại vẫn nhận đúng lời ấy và
    # bản vá đọc như không ăn thua ngay trên chính các đề nó nhắm tới.
    # 43: IR thêm `intersect_line_line`. Thẻ văn phạm sinh từ `contract.py` nên
    # bề mặt prompt đổi mà không file `.md` nào bị sửa — ca dễ quên nhất của luật
    # bump, vì thay đổi nằm ở một model Pydantic.
    # 44: `detect_domain` nhận thêm mệnh đề phủ quyết bằng từ vựng Tin học. Đây
    # là POLICY ĐỊNH TUYẾN — cùng một đề nay có thể đi sang miền khác, nên mọi
    # envelope cache dưới bộ dò cũ đều không còn định danh được bản đã sinh ra
    # nó. Đo được: 4/5 đề Tin học hợp lệ có mượn từ vựng hình học từng bị kéo
    # sang route hình học rồi trả về "ngoài danh mục" — tức bản vá này ĐỔI KẾT
    # QUẢ cho những đề ấy, đúng ca mà bump tồn tại để dọn.
    # 45: IR thêm `construct_polygon` (Phase 6.6). Thẻ văn phạm sinh từ
    # `contract.py` ⇒ bề mặt prompt đổi mà không file `.md` nào bị sửa.
    # 46: `ConstructPointStmt.expr` thu hẹp xuống `PointExpr`; thẻ văn phạm gọi
    # trường ấy là "phép dựng ĐIỂM" ⇒ bề mặt prompt đổi.
    # 47: `geometry_program_generator.md` thêm luật XUẤT XỨ ĐẦY ĐỦ cho mọi
    # điểm khai toạ độ, cộng một bước tự soát trước khi trả lời. Đo được ở
    # CONFIRMATION_V2: 6/10 chi tiết grounding là "có initial_value nhưng
    # thiếu source_fact_id" trên các đỉnh DẪN XUẤT (C, D, B', C', D', S) —
    # mô hình khai `model_assumption` cho hai đỉnh đầu rồi quên phần còn lại.
    # Prompt đổi ⇒ đề cũ trong cache sẽ trả chương trình sinh bằng bản prompt
    # cũ, tức đo nhầm bản.
    # 48: CHUẨN HOÁ THANG (`scale_normalization.py`). `build_request_contract`
    # nay viết lại dữ kiện hình học `AB = a`, `SA = 4a/5` thành `1`, `4/5`
    # TRƯỚC khi mô hình nhìn thấy hợp đồng, và khối dữ kiện trong prompt khai
    # thẳng `a = 1` là do SERVER chốt. Không file `.md` nào bị sửa nhưng đầu
    # vào của lượt sinh chương trình đổi hẳn — cache cũ sẽ trả chương trình
    # viết dưới thang mô hình TỰ chọn (đã quan sát: `a = 25`), tức đo nhầm bản.
    # 49: THẨM ĐỊNH TĨNH vào vòng sửa (`ir_static_check`). Lỗi toán hạng —
    # điểm chưa dựng, `ratio` `2:1`, sai kiểu — trước đây chết ở kernel SAU khi
    # vòng sửa đã đóng, nên mô hình không bao giờ được biết. Nay chúng thành
    # một lời từ chối gửi ngược, tức LƯỢT SINH THỨ HAI nhận prompt khác hẳn.
    # Cache cũ sẽ trả chương trình của bản chưa có đường phản hồi ấy.
    # 50: P0 `NormalizedSourceInvariantGate` — cổng MỚI giữa C₁b và C₂, kiểm
    # hình dựng ra có thoả DỮ KIỆN đề cho không (`AB = 1`, `SA = 4/5`), bất kể
    # chương trình có gắn `source_fact_id` hay không. Đây là đổi CHÍNH SÁCH
    # ĐỊNH TUYẾN: cùng một đề, một chương trình từng được phục vụ nay có thể
    # bị từ chối. Envelope cache sinh dưới luật cũ sẽ được trả lại mà KHÔNG
    # đi qua cổng — đúng ca bump tồn tại để dọn.
    # 51: MỞ NĂNG LỰC — `distance` nay đo được đường×đường (chéo/song song/
    # cắt), đường×mặt và mặt×mặt. Kernel đã có phép tính từ đầu; wave này nối
    # cầu. Đề "khoảng cách giữa hai đường chéo nhau" TỪNG chết ở
    # `GEOMETRY_OPERAND_TYPE` nay chạy tới một con số — tức cùng một đề, cùng
    # một prompt, mà phán quyết ĐỔI. Envelope cache cũ giữ lời từ chối của bản
    # chưa có cầu nối, và trả lại nó là nói rằng hệ vẫn không làm được.
    # 52: THIẾT DIỆN thành kết quả HẠNG NHẤT — thêm kiểu bộ nhớ `section`
    # (schema đổi, tức prompt mô hình đọc đổi) và nghĩa vụ thứ chín
    # `section_matches` (menu classify đổi). Đề thiết diện sinh dưới luật cũ
    # khai thiết diện là `polygon3` và chỉ được kiểm bằng `coplanar` — phép
    # kiểm gần như luôn xanh. Trả lại envelope ấy là phục vụ một chương trình
    # chưa từng đi qua cổng mới, đúng ca bump tồn tại để dọn.
    # 53: HỢP ĐỒNG WITNESS — `witness` nay NULLABLE, và schema analyze có thêm
    # `solid`/`plane`. Cả hai đổi thứ MÔ HÌNH NHÌN THẤY, nên envelope cache cũ
    # sinh dưới schema chật hơn: ở đó "nghĩa vụ không có witness" là câu không
    # nói được (lượt live geo_03 cho ra chuỗi "null"), và `section_matches`
    # không có đường phát hai toán hạng nên checker mạnh nhất của miền hình học
    # chưa từng chấm được lần nào. Trả lại envelope ấy là phục vụ một hợp đồng
    # đã biết là biểu diễn thiếu.
    # 54: PROMPT SINH HÌNH HỌC ĐỔI LUẬT. Bản cũ dạy *"gặp a√2 thì chọn hệ toạ
    # độ khác cho nó thành hữu tỉ"* — đúng khi miền số chỉ có ℚ, và SAI từ khi
    # `EXACT_RADICAL_SUPPORT` đóng: nó dạy mô hình NÉ những đề mà hệ nay trả
    # lời được chính xác. Thêm `angle_cos` + `vector_from_points` vào bảng đại
    # lượng cũng đổi thứ mô hình nhìn thấy. Envelope cache sinh dưới prompt cũ
    # mang dấu vết của một hệ hẹp hơn hệ hiện tại ⇒ phải MISS.
    # 55: BỀ MẶT TỔNG HỢP ĐỔI. Thêm `declare_point` (khai điểm gốc ngay trong
    # dòng chương trình) và `vector_from_points`; thẻ văn phạm nay giới thiệu
    # cả hai, và prompt dạy dùng chúng. Envelope cache sinh dưới bề mặt cũ đến
    # từ một hệ mà mô hình KHÔNG CÓ TỪ để khai điểm gốc — 3/4 ca live đốt trọn
    # lượt tổng hợp đầu tiên vì đúng chỗ ấy. Trả lại envelope ấy là phục vụ một
    # hợp đồng đã biết là chật.
    # 56: BỀ MẶT TỔNG HỢP ĐỔI LẦN NỮA, và lần này là SỬA HAI CHỖ TA NÓI SAI.
    # ① Thẻ văn phạm giới thiệu `construct_plane.through` là `[x,y,z]` toạ độ
    # trong khi trường ấy nhận TÊN ba điểm — tức ta dạy mô hình viết đúng thứ
    # cổng trung thực năng lực vừa dựng để chặn. ② Bảng prompt gắn chữ "nhị
    # diện" cạnh `angle_cos`, và tên phép đo tự nó chứa "cos", nên đề hỏi
    # "côsin" là mô hình chọn nó bất kể toán hạng là đường thẳng — 14 lượt
    # hỏng / 220.898 token trong AUDIT. Thẻ nay còn THEO MIỀN: đề hình học
    # không thấy IR Tin học nữa. Envelope cache sinh dưới bề mặt cũ đến từ một
    # hệ dạy sai kiểu; trả lại mù là phục vụ đúng lỗi đó.
    # 57: ĐỔI KẾT QUẢ, không chỉ đổi lời. `angle_cos_sq` từng mang HAI đại
    # lượng — cos² cho ba cặp toán hạng, sin² cho cặp (đường, mặt) — và bộ
    # chấm mang bản sao của chính lỗi ấy nên không bắt được. Nay cos² ở cả bốn
    # cặp. Cùng một JSON của `fp_5` cho 1/3 trước và 2/3 sau, nên envelope
    # cache sinh dưới luật cũ mang một số đo SAI ĐẠI LƯỢNG, không phải một số
    # đo cũ. Trả lại mù là phục vụ đúng con bug vừa sửa.
    # 58: thẻ hình học GIẤU MẤT `construct_point` suốt nhiều wave — nó dẫn từ
    # `_TOAN_HANG_LENH`, bảng cố ý không chứa câu lệnh ấy (toán hạng của nó
    # nằm trong `expr`). Mô hình dựng mọi điểm phụ bằng `assign`, lối DUY NHẤT
    # nó thấy, rồi chết ở runtime. Nay thẻ dẫn từ `_KIEU_DUNG`, và `assign`
    # hình học được chuẩn hoá thành dạng chuẩn tắc trước khi chạy. Envelope
    # cache sinh dưới thẻ cũ đến từ một hệ thiếu một câu lệnh.
    # 59: NĂNG LỰC MỚI, không phải đổi lời. `translate(point3, vector3) →
    # point3` vào `PointExpr` + `ValueExpr`. Trước nó `vector3` là kiểu
    # CHỈ-GHI: dựng được bằng `vector_from_points` nhưng KHÔNG phép dựng nào
    # tiêu thụ, chỉ `angle_cos` đo. Envelope cache sinh dưới hợp đồng cũ đến
    # từ một hệ không dựng nổi đỉnh tịnh tiến.
    # 60: hợp đồng ô toán hạng ĐỔI CÁCH NÓI và đổi cả cách nhận. Thẻ nay in
    # `tên<point3>`/`tên<vector3>` ở 23 ô thay vì `tên` trần; prompt nói luật
    # ấy bằng một câu KHẲNG ĐỊNH; và hai biên chuẩn hoá mới nhận thứ mô hình
    # thật sự viết — `hoisting` nâng biểu thức dựng lồng thành một ràng buộc
    # có tên, `canonical_geometry_name` gỡ bọc `{"kind":"var"}`. Envelope cache
    # sinh dưới luật cũ đến từ một hệ TỪ CHỐI đúng những chương trình mà bản
    # này nhận — trả lại mù thì bản vá vô hiệu với chính các đề nó nhắm tới.
    # 61: hợp đồng CẢNH đổi — `label` thôi rơi về `id`, thêm `notation`,
    # `vector3` giữ kiểu khai, `events[].object` thôi chở sentinel `system`.
    # Cache giữ nguyên cả envelope, nên không bump là trả lại đúng bề mặt
    # vừa sửa: `khoang_cach_hs √22` và vectơ vẽ thành một chấm không có thật.
    # 62: thêm `plane_perpendicular_to_line` vào văn phạm model-facing. Đề đã
    # phân tích dưới thẻ cũ đến từ một hệ không diễn đạt được phép dựng ấy.
    # 63: `SceneObject` thêm `reference` + `role`. Envelope cache cũ thiếu
    # chúng ⇒ ô soi rỗng dòng vai trò, "Dựa trên" lùi về nhãn dài.
    # 64: văn phạm model-facing thêm `area`. Cache giữ CẢ ENVELOPE, nên đề hỏi
    # diện tích đã phân tích dưới thẻ cũ sẽ mãi trả về mô phỏng thiếu phép đo
    # ấy — hệ sinh ra nó chưa diễn đạt được diện tích.
    # 65: họ hình cong vào văn phạm model-facing (Phase 2). Envelope cache cũ
    # đến từ một hệ không có khái niệm khối cong.
    # 66: prompt thôi từ chối hình cong. Envelope cache cho đề cong là một lời
    # TỪ CHỐI, sinh bởi một hệ nay dựng được hình ấy.
    # 67: cổng phủ đổi phán quyết (nghĩa vụ ĐO dẫn từ measure_contract).
    # Model-facing không đổi; envelope cache cho đề cong là lời TỪ CHỐI cũ.
    # 68: taxonomy thêm `radius`, lược đồ analyze đổi. Đề hỏi bán kính từng
    # được phân tích thành `distance`; envelope cache mang nghĩa vụ sai.
    # 69: thêm `check_radius`. Model-facing không đổi; envelope cache cho đề
    # hỏi bán kính mang `servable=False` mà hệ nay phục vụ được.
    # 70: prompt sinh chương trình đổi. Trả envelope cũ = đo prompt mới bằng
    # kết quả prompt cũ.
    # 71: `check_volume` nhận `curved_solid` + `parse_exact` đọc được π. Đúng
    # tiền lệ 69 (thêm `check_radius`): model-facing không đổi, phán quyết sản
    # phẩm đổi — envelope cache cho đề hỏi thể tích khối cong mang
    # `servable=False` mà hệ nay kiểm chứng và phục vụ được.
    # 72: dữ kiện đề vô hướng nay chuẩn hoá về miền số chính xác, nên
    # `learner_surface` — vốn KHÔNG thoả mãn được cho lớp ca này — cho qua.
    # Envelope cache mang `servable=False` cho đề mà hệ nay phục vụ được.
    # 73: thẻ văn phạm hình học mang nhãn LOẠI trên từng dòng. Bề mặt mô hình
    # đổi ⇒ đề đã cache sẽ trả lại chương trình sinh bởi THẺ CŨ (cùng lý do
    # bump 70). Năng lực và lược đồ không đổi.
    # 74: ô toán hạng trên thẻ in kèm VAI TRÒ (`OPERAND_ROLE_HINTS`). Cùng lý
    # do bump 73 — bề mặt mô hình đổi, đề đã cache trả lại chương trình sinh
    # bởi thẻ CŨ. Ngôn ngữ chấp nhận không đổi.
    # 75: hợp đồng buộc tên nghĩa vụ ↔ vật được đo. KHÁC 73/74: bề mặt mô hình
    # không đổi một byte (thẻ, lược đồ, prompt, năng lực đều giữ nguyên băm).
    # Cùng loại 69/71/72 — envelope đã cache mang `servable=False` +
    # `requested_operation_uncovered` cho đề mà hệ nay chạy tới `served`.
    # 76: đồ thị phụ thuộc vật dẫn xuất trở lại `scene3d`. Bề mặt mô hình đứng
    # yên; payload cache đổi ở ĐÚNG `objects[].depends` của 4 vật.
    # 77: khối cầu khai được bằng TÂM + BÁN KÍNH. Khác 75/76: **bề mặt mô hình
    # đổi thật** (thẻ + lược đồ tổng hợp + năng lực), nên đề đã cache sẽ trả
    # lại chương trình sinh bởi thẻ CŨ. `prompts`/`analyze_schema` không đổi.
    # 78: `area` + `lateral_area` thành nghĩa vụ ⇒ **lược đồ analyze đổi**
    # (a4d5ed7c → 515001b5). Envelope đã cache chở hợp đồng sinh dưới enum
    # cũ, tức thiếu đúng nghĩa vụ mà đề hỏi. IR/thẻ/prompt không đổi.
    # 78 → 79 (2026-09-05, CURVED_CONSTRUCTION_GROUNDING_FOUNDATION):
    # `grammar_card` + `synthesis_schema` đổi — ô `height` và `anchor`
    # tuỳ chọn. Envelope cache cũ KHÔNG còn đúng dưới lược đồ mới, nên
    # đây là bump thật, không phải chạy lại `lock_cache_identity`.
    # 79 → 80 (2026-09-05, CURVED_OBLIGATION_SURFACE_ALIGNMENT): policy
    # định tuyến đổi — cổng phủ nhận `area` trên khối cầu. Kiểm cache cho
    # thấy KHÔNG envelope nào hoá sai (chỉ `status == "ok"` được cache),
    # nên đây là bump theo LUẬT, không phải để dọn rác.
    # 80 → 81 (2026-09-05, CURVED_DISTANCE_WITNESS_VERIFICATION): phần
    # THU HẸP mới là lý do — `_theo_witness_do` không còn đồng nhất chủ
    # thể cho phép đo quan hệ, nên một envelope đã cache có thể phục vụ
    # thứ hệ hiện tại sẽ từ chối.
    # 81 → 82 (2026-09-06, SEGMENT_RELATION_CONSISTENCY_VERIFICATION): đây là
    # bump để DỌN RÁC THẬT, khác hẳn 79→80 và 80→81. Cổng bất biến nguồn nay
    # bác một hình dựng KHÔNG thoả quan hệ chia đoạn của đề — tức chiều đổi là
    # `served → từ chối`. Mà `served` LÀ thứ được cache (`status == "ok"`), nên
    # envelope phục vụ sai của `r3/A` đang nằm trong cache và sẽ được trả lại
    # nguyên vẹn, KHÔNG đi qua cổng mới. Đo bằng một row thật trước khi bump.
    # 82 → 83 (2026-09-06, SEGMENT_RELATION_COVERAGE_HARDENING): cùng LOẠI
    # với 81→82 và cùng lý do — bộ phát quan hệ chia đoạn nay đọc thêm dạng
    # "cắt AB tại M", nên một lớp chương trình `served` trước đây (vd `e4` với
    # `divide_segment(P,Q,1/2)`: sai dữ kiện nhưng VẪN dựng được thiết diện)
    # nay bị bác. `served` là thứ được cache ⇒ row cũ hoá sai. Đo bằng một row
    # `e4` thật trước khi bump: envelope `ban_kinh_t = 21/2` ở v82 vẫn HIT.
    # 83 → 84 (2026-09-07, FRAME_ORIGIN_PROVENANCE_AFFORDANCE): cùng LOẠI
    # với 81→82 và 82→83. Bộ phát `segment_length` nay chạy cho đề cho SỐ, nên
    # một hình đúng TỈ LỆ mà sai THANG — `F = [99,0,0]` cho đề `EF = 10` — nay
    # bị bác. Trước đó nó `served` với `396/5` thay vì `8`, và `served` là thứ
    # được cache. Đo bằng row thật trước khi bump: envelope `396/5` ở v83 vẫn HIT.
    # 84 → 85 (2026-09-07, DERIVED_POINT_CONSTRUCTION_ENFORCEMENT): chốt ⑦
    # bác chương trình khai thẳng toạ độ một điểm mà đề xác định bằng quan hệ
    # chia đoạn. ⚠️ Ca này khác ba bump trước ở MỘT chỗ đáng ghi: envelope cũ
    # có ĐÁP SỐ ĐÚNG (`8`) — thứ sai là MÔ PHỎNG, vì không có bước dựng nào
    # cho `P`. `served` vẫn là thứ được cache, nên row cũ vẫn phải bỏ. Đo bằng
    # row thật trước khi bump: envelope `{"do_dai_pf":"8"}` ở v84 vẫn HIT.
    # 85 → 86 (2026-09-07, MINIMAL_CARD_CONSOLIDATION_AND_FRESH_CONFIRMATION):
    # THẺ VĂN PHẠM đổi hai dòng (`ratio` định nghĩa `t`; thêm dòng `Xuất xứ:`).
    # `grammar_card` e0fbbc84 → 9685b06a, bốn thành phần model-facing còn lại
    # không đổi. Bump vì cache giữ CẢ envelope: đề đã phân tích sẽ trả lại
    # chương trình sinh bởi THẺ CŨ, và lượt đo sau sẽ chấm thẻ mới bằng đầu ra
    # của thẻ cũ — đúng lý do bump 70 và 73.
    # 86 → 87 (2026-09-07, CURVED_MISSING_FAMILY_ROADMAP_AND_OBLIQUE_
    # CYLINDER_ELLIPSE_FOUNDATION): từ vựng hình học mới —
    # `intersect_plane_curved_ellipse` + kiểu `ellipse3`. Ba thành phần
    # model-facing đổi (`grammar_card`, `synthesis_schema`, `capability`);
    # `prompts` và `analyze_schema` không đổi. Bump vì cache giữ CẢ
    # envelope: đề đã phân tích sẽ trả lại chương trình sinh bởi THẺ CŨ,
    # thẻ không có phép elip — đúng lý do bump 70 và 73.
    # 87 → 88 (2026-09-07, SCOPE_GATE_QUANTITY_OBLIGATION_CLUE_REPAIR_
    # AND_ELLIPSE_CONFIRMATION): POLICY ĐỊNH TUYẾN đổi — `co_duong_thuc_thi`
    # nay nhận `area`/`lateral_area`/`radius`/`section_matches`, bốn nghĩa
    # vụ vừa analyze phát được vừa có checker mà cổng đang bác.
    # Bump theo LUẬT (đổi policy định tuyến), đúng tiền lệ 80: KHÔNG
    # envelope cũ nào hoá sai vì lời từ chối `scope` chưa bao giờ được
    # cache. Sáu băm model-facing KHÔNG đổi một byte.
    # 88 → 89 (2026-09-07, PLANE_FROM_EQUATION_REPRESENTATION): LƯỢC ĐỒ đổi —
    # thêm câu lệnh `construct_plane_from_equation`. Ba băm model-facing đổi
    # (`grammar_card`, `synthesis_schema`, `capability`); `prompts` và
    # `analyze_schema` không đổi.
    # ⚠️ Lần bump này MẠNH HƠN ba lần trên, và đúng nghĩa gốc của test này:
    # wave thêm bất biến nguồn `plane_equation`, tức đổi cả PHÁN QUYẾT chứ
    # không riêng đầu vào của mô hình. Một envelope `ok` cache dưới v88 có thể
    # là chương trình mà hệ HÔM NAY từ chối (hình dựng không tỉ lệ với phương
    # trình đề cho) — nên row cũ PHẢI miss, không phải chỉ nên miss.
    # 89 → 90 (2026-09-07, CURVED_SCALAR_AXIS_SCALE_REPAIR): `height` của
    # `construct_curved_solid` nay là toán hạng CÓ KIỂU. `grammar_card` và
    # `capability` đổi; `prompts`, `analyze_schema`, `synthesis_schema` không.
    # Chiều envelope: **rejected → served** (trụ khai bằng `radius + height`
    # trước đây bị `CURVED_ELLIPSE_CROSSES_CAP` oan). Không có chiều ngược
    # lại, nên không envelope `ok` nào hoá sai — bump vì ĐẦU VÀO của mô hình
    # đổi, đúng hạng 86/87/89.
    # 90 → 91 (2026-09-07, CURVED_RADIUS_SLOT_AFFORDANCE_ADJUDICATION): thẻ
    # thêm dòng `Khối cong:` — hai mệnh đề validator cưỡng chế mà thẻ chưa
    # nói. ĐÚNG MỘT băm model-facing đổi (`grammar_card`); luật HỢP LỆ không
    # đổi, nên không envelope `ok` nào hoá sai. Bump vì ĐẦU VÀO của mô hình
    # đổi, đúng lý do bump 70/73/86.
    # 91 → 92 (2026-09-07, NONCONVEX_POLYHEDRON_VOLUME_FOUNDATION): **lần bump
    # DUY NHẤT tới nay mà lý do KHÔNG phải "đầu vào của mô hình đổi"** — SÁU
    # băm model-facing đứng yên từng byte (prompts · grammar_card ·
    # synthesis_schema · analyze_schema · capability · semantic_environment).
    # Lý do là chiều nặng nhất có thể có: **phục vụ số SAI → phục vụ số ĐÚNG**.
    # `volume_polyhedron` cũ cộng `volume_tetrahedron`, tức lấy `abs` từng tứ
    # diện, nên khối LÕM ra `28` thay vì `20` — và ra tới envelope
    # `status = "ok"`, đo được ở
    # `tests/geometry/test_nonconvex_polyhedron_volume.py::test_30_TIEM_7`.
    # `main.py` cache CẢ `envelope_json`, nên row sinh trước bản vá đọc to `28`
    # dưới cùng version. Thêm chiều thứ hai, cũng thật: **served → rejected**
    # cho mặt tự cắt / không phẳng (`POLYHEDRON_FACE_NOT_SIMPLE`,
    # `POLYHEDRON_FACE_NOT_PLANAR`). Row cũ PHẢI miss.
    # 92 → 93 (2026-09-08, POINT_COORDINATE_SOURCE_INVARIANT): lần thứ HAI
    # liên tiếp bump vì PHÁN QUYẾT đổi chứ không vì bề mặt mô hình — sáu băm
    # model-facing đứng yên từng byte. Bất biến nguồn mới cho **toạ độ điểm
    # đề cho tường minh**: trước đó `source_fact_id` được kiểm SỰ TỒN TẠI mà
    # không kiểm SỰ KHỚP, nên `B(99,7,0)` cho đề `B(6,0,0)` vẫn `served` với
    # `V = 540`. Chiều **served (số SAI) → rejected**, chứng minh bằng một ROW
    # THẬT (`PROOF_CACHE_ROW.json`): row `status="ok"` mang `540` vẫn HIT dưới
    # v92 và MISS sau bump.
    # 93 -> 94 (2026-09-08, OBLIQUE_CONE_SECTION_FOUNDATION): tro lai hang
    # bump "dau vao cua mo hinh doi". `intersect_plane_curved_ellipse` nay
    # nhan ca hinh NON, nen o goi y `solid` doi -- va chuoi ay la
    # `description` cua truong, tuc no nam TRONG luoc do gui di. HAI bam
    # doi (`grammar_card`, `synthesis_schema`); `prompts`,
    # `analyze_schema`, `capability` khong doi mot byte.
    # Chieu envelope: **rejected -> served** va chi chieu ay.
    # 94 -> 95 (2026-09-10, DISPLAY_NAME_FINAL_POLISH_AND_RELEASE_REFRESH):
    # hang bump KHAC HAN cac lan truoc -- **noi dung envelope `ok` doi**, khong
    # phai be mat mo hinh. `display_names` thieu ba anh xa cho `ellipse3`, nen
    # hai ca thiet dien xien giao ra `Dien tich «doi tuong»`. Nhan ay nam TRONG
    # `scene3d.objects[].label` cua mot envelope `status="ok"` -- dung loai
    # envelope DUOC cache. Do bang ROW THAT: row v94 mang nhan cu duoc route
    # tra THANG (`provider_bi_goi = 0`), nen hoc sinh doc nhan cu tren ma moi.
    # Bump la cach DUY NHAT lam row ay miss. Model-facing 5/5 KHONG doi.
    # 95 -> 96 (2026-09-20, SYNTHESIS_VISUAL_OBLIGATION_COVERAGE_GATE): cung
    # hang voi 95 (*noi dung envelope `ok` doi*) nhung NANG HON -- doi chinh cau
    # hoi *"envelope nay co duoc `ok` khong"*. Cong phu nghia vu TRUC QUAN bien
    # mot lop ket qua tu **served -> rejected** (canh thieu vat ma nghia vu doi
    # nhin thay -- ca B02 2026-09-15). Lop ay la `status == "ok"`, tuc DUNG loai
    # envelope DUOC cache, va cache hit tra THANG khong chay lai route ==> moi
    # row v95 se di VONG QUA cong moi. Chieu nguoc voi bump 88/93
    # (`rejected -> served`, khong row nao hoa sai). Model-facing 5/5 KHONG doi.
    # 96 -> 97 (2026-09-20, SECTION_PROVENANCE_NORMALIZATION): NOI DUNG CANH
    # trong envelope `ok` doi. Mot vat `polygon3` co du bang chung plane-solid
    # (nghia vu `section_matches` giai duoc + chu trinh khop `cross_section`) nay
    # ra canh mang `type="section"` + `polygon` + `closed` + `section_source`.
    # Do la `scene3d.objects[]` BEN TRONG mot envelope `status="ok"` -- dung loai
    # envelope DUOC cache, va cache hit tra THANG khong dung lai canh.
    # Chieu doi la **rejected -> served** nen khong row nao hoa SAI; nhung
    # envelope `ok` sinh duoi v96 cho de co `section_matches` mang canh
    # `polygon3`, tuc canh frontend KHONG ve duoc thiet dien.
    # Model-facing 5/5 KHONG doi.
    # 97 -> 98 (FACT_GRAPH_CONTRACT_EXTENSION, 2026-09-20): BE MAT MO HINH doi.
    # Hop dong `analyze` mien hinh hoc them o `geometric_relations`; hai bam
    # model-facing doi (`analyze_schema`, `prompts`). Envelope da cache cho mot
    # RequestContract sinh duoi luoc do CU — khong co cho nao cho quan he vuong
    # goc co cau truc. Dung tien le bump 78.
    # 98 -> 99 (ANALYZE_DEFINITIONAL_NORMALIZATION_PROMPT_FIX, 2026-09-21):
    # `geometry_analyze.md` them MOT gach dau dong — tinh chat phat bieu bang
    # LOAI HINH ("tam giac PQR vuong tai P") cung la quan he de NOI. Chi `prompts`
    # doi; `analyze_schema`, `synthesis_schema`, `grammar_card`, `capability`
    # KHONG doi mot byte. Luot live 2026-09-21 do duoc mo hinh bo sot
    # `line(A,B) perp line(A,C)`, nen envelope da cache cho hop dong THIEU dung
    # lop du kien tang dung can — khong bump la do prompt moi bang ket qua
    # prompt cu. Cung tien le bump 70 va 86.
    # 99 -> 100 (PRIMITIVE_COMPILER_SECOND_FAMILY_VERTICAL_SLICE, 2026-09-22):
    # Luoc do `analyze` them `solid_topology` cho lang tru dung; prompt
    # `geometry_analyze.md` them huong dan khai cau truc to-po lang tru dung;
    # compiler ho tro ho hinh hoc thu hai `right_triangle_base_right_prism_volume`.
    # 100 -> 101 (RECTANGULAR_PYRAMID_PRODUCTION_CLOSURE, 2026-09-24):
    # Luoc do `analyze` mo rong `solid_topology` cho hinh chop (pyramid).
    # 101 -> 102 (CUBOID_CUBE_PRISM_SPECIALIZATION_VERTICAL_SLICE, 2026-09-25):
    # Luoc do `analyze` mo rong `solid_topology` cho lăng trụ chuyên biệt (cuboid, cube).
    # 102 -> 103 (HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE, 2026-09-28):
    # be mat mo hinh KHONG doi; NOI DUNG CANH trong envelope `ok` doi (ten khoi
    # theo topology, vai tro dai luong, ket luan gop bi danh, loi ke co cau
    # truc) — cache giu nguyen envelope nen de cu phai miss (tien le 92/93/97).
    # 103 -> 104 (W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW, 2026-09-29):
    # be mat mo hinh KHONG doi; envelope `ok` doi o ba cho: references cua cong
    # thuc chi con vat chu nhac toi, compiler chop/lang tru day tam giac vuong
    # khai do dai de cho (co cong thuc the tich), grounding nhan do dai khop bat
    # bien (rejected -> served). Cache tra thang envelope nen de cu phai miss.
    # 104 -> 105 (W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE, 2026-09-30):
    # be mat mo hinh KHONG doi; grounding tu choi GIVEN ma de khong chung minh
    # duoc (do dai bia) — chieu served -> rejected (tien le 96). Cache tra thang
    # envelope `ok` nen de tung phuc vu voi chieu cao bia phai miss.
    # 105 -> 106 (W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION, 2026-10-02):
    # be mat mo hinh KHONG doi; "AB dai 5 cm" nay gan so 5 cho AB nen GIVEN AC = 5
    # lay tu so ay bi tu choi (served -> rejected), va buoc bo sung dung hinh theo
    # lop doi canh `ok` cua khoi da dien tuyen LLM (S4). Row v105 that van HIT:
    # runs/w14-generic-formation-assumption/diagnostics/PROOF_CACHE_ROW_W14.json.
    # 106 -> 107 (W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE, 2026-10-03):
    # be mat mo hinh KHONG doi; cong gia dinh noi vao route — hai phep do W12 (de
    # thieu AD, chuong trinh giu AD bang bo cuc) tung duoc phuc vu nay bi tu choi
    # (served -> rejected). Row v106 that van HIT:
    # runs/w15-assumption-closure/diagnostics/PROOF_CACHE_ROW_W15.json.
    # 107 -> 108 (W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE, 2026-10-03):
    # be mat mo hinh KHONG doi; chung chi gia dinh doi he so mat phang thuoc CUNG mat
    # phang cua de va khong lay yeu cau chung minh lam tien de — 12 yeu cau tung duoc
    # phuc vu nay bi tu choi (served -> rejected). Row v107 van HIT:
    # runs/w16-premerge-closure/diagnostics/PROOF_CACHE_ROW_W16.json.
    # 108 -> 109 (W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS, 2026-10-04):
    # be mat mo hinh KHONG doi; chung chi gia dinh doi phep dung thiet dien dung DUNG
    # mat phang/khoi cua cau cat trong de, grounding khong lay gia tri chi co trong yeu
    # cau chung minh — 5 yeu cau tung duoc phuc vu nay bi tu choi (served -> rejected).
    # Row v108 van HIT: runs/w17-operation-annotations/diagnostics/PROOF_CACHE_ROW_W17.json.
    # 109 -> 110 (W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS, 2026-10-04):
    # be mat mo hinh KHONG doi; chang construction_binding doi phep dung diem (trung diem,
    # hinh chieu) gan voi quan he cua de bang danh tinh — 6 yeu cau tung duoc phuc vu nay
    # bi tu choi (served -> rejected: tra dich "lan luot", doi ten dich, diem trung toa do,
    # chieu sai duong/mat, cach noi ngoai tu vung). Row v109 van HIT:
    # runs/w18-binding-focus/diagnostics/PROOF_CACHE_ROW_W18.json.
    # 110 -> 111 (W20_REPOSITORY_CLEANUP_AND_PREMERGE_CORRECTNESS_CLOSURE, 2026-10-04):
    # be mat mo hinh KHONG doi; chang construction_binding tu choi diem de dinh nghia bang
    # quan he (trung diem, hinh chieu) ma chuong trinh dat bang toa do (cua chinh no hay cua
    # diem no la bi danh) — 6 yeu cau tung duoc phuc vu nay bi tu choi (served -> rejected;
    # mot ca phuc vu dap so sai). Row v110 van HIT:
    # runs/w20-cleanup-premerge/diagnostics/PROOF_CACHE_ROW_W20.json.
    # 111 -> 112 (regular-square-pyramid-w01, 2026-10-05): be mat mo hinh KHONG doi; envelope phuc vu
    # doi noi dung (nhan du kien khong ky hieu, khoang cach dinh -> mat day la nguon so cua the tich,
    # cong pham vi nhan "do dai"). Hai row v111 van HIT du W1 dung envelope khac:
    # runs/regular-square-pyramid-w01/diagnostics/PROOF_CACHE_ROW_W01.json.
    # 112 -> 113 (regular-square-pyramid-w02, 2026-10-05): be mat mo hinh KHONG doi; envelope phuc vu doi noi
    # dung (doan duong cao SO, khoang cach do bam doan da dung, chieu cao cua cong thuc theo quan he vuong goc).
    # 13 row v112 van HIT du W2 dung envelope khac: runs/regular-square-pyramid-w02/diagnostics/PROOF_CACHE_ROW_W02.json.
    # 113 -> 114 (regular-square-pyramid-w03, 2026-10-06): be mat mo hinh KHONG doi; envelope phuc vu doi noi
    # dung (doan ma de hoi do dai duoc dung truoc dap so, H-W2-2). 13 row v113 van HIT du W3 dung envelope khac:
    # runs/regular-square-pyramid-w03/diagnostics/PROOF_CACHE_ROW_W03.json.
    # 114 -> 115 (regular-square-pyramid-w04, 2026-10-06): be mat mo hinh KHONG doi; envelope phuc vu doi noi
    # dung (doan nam tren canh khoi nhuong net cho canh: boundary_edge_ids + edge_span; loi ke goi vat theo ky hieu
    # cua de, khong ten bien IR). 36 row v114 van HIT du W4 dung envelope khac:
    # runs/regular-square-pyramid-w04/diagnostics/PROOF_CACHE_ROW_W04.json.
    # 115 -> 116 (regular-triangular-pyramid-w01, 2026-10-07): be mat mo hinh KHONG doi; envelope phuc vu doi noi dung
    # (buoc noi canh thiet dien mang ten rieng theo mat, "Giao tuyen cua (alpha) voi mat SAB"; truoc: cung ten thiet
    # dien x4). 35/37 fixture trung byte, hai envelope thiet dien chi khac bon display_label:
    # runs/regular-triangular-pyramid-w01/diagnostics/cache_proof/CACHE_DECISION.json.
    # 116 -> 117 (exact-dimensions, 2026-10-07): be mat mo hinh KHONG doi; bo doc do dai khong lay ve dau cua bieu thuc
    # ("canh day bang 4 + 1" tung duoc phuc vu V = 16, sai) -> served -> refused, hang cache cu giu dap so sai:
    # runs/exact-dimensions/cache/decision.json. 43/43 fixture cu trung byte sau khung affine + metric.
    # 117 -> 118: T8 thiếu kích thước vẫn bị từ chối, nhưng nguyên nhân trong
    # envelope đổi từ UNKNOWN sang SOURCE dựa trên phụ thuộc thể tích thực.
    # 123 -> 124 (regular-hexagonal-pyramid): chóp lục giác đều đọc + T11 (giá trị đã phục vụ đổi, served -> refused C0).
    # 124 -> 125 (regular-prisms): lăng trụ tam/lục giác đều đọc + T12 (served -> refused C0).
    # 125 -> 126 (hybrid-offline-readiness-finalization): bộ đọc độ dài nguồn không đọc nhãn đoạn trong biểu thức/vectơ/
    # giả định ("AB + CD = 5" từng làm bằng chứng GIVEN CD = 5) -> served -> refused; runs/hybrid-offline-readiness-
    # finalization/cache/decision.json.
    # 126 -> 127 (hybrid-architecture-wave1-exact-certificates-planner): be mat mo hinh KHONG doi; envelope phuc vu
    # doi noi dung (segment3 duong cao mang perpendicular_witness -> ky hieu goc vuong). Row v126 THAT do main f0560449
    # ghi khong co witness va van HIT: runs/segment-witness-cache-invalidation/cache/decision.json
    # (khoa bang tests/test_cache_segment_witness_invalidation.py).
    # 127 -> 128 (visual-hybrid-final-corrections): be mat mo hinh KHONG doi; ten hien thi cua envelope phuc vu doi
    # (mat phang ten de viet "(P)" thay "(AB'D')", chu trinh thiet dien tu ky hieu dinh). Row v127 THAT van HIT:
    # runs/visual-hybrid-final-corrections/cache/decision.json (khoa bang tests/test_cache_display_identity_invalidation.py).
    # 128 -> 129 (sphere-sample-source-authority): mat phang cat khoi cong mang vai CONSTRUCT_CUTTING_OBJECT trong envelope phuc vu; row v128 THAT van HIT: runs/sphere-sample-source-authority/cache/decision.json (khoa bang tests/test_cache_curved_cutting_plane_invalidation.py).
    # 129 -> 130 (scene3d-to-hybrid-v2-replacement): nhan chung goc vuong / u_to, buoc dung cua vat do assign sinh, ten mat phang (alpha) va ten nhieu diem kiem dong phang trong envelope phuc vu; row v129 THAT van HIT: runs/scene3d-to-hybrid-v2-replacement/cache/decision.json (khoa bang tests/test_cache_right_angle_witness_invalidation.py).
    # 130 -> 131 (geometry-generalization-and-pedagogical-construction): canh thiet dien mang ly do da kiem chinh xac (justification_text + details.justification) trong envelope phuc vu; row v130 phai MISS (khoa bang tests/test_cache_section_justification_invalidation.py).
    from tests.cache_policy import assert_cache_policy_at_least
    assert_cache_policy_at_least(131)
    init_db()
    text = "Đề kiểm invalidate cache sau khi thêm computation-ownership gate (M13)"
    key = _cache_key(text)
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(
            key=key, problem_text=text, simulation_id="generic.rule_scene",
            envelope_json="{}", dsl_version=DSL_VERSION, policy_version="9",
        ))
        s.commit()
        assert _cache_lookup(s, key) is None  # policy_version="9" (luật cũ) → miss

        s.query(SimulationCache).filter_by(key=key).delete()
        s.commit()


def test_ghi_de_cache_cu_sau_bump_KHONG_vo_khoa(monkeypatch, tmp_path):
    """Đề đã có hàng cache của phiên bản cũ, gặp `CACHE_VERSION = 132` ⇒ phải ghi đè sạch, không 500."""
    from app.ai import hybrid_offline as HO
    from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism

    init_db()
    payload = _prism()
    text = payload["problem_text"]
    corpus_file = tmp_path / "replay.json"
    corpus_file.write_text(
        json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {text: payload}}, ensure_ascii=False),
        encoding="utf-8",
    )
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus_file))
    plan = HO.prepare_staging_replay(text, str(corpus_file))
    assert plan is not None and plan.cache_key is not None
    key = plan.cache_key

    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(
            key=key, problem_text=text, simulation_id="generic.semantic_program",
            envelope_json='{"status":"ok"}', dsl_version=DSL_VERSION,
            policy_version="131:route-d",
        ))
        s.commit()

    res = client.post("/api/analyze", json={"input": {"type": "text", "content": text}})
    assert res.status_code == 200, res.text

    with SessionLocal() as s:
        rows = s.query(SimulationCache).filter_by(key=key).all()
        assert len(rows) == 1, "phải còn ĐÚNG một hàng — ghi đè, không nhân bản"
        assert rows[0].policy_version == main_module.ROUTE_D_CACHE_POLICY
        s.query(SimulationCache).filter_by(key=key).delete()
        s.commit()


def test_khong_cache_ket_qua_unsupported(monkeypatch, tmp_path):
    """Kết quả từ chối (`REFUSED` / `unsupported`) KHÔNG được lưu vào `SimulationCache`."""
    from copy import deepcopy
    from app.ai import hybrid_offline as HO
    from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism

    init_db()
    bad = deepcopy(_prism())
    bad["problem_text"] = bad["problem_text"].replace("AA' = 12.", "AA' = 12. BC = 11.")
    bad["premises"].append({"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "11"}, "quote": "BC = 11."})
    text = bad["problem_text"]
    corpus_file = tmp_path / "replay.json"
    corpus_file.write_text(
        json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {text: bad}}, ensure_ascii=False),
        encoding="utf-8",
    )
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus_file))
    plan = HO.prepare_staging_replay(text, str(corpus_file))
    assert plan is not None and plan.cache_key is not None

    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=plan.cache_key).delete()
        s.commit()

    res = _analyze(text)
    assert res.status_code == 200
    assert res.json()["route_d"]["status"] == "REFUSED"
    assert res.json()["envelope"]["status"] == "unsupported"

    with SessionLocal() as s:
        assert s.query(SimulationCache).filter_by(key=plan.cache_key).first() is None


def test_exact_cache_lan_hai_khong_goi_lai_route(monkeypatch, tmp_path):
    """Cùng đề SERVED gửi 2 lần → lần 2 exact cache hit, route Hybrid không chạy lại."""
    from app.ai import hybrid_offline as HO
    from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism

    init_db()
    payload = _prism()
    text = payload["problem_text"]
    corpus_file = tmp_path / "replay.json"
    corpus_file.write_text(
        json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {text: payload}}, ensure_ascii=False),
        encoding="utf-8",
    )
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus_file))
    plan = HO.prepare_staging_replay(text, str(corpus_file))
    assert plan is not None and plan.cache_key is not None
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=plan.cache_key).delete()
        s.commit()
        before = {r.name: r.count for r in s.query(ReuseMetric).all()}

    calls: list[int] = []
    real_run = HO.run_typed_fact_next_v2_route
    monkeypatch.setattr(HO, "run_typed_fact_next_v2_route", lambda p: calls.append(1) or real_run(p))

    r1 = _analyze(text)
    assert r1.status_code == 200 and r1.headers["x-algosim-cache"] == "miss"
    r2 = _analyze(text)
    assert r2.status_code == 200 and r2.headers["x-algosim-cache"] == "hit"
    assert len(calls) == 1

    with SessionLocal() as s:
        after = {r.name: r.count for r in s.query(ReuseMetric).all()}
        assert after.get("exact_cache_hits", 0) == before.get("exact_cache_hits", 0) + 1
        assert after.get("compose_new_count", 0) == before.get("compose_new_count", 0) + 1
        assert after.get("estimated_llm_calls_saved", 0) >= before.get("estimated_llm_calls_saved", 0) + 1
        s.query(SimulationCache).filter_by(key=plan.cache_key).delete()
        s.commit()


def test_endpoint_tutor_flow_da_xoa():
    """M3 §8: decompose/chat/explain không còn tồn tại — không giữ code chết."""
    assert client.post("/api/decompose", json={"problemText": "x" * 20}).status_code == 404
    assert client.post("/api/chat", json={"message": "hi"}).status_code == 404
    assert client.post("/api/explain", json={"simulation_id": "x", "explain_context": {},
                                             "question": "Vì sao?"}).status_code == 404


def test_chi_con_transcribe_skill_va_cac_skill_legacy_da_xoa():
    from app.ai.skill_loader import SKILLS_DIR, load_skill

    transcribe = load_skill("transcribe")
    assert len(transcribe) > 200
    for retired in (
        "analyze.md",
        "classify.md",
        "simulate.md",
        "explain.md",
        "adapt.md",
        "edit.md",
        "semantic_analyze.md",
        "semantic_program.md",
        "geometry_analyze.md",
        "geometry_program_generator.md",
        "decompose.md",
        "tutor.md",
    ):
        assert not (SKILLS_DIR / retired).exists(), f"Skill legacy vẫn còn trên đĩa: {retired}"
