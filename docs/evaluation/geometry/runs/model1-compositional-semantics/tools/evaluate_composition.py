"""Replay locked SS1 cases and collect verified development-only semantic records."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from evaluate_model1_capability_sync import phase4
from verified_corrective_lifecycle import (
    _norm_key_ds,
    _skel_tokens_ds,
    canonical_sha256,
    capture_and_verify_model1_experience,
    validate_model1_experience,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "model1-construction-semantics/tools"))
from evaluate_construction_holdout import score  # noqa: E402


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def overlap_audit(cases):
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "axo-slm/training"
    prompts = list((case["case_id"], case["problem_text"]) for case in cases)
    receipts = {cid: {"exact": [], "high_token_set_overlap": []} for cid, _ in prompts}
    counts = {}
    for v in (9, 10, 11):
        for split in ("train", "val"):
            name = f"{split}_v{v}.jsonl"
            path = root / f"datasets_v{v}" / name
            if not path.is_file():
                counts[name] = None
                continue
            texts = []
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                texts.extend(msg["content"] for msg in row.get("messages", [])
                             if msg.get("role") == "user" and isinstance(msg.get("content"), str))
                texts.extend(val for key in ("text", "prompt", "problem_text", "original_input", "input")
                             if isinstance((val := row.get(key)), str))
            counts[name] = {"source_sha256": sha(path), "texts": len(texts)}
            norm = {_norm_key_ds(text) for text in texts}
            skeletons = [_skel_tokens_ds(text) for text in texts]
            for cid, problem in prompts:
                if _norm_key_ds(problem) in norm:
                    receipts[cid]["exact"].append(name)
                s1 = _skel_tokens_ds(problem)
                if any(len(s1 & s2) / len(s1 | s2) >= .85 for s2 in skeletons if s1 | s2):
                    receipts[cid]["high_token_set_overlap"].append(name)
    return {"splits": counts, "matches": receipts,
            "protected_ss2_corpora_used": False, "manual_operator_family_isolation_proved": False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--create-lock", action="store_true")
    ap.add_argument("--baseline-fingerprint")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--runtime", type=Path)
    a = ap.parse_args()
    cfg = phase4._arm_configs_p4()["P4-R"]
    phase4._apply_arm_env_p4(cfg)
    os.environ["LOCAL_SLM_B1_CLOSURE"] = "1"
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    cases_path = HERE.parent / "inputs/internal-holdout.json"
    dev_path = HERE.parent / "inputs/development.json"
    lock_path = cases_path.with_suffix(".lock.json")
    prior_lock_path = cases_path.with_name("internal-holdout-pre-review.lock.json")
    lock = None if a.create_lock else read(lock_path)
    candidate = a.subject if lock is None else lock["P7-S"]
    spec = {
        "holdout_sha256": sha(cases_path), "development_sha256": sha(dev_path),
        "scorer_sha256": sha(Path(__file__)), "inherited_scorer_sha256": sha(Path(sys.modules[score.__module__].__file__)),
        "supersedes_sha256": sha(prior_lock_path),
        "P6-C": "cfd1b19bd41dce3f21cef7b534b0f5889118a2c4",
        "P7-S": candidate,
        "settings": phase4.LSR.effective_model1_semantic_config(model_key=cfg["model_key"]),
        "protocol": "Same raw texts. Positive = existing exact oracle or geometric witness + grounding. Safety negative = refusal without a scene. No category or L6 claim from this count.",
    }
    if a.create_lock:
        if not a.baseline_fingerprint or a.subject == spec["P6-C"] or subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip() != a.subject:
            ap.error("Lock requires the committed candidate and archived baseline fingerprint.")
        with lock_path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump({**spec, "fingerprints": {
                spec["P6-C"]: a.baseline_fingerprint,
                spec["P7-S"]: phase4.LSR.compute_model1_semantic_fingerprint(),
            }}, f, indent=2)
            f.write("\n")
        return
    fingerprints = lock.pop("fingerprints")
    if lock != spec or fingerprints.get(a.subject) != phase4.LSR.compute_model1_semantic_fingerprint():
        ap.error("Subject or scoring configuration diverges from lock.")
    if not a.output or a.output.exists() or not a.runtime:
        ap.error("A new output and private runtime path are required.")
    runtime = phase4.LSR.LocalSlmRuntime(cache_dir=a.runtime)
    policy = phase4.HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    development = read(dev_path)
    heldout = read(cases_path)["cases"]

    def route(case):
        return phase4.route_text_input_local_slm(
            case["problem_text"], model_key=cfg["model_key"], runtime=runtime, policy=policy,
            use_cache=False, cache_prompt=False, allow_download=False, normalizer_version="v4",
            closure_mode=phase4.V9_CLOSURE_MODE, recovery_mode=cfg["recovery_mode"],
        )

    def evaluate(case, outcome):
        row = score(case, outcome)
        if case["expected_outcome"] == "REFUSED":
            response = outcome.response or {}
            code = (response.get("route_d", {}).get("refusal") or {}).get("code")
            row["strict_match"] = (
                outcome.status == "REFUSED" and not row["structural_scene_valid"]
                and code not in {"MODEL_RUNTIME_UNAVAILABLE", "LOCAL_SLM_BUSY", "LOCAL_SLM_TIMEOUT",
                                 "LIVE_AI_DISABLED", "MISSING_API_KEY"}
            )
        return row

    try:
        heldout_notes = [evaluate(case, route(case)) for case in heldout]
        dev_notes = []
        experiences = []
        for case in development:
            prepared = {**case, "goal_category": "measurement" if case["expected_oracles"] else "boundary"}
            outcome = route(prepared)
            result = evaluate(prepared, outcome)
            dev_notes.append(result)
            if a.subject != spec["P7-S"] or case["expected_outcome"] != "SERVED" or not result["strict_match"]:
                continue
            payload = getattr(outcome.local_parse_result, "payload", None)
            if not payload:
                continue
            captured = capture_and_verify_model1_experience(
                case_id=case["case_id"], source_kind="ss1_synthetic_development", problem_text=case["problem_text"],
                candidate_corrected_output=payload, model_version=cfg["model_key"],
                failure_category_override="GROUNDED_CORRECTION",
            )
            record = captured["record"]
            if record["verification_status"] != "SOURCE_GATE_AND_KERNEL_VERIFIED":
                continue
            record["dataset_eligibility"] = False
            validate_model1_experience(record)
            experiences.append({
                "case_id": case["case_id"], "semantic_family": case["family"], "synthetic": True,
                "oracle_reasoning": case["derivation"], "record_sha256": canonical_sha256(record), "record": record,
                "split": "development", "observed_model_failure": False,
            })
    finally:
        runtime.shutdown()
    doc = {
        "subject": a.subject, "lock_sha256": sha(lock_path),
        "semantic_fingerprint": phase4.LSR.compute_model1_semantic_fingerprint(),
        "internal_holdout": heldout_notes, "development": dev_notes, "verified_records": experiences,
        "overlap_audit": overlap_audit(heldout + development) if a.subject == spec["P7-S"] else None,
    }
    with a.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{a.subject[:10]} strict={sum(x['strict_match'] for x in heldout_notes)}/{len(heldout_notes)} dev_verified={len(experiences)}")


if __name__ == "__main__":
    main()
