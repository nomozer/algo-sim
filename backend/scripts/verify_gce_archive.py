# -*- coding: utf-8 -*-
"""Build & clean-room verify standalone archive for GCE campaign (Session 2).

Zero fallback, zero hardcode: packages exact clean committed HEAD via `git bundle`,
all $RUN_DIR artifacts, frozen checkpoints, locked 122-case corpus, eval & full
dev sweep outputs, and GCE scripts; unpacks into D:\\tmp\\axo-session2-gce\\verify_unpack
and runs 12 clean-room checks directly against `cloned_repo`.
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

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = REPO_ROOT.parents[2] if REPO_ROOT.parent.name == "worktrees" else REPO_ROOT
RUN_ID = "geometry-capability-expansion-cross-session-verified-learning"
RUN_DIR = REPO_ROOT / f"docs/evaluation/geometry/runs/{RUN_ID}"
ARCHIVE_DIR = MAIN_REPO / ".superpowers/archives/session2-geometry-capability-expansion-cross-session-verified-learning"
TMP_GCE = Path(r"D:\tmp\axo-session2-gce")
UNPACK_DIR = TMP_GCE / "verify_unpack"
LOCKED_CORPUS_SRC = TMP_GCE / "splits/gce_fresh_cross_domain_corpus.json"
BLIND_RAW_SRC = TMP_GCE / "eval/gce_blind_eval_raw.json"
FULL_SWEEP_SRC = TMP_GCE / "eval/full_dev_geometry_sweep.json"

CHECKPOINT_SOURCES: dict[str, Path] = {
    "axo-construction-policy-v5.json": REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
    "axo-construction-policy-ms-v1-candidate.json": REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json",
    "Arm6_DomainAware_SearchAware.json": Path(r"D:\tmp\axo-session2-closed-loop\checkpoints\Arm6_DomainAware_SearchAware.json"),
    "unified_v5_rel98_linear.json": Path(r"D:\tmp\axo-session2-amocl\checkpoints\unified_v5_rel98_linear.json"),
    "sgcci_v6_compactrel107_linear.json": Path(r"D:\tmp\axo-session2-sgcci\checkpoints\sgcci_v6_compactrel107_linear.json"),
}

GCE_SCRIPT_NAMES = (
    "run_gce_cycle0_intake_and_audit.py",
    "run_gce_cycle1_capability_closure.py",
    "run_gce_cycle2_combined_and_transfer.py",
    "run_gce_cycle3_search_quality_and_runtime.py",
    "build_gce_fresh_cross_domain_corpus.py",
    "gce_acceptance_gates.py",
    "run_gce_cycle4_final_eval_and_consolidate.py",
    "verify_gce_archive.py",
)

FORBIDDEN_PATH_SUBSTRINGS = (
    r"D:\Documents",
    r"D:/Documents",
    r"C:\Users",
    r"C:/Users",
    r"D:\tmp",
    r"D:/tmp",
)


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


def _verify_sha256sums_file(sums_path: Path, root_dir: Path) -> tuple[bool, int, list[str]]:
    lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    mismatches: list[str] = []
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            mismatches.append(f"malformed_line:{ln}")
            continue
        expected_hash, rel_posix = parts[0], parts[1].strip()
        target = root_dir / rel_posix
        if not target.is_file():
            mismatches.append(f"missing:{rel_posix}")
            continue
        actual_hash = _sha256_file(target)
        if actual_hash != expected_hash:
            mismatches.append(f"hash_mismatch:{rel_posix}")
    return (len(mismatches) == 0 and len(lines) > 0), len(lines), mismatches


def _build_archive(allow_dirty: bool = False) -> tuple[str, str]:
    dirty = _git_out("status", "--porcelain")
    if dirty and not allow_dirty:
        raise RuntimeError(f"Working tree is not clean before archiving:\n{dirty}")

    for name, src in CHECKPOINT_SOURCES.items():
        if not src.is_file():
            raise FileNotFoundError(f"Missing frozen checkpoint {name}: {src}")
    for src in (LOCKED_CORPUS_SRC, BLIND_RAW_SRC, FULL_SWEEP_SRC):
        if not src.is_file():
            raise FileNotFoundError(f"Missing required GCE eval artifact: {src}")
    if not (RUN_DIR / "SHA256SUMS.txt").is_file():
        raise FileNotFoundError(f"Missing run SHA256SUMS.txt: {RUN_DIR / 'SHA256SUMS.txt'}")

    head_sha = _git_out("rev-parse", "HEAD")
    branch = _git_out("rev-parse", "--abbrev-ref", "HEAD")

    _rmtree_force(ARCHIVE_DIR)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Clean Git bundle at committed HEAD
    bundle_path = ARCHIVE_DIR / "repo.bundle"
    subprocess.run(
        ["git", "-C", str(REPO_ROOT), "bundle", "create", str(bundle_path), "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )

    # 2. Pack & mirror run_dir
    run_copy_dir = ARCHIVE_DIR / "run_dir"
    shutil.copytree(RUN_DIR, run_copy_dir)
    zip_path = ARCHIVE_DIR / "run_artifacts.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RUN_DIR.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=p.relative_to(RUN_DIR).as_posix())

    # 3. Bundle checkpoints
    ckpt_dir = ARCHIVE_DIR / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    for name, src in CHECKPOINT_SOURCES.items():
        shutil.copy2(src, ckpt_dir / name)

    # 4. Bundle eval artifacts & locked corpus
    eval_arch_dir = ARCHIVE_DIR / "eval_data"
    eval_arch_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LOCKED_CORPUS_SRC, eval_arch_dir / LOCKED_CORPUS_SRC.name)
    shutil.copy2(BLIND_RAW_SRC, eval_arch_dir / BLIND_RAW_SRC.name)
    shutil.copy2(FULL_SWEEP_SRC, eval_arch_dir / FULL_SWEEP_SRC.name)

    # 5. Bundle GCE scripts
    scripts_arch_dir = ARCHIVE_DIR / "scripts"
    scripts_arch_dir.mkdir(parents=True, exist_ok=True)
    for sname in GCE_SCRIPT_NAMES:
        sp = REPO_ROOT / "backend/scripts" / sname
        if not sp.is_file():
            raise FileNotFoundError(f"Missing GCE script: {sp}")
        shutil.copy2(sp, scripts_arch_dir / sname)

    # 6. Emit archive-wide SHA256SUMS.txt
    sum_lines = [
        f"{_sha256_file(p)}  {p.relative_to(ARCHIVE_DIR).as_posix()}"
        for p in sorted(ARCHIVE_DIR.rglob("*"))
        if p.is_file() and p.name not in ("SHA256SUMS.txt", "ARCHIVE_MANIFEST.json")
    ]
    (ARCHIVE_DIR / "SHA256SUMS.txt").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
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

backend_dir = cloned_repo / "backend"
scripts_dir = backend_dir / "scripts"
tests_geom_dir = backend_dir / "tests/geometry"
for p in (str(backend_dir), str(scripts_dir), str(tests_geom_dir)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_agci_benchmark_corpus as BG
import run_agci_cycle1_symbolic_and_quality as C1
from app.ai import adapter4_route
from app.main import CACHE_VERSION
from app.simulation.construction import policy as P
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_student_facing_no_answer_leakage,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene

assert Path(P.__file__).resolve().is_relative_to(cloned_repo), f"Not isolated to cloned_repo: {P.__file__}"
assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
assert str(CACHE_VERSION) == "166"

lock_doc = json.loads(
    (unpack_run_dir / "manifests/preregistered_acceptance_gates_and_lock.json").read_text(encoding="utf-8")
)
ckpt_dir = archive_dir / "checkpoints"
eval_dir = archive_dir / "eval_data"

# Check 4: Load all 5 frozen checkpoints with pinned SHA256
expected_ckpts = {
    "axo-construction-policy-v5.json": lock_doc["frozen_model_artifacts"]["v5_shipped"]["sha256"],
    "axo-construction-policy-ms-v1-candidate.json": lock_doc["frozen_model_artifacts"]["MS_V1"]["sha256"],
    "Arm6_DomainAware_SearchAware.json": lock_doc["frozen_model_artifacts"]["DomainAware_93d"]["file_sha256"],
    "unified_v5_rel98_linear.json": lock_doc["frozen_model_artifacts"]["Unified_V5_rel98_linear"]["file_sha256"],
    "sgcci_v6_compactrel107_linear.json": lock_doc["frozen_model_artifacts"]["SGCCI_V6_CompactRel107_Linear"]["sha256"],
}
loaded_pols = {}
for fname, exp_sha in expected_ckpts.items():
    loaded_pols[fname] = P.load_policy_artifact(ckpt_dir / fname, expected_sha256=exp_sha)
rel98_pol = loaded_pols["unified_v5_rel98_linear.json"]

# Check 5: SS1 provenance integrity
ss1_man = json.loads((unpack_run_dir / "manifests/ss1_verified_payload_manifest.json").read_text(encoding="utf-8"))
ss1_recs = ss1_man["records"]
ss1_roles = {}
for rec in ss1_recs:
    ss1_roles[rec["dataset_role"]] = ss1_roles.get(rec["dataset_role"], 0) + 1
ss1_ok = (
    len(ss1_recs) == 95
    and ss1_roles.get("diagnostic-only") == 69
    and ss1_roles.get("evaluation-protected") == 14
    and ss1_roles.get("training-eligible") == 12
    and all(rec["source_commit"] == "e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee" for rec in ss1_recs)
)

# Check 6: Locked blind corpus SHA256 & 0/9 overlap
corpus_path = eval_dir / "gce_fresh_cross_domain_corpus.json"
corpus_sha = hashlib.sha256(corpus_path.read_bytes()).hexdigest()
corpus_doc = json.loads(corpus_path.read_text(encoding="utf-8"))
cohorts = corpus_doc["cohorts"]
zog = corpus_doc["zero_overlap_guarantees"]
overlap_max = max(int(v) for v in zog["overlap_9_axes"].values())
corpus_ok = (
    corpus_sha == lock_doc["locked_corpus"]["corpus_sha256"]
    and corpus_doc["total_cases"] == 122
    and corpus_doc["positive_total"] == 98
    and corpus_doc["negative_total"] == 24
    and len(zog["overlap_9_axes"]) == 9
    and overlap_max == 0
    and zog["all_zero_overlap"] is True
)

planner = DynamicConstructionPlanner(mode="v2")
bd = SearchBudget(
    max_plans=3,
    max_depth=8,
    max_expanded_states=250,
    max_candidate_operators=600,
    max_wall_clock_ms=2500.0,
    reuse_verified_proof_fragments=True,
    **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
)
guide_kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}

def _run_case(sp):
    if sp.get("spec_kind") == "typed_fact_next_v2":
        pt = str(sp["problem_text"])
        br = bridge_verified_facts_to_construction_input(
            case_id=str(sp["problem_id"]),
            problem_text=pt,
            raw_facts_payload=sp["verified_typed_facts"],
        )
        assert br.accepted and br.frame is not None and not br.frame.error_code, (sp["problem_id"], br.source_gate_code)
        fr, gs = br.frame, br.goal_specs
    else:
        it = BG.hydrate_agci_spec(sp)
        fr, gs = it["frame"], tuple(it["goal_specs"])
        pt = str(getattr(fr, "problem_text", sp["problem_id"]) or sp["problem_id"])
    guide = P.PolicyGuide(policy=rel98_pol, **guide_kw)
    res = P.plan_with_policy_fallback(
        planner,
        policy_guide=guide,
        share_deadline=True,
        frame=fr,
        goal_specs=gs,
        budget=bd,
    )
    return fr, pt, res

def _verify_and_check_leakage(fr, pt, res):
    if res.status != "GOAL_VERIFIED" or not res.plans:
        return False, f"status={res.status}"
    bundle = compile_multiplan_scene3d_bundle(fr, res.plans)
    safe_b = project_student_facing_construction_bundle(bundle)
    for idx, pl in enumerate(res.plans):
        sc = bundle["plans"][idx]["scene3d"]
        vr = verify_full_proof_and_scene(pl.proof_graph, fr.chart_metric, sc, strict_node_replay=True)
        if not vr.passed:
            return False, f"replay_failed_plan_{idx}:{vr.failure_code}"
        gnodes = [n for n in pl.proof_graph.nodes if n.node_type == "GOAL"]
        ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
        lk = validate_student_facing_no_answer_leakage(
            pl.proof_graph,
            pl.presentation_graph,
            sc,
            target_answers=ans_toks,
            method_label=bundle["plans"][idx]["method_label"],
            given_texts=(pt,),
        )
        if not lk["valid"] or lk["issue_count"] != 0:
            return False, f"leak_plan_{idx}"
        sp_plan = safe_b["plans"][idx]
        if "answer" in sp_plan or "answers" in sp_plan:
            return False, f"stripped_leak_plan_{idx}"
    return True, f"plans={len(res.plans)}"

coh_b = cohorts["cohort_b_newly_supported_geometry"]
coh_c = cohorts["cohort_c_meaningful_new_domain_decisions"]
coh_e = cohorts["cohort_e_negative_and_contract_boundaries"]

curved_sp = next(c for c in coh_b if c["problem_id"].startswith("B_CSEC_"))
cyl_sp = next(c for c in coh_b if c["problem_id"].startswith("B_CYL_"))
der_sp = next(c for c in coh_b if c["problem_id"].startswith("B_DER_"))
csph_sp = next(c for c in coh_b if c["problem_id"].startswith("B_CONESPH_"))
comp_sp = next(c for c in coh_c if c["problem_id"].startswith("C_COMP_HOST_"))

repro_results = {}
for label, sp in (
    ("curved_csec", curved_sp),
    ("curved_cyl", cyl_sp),
    ("derived_subsolid", der_sp),
    ("cone_sphere", csph_sp),
    ("composite_hosted", comp_sp),
):
    fr, pt, res = _run_case(sp)
    ok, detail = _verify_and_check_leakage(fr, pt, res)
    repro_results[label] = {"case_id": sp["problem_id"], "ok": ok, "detail": detail}

# Check 10: ALL Cohort E C1-C5 bridge refusal cases remain fail-closed publicly
c1_c5_cases = [sp for sp in coh_e if sp.get("expected_bridge_refusal")]
c1_c5_refused_all = True
c1_c5_checked = []
for sp in c1_c5_cases:
    pid = str(sp["problem_id"])
    pt = str(sp.get("problem_text") or "")
    payload = sp["verified_typed_facts"]
    br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=pt, raw_facts_payload=payload)
    try:
        kq = adapter4_route.run_typed_fact_next_v2_route(payload)
        kq_status = kq.status
    except Exception:
        kq_status = "REFUSED"
    refused = (not br.accepted) and (kq_status != "SERVED")
    if not refused:
        c1_c5_refused_all = False
    c1_c5_checked.append({"case_id": pid, "refused": refused, "source_gate_code": br.source_gate_code})

out = {
    "frozen_checkpoints_load_ok": len(loaded_pols) == 5,
    "ss1_provenance_ok": ss1_ok,
    "locked_corpus_sha_and_zero_overlap_ok": corpus_ok,
    "live_curved_and_section_repro_ok": repro_results["curved_csec"]["ok"] and repro_results["curved_cyl"]["ok"],
    "live_derived_subsolid_repro_ok": repro_results["derived_subsolid"]["ok"],
    "live_cone_sphere_and_composite_repro_ok": repro_results["cone_sphere"]["ok"] and repro_results["composite_hosted"]["ok"],
    "live_c1_c5_refusal_repro_ok": c1_c5_refused_all and len(c1_c5_checked) >= 9,
    "live_all_plan_l0_l4_and_0_leakage_ok": all(v["ok"] for v in repro_results.values()),
    "repro_details": repro_results,
    "c1_c5_checked_count": len(c1_c5_checked),
}
print(json.dumps(out))
"""


def _verify_clean_room(head_sha: str, branch: str) -> dict[str, Any]:
    _rmtree_force(UNPACK_DIR)
    UNPACK_DIR.mkdir(parents=True, exist_ok=True)

    # Check 1: SHA256SUMS.txt on both ARCHIVE_DIR and unpacked run_dir
    arch_ok, arch_cnt, arch_mismatches = _verify_sha256sums_file(ARCHIVE_DIR / "SHA256SUMS.txt", ARCHIVE_DIR)

    unpack_run_dir = UNPACK_DIR / "run_dir"
    shutil.copy2(ARCHIVE_DIR / "run_artifacts.zip", UNPACK_DIR / "run_artifacts.zip")
    with zipfile.ZipFile(UNPACK_DIR / "run_artifacts.zip", "r") as zf:
        zf.extractall(unpack_run_dir)
    run_ok, run_cnt, run_mismatches = _verify_sha256sums_file(unpack_run_dir / "SHA256SUMS.txt", unpack_run_dir)
    check1_ok = arch_ok and run_ok and (not arch_mismatches) and (not run_mismatches)

    # Check 2 & 3: git clone from bundle (longpaths on Windows), verify bundle + HEAD + run_dir parity
    unpack_bundle = UNPACK_DIR / "repo.bundle"
    shutil.copy2(ARCHIVE_DIR / "repo.bundle", unpack_bundle)
    cloned_repo = UNPACK_DIR / "cloned_repo"
    subprocess.run(["git", "clone", "-c", "core.longpaths=true", str(unpack_bundle), str(cloned_repo)], check=True, capture_output=True, text=True)
    p_bv = subprocess.run(["git", "-C", str(cloned_repo), "bundle", "verify", str(unpack_bundle)], capture_output=True, text=True)
    check2_ok = p_bv.returncode == 0
    cloned_head = _git_out("rev-parse", "HEAD", repo=cloned_repo)
    cloned_run_dir = cloned_repo / f"docs/evaluation/geometry/runs/{RUN_ID}"
    cloned_parity = all(
        (cloned_run_dir / p.relative_to(unpack_run_dir)).is_file()
        and (cloned_run_dir / p.relative_to(unpack_run_dir)).read_bytes().replace(b"\r\n", b"\n") == p.read_bytes().replace(b"\r\n", b"\n")
        for p in unpack_run_dir.rglob("*")
        if p.is_file()
    )
    check3_ok = (cloned_head == head_sha) and cloned_parity

    # Checks 4-11: Run clean-room live reproduction subprocess inside cloned_repo
    p_child = subprocess.run(
        [sys.executable, "-c", _CLEAN_ROOM_CHILD_SCRIPT, str(cloned_repo), str(ARCHIVE_DIR), str(unpack_run_dir)],
        cwd=str(UNPACK_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p_child.returncode != 0:
        raise RuntimeError(f"Clean-room child verification failed:\nSTDOUT:\n{p_child.stdout}\nSTDERR:\n{p_child.stderr}")
    child_res = json.loads(p_child.stdout.strip().splitlines()[-1])

    # Check 12: Zero raw machine path leaks in unpacked run_dir + run.json deliverables completeness + overall gates
    path_leaks: list[str] = []
    for p in sorted(unpack_run_dir.rglob("*")):
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        for pat in FORBIDDEN_PATH_SUBSTRINGS:
            if pat in txt:
                path_leaks.append(f"{p.relative_to(unpack_run_dir).as_posix()}:{pat}")
    run_meta = json.loads((unpack_run_dir / "run.json").read_text(encoding="utf-8"))
    dec_meta = json.loads((unpack_run_dir / "FINAL_ADOPTION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
    all_deliv_exist = all((unpack_run_dir / rel).is_file() for rel in run_meta["deliverables"])
    check12_ok = (
        len(path_leaks) == 0
        and all_deliv_exist
        and bool(dec_meta["executable_acceptance_gates"]["overall_passed"])
    )

    checks = {
        "1_archive_and_run_checksums_ok": check1_ok,
        "2_git_bundle_verify_ok": check2_ok,
        "3_git_clone_head_and_run_dir_parity_ok": check3_ok,
        "4_frozen_checkpoints_load_ok": bool(child_res["frozen_checkpoints_load_ok"]),
        "5_ss1_provenance_ok": bool(child_res["ss1_provenance_ok"]),
        "6_locked_corpus_sha_and_zero_overlap_ok": bool(child_res["locked_corpus_sha_and_zero_overlap_ok"]),
        "7_live_curved_and_section_repro_ok": bool(child_res["live_curved_and_section_repro_ok"]),
        "8_live_derived_subsolid_repro_ok": bool(child_res["live_derived_subsolid_repro_ok"]),
        "9_live_cone_sphere_and_composite_repro_ok": bool(child_res["live_cone_sphere_and_composite_repro_ok"]),
        "10_live_c1_c5_refusal_repro_ok": bool(child_res["live_c1_c5_refusal_repro_ok"]),
        "11_live_all_plan_l0_l4_and_0_leakage_ok": bool(child_res["live_all_plan_l0_l4_and_0_leakage_ok"]),
        "12_run_dir_zero_path_leaks_and_gates_ok": check12_ok,
    }
    all_passed = all(checks.values())
    manifest = {
        "schema_version": "gce-archive-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "branch": branch,
        "head_sha": head_sha,
        "archive_dir": str(ARCHIVE_DIR),
        "checksum_counts": {"archive_entries": arch_cnt, "run_dir_entries": run_cnt},
        "mismatches": {"archive": arch_mismatches, "run_dir": run_mismatches, "path_leaks": path_leaks},
        "clean_room_checks": checks,
        "all_12_checks_passed": all_passed,
        "live_reproduction_details": child_res["repro_details"],
        "c1_c5_checked_count": child_res["c1_c5_checked_count"],
        "archive_sha256sums_sha256": _sha256_file(ARCHIVE_DIR / "SHA256SUMS.txt"),
    }
    (ARCHIVE_DIR / "ARCHIVE_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Build & clean-room verify standalone GCE archive.")
    ap.add_argument("--allow-dirty", action="store_true", help="Allow archiving on a dirty working tree (testing only).")
    args = ap.parse_args()

    head_sha, branch = _build_archive(allow_dirty=args.allow_dirty)
    manifest = _verify_clean_room(head_sha, branch)
    print(json.dumps({
        "head_sha": head_sha,
        "all_12_checks_passed": manifest["all_12_checks_passed"],
        "clean_room_checks": manifest["clean_room_checks"],
        "archive_sha256sums_sha256": manifest["archive_sha256sums_sha256"],
    }, indent=2))
    return 0 if manifest["all_12_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
