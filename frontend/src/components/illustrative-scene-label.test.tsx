import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  docPhanHoiHybrid,
  hybridViewCua,
  kiemHybridView,
} from "../simulations/domains/geometry/hybrid-preview-adapter";
import { certifiedHybridGivenDimensions } from "../simulations/domains/geometry/scene3d-model";

/**
 * Internal `route_d.scene_configuration` contract guard: non-unique illustrative configurations keep
 * validated metadata on the view, never promote internal scale/height defaults into stated problem givens,
 * and reject malformed or self-promoted labels fail-closed (without mounting a canvas top warning banner).
 */
const rows = JSON.parse(readFileSync(resolve(__dirname, "../../../tests/fixtures/geometry/integration/hybrid-disabled-integration/results/adapter4-consumer-after-review/adapter4-frontend-fixtures.json"), "utf8")).fixtures;
const base = () => structuredClone({ ...rows[0], schema_version: rows[0].route_d.schema_version });
const CFG = {
  unique: false, kind: "HEIGHT_INVARIANT_ILLUSTRATIVE", free_parameter: "height", free_for: ["S"],
  illustrative_h2: "1", invariance_certificate: { method: "rational_function_identity_in_h2", max_degree: 3 },
};

describe("Adapter /4 illustrative (non-unique) scene metadata contract", () => {
  it("unique scenes omit scene_configuration", () => {
    const r = docPhanHoiHybrid(base());
    expect(r.ok).toBe(true);
    if (!r.ok) return;
    expect(hybridViewCua(r.envelope)?.scene_configuration).toBeUndefined();
  });

  it("keeps HEIGHT_INVARIANT_ILLUSTRATIVE metadata validated on the view", () => {
    const raw = base();
    raw.route_d.scene_configuration = structuredClone(CFG);
    const r = docPhanHoiHybrid(raw);
    expect(r.ok).toBe(true);
    if (!r.ok) return;
    const view = hybridViewCua(r.envelope)!;
    expect(view.scene_configuration).toMatchObject({ unique: false, kind: "HEIGHT_INVARIANT_ILLUSTRATIVE" });
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
  });

  it("keeps SIMILARITY_SCALE_ILLUSTRATIVE metadata without promoting internal scale to given dimensions", () => {
    const raw = base();
    raw.route_d.source_provenance = [];
    raw.route_d.scene_configuration = { unique: false, kind: "SIMILARITY_SCALE_ILLUSTRATIVE", free_parameter: "scale",
      free_for: ["AB"], source_length_supplied: false, scale_origin: "INTERNAL_CONSTRUCTION_CONVENTION" };
    const r = docPhanHoiHybrid(raw);
    if (!r.ok) throw new Error(r.reason);
    const view = hybridViewCua(r.envelope)!;
    expect(view.scene_configuration).toMatchObject({ unique: false, kind: "SIMILARITY_SCALE_ILLUSTRATIVE" });
    expect(certifiedHybridGivenDimensions(r.envelope.scene3d as any)).toEqual([]);
  });

  it("keeps TARGET_INVARIANT_ILLUSTRATIVE metadata validated", () => {
    const raw = base();
    raw.route_d.scene_configuration = { unique: false, kind: "TARGET_INVARIANT_ILLUSTRATIVE", free_parameter: "shape",
      free_for: ["AB", "BC"], source_length_supplied: false };
    const r = docPhanHoiHybrid(raw);
    if (!r.ok) throw new Error(r.reason);
    const view = hybridViewCua(r.envelope)!;
    expect(view.scene_configuration).toMatchObject({ unique: false, kind: "TARGET_INVARIANT_ILLUSTRATIVE" });
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
  });

  it.each([
    ["claims unique", (c: any) => { c.unique = true; }],
    ["unknown kind", (c: any) => { c.kind = "GUESSED_HEIGHT"; }],
    ["free_for not strings", (c: any) => { c.free_for = [1]; }],
    ["missing free_parameter", (c: any) => { delete c.free_parameter; }],
  ])("rejects a malformed label: %s", (_, mutate) => {
    const raw = base();
    raw.route_d.scene_configuration = structuredClone(CFG);
    (mutate as (c: any) => void)(raw.route_d.scene_configuration);
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  it("re-validates a stored view: a label promoted to unique after the fact is rejected", () => {
    const raw = base();
    raw.route_d.scene_configuration = structuredClone(CFG);
    const r = docPhanHoiHybrid(raw);
    if (!r.ok) throw new Error(r.reason);
    const view = structuredClone(hybridViewCua(r.envelope)) as any;
    view.scene_configuration.unique = true;
    expect(kiemHybridView(view, raw.envelope.scene3d)).not.toBeNull();
  });
});
