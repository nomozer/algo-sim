"""Recheck three separately identified scorer representation mismatches."""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path

from app.ai.adaptive_input_router import route_text_input
from evaluate_model1_capability_sync import phase4

RUN = Path(__file__).resolve().parents[1]


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def verify(case_id, scene, route):
    objects = {o["id"]:o for o in scene["objects"]}
    if case_id == "LEARN_E07":
        # Line/plane angles are acute or right; cos²=2/3 determines the same angle.
        return list(route["answers"].values()) == ["cos²=2/3"]
    if case_id == "LEARN_E09":
        expected_edges = {frozenset((letter, letter + "'")) for letter in "EFG"}
        for cert in route["sections"]:
            closure = cert["closure_certificate"]
            section = objects.get(cert["section_object_id"], {})
            hits = {frozenset(v["edge"]) for v in cert["vertices"] if v.get("edge") and v["t"] == "1/2"}
            if closure["verified"] and len(cert["vertices"]) == 3 and hits == expected_edges:
                if section.get("closed") and section.get("polygon") == closure["polygon"]:
                    return True
        return False
    point = objects["J"]
    endpoints = [objects[key] for key in point["depends"]]
    if {(o.get("notation") or o["id"]).replace("′", "'") for o in endpoints} != {"U","W'"}:
        return False
    sums = zip(*(o["xyz"] for o in endpoints), strict=True)
    return (point["producer"] == "construct_point.midpoint"
            and [Fraction(x) for x in point["xyz"]] == [sum(map(Fraction, pair))/2 for pair in sums])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    raw = json.loads(args.raw.read_text(encoding="utf-8"))
    raw_rows = {row["case_id"]:row for row in raw["rows"]}
    source = RUN / "inputs/internal-holdout.json"
    cases = {case["case_id"]:case for case in json.loads(source.read_text(encoding="utf-8"))["cases"]}
    phase4._apply_arm_env_p4(phase4._arm_configs_p4()["P4-R"])
    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    receipts = []
    for case_id in ("LEARN_E07", "LEARN_E09", "LEARN_E15"):
        row = raw_rows[case_id]
        if row["strict_match"] or not row["grounded"] or not row["structural_scene_valid"]:
            continue
        actual = route_text_input(cases[case_id]["problem_text"], allow_live_ai=False)
        response = actual.response or {}
        route = response.get("route_d") or {}
        scene = (response.get("envelope") or {}).get("scene3d") or {}
        try:
            certified = bool(actual.status == "SERVED" and (actual.receipt.get("source_gate") or {}).get("status") == "VERIFIED"
                             and route.get("answers", {}) == row["answers"] and verify(case_id, scene, route))
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            certified = False
        receipts.append({
            "case_id":case_id, "certified":certified, "answers":route.get("answers"),
            "scene_sha256":digest(scene) if scene else None,
            "authority_certificate_sha256":digest(route.get("sections")) if route.get("sections") else None,
        })
    with args.output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"subject":raw["subject"],"raw_sha256":sha256(args.raw.read_bytes()).hexdigest(),
                   "raw_strict":raw["strict"],"adjudicated_strict":raw["strict"]+sum(row["certified"] for row in receipts),
                   "rows":receipts}, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
