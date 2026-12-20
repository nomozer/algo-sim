import { useEffect, useId, useRef, useState } from "react";
import { AuthInlineAlertIcon } from "./auth-shared";

export type OtpInputStatus = "idle" | "error" | "verifying" | "verified";

export interface VerificationCodeInputProps {
  id: string;
  label: string;
  value: string;
  onChange: (nextCode: string) => void;
  onComplete?: (code: string) => void;
  status?: OtpInputStatus;
  errorMessage?: string;
  helperText?: string;
  statusMessage?: string;
  disabled?: boolean;
  autoFocus?: boolean;
  length?: number;
  resetTrigger?: number;
  describedByExtra?: string;
  ariaLabel?: string;
}

/** Sanitize OTP text strictly to ASCII digits `[0-9]`, preserving leading zeros up to `length`. */
export function sanitizeOtpDigits(raw: string, length = 6): string {
  return raw.replace(/[^0-9]/g, "").slice(0, length);
}

/**
 * Shared accessible 6-cell segmented OTP input.
 *
 * Uses ONE underlying `<input inputMode="numeric" autoComplete="one-time-code">`
 * rendered visually across 6 uniform cells so mobile OS SMS/email OTP autofill,
 * screen readers, leading zeros, paste, and keyboard navigation work reliably.
 */
export function VerificationCodeInput({
  id,
  label,
  value,
  onChange,
  onComplete,
  status = "idle",
  errorMessage,
  helperText,
  statusMessage,
  disabled = false,
  autoFocus = false,
  length = 6,
  resetTrigger = 0,
  describedByExtra,
  ariaLabel,
}: VerificationCodeInputProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const onCompleteRef = useRef(onComplete);
  onCompleteRef.current = onComplete;

  const lastSubmittedRef = useRef<string>("");
  const lastResetRef = useRef<number>(resetTrigger);
  const [focused, setFocused] = useState(false);
  const [caretPos, setCaretPos] = useState(0);

  const uid = useId();
  const errId = `${id}-err`;
  const helperId = `${id}-helper`;
  const statusId = `${id}-status`;

  const normalized = sanitizeOtpDigits(value, length);
  const isError = status === "error";
  const isVerifying = status === "verifying";
  const isVerified = status === "verified";
  const isDisabled = disabled || isVerifying;

  if (lastResetRef.current !== resetTrigger) {
    lastResetRef.current = resetTrigger;
    lastSubmittedRef.current = "";
  }

  useEffect(() => {
    if (!autoFocus || isDisabled || isVerified) return;
    if (typeof document === "undefined") return;
    const raf = window.requestAnimationFrame(() => {
      inputRef.current?.focus();
    });
    return () => window.cancelAnimationFrame(raf);
  }, [autoFocus, isDisabled, isVerified]);

  useEffect(() => {
    if (normalized.length < length) {
      lastSubmittedRef.current = "";
      return;
    }
    if (
      normalized.length === length &&
      !disabled &&
      status !== "verifying" &&
      status !== "verified" &&
      status !== "error" &&
      lastSubmittedRef.current !== normalized
    ) {
      lastSubmittedRef.current = normalized;
      onCompleteRef.current?.(normalized);
    }
  }, [normalized, length, disabled, status]);

  const syncCaret = () => {
    const el = inputRef.current;
    if (!el) return;
    const rawPos = el.selectionStart ?? normalized.length;
    setCaretPos(Math.max(0, Math.min(length - 1, rawPos)));
  };

  const applyValue = (nextRaw: string) => {
    const nextDigits = sanitizeOtpDigits(nextRaw, length);
    if (nextDigits.length < length) {
      lastSubmittedRef.current = "";
    }
    onChange(nextDigits);
    const nextPos = Math.min(length - 1, nextDigits.length);
    setCaretPos(nextPos);
    if (typeof window !== "undefined") {
      window.requestAnimationFrame(() => {
        const el = inputRef.current;
        if (el && document.activeElement === el) {
          try {
            const p = Math.min(nextDigits.length, el.value.length);
            el.setSelectionRange(p, p);
          } catch {
            /* ignore selection errors in non-DOM runtimes */
          }
        }
      });
    }
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (isDisabled || isVerified) return;
    const pasted = sanitizeOtpDigits(e.clipboardData.getData("text") || "", length);
    if (!pasted) return;
    const el = inputRef.current;
    const start = Math.min(el?.selectionStart ?? normalized.length, normalized.length);
    const end = Math.min(el?.selectionEnd ?? start, normalized.length);
    let combined: string;
    if (pasted.length === length) {
      combined = pasted;
    } else if (start !== end) {
      combined = sanitizeOtpDigits(normalized.slice(0, start) + pasted + normalized.slice(end), length);
    } else if (normalized.length === 0) {
      combined = pasted;
    } else {
      combined = sanitizeOtpDigits(normalized.slice(0, start) + pasted + normalized.slice(start), length);
    }
    applyValue(combined);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (isDisabled || isVerified) return;
    const el = inputRef.current;
    const len = normalized.length;
    const selStart = el?.selectionStart ?? len;
    const selEnd = el?.selectionEnd ?? selStart;

    if (e.key === "ArrowLeft") {
      e.preventDefault();
      const target = Math.max(0, selStart - 1);
      el?.setSelectionRange(target, target);
      setCaretPos(Math.min(length - 1, target));
      return;
    }
    if (e.key === "ArrowRight") {
      e.preventDefault();
      const target = Math.min(len, selStart + 1);
      el?.setSelectionRange(target, target);
      setCaretPos(Math.min(length - 1, target));
      return;
    }
    if (e.key === "Home") {
      e.preventDefault();
      el?.setSelectionRange(0, 0);
      setCaretPos(0);
      return;
    }
    if (e.key === "End") {
      e.preventDefault();
      el?.setSelectionRange(len, len);
      setCaretPos(Math.min(length - 1, len));
      return;
    }
    if (e.key === "Backspace" && selStart === selEnd && selStart === 0 && len > 0) {
      return;
    }
    if (e.key === "Enter" && len === length && !isError && lastSubmittedRef.current !== normalized) {
      e.preventDefault();
      lastSubmittedRef.current = normalized;
      onCompleteRef.current?.(normalized);
    }
  };

  const handlePointerFocus = (e: React.MouseEvent<HTMLInputElement>) => {
    const el = inputRef.current;
    if (!el || isDisabled || isVerified) return;
    el.focus();
    const rect = el.getBoundingClientRect();
    if (rect.width > 0) {
      const ratio = Math.max(0, Math.min(0.999, (e.clientX - rect.left) / rect.width));
      const clickedIndex = Math.floor(ratio * length);
      const targetPos = Math.min(clickedIndex, normalized.length);
      window.requestAnimationFrame(() => {
        try {
          el.setSelectionRange(targetPos, targetPos);
        } catch {
          /* ignore */
        }
        setCaretPos(Math.min(length - 1, targetPos));
      });
    }
  };

  const describedBy = [
    helperText ? helperId : "",
    isError && errorMessage ? errId : "",
    (isVerifying || isVerified) && statusMessage ? statusId : "",
    describedByExtra || "",
  ]
    .filter(Boolean)
    .join(" ");

  const activeCell = focused && !isDisabled && !isVerified
    ? Math.max(0, Math.min(length - 1, caretPos, normalized.length))
    : -1;

  return (
    <div className="auth-otp-field" data-otp-root={uid}>
      <label className="auth-label" htmlFor={id}>
        {label}
      </label>

      <div
        className={`auth-otp-wrap${isError ? " is-error" : ""}${isVerifying ? " is-verifying" : ""}${isVerified ? " is-verified" : ""}`}
      >
        <input
          ref={inputRef}
          id={id}
          type="text"
          inputMode="numeric"
          pattern="[0-9]*"
          autoComplete="one-time-code"
          enterKeyHint="done"
          maxLength={length}
          className="auth-otp-native-input"
          value={normalized}
          disabled={isDisabled}
          readOnly={isVerified}
          aria-label={ariaLabel || label}
          aria-invalid={isError}
          aria-busy={isVerifying}
          aria-describedby={describedBy || undefined}
          onChange={(e) => applyValue(e.target.value)}
          onPaste={handlePaste}
          onKeyDown={handleKeyDown}
          onKeyUp={syncCaret}
          onSelect={syncCaret}
          onMouseDown={handlePointerFocus}
          onFocus={() => {
            setFocused(true);
            const len = normalized.length;
            setCaretPos(Math.min(length - 1, len));
            if (typeof window !== "undefined") {
              window.requestAnimationFrame(() => {
                try {
                  inputRef.current?.setSelectionRange(len, len);
                } catch {
                  /* ignore */
                }
              });
            }
          }}
          onBlur={() => setFocused(false)}
        />

        <div className="auth-otp-grid" aria-hidden="true">
          {Array.from({ length }, (_, idx) => {
            const digit = normalized[idx] ?? "";
            const isCellActive = idx === activeCell;
            const cls = [
              "auth-otp-cell",
              digit ? "is-filled" : "",
              isCellActive ? "is-active" : "",
              isError ? "is-error" : "",
              isVerifying ? "is-verifying" : "",
              isVerified ? "is-verified" : "",
              isDisabled ? "is-disabled" : "",
            ]
              .filter(Boolean)
              .join(" ");
            return (
              <div key={idx} className={cls} data-otp-cell={idx}>
                {digit ? (
                  <span className="auth-otp-digit">{digit}</span>
                ) : isCellActive ? (
                  <span className="auth-otp-caret" />
                ) : null}
              </div>
            );
          })}
        </div>
      </div>

      {(isVerifying || isVerified) && statusMessage && (
        <div
          className={`auth-otp-status-row${isVerifying ? " is-verifying" : ""}${isVerified ? " is-verified" : ""}`}
          id={statusId}
          role="status"
          aria-live="polite"
        >
          {isVerifying && <span className="auth-otp-spinner" aria-hidden="true" />}
          <span>{statusMessage}</span>
        </div>
      )}

      {helperText && (
        <p className="auth-otp-helper" id={helperId}>
          {helperText}
        </p>
      )}

      <div
        className={`field-inline-error${isError && errorMessage ? " visible" : ""}`}
        id={errId}
        role="alert"
      >
        {isError && errorMessage && <AuthInlineAlertIcon />}
        <span>{isError && errorMessage ? errorMessage : ""}</span>
      </div>
    </div>
  );
}

export default VerificationCodeInput;
