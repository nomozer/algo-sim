# -*- coding: utf-8 -*-
"""Kiểm thử hardening triển khai & bảo mật production (Phase 6–8).

100% offline, dùng DB cô lập theo fixture `conftest_classroom.api`.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from starlette.requests import Request

import app.accounts.router as accounts_router
import app.main as main_mod
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401


@pytest.fixture(autouse=True)
def _clear_auth_rate_buckets():
    with accounts_router._AUTH_RATE_LOCK:
        accounts_router._AUTH_RATE_BUCKETS.clear()
    yield
    with accounts_router._AUTH_RATE_LOCK:
        accounts_router._AUTH_RATE_BUCKETS.clear()


def test_settings_keep_working_under_their_axo_names_until_v1_1(monkeypatch):
    """Existing `.env` files may still say `AXO_X`; the new name wins when both are set. Delete with the bridge."""
    from app import adopt_renamed_settings

    monkeypatch.setenv("VACL_STATE_DIR", "placeholder")  # so monkeypatch restores what the bridge writes
    monkeypatch.delenv("VACL_STATE_DIR")
    monkeypatch.setenv("AXO_VACL_STATE_DIR", "/old")
    adopt_renamed_settings()
    assert os.environ["VACL_STATE_DIR"] == "/old"
    monkeypatch.setenv("VACL_STATE_DIR", "/new")
    adopt_renamed_settings()
    assert os.environ["VACL_STATE_DIR"] == "/new"

    # An old name in the shell and the new one in `backend/.env`, which never overrides what is already set.
    monkeypatch.delenv("VACL_STATE_DIR")
    adopt_renamed_settings()
    adopt_renamed_settings(lambda: os.environ.setdefault("VACL_STATE_DIR", "/file"))
    assert os.environ["VACL_STATE_DIR"] == "/file"


def _fake_request(scheme: str = "http", client_host: str = "203.0.113.10", headers: dict[str, str] | None = None) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1"))
        for k, v in (headers or {}).items()
    ]
    scope = {
        "type": "http",
        "method": "POST",
        "scheme": scheme,
        "path": "/api/auth/login",
        "headers": raw_headers,
        "client": (client_host, 44321),
    }
    return Request(scope)


class TestCookieAndSecurityHeaders:
    def test_cookie_secure_auto_follows_https_and_cookie_secure_env(self, monkeypatch):
        monkeypatch.delenv("COOKIE_SECURE", raising=False)
        monkeypatch.delenv("COOKIE_SAMESITE", raising=False)
        monkeypatch.delenv("ALGOSIM_PUBLIC_APP_URL", raising=False)
        monkeypatch.delenv("TRUST_PROXY_HEADERS", raising=False)

        assert accounts_router._cookie_settings(_fake_request(scheme="http")) == {
            "httponly": True,
            "samesite": "lax",
            "secure": False,
            "path": "/",
        }
        assert accounts_router._cookie_settings(_fake_request(scheme="https"))["secure"] is True

        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "https://hoclieu.tech")
        assert accounts_router._cookie_settings(_fake_request(scheme="http"))["secure"] is True

        monkeypatch.delenv("ALGOSIM_PUBLIC_APP_URL", raising=False)
        monkeypatch.setenv("COOKIE_SECURE", "1")
        assert accounts_router._cookie_settings(_fake_request(scheme="http"))["secure"] is True

        monkeypatch.setenv("COOKIE_SECURE", "0")
        assert accounts_router._cookie_settings(_fake_request(scheme="https"))["secure"] is False

        monkeypatch.setenv("COOKIE_SAMESITE", "none")
        assert accounts_router._cookie_settings(_fake_request(scheme="http"))["secure"] is True
        assert accounts_router._cookie_settings(_fake_request(scheme="http"))["samesite"] == "none"

    def test_x_forwarded_proto_only_trusted_when_enabled_and_peer_trusted(self, monkeypatch):
        monkeypatch.delenv("COOKIE_SECURE", raising=False)
        monkeypatch.delenv("ALGOSIM_PUBLIC_APP_URL", raising=False)
        monkeypatch.delenv("UVICORN_FORWARDED_ALLOW_IPS", raising=False)

        untrusted_req = _fake_request(
            scheme="http",
            client_host="203.0.113.10",
            headers={"X-Forwarded-Proto": "https", "X-Forwarded-For": "198.51.100.7"},
        )
        trusted_req = _fake_request(
            scheme="http",
            client_host="127.0.0.1",
            headers={"X-Forwarded-Proto": "https", "X-Forwarded-For": "1.2.3.4, 198.51.100.7"},
        )

        monkeypatch.delenv("TRUST_PROXY_HEADERS", raising=False)
        assert accounts_router._cookie_settings(untrusted_req)["secure"] is False
        assert accounts_router._client_ip(untrusted_req) == "203.0.113.10"
        assert accounts_router._cookie_settings(trusted_req)["secure"] is False
        assert accounts_router._client_ip(trusted_req) == "127.0.0.1"

        # Even with TRUST_PROXY_HEADERS=1, an untrusted TCP peer CANNOT spoof X-Forwarded-For / X-Forwarded-Proto
        monkeypatch.setenv("TRUST_PROXY_HEADERS", "1")
        assert accounts_router._cookie_settings(untrusted_req)["secure"] is False
        assert accounts_router._client_ip(untrusted_req) == "203.0.113.10"

        # Trusted peer (127.0.0.1) uses rightmost untrusted hop, defeating client-prepended spoofed XFF
        assert accounts_router._cookie_settings(trusted_req)["secure"] is True
        assert accounts_router._client_ip(trusted_req) == "198.51.100.7"

        # Multi-proxy chain with CIDR trust skips trusted Docker bridge hop and returns real client IP
        monkeypatch.setenv("UVICORN_FORWARDED_ALLOW_IPS", "127.0.0.1,172.18.0.0/16")
        bridge_req = _fake_request(
            scheme="http",
            client_host="172.18.0.5",
            headers={
                "X-Forwarded-Proto": "https",
                "X-Forwarded-For": "bad-token, 198.0.2.99, 198.51.100.42, 172.18.0.2",
            },
        )
        assert accounts_router._cookie_settings(bridge_req)["secure"] is True
        assert accounts_router._client_ip(bridge_req) == "198.51.100.42"

    def test_cookie_secure_header_emitted_on_me_login_and_logout(self, api, monkeypatch):
        monkeypatch.setenv("COOKIE_SECURE", "1")
        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "https://hoclieu.tech")
        r_reg = register(api, email="cookie.sec@axo.edu.vn", name="Bảo mật Cookie")
        assert r_reg.status_code == 200
        set_cookie_hdr = "; ".join(r_reg.headers.get_list("set-cookie")).lower()
        assert "httponly" in set_cookie_hdr
        assert "samesite=lax" in set_cookie_hdr
        assert "secure" in set_cookie_hdr
        assert r_reg.headers.get("x-content-type-options") == "nosniff"

        r_logout = api.post("/api/auth/logout")
        assert r_logout.status_code == 200
        del_cookie_hdr = "; ".join(r_logout.headers.get_list("set-cookie")).lower()
        assert "secure" in del_cookie_hdr
        assert "samesite=lax" in del_cookie_hdr


class TestAuthRateLimiting:
    def test_login_rate_limit_blocks_bruteforce_and_resets_after_success(self, api, monkeypatch):
        register(api, email="victim@axo.edu.vn", name="Nạn nhân")
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "3")
        monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")

        c = new_client(api)
        for _ in range(3):
            r = login(c, email="victim@axo.edu.vn", password=TEST_PASSWORD + "-wrong")
            assert r.status_code == 401

        blocked = login(c, email="victim@axo.edu.vn", password=TEST_PASSWORD)
        assert blocked.status_code == 429
        assert int(blocked.headers.get("retry-after", "0")) >= 1

        # Tài khoản khác vẫn đăng nhập bình thường (chống lock chéo tài khoản cùng IP trong ngưỡng IP tổng)
        register(api, email="other@axo.edu.vn", name="Người khác")
        c2 = new_client(api)
        assert login(c2, email="other@axo.edu.vn", password=TEST_PASSWORD).status_code == 200

        # Khi hết cửa sổ thời gian, tài khoản từng bị chặn phục hồi bình thường
        real_monotonic = accounts_router.time.monotonic
        monkeypatch.setattr(accounts_router.time, "monotonic", lambda: real_monotonic() + 65.0)
        assert login(c, email="victim@axo.edu.vn", password=TEST_PASSWORD).status_code == 200

    def test_school_shared_nat_many_distinct_students_login_without_false_lockout(self, api, monkeypatch):
        emails = [f"hs{idx}@truong.edu.vn" for idx in range(30)]
        for idx, em in enumerate(emails):
            c_reg = new_client(api)
            assert register(c_reg, email=em, name=f"Học sinh {idx}").status_code == 200

        # Đặt trần IP chung thấp (20) nhưng 30 học sinh hợp lệ cùng IP NAT trường học vẫn đăng nhập 200 toàn bộ
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "3")
        monkeypatch.setenv("AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS", "20")
        monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")
        for em in emails:
            c_stu = new_client(api)
            res = login(c_stu, email=em, password=TEST_PASSWORD)
            assert res.status_code == 200, (em, res.text)

    def test_spoofed_x_forwarded_for_cannot_bypass_rate_limit_without_proxy_trust(self, api, monkeypatch):
        register(api, email="spoof.victim@axo.edu.vn", name="Nạn nhân IP giả")
        monkeypatch.delenv("TRUST_PROXY_HEADERS", raising=False)
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "2")
        monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")

        c = new_client(api)
        for idx in range(2):
            r = c.post(
                "/api/auth/login",
                json={"email": "spoof.victim@axo.edu.vn", "password": TEST_PASSWORD + "-wrong"},
                headers={"X-Forwarded-For": f"198.51.100.{idx + 10}"},
            )
            assert r.status_code == 401

        blocked = c.post(
            "/api/auth/login",
            json={"email": "spoof.victim@axo.edu.vn", "password": TEST_PASSWORD + "-wrong"},
            headers={"X-Forwarded-For": "198.51.100.99"},
        )
        assert blocked.status_code == 429

    def test_register_forgot_and_reset_password_rate_limits(self, api, monkeypatch):
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "2")
        monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")

        c_reg = new_client(api)
        for idx in range(2):
            res = c_reg.post(
                "/api/auth/register",
                json={"email": "same.reg@axo.edu.vn", "displayName": f"Thử {idx}", "password": TEST_PASSWORD},
            )
            assert res.status_code in (200, 400)
        assert c_reg.post(
            "/api/auth/register",
            json={"email": "same.reg@axo.edu.vn", "displayName": "Thử 3", "password": TEST_PASSWORD},
        ).status_code == 429

        c_forgot = new_client(api)
        for _ in range(2):
            assert c_forgot.post("/api/auth/forgot-password", json={"email": "reset@axo.edu.vn"}).status_code == 200
        assert c_forgot.post("/api/auth/forgot-password", json={"email": "reset@axo.edu.vn"}).status_code == 429

        c_reset = new_client(api)
        for _ in range(2):
            assert c_reset.post(
                "/api/auth/reset-password",
                json={"token": "tok-invalid", "newPassword": TEST_PASSWORD},
            ).status_code == 400
        assert c_reset.post(
            "/api/auth/reset-password",
            json={"token": "tok-invalid", "newPassword": TEST_PASSWORD},
        ).status_code == 429


class TestCorsHealthAndDatabaseHardening:
    def test_cors_settings_default_and_explicit_override(self, monkeypatch):
        monkeypatch.delenv("CORS_ALLOW_ORIGINS", raising=False)
        origins, allow_creds = main_mod._resolve_cors_settings()
        assert "*" not in origins
        assert "https://hoclieu.tech" in origins
        assert "http://localhost:3000" in origins
        assert allow_creds is True

        monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://hoclieu.tech/")
        origins2, allow_creds2 = main_mod._resolve_cors_settings()
        assert origins2 == ["https://hoclieu.tech"]
        assert allow_creds2 is True

        monkeypatch.setenv("CORS_ALLOW_ORIGINS", "*")
        origins3, allow_creds3 = main_mod._resolve_cors_settings()
        assert origins3 == ["*"]
        assert allow_creds3 is False

    def test_cors_middleware_allows_hoclieu_and_rejects_evil_origin(self, api):
        ok_resp = api.get("/api/health", headers={"Origin": "https://hoclieu.tech"})
        assert ok_resp.status_code == 200
        assert ok_resp.headers.get("access-control-allow-origin") == "https://hoclieu.tech"
        assert ok_resp.headers.get("access-control-allow-credentials") == "true"
        assert ok_resp.headers.get("x-content-type-options") == "nosniff"
        assert ok_resp.json()["dbConnected"] is True

        evil_resp = api.get("/api/health", headers={"Origin": "https://evil.example"})
        assert evil_resp.status_code == 200
        assert evil_resp.headers.get("access-control-allow-origin") is None

    def test_health_returns_503_without_traceback_when_db_fails(self, api, monkeypatch):
        class _BrokenSession:
            def __enter__(self):
                raise RuntimeError("simulated db outage")

            def __exit__(self, *args):
                return False

        monkeypatch.setattr(main_mod, "SessionLocal", lambda: _BrokenSession())
        res = api.get("/api/health")
        assert res.status_code == 503
        body = res.json()
        assert body["ok"] is False
        assert body["dbConnected"] is False
        assert "Traceback" not in res.text
        assert "simulated db outage" not in res.text

    def test_postgres_scheme_normalization_in_db_module(self):
        db_src = (Path(__file__).resolve().parents[1] / "app" / "persistence" / "db.py").read_text(encoding="utf-8")
        assert 'startswith("postgres://")' in db_src
        assert 'startswith("postgresql://")' in db_src
        assert '"postgresql+psycopg2://"' in db_src

    def test_diagnostics_runtime_stays_200_during_db_outage_without_secrets(self, api, monkeypatch):
        class _BrokenSession:
            def __enter__(self):
                raise RuntimeError("simulated db outage")

            def __exit__(self, *args):
                return False

        monkeypatch.setattr(main_mod, "SessionLocal", lambda: _BrokenSession())
        assert api.get("/api/health").status_code == 503
        diag = api.get("/api/diagnostics/runtime")
        assert diag.status_code == 200
        body = diag.json()
        assert body["cache_version"]
        assert "GEMINI_API_KEY" not in diag.text


class TestCsrfAndProxyTrustDefense:
    def test_csrf_guard_allows_hoclieu_cross_origin_and_blocks_evil_origin_referer_null_and_cross_site(self, api):
        r_reg = register(api, email="csrf.user@axo.edu.vn", name="Người dùng CSRF")
        assert r_reg.status_code == 200

        # Untrusted Origin cannot mutate state even with an active session cookie (bodyless POST /api/auth/logout)
        r_evil_orig = api.post("/api/auth/logout", headers={"Origin": "https://evil.example"})
        assert r_evil_orig.status_code == 403
        assert r_evil_orig.headers.get("access-control-allow-origin") is None
        assert r_evil_orig.headers.get("x-content-type-options") == "nosniff"
        assert api.get("/api/auth/me").json()["user"]["email"] == "csrf.user@axo.edu.vn"

        # Null Origin (e.g. sandboxed iframe) rejected on state-changing endpoint
        assert api.post("/api/auth/logout", headers={"Origin": "null"}).status_code == 403

        # Untrusted Referer without Origin rejected
        assert api.post("/api/auth/logout", headers={"Referer": "https://evil.example/form.html"}).status_code == 403

        # Cross-site Sec-Fetch-Site without Origin/Referer rejected
        assert api.post("/api/auth/logout", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403

        # Form-encoded POST rejected both by CSRF when cross-origin and by JSON schema when missing Origin
        r_form_evil = api.post(
            "/api/auth/login",
            data={"email": "csrf.user@axo.edu.vn", "password": TEST_PASSWORD},
            headers={"Origin": "https://evil.example"},
        )
        assert r_form_evil.status_code == 403
        r_form_no_orig = api.post(
            "/api/auth/login",
            data={"email": "csrf.user@axo.edu.vn", "password": TEST_PASSWORD},
        )
        assert r_form_no_orig.status_code == 422

        # Trusted same-site cross-origin https://hoclieu.tech allowed on preflight & bodyless logout
        r_preflight = api.options(
            "/api/auth/logout",
            headers={"Origin": "https://hoclieu.tech", "Access-Control-Request-Method": "POST"},
        )
        assert r_preflight.status_code == 200
        assert r_preflight.headers.get("access-control-allow-origin") == "https://hoclieu.tech"

        r_ok_logout = api.post(
            "/api/auth/logout",
            headers={"Origin": "https://hoclieu.tech", "Sec-Fetch-Site": "same-site"},
        )
        assert r_ok_logout.status_code == 200
        assert r_ok_logout.headers.get("access-control-allow-origin") == "https://hoclieu.tech"
        assert api.get("/api/auth/me").json()["user"] is None

    def test_csrf_guard_wildcard_cors_env_never_whitelists_evil_origin(self, api, monkeypatch):
        monkeypatch.setenv("CORS_ALLOW_ORIGINS", "*")
        r = api.post("/api/auth/logout", headers={"Origin": "https://evil.example"})
        assert r.status_code == 403

    def test_rate_limiter_rightmost_xff_anti_spoofing_and_concurrent_bucket_eviction(self, monkeypatch):
        from concurrent.futures import ThreadPoolExecutor

        monkeypatch.setenv("TRUST_PROXY_HEADERS", "1")
        monkeypatch.setenv("UVICORN_FORWARDED_ALLOW_IPS", "127.0.0.1")
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "3")
        monkeypatch.setenv("AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS", "20")
        monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")

        # Client sends fake leftmost X-Forwarded-For behind trusted proxy appending real IP 198.51.100.88
        for idx in range(3):
            req = _fake_request(
                client_host="127.0.0.1",
                headers={"X-Forwarded-For": f"10.0.0.{idx + 1}, 198.51.100.88"},
            )
            accounts_router._consume_auth_rate_limit("login", req, "spoof-target@axo.edu.vn")

        spoofed_next = _fake_request(
            client_host="127.0.0.1",
            headers={"X-Forwarded-For": "10.0.0.99, 198.51.100.88"},
        )
        with pytest.raises(accounts_router.HTTPException) as exc_info:
            accounts_router._consume_auth_rate_limit("login", spoofed_next, "spoof-target@axo.edu.vn")
        assert exc_info.value.status_code == 429

        # Concurrency & bounded bucket eviction preserve active attacker counter
        monkeypatch.setattr(accounts_router, "_AUTH_RATE_MAX_BUCKETS", 12)
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(
                pool.map(
                    lambda i: accounts_router._consume_auth_rate_limit(
                        "login",
                        _fake_request(client_host="127.0.0.1", headers={"X-Forwarded-For": f"198.51.100.{100 + i}"}),
                        f"burst{i}@axo.edu.vn",
                    ),
                    range(25),
                )
            )
        assert len(accounts_router._AUTH_RATE_BUCKETS) <= 12

    def test_cors_preflight_allows_idempotency_and_client_session_headers(self, api):
        r_pre = api.options(
            "/api/analyze",
            headers={
                "Origin": "https://hoclieu.tech",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type, Idempotency-Key, X-Axo-Client-Session",
            },
        )
        assert r_pre.status_code == 200
        allowed = (r_pre.headers.get("access-control-allow-headers") or "").lower()
        assert "idempotency-key" in allowed
        assert "x-axo-client-session" in allowed


class TestDomainPortabilityAndFailClosedConfig:
    def test_production_alternate_domain_portability_emails_cors_cookies_and_host_immunity(self, api, monkeypatch):
        from app.accounts import mailer

        sent_emails: list[mailer.OutgoingEmail] = []
        mailer.set_email_transport(lambda msg: (sent_emails.append(msg), mailer.SendResult("accepted", provider_id="mock-1"))[1])
        try:
            monkeypatch.setenv("ALGOSIM_ENV", "production")
            monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "https://axo.example/")
            monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@mail.sender.test>")
            monkeypatch.delenv("CORS_ALLOW_ORIGINS", raising=False)
            monkeypatch.delenv("COOKIE_SECURE", raising=False)

            assert mailer.public_app_url() == "https://axo.example"
            state = mailer.readiness()
            assert state["available"] is True
            assert state["publicAppUrl"] == "https://axo.example"
            assert state["senderDomain"] == "mail.sender.test"

            origins, allow_creds = main_mod._resolve_cors_settings()
            assert origins == ["https://axo.example"]
            assert allow_creds is True
            assert "hoclieu.tech" not in origins
            assert "http://localhost:3000" not in origins

            c = new_client(api)
            c.headers.update({"Host": "evil.example", "X-Forwarded-Host": "evil.example"})
            r_reg = c.post(
                "/api/auth/register",
                json={"email": "portability@example.test", "displayName": "Portability", "password": TEST_PASSWORD},
            )
            assert r_reg.status_code == 200
            set_cookie_hdr = "; ".join(r_reg.headers.get_list("set-cookie")).lower()
            assert "secure" in set_cookie_hdr

            r_forgot = c.post("/api/auth/forgot-password", json={"email": "portability@example.test"})
            assert r_forgot.status_code == 200

            assert len(sent_emails) >= 2
            verify_msg = next(m for m in sent_emails if m.category == "verify_email")
            reset_msg = next(m for m in sent_emails if m.category == "password_reset")
            for msg in (verify_msg, reset_msg):
                assert "https://axo.example/" in msg.html
                assert "https://axo.example/" in msg.text
                assert "hoclieu.tech" not in msg.html and "hoclieu.tech" not in msg.text
                assert "evil.example" not in msg.html and "evil.example" not in msg.text
            assert "/verify-email?token=" in verify_msg.html
            assert "/reset?reset_token=" in reset_msg.html

            # Dynamic CSRF guard accepts configured https://axo.example and blocks stale hoclieu.tech & evil.example
            c_csrf = new_client(api)
            assert register(c_csrf, email="csrf.alt@example.test", name="CSRF Alt").status_code == 200
            assert c_csrf.post("/api/auth/logout", headers={"Origin": "https://hoclieu.tech"}).status_code == 403
            assert c_csrf.post("/api/auth/logout", headers={"Origin": "https://evil.example"}).status_code == 403
            assert c_csrf.post("/api/auth/logout", headers={"Origin": "https://axo.example"}).status_code == 200
        finally:
            mailer.set_email_transport(None)

    @pytest.mark.parametrize(
        "raw_url, expected_issue",
        [
            (None, "PUBLIC_APP_URL_MISSING"),
            ("", "PUBLIC_APP_URL_MISSING"),
            ("not-a-url", "PUBLIC_APP_URL_INVALID"),
            ("https://axo.example/subpath", "PUBLIC_APP_URL_INVALID"),
            ("https://axo.example//", "PUBLIC_APP_URL_INVALID"),
            ("https://user:pass@axo.example", "PUBLIC_APP_URL_INVALID"),
            ("javascript:alert(1)", "PUBLIC_APP_URL_INVALID"),
            ("https://axo..example", "PUBLIC_APP_URL_INVALID"),
        ],
    )
    def test_production_missing_or_invalid_public_app_url_fails_closed(self, monkeypatch, raw_url, expected_issue):
        from app.accounts import mailer

        monkeypatch.setenv("ALGOSIM_ENV", "production")
        monkeypatch.setenv("EMAIL_ENABLED", "true")
        monkeypatch.setenv("RESEND_API_KEY", "re_dummy_key")
        monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@mail.sender.test>")
        monkeypatch.delenv("CORS_ALLOW_ORIGINS", raising=False)
        if raw_url is None:
            monkeypatch.delenv("ALGOSIM_PUBLIC_APP_URL", raising=False)
        else:
            monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", raw_url)

        assert mailer.public_app_url() is None
        state = mailer.readiness()
        assert state["available"] is False
        assert expected_issue in state["issues"]
        origins, allow_creds = main_mod._resolve_cors_settings()
        assert origins == []
        assert allow_creds is True

        # Even with mocked email transport, fail-closed missing/invalid public URL marks readiness unavailable
        mailer.set_email_transport(lambda _msg: mailer.SendResult("accepted", provider_id="mock-1"))
        try:
            test_state = mailer.readiness()
            assert test_state["available"] is False
            assert expected_issue in test_state["issues"]
        finally:
            mailer.set_email_transport(None)

    def test_explicit_cors_allow_origins_precedence_and_fail_closed_invalid_list(self, monkeypatch):
        monkeypatch.setenv("ALGOSIM_ENV", "production")
        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "https://axo.example")
        monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.axo.example/, https://admin.axo.example")
        assert main_mod._resolve_cors_settings() == (
            ["https://app.axo.example", "https://admin.axo.example"],
            True,
        )

        monkeypatch.setenv("CORS_ALLOW_ORIGINS", "not-a-url, https://axo.example/bad-path")
        assert main_mod._resolve_cors_settings() == ([], True)

    @pytest.mark.parametrize(
        "bad_prod_url",
        [
            "http://hoclieu.tech",
            "http://axo.example",
            "http://localhost:3000",
            "https://localhost:3000",
            "https://127.0.0.1:3000",
            "https://[::1]:3000",
            "https://staging.local",
        ],
    )
    def test_production_rejects_http_and_loopback_public_origins_fail_closed(self, monkeypatch, bad_prod_url):
        from app.accounts import mailer

        monkeypatch.setenv("ALGOSIM_ENV", "production")
        monkeypatch.setenv("EMAIL_ENABLED", "true")
        monkeypatch.setenv("RESEND_API_KEY", "re_dummy_key")
        monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@mail.sender.test>")
        monkeypatch.delenv("CORS_ALLOW_ORIGINS", raising=False)
        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", bad_prod_url)

        assert mailer.public_app_url() is None
        state = mailer.readiness()
        assert state["available"] is False
        assert "PUBLIC_APP_URL_INVALID" in state["issues"]
        assert main_mod._resolve_cors_settings() == ([], True)

        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "https://axo.example")
        monkeypatch.setenv("CORS_ALLOW_ORIGINS", "*")
        assert main_mod._resolve_cors_settings() == ([], True)
        monkeypatch.setenv("CORS_ALLOW_ORIGINS", f"{bad_prod_url}, https://axo.example")
        assert main_mod._resolve_cors_settings() == (["https://axo.example"], True)

    def test_production_database_url_fails_closed_against_missing_or_sqlite(self):
        from app.persistence import db

        with pytest.raises(RuntimeError):
            db.resolve_database_url(None, is_production=True)
        with pytest.raises(RuntimeError):
            db.resolve_database_url("   ", is_production=True)
        with pytest.raises(RuntimeError):
            db.resolve_database_url("sqlite:///C:/tmp/prod.db", is_production=True)

        assert (
            db.resolve_database_url("postgres://user:pw@db:5432/algosim", is_production=True)
            == "postgresql+psycopg2://user:pw@db:5432/algosim"
        )
        assert db.resolve_database_url(None, is_production=False).startswith("sqlite:///")

    def test_env_example_templates_and_monorepo_brand_parity(self):
        import json
        from app import branding

        repo_root = Path(__file__).resolve().parents[2]
        be_env = (repo_root / "backend" / ".env.example").read_text(encoding="utf-8")
        assert "ALGOSIM_ENV=development" in be_env
        assert "ALGOSIM_PUBLIC_APP_URL=http://localhost:3000" in be_env
        assert "\nEMAIL_FROM=\n" in be_env
        assert "hoclieu.tech" not in be_env
        assert "GEMINI_API_KEY" not in be_env

        fe_brand = json.loads((repo_root / "frontend" / "src" / "brand.json").read_text(encoding="utf-8"))
        assert fe_brand["name"] == branding.DEFAULT_BRAND_NAME
        assert fe_brand["slug"] == branding.DEFAULT_BRAND_SLUG

    def test_backend_brand_portability_preserves_compatibility_contracts(self, monkeypatch):
        from app import branding, learner_messages
        from app.accounts import email_templates, service

        monkeypatch.setenv("APP_BRAND_NAME", "GeoLab")
        monkeypatch.setenv("APP_BRAND_SLUG", "geolab")

        assert branding.brand_name() == "GeoLab"
        assert branding.brand_slug() == "geolab"
        assert branding.brand_user_agent() == "geolab-backend"
        assert branding.brand_default_admin_email() == "admin@geolab.edu.vn"
        assert branding.brand_admin_display_name() == "Quản trị viên GeoLab"
        assert branding.brand_system_label() == "Hệ thống GeoLab"
        assert branding.brand_export_filename("danh-sach-tai-khoan.csv") == "geolab-danh-sach-tai-khoan.csv"

        msgs = [
            email_templates.verification_email(
                to="u@example.test",
                display_name="An",
                link="https://geolab.example/verify?token=t",
                ttl_minutes=60,
                otp_code="123456",
            ),
            email_templates.password_reset_email(
                to="u@example.test",
                link="https://geolab.example/reset?token=t",
                ttl_minutes=15,
                otp_code="654321",
            ),
            email_templates.account_activation_email(
                to="u@example.test",
                display_name="An",
                link="https://geolab.example/activate?token=t",
                ttl_hours=24,
            ),
            email_templates.password_changed_email(
                to="u@example.test",
                login_url="https://geolab.example/login",
            ),
        ]
        for msg in msgs:
            combined = f"{msg.subject}\n{msg.html}\n{msg.text}"
            assert "GeoLab" in combined
            assert "Axo" not in combined
            assert "AlgoSim" not in combined

        refusal = learner_messages.learner_reason(
            {"status": "unsupported", "failure_category": "capability_gap"}
        )
        assert "GeoLab" in refusal
        assert "AlgoSim" not in refusal
        assert "Axo" not in refusal

        # Compatibility-sensitive identifiers stay invariant across brand changes
        assert service.SESSION_COOKIE == "algosim_session"


# ── Production container stack (`docker-compose.prod.yml` + `docs/deployment/nginx.conf`) ──

_REPO = Path(__file__).resolve().parents[2]


def _production_stack() -> dict:
    import yaml  # ships with uvicorn[standard]

    return yaml.safe_load((_REPO / "docker-compose.prod.yml").read_text(encoding="utf-8"))


def _mib(size: str) -> int:
    return int(size[:-1]) * {"m": 1, "g": 1024}[size[-1]]


def test_image_creates_the_vacl_state_folder_for_the_service_user():
    """A named volume copies the owner of the image folder; without it the volume is root's and VACL cannot save."""
    run = next(ln for ln in (_REPO / "backend" / "Dockerfile").read_text(encoding="utf-8").splitlines()
               if ln.startswith("RUN") and "adduser" in ln)
    assert "mkdir -p /app/data/vacl_state" in run
    assert run.index("mkdir -p /app/data/vacl_state") < run.index("chown -R app:app /app")


def test_production_stack_has_no_development_shortcut():
    stack = _production_stack()
    db, backend = stack["services"]["db"], stack["services"]["backend"]
    env = backend["environment"]

    assert "build" not in backend and backend["image"].startswith("${BACKEND_IMAGE:?")
    assert "ports" not in db
    assert all(p.startswith("127.0.0.1:") for p in backend["ports"])
    assert env["ALGOSIM_ENV"] == "production" and env["COOKIE_SECURE"] == "1"
    for name in ("ALGOSIM_OTP_SECRET", "ALGOSIM_VACL_SECRET", "ALGOSIM_PUBLIC_APP_URL"):
        assert env[name].startswith("${" + name + ":?"), f"{name} must stop the start when unset"
    assert db["environment"]["POSTGRES_PASSWORD"].startswith("${POSTGRES_PASSWORD:?")
    assert env["HYBRID_ROUTE_MODE"] == "local-only-scoped"
    assert env["VACL_MODE"] == "${VACL_MODE:-off}", "learning on the server is the Owner's choice, never a default"
    assert "DEV_RELOAD" not in env and "env_file" not in backend


def test_production_stack_mounts_the_model_read_only_and_keeps_state_in_volumes():
    backend = _production_stack()["services"]["backend"]
    assert backend["read_only"] is True and backend["cap_drop"] == ["ALL"]
    mounts = {m.rsplit(":/", 1)[1].split(":")[0]: m for m in backend["volumes"]}
    assert mounts["models"].startswith("${MODEL1_DIR:?") and mounts["models"].endswith(":ro")
    assert mounts["app/data/vacl_state"].startswith("vacl_state:")
    assert all(m.endswith(":ro") for name, m in mounts.items() if name != "app/data/vacl_state")


def test_production_stack_fits_the_four_cpu_four_gib_target():
    services = _production_stack()["services"].values()
    assert sum(float(s["cpus"]) for s in services) <= 4
    assert sum(_mib(s["mem_limit"]) for s in services) <= 4 * 1024
    assert all(s["restart"] == "unless-stopped" and s["logging"]["options"]["max-size"] for s in services)


def test_only_the_network_gateway_may_speak_for_a_client():
    """Nginx on the host reaches the container through the bridge gateway, the one trusted proxy address."""
    stack = _production_stack()
    env = stack["services"]["backend"]["environment"]
    assert env["TRUST_PROXY_HEADERS"] == "1"
    assert env["UVICORN_FORWARDED_ALLOW_IPS"] == stack["networks"]["default"]["ipam"]["config"][0]["gateway"]


def test_nginx_forwards_what_the_backend_needs_and_lets_its_largest_upload_through():
    conf = (_REPO / "docs" / "deployment" / "nginx.conf").read_text(encoding="utf-8")
    largest = max(main_mod._body_limit_for_path(p) for p in ("/api/input/prepare", "/api/analyze", "/api/history"))
    assert int(re.search(r"client_max_body_size (\d+)m;", conf).group(1)) * 1024 * 1024 >= largest
    assert "X-Forwarded-Proto https;" in conf and "X-Forwarded-For $proxy_add_x_forwarded_for;" in conf
    assert "ssl_protocols TLSv1.2 TLSv1.3;" in conf and "return 301 https://" in conf
    assert "gzip on;" in conf and "gzip_types application/json;" in conf and "gzip_proxied any;" in conf


def test_standardized_technical_identifiers_across_deployment_files():
    """Lock §3 technical identifiers: Compose/PG user/DB `algosim`, images `algosim-*`, brand `Axo` preserved."""
    import json
    import yaml

    dev_stack = yaml.safe_load((_REPO / "docker-compose.yml").read_text(encoding="utf-8"))
    prod_stack = _production_stack()
    assert dev_stack["name"] == "algosim"
    assert prod_stack["name"] == "algosim"
    for stack in (dev_stack, prod_stack):
        assert stack["services"]["db"]["environment"]["POSTGRES_USER"] == "algosim"
        assert stack["services"]["db"]["environment"]["POSTGRES_DB"] == "algosim"
        assert "postgresql+psycopg2://algosim:" in stack["services"]["backend"]["environment"]["DATABASE_URL"]
    assert "algosim_restore" not in prod_stack["services"]["backend"]["environment"]["DATABASE_URL"]
    assert "${POSTGRES_DB_NAME:-algosim}" in prod_stack["services"]["backend"]["environment"]["DATABASE_URL"]
    assert prod_stack["services"]["db"]["environment"]["POSTGRES_DB_NAME"] == "${POSTGRES_DB_NAME:-algosim}"
    assert prod_stack["services"]["backend"]["environment"]["ALGOSIM_DIAGNOSTICS_TOKEN"] == "${ALGOSIM_DIAGNOSTICS_TOKEN:-}"

    df_m1 = (_REPO / "backend" / "Dockerfile.model1").read_text(encoding="utf-8")
    assert "algosim-backend:" in df_m1 and "axo-backend:" not in df_m1
    assert "/opt/algosim/model1" in df_m1 and "/opt/axo/model1" not in df_m1
    assert "Qwen3-0.6B-AxoV9-Q4_K_M.gguf" in df_m1

    env_ex = (_REPO / "backend" / ".env.example").read_text(encoding="utf-8")
    assert "# VACL_STATE_DIR=" in env_ex and "# AXO_VACL_STATE_DIR=" not in env_ex

    pkg = json.loads((_REPO / "frontend" / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((_REPO / "frontend" / "package-lock.json").read_text(encoding="utf-8"))
    assert pkg["name"] == "algosim-frontend"
    assert lock["name"] == "algosim-frontend"
    assert lock["packages"][""]["name"] == "algosim-frontend"

    nginx = (_REPO / "docs" / "deployment" / "nginx.conf").read_text(encoding="utf-8")
    assert "/etc/nginx/conf.d/algosim.conf" in nginx and "axo.conf" not in nginx

    prod_doc = (_REPO / "docs" / "deployment" / "production.md").read_text(encoding="utf-8")
    for forbidden in (
        "axo-backend:",
        "/srv/axo/",
        "axo.env",
        "axo_vacl_state",
        "axo_restore",
        "-U axo",
        'pg_dump -U algosim -d "${POSTGRES_DB_NAME',
    ):
        assert forbidden not in prod_doc, f"Stale identifier {forbidden!r} remains in docs/deployment/production.md"
    for required in (
        "algosim-backend:",
        "/srv/algosim/algosim.env",
        "algosim_vacl_state",
        "algosim_restore",
        "VACL_MODE",
        "build-provenance.json",
        'sh -c \'pg_dump -U algosim -d "$POSTGRES_DB_NAME" -Fc\'',
        "pg_restore",
    ):
        assert required in prod_doc, f"Missing {required!r} in docs/deployment/production.md"


