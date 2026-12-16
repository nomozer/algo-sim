# -*- coding: utf-8 -*-
"""Cấu hình pytest (M7.14T) — OFFLINE-FIRST.

Ba việc:
1. Giúp pytest import được package `app` khi chạy từ thư mục backend/.
2. HARD GUARD: pytest mặc định KHÔNG BAO GIỜ gọi Gemini thật.
3. MỖI LƯỢT PYTEST MỘT DATABASE RIÊNG (xem `duong_dan_db_test`).

Vì sao guard đặt Ở ĐÂY chứ không trong app/ai/gemini.py:
- Biên mạng thật là `httpx.AsyncClient.post` — chỉ gemini.py dùng httpx.
  Patch đúng biên đó thì test nào QUÊN MOCK sẽ chết TRƯỚC khi ra mạng.
- tests/test_gemini.py có quyền chính đáng gọi call_gemini với transport GIẢ
  (nó thay hẳn gemini.httpx.AsyncClient) — guard ở biên thật không đụng tới nó.
- Production code không phải mang logic test.

Hệ quả quan trọng: toàn bộ suite xanh ⇔ KHÔNG test nào chạm mạng (nếu có, nó
đã raise). Đây chính là bằng chứng cho "pytest = 0 real API call".

Thoát guard: chỉ khi ALLOW_LIVE_AI=1 (dùng cho live eval, không dùng trong CI).
"""

import os
import socket
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any


def _ensure_default_axo_storage_root() -> None:
    if os.environ.get("AXO_STORAGE_ROOT"):
        return
    repo_root = Path(__file__).resolve().parents[1]
    sibling_storage = repo_root.parents[1] / "axo-storage"
    if sibling_storage.is_dir():
        os.environ["AXO_STORAGE_ROOT"] = str(sibling_storage)


_ensure_default_axo_storage_root()

_SESSION_NONCE = uuid.uuid4().hex[:8]

import httpx
import pytest

from tests._temp_resource_hygiene import (
    build_owned_temp_resource,
    finalize_item_resources,
    finalize_session_resources,
    mark_internal_error,
    record_test_report,
    register_session_temp_resource,
)

# One root conftest authority: a child conftest would shadow imports of this
# module in test_offline_guard. The plugin pins the locked, hash-verified A/B
# provider surface for the two named A/B reproduction modules only — no
# environment switch; every other test sees the current adapters.
pytest_plugins = ("geometry_regression_fixtures",)

_SESSION_ALLOWED_TEMP_ROOT = Path(os.path.realpath(tempfile.gettempdir()))


def duong_dan_db_test(pid: int | None = None, nonce: str | None = None) -> str:
    """URL SQLite RIÊNG cho MỘT lượt pytest, đặt tên theo PID + nonce phiên.

    ─── VÌ SAO, ĐO ĐƯỢC 2026-08-25 ──────────────────────────────────────────

    Một lượt `pytest` full treo quá 600 giây trong khi lượt ngay trước đó mất
    27 giây. Không test nào chậm: có BỐN tiến trình pytest cùng chạy (hai phiên
    làm việc song song) và cả bốn tranh nhau đúng một file `backend/algosim.db`.
    CPU gần bằng không — chúng nằm chờ khoá SQLite.

    Cái đắt là HÌNH DẠNG của lỗi: nó trông y hệt một test treo, nên người ta đi
    tìm test có lỗi, không nghĩ tới tiến trình bên cạnh. Không thông báo, không
    timeout, không gì trỏ sang thủ phạm.

    File dùng chung còn đẻ lớp lỗi thứ hai đã cắn kho này: trạng thái RÒ RỈ giữa
    các lượt. `test_api.py` ghi lại một lỗi câm suốt nhiều lần bump
    `CACHE_VERSION` vì *"test luôn chạy trên DB sạch"*, chỉ lộ ở bump 36→37 khi
    DB test còn hàng của lượt trước.

    Đặt ở đây chứ không ở từng fixture: `app/persistence/db.py` đọc
    `DATABASE_URL` **lúc import module**, mà `conftest.py` được pytest nạp trước
    mọi file test — nên đây là chỗ duy nhất còn kịp. `conftest_classroom.py` giải
    quyết nửa khác của bài toán (đổi chỗ `SessionLocal` cho từng test cần DB
    trống); hai thứ không thay nhau được.
    """
    resolved_pid = os.getpid() if pid is None else pid
    resolved_nonce = _SESSION_NONCE if nonce is None else nonce
    return f"sqlite:///{_SESSION_ALLOWED_TEMP_ROOT / f'algosim-test-{resolved_pid}-{resolved_nonce}.db'}"


_SESSION_SQLITE_PATH = _SESSION_ALLOWED_TEMP_ROOT / f"algosim-test-{os.getpid()}-{_SESSION_NONCE}.db"
_SESSION_SQLITE_URL = f"sqlite:///{_SESSION_SQLITE_PATH}"

# `setdefault`, KHÔNG gán đè: lượt chỉ định DATABASE_URL tường minh (smoke
# Postgres, CI trỏ DB khác) phải thắng. Test `-m postgres` truyền URL cho tiến
# trình con nên không đi qua đây.
_OWNS_SESSION_SQLITE_DB = "DATABASE_URL" not in os.environ
os.environ.setdefault("DATABASE_URL", _SESSION_SQLITE_URL)
_SESSION_SQLITE_RESOURCE = (
    build_owned_temp_resource(
        owner_token=_SESSION_NONCE,
        kind="sqlite_file",
        allowed_temp_root=_SESSION_ALLOWED_TEMP_ROOT,
        db_path=_SESSION_SQLITE_PATH,
        scope="session",
        expected_name_tokens=(str(os.getpid()), _SESSION_NONCE),
    )
    if _OWNS_SESSION_SQLITE_DB
    else None
)


#: Tests load oracles kept under docs/ (custodian, harness) by file path; their bytecode must not stay behind, or the
#: docs hygiene gate goes red on the next run. Only caches created by THIS session are removed (ACL-locked ones predate it).
#: Collection imports some of them at module level, before the hygiene test runs, so this process writes no bytecode.
sys.dont_write_bytecode = True
_DOCS_ROOT = Path(__file__).resolve().parent.parent / "docs"
_DOCS_PYCACHE_AT_START = {p for p in _DOCS_ROOT.rglob("__pycache__")} if _DOCS_ROOT.is_dir() else set()


def _remove_session_docs_pycache() -> None:
    import shutil

    for p in _DOCS_ROOT.rglob("__pycache__") if _DOCS_ROOT.is_dir() else ():
        if p not in _DOCS_PYCACHE_AT_START:
            shutil.rmtree(p, ignore_errors=True)


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    record_test_report(item, outcome.get_result())


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    yield
    finalize_item_resources(item)


def pytest_internalerror(excrepr, excinfo):
    mark_internal_error()


def pytest_keyboard_interrupt(excinfo):
    mark_internal_error()


def _engine_targets_path(engine: Any, expected_path: Path) -> bool:
    url = getattr(engine, "url", None)
    if url is None:
        return False
    driver = str(getattr(url, "drivername", "")).lower()
    if not driver.startswith("sqlite"):
        return False
    db_target = getattr(url, "database", None)
    if not db_target or str(db_target) == ":memory:":
        return False
    try:
        return os.path.normcase(os.path.realpath(str(db_target))) == os.path.normcase(
            os.path.realpath(str(expected_path))
        )
    except OSError:
        return False


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_sessionfinish(session, exitstatus):
    """Dọn DB thuộc phiên SAU khi toàn bộ runner/fixture teardown hoàn tất và chỉ khi phiên sạch."""
    try:
        outcome = yield
        outcome.get_result()
    except BaseException:
        mark_internal_error(session)
        raise
    finally:
        _remove_session_docs_pycache()
        if _SESSION_SQLITE_RESOURCE is not None:
            db_mod = sys.modules.get("app.persistence.db")
            if db_mod is not None and getattr(db_mod, "engine", None) is not None:
                if _engine_targets_path(db_mod.engine, _SESSION_SQLITE_PATH):
                    try:
                        db_mod.engine.dispose()
                    except Exception:
                        mark_internal_error(session)
            register_session_temp_resource(session, _SESSION_SQLITE_RESOURCE)
        finalize_session_resources(session, exitstatus)


# Fix WinError 10013 on Windows ephemeral port bind in asyncio self-pipe
if sys.platform == "win32":
    _orig_socketpair = getattr(socket, "socketpair", None)
    def _windows_fixed_socketpair(family=socket.AF_INET, type=socket.SOCK_STREAM, proto=0):
        # No SO_REUSEADDR: on Windows it lets bind() share a port another process is already listening on, so
        # connect() reached that process and accept() waited forever (Full T3 hung 40 min, run final-release-handoff).
        # Without it a busy port fails bind() and the loop moves on; accept() is bounded as a second guard.
        for port in range(30000, 48000):
            lsock = socket.socket(family, type, proto)
            csock = None
            # EXCLUSIVE, không phải SO_REUSEADDR: trên Windows SO_REUSEADDR cho phép bind chồng lên cổng mà tiến
            # trình KHÁC đang lắng nghe, rồi `connect` nối nhầm sang tiến trình đó ⇒ self-pipe của event loop không
            # bao giờ được đánh thức và TestClient treo ở `__enter__` (đo 2026-11-28, run authentication-account-recovery).
            lsock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                lsock.bind(("127.0.0.1", port))
                lsock.listen(1)
                lsock.settimeout(5)
                csock = socket.socket(family, type, proto)
                csock.connect(("127.0.0.1", port))
                ssock, _ = lsock.accept()
                ssock.settimeout(None)
                lsock.close()
                return ssock, csock
            except OSError:  # includes socket.timeout
                lsock.close()
                if csock is not None:
                    csock.close()
                continue
        if _orig_socketpair:
            return _orig_socketpair(family, type, proto)
        raise OSError("No available port found for socketpair")
    socket.socketpair = _windows_fixed_socketpair

BLOCK_MESSAGE = "Real Gemini API call blocked during offline tests."


def live_allowed() -> bool:
    return os.getenv("ALLOW_LIVE_AI") == "1"


# ── LỚP 3: biên SOCKET, và mọi tiến trình Python CON (run `gemini-credential-transport`) ────────────────────────
#
# Hai lớp dưới (`block_real_network`) chỉ có hiệu lực TRONG tiến trình pytest và chỉ với httpx. Một test spawn
# `python script.py` thì tiến trình con import `app` → `db.py` chạy `load_dotenv` → KHOÁ THẬT quay lại, không guard nào.
# Đúng hình dạng sự cố của run `hybrid-backend-reliability` (gỡ biến môi trường không phải là một biên).
# - trong tiến trình này: socket chỉ được nối loopback (`offline_socket_guard.install`);
# - với tiến trình con: thư mục `tests/offline_child` lên đầu `PYTHONPATH` ⇒ `site` tự import `sitecustomize` của nó:
#   đặt `GEMINI_API_KEY=""` TRƯỚC khi `.env` kịp nạp (dotenv không đè biến đã có), cài cùng guard socket + chặn httpx.
OFFLINE_CHILD_DIR = Path(__file__).resolve().parent / "tests" / "offline_child"
if not live_allowed():
    from tests.offline_child.offline_socket_guard import install as _cai_guard_socket

    _cai_guard_socket()
    os.environ["PYTHONPATH"] = os.pathsep.join(
        p for p in (str(OFFLINE_CHILD_DIR), os.environ.get("PYTHONPATH", "")) if p)


@pytest.fixture(autouse=True)
def block_real_network(monkeypatch):
    """Chặn MỌI HTTP POST thật qua httpx + gỡ key thật khỏi môi trường.

    Lớp 2 (gỡ key): backend/.env được load_dotenv nạp lúc import db.py, nên
    GEMINI_API_KEY THẬT nằm trong os.environ suốt phiên pytest. Test nào cần
    key giả vẫn tự monkeypatch.setenv (chạy sau fixture này).
    """
    if live_allowed():
        return

    # ─── NẠP `.env` TRƯỚC KHI GỠ, nếu không việc gỡ chỉ có tác dụng tạm ────
    #
    # `db.py` gọi `load_dotenv` **lúc import**, và `load_dotenv` điền lại biến
    # đã bị xoá. Nên nếu một test là test ĐẦU TIÊN chạm `app.*`, thứ tự thành:
    #
    #     fixture xoá key → test import `app.main` → `load_dotenv` NẠP LẠI
    #
    # và `/api/health` báo `hasKey: true` giữa một phiên đáng lẽ không có key.
    # Trước đây lỗi ẩn vì trong suite đầy đủ luôn có test khác import `app`
    # sớm hơn — tức phép kiểm phụ thuộc **thứ tự thu thập**, một thứ đổi mỗi
    # lần thêm file test. Lộ ra ở `POINT_INITIALIZATION_REPAIR_EFFICACY`.
    #
    # Import ở đây cho `load_dotenv` chạy XONG rồi mới gỡ — rẻ (module cache)
    # và biến phép gỡ thành vô điều kiện.
    import app.persistence.db  # noqa: F401

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ALLOW_LIVE_AI", raising=False)

    # Chặn ở TRANSPORT MẠNG THẬT, không phải ở client: TestClient của FastAPI
    # dùng ASGITransport (in-process, không ra mạng) nên vẫn chạy bình thường.
    async def blocked_async(self, *args, **kwargs):
        raise RuntimeError(BLOCK_MESSAGE)

    def blocked_sync(self, *args, **kwargs):
        raise RuntimeError(BLOCK_MESSAGE)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", blocked_async)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked_sync)


# ── THƯ GIAO DỊCH (run `authentication-account-recovery`) ────────────────────
#
# `backend/.env` của Owner có thể chứa `RESEND_API_KEY` thật và `EMAIL_ENABLED=true`; `db.py` nạp nó lúc import.
# Mọi test bắt đầu với kênh thư TẮT và không có khoá; test cần gửi thư gắn kênh giả qua `mailer.set_email_transport`
# (không bao giờ gọi Resend thật). Bộ đếm khối lượng thư được đặt lại để test không ảnh hưởng nhau.
_EMAIL_ENV_KEYS = (
    "RESEND_API_KEY", "EMAIL_PROVIDER", "EMAIL_FROM", "EMAIL_MAX_PER_RECIPIENT_PER_HOUR", "EMAIL_MAX_PER_HOUR",
    "EMAIL_MAX_PER_DAY", "EMAIL_PUBLIC_MAX_PER_DAY", "EMAIL_PUBLIC_MAX_PER_HOUR",
    "ALGOSIM_SMTP_HOST", "ALGOSIM_SMTP_PORT", "ALGOSIM_SMTP_SSL", "ALGOSIM_SMTP_USER", "ALGOSIM_SMTP_PASSWORD",
    "ALGOSIM_SMTP_FROM", "ALGOSIM_SMTP_STARTTLS", "ALGOSIM_PUBLIC_APP_URL",
    "EMAIL_VERIFICATION_TOKEN_TTL_MINUTES", "PASSWORD_RESET_TOKEN_TTL_MINUTES",
)


@pytest.fixture(autouse=True)
def isolate_transactional_email(monkeypatch):
    import app.persistence.db  # noqa: F401 — nạp `.env` xong rồi mới gỡ (xem `block_real_network`)
    from app.accounts import mailer

    for name in _EMAIL_ENV_KEYS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("EMAIL_ENABLED", "false")
    mailer.set_email_transport(None)
    mailer.reset_volume_limits()
    yield
    mailer.set_email_transport(None)
    mailer.reset_volume_limits()


# ── W8 §17/§18 — CHI PHÍ KDF TRONG TEST ─────────────────────────────────────
#
# ĐO ĐƯỢC ở HEAD b7ca150: `pytest` đầy đủ mất 57s, trong đó
# `test_classroom_api.py` 27,9s + `test_auth_api.py` 10,3s + `test_guest_trial.py`
# 2,0s = **40s/50s**. Không phải vài test chậm — là 365ms mỗi lần băm mật khẩu
# (PBKDF2 600.000 vòng theo khuyến nghị OWASP) nhân với mỗi lượt đăng ký/đăng
# nhập trong fixture.
#
# 600.000 vòng là ĐÚNG cho production và KHÔNG đổi. Trong test nó là
# EXPENSIVE_FIXTURE: thứ các test ấy chứng minh là CƠ CHẾ (salt riêng, KDF có
# tham số, không lưu thô, phiên hết hạn, phân quyền), không phải độ chậm.
#
# An toàn vì số vòng được ghi vào chính chuỗi lưu và `verify_password` đọc lại
# từ đó — hash sinh ở số vòng nào cũng verify được, kể cả hash production cũ.
#
# Mức production được khoá RIÊNG bởi `tests/test_kdf_cost.py`, và test đó KHÔNG
# đi qua fixture này.


@pytest.fixture(autouse=True)
def cheap_kdf(monkeypatch, request):
    """Hạ số vòng PBKDF2 cho mọi test, TRỪ test khoá mức production."""
    if request.node.get_closest_marker("real_kdf_cost"):
        return
    from app.accounts import passwords

    monkeypatch.setattr(passwords, "DEFAULT_ITERATIONS", 1_000)
