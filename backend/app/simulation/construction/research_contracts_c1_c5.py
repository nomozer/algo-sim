# -*- coding: utf-8 -*-
"""SS2-internal research readiness & exact mathematical reference layer for Shared Contracts C1–C5.

Strictly internal to `app.simulation.construction`: does NOT modify shared `registry.py`,
`typed_fact_next.py`, or public `/api/analyze` routes, and never fabricates source quotes or
public-route claims for capabilities waiting on coordinated contract approval.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from types import MappingProxyType
from typing import Any

from app.simulation.geometry import curved as CV
from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import radical as R

from .objects import CurvedSolidWitness, SphereWitness, _fmt_frac

CONTRACT_C1_UNNAMED_CURVED_SOLIDS = "CONTRACT_C1_UNNAMED_CURVED_SOLIDS"
CONTRACT_C2_STANDALONE_FRUSTUMS = "CONTRACT_C2_STANDALONE_FRUSTUMS"
CONTRACT_C3_CURVED_QUANTITIES = "CONTRACT_C3_CURVED_QUANTITIES"
CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS = "CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS"
CONTRACT_C5_SOURCE_GATE_PHRASINGS = "CONTRACT_C5_SOURCE_GATE_PHRASINGS"

SUPPORTED_UNDER_EXISTING_CONTRACT = "SUPPORTED_UNDER_EXISTING_CONTRACT"
INTERNAL_RESEARCH_CAPABILITY_READY = "INTERNAL_RESEARCH_CAPABILITY_READY"
WAITING_SHARED_CONTRACT = "WAITING_SHARED_CONTRACT"
UNSUPPORTED_MATHEMATICAL_DOMAIN = "UNSUPPORTED_MATHEMATICAL_DOMAIN"

READINESS_STATUSES = frozenset({
    SUPPORTED_UNDER_EXISTING_CONTRACT,
    INTERNAL_RESEARCH_CAPABILITY_READY,
    WAITING_SHARED_CONTRACT,
    UNSUPPORTED_MATHEMATICAL_DOMAIN,
})


class ResearchContractError(ValueError):
    """Fail-closed error for C1–C5 internal research validation."""

    def __init__(self, contract_id: str, code: str, detail: str) -> None:
        super().__init__(f"[{contract_id}] {code}: {detail}")
        self.contract_id = contract_id
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class UnnamedCurvedSolidResearchSpec:
    """Internal anonymous representation for unnamed cylinder/cone/sphere (zero fabricated source quotes)."""

    internal_id: str
    curved_kind: str
    radius_sq: Fraction
    height_sq: Fraction | None = None
    source_named: bool = False
    public_route_status: str = WAITING_SHARED_CONTRACT
    readiness_status: str = INTERNAL_RESEARCH_CAPABILITY_READY

    def compute_measures(self) -> dict[str, str]:
        kc = CV.KHOI_CONG.get(self.curved_kind)
        if kc is None:
            raise ResearchContractError(CONTRACT_C1_UNNAMED_CURVED_SOLIDS, "UNSUPPORTED_KIND", f"Unknown kind {self.curved_kind!r}")
        if self.radius_sq <= 0 or (kc.can_chieu_cao and (self.height_sq is None or self.height_sq <= 0)):
            raise ResearchContractError(CONTRACT_C1_UNNAMED_CURVED_SOLIDS, "NON_POSITIVE_DIMENSION", "Radius^2 and height^2 must be positive.")
        anchor = E.Vec3(Fraction(0), Fraction(0), Fraction(0))
        solid = CV.CurvedSolid(
            kind=self.curved_kind,
            anchor=anchor,
            apex_or_top=None,
            radius_sq_khai=self.radius_sq,
            height_sq_khai=self.height_sq if kc.can_chieu_cao else None,
        )
        out: dict[str, str] = {
            "volume": R.display(CV.the_tich(solid)),
            "curved_surface_area": R.display(CV.dien_tich_mat_cong(solid)),
        }
        if kc.co_truc:
            side = CV.dien_tich_mat_cong(solid)
            n_bases = 1 if kc.vai_dinh == "đỉnh" else 2
            base = R.times_rational(R.radical(1, 1, 1), self.radius_sq * n_bases)
            try:
                out["total_surface_area"] = R.display(R.add(side, base))
            except R.RadicalDomainError:
                out["total_surface_area"] = f"{R.display(side)} + {R.display(base)}"
                out["total_surface_area_domain_note"] = "BINOMIAL_EXACT_SUM_OUTSIDE_SINGLE_RADICAL"
        return out


def build_c1_unnamed_curved_solid(
    *,
    raw_kind: str,
    radius_sq: Fraction,
    height_sq: Fraction | None = None,
    internal_seq: int = 1,
) -> UnnamedCurvedSolidResearchSpec:
    internal_kind = CV.LOAI_TU_NGUON.get(raw_kind)
    kc = CV.KHOI_CONG.get(internal_kind or "")
    if kc is None:
        raise ResearchContractError(CONTRACT_C1_UNNAMED_CURVED_SOLIDS, "UNSUPPORTED_KIND", f"Unsupported solid kind {raw_kind!r}.")
    if radius_sq <= 0:
        raise ResearchContractError(CONTRACT_C1_UNNAMED_CURVED_SOLIDS, "NON_POSITIVE_DIMENSION", "Radius^2 must be positive.")
    if kc.can_chieu_cao and (height_sq is None or height_sq <= 0):
        raise ResearchContractError(CONTRACT_C1_UNNAMED_CURVED_SOLIDS, "MISSING_DIMENSION", "Axial unnamed curved solid requires positive height^2.")
    if not kc.can_chieu_cao and height_sq is not None:
        raise ResearchContractError(CONTRACT_C1_UNNAMED_CURVED_SOLIDS, "CONTRADICTORY_DIMENSION", "Non-axial curved solid cannot take a height.")
    spec = UnnamedCurvedSolidResearchSpec(
        internal_id=f"c1_anon_{internal_kind}_{internal_seq}",
        curved_kind=internal_kind,
        radius_sq=Fraction(radius_sq),
        height_sq=Fraction(height_sq) if height_sq is not None else None,
        source_named=False,
    )
    spec.compute_measures()
    return spec


def evaluate_c2_standalone_cone_frustum(
    *,
    r1_sq: Fraction,
    r2_sq: Fraction,
    h_sq: Fraction,
) -> dict[str, Any]:
    """Exact standalone cone frustum V = (pi*h/3)*(r1^2 + r1*r2 + r2^2), rejecting degenerate r1 == r2 or <= 0."""
    r1_sq, r2_sq, h_sq = Fraction(r1_sq), Fraction(r2_sq), Fraction(h_sq)
    if r1_sq <= 0 or r2_sq <= 0 or h_sq <= 0:
        raise ResearchContractError(CONTRACT_C2_STANDALONE_FRUSTUMS, "NON_POSITIVE_DIMENSION", "Frustum radii and height must be positive.")
    if r1_sq == r2_sq:
        raise ResearchContractError(CONTRACT_C2_STANDALONE_FRUSTUMS, "DEGENERATE_FRUSTUM_IS_CYLINDER", "Equal radii degenerate frustum into a cylinder.")
    try:
        r1 = R.sqrt_rational(r1_sq)
        r2 = R.sqrt_rational(r2_sq)
        h = R.sqrt_rational(h_sq)
        cross = R.multiply(r1, r2)
        base_sum = R.add(R.add(r1_sq, cross), r2_sq)
        pi_h_third = R.multiply(R.times_rational(R.radical(1, 1, 1), Fraction(1, 3)), h)
        vol = R.multiply(pi_h_third, base_sum)
    except R.RadicalDomainError as exc:
        raise ResearchContractError(CONTRACT_C2_STANDALONE_FRUSTUMS, "EXACT_DOMAIN_EXCEEDED", str(exc)) from exc
    return {
        "contract_id": CONTRACT_C2_STANDALONE_FRUSTUMS,
        "public_route_status": WAITING_SHARED_CONTRACT,
        "readiness_status": INTERNAL_RESEARCH_CAPABILITY_READY,
        "volume_coef": R.display(vol),
        "r1_sq": _fmt_frac(r1_sq),
        "r2_sq": _fmt_frac(r2_sq),
        "h_sq": _fmt_frac(h_sq),
    }


def evaluate_c2_standalone_pyramid_frustum(
    *,
    b1: Fraction,
    b2: Fraction,
    h_sq: Fraction,
    bases_proven_similar_and_parallel: bool,
) -> dict[str, Any]:
    """Exact V = (h/3)*(B1 + sqrt(B1*B2) + B2) strictly when bases are proven parallel & homothetic."""
    b1, b2, h_sq = Fraction(b1), Fraction(b2), Fraction(h_sq)
    if not bases_proven_similar_and_parallel:
        raise ResearchContractError(
            CONTRACT_C2_STANDALONE_FRUSTUMS,
            "MISSING_SIMILARITY_AND_PARALLELISM_PROOF",
            "Refusing pyramid frustum formula without proof that top and base are parallel similar polygons.",
        )
    if b1 <= 0 or b2 <= 0 or h_sq <= 0:
        raise ResearchContractError(CONTRACT_C2_STANDALONE_FRUSTUMS, "NON_POSITIVE_DIMENSION", "Base areas and height must be positive.")
    if b1 == b2:
        raise ResearchContractError(CONTRACT_C2_STANDALONE_FRUSTUMS, "DEGENERATE_FRUSTUM_IS_PRISM", "Equal similar parallel bases degenerate to a prism.")
    try:
        geom_mean = R.sqrt_rational(b1 * b2)
        area_term = R.add(b1 + b2, geom_mean)
        h_third = R.times_rational(R.sqrt_rational(h_sq), Fraction(1, 3))
        vol = R.multiply(h_third, area_term)
    except R.RadicalDomainError as exc:
        raise ResearchContractError(CONTRACT_C2_STANDALONE_FRUSTUMS, "EXACT_DOMAIN_EXCEEDED", str(exc)) from exc
    return {
        "contract_id": CONTRACT_C2_STANDALONE_FRUSTUMS,
        "public_route_status": WAITING_SHARED_CONTRACT,
        "readiness_status": INTERNAL_RESEARCH_CAPABILITY_READY,
        "volume_coef": R.display(vol),
    }


#: Special exact half-apex angles (in degrees) where tan(alpha)^2 is rational.
_EXACT_SPECIAL_TAN_SQ: MappingProxyType[int, Fraction] = MappingProxyType({
    30: Fraction(1, 3),
    45: Fraction(1, 1),
    60: Fraction(3, 1),
})


def evaluate_c3_curved_quantities(
    *,
    raw_kind: str,
    radius_sq: Fraction | None = None,
    height_sq: Fraction | None = None,
    apex_angle_deg: int | None = None,
    generator_base_angle_deg: int | None = None,
) -> dict[str, Any]:
    """Exact research evaluator for C3 curved quantities (no approximate trig floats)."""
    internal_kind = CV.LOAI_TU_NGUON.get(raw_kind)
    kc = CV.KHOI_CONG.get(internal_kind or "")
    if kc is None or not kc.co_truc:
        raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "UNSUPPORTED_KIND", "C3 slant/angle applies to axial curved solids.")
    r2 = Fraction(radius_sq) if radius_sq is not None else None
    h2 = Fraction(height_sq) if height_sq is not None else None
    if apex_angle_deg is not None:
        if kc.vai_dinh != "đỉnh":
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "UNSUPPORTED_ANGLE_FOR_KIND", "Apex angle applies only to cones.")
        if apex_angle_deg <= 0 or apex_angle_deg >= 180:
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "DEGENERATE_FLAT_OR_ZERO_CONE", f"Invalid apex angle {apex_angle_deg}°.")
        if apex_angle_deg % 2 != 0 or (apex_angle_deg // 2) not in _EXACT_SPECIAL_TAN_SQ:
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "UNSUPPORTED_MATHEMATICAL_DOMAIN", f"Exact radical tangent unavailable for apex angle {apex_angle_deg}°.")
        tan_sq = _EXACT_SPECIAL_TAN_SQ[apex_angle_deg // 2]
        if r2 is not None and h2 is None:
            h2 = r2 / tan_sq
        elif h2 is not None and r2 is None:
            r2 = h2 * tan_sq
        elif r2 is not None and h2 is not None and r2 != h2 * tan_sq:
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "CONTRADICTORY_ANGLE", "Radius, height, and apex angle disagree.")
    if generator_base_angle_deg is not None:
        if kc.vai_dinh != "đỉnh":
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "UNSUPPORTED_ANGLE_FOR_KIND", "Generator-base angle applies only to cones.")
        if generator_base_angle_deg <= 0 or generator_base_angle_deg >= 90:
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "DEGENERATE_FLAT_OR_ZERO_CONE", f"Invalid generator angle {generator_base_angle_deg}°.")
        if generator_base_angle_deg not in _EXACT_SPECIAL_TAN_SQ:
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "UNSUPPORTED_MATHEMATICAL_DOMAIN", f"Exact radical tangent unavailable for generator angle {generator_base_angle_deg}°.")
        tan_sq = _EXACT_SPECIAL_TAN_SQ[generator_base_angle_deg]
        if r2 is not None and h2 is None:
            h2 = r2 * tan_sq
        elif h2 is not None and r2 is None:
            r2 = h2 / tan_sq
        elif r2 is not None and h2 is not None and h2 != r2 * tan_sq:
            raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "CONTRADICTORY_ANGLE", "Radius, height, and generator angle disagree.")
    if r2 is None or h2 is None or r2 <= 0 or h2 <= 0:
        raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "MISSING_OR_INVALID_DIMENSION", "Positive radius^2 and height^2 required.")
    try:
        r_ex = R.sqrt_rational(r2)
        h_ex = R.sqrt_rational(h2)
        slant_ex = R.sqrt_rational(r2 + h2) if kc.vai_dinh == "đỉnh" else h_ex
        circ_ex = R.times_rational(R.multiply(R.radical(1, 1, 1), r_ex), 2)
    except R.RadicalDomainError as exc:
        raise ResearchContractError(CONTRACT_C3_CURVED_QUANTITIES, "EXACT_DOMAIN_EXCEEDED", str(exc)) from exc
    return {
        "contract_id": CONTRACT_C3_CURVED_QUANTITIES,
        "public_route_status": WAITING_SHARED_CONTRACT,
        "readiness_status": INTERNAL_RESEARCH_CAPABILITY_READY,
        "radius": R.display(r_ex),
        "height": R.display(h_ex),
        "slant_height": R.display(slant_ex),
        "base_circumference": R.display(circ_ex),
    }


def verify_c4_sphere_pair_tangency(
    s1: SphereWitness,
    s2: SphereWitness,
    *,
    mode: str,
    assume_coaxial: bool = False,
) -> dict[str, Any]:
    """Exact research validator for multi-sphere external/internal tangency without assuming coaxiality."""
    if mode not in ("external", "internal"):
        raise ResearchContractError(CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS, "UNSUPPORTED_MODE", f"Unknown tangency mode {mode!r}.")
    if assume_coaxial:
        raise ResearchContractError(CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS, "UNGROUNDED_COAXIAL_ASSUMPTION", "Must not assume solids are coaxial without source evidence.")
    d_sq = MS.distance_sq(s1.center, s2.center)
    r1_sq, r2_sq = Fraction(s1.radius_sq), Fraction(s2.radius_sq)
    if r1_sq <= 0 or r2_sq <= 0:
        raise ResearchContractError(CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS, "NON_POSITIVE_DIMENSION", "Sphere radii must be positive.")
    # Exact algebraic check without float: d^2 == (r1 +/- r2)^2  <=> (d^2 - r1^2 - r2^2)^2 == 4*r1^2*r2^2 with sign check.
    diff = d_sq - r1_sq - r2_sq
    rhs_sq = Fraction(4) * r1_sq * r2_sq
    if diff * diff != rhs_sq:
        raise ResearchContractError(CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS, "CONTRADICTORY_TANGENCY_DISTANCE", f"d^2={d_sq} inconsistent with radii^2 ({r1_sq}, {r2_sq}).")
    if mode == "external" and diff <= 0:
        raise ResearchContractError(CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS, "CONTRADICTORY_EXTERNAL_TANGENCY", "External tangency requires d == r1 + r2 > max(r1, r2).")
    if mode == "internal" and (d_sq == 0 and r1_sq == r2_sq or diff >= 0):
        raise ResearchContractError(CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS, "CONTRADICTORY_INTERNAL_TANGENCY", "Internal tangency requires 0 < d == |r1 - r2|.")
    return {
        "contract_id": CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS,
        "public_route_status": WAITING_SHARED_CONTRACT,
        "readiness_status": INTERNAL_RESEARCH_CAPABILITY_READY,
        "tangency_mode": mode,
        "center_distance_sq": _fmt_frac(d_sq),
        "verified": True,
    }


def export_shared_contract_c1_c5_matrix() -> dict[str, Any]:
    """Return full 13-field Readiness Matrix for Contracts C1–C5 aligned with SS2_COORDINATED_INTEGRATION_HANDOFF."""
    contracts = [
        {
            "contract_id": CONTRACT_C1_UNNAMED_CURVED_SOLIDS,
            "ss2_readiness_status": INTERNAL_RESEARCH_CAPABILITY_READY,
            "public_route_status": WAITING_SHARED_CONTRACT,
            "mathematical_definition": "Standalone cylinder/cone/sphere uniquely determined by positive R, h (or R) using canonical origin-center / z-axis coordinate pose without user-named points.",
            "supported_internal_representation": "UnnamedCurvedSolidResearchSpec (anonymous ID, source_named=False, no fabricated source quotes) -> geometry.curved.CurvedSolid(height_sq_khai, radius_sq_khai).",
            "premise_quantity_goal_types": {
                "premises": ["curved_solid_radius", "curved_solid_height", "diameter"],
                "quantities": ["radius", "height", "volume", "curved_surface_area", "total_surface_area"],
                "goals": ["curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area"],
            },
            "required_operators": ["Direct kernel pose + zero fake auxiliaries (D3 scalar formula discipline)"],
            "exact_arithmetic_requirements": ["Rational r^2 > 0, h^2 > 0, Radical(he, mu in {0,1}, can) closed-form", "Fail closed with RadicalDomainError on unlike radical sums"],
            "preconditions": ["r^2 > 0", "h^2 > 0 for axial solids", "Homogeneous length unit"],
            "proof_witnesses": ["CurvedSolidWitness(height_sq=...)", "SphereWitness(sphere_kind='given')"],
            "positive_examples": [
                "Hinh tru ban kinh day R=4, chieu cao h=6 (internal anonymous C1 spec -> V=96pi)",
                "Mat cau ban kinh R=3a (internal anonymous C1 spec -> V=36pia^3, S=36pia^2)",
            ],
            "negative_examples": [
                "Missing height h on cylinder -> NON_POSITIVE / MISSING_DIMENSION",
                "Public /api/analyze unnamed curved prompt -> fail-closed BRIDGE_UNSUPPORTED_CURVED until shared contract approved",
            ],
            "source_grounding_requirements": "registry.kiem_nguon currently requires grounded point/notation substring; internal anonymous IDs MUST NOT be emitted as fabricated quotes.",
            "backward_compatibility": "Named curved solids ((T), (N), (S), S.O, OO') are SUPPORTED_UNDER_EXISTING_CONTRACT and attached in DC.",
            "ownership": "Shared Contract (TypedFactNext /2 + registry.kiem_nguon + SS2 bridge.py); SS2 owns internal anonymous representation.",
            "blocking_dependencies": ["Joint approval to update shared registry.py anonymous curved grounding", "Shared TypedFactNext /2 optional anonymous curved entity contract"],
        },
        {
            "contract_id": CONTRACT_C2_STANDALONE_FRUSTUMS,
            "ss2_readiness_status": SUPPORTED_UNDER_EXISTING_CONTRACT,
            "standalone_frustum_substatus": INTERNAL_RESEARCH_CAPABILITY_READY,
            "public_route_status_for_standalone": WAITING_SHARED_CONTRACT,
            "mathematical_definition": "Derived cone subsolids & frustums cut at ratio k in (0, 1) from a named parent cone (V_sub = k^3 V, V_res = (1-k^3)V) are SUPPORTED end-to-end in DC; standalone cone_frustum (V=(pi*h/3)(r1^2+r1*r2+r2^2)) and homothetic pyramid_frustum remain internal research until shared contract opens.",
            "supported_internal_representation": "op.derive_cone_subsolid_from_section + derived_cone_subsolid_witness (DC live) + evaluate_c2_standalone_cone_frustum / evaluate_c2_standalone_pyramid_frustum (internal research).",
            "premise_quantity_goal_types": {
                "premises": ["parallel_to_base_at_ratio", "parallel_to_base_at_distance", "standalone frustum (r1,r2,h) [research]"],
                "quantities": ["cut_ratio_k", "section_radius", "volume_ratio", "residual_volume"],
                "goals": ["curved_section_radius", "curved_section_area", "curved_volume_ratio", "curved_residual_volume"],
            },
            "required_operators": ["op.divide_segment_ratio", "op.plane_through_point_parallel_plane", "op.curved_solid_plane_section", "op.derive_cone_subsolid_from_section"],
            "exact_arithmetic_requirements": ["0 < k < 1 rational axis cut", "r'^2 == k^2 * r^2 exact similarity check", "V_residual > 0"],
            "preconditions": ["Apex-bearing cone for derived cone subsolid", "Similar parallel bases explicitly proven for pyramid frustum", "r1 != r2"],
            "proof_witnesses": ["curved_section_witness", "derived_cone_subsolid_witness"],
            "positive_examples": [
                "P4_C2_AXIS_POINT_SECTION (R=6, h=9, SM/SO=1/3 -> 4pi, DC attached)",
                "P4_C2_AXIS_RATIO_FRUSTUM (R=6, h=9, k=2/3 -> 76pi, DC attached)",
                "Internal standalone cone frustum r1=2, r2=5, h=4 -> 52pi",
            ],
            "negative_examples": [
                "Cut ratio k >= 1 or k <= 0 -> DEGENERATE / CURVED_SECTION_IS_A_BASE",
                "Equal radii frustum (r1=r2=5) -> DEGENERATE_FRUSTUM_IS_CYLINDER",
                "Pyramid frustum without similar-parallel base proof -> MISSING_SIMILARITY_AND_PARALLELISM_PROOF",
            ],
            "source_grounding_requirements": "Derived cuts ground to parent cone axis & ratio/distance quotes; standalone frustum keywords remain fail-closed BRIDGE_UNSUPPORTED_FRUSTUM publicly.",
            "backward_compatibility": "100% preserves Kernel & SS1 derived cone subsolids while adding multi-step DC plans.",
            "ownership": "SS2 owns derived subsolid DC operators & standalone frustum research math; Shared Core owns standalone frustum wire schema.",
            "blocking_dependencies": ["Shared TypedFactNext /2 & registry.py entity schema for standalone cone_frustum / pyramid_frustum"],
        },
        {
            "contract_id": CONTRACT_C3_CURVED_QUANTITIES,
            "ss2_readiness_status": SUPPORTED_UNDER_EXISTING_CONTRACT,
            "angle_sector_quantities_substatus": INTERNAL_RESEARCH_CAPABILITY_READY,
            "public_route_status_for_angles": WAITING_SHARED_CONTRACT,
            "mathematical_definition": "Named axis + rim + slant segments (SO, OB, SB) with Pythagoras r^2+h^2=l^2 are SUPPORTED end-to-end in DC; apex angle, generator-base inclination (special exact angles 60/90/120 deg), and base circumference are ready in internal research with strict domain rejection for general non-rational trig.",
            "supported_internal_representation": "CurvedSolidWitness + rim/slant segments in state.py (DC live) + evaluate_c3_curved_quantities (research).",
            "premise_quantity_goal_types": {
                "premises": ["center-top axis segment", "center-rim radius segment", "top-rim slant segment", "special exact apex/inclination angle [research]"],
                "quantities": ["radius", "height", "slant_height", "base_circumference", "lateral_area", "total_area", "volume"],
                "goals": ["curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area"],
            },
            "required_operators": ["Exact Pythagorean axis-rim relation (l^2 = r^2 + h^2)"],
            "exact_arithmetic_requirements": ["Zero float trig approximations", "Fail closed with RadicalDomainError / UNSUPPORTED_MATHEMATICAL_DOMAIN on non-special angles"],
            "preconditions": ["Right circular cylinder/cone", "Exact domain closure on l=sqrt(r^2+h^2)"],
            "proof_witnesses": ["CurvedSolidWitness", "Segment3 axis/rim/slant edges in frame"],
            "positive_examples": [
                "P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG (SO=12, OB=5 -> SB=13, S_tp=90pi, DC attached)",
                "P4_C3_CYLINDER_RIM_HEIGHT_RADIUS_SEG (EF=14, EQ=5 -> V=350pi, DC attached)",
            ],
            "negative_examples": [
                "Apex angle 180 deg or 0 deg -> DEGENERATE_FLAT_OR_ZERO_CONE",
                "Apex angle 40 deg (non-rational tan^2) -> UNSUPPORTED_MATHEMATICAL_DOMAIN",
            ],
            "source_grounding_requirements": "Named rim/axis segments ground through registry.curved_solid; angle/sector curved phrasings wait for shared C3 schema.",
            "backward_compatibility": "Preserves all Phase 3/4 named cone & cylinder volume/lateral/total area certificates.",
            "ownership": "SS2 owns rim/slant construction geometry & exact C3 math; Shared Core owns trig/angle predicate schema.",
            "blocking_dependencies": ["Shared curved angle/sector predicates in registry.py & typed_fact_next.py"],
        },
        {
            "contract_id": CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS,
            "ss2_readiness_status": SUPPORTED_UNDER_EXISTING_CONTRACT,
            "composite_tangency_substatus": INTERNAL_RESEARCH_CAPABILITY_READY,
            "public_route_status_for_composites": WAITING_SHARED_CONTRACT,
            "mathematical_definition": "Multi-solid polyhedron problems (ENT_MULTI_SOLID), polyhedron-hosted spheres, and cone-hosted circumscribed spheres (R=(h^2+r^2)/(2h), arbitrary center regime t=(h^2-r^2)/(2h^2)) are SUPPORTED in DC; sphere-sphere tangency and cone/cylinder composites have exact internal validators waiting on shared C4 schema.",
            "supported_internal_representation": "all_solids_by_name multi-solid bridge + op.circumscribed_sphere_cone + verify_c4_sphere_pair_tangency (research).",
            "premise_quantity_goal_types": {
                "premises": ["multi-solid polyhedra", "circumscribes(cone)", "circumscribes/inscribed_in(polyhedron)", "external/internal tangency [research]"],
                "quantities": ["solid_volume", "circumscribed_sphere_radius", "inscribed_sphere_radius", "center_distance"],
                "goals": ["solid_volume", "circumscribed_sphere_*", "inscribed_sphere_*", "curved_circumscribed_sphere_*"],
            },
            "required_operators": ["op.circumscribed_sphere_polyhedron", "op.inscribed_sphere_polyhedron", "op.circumscribed_sphere_cone"],
            "exact_arithmetic_requirements": ["Equidistance check distance_sq(center, apex) == R^2 == distance_sq(center, anchor) + r^2", "Exact polynomial tangency (d^2 - r1^2 - r2^2)^2 == 4*r1^2*r2^2"],
            "preconditions": ["Separate per-solid identity (never merge solids by equal radius)", "Never assume coaxial/concentric without premise"],
            "proof_witnesses": ["circumscribed_sphere_witness", "inscribed_sphere_witness", "circumscribed_sphere_cone_witness"],
            "positive_examples": [
                "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER (R=3, h=4 -> 25/8, DC attached)",
                "ENT_MULTI_SOLID (S.ABCD vs S.ABC -> 4a^3/3, DC attached)",
                "P4_C4_HOSTED_POLY_EXPLICIT_CENTER (5sqrt(2)/2, DC attached)",
                "ENT_HOSTED_INSCRIBED_SPHERE (a, DC attached)",
            ],
            "negative_examples": [
                "Cone with r <= 0 or h <= 0 -> NON_POSITIVE_DIMENSION",
                "External tangent spheres with d < r1 + r2 -> CONTRADICTORY_EXTERNAL_TANGENCY",
                "Assume coaxial without source premise -> UNGROUNDED_COAXIAL_ASSUMPTION",
            ],
            "source_grounding_requirements": "Cone circumscribed sphere & multi-solid polyhedra use existing TypedFactNext /2; composite cylinder-in-cone / sphere-to-generators wait for C4 shared contract.",
            "backward_compatibility": "Zero regression on hosted polyhedral inscribed/circumscribed sphere plans.",
            "ownership": "SS2 owns multi-solid DC bridge & op.circumscribed_sphere_cone; Shared Core owns composite tangency schema.",
            "blocking_dependencies": ["Shared composite/tangency predicates in registry.py, engine.py, and typed_fact_next.py"],
        },
        {
            "contract_id": CONTRACT_C5_SOURCE_GATE_PHRASINGS,
            "ss2_readiness_status": WAITING_SHARED_CONTRACT,
            "public_route_status": WAITING_SHARED_CONTRACT,
            "mathematical_definition": "Source-grounding & syntactic surface phrasing boundary separating benign surface forms from counterfactual/inequality CONDITIONAL_CLAUSE hypotheses ('neu', 'gia su', 'khi biet ...').",
            "supported_internal_representation": "SS2 bridge strictly enforces Source Gate before planning and preserves CONDITIONAL_CLAUSE refusal without dropping problem conditions.",
            "premise_quantity_goal_types": {
                "premises": ["conditional/counterfactual clauses", "parenthetical phrasing variants"],
                "quantities": ["inequality condition bounds"],
                "goals": ["All goal kinds subject to unmodified Source Gate"],
            },
            "required_operators": ["None (pre-planner Source Gate authority)"],
            "exact_arithmetic_requirements": ["N/A — strict grounding & condition preservation"],
            "preconditions": ["Strict fail-closed on CONDITIONAL_CLAUSE and ungrounded quotes"],
            "proof_witnesses": ["SourceGate receipt VERIFIED before Frame creation"],
            "positive_examples": ["Unconditional standard phrasing passing registry.kiem_nguon"],
            "negative_examples": [
                "FH_56 'khi biet the tich khoi chop S.ABC lon hon 10' -> MUST remain REFUSED (CONDITIONAL_CLAUSE)",
                "Curved conditional 'neu chieu cao gap doi ban kinh' -> MUST remain REFUSED",
            ],
            "source_grounding_requirements": "100% verbatim substring grounding in raw problem_text via frozen registry.kiem_nguon.",
            "backward_compatibility": "Never weakens Source Gate or bypasses registry.kiem_nguon.",
            "ownership": "Shared Source Gate Owner (registry.py, typed_fact_next.py); SS2 is read-only consumer.",
            "blocking_dependencies": ["Joint owner + SS1/SS2 sign-off on shared registry.py phrasing rules"],
        },
    ]
    return {
        "schema_version": "shared-contract-c1-c5-readiness/1",
        "contracts": contracts,
        "summary_counts": {
            SUPPORTED_UNDER_EXISTING_CONTRACT: sum(1 for c in contracts if c["ss2_readiness_status"] == SUPPORTED_UNDER_EXISTING_CONTRACT),
            INTERNAL_RESEARCH_CAPABILITY_READY: sum(1 for c in contracts if c["ss2_readiness_status"] == INTERNAL_RESEARCH_CAPABILITY_READY),
            WAITING_SHARED_CONTRACT: sum(1 for c in contracts if c["ss2_readiness_status"] == WAITING_SHARED_CONTRACT),
        },
    }
