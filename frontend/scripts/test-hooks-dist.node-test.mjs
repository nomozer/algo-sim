import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { assertDistHasTestHooks, assertProvenanceHasTestHooks } from "./test-hooks-dist.mjs";

const dist = (prov) => {
  const d = mkdtempSync(join(tmpdir(), "hooks-"));
  if (prov !== undefined) writeFileSync(join(d, "build-provenance.json"), JSON.stringify(prov));
  return d;
};

test("a build that exposes the hooks passes", () => {
  assert.equal(assertDistHasTestHooks(dist({ test_hooks: true })).test_hooks, true);
});

test("a plain production build is refused with the rebuild instruction", () => {
  assert.throws(() => assertDistHasTestHooks(dist({ test_hooks: false })), /DIST_KHONG_CO_MOC_DO.*VITE_ENABLE_TEST_HOOKS=1/);
});

test("a build from before the field (no test_hooks) is refused, not assumed", () => {
  assert.throws(() => assertDistHasTestHooks(dist({ schema_version: "frontend-build-provenance/1" })), /DIST_KHONG_CO_MOC_DO/);
});

test("a missing provenance file is refused", () => {
  assert.throws(() => assertDistHasTestHooks(dist(undefined)), /THIEU_BUILD_PROVENANCE/);
  assert.throws(() => assertProvenanceHasTestHooks(null, "x"), /THIEU_BUILD_PROVENANCE/);
});
