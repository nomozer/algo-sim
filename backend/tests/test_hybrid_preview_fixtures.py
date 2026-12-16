"""Lock on the committed Hybrid preview envelope fixtures (run `hybrid-preview-contract-hardening`): the exporter reproduces
them from the real endpoint, they cover the frontend contract, and they hold no secret."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
#: Adapter /2 bundle at CACHE_VERSION 130 (run `scene3d-to-hybrid-v2-replacement`: distance witnesses carry `u_to`,
#: constructed planes are named). `hybrid-preview-contract-hardening/fixtures-adapter-2/` is superseded, kept unchanged as
#: the evidence it was; the first bundle (`fixtures/`, exported at 2a832ae2) predates the review fixes (report §6).
#: Superseded by run `claude-to-codex-takeover` (Claude resume): served-H11 now carries the exact common perpendicular of
#: its skew-line distance; the cache130 bundle stays unchanged as the evidence it was.
#: Superseded by run `hybrid-v2-backend-generalization` (planner /14, engine /13): served-H03 names the base plane it asks
#: about by its full written name (ABCD) instead of the three-point plane (ABC); answers and geometry are unchanged and
#: every other fixture differs only in producer commit and version identity. The common-perpendicular bundle stays.
#: Superseded by run `geometry-generalization-and-pedagogical-construction` (CACHE 131): served section fixtures carry an
#: exactly verified section-edge "why" (`justification_text`, `details.justification`, `steps[].parallel_face_edge`);
#: answers and geometry are unchanged. The named-plane bundle stays unchanged as the evidence it was.
#: Superseded by run `hybrid-master-backend-replacement` (eighth continuation): served fixtures carry `preconditions`,
#: `postconditions` and auxiliary-step `dependencies` on `route_d.construction_trace`; answers, scene3d, witnesses and
#: refusal/gate fixtures are unchanged. The section-justification bundle stays unchanged as the evidence it was.
#: Superseded by run `hybrid-master-backend-replacement` (ninth continuation, registry /26, planner /22, engine /18):
#: served fixtures carry `composition_classification` on `route_d.planner` and `relation_certificates` on `route_d`;
#: answers, scene3d, witnesses, trace and refusal/gate fixtures are unchanged. Earlier bundles stay unchanged.
#: Superseded by run `hybrid-master-backend-replacement` (eleventh continuation, registry /28, planner /23, engine /20):
#: served fixtures carry `search_telemetry` on `route_d.planner`; answers, scene3d, witnesses, trace,
#: `relation_certificates` and refusal/gate fixtures are unchanged. Earlier bundles stay unchanged.
#: Superseded by run `pedagogical-simulation-integration` (engine /23): `served-H12_PROJECTION_MIDPOINT_ANGLE` draws the
#: stated SH ⊥ (ABC) as a witnessed segment; every other fixture differs only by the declared engine identity pair.
#: Superseded by run `hybrid-backend-reliability` (product 05cf4db1): `served-intersection-SAB-SCD` narrates its
#: intersection line as "Dựng đường thẳng cần dùng." instead of the kernel repr `Line3(point=Vec3(…))` (2 narrations of
#: `envelope.config`); every other fixture differs only by producer identity. The continuity bundle stays unchanged.
#: Superseded by run `semantic-to-scene3d-verified-simulation` (CACHE_VERSION 133): `served-H03_…` and `served-H12_…` carry
#: `angle_construction` on their angle quantity (the construction of the studied angle); every other fixture differs only
#: by producer identity. Earlier bundles stay unchanged.
#: Superseded by run `verified-section-intersection-dihedral-local` (CACHE_VERSION 134): angle constructions declare
#: `angle_domain` and pyramid volumes whose altitude the scene does not draw carry `altitude_construction`; every other
#: difference is producer identity. Earlier bundles stay unchanged.
#: Superseded by run `proof-soundness-generalized-angle-invariance` (CACHE_VERSION 137): served fixtures carry the
#: construction lineage added by commit 9d5e9b408 (`visible_prerequisites`, `computational_depends`, `construction_lineage`,
#: `unused_auxiliary_ids`, `measured_quantity`, named narrations); answers, coordinates and refusal/gate fixtures are
#: unchanged. The dihedral-altitude bundle stays unchanged as the evidence it was.
#: Superseded by run `scene3d-causal-pedagogical-integrity` (CACHE_VERSION 138): `served-intersection-SAB-SCD` no longer
#: flags its ASKED intersection line as an unused auxiliary; every other fixture differs only by producer identity.
#: The lineage bundle stays unchanged as the evidence it was.
#: Superseded within the same run: `served-section-MAB-trapezoid` carries trace-method reasons on its section edges
#: (`trace_derivation`, `COPLANAR_TRACE_INTERSECTION`); geometry unchanged. The causal-pedagogical bundle stays unchanged.
#: Superseded by run `dimension-aware-verified-construction` (CACHE_VERSION 140): 7 served fixtures carry additive
#: `dimension-expression/1` symbolic quantity metadata; answers, coordinates, expected contracts and refusal/gate
#: fixtures are unchanged. The trace-method bundle stays unchanged as the evidence it was.
#: Superseded by run `axo-hybrid-local-model1-finalization-test-consolidation` (CACHE_VERSION 150): the IR container
#: vocabulary of the informatics domain was pruned, so every served fixture's `route_d.geometry_ir` no longer carries
#: the always-null `element_type`/`key_type`/`val_type` per declaration nor an empty `visual_bindings` (no frontend
#: reader — checked). Scenes, answers, expected contracts and refusal/gate fixtures are unchanged. The
#: dimension-aware bundle stays unchanged as the evidence it was.
#: Superseded within the same run (CACHE_VERSION 152): `served-H03_REGULAR_SQUARE_PYRAMID_ROLE_LENGTHS` and
#: `served-H14_REGULAR_TETRAHEDRON` construct their base centre explicitly (§19) instead of `LAYOUT_DERIVED`, and `_VAT_MO_PHONG`
#: tightens back to role-verified segment terms; the cache 150 bundle stays unchanged as the evidence it was.
#: Superseded by run `release-gate-closure-candidate-167` (CACHE_VERSION 167): `LINES_NOT_SKEW` invalid-data refusal
#: classification, updated pedagogical step presentation, canonical method deduplication, and hardened C167 runtime
#: surface; the cache 152 bundle stays unchanged as the evidence it was.
#: Superseded by run `final-integration-construction-quality-qualification` (CACHE_VERSION 168): Product Security
#: completion sync, sphere great-circle foundation decomposition, `khối cầu` volume distinction, unambiguous auxiliary
#: plane method wording, 22-sample alignment, and hardened freeze/cache CLI guards; the cache 167 bundle stays intact.
#: Superseded by run `system-finalization` (CACHE_VERSION 170): non-cutting face/given plane `surface_role` cleanup,
#: decoupled topology pass, and unified Scene3D/2D semantic visibility; the cache 168 bundle stays intact.
#: Superseded by run `system-quality-closure` (CACHE_VERSION 171): rational Gram insphere for regular bases, preserved
#: `AUXILIARY_PLANE`/`edge_line_ref` lifecycles, and spoken `căn`/compound NLU/normalizer/registry fixes; `v170` stays intact.
#: Superseded by run `final-quality-acceptance` (CACHE_VERSION 172): systemic dihedral linear-angle witness pairing,
#: quad face labels, base center O provenance, AUXILIARY_PLANE overlap guard, common-perpendicular dual witness/carrier clamp,
#: and single-forward-step sphere formation reset; `v171` stays intact.
#: Superseded by run `construction-presentation-consolidation` (CACHE_VERSION 173): curved-cap & solid-face suppression,
#: interior pyramid altitude promotion + L4 given-prerequisite order, non-base 3-perpendiculars narration,
#: opposing dihedral hinge markers, multi-goal witness retention across passive solid_volume, and non-mutating
#: unified semantic normalization; `v172` stays intact.
FIXTURES = ROOT / 'docs/evaluation/geometry/runs/system-finalization/fixtures-hybrid-preview-v175'
#: The superseded bundle — the one that predates the route D version bump the identity-restore test is about.
OLD_FIXTURES = ROOT / 'docs/evaluation/geometry/runs/hybrid-preview-contract-hardening/fixtures-adapter-2'
SCRIPT = ROOT / 'backend/scripts/export_hybrid_preview_fixtures.py'
MANIFEST = json.loads((FIXTURES / 'manifest.json').read_text(encoding='utf-8'))


def _run(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('HYBRID_ROUTE_D_PREVIEW', 'GEMINI'))}
    env.update(ALLOW_LIVE_AI='0', PYTHONIOENCODING='utf-8')
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT / 'backend', env=env, capture_output=True,
                          text=True, encoding='utf-8', timeout=600)


def test_committed_fixtures_regenerate_identically_from_the_endpoint():
    r = _run('--verify', str(FIXTURES))
    assert r.returncode == 0, (r.stdout[-3000:], r.stderr[-3000:])
    assert json.loads(r.stdout)['problems'] == []


def test_exporter_refuses_to_overwrite_existing_fixtures():
    before = {p.name: p.read_bytes() for p in FIXTURES.iterdir()}
    r = _run('--out', str(FIXTURES))
    assert r.returncode == 2 and 'refusing to overwrite' in r.stdout
    assert {p.name: p.read_bytes() for p in FIXTURES.iterdir()} == before


def test_fixture_inventory_covers_the_frontend_contract():
    rows = MANIFEST['fixtures']
    kinds = [r['kind'] for r in rows]
    assert (kinds.count('served'), kinds.count('refusal'), kinds.count('gate')) == (12, 25, 4)
    covers = {tag for r in rows for tag in r['covers']}
    assert {'multi_goal', 'symbolic_length_unit', 'goal_observation', 'object:section', 'injected_fault'} <= covers
    refusals = [r['expected'] for r in rows if r['kind'] == 'refusal']
    assert {e['failure_category'] for e in refusals} == {'capability_gap', 'insufficient_specification',
                                                         'geometry_generation_failed', 'verification_gap'}
    assert {e['refusal_cause'] for e in refusals} == {'SOURCE', 'UNKNOWN'}
    producer = MANIFEST['producer']
    assert producer['backend_app_dirty'] is False and producer['inputs_dirty'] is False and len(producer['commit']) == 40
    assert producer['adapter_version'] == 'hybrid-preview-adapter/2'
    assert producer['envelope_version'] == 'hybrid-route-d-preview/1'


def test_fixture_files_match_the_manifest_and_hold_no_secret():
    for row in MANIFEST['fixtures']:
        raw = (FIXTURES / row['file']).read_bytes().replace(b'\r\n', b'\n')
        assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['id']
        text = raw.decode('utf-8')
        for secret in ('X-AlgoSim-Preview-Token', 'GEMINI_API_KEY', 'HYBRID_ROUTE_D_PREVIEW_TOKEN', 'Authorization',
                       'api_key'):
            assert secret not in text, (row['id'], secret)
        fixture = json.loads(text)
        assert fixture['producer'] == MANIFEST['producer'] and fixture['expected'] == row['expected']


def test_served_fixtures_never_present_an_observation_as_a_proof():
    for row in MANIFEST['fixtures']:
        if row['kind'] != 'served':
            continue
        response = json.loads((FIXTURES / row['file']).read_text(encoding='utf-8'))['response']
        for group in ('goal_checks', 'negated_checks'):
            for observation in response['route_d']['planner'].get(group, {}).values():
                assert observation['proof_status'] == 'UNVERIFIABLE' and observation['can_present_as_proven'] is False
        assert 'đã chứng minh' not in json.dumps(response['envelope'], ensure_ascii=False).lower()


def _exporter():
    import importlib.util
    spec = importlib.util.spec_from_file_location('export_hybrid_preview_fixtures', SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_identity_restore_maps_only_declared_version_pairs():
    """Run `goal-directed-function-composition`: the bundle predates the route D version bump. `--verify` may map a
    fresh identity back ONLY through the declared old → new pairs; anything else stays different or is refused."""
    import copy
    X = _exporter()
    stored = json.loads((OLD_FIXTURES / 'served-H01_CUBE.json').read_text(encoding='utf-8'))['response']
    fresh = copy.deepcopy(stored)
    ident = fresh['route_d']['runtime_identity']
    def newest(key):                                                   # a later run may bump only some versions
        return [d['versions'][key][1] for d in X.IDENTITY_DELTAS if key in d['versions']][-1]
    for key in X.IDENTITY_DELTAS[0]['versions']:                       # the whole declared chain, oldest -> newest
        assert ident[key] == X.IDENTITY_DELTAS[0]['versions'][key][0]
        ident[key] = newest(key)
    fresh['route_d']['planner']['version'] = newest('planner_version')
    ident['fingerprint'] = X._preview_fingerprint(ident)
    assert X._restore_declared_identity(fresh, stored) == stored                     # declared pairs only: restored
    undeclared = copy.deepcopy(fresh)
    undeclared['route_d']['runtime_identity']['registry_version'] = 'geometry-functions/99'
    undeclared['route_d']['runtime_identity']['fingerprint'] = X._preview_fingerprint(undeclared['route_d']['runtime_identity'])
    assert X._restore_declared_identity(undeclared, stored) != stored                # undeclared: still differs
    forged = copy.deepcopy(fresh)
    forged['route_d']['runtime_identity']['fingerprint'] = '0' * 64
    assert X._restore_declared_identity(forged, stored) is None                      # fingerprint not of its identity
    other = copy.deepcopy(fresh)
    other['envelope']['status'] = 'unsupported'
    assert X._restore_declared_identity(other, stored) != stored                     # identity restore never hides content
