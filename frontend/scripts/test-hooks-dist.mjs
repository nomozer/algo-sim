/**
 * test-hooks-dist.mjs — ONE check, shared by every browser script that drives the store through
 * `window.__ALGO_SIM_STORE__`: the served build must expose it.
 *
 * A production build exposes the store only when built with `VITE_ENABLE_TEST_HOOKS=1` (`vite.config.ts`, from
 * 2026-12-09); the build records that choice in `build-provenance.json` → `test_hooks`. Without this check a script
 * served a plain production `dist/` and then timed out or "passed" with nothing loaded.
 */
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

export const HUONG_DAN = "dựng lại với `VITE_ENABLE_TEST_HOOKS=1 npm run build` (hoặc trỏ --url vào `npm run dev`).";

/** Throws unless the provenance object says the build exposes the test hooks. */
export function assertProvenanceHasTestHooks(prov, where) {
  if (!prov || typeof prov !== "object") throw new Error(`THIEU_BUILD_PROVENANCE — ${where}: ${HUONG_DAN}`);
  if (prov.test_hooks !== true) {
    throw new Error(`DIST_KHONG_CO_MOC_DO — ${where} dựng không phơi \`__ALGO_SIM_STORE__\` (test_hooks=${prov.test_hooks}): ${HUONG_DAN}`);
  }
  return prov;
}

/** Check a build directory on disk. */
export function assertDistHasTestHooks(distDir) {
  const p = join(distDir, "build-provenance.json");
  const prov = existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
  return assertProvenanceHasTestHooks(prov, p);
}

/** Check a running server (dev or preview) by URL. */
export async function assertUrlHasTestHooks(url) {
  const where = new URL("/build-provenance.json", url).href;
  let prov = null;
  try {
    const r = await fetch(where);
    if (r.ok) prov = await r.json();
  } catch {
    prov = null;
  }
  return assertProvenanceHasTestHooks(prov, where);
}
