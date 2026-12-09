"""Ba mẫu thư giao dịch (HTML + văn bản thuần). Không ảnh theo dõi, không tài nguyên ngoài, không đính kèm.

HTML dùng bảng + style nội tuyến để hiển thị ổn định trên các trình đọc thư phổ biến; màu chính lấy từ design token
`--primary` (#0075de). Mọi giá trị chèn vào HTML đều được escape.
"""

from __future__ import annotations

from html import escape

from ..branding import brand_name
from .mailer import OutgoingEmail

_PRIMARY = "#0075de"
_INK = "#1f1f1f"
_MUTED = "#5f5f5f"
_CANVAS = "#f6f5f4"


def _ttl_label(minutes: int) -> str:
    if minutes % 1440 == 0:
        days = minutes // 1440
        return f"{days} ngày" if days != 1 else "24 giờ"
    if minutes % 60 == 0:
        return f"{minutes // 60} giờ"
    return f"{minutes} phút"


def _layout(
    *,
    heading: str,
    paragraphs: list[str],
    button: tuple[str, str] | None,
    footer: str,
    otp_code: str | None = None,
    otp_label: str | None = None,
    otp_hint: str | None = None,
) -> str:
    body = "".join(
        f'<p style="margin:0 0 14px;font-size:15px;line-height:1.6;color:{_INK};">{escape(p)}</p>' for p in paragraphs
    )
    otp_block = ""
    if otp_code is not None and otp_code.strip():
        lbl = escape(otp_label or "Mã xác nhận gồm 6 chữ số")
        hint = escape(otp_hint or "Không chia sẻ mã này với bất kỳ ai.")
        code_html = escape(otp_code.strip())
        otp_block = (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            'style="margin:6px 0 18px;"><tr>'
            f'<td style="padding:16px 18px;background:{_CANVAS};border:1px solid #e6e6e6;'
            'border-radius:10px;text-align:center;">'
            f'<div style="margin:0 0 6px;font-size:12px;font-weight:600;color:{_MUTED};'
            f'text-transform:uppercase;letter-spacing:0.06em;">{lbl}</div>'
            f'<div style="margin:0 0 6px;padding-left:0.28em;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;'
            f'font-size:30px;line-height:1.25;font-weight:700;letter-spacing:0.28em;color:{_INK};">{code_html}</div>'
            f'<div style="margin:0;font-size:12px;line-height:1.45;color:{_MUTED};">{hint}</div>'
            "</td></tr></table>"
        )
    cta = ""
    if button is not None:
        label, url = button
        cta = (
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:6px 0 18px;"><tr>'
            f'<td style="border-radius:8px;background:{_PRIMARY};">'
            f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
            f'style="display:inline-block;padding:12px 22px;font-size:15px;font-weight:600;color:#ffffff;'
            f'text-decoration:none;border-radius:8px;">{escape(label)}</a></td></tr></table>'
            f'<p style="margin:0 0 14px;font-size:13px;line-height:1.5;color:{_MUTED};">'
            "Nếu nút không hoạt động, sao chép liên kết sau vào trình duyệt:<br>"
            f'<span style="word-break:break-all;color:{_PRIMARY};">{escape(url)}</span></p>'
        )
    brand = brand_name()
    return (
        '<!doctype html><html lang="vi"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="referrer" content="no-referrer">'
        f"<title>{escape(heading)}</title></head>"
        f'<body style="margin:0;padding:0;background:{_CANVAS};">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{_CANVAS};">'
        '<tr><td align="center" style="padding:28px 12px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        'style="max-width:520px;background:#ffffff;border:1px solid #e6e6e6;border-radius:12px;">'
        '<tr><td style="padding:28px 28px 8px;font-family:Inter,Segoe UI,Roboto,Helvetica,Arial,sans-serif;">'
        f'<p style="margin:0 0 18px;font-size:18px;font-weight:700;color:{_INK};">{escape(brand)}</p>'
        f'<h1 style="margin:0 0 16px;font-size:20px;line-height:1.35;font-weight:700;color:{_INK};">{escape(heading)}</h1>'
        f"{body}{otp_block}{cta}"
        "</td></tr>"
        '<tr><td style="padding:0 28px 26px;font-family:Inter,Segoe UI,Roboto,Helvetica,Arial,sans-serif;">'
        f'<p style="margin:0;font-size:12px;line-height:1.5;color:{_MUTED};">{escape(footer)}</p>'
        "</td></tr></table></td></tr></table></body></html>"
    )


def verification_email(
    *,
    to: str,
    display_name: str,
    link: str,
    ttl_minutes: int,
    otp_code: str | None = None,
    otp_ttl_minutes: int | None = None,
) -> OutgoingEmail:
    brand = brand_name()
    ttl = _ttl_label(ttl_minutes)
    otp_ttl = _ttl_label(otp_ttl_minutes if otp_ttl_minutes is not None else min(ttl_minutes, 15))
    greeting = f"Chào {display_name.strip()}," if display_name.strip() else "Chào bạn,"
    if otp_code:
        paragraphs = [
            greeting,
            f"Vui lòng nhập mã xác minh 6 chữ số bên dưới vào màn hình Xác minh email trên {brand}, hoặc mở nút/liên kết dự phòng để hoàn tất xác minh địa chỉ email.",
            f"Mã xác minh có hiệu lực trong {otp_ttl} (chỉ dùng một lần). Liên kết dự phòng có hiệu lực trong {ttl}.",
        ]
        otp_hint = f"Hết hạn sau {otp_ttl}. Không chia sẻ mã này với bất kỳ ai."
        text_parts = [*paragraphs, f"Mã xác minh 6 chữ số: {otp_code.strip()}"]
    else:
        paragraphs = [
            greeting,
            "Vui lòng xác minh địa chỉ email này để hoàn tất tài khoản và có thể khôi phục mật khẩu khi cần.",
            f"Liên kết có hiệu lực trong {ttl} và chỉ dùng được một lần.",
        ]
        otp_hint = None
        text_parts = [*paragraphs]
    footer = f"Nếu bạn không tạo tài khoản, hãy bỏ qua thư này. Đội ngũ {brand} sẽ không bao giờ yêu cầu bạn cung cấp mật khẩu hay mã xác minh qua tin nhắn hoặc điện thoại."
    subject = f"Xác minh địa chỉ email tài khoản {brand}"
    text = "\n\n".join([*text_parts, f"Xác minh email: {link}", footer])
    return OutgoingEmail(
        to=to,
        subject=subject,
        html=_layout(
            heading="Xác minh địa chỉ email",
            paragraphs=paragraphs,
            otp_code=otp_code,
            otp_label="Mã xác minh email" if otp_code else None,
            otp_hint=otp_hint,
            button=("Xác minh email", link),
            footer=footer,
        ),
        text=text,
        category="verify_email",
    )


def password_reset_email(
    *,
    to: str,
    link: str,
    ttl_minutes: int,
    otp_code: str | None = None,
    otp_ttl_minutes: int | None = None,
) -> OutgoingEmail:
    brand = brand_name()
    ttl = _ttl_label(ttl_minutes)
    otp_ttl = _ttl_label(otp_ttl_minutes if otp_ttl_minutes is not None else ttl_minutes)
    if otp_code:
        paragraphs = [
            f"Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản {brand} gắn với địa chỉ email này.",
            f"Nhập mã khôi phục gồm 6 chữ số bên dưới để tiếp tục đặt mật khẩu mới (hoặc mở liên kết dự phòng nếu cần). Mã khôi phục có hiệu lực trong {otp_ttl}, liên kết dự phòng có hiệu lực trong {ttl} (chỉ dùng một lần).",
            "Sau khi đặt lại mật khẩu thành công, toàn bộ phiên đăng nhập cũ sẽ tự động bị đăng xuất.",
        ]
        otp_hint = f"Hết hạn sau {otp_ttl}. Không chia sẻ mã này với bất kỳ ai."
        text_parts = [*paragraphs, f"Mã khôi phục 6 chữ số: {otp_code.strip()}"]
    else:
        paragraphs = [
            "Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản gắn với địa chỉ email này.",
            f"Liên kết có hiệu lực trong {ttl} và chỉ dùng được một lần. Sau khi đặt lại, các phiên đăng nhập cũ sẽ bị đăng xuất.",
        ]
        otp_hint = None
        text_parts = [*paragraphs]
    footer = "Nếu bạn không yêu cầu đặt lại mật khẩu, hãy bỏ qua thư này; mật khẩu hiện tại vẫn an toàn và không chia sẻ mã khôi phục với bất kỳ ai."
    subject = f"Đặt lại mật khẩu tài khoản {brand}"
    text = "\n\n".join([*text_parts, f"Đặt lại mật khẩu: {link}", footer])
    return OutgoingEmail(
        to=to,
        subject=subject,
        html=_layout(
            heading="Đặt lại mật khẩu",
            paragraphs=paragraphs,
            otp_code=otp_code,
            otp_label="Mã khôi phục mật khẩu" if otp_code else None,
            otp_hint=otp_hint,
            button=("Đặt lại mật khẩu", link),
            footer=footer,
        ),
        text=text,
        category="password_reset",
    )


def account_activation_email(*, to: str, display_name: str, link: str, ttl_hours: int) -> OutgoingEmail:
    brand = brand_name()
    ttl = _ttl_label(max(60, int(ttl_hours) * 60))
    greeting = f"Chào {display_name.strip()}," if display_name.strip() else "Chào bạn,"
    paragraphs = [
        greeting,
        f"Quản trị viên hệ thống đã khởi tạo tài khoản {brand} gắn với địa chỉ email này.",
        "Vui lòng mở liên kết bên dưới để xác minh quyền sở hữu email và thiết lập mật khẩu đăng nhập lần đầu.",
        f"Liên kết có hiệu lực trong {ttl} và chỉ dùng được một lần. Thư không chứa mật khẩu tạm thời.",
    ]
    footer = "Nếu bạn không mong đợi tài khoản này, hãy bỏ qua thư; tài khoản sẽ không được kích hoạt."
    subject = f"Kích hoạt tài khoản {brand} của bạn"
    text = "\n\n".join([*paragraphs, f"Kích hoạt tài khoản: {link}", footer])
    return OutgoingEmail(
        to=to,
        subject=subject,
        html=_layout(
            heading="Kích hoạt tài khoản",
            paragraphs=paragraphs,
            button=("Kích hoạt tài khoản", link),
            footer=footer,
        ),
        text=text,
        category="account_activation",
    )


def password_changed_email(*, to: str, login_url: str) -> OutgoingEmail:
    brand = brand_name()
    paragraphs = [
        "Mật khẩu tài khoản gắn với địa chỉ email này vừa được thay đổi thành công.",
        "Nếu chính bạn thực hiện, bạn không cần làm gì thêm.",
        "Nếu không phải bạn, hãy dùng chức năng Quên mật khẩu ngay để đặt mật khẩu mới, "
        "hoặc liên hệ giáo viên/quản trị viên để được hỗ trợ.",
    ]
    footer = "Đây là thư thông báo bảo mật tự động. Thư không chứa mật khẩu của bạn."
    subject = f"Mật khẩu tài khoản {brand} đã được thay đổi"
    text = "\n\n".join([*paragraphs, f"Đăng nhập: {login_url}", footer])
    return OutgoingEmail(
        to=to,
        subject=subject,
        html=_layout(heading="Mật khẩu đã được thay đổi", paragraphs=paragraphs, button=("Mở trang đăng nhập", login_url),
                     footer=footer),
        text=text,
        category="password_changed",
    )
