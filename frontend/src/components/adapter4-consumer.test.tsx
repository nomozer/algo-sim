import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { registerAllSimulations } from "../simulations";
import { useAppStore } from "../state/store";
import { docPhanHoiHybrid, hybridViewCua, kiemHybridView, cauCauHinhMinhHoa } from "../simulations/domains/geometry/hybrid-preview-adapter";
import { phanTichToanHocCuaCanh } from "../simulations/domains/geometry/scene3d-model";

const rows = JSON.parse(readFileSync(resolve(__dirname, "../../../docs/evaluation/geometry/runs/hybrid-disabled-integration/results/adapter4-consumer-after-review/adapter4-frontend-fixtures.json"), "utf8")).fixtures;
const response = (row = rows[0]) => structuredClone({ ...row, schema_version: row.route_d.schema_version });

describe("Adapter /4 offline consumer", () => {
  it.each(rows as any[])("consumes real engine fixture $id without changing geometry", (row) => {
    const raw = response(row);
    const result = docPhanHoiHybrid(raw);
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.envelope.scene3d).toEqual(raw.envelope.scene3d);
    const view = hybridViewCua(result.envelope)!;
    expect(view.adapter_version).toBe("hybrid-simulation-adapter/4");
    expect(view.answers).toHaveLength(Object.keys(raw.route_d.answers).length);
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
    registerAllSimulations();
    useAppStore.getState().loadEnvelope(result.envelope as any);
    expect(useAppStore.getState().active).not.toBeNull();
    expect(useAppStore.getState().analysisError).toBeNull();
  });

  it.each([
    ["source authority", (r: any) => { r.route_d.source_verification.authority = "legacy"; }],
    ["mixed wrapper", (r: any) => { r.schema_version = "hybrid-route-d-preview/1"; }],
    ["contract", (r: any) => { r.route_d.contract_version = "typed-fact-next/1"; }],
    ["adapter", (r: any) => { r.route_d.adapter_version = "hybrid-simulation-adapter/3"; }],
    ["unit", (r: any) => { r.route_d.length_unit = "b"; }],
    ["numeric binding", (r: any) => { r.route_d.answer_exact.g_ratio.coef = "7"; }],
    ["unpaired answer", (r: any) => { delete r.route_d.answers.g_ratio; }],
    ["closure", (r: any) => { r.route_d.sections[0].closure_certificate.verified = false; }],
    ["closure downgrade", (r: any) => { r.route_d.sections[0].boundary = null; r.route_d.sections[0].closure_certificate = null; }],
    ["empty vertices", (r: any) => { r.route_d.sections[0].boundary = null; r.route_d.sections[0].closure_certificate = null; r.route_d.sections[0].vertices = []; }],
    ["source edge", (r: any) => { r.route_d.sections[0].vertices[1].edge = ["A", "B"]; }],
    ["boundary", (r: any) => { r.route_d.sections[0].boundary.reverse(); r.route_d.sections[0].boundary.pop(); }],
    ["topology", (r: any) => { const p = r.envelope.scene3d.objects.find((o: any) => o.type === "section").polygon; [p[1], p[2]] = [p[2], p[1]]; }],
    ["provenance", (r: any) => { r.route_d.sections[0].vertices[0].provenance = "INVENTED"; }],
  ])("rejects mismatched %s", (_, mutate) => {
    const raw = response(); (mutate as (r: any) => void)(raw);
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  it("retains derived provenance without presenting it as a given", () => {
    const raw = response(rows.find((r: any) => r.id === "PARTIAL-1of2-construct"));
    const result = docPhanHoiHybrid(raw);
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    const view = hybridViewCua(result.envelope) as any;
    expect(view.sections[0].vertices.find((v: any) => v.label === "I")).toMatchObject({ provenance: "DERIVED_FRESH", stated: false });
    view.sections[0].vertices.find((v: any) => v.label === "I").stated = true;
    expect(kiemHybridView(view, raw.envelope.scene3d)).not.toBeNull();
  });

  it.each(["role", "notation", "display_group"])("rejects derived point promoted through %s", (field) => {
    const raw = response(rows.find((r: any) => r.id === "PARTIAL-1of2-construct"));
    const point = raw.envelope.scene3d.objects.find((o: any) => o.id === "I");
    point[field] = field === "display_group" ? ["given"] : field === "notation" ? "I" : "Điểm đề cho";
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  // Review MAJOR-1: provenance claims must agree with the scene point in both directions.
  it.each([
    ["derived → source named", "DERIVED_FRESH", (v: any) => { v.provenance = "SOURCE_NAMED"; v.stated = true; }],
    ["derived → stated unnamed, unstated", "DERIVED_FRESH", (v: any) => { v.provenance = "STATED_UNNAMED"; }],
    ["stated unnamed → unstated", "STATED_UNNAMED", (v: any) => { v.stated = false; }],
    ["source named → unstated", "SOURCE_NAMED", (v: any) => { v.stated = false; }],
    // Review round 2: the through-point is the plane's own named point, never an auxiliary or another intersection.
    ["derived → through point", "DERIVED_FRESH", (v: any) => { v.provenance = "THROUGH_POINT_REUSE"; v.stated = true; }],
    ["named intersection → through point", "SOURCE_NAMED", (v: any) => { v.provenance = "THROUGH_POINT_REUSE"; }],
  ])("rejects provenance relabel %s", (_, from, mutate) => {
    const row = rows.find((r: any) => r.route_d.sections.some((s: any) => s.vertices.some((v: any) => v.provenance === from)));
    const raw = response(row);
    (mutate as (v: any) => void)(raw.route_d.sections.flatMap((s: any) => s.vertices).find((v: any) => v.provenance === from));
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  // Review MAJOR-2: dropping the closure certificate is not a way into the plane-only exception.
  const haCapChungChi = (r: any) => { r.route_d.sections[0].boundary = null; r.route_d.sections[0].closure_certificate = null; };
  const khoiDanXuat = (r: any) => {
    const sec = r.envelope.scene3d.objects.find((o: any) => o.type === "section");
    return r.envelope.scene3d.objects.find((o: any) => o.type === "solid" && !sec.depends.includes(o.id));
  };
  it.each([
    ["derived solid without vertex_ids", (r: any) => { delete khoiDanXuat(r).vertex_ids; }],
    ["derived solid with a renamed vertex", (r: any) => { khoiDanXuat(r).vertex_ids[1] = "Qx"; }],
    ["derived solid removed", (r: any) => {
      const id = khoiDanXuat(r).id;
      r.envelope.scene3d.objects = r.envelope.scene3d.objects.filter((o: any) => o.id !== id);
    }],
  ])("rejects a certificate-less section with %s", (_, mutate) => {
    const raw = response(rows.find((r: any) => "g_res" in r.route_d.answers));
    haCapChungChi(raw); (mutate as (r: any) => void)(raw);
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  it("accepts the real plane-only section, which has no derived solid", () => {
    const row = rows.find((r: any) => r.route_d.sections.some((s: any) => s.closure_certificate === null));
    expect(row).toBeDefined();
    expect(docPhanHoiHybrid(response(row)).ok).toBe(true);
  });

  it("rejects a formation step showing an object the scene does not have", () => {
    const raw = response(); raw.envelope.scene3d.formation.steps[0].visible_ids.push("khong_co");
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  it("rejects an empty closure rule", () => {
    const raw = response(); raw.route_d.sections[0].closure_certificate.rule = "";
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  // Review MINOR: malformed scene shapes never make the boundary throw.
  it.each([
    ["section without depends", false, (r: any) => { delete r.envelope.scene3d.objects.find((o: any) => o.type === "section").depends; }],
    ["non-array edge indices", false, (r: any) => {
      const src = r.envelope.scene3d.objects.find((o: any) => o.type === "section").vertex_sources
        .find((x: any) => x.solid_edge_vertex_indices);
      src.solid_edge_vertex_indices = 3;
    }],
    // Off the section path: notation typing belongs to the general scene gate (`hopLeScene3D`), not to /4.
    ["numeric notation", true, (r: any) => { r.envelope.scene3d.objects.find((o: any) => o.type === "point3").notation = 7; }],
  ])("does not throw on %s", (_, ok, mutate) => {
    const raw = response(); (mutate as (r: any) => void)(raw);
    expect(() => docPhanHoiHybrid(raw)).not.toThrow();
    expect(docPhanHoiHybrid(raw).ok).toBe(ok);
  });

  // The 25 real refusals of this run (`hybrid-offline-consumer/results/fixtures.json`).
  const refusals = JSON.parse(readFileSync(resolve(__dirname, "../../../docs/evaluation/geometry/runs/hybrid-offline-consumer/results/fixtures.json"), "utf8"))
    .fixtures.filter((r: any) => r.route_d.status === "REFUSED");
  it("covers every refusal fixture of the offline consumer run", () => expect(refusals).toHaveLength(25));
  it.each(refusals as any[])("keeps refusal $id without a scene", (row) => {
    const result = docPhanHoiHybrid(structuredClone(row));
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.envelope.scene3d).toBeUndefined();
    expect(result.envelope.reason_code).toBe(row.route_d.refusal.code);
  });

  it("refuses a success scene attached to a refusal", () => {
    const raw = response();
    raw.route_d.status = "REFUSED";
    raw.route_d.refusal = { code: "SOURCE_OBJECT_MISMATCH" };
    raw.envelope.status = "unsupported";
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  it("preserves exact_symbolic alongside rounded/degree symbolic answers from output_policy", () => {
    const raw = response();
    const firstKey = Object.keys(raw.route_d.answers)[0];
    const origExact = raw.route_d.answers[firstKey];
    raw.route_d.answers[firstKey] = "4,7";
    raw.route_d.output_policy = {
      [firstKey]: {
        schema: "output-policy-entry/1",
        exact_symbolic: origExact,
        display_symbolic: "4,7",
        rounded_display: "4,7",
        rounding_digits: 1,
        decimal_separator: "comma",
      },
    };
    const result = docPhanHoiHybrid(raw);
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    const view = hybridViewCua(result.envelope)!;
    const ans = view.answers.find((a) => a.quantity_id === `kq_${firstKey}`)!;
    expect(ans.symbolic).toBe("4,7");
    expect(ans.exact_symbolic).toBe(origExact);
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
    const analysis = phanTichToanHocCuaCanh(raw.envelope.scene3d, view);
    const req = analysis.requestedResults.find((r) => r.id === `kq_${firstKey}`)!;
    expect(req.valueDisplay).toBe("4,7");
    expect(req.exactValueDisplay).toBe(origExact);
  });

  it("accepts SIMULATION_FIRST_ILLUSTRATIVE response with zero fabricated answers", () => {
    const constructRow =
      rows.find((r: any) => Object.keys(r.route_d?.answers ?? {}).length === 0) ?? rows[0];
    const raw = response(constructRow);
    const qtyIds = new Set(
      (raw.envelope.scene3d.objects as any[]).filter((o) => o.type === "quantity").map((o) => o.id),
    );
    raw.route_d.answers = {};
    raw.route_d.answer_exact = {};
    raw.route_d.scene_configuration = {
      unique: false,
      kind: "SIMULATION_FIRST_ILLUSTRATIVE",
      free_parameter: "h",
      free_for: ["hình chóp minh họa"],
    };
    raw.envelope.scene3d.objects = (raw.envelope.scene3d.objects as any[]).filter((o) => !qtyIds.has(o.id));
    raw.envelope.scene3d.events = (raw.envelope.scene3d.events as any[]).filter(
      (e) => e.action !== "MEASURE" && !qtyIds.has(e.object),
    );
    if (Array.isArray(raw.envelope.scene3d.formation?.steps)) {
      raw.envelope.scene3d.formation.steps = raw.envelope.scene3d.formation.steps
        .filter((s: any) => s.semantic_kind !== "FINAL_RESULT" && !(s.created_ids ?? []).some((id: string) => qtyIds.has(id)))
        .map((s: any) => ({
          ...s,
          visible_ids: (s.visible_ids ?? []).filter((id: string) => !qtyIds.has(id)),
          focus_ids: (s.focus_ids ?? []).filter((id: string) => !qtyIds.has(id)),
          readout_ids: (s.readout_ids ?? []).filter((id: string) => !qtyIds.has(id)),
        }));
    }
    const result = docPhanHoiHybrid(raw);
    expect(result.ok, result.ok ? "" : result.reason).toBe(true);
    if (!result.ok) return;
    const view = hybridViewCua(result.envelope)!;
    expect(view.answers).toEqual([]);
    expect(view.scene_configuration?.kind).toBe("SIMULATION_FIRST_ILLUSTRATIVE");
    expect(cauCauHinhMinhHoa(view)).toContain("minh họa hợp lệ");
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
  });

  it("accepts clean student-construction-bundle/1 payloads and rejects tampered student answers", () => {
    const clean = response();
    clean.route_d.audience = "student";
    clean.route_d.student_projection_version = "student-construction-bundle/1";
    clean.route_d.answers = {};
    clean.route_d.answer_exact = {};
    const okRes = docPhanHoiHybrid(clean);
    expect(okRes.ok).toBe(true);
    if (okRes.ok) {
      const view = hybridViewCua(okRes.envelope)!;
      expect(view.answers).toEqual([]);
      expect(view.audience).toBe("student");
      expect(kiemHybridView(view, clean.envelope.scene3d)).toBeNull();
    }

    const tampered = response();
    tampered.route_d.audience = "student";
    tampered.route_d.student_projection_version = "student-construction-bundle/1";
    expect(docPhanHoiHybrid(tampered).ok).toBe(false);
  });
});
