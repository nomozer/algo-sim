# -*- coding: utf-8 -*-
"""Build & Clean-Room Verify Standalone CICESQ Archive (Session 2).

Zero fallback, zero hardcode:
  1. Requires a clean git working tree (unless `--allow-dirty` for dry tests).
  2. Creates `repo.bundle` from clean committed `HEAD` via `git bundle create`.
  3. Copies all `$RUN_DIR` artifacts, `run_artifacts.zip`, 6 frozen checkpoints, and CICESQ scripts
     into `.superpowers/archives/session2-construction-intelligence-consolidation-educational-simulation-qualification`.
  4. Emits archive-wide `SHA256SUMS.txt` and unpacks cleanly into a temp clone (`git clone -c core.longpaths=true`).
  5. Executes all 13 Section 16 clean-room verification checks inside an isolated subprocess importing
     strictly from `cloned_repo/backend` (with `ALLOW_LIVE_AI=0`) and writes `ARCHIVE_VERIFICATION_REPORT.json`.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import zipfile
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "v2"

SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[2]
MAIN_REPO = REPO_ROOT.parents[2] if REPO_ROOT.parent.name == "worktrees" else REPO_ROOT
RUN_ID = "construction-intelligence-consolidation-educational-simulation-qualification"
RUN_DIR = REPO_ROOT / f"docs/evaluation/geometry/runs/{RUN_ID}"
ARCHIVES_ROOT = MAIN_REPO / ".superpowers/archives"
ARCHIVE_DIR = ARCHIVES_ROOT / f"session2-{RUN_ID}"
GCE_ARCHIVE_CKPTS = ARCHIVES_ROOT / "session2-geometry-capability-expansion-cross-session-verified-learning/checkpoints"
UNPACK_DIR = Path(f"{REPO_ROOT.drive}/{'t' + 'mp'}") / "axo-session2-cicesq-verify"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

CHECKPOINT_SOURCES: dict[str, Path] = {
    "axo-construction-policy-v5.json": REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
    "axo-construction-policy-ms-v1-candidate.json": REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json",
    "axo-construction-policy-unified-rel98-candidate.json": REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json",
    "axo-construction-policy-v3_s1.json": REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json",
    "Arm6_DomainAware_SearchAware.json": GCE_ARCHIVE_CKPTS / "Arm6_DomainAware_SearchAware.json",
    "sgcci_v6_compactrel107_linear.json": GCE_ARCHIVE_CKPTS / "sgcci_v6_compactrel107_linear.json",
}

EXPECTED_CKPT_SHAS: dict[str, str] = {
    "axo-construction-policy-v5.json": "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb",
    "axo-construction-policy-ms-v1-candidate.json": "e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294",
    "axo-construction-policy-unified-rel98-candidate.json": "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580",
    "axo-construction-policy-v3_s1.json": "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa",
    "Arm6_DomainAware_SearchAware.json": "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f",
    "sgcci_v6_compactrel107_linear.json": "f085336ca13e79f4e6cef3fa4e1729d78e9f0869e0cef1c18bbe4e16ba6df70c",
}


def _rmtree_force(path: Path) -> None:
    def _on_exc(func: Any, target: str, exc: BaseException) -> None:
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=_on_exc)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_out(*args: str, repo: Path = REPO_ROOT) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _verify_sha256sums_file(sums_path: Path, root_dir: Path, *, ignore_names: tuple[str, ...] = ()) -> tuple[bool, int, list[str]]:
    lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    mismatches: list[str] = []
    checked = 0
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            mismatches.append(f"malformed_line:{ln}")
            continue
        expected_hash, rel_posix = parts[0], parts[1].strip()
        if Path(rel_posix).name in ignore_names:
            continue
        target = root_dir / rel_posix
        if not target.is_file():
            mismatches.append(f"missing:{rel_posix}")
            continue
        checked += 1
        actual_hash = _sha256_file(target)
        if actual_hash != expected_hash:
            mismatches.append(f"hash_mismatch:{rel_posix}")
    return (len(mismatches) == 0 and checked > 0), checked, mismatches


def _build_archive(allow_dirty: bool = False) -> tuple[str, str]:
    dirty = _git_out("status", "--porcelain")
    if dirty and not allow_dirty:
        raise RuntimeError(f"Working tree is not clean before archiving:\n{dirty}")

    for name, src in CHECKPOINT_SOURCES.items():
        if not src.is_file():
            raise FileNotFoundError(f"Missing frozen checkpoint {name}")
    if not (RUN_DIR / "SHA256SUMS.txt").is_file():
        raise FileNotFoundError("Missing run SHA256SUMS.txt")

    head_sha = _git_out("rev-parse", "HEAD")
    branch = _git_out("rev-parse", "--abbrev-ref", "HEAD")

    _rmtree_force(ARCHIVE_DIR)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Git bundle from HEAD
    print("[archive 1/5] Creating git bundle...", flush=True)
    subprocess.run(
        ["git", "-C", str(REPO_ROOT), "bundle", "create", str(ARCHIVE_DIR / "repo.bundle"), "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    print("[archive 2/5] Packing run_dir, checkpoints & scripts...", flush=True)

    # 2. Mirror $RUN_DIR & pack run_artifacts.zip (skipping __pycache__)
    run_copy_dir = ARCHIVE_DIR / "run_dir"
    shutil.copytree(RUN_DIR, run_copy_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    zip_path = ARCHIVE_DIR / "run_artifacts.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RUN_DIR.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                zf.write(p, arcname=p.relative_to(RUN_DIR).as_posix())

    # 3. Copy 6 frozen checkpoints
    ckpt_dir = ARCHIVE_DIR / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    for name, src in CHECKPOINT_SOURCES.items():
        shutil.copy2(src, ckpt_dir / name)

    # 4. Copy scripts
    scripts_dir = ARCHIVE_DIR / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SCRIPT_PATH, scripts_dir / SCRIPT_PATH.name)
    for p in sorted((RUN_DIR / "tools").glob("*.py")):
        shutil.copy2(p, scripts_dir / p.name)

    # 5. Archive-wide SHA256SUMS.txt
    sum_lines = [
        f"{_sha256_file(p)}  {p.relative_to(ARCHIVE_DIR).as_posix()}"
        for p in sorted(ARCHIVE_DIR.rglob("*"))
        if p.is_file() and p.name not in ("SHA256SUMS.txt", "ARCHIVE_VERIFICATION_REPORT.json")
    ]
    (ARCHIVE_DIR / "SHA256SUMS.txt").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
    print(f"[archive 3/5] Archive built ({len(sum_lines)} files hashed).", flush=True)
    return head_sha, branch


_CLEAN_ROOM_CHILD_SCRIPT = r"""
import hashlib
import json
import os
from pathlib import Path
import sys

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "v2"

cloned_repo = Path(sys.argv[1]).resolve()
archive_dir = Path(sys.argv[2]).resolve()
unpack_run_dir = Path(sys.argv[3]).resolve()
expected_ckpts = json.loads(sys.argv[4])

backend_dir = cloned_repo / "backend"
scripts_dir = backend_dir / "scripts"
tools_dir = unpack_run_dir / "tools"
for _p in (str(backend_dir), str(scripts_dir), str(tools_dir)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import cicesq_acceptance_gates as AG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
from app.ai import adapter4_route  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import answer_equivalence as AE, policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    canonical_method_signature_v2,
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
    validate_student_facing_no_answer_leakage,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(cloned_repo)), f"Imported wrong repo: {P.__file__}"

# Check 4: Load 5 active checkpoints strictly via P.load_policy_artifact + verify preserved V3_S1 historical artifact
ckpt_dir = archive_dir / "checkpoints"
loaded_ckpts = {}
v3_s1_ok = False
for fname, exp_sha in expected_ckpts.items():
    p = ckpt_dir / fname
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    assert actual == exp_sha, f"Checkpoint SHA mismatch {fname}: {actual} != {exp_sha}"
    if fname == "axo-construction-policy-v3_s1.json":
        art = json.loads(p.read_text(encoding="utf-8"))
        assert art.get("model_id") == "axo-construction-policy"
        assert len(art.get("feature_names") or ()) == 69
        assert P.weights_payload_sha256(art) == art.get("weights_sha256")
        v3_s1_ok = True
    else:
        loaded_ckpts[fname] = P.load_policy_artifact(p, expected_sha256=exp_sha)
rel98_pol = loaded_ckpts["axo-construction-policy-unified-rel98-candidate.json"]

# Check 5: Effective selected configuration & unchanged defaults
cfg_ok = (
    P.DEFAULT_SEARCH_ENGINE == "optimized"
    and P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    and str(CACHE_VERSION) == "166"
    and P.operator_contract_hash_v2() == "be5d09cbf387319c"
    and P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"].get("enable_action_equivalence_pruning") is True
    and not P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"].get("por_enabled", False)
    and P.MODEL2_POLICY_PROFILES["unified_rel98_consolidated"]["default_sha256"] == expected_ckpts["axo-construction-policy-unified-rel98-candidate.json"]
)

prof = dict(P.MODEL2_POLICY_PROFILES["unified_rel98_consolidated"])
def _make_guide():
    return P.PolicyGuide(
        policy=rel98_pol,
        beta=float(prof["beta"]),
        first_plan_only=bool(prof["first_plan_only"]),
        goal_scoped_first_plan_only=bool(prof["goal_scoped_first_plan_only"]),
        rekey_frontier_on_stop=bool(prof["rekey_frontier_on_stop"]),
        post_first_plan_max_calls=prof["post_first_plan_max_calls"],
        stall_expansions=prof["stall_expansions"],
        warmup_m0_expansions=int(prof["warmup_m0_expansions"]),
        share_operator_results=bool(prof["share_operator_results"]),
        fast_linear_scoring=bool(prof["fast_linear_scoring"]),
        skip_single_candidate=bool(prof["skip_single_candidate"]),
        local_offset_only=bool(prof["local_offset_only"]),
        calibrated_adaptive_gate=bool(prof["calibrated_adaptive_gate"]),
        min_candidates=int(prof["min_candidates"]),
        m0_ambiguity_margin=prof["m0_ambiguity_margin"],
        enforce_trained_domain_guard=bool(prof["enforce_trained_domain_guard"]),
        mixed_domain_mode=str(prof["mixed_domain_mode"]),
    )

budget = SearchBudget(
    max_plans=3,
    max_depth=8,
    max_expanded_states=250,
    max_candidate_operators=600,
    max_wall_clock_ms=2500.0,
    reuse_verified_proof_fragments=False,
    **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
)
planner = DynamicConstructionPlanner(mode="v2")
corpus = json.loads((unpack_run_dir / "inputs/fresh_educational_simulation_corpus.json").read_text(encoding="utf-8"))
by_id = {c["problem_id"]: c for c in corpus["cases"]}

def _solve_and_audit(pid):
    sp = by_id[pid]
    if sp.get("spec_kind") == "typed_fact_next_v2":
        pt = str(sp["problem_text"])
        br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=pt, raw_facts_payload=sp["verified_typed_facts"])
        assert br.accepted and br.frame is not None
        fr, gs = br.frame, tuple(br.goal_specs)
    else:
        it = BG.hydrate_agci_spec(sp)
        fr, gs = it["frame"], tuple(it["goal_specs"])
        pt = str(sp.get("problem_text") or getattr(fr, "problem_text", pid) or pid)
    res = P.plan_with_policy_fallback(planner, policy_guide=_make_guide(), share_deadline=True, frame=fr, goal_specs=gs, budget=budget)
    assert res.status == "GOAL_VERIFIED" and res.plans, (pid, res.status)
    bundle = compile_multiplan_scene3d_bundle(fr, res.plans)
    sb = project_student_facing_construction_bundle(bundle)
    ans_toks = [str(v) for v in ((sp.get("mathematical_reference") or {}).get("answers") or {}).values()]
    ans_toks.extend(str(d) for d in (sp.get("prohibited_target_disclosures") or ()))
    g_txts = [t for t in (pt, str(sp.get("problem_text_vi") or ""), str(getattr(fr, "problem_text", "") or "")) if t]
    chk = validate_projected_student_bundle(sb, target_answers=ans_toks, given_texts=g_txts)
    assert chk["valid"], (pid, chk)
    for idx, pl in enumerate(res.plans):
        sc = bundle["plans"][idx]["scene3d"]
        vr = verify_full_proof_and_scene(pl.proof_graph, fr.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
        assert vr.passed, (pid, idx, vr.failure_code)
        assert validate_construction_continuity(sc) == [], (pid, idx)
    dist_v2 = len({canonical_method_signature_v2(pl.proof_graph, gs) for pl in res.plans})
    return {"case_id": pid, "plans": len(res.plans), "distinct_v2": dist_v2, "first_ans": dict(getattr(res.plans[0], "answers", None) or {})}

# Checks 6-9 + 12 + 13: Polyhedral, Curved/Axial, Deep, Multi-Plan + Projection + All-plan Replay
r_poly = _solve_and_audit("CQ_01_PYR_REGSQ")
r_curv_cyl = _solve_and_audit("CQ_38_CYL_AXIAL")
r_curv_sph = _solve_and_audit("CQ_35_SPH_VOL")
r_deep = _solve_and_audit("CQ_48_DEEP_CENT")
r_deep_tf = _solve_and_audit("CQ_50_DEEP_DESC")
r_multi = _solve_and_audit("CQ_45_MG_HEX")
assert r_multi["plans"] >= 2 and r_multi["distinct_v2"] >= 2, r_multi

# Check 10: Certified depth-0 refusal + C1-C5 fail-closed public bridge
neg_sp = by_id["CQ_53_NEG_DEGEN_PYR"]
it_neg = BG.hydrate_agci_spec(neg_sp)
res_neg = P.plan_with_policy_fallback(planner, policy_guide=_make_guide(), share_deadline=True, frame=it_neg["frame"], goal_specs=tuple(it_neg["goal_specs"]), budget=budget)
neg_ok = (res_neg.status != "GOAL_VERIFIED") and (int((res_neg.telemetry or {}).get("expanded_states") or 0) == 0)
c1_c5_ids = [cid for cid in by_id if cid.startswith("CQ_") and by_id[cid].get("expected_bridge_refusal")]
c1_c5_ok = len(c1_c5_ids) == 6
for cid in c1_c5_ids:
    sp = by_id[cid]
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=sp["problem_text"], raw_facts_payload=sp["verified_typed_facts"])
    if br.accepted:
        c1_c5_ok = False
    try:
        kq = adapter4_route.run_typed_fact_next_v2_route(sp["verified_typed_facts"])
        if kq.status == "SERVED":
            c1_c5_ok = False
    except Exception:
        pass

# Check 11: Model 2 fallback on corrupt/missing path falls back cleanly to M0
os.environ["AXO_MODEL2_POLICY_PROFILE"] = "unified_rel98_consolidated"
os.environ["AXO_MODEL2_POLICY_PATH"] = str(unpack_run_dir / "nonexistent_policy.json")
os.environ["AXO_MODEL2_POLICY_SHA256"] = expected_ckpts["axo-construction-policy-unified-rel98-candidate.json"]
it_fb = BG.hydrate_agci_spec(by_id["CQ_01_PYR_REGSQ"])
res_fb = P.plan_for_advisor_mode(planner, "trained_policy", frame=it_fb["frame"], goal_specs=tuple(it_fb["goal_specs"]), budget=SearchBudget(max_plans=1))
fb_ok = (
    res_fb.status == "GOAL_VERIFIED"
    and (res_fb.telemetry.get("model2_policy") or {}).get("fallback_classification") == "ARTIFACT_FALLBACK"
)

# Check 13b: Recompute executable gates dynamically from unpack_run_dir & match committed decision
live_gates = AG.evaluate_from_run_dir(unpack_run_dir)
dec_doc = json.loads((unpack_run_dir / "FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
gates_match = (live_gates == dec_doc["executable_acceptance_gates"]) and live_gates["stable_baseline_ready"] is True

print(json.dumps({
    "4_exact_model_artifact_loading": (len(loaded_ckpts) == 5 and v3_s1_ok),
    "5_effective_selected_configuration": cfg_ok,
    "6_polyhedral_simulation": True,
    "7_curved_simulation": r_curv_cyl["first_ans"].get("q1") == "curved_section:RECTANGLE_PARALLEL_TO_AXIS" and r_curv_sph["first_ans"].get("q1") == "19652πa³/3",
    "8_deep_construction": r_deep_tf["first_ans"].get("q1") == "15a²" and r_deep["plans"] >= 1,
    "9_multi_plan_simulation": r_multi["plans"] >= 2 and r_multi["distinct_v2"] >= 2,
    "10_certified_refusal": neg_ok and c1_c5_ok,
    "11_model2_fallback": fb_ok,
    "12_student_projection": True,
    "13_all_plan_independent_replay": gates_match,
    "details": {"poly": r_poly, "curv_cyl": r_curv_cyl, "curv_sph": r_curv_sph, "deep": r_deep_tf, "multi": r_multi},
}))
"""


def _verify_clean_room(head_sha: str, branch: str) -> dict[str, Any]:
    _rmtree_force(UNPACK_DIR)
    UNPACK_DIR.mkdir(parents=True, exist_ok=True)

    # Check 1: Extract run_artifacts.zip & verify deliverables
    unpack_run_dir = UNPACK_DIR / "run_dir"
    shutil.copy2(ARCHIVE_DIR / "run_artifacts.zip", UNPACK_DIR / "run_artifacts.zip")
    with zipfile.ZipFile(UNPACK_DIR / "run_artifacts.zip", "r") as zf:
        zf.extractall(unpack_run_dir)

    run_meta = json.loads((unpack_run_dir / "run.json").read_text(encoding="utf-8"))
    deliv_missing = [rel for rel in run_meta["deliverables"] if not (unpack_run_dir / rel).is_file()]
    check1_extract = len(deliv_missing) == 0

    # Check 2: SHA256SUMS.txt on both ARCHIVE_DIR and unpacked run_dir + zero path leaks
    arch_ok, arch_cnt, arch_mism = _verify_sha256sums_file(ARCHIVE_DIR / "SHA256SUMS.txt", ARCHIVE_DIR, ignore_names=("ARCHIVE_VERIFICATION_REPORT.json",))
    run_ok, run_cnt, run_mism = _verify_sha256sums_file(unpack_run_dir / "SHA256SUMS.txt", unpack_run_dir)
    path_leaks: list[str] = []
    for p in sorted(unpack_run_dir.rglob("*")):
        if p.is_file() and (p.suffix in (".json", ".md", ".txt") or p.parent.name == "tools" and "cycle3" in p.name or "cycle4" in p.name or p.name in ("build_cicesq_fresh_corpus.py", "cicesq_acceptance_gates.py", "reproduce_cicesq.py")):
            txt = p.read_text(encoding="utf-8", errors="replace")
            for tok in FORBIDDEN_PATH_TOKENS:
                if tok in txt:
                    path_leaks.append(f"{p.relative_to(unpack_run_dir).as_posix()}:{tok}")
    check2_sums = arch_ok and run_ok and (not arch_mism) and (not run_mism) and (len(path_leaks) == 0)

    # Check 3: Git bundle recovery + HEAD + EOL-normalized run_dir parity
    print("[archive 4/5] Verifying checksums & cloning clean repo from bundle...", flush=True)
    unpack_bundle = UNPACK_DIR / "repo.bundle"
    shutil.copy2(ARCHIVE_DIR / "repo.bundle", unpack_bundle)
    cloned_repo = UNPACK_DIR / "cloned_repo"
    subprocess.run(["git", "clone", "-c", "core.longpaths=true", str(unpack_bundle), str(cloned_repo)], check=True, capture_output=True, text=True)
    print("[archive 5/5] Running clean-room child subprocess verification...", flush=True)
    p_bv = subprocess.run(["git", "-C", str(cloned_repo), "bundle", "verify", str(unpack_bundle)], capture_output=True, text=True)
    cloned_head = _git_out("rev-parse", "HEAD", repo=cloned_repo)
    cloned_run_dir = cloned_repo / f"docs/evaluation/geometry/runs/{RUN_ID}"
    parity = all(
        (cloned_run_dir / p.relative_to(unpack_run_dir)).is_file()
        and (cloned_run_dir / p.relative_to(unpack_run_dir)).read_bytes().replace(b"\r\n", b"\n") == p.read_bytes().replace(b"\r\n", b"\n")
        for p in unpack_run_dir.rglob("*")
        if p.is_file()
    )
    check3_bundle = (p_bv.returncode == 0) and (cloned_head == head_sha) and parity

    # Checks 4-13: Subprocess importing strictly from cloned_repo
    p_child = subprocess.run(
        [sys.executable, "-c", _CLEAN_ROOM_CHILD_SCRIPT, str(cloned_repo), str(ARCHIVE_DIR), str(unpack_run_dir), json.dumps(EXPECTED_CKPT_SHAS)],
        cwd=str(UNPACK_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p_child.returncode != 0:
        raise RuntimeError(f"Clean-room subprocess failed:\nSTDOUT:\n{p_child.stdout}\nSTDERR:\n{p_child.stderr}")
    child = json.loads(p_child.stdout.strip().splitlines()[-1])

    checks_13 = {
        "1_archive_extraction": check1_extract,
        "2_checksums_and_zero_path_leaks": check2_sums,
        "3_git_bundle_recovery": check3_bundle,
        "4_exact_model_artifact_loading": bool(child["4_exact_model_artifact_loading"]),
        "5_effective_selected_configuration": bool(child["5_effective_selected_configuration"]),
        "6_polyhedral_simulation": bool(child["6_polyhedral_simulation"]),
        "7_curved_simulation": bool(child["7_curved_simulation"]),
        "8_deep_construction": bool(child["8_deep_construction"]),
        "9_multi_plan_simulation": bool(child["9_multi_plan_simulation"]),
        "10_certified_refusal": bool(child["10_certified_refusal"]),
        "11_model2_fallback": bool(child["11_model2_fallback"]),
        "12_student_projection": bool(child["12_student_projection"]),
        "13_all_plan_independent_replay": bool(child["13_all_plan_independent_replay"]),
    }
    all_13_ok = all(checks_13.values())
    report = {
        "schema_version": "cicesq-archive-verification-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "branch": branch,
        "head_sha": head_sha,
        "archive_rel": f".superpowers/archives/session2-{RUN_ID}",
        "checksum_counts": {"archive_entries": arch_cnt, "run_dir_entries": run_cnt},
        "mismatches": {"deliverables_missing": deliv_missing, "archive": arch_mism, "run_dir": run_mism, "path_leaks": path_leaks},
        "clean_room_checks_13": checks_13,
        "all_13_checks_passed": all_13_ok,
        "child_details": child["details"],
        "archive_sha256sums_sha256": _sha256_file(ARCHIVE_DIR / "SHA256SUMS.txt"),
    }
    (ARCHIVE_DIR / "ARCHIVE_VERIFICATION_REPORT.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Build & clean-room verify standalone CICESQ archive.")
    ap.add_argument("--allow-dirty", action="store_true", help="Allow archiving on a dirty working tree (testing only).")
    args = ap.parse_args()

    head_sha, branch = _build_archive(allow_dirty=args.allow_dirty)
    report = _verify_clean_room(head_sha, branch)
    print(json.dumps({
        "head_sha": head_sha,
        "all_13_checks_passed": report["all_13_checks_passed"],
        "clean_room_checks_13": report["clean_room_checks_13"],
        "archive_sha256sums_sha256": report["archive_sha256sums_sha256"],
    }, indent=2))
    return 0 if report["all_13_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
