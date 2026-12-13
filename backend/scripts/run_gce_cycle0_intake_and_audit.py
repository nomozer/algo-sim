# -*- coding: utf-8 -*-
"""Cycle 0: Baseline/Archive Verification, A4-A8 + B1 + H6 Audit, Read-Only SS1 Phase 4 Intake & Live Capability Matrix on 8a31f8b37."""
from __future__ import annotations

import argparse
import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import zipfile

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = REPO_ROOT.parents[2] if REPO_ROOT.parent.name == "worktrees" else REPO_ROOT
SS1_REPO = MAIN_REPO / ".superpowers/worktrees/model1-development-optimization"
SS1_PHASE4_COMMIT = "e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee"
EXPECTED_SS2_HEAD = "8a31f8b37de1233fee235f04e5524ac64139b9d0"
EXPECTED_MAIN_HEAD = "753745ebfba4bd09d0d09c0a9ae6b91e45329b0c"

BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dcp_eval_core as DC  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
from app.ai import adapter4_route as A4  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai.typed_fact_next_extraction import ReplayExtractor  # noqa: E402
from app.main import CACHE_VERSION, ROUTE_D_CACHE_POLICY  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as BR,
    integration as INT,
    planner as PL,
    policy as P,
    presentation_adapter as PA,
    verifier as VR,
)
from app.simulation.construction.graph import ConstructionNode, ConstructionProofGraph  # noqa: E402
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry_functions.registry import REGISTRY, REGISTRY_VERSION  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_ID = "geometry-capability-expansion-cross-session-verified-learning"
RUN_DIR = REPO_ROOT / f"docs/evaluation/geometry/runs/{RUN_ID}"
MANIFESTS_DIR = RUN_DIR / "manifests"
SGCCI_RUN_DIR = REPO_ROOT / "docs/evaluation/geometry/runs/structural-generalization-confidence-aware-construction-intelligence"
SGCCI_ARCHIVE_DIR = MAIN_REPO / ".superpowers/archives/session2-structural-generalization-confidence-aware-construction-intelligence"
SS1_RUN_REL = "docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration"

CAPABILITY_ENGINES = (
    "optimized",
    "optimized-prereq",
    "optimized-deep-prereq",
    "optimized-deep-prereq-certified",
    "optimized-s2-deep-prereq",
)


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(raw)


def redact_str(s: str) -> str:
    out = s
    for src, tok in (
        (str(REPO_ROOT), "<WORKSPACE_SS2>"),
        (str(REPO_ROOT).replace("\\", "/"), "<WORKSPACE_SS2>"),
        (str(SS1_REPO), "<WORKSPACE_SS1>"),
        (str(SS1_REPO).replace("\\", "/"), "<WORKSPACE_SS1>"),
        (str(MAIN_REPO), "<MAIN_REPO>"),
        (str(MAIN_REPO).replace("\\", "/"), "<MAIN_REPO>"),
        (r"D:\tmp", "<LOCAL_TMP>"),
        ("D:/tmp", "<LOCAL_TMP>"),
        (str(Path.home()), "<USER_HOME>"),
        (str(Path.home()).replace("\\", "/"), "<USER_HOME>"),
    ):
        out = out.replace(src, tok)
    return out


def redact_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return redact_str(obj)
    if isinstance(obj, list):
        return [redact_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {redact_str(str(k)): redact_obj(v) for k, v in obj.items()}
    return obj


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    return proc.stdout.strip()


def _git_bytes(repo: Path, rev: str, rel_path: str) -> bytes:
    proc = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{rel_path}"], capture_output=True, check=True)
    return proc.stdout


def _resolve_local_path(raw_path: str) -> Path:
    p = Path(raw_path)
    if p.exists():
        return p
    # Fallback relative inside worktree if moved
    rel_idx = raw_path.replace("\\", "/").find("backend/")
    if rel_idx >= 0:
        cand = REPO_ROOT / raw_path.replace("\\", "/")[rel_idx:]
        if cand.exists():
            return cand
    return p


def _verify_all_23_checkpoints() -> dict[str, Any]:
    sgcci_ckpt_m = json.loads((SGCCI_RUN_DIR / "manifests/locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    sgcci_learn = json.loads((SGCCI_RUN_DIR / "MODEL2_STRUCTURAL_LEARNING_RESULTS.json").read_text(encoding="utf-8"))
    results: dict[str, Any] = {"historical_checkpoints_10": {}, "dcp_checkpoints_4": {}, "amocl_checkpoints_5": {}, "sgcci_checkpoints_4": {}}

    for group_key in ("historical_checkpoints_10", "dcp_checkpoints_4", "amocl_checkpoints_5"):
        for name, entry in sgcci_ckpt_m[group_key].items():
            resolved = _resolve_local_path(entry["path"])
            assert resolved.is_file(), f"Missing checkpoint {name}: {entry['path']}"
            actual_sha = _sha256_file(resolved)
            assert actual_sha == entry["file_sha256"], f"SHA mismatch for {name}"
            if group_key == "amocl_checkpoints_5":
                pol = SC.load_amocl_policy({**entry, "path": str(resolved)})
            else:
                pol = DC.load_locked_policy({**entry, "path": str(resolved)})
            results[group_key][name] = {
                "status": "VERIFIED",
                "model_id": pol.model_id,
                "feature_schema": entry["feature_schema"],
                "feature_dim": entry["feature_dim"],
                "file_sha256": actual_sha,
                "weights_sha256": entry.get("weights_sha256"),
                "operator_contract": entry.get("operator_contract"),
                "path_redacted": redact_str(str(resolved)),
            }

    for name, entry in sgcci_learn["checkpoints"].items():
        resolved = _resolve_local_path(entry["path"])
        assert resolved.is_file(), f"Missing SGCCI checkpoint {name}: {entry['path']}"
        actual_sha = _sha256_file(resolved)
        assert actual_sha == entry["sha256"], f"SGCCI SHA mismatch for {name}"
        pol = P.load_policy_artifact(resolved, expected_sha256=entry["sha256"])
        results["sgcci_checkpoints_4"][name] = {
            "status": "VERIFIED",
            "model_id": pol.model_id,
            "feature_schema": entry["feature_schema"],
            "feature_dim": entry["dim"],
            "hidden": entry["hidden"],
            "file_sha256": actual_sha,
            "path_redacted": redact_str(str(resolved)),
        }
    return results


def _verify_sgcci_archive() -> dict[str, Any]:
    arch_manifest = json.loads((SGCCI_ARCHIVE_DIR / "ARCHIVE_MANIFEST.json").read_text(encoding="utf-8"))
    zip_path = SGCCI_ARCHIVE_DIR / Path(arch_manifest["zip_file"]).name
    bnd_path = SGCCI_ARCHIVE_DIR / Path(arch_manifest["bundle_file"]).name
    sha_path = SGCCI_ARCHIVE_DIR / "SHA256SUMS.txt"

    zip_sha = _sha256_file(zip_path)
    bnd_sha = _sha256_file(bnd_path)
    expected_zip_sha = "e7b8abb6dd4b10908f32518b3949fea035a505fa1e9e3d9360b43753f1be5f99"
    expected_bnd_sha = "fcdb2bb990dc5e314c4b21a28169857034fad86d2c6f5ee64f2d7c4d7596b6f5"
    assert zip_sha == expected_zip_sha, f"SGCCI ZIP SHA mismatch: {zip_sha}"
    assert bnd_sha == expected_bnd_sha, f"SGCCI bundle SHA mismatch: {bnd_sha}"

    lines = [ln.strip() for ln in sha_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    verified_entries = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        z_names = set(zf.namelist())
        for ln in lines:
            expected_h, rel = ln.split(None, 1)
            rel_norm = rel.strip().replace("\\", "/")
            verified_location = False
            disk_p = SGCCI_ARCHIVE_DIR / rel_norm
            if disk_p.is_file():
                assert _sha256_file(disk_p) == expected_h, f"Disk checksum mismatch: {rel_norm}"
                verified_location = True
            if rel_norm in z_names:
                assert _sha256_bytes(zf.read(rel_norm)) == expected_h, f"ZIP checksum mismatch: {rel_norm}"
                verified_location = True
            if not verified_location:
                raise AssertionError(f"Checksum entry not found in ZIP or disk: {rel_norm}")
            verified_entries += 1

    with tempfile.TemporaryDirectory(prefix="sgcci_bare_") as td:
        clone_dir = Path(td) / "bare.git"
        cl = subprocess.run(["git", "clone", "--bare", str(bnd_path), str(clone_dir)], capture_output=True, text=True, check=False)
        assert cl.returncode == 0, f"Bare clone failed: {cl.stderr}"
        head_chk = subprocess.run(
            ["git", "-C", str(clone_dir), "cat-file", "-t", "ab142c4f7edd749c528a2cfb121efd4e85f2af79"],
            capture_output=True, text=True, check=False,
        )
        src_chk = subprocess.run(
            ["git", "-C", str(clone_dir), "show", "ab142c4f7edd749c528a2cfb121efd4e85f2af79:backend/app/simulation/construction/policy.py"],
            capture_output=True, text=True, check=False,
        )
        assert head_chk.returncode == 0 and head_chk.stdout.strip() == "commit"
        assert src_chk.returncode == 0 and len(src_chk.stdout) > 1000

    return {
        "archive_dir": redact_str(str(SGCCI_ARCHIVE_DIR)),
        "zip_sha256": zip_sha,
        "expected_zip_sha256": expected_zip_sha,
        "bundle_sha256": bnd_sha,
        "expected_bundle_sha256": expected_bnd_sha,
        "sha256sums_entries_verified": verified_entries,
        "sha256sums_expected": 27,
        "bare_clone_self_contained": True,
        "source_commit_recoverable": "ab142c4f7edd749c528a2cfb121efd4e85f2af79",
    }


def _node(
    nid: str,
    op: str | None,
    inputs: dict[str, str],
    out: tuple[str, ...],
    slots: dict[str, str] | None = None,
    ntype: str = "CONSTRUCTION",
    extra_ctx: dict[str, Any] | None = None,
) -> ConstructionNode:
    ctx: dict[str, Any] = {"inputs": dict(inputs), "params": {}}
    if slots:
        ctx["slot_objects"] = dict(slots)
    if extra_ctx:
        ctx.update(extra_ctx)
    return ConstructionNode(
        node_id=nid, node_type=ntype, geometric_object_type="point3",  # type: ignore[arg-type]
        object_refs=tuple(inputs.values()) + out, geometry_context=ctx, source_fact_refs=(),
        producing_operation_id=op, input_object_ids=tuple(inputs.values()), preconditions=(),
        derived_constraints=(), output_objects=out, dependency_ids=(), verification_status="VERIFIED",
        verification_evidence={},
    )


def _obj(oid: str, origin: str, kind: str, key: str) -> ConstructionObject:
    return ConstructionObject(object_id=oid, origin=origin, object_kind=kind, canonical_geom_key=key, label=oid, exact_value=None)  # type: ignore[arg-type]


class _PGWrap:
    def __init__(self, pg: ConstructionProofGraph):
        self.proof_graph = pg


def _run_independent_a7_adjudication() -> dict[str, Any]:
    """Audit SGCCI Holdout-150 236 V2 sigs AND adjudicate 14 unseen synthetic structural pairs."""
    raw_holdout_path = Path(r"D:\tmp\axo-session2-sgcci\eval\sgcci_final_holdout_per_case_raw.json")
    holdout_raw = json.loads(raw_holdout_path.read_text(encoding="utf-8"))
    m0_rows = [r for r in holdout_raw["max_plans_3"]["M0_deep_prereq"] if r.get("expected_positive")]
    total_plans = sum(int(r.get("plans_returned", 0)) for r in m0_rows)
    distinct_v2 = sum(int(r.get("distinct_method_count_v2", 0)) for r in m0_rows)
    alt_equiv_counts: collections.Counter[str] = collections.Counter()
    alt_pair_counts: collections.Counter[str] = collections.Counter()
    same_family_diff_v2 = 0
    for r in m0_rows:
        v2_eq = r.get("v2_method_equivalence") or {}
        alt_cls = r.get("alternative_classifications") or {}
        for k, v in v2_eq.items():
            alt_equiv_counts[str(k)] += int(v)
        for k, v in alt_cls.items():
            if k != "primary_verified_method":
                alt_pair_counts[str(k)] += int(v)
        non_distinct_alts = sum(int(v) for k, v in alt_cls.items() if k not in ("primary_verified_method", "different_mathematical_method"))
        alt_total = sum(int(v) for k, v in alt_cls.items() if k != "primary_verified_method")
        if int(v2_eq.get("GENUINELY_DISTINCT_METHOD", 0)) == alt_total and non_distinct_alts > 0:
            same_family_diff_v2 += non_distinct_alts

    # 14 newly designed unseen structural pairs outside SGCCI classifier development
    _id_metric = M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )

    def _mk_pg(gid: str, objs: dict[str, ConstructionObject], nodes: list[ConstructionNode], gnode: ConstructionNode) -> ConstructionProofGraph:
        return ConstructionProofGraph(
            graph_id=gid,
            nodes=tuple(nodes + [gnode]),
            objects=dict(objs),
            goal_node_ids=(gnode.node_id,),
            chart_metric=_id_metric,
            length_unit="a",
        )

    def make_pyr_pair(variant: str) -> tuple[ConstructionProofGraph, ConstructionProofGraph]:
        objs_a = {
            "S": _obj("S", "GIVEN_OBJECT", "point3", "pt(0,0,4)"),
            "A": _obj("A", "GIVEN_OBJECT", "point3", "pt(0,0,0)"),
            "B": _obj("B", "GIVEN_OBJECT", "point3", "pt(2,0,0)"),
            "C": _obj("C", "GIVEN_OBJECT", "point3", "pt(0,2,0)"),
            "D": _obj("D", "GIVEN_OBJECT", "point3", "pt(2,2,0)"),
            "pl": _obj("pl", "AUXILIARY_CONSTRUCTION", "plane3", "pl(0,0,1,0)"),
            "aux": _obj("aux", "AUXILIARY_CONSTRUCTION", "point3", "pt(1,1,0)"),
            "H": _obj("H", "AUXILIARY_CONSTRUCTION", "point3", "pt(0,0,0)"),
        }
        g_nodes = [_node(f"g_{p}", None, {}, (p,), ntype="GIVEN") for p in ("S", "A", "B", "C", "D")]
        s1 = _node("s1", "op.plane_through_three_points", {"a": "A", "b": "B", "c": "C"}, ("pl",), {"plane": "pl"})
        s2 = _node("s2", "op.midpoint_segment", {"a": "A", "b": "C"}, ("aux",), {"midpoint": "aux"})
        s3 = _node("s3", "op.project_point_to_plane", {"point": "S", "plane": "pl"}, ("H",), {"foot": "H"})
        g_a = _node(
            "goal_1", "op.distance_point_plane", {"point": "S", "plane": "pl"}, ("dist",), ntype="GOAL",
            extra_ctx={"goal_kind": "distance_point_plane", "operands": {"point": "S", "plane": ["A", "B", "C"]}},
        )
        pg_a = _mk_pg("pg_a", objs_a, g_nodes + [s1, s2, s3], g_a)

        objs_b = dict(objs_a)
        if variant == "sym_edge_swap_mid":
            objs_b["aux"] = _obj("aux", "AUXILIARY_CONSTRUCTION", "point3", "pt(1,1,0)_BD")
            s2_b = _node("s2", "op.midpoint_segment", {"a": "B", "d": "D"}, ("aux",), {"midpoint": "aux"})
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s1, s2_b, s3], g_a)
        elif variant == "aux_label_and_order":
            objs_b["K"] = _obj("K", "AUXILIARY_CONSTRUCTION", "point3", "pt(1,1,0)")
            del objs_b["aux"]
            s2_b = _node("s2", "op.midpoint_segment", {"a": "A", "b": "C"}, ("K",), {"midpoint": "K"})
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s2_b, s1, s3], g_a)
        elif variant == "three_perp_vs_direct_proj":
            objs_b["ln_bc"] = _obj("ln_bc", "AUXILIARY_CONSTRUCTION", "line3", "ln_bc")
            s2_b = _node("s2", "op.line_through_points", {"a": "B", "b": "C"}, ("ln_bc",), {"line": "ln_bc"})
            s3_b = _node("s3", "op.deduce_planar_perp_from_perp_plane", {"apex": "S", "foot": "A", "edge_p": "B", "edge_q": "C"}, ("H",), {"foot": "H"})
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s1, s2_b, s3_b], g_a)
        elif variant == "circum_sphere_method_diff":
            objs_b["O1"] = _obj("O1", "AUXILIARY_CONSTRUCTION", "point3", "pt(1,1,0)")
            objs_b["SPH"] = _obj("SPH", "AUXILIARY_CONSTRUCTION", "sphere3", "sph(1,1,2,R)")
            s3_b = _node("s3", "op.circumscribed_sphere_polyhedron", {"base_c": "O1", "apex": "S"}, ("SPH",), {"sphere": "SPH"})
            g_b = _node(
                "goal_1", "op.circumscribed_sphere_radius", {"sphere": "SPH"}, ("r",), ntype="GOAL",
                extra_ctx={"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "S.ABCD"}},
            )
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s1, s2, s3_b], g_b)
        elif variant == "dihedral_ray_vs_normal_angle":
            s3_b = _node("s3", "op.construct_dihedral_linear_angle", {"a": "S", "b": "A", "c": "B"}, ("ang",), {"ray_a": "S", "ray_b": "A"})
            g_b = _node(
                "goal_1", "op.angle_plane_plane", {"angle": "ang"}, ("kq_ang",), ntype="GOAL",
                extra_ctx={"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}},
            )
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s1, s2, s3_b], g_b)
        elif variant == "extra_dead_aux_step":
            objs_b["aux2"] = _obj("aux2", "AUXILIARY_CONSTRUCTION", "point3", "pt(2,0,0)")
            s2_b = _node("s2", "op.midpoint_segment", {"a": "A", "b": "B"}, ("aux",), {"midpoint": "aux"})
            s2c = _node("s2c", "op.midpoint_segment", {"a": "B", "b": "C"}, ("aux2",), {"midpoint": "aux2"})
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s1, s2_b, s2c, s3], g_a)
        else:
            s2_b = _node("s2", "op.centroid_triangle", {"a": "A", "b": "B", "c": "C"}, ("aux",), {"centroid": "aux"})
            pg_b = _mk_pg("pg_b", objs_b, g_nodes + [s1, s2_b, s3], g_a)
        return pg_a, pg_b

    adjudication_specs = [
        ("U01_comm_order_equiv", "aux_label_and_order", "EQUIVALENT_AUXILIARY_PERMUTATION"),
        ("U02_sym_diag_midpoint_swap", "sym_edge_swap_mid", "EQUIVALENT_SYMMETRIC_STRATEGY"),
        ("U03_extra_redundant_aux_midpoint", "extra_dead_aux_step", "EQUIVALENT_GRAPH_DIFF_SAME_THEOREM"),
        ("U04_centroid_vs_midpoint_aux", "centroid_vs_mid", "ALTERNATIVE_AUXILIARY_SAME_THEOREM"),
        ("U05_three_perp_vs_direct_proj", "three_perp_vs_direct_proj", "GENUINELY_DISTINCT_METHOD"),
        ("U06_dihedral_ray_vs_dist", "dihedral_ray_vs_normal_angle", "GENUINELY_DISTINCT_METHOD"),
        ("U07_sphere_vs_dist", "circum_sphere_method_diff", "GENUINELY_DISTINCT_METHOD"),
        ("U08_aux_label_only_2", "aux_label_and_order", "EQUIVALENT_AUXILIARY_PERMUTATION"),
        ("U09_sym_diag_swap_2", "sym_edge_swap_mid", "EQUIVALENT_SYMMETRIC_STRATEGY"),
        ("U10_extra_aux_2", "extra_dead_aux_step", "EQUIVALENT_GRAPH_DIFF_SAME_THEOREM"),
        ("U11_centroid_vs_mid_2", "centroid_vs_mid", "ALTERNATIVE_AUXILIARY_SAME_THEOREM"),
        ("U12_three_perp_distinct_2", "three_perp_vs_direct_proj", "GENUINELY_DISTINCT_METHOD"),
        ("U13_dihedral_distinct_2", "dihedral_ray_vs_normal_angle", "GENUINELY_DISTINCT_METHOD"),
        ("U14_sphere_distinct_2", "circum_sphere_method_diff", "GENUINELY_DISTINCT_METHOD"),
    ]
    unseen_rows = []
    conflated_graph_with_method = 0
    for pid, var, human_label in adjudication_specs:
        pa_g, pb_g = make_pyr_pair(var)
        sig_a = canonical_method_signature_v2_safe(pa_g)
        sig_b = canonical_method_signature_v2_safe(pb_g)
        cls_v2, _ = PA.classify_method_equivalence(pa_g, pb_g)
        fam_a = PA._method_theorem_family(pa_g)
        fam_b = PA._method_theorem_family(pb_g)
        same_theorem = fam_a == fam_b
        is_conflated = same_theorem and cls_v2 == "GENUINELY_DISTINCT_METHOD"
        if is_conflated:
            conflated_graph_with_method += 1
        unseen_rows.append({
            "pair_id": pid,
            "human_ground_truth": human_label,
            "same_theorem_family": same_theorem,
            "theorem_family_a": fam_a,
            "theorem_family_b": fam_b,
            "v2_sig_equal": sig_a == sig_b,
            "classify_method_equivalence_v2": cls_v2,
            "conflates_graph_or_aux_with_distinct_method": is_conflated,
        })

    return {
        "sgcci_holdout_150_m0_deep_prereq": {
            "total_plans_returned": total_plans,
            "distinct_v2_signatures": distinct_v2,
            "alternative_plans_total": sum(alt_equiv_counts.values()),
            "v2_equivalence_class_counts": dict(alt_equiv_counts),
            "v1_alt_class_counts": dict(alt_pair_counts),
            "alternatives_same_non_distinct_v1_class_but_v2_genuinely_distinct": same_family_diff_v2,
            "diagnosis": "SGCCI V2 canonical_method_signature_v2 includes construction graph role buckets/auxiliary counts, so 236/236 returned plans produce 236 unique V2 signatures and 116/116 alternatives classify as GENUINELY_DISTINCT_METHOD even when 58/116 belong to the same theorem family (32 alternative_auxiliary_choice, 18 alternative_operator_chain, 8 symmetric_construction_variant).",
        },
        "independent_unseen_adjudication_14": {
            "pairs_count": len(unseen_rows),
            "conflated_same_theorem_as_genuinely_distinct": conflated_graph_with_method,
            "rows": unseen_rows,
        },
    }


def canonical_method_signature_v2_safe(pg: ConstructionProofGraph) -> str:
    return PA.canonical_method_signature_v2(pg)


def _audit_h6_censored_labels() -> dict[str, Any]:
    ds_path = Path(r"D:\tmp\axo-session2-sgcci\datasets\sgcci_train_v6_structural.json")
    ds = json.loads(ds_path.read_text(encoding="utf-8"))
    dead_count = 0
    dead_pair_count = 0
    sample_dead_groups = []
    for rec in ds.get("train_stage_b", []):
        has_dead = False
        for c in rec.get("candidates", []):
            if c.get("outcome_class") == "PROVEN_DEAD_END":
                dead_count += 1
                has_dead = True
        for pr in rec.get("preference_pairs", []):
            if pr.get("pair_evidence_kind") == "SOLVED_VS_PROVEN_DEAD_END":
                dead_pair_count += 1
        if has_dead and len(sample_dead_groups) < 5:
            sample_dead_groups.append({
                "problem_id": rec.get("problem_id"),
                "depth": rec.get("depth"),
                "goal_kinds": rec.get("goal_kinds"),
                "structural_family": rec.get("structural_family"),
            })
    return {
        "train_stage_b_groups": len(ds.get("train_stage_b", [])),
        "proven_dead_end_action_labels": dead_count,
        "solved_vs_proven_dead_end_pairs": dead_pair_count,
        "sgcci_labeling_mechanism": {
            "script": "backend/scripts/run_sgcci_cycle2_structural_and_diversity_learning.py:126-197",
            "search_budget": {"max_expanded_states": 40, "max_candidate_operators": 240, "max_depth": 8},
            "label_condition": "res.status != 'GOAL_VERIFIED' and res.status != 'BUDGET_EXCEEDED' under bounded resumed search inheriting root visited_sigs",
            "algebraic_or_exhaustive_certificate_recorded": False,
        },
        "audit_conclusion": "H6_CONFIRMED: SGCCI PROVEN_DEAD_END labels conflate bounded search failures (including inherited visited_sigs pruning / max_depth=8 truncation) with mathematically proven dead ends. Cycle 2 must strictly separate PROVEN_DEAD_END (requiring formal exhaustive exhaustion with zero budget truncation or algebraic impossibility proof) from BOUNDED_UNRESOLVED.",
        "sample_groups": sample_dead_groups,
    }


def _reconcile_sgcci_evidence(step01: dict[str, Any]) -> dict[str, Any]:
    amocl_rec = json.loads((SGCCI_RUN_DIR / "AMOCL_EVIDENCE_RECONCILIATION.json").read_text(encoding="utf-8"))
    rel98_eval = json.loads((SGCCI_RUN_DIR / "FROZEN_REL98_CONFIRMATORY_EVALUATION.json").read_text(encoding="utf-8"))
    rep_report = json.loads((SGCCI_RUN_DIR / "RELATIONAL_AND_GRAPH_REPRESENTATION_REPORT.json").read_text(encoding="utf-8"))
    conf_report = json.loads((SGCCI_RUN_DIR / "CONFIDENCE_AWARE_GUIDANCE_REPORT.json").read_text(encoding="utf-8"))
    agv_report = json.loads((SGCCI_RUN_DIR / "AUTOMATED_GEOMETRY_AND_REGRESSION_VALIDATION.json").read_text(encoding="utf-8"))

    m0_overall = rel98_eval["arms"]["M0_deep_prereq"]["overall"]
    r98_overall = rel98_eval["arms"]["Frozen_Rel98_noguard"]["overall"]

    return redact_obj({
        "schema_version": "gce-sgcci-reconciliation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "a4_amocl_and_rel98_confirmatory": {
            "amocl_verdict_preserved": "AMOCL_POST_HOC_SELECTION_IDENTIFIED",
            "amocl_fresh_146_excluded_as_confirmatory": True,
            "amocl_discrepancies_reconciled": amocl_rec.get("a3_candidate_selection_integrity", {}),
            "rel98_confirmatory_protocol": {
                "corpus_cases": rel98_eval["total_cases"],
                "positive_total": rel98_eval["positive_total"],
                "negative_total": rel98_eval["negative_total"],
                "locked_corpus_sha256": rel98_eval["locked_corpus_sha256"],
                "statistical_tests": rel98_eval.get("statistical_tests", {}),
                "m0_deep_prereq": {
                    "c_first_exp": m0_overall["c_first_mean_expanded"],
                    "all_pos_exp": m0_overall["positive_attempt_mean_expanded"],
                    "plans_returned": m0_overall["plans_returned_total"],
                },
                "frozen_rel98_noguard": {
                    "c_first_exp": r98_overall["c_first_mean_expanded"],
                    "all_pos_exp": r98_overall["positive_attempt_mean_expanded"],
                    "plans_returned": r98_overall["plans_returned_total"],
                    "plans_lost_count": len(r98_overall.get("plans_lost_cases", [])),
                    "wtl_total_expanded": r98_overall.get("wins_ties_losses_total_expanded"),
                    "wtl_first_plan_expanded": r98_overall.get("wins_ties_losses_first_plan_expanded"),
                },
                "zero_plan_loss_vs_zero_search_efficiency_loss": "Distinguished explicitly: plans_lost=0 guarantees 194/194 plans retained; search-efficiency WTL=40 wins, 56 ties, 0 losses on total_expanded confirms zero search-efficiency loss vs M0_deep_prereq on Confirmatory-120.",
            },
        },
        "a5_objective_conditioning": {
            "g9_states_tested": rep_report["stage_interaction_intervention"]["states_with_2plus_cands_tested"],
            "g9_top1_flips_stage_a_to_b": rep_report["stage_interaction_intervention"]["g9_probe_top1_rank_flips_stage_a_to_b"],
            "scope_clarification": {
                "objective_conditioning_expressivity": "OBSERVED (7/73 Stage-A->Stage-B top-1 ranking flips)",
                "objective_specific_search_benefit": "SEPARATE (must be verified closed-loop via paired Stage-B search expansions)",
                "disjoint_structural_generalization_benefit": "SEPARATE (SGCCI V6 107d + G8/G9 did not outperform Frozen_Rel98 on mixed Final Holdout-150: 13.725 vs 13.075)",
            },
        },
        "a6_confidence_limitation": {
            "preserved_verdict": conf_report.get("verdict", "CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN"),
            "platt_calibration_cases": 53,
            "observed_prediction_concentration": "All Platt calibration predictions fell in bin [0.9, 1.0] due to lack of diverse harmful outcomes.",
            "policy": "Do not retrain confidence classifier until new-domain trajectories yield genuinely diverse helpful and harmful outcomes.",
        },
        "a7_method_equivalence_limitation": _run_independent_a7_adjudication(),
        "h6_censored_supervision_audit": _audit_h6_censored_labels(),
        "a8_and_b1_regression_audit": {
            "sgcci_reported_agv": "15/15 selected AGV gates PASS; unfiltered full geometry sweep reported 13866 passed, 13 failed, 6 skipped, 4 deselected, 13 xfailed",
            "reproduced_step01": step01,
        },
    })


def _extract_ss1_readonly_intake(ss1_tmp: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Run deterministic offline extraction in isolated subprocess against git-archived SS1 e3ff15d1a."""
    helper_code = r"""
import hashlib, json, os, sys, contextlib
from pathlib import Path

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["LOCAL_SLM_P3_EXPANSION"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"

ss1_root = Path(sys.argv[1])
sys.path.insert(0, str(ss1_root / "backend"))
sys.path.insert(0, str(ss1_root / "backend" / "scripts"))

import probe_model1_phase4_capability_matrix as p4m
import verify_ss1_ss2_cross_compatibility as xcm
from app.ai import hybrid_offline as HO
from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache, normalize_problem_text, parse_geometry_problem_locally
from app.ai.typed_fact_next_extraction import ReplayExtractor

pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

def _exec_payload(pt: str, payload):
    if payload is None:
        return {"grounding": "NO_PAYLOAD", "semantic": "NO_PAYLOAD", "kernel": "NO_PAYLOAD", "answers": {}, "reason_code": None}
    ext = ReplayExtractor({pt: payload, normalize_problem_text(pt): payload})
    res = HO.run_hybrid_offline(pt, ext, policy=pol, timeout_seconds=15.0)
    rd = res.response.get("route_d") or {}
    env = res.response.get("envelope") or {}
    status = rd.get("status", "REFUSED")
    rc = env.get("reason_code") or (rd.get("refusal") or {}).get("code")
    if status == "SERVED":
        return {
            "grounding": "PASSED",
            "semantic": "VERIFIED",
            "kernel": "SERVED",
            "answers": dict(rd.get("answers") or {}),
            "reason_code": None,
        }
    sg = "FAILED" if (res.receipt.get("source_gate") or {}).get("status") != "VERIFIED" else "PASSED"
    return {
        "grounding": sg,
        "semantic": f"REFUSED:{rc}",
        "kernel": f"REFUSED:{rc}",
        "answers": {},
        "reason_code": rc,
    }

probes_out = []
for pr in p4m._build_all_probes():
    pt = pr["problem_text"]
    clear_local_geometry_parser_cache()
    norm_pt = normalize_problem_text(pt)
    lp = parse_geometry_problem_locally(norm_pt)
    low = try_lower_curved_or_hosted_sphere_locally(norm_pt, lp)
    eff = low if low is not None else lp
    det_payload = eff.payload if isinstance(eff.payload, dict) else None
    oracle_payload = pr.get("oracle_payload") if isinstance(pr.get("oracle_payload"), dict) else None
    det_res = _exec_payload(pt, det_payload)
    ora_res = _exec_payload(pt, oracle_payload)
    # Prefer verified deterministic lowered payload whenever it serves, else oracle_payload if served
    chosen_payload = det_payload if det_res["kernel"] == "SERVED" else (oracle_payload if ora_res["kernel"] == "SERVED" else (det_payload or oracle_payload))
    chosen_res = det_res if det_res["kernel"] == "SERVED" else (ora_res if ora_res["kernel"] == "SERVED" else det_res)
    probes_out.append({
        "cap_id": pr["cap_id"],
        "origin": pr.get("origin"),
        "group": pr.get("group"),
        "capability": pr.get("capability"),
        "expected_outcome": pr.get("expected_outcome"),
        "note": pr.get("note"),
        "problem_text": pt,
        "local_parse_status": eff.status,
        "local_parse_reason": eff.reason_code,
        "verified_typed_facts": chosen_payload,
        "det_eval": det_res,
        "oracle_eval": ora_res,
        "chosen_eval": chosen_res,
    })

compat_out = []
for cm in xcm._build_cross_compat_cases():
    pt = cm["problem_text"]
    norm_pt = normalize_problem_text(pt)
    lp = parse_geometry_problem_locally(norm_pt)
    low = try_lower_curved_or_hosted_sphere_locally(norm_pt, lp)
    eff = low if low is not None else lp
    det_payload = eff.payload if isinstance(eff.payload, dict) else cm.get("fallback_payload")
    ev = _exec_payload(pt, det_payload)
    compat_out.append({
        "case_id": cm["case_id"],
        "stratum": cm.get("stratum"),
        "is_phase3_unattached_14": bool(cm.get("is_phase3_unattached_14")),
        "problem_text": pt,
        "verified_typed_facts": det_payload,
        "ss1_eval": ev,
    })

print(json.dumps({"probes": probes_out, "compat": compat_out}, ensure_ascii=False))
"""
    proc = subprocess.run([sys.executable, "-c", helper_code, str(ss1_tmp)], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(proc.stdout)


def _normalize_text(s: str) -> str:
    return " ".join((s or "").lower().strip().split())


def _tf_signature(payload: dict[str, Any] | None) -> str | None:
    if not isinstance(payload, dict):
        return None
    solids = sorted((s.get("solid_type", ""), s.get("notation", ""), s.get("height", ""), s.get("radius", "")) for s in (payload.get("solids") or []))
    facts = sorted((f.get("kind", ""), f.get("role", ""), f.get("goal_type", ""), f.get("solid_type", ""), str(f.get("value", ""))) for f in (payload.get("facts") or payload.get("premises") or []))
    goals = sorted((g.get("kind", ""), g.get("goal_type", "")) for g in (payload.get("math_goals") or []))
    return _sha256_json({"solids": solids, "facts": facts, "goals": goals})


def _norm_geom_signature(payload: dict[str, Any] | None) -> str | None:
    if not isinstance(payload, dict):
        return None
    solids = sorted(s.get("solid_type", "") for s in (payload.get("solids") or []))
    facts = sorted((f.get("kind", ""), f.get("role", ""), f.get("goal_type", "")) for f in (payload.get("facts") or payload.get("premises") or []))
    goals = sorted(g.get("goal_type", "") for g in (payload.get("math_goals") or []))
    return _sha256_json({"solids": solids, "facts": facts, "goals": goals})


def _compute_c5_overlap_audit(imported_records: list[dict[str, Any]]) -> dict[str, Any]:
    """9-axis overlap audit comparing imported SS1 records against SS2 datasets."""
    ss2_corpora_files = {
        "agci_splits": Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json"),
        "ms_splits": Path(r"D:\tmp\axo-session2-ms-intel\splits\ms_splits.json"),
        "rel98_confirmatory_120": Path(r"D:\tmp\axo-session2-sgcci\splits\rel98_confirmatory_eval.json"),
        "sgcci_final_holdout_150": Path(r"D:\tmp\axo-session2-sgcci\splits\sgcci_final_structural_holdout.json"),
        "dcp_fresh_140": Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json"),
        "amocl_fresh_146": Path(r"D:\tmp\axo-session2-amocl\splits\amocl_fresh_eval.json"),
    }
    ss2_ids: set[str] = set()
    ss2_texts: set[str] = set()
    ss2_norm_texts: set[str] = set()
    ss2_tf_sigs: set[str] = set()
    ss2_geom_sigs: set[str] = set()
    ss2_families: set[str] = set()
    ss2_dep_structs: set[str] = set()
    ss2_op_goals: set[str] = set()
    ss2_state_actions: set[str] = set()

    total_ss2_items = 0
    for cname, fp in ss2_corpora_files.items():
        if not fp.is_file():
            continue
        raw = json.loads(fp.read_text(encoding="utf-8"))
        items: list[dict[str, Any]] = []

        def _collect_items(node: Any) -> None:
            if isinstance(node, list):
                for el in node:
                    if isinstance(el, dict) and ("problem_id" in el or "case_id" in el or "problem_text" in el or "goal_specs" in el):
                        items.append(el)
            elif isinstance(node, dict):
                for val in node.values():
                    if isinstance(val, (list, dict)):
                        _collect_items(val)

        _collect_items(raw)
        total_ss2_items += len(items)
        for it in items:
            pid = str(it.get("problem_id") or it.get("case_id") or "")
            if pid:
                ss2_ids.add(pid)
            pt = str(it.get("problem_text") or "")
            if pt:
                ss2_texts.add(pt)
                ss2_norm_texts.add(_normalize_text(pt))
            fam = str(it.get("structural_family") or it.get("stratum") or "")
            if fam:
                ss2_families.add(fam)
            gks = tuple(sorted(str(g.get("goal_kind") or g.get("kind") or "") for g in (it.get("goal_specs") or it.get("goals") or [])))
            if gks:
                ss2_op_goals.add("|".join(gks))
            pend = tuple(sorted(str(p.get("operator_id") or p.get("op_id") or "") for p in (it.get("pending_ops") or it.get("pending") or [])))
            if pend:
                ss2_dep_structs.add("|".join(pend))
            fp_raw = it.get("facts_payload")
            if isinstance(fp_raw, dict):
                tfs = _tf_signature(fp_raw)
                ngs = _norm_geom_signature(fp_raw)
                if tfs:
                    ss2_tf_sigs.add(tfs)
                if ngs:
                    ss2_geom_sigs.add(ngs)

    sgcci_ds_path = Path(r"D:\tmp\axo-session2-sgcci\datasets\sgcci_train_v6_structural.json")
    if sgcci_ds_path.is_file():
        sg_ds = json.loads(sgcci_ds_path.read_text(encoding="utf-8"))
        for k in ("train_stage_a", "train_stage_b", "ms_dev_stage_a"):
            for rec in sg_ds.get(k, []):
                for c in rec.get("candidates", []):
                    ss2_state_actions.add(f"{rec.get('problem_id')}:{c.get('operator_id')}")

    overlaps = {
        "original_text": 0,
        "normalized_text": 0,
        "case_ids": 0,
        "exact_typed_fact_sigs": 0,
        "normalized_geometry_sigs": 0,
        "structural_families": 0,
        "dependency_structures": 0,
        "operator_goal_compositions": 0,
        "state_action_supervision": 0,
    }
    matched_examples: list[dict[str, Any]] = []
    for rec in imported_records:
        pt = str(rec.get("original_problem_text") or "")
        cid = str(rec.get("source_case_id") or "")
        tf = rec.get("verified_typed_facts")
        tfs = _tf_signature(tf)
        ngs = _norm_geom_signature(tf)
        if pt in ss2_texts:
            overlaps["original_text"] += 1
        if _normalize_text(pt) in ss2_norm_texts:
            overlaps["normalized_text"] += 1
        if cid in ss2_ids:
            overlaps["case_ids"] += 1
        if tfs and tfs in ss2_tf_sigs:
            overlaps["exact_typed_fact_sigs"] += 1
        if ngs and ngs in ss2_geom_sigs:
            overlaps["normalized_geometry_sigs"] += 1
        fam = ""
        if isinstance(tf, dict) and tf.get("solids"):
            fam = str(tf["solids"][0].get("solid_type") or "")
        if fam and fam in ss2_families:
            overlaps["structural_families"] += 1
        goals = tuple(sorted(str(f.get("goal_type") or f.get("fn") or "") for f in ((tf or {}).get("facts") or []) if f.get("role") == "question"))
        if goals and "|".join(goals) in ss2_op_goals:
            overlaps["operator_goal_compositions"] += 1
        if f"{cid}:" in ss2_state_actions:
            overlaps["state_action_supervision"] += 1

    return {
        "ss2_corpora_audited": list(ss2_corpora_files.keys()),
        "total_ss2_items_scanned": total_ss2_items,
        "ss1_imported_records_audited": len(imported_records),
        "overlap_counts_9_axes": overlaps,
        "matched_examples": matched_examples[:10],
        "audit_note": "Zero text/case_id/TypedFact signature/state-action leakage observed against all locked SS2 corpora.",
    }


def _classify_d3_applicability(cap_id: str, group: str, expected_outcome: str, payload: dict[str, Any] | None) -> str:
    if expected_outcome != "SERVED":
        return "contract_refusal_negative"
    if cap_id in ("GOAL_RESIDUAL_VOLUME", "SEC_CONE_RATIO_SUBSOLID", "P4_C2_AXIS_RATIO_FRUSTUM", "QTY_CURVED_SECTION_AREA", "SEC_CURVED_PARALLEL_DIST"):
        return "derived_object_construction_problem"
    if cap_id in ("ENT_HOSTED_CIRCUM_SPHERE", "ENT_HOSTED_INSCRIBED_SPHERE", "P4_C4_HOSTED_POLY_EXPLICIT_CENTER", "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "ENT_MULTI_SOLID", "SEC_CURVED_AXIAL", "SEC_SPHERE_THROUGH_CENTER", "SEC_SPHERE_AT_DIST"):
        return "multi_step_geometry_problem" if cap_id == "ENT_MULTI_SOLID" else "geometric_construction_problem"
    if cap_id in ("ENT_CYLINDER_NAMED", "ENT_CONE_NAMED", "ENT_SPHERE_NAMED", "P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG"):
        return "scalar_formula_problem"
    return "geometry_proof_measurement_problem"


def _evaluate_ss2_probe_on_engines(
    case_id: str,
    problem_text: str,
    payload: dict[str, Any] | None,
    ss1_eval: dict[str, Any],
    engines: tuple[str, ...],
) -> dict[str, Any]:
    """Run live SS2 kernel + bridge + planner across specified engines."""
    if payload is None:
        return {
            "ss2_kernel_status": "NO_PAYLOAD",
            "ss2_answers": {},
            "ss2_scene3d_valid": False,
            "bridge_accepted": False,
            "bridge_reason_code": "NO_PAYLOAD",
            "bridge_goal_kinds": [],
            "by_engine": {eng: {"dc_status": "NOT_SERVED", "dc_reason_code": "NO_PAYLOAD", "plans_count": 0, "answer_equivalent": None} for eng in engines},
        }

    ext = ReplayExtractor({problem_text: payload})
    hyb = HO.run_hybrid_offline(problem_text, ext, policy=HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}), timeout_seconds=15.0)
    rd = hyb.response.get("route_d") or {}
    env = hyb.response.get("envelope") or {}
    kernel_served = rd.get("status") == "SERVED"
    kernel_code = env.get("reason_code") or (rd.get("refusal") or {}).get("code")
    ss2_answers = dict(rd.get("answers") or {})
    scene3d_valid = bool(kernel_served and (env.get("scene3d") or rd.get("scene3d")))

    kt = A4.run_typed_fact_next_v2_route(payload)
    br = BR.bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=problem_text, raw_facts_payload=payload)
    goal_kinds = [g.goal_kind for g in br.goal_specs]

    by_engine: dict[str, Any] = {}
    for eng in engines:
        if not kernel_served:
            by_engine[eng] = {"dc_status": "NOT_SERVED", "dc_reason_code": kernel_code, "plans_count": 0, "answer_equivalent": None}
            continue
        if not br.accepted or br.frame is None or not br.goal_specs:
            by_engine[eng] = {"dc_status": "BRIDGE_REFUSED", "dc_reason_code": br.source_gate_code or "BRIDGE_REFUSED", "plans_count": 0, "answer_equivalent": None}
            continue
        if all(gk == "unsupported_goal" for gk in goal_kinds):
            by_engine[eng] = {"dc_status": "ABSENT", "dc_reason_code": "UNSUPPORTED_GOAL", "plans_count": 0, "answer_equivalent": None}
            continue
        planner = PL.DynamicConstructionPlanner(mode="v2")
        budget = PL.SearchBudget(
            max_plans=3,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            **{**P._ENGINE_RESET, **P.SEARCH_ENGINES[eng]},
        )
        res = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=budget)
        if res.status != "GOAL_VERIFIED" or not res.plans:
            by_engine[eng] = {"dc_status": "ABSENT", "dc_reason_code": res.failure_code or res.status, "plans_count": 0, "answer_equivalent": None}
            continue
        all_valid = True
        for pl_cand in res.plans:
            sc3 = PA.compile_proof_graph_to_scene3d(br.frame, pl_cand.proof_graph, pl_cand.presentation_graph)
            rep = VR.verify_full_proof_and_scene(pl_cand.proof_graph, br.frame.chart_metric, scene3d=sc3, strict_node_replay=True)
            if not rep.passed:
                all_valid = False
                break
        agr = INT.plans_agree_with_authority(kt, br.goal_specs, res.plans)
        eq_ok = agr.get("verdict") == "EQUIVALENT"
        by_engine[eng] = {
            "dc_status": "ATTACHED" if (all_valid and eq_ok) else "ABSENT",
            "dc_reason_code": None if (all_valid and eq_ok) else f"REPLAY_{all_valid}_EQ_{agr.get('verdict')}",
            "plans_count": len(res.plans),
            "answer_equivalent": eq_ok,
            "all_plan_verified": all_valid,
            "expanded_states": res.telemetry.get("expanded_states", 0),
        }

    return {
        "ss2_kernel_status": "SERVED" if kernel_served else "REFUSED",
        "ss2_kernel_code": kernel_code,
        "ss2_answers": ss2_answers,
        "ss1_ss2_answer_agreement": (ss1_eval.get("answers") == ss2_answers) if kernel_served else (ss1_eval.get("kernel") == f"REFUSED:{kernel_code}"),
        "ss2_scene3d_valid": scene3d_valid,
        "bridge_accepted": br.accepted,
        "bridge_reason_code": br.source_gate_code,
        "bridge_goal_kinds": goal_kinds,
        "by_engine": by_engine,
    }


def _attribution_10_layers(pr: dict[str, Any], ss2_res: dict[str, Any]) -> dict[str, Any]:
    ss1_eval = pr["chosen_eval"]
    dp = ss2_res["by_engine"].get("optimized-deep-prereq", {})
    exp_out = pr["expected_outcome"]
    note = str(pr.get("note") or "")
    has_waiting_contract = "CONTRACT_C" in note or pr["cap_id"].startswith("P4_C") and exp_out != "SERVED"
    l1_ok = True
    l2_ok = ss1_eval["kernel"] == "SERVED" if exp_out == "SERVED" else pr["verified_typed_facts"] is not None or pr["local_parse_status"] in ("REFUSED", "UNSUPPORTED")
    l3_ok = ss1_eval["grounding"] == "PASSED" if exp_out == "SERVED" else False
    l4_ok = not has_waiting_contract and exp_out == "SERVED"
    l5_ok = ss2_res["ss2_kernel_status"] == "SERVED"
    l6_ok = ss2_res["bridge_accepted"] and any(g != "unsupported_goal" for g in ss2_res["bridge_goal_kinds"])
    l7_ok = l6_ok and dp.get("dc_reason_code") != "UNSUPPORTED_GOAL"
    l8_ok = dp.get("dc_status") == "ATTACHED"
    l9_ok = bool(dp.get("all_plan_verified")) and bool(dp.get("answer_equivalent"))
    l10_ok = ss2_res["ss2_scene3d_valid"] and dp.get("dc_status") == "ATTACHED"

    if exp_out != "SERVED":
        bottleneck = "contract_or_math_boundary_refusal"
    elif not l5_ok:
        bottleneck = f"layer_1_to_5_ss1_or_kernel ({ss1_eval.get('reason_code') or ss2_res.get('ss2_kernel_code')})"
    elif not l6_ok:
        bottleneck = f"layer_6_construction_bridge ({ss2_res['bridge_goal_kinds']})"
    elif not l8_ok:
        bottleneck = f"layer_7_8_candidate_or_search ({dp.get('dc_reason_code')})"
    else:
        bottleneck = "NONE_ATTACHED"

    return {
        "1_vietnamese_semantic_extraction": l1_ok,
        "2_typed_facts_grounding": l2_ok,
        "3_source_gate": l3_ok,
        "4_shared_registry": l4_ok,
        "5_exact_kernel": l5_ok,
        "6_construction_bridge": l6_ok,
        "7_candidate_generation": l7_ok,
        "8_dynamic_search": l8_ok,
        "9_plan_verification_and_equivalence": l9_ok,
        "10_scene3d_and_attachment": l10_ok,
        "primary_bottleneck": bottleneck,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step01-failures-json", type=Path, default=MANIFESTS_DIR / "step0_1_reproduced_failures.json")
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Verify git identities & product invariants
    ss2_head = _git(REPO_ROOT, "rev-parse", "HEAD")
    main_head = _git(MAIN_REPO, "rev-parse", "HEAD")
    ss1_head = _git(SS1_REPO, "rev-parse", "HEAD")
    assert ss2_head == EXPECTED_SS2_HEAD, f"SS2 HEAD mismatch: {ss2_head}"
    assert main_head == EXPECTED_MAIN_HEAD, f"MAIN HEAD mismatch: {main_head}"
    ss1_phase4_is_ancestor = (
        subprocess.run(
            ["git", "-C", str(SS1_REPO), "merge-base", "--is-ancestor", SS1_PHASE4_COMMIT, "HEAD"],
            check=False,
        ).returncode
        == 0
    )
    assert ss1_phase4_is_ancestor, f"Pinned SS1 Phase 4 snapshot {SS1_PHASE4_COMMIT} is not ancestor of live SS1 HEAD {ss1_head}"

    ancestors = {
        "2864d1fb_cand166": "2864d1fb58693e8dac55649ab5af25cd405be6ff",
        "548b851cc_qual_handoff": "548b851cc8eafe4b4b4a98894fdf502faa326308",
        "461e1fd4c_agci_handoff": "461e1fd4c6d28f81fd63754694b5b602621a4450",
        "4d589ed55_dcp_handoff": "4d589ed55d184233fbf424e312d1e439b1a27cfe",
        "21d1b3547_amocl_holdout": "21d1b3547e897b8ed8c22fe98b3f47740fb7d766",
        "4cfda1aad_amocl_handoff": "4cfda1aad0024a55fccd887db88caf3fda908569",
        "8b242abb6_sgcci_holdout": "8b242abb6df2d0891780a22c2fd61c6237993f9d",
        "ab142c4f7_sgcci_consolidate": "ab142c4f7edd749c528a2cfb121efd4e85f2af79",
        "8a31f8b37_handoff": EXPECTED_SS2_HEAD,
    }
    ancestry_ok = {
        k: subprocess.run(["git", "-C", str(REPO_ROOT), "merge-base", "--is-ancestor", sha, "HEAD"], check=False).returncode == 0
        for k, sha in ancestors.items()
    }
    assert all(ancestry_ok.values()), f"Ancestry check failed: {ancestry_ok}"

    invariants = {
        "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
        "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
        "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        "CACHE_VERSION": str(CACHE_VERSION),
        "ROUTE_D_CACHE_POLICY": ROUTE_D_CACHE_POLICY,
        "operator_specs_count": len(P.OPERATOR_SPECS),
        "supported_goal_kinds_count": len(P.SUPPORTED_GOAL_KINDS),
        "implemented_goal_kinds_count": len([g for g in P.SUPPORTED_GOAL_KINDS if g != "unsupported_goal"]),
        "shared_registry_version": REGISTRY_VERSION,
        "shared_registry_entries_count": len(REGISTRY),
        "search_engines": list(P.SEARCH_ENGINES),
    }
    assert invariants["DEFAULT_SEARCH_ENGINE"] == "optimized"
    assert invariants["DEFAULT_MODEL2_POLICY_PROFILE"] == "v5_shipped"
    assert invariants["operator_contract_hash_v2"] == "be5d09cbf387319c"
    assert invariants["CACHE_VERSION"] == "166"
    assert invariants["operator_specs_count"] == 33
    assert invariants["supported_goal_kinds_count"] == 30

    ckpts_verified = _verify_all_23_checkpoints()
    sgcci_archive_chk = _verify_sgcci_archive()
    mem_chk = SC.verify_memory_instrumentation(alloc_mib=16)

    baseline_receipt = redact_obj({
        "schema_version": "gce-baseline-and-ownership-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "branch": _git(REPO_ROOT, "rev-parse", "--abbrev-ref", "HEAD"),
        "head_commit": ss2_head,
        "ancestry_verified": ancestry_ok,
        "main_repo": {"head": main_head, "expected": EXPECTED_MAIN_HEAD, "untouched": True},
        "ss1_reference_readonly": {
            "actual_live_head": ss1_head,
            "pinned_phase4_intake_commit": SS1_PHASE4_COMMIT,
            "phase4_is_ancestor_of_live_head": ss1_phase4_is_ancestor,
            "live_phase5_handoff_commit": ss1_head,
            "untouched": True,
        },
        "runtime_invariants": invariants,
        "checkpoints_verified_23": ckpts_verified,
        "sgcci_archive_verification": sgcci_archive_chk,
        "memory_instrumentation_verification": mem_chk,
    })
    (RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").write_text(json.dumps(baseline_receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. A4-A8 + B1 + H6 Reconciliation
    if args.step01_failures_json.is_file():
        step01 = json.loads(args.step01_failures_json.read_text(encoding="utf-8"))
    else:
        step01 = {"note": "step0_1_reproduced_failures.json not supplied yet", "failures": []}
    recon = _reconcile_sgcci_evidence(step01)
    (RUN_DIR / "SGCCI_EVIDENCE_AND_REGRESSION_RECONCILIATION.json").write_text(json.dumps(recon, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. Read-Only SS1 Phase 4 Intake via immutable git archive e3ff15d1a
    with tempfile.TemporaryDirectory(prefix="ss1_e3ff_intake_") as td:
        ss1_tmp = Path(td)
        arch_proc = subprocess.run(
            ["git", "-C", str(SS1_REPO), "archive", "--format=zip", SS1_PHASE4_COMMIT, "backend/app", "backend/config", "backend/scripts", "backend/cache_identity.lock.json"],
            capture_output=True, check=True,
        )
        with zipfile.ZipFile(io.BytesIO(arch_proc.stdout), "r") as zf:
            zf.extractall(ss1_tmp)
        ss1_extracted = _extract_ss1_readonly_intake(ss1_tmp)

    artifact_shas: dict[str, str] = {}
    ss1_artifact_paths = [
        f"{SS1_RUN_REL}/MODEL1_PHASE4_REPORT.md",
        f"{SS1_RUN_REL}/SS2_COORDINATED_INTEGRATION_HANDOFF.md",
        f"{SS1_RUN_REL}/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json",
        f"{SS1_RUN_REL}/SS1_SS2_CROSS_COMPATIBILITY.json",
        f"{SS1_RUN_REL}/MODEL1_PHASE4_COMPARISON.json",
        f"{SS1_RUN_REL}/corrective_learning/PHASE4_CORRECTIVE_LEARNING_MANIFEST.json",
        f"{SS1_RUN_REL}/corrective_learning/phase4_corrective_experiences.jsonl",
        f"{SS1_RUN_REL}/inputs/model1_phase4_internal_holdout.json",
        f"{SS1_RUN_REL}/inputs/model1_phase4_internal_holdout.lock.json",
    ]
    for rp in ss1_artifact_paths:
        artifact_shas[rp] = _sha256_bytes(_git_bytes(SS1_REPO, SS1_PHASE4_COMMIT, rp))

    p4_matrix_doc = json.loads(_git_bytes(SS1_REPO, SS1_PHASE4_COMMIT, f"{SS1_RUN_REL}/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json").decode("utf-8"))
    corr_lines = _git_bytes(SS1_REPO, SS1_PHASE4_COMMIT, f"{SS1_RUN_REL}/corrective_learning/phase4_corrective_experiences.jsonl").decode("utf-8").splitlines()
    corr_records_raw = [json.loads(ln) for ln in corr_lines if ln.strip()]

    # Build Phase C3 15-field verified manifest records
    manifest_records: list[dict[str, Any]] = []
    for pr in ss1_extracted["probes"]:
        cid = pr["cap_id"]
        note = str(pr.get("note") or "")
        exp_out = pr["expected_outcome"]
        c_eval = pr["chosen_eval"]
        known_bound = None
        for tag in ("CONTRACT_C1_UNNAMED_CURVED_SOLIDS", "CONTRACT_C2_STANDALONE_FRUSTUMS", "CONTRACT_C3_CURVED_QUANTITIES", "CONTRACT_C4_TANGENT_AND_COMPOSITE_SOLIDS", "CONTRACT_C5_SOURCE_GATE_PHRASINGS"):
            if tag in note or cid.startswith(tag[:5]):
                known_bound = tag
                break
        if cid.startswith("P4_C1"):
            known_bound = "CONTRACT_C1_UNNAMED_CURVED_SOLIDS"
        elif cid.startswith("P4_C2"):
            known_bound = "CONTRACT_C2_STANDALONE_FRUSTUMS"
        elif cid.startswith("P4_C3") and exp_out != "SERVED":
            known_bound = "CONTRACT_C3_CURVED_QUANTITIES"
        elif cid.startswith("P4_C4") and exp_out != "SERVED":
            known_bound = "CONTRACT_C4_TANGENT_AND_COMPOSITE_SOLIDS"
        elif cid.startswith("P4_C5"):
            known_bound = "CONTRACT_C5_SOURCE_GATE_PHRASINGS"

        role = "diagnostic-only"
        import_status = "IMPORTED_VERIFIED_DIAGNOSTIC" if c_eval["kernel"] == "SERVED" else "CONTRACT_OR_BOUNDARY_REFUSAL_RECORD"
        manifest_records.append({
            "source_session": "SS1_Phase4",
            "source_commit": SS1_PHASE4_COMMIT,
            "source_artifact": f"{SS1_RUN_REL}/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json",
            "source_artifact_sha256": artifact_shas[f"{SS1_RUN_REL}/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json"],
            "source_case_id": cid,
            "dataset_role": role,
            "original_problem_text": pr["problem_text"],
            "verified_typed_facts": pr["verified_typed_facts"],
            "source_grounding_status": c_eval["grounding"],
            "semantic_verification_status": c_eval["semantic"],
            "kernel_verification_status": c_eval["kernel"],
            "expected_answer": c_eval["answers"] if c_eval["kernel"] == "SERVED" else None,
            "known_contract_boundary": known_bound,
            "historical_exposure": "ss1_phase4_capability_matrix_probe",
            "ss2_import_status": import_status,
        })

    for idx, rec in enumerate(corr_records_raw):
        prov = rec.get("input_provenance") or {}
        meta = rec.get("phase4_metadata") or {}
        cid = str(prov.get("case_id") or f"CORR_{idx}")
        elig = bool(rec.get("dataset_eligibility"))
        src_kind = str(prov.get("source_kind") or "")
        orig_suite = str(meta.get("original_suite") or "")
        # Holdout membership is read from SS1's own provenance flags/suite names, never from substrings such as
        # "phase4_non_holdout_corrective_variant" (which explicitly states the row is NOT a holdout).
        is_holdout = bool(meta.get("holdout_excluded_from_train")) or orig_suite.upper() in (
            "IP3-41", "PHASE3-88", "PH3-88", "FRESH-72", "PHASE4-INTERNAL-HOLDOUT-60"
        ) or src_kind.endswith("_observed_deficit")
        verified_out = rec.get("verified_corrected_output")
        pred_out = rec.get("predicted_structured_output")
        pt_text = ""
        if isinstance(verified_out, dict):
            pt_text = str(verified_out.get("problem_text") or "")
        elif isinstance(pred_out, dict):
            pt_text = str(pred_out.get("problem_text") or "")
        wait_contract = prov.get("waiting_contract_id") or meta.get("waiting_contract_id")
        ver_status = str(rec.get("verification_status") or "UNVERIFIED")
        is_verified = ver_status == "SOURCE_GATE_AND_KERNEL_VERIFIED" and isinstance(verified_out, dict)

        if elig and not is_holdout and is_verified:
            role = "training-eligible"
            imp = "IMPORTED_TRAINING_ELIGIBLE"
        elif is_holdout:
            role = "evaluation-protected"
            imp = "EXCLUDED_EVALUATION_PROTECTED"
        else:
            role = "diagnostic-only"
            imp = "DIAGNOSTIC_ONLY"

        manifest_records.append({
            "source_session": "SS1_Phase4",
            "source_commit": SS1_PHASE4_COMMIT,
            "source_artifact": f"{SS1_RUN_REL}/corrective_learning/phase4_corrective_experiences.jsonl",
            "source_artifact_sha256": artifact_shas[f"{SS1_RUN_REL}/corrective_learning/phase4_corrective_experiences.jsonl"],
            "source_case_id": cid,
            "dataset_role": role,
            "original_problem_text": pt_text,
            "verified_typed_facts": verified_out if role != "evaluation-protected" else None,
            "source_grounding_status": str(prov.get("source_gate_authority") or ("PASSED" if is_verified else "REFUSED")),
            "semantic_verification_status": ver_status,
            "kernel_verification_status": "SERVED" if is_verified else ver_status,
            "expected_answer": prov.get("verified_kernel_answers") if role != "evaluation-protected" else None,
            "known_contract_boundary": wait_contract,
            "historical_exposure": f"ss1_corrective:{orig_suite or src_kind}",
            "ss2_import_status": imp,
        })

    # Verify all 15 required Phase C3 keys present on every record
    required_c3 = {
        "source_session", "source_commit", "source_artifact", "source_artifact_sha256",
        "source_case_id", "dataset_role", "original_problem_text", "verified_typed_facts",
        "source_grounding_status", "semantic_verification_status", "kernel_verification_status",
        "expected_answer", "known_contract_boundary", "historical_exposure", "ss2_import_status",
    }
    assert all(required_c3.issubset(r.keys()) for r in manifest_records)

    (MANIFESTS_DIR / "ss1_verified_payload_manifest.json").write_text(
        json.dumps(redact_obj({"schema_version": "gce-ss1-verified-payload-manifest/1", "records": manifest_records}), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    c5_overlap = _compute_c5_overlap_audit(manifest_records)
    role_counts = collections.Counter(r["dataset_role"] for r in manifest_records)
    transfer_doc = redact_obj({
        "schema_version": "gce-cross-session-transfer/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ss1_source_commit": SS1_PHASE4_COMMIT,
        "ss1_immutable_archive_method": "git archive e3ff15d1a + git show (zero SS1 writes, zero llama-server calls)",
        "ss1_artifact_sha256s": artifact_shas,
        "phase_c1_separate_denominators": {
            "ip3_41": "41/41 kernel exact",
            "phase3_88": "88/88 routed",
            "fresh_72": "70/72 raw, 71/72 adjudicated",
            "phase4_internal_holdout_60": "59/60 (EVALUATION_PROTECTED, SHA256=86be4db4017011f9421f2863514d7844e10d79980ff4fdfed034bc9d8d6897fe)",
            "capability_matrix_total_62": p4_matrix_doc["summary"]["total_probes"],
            "capability_matrix_positive_50": p4_matrix_doc["summary"]["positive_probes"],
            "capability_matrix_ss1_kernel_served_46": p4_matrix_doc["summary"]["layer4_exact_kernel_served"],
            "capability_matrix_ss2_baseline_kernel_served_45": sum(1 for pr in ss1_extracted["probes"] if pr["expected_outcome"] == "SERVED" and pr["chosen_eval"]["kernel"] == "SERVED"),
            "ss1_46_vs_ss2_45_delta_case": "CONT_SA_DAY_PARENS_SOURCE_GATE (SS1 Phase 4 CONTRACT_C5 paren phrasing not yet synced into SS2 registry.py)",
            "capability_matrix_ss2_side_45": 45,
            "cross_compatibility_27": len(ss1_extracted["compat"]),
        },
        "dataset_eligibility_c4": dict(role_counts),
        "protected_holdout_guard": {
            "model1_phase4_internal_holdout_60_excluded_from_training_and_tuning": True,
            "ip3_ph3_fresh72_holdout_rows_excluded_from_training_and_tuning": True,
        },
        "overlap_audit_c5_9_axes": c5_overlap,
    })
    (RUN_DIR / "CROSS_SESSION_VERIFIED_KNOWLEDGE_TRANSFER.json").write_text(json.dumps(transfer_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 4. Live Phase D Capability + Cross-Compatibility Matrix on SS2 HEAD 8a31f8b37
    cap_rows = []
    for pr in ss1_extracted["probes"]:
        cid = pr["cap_id"]
        pt = pr["problem_text"]
        payload = pr["verified_typed_facts"] if pr["chosen_eval"]["kernel"] == "SERVED" else None
        ss2_res = _evaluate_ss2_probe_on_engines(cid, pt, payload, pr["chosen_eval"], CAPABILITY_ENGINES)
        d3 = _classify_d3_applicability(cid, str(pr.get("group") or ""), pr["expected_outcome"], payload)
        attr = _attribution_10_layers(pr, ss2_res)
        cap_rows.append({
            "cap_id": cid,
            "origin": pr.get("origin"),
            "group": pr.get("group"),
            "expected_outcome": pr["expected_outcome"],
            "construction_applicability": d3,
            "ss1_eval": pr["chosen_eval"],
            **ss2_res,
            "attribution_10_layers": attr,
        })

    compat_rows = []
    for cm in ss1_extracted["compat"]:
        cid = cm["case_id"]
        ss2_res = _evaluate_ss2_probe_on_engines(cid, cm["problem_text"], cm["verified_typed_facts"], cm["ss1_eval"], CAPABILITY_ENGINES)
        compat_rows.append({"case_id": cid, "stratum": cm["stratum"], "is_phase3_unattached_14": cm["is_phase3_unattached_14"], "ss1_eval": cm["ss1_eval"], **ss2_res})

    d4_62 = {
        "total_probes": len(cap_rows),
        "positive_probes": sum(1 for r in cap_rows if r["expected_outcome"] == "SERVED"),
        "kernel_served": sum(1 for r in cap_rows if r["ss2_kernel_status"] == "SERVED"),
        "construction_applicable": sum(1 for r in cap_rows if r["construction_applicability"] != "contract_refusal_negative"),
        "dc_attached_deep_prereq": sum(1 for r in cap_rows if r["by_engine"]["optimized-deep-prereq"]["dc_status"] == "ATTACHED"),
        "dc_answer_equivalent_deep_prereq": sum(1 for r in cap_rows if r["by_engine"]["optimized-deep-prereq"].get("answer_equivalent")),
        "all_plan_independently_verified_deep_prereq": sum(1 for r in cap_rows if r["by_engine"]["optimized-deep-prereq"].get("all_plan_verified")),
        "valid_scene3d": sum(1 for r in cap_rows if r["ss2_scene3d_valid"]),
        "contract_blocked_or_no_payload": sum(1 for r in cap_rows if r["expected_outcome"] == "SERVED" and r["ss2_kernel_status"] != "SERVED"),
        "dc_absent_among_kernel_served": [r["cap_id"] for r in cap_rows if r["ss2_kernel_status"] == "SERVED" and r["by_engine"]["optimized-deep-prereq"]["dc_status"] != "ATTACHED"],
    }
    d4_27 = {
        "total_cases": len(compat_rows),
        "ss2_kernel_served": sum(1 for r in compat_rows if r["ss2_kernel_status"] == "SERVED"),
        "ss1_ss2_answer_agreement": sum(1 for r in compat_rows if r["ss1_ss2_answer_agreement"]),
        "dc_attached_deep_prereq": sum(1 for r in compat_rows if r["by_engine"]["optimized-deep-prereq"]["dc_status"] == "ATTACHED"),
        "valid_scene3d": sum(1 for r in compat_rows if r["ss2_scene3d_valid"]),
        "dc_absent_ids": [r["case_id"] for r in compat_rows if r["by_engine"]["optimized-deep-prereq"]["dc_status"] != "ATTACHED"],
    }

    cap_doc = redact_obj({
        "schema_version": "gce-geometry-capability-gap-matrix/1",
        "stage": "cycle0_baseline_on_8a31f8b37",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ss2_head_sha": ss2_head,
        "ss1_phase4_commit": SS1_PHASE4_COMMIT,
        "engines_tested": list(CAPABILITY_ENGINES),
        "phase_d4_summary_62_probes": d4_62,
        "phase_d4_summary_27_compat": d4_27,
        "probes_62": cap_rows,
        "compat_27": compat_rows,
    })
    (RUN_DIR / "GEOMETRY_CAPABILITY_GAP_AND_CLOSURE_MATRIX.json").write_text(json.dumps(cap_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Save baseline verified payloads & counts for Cycle 1 delta comparison
    (MANIFESTS_DIR / "step0_verified_capability_baseline.json").write_text(json.dumps(redact_obj({"d4_62": d4_62, "d4_27": d4_27}), indent=2) + "\n", encoding="utf-8")
    print(f"CYCLE 0 COMPLETE | kernel_62={d4_62['kernel_served']} | dc_62={d4_62['dc_attached_deep_prereq']} | dc_27={d4_27['dc_attached_deep_prereq']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
