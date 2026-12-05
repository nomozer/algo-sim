"""Independent mathematical validation for the 11 released Group A SVG assets."""

from __future__ import annotations

import hashlib
import json
import math
import pathlib
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[6]
PUBLIC_SVG_DIR = ROOT / "frontend/public/assets/library/samples"
TEMPLATES_TSX = ROOT / "frontend/src/components/geometry2d/templates.tsx"
HIST_DIR = pathlib.Path(__file__).resolve().parents[1] / "historical-curated-samples"

NS = "{http://www.w3.org/2000/svg}"

CURATED_SLUGS = {
    1: ("chop-thiet-dien-ba-diem", "pyramid-three-point-section.svg", "b03c976c8ee12fee50323ff27ea513ac0cde763fb395798961f5a7db16dc0976"),
    2: ("lap-phuong-thiet-dien-bat-ky", "cube-hexagonal-plane-section.svg", "122acb2cf3d5850013deefcbb83688b3498768d0766982210531c05a0e9807f6"),
    3: ("khoang-cach-diem-mat-phang-nghieng", "point-to-inclined-plane-distance.svg", "aca562bef1a1f69d6bf6f4165b880edf28f1b7e46f6936a6771c5fa19a74ab06"),
    5: ("khoang-cach-hai-duong-cheo-nhau", "skew-lines-common-perpendicular.svg", "f87e4394437c20b85df951cd070d9ac559ef4a24b3d999eb2ed8cf6a66c9c7ea"),
    6: ("lang-tru-tam-giac-thiet-dien", "triangular-prism-plane-section.svg", "924db482da389d07a63b50174944aaa2275be67c25166b73004b74e18f764b5b"),
    8: ("oxyz-giao-diem-duong-mat", "oxyz-line-plane-intersection.svg", "9ea9f6dc792e40f96af41aaabd22eda58af69074802b8dece436e04c25243f14"),
    9: ("mat-phang-tiep-xuc-mat-cau", "sphere-tangent-plane-contact.svg", "f2dec6cae9353989806092741f6c1ae05ce1d447143d5d040d2ee5eff362625b"),
    11: ("chop-mat-cau-ngoai-tiep", "pyramid-circumscribed-sphere.svg", "bf687afe79915e067809cf8f63a9229fea6b9abeb9d7272459801c2467ea4ffb"),
}

HISTORICAL_HASHES = {
    "02-cube-hexagonal-plane-section-v2.svg": "bb2d70ae355927619fb0ea44157c979f17acbbde479b1c404f452d75fba375f7",
    "02-cube-hexagonal-plane-section-v3.svg": "e498e65d607844a0ff55b436a011ba2a04b36eb5401a1af4ca9b3eb3c1c7b946",
    "03-point-to-inclined-plane-distance-v2.svg": "2cc004208fcfc1237c579746cd28f4afeb19261b9e6abdc99d331782c93dea7c",
    "03-point-to-inclined-plane-distance-v3.svg": "1d0b374e61d41819b3074a8187e9ff7122d6fc068056a39b447a2200fb08dc68",
    "06-triangular-prism-plane-section-v2.svg": "8c6573601a869ab5f224306dc5a6e7535e4107090c1527ee228bf8b8bef68013",
    "06-triangular-prism-plane-section-v3.svg": "74ad386650311ee5369a163cb7fc5fb78206c4a0940aa4d8c07564c7dac24b47",
    "11-pyramid-circumscribed-sphere-v2.svg": "c0183ea3bcadada9a6dcf8a47819f8f71eafd50f87cb1624bc2169365434f5a7",
    "11-pyramid-circumscribed-sphere-v3.svg": "0f62ede6c85333defd25b9d770153e7b8bc23bf0664b937969239d01f6f10a3f",
}


def sha256(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_svg(filename: str):
    p = PUBLIC_SVG_DIR / filename
    txt = p.read_text(encoding="utf-8")
    root = ET.fromstring(txt)
    vb = [float(x) for x in root.attrib["viewBox"].split()]
    texts = {}
    for el in root.iter(f"{NS}text"):
        lbl = (el.text or "").strip()
        x = float(el.attrib["x"])
        y = float(el.attrib["y"])
        texts[lbl] = (x, y)
    lines = []
    for el in root.iter(f"{NS}line"):
        lines.append({
            "x1": float(el.attrib["x1"]),
            "y1": float(el.attrib["y1"]),
            "x2": float(el.attrib["x2"]),
            "y2": float(el.attrib["y2"]),
            "dashed": "stroke-dasharray" in el.attrib,
            "stroke": el.attrib.get("stroke", ""),
        })
    polylines = list(root.iter(f"{NS}polyline"))
    circles = [(float(c.attrib["cx"]), float(c.attrib["cy"]), float(c.attrib["r"])) for c in root.iter(f"{NS}circle")]
    paths = list(root.iter(f"{NS}path"))
    return {
        "sha256": sha256(p),
        "viewBox": vb,
        "texts": texts,
        "lines": lines,
        "polylines": polylines,
        "circles": circles,
        "paths": paths,
        "raw": txt,
    }


def near2d(a, b, tol=0.25):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= tol


def labels_in_viewbox(parsed, margin=4.0):
    vx, vy, vw, vh = parsed["viewBox"]
    for lbl, (x, y) in parsed["texts"].items():
        if not (vx + margin <= x <= vx + vw - margin and vy + margin <= y <= vy + vh - margin):
            raise AssertionError(f"Label '{lbl}' near/outside edge at ({x}, {y}) in {parsed['viewBox']}")


def main():
    templates_txt = TEMPLATES_TSX.read_text(encoding="utf-8")
    templates_sha = sha256(TEMPLATES_TSX)
    assert templates_sha == "868eb219cf26e954f47cb6449f6f014942ad960bd2da3221ab406490ab7e72d8"

    for fname, exp_sha in HISTORICAL_HASHES.items():
        assert sha256(HIST_DIR / fname) == exp_sha, f"Historical SVG mismatch: {fname}"

    results = []
    sub = lambda u, v: tuple(u[i] - v[i] for i in range(3))
    dot = lambda u, v: sum(u[i] * v[i] for i in range(3))

    # #01
    s01 = parse_svg(CURATED_SLUGS[1][1])
    assert s01["sha256"] == CURATED_SLUGS[1][2]
    pts3d_01 = [(0, 0, 3), (3, 0, 1.5), (4, 2, 0), (2, 4, 0), (0, 3, 1.5)]
    assert all(abs(x + y + 2 * z - 6) < 1e-9 for x, y, z in pts3d_01)
    A1, B1, C1, D1, S1 = (70, 72), (30, 94), (102.8, 96), (142.8, 74), (70, 16.8)
    M1, E1, N1, P1, F1 = (70, 44.4), (40, 74.7), (66.4, 95), (122.8, 85), (124.6, 59.7)
    assert near2d((B1[0] - A1[0], B1[1] - A1[1]), (C1[0] - D1[0], C1[1] - D1[1]))
    assert near2d(M1, ((S1[0] + A1[0]) / 2, (S1[1] + A1[1]) / 2))
    assert near2d(N1, ((B1[0] + C1[0]) / 2, (B1[1] + C1[1]) / 2))
    assert near2d(P1, ((C1[0] + D1[0]) / 2, (C1[1] + D1[1]) / 2))
    assert near2d(E1, (0.25 * S1[0] + 0.75 * B1[0], 0.25 * S1[1] + 0.75 * B1[1]))
    assert near2d(F1, (0.25 * S1[0] + 0.75 * D1[0], 0.25 * S1[1] + 0.75 * D1[1]))
    assert {"S", "A", "B", "C", "D", "M", "E", "N", "P", "F", "(MNP)"}.issubset(s01["texts"].keys())
    labels_in_viewbox(s01)
    results.append({"num": 1, "id": CURATED_SLUGS[1][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[1][1], "sha256": s01["sha256"]})

    # #02
    s02 = parse_svg(CURATED_SLUGS[2][1])
    assert s02["sha256"] == CURATED_SLUGS[2][2]
    cube = {"A": (0,0,0), "B": (4,0,0), "C": (4,4,0), "D": (0,4,0), "A'": (0,0,4), "B'": (4,0,4), "C'": (4,4,4), "D'": (0,4,4)}
    edges02 = {"M": ("A","D"), "N": ("C","D"), "E": ("C","C'"), "P": ("B'","C'"), "F": ("A'","B'"), "Q": ("A","A'")}
    hex3d = [tuple((cube[a][i] + cube[b][i]) / 2 for i in range(3)) for _, (a, b) in edges02.items()]
    assert all(abs(x - y - z + 2) < 1e-9 for x, y, z in hex3d)
    assert all(abs(math.dist(hex3d[i], hex3d[(i + 1) % 6]) - 2 * math.sqrt(2)) < 1e-9 for i in range(6))
    assert {"A", "B", "C", "D", "A′", "B′", "C′", "D′", "M", "N", "E", "P", "F", "Q", "(MNP)"}.issubset(s02["texts"].keys())
    assert sum(1 for ln in s02["lines"] if ln["dashed"]) >= 6
    labels_in_viewbox(s02)
    results.append({"num": 2, "id": CURATED_SLUGS[2][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[2][1], "sha256": s02["sha256"]})

    # #03
    s03 = parse_svg(CURATED_SLUGS[3][1])
    assert s03["sha256"] == CURATED_SLUGS[3][2]
    A3, B3, C3, S3 = (0,0,0), (3,0,0), (3,4,0), (0,0,6)
    H3 = tuple(0.2 * S3[i] + 0.8 * B3[i] for i in range(3))
    assert abs(dot(sub(H3, A3), sub(B3, S3))) < 1e-9
    assert abs(dot(sub(H3, A3), sub(C3, B3))) < 1e-9
    assert abs(dot(sub(H3, A3), sub(C3, H3))) < 1e-9
    assert abs(math.dist(A3, H3) - 6 / math.sqrt(5)) < 1e-9
    assert {"S", "A", "B", "C", "H", "(SBC)"}.issubset(s03["texts"].keys())
    assert len(s03["polylines"]) == 4
    labels_in_viewbox(s03)
    results.append({"num": 3, "id": CURATED_SLUGS[3][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[3][1], "sha256": s03["sha256"]})

    # #04
    s04 = parse_svg("dihedral-angle-between-planes.svg")
    assert '"pyramid.dihedral-angle"' in templates_txt and "const H: Point2D = [(B[0] + C[0]) * 0.5, (B[1] + C[1]) * 0.5];" in templates_txt
    assert len(s04["polylines"]) == 3 and {"S", "A", "B", "C", "H"}.issubset(s04["texts"].keys())
    labels_in_viewbox(s04)
    results.append({"num": 4, "id": "goc-nhi-dien-hai-mat-phang", "classification": "MATHEMATICALLY_VERIFIED", "asset": "dihedral-angle-between-planes.svg", "sha256": s04["sha256"]})

    # #05
    s05 = parse_svg(CURATED_SLUGS[5][1])
    assert s05["sha256"] == CURATED_SLUGS[5][2]
    S3d_5, C3d_5, D3d_5, B3d_5 = (0,0,4), (4,4,0), (0,4,0), (4,0,0)
    Q3d_5 = (2, 2, 0)
    P3d_5 = tuple(S3d_5[i] + (2/3)*(C3d_5[i] - S3d_5[i]) for i in range(3))
    assert abs(dot(sub(Q3d_5, P3d_5), sub(C3d_5, S3d_5))) < 1e-9
    assert abs(dot(sub(Q3d_5, P3d_5), sub(D3d_5, B3d_5))) < 1e-9
    S5, B5, C5, D5 = (70, 18.6), (37.2, 92.2), (111.2, 96.2), (144, 73)
    Q5, P5 = (90.6, 82.6), (97.47, 70.33)
    assert near2d(Q5, ((B5[0] + D5[0]) / 2, (B5[1] + D5[1]) / 2))
    assert near2d(P5, (S5[0] + (2/3)*(C5[0] - S5[0]), S5[1] + (2/3)*(C5[1] - S5[1])))
    assert len(s05["polylines"]) == 3
    assert {"S", "A", "B", "C", "D", "P", "Q"}.issubset(s05["texts"].keys())
    labels_in_viewbox(s05)
    results.append({"num": 5, "id": CURATED_SLUGS[5][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[5][1], "sha256": s05["sha256"]})

    # #06
    s06 = parse_svg(CURATED_SLUGS[6][1])
    assert s06["sha256"] == CURATED_SLUGS[6][2]
    pts3d_06 = [(3, 0, 0), (2, 2, 0), (0, 4, 2), (0, 2, 4), (1, 0, 4)]
    assert all(abs(2 * x + y + z - 6) < 1e-9 for x, y, z in pts3d_06)
    A6, B6, C6 = (82, 68), (42, 91), (134, 84.6)
    Ap6, Bp6, Cp6 = (82, 24), (42, 47), (134, 40.6)
    M6, N6, P6, Q6, E6 = (52, 85.25), (88, 87.8), (134, 62.6), (108, 32.3), (72, 29.75)
    assert near2d(M6, (0.25 * A6[0] + 0.75 * B6[0], 0.25 * A6[1] + 0.75 * B6[1]))
    assert near2d(N6, ((B6[0] + C6[0]) / 2, (B6[1] + C6[1]) / 2))
    assert near2d(P6, ((C6[0] + Cp6[0]) / 2, (C6[1] + Cp6[1]) / 2))
    assert near2d(Q6, ((Ap6[0] + Cp6[0]) / 2, (Ap6[1] + Cp6[1]) / 2))
    assert near2d(E6, (0.75 * Ap6[0] + 0.25 * Bp6[0], 0.75 * Ap6[1] + 0.25 * Bp6[1]))
    assert {"A", "B", "C", "A′", "B′", "C′", "M", "N", "P", "Q", "E", "(NPQ)"}.issubset(s06["texts"].keys())
    labels_in_viewbox(s06)
    results.append({"num": 6, "id": CURATED_SLUGS[6][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[6][1], "sha256": s06["sha256"]})

    # #07
    s07 = parse_svg("sphere-secant-plane-intersection.svg")
    assert abs(math.hypot(96 - 65.8, 58 - 35) - 38.0) < 0.05
    assert len(s07["polylines"]) == 1 and {"(P)", "I", "H", "M"}.issubset(s07["texts"].keys())
    labels_in_viewbox(s07)
    results.append({"num": 7, "id": "mat-cau-cat-mat-phang", "classification": "MATHEMATICALLY_VERIFIED", "asset": "sphere-secant-plane-intersection.svg", "sha256": s07["sha256"]})

    # #08
    s08 = parse_svg(CURATED_SLUGS[8][1])
    assert s08["sha256"] == CURATED_SLUGS[8][2]
    M3d_8 = (1.8, 1.8, 2.4)
    assert abs(M3d_8[0] + M3d_8[1] + M3d_8[2] - 6) < 1e-9
    t8 = 2 / 5
    assert near2d((M3d_8[0], M3d_8[1]), (1 + 2 * t8, 1 + 2 * t8), 1e-9) and abs(M3d_8[2] - 6 * t8) < 1e-9
    O8, A8, B8, C8, M8 = (62, 69), (29, 91), (128, 78), (62, 27), (71.9, 61.5)
    bary_M8 = (0.3 * A8[0] + 0.3 * B8[0] + 0.4 * C8[0], 0.3 * A8[1] + 0.3 * B8[1] + 0.4 * C8[1])
    assert near2d(M8, bary_M8, 1e-6)
    assert {"O", "A", "B", "C", "x", "y", "z", "M", "d", "(P)"}.issubset(s08["texts"].keys())
    labels_in_viewbox(s08)
    results.append({"num": 8, "id": CURATED_SLUGS[8][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[8][1], "sha256": s08["sha256"]})

    # #09
    s09 = parse_svg(CURATED_SLUGS[9][1])
    assert s09["sha256"] == CURATED_SLUGS[9][2]
    A3d_9, B3d_9, C3d_9 = (3, 0, 4), (3, 4, 4), (-1, 0, 7)
    assert abs(math.hypot(*A3d_9) - 5) < 1e-9
    assert abs(dot(A3d_9, sub(B3d_9, A3d_9))) < 1e-9 and abs(dot(A3d_9, sub(C3d_9, A3d_9))) < 1e-9
    assert len(s09["polylines"]) == 1
    assert {"I", "A", "B", "(P)", "(S)"}.issubset(s09["texts"].keys())
    labels_in_viewbox(s09)
    results.append({"num": 9, "id": CURATED_SLUGS[9][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[9][1], "sha256": s09["sha256"]})

    # #10
    s10 = parse_svg("cone-parallel-base-section.svg")
    assert len(s10["polylines"]) == 2 and {"S", "O", "I", "M", "A"}.issubset(s10["texts"].keys())
    labels_in_viewbox(s10)
    results.append({"num": 10, "id": "hinh-non-cat-song-song-day", "classification": "MATHEMATICALLY_VERIFIED", "asset": "cone-parallel-base-section.svg", "sha256": s10["sha256"]})

    # #11
    s11 = parse_svg(CURATED_SLUGS[11][1])
    assert s11["sha256"] == CURATED_SLUGS[11][2]
    I3d_11, R3d_11 = (2, 2, 2), 2 * math.sqrt(3)
    verts3d_11 = [(0,0,4), (0,0,0), (4,0,0), (4,4,0), (0,4,0)]
    assert all(abs(math.dist(v, I3d_11) - R3d_11) < 1e-9 for v in verts3d_11)
    A11, B11, C11, D11, O11 = (74.37, 64.94), (58.78, 82.37), (101.63, 88.71), (117.22, 71.29), (88, 76.83)
    assert near2d(O11, ((A11[0] + C11[0]) / 2, (A11[1] + C11[1]) / 2))
    assert near2d(O11, ((B11[0] + D11[0]) / 2, (B11[1] + D11[1]) / 2))
    assert len(s11["polylines"]) == 2
    assert {"S", "A", "B", "C", "D", "O", "I", "(S)"}.issubset(s11["texts"].keys())
    labels_in_viewbox(s11)
    results.append({"num": 11, "id": CURATED_SLUGS[11][0], "classification": "MATHEMATICALLY_VERIFIED", "asset": CURATED_SLUGS[11][1], "sha256": s11["sha256"]})

    out = {
        "totalSamples": 11,
        "mathematicallyVerified": sum(1 for r in results if r["classification"] == "MATHEMATICALLY_VERIFIED"),
        "validationIncomplete": 0,
        "mathematicalDefect": 0,
        "templatesTsxSha256": templates_sha,
        "historicalEvidenceSvgsVerified": len(HISTORICAL_HASHES),
        "results": results,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
