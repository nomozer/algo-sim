"""Run the locked construction witnesses on raw text using the existing Model 1 harness."""
from argparse import ArgumentParser
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess

from evaluate_model1_capability_sync import _dot, _vector, construction_goal_verified, phase4
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "inputs/internal-holdout.json"
LOCK = HERE.parent / "inputs/internal-holdout.lock.json"


def _sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _midpoint(point, segment, objects):
    if point.get("producer") != "construct_point.midpoint" or set(point["depends"]) != set(segment):
        return False
    a, b = (_vector(objects[key]["xyz"]) for key in segment)
    return _vector(point["xyz"]) == tuple((x + y) / 2 for x, y in zip(a, b, strict=True))


def _described_triangle(operands, objects):
    for polygon in objects.values():
        if polygon.get("type") != "polygon3":
            continue
        ids = set(polygon.get("vertex_ids", ()))
        base = set(operands["other_vertices"])
        if len(ids) != 3 or not base <= ids:
            continue
        point = objects[next(iter(ids - base))]
        if not operands.get("projection_plane"):
            if _midpoint(point, operands["segment"], objects):
                return True
            continue
        witness = point.get("perpendicular_witness") or {}
        source = objects.get(witness.get("from"), {})
        plane = objects.get(witness.get("on"), {})
        if (point.get("producer") != "construct_point.project_onto"
                or not _midpoint(source, operands["segment"], objects)
                or set(plane.get("depends", ())) != set(operands["projection_plane"])):
            continue
        foot, original = _vector(point["xyz"]), _vector(source["xyz"])
        normal = _vector(plane["normal"])
        delta = tuple(a - b for a, b in zip(original, foot, strict=True))
        if (any(normal) and _dot(normal, foot) == _dot(normal, _vector(plane["point"]))
                and all(normal[i] * delta[j] == normal[j] * delta[i] for i, j in ((0, 1), (0, 2), (1, 2)))):
            return True
    return False


def _axial_polygon(operands, objects):
    # The existing curved kernel uses a z-axis chart centered on the solid base.
    radius, height, kind = operands["radius"], operands["height"], operands["kind"]
    solids = [obj for obj in objects.values() if obj.get("curved_kind") == kind
              and obj.get("type") == "curved_solid"]
    if len(solids) != 1:
        return False
    solid = solids[0]
    if Fraction(solid["radius_sq"]) != radius ** 2 or Fraction(solid["height_sq"]) != height ** 2:
        return False
    anchor = _vector(solid["anchor"])
    for plane in objects.values():
        if plane.get("type") != "plane3" or plane.get("display_label") != operands["plane"]:
            continue
        normal = _vector(plane["normal"])
        if not any(normal) or normal[2] or _dot(anchor, normal) != _dot(_vector(plane["point"]), normal):
            continue
        for polygon in objects.values():
            if polygon.get("type") != "polygon3" or not set(plane["depends"]) <= set(polygon["vertex_ids"]):
                continue
            vertices = {_vector(vertex) for vertex in polygon["vertices"]}
            points = {_vector(objects[key]["xyz"]) for key in polygon["vertex_ids"]}
            if vertices != points or any(_dot(vertex, normal) != _dot(anchor, normal) for vertex in vertices):
                continue
            bottom = {(x-anchor[0], y-anchor[1]) for x, y, z in vertices if z == anchor[2]}
            top = {(x-anchor[0], y-anchor[1]) for x, y, z in vertices if z == anchor[2] + height}
            if len(bottom) != 2 or any(x*x+y*y != radius**2 or (-x,-y) not in bottom for x, y in bottom):
                continue
            if kind == "cone" and len(vertices) == 3 and top == {(0, 0)}:
                return True
            if kind == "cylinder" and len(vertices) == 4 and top == bottom:
                return True
    return False


def _verify(witness, response, objects):
    kind, operands = witness["goal_kind"], witness["operands"]
    if kind == "axial_polygon":
        return _axial_polygon(operands, objects)
    if kind == "described_triangle":
        return _described_triangle(operands, objects)
    if kind == "midpoint":
        return _midpoint(objects.get(operands["point"], {}), operands["segment"], objects)
    if kind == "parallel_segments":
        if not any(report.get("verified") is True for report in response["route_d"].get("relation_certificates", [])):
            return False
        vectors = []
        for a, b in operands["segments"]:
            p0, p1 = _vector(objects[a]["xyz"]), _vector(objects[b]["xyz"])
            vectors.append(tuple(y - x for x, y in zip(p0, p1, strict=True)))
        u, v = vectors
        return any(u) and any(v) and all(u[i] * v[j] == u[j] * v[i] for i, j in ((0, 1), (0, 2), (1, 2)))
    return construction_goal_verified(witness, response)


def score(case, outcome):
    response = outcome.response or {}
    route, envelope = response.get("route_d") or {}, response.get("envelope") or {}
    scene = envelope.get("scene3d") or {}
    items = scene.get("objects") or []
    objects = {obj["id"]: obj for obj in items}
    grounded = (outcome.receipt.get("source_gate") or {}).get("status") == "VERIFIED"
    status_ok = outcome.status == case["expected_outcome"]
    answered = route.get("answers") or {}
    category = envelope.get("failure_category") or route.get("failure_category")
    scale_policy = route.get("scale_policy")
    witnesses = case.get("witnesses", [])
    witness_checks = []
    if status_ok and outcome.status == "SERVED":
        for witness in witnesses:
            try:
                witness_checks.append(grounded and _verify(witness, response, objects))
            except (KeyError, ValueError, TypeError, ZeroDivisionError):
                witness_checks.append(False)
        expected = case["expected_oracles"]
        answers_match = len(answered) == len(expected) and (
            not expected or phase4.RM3._check_positive_oracle_phase2(answered, exact_oracles=expected)[0]
        )
        scale_match = case["goal_category"] != "parametric" or scale_policy == "UNIT_SIMILARITY_REPRESENTATIVE"
        correct = bool(grounded and answers_match and all(witness_checks) and scale_match)
    else:
        answers_match = None
        correct = status_ok and category == case.get("expected_refusal_category")
    return {
        "case_id": case["case_id"], "family": case["family"], "goal_category": case["goal_category"],
        "expected_outcome": case["expected_outcome"], "status": outcome.status, "status_match": status_ok,
        "route": outcome.telemetry.chosen_route, "grounded": grounded,
        "refusal_code": (route.get("refusal") or {}).get("code"), "failure_category": category,
        "answer_presence": bool(answered), "answers": answered, "answers_match": answers_match,
        "construction_eligible": bool(witnesses),
        "measurement_eligible": bool(case.get("expected_oracles")),
        "requested_witnesses_verified": bool(witness_checks) and all(witness_checks) if witnesses else None,
        "structural_scene_valid": bool(items and len(items) == len(objects) and all(
            obj.get("type") and set(obj.get("depends") or ()) <= objects.keys() for obj in items
        )),
        "formation_continuity_issue_codes": sorted({issue["code"] for issue in validate_construction_continuity(scene)}) if scene else None,
        "scale_policy": scale_policy,
        "strict_match": correct,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--baseline-fingerprint")
    parser.add_argument("--create-lock", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--runtime-dir", type=Path)
    args = parser.parse_args()
    cfg = phase4._arm_configs_p4()["P4-R"]
    phase4._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    settings = phase4.LSR.effective_model1_semantic_config(model_key=cfg["model_key"])
    fingerprint = phase4.LSR.compute_model1_semantic_fingerprint()
    locked_common = {
        "dataset_sha256": _sha(INPUT),
        "scorer_sha256": _sha(Path(__file__)),
        "inherited_scorer_sha256": _sha(phase4.REPO_ROOT / "backend/scripts/evaluate_model1_capability_sync.py"),
        "effective_settings": settings,
    }
    if args.create_lock:
        if args.baseline or LOCK.exists() or not args.baseline_fingerprint:
            parser.error("The holdout must be locked once against the candidate.")
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        if head != args.subject:
            parser.error("Candidate subject must match the working branch HEAD at lock time.")
        LOCK.write_text(json.dumps({
            **locked_common, "candidate": args.subject, "candidate_fingerprint": fingerprint,
            "baseline": "73707f435dad6bc04044c787e9389f2b51d9993d",
            "baseline_fingerprint": args.baseline_fingerprint,
            "protocol": "Paired scoring with fixed gold. Strict = status + verified grounding + requested scene witnesses + exact answer oracle where applicable, or expected refusal category. The initial scorer was corrected symmetrically for the cylinder plane basis and Route D scale metadata without changing the app subjects or gold labels.",
        }, indent=2) + "\n", encoding="utf-8", newline="\n")
        return
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    if any(lock[k] != value for k, value in locked_common.items()):
        parser.error("Holdout, scorer or settings diverge from the lock.")
    arm = "baseline" if args.baseline else "candidate"
    if args.subject != lock[arm] or fingerprint != lock[f"{arm}_fingerprint"]:
        parser.error("Subject diverges from the lock.")
    if not args.output or args.output.exists() or not args.runtime_dir:
        parser.error("A new output path and scratch runtime directory are required.")
    cases = json.loads(INPUT.read_text(encoding="utf-8"))["cases"]
    policy = phase4.HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    runtime = phase4.LSR.LocalSlmRuntime(cache_dir=args.runtime_dir)
    rows = []
    try:
        for case in cases:
            out = phase4.route_text_input_local_slm(
                case["problem_text"], model_key=cfg["model_key"], closure_mode=phase4.V9_CLOSURE_MODE,
                normalizer_version="v4", policy=policy, use_cache=False, runtime=runtime,
                recovery_mode=cfg["recovery_mode"],
            )
            rows.append(score(case, out))
    finally:
        runtime.shutdown()
    document = {"subject": args.subject, "fingerprint": fingerprint, "lock_sha256": _sha(LOCK), "cases": rows}
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{sum(row['strict_match'] for row in rows)}/{len(rows)} strict")


if __name__ == "__main__":
    main()
