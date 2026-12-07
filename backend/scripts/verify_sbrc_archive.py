# -*- coding: utf-8 -*-
"""Build & clean-room verify the standalone SBRC archive (Session 2, Stage-B Search Budget & Runtime Closure).

  1. Requires a clean git working tree (unless --allow-dirty for dry tests).
  2. repo.bundle from committed HEAD, run_dir mirror + run_artifacts.zip, frozen Rel98 + v5 checkpoints, scripts, archive SHA256SUMS.txt.
  3. Clean room: extract zip, verify checksums + zero machine-path tokens, clone the bundle (core.autocrlf=false, core.longpaths=true),
     then run every functional check in an isolated subprocess importing strictly from the cloned repo (ALLOW_LIVE_AI=0):
     frozen Rel98 loading, effective Stage-B configuration, P75_46/P75_47 reproduction, P75_70 preservation, valid construction replay,
     budget-exhaustion behaviour, cancellation + Model 2 artifact fallback, student projection, gate recomputation.
  4. Writes ARCHIVE_VERIFICATION_REPORT.json in the archive directory.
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
import tempfile
import zipfile
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[2]
MAIN_REPO = REPO_ROOT.parents[2] if REPO_ROOT.parent.name == "worktrees" else REPO_ROOT
RUN_ID = "stage-b-search-budget-runtime-closure"
RUN_REL = f"docs/evaluation/geometry/runs/{RUN_ID}"
RUN_DIR = REPO_ROOT / RUN_REL
ARCHIVE_DIR = MAIN_REPO / ".superpowers/archives" / f"session2-{RUN_ID}"
UNPACK_DIR = Path(tempfile.gettempdir()) / "axo-session2-sbrc-verify"
FORBIDDEN = tuple(f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp"))
CKPTS = {
    "axo-construction-policy-unified-rel98-candidate.json": "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580",
    "axo-construction-policy-v5.json": "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb",
}
CKPT_DIR = REPO_ROOT / "backend/app/simulation/construction/policy_artifacts"


def _rm(path: Path) -> None:
    def _on(func: Any, target: str, exc: BaseException) -> None:
        os.chmod(target, stat.S_IWRITE)
        func(target)
    if path.exists():
        shutil.rmtree(path, onexc=_on)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*a: str, repo: Path = REPO_ROOT) -> str:
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout.strip()


def _sums_ok(sums: Path, root: Path, ignore: tuple[str, ...] = ()) -> tuple[bool, int, list[str]]:
    bad, n = [], 0
    for ln in [x.strip() for x in sums.read_text(encoding="utf-8").splitlines() if x.strip()]:
        h, rel = ln.split(None, 1)
        if Path(rel).name in ignore:
            continue
        t = root / rel.strip()
        if not t.is_file():
            bad.append(f"missing:{rel}")
            continue
        n += 1
        if _sha(t) != h:
            bad.append(f"hash_mismatch:{rel}")
    return (not bad and n > 0), n, bad


def build(allow_dirty: bool, *, archive_dir: Path, is_staging: bool) -> tuple[str, str]:
    dirty = _git("status", "--porcelain")
    if dirty and not allow_dirty:
        raise RuntimeError(f"working tree not clean:\n{dirty}")
    assert (RUN_DIR / "SHA256SUMS.txt").is_file(), "missing run SHA256SUMS.txt"
    head, branch = _git("rev-parse", "HEAD"), _git("rev-parse", "--abbrev-ref", "HEAD")
    if is_staging:
        _rm(archive_dir)
    elif archive_dir.exists():
        raise RuntimeError("archive directory already exists; never overwrite an archive")
    archive_dir.mkdir(parents=True)
    print("[archive 1/5] git bundle", flush=True)
    subprocess.run(["git", "-C", str(REPO_ROOT), "bundle", "create", str(archive_dir / "repo.bundle"), "HEAD"], check=True, capture_output=True, text=True)
    print("[archive 2/5] run_dir + zip + checkpoints + scripts", flush=True)
    shutil.copytree(RUN_DIR, archive_dir / "run_dir", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    with zipfile.ZipFile(archive_dir / "run_artifacts.zip", "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RUN_DIR.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                zf.write(p, arcname=p.relative_to(RUN_DIR).as_posix())
    (archive_dir / "checkpoints").mkdir()
    for n in CKPTS:
        shutil.copy2(CKPT_DIR / n, archive_dir / "checkpoints" / n)
    (archive_dir / "scripts").mkdir()
    shutil.copy2(SCRIPT_PATH, archive_dir / "scripts" / SCRIPT_PATH.name)
    for p in sorted((RUN_DIR / "tools").glob("*.py")):
        shutil.copy2(p, archive_dir / "scripts" / p.name)
    lines = [f"{_sha(p)}  {p.relative_to(archive_dir).as_posix()}" for p in sorted(archive_dir.rglob("*")) if p.is_file() and p.name not in ("SHA256SUMS.txt", "ARCHIVE_VERIFICATION_REPORT.json")]
    (archive_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[archive 3/5] built ({len(lines)} files hashed)", flush=True)
    return head, branch


CHILD = r'''
import json, os, sys
from pathlib import Path
os.environ.update({"ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "GEMINI_API_KEY": "", "PYTHONDONTWRITEBYTECODE": "1"})
os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
cloned, archive, run_rel = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
ckpts = json.loads(sys.argv[4])
sys.path.insert(0, str(cloned / run_rel / "tools"))
import sbrc_common as C
import reproduce_sbrc as RP
from app.simulation.construction import policy as P
assert str(Path(P.__file__).resolve()).startswith(str(cloned.resolve())), P.__file__
out, det = {}, {}
# 4 frozen Rel98 + v5 loading
pols = {n: P.load_policy_artifact(archive / "checkpoints" / n, expected_sha256=s) for n, s in ckpts.items()}
out["4_frozen_rel98_loading"] = len(pols) == 2 and P.UNIFIED_REL98_MODEL2_POLICY_SHA256 == ckpts["axo-construction-policy-unified-rel98-candidate.json"]
# 5 effective Stage-B configuration + lock identity + unchanged defaults
lock = RP.check_lock()
from app.main import CACHE_VERSION
cand = lock["selected_candidate"]["search_engine"]
out["5_effective_stage_b_configuration"] = (P.SEARCH_ENGINES[cand].get("stage_b_progress_window") == 128 and P.SEARCH_ENGINES[cand] == lock["selected_candidate"]["effective_engine_config"]
    and P.DEFAULT_SEARCH_ENGINE == "optimized" and P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped" and str(CACHE_VERSION) == "166" and P.operator_contract_hash_v2() == "be5d09cbf387319c")
# 6 + 7 P75_46/P75_47 reproduction and P75_70 preservation (asserting inside)
sb = RP.check_stage_b(lock)
det["stage_b"] = sb
out["6_p75_46_47_reproduction"] = all(sb[c]["candidate"]["stop_reason"] == "CONTINUATION_PROGRESS_LIMIT" for c in ("P75_46_mg_cuboid", "P75_47_mg_rtri"))
wl185, wl24 = C.load_cicesq_workloads()
by = {it["case_id"]: it for it in wl185}
from app.simulation.construction.presentation_adapter import _method_theorem_family, compile_multiplan_scene3d_bundle, project_student_facing_construction_bundle, validate_projected_student_bundle
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity
rel = C.guide_factory("unified_rel98_consolidated")
pl = C.DynamicConstructionPlanner(mode="v2")
r70, _ = C.run_case(pl, by["P75_70_m0_regtri_vol"], engine=cand, guide_fac=rel, max_plans=3, guide_overrides={"max_call_ms": 60000.0})
fam70 = {_method_theorem_family(p.proof_graph) for p in r70.plans}
out["7_p75_70_preservation"] = len(r70.plans) == 3 and len(fam70) >= 2
det["p75_70_families"] = sorted(fam70)
# 8 valid construction replay + 11 student projection on the E2E-24 positives
rep = sbk = 0
ok8 = ok11 = True
for it in wl24:
    if not it["expected_positive"]:
        continue
    r, _ = C.run_case(pl, it, engine=cand, guide_fac=rel, max_plans=3, guide_overrides={"max_call_ms": 60000.0})
    if r.status != "GOAL_VERIFIED":
        ok8 = False
        continue
    b = compile_multiplan_scene3d_bundle(it["frame"], r.plans)
    for i, p in enumerate(r.plans):
        rep += 1
        sc = b["plans"][i]["scene3d"]
        ok8 &= verify_full_proof_and_scene(p.proof_graph, it["frame"].chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None).passed and not validate_construction_continuity(sc)
    toks = list(dict.fromkeys(str(v) for p in r.plans for v in (p.answers or {}).values() if v is not None))
    sbk += 1
    ok11 &= bool(validate_projected_student_bundle(project_student_facing_construction_bundle(b), target_answers=toks, given_texts=[str(it.get("problem_text") or "")])["valid"])
out["8_valid_construction_replay"] = ok8 and rep > 0
out["11_student_projection"] = ok11 and sbk > 0
det["replayed_plans"], det["student_bundles"] = rep, sbk
# 9 budget exhaustion: tiny expansion budget never fabricates a plan; continuation stop keeps verified plans
it47 = by["P75_47_mg_rtri"]
r_tiny, _ = C.run_case(pl, it47, engine=cand, guide_fac=None, max_plans=3, budget_extra={"max_expanded_states": 1})
r_cont, _ = C.run_case(pl, it47, engine=cand, guide_fac=rel, max_plans=3, guide_overrides={"max_call_ms": 60000.0})
out["9_budget_exhaustion_behavior"] = (r_tiny.status != "GOAL_VERIFIED" and not r_tiny.plans and r_cont.status == "GOAL_VERIFIED" and len(r_cont.plans) >= 1
    and (r_cont.telemetry or {}).get("stop_reason") == "CONTINUATION_PROGRESS_LIMIT")
det["budget"] = {"tiny_status": r_tiny.status, "tiny_stop": (r_tiny.telemetry or {}).get("stop_reason"), "continuation_plans": len(r_cont.plans)}
# 10 cancellation + Model 2 artifact fallback to M0
r_to, _ = C.run_case(pl, it47, engine=cand, guide_fac=rel, max_plans=3, budget_extra={"max_wall_clock_ms": 0.001})
r_ok, _ = C.run_case(pl, it47, engine=cand, guide_fac=rel, max_plans=3, guide_overrides={"max_call_ms": 60000.0})
os.environ["AXO_MODEL2_POLICY_PROFILE"] = "unified_rel98_consolidated"
os.environ["AXO_MODEL2_POLICY_PATH"] = str(cloned / "nonexistent_policy.json")
os.environ["AXO_MODEL2_POLICY_SHA256"] = ckpts["axo-construction-policy-unified-rel98-candidate.json"]
from app.simulation.construction.planner import SearchBudget
r_fb = P.plan_for_advisor_mode(pl, "trained_policy", frame=it47["frame"], goal_specs=tuple(it47["goal_specs"]), budget=SearchBudget(max_plans=1))
out["10_cancellation_and_fallback"] = (r_to.status != "GOAL_VERIFIED" and r_ok.status == "GOAL_VERIFIED" and r_fb.status == "GOAL_VERIFIED"
    and ((r_fb.telemetry or {}).get("model2_policy") or {}).get("fallback_classification") == "ARTIFACT_FALLBACK")
for k in ("AXO_MODEL2_POLICY_PROFILE", "AXO_MODEL2_POLICY_PATH", "AXO_MODEL2_POLICY_SHA256"):
    os.environ.pop(k, None)
# 12 gate recomputation equals the committed decision
RP.check_gates()
out["12_gate_recomputation"] = True
print(json.dumps({"checks": out, "details": det}, default=str))
'''


def verify(head: str, branch: str, *, archive_dir: Path, is_staging: bool) -> dict[str, Any]:
    _rm(UNPACK_DIR)
    UNPACK_DIR.mkdir(parents=True)
    try:
        urun = UNPACK_DIR / "run_dir"
        with zipfile.ZipFile(archive_dir / "run_artifacts.zip") as zf:
            zf.extractall(urun)
        meta = json.loads((urun / "run.json").read_text(encoding="utf-8"))
        missing = [d for d in meta["deliverables"] if not (urun / d).is_file()]
        a_ok, a_n, a_bad = _sums_ok(archive_dir / "SHA256SUMS.txt", archive_dir, ("ARCHIVE_VERIFICATION_REPORT.json",))
        r_ok, r_n, r_bad = _sums_ok(urun / "SHA256SUMS.txt", urun)
        leaks = [f"{p.relative_to(urun).as_posix()}:{t}" for p in sorted(urun.rglob("*")) if p.is_file() and p.suffix in (".json", ".md", ".txt", ".py", ".log")
                 for t in FORBIDDEN if t in p.read_text(encoding="utf-8", errors="replace")]
        print("[archive 4/5] clone bundle", flush=True)
        shutil.copy2(archive_dir / "repo.bundle", UNPACK_DIR / "repo.bundle")
        cloned = UNPACK_DIR / "cloned_repo"
        subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "-c", "core.longpaths=true", "-c", "core.autocrlf=false", str(UNPACK_DIR / "repo.bundle"), str(cloned)], check=True, capture_output=True, text=True)
        bv = subprocess.run(["git", "-C", str(cloned), "bundle", "verify", str(UNPACK_DIR / "repo.bundle")], capture_output=True, text=True)
        c_head = _git("rev-parse", "HEAD", repo=cloned)
        crun = cloned / RUN_REL
        parity = all(
            (crun / p.relative_to(urun)).is_file()
            and (crun / p.relative_to(urun)).read_bytes().replace(b"\r\n", b"\n") == p.read_bytes().replace(b"\r\n", b"\n")
            for p in urun.rglob("*")
            if p.is_file()
        )
        print("[archive 5/5] clean-room child", flush=True)
        env = {k: v for k, v in os.environ.items() if k not in ("AXO_DYNAMIC_CONSTRUCTION_MODE",)}
        pc = subprocess.run([sys.executable, "-c", CHILD, str(cloned), str(archive_dir), RUN_REL, json.dumps(CKPTS)], cwd=str(UNPACK_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        if pc.returncode != 0:
            raise RuntimeError(f"clean-room child failed:\n{pc.stdout[-4000:]}\n{pc.stderr[-6000:]}")
        child = json.loads(pc.stdout.strip().splitlines()[-1])
        checks = {"1_archive_extraction": not missing, "2_checksums_and_zero_path_leaks": a_ok and r_ok and not leaks,
                  "3_git_bundle_recovery": bv.returncode == 0 and c_head == head and parity, **{k: bool(v) for k, v in child["checks"].items()}}
        arch_rel = "scratch_staging_archive" if is_staging else f".superpowers/archives/session2-{RUN_ID}"
        rep = {"schema_version": "sbrc-archive-verification-report/1", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "run_id": RUN_ID,
               "branch": branch, "head_sha": head, "archive_rel": arch_rel,
               "checksum_counts": {"archive_entries": a_n, "run_dir_entries": r_n},
               "mismatches": {"deliverables_missing": missing, "archive": a_bad, "run_dir": r_bad, "path_leaks": leaks},
               "clean_room_checks": checks, "all_checks_passed": all(checks.values()), "child_details": child["details"],
               "archive_sha256sums_sha256": _sha(archive_dir / "SHA256SUMS.txt")}
        (archive_dir / "ARCHIVE_VERIFICATION_REPORT.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return rep
    finally:
        _rm(UNPACK_DIR)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--verify-only", action="store_true", help="re-run the clean-room verification on an existing archive")
    ap.add_argument("--staging-dir", type=str, default=None, help="scratch staging archive dir (never overwrites final ARCHIVE_DIR)")
    ap.add_argument("--write-receipt", action="store_true", help="write ARCHIVE_CLEAN_ROOM_RECEIPT.json inside run_dir when all checks pass")
    a = ap.parse_args()
    is_staging = bool(a.staging_dir)
    target_dir = Path(a.staging_dir) if is_staging else ARCHIVE_DIR
    if a.verify_only:
        head, branch = _git("rev-parse", "HEAD"), _git("rev-parse", "--abbrev-ref", "HEAD")
    else:
        head, branch = build(a.allow_dirty, archive_dir=target_dir, is_staging=is_staging)
    rep = verify(head, branch, archive_dir=target_dir, is_staging=is_staging)
    if a.write_receipt and rep["all_checks_passed"]:
        receipt = {
            "schema_version": "sbrc-archive-clean-room-receipt/1",
            "generated_at_utc": rep["generated_at_utc"],
            "verified_commit_sha": head,
            "branch": branch,
            "mode": "staging_pre_archive_verification" if is_staging else "final_immutable_archive",
            "archive_rel": rep["archive_rel"],
            "checksum_counts": rep["checksum_counts"],
            "clean_room_checks": rep["clean_room_checks"],
            "all_checks_passed": rep["all_checks_passed"],
            "child_details": rep["child_details"],
            "archive_sha256sums_sha256": rep["archive_sha256sums_sha256"],
        }
        txt = json.dumps(receipt, indent=2, ensure_ascii=False) + "\n"
        for tok in FORBIDDEN:
            assert tok not in txt, f"machine path leak ({tok!r}) in ARCHIVE_CLEAN_ROOM_RECEIPT.json"
        (RUN_DIR / "ARCHIVE_CLEAN_ROOM_RECEIPT.json").write_text(txt, encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("head_sha", "all_checks_passed", "clean_room_checks", "archive_sha256sums_sha256")}, indent=2))
    return 0 if rep["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
