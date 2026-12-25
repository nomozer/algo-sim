"""Ngân hàng bài (R2.3e) trên SQLAlchemy.

Mặc định SQLite (không cần cài gì, demo offline được). Đặt DATABASE_URL trong
backend/.env để chuyển sang PostgreSQL mà không đổi một dòng code nào, ví dụ:
    DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/algosim
(cần cài thêm: pip install psycopg2-binary)
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .. import adopt_renamed_settings

# Nạp backend/.env trước khi đọc biến môi trường (trừ khi CLI/test yêu cầu cô lập --no-dotenv / --env-file)
if os.getenv("ALGOSIM_DISABLE_DOTENV", "").strip() != "1":
    adopt_renamed_settings(lambda: load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env"))

# SQLite fallback NEO VÀO backend/ (không phải thư mục đang chạy). Trước đây là
# "sqlite:///./algosim.db" — tương đối theo CWD, nên chạy một script từ gốc repo
# sẽ đẻ ra `algosim.db` ngay tại gốc, lọt khỏi .gitignore (chỉ chặn backend/*.db)
# và bị commit nhầm. Neo tuyệt đối: chạy từ đâu file cũng nằm đúng backend/.
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_DEFAULT_SQLITE_PATH = _BACKEND_DIR / "algosim.db"


def resolve_database_url(
    raw_url: str | None,
    *,
    is_production: bool,
    default_sqlite_path: Path = _DEFAULT_SQLITE_PATH,
) -> str:
    """Resolve and validate database connection URL; production requires non-SQLite DATABASE_URL."""
    trimmed = raw_url.strip() if isinstance(raw_url, str) else ""
    if not trimmed:
        if is_production:
            raise RuntimeError(
                "DATABASE_URL is required when ALGOSIM_ENV=production (PostgreSQL expected; SQLite fallback disabled)."
            )
        return f"sqlite:///{default_sqlite_path}"
    if trimmed.startswith("postgres://"):
        normalized = "postgresql+psycopg2://" + trimmed[len("postgres://"):]
    elif trimmed.startswith("postgresql://"):
        normalized = "postgresql+psycopg2://" + trimmed[len("postgresql://"):]
    else:
        normalized = trimmed
    if is_production and normalized.lower().startswith("sqlite"):
        raise RuntimeError(
            "SQLite DATABASE_URL is not permitted when ALGOSIM_ENV=production; configure PostgreSQL."
        )
    return normalized


_IS_PRODUCTION_ENV = os.getenv("ALGOSIM_ENV", "").strip().lower() in ("production", "prod")
DATABASE_URL = resolve_database_url(
    os.getenv("DATABASE_URL"),
    is_production=_IS_PRODUCTION_ENV,
    default_sqlite_path=_DEFAULT_SQLITE_PATH,
)
IS_SQLITE = DATABASE_URL.startswith("sqlite")


def _engine_kwargs() -> dict:
    """Tham số engine phụ thuộc dialect.

    SQLite (dev nhanh + test offline): chỉ cần tắt check_same_thread vì FastAPI
    phục vụ đa luồng. Pool của SQLite là file cục bộ, không cần tinh chỉnh.

    PostgreSQL (production, nhiều user đồng thời): pool BỀN —
      - pool_pre_ping: loại kết nối đã chết sau idle trước khi giao cho request;
      - pool_recycle: tái tạo kết nối cũ hơn ngưỡng (tránh bị server/proxy cắt);
      - pool_size / max_overflow: sức chứa kết nối đồng thời.
    Chỉnh được qua biến môi trường để tinh chỉnh lúc deploy mà không sửa code.
    """
    if IS_SQLITE:
        return {"connect_args": {"check_same_thread": False, "timeout": 30}}  # one writer at a time: wait for it, 5 s is too short
    return {
        "pool_pre_ping": True,
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE", "1800")),
        "pool_size": int(os.getenv("DB_POOL_SIZE", "10")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "20")),
    }


engine = create_engine(DATABASE_URL, **_engine_kwargs())
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SimulationCache(Base):
    """Exact validated cache (M7.13B tầng 1) — thay bảng `problems` cũ.

    Version để ở CỘT (không nướng vào key như trước): row cũ vẫn nhìn thấy
    được để dọn/thống kê, lookup lọc theo version → version lệch = miss,
    không dùng mù. Chỉ lưu envelope status == "ok" (M7.8).
    Bảng `problems` cũ thành orphan vô hại trong volume hiện có — KHÔNG tự
    xóa volume; muốn dọn hẳn thì `docker compose down -v` thủ công.
    """

    __tablename__ = "simulation_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # SHA-256 của đề đã chuẩn hóa (thường hóa chữ, gộp khoảng trắng)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    problem_text: Mapped[str] = mapped_column(Text)
    simulation_id: Mapped[str] = mapped_column(String(80))
    envelope_json: Mapped[str] = mapped_column(Text)
    dsl_version: Mapped[str] = mapped_column(String(16))
    policy_version: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    last_used_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    hit_count: Mapped[int] = mapped_column(Integer, default=0)


class SimulationPattern(Base):
    """Validated reusable pattern (M7.13B tầng 2) — template spec tổng quát
    với slot tham số, identity = pattern_key (hash chữ ký cấu trúc gồm
    scene_mode/roles/object types/rule types+ops/process types/interaction
    types+target types). status: candidate|validated|verified|deprecated —
    chỉ verified/validated được auto-reuse, verified ưu tiên trước."""

    __tablename__ = "simulation_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pattern_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    signature_json: Mapped[str] = mapped_column(Text)
    scene_mode: Mapped[str] = mapped_column(String(16), index=True)
    semantic_roles: Mapped[str] = mapped_column(String(200), index=True)  # roles sorted, nối bằng ","
    template_json: Mapped[str] = mapped_column(Text)
    parameter_schema_json: Mapped[str] = mapped_column(Text)
    dsl_version: Mapped[str] = mapped_column(String(16))
    policy_version: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16), default="candidate")
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class ReuseMetric(Base):
    """Counter nhẹ chứng minh reuse giảm số call LLM (M7.13B §metrics)."""

    __tablename__ = "reuse_metrics"

    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)


def bump_metrics(session, deltas: dict[str, int]) -> None:
    """Atomically increment one or more reuse_metrics counters in a single statement."""
    items = [(str(k), int(v)) for k, v in deltas.items() if int(v) != 0]
    if not items:
        return
    bind = session.get_bind()
    dialect = bind.dialect.name if bind is not None else ""
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        stmt = pg_insert(ReuseMetric).values([{"name": k, "count": v} for k, v in items])
        stmt = stmt.on_conflict_do_update(
            index_elements=[ReuseMetric.name],
            set_={"count": ReuseMetric.count + stmt.excluded.count},
        )
        session.execute(stmt)
        return
    if dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert as sq_insert

        stmt = sq_insert(ReuseMetric).values([{"name": k, "count": v} for k, v in items])
        stmt = stmt.on_conflict_do_update(
            index_elements=[ReuseMetric.name],
            set_={"count": ReuseMetric.count + stmt.excluded.count},
        )
        session.execute(stmt)
        return
    from sqlalchemy import update

    for name, delta in items:
        res = session.execute(
            update(ReuseMetric)
            .where(ReuseMetric.name == name)
            .values(count=ReuseMetric.count + delta)
            .execution_options(synchronize_session=False)
        )
        if res.rowcount == 0:
            session.add(ReuseMetric(name=name, count=delta))


def bump_metric(session, name: str, delta: int = 1) -> None:
    bump_metrics(session, {name: delta})


def read_metrics(session) -> dict[str, int]:
    return {r.name: r.count for r in session.query(ReuseMetric).all()}


def sqlite_owns_schema(target_engine) -> bool:
    """create_all() có được phép sở hữu schema trên engine này không?

    CHỈ SQLite (test offline / dev nhanh, DB ephemeral). Quyết định dựa trên
    dialect metadata THẬT (`engine.dialect.name`), không string-check URL — nhờ
    vậy `sqlite+pysqlite`, `postgresql+psycopg2`… đều phân loại đúng.
    """
    return target_engine.dialect.name == "sqlite"


def _ensure_sqlite_compat_columns(eng) -> None:
    """Bổ sung cột phiên bản lịch sử cho file SQLite dev cũ (chỉ SQLite; PostgreSQL luôn qua Alembic)."""
    from sqlalchemy import text

    try:
        with eng.begin() as conn:
            cols = {
                str(r[1])
                for r in conn.execute(text("PRAGMA table_info(learning_history_entries)")).fetchall()
            }
            if cols:
                if "cache_version" not in cols:
                    conn.execute(text("ALTER TABLE learning_history_entries ADD COLUMN cache_version VARCHAR(16)"))
                if "policy_version" not in cols:
                    conn.execute(text("ALTER TABLE learning_history_entries ADD COLUMN policy_version VARCHAR(64)"))
                if "history_hidden_at" not in cols:
                    conn.execute(text("ALTER TABLE learning_history_entries ADD COLUMN history_hidden_at DATETIME"))
            meta_cols = {
                str(r[1])
                for r in conn.execute(text("PRAGMA table_info(user_account_meta)")).fetchall()
            }
            if meta_cols:
                if "teacher_request_epoch" not in meta_cols:
                    conn.execute(
                        text("ALTER TABLE user_account_meta ADD COLUMN teacher_request_epoch INTEGER NOT NULL DEFAULT 0")
                    )
                if "activation_invite_status" not in meta_cols:
                    conn.execute(
                        text("ALTER TABLE user_account_meta ADD COLUMN activation_invite_status VARCHAR(32)")
                    )
                if "activation_invite_sent_at" not in meta_cols:
                    conn.execute(
                        text("ALTER TABLE user_account_meta ADD COLUMN activation_invite_sent_at DATETIME")
                    )
    except Exception:
        # Không chặn khởi động nếu bảng chưa tồn tại hoặc engine chỉ-đọc.
        pass


def init_db(target_engine=None) -> None:
    """Tạo schema trên DB ephemeral SQLite (idempotent — checkfirst mặc định).

    QUYỀN SỞ HỮU SCHEMA THEO DIALECT (DB-HARDEN-2):
    - SQLite (test offline, dev nhanh): create_all() là LƯỚI AN TOÀN — tạo bảng
      còn thiếu và chỉ bổ sung các cột tương thích lịch sử cục bộ khi thiếu.
    - PostgreSQL (deploy bền): **no-op có chủ đích**. Nguồn tạo & tiến hoá schema
      DUY NHẤT là **Alembic** (`alembic upgrade head`, chạy ở entrypoint Docker
      TRƯỚC khi app khởi động). Runtime KHÔNG được lặng lẽ create_all() — schema
      thiếu/cũ phải hỏng thật (chưa migrate) chứ không được app tự vá nửa vời.
    """
    eng = engine if target_engine is None else target_engine
    if sqlite_owns_schema(eng):
        from . import classroom_models, library_models, sharing_models, step_edit_models  # noqa: F401

        Base.metadata.create_all(eng)
        _ensure_sqlite_compat_columns(eng)


def db_dialect() -> str:
    return engine.dialect.name
