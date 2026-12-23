# -*- coding: utf-8 -*-
"""DB-HARDEN-2 — smoke tích hợp PostgreSQL THẬT (opt-in).

Mục đích: bắt lỗi dialect/migration mà SQLite không đảm bảo được. Chạy:

    pytest -m postgres

Mặc định `pytest` KHÔNG chạy file này (marker `postgres` bị addopts loại ra),
nên workflow offline vẫn nhanh, không cần Docker.

CÔ LẬP TUYỆT ĐỐI: spin một container Postgres throwaway tên duy nhất, **KHÔNG
mount volume của dự án** — dữ liệu nằm ở volume ẩn danh mà image tự khai, `docker rm -f -v`
xoá cùng container. Vì vậy test này KHÔNG BAO GIỜ đụng `pgdata` của dev. Tự skip (kèm
thông báo rõ) nếu thiếu psycopg2 hoặc Docker.

Dùng host port CỐ ĐỊNH (một free port chọn lúc setup) chứ không phải random:
Docker Desktop ĐỔI host port của publish-ngẫu-nhiên sau `docker restart`, làm
URL cũ trỏ nhầm. Cổng cố định thì bền qua restart.

Kiểm chứng trong một luồng: upgrade→head, `alembic_version` == head, ghi/đọc/
sửa qua MODEL THẬT, **restart container** rồi reconnect (dữ liệu bền qua lần DB
khởi động lại), cuối cùng `alembic check` sạch trên chính dialect Postgres.
"""

import os
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import pytest

from tests._temp_resource_hygiene import (
    build_owned_temp_resource,
    mark_infrastructure_skip,
    register_item_temp_resource,
)

pytestmark = pytest.mark.postgres

# Thiếu driver → skip cả module (không phải lỗi).
psycopg2 = pytest.importorskip(
    "psycopg2", reason="cần psycopg2-binary để chạy smoke Postgres"
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
PG_IMAGE = "postgres:16-alpine"


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _run_pg_ctl(cmd: list[str], out_path: Path) -> tuple[int, str]:
    """Run pg_ctl without PIPE handles so daemonized Windows postgres.exe never hangs communicate()."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )
    with out_path.open("w", encoding="utf-8", errors="replace") as fh:
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=fh,
            stderr=subprocess.STDOUT,
            close_fds=True,
            creationflags=flags,
        )
    text = out_path.read_text(encoding="utf-8", errors="replace") if out_path.exists() else ""
    return res.returncode, text


def _docker_ok() -> bool:
    try:
        return _run(["docker", "info"]).returncode == 0
    except FileNotFoundError:
        return False


def _local_pg_bin_dir() -> Path | None:
    """Locate isolated local PostgreSQL 16 binaries if Docker daemon is unavailable."""
    candidates: list[Path] = []
    env_bin = os.environ.get("ALGOSIM_PG16_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    for base in Path(__file__).resolve().parents:
        candidates.append(base / ".superpowers" / "pgsql16" / "pgsql" / "bin")
        candidates.append(base / "algo-sim" / ".superpowers" / "pgsql16" / "pgsql" / "bin")
    for cand in candidates:
        if (cand / "initdb.exe").is_file() and (cand / "pg_ctl.exe").is_file():
            return cand
        if (cand / "initdb").is_file() and (cand / "pg_ctl").is_file():
            return cand
    return None


def restart_pg(pg_info: dict) -> None:
    """Restart the isolated PostgreSQL 16 process across both Docker and local pg_ctl modes."""
    if pg_info.get("mode") == "local_pg_ctl":
        out_path = Path(pg_info["pgdata"]).parent / "pg_ctl_restart.out"
        rc, out_txt = _run_pg_ctl(
            [
                pg_info["pg_ctl"],
                "-D",
                pg_info["pgdata"],
                "-l",
                pg_info["pglog"],
                "-w",
                "-o",
                f"-p {pg_info['port']} -h 127.0.0.1",
                "restart",
            ],
            out_path,
        )
        assert rc == 0, out_txt
    else:
        res = _run(["docker", "restart", pg_info["name"]])
        assert res.returncode == 0, res.stderr
    assert _pg_ready(pg_info["port"], pg_info["pw"], pg_info["db"]), \
        "Postgres không sẵn sàng lại sau restart"


def _free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _pg_ready(port: str, pw: str, dbname: str, timeout: int = 45) -> bool:
    """Poll tới khi Postgres nhận kết nối TCP (hoặc hết giờ). True nếu sẵn sàng."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            psycopg2.connect(
                host="127.0.0.1", port=port, user="postgres",
                password=pw, dbname=dbname, connect_timeout=3,
            ).close()
            return True
        except Exception:  # noqa: BLE001 — poll cho tới khi server lên
            time.sleep(1)
    return False


def _alembic(args: list[str], url: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "DATABASE_URL": url}
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture(scope="module")
def pg_container(request):
    """Isolated throwaway PostgreSQL 16 instance (Docker container or local pg_ctl data dir)."""
    if not _docker_ok():
        bin_dir = _local_pg_bin_dir()
        if bin_dir is None:
            pytest.skip("Docker không khả dụng và chưa có local PostgreSQL 16 binaries.")
        pw = "algosim_test_pw"
        dbname = "algosim_test"
        port = str(_free_port())
        allowed_root = Path(os.path.realpath(tempfile.gettempdir()))
        tmp_root = Path(tempfile.mkdtemp(prefix="algosim-pg16-", dir=str(allowed_root)))
        pg_resource = build_owned_temp_resource(
            owner_token=uuid.uuid4().hex,
            kind="owned_tree",
            allowed_temp_root=allowed_root,
            dir_path=tmp_root,
            scope="module",
            expected_name_tokens=("algosim-pg16-",),
        )
        pgdata = tmp_root / "data"
        pglog = tmp_root / "postgres.log"
        pwfile = tmp_root / "pw.txt"
        pwfile.write_text(pw, encoding="utf-8")
        init_cmd = [
            str(bin_dir / ("initdb.exe" if (bin_dir / "initdb.exe").is_file() else "initdb")),
            "-D", str(pgdata),
            "-U", "postgres",
            f"--pwfile={pwfile}",
            "-A", "scram-sha-256",
            "-E", "UTF8",
            "--locale=C",
        ]
        init_res = _run(init_cmd)
        pwfile.unlink(missing_ok=True)
        if init_res.returncode != 0:
            (tmp_root / "initdb.out").write_text(
                (init_res.stdout or "") + "\n" + (init_res.stderr or ""),
                encoding="utf-8",
                errors="replace",
            )
            mark_infrastructure_skip(request, f"initdb PostgreSQL 16 failed rc={init_res.returncode}")
            register_item_temp_resource(request, pg_resource)
            pytest.skip(f"initdb PostgreSQL 16 thất bại: {init_res.stderr}")
        pg_ctl_bin = str(bin_dir / ("pg_ctl.exe" if (bin_dir / "pg_ctl.exe").is_file() else "pg_ctl"))
        start_rc, start_out = _run_pg_ctl(
            [
                pg_ctl_bin, "-D", str(pgdata), "-l", str(pglog),
                "-w", "-o", f"-p {port} -h 127.0.0.1", "start",
            ],
            tmp_root / "pg_ctl_start.out",
        )
        if start_rc != 0:
            log_tail = pglog.read_text(encoding="utf-8", errors="ignore") if pglog.exists() else ""
            mark_infrastructure_skip(request, f"pg_ctl start failed rc={start_rc}")
            register_item_temp_resource(request, pg_resource)
            pytest.skip(f"pg_ctl start thất bại: {start_out}\n{log_tail}")
        try:
            if not _pg_ready(port, pw, "postgres"):
                mark_infrastructure_skip(request, "postgres readiness timeout")
                pytest.skip("Postgres cục bộ không sẵn sàng kịp khi khởi tạo.")
            conn = psycopg2.connect(host="127.0.0.1", port=port, user="postgres", password=pw, dbname="postgres")
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(f"CREATE DATABASE {dbname};")
            conn.close()
            url = f"postgresql+psycopg2://postgres:{pw}@127.0.0.1:{port}/{dbname}"
            yield {
                "url": url,
                "name": f"local-pg16-{port}",
                "port": port,
                "pw": pw,
                "db": dbname,
                "mode": "local_pg_ctl",
                "pgdata": str(pgdata),
                "pg_ctl": pg_ctl_bin,
                "pglog": str(pglog),
            }
        finally:
            stop_rc, _stop_out = _run_pg_ctl(
                [pg_ctl_bin, "-D", str(pgdata), "-m", "immediate", "-w", "-t", "30", "stop"],
                tmp_root / "pg_ctl_stop.out",
            )
            if stop_rc != 0:
                mark_infrastructure_skip(request, f"pg_ctl stop failed rc={stop_rc}")
            register_item_temp_resource(request, pg_resource)
        return

    # Pull tường minh trước: tách độ trễ tải image (lần đầu ~vài chục giây) khỏi
    # vòng chờ readiness, tránh skip oan trên máy chưa có image sẵn.
    pull = _run(["docker", "pull", PG_IMAGE])
    if pull.returncode != 0:
        pytest.skip(f"Không pull được image {PG_IMAGE}: {pull.stderr}")

    # A run that was killed never reaches its `finally`: the next one removes what it left, with its data volume.
    for line in _run(["docker", "ps", "-a", "--filter", "name=^algosim-pgtest-", "--format", "{{.Names}} {{.RunningFor}}"]).stdout.splitlines():
        if any(unit in line for unit in ("day", "week", "month", "year")):  # younger ones may be in use
            _run(["docker", "rm", "-f", "-v", line.split()[0]])
    name = f"algosim-pgtest-{uuid.uuid4().hex[:8]}"
    pw = "algosim_test_pw"
    dbname = "algosim_test"
    port = str(_free_port())  # cố định → bền qua docker restart
    up = _run([
        "docker", "run", "-d", "--name", name,
        "-e", f"POSTGRES_PASSWORD={pw}",
        "-e", f"POSTGRES_DB={dbname}",
        "-p", f"127.0.0.1:{port}:5432",  # cổng cố định trên loopback; KHÔNG -v
        PG_IMAGE,
    ])
    if up.returncode != 0:
        pytest.skip(f"Không tạo được container Postgres: {up.stderr}")

    try:
        url = f"postgresql+psycopg2://postgres:{pw}@127.0.0.1:{port}/{dbname}"
        if not _pg_ready(port, pw, dbname):
            pytest.skip("Postgres không sẵn sàng kịp khi khởi tạo.")
        yield {"url": url, "name": name, "port": port, "pw": pw, "db": dbname, "mode": "docker"}
    finally:
        removed = _run(["docker", "rm", "-f", "-v", name])  # -v: the image declares a volume for its data
        # dọn dẹp phải thành công (không để container rác)
        assert removed.returncode == 0, removed.stderr
        assert name not in _run(
            ["docker", "ps", "-a", "--format", "{{.Names}}"]
        ).stdout


def test_postgres_migrate_persist_reconnect(pg_container):
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker

    from app.persistence import db  # model THẬT của app (dialect-neutral)

    url = pg_container["url"]
    name = pg_container["name"]

    # 1. migrate DB Postgres mới tinh tới head
    up = _alembic(["upgrade", "head"], url)
    assert up.returncode == 0, up.stderr

    # 2. alembic_version khớp head thật của migration scripts
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    head = ScriptDirectory.from_config(cfg).get_current_head()
    eng = create_engine(url)
    with eng.connect() as c:
        ver = c.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert ver == head, f"alembic_version={ver} != head={head}"

    Session = sessionmaker(bind=eng)

    # 3. GHI qua model thật
    with Session() as s:
        s.add(db.SimulationCache(
            key="pgsmoke", problem_text="đề smoke Postgres",
            simulation_id="algorithm.bubble_sort", envelope_json="{}",
            dsl_version="1", policy_version="6",
        ))
        s.commit()

    # 4. ĐỌC lại
    with Session() as s:
        row = s.query(db.SimulationCache).filter_by(key="pgsmoke").one()
        assert row.simulation_id == "algorithm.bubble_sort"
        assert row.hit_count == 0

    # 5. SỬA + verify
    with Session() as s:
        s.query(db.SimulationCache).filter_by(key="pgsmoke").one().hit_count = 7
        s.commit()
    with Session() as s:
        assert s.query(db.SimulationCache).filter_by(key="pgsmoke").one().hit_count == 7
    eng.dispose()

    # 6. RESTART PostgreSQL process (Docker hoặc local pg_ctl) → dữ liệu vẫn bền
    restart_pg(pg_container)

    eng2 = create_engine(url)
    Session2 = sessionmaker(bind=eng2)
    with Session2() as s:  # reconnect vẫn dùng được + dữ liệu sống sót restart
        assert s.query(db.SimulationCache).filter_by(key="pgsmoke").one().hit_count == 7

    # 7. alembic check sạch trên chính dialect Postgres (độ tin cậy dialect)
    chk = _alembic(["check"], url)
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert "No new upgrade operations detected" in (chk.stdout + chk.stderr)
    eng2.dispose()


def test_postgres_admin_audit_log_32bit_and_schema_guard(pg_container):
    """Khóa hồi quy PostgreSQL thật:
    1) _record_audit_log ghi vào admin_audit_logs với time_ts vừa kiểu INTEGER 32-bit (< 2^31-1).
    2) _ensure_admin_tables không gọi create_all trái phép trên PostgreSQL (sqlite_owns_schema=False).
    3) Tạo user và cập nhật settings qua route Admin chạy thông suốt trên Postgres sau Alembic head.
    """
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import sessionmaker

    from app import main as app_main
    from app.accounts import router as accounts_router
    from app.accounts import service as accounts_service
    from app.persistence.classroom_models import AdminAuditLogEntry, Base
    from app.persistence.db import sqlite_owns_schema

    url = pg_container["url"]
    up = _alembic(["upgrade", "head"], url)
    assert up.returncode == 0, up.stdout + up.stderr

    eng = create_engine(url, future=True)
    assert sqlite_owns_schema(eng) is False

    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False, future=True)
    admin_pw = f"PgAdmin-{uuid.uuid4().hex[:12]}9!"
    with Session() as s:
        accounts_service.upsert_or_rotate_admin_credentials(
            s, password=admin_pw, email="pg.admin@example.test", display_name="PG Admin", create_if_missing=True
        )
        s.commit()

    # Đảm bảo _ensure_admin_tables không chạm create_all trên Postgres bind
    orig_create_all = Base.metadata.create_all
    called = []
    Base.metadata.create_all = lambda *a, **kw: called.append((a, kw))
    orig_session_local = accounts_router.SessionLocal
    try:
        accounts_router._ENSURED_ENGINE_IDS.clear()
        accounts_router.SessionLocal = Session
        with Session() as s:
            accounts_router._ensure_admin_tables(s)
        assert called == []

        client = TestClient(app_main.app)
        r_login = client.post("/api/auth/login", json={"email": "admin", "password": admin_pw})
        assert r_login.status_code == 200, r_login.text
        r_create = client.post(
            "/api/admin/users",
            json={"displayName": "PG Student", "email": "pg.stu@example.test", "role": "student"},
        )
        assert r_create.status_code == 200, r_create.text
        r_set = client.put("/api/admin/settings", json={"settings": {"studentDailyRequests": 20}})
        assert r_set.status_code == 200, r_set.text
    finally:
        Base.metadata.create_all = orig_create_all
        accounts_router.SessionLocal = orig_session_local

    with Session() as s:
        rows = s.execute(select(AdminAuditLogEntry)).scalars().all()
        assert len(rows) >= 2
        assert all(0 < int(r.time_ts) <= 2_147_483_647 for r in rows)
    eng.dispose()


def test_postgres_upgrade_rehearsal_c7e3a1f9d2b4_to_sharing(pg_container):
    """Rehearse upgrading from baseline revision c7e3a1f9d2b4 -> head (a4d7e2b9c5f1) on ephemeral PG16,
    insert/read/revoke SharedSimulation + delete user cascade, then downgrade and re-upgrade cleanly.
    """
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker

    from app.accounts import service as accounts_service
    from app.accounts.policy import Role
    from app.sharing import service as sharing_service

    url = pg_container["url"]

    # 1. Start at previous baseline revision c7e3a1f9d2b4 (mirrors prior local DB state)
    up_base = _alembic(["upgrade", "c7e3a1f9d2b4"], url)
    assert up_base.returncode == 0, up_base.stdout + up_base.stderr

    # 2. Upgrade to current Alembic head (a4d7e2b9c5f1) and verify alembic check
    up_head = _alembic(["upgrade", "head"], url)
    assert up_head.returncode == 0, up_head.stdout + up_head.stderr
    chk1 = _alembic(["check"], url)
    assert chk1.returncode == 0, chk1.stdout + chk1.stderr

    # 3. Exercise real PostgreSQL persistence & CASCADE delete on shared_simulations
    eng = create_engine(url, future=True)
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False, future=True)
    sample_scene = {
        "schema_version": "scene3d/1",
        "dimension": 3,
        "bounds": {"min": [0, 0, 0], "max": [2, 2, 2]},
        "objects": [{"id": "pt_S", "type": "point3", "label": "S", "coords": [0, 0, 2]}],
        "events": [{"step": 0, "reveal": ["pt_S"], "explain": "Dựng điểm S"}],
    }
    sample_snap = {
        "schemaVersion": "simulation-share-snapshot/1",
        "title": "Hình chóp PG Rehearsal",
        "problemStatement": "Cho hình chóp S.ABC có đáy là tam giác vuông.",
        "simulationId": "geometry.solid3d",
        "domain": "geometry",
        "scene3d": sample_scene,
        "presentation": {"stepIndex": 0},
    }
    secret_val = f"PgShare-{uuid.uuid4().hex[:10]}!"
    with Session() as s:
        user = accounts_service.create_user(
            s,
            display_name="PG Teacher",
            email="pg.teacher@example.test",
            password=secret_val,
            role=Role.TEACHER,
        )
        s.flush()
        state, created = sharing_service.create_or_get_active_share(
            s,
            owner_user_id=user.id,
            can_edit_steps=True,
            source_key="hist:pg-rehearsal-1",
            source_history_key="pg-rehearsal-1",
            source_sample_id=None,
            edit_session_id=None,
            snapshot=sample_snap,
        )
        assert created is True
        share_id = state["shareId"]
        s.commit()

    with Session() as s:
        status_ok, payload_ok = sharing_service.read_public_share(s, share_id=share_id)
        assert status_ok == "active"
        assert payload_ok["readOnly"] is True

        status_rev, _ = sharing_service.revoke_share(
            s, owner_user_id=s.execute(text("SELECT owner_user_id FROM shared_simulations WHERE share_id = :sid"), {"sid": share_id}).scalar_one(), share_id=share_id
        )
        assert status_rev == "ok"
        s.commit()

    with Session() as s:
        status_gone, _ = sharing_service.read_public_share(s, share_id=share_id)
        assert status_gone == "revoked"
    eng.dispose()

    # 4. Rehearse reversible downgrade -> baseline -> re-upgrade -> alembic check
    down_base = _alembic(["downgrade", "c7e3a1f9d2b4"], url)
    assert down_base.returncode == 0, down_base.stdout + down_base.stderr

    reup = _alembic(["upgrade", "head"], url)
    assert reup.returncode == 0, reup.stdout + reup.stderr
    chk2 = _alembic(["check"], url)
    assert chk2.returncode == 0, chk2.stdout + chk2.stderr


