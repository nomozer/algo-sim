"""Kiểm thử toán học chính xác (Fraction / Radical) và bất biến hình học
cho 11 bài toán hình học không gian THPT nâng cao trong Thư viện Axo."""

from __future__ import annotations

import json
import re
from fractions import Fraction
from pathlib import Path
import pytest

from app.simulation.geometry import (
    ERR_KHONG_NGOAI_TIEP,
    ERR_SONG_SONG,
    GeometryError,
    Line3,
    Plane3,
    Point3,
    Vec3,
    circumscribed_sphere,
    kernel as K,
)
from app.simulation.geometry.radical import sqrt_rational
from app.simulation.semantic_program.contract import SemanticProgramSpec
from app.simulation.semantic_program.interpreter import (
    SemanticExecutionError,
    SemanticProgramInterpreter,
)
from scripts.build_advanced_geometry_samples import (
    BAI_MAU_NANG_CAO,
    build_all_advanced_samples,
)
from scripts.build_geometry_samples import BAI_MAU

SAMPLE_DATA = Path(__file__).resolve().parents[3] / "frontend" / "src" / "data"


def _pointless_parts(sample: dict) -> list[str]:
    """Segments and lengths between the problem's own points that nothing calls for.

    A segment joining two given points earns its place when the text names it, a solid, face or named line of the
    figure carries it, or it is a radius. A measured length must be named, or be asked as a distance or a generatrix.
    """
    scene = sample["envelope"]["scene3d"]
    by_id = {o["id"]: o for o in scene["objects"]}
    text = sample["problemText"].replace("′", "'")
    name = lambda pid: str(by_id[pid].get("notation") or pid).replace("′", "'")
    named = lambda a, b: name(a) + name(b) in text or name(b) + name(a) in text
    ends = lambda o: [d for d in o.get("depends") or () if by_id[d]["type"] == "point3"]
    carried = {
        frozenset((a, b))
        for o in scene["objects"] if o["type"] in ("solid", "polygon3")
        for a in o.get("vertex_ids") or () for b in o.get("vertex_ids") or () if a != b
    } | {frozenset(ends(o)) for o in scene["objects"] if o["type"] == "line3" and o.get("notation") in ("d", "Δ")}
    vec = lambda pid: Vec3.of(*(Fraction(x) for x in by_id[pid]["xyz"]))
    radii = {Fraction(o["radius_sq"]) for o in scene["objects"] if o["type"] == "curved_solid"}
    out = []
    for o in scene["objects"]:
        pts = ends(o)
        if len(pts) != 2:
            continue
        given = all(by_id[p].get("origin") == "free" for p in pts)
        if o["type"] == "segment3" and given and not named(*pts) and frozenset(pts) not in carried:
            gap = vec(pts[0]) - vec(pts[1])
            if gap.dot(gap) not in radii and "đường sinh" not in text:
                out.append(f"đoạn {name(pts[0])}{name(pts[1])}")
        if o["type"] == "quantity" and (o.get("annotation") or {}).get("role") == "result" and not named(*pts):
            asked = "đường sinh" in text or any(
                re.search(rf"khoảng cách từ [^.]*\b{re.escape(name(a))}\b[^.]* đến [^.]*\b{re.escape(name(b))}\b", text)
                for a, b in (pts, pts[::-1])
            )
            if not asked:
                out.append(f"số đo {name(pts[0])}{name(pts[1])}")
    return out


@pytest.mark.parametrize("filename", ["advanced-geometry-samples.json", "geometry-samples.json"])
def test_every_sample_segment_and_length_serves_the_problem(filename: str) -> None:
    samples = json.loads((SAMPLE_DATA / filename).read_text(encoding="utf-8"))["samples"]
    assert {s["id"]: _pointless_parts(s) for s in samples if _pointless_parts(s)} == {}


@pytest.mark.parametrize("filename", ["advanced-geometry-samples.json", "geometry-samples.json"])
def test_catalog_payload_exposes_geometry_without_computed_readouts(filename: str) -> None:
    payload = json.loads((SAMPLE_DATA / filename).read_text(encoding="utf-8"))
    assert len(payload["samples"]) == 11
    assert "zero_measure_audit" not in payload

    for sample in payload["samples"]:
        scene = sample["envelope"]["scene3d"]
        results = [
            obj for obj in scene["objects"]
            if obj["type"] == "quantity" and obj.get("origin") != "given"
            and (obj.get("source") or {}).get("provenance") != "GIVEN"
        ]
        for obj in results:
            for item in (obj, obj.get("measured_quantity") or {}, obj.get("annotation") or {}):
                assert not ({"value", "exact", "display_value"} & item.keys()), (sample["id"], obj["id"])
        for event in scene["events"]:
            if event["action"] == "MEASURE":
                assert "value" not in (event.get("measured_quantity") or {}), sample["id"]

    sphere_sample = next(sample for sample in payload["samples"] if sample["id"] in (
        "mat-cau-cat-mat-phang", "cau-cat-mat-phang",
    ))
    radius = next(obj for obj in sphere_sample["envelope"]["scene3d"]["objects"] if obj["id"] == "R")
    assert radius["source"]["fact_id"]
    assert radius["value"] == "5"


def test_advanced_sample_kernel_still_certifies_zero_angle_measurements() -> None:
    measurements = [
        event["measured_quantity"]
        for sample in build_all_advanced_samples()
        for event in sample["envelope"]["scene3d"]["events"]
        if event["action"] == "MEASURE"
        and (event.get("measured_quantity") or {}).get("value") == "0"
    ]
    assert len(measurements) >= 11
    assert all(mq["certified_relation"] == "perpendicular_lines" for mq in measurements)


@pytest.mark.parametrize(("sample_id", "readouts"), [
    ("cau-the-tich", {"R": "3", "V": "36π"}),
    ("cau-cat-mat-phang", {"r": "4", "S": "16π"}),
    ("tru-thiet-dien-tron", {"r": "2"}),
    ("vuong-goc-chop", {"goc": "0"}),
])
def test_legacy_sample_kernel_keeps_exact_readouts(sample_id: str, readouts: dict[str, str]) -> None:
    build = next(build for name, _, build in BAI_MAU if name == sample_id)
    execution = SemanticProgramInterpreter().execute(SemanticProgramSpec.model_validate(build()))
    assert execution.status == "completed"
    assert {name: str(execution.final_memory[name]) for name in readouts} == readouts


def test_11_advanced_samples_catalog_completeness_and_schema() -> None:
    samples = build_all_advanced_samples()
    assert len(samples) == 11
    expected_ids = [ma for ma, _, _ in BAI_MAU_NANG_CAO]
    assert [s["id"] for s in samples] == expected_ids

    expected_formation_steps_by_id = {
        "chop-thiet-dien-ba-diem": 23,
        "lap-phuong-thiet-dien-bat-ky": 25,
        # C178 (Owner yêu cầu, RULES §11): bỏ đoạn HC thừa (16→15), thêm đường AC cho Q = AC ∩ BD
        # (18→19), bài 11 một mặt phẳng trung trực thay ba (26→17).
        "khoang-cach-diem-mat-phang-nghieng": 15,
        "goc-nhi-dien-hai-mat-phang": 19,
        "khoang-cach-hai-duong-cheo-nhau": 19,
        "lang-tru-tam-giac-thiet-dien": 21,
        "mat-cau-cat-mat-phang": 14,
        "oxyz-giao-diem-duong-mat": 15,
        "mat-phang-tiep-xuc-mat-cau": 12,
        "hinh-non-cat-song-song-day": 21,
        # Construction Intelligence: trục Δ qua O ⊥ (ABCD) dựng trước, I = Δ ∩ (α) thay I = SC ∩ (α) rồi OI (17→16).
        "chop-mat-cau-ngoai-tiep": 16,
    }

    for sample in samples:
        sid = sample["id"]
        env = sample["envelope"]
        assert env["simulation_id"] == "generic.semantic_program"
        assert env["domain"] == "geometry"
        assert env["source"] == "geometry_sample"
        assert len(env["description"]) > 40

        scene3d = env["scene3d"]
        steps = scene3d["formation"]["steps"]
        assert len(steps) == expected_formation_steps_by_id[sid]
        assert len(scene3d["events"]) == expected_formation_steps_by_id[sid]

        # Mỗi sample đều có chứng chỉ hình học (certificates) hoặc đối tượng kết quả đã kiểm chứng
        certificates = scene3d.get("certificates", {})
        assert isinstance(certificates, dict)
        assert len(scene3d["objects"]) >= 5


def test_circumscribed_sphere_exact_and_metamorphic() -> None:
    # Hình chóp S.ABCD có SA ⊥ (ABCD), đáy ABCD hình vuông cạnh a = 4, SA = 4
    S = Vec3.of(0, 0, 4)
    A = Vec3.of(0, 0, 0)
    B = Vec3.of(4, 0, 0)
    C = Vec3.of(4, 4, 0)
    D = Vec3.of(0, 4, 0)

    center, r_sq = circumscribed_sphere([S, A, B, C, D])
    assert center == Vec3.of(2, 2, 2)
    assert r_sq == Fraction(12, 1)
    rad = sqrt_rational(r_sq)
    assert (rad.he, rad.can, rad.mu) == (Fraction(2, 1), 3, 0)

    # Metamorphic scaling: nhân đôi cạnh a -> 8, tâm dịch thành (4, 4, 4), R^2 nhân 4 thành 48
    scale = Fraction(2, 1)
    scaled_pts = [p.scale(scale) for p in (S, A, B, C, D)]
    center_scaled, r_sq_scaled = circumscribed_sphere(scaled_pts)
    assert center_scaled == Vec3.of(4, 4, 4)
    assert r_sq_scaled == r_sq * (scale * scale)


def test_circumscribed_sphere_fail_closed_degenerate_cases() -> None:
    A = Vec3.of(0, 0, 0)
    B = Vec3.of(4, 0, 0)
    C = Vec3.of(4, 4, 0)
    D = Vec3.of(0, 4, 0)
    S = Vec3.of(0, 0, 4)

    # 1. 4 điểm đồng phẳng không xác định mặt cầu ngoại tiếp duy nhất
    with pytest.raises(GeometryError) as exc_coplanar:
        circumscribed_sphere([A, B, C, D])
    assert exc_coplanar.value.code == ERR_KHONG_NGOAI_TIEP

    # 2. Điểm thứ 5 không nằm trên mặt cầu ngoại tiếp của 4 điểm đầu -> từ chối fail-closed
    D_skew = Vec3.of(0, 5, 0)
    with pytest.raises(GeometryError) as exc_non_cospherical:
        circumscribed_sphere([S, A, B, C, D_skew])
    assert exc_non_cospherical.value.code == ERR_KHONG_NGOAI_TIEP


def test_sphere_plane_projection_and_tangent_invariants() -> None:
    I = Vec3.of(0, 0, 0)

    # 1. Mặt phẳng cắt z = 3: hình chiếu của tâm I(0,0,0) là H(0,0,3), d^2 = 9 < R^2 = 25 -> r^2 = 16
    p_sec = Plane3(Vec3.of(0, 0, 3), Vec3.of(0, 0, 1))
    H_sec = K.project_point_onto_plane(I, p_sec)
    assert H_sec == Vec3.of(0, 0, 3)
    d_sq_sec = (H_sec - I).dot(H_sec - I)
    assert d_sq_sec == Fraction(9, 1)
    assert Fraction(25, 1) - d_sq_sec == Fraction(16, 1)

    # 2. Mặt phẳng tiếp xúc tại A(3, 0, 4): 3x + 4z - 25 = 0 -> hình chiếu của I lên (P) trùng A và d^2 = 25 = R^2
    A_tan = Vec3.of(3, 0, 4)
    p_tan = Plane3(A_tan, Vec3.of(3, 0, 4))
    H_tan = K.project_point_onto_plane(I, p_tan)
    assert H_tan == A_tan
    d_sq_tan = (H_tan - I).dot(H_tan - I)
    assert d_sq_tan == Fraction(25, 1)


def test_oxyz_line_plane_intersection_and_parallel_fail_closed() -> None:
    plane = Plane3.through(
        Vec3.of(6, 0, 0),
        Vec3.of(0, 6, 0),
        Vec3.of(0, 0, 6),
    )
    E = Vec3.of(3, 3, 6)
    line_d = Line3(E, Vec3.of(1, 1, 3))

    M = K.intersect_line_plane(line_d, plane)
    assert M == Vec3(Fraction(9, 5), Fraction(9, 5), Fraction(12, 5))
    assert M.x + M.y + M.z - Fraction(6, 1) == Fraction(0, 1)

    # Đường thẳng song song với mặt phẳng x + y + z - 6 = 0 (vector chỉ phương (1, -1, 0)) -> fail-closed
    line_par = Line3(E, Vec3.of(1, -1, 0))
    with pytest.raises(GeometryError) as exc_par:
        K.intersect_line_plane(line_par, plane)
    assert exc_par.value.code == ERR_SONG_SONG


def test_11_advanced_samples_expose_verified_symbols_and_certified_given_dimensions() -> None:
    payload = json.loads((SAMPLE_DATA / "advanced-geometry-samples.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s["envelope"]["scene3d"] for s in payload["samples"]}

    # Right-angled base samples carry exact-kernel base_right_angles
    assert len(by_id["khoang-cach-diem-mat-phang-nghieng"].get("base_right_angles") or ()) == 1
    assert by_id["khoang-cach-diem-mat-phang-nghieng"]["base_right_angles"][0]["vertex_id"] == "B"
    assert len(by_id["lang-tru-tam-giac-thiet-dien"].get("base_right_angles") or ()) == 1
    assert by_id["lang-tru-tam-giac-thiet-dien"]["base_right_angles"][0]["vertex_id"] == "A"
    assert len(by_id["chop-thiet-dien-ba-diem"].get("base_right_angles") or ()) == 2
    assert len(by_id["lap-phuong-thiet-dien-bat-ky"].get("base_right_angles") or ()) == 2

    # Midpoint / bisected edge samples carry exact-kernel equal_segment_marks
    assert len(by_id["chop-thiet-dien-ba-diem"].get("equal_segment_marks") or ()) == 3
    assert len(by_id["lang-tru-tam-giac-thiet-dien"].get("equal_segment_marks") or ()) == 3
    assert len(by_id["goc-nhi-dien-hai-mat-phang"].get("equal_segment_marks") or ()) == 1
    assert len(by_id["hinh-non-cat-song-song-day"].get("equal_segment_marks") or ()) == 1

    # Given dimensions stated in problemText are certified for unified Live↔Library display
    s3_givens = {
        (g["notation"], g["valueDisplay"])
        for g in (by_id["khoang-cach-diem-mat-phang-nghieng"].get("certified_given_dimensions") or ())
    }
    assert s3_givens == {("AB", "3"), ("BC", "4"), ("SA", "6")}
    s10_givens = {
        (g["notation"], g["valueDisplay"])
        for g in (by_id["hinh-non-cat-song-song-day"].get("certified_given_dimensions") or ())
    }
    assert s10_givens == {("OA", "6"), ("SO", "8")}
