import type { Exact, ExactVec3, Scene3D, SceneObject } from "./scene3d-model";

/** Toạ độ chính xác: chuỗi phân số như `"0"`, `"2"`, `"1/2"`, `"-3/4"`. */
export type { Exact, ExactVec3 };
export type Vec3 = [number, number, number];
export type Frac = readonly [bigint, bigint];
export type FracVec3 = readonly [Frac, Frac, Frac];

const EPS_CHART_SPD = 1e-12;

/** Điểm chuyển đổi duy nhất từ biểu diễn phân số chính xác sang `number` IEEE-754. */
export function toNumber(s: Exact): number {
  const t = String(s).trim();
  const m = /^(-?\d+)(?:\/(\d+))?$/.exec(t);
  if (!m) throw new Error(`Toạ độ không phải phân số hợp lệ: ${JSON.stringify(s)}`);
  const tu = Number(m[1]);
  const mau = m[2] === undefined ? 1 : Number(m[2]);
  if (mau === 0) throw new Error(`Mẫu số bằng 0: ${JSON.stringify(s)}`);
  return tu / mau;
}

export function hopLeChartMetric(chart_metric: unknown): boolean {
  if (chart_metric == null) return true;
  if (
    !Array.isArray(chart_metric) ||
    chart_metric.length !== 3 ||
    chart_metric.some((row) => !Array.isArray(row) || row.length !== 3)
  ) {
    return false;
  }
  const G: number[][] = [];
  for (const r of chart_metric) {
    const row: number[] = [];
    for (const cell of r) {
      if (typeof cell !== "string" || cell.trim() === "") return false;
      try {
        const val = toNumber(cell);
        if (!Number.isFinite(val)) return false;
        row.push(val);
      } catch {
        return false;
      }
    }
    G.push(row);
  }
  for (let i = 0; i < 3; i++) {
    for (let j = i + 1; j < 3; j++) {
      if (Math.abs(G[i][j] - G[j][i]) > EPS_CHART_SPD) return false;
    }
  }
  const d0 = G[0][0];
  if (!(d0 > EPS_CHART_SPD)) return false;
  const l00 = Math.sqrt(d0);
  const l10 = G[1][0] / l00;
  const l20 = G[2][0] / l00;
  const d1 = G[1][1] - l10 * l10;
  if (!(d1 > EPS_CHART_SPD)) return false;
  const l11 = Math.sqrt(d1);
  const l21 = (G[2][1] - l20 * l10) / l11;
  const d2 = G[2][2] - l20 * l20 - l21 * l21;
  return d2 > EPS_CHART_SPD;
}

/**
 * Kiểm hình dạng `Scene3D` tại biên nhận — tách nhẹ khỏi `scene3d-model.ts`
 * để shell/store/router không kéo phần trình chiếu 3D vào entry bundle.
 */
export function hopLeScene3D(x: unknown): x is Scene3D {
  if (!x || typeof x !== "object") return false;
  const s = x as Partial<Scene3D>;
  return (
    Array.isArray(s.objects) &&
    s.objects.length > 0 &&
    Array.isArray(s.events) &&
    s.events.length > 0 &&
    Array.isArray(s.free_objects) &&
    hopLeChartMetric(s.chart_metric)
  );
}

/** Kiểm tính xác định dương của `chart_metric` và ngưỡng hiển thị toạ độ khi validate envelope, không kéo `scene3d-chart.ts`. */
export function kiemChartMetricCholesky(scene: Scene3D): void {
  const g = scene.chart_metric;
  if (g == null) return;
  if (!hopLeChartMetric(g)) {
    throw new Error("chart_metric phải là ma trận 3×3 đối xứng xác định dương, phần tử là phân số hữu hạn.");
  }
  const G = g.map((r) => r.map(toNumber));
  const l00 = Math.sqrt(G[0][0]);
  const l10 = G[1][0] / l00;
  const l20 = G[2][0] / l00;
  const l11 = Math.sqrt(G[1][1] - l10 * l10);
  const l21 = (G[2][1] - l20 * l10) / l11;
  const l22 = Math.sqrt(G[2][2] - l20 * l20 - l21 * l21);
  const t: [[number, number, number], [number, number, number], [number, number, number]] = [
    [l00, l10, l20],
    [0, l11, l21],
    [0, 0, l22],
  ];
  const invT: [[number, number, number], [number, number, number], [number, number, number]] = [
    [1 / l00, 0, 0],
    [-l10 / (l00 * l11), 1 / l11, 0],
    [(l10 * l21 - l20 * l11) / (l00 * l11 * l22), -l21 / (l11 * l22), 1 / l22],
  ];
  const checkVec = (mat: typeof t, v: ExactVec3) => {
    const x = toNumber(v[0]);
    const y = toNumber(v[1]);
    const z = toNumber(v[2]);
    for (let i = 0; i < 3; i += 1) {
      const scaled = Math.round((mat[i][0] * x + mat[i][1] * y + mat[i][2] * z) * 1e9);
      if (!Number.isFinite(scaled) || Math.abs(scaled) >= 1e21) {
        throw new Error("Toạ độ vượt giới hạn hiển thị an toàn.");
      }
    }
  };
  for (const o of scene.objects) {
    for (const k of ["xyz", "point", "point_a", "point_b", "anchor", "rim_point", "center", "direction", "major_dir", "minor_dir"] as const) {
      if (o[k]) checkVec(t, o[k] as ExactVec3);
    }
    if (o.apex_or_top) checkVec(t, o.apex_or_top);
    if (o.normal) checkVec(invT, o.normal);
    if (o.endpoints) for (const v of o.endpoints) checkVec(t, v);
    if (o.vertices) for (const v of o.vertices) checkVec(t, v);
    if (o.polygon) for (const v of o.polygon) checkVec(t, v);
  }
}

/** Đếm số bước dựng hình học (khớp `geometryTimeline(scene).length`), không kéo `scene3d-model.ts`. */
export function geometryStepCountLite(scene: Scene3D): number {
  const n = scene.formation?.steps.length ?? scene.events.length;
  if (n <= 0) return 0;
  const loaiOf = (k: number) =>
    scene.formation?.steps[k]?.semantic_kind ?? scene.events.find((e) => e.step_index === k)?.semantic_kind;
  const kinds = Array.from({ length: n }, (_, k) => loaiOf(k));
  const coLoai = kinds.every((l) => !!l && l !== "LEGACY_UNTYPED_EVENT");
  if (!coLoai) return n;

  const diemKhoi = new Set(
    scene.objects.flatMap((o) =>
      o.type === "solid" || o.type === "curved_solid" ? [...(o.depends ?? []), ...(o.vertex_ids ?? [])] : [],
    ),
  );
  const chiDeDo = new Set(
    scene.objects
      .filter((o) => {
        const vai = o.formation_roles ?? [];
        const nhom = o.display_group ?? [];
        const con = scene.objects.filter((x) => x.depends?.includes(o.id));
        return (
          o.type === "plane3" &&
          o.origin === "derived" &&
          vai.length === 1 &&
          vai[0] === "CONSTRUCT_AUXILIARY_GEOMETRY" &&
          !nhom.includes("given") &&
          !nhom.includes("target") &&
          con.length > 0 &&
          con.every((x) => x.type === "quantity") &&
          (o.depends ?? []).length >= 3 &&
          (o.depends ?? []).every((id) => diemKhoi.has(id))
        );
      })
      .map((o) => o.id),
  );
  const ve = new Set(
    scene.objects.filter((o) => o.render !== "readout" && o.render !== "non_visual" && !chiDeDo.has(o.id)).map((o) => o.id),
  );

  const visiblePrefixIds = (k: number): string[] => {
    const s = scene.formation?.steps[k];
    if (s) return s.visible_ids.filter((id) => ve.has(id)).sort();
    const hien = new Set(scene.free_objects);
    for (const e of scene.events) {
      if (e.step_index > k) break;
      if (e.object) hien.add(e.object);
      if (Array.isArray(e.objects)) for (const obj of e.objects) hien.add(obj);
      if (Array.isArray(e.retires)) for (const obj of e.retires) hien.delete(obj);
    }
    return scene.objects.filter((o) => hien.has(o.id) && ve.has(o.id)).map((o) => o.id).sort();
  };

  const sigOf = (k: number): string => {
    const s = scene.formation?.steps[k];
    const hien = visiblePrefixIds(k);
    const tienDo = (s?.geometry_progress ?? []).map((p) => [
      p.object_id,
      p.visible_edge_ids.length,
      p.closed,
      p.fill_visible,
    ]);
    return JSON.stringify([hien, tienDo]);
  };

  let count = 0;
  let prevSig = "";
  for (let k = 0; k < n; k += 1) {
    const sig = sigOf(k);
    if (k === 0 || (kinds[k] === "GEOMETRY_CONSTRUCTION" && sig !== prevSig)) {
      count += 1;
    }
    prevSig = sig;
  }
  return count;
}

function gcdBig(a: bigint, b: bigint): bigint {
  let x = a < 0n ? -a : a;
  let y = b < 0n ? -b : b;
  while (y !== 0n) {
    const r = x % y;
    x = y;
    y = r;
  }
  return x === 0n ? 1n : x;
}

export function normFrac(num: bigint, den: bigint): Frac {
  if (den === 0n) return [0n, 1n];
  const sign = den < 0n ? -1n : 1n;
  const n = num * sign;
  const d = den * sign;
  if (n === 0n) return [0n, 1n];
  const g = gcdBig(n, d);
  return [n / g, d / g];
}

export function parseExactFrac(s: Exact): Frac {
  const m = /^(-?\d+)(?:\/(\d+))?$/.exec(String(s).trim());
  if (!m) return [0n, 1n];
  return normFrac(BigInt(m[1]), m[2] === undefined ? 1n : BigInt(m[2]));
}

export function fAdd(a: Frac, b: Frac): Frac {
  return normFrac(a[0] * b[1] + b[0] * a[1], a[1] * b[1]);
}
export function fSub(a: Frac, b: Frac): Frac {
  return normFrac(a[0] * b[1] - b[0] * a[1], a[1] * b[1]);
}
export function fMul(a: Frac, b: Frac): Frac {
  return normFrac(a[0] * b[0], a[1] * b[1]);
}
export function fDiv(a: Frac, b: Frac): Frac {
  return normFrac(a[0] * b[1], a[1] * b[0]);
}
export function fEq(a: Frac, b: Frac): boolean {
  return a[0] === b[0] && a[1] === b[1];
}
export function fIsZero(a: Frac): boolean {
  return a[0] === 0n;
}

export function parseFracVec3(v: ExactVec3): FracVec3 {
  return [parseExactFrac(v[0]), parseExactFrac(v[1]), parseExactFrac(v[2])];
}
export function vSub(a: FracVec3, b: FracVec3): FracVec3 {
  return [fSub(a[0], b[0]), fSub(a[1], b[1]), fSub(a[2], b[2])];
}
export function vAdd(a: FracVec3, b: FracVec3): FracVec3 {
  return [fAdd(a[0], b[0]), fAdd(a[1], b[1]), fAdd(a[2], b[2])];
}
export function vIsZero(v: FracVec3): boolean {
  return fIsZero(v[0]) && fIsZero(v[1]) && fIsZero(v[2]);
}
export function vCross(a: FracVec3, b: FracVec3): FracVec3 {
  return [
    fSub(fMul(a[1], b[2]), fMul(a[2], b[1])),
    fSub(fMul(a[2], b[0]), fMul(a[0], b[2])),
    fSub(fMul(a[0], b[1]), fMul(a[1], b[0])),
  ];
}
export function vScaleFrac(s: Frac, v: FracVec3): FracVec3 {
  return [fMul(s, v[0]), fMul(s, v[1]), fMul(s, v[2])];
}
export function vParallel(a: FracVec3, b: FracVec3): boolean {
  return !vIsZero(a) && !vIsZero(b) && vIsZero(vCross(a, b));
}

export function metricDot(u: FracVec3, v: FracVec3, chartMetric?: Exact[][]): Frac {
  if (!chartMetric || chartMetric.length !== 3) {
    return fAdd(fAdd(fMul(u[0], v[0]), fMul(u[1], v[1])), fMul(u[2], v[2]));
  }
  let acc: Frac = [0n, 1n];
  for (let i = 0; i < 3; i += 1) {
    for (let j = 0; j < 3; j += 1) {
      const gij = parseExactFrac(chartMetric[i]?.[j] ?? "0");
      acc = fAdd(acc, fMul(fMul(u[i], gij), v[j]));
    }
  }
  return acc;
}

export const UNCERTIFIED_SOURCE_TOKENS = new Set([
  "LAYOUT_DERIVED",
  "ILLUSTRATIVE_CONFIGURATION",
  "ILLUSTRATIVE_CHOICE",
  "MODEL_ASSUMPTION",
  "UNVERIFIED",
]);

export function hasUncertifiedObjectSource(obj: SceneObject | undefined): boolean {
  const src = obj?.source as Record<string, unknown> | undefined;
  if (!src) return false;
  if (src.is_given === false) return true;
  if (src.binding === "AUXILIARY" || src.provenance === "DISPLAY_ONLY") return true;
  if (typeof src.provenance === "string" && UNCERTIFIED_SOURCE_TOKENS.has(src.provenance.trim())) return true;
  if (typeof src.assumption === "string" && UNCERTIFIED_SOURCE_TOKENS.has(src.assumption.trim())) return true;
  if (
    typeof src.assumption === "string"
    && src.assumption.trim().length > 0
    && src.assumption.trim() !== "hệ trục do đề chọn"
  ) {
    return true;
  }
  return false;
}

export const _problemContextByScene = new WeakMap<object, { title?: string | null; statement?: string | null }>();

export function attachProblemContextToScene(
  scene: Pick<Scene3D, "objects">,
  ctx: { title?: string | null; statement?: string | null },
): void {
  if (!scene || typeof scene !== "object") return;
  if (!ctx.title && !ctx.statement) return;
  _problemContextByScene.set(scene as object, ctx);
}

export interface AxialCurvedOrthogonality {
  isRightCertified: boolean;
  isOblique: boolean;
  isTiltedAxisInSpace: boolean;
  baseNormal: FracVec3 | null;
  isIllustrativeBasePlane?: boolean;
}

export function inspectAxialCurvedOrthogonalityRaw(
  exactScene: Pick<Scene3D, "objects" | "chart_metric">,
  cs: SceneObject,
  gMetric: Exact[][] | undefined = exactScene.chart_metric,
): AxialCurvedOrthogonality {
  const exactById = new Map(exactScene.objects.map((o) => [o.id, o]));
  const s = exactById.get(cs.id) ?? cs;
  const sApexOrTop = s.apex_or_top ?? (s as SceneObject & { apex?: ExactVec3 | null }).apex ?? undefined;
  if (
    s.type !== "curved_solid"
    || (s.curved_kind !== "cylinder" && s.curved_kind !== "cone")
    || !s.anchor
    || !sApexOrTop
  ) {
    return { isRightCertified: false, isOblique: false, isTiltedAxisInSpace: false, baseNormal: null };
  }
  const A = parseFracVec3(s.anchor);
  const T = parseFracVec3(sApexOrTop);
  const ax = vSub(T, A);
  if (vIsZero(ax)) {
    return { isRightCertified: false, isOblique: false, isTiltedAxisInSpace: false, baseNormal: null };
  }
  const zAxis: FracVec3 = [
    [0n, 1n],
    [0n, 1n],
    [1n, 1n],
  ];
  const isTiltedAxisInSpace = !vParallel(ax, zAxis);

  let isOblique = false;
  let hasCapCircleNormal = false;
  let hasAuthoritativeCapCircleNormal = false;
  let baseNormal: FracVec3 = ax;
  let sampleRimVec: FracVec3 | null = null;

  for (const c of exactScene.objects) {
    if (c.type !== "circle3" || !c.center || !c.normal) continue;
    const isBaseCap =
      c.surface_role === "BASE_REGION"
      || ((c.depends ?? []).includes(s.id) && (vIsZero(vSub(parseFracVec3(c.center), A)) || vIsZero(vSub(parseFracVec3(c.center), T))));
    if (!isBaseCap) continue;
    const cCenter = parseFracVec3(c.center);
    if (!vIsZero(vSub(cCenter, A)) && !vIsZero(vSub(cCenter, T))) continue;
    const nCap = parseFracVec3(c.normal);
    if (!vIsZero(nCap)) {
      hasCapCircleNormal = true;
      if (c.authoritative !== false && !hasUncertifiedObjectSource(c)) {
        hasAuthoritativeCapCircleNormal = true;
      }
      baseNormal = nCap;
      if (!vParallel(nCap, ax)) {
        isOblique = true;
      }
    }
  }

  if (s.rim_point) {
    const P = parseFracVec3(s.rim_point);
    if (!vIsZero(vSub(P, A)) && !vIsZero(vSub(P, T))) {
      const rBase = vSub(P, A);
      const rTop = vSub(P, T);
      const orthoBase = fIsZero(metricDot(rBase, ax, gMetric));
      const orthoTop = s.curved_kind === "cylinder" && fIsZero(metricDot(rTop, ax, gMetric));
      if (!sampleRimVec && !vIsZero(vCross(rBase, ax))) sampleRimVec = rBase;
      if (!orthoBase && !orthoTop) {
        isOblique = true;
      }
    }
  }

  for (const depId of s.depends ?? []) {
    const pt = exactById.get(depId);
    if (!pt || pt.type !== "point3" || !pt.xyz) continue;
    const P = parseFracVec3(pt.xyz);
    if (vIsZero(vSub(P, A)) || vIsZero(vSub(P, T))) continue;
    const rBase = vSub(P, A);
    const rTop = vSub(P, T);
    const orthoBase = fIsZero(metricDot(rBase, ax, gMetric));
    const orthoTop = s.curved_kind === "cylinder" && fIsZero(metricDot(rTop, ax, gMetric));
    if (!sampleRimVec && !vIsZero(vCross(rBase, ax))) sampleRimVec = rBase;
    if (!orthoBase && !orthoTop) {
      isOblique = true;
    }
  }

  const textTag = `${s.label ?? ""} ${s.role ?? ""}`;
  const declaredObliqueText =
    (/\b(trụ|nón)\s+xiên\b/iu.test(textTag) && !/\btrục\s+xiên\b/iu.test(textTag))
    || /\bkhông\s+vuông\s+góc\b/iu.test(textTag)
    || /không\s*⊥/u.test(textTag);
  const sSrc = s.source as Record<string, unknown> | undefined;
  const declaredIllustrative =
    sSrc?.is_given === false
    || sSrc?.assumption === "ILLUSTRATIVE_CONFIGURATION"
    || sSrc?.assumption === "LAYOUT_DERIVED"
    || sSrc?.provenance === "LAYOUT_DERIVED";

  if (declaredObliqueText || declaredIllustrative) {
    isOblique = true;
  }

  let isIllustrativeBasePlane = false;
  if (isOblique && !hasAuthoritativeCapCircleNormal) {
    isIllustrativeBasePlane = true;
    if (!hasCapCircleNormal && sampleRimVec && !vIsZero(vCross(sampleRimVec, ax))) {
      const perpInPlane = vCross(vCross(sampleRimVec, ax), sampleRimVec);
      if (!vIsZero(perpInPlane) && !vParallel(perpInPlane, ax)) {
        baseNormal = perpInPlane;
      } else {
        const tiltedAroundRim = vAdd(ax, vCross(sampleRimVec, ax));
        if (!vIsZero(tiltedAroundRim) && !vParallel(tiltedAroundRim, ax)) {
          baseNormal = tiltedAroundRim;
        }
      }
    }
  }

  return {
    isRightCertified: !isOblique,
    isOblique,
    isTiltedAxisInSpace,
    baseNormal,
    ...(isIllustrativeBasePlane ? { isIllustrativeBasePlane: true } : {}),
  };
}

const GENERIC_SOURCE_CALL_TITLE_RE = /^dựng hình từ lời gọi hàm có nguồn$/iu;
const SOLID_PREFIX_RE =
  /^(?:cho\s+|xét\s+|một\s+)?((?:hình\s+chóp(?:\s+(?:đều|tứ\s+giác(?:\s+đều)?|tam\s+giác(?:\s+đều)?|cụt(?:\s+đều)?))?|(?:hình\s+)?lăng\s+trụ(?:\s+(?:đứng|xiên|đều|tam\s+giác|tứ\s+giác)){0,2}|hình\s+hộp(?:\s+chữ\s+nhật)?|hình\s+lập\s+phương|tứ\s+diện(?:\s+đều)?|hình\s+nón(?:\s+cụt)?|hình\s+trụ|hình\s+cầu|mặt\s+cầu)(?:\s+[A-ZĐ0-9'′]+\.[A-ZĐ0-9'′]+|\s+[A-ZĐ0-9'′]+(?!\.[A-Za-zĐ0-9'′])|\s+tâm\s+[A-ZĐ0-9'′]+)?)(?=\s+(?:có|biết|với|nằm|tâm|cạnh|bán\s+kính|đường|chiều|nhận)(?=\s|[,.]|$)|[,.]|$)/iu;
// A goal clause ends at sentence punctuation, but a dot glued to a vertex name or digit is notation, not a sentence
// end: `S.ABCD`, `ABC.A'B'C'`, `2.5` must stay whole (the title used to stop at "khối chóp S").
const GOAL_CLAUSE_BODY = String.raw`(?:[^.?!;\n]|\.(?=[A-ZĐ0-9'′]))+`;
const GOAL_CLAUSE_RE = new RegExp(
  String.raw`(?:^|[.;,]\s*)(?:hãy\s+)?((?:tính|tìm|xác\s+định)\s+${GOAL_CLAUSE_BODY})`,
  "giu",
);

function truncateAtWordBoundarySafe(text: string, maxLen: number): string {
  const clean = text.normalize("NFC").replace(/\s+/gu, " ").trim();
  if (clean.length <= maxLen) return clean;
  const slice = clean.slice(0, maxLen - 1);
  // Find safe whitespace cut outside balanced (...) parentheses
  let best = -1;
  let depth = 0;
  for (let i = 0; i < slice.length; i += 1) {
    const ch = slice[i];
    if (ch === "(") depth += 1;
    else if (ch === ")" && depth > 0) depth -= 1;
    else if (ch === " " && depth === 0 && i >= 12) best = i;
  }
  if (best < 12) {
    best = slice.lastIndexOf(" ");
  }
  const head = (best >= 12 ? slice.slice(0, best) : slice).replace(/[,;:\s-]+$/u, "").trim();
  return `${head}…`;
}

function capitalizeViFirst(text: string): string {
  const t = text.trim();
  if (!t) return "";
  return t.charAt(0).toUpperCase() + t.slice(1);
}

export function deriveReadableGeometryTitle(
  problemStatement?: string | null,
  scene?: Scene3D | null,
): string {
  const stmt = (problemStatement ?? "").normalize("NFC").replace(/\s+/gu, " ").trim();
  if (stmt) {
    const solidMatch = SOLID_PREFIX_RE.exec(stmt);
    const solidPart = solidMatch?.[1] ? capitalizeViFirst(solidMatch[1]) : "";
    let goalPart = "";
    GOAL_CLAUSE_RE.lastIndex = 0;
    let gm: RegExpExecArray | null;
    while ((gm = GOAL_CLAUSE_RE.exec(stmt)) !== null) {
      if (gm[1]?.trim()) {
        goalPart = gm[1].trim();
      }
    }
    if (goalPart) {
      goalPart = goalPart
        .replace(/^(?:tính|tìm|xác\s+định)\s+/iu, "")
        .replace(/\s+(?:đó|này|của\s+hình\s+chóp\s+đó|của\s+khối\s+(?:chóp|cầu|nón|trụ|lăng\s+trụ)\s+đó)$/iu, "")
        .replace(/[.?!;\s]+$/u, "")
        .trim();
      goalPart = capitalizeViFirst(goalPart);
    }
    if (solidPart && goalPart) {
      const combined = `${solidPart} — ${goalPart}`;
      return truncateAtWordBoundarySafe(combined, 68);
    }
    const stripped = stmt
      .replace(/^(?:cho\s+|xét\s+)/iu, "")
      .replace(/[.?!;\s]+$/u, "")
      .trim();
    if (stripped) {
      return truncateAtWordBoundarySafe(capitalizeViFirst(stripped), 64);
    }
  }
  const solidObj = scene?.objects?.find(
    (o) =>
      (o.type === "solid" || o.type === "curved_solid" || o.type === "sphere3")
      && typeof o.label === "string"
      && o.label.trim().length > 0,
  );
  if (solidObj?.label) {
    return truncateAtWordBoundarySafe(`Mô phỏng ${solidObj.label.trim().toLowerCase()}`, 64);
  }
  return "Mô phỏng hình học 3D";
}

export function normalizeCylinderEnvelopeTitle(
  rawTitle: string | null | undefined,
  scene?: Scene3D | null,
  problemStatement?: string | null,
): string {
  const title = rawTitle ?? "";
  if (scene && /hình\s+trụ\s+(?:có\s+)?trục\s+xiên|hình\s+trụ\s+xiên/iu.test(title)) {
    const cyl = scene.objects?.find((o) => o.type === "curved_solid" && o.curved_kind === "cylinder");
    if (cyl) {
      const ortho = inspectAxialCurvedOrthogonalityRaw(scene, cyl);
      if (ortho.isRightCertified && !ortho.isOblique) {
        return "Hình trụ tròn xoay có trục đặt nghiêng";
      }
    }
  }
  const trimmed = title.trim();
  if (
    GENERIC_SOURCE_CALL_TITLE_RE.test(trimmed)
    || (!trimmed && Boolean((problemStatement ?? "").trim()))
  ) {
    return deriveReadableGeometryTitle(problemStatement, scene);
  }
  return title;
}
