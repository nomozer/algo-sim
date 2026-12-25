import { afterEach, expect, it, vi } from "vitest";
import { fetchHealth } from "../llm/client";
import { useAuthStore } from "./auth";
import { fetchServerHistoryWithStatus } from "./history";
import { usePersonalLibraryStore } from "./library";
import { fetchPublicSharedSnapshot } from "./sharing";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

/** A server that accepts the request and never answers. */
function silentServer() {
  const clock = new AbortController();
  vi.spyOn(AbortSignal, "timeout").mockReturnValue(clock.signal);
  vi.stubGlobal(
    "fetch",
    vi.fn(
      (_url: string, init?: RequestInit) =>
        new Promise((_ok, fail) => {
          init?.signal?.addEventListener("abort", () => fail(init.signal?.reason));
        }),
    ),
  );
  return () => clock.abort(new DOMException("timeout", "TimeoutError"));
}

it.each([
  ["shared link", () => fetchPublicSharedSnapshot("x"), (r: unknown) => (r as { ok: boolean }).ok === false],
  ["history", () => fetchServerHistoryWithStatus(new AbortController().signal), (r: unknown) => (r as { status: string }).status === "network"],
  ["saved item", () => usePersonalLibraryStore.getState().openSavedSimulation(1), (r: unknown) => (r as { ok: boolean }).ok === false],
  ["server health", () => fetchHealth(true), (r: unknown) => r === null],
  [
    "saved library",
    async () => {
      useAuthStore.setState({ user: { id: 1, role: "student" } as never });
      await usePersonalLibraryStore.getState().fetchSavedLibrary();
      return usePersonalLibraryStore.getState().status;
    },
    (r: unknown) => r === "error",
  ],
])("%s stops waiting for a server that never answers", async (_name, load, isError) => {
  const timeUp = silentServer();
  const result = load();
  await Promise.resolve();
  timeUp();
  expect(isError(await result)).toBe(true);
}, 2_000);

it("a reply without a list is an error with the saved items kept, never an empty library", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => new Response("<html></html>", { status: 200, headers: { "Content-Type": "text/html" } })));
  useAuthStore.setState({ user: { id: 1, role: "student" } as never });
  const kept = [{ id: 7 }] as never;
  usePersonalLibraryStore.setState({ items: kept, status: "ready" });
  await usePersonalLibraryStore.getState().fetchSavedLibrary();
  expect(usePersonalLibraryStore.getState()).toMatchObject({ status: "error", items: kept });
});

it("no answer about the session is told apart from a guest", async () => {
  useAuthStore.setState({ user: null, resolved: false, unreachable: false });
  vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch"); }));
  await useAuthStore.getState().refresh();
  expect(useAuthStore.getState()).toMatchObject({ resolved: true, unreachable: true });
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ user: null }), { status: 200 })));
  await useAuthStore.getState().refresh();
  expect(useAuthStore.getState()).toMatchObject({ user: null, unreachable: false });
});
