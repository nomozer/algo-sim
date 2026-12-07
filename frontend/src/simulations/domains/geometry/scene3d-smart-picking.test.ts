import * as THREE from "three";
import { describe, expect, it } from "vitest";
import {
  BAN_KINH_NHIN,
  DAU_DINH_PX,
  HINT_AUTO_HIDE_MS,
  computeAdaptivePickRadiiPx,
  computeConstrainedScreenDelta1D,
  computeContextualHintGeometry,
  computeDragPlaneIntersection,
  projectNdcToCanvasPx,
  rankSmartPickCandidates,
  resolveRepeatTapCycle,
  screenDistPointToSegmentSq,
} from "./pick-target";
import { pickSemanticId, semanticIdOf } from "./scene3d-view";

describe("smart object picking & input-modality adaptation", () => {
  it("enlarges screen-space hit radii for coarse touch and pen without changing visual sizes", () => {
    const mouse = computeAdaptivePickRadiiPx("mouse", 1440);
    const pen = computeAdaptivePickRadiiPx("pen", 1024);
    const touch = computeAdaptivePickRadiiPx("touch", 390);

    expect(touch.pointPx).toBeGreaterThan(pen.pointPx);
    expect(pen.pointPx).toBeGreaterThan(mouse.pointPx);
    expect(touch.edgePx).toBeGreaterThan(mouse.edgePx);
    expect(touch.circlePx).toBeGreaterThan(mouse.circlePx);
    expect(touch.dragThresholdPx).toBeGreaterThanOrEqual(mouse.dragThresholdPx);

    // Visual constants remain unchanged
    expect(BAN_KINH_NHIN).toBe(0.09);
    expect(DAU_DINH_PX).toEqual({ thuong: 6, hep: 7.5, chon: 9 });
  });

  it("projects NDC coordinates and computes point-to-segment distance accurately", () => {
    expect(projectNdcToCanvasPx(0, 0, 800, 600)).toEqual([400, 300]);
    expect(projectNdcToCanvasPx(-1, 1, 800, 600)).toEqual([0, 0]);
    expect(projectNdcToCanvasPx(1, -1, 800, 600)).toEqual([800, 600]);

    const mid = screenDistPointToSegmentSq(50, 20, 0, 0, 100, 0);
    expect(Math.sqrt(mid.distSq)).toBeCloseTo(20, 6);
    expect(mid.t).toBeCloseTo(0.5, 6);

    const degenerate = screenDistPointToSegmentSq(3, 4, 0, 0, 0, 0);
    expect(degenerate.distSq).toBe(25);
    expect(degenerate.t).toBe(0);
  });

  it("ranks candidates deterministically: specificity, child solid demotion, depth, visible edge over hidden, bounded manipulable bonus", () => {
    const ranked = rankSmartPickCandidates([
      {
        id: "chop",
        type: "solid",
        screenDistPx: 0,
        hitRadiusPx: 1,
        depthNdc: -0.9,
      },
      {
        id: "M",
        type: "point3",
        screenDistPx: 5,
        hitRadiusPx: 14,
        depthNdc: 0.1,
        isManipulable: true,
      },
      {
        id: "N",
        type: "point3",
        screenDistPx: 2,
        hitRadiusPx: 14,
        depthNdc: -0.4,
        isManipulable: false,
      },
      {
        id: "chop::edge:A-B",
        type: "edge",
        screenDistPx: 2,
        hitRadiusPx: 10,
        depthNdc: -0.1,
        isHiddenEdge: true,
        parentSolidId: "chop",
      },
      {
        id: "chop::edge:S-C",
        type: "edge",
        screenDistPx: 3,
        hitRadiusPx: 10,
        depthNdc: -0.2,
        isHiddenEdge: false,
        parentSolidId: "chop",
      },
      {
        id: "thiet_dien",
        type: "section",
        screenDistPx: 0,
        hitRadiusPx: 1,
        depthNdc: 0.0,
      },
    ]);

    expect(ranked.map((c) => c.id)).toEqual([
      "N",
      "M",
      "chop::edge:S-C",
      "chop::edge:A-B",
      "thiet_dien",
      "chop",
    ]);

    // Bounded manipulable tie-breaker only flips near-ties at equal distance/depth
    const nearTie = rankSmartPickCandidates([
      {
        id: "pt_fixed",
        type: "point3",
        screenDistPx: 3.1,
        hitRadiusPx: 14,
        depthNdc: 0.0,
        isManipulable: false,
      },
      {
        id: "pt_edit",
        type: "point3",
        screenDistPx: 3.2,
        hitRadiusPx: 14,
        depthNdc: 0.0,
        isManipulable: true,
      },
    ]);
    expect(nearTie[0]?.id).toBe("pt_edit");
  });

  it("cycles overlapping candidates on repeated taps within 14px & 1800ms, then resets on move or timeout", () => {
    const ids = ["M", "chop::edge:S-B", "thiet_dien"];
    const t1 = resolveRepeatTapCycle(null, 200, 300, 1000, ids);
    expect(t1.selectedId).toBe("M");
    expect(t1.cycled).toBe(false);

    const t2 = resolveRepeatTapCycle(t1.nextState, 204, 303, 1400, ids);
    expect(t2.selectedId).toBe("chop::edge:S-B");
    expect(t2.cycled).toBe(true);

    const t3 = resolveRepeatTapCycle(t2.nextState, 205, 304, 1900, ids);
    expect(t3.selectedId).toBe("thiet_dien");
    expect(t3.cycled).toBe(true);

    // Wraps cleanly around
    const t4 = resolveRepeatTapCycle(t3.nextState, 205, 304, 2100, ids);
    expect(t4.selectedId).toBe("M");
    expect(t4.cycled).toBe(true);

    // Resets when tapping elsewhere (> 14px)
    const moved = resolveRepeatTapCycle(t4.nextState, 240, 304, 2200, ids);
    expect(moved.selectedId).toBe("M");
    expect(moved.cycled).toBe(false);

    // Resets when timeout expires (> 1800ms)
    const expired = resolveRepeatTapCycle(t4.nextState, 205, 304, 4200, ids);
    expect(expired.selectedId).toBe("M");
    expect(expired.cycled).toBe(false);
  });

  it("strips internal trailing render suffixes cleanly while preserving hierarchical sub-entity IDs", () => {
    expect(semanticIdOf("seg:doan_AH:thay")).toBe("doan_AH");
    expect(semanticIdOf("seg:doan_AH:khuat:span:0")).toBe("doan_AH");
    expect(semanticIdOf("seg:doan_AH:thay:0:2")).toBe("doan_AH");
    expect(semanticIdOf("line:sa:proxy")).toBe("sa");
    expect(semanticIdOf("curved:cau:ball")).toBe("cau");
    expect(semanticIdOf("curved:non:cone")).toBe("non");
    expect(semanticIdOf("face:chop::face:1")).toBe("chop::face:1");
    expect(semanticIdOf("edge:chop::edge:A-B:khuat:span:1")).toBe("chop::edge:A-B");

    const parent = new THREE.Group();
    parent.name = "edge:chop::edge:A-B";
    parent.userData.semanticId = "chop::edge:A-B";
    const child = new THREE.Line();
    child.name = "span:0";
    parent.add(child);
    expect(pickSemanticId(child)).toBe("chop::edge:A-B");
  });

  it("enforces camera grazing-angle safety for 1D rails and 2D drag planes", () => {
    const ok1d = computeConstrainedScreenDelta1D([100, 100], [100, 50], [0, -25]);
    expect(ok1d.ok).toBe(true);
    expect(ok1d.grazing).toBe(false);
    expect(ok1d.deltaWorld).toBeCloseTo(0.5, 6);

    const grazing1d = computeConstrainedScreenDelta1D([100, 100], [104, 102], [20, 0]);
    expect(grazing1d.ok).toBe(false);
    expect(grazing1d.grazing).toBe(true);

    const ok2d = computeDragPlaneIntersection([0, 0, 10], [0, 0, -1], [0, 0, 0], [0, 0, 1]);
    expect(ok2d.ok).toBe(true);
    expect(ok2d.point).toEqual([0, 0, 0]);

    const grazing2d = computeDragPlaneIntersection([0, 0, 10], [1, 0, -0.05], [0, 0, 0], [0, 0, 1]);
    expect(grazing2d.ok).toBe(false);
    expect(grazing2d.grazing).toBe(true);
  });

  it("computes contextual SVG hints with auto-hide constant, touch offset, and grazing collapse", () => {
    expect(HINT_AUTO_HIDE_MS).toBe(2500);

    const railTouch = computeContextualHintGeometry([200, 200], [200, 150], null, null, "slide_along_altitude", "touch");
    expect(railTouch.visible).toBe(true);
    expect(railTouch.kind).toBe("rail_1d");
    expect(railTouch.center).toEqual([200, 178]);
    expect(railTouch.paths.length).toBe(3);

    const glideMouse = computeContextualHintGeometry(
      [300, 240],
      null,
      [330, 240],
      [300, 210],
      "drag_on_plane",
      "mouse",
    );
    expect(glideMouse.visible).toBe(true);
    expect(glideMouse.kind).toBe("glide_2d");
    expect(glideMouse.center).toEqual([300, 240]);
    expect(glideMouse.radiusPx).toBe(15);
    expect(glideMouse.paths.length).toBe(6);

    const grazingHint = computeContextualHintGeometry([200, 200], [203, 201], null, null, "slide_on_segment", "mouse");
    expect(grazingHint.visible).toBe(false);
    expect(grazingHint.grazing).toBe(true);
  });

  it("guards accidental fast double-taps (< 250ms) while preserving deliberate repeat-tap cycling (14px / 1800ms)", () => {
    const ids = ["S", "chop::edge:S-A", "mp"];
    const tap1 = resolveRepeatTapCycle(null, 300, 220, 1000, ids);
    expect(tap1.selectedId).toBe("S");

    // Fast accidental double-tap within 120ms keeps current selection
    const fastTap = resolveRepeatTapCycle(tap1.nextState, 302, 221, 1120, ids, 14, 1800, {
      minCycleIntervalMs: 250,
      preserveIdOnFastTap: "S",
    });
    expect(fastTap.selectedId).toBe("S");
    expect(fastTap.cycled).toBe(false);

    // Deliberate second tap after 400ms cycles cleanly to next candidate
    const deliberateTap = resolveRepeatTapCycle(fastTap.nextState, 302, 221, 1520, ids, 14, 1800, {
      minCycleIntervalMs: 250,
      preserveIdOnFastTap: "S",
    });
    expect(deliberateTap.selectedId).toBe("chop::edge:S-A");
    expect(deliberateTap.cycled).toBe(true);
  });

  it("places obstacle-aware arrows away from point labels and supports single-arrow domain bounds", () => {
    // Domain lower limit reached -> canMoveNeg=false yields single positive arrow (3 paths)
    const domainLimit = computeContextualHintGeometry([300, 300], [300, 250], null, null, "slide_along_altitude", "mouse", {
      viewportWidth: 1280,
      viewportHeight: 800,
      targetId: "S",
      canMoveNeg: false,
      canMovePos: true,
    });
    expect(domainLimit.visible).toBe(true);
    expect(domainLimit.paths.length).toBe(3);

    // Label directly above anchor pushes rail offset / side cleanly
    const withObstacle = computeContextualHintGeometry([300, 300], [300, 240], null, null, "slide_along_altitude", "mouse", {
      viewportWidth: 1280,
      viewportHeight: 800,
      targetId: "S",
      labelBoxes: [{ id: "S", x: 288, y: 274, w: 24, h: 20 }],
      edgeSegments: [{ ax: 300, ay: 300, bx: 300, by: 420 }],
    });
    expect(withObstacle.visible).toBe(true);
    expect(withObstacle.center).not.toBeNull();
    expect(withObstacle.paths.length).toBe(3);
  });
});
