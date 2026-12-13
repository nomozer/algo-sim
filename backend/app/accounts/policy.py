"""CHÍNH SÁCH QUYỀN — hàm THUẦN, không chạm DB, không chạm HTTP.

Vì sao tách khỏi router: quyền là thứ phải kiểm được mà không cần dựng
FastAPI, và là thứ dễ trôi nhất khi luật chỉ sống trong một chuỗi `if` giữa
handler. Cùng lý do `interaction-policy.ts` bên frontend là hàm thuần.

Ba luật ở đây, và cả ba đều đã có test tiêm lỗi:
  1. VAI TRÒ do SERVER sở hữu — client gửi `role` gì cũng không đổi được.
  2. Khách (chưa đăng nhập) có ĐÚNG MỘT lượt dùng thử, đếm ở phiên máy chủ.
  3. Giáo viên chỉ quan sát lớp MÌNH sở hữu; học sinh chỉ thấy lớp mình đã vào.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    """Vai trò ĐÓNG. Không có `admin` — hệ chưa có việc gì cho nó làm."""

    STUDENT = "student"
    TEACHER = "teacher"


#: Vai trò MẶC ĐỊNH của đăng ký thường. Một client gửi `role: "teacher"` vào
#: `/api/auth/register` KHÔNG được nâng cấp chính mình — xem `resolve_signup_role`.
DEFAULT_SIGNUP_ROLE = Role.STUDENT

#: Số lượt mô phỏng thử dành cho khách. Đếm ở PHIÊN MÁY CHỦ (bảng `auth_session`),
#: không ở localStorage: một biến boolean phía client thì xoá cache là lại có.
GUEST_TRIAL_LIMIT = 1


class RoleEscalationError(PermissionError):
    """Client cố tự nâng vai trò."""


def resolve_signup_role(requested: str | None, *, teacher_code: str | None,
                        expected_teacher_code: str | None) -> Role:
    """Vai trò khi đăng ký — SERVER quyết, không phải client.

    Đăng ký thường luôn ra HỌC SINH. Muốn tài khoản giáo viên thì phải trình
    đúng `teacher_code` mà người vận hành đặt qua biến môi trường
    `ALGOSIM_TEACHER_SIGNUP_CODE`.

    ⚠️ GIỚI HẠN CÓ CHỦ Ý, ghi rõ ở `docs/CLASSROOM_AUTH_CONTRACT.md`: đây là mã
    mời dùng chung, KHÔNG phải hệ xác minh danh tính giáo viên. Nó đủ để chặn
    việc tự nâng quyền bằng cách sửa một trường JSON, và KHÔNG đủ để chống một
    người đã biết mã. Hệ xác minh thật (trường học cấp, quản trị duyệt) là việc
    ngoài phạm vi đề tài — khai PARTIAL chứ không giả vờ đã có.

    Biến môi trường KHÔNG đặt ⇒ không ai đăng ký được vai trò giáo viên qua
    đường công khai. Fail-closed: thiếu cấu hình thì đóng, không mở.
    """
    if requested is None or requested == Role.STUDENT.value:
        return Role.STUDENT
    if requested != Role.TEACHER.value:
        # Vai trò lạ hoàn toàn ⇒ không đoán, không im lặng hạ về student.
        raise RoleEscalationError("Vai trò không hợp lệ.")
    if not expected_teacher_code:
        raise RoleEscalationError(
            "Hệ thống chưa mở đăng ký tài khoản giáo viên. Liên hệ người quản trị."
        )
    if not teacher_code or teacher_code != expected_teacher_code:
        raise RoleEscalationError("Mã giáo viên không đúng.")
    return Role.TEACHER


_EDIT_DENIED_STATUSES = frozenset({"suspended", "pending_activation", "pending_teacher"})
_TEACHER_ELIGIBLE_STATUSES = frozenset({None, "", "verified", "active"})


def can_edit_construction_steps(
    role: str | Role | None,
    *,
    account_status: str | None = None,
) -> bool:
    """Chính sách phân quyền chỉnh sửa bước dựng hình (Model 2) — fail-closed.

    Chỉ Admin hợp lệ và Giáo viên đã được cấp quyền, đủ điều kiện hoạt động mới được phép.
    Học sinh, khách, tài khoản chờ duyệt/chờ kích hoạt/bị khóa và vai trò lạ luôn bị từ chối.
    """
    if role is None:
        return False
    role_val = role.value if isinstance(role, Role) else (role.strip().lower() if isinstance(role, str) else "")
    norm_status = account_status.strip().lower() if isinstance(account_status, str) else account_status
    if norm_status in _EDIT_DENIED_STATUSES:
        return False
    if role_val == "admin":
        return True
    if role_val == Role.TEACHER.value:
        return norm_status in _TEACHER_ELIGIBLE_STATUSES
    return False


def can_view_internal_answers(
    role: str | Role | None,
    *,
    account_status: str | None = None,
) -> bool:
    """Chính sách hiển thị đáp số / lời giải nội bộ — fail-closed giống quyền biên tập.

    Chỉ Admin hợp lệ và Giáo viên đã được kích hoạt/xác minh mới được xem đáp số và lời giải chi tiết.
    Học sinh, khách (`None`), `share_viewer`, `pending_teacher`, `pending_activation`, `suspended` và
    vai trò/trạng thái không xác định luôn bị từ chối (`False`).
    """
    return can_edit_construction_steps(role, account_status=account_status)


@dataclass(frozen=True)
class Entitlement:
    """Được làm gì — dẫn xuất từ danh tính, không lưu trong client."""

    can_run_simulation: bool
    can_persist_history: bool
    #: Còn bao nhiêu lượt thử (chỉ có nghĩa với khách). `None` = không giới hạn.
    trials_left: int | None
    can_edit_construction_steps: bool = False


def entitlement_for(
    role: str | Role | None,
    *,
    guest_trials_used: int = 0,
    account_status: str | None = None,
    guest_trial_limit: int | None = None,
) -> Entitlement:
    """Quyền của một danh tính. `role is None` = khách chưa đăng nhập.

    Khách được chạy lượt mô phỏng thử thật — cùng pipeline production, không phải
    renderer giả — vì không ai đánh giá được sản phẩm qua ảnh chụp màn hình.
    Nhưng khách KHÔNG có lịch sử bền và KHÔNG được chỉnh sửa bước dựng hình.
    """
    if role is None:
        limit = GUEST_TRIAL_LIMIT if guest_trial_limit is None else max(0, int(guest_trial_limit))
        left = max(0, limit - guest_trials_used)
        return Entitlement(
            can_run_simulation=left > 0,
            can_persist_history=False,
            trials_left=left,
            can_edit_construction_steps=False,
        )
    return Entitlement(
        can_run_simulation=True,
        can_persist_history=True,
        trials_left=None,
        can_edit_construction_steps=can_edit_construction_steps(
            role,
            account_status=account_status,
        ),
    )
