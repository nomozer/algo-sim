import { renderToString } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GEOMETRY_SAMPLES } from "../data/geometry-samples";
import { registerAllSimulations } from "../simulations";
import type { SimulationEnvelope } from "../simulations/types";
import {
  canEditConstructionSteps,
  useAuthStore,
  type AuthUser,
  type Entitlement,
  type Role,
} from "../state/auth";
import { __resetHistoryForTest } from "../state/history";
import { useAppStore } from "../state/store";
import { SimulationWorkspace } from "./SimulationWorkspace";

registerAllSimulations();

const sample11 = GEOMETRY_SAMPLES.find((s) => s.id === "chop-mat-cau-ngoai-tiep")!;

function setAuthState(params: {
  resolved: boolean;
  user: AuthUser | null;
  entitlement?: Partial<Entitlement>;
}) {
  const ent: Entitlement = {
    canRunSimulation: true,
    canPersistHistory: params.user !== null,
    canEditConstructionSteps:
      params.user !== null &&
      (params.user.role === "admin" || params.user.role === "teacher") &&
      !["suspended", "pending_activation", "pending_teacher"].includes(params.user.status ?? ""),
    trialsLeft: params.user ? null : 1,
    ...(params.entitlement ?? {}),
  };
  useAuthStore.setState({
    resolved: params.resolved,
    user: params.user,
    entitlement: ent,
  });
  Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
}

function makeUser(overrides: Partial<AuthUser> & { role: Role }): AuthUser {
  return {
    id: 10,
    email: "user@example.test",
    displayName: "Test User",
    mustChangePassword: false,
    status: overrides.role === "teacher" ? "verified" : "active",
    ...overrides,
  };
}

describe("Phase C.1 (P2/P5) — Model 2 Construction Step Editor Frontend Authorization", () => {
  beforeEach(() => {
    __resetHistoryForTest();
    useAppStore.getState().reset();
    const env = structuredClone(sample11.envelope) as unknown as SimulationEnvelope;
    useAppStore.getState().loadEnvelope(env, sample11.id);
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("hides pencil button completely when auth is still loading (zero flicker) or user is Guest", () => {
    setAuthState({ resolved: false, user: null });
    expect(canEditConstructionSteps(useAuthStore.getState())).toBe(false);
    const loadingHtml = renderToString(<SimulationWorkspace />);
    expect(loadingHtml).toContain('id="dock-steps-ul"');
    expect(loadingHtml).not.toContain("step-edit-pencil-btn");

    setAuthState({ resolved: true, user: null });
    expect(canEditConstructionSteps(useAuthStore.getState())).toBe(false);
    const guestHtml = renderToString(<SimulationWorkspace />);
    expect(guestHtml).toContain('id="dock-steps-ul"');
    expect(guestHtml).not.toContain("step-edit-pencil-btn");
  });

  it("hides pencil button for Student, Pending Teacher, Locked Teacher, Pending Activation Teacher, and Unknown Role", () => {
    const deniedCases: Array<{ label: string; user: AuthUser }> = [
      { label: "student", user: makeUser({ id: 21, role: "student", status: "active" }) },
      { label: "pending_teacher", user: makeUser({ id: 22, role: "student", status: "pending_teacher" }) },
      { label: "locked_teacher", user: makeUser({ id: 23, role: "teacher", status: "suspended" }) },
      { label: "pending_activation_teacher", user: makeUser({ id: 24, role: "teacher", status: "pending_activation" }) },
      { label: "unknown_role", user: makeUser({ id: 25, role: "moderator" as Role, status: "active" }) },
    ];

    for (const c of deniedCases) {
      setAuthState({ resolved: true, user: c.user });
      expect(canEditConstructionSteps(useAuthStore.getState()), c.label).toBe(false);
      const html = renderToString(<SimulationWorkspace />);
      expect(html, `Denied case ${c.label} MUST still see construction steps`).toContain('id="dock-steps-ul"');
      expect(html, `Denied case ${c.label} MUST NOT see pencil trigger`).not.toContain("step-edit-pencil-btn");
    }
  });

  it("fails closed when server entitlement explicitly sets canEditConstructionSteps=false", () => {
    setAuthState({
      resolved: true,
      user: makeUser({ id: 30, role: "teacher", status: "verified" }),
      entitlement: { canEditConstructionSteps: false },
    });
    expect(canEditConstructionSteps(useAuthStore.getState())).toBe(false);
    const html = renderToString(<SimulationWorkspace />);
    expect(html).not.toContain("step-edit-pencil-btn");
  });

  it("renders pencil button for eligible Teacher and Admin while preserving exact original markup", () => {
    for (const allowedUser of [
      makeUser({ id: 40, role: "teacher", status: "verified" }),
      makeUser({ id: 41, role: "admin", status: "active" }),
    ]) {
      setAuthState({ resolved: true, user: allowedUser });
      expect(canEditConstructionSteps(useAuthStore.getState())).toBe(true);
      const html = renderToString(<SimulationWorkspace />);
      expect(html).toContain("step-edit-pencil-btn");
      expect(html).not.toContain("step-edit-textarea");
    }
  });

  it("drops editing permission immediately when Teacher is demoted or logged out while preserving step list", () => {
    setAuthState({ resolved: true, user: makeUser({ id: 50, role: "teacher", status: "verified" }) });
    expect(renderToString(<SimulationWorkspace />)).toContain("step-edit-pencil-btn");

    // Demote Teacher -> Student
    setAuthState({
      resolved: true,
      user: makeUser({ id: 50, role: "student", status: "active" }),
      entitlement: { canEditConstructionSteps: false },
    });
    const afterDemote = renderToString(<SimulationWorkspace />);
    expect(afterDemote).not.toContain("step-edit-pencil-btn");
    expect(afterDemote).toContain('id="dock-steps-ul"');

    // Logout -> Guest
    setAuthState({ resolved: true, user: null });
    const afterLogout = renderToString(<SimulationWorkspace />);
    expect(afterLogout).not.toContain("step-edit-pencil-btn");
    expect(afterLogout).toContain('id="dock-steps-ul"');
  });
});
