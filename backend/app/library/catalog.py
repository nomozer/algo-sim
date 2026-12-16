"""Server-side allowlist of public catalog samples synced 1:1 with `sample-catalog-meta.ts`."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PublicSampleMeta:
    id: str
    slug: str
    title: str
    sim_id: str
    history_id: str
    solid_family: str
    step_count: int


PUBLIC_SAMPLE_CATALOG: tuple[PublicSampleMeta, ...] = (
    PublicSampleMeta(
        id="chop-thiet-dien-ba-diem",
        slug="pyramid-three-point-section",
        title="Thiết diện hình chóp S.ABCD cắt bởi mặt phẳng (MNP)",
        sim_id="generic.semantic_program",
        history_id="h1pklkdp",
        solid_family="pyramid",
        step_count=12,
    ),
    PublicSampleMeta(
        id="lap-phuong-thiet-dien-bat-ky",
        slug="cube-hexagonal-plane-section",
        title="Thiết diện lục giác đều của hình lập phương ABCD.A'B'C'D'",
        sim_id="generic.semantic_program",
        history_id="h6xuxdr",
        solid_family="cube",
        step_count=12,
    ),
    PublicSampleMeta(
        id="khoang-cach-diem-mat-phang-nghieng",
        slug="point-to-inclined-plane-distance",
        title="Khoảng cách từ điểm A đến mặt phẳng nghiêng (SBC)",
        sim_id="generic.semantic_program",
        history_id="h7qbvzo",
        solid_family="pyramid",
        step_count=7,
    ),
    PublicSampleMeta(
        id="goc-nhi-dien-hai-mat-phang",
        slug="dihedral-angle-between-planes",
        title="Góc nhị diện [S, BC, A] giữa hai mặt phẳng (SBC) và (ABC)",
        sim_id="generic.semantic_program",
        history_id="h5j106n",
        solid_family="pyramid",
        step_count=8,
    ),
    PublicSampleMeta(
        id="khoang-cach-hai-duong-cheo-nhau",
        slug="skew-lines-common-perpendicular",
        title="Đoạn vuông góc chung và khoảng cách giữa hai đường chéo nhau SC và BD",
        sim_id="generic.semantic_program",
        history_id="h1dwczv4",
        solid_family="pyramid",
        step_count=10,
    ),
    PublicSampleMeta(
        id="lang-tru-tam-giac-thiet-dien",
        slug="triangular-prism-plane-section",
        title="Thiết diện ngũ giác của lăng trụ đứng ABC.A'B'C' cắt bởi mặt phẳng (NPQ)",
        sim_id="generic.semantic_program",
        history_id="h5bpv8g",
        solid_family="prism",
        step_count=11,
    ),
    PublicSampleMeta(
        id="mat-cau-cat-mat-phang",
        slug="sphere-secant-plane-intersection",
        title="Mặt cầu (S) cắt bởi mặt phẳng (P) theo giao tuyến đường tròn",
        sim_id="generic.semantic_program",
        history_id="h1h0lq61",
        solid_family="sphere",
        step_count=7,
    ),
    PublicSampleMeta(
        id="oxyz-giao-diem-duong-mat",
        slug="oxyz-line-plane-intersection",
        title="Giao điểm M của đường thẳng d và mặt phẳng (P) trong Oxyz",
        sim_id="generic.semantic_program",
        history_id="h1acjxum",
        solid_family="neutral",
        step_count=7,
    ),
    PublicSampleMeta(
        id="mat-phang-tiep-xuc-mat-cau",
        slug="sphere-tangent-plane-contact",
        title="Mặt phẳng tiếp diện (P) tiếp xúc với mặt cầu (S) tại tiếp điểm A",
        sim_id="generic.semantic_program",
        history_id="h1od6wer",
        solid_family="sphere",
        step_count=6,
    ),
    PublicSampleMeta(
        id="hinh-non-cat-song-song-day",
        slug="cone-parallel-base-section",
        title="Hình nón cắt bởi mặt phẳng (P) song song với mặt phẳng đáy",
        sim_id="generic.semantic_program",
        history_id="h17ew8c1",
        solid_family="cone",
        step_count=12,
    ),
    PublicSampleMeta(
        id="chop-mat-cau-ngoai-tiep",
        slug="pyramid-circumscribed-sphere",
        title="Hình chóp S.ABCD và mặt cầu ngoại tiếp (S) tâm I",
        sim_id="generic.semantic_program",
        history_id="h1clj2pv",
        solid_family="pyramid",
        step_count=17,
    ),
)

_BY_SLUG: dict[str, PublicSampleMeta] = {item.slug: item for item in PUBLIC_SAMPLE_CATALOG}
_BY_ID: dict[str, PublicSampleMeta] = {item.id: item for item in PUBLIC_SAMPLE_CATALOG}


def resolve_public_sample(ref: str | None) -> PublicSampleMeta | None:
    """Resolve canonical slug or public sample ID; returns None for unknown/internal entries."""
    clean = (ref or "").strip()
    if not clean:
        return None
    return _BY_SLUG.get(clean) or _BY_ID.get(clean)
