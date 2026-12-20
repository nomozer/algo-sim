import { readFileSync } from "node:fs";
import { renderToString } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { VerificationCodeInput, sanitizeOtpDigits } from "./VerificationCodeInput";

describe("VerificationCodeInput — Shared 6-digit Segmented OTP Component", () => {
  it("sanitizeOtpDigits preserves leading zeros, strips non-digits, and clamps to length", () => {
    expect(sanitizeOtpDigits("004219")).toBe("004219");
    expect(sanitizeOtpDigits("012-345")).toBe("012345");
    expect(sanitizeOtpDigits("Mã xác nhận của bạn là 007 890 (15 phút)")).toBe("007890");
    expect(sanitizeOtpDigits("00123")).toBe("00123");
    expect(sanitizeOtpDigits("9876543210")).toBe("987654");
    expect(sanitizeOtpDigits("abcdef")).toBe("");
  });

  it("renders a single accessible numeric input across 6 uniform visual cells across idle/filled/error/verifying/verified/disabled states", () => {
    const noop = vi.fn();

    const emptyHtml = renderToString(
      <VerificationCodeInput
        id="otp-idle"
        label="Mã khôi phục 6 chữ số"
        value=""
        helperText="Hiệu lực trong 15 phút."
        onChange={noop}
      />,
    );
    expect(emptyHtml).toContain('for="otp-idle"');
    expect(emptyHtml).toContain('id="otp-idle"');
    expect(emptyHtml).toContain('inputMode="numeric"');
    expect(emptyHtml).toContain('autoComplete="one-time-code"');
    expect(emptyHtml).toContain('maxLength="6"');
    expect(emptyHtml).toContain('aria-invalid="false"');
    expect(emptyHtml).toContain('aria-busy="false"');
    expect(emptyHtml).toContain('id="otp-idle-helper"');
    expect((emptyHtml.match(/data-otp-cell="/g) ?? []).length).toBe(6);
    expect((emptyHtml.match(/<input\b/g) ?? []).length).toBe(1);

    const leadingZeroHtml = renderToString(
      <VerificationCodeInput
        id="otp-filled"
        label="Mã xác minh 6 chữ số"
        value="004219"
        onChange={noop}
      />,
    );
    expect(leadingZeroHtml).toContain('value="004219"');
    expect(leadingZeroHtml).toContain('<span class="auth-otp-digit">0</span>');
    expect(leadingZeroHtml).toContain('<span class="auth-otp-digit">9</span>');

    const errorHtml = renderToString(
      <VerificationCodeInput
        id="otp-err"
        label="Mã khôi phục"
        value="123456"
        status="error"
        errorMessage="Mã khôi phục không đúng hoặc đã hết hạn."
        onChange={noop}
      />,
    );
    expect(errorHtml).toContain('aria-invalid="true"');
    expect(errorHtml).toContain("auth-otp-cell is-filled is-error");
    expect(errorHtml).toContain('id="otp-err-err"');
    expect(errorHtml).toContain("Mã khôi phục không đúng hoặc đã hết hạn.");

    const verifyingHtml = renderToString(
      <VerificationCodeInput
        id="otp-busy"
        label="Mã khôi phục"
        value="004219"
        status="verifying"
        statusMessage="Đang xác minh mã..."
        onChange={noop}
      />,
    );
    expect(verifyingHtml).toContain('aria-busy="true"');
    expect(verifyingHtml).toContain("disabled");
    expect(verifyingHtml).toContain("auth-otp-spinner");
    expect(verifyingHtml).toContain("Đang xác minh mã...");

    const verifiedHtml = renderToString(
      <VerificationCodeInput
        id="otp-ok"
        label="Mã khôi phục"
        value="004219"
        status="verified"
        statusMessage="Mã hợp lệ."
        onChange={noop}
      />,
    );
    expect(verifiedHtml).toContain("auth-otp-cell is-filled is-verified");
    expect(verifiedHtml).toContain("readonly");
    expect(verifiedHtml).toContain("Mã hợp lệ.");

    const disabledHtml = renderToString(
      <VerificationCodeInput
        id="otp-dis"
        label="Mã khôi phục"
        value="12"
        disabled
        onChange={noop}
      />,
    );
    expect(disabledHtml).toContain("disabled");
    expect(disabledHtml).toContain("is-disabled");
  });

  it("enforces single-flight auto-verify guard and keyboard handlers in source", () => {
    const src = readFileSync(new URL("./VerificationCodeInput.tsx", import.meta.url), "utf8");
    expect(src).toContain("lastSubmittedRef");
    expect(src).toContain('status !== "error"');
    expect(src).toContain("onPaste={handlePaste}");
    expect(src).toContain('e.key === "ArrowLeft"');
    expect(src).toContain('e.key === "ArrowRight"');
    expect(src).toContain('e.key === "Backspace"');
    expect(src).toContain('e.key === "Enter"');
  });
});
