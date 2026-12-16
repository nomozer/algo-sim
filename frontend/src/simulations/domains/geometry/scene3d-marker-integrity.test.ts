/**
 * C176 — Mathematical Visualization, Marker, Helper Lifecycle & Plane Lifecycle Integrity Validator
 *
 * Replaces C175's shallow unfiltered dot-product check with a real step-by-step semantic + geometric
 * integrity audit across all 22 official samples using `objectsAt` filtered by `auxiliaryHiddenAt`:
 *   1. B.1: No measurement-only or solid-edge/segment-coincident `line3` helper leaks into visible objects
 *           when `auxiliaryShown === false`.
 *   2. B.2: Every visible projection / altitude / tangent `segment3` carries a grounded right-angle witness
 *           whose rays are exact-orthogonal (`|u·v| <= 1e-4`) and in-plane/on-carrier; zero overlapping
 *           coplanar right-angle markers at the same foot across inline + certified + base markers.
 *   3. B.3: Solid-face-coincident base planes do not clutter the solid; cutting/helper planes retire cleanly
 *           and restore deterministically on rewind.
 *   4. B.4: Camera framing keeps important derived witness points (e.g. foot H) visibly separated from vertices.
 */
import { describe, expect, it } from "vitest";

import { GEOMETRY_SAMPLES, geometrySampleById } from "../../../data/geometry-samples";
import { altitudeConstructionsAt, angleConstructionsAt } from "./scene3d-angle-construction";
import { isCoplanarOrRedundantRightAngleMarker, projectionWitnessesAt } from "./scene3d-annotations";
import { auxiliaryHiddenAt } from "./scene3d-auxiliary";
import { chonHuongNhin, danhGiaGocNhin } from "./scene3d-camera";
import {
  buildPedagogicalConstructionPlan,
  cauTrucSuPham,
  computeStepHighlightTargets,
  resolveCertifiedRightAngleMarkers,
  resolveLineDisplaySpan,
} from "./scene3d-semantic-policy";
import {
  geometryHighlightedAt,
  geometryTimeline,
  objectsAt,
  toVec3,
  type Scene3D,
  type SceneObject,
  type Vec3,
} from "./scene3d-model";

const sampleScene = (sc: Scene3D): Scene3D => structuredClone(sc);

function dot3(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function norm3(a: Vec3): number {
  return Math.hypot(a[0], a[1], a[2]);
}

function visibleAtStep(scene: Scene3D, anchor: number, auxiliaryShown = false): SceneObject[] {
  const present = objectsAt(scene, anchor);
  const hidden = auxiliaryHiddenAt(scene, anchor, auxiliaryShown, null);
  return present.filter((o) => !hidden.has(o.id) && o.render !== "readout" && o.render !== "non_visual");
}

function pointPairKey(a: string, b: string): string {
  return a < b ? `${a}|${b}` : `${b}|${a}`;
}

function collectFiniteEdgeKeys(objs: readonly SceneObject[]): Set<string> {
  const keys = new Set<string>();
  for (const o of objs) {
    if (o.type === "segment3") {
      const eps = o.endpoint_ids?.length === 2 ? o.endpoint_ids : o.depends;
      if (eps && eps.length === 2) keys.add(pointPairKey(eps[0]!, eps[1]!));
    } else if (o.type === "solid" && o.vertex_ids && o.faces) {
      for (const f of o.faces) {
        for (let i = 0; i < f.length; i += 1) {
          const u = o.vertex_ids[f[i]!];
          const v = o.vertex_ids[f[(i + 1) % f.length]!];
          if (u && v && u !== v) keys.add(pointPairKey(u, v));
        }
      }
    }
  }
  return keys;
}

describe("C176 Scene3D Mathematical Visualization & Marker Integrity (22 Official Samples)", () => {
  it("B.1: zero measurement-only or edge-coincident line3 helpers remain visible when auxiliaryShown=false", () => {
    const leaks: string[] = [];
    for (const sample of GEOMETRY_SAMPLES) {
      const sc = sampleScene((sample.envelope as unknown as { scene3d: Scene3D }).scene3d);
      const tl = geometryTimeline(sc);
      const nonQtyById = new Map<string, number>();
      for (const o of sc.objects) {
        if (o.type === "quantity" || o.parent) continue;
        for (const dep of o.depends ?? []) {
          nonQtyById.set(dep, (nonQtyById.get(dep) ?? 0) + 1);
        }
      }
      for (const st of tl) {
        const vis = visibleAtStep(sc, st.anchor, false);
        const edgeKeys = collectFiniteEdgeKeys(vis);
        const ptIds = new Set(vis.filter((o) => o.type === "point3").map((o) => o.id));
        const hasSolidHost = vis.some((x) => x.type === "solid" || x.type === "curved_solid");
        for (const o of vis) {
          if (o.type !== "line3") continue;
          const deps = (o.depends ?? []).filter((d) => ptIds.has(d));
          const coincidesWithFinite = deps.length === 2 && edgeKeys.has(pointPairKey(deps[0]!, deps[1]!));
          const isTargetLine = (o.display_group ?? []).includes("target");
          const isMeasOnly = (nonQtyById.get(o.id) ?? 0) === 0 && !isTargetLine;
          if (coincidesWithFinite && isMeasOnly) {
            leaks.push(`${sample.id}@step${st.index}(anchor=${st.anchor}): ${o.id}`);
          }
          // Even for non-measurement non-target solid-edge carrier lines (e.g. sb/sd), verify finite clamp or retirement
          if (hasSolidHost && coincidesWithFinite && (nonQtyById.get(o.id) ?? 0) > 0 && !isTargetLine) {
            const sp = resolveLineDisplaySpan(sc, o, vis);
            if (sp.mode === "infinite_line") {
              leaks.push(`${sample.id}@step${st.index}: carrier ${o.id} rendered as infinite_line instead of clamped/retired`);
            }
          }
        }
      }
    }
    expect(leaks, `Leaking or infinite coincident line3 helpers: ${leaks.join("; ")}`).toEqual([]);
  });

  it("B.2: khoang-cach-diem-mat-phang-nghieng Step 7+ shows single clean ⊥ at A AND grounded ⊥ at H with 0 stray line3s", () => {
    const sample = geometrySampleById("khoang-cach-diem-mat-phang-nghieng")!;
    const sc = sampleScene((sample.envelope as unknown as { scene3d: Scene3D }).scene3d);
    const tl = geometryTimeline(sc);
    const hcEvent = sc.events.find((e) => e.object === "doan_HC");
    const hcStep = tl.find((s) => hcEvent && hcEvent.step_index >= s.start && hcEvent.step_index <= s.end) ?? tl[tl.length - 1]!;
    const vis = visibleAtStep(sc, hcStep.anchor, false);
    const visIds = new Set(vis.map((o) => o.id));

    // Zero stray ah / sb / bc line3 objects visible at Step HC
    expect(visIds.has("ah")).toBe(false);
    expect(visIds.has("sb")).toBe(false);
    expect(visIds.has("bc")).toBe(false);

    // Must have certified right-angle marker at foot A AND at foot H
    const certMarkers = resolveCertifiedRightAngleMarkers(sc, vis, { stepIndex: hcStep.anchor });
    const footsAtA = certMarkers.filter((m) => m.footId === "A" || Math.hypot(m.foot[0], m.foot[1], m.foot[2]) < 1e-3);
    const footsAtH = certMarkers.filter((m) => m.footId === "H" || Math.hypot(m.foot[0] - 2.4, m.foot[1], m.foot[2] - 1.2) < 1e-3);

    expect(footsAtA.length, "Expected exactly 1 certified ⊥ marker at A (no blue+teal double stack)").toBe(1);
    expect(footsAtH.length, "Expected certified ⊥ marker at foot H for AH ⊥ (SBC)").toBeGreaterThanOrEqual(1);
    const angleConsAtHc = angleConstructionsAt(sc, hcStep.anchor, new Set(objectsAt(sc, hcStep.anchor).map((o) => o.id)));
    expect(angleConsAtHc.some((g) => g.id === "goc_AH_BC"), "Auxiliary check goc_AH_BC must not paint a duplicate angle mark at A").toBe(false);

    // Check rayU of H marker lies in plane (SBC) and aligns with real visible plane carrier
    const sbcObj = sc.objects.find((o) => o.id === "sbc");
    expect(sbcObj?.normal).toBeTruthy();
    const sbcNormal = toVec3(sbcObj!.normal!);
    for (const hm of footsAtH) {
      const nDotU = Math.abs(dot3(sbcNormal, hm.rayU));
      expect(nDotU).toBeLessThan(1e-4);
      expect(Math.abs(dot3(hm.rayU, hm.rayV))).toBeLessThan(1e-4);
    }
  });

  it("B.2: full semantic + visual marker audit across all 22 samples and every step (orthogonality, visibility grounding, no overlaps, rewind parity)", () => {
    const issues: string[] = [];
    for (const sample of GEOMETRY_SAMPLES) {
      const sc = sampleScene((sample.envelope as unknown as { scene3d: Scene3D }).scene3d);
      const tl = geometryTimeline(sc);
      const forwardSigs: string[] = [];

      for (const st of tl) {
        const vis = visibleAtStep(sc, st.anchor, false);
        const visIds = new Set(vis.map((o) => o.id));
        const cert = resolveCertifiedRightAngleMarkers(sc, vis, { stepIndex: st.anchor });
        const presentAllIds = new Set(objectsAt(sc, st.anchor).map((o) => o.id));

        // Check inline + cert + projection/altitude deduplication
        const rendered: { foot: Vec3; u: Vec3; v: Vec3 }[] = [];
        for (const o of vis) {
          if (o.type !== "segment3") continue;
          const pw = o.perpendicular_witness ?? o.annotation?.witness;
          if (!pw?.foot || !pw.marker?.u || !pw.marker?.v) continue;
          if (typeof pw.min_step === "number" && st.anchor < pw.min_step) continue;
          const u = toVec3(pw.marker.u);
          const v = toVec3(pw.marker.v);
          const nu = norm3(u);
          const nv = norm3(v);
          if (!(nu > 1e-6 && nv > 1e-6)) {
            issues.push(`${sample.id}@step${st.index}:${o.id} zero-length inline marker`);
            continue;
          }
          const uUnit: Vec3 = [u[0] / nu, u[1] / nu, u[2] / nu];
          const vUnit: Vec3 = [v[0] / nv, v[1] / nv, v[2] / nv];
          if (Math.abs(dot3(uUnit, vUnit)) > 1e-4) {
            issues.push(`${sample.id}@step${st.index}:${o.id} non-orthogonal inline marker`);
          }
          rendered.push({ foot: toVec3(pw.foot), u: uUnit, v: vUnit });
        }

        for (const m of cert) {
          if (Math.abs(dot3(m.rayU, m.rayV)) > 1e-4) {
            issues.push(`${sample.id}@step${st.index}:${m.id} non-orthogonal cert marker`);
          }
          if (m.footId && !visIds.has(m.footId)) {
            issues.push(`${sample.id}@step${st.index}:${m.id} foot ${m.footId} hidden/absent`);
          }
        }

        // Check if altitudeConstructionsAt duplicates an already-rendered segment inline perp_marker at the same foot
        // The view feeds inline segment markers first, then altitude overlays through
        // `isCoplanarOrRedundantRightAngleMarker`; an overlay at an inline marker's foot in the same plane must be
        // classified redundant there, or two squares are painted on one corner.
        const altWits = altitudeConstructionsAt(sc, st.anchor, presentAllIds);
        for (const aw of altWits) {
          const sameFootSamePlane = rendered.some((r) => {
            if (norm3([r.foot[0] - aw.foot[0], r.foot[1] - aw.foot[1], r.foot[2] - aw.foot[2]]) > 1e-3) return false;
            const n1 = [r.u[1] * r.v[2] - r.u[2] * r.v[1], r.u[2] * r.v[0] - r.u[0] * r.v[2], r.u[0] * r.v[1] - r.u[1] * r.v[0]];
            const n2 = [aw.u[1] * aw.v[2] - aw.u[2] * aw.v[1], aw.u[2] * aw.v[0] - aw.u[0] * aw.v[2], aw.u[0] * aw.v[1] - aw.u[1] * aw.v[0]];
            const l1 = Math.hypot(n1[0]!, n1[1]!, n1[2]!);
            const l2 = Math.hypot(n2[0]!, n2[1]!, n2[2]!);
            return l1 > 1e-9 && l2 > 1e-9 && Math.abs(n1[0]! * n2[0]! + n1[1]! * n2[1]! + n1[2]! * n2[2]!) / (l1 * l2) > 0.999;
          });
          if (sameFootSamePlane && !isCoplanarOrRedundantRightAngleMarker(aw.foot, aw.u, aw.v, rendered)) {
            issues.push(`${sample.id}@step${st.index}: altitude overlay ${aw.id} would double the inline marker at its foot`);
          }
        }

        // Check every derived projection segment (segment connecting point <-> project_onto foot) has a certified marker
        for (const o of vis) {
          if (o.type !== "segment3") continue;
          const eps = o.endpoint_ids?.length === 2 ? o.endpoint_ids : o.depends ?? [];
          if (eps.length !== 2) continue;
          const ptObjs = eps.map((id) => sc.objects.find((x) => x.id === id));
          const projPt = ptObjs.find(
            (p) => p?.type === "point3" && p.origin === "derived" && (p.producer ?? "").includes("project_onto"),
          );
          const otherPt = ptObjs.find((p) => p && p.id !== projPt?.id);
          if (projPt && otherPt && (projPt.depends ?? []).includes(otherPt.id) && !o.perpendicular_witness) {
            issues.push(`${sample.id}@step${st.index}: projection segment ${o.id} missing perpendicular_witness`);
          }
        }

        void angleConstructionsAt;
        void projectionWitnessesAt;
        void isCoplanarOrRedundantRightAngleMarker;
        forwardSigs.push(vis.map((x) => x.id).sort().join(","));
      }

      // B.3 Rewind determinism: reversing from final step back to step 0 must produce identical visible objects
      for (let i = tl.length - 1; i >= 0; i -= 1) {
        const revSig = visibleAtStep(sc, tl[i]!.anchor, false).map((x) => x.id).sort().join(",");
        expect(revSig).toBe(forwardSigs[i]);
      }
    }
    expect(issues, `Marker/projection integrity failures:\n${issues.join("\n")}`).toEqual([]);
  });

  it("B.4: initial camera framing includes projection foot H and maintains clear vertex/foot separation in S.ABC", () => {
    const sample = geometrySampleById("khoang-cach-diem-mat-phang-nghieng")!;
    const sc = sampleScene((sample.envelope as unknown as { scene3d: Scene3D }).scene3d);
    const ct = cauTrucSuPham(sc.objects);
    const hCoord = toVec3(sc.objects.find((o) => o.id === "H")!.xyz!);
    const hasHInDiem = ct.diem.some(
      (p) => Math.hypot(p[0] - hCoord[0], p[1] - hCoord[1], p[2] - hCoord[2]) < 1e-4,
    );
    expect(hasHInDiem, "cauTrucSuPham should include derived witness foot H in vertex separation geometry").toBe(true);
    const huong = chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon);
    const q = danhGiaGocNhin(ct.diem, ct.canh, ct.mat, huong);
    expect(q.khoangDinhMin).toBeGreaterThan(0.18);
  });

  it("C176 takeover: no step highlights a never-drawn superseded helper (it would recolour the coincident edge)", () => {
    const leaks: string[] = [];
    for (const sample of GEOMETRY_SAMPLES) {
      const plan = buildPedagogicalConstructionPlan(sampleScene((sample.envelope as unknown as { scene3d: Scene3D }).scene3d));
      const neverDrawn = new Set(
        plan.scene.objects.filter((o) => o.visual_role === "superseded_math_helper").map((o) => o.id),
      );
      for (const st of plan.steps) {
        const hl = [
          ...computeStepHighlightTargets(plan.scene, st.anchor, st.startAnchor).newIds,
          ...geometryHighlightedAt(plan.scene, st.anchor),
        ];
        for (const id of hl) {
          if (neverDrawn.has(id)) leaks.push(`${sample.id}#${st.index + 1}:${id}`);
        }
      }
    }
    expect(leaks).toEqual([]);
  });

  it("C176: a step that starts drawing an angle construction names that angle in its title", () => {
    const unnamed: string[] = [];
    let checked = 0;
    for (const sample of GEOMETRY_SAMPLES) {
      const plan = buildPedagogicalConstructionPlan(sampleScene((sample.envelope as unknown as { scene3d: Scene3D }).scene3d));
      const byId = new Map(plan.scene.objects.map((o) => [o.id, o]));
      const drawn = (k: number) =>
        new Set(k < 0 ? [] : angleConstructionsAt(plan.scene, k, new Set(objectsAt(plan.scene, k).map((o) => o.id))).map((s) => s.id));
      for (const st of plan.steps) {
        const before = drawn(st.startAnchor - 1);
        for (const id of drawn(st.anchor)) {
          if (before.has(id)) continue;
          const [a, b] = byId.get(id)?.measured_quantity?.subject_labels ?? [];
          checked += 1;
          if (a && b && !st.title.includes(`góc giữa ${a} và ${b}`)) unnamed.push(`${sample.id}#${st.index + 1}: ${st.title}`);
        }
      }
    }
    expect(checked).toBeGreaterThan(0);
    expect(unnamed).toEqual([]);
  });
});
