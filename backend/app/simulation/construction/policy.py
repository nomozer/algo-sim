# -*- coding: utf-8 -*-
"""Trainable construction policy (Model 2) — features, artifact runtime, search guidance, experience log.

The policy NEVER computes geometry and NEVER sees mutable state: it receives label-invariant
feature vectors (floats) for the candidate actions the planner already enumerated, and returns
one score per candidate. The planner turns scores into a priority offset for child states;
every child is still produced by `execute_operator` (exact kernel) and every plan is still
replayed by `verify_full_proof_and_scene` (L0–L4). Any policy fault ⇒ deterministic M0 order.

Weights are frozen at load time (no online learning). Training is offline in
`backend/scripts/construction_policy_pipeline.py`; stdlib only, no production dependency.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M

from .operators import OPERATOR_SPECS, SUPPORTED_GOAL_KINDS, GoalSpec

POLICY_FEATURE_SCHEMA = "construction-policy-features/1"
POLICY_ARTIFACT_SCHEMA = "construction-policy-artifact/1"
EXPERIENCE_SCHEMA = "construction-policy-experience/1"
POLICY_GUIDE_VERSION = "policy-guided-best-first/1"

OPERATOR_IDS: tuple[str, ...] = tuple(sorted(OPERATOR_SPECS))
GOAL_KINDS: tuple[str, ...] = tuple(sorted(SUPPORTED_GOAL_KINDS))
OP_CATEGORIES: tuple[str, ...] = ("line", "plane", "point", "relation", "section", "segment")
WITNESS_RELATIONS: tuple[str, ...] = (
    "common_perpendicular_witness",
    "dihedral_linear_angle_witness",
    "distance_transfer_line_to_point",
    "line_plane_intersection_witness",
    "parallel_line_plane",
    "perp_line_plane",
    "perp_point_line_witness",
    "perp_point_plane_witness",
    "planes_intersection_line",
    "section_of_solid_plane",
)


def operator_contract_hash() -> str:
    """Identity of the action space the policy was trained on (operator ids, categories, I/O types, goal kinds)."""
    payload = {
        "operators": [
            [oid, OPERATOR_SPECS[oid].category, list(OPERATOR_SPECS[oid].input_types), list(OPERATOR_SPECS[oid].output_types)]
            for oid in OPERATOR_IDS
        ],
        "goal_kinds": list(GOAL_KINDS),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


FEATURE_NAMES: tuple[str, ...] = (
    *(f"op={o}" for o in OPERATOR_IDS),
    *(f"cat={c}" for c in OP_CATEGORIES),
    *(f"goal={g}" for g in GOAL_KINDS),
    "origin_aux",
    "is_pending",
    "n_inputs",
    "inputs_goal_operand",
    "inputs_goal_operand_frac",
    "inputs_from_aux",
    "inputs_from_derived",
    "inputs_from_last_step",
    "op_uses_in_lineage",
    "depth",
    "aux_count",
    "pending_count",
    "unmet_goals",
    "goal_count",
    "state_heuristic",
    "log_siblings",
    *(f"rel={r}" for r in WITNESS_RELATIONS),
)
FEATURE_DIM = len(FEATURE_NAMES)


def _goal_point_refs(goal: GoalSpec) -> list[Any]:
    out: list[Any] = []
    for v in goal.operands.values():
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, (list, tuple)):
            out.extend(x for x in v if isinstance(x, str))
    return out


def _input_is_goal_operand(state: Any, goal: GoalSpec, oid: str, pts: dict[str, Any], chart_metric: M.Metric) -> bool:
    """Label-free: an input matches a goal operand if it IS a goal point/object, or a line/plane through the goal's point list."""
    obj = state.objects.get(oid)
    if obj is None:
        return False
    refs = [state.resolve_alias(r) for r in _goal_point_refs(goal)]
    if oid in refs:
        return True
    for key in ("line", "line1", "line2", "plane", "plane1", "plane2", "base"):
        ref = goal.operands.get(key)
        if not isinstance(ref, (list, tuple)):
            continue
        gpts = [pts.get(state.resolve_alias(x)) for x in ref if isinstance(x, str)]
        if not gpts or any(p is None for p in gpts):
            continue
        try:
            with M.using(chart_metric):
                if obj.object_kind == "plane3" and len(gpts) >= 3:
                    if all(obj.exact_value.signed_eval(p) == 0 for p in gpts):
                        return True
                elif obj.object_kind == "line3" and len(gpts) == 2:
                    if all(MS.distance_sq_point_line(p, obj.exact_value) == 0 for p in gpts):
                        return True
        except Exception:
            continue
    return False


def candidate_features(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cand: dict[str, Any],
    *,
    n_siblings: int,
    state_heuristic: float,
    memo: dict[Any, Any] | None = None,
) -> list[float]:
    """Label-invariant feature vector for one candidate action (no names, no coordinates, no oracle).

    `memo` (one dict per expanded state) caches the exact goal-operand tests shared by sibling candidates."""
    memo = {} if memo is None else memo
    op = cand["operator_id"]
    spec = OPERATOR_SPECS.get(op)
    goal_kind = cand.get("goal_kind")
    gen_goal = next((g for g in goals if g.goal_kind == goal_kind), goals[0] if goals else None)
    if "__pts__" not in memo:
        memo["__pts__"] = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    pts = memo["__pts__"]
    inputs = [state.resolve_alias(v) for v in cand["inputs"].values() if isinstance(v, str)]
    last_nid = state.nodes[-1].node_id if state.nodes else None
    n_in = len(inputs)

    def _is_goal(oid: str) -> bool:
        key = (goal_kind, oid)
        if key not in memo:
            memo[key] = gen_goal is not None and _input_is_goal_operand(state, gen_goal, oid, pts, chart_metric)
        return memo[key]

    n_goal = sum(1 for oid in inputs if _is_goal(oid))
    n_aux = sum(1 for oid in inputs if oid in state.objects and state.objects[oid].origin == "AUXILIARY_CONSTRUCTION")
    n_der = sum(1 for oid in inputs if oid in state.objects and state.objects[oid].origin == "DERIVED_OBJECT")
    n_last = sum(1 for oid in inputs if last_nid is not None and state.last_node_by_object.get(oid) == last_nid)
    op_uses = sum(1 for step in state.lineage if step.startswith(op + "("))
    rel_kinds = {r[0] for r in state.relations}
    vec: list[float] = [1.0 if op == o else 0.0 for o in OPERATOR_IDS]
    vec += [1.0 if spec is not None and spec.category == c else 0.0 for c in OP_CATEGORIES]
    vec += [1.0 if goal_kind == g else 0.0 for g in GOAL_KINDS]
    vec += [
        1.0 if cand.get("origin") == "AUXILIARY_CONSTRUCTION" else 0.0,
        1.0 if cand.get("pending_id") else 0.0,
        n_in / 4.0,
        n_goal / 4.0,
        (n_goal / n_in) if n_in else 0.0,
        n_aux / 4.0,
        n_der / 4.0,
        n_last / 4.0,
        min(op_uses, 4) / 4.0,
        min(state.depth, 20) / 10.0,
        min(state.aux_count, 10) / 5.0,
        min(len(state.pending), 5) / 5.0,
        float(len(unmet_goals)),
        float(len(goals)),
        min(state_heuristic, 6.0) / 3.0,
        math.log1p(n_siblings),
    ]
    vec += [1.0 if r in rel_kinds else 0.0 for r in WITNESS_RELATIONS]
    return vec


def action_id(cand: dict[str, Any]) -> str:
    raw = f"{cand['operator_id']}|{sorted((k, str(v)) for k, v in cand['inputs'].items())}|{cand.get('pending_id')}"
    return "act_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------------------------------------
# Artifact runtime
# ---------------------------------------------------------------------------------------------


class PolicyLoadError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def weights_payload_sha256(artifact: dict[str, Any]) -> str:
    payload = {k: artifact[k] for k in ("architecture", "normalization", "weights")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _finite_matrix(m: Any, rows: int, cols: int | None) -> bool:
    if cols is None:
        return isinstance(m, list) and len(m) == rows and all(isinstance(x, (int, float)) and math.isfinite(x) for x in m)
    return isinstance(m, list) and len(m) == rows and all(_finite_matrix(r, cols, None) for r in m)


def mlp_forward(arch: dict[str, Any], weights: dict[str, Any], x: list[float]) -> float:
    """Shared forward pass (runtime + trainer) — linear when hidden == 0, else one tanh hidden layer."""
    if int(arch["hidden"]) == 0:
        return weights["b"] + sum(w * xi for w, xi in zip(weights["w"], x))
    h = [math.tanh(b + sum(w * xi for w, xi in zip(row, x))) for row, b in zip(weights["W1"], weights["b1"])]
    return weights["b2"] + sum(w * hj for w, hj in zip(weights["w2"], h))


@dataclass
class ConstructionPolicy:
    """Frozen, validated policy artifact. Construct via `load_policy_artifact`."""

    artifact: dict[str, Any]
    file_sha256: str

    @property
    def model_id(self) -> str:
        return f"{self.artifact['model_id']}@{self.artifact['model_version']}"

    def score(self, feats: list[list[float]]) -> list[float]:
        arch, w, norm = self.artifact["architecture"], self.artifact["weights"], self.artifact["normalization"]
        mean, std = norm["mean"], norm["std"]
        out = []
        for f in feats:
            if len(f) != FEATURE_DIM:
                raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"feature dim {len(f)} != {FEATURE_DIM}")
            x = [(v - m) / s for v, m, s in zip(f, mean, std)]
            out.append(mlp_forward(arch, w, x))
        return out


def validate_policy_artifact(art: dict[str, Any]) -> None:
    if not isinstance(art, dict) or art.get("schema_version") != POLICY_ARTIFACT_SCHEMA:
        raise PolicyLoadError("INCOMPATIBLE_ARTIFACT_SCHEMA", str(art.get("schema_version") if isinstance(art, dict) else type(art)))
    if art.get("feature_schema") != POLICY_FEATURE_SCHEMA or list(art.get("feature_names") or []) != list(FEATURE_NAMES):
        raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", str(art.get("feature_schema")))
    if art.get("operator_contract") != operator_contract_hash():
        raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash()}")
    for k in ("architecture", "normalization", "weights", "weights_sha256", "model_id", "model_version"):
        if k not in art:
            raise PolicyLoadError("CORRUPTED_WEIGHTS", f"missing {k}")
    if weights_payload_sha256(art) != art["weights_sha256"]:
        raise PolicyLoadError("CHECKSUM_MISMATCH", "weights payload sha256 does not match recorded weights_sha256")
    arch, w, norm = art["architecture"], art["weights"], art["normalization"]
    d, h = FEATURE_DIM, int(arch.get("hidden", -1))
    ok = _finite_matrix(norm.get("mean"), d, None) and _finite_matrix(norm.get("std"), d, None) and all(s > 0 for s in norm["std"])
    if h == 0:
        ok = ok and _finite_matrix(w.get("w"), d, None) and isinstance(w.get("b"), (int, float)) and math.isfinite(w["b"])
    elif h > 0:
        ok = ok and _finite_matrix(w.get("W1"), h, d) and _finite_matrix(w.get("b1"), h, None) and _finite_matrix(w.get("w2"), h, None)
        ok = ok and isinstance(w.get("b2"), (int, float)) and math.isfinite(w["b2"])
    else:
        ok = False
    if not ok:
        raise PolicyLoadError("CORRUPTED_WEIGHTS", "shape/finite check failed")


def load_policy_artifact(path: str | os.PathLike[str], *, expected_sha256: str | None = None) -> ConstructionPolicy:
    p = Path(path)
    if not p.is_file():
        raise PolicyLoadError("MISSING_MODEL_ARTIFACT", str(p))
    raw = p.read_bytes()
    file_sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and file_sha != expected_sha256:
        raise PolicyLoadError("CHECKSUM_MISMATCH", f"file sha256 {file_sha[:16]} != pinned {expected_sha256[:16]}")
    try:
        art = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise PolicyLoadError("CORRUPTED_WEIGHTS", f"not JSON: {exc}") from exc
    validate_policy_artifact(art)
    return ConstructionPolicy(artifact=art, file_sha256=file_sha)


def policy_guide_from_env() -> tuple["PolicyGuide | None", str | None]:
    """`AXO_MODEL2_POLICY_PATH` + mandatory `AXO_MODEL2_POLICY_SHA256` pin (+ optional `AXO_MODEL2_POLICY_BETA`).
    Any fault ⇒ (None, reason): the caller runs the deterministic planner."""
    path, pin = os.getenv("AXO_MODEL2_POLICY_PATH"), os.getenv("AXO_MODEL2_POLICY_SHA256")
    if not path or not pin:
        return None, "MODEL_ARTIFACT_NOT_CONFIGURED"
    try:
        beta = float(os.getenv("AXO_MODEL2_POLICY_BETA", "0.5"))
        if not math.isfinite(beta) or beta < 0:
            return None, "INVALID_POLICY_BETA"
        return PolicyGuide(policy=load_policy_artifact(path, expected_sha256=pin), beta=beta), None
    except PolicyLoadError as exc:
        return None, exc.code
    except ValueError:
        return None, "INVALID_POLICY_BETA"


# Search engines of the construction routes (`AXO_CONSTRUCTION_SEARCH_ENGINE`). Owner decision 2026-11-27
# (run `optimized-engine-production-hardening`): the product default is `optimized` = structural guard R1 + per-search
# operator reuse O2, whose search trajectory equals legacy. O1 (duplicate-plan replay skip) is NOT trajectory-equivalent
# (a duplicate whose own replay fails is dropped instead of expanded) and stays opt-in.
SEARCH_ENGINES: dict[str, dict[str, Any]] = {
    "optimized": {"resource_guard": "structural", "reuse_operator_results": True},
    "optimized-o1": {"resource_guard": "structural", "reuse_operator_results": True, "skip_duplicate_plan_verification": True},
    "legacy-r1": {"resource_guard": "structural"},  # rollback without operator reuse, still concurrency-safe
    "legacy": {},  # R0 tracemalloc: process-global, BLIND under concurrent searches — single-request debugging only
}
DEFAULT_SEARCH_ENGINE = "optimized"
OPTIMIZED_SEARCH_FLAGS = SEARCH_ENGINES["optimized-o1"]  # every engine candidate (equivalence tests / benchmarks)


def _apply_search_engine_env(plan_kwargs: dict[str, Any]) -> str:
    """Apply `AXO_CONSTRUCTION_SEARCH_ENGINE` (default `optimized`; an unknown value also gets the default) to this
    request's budget. Only the engine flags change; depth/expansion/wall-clock bounds are the caller's."""
    engine = (os.getenv("AXO_CONSTRUCTION_SEARCH_ENGINE") or DEFAULT_SEARCH_ENGINE).strip().lower()
    if engine not in SEARCH_ENGINES:
        engine = DEFAULT_SEARCH_ENGINE
    from dataclasses import replace

    from .planner import SearchBudget

    plan_kwargs["budget"] = replace(plan_kwargs.get("budget") or SearchBudget(), **{**_ENGINE_RESET, **SEARCH_ENGINES[engine]})
    return engine


# Every engine flag back to the SearchBudget default first, so an engine never inherits another's flags from the budget.
_ENGINE_RESET = {"resource_guard": "tracemalloc", "reuse_operator_results": False, "skip_duplicate_plan_verification": False}


def plan_for_advisor_mode(planner: Any, advisor_mode: str, **plan_kwargs: Any) -> Any:
    """Single entry used by the construction routes: `trained_policy` ⇒ guided search + M0 fallback.

    Optional controller env (trained_policy only): `AXO_MODEL2_POLICY_FIRST_PLAN_ONLY=1`,
    `AXO_MODEL2_POLICY_STALL_EXPANSIONS=<n>`, `AXO_MODEL2_POLICY_RESTART=0` (no full M0 restart)."""
    engine = _apply_search_engine_env(plan_kwargs)
    if advisor_mode != "trained_policy":
        res = planner.plan(**plan_kwargs)
        res.telemetry["search_engine"] = engine
        return res
    guide, reason = policy_guide_from_env()
    if guide is not None:
        guide.first_plan_only = os.getenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "0") == "1"
        stall = os.getenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS")
        guide.stall_expansions = int(stall) if stall and stall.isdigit() else None
    if os.getenv("AXO_MODEL2_POLICY_RESTART", "1") == "0" and guide is not None:
        res = planner.plan(policy_guide=guide, **plan_kwargs)
    else:
        res = plan_with_policy_fallback(planner, policy_guide=guide, **plan_kwargs)
    res.telemetry["search_engine"] = engine
    res.telemetry["model2_policy"] = {
        "mode": "trained_policy",
        "loaded": guide is not None,
        "load_failure": reason,
        "model_id": guide.policy.model_id if guide is not None else None,
        "artifact_sha256": guide.policy.file_sha256 if guide is not None else None,
    }
    return res


# ---------------------------------------------------------------------------------------------
# Search guidance (used inside DynamicConstructionPlanner.plan)
# ---------------------------------------------------------------------------------------------


@dataclass
class PolicyGuide:
    """Turns policy scores into child-priority offsets: beta * (−log softmax). Fail-closed to M0."""

    policy: Any
    beta: float = 1.0
    max_call_ms: float = 50.0
    max_failures: int = 1
    calls: int = 0
    failures: int = 0
    disabled_reason: str | None = None
    total_ms: float = 0.0
    # Search-controller options (default = V2 behaviour: guide the whole search).
    first_plan_only: bool = False  # after the first verified plan, alternatives are searched in M0 order
    stall_expansions: int | None = None  # no verified plan after N expansions ⇒ continue the SAME search in M0 order

    def switch_reason(self, expanded_states: int, solutions: int) -> str | None:
        if self.first_plan_only and solutions >= 1:
            return "SWITCH_TO_M0_AFTER_FIRST_PLAN"
        if self.stall_expansions is not None and solutions == 0 and expanded_states >= self.stall_expansions:
            return "SWITCH_TO_M0_ON_STALL"
        return None

    def offsets(self, feats: list[list[float]]) -> list[float] | None:
        if self.disabled_reason is not None or not feats:
            return None
        t0 = time.perf_counter()
        try:
            scores = self.policy.score(feats)
            if not isinstance(scores, list) or len(scores) != len(feats):
                raise PolicyLoadError("UNKNOWN_ACTION_IDS", "score vector does not align with candidate set")
            if not all(isinstance(s, (int, float)) and math.isfinite(s) for s in scores):
                raise PolicyLoadError("NON_FINITE_SCORES", "NaN/Inf policy score")
            mx = max(scores)
            z = sum(math.exp(s - mx) for s in scores)
            out = [self.beta * (math.log(z) - (s - mx)) for s in scores]
        except Exception as exc:  # any fault: deterministic fallback for the rest of this search
            self.failures += 1
            if self.failures >= self.max_failures:
                self.disabled_reason = getattr(exc, "code", None) or "POLICY_RUNTIME_FAULT"
            return None
        finally:
            ms = (time.perf_counter() - t0) * 1000.0
            self.total_ms += ms
            self.calls += 1
        if ms > self.max_call_ms:
            self.disabled_reason = "POLICY_TIMEOUT"
            return None
        return out

    def telemetry(self) -> dict[str, Any]:
        return {
            "guide_version": POLICY_GUIDE_VERSION,
            "model_id": getattr(self.policy, "model_id", type(self.policy).__name__),
            "beta": self.beta,
            "first_plan_only": self.first_plan_only,
            "stall_expansions": self.stall_expansions,
            "calls": self.calls,
            "failures": self.failures,
            "fallback_reason": self.disabled_reason,
            "policy_ms_total": round(self.total_ms, 3),
        }


BUDGET_EXHAUSTION_STATUSES = frozenset({"NO_PLAN_FOUND_WITHIN_BUDGET", "SEARCH_RESOURCE_LIMIT", "SEARCH_TIMEOUT"})


def plan_with_policy_fallback(planner: Any, *, policy_guide: Any | None, share_deadline: bool = False, **plan_kwargs: Any) -> Any:
    """Policy-guided search, then the deterministic M0 search if guidance exhausted the budget.

    A wrong priority can only cost budget (states are never added/dropped by the policy), so re-running
    M0 restores baseline completeness. Refusals decided before search (missing/contradictory/unsupported)
    are not re-run. The returned telemetry records `policy_fallback`.

    `share_deadline=True` (candidate F1): both phases share ONE request clock of `budget.max_wall_clock_ms`
    — the fallback does not get a fresh wall clock. Expansion/operator budgets are per phase.
    """
    if share_deadline and "deadline" not in plan_kwargs:
        budget = plan_kwargs.get("budget")
        wall = budget.max_wall_clock_ms if budget is not None else 2000.0
        plan_kwargs["deadline"] = time.perf_counter() + wall / 1000.0
    res = planner.plan(policy_guide=policy_guide, **plan_kwargs)
    if policy_guide is None or res.status not in BUDGET_EXHAUSTION_STATUSES:
        return res
    det = planner.plan(policy_guide=None, **plan_kwargs)
    det.telemetry["policy_fallback"] = {"reason": "GUIDED_SEARCH_EXHAUSTED_BUDGET", "guided_status": res.status, "guided_expanded_states": res.telemetry.get("expanded_states"), **({"guide": policy_guide.telemetry()} if hasattr(policy_guide, "telemetry") else {})}
    return det


# ---------------------------------------------------------------------------------------------
# Experience collection (bounded; synthetic/benchmark use only — never wired to user traffic)
# ---------------------------------------------------------------------------------------------


@dataclass
class ExperienceLog:
    """Per-expansion decision records + verified solution receipts for one planner search."""

    max_expansions: int = 2000
    expansions: list[dict[str, Any]] = field(default_factory=list)
    solutions: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False

    def record_expansion(self, sig: str, depth: int, cands: list[dict[str, Any]], feats: list[list[float]], outcomes: list[dict[str, Any]]) -> None:
        if len(self.expansions) >= self.max_expansions:
            self.truncated = True
            return
        self.expansions.append({
            "state_sig": sig,
            "depth": depth,
            "candidates": [
                {"action_id": action_id(c), "operator_id": c["operator_id"], "goal_kind": c.get("goal_kind"), "features": f, **o}
                for c, f, o in zip(cands, feats, outcomes)
            ],
        })

    def record_solution(self, sig: str, *, verified: bool, failure_code: str | None, graph_sha256: str | None, answers: dict[str, str] | None, depth: int, aux: int) -> None:
        self.solutions.append({
            "state_sig": sig,
            "kernel_verified": verified,
            "failure_code": failure_code,
            "graph_sha256": graph_sha256,
            "answers": answers,
            "depth": depth,
            "aux_count": aux,
        })
