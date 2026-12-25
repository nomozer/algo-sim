import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { AxoWorkspaceV62 } from "../../../components/SimulationWorkspace";
import { GEOMETRY_SAMPLES } from "../../../data/geometry-samples";
import { clearIsolate, select, showAll, taoTrangThai } from "./interaction-state";
import { veKhongGian } from "./scene3d-chart";
import { resolveVisualPrerequisitesOf, type Scene3D } from "./scene3d-model";
import {
  buildPedagogicalConstructionPlan,
  registerExactSceneOrigin,
  resolveCanonicalSectionDesignation,
  shortSym,
} from "./scene3d-semantic-policy";
import circumsphereFixture from "./scene3d-circumsphere-fixture.json";
import { withSubEntities } from "./scene3d-subentities";

function sampleRaw(id: string): { title: string; description: string; scene: Scene3D } {
  const s = GEOMETRY_SAMPLES.find((x) => x.id === id);
  if (!s) throw new Error(`Missing catalog sample: ${id}`);
  return {
    title: s.envelope.title ?? s.id,
    description: s.envelope.description ?? s.problemText ?? s.id,
    scene: (s.envelope as unknown as { scene3d: Scene3D }).scene3d,
  };
}

function prepareDisplayScene(raw: Scene3D): Scene3D {
  const sub = withSubEntities(raw);
  registerExactSceneOrigin(sub, raw);
  const plan = buildPedagogicalConstructionPlan(sub);
  return registerExactSceneOrigin(veKhongGian(plan.scene), plan.scene);
}



describe("Verified Object Relations & Context Card UI", () => {

  it("12. SimulationWorkspace omits right-panel object information card & legacy Isolate/Hide buttons and keeps scene intact on select", () => {
    const { title, description, scene: raw } = sampleRaw("chop-thiet-dien-ba-diem");
    const disp = prepareDisplayScene(raw);
    const segSa = disp.objects.find((o) => o.id === "chieu_cao_SA")
      ?? disp.objects.find((o) => o.type === "segment3" && shortSym(o) === "SA")!;
    expect(segSa).toBeDefined();

    const html = renderToString(
      <AxoWorkspaceV62
        scene={raw}
        de={description}
        tieuDe={title}
        initialSelectedId={segSa.id}
      />,
    );
    expect(html).toContain(`data-selected-object="${segSa.id}"`);
    expect(html).not.toContain('class="context-object-card"');
    expect(html).not.toContain('id="dock-context-object-mount"');
    expect(html).not.toContain("Chỉ xem phần này");
    expect(html).not.toContain("Ẩn đối tượng");
    expect(html).not.toContain("Hiện lại tất cả");
    expect(html).not.toContain("Tập trung");
    expect(html).not.toContain('id="btn-card-isolate"');
    expect(html).not.toContain('id="btn-card-hide"');

    const selectedState = select(taoTrangThai(), segSa.id);
    expect(selectedState.hidden_ids).toEqual([]);
    expect(selectedState.isolated_ids).toEqual([]);
    const clearedState = showAll(clearIsolate(select(selectedState, null)));
    expect(clearedState.selected_id).toBeNull();
    expect(clearedState.hidden_ids).toEqual([]);
  });

  it("13. Shared locate & relation APIs remain intact in scene3d-view while context card markup/CSS are removed", () => {
    const viewSrc = readFileSync(fileURLToPath(new URL("./scene3d-view.tsx", import.meta.url)), "utf8");
    const wsSrc = readFileSync(fileURLToPath(new URL("../../../components/SimulationWorkspace.tsx", import.meta.url)), "utf8");
    const cssSrc = readFileSync(fileURLToPath(new URL("../../../styles/global.css", import.meta.url)), "utf8");

    expect(wsSrc).not.toContain("context-object-card");
    expect(viewSrc).toContain("computeSmartLocateCamera");
    expect(viewSrc).toContain("durationMs = isReducedMotionActive() ? 0 : 300");
    expect(viewSrc).toContain('dieuKhien.addEventListener("start", onManualCamStart)');
    expect(viewSrc).toContain('renderer.domElement.addEventListener("wheel", onManualCamStart');
    expect(viewSrc).toContain("__geo3d_relation_highlight_ids");
    expect(viewSrc).toContain("__geo3d_locate_state");
    expect(cssSrc).not.toContain(".context-object-card");
  });

  it("14. V9.4.18 canonical naming consistency: MENPF and MNEPFQ match across designation and SSR workspace", () => {
    for (const [sampleId, canonName, rotatedName] of [
      ["chop-thiet-dien-ba-diem", "MENPF", "NPFME"],
      ["lap-phuong-thiet-dien-bat-ky", "MNEPFQ", "EPFQMN"],
    ] as const) {
      const { title, description, scene: raw } = sampleRaw(sampleId);
      const disp = prepareDisplayScene(raw);
      const sec = disp.objects.find((o) => o.type === "section")!;
      expect(sec).toBeDefined();
      expect(resolveCanonicalSectionDesignation(disp, sec)?.compactLabel).toBe(canonName);
      const html = renderToString(
        <AxoWorkspaceV62 scene={raw} de={description} tieuDe={title} initialSelectedId={sec.id} />,
      );
      expect(html).toContain(canonName);
      expect(html).not.toContain(rotatedName);
    }
  });

  it("18. V9.4.18 resolveVisualPrerequisitesOf resolves visual ancestors", () => {
    const circumScene = circumsphereFixture as unknown as Scene3D;
    const aPrime = circumScene.objects.find((o) => o.id === "A_prime")!;
    expect(aPrime).toBeDefined();
    const prereqs = resolveVisualPrerequisitesOf(circumScene, aPrime);
    expect(prereqs).toContain("A");
    expect(prereqs).toContain("B");
    expect(prereqs).toContain("O");
    expect(prereqs).not.toContain("vec_OB");

  });

  it("20. V9.4.18 AxoWorkspaceV62 suppresses right-panel card", () => {
    const { title, description, scene: raw } = sampleRaw("chop-thiet-dien-ba-diem");
    const disp = prepareDisplayScene(raw);
    const sec = disp.objects.find((o) => o.type === "section")!;
    const html = renderToString(
      <AxoWorkspaceV62 scene={raw} de={description} tieuDe={title} initialSelectedId={sec.id} />,
    );
    expect(html).toContain(`data-selected-object="${sec.id}"`);
    expect(html).not.toContain('class="context-object-card"');
  });
});
