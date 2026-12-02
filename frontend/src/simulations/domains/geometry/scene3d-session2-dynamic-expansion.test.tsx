/**
 * Scene3D Frontend Acceptance & Contract Test for Session 2 Dynamic Geometry Expansion.
 *
 * Executes real offline Python backend planning (`ALLOW_LIVE_AI=0`) across:
 *   1) Circumscribed sphere (`curved_solid` `ball`) on polyhedra
 *   2) Dynamic cross-section (`section` via `op.plane_through_point_parallel_two_lines`)
 *   3) Dynamic plane-intersection (`line3` via `op.intersect_planes`)
 *   4) Parallel-plane distance (`distance_planes` multi-plan switching)
 * Validates Scene3D structure (`hopLeScene3D`), monotonic formation visibility,
 * learner-facing label hygiene, and Three.js `buildObject3D` + rim visibility.
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as THREE from "three";
import { describe, expect, it } from "vitest";
import { hopLeScene3D, toNumber, type Scene3D, type SceneObject } from "./scene3d-model";
import { veKhongGian } from "./scene3d-chart";
import { buildObject3D, updateCanonicalEdgeVisibility } from "./scene3d-view";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(HERE, "../../../..");
const WORKTREE_ROOT = path.resolve(FRONTEND_DIR, "..");
const BACKEND_DIR = path.join(WORKTREE_ROOT, "backend");

const RAW_LEAK_RE =
  /::|@[a-zA-Z0-9_]+|_prime\b|Traceback|\b(?:tam_cau|tx_cau|mp_tx|mp_day|day_k)_[a-zA-Z0-9_]+\b/i;
const MACHINE_ID_RE = /\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b/;

function resolvePython(): string {
  const candidates: string[] = [];
  for (const envPy of [process.env.ALGO_SIM_PYTHON?.trim(), process.env.BACKEND_PYTHON?.trim()]) {
    if (envPy) candidates.push(envPy);
  }
  candidates.push(
    path.join(BACKEND_DIR, ".venv/Scripts/python.exe"),
    path.join(BACKEND_DIR, ".venv/bin/python"),
  );
  try {
    const commonDirRaw = execFileSync("git", ["rev-parse", "--git-common-dir"], {
      cwd: WORKTREE_ROOT,
      encoding: "utf-8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    if (commonDirRaw) {
      const commonRoot = path.resolve(path.resolve(WORKTREE_ROOT, commonDirRaw), "..");
      candidates.push(
        path.join(commonRoot, "backend/.venv/Scripts/python.exe"),
        path.join(commonRoot, "backend/.venv/bin/python"),
      );
    }
  } catch {
    // ignore
  }
  for (const c of candidates) {
    if (c && fs.existsSync(c)) return c;
  }
  return "python";
}

interface ProbeOutput {
  sphere: { answer: string; scene3d: Scene3D };
  obliqueSabcSphere: { planCount: number; answers: string[]; scenes: Scene3D[] };
  s406TetraSphere: { planCount: number; answers: string[]; scenes: Scene3D[] };
  section: { answer: string; scene3d: Scene3D };
  intersection: { answer: string; scene3d: Scene3D };
  parallelPlanes: { planCount: number; answers: string[]; scenes: Scene3D[] };
}

function generateDynamicScenes(): ProbeOutput {
  const py = resolvePython();
  const script = `
import json, os, sys
os.environ["ALLOW_LIVE_AI"] = "0"
sys.path.insert(0, ${JSON.stringify(BACKEND_DIR)})
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle

def run_case(problem, cid, max_plans=2):
    p = parse_geometry_problem_locally(problem)
    assert p.status == "LOCAL_PARSE_COMPLETE", (cid, p.status, p.reason_code)
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=problem, raw_facts_payload=p.payload)
    assert br.accepted and br.frame and br.goal_specs, (cid, br.source_gate_code, br.source_gate_reason)
    dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=max_plans))
    assert dyn.status == "GOAL_VERIFIED" and dyn.plans, (cid, dyn.status, dyn.failure_detail)
    bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
    assert bundle["multiplan_validation"]["valid"], bundle["multiplan_validation"]["issues"]
    return dyn, bundle

_, b_sph = run_case(
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
    "vit_sph", 1,
)
_, b_sec = run_case(
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. Dựng thiết diện của hình chóp S.ABCD cắt bởi (P).",
    "vit_sec", 1,
)
_, b_int = run_case(
    "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, CD = a, AD = a, SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAB) và (SCD).",
    "vit_int", 1,
)
d_dp, b_dp = run_case(
    "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C).",
    "vit_dp", 3,
)
_, b_oblique = run_case(
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, cạnh bên SA vuông góc với đáy và góc giữa SC và mặt đáy bằng 60 độ. Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABC.",
    "vit_oblique_sabc_60deg", 2,
)
_, b_s406 = run_case(
    "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.",
    "vit_s406_oabc", 2,
)
print(json.dumps({
    "sphere": {"answer": b_sph["plans"][0]["answer"], "scene3d": b_sph["plans"][0]["scene3d"]},
    "obliqueSabcSphere": {
        "planCount": len(b_oblique["plans"]),
        "answers": [p["answer"] for p in b_oblique["plans"]],
        "scenes": [p["scene3d"] for p in b_oblique["plans"]],
    },
    "s406TetraSphere": {
        "planCount": len(b_s406["plans"]),
        "answers": [p["answer"] for p in b_s406["plans"]],
        "scenes": [p["scene3d"] for p in b_s406["plans"]],
    },
    "section": {"answer": b_sec["plans"][0]["answer"], "scene3d": b_sec["plans"][0]["scene3d"]},
    "intersection": {"answer": b_int["plans"][0]["answer"], "scene3d": b_int["plans"][0]["scene3d"]},
    "parallelPlanes": {
        "planCount": len(b_dp["plans"]),
        "answers": [p["answer"] for p in b_dp["plans"]],
        "scenes": [p["scene3d"] for p in b_dp["plans"]],
    },
}, ensure_ascii=False))
`;
  const raw = execFileSync(py, ["-c", script], {
    cwd: BACKEND_DIR,
    env: { ...process.env, ALLOW_LIVE_AI: "0", PYTHONIOENCODING: "utf-8", PYTHONPATH: BACKEND_DIR },
    encoding: "utf-8",
    maxBuffer: 16 * 1024 * 1024,
  });
  return JSON.parse(raw) as ProbeOutput;
}

describe("Session 2 dynamic geometry Scene3D acceptance", () => {
  const data = generateDynamicScenes();

  function assertSceneHygiene(scene: Scene3D) {
    expect(hopLeScene3D(scene)).toBe(true);
    const steps = scene.formation?.steps ?? [];
    expect(steps.length).toBeGreaterThanOrEqual(2);
    for (let i = 1; i < steps.length; i++) {
      const prevSet = new Set(steps[i - 1].visible_ids);
      for (const vid of prevSet) {
        expect(steps[i].visible_ids).toContain(vid);
      }
      expect(RAW_LEAK_RE.test(steps[i].learner_text)).toBe(false);
      expect(MACHINE_ID_RE.test(steps[i].learner_text)).toBe(false);
    }
    for (const ev of scene.events ?? []) {
      expect(MACHINE_ID_RE.test(String(ev.learner_text ?? ""))).toBe(false);
    }
    for (const obj of scene.objects) {
      expect(RAW_LEAK_RE.test(String(obj.label ?? ""))).toBe(false);
      for (const fld of ["label", "display_label", "notation", "role"] as const) {
        expect(MACHINE_ID_RE.test(String(obj[fld] ?? ""))).toBe(false);
      }
    }
  }

  it("renders dynamic circumscribed sphere (curved_solid ball) cleanly through Scene3DView primitives", () => {
    expect(data.sphere.answer).toBe("a√3");
    assertSceneHygiene(data.sphere.scene3d);
    const sphereObj = data.sphere.scene3d.objects.find(
      (o: SceneObject) => o.type === "curved_solid" && o.curved_kind === "ball",
    );
    expect(sphereObj).toBeDefined();
    expect(sphereObj?.anchor).toHaveLength(3);
    expect(sphereObj?.radius_sq).toBe("3");

    const group = buildObject3D(sphereObj!, false);
    expect(group).toBeTruthy();
    const camera = new THREE.PerspectiveCamera(45, 1.5, 0.1, 100);
    camera.position.set(8, 6, 8);
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld(true);
    updateCanonicalEdgeVisibility(group!, camera, "1280x720@1");
  });

  it("renders dynamic cross-section and plane-intersection Scene3D objects safely", () => {
    assertSceneHygiene(data.section.scene3d);
    const secObj = data.section.scene3d.objects.find((o: SceneObject) => o.type === "section");
    expect(secObj).toBeDefined();
    expect(secObj?.polygon?.length).toBeGreaterThanOrEqual(3);
    expect(buildObject3D(secObj!, false)).toBeTruthy();

    assertSceneHygiene(data.intersection.scene3d);
    const lineObj = data.intersection.scene3d.objects.find(
      (o: SceneObject) => o.type === "line3" && o.origin === "derived",
    );
    expect(lineObj).toBeDefined();
    expect(buildObject3D(lineObj!, false)).toBeTruthy();
  });

  it("switches multi-plan parallel-plane distance Scene3D bundles consistently", () => {
    expect(data.parallelPlanes.planCount).toBeGreaterThanOrEqual(2);
    expect(data.parallelPlanes.answers.every((a) => a === "a√3/3")).toBe(true);
    for (const sc of data.parallelPlanes.scenes) {
      assertSceneHygiene(sc);
    }
  });

  it("transforms non-orthonormal Gram-chart oblique S.ABC 60deg circumsphere (8πa²) and true S4-06 OABC (9πa²) into Euclidean vertices", () => {
    expect(data.obliqueSabcSphere.planCount).toBeGreaterThanOrEqual(2);
    expect(data.obliqueSabcSphere.answers.every((a) => a === "8πa²")).toBe(true);
    for (const sc of data.obliqueSabcSphere.scenes) {
      assertSceneHygiene(sc);
      expect(sc.chart_metric).toBeTruthy();

      const dayObj = sc.objects.find((o) => o.id === "day_ABC");
      expect(dayObj?.label).toBe("(ABC)");
      const sphRaw = sc.objects.find((o) => o.id === "sph_out");
      expect(sphRaw?.label).toBe("(S)");
      expect(sphRaw?.display_label).toBe("(S)");

      const euclid = veKhongGian(sc);
      const ball = euclid.objects.find((o) => o.id === "sph_out");
      const solid = euclid.objects.find((o) => o.id === "solid_main");
      expect(ball?.anchor).toHaveLength(3);
      expect(solid?.vertices?.length).toBeGreaterThanOrEqual(4);
      const center = ball!.anchor!.map(toNumber);
      const rSq = toNumber(ball!.radius_sq!);
      expect(rSq).toBeCloseTo(2, 8);
      for (const v of solid!.vertices!) {
        const pv = v.map(toNumber);
        const dSq =
          (pv[0] - center[0]) ** 2 +
          (pv[1] - center[1]) ** 2 +
          (pv[2] - center[2]) ** 2;
        expect(dSq).toBeCloseTo(rSq, 8);
      }
      expect(buildObject3D(ball!, false)).toBeTruthy();

      // Scrubbing check 0 -> N -> 0
      const steps = sc.formation!.steps;
      for (let i = 0; i < steps.length; i++) {
        expect(steps[i].visible_ids.length).toBeGreaterThan(0);
      }
      for (let i = steps.length - 1; i >= 0; i--) {
        expect(steps[i].visible_ids.length).toBeLessThanOrEqual(steps[steps.length - 1].visible_ids.length);
      }
    }

    expect(data.s406TetraSphere.planCount).toBeGreaterThanOrEqual(1);
    expect(data.s406TetraSphere.answers.every((a) => a === "9πa²")).toBe(true);
    for (const sc of data.s406TetraSphere.scenes) {
      assertSceneHygiene(sc);
      expect(sc.chart_metric).toBeTruthy();

      const sphRaw = sc.objects.find((o) => o.id === "sph_out");
      expect(sphRaw?.label).toBe("(S)");
      expect(sphRaw?.display_label).toBe("(S)");

      const euclid = veKhongGian(sc);
      const ball = euclid.objects.find((o) => o.id === "sph_out");
      const solid = euclid.objects.find((o) => o.id === "solid_main");
      expect(ball?.anchor).toHaveLength(3);
      expect(solid?.vertices?.length).toBeGreaterThanOrEqual(4);
      const center = ball!.anchor!.map(toNumber);
      const rSq = toNumber(ball!.radius_sq!);
      expect(rSq).toBeCloseTo(2.25, 8);
      for (const v of solid!.vertices!) {
        const pv = v.map(toNumber);
        const dSq =
          (pv[0] - center[0]) ** 2 +
          (pv[1] - center[1]) ** 2 +
          (pv[2] - center[2]) ** 2;
        expect(dSq).toBeCloseTo(rSq, 8);
      }
      expect(buildObject3D(ball!, false)).toBeTruthy();

      const steps = sc.formation!.steps;
      for (let i = 0; i < steps.length; i++) {
        expect(steps[i].visible_ids.length).toBeGreaterThan(0);
      }
      for (let i = steps.length - 1; i >= 0; i--) {
        expect(steps[i].visible_ids.length).toBeLessThanOrEqual(steps[steps.length - 1].visible_ids.length);
      }
    }
  });
});
