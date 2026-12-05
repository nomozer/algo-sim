# -*- coding: utf-8 -*-
"""M18 — LƯỢT DÙNG THỬ CỦA KHÁCH DO MÁY CHỦ ĐẾM.

§37 nói thẳng cái phải chặn: "khách có lượt vô hạn chỉ bằng cách xoá state phía
client". Đó chính xác là điều xảy ra nếu cờ nằm ở localStorage — nên nó nằm ở
`auth_sessions.guest_trials_used`, và bài kiểm dưới đây mô phỏng đúng thao tác
xoá sạch trình duyệt để chứng minh nó không đủ.

Suite chạy offline: `/api/analyze` bị chặn ở cổng lượt thử TRƯỚC khi chạm tới
ingestion hay LLM, nên không bài nào ở đây cần mạng.
"""

from __future__ import annotations

import pytest

from app.accounts.policy import GUEST_TRIAL_LIMIT
from tests.conftest_classroom import TEST_PASSWORD, api, new_client, register  # noqa: F401

BODY = {"input": {"type": "text", "content": "Mô phỏng cổng AND với hai đầu vào."}}


def analyze(client):
    return client.post("/api/analyze", json=BODY)


class TestLuotDungThu:
    def test_khach_moi_mo_trang_co_dung_mot_luot(self, api):
        me = api.get("/api/auth/me").json()
        assert me["user"] is None
        assert me["entitlement"]["trialsLeft"] == GUEST_TRIAL_LIMIT
        assert me["entitlement"]["canRunSimulation"] is True

    def test_khach_KHONG_co_quyen_luu_lich_su_ben_va_khong_con_truong_lop_hoc(self, api):
        ent = api.get("/api/auth/me").json()["entitlement"]
        assert ent["canPersistHistory"] is False
        assert "canJoinClass" not in ent
        assert "canOwnClass" not in ent
        assert "canReceiveAssignment" not in ent

    def test_de_bi_TU_CHOI_khong_an_mat_luot_duy_nhat(self, api, monkeypatch):
        """Lượt chỉ tính khi RA ĐƯỢC mô phỏng.

        Ở mặc định `local-only-scoped`, đề ngoài miền bị từ chối `200 unsupported`
        không tiêu lượt; khi bật `HYBRID_ROUTE_MODE=live` thiếu `GEMINI_API_KEY`
        trả `503` cũng không tiêu lượt.
        """
        api.get("/api/auth/me")              # the guest session the app opens on first load
        r_local = analyze(api)
        assert r_local.status_code == 200 and r_local.json()["status"] == "unsupported"
        assert api.get("/api/auth/me").json()["entitlement"]["trialsLeft"] == GUEST_TRIAL_LIMIT
        monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
        r = analyze(api)
        assert r.status_code == 503
        assert api.get("/api/auth/me").json()["entitlement"]["trialsLeft"] == GUEST_TRIAL_LIMIT

    def test_het_luot_thi_analyze_BI_CHAN_truoc_khi_cham_pipeline(self, api, monkeypatch):
        """Tiêu hết lượt bằng đúng đường mà một lượt thành công đi qua."""
        _use_up_trial(api)
        r = analyze(api)
        assert r.status_code == 402
        assert r.json()["reason_code"] == "guest_trial_exhausted"

    def test_XOA_STATE_PHIA_CLIENT_van_khong_co_them_luot(self, api):
        """§37.1 — bài kiểm trung tâm của file này.

        Mô phỏng đúng thao tác mà một cờ localStorage không chống nổi: client
        vứt sạch state của CHÍNH NÓ rồi hỏi lại máy chủ. Cổng vẫn đóng, vì con
        số nằm ở `auth_sessions.guest_trials_used` chứ không ở trình duyệt.

        Cái này KHÔNG chứng minh "không thể có lượt thứ hai" — xoá cookie thì
        được một phiên mới, và đó là giới hạn cố hữu của phiên ẩn danh, khai ở
        `test_dang_xuat_KHONG_tra_lai_luot_cho_khach` bên dưới. Nó chứng minh
        đúng điều §37.1 đòi: chính sách KHÔNG sống ở client.
        """
        _use_up_trial(api)
        assert analyze(api).status_code == 402
        # "Xoá state phía client" — giữ đúng cookie phiên, bỏ mọi thứ khác.
        token = api.cookies.get("algosim_session")
        api.cookies.clear()
        api.cookies.set("algosim_session", token)
        assert analyze(api).status_code == 402
        assert api.get("/api/auth/me").json()["entitlement"]["trialsLeft"] == 0

    def test_dang_nhap_thi_HET_gioi_han_va_KHONG_mat_phien_cu(self, api):
        """§5 — chuyển sang tài khoản không được vứt bỏ phiên đang có."""
        _use_up_trial(api)
        assert analyze(api).status_code == 402
        register(api, email="an@lop.test", name="An")
        me = api.get("/api/auth/me").json()
        assert me["user"]["role"] == "student"
        assert me["entitlement"]["trialsLeft"] is None  # không còn giới hạn khách
        # Không còn bị cổng 402 chặn (mặc định local-only-scoped đi qua cổng vào domain gate -> 200 unsupported).
        r_after = analyze(api)
        assert r_after.status_code == 200
        assert r_after.json()["status"] == "unsupported"

    def test_dang_xuat_KHONG_tra_lai_luot_cho_khach(self, api):
        """Nếu đăng xuất cấp lại lượt thì 'một lượt' chỉ là gợi ý."""
        _use_up_trial(api)
        register(api, email="an@lop.test", name="An")
        api.post("/api/auth/logout")
        # Phiên cũ đã bị xoá; client nhận phiên KHÁCH mới ⇒ có lượt mới.
        # Đây là GIỚI HẠN ĐÃ BIẾT, khai ở CLASSROOM_AUTH_CONTRACT §Giới hạn:
        # chống được việc xoá localStorage, KHÔNG chống được người cố tình xoá
        # cookie. Bài kiểm này khoá HÀNH VI ĐÓ lại để nó không âm thầm đổi.
        me = api.get("/api/auth/me").json()
        assert me["user"] is None
        assert me["entitlement"]["trialsLeft"] == GUEST_TRIAL_LIMIT


def _use_up_trial(client):
    """Tiêu một lượt qua ĐÚNG đường máy chủ dùng, không sửa DB tay."""
    import app.main as main_mod

    client.get("/api/auth/me")  # đảm bảo có phiên
    token = client.cookies.get("algosim_session")
    assert token, "chưa cấp cookie phiên"
    from app.accounts.router import finalize_analysis_usage, reserve_analysis_usage

    # The usage ledger is that path: reserve an attempt, then charge it as served.
    reservation = reserve_analysis_usage(token, "a" + "e" * 32)
    assert not isinstance(reservation, tuple), reservation
    finalize_analysis_usage(reservation, served=True)


def test_admin_guest_trial_limit_co_hieu_luc_runtime_va_chan_0(api):
    """Admin cập nhật guestTrialLimit tác động ngay tới /api/auth/me, reserve_analysis_usage và /api/analyze (gồm cả = 0)."""
    from app.accounts import router as accounts_router
    from app.accounts import service as accounts_service
    from app.accounts.router import finalize_analysis_usage, reserve_analysis_usage

    with accounts_router.SessionLocal() as db:
        accounts_service.upsert_or_rotate_admin_credentials(
            db,
            password=TEST_PASSWORD,
            email="trial.admin@axo.edu.vn",
            display_name="Trial Admin",
            create_if_missing=True,
        )
        db.commit()

    admin_client = new_client(api)
    assert admin_client.post(
        "/api/auth/login",
        json={"identifier": "trial.admin@axo.edu.vn", "password": TEST_PASSWORD},
    ).status_code == 200

    # 1. Admin sets guestTrialLimit = 2 -> fresh guest sees trialsLeft = 2 and can reserve 2 attempts, 3rd returns 402
    r_set2 = admin_client.put("/api/admin/settings", json={"guestTrialLimit": 2})
    assert r_set2.status_code == 200
    assert r_set2.json()["settings"]["guestTrialLimit"] == 2

    guest2 = new_client(api)
    me2 = guest2.get("/api/auth/me").json()
    assert me2["entitlement"]["trialsLeft"] == 2
    assert me2["entitlement"]["canRunSimulation"] is True
    tok2 = guest2.cookies.get("algosim_session")
    assert tok2

    res1 = reserve_analysis_usage(tok2, "k" + "1" * 32)
    assert not isinstance(res1, tuple)
    finalize_analysis_usage(res1, served=True)
    assert guest2.get("/api/auth/me").json()["entitlement"]["trialsLeft"] == 1

    res2 = reserve_analysis_usage(tok2, "k" + "2" * 32)
    assert not isinstance(res2, tuple)
    finalize_analysis_usage(res2, served=True)
    assert guest2.get("/api/auth/me").json()["entitlement"]["trialsLeft"] == 0

    res3 = reserve_analysis_usage(tok2, "k" + "3" * 32)
    assert isinstance(res3, tuple) and res3[0] == 402
    assert analyze(guest2).status_code == 402

    # 2. Admin sets guestTrialLimit = 0 -> immediate 0 trials, guest /api/analyze blocked with 402
    r_set0 = admin_client.put("/api/admin/settings", json={"settings": {"guestTrialLimit": 0}})
    assert r_set0.status_code == 200
    assert r_set0.json()["settings"]["guestTrialLimit"] == 0

    guest0 = new_client(api)
    me0 = guest0.get("/api/auth/me").json()
    assert me0["entitlement"]["trialsLeft"] == 0
    assert me0["entitlement"]["canRunSimulation"] is False
    tok0 = guest0.cookies.get("algosim_session")
    assert tok0
    blocked_res = reserve_analysis_usage(tok0, "k" + "4" * 32)
    assert isinstance(blocked_res, tuple) and blocked_res[0] == 402
    assert analyze(guest0).status_code == 402

    # 3. Partial unrelated update does NOT reset guestTrialLimit away from 0
    r_partial = admin_client.put("/api/admin/settings", json={"studentDailyLimit": 19})
    assert r_partial.status_code == 200
    assert r_partial.json()["settings"]["guestTrialLimit"] == 0

    # 4. Invalid types rejected cleanly with 422 (no bool-as-int / no 500)
    assert admin_client.put("/api/admin/settings", json={"guestTrialLimit": True}).status_code == 422
    assert admin_client.put("/api/admin/settings", json={"settings": {"guestTrialLimit": True}}).status_code == 422
    assert admin_client.put("/api/admin/settings", json={"settings": {"guestTrialLimit": "abc"}}).status_code == 422
    assert admin_client.put("/api/admin/settings", json={"settings": {"guestTrialLimit": 21}}).status_code == 422
