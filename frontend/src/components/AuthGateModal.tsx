import { BRAND_NAME } from "../branding";
import { useEffect, useRef, useState } from "react";
import { useAuthStore, type Role } from "../state/auth";
import { useAppStore } from "../state/store";
import { useDialogFocusTrap } from "../utils/use-dialog-focus-trap";

/* ── AuthGate Modal (Guest Trial Limit & Must-Change-Password Guard) ────── */

export function AuthGate() {
  const mode = useAuthStore((s) => s.authGate);
  const busy = useAuthStore((s) => s.busy);
  const error = useAuthStore((s) => s.error);
  const login = useAuthStore((s) => s.login);
  const register = useAuthStore((s) => s.register);
  const close = useAuthStore((s) => s.closeAuthGate);
  const open = useAuthStore((s) => s.openAuthGate);

  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>("student");
  const [teacherCode, setTeacherCode] = useState("");
  const mountedRef = useRef(true);
  const submitBusyRef = useRef(false);
  const dialogRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    setPassword("");
    setTeacherCode("");
  }, [mode]);

  useDialogFocusTrap({
    open: Boolean(mode),
    containerRef: dialogRef,
    closeOnEscape: false,
  });

  useEffect(() => {
    if (!mode) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        close();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mode, close]);

  if (!mode) return null;
  const isRegister = mode === "register";

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy || submitBusyRef.current || useAuthStore.getState().busy) return;
    submitBusyRef.current = true;
    try {
      if (isRegister) {
        const ok = await register({
          email,
          displayName: name,
          password,
          role: role === "admin" ? "student" : role,
          teacherCode: role === "teacher" ? teacherCode : undefined,
        });
        if (!mountedRef.current) return;
        const authState = useAuthStore.getState();
        const curUser = authState.user;
        const verStatus = authState.lastVerificationStatus;
        if (
          ok &&
          curUser &&
          curUser.role !== "admin" &&
          !curUser.emailVerified &&
          (verStatus === "queued" || verStatus === "pending")
        ) {
          useAppStore.getState().setView("verify");
        }
      } else {
        const ok = await login(email, password);
        if (!mountedRef.current) return;
        const authState = useAuthStore.getState();
        const curUser = authState.user;
        if (!ok || !curUser) return;
        if (curUser.mustChangePassword) {
          useAppStore.getState().setView("reset");
          return;
        }
        const verStatus = authState.lastVerificationStatus;
        if (
          curUser.role !== "admin" &&
          !curUser.emailVerified &&
          (verStatus === "queued" || verStatus === "pending")
        ) {
          useAppStore.getState().setView("verify");
          return;
        }
        if (curUser.role === "admin") {
          useAppStore.getState().setView("admin");
        }
      }
    } finally {
      submitBusyRef.current = false;
    }
  };

  return (
    <div
      ref={dialogRef}
      className="auth-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={isRegister ? "Đăng ký tài khoản" : "Đăng nhập"}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div className="auth-card">
        <div className="auth-head">
          <h2 className="auth-title">{isRegister ? "Tạo tài khoản" : "Đăng nhập"}</h2>
          <button
            type="button"
            className="auth-close"
            onClick={close}
            aria-label="Đóng"
          >
            ×
          </button>
        </div>

        <form className="auth-form" onSubmit={(e) => void submit(e)}>
          {isRegister && (
            <label className="auth-field">
              <span>Tên hiển thị</span>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                autoComplete="name"
                required
                placeholder="Nhập tên của bạn"
              />
            </label>
          )}
          <label className="auth-field">
            <span>{isRegister ? "Email" : "Email hoặc tên đăng nhập"}</span>
            <input
              type={isRegister ? "email" : "text"}
              inputMode="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete={isRegister ? "email" : "username"}
              required
              placeholder={isRegister ? "Nhập địa chỉ email" : "Nhập email hoặc tên đăng nhập"}
            />
          </label>
          <label className="auth-field">
            <span>Mật khẩu</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={isRegister ? "new-password" : "current-password"}
              required
              minLength={8}
              placeholder={isRegister ? "Tạo mật khẩu" : "Nhập mật khẩu"}
            />
          </label>

          {isRegister && (
            <fieldset className="auth-roles">
              <legend>{`Em/thầy cô dùng ${BRAND_NAME} với vai trò`}</legend>
              <label className="auth-role">
                <input
                  type="radio"
                  name="role"
                  checked={role === "student"}
                  onChange={() => setRole("student")}
                />
                <span>Học sinh</span>
              </label>
              <label className="auth-role">
                <input
                  type="radio"
                  name="role"
                  checked={role === "teacher"}
                  onChange={() => setRole("teacher")}
                />
                <span>Giáo viên</span>
              </label>
            </fieldset>
          )}

          {isRegister && role === "teacher" && (
            <label className="auth-field">
              <span>Mã giáo viên</span>
              <input
                value={teacherCode}
                onChange={(e) => setTeacherCode(e.target.value)}
                placeholder="Mã do nhà trường cấp"
              />
              <small className="auth-hint">
                Tài khoản giáo viên cần mã mời từ người quản trị hệ thống.
              </small>
            </label>
          )}

          {error && (
            <p className="auth-error" role="alert">
              {error}
            </p>
          )}

          <button type="submit" className="btn-primary auth-submit" disabled={busy}>
            {busy ? "Đang xử lý…" : isRegister ? "Tạo tài khoản" : "Đăng nhập"}
          </button>
        </form>

        <p className="auth-swap">
          {isRegister ? "Đã có tài khoản? " : "Chưa có tài khoản? "}
          <button
            type="button"
            className="link-button"
            onClick={() => open(isRegister ? "login" : "register")}
          >
            {isRegister ? "Đăng nhập" : "Đăng ký"}
          </button>
          {!isRegister && (
            <>
              {" · "}
              <button
                type="button"
                className="link-button"
                id="btn-auth-gate-forgot"
                onClick={() => {
                  close();
                  useAppStore.getState().setView("forgot");
                }}
              >
                Quên mật khẩu?
              </button>
            </>
          )}
        </p>
      </div>
    </div>
  );
}


export default AuthGate;
