# -*- coding: utf-8 -*-
"""Kiểm chứng an toàn dọn tài nguyên liên kết filesystem & bảo toàn bằng chứng lỗi pytest."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import uuid
from pathlib import Path

import pytest

from tests._temp_resource_hygiene import (
    OwnedTempResource,
    build_owned_temp_resource,
    classify_fs_object,
    cleanup_owned_resource,
    cleanup_owned_resource_detailed,
    inspect_tree_links,
    inspect_tree_links_strict,
    is_reparse_or_symlink,
    is_within_root,
    safe_remove_empty_dir,
    safe_remove_owned_tree,
    safe_remove_owned_tree_detailed,
    safe_unlink_file,
    safe_unlink_link_only,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
HYGIENE_MODULE = BACKEND_DIR / "tests" / "_temp_resource_hygiene.py"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mklink_junction(link_path: Path, target_dir: Path) -> None:
    if sys.platform != "win32":
        os.symlink(target_dir, link_path, target_is_directory=True)
        return
    res = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link_path), str(target_dir)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert res.returncode == 0, f"mklink /J failed: {res.stdout} {res.stderr}"


def _write_isolated_pytest_suite(
    suite_dir: Path,
    test_source: str,
    *,
    conftest_source: str | None = None,
) -> Path:
    suite_dir.mkdir(parents=True, exist_ok=True)
    if conftest_source is None:
        conftest_source = textwrap.dedent(
            f"""
            import importlib.util
            import os
            import sqlite3
            import sys
            import tempfile
            import uuid
            from pathlib import Path
            import pytest

            spec = importlib.util.spec_from_file_location(
                "hygiene",
                r"{HYGIENE_MODULE}",
            )
            hygiene = importlib.util.module_from_spec(spec)
            sys.modules["hygiene"] = hygiene
            spec.loader.exec_module(hygiene)

            SANDBOX_ROOT = Path(os.path.realpath(r"{suite_dir / 'tmp_dbs'}"))
            SANDBOX_ROOT.mkdir(parents=True, exist_ok=True)
            SESSION_DB = SANDBOX_ROOT / f"algosim-session-{{uuid.uuid4().hex}}.db"
            SESSION_DB.write_bytes(b"session-seed")
            SESSION_RES = hygiene.build_owned_temp_resource(
                owner_token="session-token",
                kind="sqlite_file",
                allowed_temp_root=SANDBOX_ROOT,
                db_path=SESSION_DB,
                scope="session",
                expected_name_tokens=("algosim-session-",),
            )

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_makereport(item, call):
                outcome = yield
                hygiene.record_test_report(item, outcome.get_result())

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_protocol(item, nextitem):
                yield
                hygiene.finalize_item_resources(item)

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_sessionfinish(session, exitstatus):
                try:
                    outcome = yield
                    outcome.get_result()
                except BaseException:
                    hygiene.mark_internal_error(session)
                    raise
                finally:
                    hygiene.register_session_temp_resource(session, SESSION_RES)
                    hygiene.finalize_session_resources(session, exitstatus)

            @pytest.fixture()
            def isolated_db(request):
                db_dir = SANDBOX_ROOT / f"item-{{uuid.uuid4().hex}}"
                db_dir.mkdir(parents=True, exist_ok=True)
                db_path = db_dir / "state.db"
                conn = sqlite3.connect(db_path)
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute("CREATE TABLE log (marker TEXT);")
                conn.execute("INSERT INTO log(marker) VALUES (?);", (request.node.name,))
                conn.commit()
                hygiene.register_item_temp_resource(
                    request,
                    hygiene.build_owned_temp_resource(
                        owner_token=uuid.uuid4().hex,
                        kind="sqlite_dir",
                        allowed_temp_root=SANDBOX_ROOT,
                        db_path=db_path,
                        dir_path=db_dir,
                        scope="function",
                        expected_name_tokens=("state.db",),
                    ),
                )
                manifest = request.config.cache.makedir("tracked_dbs") / f"{{request.node.name}}.txt"
                manifest.write_text(str(db_path), encoding="utf-8")
                try:
                    yield conn, db_path
                finally:
                    conn.close()

            @pytest.fixture(scope="module")
            def shared_mod_db(request):
                mod_dir = SANDBOX_ROOT / f"mod-{{uuid.uuid4().hex}}"
                mod_dir.mkdir(parents=True, exist_ok=True)
                db_path = mod_dir / "module.db"
                db_path.write_text("module-shared", encoding="utf-8")
                hygiene.register_item_temp_resource(
                    request,
                    hygiene.OwnedTempResource(
                        owner_token=uuid.uuid4().hex,
                        kind="owned_tree",
                        allowed_temp_root=SANDBOX_ROOT,
                        dir_path=mod_dir,
                        scope="module",
                    ),
                )
                marker = request.config.cache.makedir("tracked_mods") / f"{{request.module.__name__}}.txt"
                marker.write_text(str(mod_dir), encoding="utf-8")
                return db_path
            """
        )
    (suite_dir / "conftest.py").write_text(conftest_source, encoding="utf-8")
    (suite_dir / "test_cases.py").write_text(textwrap.dedent(test_source), encoding="utf-8")
    return suite_dir


def _run_pytest_subprocess(suite_dir: Path, *extra_args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-o",
        "addopts=",
        "--confcutdir",
        str(suite_dir),
        "--rootdir",
        str(suite_dir),
        str(suite_dir / "test_cases.py"),
        *extra_args,
    ]
    run_env = {**os.environ, **(env or {})}
    return subprocess.run(cmd, cwd=str(suite_dir), env=run_env, capture_output=True, text=True, encoding="utf-8", errors="replace")


# ── §7.1 Bằng chứng lỗi thực nghiệm trong Patch 03 ban đầu ───────────────────


def test_old_try_except_yield_pattern_deletes_db_on_test_failure(tmp_path: Path):
    """Chứng minh bằng thực nghiệm vì sao cơ chế try/except BaseException quanh yield trong Patch 03 hỏng."""
    suite_dir = tmp_path / "old_patch_bug"
    old_conftest = textwrap.dedent(
        f"""
        from pathlib import Path
        import sqlite3
        import pytest

        DB_FILE = Path(r"{suite_dir / 'old_bug.db'}")
        RECORD_FILE = Path(r"{suite_dir / 'caught_exception.txt'}")

        @pytest.fixture()
        def buggy_api():
            conn = sqlite3.connect(DB_FILE)
            conn.execute("CREATE TABLE t (v TEXT);")
            conn.execute("INSERT INTO t VALUES ('fail-row');")
            conn.commit()
            failed = False
            try:
                yield conn
            except BaseException:
                failed = True
                RECORD_FILE.write_text("caught", encoding="utf-8")
                raise
            finally:
                conn.close()
                if not failed:
                    DB_FILE.unlink(missing_ok=True)
        """
    )
    _write_isolated_pytest_suite(
        suite_dir,
        """
        def test_assert_fails(buggy_api):
            assert False, "AssertionError trong test body KHÔNG ném vào fixture yield!"
        """,
        conftest_source=old_conftest,
    )
    res = _run_pytest_subprocess(suite_dir)
    assert res.returncode == 1
    assert not (suite_dir / "caught_exception.txt").exists()
    # Patch 03 cũ đã xóa nhầm DB ngay cả khi test thất bại!
    assert not (suite_dir / "old_bug.db").exists()


# ── §7.1–§7.4 Kiểm chứng toàn bộ ma trận vòng đời pytest ─────────────────────


def test_pytest_lifecycle_outcomes_preserve_failure_evidence_and_clean_passes(tmp_path: Path):
    test_src = textwrap.dedent(
        """
        import pytest

        @pytest.fixture()
        def fail_setup():
            raise RuntimeError("setup boom")

        @pytest.fixture()
        def fail_teardown():
            yield
            raise RuntimeError("teardown boom")

        def test_pass(isolated_db):
            assert True

        def test_assert_fail(isolated_db):
            conn, _ = isolated_db
            conn.execute("INSERT INTO log(marker) VALUES ('extra-after-start');")
            conn.commit()
            assert False, "boom"

        def test_runtime_err(isolated_db):
            raise RuntimeError("unexpected")

        def test_setup_fail(isolated_db, fail_setup):
            assert True

        def test_teardown_fail(isolated_db, fail_teardown):
            assert True

        @pytest.mark.skip(reason="decorator skip")
        def test_skip_decorator(isolated_db):
            assert True

        def test_skip_in_body(isolated_db):
            pytest.skip("skip body")

        @pytest.mark.xfail(reason="expected fail")
        def test_xfail_expected(isolated_db):
            assert False

        @pytest.mark.xfail(reason="non-strict xpass")
        def test_xpass_nonstrict(isolated_db):
            assert True

        @pytest.mark.xfail(strict=True, reason="strict xpass")
        def test_xpass_strict(isolated_db):
            assert True
        """
    )

    for case_name, should_preserve, expected_rc in [
        ("test_pass", False, 0),
        ("test_assert_fail", True, 1),
        ("test_runtime_err", True, 1),
        ("test_setup_fail", True, 1),
        ("test_teardown_fail", True, 1),
        ("test_skip_in_body", False, 0),
        ("test_xfail_expected", True, 0),
        ("test_xpass_nonstrict", True, 0),
        ("test_xpass_strict", True, 1),
    ]:
        case_dir = tmp_path / case_name
        _write_isolated_pytest_suite(case_dir, test_src)
        res = _run_pytest_subprocess(case_dir, "-k", case_name)
        assert res.returncode == expected_rc, f"{case_name}: {res.stdout}\n{res.stderr}"

        tracked_file = case_dir / ".pytest_cache" / "d" / "tracked_dbs" / f"{case_name}.txt"
        db_path = Path(tracked_file.read_text(encoding="utf-8").strip())
        if should_preserve:
            assert db_path.exists(), f"{case_name} lẽ ra phải giữ lại DB tại {db_path}"
            # Kiểm tra file DB vẫn đọc được hoàn chỉnh bằng SQLite sau dispose/close.
            check_conn = sqlite3.connect(db_path)
            rows = [r[0] for r in check_conn.execute("SELECT marker FROM log;").fetchall()]
            check_conn.close()
            assert case_name in rows
            if case_name == "test_assert_fail":
                assert "extra-after-start" in rows
        else:
            assert not db_path.exists(), f"{case_name} lẽ ra phải dọn sạch {db_path}"
            assert not db_path.parent.exists(), f"{case_name} lẽ ra phải dọn thư mục rỗng {db_path.parent}"

        session_dbs = list((case_dir / "tmp_dbs").glob("algosim-session-*.db"))
        assert len(session_dbs) == 1 or expected_rc == 0
        if expected_rc != 0:
            assert len(session_dbs) == 1, f"Session DB bị xóa dù exitstatus={res.returncode} ở {case_name}"
        elif case_name == "test_pass":
            assert len(session_dbs) == 0, "Session DB lẽ ra phải được dọn khi cả lượt PASS sạch"

    # Trường hợp setup skip bằng decorator: isolated_db không chạy trước fail_setup nếu decorator skip chặn ở collection/setup.
    skip_dec_dir = tmp_path / "skip_dec"
    _write_isolated_pytest_suite(skip_dec_dir, test_src)
    res_skip = _run_pytest_subprocess(skip_dec_dir, "-k", "test_skip_decorator")
    assert res_skip.returncode == 0
    assert list((skip_dec_dir / "tmp_dbs").glob("algosim-session-*.db")) == []


def test_pytest_interrupted_session_and_module_scope_behavior(tmp_path: Path):
    # 1. Interrupted session bằng pytest.exit -> fail-closed: giữ lại cả item DB và session DB.
    int_dir = tmp_path / "interrupted"
    _write_isolated_pytest_suite(
        int_dir,
        """
        import pytest

        def test_interrupt(isolated_db):
            pytest.exit("simulated interruption", returncode=2)
        """,
    )
    res_int = _run_pytest_subprocess(int_dir)
    assert res_int.returncode == 2
    tracked_int = Path((int_dir / ".pytest_cache" / "d" / "tracked_dbs" / "test_interrupt.txt").read_text(encoding="utf-8"))
    assert tracked_int.exists()
    assert len(list((int_dir / "tmp_dbs").glob("algosim-session-*.db"))) == 1

    # 2. Module scope: test đầu pass KHÔNG xóa sớm tài nguyên dùng chung; test sau fail -> giữ lại cuối phiên.
    mod_fail_dir = tmp_path / "mod_fail"
    _write_isolated_pytest_suite(
        mod_fail_dir,
        """
        def test_first_pass(shared_mod_db):
            assert shared_mod_db.exists()

        def test_second_fail(shared_mod_db):
            assert shared_mod_db.exists()
            assert False
        """,
    )
    res_mf = _run_pytest_subprocess(mod_fail_dir)
    assert res_mf.returncode == 1
    mod_path = Path((mod_fail_dir / ".pytest_cache" / "d" / "tracked_mods" / "test_cases.txt").read_text(encoding="utf-8"))
    assert (mod_path / "module.db").exists()

    # 3. Module scope: cả hai test đều pass -> xóa sạch cuối phiên.
    mod_pass_dir = tmp_path / "mod_pass"
    _write_isolated_pytest_suite(
        mod_pass_dir,
        """
        def test_first_pass(shared_mod_db):
            assert shared_mod_db.exists()

        def test_second_pass(shared_mod_db):
            assert shared_mod_db.exists()
        """,
    )
    res_mp = _run_pytest_subprocess(mod_pass_dir)
    assert res_mp.returncode == 0
    mod_pass_path = Path((mod_pass_dir / ".pytest_cache" / "d" / "tracked_mods" / "test_cases.txt").read_text(encoding="utf-8"))
    assert not mod_pass_path.exists()


# ── §7.3 & §8.1 Ma trận an toàn hệ thống tệp trên disposable sandbox ──────────


def test_filesystem_link_and_boundary_safety_matrix(tmp_path: Path):
    protected = tmp_path / "protected_target"
    protected.mkdir()
    sentinel = protected / "sentinel.txt"
    sentinel.write_text("DO_NOT_DELETE_OR_MODIFY", encoding="utf-8")
    sentinel_hash = _sha256(sentinel)

    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()

    # 1. File và thư mục thông thường trong sandbox được xóa sạch.
    normal_dir = sandbox / "normal"
    normal_dir.mkdir()
    (normal_dir / "a.txt").write_text("tmp", encoding="utf-8")
    assert safe_remove_owned_tree(normal_dir, allowed_root=sandbox) is True
    assert not normal_dir.exists()

    # 1b. Bảo toàn/xóa đồng bộ cả 4 sidecar SQLite (-wal, -shm, -journal) khi cleanup_owned_resource chạy.
    sidecar_dir = sandbox / "sqlite_sidecars"
    sidecar_dir.mkdir()
    base_db = sidecar_dir / "s.db"
    for sfx in ("", "-wal", "-shm", "-journal"):
        base_db.with_name(base_db.name + sfx).write_text("s", encoding="utf-8")
    assert cleanup_owned_resource(
        OwnedTempResource(
            owner_token="sc",
            kind="sqlite_dir",
            allowed_temp_root=sandbox,
            db_path=base_db,
            dir_path=sidecar_dir,
        )
    ) is True
    assert not sidecar_dir.exists()

    # 2. Junction trỏ tới protected directory -> safe_remove_owned_tree PHẢI từ chối, sentinel còn nguyên.
    with_junc = sandbox / "with_junction"
    with_junc.mkdir()
    (with_junc / "inside.txt").write_text("x", encoding="utf-8")
    junc_path = with_junc / "linked_target"
    _mklink_junction(junc_path, protected)
    assert is_reparse_or_symlink(junc_path) is True
    links = inspect_tree_links(with_junc)
    assert any(p == junc_path for p, _ in links)

    assert safe_remove_owned_tree(with_junc, allowed_root=sandbox) is False
    assert (with_junc / "inside.txt").exists()
    assert sentinel.exists() and _sha256(sentinel) == sentinel_hash

    # Tháo CHỈ junction -> protected sentinel còn nguyên, sau đó xóa được with_junc.
    assert safe_unlink_link_only(junc_path, allowed_root=sandbox) is True
    assert not junc_path.exists()
    assert sentinel.exists() and _sha256(sentinel) == sentinel_hash
    assert safe_remove_owned_tree(with_junc, allowed_root=sandbox) is True

    # 3. Nested junction nhiều tầng -> từ chối, target nguyên vẹn.
    nested = sandbox / "nested_wrap"
    (nested / "sub" / "deep").mkdir(parents=True)
    nested_junc = nested / "sub" / "deep" / "j"
    _mklink_junction(nested_junc, protected)
    assert safe_remove_owned_tree(nested, allowed_root=sandbox) is False
    assert sentinel.exists() and _sha256(sentinel) == sentinel_hash
    assert safe_unlink_link_only(nested_junc, allowed_root=sandbox) is True
    assert safe_remove_owned_tree(nested, allowed_root=sandbox) is True

    # 4. Dangling junction (đích bị xóa sau khi tạo link) -> vẫn nhận diện và tháo sạch link.
    ephemeral_tgt = tmp_path / "ephemeral_tgt"
    ephemeral_tgt.mkdir()
    dangling = sandbox / "dangling_j"
    _mklink_junction(dangling, ephemeral_tgt)
    ephemeral_tgt.rmdir()
    assert is_reparse_or_symlink(dangling) is True
    assert safe_unlink_file(dangling, allowed_root=sandbox) is False
    assert safe_unlink_link_only(dangling, allowed_root=sandbox) is True
    assert not os.path.lexists(dangling)

    # 5. Junction cycle (a/loop -> a) -> inspect_tree_links kết thúc hữu hạn và safe_remove_owned_tree từ chối.
    cyc = sandbox / "cycle_root"
    cyc.mkdir()
    cyc_link = cyc / "loop"
    _mklink_junction(cyc_link, cyc)
    cyc_links = inspect_tree_links(cyc)
    assert any(p == cyc_link for p, _ in cyc_links)
    assert safe_remove_owned_tree(cyc, allowed_root=sandbox) is False
    assert safe_unlink_link_only(cyc_link, allowed_root=sandbox) is True
    assert safe_remove_owned_tree(cyc, allowed_root=sandbox) is True

    # 6. Hardlink -> safe_unlink_file từ chối mặc định để không giảm liên kết ngoài ý muốn hoặc đụng hardlink lạ.
    hl_file = sandbox / "hardlinked.txt"
    os.link(sentinel, hl_file)
    assert safe_unlink_file(hl_file, allowed_root=sandbox, refuse_hardlinks=True) is False
    assert hl_file.exists() and _sha256(sentinel) == sentinel_hash
    os.unlink(hl_file)

    # 7. Path traversal / sai allowed_root / Windows case-insensitivity.
    outside_probe = sandbox / ".." / "protected_target" / "sentinel.txt"
    assert is_within_root(outside_probe, sandbox) is False
    assert safe_unlink_file(sentinel, allowed_root=sandbox) is False
    upper_sandbox = Path(str(sandbox).upper())
    case_file = upper_sandbox / "CaseCheck.txt"
    case_file.write_text("case", encoding="utf-8")
    assert is_within_root(case_file, Path(str(sandbox).lower())) is True
    assert safe_unlink_file(case_file, allowed_root=Path(str(sandbox).lower())) is True

    # 8. Foreign file trong shared dir (Ownership) -> không xóa file lạ và không xóa thư mục đang chứa file lạ.
    shared_dir = sandbox / "algosim-test-shared"
    shared_dir.mkdir()
    owned_db = shared_dir / "owned.db"
    owned_db.write_text("db", encoding="utf-8")
    foreign = shared_dir / "other-session.db"
    foreign.write_text("keep", encoding="utf-8")
    res = OwnedTempResource(
        owner_token="t1",
        kind="sqlite_dir",
        allowed_temp_root=sandbox,
        db_path=owned_db,
        dir_path=shared_dir,
    )
    assert cleanup_owned_resource(res) is False
    assert not owned_db.exists()
    assert foreign.exists()

    # Wrong PID ownership -> từ chối dọn.
    foreign_owned = OwnedTempResource(
        owner_token="other",
        kind="sqlite_file",
        allowed_temp_root=sandbox,
        db_path=foreign,
        created_pid=os.getpid() + 99999,
    )
    assert cleanup_owned_resource(foreign_owned) is False
    assert foreign.exists()

    # 9. File đang bị khóa handle bởi SQLite (WinError 32) và file read-only (WinError 5) -> fail-closed, không văng exception.
    locked = sandbox / "locked.db"
    lock_conn = sqlite3.connect(locked)
    lock_conn.execute("CREATE TABLE t (x INT);")
    lock_conn.execute("BEGIN EXCLUSIVE;")
    try:
        if sys.platform == "win32":
            assert safe_unlink_file(locked, allowed_root=sandbox) is False
            assert locked.exists()
    finally:
        lock_conn.close()
    assert safe_unlink_file(locked, allowed_root=sandbox) is True

    ro = sandbox / "readonly.txt"
    ro.write_text("ro", encoding="utf-8")
    os.chmod(ro, stat.S_IREAD)
    try:
        assert safe_unlink_file(ro, allowed_root=sandbox) is False
        assert ro.exists()
    finally:
        os.chmod(ro, stat.S_IWRITE | stat.S_IREAD)

    # 10. TOCTOU: thư mục con biến thành junction giữa preflight và xóa -> bắt trước khi xóa.
    toctou_dir = sandbox / "toctou_tree"
    sub_before = toctou_dir / "real_sub"
    sub_before.mkdir(parents=True)
    sub_before.rmdir()
    _mklink_junction(sub_before, protected)
    assert safe_remove_owned_tree(toctou_dir, allowed_root=sandbox) is False
    assert sentinel.exists() and _sha256(sentinel) == sentinel_hash
    assert safe_unlink_link_only(sub_before, allowed_root=sandbox) is True
    assert safe_remove_owned_tree(toctou_dir, allowed_root=sandbox) is True

    # Chốt cuối: sentinel protected hoàn toàn nguyên vẹn.
    assert _sha256(sentinel) == sentinel_hash


def test_real_symlink_escape_safety_when_host_permits(tmp_path: Path):
    """Kiểm chứng symlink thật ngoài sandbox; skip trung thực trên Windows thiếu quyền SeCreateSymbolicLink."""
    target = tmp_path / "real_target_dir"
    target.mkdir()
    sentinel = target / "secret.txt"
    sentinel.write_text("stay", encoding="utf-8")
    sandbox = tmp_path / "sym_sandbox"
    sandbox.mkdir()
    link_path = sandbox / "escape_sym"
    try:
        os.symlink(target, link_path, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"Host không cấp quyền tạo real symbolic link ({exc}); không mock kết quả.")

    assert safe_remove_owned_tree(sandbox, allowed_root=tmp_path) is False
    assert sentinel.exists()
    assert safe_unlink_link_only(link_path, allowed_root=sandbox) is True
    assert sentinel.exists()


# ── §8.2 Kiểm chứng an toàn retire Git worktree có NTFS junction tổng hợp ──────


def test_synthetic_git_worktree_link_safe_retirement(tmp_path: Path):
    """Tái tạo sự cố ở kho git tổng hợp và chứng minh tháo junction trước ngăn mất shared target."""
    shared_env = tmp_path / "shared_fake_venv"
    (shared_env / "Lib" / "site-packages" / "fastapi").mkdir(parents=True)
    sentinel = shared_env / "Lib" / "site-packages" / "fastapi" / "__init__.py"
    sentinel.write_text("__version__ = '0.0.sentinel'\n", encoding="utf-8")
    sentinel_hash = _sha256(sentinel)

    repo = tmp_path / "repo"
    repo.mkdir()
    assert subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True).returncode == 0
    assert subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True).returncode == 0
    assert subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True).returncode == 0
    (repo / "README.md").write_text("seed\n", encoding="utf-8")
    assert subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True).returncode == 0
    assert subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True).returncode == 0

    wt_dir = tmp_path / "disposable_wt"
    assert subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", "-b", "temp-wt", str(wt_dir)], check=True).returncode == 0
    wt_junc = wt_dir / "backend_venv"
    _mklink_junction(wt_junc, shared_env)

    # Bước 4-5 của quy trình 11 bước: phát hiện link trước khi đụng worktree.
    links = inspect_tree_links(wt_dir)
    assert any(p == wt_junc for p, _ in links)

    # Không được xóa wt_dir hay chạy worktree remove trước khi tháo junction.
    assert safe_remove_owned_tree(wt_dir, allowed_root=tmp_path) is False
    assert _sha256(sentinel) == sentinel_hash

    # Bước 9-10: tháo junction sạch và xác minh đích nguyên vẹn.
    assert safe_unlink_link_only(wt_junc, allowed_root=wt_dir) is True
    assert not os.path.lexists(wt_junc)
    assert sentinel.exists() and _sha256(sentinel) == sentinel_hash

    # Bước 11: git worktree remove không cần --force.
    rm_res = subprocess.run(["git", "-C", str(repo), "worktree", "remove", str(wt_dir)], capture_output=True, text=True)
    assert rm_res.returncode == 0, rm_res.stderr
    assert not wt_dir.exists()
    wt_list = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
    assert "disposable_wt" not in wt_list
    assert _sha256(sentinel) == sentinel_hash


# ── §8.3 Cô lập khi 2 phiên pytest chạy đồng thời ─────────────────────────────


def test_parallel_pytest_sessions_clean_only_own_dbs_safely(tmp_path: Path):
    dir_a = tmp_path / "session_a"
    dir_b = tmp_path / "session_b"

    _write_isolated_pytest_suite(
        dir_a,
        """
        def test_a_fast_pass(isolated_db):
            conn, db_path = isolated_db
            assert db_path.exists()
        """,
    )
    # Chia sẻ cùng SANDBOX_ROOT để mô phỏng hai phiên song song trong cùng thư mục temp gốc!
    shared_root = tmp_path / "shared_tmp_dbs"
    shared_root.mkdir()
    cf = dir_a / "conftest.py"
    cf.write_text(cf.read_text(encoding="utf-8").replace(str(dir_a / "tmp_dbs"), str(shared_root)), encoding="utf-8")

    # Phiên B chạy chậm giữ DB mở khoảng 1.2s rồi tự PASS; trong lúc đó phiên A chạy và kết thúc sạch trước.
    _write_isolated_pytest_suite(
        dir_b,
        """
        import time

        def test_b_slow_pass(isolated_db):
            conn, db_path = isolated_db
            time.sleep(1.2)
            conn.execute("INSERT INTO log(marker) VALUES ('still-alive');")
            conn.commit()
            assert db_path.exists()
        """,
        conftest_source=(dir_a / "conftest.py").read_text(encoding="utf-8"),
    )

    proc_b = subprocess.Popen(
        [sys.executable, "-m", "pytest", "-o", "addopts=", "--confcutdir", str(dir_b), "--rootdir", str(dir_b), str(dir_b / "test_cases.py")],
        cwd=str(dir_b),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        # Đợi một chút cho phiên B tạo DB xong rồi chạy phiên A đồng thời.
        time.sleep(0.35)
        res_a = _run_pytest_subprocess(dir_a)
        assert res_a.returncode == 0, res_a.stdout + res_a.stderr
    finally:
        out_b, err_b = proc_b.communicate(timeout=30)

    assert proc_b.returncode == 0, out_b + err_b
    # Sau khi cả A và B hoàn tất sạch, toàn bộ DB riêng và session DB trong shared_root đều được dọn.
    assert list(shared_root.iterdir()) == []


# ── §9 Tổng quát hóa F-08 & F-18a–d (độc lập, đa biến thể, fail-closed) ──────


def test_f08_boundary_bypass_variants_all_blocked(tmp_path: Path):
    """Kiểm chứng F-08 đã sửa tận gốc: mọi biến thể link-ancestor, self/ancestor/sibling/multi-hop/aliased-root đều bị chặn."""
    outside = tmp_path / "outside_protected"
    outside.mkdir()
    outside_sentinel = outside / "outside_sentinel.txt"
    outside_sentinel.write_text("OUTSIDE_KEEP", encoding="utf-8")
    outside_hash = _sha256(outside_sentinel)

    allowed_root = tmp_path / "allowed_root"
    allowed_root.mkdir()
    inner_sentinel = allowed_root / "inner_keep.txt"
    inner_sentinel.write_text("INNER_KEEP", encoding="utf-8")
    inner_hash = _sha256(inner_sentinel)

    sibling = allowed_root / "sibling_dir"
    sibling.mkdir()
    sib_sentinel = sibling / "sib_keep.txt"
    sib_sentinel.write_text("SIB_KEEP", encoding="utf-8")
    sib_hash = _sha256(sib_sentinel)

    sub = allowed_root / "sub"
    sub.mkdir()
    mid = tmp_path / "mid_hop"
    mid.mkdir()

    # 1. Self-junction: allowed_root/self_junc -> allowed_root (F-08 exact root cause + variants)
    self_junc = allowed_root / "self_junc"
    _mklink_junction(self_junc, allowed_root)
    assert is_within_root(self_junc / "inner_keep.txt", allowed_root) is False
    assert is_within_root(self_junc / "sub" / "missing.txt", allowed_root) is False
    assert safe_unlink_file(self_junc / "inner_keep.txt", allowed_root=allowed_root) is False
    assert safe_remove_owned_tree_detailed(self_junc, allowed_root=allowed_root).status == "blocked"
    assert _sha256(inner_sentinel) == inner_hash

    # 2. Ancestor-pointing junction: allowed_root/sub/up_junc -> tmp_path (parent of allowed_root)
    up_junc = sub / "up_junc"
    _mklink_junction(up_junc, tmp_path)
    assert is_within_root(up_junc / "outside_protected" / "outside_sentinel.txt", allowed_root) is False
    assert is_within_root(up_junc / "allowed_root" / "inner_keep.txt", allowed_root) is False
    assert safe_unlink_file(up_junc / "outside_protected" / "outside_sentinel.txt", allowed_root=allowed_root) is False
    assert safe_unlink_file(up_junc / "allowed_root" / "inner_keep.txt", allowed_root=allowed_root) is False

    # 3. Sibling-pointing junction: allowed_root/sub/to_sib -> allowed_root/sibling_dir
    to_sib = sub / "to_sib"
    _mklink_junction(to_sib, sibling)
    assert is_within_root(to_sib / "sib_keep.txt", allowed_root) is False
    assert safe_unlink_file(to_sib / "sib_keep.txt", allowed_root=allowed_root) is False
    assert _sha256(sib_sentinel) == sib_hash

    # 4. Multi-hop nested junction: allowed_root/sub/hop1 -> mid -> mid/hop2 -> outside
    hop2 = mid / "hop2"
    _mklink_junction(hop2, outside)
    hop1 = sub / "hop1"
    _mklink_junction(hop1, mid)
    assert is_within_root(hop1 / "hop2" / "outside_sentinel.txt", allowed_root) is False
    assert safe_unlink_file(hop1 / "hop2" / "outside_sentinel.txt", allowed_root=allowed_root) is False

    # 5. Aliased root & junction ancestor ABOVE allowed_root
    alias_root = tmp_path / "alias_root"
    _mklink_junction(alias_root, allowed_root)
    assert is_within_root(alias_root / "inner_keep.txt", alias_root) is False
    assert is_within_root(alias_root / "sub", alias_root) is False
    assert safe_unlink_file(alias_root / "inner_keep.txt", allowed_root=alias_root) is False

    # 6. Syntax & boundary checks: root itself, ADS syntax, missing/non-dir root
    assert is_within_root(allowed_root, allowed_root) is False
    assert is_within_root(allowed_root / "inner_keep.txt:stream", allowed_root) is False
    assert is_within_root(inner_sentinel / "child.txt", inner_sentinel) is False
    assert is_within_root(tmp_path / "nonexistent_root" / "a.txt", tmp_path / "nonexistent_root") is False

    # Clean ONLY the junctions in reverse order, verify all sentinels intact.
    for j in (hop1, hop2, to_sib, up_junc, self_junc, alias_root):
        assert safe_unlink_link_only(j) is True
        assert not os.path.lexists(j)
    assert _sha256(outside_sentinel) == outside_hash
    assert _sha256(inner_sentinel) == inner_hash
    assert _sha256(sib_sentinel) == sib_hash


def test_ownership_metadata_pid_reuse_and_identity_guards(tmp_path: Path):
    """Xác minh quyền sở hữu không chỉ dựa vào PID: kiểm token phiên tiến trình, inode gốc/dir/file và tên."""
    root = tmp_path / "own_root"
    root.mkdir()
    sub_dir = root / "algosim-test-own-1"
    sub_dir.mkdir()
    db_f = sub_dir / "owned-abc.db"
    db_f.write_text("sqlite-content", encoding="utf-8")
    f_hash = _sha256(db_f)

    valid_res = build_owned_temp_resource(
        owner_token="tok-1",
        kind="sqlite_dir",
        allowed_temp_root=root,
        db_path=db_f,
        dir_path=sub_dir,
        scope="function",
        expected_name_tokens=("owned-abc",),
    )

    # 1. PID trùng nhưng khác process_instance_token (mô phỏng PID reuse).
    pid_reuse_res = OwnedTempResource(
        **{**valid_res.__dict__, "process_instance_token": "other-process-instance"}
    )
    res_reuse = cleanup_owned_resource_detailed(pid_reuse_res)
    assert res_reuse.status == "blocked" and res_reuse.ok is False and _sha256(db_f) == f_hash

    # 2. Thiếu owner_token hoặc sai expected_name_tokens.
    empty_tok = OwnedTempResource(**{**valid_res.__dict__, "owner_token": "  "})
    assert cleanup_owned_resource_detailed(empty_tok).status == "blocked"
    bad_name = OwnedTempResource(**{**valid_res.__dict__, "expected_name_tokens": ("unrelated",)})
    assert cleanup_owned_resource_detailed(bad_name).status == "blocked"

    # 3. Đổi danh tính thư mục/tệp (mô phỏng swapped path trên đĩa).
    if valid_res.expected_file_identity is not None:
        swapped_file = OwnedTempResource(
            **{**valid_res.__dict__, "expected_file_identity": (999999, 999999)}
        )
        assert cleanup_owned_resource_detailed(swapped_file).status == "blocked"
        assert _sha256(db_f) == f_hash
    if valid_res.expected_root_identity is not None:
        swapped_root = OwnedTempResource(
            **{**valid_res.__dict__, "expected_root_identity": (888888, 888888)}
        )
        assert cleanup_owned_resource_detailed(swapped_root).status == "blocked"

    # 4. db_path không phải con trực tiếp của dir_path trong sqlite_dir.
    other_dir = root / "other_sub"
    other_dir.mkdir()
    escape_db = OwnedTempResource(**{**valid_res.__dict__, "dir_path": other_dir})
    assert cleanup_owned_resource_detailed(escape_db).status == "blocked"
    assert _sha256(db_f) == f_hash


def test_f18b_reparse_and_link_classification_semantics(tmp_path: Path, monkeypatch):
    """Kiểm chứng F-18b: phân loại junction vs mount point vs dir symlink vs unknown reparse (mô phỏng unit lstat cho tag)."""
    from tests import _temp_resource_hygiene as hygiene

    target = tmp_path / "target_dir"
    target.mkdir()
    sentinel = target / "s.txt"
    sentinel.write_text("S", encoding="utf-8")
    sandbox = tmp_path / "reparse_sandbox"
    sandbox.mkdir()

    # Junction thật được phân loại là ntfs_junction trên Windows (hoặc kiểm trên sandbox).
    real_junc = sandbox / "real_j"
    _mklink_junction(real_junc, target)
    if sys.platform == "win32":
        k_real, _ = classify_fs_object(real_junc)
        assert k_real == "ntfs_junction"
    assert safe_unlink_link_only(real_junc, allowed_root=sandbox) is True
    assert sentinel.exists()

    # Kiểm chứng đơn vị cơ chế phân loại reparse tag (giả lập stat_result để không đòi SeCreateSymbolicLink).
    fake_dir_sym = sandbox / "fake_dir_sym"
    fake_mount = sandbox / "fake_mount"
    fake_unknown_rep = sandbox / "fake_appexec"
    for p in (fake_dir_sym, fake_mount, fake_unknown_rep):
        p.mkdir()

    orig_lstat = os.lstat
    orig_readlink = os.readlink
    orig_rmdir = os.rmdir
    orig_unlink = os.unlink
    orig_lexists = os.path.lexists

    removed_via: list[tuple[str, Path]] = []

    class _FakeStat:
        def __init__(self, mode, attrs, tag, st_dev=1, st_ino=100):
            self.st_mode = mode
            self.st_file_attributes = attrs
            self.st_reparse_tag = tag
            self.st_dev = st_dev
            self.st_ino = st_ino
            self.st_nlink = 1

    def _fake_lstat(p, *a, **kw):
        ps = Path(p)
        if ps == fake_dir_sym and str(fake_dir_sym) not in [str(x[1]) for x in removed_via]:
            return _FakeStat(
                stat.S_IFLNK | 0o777,
                getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
                | getattr(stat, "FILE_ATTRIBUTE_DIRECTORY", 0x0010),
                getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
                st_ino=201,
            )
        if ps == fake_mount:
            return _FakeStat(
                stat.S_IFDIR | 0o777,
                getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
                | getattr(stat, "FILE_ATTRIBUTE_DIRECTORY", 0x0010),
                getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
                st_ino=202,
            )
        if ps == fake_unknown_rep:
            return _FakeStat(
                stat.S_IFREG | 0o644,
                getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400),
                getattr(stat, "IO_REPARSE_TAG_APPEXECLINK", 0x8000001B),
                st_ino=203,
            )
        if ps == fake_dir_sym:
            raise FileNotFoundError(p)
        return orig_lstat(p, *a, **kw)

    def _fake_readlink(p, *a, **kw):
        if Path(p) == fake_mount:
            return r"\??\Volume{00000000-0000-0000-0000-000000000000}\\"
        if Path(p) == fake_dir_sym:
            return str(target)
        return orig_readlink(p, *a, **kw)

    def _fake_rmdir(p, *a, **kw):
        if Path(p) == fake_dir_sym:
            removed_via.append(("rmdir", Path(p)))
            return
        return orig_rmdir(p, *a, **kw)

    def _fake_unlink(p, *a, **kw):
        if Path(p) in (fake_dir_sym, fake_mount, fake_unknown_rep):
            removed_via.append(("unlink", Path(p)))
            raise AssertionError("Không được gọi os.unlink cho dir_symlink, mount_point hay unknown_reparse!")
        return orig_unlink(p, *a, **kw)

    def _fake_lexists(p):
        if Path(p) == fake_dir_sym and ("rmdir", fake_dir_sym) in removed_via:
            return False
        return orig_lexists(p)

    monkeypatch.setattr(hygiene.os, "lstat", _fake_lstat)
    monkeypatch.setattr(hygiene.os, "readlink", _fake_readlink)
    monkeypatch.setattr(hygiene.os, "rmdir", _fake_rmdir)
    monkeypatch.setattr(hygiene.os, "unlink", _fake_unlink)
    monkeypatch.setattr(hygiene.os.path, "lexists", _fake_lexists)
    monkeypatch.setattr(hygiene.sys, "platform", "win32")

    assert classify_fs_object(fake_dir_sym)[0] == "dir_symlink"
    assert classify_fs_object(fake_mount)[0] == "mount_point"
    assert classify_fs_object(fake_unknown_rep)[0] == "unknown_reparse_point"

    # Unknown reparse point & mount point PHẢI bị từ chối fail-closed bởi safe_unlink_link_only và safe_remove_owned_tree.
    assert safe_unlink_link_only(fake_unknown_rep, allowed_root=sandbox) is False
    assert safe_unlink_link_only(fake_mount, allowed_root=sandbox) is False
    assert safe_remove_owned_tree_detailed(sandbox, allowed_root=tmp_path).status == "blocked"

    # Windows dir_symlink được tháo bằng os.rmdir (không phải os.unlink).
    assert safe_unlink_link_only(fake_dir_sym, allowed_root=sandbox) is True
    assert removed_via == [("rmdir", fake_dir_sym)]


def test_f18c_fail_closed_inspection_and_sqlite_partial_semantics(tmp_path: Path, monkeypatch):
    """Kiểm chứng F-18c: khóa DB chính giữ nguyên sidecar & báo failed; lỗi scandir chặn dọn cây fail-closed."""
    from tests import _temp_resource_hygiene as hygiene

    # 1. Primary SQLite bị khóa -> KHÔNG xóa -wal/-shm/-journal, trả status="failed" & ok=False.
    sq = tmp_path / "locked_sqlite"
    sq.mkdir()
    db_file = sq / "state.db"
    db_file.write_bytes(b"PRIMARY_DB_BYTES")
    sidecars = [sq / "state.db-wal", sq / "state.db-shm", sq / "state.db-journal"]
    for sc in sidecars:
        sc.write_bytes(b"WAL_SIDECAR_FOR_RECOVERY")
    wal_hash = _sha256(sidecars[0])

    with db_file.open("rb"):
        res_locked = build_owned_temp_resource(
            owner_token="lock-check",
            kind="sqlite_file",
            allowed_temp_root=tmp_path,
            db_path=db_file,
        )
        if sys.platform == "win32":
            out = cleanup_owned_resource_detailed(res_locked)
            assert out.status == "failed" and out.ok is False
            assert db_file.exists()
            assert all(sc.exists() for sc in sidecars)
            assert _sha256(sidecars[0]) == wal_hash

    # Sau khi đóng handle: dọn sạch 100% và trả "removed", gọi lại lần nữa trả "already_absent".
    out_clean = cleanup_owned_resource_detailed(res_locked)
    assert out_clean.status == "removed" and out_clean.ok is True
    assert not db_file.exists() and not any(sc.exists() for sc in sidecars)
    assert cleanup_owned_resource_detailed(res_locked).status == "already_absent"

    # 2. Lỗi PermissionError khi scandir -> inspect_tree_links_strict báo lỗi, safe_remove_owned_tree chặn toàn bộ.
    blocked_tree = tmp_path / "blocked_tree"
    unreadable = blocked_tree / "secret_sub"
    unreadable.mkdir(parents=True)
    keep_file = blocked_tree / "keep.txt"
    keep_file.write_text("stay", encoding="utf-8")

    orig_scandir = os.scandir

    def _fail_scandir(p):
        if Path(p) == unreadable:
            raise PermissionError(13, "Simulated unreadable dir")
        return orig_scandir(p)

    monkeypatch.setattr(hygiene.os, "scandir", _fail_scandir)
    links, errs = inspect_tree_links_strict(blocked_tree)
    assert links == [] and len(errs) == 1
    tree_res = safe_remove_owned_tree_detailed(blocked_tree, allowed_root=tmp_path)
    assert tree_res.status == "blocked" and tree_res.ok is False
    assert keep_file.exists()


def test_f18a_real_runner_session_teardown_completes_before_session_cleanup(tmp_path: Path):
    """Kiểm chứng F-18a: pytest_sessionfinish hookwrapper chạy SAU _pytest.runner teardown & khóa DB URL bất biến."""
    # Trường hợp A: Session-scoped fixture ghi file ở teardown -> hygiene dọn CHỈ SAU khi teardown xong.
    ok_dir = tmp_path / "hook_order_ok"
    ok_dir.mkdir()
    trace_log = ok_dir / "lifecycle.log"
    sess_dir = ok_dir / "sess_tmp"
    sess_dir.mkdir()
    (ok_dir / "conftest.py").write_text(
        textwrap.dedent(
            f"""
            import importlib.util, os, sys
            from pathlib import Path
            import pytest

            spec = importlib.util.spec_from_file_location("hygiene", r"{HYGIENE_MODULE}")
            hygiene = importlib.util.module_from_spec(spec)
            sys.modules["hygiene"] = hygiene
            spec.loader.exec_module(hygiene)

            LOG = Path(r"{trace_log}")
            SESS_DIR = Path(os.path.realpath(r"{sess_dir}"))
            ROOT_LOCKED = Path(os.path.realpath(r"{ok_dir}"))
            SESS_RES = hygiene.build_owned_temp_resource(
                owner_token="sess-hook-ok",
                kind="owned_tree",
                allowed_temp_root=ROOT_LOCKED,
                dir_path=SESS_DIR,
                scope="session",
            )

            @pytest.fixture(scope="session")
            def delayed_sess_fixture():
                yield SESS_DIR
                LOG.open("a", encoding="utf-8").write("runner_teardown_finished\\n")
                (SESS_DIR / "from_teardown.txt").write_text("created-during-runner-teardown", encoding="utf-8")

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_makereport(item, call):
                outcome = yield
                hygiene.record_test_report(item, outcome.get_result())

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_sessionfinish(session, exitstatus):
                try:
                    outcome = yield
                    outcome.get_result()
                finally:
                    LOG.open("a", encoding="utf-8").write(f"hygiene_sessionfinish:exists_before={{SESS_DIR.exists()}}\\n")
                    hygiene.register_session_temp_resource(session, SESS_RES)
                    hygiene.finalize_session_resources(session, exitstatus)
            """
        ),
        encoding="utf-8",
    )
    (ok_dir / "test_cases.py").write_text(
        textwrap.dedent(
            f"""
            import os
            from pathlib import Path
            def test_mutates_env_mid_run(delayed_sess_fixture, monkeypatch):
                # Giả lập test làm bẩn TMP/TEMP/DATABASE_URL mà không tự dọn: session cleanup vẫn dùng đường dẫn đã khóa.
                monkeypatch.setenv("TMP", str(Path(r"{ok_dir}") / "bogus_tmp"))
                assert delayed_sess_fixture.exists()
                Path(r"{trace_log}").open("a", encoding="utf-8").write("test_call\\n")
            """
        ),
        encoding="utf-8",
    )
    res_ok = _run_pytest_subprocess(ok_dir)
    assert res_ok.returncode == 0, res_ok.stdout + res_ok.stderr
    lines = trace_log.read_text(encoding="utf-8").splitlines()
    assert lines == [
        "test_call",
        "runner_teardown_finished",
        "hygiene_sessionfinish:exists_before=True",
    ]
    assert not sess_dir.exists()

    # Trường hợp B: Finalizer cấp session ném exception trong runner.pytest_sessionfinish -> bảo toàn sess_dir!
    fail_dir = tmp_path / "hook_order_fail"
    fail_dir.mkdir()
    sess_fail_dir = fail_dir / "sess_tmp_fail"
    sess_fail_dir.mkdir()
    (sess_fail_dir / "evidence.txt").write_text("keep-on-teardown-fail", encoding="utf-8")
    (fail_dir / "conftest.py").write_text(
        textwrap.dedent(
            f"""
            import importlib.util, os, sys
            from pathlib import Path
            import pytest

            spec = importlib.util.spec_from_file_location("hygiene", r"{HYGIENE_MODULE}")
            hygiene = importlib.util.module_from_spec(spec)
            sys.modules["hygiene"] = hygiene
            spec.loader.exec_module(hygiene)

            SESS_DIR = Path(os.path.realpath(r"{sess_fail_dir}"))
            ROOT_LOCKED = Path(os.path.realpath(r"{fail_dir}"))
            SESS_RES = hygiene.build_owned_temp_resource(
                owner_token="sess-hook-fail",
                kind="owned_tree",
                allowed_temp_root=ROOT_LOCKED,
                dir_path=SESS_DIR,
                scope="session",
            )

            @pytest.fixture(scope="session")
            def exploding_sess_fixture():
                yield SESS_DIR
                raise RuntimeError("session fixture teardown boom")

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_makereport(item, call):
                outcome = yield
                hygiene.record_test_report(item, outcome.get_result())

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_sessionfinish(session, exitstatus):
                try:
                    outcome = yield
                    outcome.get_result()
                except BaseException:
                    hygiene.mark_internal_error(session)
                    raise
                finally:
                    hygiene.register_session_temp_resource(session, SESS_RES)
                    hygiene.finalize_session_resources(session, exitstatus)
            """
        ),
        encoding="utf-8",
    )
    (fail_dir / "test_cases.py").write_text(
        "def test_uses_exploding_sess(exploding_sess_fixture):\n    assert exploding_sess_fixture.exists()\n",
        encoding="utf-8",
    )
    res_fail = _run_pytest_subprocess(fail_dir)
    assert res_fail.returncode != 0
    assert (sess_fail_dir / "evidence.txt").exists()


def test_f18d_complete_outcome_policy_all_scopes_and_monotonic_preservation(tmp_path: Path):
    """Kiểm chứng F-18d: preserve_on_xfail / preserve_on_skip thật sự có hiệu lực, infra skip giữ evidence, package/module monotonic."""
    pol_dir = tmp_path / "outcome_policy"
    pol_dir.mkdir()
    pkg_dir = pol_dir / "ns_pkg"
    pkg_dir.mkdir()
    res_root = Path(os.path.realpath(str(pol_dir / "resources")))
    res_root.mkdir()
    record_file = pol_dir / "records.json"

    (pol_dir / "conftest.py").write_text(
        textwrap.dedent(
            f"""
            import importlib.util, json, sys, uuid
            from pathlib import Path
            import pytest

            spec = importlib.util.spec_from_file_location("hygiene", r"{HYGIENE_MODULE}")
            hygiene = importlib.util.module_from_spec(spec)
            sys.modules["hygiene"] = hygiene
            spec.loader.exec_module(hygiene)

            RES_ROOT = Path(r"{res_root}")
            REC_FILE = Path(r"{record_file}")

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_makereport(item, call):
                outcome = yield
                hygiene.record_test_report(item, outcome.get_result())

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_protocol(item, nextitem):
                yield
                hygiene.finalize_item_resources(item)

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_sessionfinish(session, exitstatus):
                try:
                    outcome = yield
                    outcome.get_result()
                finally:
                    hygiene.finalize_session_resources(session, exitstatus)
                    prev = json.loads(REC_FILE.read_text(encoding="utf-8")) if REC_FILE.exists() else {{}}
                    results = getattr(session, "_axo_cleanup_results", [])
                    prev["session_results"] = [r.status + ":" + r.reason for r in results]
                    REC_FILE.write_text(json.dumps(prev), encoding="utf-8")

            def _make_dir_res(request, name, *, scope="function", preserve_on_skip=False, preserve_on_xfail=True):
                d = RES_ROOT / name
                d.mkdir(parents=True, exist_ok=True)
                (d / "evidence.log").write_text(name, encoding="utf-8")
                hygiene.register_item_temp_resource(
                    request,
                    hygiene.build_owned_temp_resource(
                        owner_token=uuid.uuid4().hex,
                        kind="owned_tree",
                        allowed_temp_root=RES_ROOT,
                        dir_path=d,
                        scope=scope,
                        preserve_on_skip=preserve_on_skip,
                        preserve_on_xfail=preserve_on_xfail,
                    ),
                )
                return d

            @pytest.fixture()
            def res_xfail_clean(request):
                return _make_dir_res(request, "xfail_clean", preserve_on_xfail=False)

            @pytest.fixture()
            def res_xfail_keep(request):
                return _make_dir_res(request, "xfail_keep", preserve_on_xfail=True)

            @pytest.fixture()
            def res_skip_preserve(request):
                return _make_dir_res(request, "skip_preserve", preserve_on_skip=True)

            @pytest.fixture()
            def res_skip_clean(request):
                return _make_dir_res(request, "skip_clean", preserve_on_skip=False)

            @pytest.fixture()
            def res_infra_skip_fn(request):
                d = _make_dir_res(request, "infra_skip_fn", preserve_on_skip=False)
                hygiene.mark_infrastructure_skip(request, "simulated infra skip")
                pytest.skip("infra down")

            @pytest.fixture(scope="module")
            def res_infra_skip_mod(request):
                d = _make_dir_res(request, "infra_skip_mod", scope="module", preserve_on_skip=False)
                hygiene.mark_infrastructure_skip(request, "module infra skip")
                pytest.skip("mod infra down")

            @pytest.fixture(scope="package")
            def res_pkg_fail(request):
                return _make_dir_res(request, "pkg_monotonic", scope="package")
            """
        ),
        encoding="utf-8",
    )
    (pkg_dir / "test_policy_cases.py").write_text(
        textwrap.dedent(
            """
            import pytest

            @pytest.mark.xfail(reason="expected fail with preserve_on_xfail=False")
            def test_xfail_removed_when_flag_false(res_xfail_clean):
                assert False

            @pytest.mark.xfail(reason="expected fail with preserve_on_xfail=True")
            def test_xfail_preserved_when_flag_true(res_xfail_keep):
                assert False

            def test_clean_skip_preserved_when_flag_true(res_skip_preserve):
                pytest.skip("clean skip with preserve_on_skip=True")

            def test_clean_skip_removed_when_flag_false(res_skip_clean):
                pytest.skip("clean skip with preserve_on_skip=False")

            def test_infra_skip_fn_always_preserved(res_infra_skip_fn):
                assert True

            def test_infra_skip_mod_always_preserved(res_infra_skip_mod):
                assert True

            def test_pkg_first_fails(res_pkg_fail):
                assert False

            def test_pkg_second_passes(res_pkg_fail):
                assert True
            """
        ),
        encoding="utf-8",
    )

    # Chạy 1: chỉ các test outcome rc == 0 (xfail False/True, skip True/False, infra fn, infra mod)
    r1 = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-o", "addopts=",
            "--confcutdir", str(pol_dir), "--rootdir", str(pol_dir),
            str(pkg_dir / "test_policy_cases.py"),
            "-k", "not test_pkg_",
        ],
        cwd=str(pol_dir), capture_output=True, text=True,
    )
    assert r1.returncode == 0, r1.stdout + r1.stderr
    assert not (res_root / "xfail_clean").exists()          # preserve_on_xfail=False => dọn sạch
    assert (res_root / "xfail_keep" / "evidence.log").exists()  # preserve_on_xfail=True => giữ lại
    assert (res_root / "skip_preserve" / "evidence.log").exists()  # preserve_on_skip=True => giữ lại
    assert not (res_root / "skip_clean").exists()           # clean skip preserve_on_skip=False => dọn sạch
    assert (res_root / "infra_skip_fn" / "evidence.log").exists()   # infra skip => luôn giữ!
    assert (res_root / "infra_skip_mod" / "evidence.log").exists()  # module infra skip dù rc==0 => luôn giữ!

    # Chạy 2: package scope trong namespace package (không có __init__.py): test đầu fail, test sau pass => giữ!
    r2 = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-o", "addopts=",
            "--confcutdir", str(pol_dir), "--rootdir", str(pol_dir),
            str(pkg_dir / "test_policy_cases.py"),
            "-k", "test_pkg_",
        ],
        cwd=str(pol_dir), capture_output=True, text=True,
    )
    assert r2.returncode == 1
    assert (res_root / "pkg_monotonic" / "evidence.log").exists()


def test_f18d_pg16_failure_timeout_stop_and_clean_pass_lifecycle(tmp_path: Path):
    """Kiểm chứng PG16 cô lập trên test_postgres_integration.py thật: pass dọn sạch, fail/startup/timeout/stop giữ log."""
    from tests import test_postgres_integration as pg_real_mod

    bin_dir = pg_real_mod._local_pg_bin_dir()
    if bin_dir is None:
        pytest.skip("Không có local PostgreSQL 16 binaries để kiểm chứng vòng đời.")

    pg_mod_path = BACKEND_DIR / "tests" / "test_postgres_integration.py"
    pg_temp_base = tmp_path / "pg_isolated_temp"
    pg_temp_base.mkdir()

    def _run_pg_scenario(name: str, extra_conftest: str, test_body: str):
        sdir = tmp_path / f"pg_scen_{name}"
        sdir.mkdir()
        scen_temp = pg_temp_base / name
        scen_temp.mkdir()
        log_file = sdir / "captured_root.txt"
        conftest_src = textwrap.dedent(
            f"""
            import importlib.util, os, sys, tempfile
            from pathlib import Path
            import pytest

            sys.path.insert(0, r"{BACKEND_DIR}")
            from tests import _temp_resource_hygiene as hygiene
            from tests import test_postgres_integration as pg_real

            SCEN_TEMP = Path(os.path.realpath(r"{scen_temp}"))
            tempfile.tempdir = str(SCEN_TEMP)
            os.environ["TMP"] = str(SCEN_TEMP)
            os.environ["TEMP"] = str(SCEN_TEMP)

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_makereport(item, call):
                outcome = yield
                hygiene.record_test_report(item, outcome.get_result())

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_protocol(item, nextitem):
                yield
                hygiene.finalize_item_resources(item)

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_sessionfinish(session, exitstatus):
                try:
                    outcome = yield
                    outcome.get_result()
                except BaseException:
                    hygiene.mark_internal_error(session)
                    raise
                finally:
                    hygiene.finalize_session_resources(session, exitstatus)
                    Path(r"{log_file}").write_text("\\n".join(str(p) for p in SCEN_TEMP.iterdir()), encoding="utf-8")

            pg_real._docker_ok = lambda: False
            pg_container = pg_real.pg_container
            """
        ) + "\n" + textwrap.dedent(extra_conftest)
        (sdir / "conftest.py").write_text(conftest_src, encoding="utf-8")
        (sdir / "test_cases.py").write_text(textwrap.dedent(test_body), encoding="utf-8")
        res = subprocess.run(
            [
                sys.executable, "-m", "pytest", "-o", "addopts=",
                "--confcutdir", str(sdir), "--rootdir", str(sdir),
                str(sdir / "test_cases.py"),
            ],
            cwd=str(sdir),
            capture_output=True,
            text=True,
        )
        leftovers = [Path(x) for x in log_file.read_text(encoding="utf-8").splitlines() if x.strip()] if log_file.exists() else []
        return res, leftovers

    # 1. Startup sạch + test PASS + stop -w -> thư mục algosim-pg16-* được dọn sạch hoàn toàn.
    r_pass, left_pass = _run_pg_scenario(
        "clean_pass",
        "",
        "def test_ok(pg_container):\n    assert pg_container['mode'] == 'local_pg_ctl'\n",
    )
    assert r_pass.returncode == 0, r_pass.stdout + r_pass.stderr
    assert left_pass == [], f"Phiên PG PASS sạch vẫn sót thư mục tạm: {left_pass}"

    # 1b. Startup sạch + test FAIL -> dừng PG sạch nhưng GIỮ postgres.log & pgdata để điều tra.
    r_tfail, left_tf = _run_pg_scenario(
        "test_fail",
        "",
        "def test_boom(pg_container):\n    assert False, 'pg test boom'\n",
    )
    assert r_tfail.returncode == 1
    assert len(left_tf) == 1 and (left_tf[0] / "postgres.log").exists() and (left_tf[0] / "pg_ctl_stop.out").exists()

    # 2. Startup failure (giả lập pg_ctl start trả mã lỗi sau khi initdb) -> pytest.skip (rc=0) & GIỮ pg_ctl_start.out!
    r_start_fail, left_sf = _run_pg_scenario(
        "start_fail",
        """
        orig_rpc = pg_real._run_pg_ctl
        def fake_rpc(cmd, out_path):
            if "start" in cmd:
                Path(out_path).write_text("simulated pg_ctl start failure\\n", encoding="utf-8")
                return 1, "simulated pg_ctl start failure"
            return orig_rpc(cmd, out_path)
        pg_real._run_pg_ctl = fake_rpc
        """,
        "def test_start_fail(pg_container):\n    assert True\n",
    )
    assert r_start_fail.returncode == 0, r_start_fail.stdout + r_start_fail.stderr
    assert len(left_sf) == 1 and (left_sf[0] / "pg_ctl_start.out").exists()

    # 3. Readiness timeout (_pg_ready trả False) -> dừng PG đồng bộ và GIỮ postgres.log!
    r_ready_to, left_rt = _run_pg_scenario(
        "readiness_timeout",
        """
        pg_real._pg_ready = lambda *a, **kw: False
        """,
        "def test_ready_timeout(pg_container):\n    assert True\n",
    )
    assert r_ready_to.returncode == 0, r_ready_to.stdout + r_ready_to.stderr
    assert len(left_rt) == 1 and (left_rt[0] / "postgres.log").exists()

    # 4. Stop failure (dừng PG thật trước cho sạch tiến trình rồi mới trả rc=1 giả lập lỗi stop) -> GIỮ pg_ctl_stop.out & postgres.log!
    r_stop_fail, left_stf = _run_pg_scenario(
        "stop_fail",
        """
        orig_rpc = pg_real._run_pg_ctl
        def fake_stop_fail(cmd, out_path):
            rc, txt = orig_rpc(cmd, out_path)
            if "stop" in cmd:
                return 1, txt + "\\nsimulated stop nonzero"
            return rc, txt
        pg_real._run_pg_ctl = fake_stop_fail
        """,
        "def test_stop_fail(pg_container):\n    assert True\n",
    )
    assert r_stop_fail.returncode == 0, r_stop_fail.stdout + r_stop_fail.stderr
    assert len(left_stf) == 1 and (left_stf[0] / "pg_ctl_stop.out").exists() and (left_stf[0] / "postgres.log").exists()


def test_conftest_session_sqlite_engine_disposed_and_removed_even_after_env_mutation(tmp_path: Path):
    """Kiểm chứng Defect #1: backend/conftest.py nhận diện engine SQLite URL-encoded và dọn DB sau pass kể cả khi DATABASE_URL bị đổi."""
    import importlib.util
    from types import SimpleNamespace

    conftest_spec = importlib.util.spec_from_file_location("root_conftest_unit", BACKEND_DIR / "conftest.py")
    conftest_mod = importlib.util.module_from_spec(conftest_spec)
    old_db_env = os.environ.get("DATABASE_URL")
    try:
        # Không đè env thật đang chạy; kiểm hàm thuần _engine_targets_path.
        conftest_spec.loader.exec_module(conftest_mod)
    finally:
        if old_db_env is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = old_db_env

    sample_db = tmp_path / "sample-session.db"
    encoded_url = f"sqlite:///{str(sample_db).replace(':', '%3A').replace(chr(92), '%5C')}"
    assert conftest_mod._engine_targets_path(
        SimpleNamespace(url=SimpleNamespace(drivername="sqlite+pysqlite", database=str(sample_db))),
        sample_db,
    )
    assert not conftest_mod._engine_targets_path(
        SimpleNamespace(url=SimpleNamespace(drivername="sqlite", database=":memory:")),
        sample_db,
    )
    assert not conftest_mod._engine_targets_path(
        SimpleNamespace(url=SimpleNamespace(drivername="postgresql+psycopg2", database=sample_db.name)),
        sample_db,
    )
    assert "%3A" in encoded_url or sys.platform != "win32"

    # Chạy tiến trình pytest THẬT trên backend thật có engine SQLAlchemy mở + đột biến DATABASE_URL giữa chừng.
    plug_dir = tmp_path / "plug_obs"
    plug_dir.mkdir()
    obs_json = tmp_path / "obs_conftest.json"
    (plug_dir / "obs_conftest_plug.py").write_text(
        textwrap.dedent(
            f"""
            import json, os, sys
            from pathlib import Path
            import pytest

            OBS = Path(r"{obs_json}")

            @pytest.hookimpl(tryfirst=True)
            def pytest_sessionstart(session):
                session.config._obs_sess = session

            @pytest.hookimpl(hookwrapper=True)
            def pytest_runtest_teardown(item, nextitem):
                yield
                cf = sys.modules.get("conftest")
                p = getattr(cf, "_SESSION_SQLITE_PATH", None)
                item.session.config._existed_before = bool(p is not None and p.exists())
                os.environ["DATABASE_URL"] = "sqlite:///C:/mutated_post_import.db"

            @pytest.hookimpl(trylast=True)
            def pytest_unconfigure(config):
                sess = getattr(config, "_obs_sess", None)
                cf = sys.modules.get("conftest")
                p = getattr(cf, "_SESSION_SQLITE_PATH", None)
                res = getattr(sess, "_axo_cleanup_results", []) if sess is not None else []
                payload = {{
                    "db_path": str(p) if p is not None else None,
                    "existed_before": getattr(config, "_existed_before", False),
                    "exists_after": p.exists() if p is not None else None,
                    "statuses": [r.status + ":" + r.reason for r in res],
                }}
                OBS.write_text(json.dumps(payload), encoding="utf-8")
            """
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env.pop("DATABASE_URL", None)
    env["PYTHONPATH"] = str(plug_dir) + os.pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q",
            "-p", "obs_conftest_plug",
            "tests/test_auth_api.py", "-k", "test_khach_chua_dang_nhap_van_goi_duoc_me",
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    obs = json.loads(obs_json.read_text(encoding="utf-8"))
    assert obs["db_path"], obs
    assert obs["existed_before"] is True, f"Test không tạo SESSION_SQLITE_PATH như kỳ vọng: {obs}"
    assert obs["exists_after"] is False, f"SESSION_SQLITE_PATH vẫn sót sau pass: {obs}"
    assert not Path(obs["db_path"]).exists()
    assert any(s.startswith("removed:") for s in obs["statuses"]), obs


def test_adversarial_xfail_bare_package_scopes_and_chain_infra_skip(tmp_path: Path):
    """Kiểm chứng Defects #2 (bare xfail), #3 (namespace/regular/nested package + class standalone), #4 (chain infra skip)."""
    suite = tmp_path / "adv_suite"
    res_root = Path(os.path.realpath(str(tmp_path / "adv_resources")))
    suite.mkdir()
    res_root.mkdir()
    (suite / "conftest.py").write_text(
        textwrap.dedent(
            f"""
            import sys, uuid
            from pathlib import Path
            import pytest

            sys.path.insert(0, r"{BACKEND_DIR}")
            from tests import _temp_resource_hygiene as hygiene

            RES_ROOT = Path(r"{res_root}")

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_makereport(item, call):
                outcome = yield
                hygiene.record_test_report(item, outcome.get_result())

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_runtest_protocol(item, nextitem):
                yield
                hygiene.finalize_item_resources(item)

            @pytest.hookimpl(hookwrapper=True, tryfirst=True)
            def pytest_sessionfinish(session, exitstatus):
                try:
                    outcome = yield
                    outcome.get_result()
                finally:
                    hygiene.finalize_session_resources(session, exitstatus)

            def _mk_res(request, name, *, scope="function", preserve_on_skip=False, preserve_on_xfail=True):
                d = RES_ROOT / name
                d.mkdir(parents=True, exist_ok=True)
                (d / "evidence.log").write_text(name, encoding="utf-8")
                hygiene.register_item_temp_resource(
                    request,
                    hygiene.build_owned_temp_resource(
                        owner_token=uuid.uuid4().hex,
                        kind="owned_tree",
                        allowed_temp_root=RES_ROOT,
                        dir_path=d,
                        scope=scope,
                        preserve_on_skip=preserve_on_skip,
                        preserve_on_xfail=preserve_on_xfail,
                    ),
                )
                return d

            @pytest.fixture()
            def fn_bare_xfail_keep(request):
                return _mk_res(request, "bare_xfail_keep", preserve_on_xfail=True)

            @pytest.fixture()
            def fn_bare_xpass_keep(request):
                return _mk_res(request, "bare_xpass_keep", preserve_on_xfail=True)

            @pytest.fixture()
            def fn_bare_xfail_clean(request):
                return _mk_res(request, "bare_xfail_clean", preserve_on_xfail=False)

            @pytest.fixture()
            def fn_dyn_xfail_keep(request):
                return _mk_res(request, "dyn_xfail_keep", preserve_on_xfail=True)

            @pytest.fixture()
            def fn_clean_skip_with_mod_infra(request):
                return _mk_res(request, "fn_plus_mod_infra", preserve_on_skip=False)

            @pytest.fixture(scope="module")
            def mod_infra_skip(request):
                d = _mk_res(request, "mod_infra_skip", scope="module", preserve_on_skip=False)
                hygiene.mark_infrastructure_skip(request, "simulated module infra down")
                pytest.skip("mod infra down")

            @pytest.fixture(scope="package")
            def ns_pkg_res(request):
                return _mk_res(request, "ns_pkg_clean", scope="package")

            @pytest.fixture(scope="class")
            def cls_standalone_res(request):
                return _mk_res(request, "cls_standalone_clean", scope="class")
            """
        ),
        encoding="utf-8",
    )

    # 1) Bare @pytest.mark.xfail, bare @pytest.mark.xfail xpass, pytest.xfail(), namespace pkg clean pass, class standalone
    ns_dir = suite / "ns_pkg"
    ns_dir.mkdir()
    (ns_dir / "test_ns_cases.py").write_text(
        textwrap.dedent(
            """
            import pytest

            @pytest.mark.xfail
            def test_bare_xfail_preserve(fn_bare_xfail_keep):
                assert False

            @pytest.mark.xfail
            def test_bare_xpass_preserve(fn_bare_xpass_keep):
                assert True

            @pytest.mark.xfail
            def test_bare_xfail_removed(fn_bare_xfail_clean):
                assert False

            def test_dyn_xfail_preserve(fn_dyn_xfail_keep):
                pytest.xfail()

            def test_ns_pkg_and_cls_standalone_clean_pass(ns_pkg_res, cls_standalone_res):
                assert ns_pkg_res.exists() and cls_standalone_res.exists()
            """
        ),
        encoding="utf-8",
    )

    # Chạy 1a: chỉ test namespace package + class standalone (clean PASS không dính xfail cùng phiên) -> phải DỌN SẠCH!
    r1a = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-o", "addopts=",
            "--confcutdir", str(suite), "--rootdir", str(suite),
            str(ns_dir / "test_ns_cases.py"), "-k", "test_ns_pkg_and_cls_standalone_clean_pass",
        ],
        cwd=str(suite), capture_output=True, text=True,
    )
    assert r1a.returncode == 0, r1a.stdout + r1a.stderr
    assert not (res_root / "ns_pkg_clean").exists()
    assert not (res_root / "cls_standalone_clean").exists()

    # Chạy 1b: toàn bộ test bare xfail / xpass / pytest.xfail()
    r1b = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-o", "addopts=",
            "--confcutdir", str(suite), "--rootdir", str(suite),
            str(ns_dir / "test_ns_cases.py"), "-k", "xfail or xpass",
        ],
        cwd=str(suite), capture_output=True, text=True,
    )
    assert r1b.returncode == 0, r1b.stdout + r1b.stderr
    assert (res_root / "bare_xfail_keep" / "evidence.log").exists()
    assert (res_root / "bare_xpass_keep" / "evidence.log").exists()
    assert (res_root / "dyn_xfail_keep" / "evidence.log").exists()
    assert not (res_root / "bare_xfail_clean").exists()

    # 2) Regular package (__init__.py) + nested non-pkg subdir + unrelated xfail sibling (Defect #3)
    reg_pkg = suite / "reg_pkg"
    reg_sub = reg_pkg / "nested_no_init"
    other_dir = suite / "other_unrelated"
    reg_sub.mkdir(parents=True)
    other_dir.mkdir()
    (reg_pkg / "__init__.py").write_text("", encoding="utf-8")
    (reg_pkg / "conftest.py").write_text(
        textwrap.dedent(
            f"""
            import uuid
            import pytest
            from pathlib import Path
            from tests import _temp_resource_hygiene as hygiene

            RES_ROOT = Path(r"{res_root}")

            @pytest.fixture(scope="package")
            def reg_pkg_res(request):
                d = RES_ROOT / "reg_pkg_shared"
                d.mkdir(parents=True, exist_ok=True)
                (d / "evidence.log").write_text("reg_pkg", encoding="utf-8")
                hygiene.register_item_temp_resource(
                    request,
                    hygiene.build_owned_temp_resource(
                        owner_token=uuid.uuid4().hex,
                        kind="owned_tree",
                        allowed_temp_root=RES_ROOT,
                        dir_path=d,
                        scope="package",
                    ),
                )
                return d
            """
        ),
        encoding="utf-8",
    )
    (reg_pkg / "test_reg_top.py").write_text("def test_reg_top_pass(reg_pkg_res):\n    assert True\n", encoding="utf-8")
    (reg_sub / "test_reg_sub.py").write_text(
        textwrap.dedent(
            """
            import os, pytest
            from tests import _temp_resource_hygiene as hygiene

            def test_reg_sub_switch(reg_pkg_res, request):
                mode = os.environ.get("REG_SUB_MODE", "pass")
                if mode == "xfail":
                    pytest.xfail()
                if mode == "infra":
                    hygiene.mark_infrastructure_skip(request, "subdir infra skip")
                    pytest.skip("subdir infra skip")
                assert True
            """
        ),
        encoding="utf-8",
    )
    (other_dir / "test_other.py").write_text(
        "import pytest\n\n@pytest.mark.xfail\ndef test_other_bare_xfail():\n    assert False\n",
        encoding="utf-8",
    )

    # 2a: reg_pkg passes cleanly EVEN WHILE other_unrelated has bare xfail -> reg_pkg_shared REMOVED!
    r2a = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-o", "addopts=",
            "--confcutdir", str(suite), "--rootdir", str(suite),
            str(reg_pkg), str(other_dir),
        ],
        cwd=str(suite), capture_output=True, text=True,
    )
    assert r2a.returncode == 0, r2a.stdout + r2a.stderr
    assert not (res_root / "reg_pkg_shared").exists()

    # 2b: reg_pkg/nested_no_init hits infra skip or bare xfail -> reg_pkg_shared PRESERVED monotonically!
    for mode in ("xfail", "infra"):
        env_m = os.environ.copy()
        env_m["REG_SUB_MODE"] = mode
        r2b = subprocess.run(
            [
                sys.executable, "-m", "pytest", "-o", "addopts=",
                "--confcutdir", str(suite), "--rootdir", str(suite),
                str(reg_pkg),
            ],
            cwd=str(suite), env=env_m, capture_output=True, text=True,
        )
        assert r2b.returncode == 0, f"mode={mode}: {r2b.stdout}\n{r2b.stderr}"
        assert (res_root / "reg_pkg_shared" / "evidence.log").exists(), f"mode={mode} lost reg_pkg_shared"
        shutil.rmtree(res_root / "reg_pkg_shared")

    # 3) Co-running function-scoped resource (preserve_on_skip=False) + higher-scoped mod_infra_skip (Defect #4)
    combo_dir = suite / "combo_infra"
    combo_dir.mkdir()
    (combo_dir / "test_combo.py").write_text(
        textwrap.dedent(
            """
            def test_fn_preserved_on_module_infra_skip(fn_clean_skip_with_mod_infra, request):
                request.getfixturevalue("mod_infra_skip")
            """
        ),
        encoding="utf-8",
    )
    r3 = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-o", "addopts=",
            "--confcutdir", str(suite), "--rootdir", str(suite),
            str(combo_dir / "test_combo.py"),
        ],
        cwd=str(suite), capture_output=True, text=True,
    )
    assert r3.returncode == 0, r3.stdout + r3.stderr
    assert (res_root / "fn_plus_mod_infra" / "evidence.log").exists()
    assert (res_root / "mod_infra_skip" / "evidence.log").exists()


def test_f08_and_volume_mount_hardening(tmp_path: Path):
    """Kiểm chứng LOW hardening: drive-relative C:foo bị từ chối và volume-mount target không match subdir."""
    from tests._temp_resource_hygiene import _has_unsafe_path_syntax, _is_volume_mount_target

    root = tmp_path / "safe_root"
    root.mkdir()
    if sys.platform == "win32":
        assert _has_unsafe_path_syntax(Path("C:relative.txt")) is True
    assert is_within_root(Path("C:relative.txt"), root) is False
    assert _is_volume_mount_target(r"\??\Volume{11111111-2222-3333-4444-555555555555}" + "\\") is True
    assert _is_volume_mount_target(r"\\?\Volume{11111111-2222-3333-4444-555555555555}") is True
    assert _is_volume_mount_target(r"\??\Volume{11111111-2222-3333-4444-555555555555}\subdir") is False

