import { describe, expect, it } from "vitest";
import { SimulationApiError, isAiAvailable, type ServerHealth } from "../llm/client";
import { describeComposerError } from "./ProblemInput";

// /api/health under HYBRID_ROUTE_MODE=local-only-scoped without GEMINI_API_KEY (backend/app/main.py::health).
const localReady: ServerHealth = {
  ok: true,
  hasKey: false,
  cachedProblems: 0,
  routeMode: "local-only-scoped",
  localOnlyMode: true,
  localSlmReady: true,
  localSlmModel: "qwen3-0.6b-axo-v9-q4_k_m",
  aiAvailable: true,
};
const localMissing: ServerHealth = { ...localReady, localSlmReady: false, aiAvailable: false };
const cloudNoKey: ServerHealth = { ok: true, hasKey: false, cachedProblems: 0 };

function serviceUnavailable(message: string) {
  return new SimulationApiError({ kind: "http", code: "SERVICE_UNAVAILABLE", status: 503, message }).toContract();
}

describe("local-only keyless UX", () => {
  it("treats a ready local model as available without a cloud key", () => {
    expect(isAiAvailable(localReady)).toBe(true);
    expect(isAiAvailable(localMissing)).toBe(false);
    expect(isAiAvailable(cloudNoKey)).toBe(false);
    expect(isAiAvailable({ ok: true, hasKey: true, cachedProblems: 0 })).toBe(true);
  });

  it("does not show a missing-key notice when the local model is ready", () => {
    const shown = describeComposerError("Không kết nối được máy chủ phân tích.", localReady);
    expect(shown?.title).toBe("Không kết nối được máy chủ");
    expect(JSON.stringify(shown)).not.toMatch(/khóa|API key|Gemini/i);
  });

  it("shows the server's local-model message with accurate server-side wording (never 'trên máy' or cloud-key text)", () => {
    const msg =
      "Mô hình đọc đề trên máy chủ chưa được nạp đầy đủ hoặc chưa sẵn sàng. Bạn vẫn có thể xem các bài mô phỏng mẫu.";
    const shown = describeComposerError(msg, localMissing, serviceUnavailable(msg));
    expect(shown?.title).toBe("Bộ đọc đề trên máy chủ chưa sẵn sàng");
    expect(shown?.description).toBe(msg);
    expect(JSON.stringify(shown)).not.toMatch(/kết nối AI|khóa|API key|Gemini|MODEL_|LOCAL_SLM/i);
    expect(shown?.title).not.toMatch(/trên máy(?![\s\u00a0]+chủ)/i);
  });

  it("distinguishes LOCAL_SLM_BUSY, LOCAL_SLM_TIMEOUT, gateway 502/503, and maintenance with zero duplicated title/body", () => {
    const busy = describeComposerError(
      "Bộ đọc đề trên máy chủ đang bận xử lý yêu cầu khác.",
      localReady,
      new SimulationApiError({
        kind: "http",
        code: "SERVICE_UNAVAILABLE",
        status: 503,
        reasonCode: "LOCAL_SLM_BUSY",
        message: "Bộ đọc đề trên máy chủ đang bận xử lý yêu cầu khác.",
      }).toContract(),
    );
    expect(busy?.title).toBe("Máy chủ phân tích đang bận");
    expect(busy?.title).not.toBe(busy?.description);

    const timeout = describeComposerError(
      "Quá trình đọc đề trên máy chủ vượt quá thời gian chờ.",
      localReady,
      new SimulationApiError({
        kind: "http",
        code: "TIMEOUT",
        status: 504,
        reasonCode: "LOCAL_SLM_TIMEOUT",
        message: "Quá trình đọc đề trên máy chủ vượt quá thời gian chờ.",
      }).toContract(),
    );
    expect(timeout?.title).toBe("Yêu cầu quá thời gian chờ");
    expect(timeout?.title).not.toBe(timeout?.description);

    const gateway502 = describeComposerError(
      "Tạm thời chưa thể dựng hình",
      localReady,
      new SimulationApiError({
        kind: "http",
        code: "SERVICE_UNAVAILABLE",
        status: 502,
        reasonCode: "BACKEND_ENDPOINT_UNAVAILABLE",
        message: "Tạm thời chưa thể dựng hình",
      }).toContract(),
    );
    expect(gateway502?.title).toBe("Tạm thời chưa thể dựng hình");
    expect(gateway502?.description).not.toBe(gateway502?.title);
    expect(gateway502?.description).toContain("vẫn được giữ nguyên");

    const maintenance = describeComposerError(
      "Hệ thống đang bảo trì",
      localReady,
      new SimulationApiError({
        kind: "http",
        code: "MAINTENANCE_MODE",
        status: 503,
        message: "Hệ thống đang bảo trì",
      }).toContract(),
    );
    expect(maintenance?.title).toBe("Hệ thống đang bảo trì");
    expect(maintenance?.description).not.toBe(maintenance?.title);
  });

  it("keeps the cloud wording in live mode", () => {
    const shown = describeComposerError("x", cloudNoKey, serviceUnavailable("Thiếu khóa (503)."));
    expect(shown?.title).toBe("Dịch vụ phân tích đề hiện chưa sẵn sàng");
  });
});
