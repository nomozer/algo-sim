"""Run the Phase 8 internal geometry set and the frozen Phase 7 set offline."""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from app.ai import adaptive_input_router, local_failure_diagnostics, local_geometry_parser
from app.ai import local_slm_extractor, local_slm_runtime
from app.ai.hybrid_offline import HYBRID_INFRASTRUCTURE_CODES
from evaluate_model1_capability_sync import phase4

ROOT = Path(__file__).resolve().parents[1]
P7_INPUT = ROOT.parent / "model1-compositional-semantics/inputs/internal-holdout.json"
sys.path.insert(0, str(ROOT.parent / "model1-construction-semantics/tools"))
import evaluate_construction_holdout as witnesses  # noqa: E402

P6 = "cfd1b19bd41dce3f21cef7b534b0f5889118a2c4"
P7 = "7b5e1d3131ebea9d508459bf8a1d7f8f9fb8c53c"
INFRASTRUCTURE = HYBRID_INFRASTRUCTURE_CODES | {
    "LOCAL_SLM_TIMEOUT", "LOCAL_SLM_BUSY", "MODEL_RUNTIME_UNAVAILABLE",
    "LOCAL_SLM_SERVER_ERROR", "HYBRID_DEADLINE_EXCEEDED",
}
SUBJECT_MODULES = (
    adaptive_input_router, local_failure_diagnostics, local_geometry_parser,
    local_slm_extractor, local_slm_runtime,
)


def digest(data):
    return sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_new(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def bind_subject(commit):
    identity = {}
    for module in SUBJECT_MODULES:
        source = Path(module.__file__)
        name = "backend/app/ai/" + source.name
        expected = digest(subprocess.check_output(["git", "show", f"{commit}:{name}"]))
        if digest(source.read_bytes()) != expected:
            raise ValueError(f"Loaded module differs from locked Git subject: {name}")
        identity[name] = expected
    return identity


def prism_mid_height(outcome, edges):
    response = outcome.response
    objects = {obj["id"]: obj for obj in response["envelope"]["scene3d"]["objects"]}
    expected = set()
    for start, end in edges:
        points = (objects[start]["xyz"], objects[end]["xyz"])
        expected.add(tuple((Fraction(a) + Fraction(b)) / 2 for a, b in zip(*points, strict=True)))
    for certificate in response["route_d"].get("sections", []):
        if not (certificate.get("closure_certificate") or {}).get("verified"):
            continue
        section = objects.get(certificate["section_object_id"], {})
        positions = {tuple(map(Fraction, vertex)) for vertex in section.get("vertices", [])}
        if section.get("closed") and positions == expected:
            return True
    return False


def score(case, outcome, fresh):
    requested = case.get("witnesses", [])
    extensions = [w for w in requested if w["goal_kind"] == "prism_mid_height"]
    known = [w for w in requested if w["goal_kind"] != "prism_mid_height"]
    row = witnesses.score({**case, "witnesses": known}, outcome)
    response = outcome.response or {}
    rd = response.get("route_d") or {}
    if extensions:
        checked = False
        if row["grounded"] and row["structural_scene_valid"]:
            try:
                checked = all(prism_mid_height(outcome, w["operands"]["edges"]) for w in extensions)
            except (KeyError, ValueError, TypeError, ZeroDivisionError):
                pass
        row["construction_eligible"] = True
        row["requested_witnesses_verified"] = checked and (not known or row["requested_witnesses_verified"])
        row["strict_match"] = row["strict_match"] and checked
    if case["expected_outcome"] == "REFUSED":
        no_scene = not (response.get("envelope") or {}).get("scene3d") if fresh else not row["structural_scene_valid"]
        row["strict_match"] = (outcome.status == "REFUSED" and no_scene
                               and row["refusal_code"] not in INFRASTRUCTURE)
    elif fresh:
        row["strict_match"] = bool(row["strict_match"] and row["structural_scene_valid"]
                                   and row["formation_continuity_issue_codes"] == [])
    row["diagnostic_root"] = (rd.get("local_diagnostics") or {}).get("root_cause")
    return row


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--create-lock", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--phase7-retention", action="store_true")
    args = parser.parse_args()
    cfg = phase4._arm_configs_p4()["P4-R"]
    phase4._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    dataset = ROOT / "inputs/internal-holdout.json"
    lock_file = dataset.with_suffix(".lock.json")
    protocol = {
        "schema": "ss1-geometry-lock/1",
        "holdout_sha256": digest(dataset.read_bytes()),
        "phase7_replay_sha256": digest(P7_INPUT.read_bytes()),
        "scorer_sha256": digest(Path(__file__).read_bytes()),
        "inherited_scorer_sha256": digest(Path(witnesses.__file__).read_bytes()),
        "runtime": local_slm_runtime.effective_model1_semantic_config(model_key=cfg["model_key"]),
        "prompt_cache": False,
        "protocol": "Positive exact oracles and every requested witness, verified source, valid scene and continuity. Negatives require safe refusal with no scene. Phase 7 comparison keeps its original witness and refusal semantics.",
        "baselines": [P6, P7],
    }
    commit_identity = bind_subject(args.subject)
    if args.create_lock:
        if subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() != args.subject:
            parser.error("Lock creation requires the current committed candidate.")
        write_new(lock_file, {**protocol, "candidate": args.subject, "candidate_modules": commit_identity})
        return
    if not args.output or args.output.exists() or not args.runtime_dir:
        parser.error("Choose a new output file and an isolated runtime directory.")
    lock = read(lock_file)
    if any(lock.get(key) != value for key, value in protocol.items()):
        parser.error("Dataset, scoring rule or effective settings differ from lock.")
    if args.subject not in [*lock["baselines"], lock["candidate"]]:
        parser.error("Subject differs from lock.")
    policy = phase4.HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    runtime = phase4.LSR.LocalSlmRuntime(cache_dir=args.runtime_dir)
    try:
        rows = []
        for case in read(P7_INPUT if args.phase7_retention else dataset)["cases"]:
            out = phase4.route_text_input_local_slm(
                case["problem_text"], model_key=cfg["model_key"], runtime=runtime, policy=policy,
                use_cache=False, cache_prompt=False, allow_download=False, normalizer_version="v4",
                closure_mode=phase4.V9_CLOSURE_MODE, recovery_mode=cfg["recovery_mode"],
            )
            rows.append(score(case, out, not args.phase7_retention))
    finally:
        runtime.shutdown()
    write_new(args.output, {
        "subject": args.subject, "subject_modules": commit_identity, "lock_sha256": digest(lock_file.read_bytes()),
        "phase7_retention": args.phase7_retention, "count": len(rows),
        "strict": sum(bool(row["strict_match"]) for row in rows), "rows": rows,
    })
    print(f"{args.subject[:10]} strict={sum(bool(row['strict_match']) for row in rows)}/{len(rows)}")


if __name__ == "__main__":
    main()
