# -*- coding: utf-8 -*-
"""Tiện ích vệ sinh tài nguyên tạm an toàn liên kết hệ thống tệp & theo dõi kết quả pytest."""

from __future__ import annotations

import os
import re
import stat
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

try:
    import pytest
except ImportError:  # Cho phép kiểm thử helper thuần stdlib trên Linux không cài pytest.
    pytest = None  # type: ignore[assignment]

_FILE_ATTRIBUTE_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
_FILE_ATTRIBUTE_DIRECTORY = getattr(stat, "FILE_ATTRIBUTE_DIRECTORY", 0x0010)
_IO_REPARSE_TAG_SYMLINK = getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)
_IO_REPARSE_TAG_MOUNT_POINT = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)

_SQLITE_SIDECAR_SUFFIXES = ("", "-wal", "-shm", "-journal")
_PROCESS_INSTANCE_TOKEN = uuid.uuid4().hex
_INTERNAL_ERROR_FLAG = False

FsObjectKind = Literal[
    "missing",
    "regular_file",
    "regular_dir",
    "file_symlink",
    "dir_symlink",
    "ntfs_junction",
    "mount_point",
    "unknown_reparse_point",
    "unknown",
]

CleanupStatus = Literal[
    "removed",
    "already_absent",
    "preserved",
    "partially_removed",
    "blocked",
    "failed",
]

_LINK_KINDS: frozenset[str] = frozenset(
    {"file_symlink", "dir_symlink", "ntfs_junction", "mount_point", "unknown_reparse_point"}
)
_REMOVABLE_LINK_KINDS: frozenset[str] = frozenset(
    {"file_symlink", "dir_symlink", "ntfs_junction"}
)
_SUPPORTS_DIR_FD = (
    sys.platform != "win32"
    and os.unlink in os.supports_dir_fd
    and os.rmdir in os.supports_dir_fd
    and os.lstat in os.supports_dir_fd
    and hasattr(os, "O_RDONLY")
    and hasattr(os, "O_DIRECTORY")
    and hasattr(os, "O_NOFOLLOW")
)


@dataclass(frozen=True)
class CleanupResult:
    """Trạng thái chi tiết sau một thao tác dọn tài nguyên có kiểm soát."""

    status: CleanupStatus
    reason: str
    removed_paths: tuple[str, ...] = ()
    remaining_paths: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return self.status in ("removed", "already_absent")


def _safe_readlink(path: Path) -> str | None:
    try:
        return os.readlink(path)
    except OSError:
        return None


def _is_volume_mount_target(target: str) -> bool:
    norm = target.strip().lstrip("\\/?").lower()
    return bool(re.fullmatch(r"volume\{[^\\}]+\}[\\/]*", norm))


def classify_fs_object(path: Path) -> tuple[FsObjectKind, os.stat_result | None]:
    """Phân loại chính xác đối tượng hệ thống tệp qua ``lstat`` (fail-closed, không theo link)."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return "missing", None
    except OSError:
        return "unknown", None

    if sys.platform == "win32":
        attrs = getattr(st, "st_file_attributes", 0)
        reparse_tag = getattr(st, "st_reparse_tag", 0)
        is_reparse = bool(attrs & _FILE_ATTRIBUTE_REPARSE_POINT)
        is_symlink = stat.S_ISLNK(st.st_mode) or (
            is_reparse and reparse_tag == _IO_REPARSE_TAG_SYMLINK
        )
        if is_symlink:
            is_dir = stat.S_ISDIR(st.st_mode) or bool(attrs & _FILE_ATTRIBUTE_DIRECTORY)
            return ("dir_symlink" if is_dir else "file_symlink"), st
        if is_reparse and reparse_tag == _IO_REPARSE_TAG_MOUNT_POINT:
            target = _safe_readlink(path)
            if target is None:
                return "unknown_reparse_point", st
            if _is_volume_mount_target(target):
                return "mount_point", st
            return "ntfs_junction", st
        if is_reparse:
            return "unknown_reparse_point", st
        if stat.S_ISREG(st.st_mode):
            return "regular_file", st
        if stat.S_ISDIR(st.st_mode):
            return "regular_dir", st
        return "unknown", st

    # POSIX
    if stat.S_ISLNK(st.st_mode):
        try:
            tgt_st = os.stat(path)
            return ("dir_symlink" if stat.S_ISDIR(tgt_st.st_mode) else "file_symlink"), st
        except OSError:
            return "file_symlink", st
    if stat.S_ISDIR(st.st_mode):
        try:
            if os.path.ismount(path):
                return "mount_point", st
        except OSError:
            return "unknown", st
        return "regular_dir", st
    if stat.S_ISREG(st.st_mode):
        return "regular_file", st
    return "unknown", st


def is_reparse_or_symlink(path: Path, *, fail_closed_on_error: bool = False) -> bool:
    """Trả True nếu ``path`` là symlink, NTFS junction, mount point hoặc reparse point."""
    kind, _ = classify_fs_object(path)
    if kind in _LINK_KINDS:
        return True
    if kind == "unknown":
        return fail_closed_on_error
    return False


def capture_fs_identity(path: Path) -> tuple[int, int] | None:
    """Khóa định danh inode/device thực qua ``lstat`` (trả None nếu thiếu hoặc không có st_ino)."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    if not st.st_ino:
        return None
    return (int(st.st_dev), int(st.st_ino))


def _norm_case_abs(path: Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _has_unsafe_path_syntax(path: Path) -> bool:
    raw = str(path)
    if not raw or "\x00" in raw:
        return True
    parts = path.parts
    if not parts:
        return True
    if path.drive and not path.root:
        return True
    if ".." in parts or "." in parts:
        return True
    # Từ chối Windows Alternate Data Streams (`file.txt:stream`) sau phần drive/anchor.
    start_idx = 1 if (path.drive or path.root) else 0
    for seg in parts[start_idx:]:
        if not seg or seg in (".", "..") or ":" in seg:
            return True
    return False


def _validate_root_chain(allowed_root: Path) -> tuple[Path, Path, os.stat_result] | None:
    """Xác minh từ anchor xuống ``allowed_root`` mọi phân đoạn đều là thư mục thật, không có alias/link."""
    if _has_unsafe_path_syntax(allowed_root):
        return None
    root_abs = Path(os.path.abspath(str(allowed_root)))
    parts = root_abs.parts
    if not parts:
        return None
    cur = Path(parts[0])
    anchor_kind, anchor_st = classify_fs_object(cur)
    if anchor_kind not in ("regular_dir", "mount_point") or anchor_st is None:
        return None
    last_st = anchor_st
    for seg in parts[1:]:
        cur = cur / seg
        seg_kind, seg_st = classify_fs_object(cur)
        if seg_kind not in ("regular_dir", "mount_point") or seg_st is None:
            return None
        last_st = seg_st
    try:
        root_real = Path(os.path.realpath(root_abs))
    except OSError:
        return None
    if _norm_case_abs(root_real) != _norm_case_abs(root_abs):
        return None
    return root_abs, root_real, last_st


def _has_link_ancestor(path: Path, allowed_root: Path) -> bool:
    """Kiểm tra chặt cả đường dẫn từ vựng lẫn canonical giữa ``allowed_root`` và ``path``."""
    if _has_unsafe_path_syntax(path):
        return True
    validated = _validate_root_chain(allowed_root)
    if validated is None:
        return True
    root_abs, root_real, _ = validated

    path_abs = Path(os.path.abspath(str(path)))
    root_parts_norm = tuple(os.path.normcase(p) for p in root_abs.parts)
    path_parts_norm = tuple(os.path.normcase(p) for p in path_abs.parts)

    if len(path_parts_norm) <= len(root_parts_norm):
        return True
    if path_parts_norm[: len(root_parts_norm)] != root_parts_norm:
        return True

    rel_ancestors = path_abs.parts[len(root_abs.parts) : -1]
    cur = root_abs
    for seg in rel_ancestors:
        cur = cur / seg
        kind, _ = classify_fs_object(cur)
        if kind != "regular_dir":
            return True

    try:
        parent_real = Path(os.path.realpath(path_abs.parent))
    except OSError:
        return True
    expected_parent_real = root_real.joinpath(*rel_ancestors) if rel_ancestors else root_real
    if os.path.normcase(str(parent_real)) != os.path.normcase(str(expected_parent_real)):
        return True
    return False


def is_within_root(path: Path, allowed_root: Path, *, allow_leaf_link: bool = False) -> bool:
    """Kiểm tra ``path`` nằm nghiêm ngặt trong ``allowed_root`` theo cả lexical, canonical và lstat từng bước."""
    if _has_link_ancestor(path, allowed_root):
        return False
    path_abs = Path(os.path.abspath(str(path)))
    kind, _ = classify_fs_object(path_abs)
    if allow_leaf_link:
        return kind in _REMOVABLE_LINK_KINDS
    return kind in ("regular_file", "regular_dir", "missing")


def inspect_tree_links_strict(
    root: Path,
) -> tuple[list[tuple[Path, str | None]], list[tuple[Path, str]]]:
    """Quét cây thư mục fail-closed: trả ``(links_or_mountpoints, inspection_errors)``."""
    links: list[tuple[Path, str | None]] = []
    errors: list[tuple[Path, str]] = []

    root_kind, root_st = classify_fs_object(root)
    if root_kind in _LINK_KINDS:
        links.append((root, _safe_readlink(root)))
        return links, errors
    if root_kind == "missing":
        return links, errors
    if root_kind != "regular_dir" or root_st is None:
        errors.append((root, f"INVALID_ROOT_KIND:{root_kind}"))
        return links, errors

    visited_inodes: set[tuple[int, int]] = set()
    if root_st.st_ino:
        visited_inodes.add((int(root_st.st_dev), int(root_st.st_ino)))

    stack: list[Path] = [root]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                entries = list(it)
        except OSError as err:
            errors.append((cur, repr(err)))
            continue

        for entry in entries:
            p = Path(entry.path)
            kind, st = classify_fs_object(p)
            if kind in _LINK_KINDS:
                links.append((p, _safe_readlink(p)))
                continue
            if kind == "unknown" or st is None:
                errors.append((p, f"UNCLASSIFIABLE_ENTRY:{kind}"))
                continue
            if kind == "regular_dir":
                if st.st_ino:
                    key = (int(st.st_dev), int(st.st_ino))
                    if key in visited_inodes:
                        links.append((p, None))
                        continue
                    visited_inodes.add(key)
                stack.append(p)
    return links, errors


def inspect_tree_links(root: Path) -> list[tuple[Path, str | None]]:
    """Quét tìm mọi link/reparse hoặc nhánh không đọc được dưới ``root`` (không đi xuyên link)."""
    links, errors = inspect_tree_links_strict(root)
    for err_path, msg in errors:
        links.append((err_path, f"INSPECTION_ERROR:{msg}"))
    return links


def _open_verified_parent_dir_fd(parent_abs: Path) -> int:
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    expected_st = os.lstat(parent_abs)
    dfd = os.open(parent_abs, flags)
    try:
        opened_st = os.fstat(dfd)
        if (opened_st.st_dev, opened_st.st_ino) != (expected_st.st_dev, expected_st.st_ino):
            raise OSError("Parent directory identity changed during open")
    except Exception:
        os.close(dfd)
        raise
    return dfd


def safe_unlink_link_only(link_path: Path, *, allowed_root: Path | None = None) -> bool:
    """Tháo CHỈ symlink thật hoặc NTFS junction; từ chối mount point, reparse point lạ và tệp/thư mục thường."""
    if _has_unsafe_path_syntax(link_path):
        return False
    link_abs = Path(os.path.abspath(str(link_path)))
    if allowed_root is not None and not is_within_root(link_abs, allowed_root, allow_leaf_link=True):
        return False

    kind, _ = classify_fs_object(link_abs)
    if kind not in _REMOVABLE_LINK_KINDS:
        return False

    try:
        if _SUPPORTS_DIR_FD:
            dfd = _open_verified_parent_dir_fd(link_abs.parent)
            try:
                st = os.lstat(link_abs.name, dir_fd=dfd)
                if not stat.S_ISLNK(st.st_mode):
                    return False
                os.unlink(link_abs.name, dir_fd=dfd)
            finally:
                os.close(dfd)
        elif sys.platform == "win32" and kind in ("ntfs_junction", "dir_symlink"):
            # Trên Windows, CẢ NTFS junction lẫn directory symlink đều cần os.rmdir để tháo link không đụng đích.
            os.rmdir(link_abs)
        else:
            os.unlink(link_abs)
    except OSError:
        return False
    return not os.path.lexists(link_abs)


def safe_unlink_file(path: Path, *, allowed_root: Path, refuse_hardlinks: bool = True) -> bool:
    """Xóa tệp thường nằm nghiêm ngặt trong ``allowed_root``; dùng ``dir_fd`` trên POSIX."""
    if not is_within_root(path, allowed_root, allow_leaf_link=False):
        return False
    path_abs = Path(os.path.abspath(str(path)))
    kind, st = classify_fs_object(path_abs)
    if kind != "regular_file" or st is None:
        return False
    if refuse_hardlinks and getattr(st, "st_nlink", 1) > 1:
        return False
    try:
        if _SUPPORTS_DIR_FD:
            dfd = _open_verified_parent_dir_fd(path_abs.parent)
            try:
                cur_st = os.lstat(path_abs.name, dir_fd=dfd)
                if stat.S_ISLNK(cur_st.st_mode) or not stat.S_ISREG(cur_st.st_mode):
                    return False
                if refuse_hardlinks and getattr(cur_st, "st_nlink", 1) > 1:
                    return False
                os.unlink(path_abs.name, dir_fd=dfd)
            finally:
                os.close(dfd)
        else:
            # Windows không hỗ trợ dir_fd+O_NOFOLLOW trong Python stdlib: kiểm lại ngay trước khi unlink.
            re_kind, re_st = classify_fs_object(path_abs)
            if re_kind != "regular_file" or re_st is None:
                return False
            if refuse_hardlinks and getattr(re_st, "st_nlink", 1) > 1:
                return False
            os.unlink(path_abs)
    except OSError:
        return False
    return not os.path.lexists(path_abs)


def safe_remove_empty_dir(path: Path, *, allowed_root: Path) -> bool:
    """Chỉ xóa thư mục thật rỗng nằm nghiêm ngặt trong ``allowed_root``."""
    if not is_within_root(path, allowed_root, allow_leaf_link=False):
        return False
    path_abs = Path(os.path.abspath(str(path)))
    kind, _ = classify_fs_object(path_abs)
    if kind != "regular_dir":
        return False
    try:
        if _SUPPORTS_DIR_FD:
            dfd = _open_verified_parent_dir_fd(path_abs.parent)
            try:
                cur_st = os.lstat(path_abs.name, dir_fd=dfd)
                if stat.S_ISLNK(cur_st.st_mode) or not stat.S_ISDIR(cur_st.st_mode):
                    return False
                os.rmdir(path_abs.name, dir_fd=dfd)
            finally:
                os.close(dfd)
        else:
            re_kind, _ = classify_fs_object(path_abs)
            if re_kind != "regular_dir":
                return False
            os.rmdir(path_abs)
    except OSError:
        return False
    return not os.path.lexists(path_abs)


def safe_remove_owned_tree_detailed(
    root: Path, *, allowed_root: Path, refuse_hardlinks: bool = True
) -> CleanupResult:
    """Xóa cây thư mục thuộc quyền sở hữu (fail-closed trước mọi link, hardlink hoặc lỗi đọc)."""
    if not is_within_root(root, allowed_root, allow_leaf_link=False):
        return CleanupResult("blocked", "boundary_validation_failed", remaining_paths=(str(root),))

    root_abs = Path(os.path.abspath(str(root)))
    root_kind, root_st = classify_fs_object(root_abs)
    if root_kind == "missing":
        return CleanupResult("already_absent", "root_missing")
    if root_kind != "regular_dir" or root_st is None:
        return CleanupResult("blocked", f"unsafe_root_kind:{root_kind}", remaining_paths=(str(root_abs),))

    links, inspect_errors = inspect_tree_links_strict(root_abs)
    if links or inspect_errors:
        err_msgs = tuple(f"link:{p}" for p, _ in links) + tuple(f"err:{p}:{m}" for p, m in inspect_errors)
        return CleanupResult(
            "blocked",
            "links_or_inspection_error_detected",
            remaining_paths=(str(root_abs),),
            errors=err_msgs,
        )

    files: list[Path] = []
    dirs: list[Path] = []
    visited: set[tuple[int, int]] = set()
    if root_st.st_ino:
        visited.add((int(root_st.st_dev), int(root_st.st_ino)))

    stack: list[Path] = [root_abs]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                entries = list(it)
        except OSError as err:
            return CleanupResult(
                "blocked",
                "scandir_failed_during_collection",
                remaining_paths=(str(root_abs),),
                errors=(f"{cur}:{err!r}",),
            )

        for entry in entries:
            p = Path(entry.path)
            kind, st = classify_fs_object(p)
            if kind in _LINK_KINDS or kind == "unknown" or st is None:
                return CleanupResult(
                    "blocked",
                    f"unsafe_entry_during_collection:{kind}",
                    remaining_paths=(str(root_abs),),
                    errors=(str(p),),
                )
            if kind == "regular_dir":
                if st.st_ino:
                    k = (int(st.st_dev), int(st.st_ino))
                    if k in visited:
                        return CleanupResult(
                            "blocked",
                            "directory_cycle_detected",
                            remaining_paths=(str(root_abs),),
                            errors=(str(p),),
                        )
                    visited.add(k)
                dirs.append(p)
                stack.append(p)
            elif kind == "regular_file":
                if refuse_hardlinks and getattr(st, "st_nlink", 1) > 1:
                    return CleanupResult(
                        "blocked",
                        "hardlink_refused",
                        remaining_paths=(str(root_abs),),
                        errors=(str(p),),
                    )
                files.append(p)
            else:
                return CleanupResult(
                    "blocked",
                    f"unsupported_entry_kind:{kind}",
                    remaining_paths=(str(root_abs),),
                    errors=(str(p),),
                )

    removed: list[str] = []
    remaining: list[str] = []
    errors: list[str] = []

    for f in files:
        if not os.path.lexists(f):
            continue
        if safe_unlink_file(f, allowed_root=root_abs, refuse_hardlinks=refuse_hardlinks):
            removed.append(str(f))
        elif os.path.lexists(f):
            remaining.append(str(f))
            errors.append(f"unlink_failed:{f}")

    for d in sorted(dirs, key=lambda item: len(item.parts), reverse=True):
        if not os.path.lexists(d):
            continue
        if safe_remove_empty_dir(d, allowed_root=root_abs):
            removed.append(str(d))
        elif os.path.lexists(d):
            remaining.append(str(d))
            errors.append(f"rmdir_failed:{d}")

    if os.path.lexists(root_abs):
        if not remaining and safe_remove_empty_dir(root_abs, allowed_root=allowed_root):
            removed.append(str(root_abs))
        elif os.path.lexists(root_abs):
            remaining.append(str(root_abs))
            errors.append(f"rmdir_root_failed:{root_abs}")

    if not os.path.lexists(root_abs) and not remaining:
        return CleanupResult("removed", "tree_removed", removed_paths=tuple(removed))
    if removed:
        return CleanupResult(
            "partially_removed",
            "tree_partially_removed",
            removed_paths=tuple(removed),
            remaining_paths=tuple(remaining),
            errors=tuple(errors),
        )
    return CleanupResult(
        "failed",
        "tree_removal_failed",
        remaining_paths=tuple(remaining),
        errors=tuple(errors),
    )


def safe_remove_owned_tree(root: Path, *, allowed_root: Path, refuse_hardlinks: bool = True) -> bool:
    """Xóa đệ quy an toàn thư mục thuộc quyền sở hữu; từ chối toàn bộ nếu phát hiện link hoặc lỗi đọc."""
    return safe_remove_owned_tree_detailed(
        root, allowed_root=allowed_root, refuse_hardlinks=refuse_hardlinks
    ).ok


@dataclass(frozen=True)
class OwnedTempResource:
    """Bản ghi quyền sở hữu & định danh bất biến cho tài nguyên tạm của đúng một phiên pytest."""

    owner_token: str
    kind: Literal["sqlite_file", "sqlite_dir", "owned_tree"]
    allowed_temp_root: Path
    db_path: Path | None = None
    dir_path: Path | None = None
    scope: Literal["function", "class", "module", "package", "session"] = "function"
    created_pid: int = field(default_factory=os.getpid)
    process_instance_token: str = field(default_factory=lambda: _PROCESS_INSTANCE_TOKEN)
    expected_root_identity: tuple[int, int] | None = None
    expected_dir_identity: tuple[int, int] | None = None
    expected_file_identity: tuple[int, int] | None = None
    expected_name_tokens: tuple[str, ...] = ()
    preserve_on_skip: bool = False
    preserve_on_xfail: bool = True


def build_owned_temp_resource(
    *,
    owner_token: str,
    kind: Literal["sqlite_file", "sqlite_dir", "owned_tree"],
    allowed_temp_root: Path,
    db_path: Path | None = None,
    dir_path: Path | None = None,
    scope: Literal["function", "class", "module", "package", "session"] = "function",
    expected_name_tokens: tuple[str, ...] = (),
    preserve_on_skip: bool = False,
    preserve_on_xfail: bool = True,
) -> OwnedTempResource:
    """Tạo `OwnedTempResource` và khóa định danh filesystem ngay tại thời điểm đăng ký."""
    locked_root = Path(os.path.realpath(os.path.abspath(str(allowed_temp_root))))
    locked_db = Path(os.path.abspath(str(db_path))) if db_path is not None else None
    locked_dir = Path(os.path.abspath(str(dir_path))) if dir_path is not None else None
    return OwnedTempResource(
        owner_token=owner_token,
        kind=kind,
        allowed_temp_root=locked_root,
        db_path=locked_db,
        dir_path=locked_dir,
        scope=scope,
        expected_root_identity=capture_fs_identity(locked_root),
        expected_dir_identity=capture_fs_identity(locked_dir) if locked_dir is not None else None,
        expected_file_identity=capture_fs_identity(locked_db) if locked_db is not None else None,
        expected_name_tokens=tuple(expected_name_tokens),
        preserve_on_skip=preserve_on_skip,
        preserve_on_xfail=preserve_on_xfail,
    )


def _verify_resource_ownership(resource: OwnedTempResource) -> tuple[bool, str]:
    if not resource.owner_token or not str(resource.owner_token).strip():
        return False, "missing_owner_token"
    if resource.created_pid != os.getpid():
        return False, "pid_mismatch"
    if resource.process_instance_token != _PROCESS_INSTANCE_TOKEN:
        return False, "process_instance_mismatch"
    if _validate_root_chain(resource.allowed_temp_root) is None:
        return False, "invalid_allowed_temp_root"
    if resource.expected_root_identity is not None:
        cur_root_id = capture_fs_identity(resource.allowed_temp_root)
        if cur_root_id != resource.expected_root_identity:
            return False, "root_identity_mismatch"

    if resource.dir_path is not None and resource.expected_dir_identity is not None:
        if os.path.lexists(resource.dir_path):
            cur_dir_id = capture_fs_identity(resource.dir_path)
            if cur_dir_id != resource.expected_dir_identity:
                return False, "dir_identity_mismatch"

    if resource.db_path is not None and resource.expected_file_identity is not None:
        if os.path.lexists(resource.db_path):
            cur_file_id = capture_fs_identity(resource.db_path)
            if cur_file_id != resource.expected_file_identity:
                return False, "file_identity_mismatch"

    if resource.expected_name_tokens:
        anchor_target = resource.db_path if resource.db_path is not None else resource.dir_path
        if anchor_target is None:
            return False, "missing_target_for_name_tokens"
        target_name = os.path.normcase(anchor_target.name)
        for token in resource.expected_name_tokens:
            if os.path.normcase(token) not in target_name:
                return False, f"missing_expected_name_token:{token}"

    return True, "ok"


def cleanup_owned_resource_detailed(resource: OwnedTempResource) -> CleanupResult:
    """Dọn tài nguyên đúng chủ sở hữu; không xóa sidecar SQLite khi DB chính còn giữ/khóa."""
    owned_ok, owned_reason = _verify_resource_ownership(resource)
    if not owned_ok:
        return CleanupResult("blocked", owned_reason)

    if resource.kind == "sqlite_file":
        if resource.db_path is None:
            return CleanupResult("blocked", "missing_db_path")
        return _cleanup_sqlite_paths(resource.db_path, allowed_root=resource.allowed_temp_root)

    if resource.kind == "sqlite_dir":
        if resource.db_path is None or resource.dir_path is None:
            return CleanupResult("blocked", "missing_db_or_dir_path")
        if not is_within_root(resource.dir_path, resource.allowed_temp_root, allow_leaf_link=False):
            return CleanupResult("blocked", "dir_outside_allowed_root", remaining_paths=(str(resource.dir_path),))
        if _norm_case_abs(resource.db_path.parent) != _norm_case_abs(resource.dir_path):
            return CleanupResult("blocked", "db_not_direct_child_of_dir", remaining_paths=(str(resource.db_path),))

        sq_res = _cleanup_sqlite_paths(resource.db_path, allowed_root=resource.dir_path)
        if not sq_res.ok:
            return sq_res
        if not os.path.lexists(resource.dir_path):
            return sq_res
        if safe_remove_empty_dir(resource.dir_path, allowed_root=resource.allowed_temp_root):
            return CleanupResult(
                "removed",
                "sqlite_dir_removed",
                removed_paths=(*sq_res.removed_paths, str(resource.dir_path)),
            )
        rem = (*sq_res.remaining_paths, str(resource.dir_path))
        if sq_res.status == "removed":
            return CleanupResult(
                "partially_removed",
                "dir_not_empty_or_locked_after_db_removal",
                removed_paths=sq_res.removed_paths,
                remaining_paths=rem,
            )
        return CleanupResult("failed", "sqlite_dir_rmdir_failed", remaining_paths=rem)

    if resource.kind == "owned_tree":
        if resource.dir_path is None:
            return CleanupResult("blocked", "missing_dir_path")
        return safe_remove_owned_tree_detailed(resource.dir_path, allowed_root=resource.allowed_temp_root)

    return CleanupResult("blocked", f"unsupported_kind:{resource.kind}")


def _cleanup_sqlite_paths(db_path: Path, *, allowed_root: Path) -> CleanupResult:
    if not is_within_root(db_path, allowed_root, allow_leaf_link=False):
        return CleanupResult("blocked", "db_outside_allowed_root", remaining_paths=(str(db_path),))

    sidecars = [db_path.with_name(db_path.name + sfx) for sfx in _SQLITE_SIDECAR_SUFFIXES[1:]]
    for sc in sidecars:
        if os.path.lexists(sc) and not is_within_root(sc, allowed_root, allow_leaf_link=False):
            return CleanupResult("blocked", "sidecar_link_or_outside_root", remaining_paths=(str(sc),))

    removed: list[str] = []
    primary_existed = os.path.lexists(db_path)
    if primary_existed:
        unlinked_primary = safe_unlink_file(db_path, allowed_root=allowed_root)
        if not unlinked_primary or os.path.lexists(db_path):
            # Tuyệt đối không xóa -wal/-shm/-journal khi DB chính còn tồn tại hoặc bị khóa (tránh mất dữ liệu phục hồi).
            still_here = [str(p) for p in (db_path, *sidecars) if os.path.lexists(p)]
            return CleanupResult(
                "failed",
                "primary_db_locked_or_unremovable",
                remaining_paths=tuple(still_here),
                errors=(f"primary_retained:{db_path}",),
            )
        removed.append(str(db_path))

    remaining_sidecars: list[str] = []
    sidecar_errors: list[str] = []
    for sc in sidecars:
        if not os.path.lexists(sc):
            continue
        if safe_unlink_file(sc, allowed_root=allowed_root):
            removed.append(str(sc))
        elif os.path.lexists(sc):
            remaining_sidecars.append(str(sc))
            sidecar_errors.append(f"sidecar_retained:{sc}")

    if remaining_sidecars:
        return CleanupResult(
            "partially_removed" if removed else "failed",
            "sqlite_sidecar_removal_incomplete",
            removed_paths=tuple(removed),
            remaining_paths=tuple(remaining_sidecars),
            errors=tuple(sidecar_errors),
        )
    if removed:
        return CleanupResult("removed", "sqlite_removed", removed_paths=tuple(removed))
    return CleanupResult("already_absent", "sqlite_already_absent")


def cleanup_owned_resource(resource: OwnedTempResource) -> bool:
    """Dọn tài nguyên đúng chủ sở hữu; trả True chỉ khi ``status in ('removed', 'already_absent')``."""
    return cleanup_owned_resource_detailed(resource).ok


def _node_chain(node: Any) -> tuple[Any, ...]:
    if node is None:
        return ()
    if hasattr(node, "listchain"):
        chain = tuple(node.listchain())
        if chain:
            return chain
    chain_rev: list[Any] = []
    seen: set[int] = set()
    cur = node
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        chain_rev.append(cur)
        cur = getattr(cur, "parent", None)
    session = getattr(node, "session", None)
    if session is not None and id(session) not in seen:
        chain_rev.append(session)
    chain_rev.reverse()
    return tuple(chain_rev)


def _node_scope_key(node: Any) -> tuple[str, ...]:
    if node is None or type(node).__name__ == "Session" or node is getattr(node, "session", None):
        return ("session",)
    return ("node", type(node).__name__, str(getattr(node, "nodeid", "")), str(id(node)))


def _scope_keys_for_node(node: Any) -> tuple[tuple[str, ...], ...]:
    keys: list[tuple[str, ...]] = []
    seen: set[tuple[str, ...]] = set()
    for n in _node_chain(node):
        k = _node_scope_key(n)
        if k not in seen:
            seen.add(k)
            keys.append(k)
    if ("session",) not in seen:
        keys.append(("session",))
    return tuple(keys)


def _resolve_scope_node(request: Any, scope: str) -> Any:
    if scope == "session":
        return getattr(request, "session", None)
    req_node = getattr(request, "node", None)
    if scope == "function":
        return req_node
    type_map = {"module": "Module", "class": "Class", "package": "Package"}
    wanted = type_map.get(scope)
    if wanted is not None and req_node is not None:
        if type(req_node).__name__ == wanted:
            return req_node
        for ancestor in reversed(_node_chain(req_node)):
            if type(ancestor).__name__ == wanted:
                return ancestor
    return req_node


def _has_infra_skip_in_chain(node: Any) -> bool:
    return any(bool(getattr(n, "_axo_infra_skips", None)) for n in _node_chain(node))


def _node_and_session(target: Any) -> tuple[Any | None, Any | None]:
    if target is None:
        return None, None
    node = getattr(target, "node", target)
    session = getattr(target, "session", None) or getattr(node, "session", None)
    return node, session


def mark_internal_error(session: Any | None = None) -> None:
    """Đánh dấu có lỗi nội bộ/gián đoạn ở mức phiên và toàn cục để giữ mọi bằng chứng tạm (fail-closed)."""
    global _INTERNAL_ERROR_FLAG
    _INTERNAL_ERROR_FLAG = True
    if session is not None:
        setattr(session, "_axo_internal_error", True)


def mark_infrastructure_skip(request_or_node: Any, reason: str = "") -> None:
    """Đánh dấu skip do lỗi hạ tầng (PostgreSQL initdb/start/readiness/stop) để luôn bảo toàn tài nguyên."""
    node, session = _node_and_session(request_or_node)
    if node is None:
        return
    reasons = getattr(node, "_axo_infra_skips", None)
    if reasons is None:
        reasons = []
        setattr(node, "_axo_infra_skips", reasons)
    reasons.append(reason or "infrastructure_skip")

    if session is not None:
        outcomes: dict[tuple[str, ...], set[str]] = getattr(session, "_axo_scope_outcomes", None)
        if outcomes is None:
            outcomes = {}
            setattr(session, "_axo_scope_outcomes", outcomes)
        for key in _scope_keys_for_node(node):
            outcomes.setdefault(key, set()).add("skipped_infra")


def record_test_report(item: Any, report: Any) -> None:
    """Ghi nhận đầy đủ trạng thái setup/call/teardown & lan truyền đơn điệu tới mọi scope bao quanh."""
    reports = getattr(item, "_axo_reports", None)
    if reports is None:
        reports = {}
        setattr(item, "_axo_reports", reports)
    # Pytest đặt report.wasxfail = "" (chuỗi rỗng nhưng thuộc tính tồn tại) khi @pytest.mark.xfail không có reason.
    was_xfail = getattr(report, "wasxfail", None) is not None
    outcome = str(getattr(report, "outcome", "unknown"))
    reports[report.when] = (outcome, was_xfail)

    infra_skipped = _has_infra_skip_in_chain(item)
    if outcome == "failed":
        bucket = "failed"
    elif outcome == "skipped":
        if was_xfail:
            bucket = "xfail"
        elif infra_skipped:
            bucket = "skipped_infra"
        else:
            bucket = "skipped_clean"
    elif outcome == "passed":
        if infra_skipped:
            bucket = "skipped_infra"
        elif was_xfail:
            bucket = "xpass_nonstrict"
        else:
            bucket = "passed"
    else:
        bucket = "unknown"

    session = getattr(item, "session", None)
    if session is not None:
        outcomes: dict[tuple[str, ...], set[str]] = getattr(session, "_axo_scope_outcomes", None)
        if outcomes is None:
            outcomes = {}
            setattr(session, "_axo_scope_outcomes", outcomes)
        for key in _scope_keys_for_node(item):
            outcomes.setdefault(key, set()).add(bucket)


def _outcomes_allow_cleanup(
    outcomes: set[str] | None, *, preserve_on_skip: bool, preserve_on_xfail: bool
) -> tuple[bool, str]:
    if not outcomes:
        return False, "unknown_or_empty_outcomes"
    if "failed" in outcomes:
        return False, "failure_recorded"
    if "skipped_infra" in outcomes:
        return False, "infrastructure_skip_recorded"
    if "unknown" in outcomes:
        return False, "unknown_outcome_recorded"
    if preserve_on_xfail and ("xfail" in outcomes or "xpass_nonstrict" in outcomes):
        return False, "xfail_or_xpass_preserved"
    if preserve_on_skip and "skipped_clean" in outcomes:
        return False, "clean_skip_preserved"
    return True, "clean"


def should_cleanup_item(
    item: Any, *, preserve_on_skip: bool = False, preserve_on_xfail: bool = True
) -> bool:
    """Chỉ cho phép dọn tài nguyên function-scope khi setup/call/teardown và outcome policy đều cho phép."""
    if _INTERNAL_ERROR_FLAG:
        return False
    if _has_infra_skip_in_chain(item):
        return False
    session = getattr(item, "session", None)
    if session is not None and (
        getattr(session, "_axo_internal_error", False)
        or getattr(session, "shouldstop", False)
        or getattr(session, "shouldfail", False)
    ):
        return False

    reports = getattr(item, "_axo_reports", None)
    if not isinstance(reports, dict) or "teardown" not in reports:
        return False

    teardown_outcome, teardown_xfail = reports["teardown"]
    if teardown_outcome != "passed" or teardown_xfail:
        return False

    item_outcomes: set[str] = set()
    for phase in ("setup", "call", "teardown"):
        rec = reports.get(phase)
        if rec is None:
            continue
        out, was_xf = rec
        if out == "failed":
            item_outcomes.add("failed")
        elif out == "skipped":
            item_outcomes.add("xfail" if was_xf else "skipped_clean")
        elif out == "passed":
            item_outcomes.add("xpass_nonstrict" if was_xf else "passed")
        else:
            item_outcomes.add("unknown")

    if "passed" not in item_outcomes and "skipped_clean" not in item_outcomes and "xfail" not in item_outcomes:
        return False

    allowed, _ = _outcomes_allow_cleanup(
        item_outcomes, preserve_on_skip=preserve_on_skip, preserve_on_xfail=preserve_on_xfail
    )
    return allowed


def register_item_temp_resource(request: Any, resource: OwnedTempResource) -> None:
    """Đăng ký tài nguyên tạm để dọn sau khi fixture finalizer & vòng đời tương ứng kết thúc."""
    scope = resource.scope or getattr(request, "scope", "function")
    if scope == "function":
        items = getattr(request.node, "_axo_temp_resources", None)
        if items is None:
            items = []
            setattr(request.node, "_axo_temp_resources", items)
        items.append(resource)
        return

    session = request.session
    scoped = getattr(session, "_axo_scoped_temp_resources", None)
    if scoped is None:
        scoped = []
        setattr(session, "_axo_scoped_temp_resources", scoped)
    scope_node = _resolve_scope_node(request, scope)
    scoped.append((_node_scope_key(scope_node), resource))


def register_session_temp_resource(session: Any, resource: OwnedTempResource) -> None:
    """Đăng ký tài nguyên cấp phiên cho bước dọn cuối ở ``pytest_sessionfinish``."""
    scoped = getattr(session, "_axo_scoped_temp_resources", None)
    if scoped is None:
        scoped = []
        setattr(session, "_axo_scoped_temp_resources", scoped)
    scoped.append((("session",), resource))


def finalize_item_resources(item: Any) -> list[CleanupResult]:
    """Dọn các tài nguyên scope ``function`` sau khi ``pytest_runtest_protocol`` (teardown) hoàn tất."""
    resources: list[OwnedTempResource] = getattr(item, "_axo_temp_resources", [])
    setattr(item, "_axo_temp_resources", [])
    if not resources:
        return []
    results: list[CleanupResult] = []
    for res in resources:
        if should_cleanup_item(
            item, preserve_on_skip=res.preserve_on_skip, preserve_on_xfail=res.preserve_on_xfail
        ):
            results.append(cleanup_owned_resource_detailed(res))
        else:
            target = res.dir_path or res.db_path
            results.append(
                CleanupResult(
                    "preserved",
                    "item_outcome_policy_preserved",
                    remaining_paths=(str(target),) if target is not None else (),
                )
            )
    setattr(item, "_axo_cleanup_results", results)
    return results


def finalize_session_resources(session: Any, exitstatus: Any) -> list[CleanupResult]:
    """Dọn tài nguyên scoped SAU khi runner teardown hoàn tất và phiên kết thúc sạch."""
    scoped: list[tuple[tuple[str, ...], OwnedTempResource]] = getattr(
        session, "_axo_scoped_temp_resources", []
    )
    setattr(session, "_axo_scoped_temp_resources", [])
    if not scoped:
        return []

    def _preserve_all(reason: str) -> list[CleanupResult]:
        preserved = [
            CleanupResult(
                "preserved",
                reason,
                remaining_paths=(str(res.dir_path or res.db_path),)
                if (res.dir_path or res.db_path) is not None
                else (),
            )
            for _, res in scoped
        ]
        setattr(session, "_axo_cleanup_results", preserved)
        return preserved

    if _INTERNAL_ERROR_FLAG or getattr(session, "_axo_internal_error", False):
        return _preserve_all("internal_error_recorded")
    if getattr(session, "shouldstop", False) or getattr(session, "shouldfail", False):
        return _preserve_all("session_interrupted_or_shouldfail")
    if getattr(session, "testsfailed", 0) > 0:
        return _preserve_all("session_testsfailed_nonzero")
    ok_code = int(pytest.ExitCode.OK) if pytest is not None else 0
    if int(exitstatus) != ok_code:
        return _preserve_all(f"exitstatus_nonzero:{int(exitstatus)}")

    setupstate = getattr(session, "_setupstate", None)
    if setupstate is not None and getattr(setupstate, "stack", None):
        return _preserve_all("active_fixture_finalizers_still_on_setupstate")

    scope_outcomes: dict[tuple[str, ...], set[str]] = getattr(session, "_axo_scope_outcomes", {})
    results: list[CleanupResult] = []
    for scope_key, res in scoped:
        outcomes = scope_outcomes.get(scope_key)
        allowed, reason = _outcomes_allow_cleanup(
            outcomes,
            preserve_on_skip=res.preserve_on_skip,
            preserve_on_xfail=res.preserve_on_xfail,
        )
        if not allowed:
            target = res.dir_path or res.db_path
            results.append(
                CleanupResult(
                    "preserved",
                    reason,
                    remaining_paths=(str(target),) if target is not None else (),
                )
            )
            continue
        results.append(cleanup_owned_resource_detailed(res))

    setattr(session, "_axo_cleanup_results", results)
    return results


__all__ = [
    "CleanupResult",
    "CleanupStatus",
    "FsObjectKind",
    "OwnedTempResource",
    "build_owned_temp_resource",
    "capture_fs_identity",
    "classify_fs_object",
    "cleanup_owned_resource",
    "cleanup_owned_resource_detailed",
    "finalize_item_resources",
    "finalize_session_resources",
    "inspect_tree_links",
    "inspect_tree_links_strict",
    "is_reparse_or_symlink",
    "is_within_root",
    "mark_infrastructure_skip",
    "mark_internal_error",
    "record_test_report",
    "register_item_temp_resource",
    "register_session_temp_resource",
    "safe_remove_empty_dir",
    "safe_remove_owned_tree",
    "safe_remove_owned_tree_detailed",
    "safe_unlink_file",
    "safe_unlink_link_only",
    "should_cleanup_item",
]
